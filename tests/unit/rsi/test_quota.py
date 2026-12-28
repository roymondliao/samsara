import fcntl
import hashlib
import importlib.util
import os
import threading
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
MB = 1_000_000
LIMIT = 100 * MB


@pytest.fixture
def q():
    path = ROOT / "skills/samsara/scripts/rsi/storage/quota.py"
    spec = importlib.util.spec_from_file_location("quota", path)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture
def logs(tmp_path):
    root = tmp_path / "logs"
    root.mkdir()
    return root


def disk_bytes(root):
    """Independent measurement: does not use the module under test."""
    total = 0
    for d, _, files in os.walk(root):
        for f in files:
            total += os.lstat(os.path.join(d, f)).st_size
    return total


def fill(root, rel, n):
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "wb") as f:
        f.truncate(n)  # sparse; st_size is what counts
    return p


def req(op, target, n=3 * MB, expected=None, content=None):
    data = content if content is not None else bytes([len(op) % 251]) * n
    return {
        "operation_id": op,
        "target": target,
        "expected_version": expected,
        "content": data,
        "additional_peak": len(data),
    }


@pytest.fixture
def peaks(q, monkeypatch, logs):
    seen = []
    orig = q._write_chunk

    def observed(f, data):
        orig(f, data)
        seen.append(disk_bytes(logs))

    monkeypatch.setattr(q, "_write_chunk", observed)
    return seen


def test_94mb_two_sequential_3mb_writes(q, logs, peaks):
    fill(logs, "sessions/a.log", 90 * MB)
    fill(logs, "attachments/x.bin", 4 * MB)
    assert disk_bytes(logs) == 94 * MB
    assert q.commit_write(logs, req("w1", "rsi/1.log"))["status"] == "written"
    assert q.commit_write(logs, req("w2", "rsi/2.log"))["status"] == "written"
    assert disk_bytes(logs) == LIMIT
    assert max(peaks) <= LIMIT


def test_exact_limit_and_one_byte_over(q, logs, peaks):
    fill(logs, "existing.log", 97 * MB)
    assert q.commit_write(logs, req("ok", "ok.log"))["status"] == "written"
    assert disk_bytes(logs) == LIMIT and max(peaks) == LIMIT

    other = logs.parent / "logs2"
    other.mkdir()
    fill(other, "existing.log", 97 * MB + 1)
    r = q.commit_write(other, req("over", "over.log"))
    assert (r["status"], r["need"], r["used_before"]) == ("no_space", 1, 97 * MB + 1)
    assert not (other / "over.log").exists()
    assert disk_bytes(other) == 97 * MB + 1


@pytest.mark.parametrize(
    ("reserved", "expected"),
    [(3 * MB, "written"), (3 * MB + 1, "no_space"), (MB - 1, "io_error")],
)
def test_reserved_peak_and_actual_payload(q, logs, peaks, reserved, expected):
    used = 97 * MB
    fill(logs, "existing.log", used)
    request = req("reserve", "payload.log", n=MB)
    request["additional_peak"] = reserved
    result = q.commit_write(logs, request)
    assert result["status"] == expected
    if expected == "written":
        assert result["used_before"] == used
        assert max(peaks) - used == MB <= reserved
        assert max(peaks) <= LIMIT
        assert (logs / "payload.log").read_bytes() == request["content"]
    else:
        assert not peaks and not (logs / "payload.log").exists()
        assert disk_bytes(logs) == used


def test_two_writers_both_observe_96_then_reread_under_lock(q, logs, peaks):
    fill(logs, "existing.log", 96 * MB)
    barrier = threading.Barrier(2)
    pre, results = {}, {}

    def writer(name):
        pre[name] = disk_bytes(logs)
        barrier.wait(timeout=10)
        results[name] = q.commit_write(logs, req(name, f"{name}.log"))

    ts = [threading.Thread(target=writer, args=(n,)) for n in ("A", "B")]
    for t in ts:
        t.start()
    for t in ts:
        t.join()
    assert pre == {"A": 96 * MB, "B": 96 * MB}
    statuses = sorted(r["status"] for r in results.values())
    assert statuses == ["no_space", "written"]
    loser = next(r for r in results.values() if r["status"] == "no_space")
    assert loser["used_before"] == 99 * MB  # re-read, not the pre-lock 96
    assert max(peaks) <= LIMIT and disk_bytes(logs) == 99 * MB


