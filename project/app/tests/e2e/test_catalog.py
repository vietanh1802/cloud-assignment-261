from playwright.sync_api import expect

from helpers import courses, login


def test_catalog_shows_seeded_courses(page, web_url, base_url):
    login(page, web_url)
    expect(page.get_by_test_id("course-row")).to_have_count(len(courses(base_url)))  # 20 lớp seed + lớp admin thêm
    expect(page.get_by_test_id("course-row").first).to_contain_text("C01")
