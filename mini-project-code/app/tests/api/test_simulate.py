import pytest
import requests

from helpers import headers_of, lab_reset, lab_wait


def simulate(base_url, stage, students, headers=None):
    return requests.post(f"{base_url}/lab/simulate", json={"stage": stage, "students": students},
                         headers=headers or headers_of("admin"))


@pytest.fixture
def lab(base_url):
    """Reset stages before and after simulation so filled courses do not affect other tests."""
    used = []

    def fresh(stage):
        used.append(stage)
        lab_reset(base_url, stage)
    yield fresh
    for stage in used:
        lab_reset(base_url, stage)


def test_student_cannot_simulate(base_url, student):
    assert simulate(base_url, "stage1", 10, student["headers"]).status_code == 403


@pytest.mark.parametrize("stage, students", [("stage9", 10), ("stage1", 0), ("stage1", 5001), ("stage1", "100")])
def test_bad_simulation_is_rejected(base_url, stage, students):
    assert simulate(base_url, stage, students).status_code == 400


def test_simulation_on_stage1_overbooks(base_url, lab):
    lab("stage1")
    r = simulate(base_url, "stage1", 500)
    assert r.status_code == 202, r.text
    s = lab_wait(base_url, "stage1", 500)
    assert s["registered"] + s["rejected"] + s["failed"] == 500
    assert s["overbooking"] > 0


def test_simulation_on_stage3_fills_exactly_and_shows_in_compare(base_url, lab):
    lab("stage3")
    assert simulate(base_url, "stage3", 200).status_code == 202
    s = lab_wait(base_url, "stage3", 200, timeout=90)
    # 200 students target two 50-seat courses with double-clicks: each fills to exactly 50, nobody counted twice
    full = [c for c in s["courses"] if c["registered"]]
    assert [(c["registered"], c["enrolled"]) for c in full] == [(50, 50), (50, 50)]
    assert (s["registered"], s["rejected"], s["failed"], s["overbooking"]) == (100, 100, 0, 0)
    rows = {x["stage"]: x for x in requests.get(f"{base_url}/lab/compare", headers=headers_of("admin")).json()["stages"]}
    assert (rows["stage3"]["students"], rows["stage3"]["registered"]) == (200, 100)