def test_recorder_catches_unlocked_96_102_99(q, logs, peaks, monkeypatch):
    """Mutation: disable the lock; independent recorder must see the 102 peak."""
    fill(logs, "existing.log", 96 * MB)
    monkeypatch.setattr(
        q,
        "_acquire",
        lambda root, t: os.open(root / q.LOCK_NAME, os.O_RDWR | os.O_CREAT),
    )
    barrier = threading.Barrier(2)
    local = threading.local()
    orig_snapshot = q.snapshot

    def synced(root):
        items = orig_snapshot(root)
        if not getattr(local, "done", False):
            local.done = True
            barrier.wait(timeout=10)
        return items

    monkeypatch.setattr(q, "snapshot", synced)
    ts = [
        threading.Thread(target=q.commit_write, args=(logs, req(n, f"{n}.log")))
        for n in ("A", "B")
    ]
    for t in ts:
        t.start()
    for t in ts:
        t.join()
    (logs / "B.log").unlink()  # "cleaned" back down
    trace = [96 * MB] + peaks + [disk_bytes(logs)]
    assert trace[-1] == 99 * MB
    assert max(trace) == 102 * MB > LIMIT  # final value alone would hide this


def test_interrupted_write_keeps_old_value_and_no_residue(q, logs, monkeypatch):
    fill(logs, "existing.log", 50 * MB)
    target = logs / "t.log"
    target.write_bytes(b"old")
    old = hashlib.sha256(b"old").hexdigest()
    before = disk_bytes(logs)
    calls = {"n": 0}
    orig = q._write_chunk

    def crash(f, data):
        calls["n"] += 1
        if calls["n"] == 3:
            raise OSError("disk yanked")
        orig(f, data)

    monkeypatch.setattr(q, "_write_chunk", crash)
    r = q.commit_write(logs, req("w", "t.log", expected=old))
    assert r["status"] == "io_error" and "disk yanked" in r["reason"]
    assert target.read_bytes() == b"old"
    assert disk_bytes(logs) == before
    assert not [p for p in logs.rglob(q.TMP_PREFIX + "*")]

    def boom(f, data):
        raise RuntimeError("killed")

    monkeypatch.setattr(q, "_write_chunk", boom)
    with pytest.raises(RuntimeError):
        q.commit_write(logs, req("w", "t.log", expected=old))
    assert target.read_bytes() == b"old" and disk_bytes(logs) == before

    monkeypatch.setattr(q, "_write_chunk", orig)  # lock was released
    assert q.commit_write(logs, req("w", "t.log", expected=old))["status"] == "written"


def test_residual_temp_is_counted_not_deleted(q, logs):
    fill(logs, "existing.log", 94 * MB)
    stale = fill(logs, "rsi/" + q.TMP_PREFIX + "999-dead", 5 * MB)
    r = q.commit_write(logs, req("w", "rsi/x.log"))
    assert r["status"] == "no_space" and r["used_before"] == 99 * MB
    assert stale.exists()


def test_retry_same_operation_is_not_applied_twice(q, logs):
    first = q.commit_write(logs, req("w", "x.log"))
    again = q.commit_write(logs, req("w", "x.log"))
    assert first["status"] == "written"
    assert (again["status"], again["reason"]) == ("written", "already applied")
    assert again["used_before"] == again["used_after"] == disk_bytes(logs)


def test_version_mismatch_is_conflict(q, logs):
    (logs / "x.log").write_bytes(b"v1")
    r = q.commit_write(logs, req("w", "x.log", expected=None))
    assert r["status"] == "conflict"
    assert (logs / "x.log").read_bytes() == b"v1"


def test_cleanup_uses_one_snapshot_and_rechecks_quota(q, logs):
    fill(logs, "keep.log", 92 * MB)
    fill(logs, "old.log", 5 * MB)
    (logs / "x.log").write_bytes(b"v1")
    v1 = hashlib.sha256(b"v1").hexdigest()
    got = {}

    def policy(inventory, required, protected):
        got.update(
            inv={i["path"]: i["bytes"] for i in inventory},
            required=required,
            protected=protected,
        )
        return [
            ("x.log", "bad"),
            (q.LOCK_NAME, "bad"),
            ("ghost", "bad"),
            ("old.log", "oldest"),
        ]

    request = req("w", "x.log", n=6 * MB, expected=v1)
    request["metadata"] = {
        "old.log": {
            "completed": True,
            "exclusive": True,
            "owner": "old",
            "completed_at": 1,
            "version": q._sha(logs / "old.log"),
        }
    }
    r = q.commit_write(logs, request, cleanup=policy)
    assert got["required"] == 92 * MB + 5 * MB + 2 + 6 * MB - LIMIT
    assert {"x.log", q.LOCK_NAME} <= got["protected"]
    assert got["inv"]["old.log"] == 5 * MB
    assert r["status"] == "written" and r["removed"] == ["old.log"]
    assert (logs / "keep.log").exists() and disk_bytes(logs) == 98 * MB

    r2 = q.commit_write(
        logs,
        req("w2", "y.log", n=5 * MB),
        cleanup=lambda i, n, p: [("x.log", "protected")],
    )
    assert r2["status"] == "no_space" and r2["removed"] == []


