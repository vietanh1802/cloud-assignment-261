"""AWS clients and stage resource names, read from environment variables at import time."""

import os
from datetime import datetime, timezone

import boto3
from botocore.config import Config

# 3 attempts is the SDK default: fail after 3 throttled attempts, matching the behavior measured in Stage 2.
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
