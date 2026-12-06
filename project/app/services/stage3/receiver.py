"""Stage 3, receiver: POST /register (và route kiểm thử) chỉ ghi nhận rồi đưa vào hàng đợi, trả 202 ngay.

Không đụng vào bảng Courses/Registrations: toàn bộ đợt tải dồn nằm trong SQS,
worker lấy ra với tốc độ giới hạn (queue-based load leveling).
"""

import json
import time

from botocore.exceptions import ClientError

from common.api import FORBIDDEN, BadRequest, fields, has_test_key, response, student_id
from common.aws import QUEUE_URL, REQUESTS, ddb, now, sqs
from common.courses import scan_courses
from common.round import cached_round

REQUEST_TTL = 24 * 3600
_course_ids = None  # danh sách lớp, cache trong container; gặp mã lạ thì đọc lại (admin vừa thêm lớp)


def known_course(course_id):
    global _course_ids
    if _course_ids is None or course_id not in _course_ids:
        try:
            _course_ids = {it["courseId"]["S"] for it in scan_courses()}
        except ClientError:
            return True  # không đọc được thì để worker xử lý
    return course_id in _course_ids


def accept(request_id, student_id, course_id):
    """Dùng chung cho route sinh viên và route kiểm thử."""
    if not known_course(course_id):
        return response(400, {"error": "UNKNOWN_COURSE", "message": course_id})

    try:
        ddb.put_item(
            TableName=REQUESTS,
            Item={"requestId": {"S": request_id}, "status": {"S": "processing"},
                  "studentId": {"S": student_id}, "courseId": {"S": course_id}, "createdAt": {"S": now()},
                  "ttl": {"N": str(int(time.time()) + REQUEST_TTL)}},
            ConditionExpression="attribute_not_exists(requestId)",
            ReturnValuesOnConditionCheckFailure="ALL_OLD")
    except ClientError as e:
        if e.response["Error"]["Code"] != "ConditionalCheckFailedException":
            raise
        # Cùng requestId đã gửi trước đó (bấm 2 lần, client thử lại).
        status = e.response.get("Item", {}).get("status", {}).get("S", "processing")
        if status != "processing":
            return response(202, {"requestId": request_id, "status": status})
        # Vẫn đang xử lý: gửi lại message cho chắc (lần trước có thể chưa vào được hàng đợi); worker idempotent.

    sqs.send_message(QueueUrl=QUEUE_URL, MessageBody=json.dumps(
        {"requestId": request_id, "studentId": student_id, "courseId": course_id}))
    return response(202, {"requestId": request_id, "status": "processing"})


def handler(event, context):
    sid = student_id(event)
    if not sid:
        return response(401, {"error": "UNAUTHORIZED"})
    try:
        request_id, course_id = fields(event, "requestId", "courseId")
    except BadRequest as e:
        return response(400, {"error": "BAD_REQUEST", "message": str(e)})
    rnd = cached_round()
    if rnd["status"] != "open":
        msg = "Registration round is closed" if rnd["openedAt"] else "Registration round has not opened yet"
        return response(409, {"error": "ROUND_CLOSED", "message": msg})
    return accept(request_id, sid, course_id)


def test_handler(event, context):
    """Route kiểm thử: studentId trong body, cần mã bí mật. Không kiểm đợt đăng ký (k6, mô phỏng chạy lúc nào cũng được)."""
    if not has_test_key(event):
        return FORBIDDEN
    try:
        request_id, sid, course_id = fields(event, "requestId", "studentId", "courseId")
    except BadRequest as e:
        return response(400, {"error": "BAD_REQUEST", "message": str(e)})
    return accept(request_id, sid, course_id)
