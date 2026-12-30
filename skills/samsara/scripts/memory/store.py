"""Samsara memory store: Profile / long-term / project / Note collections.

read(root, collection, project_id=None) -> (records, revision)
update(root, collection, project_id, expected_revision, change, source_ref=None) -> result
export_snapshot(root, selection) -> {"collections": [...]}

Trusted hosts pass memory_root() for user memory, isolated trials supply a temp root.
Storage: UTF-8 JSONL, NFC, fixed key order, non-ASCII unescaped, one LF per
record. Sizes are Unicode code points of the full serialized line incl. LF.
Writes: per-scope flock -> reread -> revision check -> dedupe -> quota ->
same-dir temp + fsync + atomic replace. Failure keeps the old file.
"""

from __future__ import annotations

import fcntl
import hashlib
import json
import os
import re
import tempfile
import unicodedata
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path

# (max records, max chars per record, max total chars) — docs/v2/07-design-baseline.md
LIMITS = {
    "profile": (100, 512, 4000),
    "long-term": (24, 1024, 12000),
    "project": (30, 768, 12000),
    "notes": (16, 640, 6000),
}
FIELDS = ("id", "scope", "content", "created_at", "updated_at")
NOTE_FIELDS = FIELDS + ("observation_count", "project_ref")
PROJECT_ID = re.compile(r"^p-[0-9a-f]{16}$")


class MemoryStoreError(ValueError):
    """Invalid call (bad collection, project id or change)."""


def project_id_for(identity: str) -> str:
    """Opaque id from a confirmed identity (e.g. canonical repo URL/root commit).

    Display names must not become directory names; callers confirm identity first.
    """
    norm = unicodedata.normalize("NFC", identity).strip()
    if not norm:
        raise MemoryStoreError("empty project identity")
    return "p-" + hashlib.sha256(norm.encode()).hexdigest()[:16]


def memory_root() -> Path:
    """Return the host's Samsara memory location without creating it."""
    home = Path.home()
    if not home.is_absolute() or not home.is_dir() or home.resolve() == Path("/"):
        raise MemoryStoreError("valid host home required")
    return home.resolve() / ".samsara" / "memory"


def _path(root: Path, collection: str, project_id: str | None) -> Path:
    if not root.is_absolute() or root.resolve() != root or root == Path("/"):
        raise MemoryStoreError("unlinked absolute root required")
    if root.is_relative_to(Path.home().resolve()) and root != memory_root():
        raise MemoryStoreError("only ~/.samsara/memory is allowed within HOME")
    path = _collection_path(root, collection, project_id)
    for suffix in ("", ".lock", ".sources.json"):
        resource = path.with_name(path.name + suffix)
        if resource.resolve() != resource:
            raise MemoryStoreError("linked collection path")
    return path


def _collection_path(root: Path, collection: str, project_id: str | None) -> Path:
    if collection not in LIMITS:
        raise MemoryStoreError(f"unknown collection: {collection}")
    if collection == "project":
        if not isinstance(project_id, str) or not PROJECT_ID.fullmatch(project_id):
            raise MemoryStoreError(
                "project collection needs a confirmed project_id (see project_id_for)"
            )
        return Path(root) / "projects" / project_id / "memory.jsonl"
    if project_id is not None:
        raise MemoryStoreError(f"{collection} is global; project_id not allowed")
    return Path(root) / f"{collection}.jsonl"


def _norm(text: str) -> str:
    if not isinstance(text, str):
        raise MemoryStoreError("content must be a string")
    text = unicodedata.normalize("NFC", text).strip()
    if not text:
        raise MemoryStoreError("empty content")
    return text


def serialize(record: dict) -> str:
    keys = NOTE_FIELDS if "observation_count" in record else FIELDS
    ordered = {k: record[k] for k in keys}
    line = json.dumps(ordered, ensure_ascii=False, separators=(",", ":"))
    return unicodedata.normalize("NFC", line) + "\n"


