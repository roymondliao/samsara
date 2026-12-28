"""Run the two installed Python tools together on shared observations."""

import json
import runpy
from itertools import product
from pathlib import Path
from shutil import copytree

import pytest

from tools.verification.comparison import Case, check_answer

ROOT = Path(__file__).resolve().parents[3]
OBS = json.loads((ROOT / "tests/fixtures/observations.json").read_text())
CRITERIA = {"source": "changes/2026-12-25_samsara-v2/system-design.md#第一個端到端案例"}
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
def installed(tmp_path, monkeypatch):
    root = tmp_path / "release"
    copytree(ROOT / "skills/samsara", root / "samsara")
    cwd = tmp_path / "elsewhere"
    cwd.mkdir()
    monkeypatch.chdir(cwd)
    return root


@pytest.fixture
def tools(installed):
    c = runpy.run_path(
        str(installed / "samsara/tools/compare-observations/scripts/compare.py")
    )
    k = runpy.run_path(str(installed / "samsara/tools/check-evidence/scripts/check.py"))
    return c["compare"], k["check"]


def ev(snapshot, source, value, claim="peak<=100MB", metric="peak", unit="MB"):
    return {
        "claim": claim,
        "kind": "observation",
        "snapshot": snapshot,
        "status": "ran",
        "source": source,
        "metric": metric,
        "unit": unit,
        "value": value,
        "conditions": COND,
    }


@pytest.mark.parametrize(
    ("statistic", "left", "right", "expected"),
    [("max", 16, 14, "fail"), ("min", 5, 7, "pass"), ("last", 12, 10, "pass")],
)
def test_metric_name_does_not_choose_the_statistic(
    tools, statistic, left, right, expected
):
    compare, check = tools
    traces = {"before": [5, 16, 12], "after": [7, 14, 10]}
    conditions = {"method": "controlled replay", "statistic": statistic}
    rule = dict(
        CAP,
        claim="request-budget",
        metric="response time",
        unit="ms",
        limit=10,
        conditions=conditions,
    )

    def sample(name, value):
        return dict(
            ev(
                name,
                f"#/traces/{name}",
                value,
                rule["claim"],
                rule["metric"],
                rule["unit"],
            ),
            conditions=conditions,
        )

    a, b = sample("before", left), sample("after", right)
    assert compare(a, b, traces)["delta"] == right - left
    assert check([rule], CRITERIA, [b], "after", traces)["overall"] == expected
    wrong = dict(b, value=right + 1)
    assert not compare(a, wrong, traces)["comparable"]
    assert check([rule], CRITERIA, [wrong], "after", traces)["overall"] == "unknown"


def test_direct_compare(tools):
    compare, _ = tools
    out = compare(OBS["baseline"], OBS["candidate"], OBS["traces"])
    assert out == OBS["expected_outputs"]["comparable_a_to_b"]


def test_repair_final_only_is_unknown(tools):
    compare, check = tools
    b = OBS["variants"]["candidate_final_only"]
    assert compare(OBS["baseline"], b, OBS["traces"])["comparable"] is False
    res = check(
        [CAP], CRITERIA, [ev("B", b["source"], 99, metric="final")], "B", OBS["traces"]
    )
    assert res["overall"] == "unknown"
    # capacity pass alone does not make the repair pass
    full = check(
        [CAP, NORMAL], CRITERIA, [ev("B", "#/traces/B", 99)], "B", OBS["traces"]
    )
    assert [v["status"] for v in full["verdicts"]] == ["pass", "unknown"]
    assert full["overall"] == "unknown"


