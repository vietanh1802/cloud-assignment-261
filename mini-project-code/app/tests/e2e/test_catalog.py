from playwright.sync_api import expect

from helpers import courses, enter_round, login


def test_catalog_shows_seeded_courses(page, web_url, base_url):
    login(page, web_url, enter=False)
    expect(page.get_by_test_id("round-HK_262")).to_be_visible()
    enter_round(page)
    expect(page.get_by_test_id("course-row")).to_have_count(len(courses(base_url)))  # 20 seeded courses + any admin-added courses
    expect(page.get_by_test_id("course-row").first).to_contain_text("C01")
