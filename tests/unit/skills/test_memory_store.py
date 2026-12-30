"""memory partitions, triple quotas, revision conflicts, source dedupe,
atomic replace. All writes go to tmp_path; no real home is touched."""

import importlib.util
import json
import threading
from datetime import UTC, datetime
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
CLOCK = lambda: datetime(2026, 12, 25, 8, 0, tzinfo=UTC)  # noqa: E731


@pytest.fixture
def m():
    path = ROOT / "skills/samsara/scripts/memory/store.py"
    spec = importlib.util.spec_from_file_location("store", path)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture
def pa(m):
    return m.project_id_for("project-a")


@pytest.fixture
def pb(m):
    return m.project_id_for("project-b")


def pid_for(m, coll, pa):
    return pa if coll == "project" else None


def add(m, root, coll, pid, content, source=None, **extra):
    _, rev = m.read(root, coll, pid)
    return m.update(
        root,
        coll,
        pid,
        rev,
        {"op": "add", "content": content, **extra},
        source,
        clock=CLOCK,
    )


def padded(m, coll, i, line_len):
    """Content whose serialized line (incl. LF) is exactly line_len code points."""
    rec = {
        "id": "m-000000000000",
        "scope": "project" if coll == "project" else "global",
        "content": f"{i:03d}",
        "created_at": "2026-12-25T08:00:00Z",
        "updated_at": "2026-12-25T08:00:00Z",
    }
    if coll == "notes":
        rec.update(observation_count=1, project_ref=[])
    return f"{i:03d}" + "a" * (line_len - len(m.serialize(rec)))


def src(coll, i):
    return f"evt-{i}" if coll == "notes" else None


@pytest.mark.parametrize("coll", ["profile", "long-term", "project", "notes"])
def test_item_limit_exact_ok_plus_one_rejected(m, tmp_path, pa, coll):
    pid = pid_for(m, coll, pa)
    _, item, _ = m.LIMITS[coll]
    r = add(m, tmp_path, coll, pid, padded(m, coll, 0, item), src(coll, 0))
    assert r["status"] == "written" and r["limits"]["item"] == [item, item]
    assert "item" in r["limits"]["warn"]
    before = m._path(tmp_path, coll, pid).read_bytes()
    r = add(m, tmp_path, coll, pid, padded(m, coll, 1, item + 1), src(coll, 1))
    assert r["status"] == "rejected" and "item" in r["limits"]["over"]
    assert m._path(tmp_path, coll, pid).read_bytes() == before


@pytest.mark.parametrize(
    "coll,line",
    [("profile", 500), ("long-term", 1000), ("project", 750), ("notes", 600)],
)
def test_total_limit_warns_at_80_and_accepts_exact(m, tmp_path, pa, coll, line):
    pid = pid_for(m, coll, pa)
    _, _, total = m.LIMITS[coll]
    n = total // line
    for i in range(n):
        r = add(m, tmp_path, coll, pid, padded(m, coll, i, line), src(coll, i))
        assert r["status"] == "written"
        used = (i + 1) * line
        assert r["limits"]["total"] == [used, total]
        assert ("total" in r["limits"]["warn"]) == (used * 5 >= total * 4)
    r = add(m, tmp_path, coll, pid, "x", src(coll, 999))
    assert r["status"] == "rejected" and r["limits"]["over"] == ["total"]
    assert len(m.read(tmp_path, coll, pid)[0]) == n


@pytest.mark.parametrize("coll", ["profile", "long-term", "project", "notes"])
def test_count_limit_independent_of_size(m, tmp_path, pa, coll, monkeypatch):
    pid = pid_for(m, coll, pa)
    _, item, _ = m.LIMITS[coll]
    monkeypatch.setitem(m.LIMITS, coll, (5, item, 10**6))
    for i in range(5):
        r = add(m, tmp_path, coll, pid, f"rule {i}", src(coll, i))
        assert r["status"] == "written"
        assert ("count" in r["limits"]["warn"]) == (i + 1 >= 4)
    assert add(m, tmp_path, coll, pid, "rule 5", src(coll, 5))["status"] == "rejected"


def test_nfc_fixed_order_unescaped_and_codepoint_size(m, tmp_path):
    r = add(m, tmp_path, "profile", None, "  Cafe\u0301 測試\n第二行  ")
    raw = m._path(tmp_path, "profile", None).read_text("utf-8")
    assert (
        raw.endswith("\n") and raw.count("\n") == 1
    )  # content LF is escaped inside JSON
    assert "Café 測試\\n第二行" in raw and "\\u" not in raw
    rec = json.loads(raw)
    assert list(rec) == ["id", "scope", "content", "created_at", "updated_at"]
    assert rec["created_at"] == rec["updated_at"] == "2026-12-25T08:00:00Z"
    assert r["limits"]["total"][0] == len(raw)  # code points, not bytes
    assert len(raw.encode()) > len(raw)
    # NFD input of the same text is the same record → unchanged.
    assert (
        add(m, tmp_path, "profile", None, "Cafe\u0301 測試\n第二行")["status"]
        == "unchanged"
    )


