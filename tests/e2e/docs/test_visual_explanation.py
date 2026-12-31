"""Replay the offline PR example without access to a live repository."""

from pathlib import Path

import pytest
from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[3]
DEMO = ROOT / "changes/2026-12-31_visual-explanation/pr-readiness.html"


@pytest.fixture(scope="module")
def browser():
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        yield browser
        browser.close()


@pytest.mark.parametrize("width", [320, 390, 1240])
def test_readiness_explains_current_evidence_and_blockers(browser, width):
    page = browser.new_page(offline=True, viewport={"width": width, "height": 850})
    errors, requests = [], []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on("request", lambda request: requests.append(request.url))
    page.goto(DEMO.as_uri())
    result = page.get_by_role("status")
    expect(result).to_contain_text("證據不足")
    expect(result).to_contain_text("扣款次數仍未知")
    evidence = page.get_by_label("扣款驗證")
    page.get_by_label("版本與證據").press("Tab")
    expect(evidence).to_be_focused()
    evidence.select_option(label="獨立核對通過")
    expect(result).to_contain_text("符合合併條件")
    expect(result).to_contain_text("仍需要明確授權")

    evidence.select_option(label="發現重複扣款")
    expect(result).to_contain_text("暫緩合併")
    expect(result).to_contain_text("扣了兩次")
    revision = page.get_by_label("版本與證據")
    revision.select_option(label="已 rebase")
    expect(result).to_contain_text("證據不足")
    expect(result).to_contain_text("重播該反例")
    expect(page.get_by_text("版本 B → main")).to_be_visible()
    evidence.select_option(label="獨立核對通過")
    expect(result).to_contain_text("證據不足")
    expect(page.get_by_text("版本 A 的證據待核對")).to_be_visible()

    page.get_by_label("目前版本的 CI").select_option(label="失敗")
    page.get_by_label("必要審查").select_option(label="待核准")
    for finding in ("暫緩合併", "CI 失敗", "尚未核准", "版本 B 已 rebase"):
        expect(result).to_contain_text(finding)
    for step in page.locator("summary").all():
        step.press("Enter")
    expect(page.get_by_text("playbooks/shipping.md")).to_be_visible()
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.get_by_role("button", name="重設情境").press("Enter")
    expect(page.locator("details[open]")).to_have_count(0)
    expect(result).to_contain_text("扣款次數仍未知")
    expect(page.get_by_text("版本 A → main")).to_be_visible()
    expect(page.get_by_text("CI 通過 · 已核准")).to_be_visible()
    assert requests == [DEMO.as_uri()]
    assert not errors
    page.close()


def test_readiness_has_a_static_explanation(browser):
    page = browser.new_page(offline=True, java_script_enabled=False)
    page.goto(DEMO.as_uri())
    expect(page.get_by_role("status")).to_contain_text("證據不足")
    expect(page.get_by_text("若扣款兩次", exact=False)).to_be_visible()
    expect(page.get_by_role("combobox")).to_have_count(0)
    page.close()
