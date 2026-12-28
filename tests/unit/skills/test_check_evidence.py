import json
import runpy
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
CRITERIA = {
    "source": "docs/v2/components/02-skill-verification.md#先驗證檢查有沒有辨別力"
}
COND = {"scenario": "two-writers", "method": "all-transitions", "statistic": "max"}
CAP = {
    "conditions": COND,
    "claim": "peak<=100MB",
    "metric": "peak",
    "unit": "MB",
    "op": "<=",
    "limit": 100,
}
NORMAL = {
    "claim": "accepts-normal-writes",
    "metric": "normal-write",
    "unit": "result",
    "op": "==",
    "expected": "accepted",
}


@pytest.fixture
def check():
    return runpy.run_path(
        str(ROOT / "skills/samsara/tools/check-evidence/scripts/check.py")
    )["check"]


@pytest.fixture
def traces():
    return json.loads((ROOT / "tests/fixtures/observations.json").read_text())["traces"]


def snap(name):
    return {"head": "dabb8f7", "diff": f"sha256:{name}"}


def obs(name, trace, metric="peak", value=None, **extra):
    item = {
        "claim": CAP["claim"],
        "kind": "observation",
        "snapshot": snap(name),
        "status": "ran",
        "source": f"#/traces/{trace}",
        "metric": metric,
        "unit": "MB",
        "value": value,
        "conditions": COND,
    }
    item.update(extra)
    return item


def normal(name, value="accepted", status="ran"):
    return {
        "claim": NORMAL["claim"],
        "kind": "observation",
        "snapshot": snap(name),
        "status": status,
        "source": f"case://{name}/normal-write",
        "metric": "normal-write",
        "unit": "result",
        "value": value,
    }


def test_shared_case_a_fails_with_unrun_normal_case_kept(check, traces):
    ev = [obs("A", "A", value=102), normal("A", status="skipped")]
    out = check([CAP, NORMAL], CRITERIA, ev, snap("A"), traces)
    assert out["overall"] == "fail"
    assert [v["status"] for v in out["verdicts"]] == ["fail", "unknown"]
    assert out["verdicts"][0]["evidence"] == ["#/traces/A"]
    assert any("skipped" in g for g in out["gaps"])


def test_b_capacity_only_pass_but_repair_unknown(check, traces):
    out = check([CAP, NORMAL], CRITERIA, [obs("B", "B", value=99)], snap("B"), traces)
    assert [v["status"] for v in out["verdicts"]] == ["pass", "unknown"]
    assert out["overall"] == "unknown"
    out = check(
        [CAP, NORMAL],
        CRITERIA,
        [obs("B", "B", value=99), normal("B")],
        snap("B"),
        traces,
    )
    assert out["overall"] == "pass" and out["gaps"] == []


def test_final_value_only_is_unknown_not_pass(check, traces):
    for item in (
        obs("B", "B_final_only", metric="final", value=99),
        obs("B", "B_final_only", value=99, conditions={"method": "final-only"}),
    ):
        out = check([CAP], CRITERIA, [item], snap("B"), traces)
        assert out["overall"] == "unknown", item


def test_unmarked_final_reading_cannot_certify_a_trace(check, traces):
    item = obs("B", "B_final_only", value=99)
    rule = dict(CAP)
    del rule["conditions"]
    del item["conditions"]
    assert check([rule], CRITERIA, [item], snap("B"), traces)["overall"] == "unknown"
    assert check([CAP], CRITERIA, [item], snap("B"), traces)["overall"] == "unknown"
    assert (
        check([rule], CRITERIA, [dict(item, conditions=COND)], snap("B"), traces)[
            "overall"
        ]
        == "unknown"
    )


def test_missing_reach_does_not_hide_a_valid_violation(check, traces):
    reached = dict(NORMAL, claim="reached", metric="overlap", expected=True)
    for name, value, expected in (("A", 102, "fail"), ("B", 99, "unknown")):
        result = check(
            [CAP, reached], CRITERIA, [obs(name, name, value=value)], snap(name), traces
        )
        assert result["overall"] == expected
        assert result["verdicts"][1]["status"] == "unknown"


