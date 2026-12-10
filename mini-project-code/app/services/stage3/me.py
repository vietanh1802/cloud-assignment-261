"""Stage 3, my courses: GET /me/registrations, DELETE /me/registrations/{courseId}. studentId comes from the token.

Cancellation is a synchronous transaction, bypassing the queue:
1. Registrations: delete (studentId, courseId) if it exists
2. Courses:       enrolled - 1
"""

import random
import time

from botocore.exceptions import ClientError

from common.api import response, student_id
from common.aws import COURSES, REGISTRATIONS, ddb
from common.courses import scan_courses


def handler(event, context):
    sid = student_id(event)
    if not sid:
        return response(401, {"error": "UNAUTHORIZED"})
    items = ddb.query(TableName=REGISTRATIONS, KeyConditionExpression="studentId = :s",
                      ExpressionAttributeValues={":s": {"S": sid}})["Items"]
    info = {it["courseId"]["S"]: it for it in scan_courses()}
    result = []
    for it in items:
        cid = it["courseId"]["S"]
        course = {"courseId": cid}
        for k in ("name", "instructor", "schedule"):
            if k in info.get(cid, {}):
                course[k] = info[cid][k]["S"]
        result.append(course)
    return response(200, {"registrations": sorted(result, key=lambda c: c["courseId"])})


def cancel(event, context):
    sid = student_id(event)
    if not sid:
        return response(401, {"error": "UNAUTHORIZED"})
    cid = (event.get("pathParameters") or {}).get("courseId", "")
    items = [
        {"Delete": {
            "TableName": REGISTRATIONS, "Key": {"studentId": {"S": sid}, "courseId": {"S": cid}},
            "ConditionExpression": "attribute_exists(studentId)"}},
        {"Update": {
            "TableName": COURSES, "Key": {"courseId": {"S": cid}},
            "UpdateExpression": "SET enrolled = enrolled - :one",
            "ConditionExpression": "attribute_exists(courseId)",
            "ExpressionAttributeValues": {":one": {"N": "1"}}}},
    ]
    for attempt in range(5):
        try:
            ddb.transact_write_items(TransactItems=items)
            return response(200, {"courseId": cid, "status": "cancelled"})
        except ClientError as e:
            codes = [r.get("Code") for r in e.response.get("CancellationReasons", [])]
            if codes and codes[0] == "ConditionalCheckFailed":
                return response(404, {"error": "NOT_REGISTERED", "message": cid})
            if "TransactionConflict" not in codes:
                raise
        time.sleep(random.uniform(0, 0.02 * 2 ** attempt))
    return response(503, {"error": "conflict"})
