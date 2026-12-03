import re
import uuid

from playwright.sync_api import expect

from helpers import courses, login, open_course, register_by_key, wait_result


def test_admin_sees_numbers_and_fill_updates_itself(page, web_url, base_url):
    login(page, web_url, "admin")
    page.get_by_test_id("nav-admin-monitor.html").click()
    for name in ("queue", "eta", "registered", "rejected", "failed", "overbooking"):
        expect(page.get_by_test_id(f"monitor-{name}")).to_have_text(re.compile(r"\d|—"))
    expect(page.get_by_test_id("monitor-overbooking")).to_have_text("0")
    expect(page.get_by_test_id("monitor-row")).to_have_count(len(courses(base_url)))
    expect(page.get_by_test_id("monitor-dashboard")).to_have_attribute("href", re.compile("cloudwatch"))

    course = open_course(base_url)
    assert wait_result(base_url, register_by_key(base_url, "S" + uuid.uuid4().hex[:8], course)) == "ok"
    c = courses(base_url)[course]
    expect(page.get_by_test_id(f"fill-{course}")).to_have_text(f"{c['enrolled']}/{c['capacity']}", timeout=10000)
