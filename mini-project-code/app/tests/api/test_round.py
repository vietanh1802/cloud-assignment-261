import time
import uuid

import pytest
import requests

from helpers import headers_of, open_course, register, register_by_key, set_round, wait_result, wait_round


@pytest.fixture
def closed_round(base_url, reopen_round):
    set_round(base_url, "open")
    set_round(base_url, "closed")


def test_student_cannot_read_or_change_round(base_url, student):
    assert requests.get(f"{base_url}/admin/round", headers=student["headers"]).status_code == 403
    r = requests.put(f"{base_url}/admin/round", json={"status": "closed"}, headers=student["headers"])
    assert r.status_code == 403


def test_admin_closes_and_opens_round(base_url, closed_round):
    admin = headers_of("admin")
    assert requests.get(f"{base_url}/admin/round", headers=admin).json()["status"] == "closed"
    r = requests.put(f"{base_url}/admin/round", json={"status": "open"}, headers=admin)
    assert r.status_code == 200
    assert r.json()["status"] == "open" and r.json()["openedAt"]
    assert requests.get(f"{base_url}/admin/round", headers=admin).json() == r.json()


def test_round_status_must_be_open_or_closed(base_url):
    r = requests.put(f"{base_url}/admin/round", json={"status": "paused"}, headers=headers_of("admin"))
    assert r.status_code == 400


def test_closing_round_rejects_registration_within_5_seconds(base_url, student, closed_round):
    course = open_course(base_url)
    start = time.time()
    while True:
        r = requests.post(f"{base_url}/register", json={"requestId": str(uuid.uuid4()), "courseId": course},
                          headers=student["headers"])
        if r.status_code != 202:
            break
        assert time.time() - start < 6, "closing the round did not take effect within 5 s"
        time.sleep(0.3)
    assert r.status_code == 409
    assert r.json()["error"] == "ROUND_CLOSED"
    assert "closed" in r.json()["message"]


def test_test_route_ignores_round(base_url, closed_round):
    wait_round(base_url, "closed")
    sid = "S" + uuid.uuid4().hex[:8]
    assert wait_result(base_url, register_by_key(base_url, sid, open_course(base_url))) == "ok"


def test_reopened_round_accepts_registration(base_url, student, closed_round):
    wait_round(base_url, "closed")
    set_round(base_url, "open")
    wait_round(base_url, "open")
    assert wait_result(base_url, register(base_url, student["id"], open_course(base_url))) == "ok"
