"""GET /courses: list of classes and remaining seat counts."""

from common.api import response
from common.aws import COURSES, ddb


def scan_courses():
    items, kwargs = [], {"TableName": COURSES}
    while True:
        page = ddb.scan(**kwargs)
        items += page["Items"]
        if "LastEvaluatedKey" not in page:
            return items
        kwargs["ExclusiveStartKey"] = page["LastEvaluatedKey"]


def handler(event, context):
    courses = []
    for it in scan_courses():
        capacity, enrolled = int(it["capacity"]["N"]), int(it["enrolled"]["N"])
        course = {"courseId": it["courseId"]["S"], "capacity": capacity, "enrolled": enrolled,
                  "remaining": max(0, capacity - enrolled)}
        for k in ("name", "instructor", "schedule"):
            if k in it:
                course[k] = it[k]["S"]
        courses.append(course)
    return response(200, {"courses": sorted(courses, key=lambda c: c["courseId"])})
