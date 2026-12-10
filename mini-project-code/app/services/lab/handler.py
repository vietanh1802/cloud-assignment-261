"""Demo Lab (admin-only): GET /lab/state?stage=, POST /lab/reset {stage}, GET /lab/compare.

Resetting after a 5,000-student burst requires deleting thousands of items on a 25 WCU table, which exceeds
the 30 s HTTP API timeout; therefore the route marks the stage as "resetting", delegates to the lab-reset
Lambda in the background (or a thread locally), and returns 202.
"""

import json
import os
import threading

import boto3

from common.api import FORBIDDEN, BadRequest, fields, is_admin, response
from lab.data import STAGES, compare, mark_resetting, reset, state

RESET_FUNCTION = os.environ.get("RESET_FUNCTION")


def reset_handler(event, context):
    reset(event["stage"])


def handler(event, context):
    if not is_admin(event):
        return FORBIDDEN
    route = event.get("routeKey", "")
    if route.endswith("/lab/compare"):
        return response(200, {"stages": compare()})
    post = route.startswith("POST")
    try:
        if post:
            (stage,) = fields(event, "stage")
        else:
            stage = (event.get("queryStringParameters") or {}).get("stage")
        if stage not in STAGES:
            raise BadRequest("stage must be stage1, stage2 or stage3")
    except BadRequest as e:
        return response(400, {"error": "BAD_REQUEST", "message": str(e)})
    if post:
        mark_resetting(stage)
        if RESET_FUNCTION:
            boto3.client("lambda").invoke(FunctionName=RESET_FUNCTION, InvocationType="Event",
                                          Payload=json.dumps({"stage": stage}))
        else:
            threading.Thread(target=reset, args=(stage,), daemon=True).start()
        return response(202, {"stage": stage, "status": "resetting"})
    return response(200, state(stage))
