"""Demo Lab metrics, read directly from each stage's tables.

Stage table names come from env STAGEn_<COURSES|REGISTRATIONS|REQUESTS>_TABLE, and Stage 3 queues from
STAGE3_QUEUE_URL and STAGE3_DLQ_URL. Simulation results (virtual student count, Rejected, Failed, which
Stage 1/2 tables do not store) live in Stage 3's Config table (LAB_TABLE) under key="lab-<stage>".
"""

import os

from botocore.exceptions import ClientError

from common import seed
from common.aws import ddb, sqs
from common.metrics import course_stats, queue_length, request_totals

STAGES = ("stage1", "stage2", "stage3")
LAB = os.environ.get("LAB_TABLE", "")
ENV = {k: v for k, v in os.environ.items() if k.startswith("STAGE")}  # read at import time like common/aws.py


def env(stage, name):
    return ENV.get(f"{stage.upper()}_{name}", "")


def run(stage):
    item = ddb.get_item(TableName=LAB, Key={"key": {"S": f"lab-{stage}"}}).get("Item", {})
    return {k: int(v["N"]) for k, v in item.items() if "N" in v}


def add_run(stage, **counts):
    """Atomically accumulate simulation counts, e.g. add_run("stage2", rejected=3, failed=40). Safe under concurrent Lambdas."""
    ddb.update_item(
        TableName=LAB, Key={"key": {"S": f"lab-{stage}"}},
        UpdateExpression="ADD " + ", ".join(f"{k} :{k}" for k in counts),
        ExpressionAttributeValues={f":{k}": {"N": str(v)} for k, v in counts.items()})


def mark_resetting(stage):
    """Clear simulation results and mark as resetting; reset() deletes this item when done."""
    ddb.put_item(TableName=LAB, Item={"key": {"S": f"lab-{stage}"}, "resetting": {"N": "1"}})


def state(stage):
    """Registered, Overbooking, and per-class counts are computed from actual Registration items (same as Monitor page)."""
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
    """Reset to 20 classes x 50 seats, clearing registrations, requests, and simulation stats for the stage. Leaves registration round untouched."""
    seed.reset(courses=env(stage, "COURSES_TABLE"), registrations=env(stage, "REGISTRATIONS_TABLE"),
               requests=env(stage, "REQUESTS_TABLE"))
    ddb.delete_item(TableName=LAB, Key={"key": {"S": f"lab-{stage}"}})
    if stage == "stage3":
        try:
            sqs.purge_queue(QueueUrl=env(stage, "QUEUE_URL"))
        except ClientError:
            pass  # SQS only allows 1 purge per 60 s; stale messages have no Request item so workers ignore them
        dlq = env(stage, "DLQ_URL")  # delete messages individually so Failed returns to 0 even right after a purge
        while msgs := sqs.receive_message(QueueUrl=dlq, MaxNumberOfMessages=10).get("Messages"):
            sqs.delete_message_batch(QueueUrl=dlq, Entries=[
                {"Id": str(i), "ReceiptHandle": m["ReceiptHandle"]} for i, m in enumerate(msgs)])
