"""POST /lab/simulate {stage, students}: chia sinh viên ảo cho 20 Lambda lab-student chạy song song.

Lambda sinh viên ảo được gọi bất đồng bộ (InvocationType=Event) nên route trả về ngay, số liệu trên
Demo Lab tăng dần. Chúng gửi yêu cầu qua chính HTTP API (route kiểm thử) mà request này vừa đi vào.
Ở máy không có STUDENT_FUNCTION: chạy handler sinh viên ảo bằng luồng.
"""

import json
import os
import threading
import time
import uuid

import boto3

from common.api import FORBIDDEN, is_admin, response
from lab import student
from lab.data import STAGES, add_run

MAX_STUDENTS = 5000
PARTS = 20  # = reserved concurrency của lab-student
START_DELAY = 2  # giây: đủ cho Lambda khởi động, rồi 20 Lambda cùng bấm một lúc như giờ mở đăng ký
FUNCTION = os.environ.get("STUDENT_FUNCTION")


def bad(message):
    return response(400, {"error": "BAD_REQUEST", "message": message})


def api_url(event):
    domain = event.get("requestContext", {}).get("domainName")
    return f"https://{domain}" if domain else "http://" + event["headers"]["host"]


def start(payload):
    if FUNCTION:
        boto3.client("lambda").invoke(FunctionName=FUNCTION, InvocationType="Event", Payload=json.dumps(payload))
    else:
        threading.Thread(target=student.handler, args=(payload, None), daemon=True).start()


def handler(event, context):
    if not is_admin(event):
        return FORBIDDEN
    try:
        body = json.loads(event.get("body") or "{}")
    except ValueError:
        return bad("body is not valid JSON")
    stage, n = body.get("stage"), body.get("students")
    if stage not in STAGES:
        return bad("stage must be stage1, stage2 or stage3")
    if type(n) is not int or not 1 <= n <= MAX_STUDENTS:
        return bad(f"students must be a whole number from 1 to {MAX_STUDENTS}")

    add_run(stage, students=n)
    run = "V" + uuid.uuid4().hex[:6]  # MSSV ảo mới mỗi lần, chạy lại không bị "duplicate"
    courses = min(20, max(1, n // 100))  # mỗi lớp 50 chỗ nhận khoảng 100+ sinh viên
    at = time.time() + START_DELAY
    for part in range(PARTS):
        start({"stage": stage, "url": api_url(event), "run": run, "students": n, "courses": courses,
               "part": part, "parts": PARTS, "start": at})
    return response(202, {"stage": stage, "students": n, "lambdas": PARTS})
