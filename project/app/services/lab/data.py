"""Số liệu Demo Lab, đọc thẳng từ bảng của từng stage.

Tên bảng của stage qua env STAGEn_<COURSES|REGISTRATIONS|REQUESTS>_TABLE, hàng đợi Stage 3 qua
STAGE3_QUEUE_URL, STAGE3_DLQ_URL. Kết quả mô phỏng (số sinh viên ảo, Rejected, Failed mà bảng của
Stage 1/2 không lưu) nằm trong bảng Config của Stage 3 (LAB_TABLE), bản ghi key="lab-<stage>".
"""

import os
from collections import Counter

from botocore.exceptions import ClientError

from common import seed
from common.aws import ddb, sqs

STAGES = ("stage1", "stage2", "stage3")
LAB = os.environ.get("LAB_TABLE", "")
ENV = {k: v for k, v in os.environ.items() if k.startswith("STAGE")}  # đọc lúc import như common/aws.py


def env(stage, name):
    return ENV.get(f"{stage.upper()}_{name}", "")


def scan(table, **kwargs):
    kwargs["TableName"] = table
    while True:
        page = ddb.scan(**kwargs)
        yield from page["Items"]
        if "LastEvaluatedKey" not in page:
            return
        kwargs["ExclusiveStartKey"] = page["LastEvaluatedKey"]


def course_fill(courses_table, registrations_table):
    """Số chỗ từng lớp. registered đếm bản ghi Registration thật, không tin bộ đếm enrolled."""
    registered = Counter(it["courseId"]["S"] for it in scan(registrations_table, ProjectionExpression="courseId"))
    return sorted(({"courseId": it["courseId"]["S"], "capacity": int(it["capacity"]["N"]),
                    "enrolled": int(it["enrolled"]["N"]), "registered": registered[it["courseId"]["S"]]}
                   for it in scan(courses_table)), key=lambda c: c["courseId"])


def overbooking(courses):
    return sum(max(0, c["registered"] - c["capacity"]) for c in courses)


def queue_length(url, in_flight=True):
    names = ["ApproximateNumberOfMessages"] + (["ApproximateNumberOfMessagesNotVisible"] if in_flight else [])
    attrs = sqs.get_queue_attributes(QueueUrl=url, AttributeNames=names)["Attributes"]
    return sum(int(attrs.get(n, 0)) for n in names)


def run(stage):
    item = ddb.get_item(TableName=LAB, Key={"key": {"S": f"lab-{stage}"}}).get("Item", {})
    return {k: int(v["N"]) for k, v in item.items() if "N" in v}


def add_run(stage, **counts):
    """Cộng dồn kết quả mô phỏng, vd add_run("stage2", rejected=3, failed=40). An toàn khi nhiều Lambda gọi cùng lúc."""
    ddb.update_item(
        TableName=LAB, Key={"key": {"S": f"lab-{stage}"}},
        UpdateExpression="ADD " + ", ".join(f"{k} :{k}" for k in counts),
        ExpressionAttributeValues={f":{k}": {"N": str(v)} for k, v in counts.items()})


def state(stage):
    courses = course_fill(env(stage, "COURSES_TABLE"), env(stage, "REGISTRATIONS_TABLE"))
    r = run(stage)
    s = {"stage": stage, "students": r.get("students", 0), "registered": sum(c["registered"] for c in courses),
         "rejected": r.get("rejected", 0), "failed": r.get("failed", 0), "overbooking": overbooking(courses),
         "queue": None, "courses": courses}
    if stage == "stage3":
        status = Counter(it["status"]["S"] for it in scan(env(stage, "REQUESTS_TABLE"), ProjectionExpression="#s",
                                                         ExpressionAttributeNames={"#s": "status"}))
        s["rejected"] += status["full"] + status["duplicate"]
        s["failed"] += queue_length(env(stage, "DLQ_URL"), in_flight=False)
        s["queue"] = queue_length(env(stage, "QUEUE_URL"))
    return s


def compare():
    return [{k: v for k, v in state(stage).items() if k != "courses"} for stage in STAGES]


def reset(stage):
    """Về 20 lớp × 50 chỗ, xoá đăng ký, request và kết quả mô phỏng của stage. Không đụng đợt đăng ký."""
    seed.reset(courses=env(stage, "COURSES_TABLE"), registrations=env(stage, "REGISTRATIONS_TABLE"),
               requests=env(stage, "REQUESTS_TABLE"))
    ddb.delete_item(TableName=LAB, Key={"key": {"S": f"lab-{stage}"}})
    if stage == "stage3":
        try:
            sqs.purge_queue(QueueUrl=env(stage, "QUEUE_URL"))
        except ClientError:
            pass  # SQS chỉ cho purge 1 lần mỗi 60 s; message cũ không còn Request nên worker bỏ qua
        dlq = env(stage, "DLQ_URL")  # xoá từng message để Failed về 0 kể cả khi vừa purge
        while msgs := sqs.receive_message(QueueUrl=dlq, MaxNumberOfMessages=10).get("Messages"):
            sqs.delete_message_batch(QueueUrl=dlq, Entries=[
                {"Id": str(i), "ReceiptHandle": m["ReceiptHandle"]} for i, m in enumerate(msgs)])
