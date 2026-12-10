import uuid

import requests

from helpers import fill, open_course, register, remaining, wait_result


def test_stage3_register_is_accepted_then_registered(base_url, student):
    request_id = str(uuid.uuid4())
    r = requests.post(f"{base_url}/register", json={"requestId": request_id, "courseId": "C01"},
                      headers=student["headers"])
    assert r.status_code == 202
    assert r.json() == {"requestId": request_id, "status": "processing"}
    assert wait_result(base_url, request_id) == "ok"


def test_register_when_course_full_is_rejected(base_url, student):
    assert set(fill(base_url, "C20")) <= {"ok"}
    assert remaining(base_url, "C20") == 0
    assert wait_result(base_url, register(base_url, student["id"], "C20")) == "full"


def test_same_request_id_twice_registers_once(base_url, student):
    course = open_course(base_url)
    before = remaining(base_url, course)
    request_id = str(uuid.uuid4())
    register(base_url, student["id"], course, request_id)
    register(base_url, student["id"], course, request_id)
    assert wait_result(base_url, request_id) == "ok"
    assert register(base_url, student["id"], course, request_id) == request_id
    assert remaining(base_url, course) == before - 1


def test_same_course_again_is_rejected_as_duplicate(base_url, student):
    course = open_course(base_url)
    assert wait_result(base_url, register(base_url, student["id"], course)) == "ok"
    assert wait_result(base_url, register(base_url, student["id"], course)) == "duplicate"
