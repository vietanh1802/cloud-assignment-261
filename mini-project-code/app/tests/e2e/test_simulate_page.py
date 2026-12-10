import re

from playwright.sync_api import expect

from helpers import lab_reset, lab_wait, login


def test_admin_runs_simulation_and_sees_numbers_change(page, web_url, base_url):
    lab_reset(base_url, "stage1")
    login(page, web_url, "admin")
    page.get_by_test_id("nav-lab.html").click()
    page.get_by_test_id("lab-stage-stage1").click()
    expect(page.get_by_test_id("lab-registered")).to_have_text("0")

    page.get_by_test_id("lab-sim-students").fill("100")
    page.get_by_test_id("lab-simulate").click()
    expect(page.get_by_test_id("lab-sim-message")).to_contain_text("100")
    expect(page.get_by_test_id("lab-students")).to_have_text("100")
    expect(page.get_by_test_id("lab-course-C01")).to_have_text(re.compile(r"^[1-9]\d*/50$"), timeout=15000)
    expect(page.get_by_test_id("compare-stage1-students")).to_have_text("100", timeout=15000)
    lab_wait(base_url, "stage1", 100)  # wait until completely finished before moving to the next test
    lab_reset(base_url, "stage1")


def test_simulation_above_5000_is_refused_on_page(page, web_url):
    login(page, web_url, "admin")
    page.get_by_test_id("nav-lab.html").click()
    page.get_by_test_id("lab-sim-students").fill("6000")
    page.get_by_test_id("lab-simulate").click()
    expect(page.get_by_test_id("lab-error")).to_contain_text("5000")
