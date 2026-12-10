from playwright.sync_api import expect

from helpers import login, new_student, open_course, send_to_dlq, wait_result


def test_admin_redrives_failed_request_and_student_sees_course(browser, page, web_url, base_url):
    sid, course = new_student(), open_course(base_url)
    rid = send_to_dlq(base_url, sid, course)

    login(page, web_url, "admin")
    page.get_by_test_id("nav-admin-failed.html").click()
    row = page.locator(f'[data-testid=failed-row][data-request-id="{rid}"]')
    expect(row).to_contain_text(sid)
    expect(row).to_contain_text(course)
    page.get_by_test_id("failed-redrive").click()
    expect(page.get_by_test_id("failed-moved")).to_be_visible()
    expect(row).to_have_count(0)
    assert wait_result(base_url, rid) == "ok"

    student = browser.new_context().new_page()
    login(student, web_url, sid)
    student.get_by_test_id("nav-my.html").click()
    expect(student.get_by_test_id("my-row").filter(has_text=course)).to_be_visible()
    student.context.close()
