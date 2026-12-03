"""Client AWS và tên tài nguyên của stage, đọc từ biến môi trường lúc import."""

import os
from datetime import datetime, timezone

import boto3
from botocore.config import Config

# 3 lần thử là mặc định của SDK: bị throttle quá 3 lần thì báo lỗi, đúng hành vi cần đo ở Stage 2.
ddb = boto3.client("dynamodb", config=Config(retries={"max_attempts": 3, "mode": "standard"}))
sqs = boto3.client("sqs")
COURSES = os.environ.get("COURSES_TABLE", "")
REGISTRATIONS = os.environ.get("REGISTRATIONS_TABLE", "")
REQUESTS = os.environ.get("REQUESTS_TABLE", "")
QUEUE_URL = os.environ.get("QUEUE_URL", "")
DLQ_URL = os.environ.get("DLQ_URL", "")
CONFIG = os.environ.get("CONFIG_TABLE", "")


def now():
    return datetime.now(timezone.utc).isoformat()
