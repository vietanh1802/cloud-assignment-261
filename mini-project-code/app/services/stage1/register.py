"""Stage 1 (Naive): read enrolled count, write if seats remain. No conditions, no transaction.

Intentionally exposes the race condition: two requests both read `enrolled = 49`, both see an open seat,
both write a registration, and both set `enrolled = 50`. The class ends up with 51 registration items while
the counter still reports 50 (lost update).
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

    item = ddb.get_item(TableName=COURSES, Key={"courseId": {"S": course_id}}).get("Item")  # read
    if not item:
        return response(400, {"error": "UNKNOWN_COURSE", "message": course_id})
    enrolled, capacity = int(item["enrolled"]["N"]), int(item["capacity"]["N"])
    if enrolled >= capacity:
        return response(200, {"requestId": request_id, "status": "full"})

    # Unconditional write: overwrites if already present, and sets enrolled = previously read value + 1.
    ddb.put_item(TableName=REGISTRATIONS, Item={
        "studentId": {"S": student_id}, "courseId": {"S": course_id},
        "requestId": {"S": request_id}, "createdAt": {"S": now()}})
    ddb.update_item(TableName=COURSES, Key={"courseId": {"S": course_id}},
                    UpdateExpression="SET enrolled = :n",
                    ExpressionAttributeValues={":n": {"N": str(enrolled + 1)}})
    return response(200, {"requestId": request_id, "status": "ok"})
