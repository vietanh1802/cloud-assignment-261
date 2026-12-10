"""Stage 2 (Atomic): 2-item transaction where both succeed or both fail together.

1. Courses:       enrolled = enrolled + 1   conditioned on enrolled < capacity
2. Registrations: create (studentId, courseId) conditioned on attribute_not_exists

`ClientRequestToken = requestId` makes the transaction idempotent: resending the same requestId (double-click
or client retry) will not create a duplicate registration. When provisioned tables cannot absorb a traffic
burst, DynamoDB throttles, the SDK retries 3 times and gives up -> returns 503: this is what Stage 2 demonstrates.
"""

import random
import time

from botocore.exceptions import ClientError

from common.api import FORBIDDEN, BadRequest, fields, has_test_key, response
from common.aws import COURSES, REGISTRATIONS, ddb

CONFLICT_RETRIES = 5  # concurrent updates to the same class cause TransactionConflict; retry with jitter
THROTTLE_CODES = {"ThrottlingError", "ProvisionedThroughputExceeded", "ProvisionedThroughputExceededException",
                  "ThrottlingException", "RequestLimitExceeded"}


def handler(event, context):
    if not has_test_key(event):
        return FORBIDDEN
    try:
        request_id, student_id, course_id = fields(event, "requestId", "studentId", "courseId")
    except BadRequest as e:
        return response(400, {"error": "BAD_REQUEST", "message": str(e)})

    items = [
        {"Update": {
            "TableName": COURSES, "Key": {"courseId": {"S": course_id}},
            "UpdateExpression": "SET enrolled = enrolled + :one",
            "ConditionExpression": "attribute_exists(courseId) AND enrolled < #cap",
            "ExpressionAttributeNames": {"#cap": "capacity"},  # capacity is a DynamoDB reserved keyword
            "ExpressionAttributeValues": {":one": {"N": "1"}},
            "ReturnValuesOnConditionCheckFailure": "ALL_OLD"}},
        {"Put": {
            "TableName": REGISTRATIONS,
            # No timestamp attribute: retries with the same requestId must send identical parameters, otherwise
            # ClientRequestToken raises IdempotentParameterMismatch instead of returning the original result.
            "Item": {"studentId": {"S": student_id}, "courseId": {"S": course_id},
                     "requestId": {"S": request_id}},
            "ConditionExpression": "attribute_not_exists(studentId)"}},
    ]
    last_error = "conflict"
    for attempt in range(CONFLICT_RETRIES + 1):
        try:
            ddb.transact_write_items(TransactItems=items, ClientRequestToken=request_id[:36])
            return response(200, {"requestId": request_id, "status": "ok"})
        except ClientError as e:
            code = e.response["Error"]["Code"]
            if code == "TransactionCanceledException":
                reasons = e.response.get("CancellationReasons", [])
                codes = [r.get("Code") for r in reasons]
                if codes[1] == "ConditionalCheckFailed":
                    return response(200, {"requestId": request_id, "status": "duplicate"})
                if codes[0] == "ConditionalCheckFailed":
                    if not reasons[0].get("Item"):
                        return response(400, {"error": "UNKNOWN_COURSE", "message": course_id})
                    return response(200, {"requestId": request_id, "status": "full"})
                if THROTTLE_CODES & set(codes):
                    return response(503, {"error": "throttled"})
                last_error = "conflict"  # TransactionConflict: retry
            elif code == "TransactionInProgressException":
                last_error = "conflict"  # duplicate with same requestId in flight: wait and fetch result
            elif code in THROTTLE_CODES:
                return response(503, {"error": "throttled"})  # SDK already retried 3 times
            elif code == "IdempotentParameterMismatchException":
                return response(400, {"error": "REQUEST_ID_REUSED", "message": "requestId was already used for different data"})
            else:
                raise
        time.sleep(random.uniform(0, 0.02 * 2 ** attempt))
    return response(503, {"error": last_error})
