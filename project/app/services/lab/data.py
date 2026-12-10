"""Số liệu Demo Lab, đọc thẳng từ bảng của từng stage.

Tên bảng của stage qua env STAGEn_<COURSES|REGISTRATIONS|REQUESTS>_TABLE, hàng đợi Stage 3 qua
STAGE3_QUEUE_URL, STAGE3_DLQ_URL. Kết quả mô phỏng (số sinh viên ảo, Rejected, Failed mà bảng của
Stage 1/2 không lưu) nằm trong bảng Config của Stage 3 (LAB_TABLE), bản ghi key="lab-<stage>".
"""

import os

from botocore.exceptions import ClientError

from common import seed
from common.aws import ddb, sqs
from common.metrics import course_stats, queue_length, request_totals

STAGES = ("stage1", "stage2", "stage3")
LAB = os.environ.get("LAB_TABLE", "")
ENV = {k: v for k, v in os.environ.items() if k.startswith("STAGE")}  # đọc lúc import như common/aws.py


def env(stage, name):
    return ENV.get(f"{stage.upper()}_{name}", "")


def run(stage):
    item = ddb.get_item(TableName=LAB, Key={"key": {"S": f"lab-{stage}"}}).get("Item", {})
    return {k: int(v["N"]) for k, v in item.items() if "N" in v}


def add_run(stage, **counts):
    """Cộng dồn kết quả mô phỏng, vd add_run("stage2", rejected=3, failed=40). An toàn khi nhiều Lambda gọi cùng lúc."""
    ddb.update_item(
        TableName=LAB, Key={"key": {"S": f"lab-{stage}"}},
        UpdateExpression="ADD " + ", ".join(f"{k} :{k}" for k in counts),
        ExpressionAttributeValues={f":{k}": {"N": str(v)} for k, v in counts.items()})


def mark_resetting(stage):
    """Xoá kết quả mô phỏng và đánh dấu đang reset; reset() xong thì xoá bản ghi này."""
    ddb.put_item(TableName=LAB, Item={"key": {"S": f"lab-{stage}"}, "resetting": {"N": "1"}})


def state(stage):
    """Registered, Overbooking và số chỗ từng lớp đếm bản ghi Registration thật (như trang Theo dõi)."""
    stats = course_stats(env(stage, "COURSES_TABLE"), env(stage, "REGISTRATIONS_TABLE"))
    r = run(stage)
    s = {"stage": stage, "students": r.get("students", 0), "registered": stats["registered"],
         "rejected": r.get("rejected", 0), "failed": r.get("failed", 0), "overbooking": stats["overbooking"],
         "queue": None, "resetting": bool(r.get("resetting")), "courses": stats["courses"]}
    if stage == "stage3":
        totals = request_totals(env(stage, "REQUESTS_TABLE"))
        s["rejected"] += totals["full"] + totals["duplicate"]
        s["failed"] += totals["failed"] + queue_length(env(stage, "DLQ_URL"))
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
