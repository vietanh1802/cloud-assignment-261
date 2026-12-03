"""Số liệu của một stage, nhận tên bảng làm tham số (trang Theo dõi và Demo Lab dùng chung).

Overbooking đếm bản ghi Registration thật, không tin bộ đếm enrolled.
"""

from common.aws import ddb, sqs


def scan_all(table, *attrs):
    items, kwargs = [], {"TableName": table}
    if attrs:  # "status" là từ khoá dành riêng: dùng tên thay thế
        kwargs["ProjectionExpression"] = ", ".join(f"#{a}" for a in attrs)
        kwargs["ExpressionAttributeNames"] = {f"#{a}": a for a in attrs}
    while True:
        page = ddb.scan(**kwargs)
        items += page["Items"]
        if "LastEvaluatedKey" not in page:
            return items
        kwargs["ExclusiveStartKey"] = page["LastEvaluatedKey"]


def course_stats(courses_table, registrations_table):
    """{courses: [{courseId, name, capacity, enrolled, registered}], registered, overbooking}"""
    count = {}
    for it in scan_all(registrations_table, "courseId"):
        cid = it["courseId"]["S"]
        count[cid] = count.get(cid, 0) + 1
    courses = []
    for it in scan_all(courses_table):
        cid = it["courseId"]["S"]
        courses.append({"courseId": cid, "name": it.get("name", {}).get("S", ""),
                        "capacity": int(it["capacity"]["N"]), "enrolled": int(it["enrolled"]["N"]),
                        "registered": count.get(cid, 0)})
    courses.sort(key=lambda c: c["courseId"])
    return {"courses": courses, "registered": sum(count.values()),
            "overbooking": sum(max(0, c["registered"] - c["capacity"]) for c in courses)}


def request_totals(requests_table):
    """Số Request theo trạng thái (Stage 3): processing, ok, full, duplicate, failed."""
    totals = dict.fromkeys(("processing", "ok", "full", "duplicate", "failed"), 0)
    for it in scan_all(requests_table, "status"):
        s = it["status"]["S"]
        totals[s] = totals.get(s, 0) + 1
    return totals


def queue_length(queue_url):
    """Số message đang chờ + đang được worker xử lý (GetQueueAttributes, gần thời gian thực)."""
    a = sqs.get_queue_attributes(QueueUrl=queue_url, AttributeNames=[
        "ApproximateNumberOfMessages", "ApproximateNumberOfMessagesNotVisible"])["Attributes"]
    return int(a["ApproximateNumberOfMessages"]) + int(a["ApproximateNumberOfMessagesNotVisible"])
