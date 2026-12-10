"""Stage 3 API helpers (shared by API and Playwright tests).

Local: fake token (unsigned JWT), test key "local".
AWS: set CLIENT_ID (Cognito app client) to fetch real tokens for demo accounts, and TEST_KEY for the test key.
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
# Same as infra/auth.py
DEMO_USERS = {"sv001": "Demo@2026", "sv002": "Demo@2026", "sv003": "Demo@2026", "admin": "Admin@2026"}


def fake_token(username, groups=()):
    """Fake token for the local server: unsigned JWT whose claims the server reads directly."""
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
    """Local: random student ID. On AWS, only demo accounts sv001..sv003 exist."""
    return f"sv00{i + 1}" if CLIENT_ID else "S" + uuid.uuid4().hex[:8]


def headers_of(sid):
    return {"Authorization": "Bearer " + token_of(sid)}


def register(base_url, sid, course_id, request_id=None):
    """Register via the student route (studentId is taken from the token)."""
    request_id = request_id or str(uuid.uuid4())
    r = requests.post(f"{base_url}/register", json={"requestId": request_id, "courseId": course_id},
                      headers=headers_of(sid))
    assert r.status_code == 202, r.text
    return request_id


def register_by_key(base_url, sid, course_id, stage="stage3", request_id=None):
    """Register via the test route: arbitrary studentId, used to generate load or fill a class."""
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
    """On AWS only sv001..sv003 exist: cancel existing registrations so reruns do not hit "duplicate"."""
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
    """Probe receiver with a nonexistent course (writes nothing): closed round -> ROUND_CLOSED, open round -> UNKNOWN_COURSE."""
    r = requests.post(f"{base_url}/register", json={"requestId": str(uuid.uuid4()), "courseId": "NONE"},
                      headers=headers_of(new_student()))
    return "closed" if r.json().get("error") == "ROUND_CLOSED" else "open"


def wait_round(base_url, status, timeout=8):
    """Receiver caches the round flag for up to 5 s: wait until it sees the new status."""
    deadline = time.time() + timeout
    while round_seen_by_receiver(base_url) != status:
        assert time.time() < deadline, f"receiver did not observe round status {status} within {timeout} s"
        time.sleep(0.3)


def courses(base_url, stage="stage3"):
    return {c["courseId"]: c for c in requests.get(f"{base_url}/test/{stage}/courses").json()["courses"]}


def remaining(base_url, course_id):
    return courses(base_url)[course_id]["remaining"]


def open_course(base_url, exclude=("C20",)):
    """Course with the most remaining seats so repeated runs on AWS do not hit a full class."""
    return max((c for c in courses(base_url).values() if c["courseId"] not in exclude),
               key=lambda c: c["remaining"])["courseId"]


def fill(base_url, course_id):
    """Fill all remaining seats in the course using random students (via the test route)."""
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
    """Sign in via the web UI. Local: mock login page with random student ID. AWS: Hosted UI with demo accounts."""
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
    """Digits only after "T" so it never matches search keywords in other tests (e.g. "c1")."""
    return f"T{uuid.uuid4().int % 10 ** 6:06d}"


def new_course(base_url, capacity=3):
    """Admin adds a course with a random ID (leaves C01-C20 untouched since other tests assume capacity 50)."""
    cid = new_course_id()
    r = requests.post(f"{base_url}/admin/courses", headers=headers_of("admin"), json={
        "courseId": cid, "name": "Extra class " + cid, "instructor": "Test Instructor", "schedule": "Sat, periods 1-3",
        "capacity": capacity})
    assert r.status_code == 201, r.text
    return cid


def send_to_dlq(base_url, sid, course_id, request_id=None):
    """Create an intentionally failed request: message goes straight to the DLQ as if it failed 5 times."""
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
    """Reset runs in the background (tables may hold thousands of items): wait until finished."""
    r = requests.post(f"{base_url}/lab/reset", json={"stage": stage}, headers=headers_of("admin"))
    assert r.status_code == 202 and r.json()["status"] == "resetting", r.text
    deadline = time.time() + timeout
    while (s := lab_state(base_url, stage))["resetting"]:
        assert time.time() < deadline, s
        time.sleep(1)
    return s


def lab_wait(base_url, stage, students, timeout=60):
    """Wait for simulation to finish: every virtual student has a result (Stage 3: queue drained)."""
    deadline = time.time() + timeout
    while True:
        s = lab_state(base_url, stage)
        if s["students"] == students and not s["queue"] and s["registered"] + s["rejected"] + s["failed"] >= students:
            return s
        assert time.time() < deadline, s
        time.sleep(1)
