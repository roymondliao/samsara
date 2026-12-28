import importlib.util
import json
from datetime import UTC, datetime
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
S = ROOT / "skills/samsara/scripts"
SAMPLES = json.loads((ROOT / "tests/fixtures/improvement.json").read_text())


def _load(rel, name):
    spec = importlib.util.spec_from_file_location(name, S / rel)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture
def p():
    return _load("rsi/candidates/propose.py", "propose")


DEFECT = SAMPLES["method_defect"]
BASE = {"head": "a" * 40, "diff": ""}
GOOD_DIFF = (
    "--- a/skills/samsara/playbooks/review.md\n"
    "+++ b/skills/samsara/playbooks/review.md\n"
    "@@ -3,0 +4 @@\n"
    "+- Compare the maximum over every recorded transition with the limit, not only the final value.\n"
)
CHANGE = {
    "snapshot": {"head": "a" * 40, "diff": GOOD_DIFF},
    "diff": GOOD_DIFF,
    "falsifier": "Checker still passes trace 96 -> 102 -> 99 against a 100 MB limit.",
    "cost_target": "no increase in model calls",
    "checks": ["96->99->99 passes", "96->102->99 fails", "final-only input is unknown"],
}
KNOWN = ("evt-method-1", "traces/A", "102")
CLOCK = lambda: datetime(2026, 12, 26, tzinfo=UTC)  # noqa: E731


@pytest.fixture
def logs(tmp_path):
    root = tmp_path / "logs"
    root.mkdir()
    return root


def run(p, logs, obs=DEFECT, history=(), budget=None, change=CHANGE, **kw):
    return p.propose(
        obs,
        BASE,
        list(history),
        budget if budget is not None else {"attempts": 2},
        change=change,
        logs_root=logs,
        known_cases=KNOWN,
        clock=CLOCK,
        **kw,
    )


def test_peak_miss_becomes_isolated_saved_candidate(p, logs):
    out = run(p, logs)
    assert out["status"] == "candidate" and out["adoptable"] is False
    c = out["candidate"]
    assert c["observation"]["text"] == DEFECT["observation"]
    assert c["hypothesis"] == DEFECT["cause_hypothesis"] != c["observation"]["text"]
    assert c["recovery_point"] == BASE and c["snapshot"] != BASE
    assert out["budget"] == {"attempts": 1}
    assert out["save"]["status"] == "written"
    # reread from disk, independent of the module
    rec = json.loads((logs / c["log"]).read_text())
    assert set(rec) == {"id", "time", "reason", "change", "evidence", "result"}
    assert rec["change"] == c
    assert rec["id"] == c["id"] and "not evaluated or adopted" in rec["result"]
    assert any(DEFECT["source_ref"] in e for e in rec["evidence"])
    # no external result: listed as gap, never fabricated
    assert out["external"]["status"] == "missing"
    assert out["external"]["formal"] == "unknown"
    assert {"authorization", "external result"} <= set(out["gaps"])


def test_two_summaries_of_one_observation_count_once(p, logs):
    first = run(p, logs)
    second_summary = dict(DEFECT, observation="Final 99 MB hid the 102 MB peak.")
    out = run(p, logs, obs=second_summary, history=[first["history_entry"]])
    assert out["status"] == "stopped" and out["reason"] == "duplicate_observation"
    assert len(list((logs / "candidates").iterdir())) == 1


@pytest.mark.parametrize(
    "obs,budget,reason",
    [
        (dict(DEFECT, evidence_refs=[]), None, "no_source"),
        ({k: v for k, v in DEFECT.items() if k != "source_ref"}, None, "no_source"),
        (DEFECT, {"attempts": 0}, "no_budget"),
        (DEFECT, {}, "no_budget"),
        (SAMPLES["rsi_log"], None, "not_evidence"),
        (SAMPLES["failure_candidate"], None, "not_evidence"),
    ],
)
def test_stops_never_reach_adoption(p, logs, obs, budget, reason):
    out = run(p, logs, obs=obs, budget=budget)
    assert out["status"] == "stopped" and out["reason"] == reason
    assert out["adoptable"] is False
    assert not (logs / "candidates").exists()


def test_rejected_hypothesis_needs_new_evidence(p, logs):
    rejected = {
        "observation_key": DEFECT["source_ref"],
        "hypothesis": DEFECT["cause_hypothesis"].upper(),
        "status": "rejected",
        "evidence_refs": DEFECT["evidence_refs"],
    }
    out = run(p, logs, history=[rejected])
    assert out["reason"] == "rejected_no_new_evidence"
    fresh = dict(
        DEFECT,
        source_ref="evt-method-9",
        evidence_refs=DEFECT["evidence_refs"] + ["tests/fixtures/capacity_report.json"],
    )
    assert run(p, logs, obs=fresh, history=[rejected])["status"] == "candidate"


