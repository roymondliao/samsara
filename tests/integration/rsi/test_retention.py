import hashlib
import importlib.util
import json
import os
import runpy
import threading
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
MB = 1_000_000
LIMIT = 100 * MB


def load(rel, name):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture
def q():
    return load("skills/samsara/scripts/rsi/storage/quota.py", "quota")


@pytest.fixture
def pol():
    return load("skills/samsara/scripts/rsi/retention/policy.py", "policy")


@pytest.fixture
def logs(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path / "home"))  # never the real HOME
    (tmp_path / "home").mkdir()
    root = tmp_path / "logs"
    root.mkdir()
    return root


def disk_bytes(root):
    """Independent of quota.py."""
    return sum(
        os.lstat(os.path.join(d, f)).st_size
        for d, _, files in os.walk(root)
        for f in files
    )


def zero_sha(n):
    h = hashlib.sha256()
    block = bytes(1 << 20)
    while n:
        k = min(n, len(block))
        h.update(block[:k])
        n -= k
    return h.hexdigest()


def fill(root, rel, n, **meta):
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "wb") as f:
        f.truncate(n)
    base = {
        "owner": "rsi",
        "completed": True,
        "exclusive": True,
        "completed_at": 1,
        "version": zero_sha(n),
    }
    base.update(meta)
    return rel, base


def req(op, target, n=3 * MB, **extra):
    data = bytes([7]) * n
    out = {
        "operation_id": op,
        "target": target,
        "expected_version": None,
        "content": data,
        "additional_peak": n,
    }
    out.update(extra)
    return out


def row(path, n, at, **kw):
    r = {
        "path": path,
        "bytes": n,
        "temp": False,
        "identity": (0, 0, 0),
        "owner": "rsi",
        "completed": True,
        "exclusive": True,
        "completed_at": at,
        "version": "v",
    }
    r.update(kw)
    return r


# --- pure policy -----------------------------------------------------------


def test_order_oldest_then_path_and_stops_when_covered(pol):
    inv = [row("c", 5, 2), row("b", 5, 1), row("a", 5, 1), row("d", 5, 3)]
    assert [p for p, _ in pol.select_removals(inv, 8, frozenset())] == ["a", "b"]


def test_unclear_rows_are_never_selected(pol):
    inv = [
        row("p", 9, 0),
        row("run", 9, 0, completed=False),
        row("shared", 9, 0, exclusive=False),
        row("tmp", 9, 0, temp=True),
        row("noown", 9, 0, owner=""),
        row("nover", 9, 0, version=None),
        row("noat", 9, 0, completed_at=None),
        {"path": "bare", "bytes": 9},
        row("ok", 9, 5),
    ]
    ex = pol.explain(inv, 9, {"p"})
    assert ex["plan"][0][0] == "ok" and len(ex["plan"]) == 1
    assert dict(ex["skipped"])["shared"] == "shared or unknown ownership"
    assert len(ex["skipped"]) == 8


def test_insufficient_or_zero_need_selects_nothing(pol):
    inv = [row("a", 5, 1)]
    assert pol.select_removals(inv, 6, frozenset()) == []
    assert pol.select_removals(inv, 0, frozenset()) == []
    assert pol.explain(inv, 6, ())["freeable"] == 5


# --- through the transaction ------------------------------------------


def test_external_overflow_startup_removes_oldest_only(q, pol, logs):
    meta = dict(
        [
            fill(logs, "old.log", 60 * MB, completed_at=1),
            fill(logs, "mid.log", 30 * MB, completed_at=2),
            fill(logs, "run.log", 20 * MB, completed=False),
        ]
    )
    assert disk_bytes(logs) == 110 * MB  # external, uncontrolled overflow
    r = q.commit_write(logs, {"startup": True, "metadata": meta}, pol.select_removals)
    assert r["status"] == "ready" and r["removed"] == ["old.log"]
    assert (logs / "run.log").exists() and (logs / "mid.log").exists()
    assert disk_bytes(logs) == 50 * MB == r["used_after"]


def test_only_protected_refuses_and_read_only_tools_still_run(
    q, pol, logs, tmp_path, monkeypatch
):
    meta = dict(
        [
            fill(logs, "run.log", 60 * MB, completed=False),
            fill(logs, "att/shared.bin", 30 * MB, exclusive=False),
            fill(logs, "keep.log", 11 * MB),
        ]
    )
    before = sorted(p.as_posix() for p in logs.rglob("*") if p.is_file())
    for request in ({"startup": True}, req("w", "new.log")):
        request = {**request, "metadata": meta, "protected": {"keep.log"}}
        r = q.commit_write(logs, request, pol.select_removals)
        assert r["status"] == "no_space" and r["removed"] == []
    assert (
        sorted(
            p.as_posix()
            for p in logs.rglob("*")
            if p.is_file()
            if p.name != ".quota.lock"
        )
        == before
    )
    assert not (logs / "new.log").exists()
    # comparison is read-only and unaffected by the stopped writes.
    monkeypatch.chdir(tmp_path)
    compare = runpy.run_path(
        str(ROOT / "skills/samsara/tools/compare-observations/scripts/compare.py")
    )["compare"]
    data = json.loads((ROOT / "tests/fixtures/observations.json").read_text())
    assert (
        compare(data["baseline"], data["candidate"], data["traces"])
        == data["expected_outputs"]["comparable_a_to_b"]
    )


