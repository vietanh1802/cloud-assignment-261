"""Parse HTTP API (payload format 2.0) requests and return JSON responses."""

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
    """Token claims, already signature-verified by API Gateway's JWT authorizer (Cognito)."""
    return event.get("requestContext", {}).get("authorizer", {}).get("jwt", {}).get("claims") or {}


def student_id(event):
    """Student ID extracted from token (username claim), never from the request body."""
    c = claims(event)
    return c.get("cognito:username") or c.get("username")


def is_admin(event):
    """On AWS cognito:groups is a string "[admin sv]", while locally it is a list."""
    groups = claims(event).get("cognito:groups") or []
    if isinstance(groups, str):
        groups = groups.strip("[]").replace(",", " ").split()
    return "admin" in groups


def has_test_key(event):
    """Test routes: x-test-key header must match the secret key (TEST_KEY env var)."""
    given = (event.get("headers") or {}).get("x-test-key", "")
    return bool(TEST_KEY) and hmac.compare_digest(given.encode(), TEST_KEY.encode())


FORBIDDEN = response(403, {"error": "FORBIDDEN"})
