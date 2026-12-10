"""Gọi API Stage 3 (dùng chung cho test API và Playwright).

Ở máy: token giả (JWT không ký), mã kiểm thử "local".
Trên AWS: đặt CLIENT_ID (app client Cognito) để lấy token thật của tài khoản demo, TEST_KEY = mã kiểm thử.
"""

import base64
import functools
import json
import os
import re
import time
import uuid
from concurrent.futures import ThreadPoolExecutor

import requests
from playwright.sync_api import expect

TEST_KEY = os.environ.get("TEST_KEY", "local")
CLIENT_ID = os.environ.get("CLIENT_ID")
# Giống infra/auth.py
DEMO_USERS = {"sv001": "Demo@2026", "sv002": "Demo@2026", "sv003": "Demo@2026", "admin": "Admin@2026"}


def fake_token(username, groups=()):
    """Token giả cho server ở máy: JWT không ký, server chỉ đọc claims."""
    enc = lambda d: base64.urlsafe_b64encode(json.dumps(d).encode()).rstrip(b"=").decode()
    claims = {"sub": username, "cognito:username": username, "cognito:groups": list(groups)}
    return f"{enc({'alg': 'none'})}.{enc(claims)}."


@functools.lru_cache
def token_of(username):
    if not CLIENT_ID:
        return fake_token(username, ["admin"] if username == "admin" else [])
    import boto3
    r = boto3.client("cognito-idp", region_name="us-east-1").initiate_auth(
        ClientId=CLIENT_ID, AuthFlow="USER_PASSWORD_AUTH",
        AuthParameters={"USERNAME": username, "PASSWORD": DEMO_USERS[username]})
    return r["AuthenticationResult"]["IdToken"]


def new_student(i=0):
    """Ở máy: MSSV ngẫu nhiên. Trên AWS chỉ có tài khoản demo sv001..sv003."""
    return f"sv00{i + 1}" if CLIENT_ID else "S" + uuid.uuid4().hex[:8]


def headers_of(sid):
    return {"Authorization": "Bearer " + token_of(sid)}


def register(base_url, sid, course_id, request_id=None):
    """Đăng ký qua route sinh viên (studentId lấy từ token)."""
    request_id = request_id or str(uuid.uuid4())
    r = requests.post(f"{base_url}/register", json={"requestId": request_id, "courseId": course_id},
                      headers=headers_of(sid))
    assert r.status_code == 202, r.text
    return request_id


def register_by_key(base_url, sid, course_id, stage="stage3", request_id=None):
    """Đăng ký qua route kiểm thử: studentId tuỳ ý, dùng để tạo tải hoặc lấp đầy lớp."""
    request_id = request_id or str(uuid.uuid4())
    r = requests.post(f"{base_url}/test/{stage}/register", headers={"x-test-key": TEST_KEY},
                      json={"requestId": request_id, "studentId": sid, "courseId": course_id})
    assert r.status_code in (200, 202), r.text
    return request_id


def my_registrations(base_url, sid):
    r = requests.get(f"{base_url}/me/registrations", headers=headers_of(sid))
    assert r.status_code == 200, r.text
    return {x["courseId"]: x for x in r.json()["registrations"]}


def cancel(base_url, sid, course_id):
    return requests.delete(f"{base_url}/me/registrations/{course_id}", headers=headers_of(sid))


def clean_demo_students(base_url):
    """Trên AWS chỉ có sv001..sv003: huỷ hết đăng ký cũ để chạy lại không gặp "duplicate"."""
    for sid in DEMO_USERS:
        if sid != "admin":
            for course_id in my_registrations(base_url, sid):
                cancel(base_url, sid, course_id)


def wait_result(base_url, request_id, timeout=30):
    deadline = time.time() + timeout
    while time.time() < deadline:
        r = requests.get(f"{base_url}/test/stage3/status/{request_id}")
        if r.status_code == 200 and r.json()["status"] != "processing":
            return r.json()["status"]
        time.sleep(0.3)
    return "processing"


def set_round(base_url, status):
    r = requests.put(f"{base_url}/admin/round", json={"status": status}, headers=headers_of("admin"))
    assert r.status_code == 200, r.text


def round_seen_by_receiver(base_url):
    """Hỏi receiver bằng lớp không tồn tại (không ghi gì): đợt đóng -> ROUND_CLOSED, đợt mở -> UNKNOWN_COURSE."""
    r = requests.post(f"{base_url}/register", json={"requestId": str(uuid.uuid4()), "courseId": "NONE"},
                      headers=headers_of(new_student()))
    return "closed" if r.json().get("error") == "ROUND_CLOSED" else "open"


def wait_round(base_url, status, timeout=8):
    """Receiver cache cờ round tối đa 5 s: chờ tới khi receiver thấy trạng thái mới."""
    deadline = time.time() + timeout
    while round_seen_by_receiver(base_url) != status:
        assert time.time() < deadline, f"receiver chưa thấy đợt {status} sau {timeout} s"
        time.sleep(0.3)


