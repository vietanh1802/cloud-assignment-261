import time
import uuid
from concurrent.futures import ThreadPoolExecutor

import requests

from helpers import CLIENT_ID, courses, headers_of, open_course, register, register_by_key, send_to_dlq, wait_result


def monitor(base_url):
    r = requests.get(f"{base_url}/admin/monitor", headers=headers_of("admin"))
    assert r.status_code == 200, r.text
    return r.json()


def test_student_cannot_read_monitor(base_url, student):
    assert requests.get(f"{base_url}/admin/monitor", headers=student["headers"]).status_code == 403


def test_monitor_shows_fill_of_every_course(base_url):
    m = monitor(base_url)
    catalog = courses(base_url)
    assert {c["courseId"] for c in m["courses"]} == set(catalog)
    for c in m["courses"]:
        assert c["capacity"] == catalog[c["courseId"]]["capacity"]
        assert c["name"] == catalog[c["courseId"]].get("name", "")


def test_registration_shows_in_fill_and_totals(base_url, student):
    course = open_course(base_url)
    before = monitor(base_url)
    rid = register(base_url, student["id"], course)
    assert wait_result(base_url, rid) == "ok"
    assert wait_result(base_url, register(base_url, student["id"], course)) == "duplicate"
    after = monitor(base_url)
    fill = lambda m: next(c["registered"] for c in m["courses"] if c["courseId"] == course)
    assert fill(after) == fill(before) + 1
    assert after["registered"] >= before["registered"] + 1
    assert after["rejected"] >= before["rejected"] + 1
    assert after["overbooking"] == 0 and "failed" in after


def test_burst_fills_queue_then_drains_without_overbooking(base_url):
    sid, course = "S" + uuid.uuid4().hex[:8], open_course(base_url)
    n, threads = (2000, 40) if CLIENT_ID else (150, 10)  # on AWS the worker drains faster, so a larger burst is needed
    pool = ThreadPoolExecutor(threads)
    jobs = [pool.submit(register_by_key, base_url, sid, course) for _ in range(n)]
    seen_queue = seen_eta = False
    deadline = time.time() + 180
    while True:
        m = monitor(base_url)
        seen_queue = seen_queue or m["queue"] > 0
        seen_eta = seen_eta or (m["queue"] > 0 and m["eta"] is not None and m["rate"] > 0)
        if all(j.done() for j in jobs) and seen_queue and m["queue"] == 0:
            break
        assert time.time() < deadline, f"queue did not build up and drain back to 0: {m['queue']}"
        time.sleep(0.5)
    pool.shutdown()
    [j.result() for j in jobs]
    assert seen_eta
    assert m["eta"] == 0 and m["overbooking"] == 0
    assert next(c["registered"] for c in m["courses"] if c["courseId"] == course) <= 50


def test_request_in_dlq_counts_as_failed(base_url):
    before = monitor(base_url)["failed"]
    send_to_dlq(base_url, "S" + uuid.uuid4().hex[:8], open_course(base_url))
    deadline = time.time() + 30
    while monitor(base_url)["failed"] != before + 1:
        assert time.time() < deadline, "failed count did not increase after a message entered the DLQ"
        time.sleep(1)
