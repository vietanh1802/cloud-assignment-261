"""Stage 3, worker: pulls messages from SQS, writes registrations transactionally like Stage 2, and updates Requests.

3-item transaction (all succeed or all roll back together):
1. Courses:       enrolled + 1          if enrolled < capacity
2. Registrations: put (studentId, courseId) if not already present
3. Requests:      status = "ok"         if status is still "processing"  -> idempotent by requestId

SQS has at-least-once delivery: on duplicate delivery, condition (3) fails and the worker skips it.
On throttling/conflict, retry a few times; if still failing, report the item via ReportBatchItemFailures
so SQS redelivers only that message without failing the batch. Persistent failures go to the DLQ.
"""

import json
import random
import time

from botocore.exceptions import ClientError

from common.aws import COURSES, REGISTRATIONS, REQUESTS, ddb, now

RETRIES = 6
THROTTLE_OR_CONFLICT = {"TransactionConflict", "ThrottlingError", "ProvisionedThroughputExceeded",
                        "ProvisionedThroughputExceededException", "ThrottlingException",
                        "RequestLimitExceeded", "TransactionInProgressException"}


class RetryLater(Exception):
    pass


def set_status(request_id, status):
    try:
        ddb.update_item(
            TableName=REQUESTS, Key={"requestId": {"S": request_id}},
            UpdateExpression="SET #s = :s, updatedAt = :t",
            ConditionExpression="#s = :processing",
            ExpressionAttributeNames={"#s": "status"},
            ExpressionAttributeValues={":s": {"S": status}, ":processing": {"S": "processing"},
                                       ":t": {"S": now()}})
    except ClientError as e:
        if e.response["Error"]["Code"] != "ConditionalCheckFailedException":
            raise  # already finalized by an earlier delivery: skip


def process(msg):
    rid, sid, cid = msg["requestId"], msg["studentId"], msg["courseId"]
    items = [
        {"Update": {
            "TableName": COURSES, "Key": {"courseId": {"S": cid}},
            "UpdateExpression": "SET enrolled = enrolled + :one",
            "ConditionExpression": "attribute_exists(courseId) AND enrolled < #cap",
            "ExpressionAttributeNames": {"#cap": "capacity"},  # capacity is a DynamoDB reserved keyword
            "ExpressionAttributeValues": {":one": {"N": "1"}}}},
        {"Put": {
            "TableName": REGISTRATIONS,
            # No timestamp attribute in the transaction: SQS redeliveries must send identical parameters
            # so ClientRequestToken returns the original result instead of raising IdempotentParameterMismatch.
            "Item": {"studentId": {"S": sid}, "courseId": {"S": cid}, "requestId": {"S": rid}},
            "ConditionExpression": "attribute_not_exists(studentId)"}},
        {"Update": {
            "TableName": REQUESTS, "Key": {"requestId": {"S": rid}},
            "UpdateExpression": "SET #s = :ok",
            "ConditionExpression": "#s = :processing",
            "ExpressionAttributeNames": {"#s": "status"},
            "ExpressionAttributeValues": {":ok": {"S": "ok"}, ":processing": {"S": "processing"}}}},
    ]
    for attempt in range(RETRIES):
        try:
            ddb.transact_write_items(TransactItems=items, ClientRequestToken=rid[:36])
            return "ok"
        except ClientError as e:
            code = e.response["Error"]["Code"]
            codes = [r.get("Code") for r in e.response.get("CancellationReasons", [])]
            if code == "TransactionCanceledException":
                if codes[2] == "ConditionalCheckFailed":
                    return "skip"  # requestId already processed (SQS duplicate delivery)
                if codes[1] == "ConditionalCheckFailed":
                    set_status(rid, "duplicate")
                    return "duplicate"
                if codes[0] == "ConditionalCheckFailed":
                    set_status(rid, "full")
                    return "full"
                if not (THROTTLE_OR_CONFLICT & set(codes)):
                    raise
            elif code == "IdempotentParameterMismatchException":
                return "skip"  # requestId already used with different data: do not overwrite
            elif code not in THROTTLE_OR_CONFLICT:
                raise
        time.sleep(random.uniform(0, min(1.0, 0.05 * 2 ** attempt)))
    raise RetryLater(rid)


def handler(event, context):
    failures, counts = [], {}
    for record in event["Records"]:
        try:
            result = process(json.loads(record["body"]))
            counts[result] = counts.get(result, 0) + 1
        except Exception as e:  # this message failed: SQS will redeliver it while other batch items succeed
            counts["retry"] = counts.get("retry", 0) + 1
            print(json.dumps({"level": "warn", "messageId": record["messageId"], "error": repr(e)}))
            failures.append({"itemIdentifier": record["messageId"]})
    print(json.dumps({"batch": len(event["Records"]), **counts}))
    return {"batchItemFailures": failures}