def _revision(data: bytes) -> str:
    return "sha256:" + hashlib.sha256(data).hexdigest()


def _load(path: Path) -> tuple[list[dict], str]:
    data = path.read_bytes() if path.exists() else b""
    records = [json.loads(line) for line in data.decode("utf-8").split("\n") if line]
    return records, _revision(data)


def read(
    root, collection: str, project_id: str | None = None
) -> tuple[list[dict], str]:
    return _load(_path(Path(root), collection, project_id))


def limits_of(collection: str, records: list[dict]) -> dict:
    max_n, max_item, max_total = LIMITS[collection]
    lines = [len(serialize(r)) for r in records]
    usage: dict = {
        "count": [len(lines), max_n],
        "item": [max(lines, default=0), max_item],
        "total": [sum(lines), max_total],
    }
    usage["warn"] = [
        k for k in ("count", "item", "total") if usage[k][0] * 5 >= usage[k][1] * 4
    ]
    usage["over"] = [k for k in ("count", "item", "total") if usage[k][0] > usage[k][1]]
    return usage


@contextmanager
def _locked(root: Path, path: Path):
    root.mkdir(mode=0o700, parents=True, exist_ok=True)
    if path.parent != root:
        path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with open(path.with_name(path.name + ".lock"), "a") as fh:
        fcntl.flock(fh, fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(fh, fcntl.LOCK_UN)


def _atomic_write(path: Path, data: bytes, replace=os.replace) -> None:
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.", suffix=".tmp")
    try:
        with os.fdopen(fd, "wb") as fh:
            fh.write(data)
            fh.flush()
            os.fsync(fh.fileno())
        replace(tmp, path)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise


def _now(clock) -> str:
    t = clock() if clock else datetime.now(UTC)
    return t.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def _apply(collection, project_id, records, change, source_ref, ts, gaps):
    """Return (new_records, touched_id, target_count) or None when unchanged."""
    op = change.get("op")
    is_note = collection == "notes"
    scope = "project" if collection == "project" else "global"
    by_id = {r["id"]: i for i, r in enumerate(records)}
    new = [dict(r) for r in records]

    if op == "remove":
        if change.get("id") not in by_id:
            return None
        del new[by_id[change["id"]]]
        return new, change["id"], None

    content = _norm(change.get("content", ""))
    refs = change.get("project_ref", [])
    for ref in refs:
        if not PROJECT_ID.fullmatch(ref):
            raise MemoryStoreError(f"unconfirmed project_ref: {ref}")

    if op == "edit":
        i = by_id.get(change.get("id"))
        if i is None:
            raise MemoryStoreError("edit target not found")
        if any(r["id"] != change["id"] and r["content"] == content for r in records):
            raise MemoryStoreError("duplicate content: propose a merge")
        if new[i]["content"] == content:
            return None
        new[i].update(content=content, updated_at=ts)
        return new, new[i]["id"], None

    if op != "add":
        raise MemoryStoreError(f"unknown op: {op}")

    dup = next((r for r in new if r["content"] == content), None)
    if dup is None:
        rid = (
            change.get("id")
            or "m-"
            + hashlib.sha256(
                f"{collection}\0{project_id or ''}\0{content}".encode()
            ).hexdigest()[:12]
        )
        if rid in by_id:
            raise MemoryStoreError(f"id already used: {rid}")
        rec = {
            "id": rid,
            "scope": scope,
            "content": content,
            "created_at": ts,
            "updated_at": ts,
        }
        if is_note:
            if source_ref is None:
                gaps.append("source_unidentified: note saved with observation_count 0")
            rec.update(
                observation_count=1 if source_ref else 0, project_ref=sorted(set(refs))
            )
        new.append(rec)
        return new, rid, rec.get("observation_count")

    # Duplicate content: only Notes record a new independent observation.
    if not is_note:
        return None
    merged_refs = sorted(set(dup["project_ref"]) | set(refs))
    if source_ref is None:
        gaps.append("source_unidentified: observation_count kept")
        if merged_refs == dup["project_ref"]:
            return None
        dup.update(project_ref=merged_refs, updated_at=ts)
        return new, dup["id"], None
    dup.update(
        observation_count=dup["observation_count"] + 1,
        project_ref=merged_refs,
        updated_at=ts,
    )
    return new, dup["id"], dup["observation_count"]


def update(
    root,
    collection: str,
    project_id: str | None,
    expected_revision: str,
    change: dict,
    source_ref: str | None = None,
    *,
    clock=None,
    replace=os.replace,
) -> dict:
    """status: written | unchanged | conflict | rejected; limits reported always.

    change: {"op": "add", "content", "id"?, "project_ref"?} | {"op": "edit", "id",
    "content"} | {"op": "remove", "id"}. source_ref is the caller's re-checkable
    original-event id; a processed source is never counted twice.
    `replace` is injectable to simulate an interrupted swap.
    """
    path = _path(Path(root), collection, project_id)
    ledger_path = path.with_name(path.name + ".sources.json")
    gaps: list[str] = []
    if not isinstance(source_ref, str) or not source_ref.strip():
        source_ref = None
    else:
        source_ref = _norm(source_ref)
    with _locked(Path(root), path):
        records, revision = _load(path)

        def result(status, recs=records, rev=revision):
            return {
                "status": status,
                "revision": rev,
                "limits": limits_of(collection, recs),
                "gaps": gaps,
            }

        if revision != expected_revision:
            return result("conflict")
        ledger = (
            json.loads(ledger_path.read_text("utf-8")) if ledger_path.exists() else {}
        )
        if source_ref is not None and source_ref in ledger:
            seen = ledger[source_ref]
            rec = next((r for r in records if r["id"] == seen.get("id")), None)
            want = seen.get("count")
            if (
                rec is None
                and seen.get("id") is not None
                and seen.get("op") != "remove"
            ):
                gaps.append(f"source_recorded_write_unconfirmed: {source_ref}")
            elif (
                want is not None
                and rec is not None
                and rec.get("observation_count", 0) < want
            ):
                gaps.append(f"source_recorded_write_unconfirmed: {source_ref}")
            return result("unchanged")

        applied = _apply(
            collection, project_id, records, change, source_ref, _now(clock), gaps
        )
        if applied is None:
            return result("unchanged")
        new, rid, count = applied
        usage = limits_of(collection, new)
        if usage["over"] and change.get("op") != "remove":
            return {
                "status": "rejected",
                "revision": revision,
                "limits": usage,
                "gaps": gaps,
            }

        data = "".join(serialize(r) for r in new).encode("utf-8")
        old_ledger = ledger_path.read_bytes() if ledger_path.exists() else None
        if source_ref is not None:
            # Claim the source before the data swap: a crash in between can only
            # under-count (reported as a gap on replay), never double-count.
            ledger[source_ref] = {"id": rid, "count": count, "op": change.get("op")}
            _atomic_write(
                ledger_path,
                json.dumps(ledger, ensure_ascii=False, sort_keys=True).encode(),
            )
        try:
            _atomic_write(path, data, replace)
        except BaseException:
            if path.exists() and path.read_bytes() == data:
                raise
            if source_ref is not None:
                if old_ledger is None:
                    ledger_path.unlink(missing_ok=True)
                else:
                    _atomic_write(ledger_path, old_ledger)
            raise
        return result("written", new, _revision(data))


def export_snapshot(root, selection) -> dict:
    """selection: iterable of (collection, project_id|None). Keeps collection and
    project identity on every entry so two projects stay distinguishable."""
    out = []
    for collection, project_id in selection:
        records, revision = read(root, collection, project_id)
        out.append(
            {
                "collection": collection,
                "project_id": project_id,
                "revision": revision,
                "records": records,
            }
        )
    return {"collections": out}