def test_blind_rejection_caught_by_normal_case(check):
    ev = [obs("R", "R", value=96), normal("R", value="rejected")]
    out = check([CAP, NORMAL], CRITERIA, ev, snap("R"), {"R": [96, 96, 96]})
    assert [v["status"] for v in out["verdicts"]] == ["pass", "fail"]
    assert out["overall"] == "fail"


def test_improvement_is_not_compliance(check):
    traces = {"A2": [96, 105], "B2": [96, 102]}
    out = check([CAP], CRITERIA, [obs("B2", "B2", value=102)], snap("B2"), traces)
    assert out["overall"] == "fail"


@pytest.mark.parametrize(
    "mutate, criteria",
    [
        (lambda e: e.update(status="skipped"), CRITERIA),
        (
            lambda e: e.update(snapshot={"head": "dabb8f7", "diff": "sha256:edited"}),
            CRITERIA,
        ),
        (lambda e: e.update(kind="review", value=99), CRITERIA),
        (lambda e: e.update(author_only=True), CRITERIA),
        (lambda e: e.update(value=98), CRITERIA),
        (lambda e: None, {**CRITERIA, "author_modified": True}),
        (lambda e: None, {}),
    ],
)
def test_ineligible_evidence_never_passes(check, traces, mutate, criteria):
    item = obs("B", "B", value=99)
    mutate(item)
    out = check([CAP], criteria, [item], snap("B"), traces)
    assert out["overall"] == "unknown" and out["gaps"]


def test_counterexample_plus_missing_evidence(check, traces):
    ev = [obs("A", "A", value=102), {**obs("A", "A", value=102), "kind": "review"}]
    out = check([CAP, NORMAL], CRITERIA, ev, snap("A"), traces)
    assert out["overall"] == "fail"
    assert any("review" in g for g in out["gaps"]) and any(
        NORMAL["claim"] in g for g in out["gaps"]
    )


def test_empty_requirements_unknown(check):
    assert check([], CRITERIA, [], snap("B"))["overall"] == "unknown"


def final_only_checker(trace, limit):
    """Deliberately broken checker: only reads the last value."""
    return "pass" if trace[-1] <= limit else "fail"


def test_checker_discrimination_exposes_final_only(check, traces):
    def via_check(trace_id):
        item = obs(trace_id, trace_id, value=max(traces[trace_id]))
        return check([CAP], CRITERIA, [item], snap(trace_id), traces)["overall"]

    def discriminates(run):
        return run("A") == "fail" and run("B") == "pass"

    assert final_only_checker(traces["A"], 100) == "pass"  # misses the 102 MB excursion
    assert not discriminates(lambda t: final_only_checker(traces[t], 100))
    assert discriminates(via_check)


def test_stale_result_does_not_hide_counterexample(check, traces):
    stale = obs("B", "B", value=99)
    valid = obs("A", "A", value=102)
    for evidence in ([stale, valid], [valid, stale]):
        result = check([CAP], CRITERIA, evidence, snap("A"), traces)
        assert result["overall"] == "fail"
        assert result["gaps"] and result["verdicts"][0]["evidence"] == [valid["source"]]


def test_missing_traces_and_scope_never_pass(check, traces):
    item = obs("B", "B", value=99)
    assert check([CAP], CRITERIA, [item], snap("B"))["overall"] == "unknown"
    assert (
        check([CAP], CRITERIA, [dict(item, snapshot=None)], None, traces)["overall"]
        == "unknown"
    )
    for change in ({"command_exit_only": True}, {"worktree_changed": True}):
        assert (
            check([CAP], CRITERIA, [dict(item, **change)], snap("B"), traces)["overall"]
            == "unknown"
        )
