"""Gọi API Stage 3 như sinh viên (dùng chung cho test API và Playwright)."""

import base64
import json
import time
import uuid
from concurrent.futures import ThreadPoolExecutor

import requests


def fake_token(username, groups=()):
    """Token giả cho server ở máy: JWT không ký, server chỉ đọc claims."""
    enc = lambda d: base64.urlsafe_b64encode(json.dumps(d).encode()).rstrip(b"=").decode()
    claims = {"sub": username, "cognito:username": username, "cognito:groups": list(groups)}
    return f"{enc({'alg': 'none'})}.{enc(claims)}."


def headers_of(sid):
    return {"Authorization": "Bearer " + fake_token(sid)}


def register(base_url, sid, course_id, request_id=None):
    request_id = request_id or str(uuid.uuid4())
    r = requests.post(f"{base_url}/register", json={"requestId": request_id, "courseId": course_id},
                      headers=headers_of(sid))
    assert r.status_code == 202, r.text
    return request_id


def wait_result(base_url, request_id, timeout=30):
    deadline = time.time() + timeout
    while time.time() < deadline:
        r = requests.get(f"{base_url}/status/{request_id}")
        if r.status_code == 200 and r.json()["status"] != "processing":
            return r.json()["status"]
        time.sleep(0.3)
    return "processing"


def courses(base_url):
    return {c["courseId"]: c for c in requests.get(f"{base_url}/courses").json()["courses"]}


def remaining(base_url, course_id):
    return courses(base_url)[course_id]["remaining"]


def open_course(base_url, exclude=("C20",)):
    """Lớp còn nhiều chỗ nhất: chạy lại nhiều lần trên AWS vẫn không gặp lớp đầy."""
    return max((c for c in courses(base_url).values() if c["courseId"] not in exclude),
               key=lambda c: c["remaining"])["courseId"]


def fill(base_url, course_id):
    """Đăng ký đủ số chỗ còn lại của lớp bằng sinh viên ngẫu nhiên."""
    def one(_):
        return wait_result(base_url, register(base_url, "S" + uuid.uuid4().hex[:8], course_id))
    with ThreadPoolExecutor(10) as pool:
        return list(pool.map(one, range(remaining(base_url, course_id))))