def test_note_fields_and_order(m, tmp_path, pa):
    add(m, tmp_path, "notes", None, "觀察", "evt-1", project_ref=[pa])
    rec = json.loads(m._path(tmp_path, "notes", None).read_text("utf-8"))
    assert list(rec) == [
        "id",
        "scope",
        "content",
        "created_at",
        "updated_at",
        "observation_count",
        "project_ref",
    ]
    assert rec["observation_count"] == 1 and rec["project_ref"] == [pa]


def test_host_memory_is_lazy_and_separate_from_native_memory(
    m, tmp_path, monkeypatch, pa
):
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))
    native = home / ".claude" / "memory"
    native.parent.mkdir()
    native.write_text("native preference")
    root = m.memory_root()
    assert root == home / ".samsara/memory"
    records, revision = m.read(root, "profile")
    assert not records and not (home / ".samsara").exists()

    for forbidden in (
        home,
        home / ".samsara",
        home / ".samsara/logs",
        native.parent,
        home / ".codex",
    ):
        with pytest.raises(m.MemoryStoreError):
            m.read(forbidden, "profile")
        with pytest.raises(m.MemoryStoreError):
            m.update(
                forbidden, "profile", None, revision, {"op": "add", "content": "x"}
            )

    assert add(m, root, "project", pa, "Local only")["status"] == "written"
    assert (root / "projects" / pa / "memory.jsonl").is_file()
    assert root.stat().st_mode & 0o077 == 0
    assert add(m, root, "profile", None, "Samsara preference")["status"] == "written"
    saved = m.export_snapshot(m.memory_root(), [("profile", None)])
    assert saved["collections"][0]["records"][0]["content"] == "Samsara preference"
    assert not (home / ".samsara/logs").exists()
    assert native.read_text() == "native preference"
    assert list(native.parent.iterdir()) == [native]


@pytest.mark.parametrize(
    "link", [".samsara", ".samsara/memory", ".samsara/memory/profile.jsonl"]
)
def test_host_memory_refuses_redirection(m, tmp_path, monkeypatch, link):
    home = tmp_path / "home"
    monkeypatch.setenv("HOME", str(home))
    target = tmp_path / "other"
    target.mkdir()
    path = home / link
    path.parent.mkdir(parents=True)
    path.symlink_to(target / "profile.jsonl" if path.suffix else target)
    with pytest.raises(m.MemoryStoreError):
        m.read(m.memory_root(), "profile")
    with pytest.raises(m.MemoryStoreError):
        m.update(m.memory_root(), "profile", None, "", {"op": "add", "content": "x"})
    assert not list(target.iterdir())


def test_two_projects_same_term_isolated_and_exported(m, tmp_path, pa, pb):
    add(m, tmp_path, "project", pa, "共用術語")
    add(m, tmp_path, "project", pb, "共用術語")
    add(m, tmp_path, "project", pb, "只屬於 B")
    a, _ = m.read(tmp_path, "project", pa)
    b, _ = m.read(tmp_path, "project", pb)
    assert len(a) == 1 and len(b) == 2 and a[0]["id"] != b[0]["id"]
    snap = m.export_snapshot(
        tmp_path, [("project", pa), ("project", pb), ("profile", None)]
    )
    got = {
        (c["collection"], c["project_id"]): len(c["records"])
        for c in snap["collections"]
    }
    assert got == {("project", pa): 1, ("project", pb): 2, ("profile", None): 0}


@pytest.mark.parametrize("bad", ["../x", "my project", "A", "p-XYZ", None])
def test_free_text_project_names_rejected(m, tmp_path, bad):
    with pytest.raises(m.MemoryStoreError):
        m.read(tmp_path, "project", bad)
    assert not (tmp_path / "projects").exists()


def test_global_collection_rejects_project_and_unknown_collection(m, tmp_path, pa):
    with pytest.raises(m.MemoryStoreError):
        m.read(tmp_path, "profile", pa)
    with pytest.raises(m.MemoryStoreError):
        m.read(tmp_path, "logs", None)


def test_stale_revision_conflicts_and_keeps_first_write(m, tmp_path):
    _, rev_a = m.read(tmp_path, "long-term", None)
    w1 = m.update(
        tmp_path,
        "long-term",
        None,
        rev_a,
        {"op": "add", "content": "先跑測試"},
        clock=CLOCK,
    )
    w2 = m.update(
        tmp_path,
        "long-term",
        None,
        rev_a,
        {"op": "add", "content": "先問人"},
        clock=CLOCK,
    )
    assert (w1["status"], w2["status"]) == ("written", "conflict")
    recs, rev = m.read(tmp_path, "long-term", None)
    assert [r["content"] for r in recs] == ["先跑測試"] and rev == w1["revision"] == w2[
        "revision"
    ]


