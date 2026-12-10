"""POST /lab/simulate {stage, students}: distribute virtual students across 20 parallel lab-student Lambdas.

Virtual-student Lambdas are invoked asynchronously (InvocationType=Event) so the route returns immediately
while Demo Lab metrics update live. They send requests through the same HTTP API (test routes) that received
this request. Locally without STUDENT_FUNCTION, the virtual-student handler runs in background threads.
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
PARTS = 20  # matches lab-student reserved concurrency
START_DELAY = 2  # seconds: gives Lambdas time to start so all 20 fire together like registration opening time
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
    run = "V" + uuid.uuid4().hex[:6]  # fresh virtual student ID prefix per run so reruns do not hit "duplicate"
    courses = min(20, max(1, n // 100))  # each 50-seat class receives roughly 100+ students
    at = time.time() + START_DELAY
    for part in range(PARTS):
        start({"stage": stage, "url": api_url(event), "run": run, "students": n, "courses": courses,
               "part": part, "parts": PARTS, "start": at})
    return response(202, {"stage": stage, "students": n, "lambdas": PARTS})
