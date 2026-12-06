"""Stage 2 (Atomic): transaction 2 thao tác, cả hai cùng thành công hoặc cùng không.

1. Courses:       enrolled = enrolled + 1   với điều kiện enrolled < capacity
2. Registrations: tạo bản ghi (studentId, courseId) với điều kiện attribute_not_exists

`ClientRequestToken = requestId` làm transaction idempotent: gửi lại cùng requestId (bấm 2 lần,
client thử lại) không tạo đăng ký thứ hai. Bảng provisioned không chịu nổi đợt tải dồn thì DynamoDB
throttle, SDK thử lại 3 lần rồi bỏ cuộc -> trả 503: đó là điều Stage 2 cần cho thấy.
"""

import random
import time

from botocore.exceptions import ClientError

from common.api import FORBIDDEN, BadRequest, fields, has_test_key, response
from common.aws import COURSES, REGISTRATIONS, ddb

CONFLICT_RETRIES = 5  # nhiều request cùng sửa một lớp -> TransactionConflict, thử lại có jitter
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
            "ExpressionAttributeNames": {"#cap": "capacity"},  # capacity là từ khóa dành riêng của DynamoDB
            "ExpressionAttributeValues": {":one": {"N": "1"}},
            "ReturnValuesOnConditionCheckFailure": "ALL_OLD"}},
        {"Put": {
            "TableName": REGISTRATIONS,
            # Không có trường thời gian: cùng requestId phải sinh đúng y hệt tham số, nếu không
            # ClientRequestToken báo IdempotentParameterMismatch thay vì trả lại kết quả cũ.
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
                last_error = "conflict"  # TransactionConflict: thử lại
            elif code == "TransactionInProgressException":
                last_error = "conflict"  # bản sao cùng requestId đang chạy: chờ rồi lấy kết quả
            elif code in THROTTLE_CODES:
                return response(503, {"error": "throttled"})  # SDK đã thử lại 3 lần
            elif code == "IdempotentParameterMismatchException":
                return response(400, {"error": "REQUEST_ID_REUSED", "message": "requestId was already used for different data"})
            else:
                raise
        time.sleep(random.uniform(0, 0.02 * 2 ** attempt))
    return response(503, {"error": last_error})
