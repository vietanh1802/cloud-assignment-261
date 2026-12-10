from playwright.sync_api import expect

from helpers import courses, login, open_course, register, remaining, wait_result


def test_my_courses_lists_registered_and_cancel_returns_seat(page, web_url, base_url):
    course = open_course(base_url)
    user = login(page, web_url)
    assert wait_result(base_url, register(base_url, user, course)) == "ok"
    before = remaining(base_url, course)
    before_enrolled = courses(base_url)[course]["enrolled"]
    page.get_by_test_id("nav-my.html").click()
    expect(page.get_by_test_id("my-row")).to_have_count(1)
    expect(page.get_by_test_id("my-row")).to_contain_text(course)
    page.get_by_test_id(f"cancel-{course}").click()
    expect(page.get_by_test_id("my-row")).to_have_count(0)
    expect(page.get_by_test_id("my-empty")).to_be_visible()
    assert remaining(base_url, course) == before + 1
    page.get_by_test_id("nav-index.html").click()
    expect(page.get_by_test_id(f"enrolled-{course}")).to_have_text(f"{before_enrolled - 1}/50")
