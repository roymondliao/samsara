from __future__ import annotations

import importlib.util
import json
import threading
import uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import pytest
from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parent
SPEC = importlib.util.spec_from_file_location("v2_discussion_server", ROOT / "serve.py")
assert SPEC is not None and SPEC.loader is not None
SERVER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(SERVER)
ARTIFACTS = Path("/tmp/samsara-v2-discussion-qa")


def comment_payload(**changes):
    data = {
        "id": str(uuid.uuid4()),
        "section_id": "memory",
        "section_title": "階層記憶與知識升級",
        "document_revision": "2026-10-20.1",
        "author": "Test Human",
        "kind": "proposal",
        "body": "Project memory 應以適用範圍命名，並保留來源。",
    }
    return data | changes


def open_discussion(page, section):
    page.locator(f"#{section} .discussion-open").click()
    panel = page.locator(f"#discussion-{section}")
    expect(panel).to_be_visible()
    return panel


def test_storage_restart_retry_and_concurrent_writers(tmp_path):
    path = tmp_path / "feedback.json"
    store = SERVER.FeedbackStore(path)
    try:
        first = comment_payload()
        assert store.apply("create", first)["revision"] == 1
        assert store.apply("create", first)["revision"] == 1
        with pytest.raises(SERVER.RequestError):
            store.apply("create", first | {"body": "different"})
        with ThreadPoolExecutor(max_workers=6) as pool:
            list(
                pool.map(lambda _: store.apply("create", comment_payload()), range(12))
            )
        with pytest.raises(RuntimeError):
            SERVER.FeedbackStore(path)
    finally:
        store.close()
    reopened = SERVER.FeedbackStore(path)
    try:
        data = reopened.read()
        assert len(data["comments"]) == 13
        assert data["comments"][0]["body"] == first["body"]
        assert len({c["id"] for c in data["comments"]}) == 13
    finally:
        reopened.close()


def test_replies_reopen_and_status_rejects_stale_version(tmp_path):
    store = SERVER.FeedbackStore(tmp_path / "feedback.json")
    try:
        original = comment_payload()
        store.apply("create", original)
        status = {
            "status": "resolved",
            "expected_version": 1,
            "author": "AI",
            "document_revision": "2026-10-20.2",
        }
        store.apply("status", status, original["id"])
        with pytest.raises(SERVER.RequestError) as conflict:
            store.apply("status", status, original["id"])
        assert conflict.value.status == 409
        reply = {
            "id": str(uuid.uuid4()),
            "body": "還需要討論適用範圍。",
            "author": "Human",
            "document_revision": "2026-10-20.2",
        }
        store.apply("reply", reply, original["id"])
        data = store.apply("reply", reply, original["id"])
        thread = data["comments"][0]
        assert thread["status"] == "open"
        assert len(thread["replies"]) == 1
        assert thread["document_revision"] == "2026-10-20.1"
        assert len(thread["status_history"]) == 2
        assert thread["version"] == 3
    finally:
        store.close()


def test_edit_comment_and_reply_preserves_history_and_survives_restart(tmp_path):
    path = tmp_path / "feedback.json"
    store = SERVER.FeedbackStore(path)
    original = comment_payload(kind="question")
    reply = {
        "id": str(uuid.uuid4()),
        "author": "Other",
        "body": "原回覆",
        "document_revision": "2026-10-20.1",
    }
    try:
        store.apply("create", original)
        store.apply("reply", reply, original["id"])
        current = store.apply(
            "status",
            {
                "expected_version": 2,
                "status": "resolved",
                "author": "AI",
                "document_revision": "2026-10-21.1",
            },
            original["id"],
        )
        created_at = current["comments"][0]["created_at"]
        patch = {
            "expected_version": 3,
            "kind": "proposal",
            "body": "更正後的建議",
            "author": "Editor",
            "document_revision": "2026-10-22.1",
        }
        changed = store.apply("edit", patch, original["id"])
        comment = changed["comments"][0]
        assert (comment["kind"], comment["body"], comment["status"]) == (
            "proposal",
            "更正後的建議",
            "open",
        )
        assert comment["author"] == original["author"]
        assert comment["created_at"] == created_at
        assert comment["document_revision"] == original["document_revision"]
        assert comment["edit_history"][0]["body"] == original["body"]
        assert comment["edit_history"][0]["kind"] == "question"
        assert comment["edit_history"][0]["editor"] == "Editor"
        assert comment["replies"][0]["body"] == "原回覆"
        assert (
            store.apply("edit", patch | {"expected_version": 4}, original["id"])
            == changed
        )
        store.apply(
            "edit",
            {
                "expected_version": 4,
                "body": "更正後的回覆",
                "author": "Other",
                "document_revision": "2026-10-22.1",
            },
            original["id"],
            reply["id"],
        )
    finally:
        store.close()
    reopened = SERVER.FeedbackStore(path)
    try:
        saved = reopened.read()["comments"][0]
        assert saved["body"] == "更正後的建議"
        assert saved["version"] == 5
        assert saved["replies"][0]["edit_history"][0]["body"] == "原回覆"
        assert saved["replies"][0]["body"] == "更正後的回覆"
    finally:
        reopened.close()