def courses(base_url, stage="stage3"):
    return {c["courseId"]: c for c in requests.get(f"{base_url}/test/{stage}/courses").json()["courses"]}


def remaining(base_url, course_id):
    return courses(base_url)[course_id]["remaining"]


def open_course(base_url, exclude=("C20",)):
    """Lớp còn nhiều chỗ nhất: chạy lại nhiều lần trên AWS vẫn không gặp lớp đầy."""
    return max((c for c in courses(base_url).values() if c["courseId"] not in exclude),
               key=lambda c: c["remaining"])["courseId"]


def fill(base_url, course_id):
    """Đăng ký đủ số chỗ còn lại của lớp bằng sinh viên ngẫu nhiên (route kiểm thử)."""
    def one(_):
        return wait_result(base_url, register_by_key(base_url, "S" + uuid.uuid4().hex[:8], course_id))
    with ThreadPoolExecutor(10) as pool:
        return list(pool.map(one, range(remaining(base_url, course_id))))


def enter_round(page):
    """Click the HK_262 round button on the landing round-selection view."""
    btn = page.get_by_test_id("round-HK_262")
    if btn.is_visible():
        btn.click()
    expect(page.get_by_test_id("registration-workspace")).to_be_visible()


def login(page, web_url, user=None, enter=True):
    """Đăng nhập trên web. Ở máy: trang giả lập, MSSV ngẫu nhiên. Trên AWS: Hosted UI, tài khoản demo."""
    user = user or new_student()
    page.goto(web_url)
    if CLIENT_ID:
        page.locator("input[name=username]:visible").fill(user)
        page.locator("input[name=password]:visible").fill(DEMO_USERS[user])
        page.locator("input[name=signInSubmitButton]:visible").click()
    else:
        page.get_by_test_id("login-username").fill(user)
        page.get_by_test_id("login-submit").click()
    expect(page.get_by_test_id("student-id")).to_have_text(user)
    if enter:
        enter_round(page)
    return user


def expect_login_page(page):
    if CLIENT_ID:
        expect(page).to_have_url(re.compile(r"amazoncognito\.com"))
    else:
        expect(page.get_by_test_id("login-submit")).to_be_visible()


def new_course_id():
    """Chỉ chữ số sau "T": không trùng từ khoá tìm kiếm của test khác (vd "c1")."""
    return f"T{uuid.uuid4().int % 10 ** 6:06d}"


def new_course(base_url, capacity=3):
    """Admin thêm lớp mã ngẫu nhiên (không sửa C01–C20 vì test khác giả định sĩ số 50)."""
    cid = new_course_id()
    r = requests.post(f"{base_url}/admin/courses", headers=headers_of("admin"), json={
        "courseId": cid, "name": "Extra class " + cid, "instructor": "Test Instructor", "schedule": "Sat, periods 1-3",
        "capacity": capacity})
    assert r.status_code == 201, r.text
    return cid


def send_to_dlq(base_url, sid, course_id, request_id=None):
    """Tạo yêu cầu lỗi có chủ đích: message vào thẳng DLQ như đã xử lý thất bại 5 lần."""
    request_id = request_id or str(uuid.uuid4())
    r = requests.post(f"{base_url}/test/stage3/failed", headers={"x-test-key": TEST_KEY},
                      json={"requestId": request_id, "studentId": sid, "courseId": course_id})
    assert r.status_code == 202, r.text
    return request_id


def failed_requests(base_url):
    r = requests.get(f"{base_url}/admin/failed", headers=headers_of("admin"))
    assert r.status_code == 200, r.text
    return {x["requestId"]: x for x in r.json()["failed"]}


def lab_state(base_url, stage):
    r = requests.get(f"{base_url}/lab/state?stage={stage}", headers=headers_of("admin"))
    assert r.status_code == 200, r.text
    return r.json()


def lab_reset(base_url, stage, timeout=300):
    """Reset chạy nền (bảng có thể có hàng nghìn bản ghi): chờ tới khi xong."""
    r = requests.post(f"{base_url}/lab/reset", json={"stage": stage}, headers=headers_of("admin"))
    assert r.status_code == 202 and r.json()["status"] == "resetting", r.text
    deadline = time.time() + timeout
    while (s := lab_state(base_url, stage))["resetting"]:
        assert time.time() < deadline, s
        time.sleep(1)
    return s


def lab_wait(base_url, stage, students, timeout=60):
    """Chờ mô phỏng xong: mọi sinh viên ảo có kết quả (Stage 3: hàng đợi rút hết)."""
    deadline = time.time() + timeout
    while True:
        s = lab_state(base_url, stage)
        if s["students"] == students and not s["queue"] and s["registered"] + s["rejected"] + s["failed"] >= students:
            return s
        assert time.time() < deadline, s
        time.sleep(1)
