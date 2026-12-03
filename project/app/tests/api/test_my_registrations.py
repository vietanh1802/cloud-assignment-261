from helpers import cancel, fill, my_registrations, new_student, open_course, register, remaining, wait_result


def test_my_registrations_lists_only_own(base_url, student):
    other = new_student(1)
    mine, theirs = open_course(base_url), open_course(base_url, exclude=("C20", open_course(base_url)))
    assert wait_result(base_url, register(base_url, student["id"], mine)) == "ok"
    assert wait_result(base_url, register(base_url, other, theirs)) == "ok"
    got = my_registrations(base_url, student["id"])
    assert list(got) == [mine]
    assert got[mine]["name"]


def test_cancel_returns_seat_and_can_register_again(base_url, student):
    course = open_course(base_url)
    assert wait_result(base_url, register(base_url, student["id"], course)) == "ok"
    before = remaining(base_url, course)
    r = cancel(base_url, student["id"], course)
    assert r.status_code == 200, r.text
    assert remaining(base_url, course) == before + 1
    assert course not in my_registrations(base_url, student["id"])
    assert wait_result(base_url, register(base_url, student["id"], course)) == "ok"


def test_cancel_course_not_registered_is_error_and_seats_unchanged(base_url, student):
    course = open_course(base_url)
    before = remaining(base_url, course)
    r = cancel(base_url, student["id"], course)
    assert r.status_code == 404
    assert r.json()["error"] == "NOT_REGISTERED"
    assert remaining(base_url, course) == before


def test_cancelled_seat_on_full_course_goes_to_another_student(base_url):
    a, b = new_student(0), new_student(1)
    assert wait_result(base_url, register(base_url, a, "C19")) == "ok"
    fill(base_url, "C19")
    assert wait_result(base_url, register(base_url, b, "C19")) == "full"
    assert cancel(base_url, a, "C19").status_code == 200
    assert remaining(base_url, "C19") == 1
    assert wait_result(base_url, register(base_url, b, "C19")) == "ok"
    assert remaining(base_url, "C19") == 0