def test_edit_validation_and_concurrency_do_not_lose_changes(tmp_path):
    path = tmp_path / "feedback.json"
    store = SERVER.FeedbackStore(path)
    try:
        original = comment_payload()
        store.apply("create", original)
        patch = {
            "expected_version": 1,
            "kind": "support",
            "body": "更新",
            "author": "Editor",
            "document_revision": "2026-10-22.1",
        }
        before = path.read_bytes()
        for invalid in (
            {"body": "  "},
            {"body": "x" * 10001},
            {"kind": "invalid"},
            {"expected_version": 0},
            {"expected_version": True},
        ):
            with pytest.raises(SERVER.RequestError):
                store.apply("edit", patch | invalid, original["id"])
            assert path.read_bytes() == before
        store.apply("edit", patch, original["id"])
        with pytest.raises(SERVER.RequestError) as error:
            store.apply("edit", patch | {"body": "過期視窗的修改"}, original["id"])
        assert error.value.status == 409
        assert store.read()["comments"][0]["body"] == "更新"
        assert len(store.read()["comments"][0]["edit_history"]) == 1
    finally:
        store.close()


def test_corrupt_data_is_not_overwritten_and_write_failure_preserves_old_file(
    tmp_path, monkeypatch
):
    path = tmp_path / "feedback.json"
    path.write_text("broken json", encoding="utf-8")
    with pytest.raises(RuntimeError):
        SERVER.FeedbackStore(path)
    assert path.read_text() == "broken json"
    path.unlink()
    store = SERVER.FeedbackStore(path)
    try:
        store.apply("create", comment_payload())
        before = path.read_bytes()

        def fail_replace(*args):
            raise OSError("simulated disk failure")

        monkeypatch.setattr(SERVER.os, "replace", fail_replace)
        with pytest.raises(OSError):
            store.apply("create", comment_payload())
        assert path.read_bytes() == before
        assert not list(tmp_path.glob(".feedback-*.tmp"))
    finally:
        store.close()


