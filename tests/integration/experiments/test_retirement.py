import importlib.util
import itertools
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
CAND = "legacy-check"
CASES = [
    {"id": "peak-102", "expected": True},
    {"id": "peak-99", "expected": False},
    {"id": "final-only", "expected": True},
]
GATE = {"fn": 0, "fp": 0}


@pytest.fixture
def t():
    spec = importlib.util.spec_from_file_location(
        "trial", ROOT / "tools/experiments/retirement/trial.py"
    )
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture
def harness(tmp_path):
    root = tmp_path / "skills"
    for name, body in [
        ("samsara", "Use check-evidence."),
        (CAND, "Old helper."),
        ("check-evidence", "Check."),
    ]:
        (root / name).mkdir(parents=True)
        (root / name / "SKILL.md").write_text(
            f"---\nname: {name}\ndescription: {name}\n---\n{body}\n"
        )
    return root, tmp_path / "work"


def stub(new_misses=(), c_fixes=False, leak=False, reuse=False):
    """Stand-in host: reads the disk on each call, reports loaded skills and session."""
    ids = itertools.count()

    def run(root, model, case):
        loaded = sorted(p.name for p in root.iterdir() if (p / "SKILL.md").is_file())
        if leak:
            loaded.append(CAND)
        assert "expected" not in case
        pred = case["id"] in {"peak-102", "final-only"}
        if (
            model == "new"
            and case["id"] in new_misses
            and not (c_fixes and CAND not in loaded)
        ):
            pred = not pred
        return {
            "session": "s0" if reuse else f"s{next(ids)}",
            "model": model,
            "predicted": pred,
            "loaded": loaded,
            "fresh": True,
            "profile_clean": True,
            "injection": {
                "index": loaded,
                "descriptions": loaded,
                "tools": loaded,
                "hooks": [],
                "global": [],
                "history": [],
            },
        }

    return run


def go(t, harness, runner, **kw):
    root, work = harness
    return t.trial(
        root=root,
        cases=CASES,
        runner=runner,
        old="old",
        new="new",
        gate=GATE,
        candidate=CAND,
        work=work,
        out=work / "record.json",
        **kw,
    )


def test_below_gate_stops_without_c(t, harness):
    rec = go(t, harness, stub())
    assert rec["status"] == "stop_below_gate" and "bc" not in rec
    assert not (harness[1] / "C").exists() and (harness[1] / "record.json").is_file()


def test_regression_opens_bc_and_restores_b(t, harness):
    rec = go(t, harness, stub(new_misses=("peak-102",), c_fixes=True))
    assert rec["ab"]["delta"]["fn"] == 1 and rec["regressed"] == ["fn"]
    assert rec["status"] == "retirement_compared"
    assert rec["bc"]["delta"]["fn"] == -1 and rec["bc"]["delta"]["cost"] < 0
    assert rec["disable"]["status"] == "pass"
    assert rec["restore"] == {"source_unchanged": True, "same_result": True, "gaps": []}
    assert (harness[0] / CAND / "SKILL.md").is_file()  # never deleted from source


def test_still_injected_is_not_a_disable(t, harness):
    rec = go(t, harness, stub(new_misses=("peak-99",), leak=True))
    assert rec["status"] == "unattributable" and rec["disable"]["status"] == "fail"


def test_reused_session_is_unattributable(t, harness):
    rec = go(t, harness, stub(new_misses=("peak-102",), reuse=True))
    assert rec["status"] == "unattributable" and "bc" not in rec


def test_unknown_load_list_stays_unknown(t, harness):
    base = stub(new_misses=("peak-102",), c_fixes=True)
    rec = go(
        t,
        harness,
        lambda r, m, c: base(r, m, c) | ({"loaded": None} if r.name == "C" else {}),
    )
    assert rec["disable"]["status"] == "unknown" and rec["status"] == "unattributable"


def test_dangling_reference_and_global_copy_fail(t, harness, tmp_path):
    root, _ = harness
    (root / "samsara" / "SKILL.md").write_text(
        "---\nname: samsara\ndescription: x\n---\nSee legacy-check/SKILL.md\n"
    )
    (tmp_path / "global" / CAND).mkdir(parents=True)
    rec = go(
        t,
        harness,
        stub(new_misses=("peak-102",), c_fixes=True),
        global_roots=(tmp_path / "global",),
    )
    fails = rec["disable"]["fails"]
    assert any("dangling" in f for f in fails) and any(
        "global copy" in f for f in fails
    )