def test_replayed_source_counts_once(m, tmp_path):
    assert add(m, tmp_path, "notes", None, "flaky test", "evt-1")["status"] == "written"
    assert add(m, tmp_path, "notes", None, "flaky test", "evt-2")["status"] == "written"
    assert (
        add(m, tmp_path, "notes", None, "flaky test", "evt-2")["status"] == "unchanged"
    )
    assert m.read(tmp_path, "notes", None)[0][0]["observation_count"] == 2


def test_unidentified_source_does_not_count(m, tmp_path):
    add(m, tmp_path, "notes", None, "flaky test", "evt-1")
    r = add(m, tmp_path, "notes", None, "flaky test")
    assert r["status"] == "unchanged" and any(
        "source_unidentified" in g for g in r["gaps"]
    )
    assert m.read(tmp_path, "notes", None)[0][0]["observation_count"] == 1


def test_concurrent_same_source_counts_once(m, tmp_path):
    add(m, tmp_path, "notes", None, "same event", "evt-0")
    barrier = threading.Barrier(8)
    statuses = []

    def worker():
        barrier.wait()
        while True:
            r = add(m, tmp_path, "notes", None, "same event", "evt-shared")
            if r["status"] != "conflict":
                statuses.append(r["status"])
                return

    threads = [threading.Thread(target=worker) for _ in range(8)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert sorted(statuses) == ["unchanged"] * 7 + ["written"]
    assert m.read(tmp_path, "notes", None)[0][0]["observation_count"] == 2


def test_repeated_observations_do_not_promote(m, tmp_path):
    for i in range(5):
        add(m, tmp_path, "notes", None, "重複經驗", f"evt-{i}")
    assert m.read(tmp_path, "notes", None)[0][0]["observation_count"] == 5
    assert m.read(tmp_path, "long-term", None)[0] == []


def test_duplicate_when_full_is_unchanged_not_rejected(m, tmp_path, monkeypatch):
    monkeypatch.setitem(m.LIMITS, "notes", (1, 640, 6000))
    add(m, tmp_path, "notes", None, "唯一", "evt-1")
    assert (
        add(m, tmp_path, "notes", None, "唯一", "evt-2")["status"] == "written"
    )  # merge, not new row
    assert add(m, tmp_path, "notes", None, "新的", "evt-3")["status"] == "rejected"
    recs, _ = m.read(tmp_path, "notes", None)
    assert len(recs) == 1 and recs[0]["observation_count"] == 2


def test_interrupted_replace_keeps_old_set_and_allows_clean_retry(m, tmp_path):
    add(m, tmp_path, "notes", None, "舊值", "evt-1")
    path = m._path(tmp_path, "notes", None)
    before = path.read_bytes()
    _, rev = m.read(tmp_path, "notes", None)

    def crash(src_, dst):
        raise OSError("killed before replace")

    with pytest.raises(OSError):
        m.update(
            tmp_path,
            "notes",
            None,
            rev,
            {"op": "add", "content": "舊值"},
            "evt-2",
            clock=CLOCK,
            replace=crash,
        )
    assert path.read_bytes() == before
    assert not list(path.parent.glob("*.tmp"))
    r = add(m, tmp_path, "notes", None, "舊值", "evt-2")
    assert (
        r["status"] == "written"
        and m.read(tmp_path, "notes", None)[0][0]["observation_count"] == 2
    )


def test_claimed_source_without_write_reports_gap_and_keeps_count(m, tmp_path):
    add(m, tmp_path, "notes", None, "obs", "evt-1")
    rid = m.read(tmp_path, "notes", None)[0][0]["id"]
    ledger = m._path(tmp_path, "notes", None).with_name("notes.jsonl.sources.json")
    data = json.loads(ledger.read_text())
    data["evt-2"] = {
        "id": rid,
        "count": 2,
        "op": "add",
    }  # simulate crash after claim, before swap
    ledger.write_text(json.dumps(data))
    r = add(m, tmp_path, "notes", None, "obs", "evt-2")
    assert r["status"] == "unchanged" and any(
        "write_unconfirmed" in g for g in r["gaps"]
    )
    assert m.read(tmp_path, "notes", None)[0][0]["observation_count"] == 1


def test_edit_remove_and_read_does_not_touch_time(m, tmp_path):
    add(m, tmp_path, "profile", None, "回覆用繁中")
    recs, rev = m.read(tmp_path, "profile", None)
    later = lambda: datetime(2026, 12, 26, tzinfo=UTC)  # noqa: E731
    r = m.update(
        tmp_path,
        "profile",
        None,
        rev,
        {"op": "edit", "id": recs[0]["id"], "content": "回覆用繁體中文"},
        clock=later,
    )
    rec = m.read(tmp_path, "profile", None)[0][0]
    assert r["status"] == "written" and rec["created_at"] == "2026-12-25T08:00:00Z"
    assert rec["updated_at"] == "2026-12-26T00:00:00Z"
    assert m.read(tmp_path, "profile", None)[0][0] == rec
    r = m.update(
        tmp_path, "profile", None, r["revision"], {"op": "remove", "id": rec["id"]}
    )
    assert r["status"] == "written" and m.read(tmp_path, "profile", None)[0] == []
