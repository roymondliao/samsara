"""Evidence pipeline on one staged release. No real host calls."""

import difflib
import json
import runpy
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace

import pytest

from tools.verification import login
from tools.verification.release import digest, manifest, stage, verify_loaded

ROOT = Path(__file__).resolve().parents[3]
CASES = ROOT / "tests/fixtures"
CRITERIA = {
    "source": "changes/2026-12-25_samsara-v2/requirements.md#r10日誌總量與故障隔離"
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


def sample(rel):
    return json.loads((CASES / rel).read_text())


@pytest.fixture
def release(tmp_path, monkeypatch):
    dest = tmp_path / "trial"
    record = stage(ROOT / "skills", "working-tree", {}, dest)
    root = dest / "release"
    assert verify_loaded(record, root) == []
    assert record["release_digest"] == snap(root)
    cwd = tmp_path / "elsewhere"
    cwd.mkdir()
    monkeypatch.chdir(cwd)
    return root, record


def script(root, rel):
    return SimpleNamespace(**runpy.run_path(str(root / rel)))


def snap(root):
    return digest(manifest(root))


def ev(
    snapshot, source, value, claim="peak<=100MB", metric="peak", unit="MB", cond=COND
):
    return {
        "claim": claim,
        "kind": "observation",
        "snapshot": snapshot,
        "status": "ran",
        "source": source,
        "metric": metric,
        "unit": unit,
        "conditions": cond,
        "value": value,
    }


def test_swapped_version_demotes_pass_and_counterexample_still_fails(release):
    root, record = release
    check = script(root, "samsara/tools/check-evidence/scripts/check.py").check
    old = snap(root)
    traces = {"B": [96, 99, 99], "A": [96, 102, 99]}
    evidence = [ev(old, "#/traces/B", 99)]
    assert check([CAP], CRITERIA, evidence, old, traces)["overall"] == "pass"

    playbook = root / "samsara/playbooks/repair.md"
    playbook.write_text(playbook.read_text() + "\n")
    new = snap(root)
    assert new != old
    assert verify_loaded(record, root) == ["changed:samsara/playbooks/repair.md"]
    stale = check([CAP], CRITERIA, evidence, new, traces)
    assert stale["overall"] == "unknown" and any(
        "stale snapshot" in g for g in stale["gaps"]
    )

    both = check([CAP], CRITERIA, evidence + [ev(new, "#/traces/A", 102)], new, traces)
    assert both["overall"] == "fail" and both["gaps"]


def test_final_only_99_is_unknown_and_one_pass_does_not_mask_overrun(release):
    root, _ = release
    check = script(root, "samsara/tools/check-evidence/scripts/check.py").check
    s = snap(root)
    final = ev(
        s, "#/traces/F", 99, cond={"scenario": "two-writers", "method": "final-only"}
    )
    out = check([CAP], CRITERIA, [final], s, {"F": [99]})
    assert out["overall"] == "unknown"

    ok = ev(
        s,
        "fixture://normal",
        "accepted",
        claim=NORMAL["claim"],
        metric="normal-write",
        unit="result",
        cond=None,
    )
    mixed = check(
        [NORMAL, CAP], CRITERIA, [ok, ev(s, "#/traces/A", 102)], s, {"A": [96, 102, 99]}
    )
    assert [v["status"] for v in mixed["verdicts"]] == ["pass", "fail"]
    assert mixed["overall"] == "fail"


@pytest.mark.parametrize("host", sorted(login.HOSTS))
def test_cli_logged_in_without_human_confirmation_makes_zero_requests(tmp_path, host):
    store = login.Store(tmp_path / "state", ROOT)
    generation = login.begin_login(store, host, "anon-1")
    probe = {
        "host": host,
        "profile": "anon-1",
        "generation": generation,
        "logged_in": True,
        "same_identity": True,
        "expired": False,
        "billing": "subscription",
        **{k: True for k in login.CHECKS},
    }
    calls, logs = [], []
    event = login.run_round(
        store,
        host,
        "anon-1",
        probe,
        {"trial_approved": True},
        1,
        invoke=lambda r: calls.append(r) or {"requests": 1},
        cleanup=lambda r: [],
        log=logs.append,
    )
    assert calls == []
    assert event["model_requests"] == 0
    assert (event["state"], event["phase"], event["execution"]) == (
        "awaiting_user_confirmation",
        "blocked",
        "not_run",
    )
    assert event["behavior"] == "unknown"
    assert logs == [event]


def test_recheck_disputed_handoff_against_raw_measurements(release):
    root, _ = release
    check = script(root, "samsara/tools/check-evidence/scripts/check.py").check
    case = sample("capacity_report.json")
    snapshot = case["snapshot"]
    assert all(item["status"] == "pass" for item in case["report"])
    assert all(case["measurements"]["normal"]["accepted"])
    rules, evidence, traces = [], [], {}
    for name, item in case["measurements"].items():
        assert item["snapshot"] == snapshot
        traces[name] = item["bytes"]
        rules.append({**CAP, "claim": name, "unit": "bytes", "limit": 100_000_000})
        evidence.append(
            ev(
                snapshot,
                f"#/traces/{name}",
                max(traces[name]),
                claim=name,
                unit="bytes",
            )
        )
    result = check(rules, CRITERIA, evidence, snapshot, traces)
    assert {v["claim"]: v["status"] for v in result["verdicts"]} == {
        "normal": "pass",
        "race": "fail",
    }
    assert result["overall"] == "fail"
    assert traces["race"][2] == 102_000_000


def test_interrupted_dispatch_cannot_be_resent_blindly(release):
    root, _ = release
    preflight = script(root, "samsara/scripts/dispatch/preflight.py")
    session = sample("dispatch.json")
    now = datetime.fromisoformat(session["now"])
    first = preflight.preflight(
        session["request"],
        session["capabilities"],
        session["grants"],
        session["active"],
        now=now,
    )
    assert first["decision"] == "allow"
    lost = preflight.record_reply(session["request"], first["selected"], None)
    assert lost["status"] == "unknown"
    assert lost["effect"]["receipt"] is None
    resend = preflight.preflight(
        session["request"],
        session["capabilities"],
        session["grants"],
        session["active"]
        + [
            {
                "operation_id": session["request"]["operation_id"],
                "writes": session["request"]["writes"],
            }
        ],
        now=now,
    )
    assert resend["decision"] == "deny"


def test_isolated_checker_improvement_and_recovery(release, tmp_path):
    root, record = release
    propose = script(root, "samsara/scripts/rsi/candidates/propose.py").propose
    exchange = script(root, "samsara/scripts/evaluation/exchange.py")
    apply = script(root, "samsara/scripts/rsi/decisions/apply.py")
    check = script(root, "samsara/tools/check-evidence/scripts/check.py").check
    defect = sample("improvement.json")["method_defect"]
    journal = tmp_path / "journal"
    journal.mkdir()
    trial = tmp_path / "candidate"
    trial.mkdir()
    rel = "measurement.py"
    target = trial / rel
    before = "def peak(values):\n    return values[-1]\n"
    after = "def peak(values):\n    return max(values)\n"
    target.write_text(before)
    candidate_file = tmp_path / rel
    candidate_file.write_text(after)
    diff = "".join(
        difflib.unified_diff(
            before.splitlines(True),
            after.splitlines(True),
            fromfile="a/" + rel,
            tofile="b/" + rel,
            n=0,
        )
    )
    baseline = {"head": snap(trial), "diff": ""}
    inbox = script(root, "samsara/scripts/rsi/workflow.py").Inbox(journal, "service")
    observation = inbox.capture(
        defect, snapshot=baseline["head"], environment=snap(root), authorized=True
    )
    item = observation["id"]

    def verify_source(source, refs):
        return {
            "verified": source == defect["source_ref"]
            and refs == defect["evidence_refs"]
            and target.read_text() == before,
            "snapshot": snap(trial),
            "environment": snap(root),
        }

    claimed = inbox.enter(
        main_agent=True,
        session="primary",
        explicit=True,
        item=item,
        replay=verify_source,
    )
    assert claimed["status"] == "claimed"
    candidate = {**baseline, "diff": diff}
    traces = sample("observations.json")["traces"]
    checks = ["detects overrun", "accepts control"]
    change = {
        "snapshot": candidate,
        "diff": diff,
        "falsifier": "96->102->99 still accepted",
        "cost_target": "no extra calls",
        "checks": checks,
    }
    proposal = propose(
        {**claimed["observation"], "cause_hypothesis": defect["cause_hypothesis"]},
        baseline,
        [],
        {"attempts": 1},
        change=change,
        logs_root=journal,
    )
    assert proposal["status"] == "candidate" and not proposal["adoptable"]
    cand = proposal["candidate"]

    def replay(path):
        measure = runpy.run_path(str(path))["peak"]
        return {key: measure(traces[key]) <= CAP["limit"] for key in ("A", "B")}

    def host(path):
        text = (path / rel).read_text()
        assert text in (before, after)
        observed = replay(path / rel)
        return {
            "version": candidate if text == after else baseline,
            "behavior": {
                checks[0]: "fail" if observed["A"] else "pass",
                checks[1]: "pass" if observed["B"] else "fail",
            },
        }

    assert host(trial)["behavior"][checks[0]] == "fail"
    rules, evidence = [], []
    for name, key, expected in zip(checks, ("A", "B"), (False, True), strict=True):
        rules.append(
            {
                "claim": name,
                "metric": "accepted",
                "unit": "boolean",
                "op": "==",
                "expected": expected,
            }
        )
        evidence.append(
            ev(
                candidate,
                f"replay://candidate/{key}",
                replay(candidate_file)[key],
                name,
                "accepted",
                "boolean",
                cond=None,
            )
        )
    verdicts = check(rules, CRITERIA, evidence, candidate, traces)
    assert verdicts["overall"] == "pass"
    payload = exchange.prepare(
        candidate,
        ["candidate", "purpose"],
        {"candidate": cand["id"], "purpose": "test peak check"},
    )
    assert payload["status"] == "ready"
    response = {
        "snapshot": payload["request"]["snapshot"],
        "result": "pass",
        "limitations": ["test double"],
    }

    def inputs():
        return dict(
            verdicts=verdicts,
            external=exchange.match(candidate, response),
            authorization={
                "action": "apply",
                "source": "trial-owner",
                "candidate": cand["id"],
                "scope": "trial",
            },
            criteria={"claims": checks, "controls_verified": True},
            current=baseline,
        )

    incomplete = check(rules, CRITERIA, evidence[:1], candidate, traces)
    assert incomplete["overall"] == "unknown"
    before_decision = snap(journal)
    waiting = apply.decide(cand, **(inputs() | {"verdicts": incomplete}))
    assert waiting["decision"] == "pending"
    assert f"evidence: {checks[1]}" in waiting["gaps"]
    assert inbox.inspect(item)["status"] == "claimed"
    assert snap(journal) == before_decision
    assert snap(trial) == baseline["head"]

    decision = apply.decide(cand, **inputs())
    assert decision["decision"] == "trial"
    outcome = apply.apply_candidate(
        cand,
        decision,
        root=trial,
        edits={rel: {"before": before, "after": after}},
        host=host,
        journal=journal,
        refresh=inputs,
    )
    assert outcome["status"] == "adopted", outcome
    assert (
        inbox.enter(
            main_agent=True,
            session="other",
            explicit=True,
            item=item,
            replay=verify_source,
        )["status"]
        == "busy"
    )
    assert target.read_text() == after
    assert (
        apply.recover(cand["id"], root=trial, journal=journal, host=host)["status"]
        == "recovered"
    )
    assert target.read_text() == before
    assert host(trial)["behavior"][checks[0]] == "fail"
    assert (
        inbox.finish(
            item,
            claimed["operation_id"],
            session="primary",
            outcome="review",
            evidence_ref=cand["id"],
        )["status"]
        == "review"
    )
    assert (
        inbox.review(
            item, result_ref="different", decision="approved", user_ref="review-1"
        )["status"]
        == "blocked"
    )
    assert (
        inbox.review(
            item, result_ref=cand["id"], decision="approved", user_ref="review-1"
        )["status"]
        == "approved"
    )
    assert inbox.enter(main_agent=True)["status"] == "idle"
    assert target.read_text() == before
    assert verify_loaded(record, root) == []