def test_save_failure_stops_with_unsaved_record(p, logs):
    out = run(p, logs, save=lambda root, rec, folder: {"status": "no_space", "need": 5})
    assert out["reason"] == "log_not_saved" and "log" in out["gaps"]
    assert (
        out["record"]["id"].startswith("cand-") and out["save"]["status"] == "no_space"
    )
    assert run(p, None)["reason"] == "log_not_saved"


def test_real_quota_no_space_stops(p, logs):
    with (logs / "full.bin").open("wb") as full:
        full.truncate(100_000_000)
    out = run(p, logs)
    assert out["reason"] == "log_not_saved" and out["save"]["status"] == "no_space"
    assert not (logs / "candidates").exists()


@pytest.mark.parametrize(
    "diff,reason",
    [
        ("+if trace_id == 'traces/A': return 'fail'\n", "overfit"),
        ("+assert peak != 102\n", "overfit"),
        ("+\n+# TODO peak\n", "no_effect"),
        ("", "empty_diff"),
    ],
)
def test_diff_overfit_or_useless_is_rejected(p, logs, diff, reason):
    change = dict(CHANGE, diff=diff, snapshot={"head": "a" * 40, "diff": diff or "x"})
    out = run(p, logs, change=change)
    assert out["reason"] == reason and out["adoptable"] is False


def test_rejection_record_rereads_and_is_never_a_note(p, logs):
    change = dict(CHANGE, diff="+assert peak != 102\n")
    out = run(p, logs, change=change)
    rec = out["record"]
    assert rec["result"].startswith("rejected")
    assert p.save_record(logs, rec, "rejections")["status"] == "written"
    back = json.loads((logs / "rejections" / f"{rec['id']}.json").read_text())
    assert back == rec
    # a rejection log fed back as input is not evidence
    as_input = {"kind": "rsi_log", "source_ref": rec["id"], "summary": rec["reason"]}
    assert run(p, logs, obs=as_input)["reason"] == "not_evidence"
    assert not any("note" in k.lower() for k in back)


def test_incomplete_change_and_same_snapshot(p, logs):
    out = run(p, logs, change=dict(CHANGE, falsifier="", snapshot=BASE))
    assert out["reason"] == "incomplete_change"
    assert {"falsifier", "snapshot equals baseline"} <= set(out["gaps"])


def test_matched_external_result_is_linked_not_authorization(p, logs):
    reply = {
        "snapshot": CHANGE["snapshot"],
        "result": "pass",
        "limitations": ["synthetic"],
    }
    out = run(p, logs, external=reply)
    assert out["external"]["status"] == "matched"
    assert out["adoptable"] is False and "authorization" in out["gaps"]
    other = dict(reply, snapshot={"head": "b" * 40, "diff": GOOD_DIFF})
    assert run(p, logs, external=other)["external"]["status"] == "mismatch"


def test_retry_same_candidate_is_idempotent(p, logs):
    a = run(p, logs)
    b = run(p, logs)
    assert a["candidate"]["id"] == b["candidate"]["id"]
    assert b["save"]["reason"] == "already applied"


def test_retry_after_clock_changes_reuses_record(p, logs):
    first = run(p, logs)
    later = p.propose(
        DEFECT,
        BASE,
        [],
        {"attempts": 2},
        change=CHANGE,
        logs_root=logs,
        known_cases=KNOWN,
        clock=lambda: datetime(2027, 1, 1, tzinfo=UTC),
    )
    assert first["candidate"] == later["candidate"]
    assert later["save"]["reason"] == "already applied"


def test_summary_id_is_not_new_evidence(p, logs):
    first = run(p, logs)
    alias = dict(DEFECT, source_ref="summary-2")
    for status, reason in (
        ("candidate", "duplicate_observation"),
        ("rejected", "rejected_no_new_evidence"),
    ):
        old = dict(first["history_entry"], status=status)
        assert run(p, logs, obs=alias, history=[old])["reason"] == reason


def test_protected_paths_and_cost(p, logs):
    assert run(p, logs, change=dict(CHANGE, tool_cost=1))["reason"] == "no_budget"
    assert (
        run(p, logs, change=dict(CHANGE, diff="+++ b/tests/check.py\n+pass"))["reason"]
        == "criteria_changed"
    )
    assert (
        run(p, logs, obs=dict(DEFECT, cause_hypothesis=DEFECT["observation"]))["reason"]
        == "no_hypothesis"
    )