def test_crash_is_compatibility_failure(t, harness):
    def boom(root, model, case):
        if model == "new":
            raise RuntimeError("tool schema rejected")
        return stub()(root, model, case)

    rec = go(t, harness, boom)
    assert rec["status"] == "compatibility_failure" and "bc" not in rec


def test_compare_refuses_mixed_changes(t, harness):
    root, _ = harness
    a = t.run_arm("A", root, "old", CASES, stub(), set())
    b = dict(a, model="new", harness={"x": "y"})
    assert "harness also changed" in t.compare(a, b, "model")["reasons"]
    b = dict(a, model="new", count_source="host-tokens")
    assert "count source differs" in t.compare(a, b, "model")["reasons"]
    assert (
        "harness did not change" in t.compare(a, a, "harness")["reasons"]
    )  # UI-only change


def test_refuses_unsafe_work_or_candidate(t, harness):
    root, work = harness
    for candidate in ("../skills", "/tmp", ""):
        with pytest.raises(ValueError):
            t.trial(
                root=root,
                cases=CASES,
                runner=stub(),
                old="old",
                new="new",
                gate=GATE,
                candidate=candidate,
                work=work,
            )
    work.mkdir()
    (work / "reserved").write_text("keep")
    with pytest.raises(ValueError):
        go(t, harness, stub())
    assert (work / "reserved").read_text() == "keep"


def test_unsuccessful_restore_invalidates_comparison(t, harness):
    base = stub(new_misses=("peak-102",), c_fixes=True)

    def runner(root, model, case):
        result = base(root, model, case)
        if root.name == "B-restored":
            result["loaded"] = []
        return result

    assert go(t, harness, runner)["status"] == "unattributable"


@pytest.mark.parametrize(
    "channel", ["index", "descriptions", "tools", "hooks", "global", "history"]
)
def test_residual_injection_invalidates_the_trial(t, harness, channel):
    base = stub(new_misses=("peak-102",), c_fixes=True)

    def run(root, model, case):
        result = base(root, model, case)
        if root.name == "C":
            result["injection"][channel] = [CAND]
        return result

    result = go(t, harness, run)
    assert result["status"] == "unattributable"
    assert not result["permanent_delete"] and result["recommendation"] == "keep"


def test_authorized_trial_restores_activation_config(t, harness, tmp_path):
    from skills.samsara.scripts.rsi.candidates import propose

    root, journal = tmp_path / "config", tmp_path / "logs"
    root.mkdir()
    journal.mkdir()
    config = root / "disabled"
    config.write_text("")
    baseline = {"head": "fixture", "diff": ""}
    diff = f"--- a/disabled\n+++ b/disabled\n@@ -0,0 +1 @@\n+{CAND}\n"
    changed = {"head": "fixture", "diff": diff}
    obs = {
        "kind": "method_defect",
        "source_ref": "miss-1",
        "observation": "missed peak",
        "cause_hypothesis": "redundant skill interferes with selection",
        "evidence_refs": ["trace-1"],
    }
    change = {
        "snapshot": changed,
        "diff": diff,
        "checks": ["switch"],
        "cost_target": "no additional tokens",
        "falsifier": "still injected",
    }
    candidate = propose.propose(
        obs, baseline, [], {"attempts": 1}, change=change, logs_root=journal
    )["candidate"]

    def refresh():
        return dict(
            verdicts=[{"claim": "switch", "status": "pass", "evidence": ["fixture"]}],
            external={
                "snapshot": changed,
                "status": "matched",
                "result": "pass",
                "limitations": ["config only"],
            },
            authorization={
                "action": "apply",
                "candidate": candidate["id"],
                "scope": "trial",
                "source": "fixture",
            },
            criteria={"claims": ["switch"], "controls_verified": True},
            current=baseline,
        )

    def host(directory):
        setting = (directory / "disabled").read_text()
        return {
            "version": changed if setting == CAND + "\n" else baseline,
            "behavior": {"switch": "pass"},
        }

    switch = dict(
        candidate=candidate,
        root=root,
        journal=journal,
        refresh=refresh,
        host=host,
        edits={"disabled": {"before": "", "after": CAND + "\n"}},
        disabled=lambda: config.read_text().strip() or None,
    )
    result = go(t, harness, stub(new_misses=("peak-102",), c_fixes=True), switch=switch)
    assert result["activation"]["status"] == "adopted"
    assert result["recovery"]["status"] == "recovered" and config.read_text() == ""
    assert result["status"] == "retirement_compared"
