import uuid

import pytest
import requests

from helpers import TEST_KEY, open_course, wait_result


def body(course):
    return {"requestId": str(uuid.uuid4()), "studentId": "S" + uuid.uuid4().hex[:8], "courseId": course}


@pytest.mark.parametrize("stage", ["stage1", "stage2", "stage3"])
@pytest.mark.parametrize("key", [None, "sai-ma"])
def test_test_route_without_correct_key_is_rejected(base_url, stage, key):
    headers = {"x-test-key": key} if key else {}
    r = requests.post(f"{base_url}/test/{stage}/register", json=body("C01"), headers=headers)
    assert r.status_code == 403


@pytest.mark.parametrize("stage", ["stage1", "stage2"])
def test_test_route_registers_stage1_and_stage2(base_url, stage):
    r = requests.post(f"{base_url}/test/{stage}/register", json=body("C01"), headers={"x-test-key": TEST_KEY})
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_test_route_registers_stage3(base_url):
    b = body(open_course(base_url))
    r = requests.post(f"{base_url}/test/stage3/register", json=b, headers={"x-test-key": TEST_KEY})
    assert r.status_code == 202
    assert wait_result(base_url, b["requestId"]) == "ok"
    r = requests.post(f"{base_url}/test/stage3/register", json={**b, "requestId": str(uuid.uuid4())},
                      headers={"x-test-key": TEST_KEY})
    assert wait_result(base_url, r.json()["requestId"]) == "duplicate"
