"""Đọc request của HTTP API (payload 2.0) và trả JSON."""

import base64
import json


class BadRequest(Exception):
    pass


def response(code, body):
    return {"statusCode": code, "headers": {"Content-Type": "application/json"}, "body": json.dumps(body)}


def fields(event, *names):
    raw = event.get("body") or "{}"
    if event.get("isBase64Encoded"):
        raw = base64.b64decode(raw).decode()
    try:
        body = json.loads(raw)
    except ValueError:
        raise BadRequest("body không phải JSON")
    values = [body.get(k) if isinstance(body, dict) else None for k in names]
    if not all(isinstance(v, str) and v for v in values):
        raise BadRequest("cần " + ", ".join(names))
    return values


def claims(event):
    return event.get("requestContext", {}).get("authorizer", {}).get("jwt", {}).get("claims", {})


def student_id(event):
    """MSSV lấy từ token (claim username), không lấy từ body."""
    c = claims(event)
    return c.get("cognito:username") or c.get("username")
