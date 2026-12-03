"""Yêu cầu lỗi: message worker xử lý thất bại 5 lần bị SQS chuyển sang DLQ.

GET /admin/failed            xem message trong DLQ (đọc với VisibilityTimeout=0 nên message vẫn ở đó)
POST /admin/failed/redrive   đưa message về hàng đợi chính: nhận -> gửi lại -> xoá.
                             Worker idempotent theo requestId nên xử lý lại không tạo đăng ký trùng.
POST /test/stage3/failed     (route kiểm thử) tạo yêu cầu lỗi có chủ đích: ghi Request rồi gửi thẳng vào DLQ.
"""

import json
import os
import time

from botocore.exceptions import ClientError

from common.api import FORBIDDEN, BadRequest, fields, has_test_key, is_admin, response
from common.aws import QUEUE_URL, REQUESTS, ddb, now, sqs

DLQ_URL = os.environ.get("DLQ_URL", "")


def list_failed():
    seen = {}
    for _ in range(10):  # mỗi lần nhận tối đa 10 message, có thể thiếu: nhận vài lần
        msgs = sqs.receive_message(QueueUrl=DLQ_URL, MaxNumberOfMessages=10, VisibilityTimeout=0,
                                   AttributeNames=["ApproximateReceiveCount", "SentTimestamp"]).get("Messages", [])
        new = [m for m in msgs if m["MessageId"] not in seen]
        if not new:
            break
        for m in new:
            try:
                body = json.loads(m["Body"])
            except ValueError:
                body = {}
            seen[m["MessageId"]] = {
                "messageId": m["MessageId"], "requestId": body.get("requestId"),
                "studentId": body.get("studentId"), "courseId": body.get("courseId"),
                "receiveCount": int(m["Attributes"]["ApproximateReceiveCount"]),
                "sentAt": int(m["Attributes"]["SentTimestamp"])}
    return sorted(seen.values(), key=lambda x: x["sentAt"])


def redrive():
    moved = 0
    while True:
        msgs = sqs.receive_message(QueueUrl=DLQ_URL, MaxNumberOfMessages=10, VisibilityTimeout=30).get("Messages", [])
        if not msgs:
            return moved
        for m in msgs:
            sqs.send_message(QueueUrl=QUEUE_URL, MessageBody=m["Body"])
            sqs.delete_message(QueueUrl=DLQ_URL, ReceiptHandle=m["ReceiptHandle"])
            moved += 1


def handler(event, context):
    if not is_admin(event):
        return FORBIDDEN
    if event.get("routeKey", "").startswith("POST"):
        return response(200, {"moved": redrive()})
    return response(200, {"failed": list_failed()})


def test_handler(event, context):
    if not has_test_key(event):
        return FORBIDDEN
    try:
        request_id, sid, course_id = fields(event, "requestId", "studentId", "courseId")
    except BadRequest as e:
        return response(400, {"error": "BAD_REQUEST", "message": str(e)})
    try:
        ddb.put_item(TableName=REQUESTS, ConditionExpression="attribute_not_exists(requestId)",
                     Item={"requestId": {"S": request_id}, "status": {"S": "processing"},
                           "studentId": {"S": sid}, "courseId": {"S": course_id}, "createdAt": {"S": now()},
                           "ttl": {"N": str(int(time.time()) + 24 * 3600)}})
    except ClientError as e:
        if e.response["Error"]["Code"] != "ConditionalCheckFailedException":
            raise
    sqs.send_message(QueueUrl=DLQ_URL, MessageBody=json.dumps(
        {"requestId": request_id, "studentId": sid, "courseId": course_id}))
    return response(202, {"requestId": request_id, "status": "processing"})
