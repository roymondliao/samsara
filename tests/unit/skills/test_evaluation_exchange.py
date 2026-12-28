import json
import runpy
from pathlib import Path
from shutil import copytree

import pytest

ROOT = Path(__file__).resolve().parents[3]
SNAP = {"head": "dabb8f7", "diff": "sha256:B"}
ALLOWED = ["purpose", "candidate", "artifacts.*.ref", "logs.*", "cost"]
LOCAL = {
    "claim": "B.peak<=100MB",
    "status": "pass",
    "evidence": ["#/traces/B"],
    "gaps": [],
}


@pytest.fixture
def ex(tmp_path, monkeypatch):
    # Load from an isolated copy of S so the module cannot rely on repo paths.
    s = copytree(ROOT / "skills/samsara/scripts", tmp_path / "scripts")
    monkeypatch.chdir(tmp_path)
    return runpy.run_path(str(s / "evaluation" / "exchange.py"))


def payload():
    return {
        "purpose": "regression",
        "candidate": "cand-1",
        "artifacts": [{"ref": "#/traces/B"}],
        "logs": ["run-1.log"],
        "cost": {"tokens": 1200},
    }


def test_prepare_ready_copies_only_allowed(ex):
    out = ex["prepare"](SNAP, ALLOWED, payload())
    assert out["status"] == "ready" and out["rejected"] == []
    assert out["request"]["snapshot"] == SNAP
    assert out["request"]["artifacts"] == [{"ref": "#/traces/B"}]


@pytest.mark.parametrize(
    "inject",
    [
        lambda p: p["artifacts"][0].update(note="extra"),
        lambda p: p["artifacts"][0].update(hidden_answers=["42"]),
        lambda p: p.update(grading_feedback="prev score 0.7"),
        lambda p: p["cost"].update(prior_scores=[0.7]),
    ],
)
def test_nested_unauthorized_blocks_whole_handoff(ex, inject):
    p = payload()
    inject(p)
    out = ex["prepare"](SNAP, ALLOWED, p)
    assert out["status"] == "blocked" and out["request"] is None and out["rejected"]
    sent = json.dumps(out, ensure_ascii=False)
    assert "42" not in sent and "0.7" not in sent and "extra" not in sent


def test_forbidden_blocked_even_if_allowed(ex):
    p = payload()
    p["hidden_answers"] = ["42"]
    out = ex["prepare"](SNAP, [*ALLOWED, "hidden_answers"], p)
    assert out["status"] == "blocked" and out["rejected"]


def test_prepare_requires_full_snapshot(ex):
    out = ex["prepare"]({"head": "dabb8f7"}, ALLOWED, payload())
    assert out["status"] == "blocked" and out["gaps"] == ["snapshot.diff"]


def test_matched_keeps_limitations_and_partial_scope(ex):
    lim = ["僅局部回歸 case-3", "未含保留題"]
    reply = {
        "snapshot": dict(SNAP),
        "result": {"scope": "regression:case-3", "status": "pass"},
        "limitations": lim,
    }
    out = ex["match"](SNAP, reply, LOCAL)
    assert out["status"] == "matched"
    assert out["limitations"] == lim and out["result"]["scope"] == "regression:case-3"
    assert out["local"] == LOCAL


def test_missing_reply_shows_local_but_no_formal_claim(ex):
    out = ex["match"](SNAP, None, LOCAL)
    assert out["status"] == "missing" and out["local"] == LOCAL
    assert out["formal"] == "unknown" and out["result"] is None


@pytest.mark.parametrize(
    "reply,status",
    [
        (
            {
                "snapshot": {"head": "dabb8f7", "diff": "sha256:A"},
                "result": "pass",
                "limitations": [],
            },
            "mismatch",
        ),
        (
            {"snapshot": {"head": "dabb8f7"}, "result": "pass", "limitations": []},
            "invalid",
        ),
        ({"result": "pass", "limitations": []}, "invalid"),
        ({"snapshot": SNAP, "limitations": []}, "invalid"),
        ({"snapshot": SNAP, "result": None, "limitations": []}, "invalid"),
        ({"snapshot": SNAP, "result": "pass"}, "invalid"),
        ("pass", "invalid"),
    ],
)
def test_old_missing_or_incomplete_never_formal(ex, reply, status):
    out = ex["match"](SNAP, reply, LOCAL)
    assert out["status"] == status and out["formal"] == "unknown" and out["gaps"]


def test_same_head_different_diff_is_mismatch(ex):
    # I1: identical HEAD with different working-tree content is another snapshot.
    reply = {
        "snapshot": {"head": "dabb8f7", "diff": "sha256:B2"},
        "result": "pass",
        "limitations": [],
    }
    assert ex["match"](SNAP, reply)["status"] == "mismatch"


def test_snapshot_and_attachment_are_not_open_namespaces(ex):
    contaminated = dict(SNAP, hidden_answers=["private"])
    assert ex["prepare"](contaminated, ALLOWED, payload())["request"] is None
    for key, value in (
        ("snapshot", SNAP),
        ("logs", [{"content": "private"}]),
        ("cost", {"tokens": True}),
        ("artifacts", [{"ref": "doc", "authorized": False}]),
    ):
        assert (
            ex["prepare"](SNAP, [*ALLOWED, key], {**payload(), key: value})["request"]
            is None
        )


@pytest.mark.parametrize("result", [{}, "", True, {"scope": "case-3", "status": "ok"}])
def test_unrecognized_result_not_matched(ex, result):
    assert (
        ex["match"](SNAP, {"snapshot": SNAP, "result": result, "limitations": []})[
            "status"
        ]
        == "invalid"
    )