def test_failed_delete_keeps_file_then_retry_writes(q, pol, logs, monkeypatch):
    meta = dict(
        [fill(logs, "old.log", 10 * MB), fill(logs, "x.log", 89 * MB, completed=False)]
    )
    real = q.os.unlink

    def failing(p, *a, **k):
        if str(p).endswith("old.log"):
            raise PermissionError("injected")
        return real(p, *a, **k)

    monkeypatch.setattr(q.os, "unlink", failing)
    r = q.commit_write(logs, req("w", "new.log", metadata=meta), pol.select_removals)
    assert r["status"] == "no_space" and r["removed"] == []
    assert (logs / "old.log").exists() and not (logs / "new.log").exists()
    monkeypatch.setattr(q.os, "unlink", real)
    r = q.commit_write(logs, req("w", "new.log", metadata=meta), pol.select_removals)
    assert r["status"] == "written" and r["removed"] == ["old.log"]
    assert (
        disk_bytes(logs)
        == r["used_after"]
        == 92 * MB + os.lstat(logs / ".quota.lock").st_size
    )


def test_interrupted_cleanup_recounts_from_disk(q, pol, logs, monkeypatch):
    meta = dict(
        [
            fill(logs, "a.log", 30 * MB, completed_at=1),
            fill(logs, "b.log", 30 * MB, completed_at=2),
            fill(logs, "c.log", 45 * MB, completed=False),
        ]
    )
    real = q.os.unlink

    def crash_after_first(p, *a, **k):
        real(p, *a, **k)
        raise KeyboardInterrupt  # process dies mid-cleanup

    monkeypatch.setattr(q.os, "unlink", crash_after_first)
    with pytest.raises(KeyboardInterrupt):
        q.commit_write(
            logs,
            {"startup": True, "metadata": meta},
            lambda i, n, p: pol.select_removals(i, n + 30 * MB, p),
        )
    monkeypatch.setattr(q.os, "unlink", real)
    assert not (logs / "a.log").exists() and (logs / "b.log").exists()
    r = q.commit_write(
        logs, {"startup": True, "metadata": meta}, pol.select_removals
    )  # lock was released; real recount
    assert r["status"] == "ready" and r["removed"] == []
    assert r["used_after"] == disk_bytes(logs)


def test_outside_link_target_untouched(q, pol, logs, tmp_path):
    outside = tmp_path / "outside.dat"
    outside.write_bytes(b"x" * 1000)
    meta = dict([fill(logs, "old.log", 101 * MB)])
    (logs / "link.log").symlink_to(outside)
    meta["link.log"] = {
        "owner": "rsi",
        "completed": True,
        "exclusive": True,
        "completed_at": 0,
        "version": "x",
    }
    r = q.commit_write(logs, {"startup": True, "metadata": meta}, pol.select_removals)
    assert r["status"] == "io_error" and r["removed"] == []
    assert outside.read_bytes() == b"x" * 1000
    assert (logs / "link.log").is_symlink() and (logs / "old.log").exists()


def test_shared_attachment_and_protected_candidate_skipped(q, pol, logs):
    meta = dict(
        [
            fill(logs, "att/shared.png", 40 * MB, completed_at=0, exclusive=False),
            fill(logs, "guard.log", 40 * MB, completed_at=1),
            fill(logs, "next.log", 25 * MB, completed_at=2),
        ]
    )
    r = q.commit_write(
        logs,
        {"startup": True, "metadata": meta, "protected": {"guard.log"}},
        pol.select_removals,
    )
    assert r["status"] == "ready" and r["removed"] == ["next.log"]
    assert (logs / "att/shared.png").exists() and (logs / "guard.log").exists()


def test_stale_metadata_version_not_deleted(q, pol, logs):
    rel, m = fill(logs, "old.log", 20 * MB)
    m["version"] = "0" * 64  # file changed since metadata was produced
    fill(logs, "big.log", 85 * MB, completed=False)
    r = q.commit_write(
        logs, {"startup": True, "metadata": {rel: m}}, pol.select_removals
    )
    assert r["status"] == "no_space" and (logs / "old.log").exists()


def test_concurrent_writers_rereserve_after_cleanup(q, pol, logs):
    meta = dict(
        [
            fill(logs, "old.log", 4 * MB),
            fill(logs, "base.log", 92 * MB, completed=False),
        ]
    )
    results, gate = {}, threading.Barrier(2)

    def go(name):
        gate.wait()
        results[name] = q.commit_write(
            logs, req(name, f"{name}.log", metadata=meta), pol.select_removals
        )

    ts = [threading.Thread(target=go, args=(n,)) for n in ("a", "b")]
    for t in ts:
        t.start()
    for t in ts:
        t.join()
    assert {r["status"] for r in results.values()} == {"written"}
    removed = [p for r in results.values() for p in r["removed"]]
    assert removed == ["old.log"]  # exactly one transaction cleaned
    assert disk_bytes(logs) <= LIMIT
    assert all(r["used_after"] <= LIMIT for r in results.values())
