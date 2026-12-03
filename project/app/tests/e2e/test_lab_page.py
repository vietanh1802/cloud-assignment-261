import re
import uuid

from playwright.sync_api import expect

from helpers import lab_reset, login, register_by_key


def test_admin_picks_stage_sees_live_numbers_and_resets(page, web_url, base_url):
    lab_reset(base_url, "stage1")
    login(page, web_url, "admin")
    page.get_by_test_id("nav-lab.html").click()

    page.get_by_test_id("lab-stage-stage1").click()
    expect(page.get_by_test_id("lab-diagram")).to_have_attribute("src", re.compile("stage1"))
    expect(page.get_by_test_id("lab-queue")).to_be_hidden()
    expect(page.get_by_test_id("lab-course-C03")).to_have_text("0/50")

    for _ in range(3):
        register_by_key(base_url, "S" + uuid.uuid4().hex[:8], "C03", stage="stage1")
    expect(page.get_by_test_id("lab-registered")).to_have_text("3")
    expect(page.get_by_test_id("lab-course-C03")).to_have_text("3/50")
    expect(page.get_by_test_id("compare-stage1-registered")).to_have_text("3", timeout=10000)

    page.get_by_test_id("lab-reset").click()
    expect(page.get_by_test_id("lab-registered")).to_have_text("0")
    expect(page.get_by_test_id("lab-course-C03")).to_have_text("0/50")

    page.get_by_test_id("lab-stage-stage3").click()
    expect(page.get_by_test_id("lab-diagram")).to_have_attribute("src", re.compile("stage3"))
    expect(page.get_by_test_id("lab-queue")).to_be_visible()
    for metric in ("registered", "rejected", "failed", "overbooking"):
        for stage in ("stage1", "stage2", "stage3"):
            expect(page.get_by_test_id(f"compare-{stage}-{metric}")).to_have_text(re.compile(r"^\d+$"))


def test_reset_button_shows_resetting_until_done(page, web_url, base_url):
    for _ in range(20):
        register_by_key(base_url, "S" + uuid.uuid4().hex[:8], "C04", stage="stage2")
    login(page, web_url, "admin")
    page.get_by_test_id("nav-lab.html").click()
    page.get_by_test_id("lab-stage-stage2").click()
    expect(page.get_by_test_id("lab-course-C04")).not_to_have_text("0/50")

    page.get_by_test_id("lab-reset").click()
    expect(page.get_by_test_id("lab-course-C04")).to_have_text("0/50", timeout=30000)
    expect(page.get_by_test_id("lab-resetting")).to_be_hidden()
    expect(page.get_by_test_id("lab-reset")).to_be_enabled()