@pytest.fixture
def local_service(tmp_path):
    store = SERVER.FeedbackStore(tmp_path / "feedback.json")
    instance = SERVER.DiscussionServer(("127.0.0.1", 0), store)
    thread = threading.Thread(target=instance.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{instance.server_port}", store
    instance.shutdown()
    instance.server_close()
    thread.join(timeout=3)
    store.close()


def test_http_validation_and_reference_routes(local_service):
    url, store = local_service
    payload = comment_payload()
    bad_request = Request(
        url + "/api/comments",
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json", "Origin": "https://example.com"},
    )
    with pytest.raises(HTTPError) as error:
        urlopen(bad_request)
    assert error.value.code == 403
    assert store.read()["comments"] == []
    request = Request(
        url + "/api/comments",
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json", "Origin": url},
    )
    with urlopen(request) as response:
        assert len(json.load(response)["comments"]) == 1
    with urlopen(url + "/06-components.md") as response:
        assert "八個 components" in response.read().decode()
    with urlopen(url + "/components/02-skill-verification.md") as response:
        assert "誰驗證驗證者" in response.read().decode()
    with urlopen(url + "/research/pstack/index.html") as response:
        assert response.status == 200
    with pytest.raises(HTTPError):
        urlopen(url + "/serve.py")


@pytest.fixture(scope="module")
def browser():
    ARTIFACTS.mkdir(exist_ok=True)
    with sync_playwright() as playwright:
        instance = playwright.chromium.launch()
        yield instance
        instance.close()


@pytest.mark.parametrize("width,height", [(1440, 1000), (390, 844), (320, 740)])
def test_document_layout_navigation_and_sections(browser, local_service, width, height):
    url, _ = local_service
    page = browser.new_page(
        viewport={"width": width, "height": height}, reduced_motion="reduce"
    )
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(url)
    expect(page.locator("#connection")).to_contain_text("已連線")
    expect(page.locator(".topic")).to_have_count(15)
    expect(page.locator(".comment-form")).to_have_count(15)
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.screenshot(path=str(ARTIFACTS / f"top-{width}.png"))
    for link in page.locator("nav a").all():
        link.click()
        target = link.get_attribute("href")
        expect(page.locator(target + " h2")).to_be_in_viewport()
        expect(link).to_have_attribute("aria-current", "location")
    page.locator('nav a[href="#memory"]').click()
    open_discussion(page, "memory")
    expect(page.locator("#comment-memory")).to_be_visible()
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.screenshot(path=str(ARTIFACTS / f"comment-panel-{width}.png"))
    if width < 1280:
        page.get_by_role("button", name="關閉留言欄").click()
        expect(page.locator("#comment-panel")).to_be_hidden()
    for index, table in enumerate(page.locator("#memory .table-wrap:visible").all()):
        table.scroll_into_view_if_needed()
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page.screenshot(path=str(ARTIFACTS / f"memory-{width}-{index}.png"))
    assert not errors
    page.close()


def test_comment_reply_resolution_export_and_fresh_browser(browser, local_service):
    url, store = local_service
    page = browser.new_page(
        viewport={"width": 1440, "height": 1000}, reduced_motion="reduce"
    )
    page.goto(url)
    expect(page.locator("#connection")).to_contain_text("已連線")
    page.locator("#author").fill("Yu")
    open_discussion(page, "memory")
    text = '專案記憶應保留來源。 <img src=x onerror="alert(1)">'
    page.locator("#comment-memory").fill(text)
    page.locator("#discussion-memory .comment-form select").select_option("objection")
    page.locator("#discussion-memory .comment-form button[type=submit]").click()
    thread = page.locator("#discussion-memory .thread")
    expect(thread).to_have_count(1)
    expect(thread.locator(".message-body").first).to_have_text(text)
    expect(thread.locator("img")).to_have_count(0)
    assert store.read()["comments"][0]["body"] == text
    page.reload()
    open_discussion(page, "memory")
    expect(thread).to_have_count(1)
    thread.get_by_role("button", name="回覆", exact=True).click()
    thread.locator("textarea").fill("已補上來源的要求，請再確認。")
    thread.get_by_role("button", name="送出回覆").click()
    expect(thread.locator(".reply")).to_have_count(1)
    thread.get_by_role("button", name="標記已處理").click()
    expect(thread.locator(".thread-state")).to_have_text("已處理")
    page.locator("#discussion-memory").screenshot(
        path=str(ARTIFACTS / "saved-thread.png")
    )
    with page.expect_download() as download_info:
        page.locator("#export").click()
    download = download_info.value
    exported = json.loads(Path(download.path()).read_text())
    assert exported["comments"][0]["status"] == "resolved"
    assert len(exported["comments"][0]["replies"]) == 1
    fresh = browser.new_page()
    fresh.goto(url)
    expect(fresh.locator("#feedback-summary")).to_contain_text("1 已處理")
    open_discussion(fresh, "memory")
    expect(fresh.locator("#discussion-memory .message-body").first).to_have_text(text)
    fresh.close()
    page.close()


def test_failed_submit_preserves_draft_and_retries(browser, local_service):
    url, store = local_service
    page = browser.new_page(reduced_motion="reduce")
    page.goto(url)
    expect(page.locator("#connection")).to_contain_text("已連線")
    open_discussion(page, "project")
    page.locator("#comment-project").fill("North Star 不能只看交付數量。")
    page.route("**/api/comments", lambda route: route.abort())
    page.locator("#discussion-project .comment-form button[type=submit]").click()
    expect(
        page.locator("#discussion-project .comment-form .form-status")
    ).to_contain_text("輸入內容已保留")
    assert not store.read()["comments"]
    page.reload()
    expect(page.locator("#comment-project")).to_have_value(
        "North Star 不能只看交付數量。"
    )
    page.unroute("**/api/comments")
    open_discussion(page, "project")
    page.locator("#discussion-project .comment-form button[type=submit]").click()
    expect(page.locator("#discussion-project .thread")).to_have_count(1)
    expect(page.locator("#comment-project")).to_have_value("")
    assert len(store.read()["comments"]) == 1
    page.close()


@pytest.mark.parametrize("width", [1440, 390])
def test_editing_kind_body_reply_and_cancel_in_browser(browser, local_service, width):
    url, store = local_service
    original = comment_payload(kind="question")
    store.apply("create", original)
    store.apply(
        "reply",
        {
            "id": str(uuid.uuid4()),
            "author": "AI",
            "body": "原回覆",
            "document_revision": "2026-10-20.1",
        },
        original["id"],
    )
    page = browser.new_page(
        viewport={"width": width, "height": 900}, reduced_motion="reduce"
    )
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(url)
    expect(page.locator("#connection")).to_contain_text("已連線")
    open_discussion(page, "memory")
    thread = page.locator("#discussion-memory .thread")
    thread.get_by_role("button", name="編輯留言", exact=True).click()
    dialog = page.get_by_role("dialog", name="編輯留言", exact=True)
    expect(dialog.locator("#edit-kind")).to_have_value("question")
    expect(dialog.locator("#edit-body")).to_have_value(original["body"])
    dialog.locator("#edit-kind").select_option("objection")
    dialog.locator("#edit-body").fill("取消這次修改")
    dialog.get_by_role("button", name="取消", exact=True).click()
    assert store.read()["comments"][0]["body"] == original["body"]
    thread.get_by_role("button", name="標記已處理").click()
    expect(thread.locator(".thread-state")).to_have_text("已處理")
    thread.get_by_role("button", name="編輯留言", exact=True).click()
    dialog.locator("#edit-kind").select_option("proposal")
    changed = '更正為提案：保留來源。 <img src=x onerror="alert(1)">'
    dialog.locator("#edit-body").fill(changed)
    dialog.screenshot(path=str(ARTIFACTS / f"edit-dialog-{width}.png"))
    dialog.get_by_role("button", name="儲存修改").click()
    expect(dialog).not_to_be_visible()
    expect(thread.locator(".thread-kind").first).to_have_text("提案")
    expect(thread.locator(".message-body").first).to_have_text(changed)
    expect(thread.locator(".thread-state")).to_have_text("待討論")
    expect(thread.locator("img")).to_have_count(0)
    thread.locator(".edit-history summary").click()
    expect(thread.locator(".edit-history .message-body")).to_have_text(original["body"])
    thread.get_by_role("button", name="編輯回覆", exact=True).click()
    reply_dialog = page.get_by_role("dialog", name="編輯回覆", exact=True)
    expect(reply_dialog.locator("#edit-kind")).to_be_hidden()
    reply_dialog.locator("#edit-body").fill("更正後的回覆")
    reply_dialog.get_by_role("button", name="儲存修改").click()
    expect(reply_dialog).not_to_be_visible()
    expect(thread.locator(".reply > .message-body")).to_have_text("更正後的回覆")
    page.reload()
    open_discussion(page, "memory")
    expect(thread.locator(".thread-kind").first).to_have_text("提案")
    expect(thread.locator(".message-body").first).to_have_text(changed)
    expect(thread.locator(".reply > .message-body")).to_have_text("更正後的回覆")
    thread.screenshot(path=str(ARTIFACTS / f"edited-thread-{width}.png"))
    assert store.read()["comments"][0]["author"] == original["author"]
    assert not errors
    page.close()


def test_edit_conflict_preserves_draft_and_allows_comparison(browser, local_service):
    url, store = local_service
    original = comment_payload()
    store.apply("create", original)
    page = browser.new_page(reduced_motion="reduce")
    page.goto(url)
    expect(page.locator("#connection")).to_contain_text("已連線")
    open_discussion(page, "memory")
    page.get_by_role("button", name="編輯留言", exact=True).click()
    dialog = page.get_by_role("dialog")
    dialog.locator("#edit-body").fill("我正在編輯的內容")
    store.apply(
        "edit",
        {
            "body": "另一個視窗的修正",
            "kind": "support",
            "author": "Other",
            "document_revision": "2026-10-22.1",
            "expected_version": 1,
        },
        original["id"],
    )
    dialog.get_by_role("button", name="儲存修改").click()
    expect(dialog.locator(".form-status")).to_contain_text("討論已有更新")
    expect(dialog.locator("#edit-body")).to_have_value("我正在編輯的內容")
    assert store.read()["comments"][0]["body"] == "另一個視窗的修正"
    page.reload()
    open_discussion(page, "memory")
    page.get_by_role("button", name="編輯留言", exact=True).click()
    expect(dialog.locator("#edit-body")).to_have_value("我正在編輯的內容")
    dialog.get_by_role("button", name="載入最新版本").click()
    expect(dialog.locator(".edit-latest")).to_contain_text("另一個視窗的修正")
    expect(dialog.locator("#edit-body")).to_have_value("我正在編輯的內容")
    dialog.locator("#edit-body").fill("整合兩邊意見後的內容")
    dialog.get_by_role("button", name="儲存修改").click()
    expect(dialog).not_to_be_visible()
    saved = store.read()["comments"][0]
    assert saved["body"] == "整合兩邊意見後的內容"
    assert [entry["body"] for entry in saved["edit_history"]] == [
        original["body"],
        "另一個視窗的修正",
    ]
    page.close()


def test_failed_edit_keeps_changes_for_retry(browser, local_service):
    url, store = local_service
    original = comment_payload()
    store.apply("create", original)
    page = browser.new_page(reduced_motion="reduce")
    page.goto(url)
    expect(page.locator("#connection")).to_contain_text("已連線")
    open_discussion(page, "memory")
    page.get_by_role("button", name="編輯留言", exact=True).click()
    dialog = page.get_by_role("dialog")
    dialog.locator("#edit-body").fill("斷線時也要保留")
    dialog.locator("#edit-kind").select_option("objection")
    page.route("**/edit", lambda route: route.abort())
    dialog.get_by_role("button", name="儲存修改").click()
    expect(dialog.locator(".form-status")).to_contain_text("修改草稿已保留")
    assert store.read()["comments"][0]["body"] == original["body"]
    page.reload()
    open_discussion(page, "memory")
    page.get_by_role("button", name="編輯留言", exact=True).click()
    expect(dialog.locator("#edit-body")).to_have_value("斷線時也要保留")
    expect(dialog.locator("#edit-kind")).to_have_value("objection")
    page.unroute("**/edit")
    dialog.get_by_role("button", name="儲存修改").click()
    expect(dialog).not_to_be_visible()
    assert store.read()["comments"][0]["body"] == "斷線時也要保留"
    page.close()


def test_file_reading_and_print_mode(browser, local_service):
    page = browser.new_page()
    page.goto((ROOT / "index.html").as_uri())
    expect(page.locator("#connection")).to_contain_text("唯讀模式")
    expect(page.locator("#offline-help")).to_be_visible()
    open_discussion(page, "memory")
    expect(
        page.locator("#discussion-memory .comment-form button[type=submit]")
    ).to_be_disabled()
    page.goto(local_service[0])
    page.emulate_media(media="print")
    page.evaluate('window.dispatchEvent(new Event("beforeprint"))')
    expect(page.locator(".sidebar")).to_be_hidden()
    expect(page.locator(".toolbar")).to_be_hidden()
    expect(page.locator("#memory .discussion")).to_be_hidden()
    expect(page.locator("#comment-panel")).to_be_hidden()
    expect(page.locator(".panel-toggle")).to_be_hidden()
    assert page.locator("details.coverage").evaluate("node => node.open")
    page.evaluate('window.dispatchEvent(new Event("afterprint"))')
    assert not page.locator("details.coverage").evaluate("node => node.open")
    page.close()


def test_anchor_is_optional_validated_and_idempotent(tmp_path):
    store = SERVER.FeedbackStore(tmp_path / "feedback.json")
    try:
        anchored = comment_payload(
            anchor={
                "block_id": "update-failure-success",
                "quote": "成功只用來修正失敗經驗",
            }
        )
        data = store.apply("create", anchored)
        assert data["comments"][0]["anchor"] == anchored["anchor"]
        assert store.apply("create", anchored)["revision"] == 1
        with pytest.raises(SERVER.RequestError) as conflict:
            store.apply(
                "create",
                anchored | {"anchor": {"block_id": "failure", "quote": "另一段"}},
            )
        assert conflict.value.status == 409
        for invalid in (
            {"block_id": "bad id", "quote": "q"},
            {"block_id": "failure", "quote": "x" * 501},
            {"block_id": "failure"},
            {"block_id": "failure", "quote": "q", "extra": 1},
            "failure",
        ):
            with pytest.raises(SERVER.RequestError):
                store.apply("create", comment_payload(anchor=invalid))
        plain = store.apply("create", comment_payload(anchor=None))["comments"][-1]
        assert "anchor" not in plain
        assert len(store.read()["comments"]) == 2
    finally:
        store.close()


SELECT_LEAD = """() => {
    const lead = document.querySelector('#failure .lead');
    const walker = document.createTreeWalker(lead, NodeFilter.SHOW_TEXT);
    let node = walker.nextNode();
    while (node && node.nodeValue.trim().length < 20) node = walker.nextNode();
    const range = document.createRange();
    range.setStart(node, 2);
    range.setEnd(node, 18);
    const selection = getSelection();
    selection.removeAllRanges();
    selection.addRange(range);
    return { quote: selection.toString().replace(/\\s+/g, ' ').trim(), block: lead.closest('[id]').id };
}"""


def test_docked_panel_follows_reading_and_quotes_selection(browser, local_service):
    url, store = local_service
    page = browser.new_page(
        viewport={"width": 1440, "height": 1000}, reduced_motion="reduce"
    )
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(url)
    expect(page.locator("#connection")).to_contain_text("已連線")
    panel = page.locator("#comment-panel")
    expect(panel).to_be_visible()
    expect(page.locator(".panel-toggle")).to_be_hidden()
    assert page.evaluate(
        "document.querySelector('main').getBoundingClientRect().right <= document.querySelector('#comment-panel').getBoundingClientRect().left + 1"
    )
    page.locator('nav a[href="#memory"]').click()
    expect(page.locator("#discussion-memory")).to_be_visible()
    page.locator('nav a[href="#failure"]').click()
    expect(page.locator("#discussion-failure")).to_be_visible()
    expect(page.locator("#discussion-memory")).to_be_hidden()
    selected = page.evaluate(SELECT_LEAD)
    quote_button = page.locator(".quote-button")
    expect(quote_button).to_be_visible()
    quote_button.click()
    expect(page.locator("#discussion-failure .quote-preview blockquote")).to_have_text(
        selected["quote"]
    )
    expect(page.locator("#panel-follow")).not_to_be_checked()
    page.locator('nav a[href="#memory"]').click()
    expect(page.locator("#discussion-failure")).to_be_visible()
    page.locator("#comment-failure").fill("這句的定義需要例子。")
    page.reload()
    expect(page.locator("#connection")).to_contain_text("已連線")
    open_discussion(page, "failure")
    expect(page.locator("#discussion-failure .quote-preview blockquote")).to_have_text(
        selected["quote"]
    )
    expect(page.locator("#comment-failure")).to_have_value("這句的定義需要例子。")
    page.locator("#discussion-failure .comment-form button[type=submit]").click()
    thread = page.locator("#discussion-failure .thread")
    expect(thread).to_have_count(1)
    expect(page.locator("#discussion-failure .quote-preview")).to_be_hidden()
    saved = store.read()["comments"][0]
    assert saved["anchor"] == {
        "block_id": selected["block"],
        "quote": selected["quote"],
    }
    expect(thread.locator(".thread-quote .quote-text")).to_have_text(selected["quote"])
    page.locator('nav a[href="#memory"]').click()
    thread.locator(".thread-quote").click()
    page.wait_for_function("CSS.highlights.has('comment-quote')")
    assert page.evaluate("""() => {
        const rect = [...CSS.highlights.get('comment-quote')][0].getBoundingClientRect();
        return rect.top >= 0 && rect.bottom <= innerHeight;
    }""")
    page.screenshot(path=str(ARTIFACTS / "panel-quote-1440.png"))
    page.get_by_role("button", name="關閉留言欄").click()
    expect(panel).to_be_hidden()
    expect(page.locator(".panel-toggle")).to_be_visible()
    page.reload()
    expect(panel).to_be_hidden()
    page.locator(".panel-toggle").click()
    expect(panel).to_be_visible()
    assert not errors
    page.close()


def test_narrow_panel_is_a_drawer(browser, local_service):
    url, _ = local_service
    page = browser.new_page(
        viewport={"width": 390, "height": 844}, reduced_motion="reduce"
    )
    page.goto(url)
    expect(page.locator("#connection")).to_contain_text("已連線")
    panel = page.locator("#comment-panel")
    expect(panel).to_be_hidden()
    toggle = page.locator(".panel-toggle")
    expect(toggle).to_be_visible()
    toggle.click()
    expect(panel).to_be_visible()
    page.keyboard.press("Escape")
    expect(panel).to_be_hidden()
    open_discussion(page, "failure")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.screenshot(path=str(ARTIFACTS / "panel-drawer-390.png"))
    page.close()
