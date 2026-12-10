from playwright.sync_api import expect

from helpers import login, new_course, new_course_id, new_student, register, wait_result


def open_courses_page(page, web_url):
    login(page, web_url, "admin")
    page.get_by_test_id("nav-admin-courses.html").click()


def test_admin_adds_course_edits_capacity_and_exports_student_list(browser, page, web_url, base_url):
    open_courses_page(page, web_url)
    cid = new_course_id()
    page.get_by_test_id("add-id").fill(cid)
    page.get_by_test_id("add-name").fill("New class " + cid)
    page.get_by_test_id("add-capacity").fill("2")
    page.get_by_test_id("add-submit").click()
    expect(page.get_by_test_id(f"enrolled-{cid}")).to_have_text("0")
    page.get_by_test_id(f"capacity-{cid}").fill("4")
    page.get_by_test_id(f"save-{cid}").click()
    expect(page.get_by_test_id("courses-message")).to_have_text(f"Saved capacity for {cid}: 4")

    student = browser.new_context().new_page()
    sid = login(student, web_url, new_student())
    expect(student.get_by_test_id(f"enrolled-{cid}")).to_have_text("0/4")
    student.get_by_test_id(f"expand-{cid}").click()
    student.get_by_test_id(f"register-{cid}").click()
    expect(student.get_by_test_id(f"status-{cid}")).to_have_text("Registered", timeout=30000)
    student.context.close()

    page.get_by_test_id(f"students-{cid}").click()
    expect(page.get_by_test_id("student-row")).to_have_count(1)
    expect(page.get_by_test_id("student-row")).to_contain_text(sid)
    with page.expect_download() as d:
        page.get_by_test_id("export-csv").click()
    assert d.value.suggested_filename == f"{cid}.csv"
    data = open(d.value.path(), "rb").read()
    assert data.startswith(b"\xef\xbb\xbf") and sid.encode() in data and ("New class " + cid).encode() in data


def test_capacity_below_enrolled_shows_error(page, web_url, base_url):
    cid = new_course(base_url, capacity=3)
    for i in range(2):
        assert wait_result(base_url, register(base_url, new_student(i), cid)) == "ok"
    open_courses_page(page, web_url)
    expect(page.get_by_test_id(f"enrolled-{cid}")).to_have_text("2")
    page.get_by_test_id(f"capacity-{cid}").fill("1")
    page.get_by_test_id(f"save-{cid}").click()
    expect(page.get_by_test_id("courses-error")).to_have_text("Class already has 2 registered students")
    page.reload()
    expect(page.get_by_test_id(f"capacity-{cid}")).to_have_value("3")
