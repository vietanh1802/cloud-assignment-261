"""Stage 1 (Naive): đọc số chỗ đã đăng ký, còn chỗ thì ghi. Không điều kiện, không transaction.

Cố ý để lộ lỗi: hai request cùng đọc `enrolled = 49` đều thấy còn chỗ, đều ghi đăng ký,
rồi cùng ghi `enrolled = 50`. Lớp có 51 bản ghi đăng ký nhưng bộ đếm vẫn báo 50 (mất cập nhật).
"""

from common.api import FORBIDDEN, BadRequest, fields, has_test_key, response
from common.aws import COURSES, REGISTRATIONS, ddb, now


def handler(event, context):
    if not has_test_key(event):
        return FORBIDDEN
    try:
        request_id, student_id, course_id = fields(event, "requestId", "studentId", "courseId")
    except BadRequest as e:
        return response(400, {"error": "BAD_REQUEST", "message": str(e)})

    item = ddb.get_item(TableName=COURSES, Key={"courseId": {"S": course_id}}).get("Item")  # đọc
    if not item:
        return response(400, {"error": "UNKNOWN_COURSE", "message": course_id})
    enrolled, capacity = int(item["enrolled"]["N"]), int(item["capacity"]["N"])
    if enrolled >= capacity:
        return response(200, {"requestId": request_id, "status": "full"})

    # Ghi không điều kiện: ghi đè nếu đã có, và đặt enrolled = giá trị vừa đọc + 1.
    ddb.put_item(TableName=REGISTRATIONS, Item={
        "studentId": {"S": student_id}, "courseId": {"S": course_id},
        "requestId": {"S": request_id}, "createdAt": {"S": now()}})
    ddb.update_item(TableName=COURSES, Key={"courseId": {"S": course_id}},
                    UpdateExpression="SET enrolled = :n",
                    ExpressionAttributeValues={":n": {"N": str(enrolled + 1)}})
    return response(200, {"requestId": request_id, "status": "ok"})
