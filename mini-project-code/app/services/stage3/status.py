"""Stage 3: GET /status/{requestId} returns processing status (processing | ok | full | duplicate)."""

from common.api import response
from common.aws import REQUESTS, ddb


def handler(event, context):
    request_id = (event.get("pathParameters") or {}).get("requestId", "")
    item = ddb.get_item(TableName=REQUESTS, Key={"requestId": {"S": request_id}}).get("Item")
    if not item:
        return response(404, {"error": "NOT_FOUND"})
    return response(200, {"requestId": request_id, "status": item["status"]["S"]})
