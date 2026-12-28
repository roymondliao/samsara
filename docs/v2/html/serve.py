"""Local document server with file-backed section discussions."""

from __future__ import annotations

import argparse
import copy
import fcntl
import json
import os
import re
import tempfile
import threading
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent
DOCUMENT_ID = "samsara-v2-design-discussion"
KINDS = {"question", "proposal", "objection", "support"}
SECTIONS = set(
    re.findall(r'data-section="([a-z-]+)"', (ROOT / "index.html").read_text())
)
MAX_BODY = 100_000
IDENTIFIER = re.compile(r"^[a-zA-Z0-9-]{8,80}$")


class RequestError(Exception):
    def __init__(self, message: str, status: int = 400) -> None:
        super().__init__(message)
        self.status = status


def text_field(data: dict, key: str, limit: int) -> str:
    value = data.get(key)
    if not isinstance(value, str) or not value.strip() or len(value) > limit:
        raise RequestError(f"{key} 必須是 1–{limit} 字元的文字。")
    return value.strip()


def identifier(data: dict) -> str:
    value = text_field(data, "id", 80)
    if not IDENTIFIER.fullmatch(value):
        raise RequestError("留言識別碼格式不正確。")
    return value


BLOCK_ID = re.compile(r"^[A-Za-z][A-Za-z0-9_-]{0,119}$")


def anchor_field(value: object) -> dict:
    """Validate the optional quoted passage a new comment points at."""
    if not isinstance(value, dict) or set(value) != {"block_id", "quote"}:
        raise RequestError("引用必須包含 block_id 與 quote。")
    block = text_field(value, "block_id", 120)
    if not BLOCK_ID.fullmatch(block):
        raise RequestError("引用的區塊識別碼格式不正確。")
    return {"block_id": block, "quote": text_field(value, "quote", 500)}


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


