import csv
import io

import requests

from helpers import cancel, courses, headers_of, new_course, new_student, open_course, register, wait_result


def test_new_course_shows_in_catalog_and_accepts_registration(base_url, student):
    assert wait_result(base_url, register(base_url, student["id"], open_course(base_url))) == "ok"  # receiver already running
    cid = new_course(base_url, capacity=3)
    r = requests.get(f"{base_url}/courses", headers=student["headers"])
    added = {c["courseId"]: c for c in r.json()["courses"]}[cid]
    assert added["name"] == "Extra class " + cid and added["remaining"] == 3 and added["capacity"] == 3
    assert wait_result(base_url, register(base_url, student["id"], cid)) == "ok"
    assert courses(base_url)[cid]["remaining"] == 2


def set_capacity(base_url, cid, capacity):
    return requests.patch(f"{base_url}/admin/courses", json={"courseId": cid, "capacity": capacity},
                          headers=headers_of("admin"))


def test_capacity_change_shows_in_catalog(base_url, student):
    cid = new_course(base_url, capacity=3)
    r = set_capacity(base_url, cid, 5)
    assert r.status_code == 200 and r.json()["capacity"] == 5
    c = {c["courseId"]: c for c in requests.get(f"{base_url}/courses", headers=student["headers"]).json()["courses"]}[cid]
    assert (c["capacity"], c["remaining"]) == (5, 5)


def test_capacity_cannot_go_below_enrolled(base_url):
    cid = new_course(base_url, capacity=3)
    for i in range(2):
        assert wait_result(base_url, register(base_url, new_student(i), cid)) == "ok"
    r = set_capacity(base_url, cid, 1)
    assert r.status_code == 409 and r.json()["error"] == "BELOW_ENROLLED"
    assert courses(base_url)[cid]["capacity"] == 3
    assert set_capacity(base_url, cid, 2).status_code == 200
    assert courses(base_url)[cid]["remaining"] == 0


def test_student_list_matches_registrations_after_cancel(base_url):
    cid = new_course(base_url, capacity=3)
    sids = [new_student(i) for i in range(3)]
    for sid in sids:
        assert wait_result(base_url, register(base_url, sid, cid)) == "ok"
    assert cancel(base_url, sids[1], cid).status_code == 200
    r = requests.get(f"{base_url}/admin/courses/{cid}/students", headers=headers_of("admin"))
    assert r.status_code == 200
    assert sorted(s["studentId"] for s in r.json()["students"]) == sorted([sids[0], sids[2]])


def test_student_list_as_csv_opens_in_excel(base_url):
    cid = new_course(base_url, capacity=3)
    sids = sorted(new_student(i) for i in range(2))
    for sid in sids:
        assert wait_result(base_url, register(base_url, sid, cid)) == "ok"
    r = requests.get(f"{base_url}/admin/courses/{cid}/students?format=csv", headers=headers_of("admin"))
    assert r.status_code == 200 and r.headers["Content-Type"].startswith("text/csv")
    assert r.content.startswith(b"\xef\xbb\xbf")  # BOM: ensures Excel opens UTF-8 characters properly
    rows = list(csv.reader(io.StringIO(r.content.decode("utf-8-sig"))))
    assert rows == [["No.", "Student ID", "Class code", "Class name"],
                    ["1", sids[0], cid, "Extra class " + cid], ["2", sids[1], cid, "Extra class " + cid]]


def test_student_cannot_manage_courses(base_url, student):
    h = student["headers"]
    assert requests.get(f"{base_url}/admin/courses", headers=h).status_code == 403
    assert requests.post(f"{base_url}/admin/courses", json={"courseId": "X1", "name": "X", "capacity": 5},
                         headers=h).status_code == 403
    assert requests.patch(f"{base_url}/admin/courses", json={"courseId": "C01", "capacity": 500},
                          headers=h).status_code == 403
    assert requests.get(f"{base_url}/admin/courses/C01/students", headers=h).status_code == 403


def test_add_rejects_existing_course_and_bad_capacity(base_url):
    admin = headers_of("admin")
    r = requests.post(f"{base_url}/admin/courses", json={"courseId": "C01", "name": "Duplicate", "capacity": 5}, headers=admin)
    assert r.status_code == 409 and r.json()["error"] == "COURSE_EXISTS"
    assert courses(base_url)["C01"]["name"] != "Duplicate"
    for cap in (0, -1, "10", None):
        r = requests.post(f"{base_url}/admin/courses", json={"courseId": "TBAD", "name": "X", "capacity": cap}, headers=admin)
        assert r.status_code == 400
    assert "TBAD" not in courses(base_url)