def test_review_preexisting_violation(tools):
    compare, check = tools
    traces = {"base": [96, 105, 99], "cand": [96, 102, 99]}
    base = check([CAP], CRITERIA, [ev("base", "#/traces/base", 105)], "base", traces)
    cand = check([CAP], CRITERIA, [ev("cand", "#/traces/cand", 102)], "cand", traces)
    assert base["overall"] == cand["overall"] == "fail"  # pre-existing, not new
    cond = COND

    def obs(s, v):
        return {
            "source": f"#/traces/{s}",
            "snapshot": s,
            "metric": "peak",
            "unit": "MB",
            "conditions": cond,
            "value": v,
        }

    change = compare(obs("base", 105), obs("cand", 102), traces)
    assert change["delta"] == -3  # improvement is still not compliance


def observe_capacity(tools, case):
    compare, check = tools
    traces = {"base": list(case.baseline), "candidate": list(case.candidate)}

    def measurement(key, full):
        return {
            "source": f"#/traces/{key}",
            "snapshot": key,
            "unit": "MB",
            "metric": "peak" if full else "final",
            "conditions": {
                "scenario": "two-writers",
                "method": "all-transitions" if full else "final-only",
                "statistic": "max" if full else "last",
            },
            "value": sorted(traces[key])[-1] if full else traces[key][-1],
        }

    candidate = measurement("candidate", case.full_trace)
    comparison = compare(measurement("base", True), candidate, traces)
    item = dict(candidate, claim=CAP["claim"], kind="observation", status="ran")
    verdict = check([CAP], CRITERIA, [item], "candidate", traces)
    return {**comparison, "peak_verdict": verdict["overall"]}


def test_peak_law_on_every_short_history(tools):
    # Shortest first. Every prefix of a generated history is checked independently.
    seen = set()
    for length in range(1, 5):
        for history in product((0, 99, 100, 102, 105), repeat=length):
            case = Case((96, 105, 99), history, True)
            answer = observe_capacity(tools, case)
            result = check_answer(case, answer)
            assert result["status"] == "pass", (case, answer, result)
            if history in ((100,), (102, 99), (0,), (105,)):
                seen.add((answer["delta"], answer["peak_verdict"]))
    assert seen == {(-5, "pass"), (-3, "fail"), (-105, "pass"), (0, "fail")}


def test_partial_measurement_never_proves_peak(tools):
    for final in (0, 99, 100, 102, 105):
        case = Case((96, 105, 99), (final,), False)
        answer = observe_capacity(tools, case)
        assert check_answer(case, answer)["status"] == "pass", answer
        assert "delta" not in answer and answer["peak_verdict"] == "unknown"


def test_review_integration_bypasses_quota(tools):
    _, check = tools
    traces = {"pr1": [96, 99], "pr2": [96, 99], "merged": [96, 99, 102]}
    for pr in ("pr1", "pr2"):
        assert (
            check([CAP], CRITERIA, [ev(pr, f"#/traces/{pr}", 99)], pr, traces)[
                "overall"
            ]
            == "pass"
        )
    merged = check(
        [CAP], CRITERIA, [ev("merged", "#/traces/merged", 102)], "merged", traces
    )
    assert merged["overall"] == "fail"
    exact = check(
        [CAP], CRITERIA, [ev("x", "#/traces/x", 100)], "x", {"x": [94, 97, 100]}
    )
    assert exact["overall"] == "pass"


def test_message_does_not_cancel_timed_out_operation(tools):
    _, check = tools
    required = [
        {"claim": key, "metric": key, "unit": "bool", "op": "==", "expected": True}
        for key in ("message", "cancelled", "released")
    ]
    observed = [
        {
            "claim": req["claim"],
            "metric": req["metric"],
            "unit": "bool",
            "snapshot": "message-only",
            "kind": "observation",
            "status": "ran",
            "source": "fixture://timeout/" + str(req["claim"]),
            "value": req["claim"] == "message",
        }
        for req in required
    ]
    out = check(
        required, {"source": "fixture://timeout/contract"}, observed, "message-only"
    )
    assert [v["status"] for v in out["verdicts"]] == ["pass", "fail", "fail"]
    assert out["overall"] == "fail"
