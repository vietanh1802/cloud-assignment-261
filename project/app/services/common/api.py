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
    c = event.get("requestContext", {}).get("authorizer", {}).get("jwt", {}).get("claims")
    return c if c is not None else unverified_claims(event)


def unverified_claims(event):
    """Tạm thời khi route chưa gắn JWT authorizer: đọc payload token mà không kiểm chữ ký.
    Web tự sinh token cho MSSV ngẫu nhiên. Có đăng nhập Cognito thì bỏ hàm này."""
    try:
        payload = (event.get("headers") or {}).get("authorization", "").split()[1].split(".")[1]
        return json.loads(base64.urlsafe_b64decode(payload + "=" * (-len(payload) % 4)))
    except (IndexError, ValueError):
        return {}


def student_id(event):
    """MSSV lấy từ token (claim username), không lấy từ body."""
    c = claims(event)
    return c.get("cognito:username") or c.get("username")
