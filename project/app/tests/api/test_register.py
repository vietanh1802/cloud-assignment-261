import time
import uuid

import requests


def wait_result(base_url, request_id, timeout=15):
    deadline = time.time() + timeout
    while time.time() < deadline:
        r = requests.get(f"{base_url}/status/{request_id}")
        if r.status_code == 200 and r.json()["status"] != "processing":
            return r.json()["status"]
        time.sleep(0.3)
    return "processing"


def test_stage3_register_is_accepted_then_registered(base_url, student):
    request_id = str(uuid.uuid4())
    r = requests.post(f"{base_url}/register", json={"requestId": request_id, "courseId": "C01"},
                      headers=student["headers"])
    assert r.status_code == 202
    assert r.json() == {"requestId": request_id, "status": "processing"}
    assert wait_result(base_url, request_id) == "ok"
