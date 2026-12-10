import time
import uuid

import requests

from helpers import (TEST_KEY, failed_requests, headers_of, my_registrations, open_course, register, remaining,
                     send_to_dlq, wait_result)


def test_student_cannot_see_or_redrive_failed(base_url, student):
    assert requests.get(f"{base_url}/admin/failed", headers=student["headers"]).status_code == 403
    assert requests.post(f"{base_url}/admin/failed/redrive", headers=student["headers"]).status_code == 403


def test_failing_needs_test_key(base_url, student):
    r = requests.post(f"{base_url}/test/stage3/failed", headers={"x-test-key": TEST_KEY + "x"},
                      json={"requestId": "r", "studentId": student["id"], "courseId": "C01"})
    assert r.status_code == 403


def test_failed_request_is_listed(base_url):
    # Random student ID: this message stays in the DLQ and will be processed together by the subsequent redrive test
    sid, course = "S" + uuid.uuid4().hex[:8], open_course(base_url)
    rid = send_to_dlq(base_url, sid, course)
    item = failed_requests(base_url)[rid]
    assert item["studentId"] == sid and item["courseId"] == course
    assert item["receiveCount"] >= 1



def redrive(base_url):
    r = requests.post(f"{base_url}/admin/failed/redrive", headers=headers_of("admin"))
    assert r.status_code == 200, r.text
    return r.json()["moved"]


def test_redrive_processes_request_and_student_sees_result(base_url, student):
    course = open_course(base_url)
    rid = send_to_dlq(base_url, student["id"], course)
    assert redrive(base_url) >= 1
    assert rid not in failed_requests(base_url)
    assert wait_result(base_url, rid) == "ok"
    r = requests.get(f"{base_url}/status/{rid}", headers=student["headers"])
    assert r.json()["status"] == "ok"
    assert course in my_registrations(base_url, student["id"])


def test_redrive_does_not_register_twice(base_url, student):
    course = open_course(base_url)
    rid = register(base_url, student["id"], course)
    assert wait_result(base_url, rid) == "ok"
    before = remaining(base_url, course)
    send_to_dlq(base_url, student["id"], course, rid)
    send_to_dlq(base_url, student["id"], course, rid)
    redrive(base_url)
    deadline = time.time() + 5
    while rid in failed_requests(base_url) and time.time() < deadline:
        time.sleep(0.3)
    time.sleep(3)  # wait for the worker to process the 2 duplicate messages
    assert remaining(base_url, course) == before
    assert requests.get(f"{base_url}/status/{rid}", headers=student["headers"]).json()["status"] == "ok"
