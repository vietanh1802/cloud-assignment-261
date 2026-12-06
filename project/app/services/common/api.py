"""Đọc request của HTTP API (payload 2.0) và trả JSON."""

import base64
import hmac
import json
import os

TEST_KEY = os.environ.get("TEST_KEY", "")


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
        raise BadRequest("body is not valid JSON")
    values = [body.get(k) if isinstance(body, dict) else None for k in names]
    if not all(isinstance(v, str) and v for v in values):
        raise BadRequest("required: " + ", ".join(names))
    return values


def claims(event):
    """Claims của token, do JWT authorizer (Cognito) của API Gateway đã kiểm chữ ký."""
    return event.get("requestContext", {}).get("authorizer", {}).get("jwt", {}).get("claims") or {}


def student_id(event):
    """MSSV lấy từ token (claim username), không lấy từ body."""
    c = claims(event)
    return c.get("cognito:username") or c.get("username")


def is_admin(event):
    """Trên AWS cognito:groups là chuỗi "[admin sv]", ở máy là list."""
    groups = claims(event).get("cognito:groups") or []
    if isinstance(groups, str):
        groups = groups.strip("[]").replace(",", " ").split()
    return "admin" in groups


def has_test_key(event):
    """Route kiểm thử: header x-test-key phải đúng mã bí mật (env TEST_KEY)."""
    given = (event.get("headers") or {}).get("x-test-key", "")
    return bool(TEST_KEY) and hmac.compare_digest(given.encode(), TEST_KEY.encode())


FORBIDDEN = response(403, {"error": "FORBIDDEN"})
