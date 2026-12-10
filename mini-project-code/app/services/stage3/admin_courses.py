"""Admin class management for Stage 3.

GET   /admin/courses                               list classes (capacity, enrolled count)
POST  /admin/courses {courseId, name, instructor, schedule, capacity}   add a class
PATCH /admin/courses {courseId, capacity}          update capacity (cannot be below enrolled count)
GET   /admin/courses/{courseId}/students[?format=csv]   students in a class, JSON or CSV (Excel-friendly)
"""

import base64
import csv
import io
import json
import re

from botocore.exceptions import ClientError

from common import courses
from common.api import FORBIDDEN, BadRequest, is_admin, response
from common.aws import COURSES, REGISTRATIONS, ddb


def body(event):
    raw = event.get("body") or "{}"
    if event.get("isBase64Encoded"):
        raw = base64.b64decode(raw).decode()
    try:
        data = json.loads(raw)
    except ValueError:
        raise BadRequest("body is not valid JSON")
    if not isinstance(data, dict):
        raise BadRequest("body must be a JSON object")
    cid = data.get("courseId")
    if not isinstance(cid, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,20}", cid):
        raise BadRequest("courseId may only contain letters, digits, - or _ (max 20 characters)")
    cap = data.get("capacity")
    if type(cap) is not int or not 1 <= cap <= 1000:
        raise BadRequest("capacity must be a whole number from 1 to 1000")
    return data


def add(data):
    name = str(data.get("name") or "").strip()
    if not name:
        raise BadRequest("name is required")
    item = {"courseId": {"S": data["courseId"]}, "name": {"S": name},
            "instructor": {"S": str(data.get("instructor") or "").strip()},
            "schedule": {"S": str(data.get("schedule") or "").strip()},
            "capacity": {"N": str(data["capacity"])}, "enrolled": {"N": "0"}}
    try:
        ddb.put_item(TableName=COURSES, Item=item, ConditionExpression="attribute_not_exists(courseId)")
    except ClientError as e:
        if e.response["Error"]["Code"] != "ConditionalCheckFailedException":
            raise
        return response(409, {"error": "COURSE_EXISTS", "message": data["courseId"]})
    return response(201, {"courseId": data["courseId"], "name": name, "capacity": data["capacity"], "enrolled": 0})


def set_capacity(data):
    cid, cap = data["courseId"], data["capacity"]
    try:
        # Same item guarded by worker's enrolled < capacity condition, so capacity is never exceeded.
        item = ddb.update_item(
            TableName=COURSES, Key={"courseId": {"S": cid}},
            UpdateExpression="SET #cap = :cap",
            ConditionExpression="attribute_exists(courseId) AND enrolled <= :cap",
            ExpressionAttributeNames={"#cap": "capacity"}, ExpressionAttributeValues={":cap": {"N": str(cap)}},
            ReturnValues="ALL_NEW", ReturnValuesOnConditionCheckFailure="ALL_OLD")["Attributes"]
    except ClientError as e:
        if e.response["Error"]["Code"] != "ConditionalCheckFailedException":
            raise
        old = e.response.get("Item")
        if not old:
            return response(404, {"error": "UNKNOWN_COURSE", "message": cid})
        enrolled = int(old["enrolled"]["N"])
        return response(409, {"error": "BELOW_ENROLLED", "enrolled": enrolled,
                              "message": f"Class already has {enrolled} registered students"})
    return response(200, {"courseId": cid, "capacity": int(item["capacity"]["N"]), "enrolled": int(item["enrolled"]["N"])})


def handler(event, context):
    if not is_admin(event):
        return FORBIDDEN
    method = event.get("routeKey", "").split()[0]
    if method == "GET":
        return courses.handler(event, context)
    try:
        data = body(event)
        return add(data) if method == "POST" else set_capacity(data)
    except BadRequest as e:
        return response(400, {"error": "BAD_REQUEST", "message": str(e)})


def registered(cid):
    """Count actual Registration items for a class (no GSI on courseId, so scan)."""
    sids, kwargs = [], {"TableName": REGISTRATIONS, "FilterExpression": "courseId = :c",
                        "ExpressionAttributeValues": {":c": {"S": cid}}}
    while True:
        page = ddb.scan(**kwargs)
        sids += [it["studentId"]["S"] for it in page["Items"]]
        if "LastEvaluatedKey" not in page:
            return sorted(sids)
        kwargs["ExclusiveStartKey"] = page["LastEvaluatedKey"]


def students(event, context):
    if not is_admin(event):
        return FORBIDDEN
    cid = (event.get("pathParameters") or {}).get("courseId", "")
    course = ddb.get_item(TableName=COURSES, Key={"courseId": {"S": cid}}).get("Item")
    if not course:
        return response(404, {"error": "UNKNOWN_COURSE", "message": cid})
    name = course.get("name", {}).get("S", "")
    if (event.get("queryStringParameters") or {}).get("format") == "csv":
        out = io.StringIO()
        w = csv.writer(out)
        w.writerow(["No.", "Student ID", "Class code", "Class name"])
        w.writerows([i, sid, cid, name] for i, sid in enumerate(registered(cid), 1))
        return {"statusCode": 200, "body": "﻿" + out.getvalue(),  # BOM so Excel reads UTF-8 properly
                "headers": {"Content-Type": "text/csv; charset=utf-8",
                            "Content-Disposition": f'attachment; filename="{cid}.csv"'}}
    return response(200, {"courseId": cid, "name": name, "students": [{"studentId": s} for s in registered(cid)]})
