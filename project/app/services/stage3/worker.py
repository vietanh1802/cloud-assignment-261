"""Stage 3, worker: lấy message từ SQS, ghi đăng ký bằng transaction như Stage 2, ghi kết quả vào Requests.

Transaction 3 thao tác, cùng thành công hoặc cùng không:
1. Courses:       enrolled + 1          nếu enrolled < capacity
2. Registrations: tạo (studentId, courseId) nếu chưa có
3. Requests:      status = "ok"         nếu status vẫn là "processing"  -> idempotent theo requestId

SQS giao "ít nhất một lần": message lặp lại thì điều kiện (3) thất bại và worker bỏ qua.
Bị throttle/tranh chấp thì thử lại vài lần; vẫn không được thì báo message lỗi (ReportBatchItemFailures)
để SQS giao lại sau, không làm hỏng cả batch. Lỗi mãi thì message vào DLQ.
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
            raise  # đã có kết quả từ lần giao trước: bỏ qua


def process(msg):
    rid, sid, cid = msg["requestId"], msg["studentId"], msg["courseId"]
    items = [
        {"Update": {
            "TableName": COURSES, "Key": {"courseId": {"S": cid}},
            "UpdateExpression": "SET enrolled = enrolled + :one",
            "ConditionExpression": "attribute_exists(courseId) AND enrolled < #cap",
            "ExpressionAttributeNames": {"#cap": "capacity"},  # capacity là từ khóa dành riêng của DynamoDB
            "ExpressionAttributeValues": {":one": {"N": "1"}}}},
        {"Put": {
            "TableName": REGISTRATIONS,
            # Không có trường thời gian trong transaction: SQS giao lặp phải sinh đúng y hệt tham số
            # để ClientRequestToken trả lại kết quả cũ thay vì báo IdempotentParameterMismatch.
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
                    return "skip"  # requestId đã xử lý (SQS giao lặp)
                if codes[1] == "ConditionalCheckFailed":
                    set_status(rid, "duplicate")
                    return "duplicate"
                if codes[0] == "ConditionalCheckFailed":
                    set_status(rid, "full")
                    return "full"
                if not (THROTTLE_OR_CONFLICT & set(codes)):
                    raise
            elif code == "IdempotentParameterMismatchException":
                return "skip"  # requestId đã dùng với dữ liệu khác: không ghi đè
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
        except Exception as e:  # message này lỗi: SQS giao lại sau, message khác trong batch vẫn xong
            counts["retry"] = counts.get("retry", 0) + 1
            print(json.dumps({"level": "warn", "messageId": record["messageId"], "error": repr(e)}))
            failures.append({"itemIdentifier": record["messageId"]})
    print(json.dumps({"batch": len(event["Records"]), **counts}))
    return {"batchItemFailures": failures}
