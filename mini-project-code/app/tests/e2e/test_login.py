from playwright.sync_api import expect

from helpers import expect_login_page, login, open_course


def test_visit_without_login_goes_to_login_page(page, web_url):
    page.goto(web_url)
    expect_login_page(page)


def test_login_register_logout(page, web_url, base_url):
    sid = login(page, web_url)
    expect(page.get_by_test_id("student-id")).to_have_text(sid)
    course = open_course(base_url)
    page.get_by_test_id(f"expand-{course}").click()
    page.get_by_test_id(f"register-{course}").click()
    expect(page.get_by_test_id(f"status-{course}")).to_have_text("Registered", timeout=30000)
    page.get_by_test_id("logout").click()
    expect_login_page(page)
    page.goto(web_url)
    expect_login_page(page)
