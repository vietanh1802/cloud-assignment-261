"""Admin: GET /admin/round xem đợt đăng ký, PUT /admin/round {status: open|closed} mở hoặc đóng."""

from common.api import FORBIDDEN, BadRequest, fields, is_admin, response
from common.round import get_round, set_round


def handler(event, context):
    if not is_admin(event):
        return FORBIDDEN
    if not event.get("routeKey", "").startswith("PUT"):
        return response(200, get_round())
    try:
        (status,) = fields(event, "status")
        if status not in ("open", "closed"):
            raise BadRequest("status phải là open hoặc closed")
    except BadRequest as e:
        return response(400, {"error": "BAD_REQUEST", "message": str(e)})
    return response(200, set_round(status))
