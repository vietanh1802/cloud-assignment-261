import uuid

import requests

from helpers import new_student, open_course, register, wait_result


def test_register_without_login_is_rejected(base_url):
    r = requests.post(f"{base_url}/register", json={"requestId": str(uuid.uuid4()), "courseId": "C01"})
    assert r.status_code == 401
    r = requests.get(f"{base_url}/courses")
    assert r.status_code == 401


def test_student_id_in_body_cannot_impersonate(base_url, student):
    victim = new_student(1)
    course = open_course(base_url)
    r = requests.post(f"{base_url}/register", headers=student["headers"],
                      json={"requestId": str(uuid.uuid4()), "studentId": victim, "courseId": course})
    assert wait_result(base_url, r.json()["requestId"]) == "ok"
    assert wait_result(base_url, register(base_url, student["id"], course)) == "duplicate"
    assert wait_result(base_url, register(base_url, victim, course)) == "ok"
