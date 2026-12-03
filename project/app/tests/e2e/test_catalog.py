from playwright.sync_api import expect


def test_catalog_shows_seeded_courses(page, web_url):
    page.goto(web_url)
    expect(page.get_by_test_id("course-row")).to_have_count(20)
    expect(page.get_by_test_id("course-row").first).to_contain_text("C01")
