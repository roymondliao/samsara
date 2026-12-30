import importlib.util
import json
import subprocess
from datetime import UTC, datetime
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
S = ROOT / "skills/samsara/scripts"
SAMPLES = json.loads((ROOT / "tests/fixtures/improvement.json").read_text())
REL = "skills/samsara/playbooks/review.md"
BEFORE = "# Review\n\n1. Read the claim.\n2. Check evidence.\n3. Report gaps.\n"
LINE = "- Compare the maximum over every recorded transition with the limit, not only the final value.\n"
AFTER = BEFORE + LINE
DIFF = f"--- a/{REL}\n+++ b/{REL}\n@@ -5,0 +6 @@\n+{LINE}"
BASE = {"head": "a" * 40, "diff": ""}
CHECKS = ["96->99->99 passes", "96->102->99 fails", "final-only input is unknown"]


def _load(rel, name):
    spec = importlib.util.spec_from_file_location(name, S / rel)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture
def m():
    return _load("rsi/decisions/apply.py", "apply")


@pytest.fixture
def env(tmp_path):
    """candidate saved on disk, an isolated trial repo and a journal root."""
    p = _load("rsi/candidates/propose.py", "propose")
    defect = SAMPLES["method_defect"]
    logs = tmp_path / "logs"
    logs.mkdir()
    change = {
        "snapshot": {"head": "a" * 40, "diff": DIFF},
        "diff": DIFF,
        "falsifier": "96 -> 102 -> 99 still passes",
        "cost_target": "no extra calls",
        "checks": CHECKS,
    }
    out = p.propose(
        defect,
        BASE,
        [],
        {"attempts": 1},
        change=change,
        logs_root=logs,
        known_cases=("evt-method-1",),
        clock=lambda: datetime(2026, 12, 26, tzinfo=UTC),
    )
    cand = json.loads((logs / out["candidate"]["log"]).read_text())["change"]
    trial = tmp_path / "trial"
    (trial / REL).parent.mkdir(parents=True)
    (trial / REL).write_text(BEFORE)
    subprocess.run(["git", "init", "--quiet", str(trial)], check=True)
    journal = tmp_path / "journal"
    journal.mkdir()
    return cand, trial, journal


def host(root, calls=None):
    """Stand-in host: reloads from disk and reports version and behavior."""
    text = (Path(root) / REL).read_text()
    if calls is not None:
        calls.append(text)
    version = (
        BASE
        if text == BEFORE
        else {"head": "a" * 40, "diff": DIFF}
        if text == AFTER
        else {"head": "?", "diff": text}
    )

    behavior = dict.fromkeys(CHECKS, "pass")
    if text != AFTER:
        behavior[CHECKS[1]] = "fail"
    return {"version": version, "behavior": behavior}


def grant(c):
    return {
        "source": "trial-owner",
        "action": "apply",
        "candidate": c["id"],
        "scope": "trial",
    }


def good_inputs(c, **kw):
    base = dict(
        verdicts=[
            {"claim": x, "status": "pass", "evidence": ["control-trace"], "gaps": []}
            for x in CHECKS
        ],
        external={
            "status": "matched",
            "snapshot": c["snapshot"],
            "result": "pass",
            "limitations": ["synthetic"],
        },
        authorization=grant(c),
        criteria={"controls_verified": True, "claims": CHECKS, "max_cost": 2},
        current=BASE,
        cost=1,
    )
    return base | kw


def run(m, c, trial, journal, **kw):
    d = m.decide(c, **good_inputs(c))
    assert d["decision"] == "trial", d
    return m.apply_candidate(
        c,
        d,
        refresh=kw.pop("refresh", lambda: good_inputs(c)),
        root=trial,
        edits={REL: {"before": BEFORE, "after": AFTER}},
        host=kw.pop("host", host),
        journal=journal,
        **kw,
    )


def test_adopt_then_recover_matches_source_host_behavior(m, env):
    c, trial, journal = env
    out = run(m, c, trial, journal)
    assert out["status"] == "adopted" and out["effective"] == c["snapshot"]
    assert (trial / REL).read_text() == AFTER and host(trial)["version"] == c[
        "snapshot"
    ]
    assert (
        json.loads((journal / f"decisions/{c['id']}/adopted.json").read_text())[
            "recovery_point"
        ]
        == BASE
    )
    rec = m.recover(c["id"], root=trial, journal=journal, host=host)
    assert rec["status"] == "recovered" and rec["host_version"] == BASE
    assert (
        m.recover(c["id"], root=trial, journal=journal, host=host)["log"] == "unchanged"
    )
    assert (trial / REL).read_text() == BEFORE
    assert host(trial)["behavior"]["96->102->99 fails"] == "fail"
    assert (journal / f"decisions/{c['id']}/recovered.json").is_file()


