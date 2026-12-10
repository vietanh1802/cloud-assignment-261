"""Registration round: Config item(key="round", status open|closed, openedAt). Missing item = open."""

import os
import time

from common.aws import CONFIG, ddb, now

KEY = {"key": {"S": "round"}}
CACHE_SECONDS = float(os.environ.get("ROUND_CACHE_SECONDS", "5"))
_cached = (0, None)  # (expires_at, round)


def get_round():
    item = ddb.get_item(TableName=CONFIG, Key=KEY, ConsistentRead=True).get("Item", {})
    return {"status": item.get("status", {}).get("S", "open"), "openedAt": item.get("openedAt", {}).get("S")}


def set_round(status):
    names, values = {"#s": "status"}, {":s": {"S": status}}
    expr = "SET #s = :s"
    if status == "open":
        expr += ", openedAt = :t"
        values[":t"] = {"S": now()}
    ddb.update_item(TableName=CONFIG, Key=KEY, UpdateExpression=expr,
                    ExpressionAttributeNames=names, ExpressionAttributeValues=values)
    return get_round()


def cached_round():
    """Receiver reads the flag at most every CACHE_SECONDS seconds, so closing a round takes effect within that window."""
    global _cached
    if time.time() >= _cached[0]:
        _cached = (time.time() + CACHE_SECONDS, get_round())
    return _cached[1]
