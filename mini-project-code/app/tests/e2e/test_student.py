import uuid

from playwright.sync_api import expect

from helpers import courses, fill, login, open_course, register_by_key, remaining, wait_result


def test_register_shows_processing_then_registered_and_remaining_drops(page, web_url, base_url):
    course = open_course(base_url)
    before = courses(base_url)[course]["enrolled"]
    login(page, web_url)
    expect(page.get_by_test_id(f"enrolled-{course}")).to_have_text(f"{before}/50")
    page.get_by_test_id(f"expand-{course}").click()
    page.get_by_test_id(f"register-{course}").click()
    expect(page.get_by_test_id(f"status-{course}")).to_have_text("Processing…")
    expect(page.get_by_test_id(f"status-{course}")).to_have_text("Registered", timeout=30000)
    expect(page.get_by_test_id(f"enrolled-{course}")).to_have_text(f"{before + 1}/50")
    expect(page.get_by_test_id("slip-row").filter(has_text=course)).to_be_visible()


def test_register_on_full_course_shows_full(page, web_url, base_url):
    fill(base_url, "C20")
    login(page, web_url)
    expect(page.get_by_test_id("enrolled-C20")).to_have_text("50/50")
    page.get_by_test_id("expand-C20").click()
    page.get_by_test_id("register-C20").click()
    expect(page.get_by_test_id("status-C20")).to_have_text("Class full", timeout=30000)


def test_search_by_name_or_code(page, web_url):
    login(page, web_url)
    page.get_by_test_id("search").fill("computer net")
    expect(page.get_by_test_id("course-row")).to_have_count(1)
    expect(page.get_by_test_id("course-row")).to_contain_text("C03")
    page.get_by_test_id("search").fill("c1")
    expect(page.get_by_test_id("course-row")).to_have_count(10)


def test_filter_only_courses_with_seats(page, web_url, base_url):
    fill(base_url, "C20")
    login(page, web_url)
    expect(page.get_by_test_id("course-row")).to_have_count(len(courses(base_url)))
    page.get_by_test_id("only-open").check()
    expect(page.get_by_test_id("enrolled-C20")).to_have_count(0)
    expect(page.get_by_test_id("course-row")).to_have_count(sum(1 for c in courses(base_url).values()
                                                               if c["remaining"] > 0))


def test_remaining_updates_without_reload(page, web_url, base_url):
    course = open_course(base_url)
    before = courses(base_url)[course]["enrolled"]
    login(page, web_url)
    expect(page.get_by_test_id(f"enrolled-{course}")).to_have_text(f"{before}/50")
    assert wait_result(base_url, register_by_key(base_url, "S" + uuid.uuid4().hex[:8], course)) == "ok"
    expect(page.get_by_test_id(f"enrolled-{course}")).to_have_text(f"{before + 1}/50", timeout=10000)


def test_catalog_fits_phone_screen(phone, web_url, base_url):
    course = open_course(base_url)
    login(phone, web_url)
    assert phone.evaluate("document.documentElement.scrollWidth") <= 375
    phone.get_by_test_id(f"expand-{course}").tap()
    expect(phone.get_by_test_id(f"register-{course}")).to_be_visible()
    assert phone.evaluate("document.documentElement.scrollWidth") <= 375
    phone.get_by_test_id(f"register-{course}").tap()
    expect(phone.get_by_test_id(f"status-{course}")).to_have_text("Registered", timeout=30000)
