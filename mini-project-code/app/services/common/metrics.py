"""Per-stage metrics taking table names as parameters (shared by the Monitor page and Demo Lab).

Overbooking counts actual Registration records instead of trusting the enrolled counter.
"""

from common.aws import ddb, sqs


def scan_all(table, *attrs):
    items, kwargs = [], {"TableName": table}
    if attrs:  # "status" is a reserved keyword: use expression attribute names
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
    """Request counts by status (Stage 3): processing, ok, full, duplicate, failed."""
    totals = dict.fromkeys(("processing", "ok", "full", "duplicate", "failed"), 0)
    for it in scan_all(requests_table, "status"):
        s = it["status"]["S"]
        totals[s] = totals.get(s, 0) + 1
    return totals


def queue_length(queue_url):
    """Number of waiting + in-flight messages (GetQueueAttributes, near real-time)."""
    a = sqs.get_queue_attributes(QueueUrl=queue_url, AttributeNames=[
        "ApproximateNumberOfMessages", "ApproximateNumberOfMessagesNotVisible"])["Attributes"]
    return int(a["ApproximateNumberOfMessages"]) + int(a["ApproximateNumberOfMessagesNotVisible"])