def test_removing_an_instruction_requires_exposure_and_preserved_behavior(m, tmp_path):
    proposer = _load("rsi/candidates/propose.py", "propose")
    diff = f"--- a/{REL}\n+++ b/{REL}\n@@ -6 +5,0 @@\n-{LINE}"
    exposure = "The host loaded the intended instructions in both runs"
    control = "Unrelated reviews still enforce their access limits"
    claims = [*CHECKS, exposure, control]
    proposal = proposer.propose(
        {
            "kind": "authorized_feedback",
            "authorized": True,
            "source_ref": "feedback-1",
            "observation": "The same peak check appears in two guides.",
            "cause_hypothesis": "A shared guard may already cover both routes.",
            "evidence_refs": ["review-trace"],
        },
        BASE,
        [],
        {"attempts": 1},
        change={
            "snapshot": {**BASE, "diff": diff},
            "diff": diff,
            "falsifier": "An intermediate violation goes undetected.",
            "cost_target": "Reduce duplicate guidance",
            "checks": claims,
        },
        logs_root=tmp_path,
    )
    assert proposal["status"] == "candidate" and not proposal["adoptable"]
    candidate = proposal["candidate"]
    inputs = good_inputs(candidate, cost=0)
    inputs["criteria"]["claims"] = claims
    load = {"claim": exposure, "status": "unknown", "gaps": ["load trace"]}
    access = {"claim": control, "status": "pass", "evidence": ["access-trace"]}
    inputs["verdicts"].extend([load, access])
    pending = m.decide(candidate, **inputs)
    assert pending["decision"] == "pending"
    assert f"evidence: {exposure}" in pending["gaps"]

    load.update(status="pass", gaps=[], evidence=["load-trace"])
    assert m.decide(candidate, **inputs)["decision"] == "trial"

    access.update(status="fail", evidence=["unexpected-access"])
    rejected = m.decide(candidate, **inputs)
    assert rejected["decision"] == "reject"
    assert f"counterexample: {control}" in rejected["reasons"]


def test_false_positive_is_rejected_with_saved_reason(m, env):
    c, trial, journal = env
    verdicts = [
        {"claim": CHECKS[0], "status": "pass", "evidence": [], "gaps": []},
        {"claim": CHECKS[1], "status": "fail", "evidence": ["traces/A"], "gaps": []},
    ]
    d = m.decide(c, **good_inputs(c, verdicts=verdicts))
    assert d["decision"] == "reject" and any(CHECKS[1] in r for r in d["reasons"])
    assert m.save(journal, c["id"], "rejected", d)["status"] == "written"
    assert json.loads((journal / f"decisions/{c['id']}/rejected.json").read_text()) == d
    out = m.apply_candidate(
        c,
        d,
        root=trial,
        edits={REL: {"before": BEFORE, "after": AFTER}},
        host=host,
        journal=journal,
    )
    assert (
        out["reason"] == "not_authorized_for_trial"
        and (trial / REL).read_text() == BEFORE
    )


@pytest.mark.parametrize(
    "change,want,flag",
    [
        ({"authorization": None}, "pending", "authorization"),
        (
            {
                "authorization": {
                    "action": "apply",
                    "candidate": "cand-000000000000",
                    "scope": "trial",
                }
            },
            "pending",
            "authorization",
        ),
        ({"current": {"head": "b" * 40, "diff": ""}}, "pending", "version drift"),
        ({"verdicts": []}, "pending", "evidence"),
        ({"external": {"status": "missing"}}, "pending", "external result missing"),
        ({"external": {"status": "mismatch"}}, "reject", "another snapshot"),
        ({"cost": 3}, "reject", "cost"),
        ({"cost": None}, "pending", "cost"),
        ({"criteria": {}}, "pending", "adoption criteria"),
    ],
)
def test_missing_or_bad_inputs_never_trial(m, env, change, want, flag):
    c = env[0]
    d = m.decide(c, **good_inputs(c, **change))
    assert d["decision"] == want
    assert any(flag in x for x in d["reasons"] + d["gaps"])


def test_candidate_editing_criteria_is_rejected(m, env):
    c = dict(
        env[0],
        diff="--- a/tests/unit/skills/test_check_evidence.py\n+++ b/tests/unit/skills/test_check_evidence.py\n+pass\n",
    )
    assert m.decide(c, **good_inputs(c))["decision"] == "reject"


def test_intent_log_failure_leaves_source(m, env):
    c, trial, journal = env
    out = run(m, c, trial, journal, save=lambda *a: {"status": "no_space"})
    assert out["reason"] == "log_not_saved" and (trial / REL).read_text() == BEFORE


def test_formal_source_and_drift_refused(m, env, tmp_path):
    c, trial, journal = env
    assert (
        run(m, c, trial, journal, formal=(tmp_path,))["reason"]
        == "formal_source_refused"
    )
    (trial / REL).write_text(BEFORE + "user line\n")
    assert run(m, c, trial, journal)["reason"] == "version_drift"


class Crash(Exception):
    pass


