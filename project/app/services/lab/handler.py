"""Demo Lab (chỉ admin): GET /lab/state?stage=, POST /lab/reset {stage}, GET /lab/compare."""

from common.api import FORBIDDEN, BadRequest, fields, is_admin, response
from lab.data import STAGES, compare, reset, state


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
            raise BadRequest("stage phải là stage1, stage2 hoặc stage3")
    except BadRequest as e:
        return response(400, {"error": "BAD_REQUEST", "message": str(e)})
    if post:
        reset(stage)
        return response(200, {"stage": stage, "status": "reset"})
    return response(200, state(stage))