def test_unsafe_inputs_are_refused(q, logs, monkeypatch, tmp_path):
    assert q.commit_write(logs, req("w", "../x.log"))["status"] == "io_error"
    assert q.commit_write(logs, req("w", "/etc/x"))["status"] == "io_error"
    bad = req("w", "x.log")
    bad["additional_peak"] = 1
    assert q.commit_write(logs, bad)["status"] == "io_error"

    (logs / "link").symlink_to(tmp_path)
    r = q.commit_write(logs, req("w", "x.log"))
    assert r["status"] == "io_error" and "symlink" in r["reason"]
    assert not (logs / "x.log").exists()

    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))
    assert q.commit_write(home, req("w", "x.log"))["status"] == "io_error"
    assert not (home / "x.log").exists()

    home_logs = home / ".samsara/logs"
    home_logs.mkdir(parents=True)
    obs_target = f"rsi/observations/{'a' * 64}/obs-{'b' * 64}.json"
    assert q.commit_write(home_logs, req("w", "x.log", n=4))["status"] == "io_error"
    assert (
        q.commit_write(home_logs, {"startup": True, "target": obs_target})["status"]
        == "io_error"
    )
    assert not (home_logs / "x.log").exists()
    assert (
        q.commit_write(home_logs, req("obs", obs_target, content=b"{}"))["status"]
        == "written"
    )
    existing = fill(home_logs, "keep.log", LIMIT - 2)
    meta = {
        "keep.log": {
            "completed": True,
            "exclusive": True,
            "owner": "old",
            "completed_at": 1,
            "version": q._sha(existing),
        }
    }
    full_req = req(
        "obs2",
        f"rsi/observations/{'a' * 64}/obs-{'c' * 64}.json",
        content=b"{}",
    )
    full_req["metadata"] = meta
    no_space = q.commit_write(
        home_logs,
        full_req,
        cleanup=lambda items, need, protected: [("keep.log", "old")],
    )
    assert no_space["status"] == "no_space" and no_space["removed"] == []
    assert existing.exists()


def test_lock_unavailable_is_conflict(q, logs):
    fd = os.open(logs / q.LOCK_NAME, os.O_RDWR | os.O_CREAT)
    fcntl.flock(fd, fcntl.LOCK_EX)
    try:
        r = q.commit_write(logs, req("w", "x.log"), lock_timeout=0.05)
    finally:
        os.close(fd)
    assert r["status"] == "conflict" and not (logs / "x.log").exists()


def test_replace_peak_includes_old_file(q, logs, peaks):
    fill(logs, "old", 5 * MB)
    fill(logs, "rest", 91 * MB)
    old = q._sha(logs / "old")
    assert (
        q.commit_write(logs, req("first", "old", 5 * MB, old))["status"] == "no_space"
    )
    assert (
        q.commit_write(logs, req("second", "old", 4 * MB, old))["status"] == "written"
    )
    assert max(peaks) == LIMIT and disk_bytes(logs) == 95 * MB


def test_changed_ownership_at_cleanup(q, logs):
    fill(logs, "other", LIMIT)
    file = logs / "old"
    file.write_bytes(b"a")
    meta = {
        "completed": True,
        "exclusive": True,
        "completed_at": 1,
        "owner": "old",
        "version": q._sha(file),
    }

    def plan(items, required, protected):
        file.write_bytes(b"b")
        return [("old", "stale")]

    result = q.commit_write(logs, {"startup": True, "metadata": {"old": meta}}, plan)
    assert result["status"] == "no_space" and file.read_bytes() == b"b"


def _process_writer(logs, name, gate, output):
    from skills.samsara.scripts.rsi.storage.quota import commit_write

    before = disk_bytes(logs)
    gate.wait(timeout=20)
    result = commit_write(logs, req(name, name + ".log"))
    output.put((before, result["status"], result["used_before"]))


def test_independent_processes_observe_same_usage_then_serialize(logs):
    from multiprocessing import get_context

    context = get_context("spawn")
    fill(logs, "existing.log", 96 * MB)
    gate = context.Barrier(2)
    output = context.Queue()
    writers = [
        context.Process(target=_process_writer, args=(logs, name, gate, output))
        for name in ("one", "two")
    ]
    for worker in writers:
        worker.start()
    for worker in writers:
        worker.join(25)
        assert worker.exitcode == 0
    assert sorted(output.get(timeout=5) for _ in writers) == [
        (96 * MB, "no_space", 99 * MB),
        (96 * MB, "written", 96 * MB),
    ]
    assert disk_bytes(logs) == 99 * MB
