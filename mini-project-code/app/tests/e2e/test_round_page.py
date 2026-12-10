from playwright.sync_api import expect

from helpers import login, open_course, set_round, wait_round


def test_admin_closes_then_opens_round_and_student_registers(browser, page, web_url, base_url, reopen_round):
    set_round(base_url, "open")
    login(page, web_url, "admin")
    page.get_by_test_id("nav-admin-round.html").click()
    expect(page.get_by_test_id("round-status")).to_have_text("Open")
    page.get_by_test_id("round-close").click()
    expect(page.get_by_test_id("round-status")).to_have_text("Closed")
    wait_round(base_url, "closed")

    student = browser.new_context().new_page()
    login(student, web_url)
    course = open_course(base_url)
    student.get_by_test_id(f"expand-{course}").click()
    student.get_by_test_id(f"register-{course}").click()
    expect(student.get_by_test_id("round-message")).to_have_text("Registration round is closed")

    page.get_by_test_id("round-open").click()
    expect(page.get_by_test_id("round-status")).to_have_text("Open")
    expect(page.get_by_test_id("round-opened-at")).not_to_have_text("—")
    wait_round(base_url, "open")
    student.get_by_test_id(f"register-{course}").click()
    expect(student.get_by_test_id(f"status-{course}")).to_have_text("Registered", timeout=30000)
    expect(student.get_by_test_id("round-message")).to_be_hidden()
    student.context.close()


def test_student_has_no_admin_menu_or_page(page, web_url):
    login(page, web_url)
    expect(page.get_by_test_id("nav-index.html")).to_be_visible()
    expect(page.get_by_test_id("nav-admin-round.html")).to_have_count(0)
    page.goto(web_url + "/admin-round.html")
    expect(page).to_have_url(web_url + "/index.html")