@pytest.mark.parametrize("stage", ["source", "reload", "conclusion"])
def test_interrupt_then_resume_writes_once(m, env, stage):
    c, trial, journal = env

    def hook(s):
        if s == stage:
            raise Crash(s)

    with pytest.raises(Crash):
        run(m, c, trial, journal, checkpoint=hook)
    assert (trial / REL).read_text() == AFTER
    assert not (journal / f"decisions/{c['id']}/adopted.json").exists()
    calls = []
    out = run(m, c, trial, journal, host=lambda r: host(r, calls))
    assert out["status"] == "adopted" and (trial / REL).read_text() == AFTER
    assert len(calls) == 1
    assert run(m, c, trial, journal)["reason"] == "already applied"


def test_host_still_old_or_unknown_disables_candidate(m, env):
    c, trial, journal = env
    observed = []

    def stale_host(root):
        observed.append((root / REL).read_text())
        return {"version": BASE, "behavior": dict.fromkeys(CHECKS, "pass")}

    out = run(m, c, trial, journal, host=stale_host)
    assert out["status"] == "unconfirmed"
    assert observed[0] == AFTER
    assert out["recovery"]["status"] == "recovered"
    assert out["recovery"]["host_version"] == BASE
    assert (trial / REL).read_text() == BEFORE


def test_host_crash_counts_as_unknown(m, env):
    c, trial, journal = env

    def boom(r):
        raise RuntimeError("reload lost")

    out = run(m, c, trial, journal, host=boom)
    assert out["status"] == "unconfirmed" and "reload lost" in out["reason"]
    assert (trial / REL).read_text() == BEFORE and out["recovery"][
        "status"
    ] == "partial"


def test_behavior_fail_reverts(m, env):
    c, trial, journal = env
    bad = lambda r: dict(host(r), behavior={x: "fail" for x in CHECKS})  # noqa: E731
    out = run(m, c, trial, journal, host=bad)
    assert out["status"] == "reverted" and (trial / REL).read_text() == BEFORE


def test_conclusion_write_failure_stops_and_recovers(m, env):
    c, trial, journal = env

    def flaky(j, cid, stage, body):
        return (
            {"status": "io_error"}
            if stage == "adopted"
            else m.save(j, cid, stage, body)
        )

    out = run(m, c, trial, journal, save=flaky)
    assert out["status"] == "reverted" and (trial / REL).read_text() == BEFORE


def test_recover_keeps_unrelated_user_edit(m, env):
    c, trial, journal = env
    run(m, c, trial, journal)
    (trial / REL).write_text("# Review (user)\n" + AFTER.split("\n", 1)[1])
    rec = m.recover(c["id"], root=trial, journal=journal)
    assert rec["status"] == "recovered"
    assert (trial / REL).read_text() == "# Review (user)\n" + BEFORE.split("\n", 1)[1]


def test_recover_conflict_keeps_user_text(m, env):
    c, trial, journal = env
    run(m, c, trial, journal)
    edited = AFTER.replace(LINE, LINE.rstrip() + " (user tweak)\n")
    (trial / REL).write_text(edited)
    rec = m.recover(c["id"], root=trial, journal=journal, host=host)
    assert rec["status"] == "partial" and rec["conflicts"] == [REL]
    assert (trial / REL).read_text() == edited


def test_refresh_and_actual_diff_are_required(m, env):
    c, trial, journal = env
    assert (
        run(m, c, trial, journal, refresh=lambda: good_inputs(c, authorization=None))[
            "status"
        ]
        == "stopped"
    )
    d = m.decide(c, **good_inputs(c))
    result = m.apply_candidate(
        c,
        d,
        root=trial,
        edits={REL: {"before": BEFORE, "after": "unauthorized"}},
        host=host,
        journal=journal,
        refresh=lambda: good_inputs(c),
    )
    assert result["reason"] == "diff_mismatch"
    assert (trial / REL).read_text() == BEFORE


def test_recovered_record_invalidates_prior_adoption(m, env):
    c, trial, journal = env
    assert run(m, c, trial, journal)["status"] == "adopted"
    assert (
        m.recover(c["id"], root=trial, journal=journal, host=host)["status"]
        == "recovered"
    )
    assert run(m, c, trial, journal)["status"] == "stopped"


def test_revoked_while_reloading_rolls_back(m, env):
    c, trial, journal = env
    grant_inputs = good_inputs(c)

    def revoke(stage):
        if stage == "reload":
            grant_inputs["authorization"] = None

    result = run(m, c, trial, journal, refresh=lambda: grant_inputs, checkpoint=revoke)
    assert result["status"] == "unconfirmed"
    assert (trial / REL).read_text() == BEFORE


def test_intent_without_source_needs_reconciliation(m, env):
    c, trial, journal = env

    def interrupted(*args):
        raise Crash

    original = m._put
    m._put = interrupted
    with pytest.raises(Crash):
        run(m, c, trial, journal)
    m._put = original
    assert run(m, c, trial, journal)["reason"] == "verify_delivery"
    assert (trial / REL).read_text() == BEFORE
