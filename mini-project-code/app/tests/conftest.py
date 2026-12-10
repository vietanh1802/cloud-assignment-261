import os
import socket
import subprocess
import sys
import time
from pathlib import Path

import pytest
import requests

from helpers import CLIENT_ID, clean_demo_students, headers_of, new_student, set_round, wait_round

APP = Path(__file__).resolve().parents[1]


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.fixture(scope="session")
def local_server():
    """Use BASE_URL/WEB_URL if provided (AWS URLs); otherwise start the local server."""
    if os.environ.get("BASE_URL"):
        yield os.environ["BASE_URL"].rstrip("/"), os.environ.get("WEB_URL", "").rstrip("/")
        return
    api_port, web_port = free_port(), free_port()
    proc = subprocess.Popen([sys.executable, str(APP / "local" / "server.py"),
                             "--port", str(api_port), "--web-port", str(web_port)],
                            env={"ROUND_CACHE_SECONDS": "1", **os.environ})
    base = f"http://127.0.0.1:{api_port}"
    deadline = time.time() + 30
    while True:
        try:
            requests.get(base + "/courses", timeout=1)
            break
        except requests.ConnectionError:
            if proc.poll() is not None or time.time() > deadline:
                proc.kill()
                raise RuntimeError("local server failed to start")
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


@pytest.fixture
def student():
    sid = new_student()
    return {"id": sid, "headers": headers_of(sid)}


@pytest.fixture
def reopen_round(base_url):
    """For tests that change the registration round: reopen it afterwards so other tests can register."""
    yield
    set_round(base_url, "open")
    wait_round(base_url, "open")


@pytest.fixture(autouse=True)
def clean_aws_students(request):
    if CLIENT_ID:
        clean_demo_students(request.getfixturevalue("base_url"))
