import time
import uuid
from concurrent.futures import ThreadPoolExecutor

import pytest
import requests

from helpers import courses, headers_of, lab_reset, lab_state, new_course, register_by_key, send_to_dlq


def test_student_cannot_use_lab(base_url, student):
    h = student["headers"]
    assert requests.get(f"{base_url}/lab/state?stage=stage1", headers=h).status_code == 403
    assert requests.get(f"{base_url}/lab/compare", headers=h).status_code == 403
    assert requests.post(f"{base_url}/lab/reset", json={"stage": "stage1"}, headers=h).status_code == 403


@pytest.mark.parametrize("stage", ["stage1", "stage2"])
def test_reset_brings_stage_back_to_20_courses_of_50(base_url, stage):
    for cid in ("C01", "C02", "C02"):
        register_by_key(base_url, "S" + uuid.uuid4().hex[:8], cid, stage=stage)
    assert lab_state(base_url, stage)["registered"] == 3

    s = lab_reset(base_url, stage)
    assert len(s["courses"]) == 20
    assert all(c["capacity"] == 50 and c["registered"] == 0 and c["enrolled"] == 0 for c in s["courses"])
    assert (s["registered"], s["rejected"], s["failed"], s["overbooking"]) == (0, 0, 0, 0)


def test_unknown_stage_is_rejected(base_url):
    r = requests.get(f"{base_url}/lab/state?stage=stage9", headers=headers_of("admin"))
    assert r.status_code == 400


def burst(base_url, stage, course_id, students=120, double_click=True):
    """Nhiều sinh viên cùng bấm đăng ký lớp 50 chỗ (course_id: một mã hoặc list, chia đều), 10% bấm đúp."""
    ids = [course_id] if isinstance(course_id, str) else course_id
    def one(i):
        sid, rid = "S" + uuid.uuid4().hex[:8], str(uuid.uuid4())
        for _ in range(2 if double_click and i % 10 == 0 else 1):
            register_by_key(base_url, sid, ids[i % len(ids)], stage=stage, request_id=rid)
    with ThreadPoolExecutor(30) as pool:
        list(pool.map(one, range(students)))


def course_of(state, course_id):
    return next(c for c in state["courses"] if c["courseId"] == course_id)


def test_burst_on_stage1_overbooks_but_stays_out_of_real_catalog(base_url):
    ids = ["C05", "C06", "C07", "C08", "C09"]
    before = {cid: courses(base_url)[cid] for cid in ids}
    # Race của Stage 1 xảy ra theo xác suất (server ở máy chạy lời gọi AWS lần lượt nên ít xen kẽ hơn trên AWS):
    # thử tối đa 5 burst. Không bấm đúp: Stage 1 ghi đè cùng Registration nhưng vẫn tăng enrolled, che mất Overbooking
    for _ in range(5):
        lab_reset(base_url, "stage1")
        burst(base_url, "stage1", ids, students=600, double_click=False)
        s = lab_state(base_url, "stage1")
        if s["overbooking"]:
            break
    assert s["overbooking"] == sum(max(0, course_of(s, cid)["registered"] - 50) for cid in ids) > 0, s
    assert {cid: courses(base_url)[cid] for cid in ids} == before  # Stage 3 (hệ thống thật) không thấy dữ liệu demo


def test_burst_on_stage3_fills_exactly_50_with_queue_drained(base_url):
    lab_reset(base_url, "stage3")
    burst(base_url, "stage3", "C05")
    deadline = time.time() + 60
    while (s := lab_state(base_url, "stage3"))["queue"] or s["registered"] + s["rejected"] < 120:
        assert time.time() < deadline, s
        time.sleep(0.5)
    assert course_of(s, "C05")["registered"] == course_of(s, "C05")["enrolled"] == 50
    assert (s["registered"], s["rejected"], s["overbooking"]) == (50, 70, 0)


def test_compare_shows_all_three_stages(base_url):
    lab_reset(base_url, "stage2")
    burst(base_url, "stage2", "C06", students=60)
    r = requests.get(f"{base_url}/lab/compare", headers=headers_of("admin"))
    assert r.status_code == 200
    rows = {x["stage"]: x for x in r.json()["stages"]}
    assert list(rows) == ["stage1", "stage2", "stage3"]
    for stage, row in rows.items():
        state = lab_state(base_url, stage)
        assert row == {k: v for k, v in state.items() if k != "courses"}
    assert (rows["stage2"]["registered"], rows["stage2"]["overbooking"]) == (50, 0)


def test_reset_stage3_removes_added_courses_and_failed_requests(base_url):
    added = new_course(base_url)
    send_to_dlq(base_url, "S" + uuid.uuid4().hex[:8], "C01")
    deadline = time.time() + 30  # số message của SQS là xấp xỉ, trên AWS trễ vài giây
    while lab_state(base_url, "stage3")["failed"] < 1:
        assert time.time() < deadline
        time.sleep(1)

    lab_reset(base_url, "stage3")
    s = lab_state(base_url, "stage3")
    assert [c["courseId"] for c in s["courses"]] == [f"C{i:02d}" for i in range(1, 21)]
    assert added not in courses(base_url)
    assert (s["registered"], s["rejected"], s["failed"], s["queue"]) == (0, 0, 0, 0)


def test_reset_of_many_registrations_runs_in_background(base_url):
    lab_reset(base_url, "stage2")
    burst(base_url, "stage2", "C07", students=60, double_click=False)
    r = requests.post(f"{base_url}/lab/reset", json={"stage": "stage2"}, headers=headers_of("admin"))
    assert r.status_code == 202
    assert r.json() == {"stage": "stage2", "status": "resetting"}
    s = lab_reset(base_url, "stage2")  # gọi lại khi đang reset vẫn được
    assert (s["registered"], s["resetting"]) == (0, False)
