"""Hàm dùng chung cho các script S08: đọc outputs, tạo client, đổi công tắc."""

import json
import os
from datetime import datetime, timezone
from pathlib import Path

import boto3

REGION = "us-east-1"
OUTPUTS_FILE = Path(__file__).resolve().parent.parent / "outputs.json"
STACK = "SeminarKhoaAlarms"


def load_outputs(path=OUTPUTS_FILE):
    """Tên hàm/alarm lấy từ outputs của `cdk deploy --outputs-file`."""
    return json.loads(Path(path).read_text(encoding="utf-8"))[STACK]


def client(service):
    return boto3.client(service, region_name=os.environ.get("AWS_REGION", REGION))


def now():
    return datetime.now(timezone.utc)


def set_switches(function_name, error_rate=None, latency_ms=None):
    """Chỉ sửa ERROR_RATE/LATENCY_MS, giữ nguyên các biến khác, chờ cập nhật xong."""
    lam = client("lambda")
    config = lam.get_function_configuration(FunctionName=function_name)
    env = dict(config.get("Environment", {}).get("Variables", {}))
    if error_rate is not None:
        env["ERROR_RATE"] = str(error_rate)
    if latency_ms is not None:
        env["LATENCY_MS"] = str(latency_ms)
    lam.update_function_configuration(
        FunctionName=function_name, Environment={"Variables": env}
    )
    lam.get_waiter("function_updated_v2").wait(FunctionName=function_name)
    return env