class FeedbackStore:
    def __init__(self, path: Path) -> None:
        self.path = path.resolve()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.lock = threading.Lock()
        self.file_lock = self.path.with_suffix(".lock").open("a+")
        try:
            fcntl.flock(self.file_lock.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            self.file_lock.close()
            raise RuntimeError(
                "已有服務使用這份留言檔，請使用原服務或先將它停止。"
            ) from None
        try:
            if not self.path.exists():
                self._write(
                    {
                        "schema_version": 1,
                        "document_id": DOCUMENT_ID,
                        "revision": 0,
                        "comments": [],
                    }
                )
            self.read()
        except Exception:
            self.close()
            raise

    def close(self) -> None:
        self.file_lock.close()

    def _read(self) -> dict:
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
            if (
                not isinstance(data, dict)
                or data.get("schema_version") != 1
                or data.get("document_id") != DOCUMENT_ID
            ):
                raise ValueError("wrong document or schema")
            if type(data.get("revision")) is not int or not isinstance(
                data.get("comments"), list
            ):
                raise ValueError("invalid feedback")
            for comment in data["comments"]:
                if not isinstance(comment, dict) or not all(
                    key in comment
                    for key in (
                        "id",
                        "section_id",
                        "body",
                        "author",
                        "kind",
                        "document_revision",
                        "created_at",
                        "status",
                        "version",
                        "replies",
                    )
                ):
                    raise ValueError("invalid comment")
                if comment["status"] not in ("open", "resolved") or not isinstance(
                    comment["replies"], list
                ):
                    raise ValueError("invalid comment state")
            return data
        except (OSError, ValueError, TypeError) as exc:
            raise RuntimeError(
                "留言檔無法讀取或格式不正確；原檔保留，未自動覆寫。"
            ) from exc

    def read(self) -> dict:
        with self.lock:
            return self._read()

    def _write(self, data: dict) -> None:
        temporary = None
        try:
            with tempfile.NamedTemporaryFile(
                "w",
                encoding="utf-8",
                dir=self.path.parent,
                prefix=".feedback-",
                suffix=".tmp",
                delete=False,
            ) as handle:
                temporary = Path(handle.name)
                json.dump(data, handle, ensure_ascii=False, indent=2)
                handle.write("\n")
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(temporary, self.path)
        finally:
            if temporary is not None:
                temporary.unlink(missing_ok=True)

    def apply(
        self,
        action: str,
        payload: dict,
        comment_id: str | None = None,
        reply_id: str | None = None,
    ) -> dict:
        with self.lock:
            data = self._read()
            before = copy.deepcopy(data)
            if action == "create":
                section = text_field(payload, "section_id", 80)
                if section not in SECTIONS:
                    raise RequestError("找不到這個討論章節。")
                kind = text_field(payload, "kind", 20)
                if kind not in KINDS:
                    raise RequestError("留言類型不正確。")
                entry = {
                    "id": identifier(payload),
                    "section_id": section,
                    "section_title": text_field(payload, "section_title", 200),
                    "document_revision": text_field(payload, "document_revision", 80),
                    "body": text_field(payload, "body", 10_000),
                    "author": text_field(payload, "author", 80),
                    "kind": kind,
                }
                if payload.get("anchor") is not None:
                    entry["anchor"] = anchor_field(payload["anchor"])
                existing = next(
                    (c for c in data["comments"] if c["id"] == entry["id"]), None
                )
                if existing:
                    if any(existing.get(key) != value for key, value in entry.items()):
                        raise RequestError("相同識別碼已有不同內容，請重新讀取。", 409)
                    return data
                entry.update(
                    created_at=now(),
                    status="open",
                    version=1,
                    replies=[],
                    status_history=[],
                )
                data["comments"].append(entry)
            else:
                comment = next(
                    (c for c in data["comments"] if c["id"] == comment_id), None
                )
                if comment is None:
                    raise RequestError("找不到這則留言。", 404)
                if action == "reply":
                    reply = {
                        "id": identifier(payload),
                        "author": text_field(payload, "author", 80),
                        "body": text_field(payload, "body", 10_000),
                        "document_revision": text_field(
                            payload, "document_revision", 80
                        ),
                    }
                    existing = next(
                        (r for r in comment["replies"] if r["id"] == reply["id"]), None
                    )
                    if existing:
                        if any(
                            existing.get(key) != value for key, value in reply.items()
                        ):
                            raise RequestError("相同回覆識別碼已有不同內容。", 409)
                        return data
                    reply["created_at"] = now()
                    comment["replies"].append(reply)
                    if comment["status"] == "resolved":
                        comment.setdefault("status_history", []).append(
                            {
                                "status": "open",
                                "author": reply["author"],
                                "at": now(),
                                "reason": "new_reply",
                                "document_revision": reply["document_revision"],
                            }
                        )
                    comment["status"] = "open"
                elif action == "edit":
                    if (
                        type(payload.get("expected_version")) is not int
                        or payload["expected_version"] != comment["version"]
                    ):
                        raise RequestError(
                            "討論已有更新；請載入最新版本並確認後再儲存，避免覆蓋其他修改。",
                            409,
                        )
                    message = comment
                    if reply_id is not None:
                        message = next(
                            (r for r in comment["replies"] if r["id"] == reply_id), None
                        )
                        if message is None:
                            raise RequestError("找不到這則回覆。", 404)
                    changes = {"body": text_field(payload, "body", 10_000)}
                    if reply_id is None:
                        changes["kind"] = text_field(payload, "kind", 20)
                        if changes["kind"] not in KINDS:
                            raise RequestError("留言類型不正確。")
                    elif "kind" in payload:
                        raise RequestError("回覆沒有留言類型。")
                    editor = text_field(payload, "author", 80)
                    revision = text_field(payload, "document_revision", 80)
                    if any(message[key] != value for key, value in changes.items()):
                        edited_at = now()
                        history = {key: message[key] for key in changes}
                        history.update(
                            edited_at=edited_at,
                            editor=editor,
                            document_revision=revision,
                            previous_version=comment["version"],
                        )
                        message.setdefault("edit_history", []).append(history)
                        message.update(changes)
                        message.update(
                            edited_at=edited_at,
                            edited_by=editor,
                            edited_document_revision=revision,
                        )
                        if comment["status"] == "resolved":
                            comment.setdefault("status_history", []).append(
                                {
                                    "status": "open",
                                    "author": editor,
                                    "at": edited_at,
                                    "reason": "message_edited",
                                    "document_revision": revision,
                                }
                            )
                            comment["status"] = "open"
                elif action == "status":
                    if (
                        type(payload.get("expected_version")) is not int
                        or payload["expected_version"] != comment["version"]
                    ):
                        raise RequestError("討論已有更新，請重新讀取後再標記。", 409)
                    status = payload.get("status")
                    if status not in ("open", "resolved"):
                        raise RequestError("討論狀態不正確。")
                    author = text_field(payload, "author", 80)
                    revision = text_field(payload, "document_revision", 80)
                    if comment["status"] != status:
                        comment["status"] = status
                        comment.setdefault("status_history", []).append(
                            {
                                "status": status,
                                "author": author,
                                "at": now(),
                                "document_revision": revision,
                            }
                        )
                else:
                    raise RequestError("不支援的操作。", 404)
                if data != before:
                    comment["version"] += 1
                    comment["updated_at"] = now()
            if data != before:
                data["revision"] += 1
                self._write(data)
            return data


class DiscussionServer(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, address: tuple[str, int], store: FeedbackStore) -> None:
        self.store = store
        super().__init__(address, Handler)


class Handler(BaseHTTPRequestHandler):
    @property
    def discussion_server(self) -> DiscussionServer:
        if not isinstance(self.server, DiscussionServer):
            raise TypeError("Handler requires a DiscussionServer")
        return self.server

    def _respond(self, status: int, body: bytes, content_type: str) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'",
        )
        self.end_headers()
        self.wfile.write(body)

    def _json(self, status: int, data: dict) -> None:
        self._respond(
            status,
            json.dumps(data, ensure_ascii=False).encode(),
            "application/json; charset=utf-8",
        )

    def _valid_host(self) -> bool:
        port = self.discussion_server.server_port
        if self.headers.get("Host") not in (f"127.0.0.1:{port}", f"localhost:{port}"):
            self._json(403, {"error": "僅接受本機網址。"})
            return False
        return True

    def do_GET(self) -> None:
        if not self._valid_host():
            return
        path = urlsplit(self.path).path
        if path == "/api/feedback":
            try:
                self._json(200, self.discussion_server.store.read())
            except RuntimeError as exc:
                self._json(500, {"error": str(exc)})
            return
        files = {
            "/": (ROOT / "index.html", "text/html"),
            "/index.html": (ROOT / "index.html", "text/html"),
            "/styles.css": (ROOT / "styles.css", "text/css"),
            "/discussion.js": (ROOT / "discussion.js", "text/javascript"),
            "/research/pstack/index.html": (
                ROOT.parent.parent / "research/pstack/index.html",
                "text/html",
            ),
        }
        references = [
            "README.md",
            "01-philosophy.md",
            "02-method.md",
            "04-skills-subagents.md",
            "05-validation.md",
            "06-components.md",
            "90-open-questions.md",
            "right_sized_implementation.md",
            "components/01-method-planning.md",
            "components/02-skill-verification.md",
        ]
        files.update(
            {"/" + name: (ROOT.parent / name, "text/plain") for name in references}
        )
        item = files.get(path)
        if item is None or not item[0].is_file():
            self._json(404, {"error": "找不到檔案。"})
            return
        self._respond(200, item[0].read_bytes(), item[1] + "; charset=utf-8")

    def _mutate(self) -> None:
        if not self._valid_host():
            return
        origin = self.headers.get("Origin")
        if origin != "http://" + self.headers.get("Host", ""):
            self._json(403, {"error": "請從同一本機討論頁送出留言。"})
            return
        try:
            if self.headers.get_content_type() != "application/json":
                raise RequestError("只接受 JSON。", 415)
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length <= MAX_BODY:
                raise RequestError("請求內容過大或為空。", 413)
            payload = json.loads(self.rfile.read(length))
            if not isinstance(payload, dict):
                raise RequestError("請求格式不正確。")
            path = urlsplit(self.path).path
            if self.command == "POST" and path == "/api/comments":
                result = self.discussion_server.store.apply("create", payload)
            else:
                edit = re.fullmatch(
                    r"/api/comments/([a-zA-Z0-9-]{8,80})(?:/replies/([a-zA-Z0-9-]{8,80}))?/edit",
                    path,
                )
                if self.command == "PATCH" and edit:
                    result = self.discussion_server.store.apply(
                        "edit", payload, edit[1], edit[2]
                    )
                else:
                    match = re.fullmatch(
                        r"/api/comments/([a-zA-Z0-9-]{8,80})(/replies)?", path
                    )
                    if not match or not (
                        (self.command == "POST" and match[2])
                        or (self.command == "PATCH" and not match[2])
                    ):
                        raise RequestError("找不到操作。", 404)
                    result = self.discussion_server.store.apply(
                        "reply" if match[2] else "status", payload, match[1]
                    )
            self._json(200, result)
        except RequestError as exc:
            self._json(exc.status, {"error": str(exc)})
        except ValueError, UnicodeError:
            self._json(400, {"error": "JSON 或長度格式不正確。"})
        except OSError, RuntimeError:
            self._json(
                500,
                {
                    "error": "留言未能儲存。請保留輸入內容並檢查本機服務與 feedback.json；現有資料未被重設。"
                },
            )

    do_POST = _mutate
    do_PATCH = _mutate


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8766)
    args = parser.parse_args()
    if not 1 <= args.port <= 65535:
        parser.error("port 必須介於 1 到 65535。")
    store = FeedbackStore(ROOT / "feedback.json")
    try:
        server = DiscussionServer(("127.0.0.1", args.port), store)
    except Exception:
        store.close()
        raise
    print(f"Samsara V2 討論頁：http://127.0.0.1:{args.port}/", flush=True)
    print(f"留言檔案：{store.path}\n按 Ctrl+C 停止服務；留言會保留。", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
        store.close()


if __name__ == "__main__":
    main()
