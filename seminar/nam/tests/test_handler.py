import json
import os
from types import SimpleNamespace

os.environ.setdefault("TABLE_NAME", "test")
os.environ.setdefault("AWS_DEFAULT_REGION", "us-east-1")

import pytest

import handler

EVENT = {"itemId": "demo-001"}
CTX = SimpleNamespace(aws_request_id="req-1")
FIELDS = {"timestamp", "requestId", "traceId", "status", "latency_ms", "error_type", "message"}


class FakeTable:
    def __init__(self):
        self.items = {}

    def put_item(self, Item):
        self.items[Item["itemId"]] = Item

    def get_item(self, Key):
        return {"Item": self.items.get(Key["itemId"])}


@pytest.fixture
def table(monkeypatch):
    t = FakeTable()
    monkeypatch.setattr(handler, "table", t)
    monkeypatch.delenv("ERROR_RATE", raising=False)
    monkeypatch.delenv("LATENCY_MS", raising=False)
    return t


def last_log(capsys):
    return json.loads(capsys.readouterr().out.strip().splitlines()[-1])


def test_normal(table, capsys):
    handler.handler(EVENT, CTX)
    log = last_log(capsys)
    assert set(log) == FIELDS
    assert log["status"] == "ok"
    assert "demo-001" in table.items


def test_error(table, capsys, monkeypatch):
    monkeypatch.setenv("ERROR_RATE", "1")
    with pytest.raises(RuntimeError):
        handler.handler(EVENT, CTX)
    log = last_log(capsys)
    assert log["status"] == "error"
    assert log["error_type"] == "RuntimeError"
    assert table.items == {}


def test_slow(table, capsys, monkeypatch):
    monkeypatch.setenv("LATENCY_MS", "300")
    handler.handler(EVENT, CTX)
    assert last_log(capsys)["latency_ms"] >= 300
