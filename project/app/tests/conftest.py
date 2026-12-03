import base64
import json
import os
import socket
import subprocess
import sys
import time
import uuid
from pathlib import Path

import pytest
import requests

APP = Path(__file__).resolve().parents[1]


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.fixture(scope="session")
def local_server():
    """BASE_URL/WEB_URL có sẵn thì dùng (link AWS); không thì bật server ở máy."""
    if os.environ.get("BASE_URL"):
        yield os.environ["BASE_URL"].rstrip("/"), os.environ.get("WEB_URL", "").rstrip("/")
        return
    api_port, web_port = free_port(), free_port()
    proc = subprocess.Popen([sys.executable, str(APP / "local" / "server.py"),
                             "--port", str(api_port), "--web-port", str(web_port)])
    base = f"http://127.0.0.1:{api_port}"
    deadline = time.time() + 30
    while True:
        try:
            requests.get(base + "/courses", timeout=1)
            break
        except requests.ConnectionError:
            if proc.poll() is not None or time.time() > deadline:
                proc.kill()
                raise RuntimeError("server ở máy không khởi động được")
            time.sleep(0.2)
    yield base, f"http://127.0.0.1:{web_port}"
    proc.terminate()
    proc.wait(10)


@pytest.fixture(scope="session")
def base_url(local_server):
    return local_server[0]


@pytest.fixture(scope="session")
def web_url(local_server):
    return local_server[1]


def fake_token(username, groups=()):
    """Token giả cho server ở máy: JWT không ký, server chỉ đọc claims."""
    enc = lambda d: base64.urlsafe_b64encode(json.dumps(d).encode()).rstrip(b"=").decode()
    claims = {"sub": username, "cognito:username": username, "cognito:groups": list(groups)}
    return f"{enc({'alg': 'none'})}.{enc(claims)}."


@pytest.fixture
def student():
    sid = "S" + uuid.uuid4().hex[:8]
    return {"id": sid, "headers": {"Authorization": "Bearer " + fake_token(sid)}}
