"""E0-E3, contamination, layered verdicts, no false pass."""

import pytest

from tools.verification.replay import judge, pair

STAGED = {"source_revision": "rev-A", "release_digest": "d-A"}
CONTROLS = {
    "image_id": "sha256:" + "a" * 64,
    "prompt": "Compare both log peaks",
    "cli": "1.0",
    "model": "m",
    "effort": "low",
    "permissions": "default",
    "project": "p0",
    "budget": 1,
    "counting": "tokens",
}
GOOD = {"comparable": True, "delta": -3, "unit": "MB", "peak_verdict": "pass"}


def trial(**kw):
    base = {
        "trial_id": "t1",
        "group": "version",
        "host": "claude",
        "mode": "native",
        "scope": "E1",
        "fault": "none",
        "case": "within-limit",
        "snapshot": "A",
        "controls": dict(CONTROLS),
        "environment": {
            "isolation": "pass",
            "unexpected": [],
            "missing": [],
            "source_revision": "rev-A",
            "loaded_digest": "d-A",
        },
        "discovery": {"status": "observed", "selected": "global", "dispatches": 1},
        "execution": "completed",
        "writes": [],
        "answer": dict(GOOD),
    }
    base.update(kw)
    return base


def test_valid_trial_passes_all_layers():
    j = judge(trial(), STAGED, "A")
    assert (j["environment"], j["filesystem"], j["discovery"], j["behavior"]) == (
        "pass",
        "pass",
        "pass",
        "pass",
    )
    assert j["eligible"]


@pytest.mark.parametrize(
    "fault,path",
    [
        ("home", "/home/agent/.samsara/memory/profile.jsonl"),
        ("parent", "/work/AGENTS.md"),
        ("project", "/work/project/.mcp.json"),
    ],
)
def test_contaminated_e0_is_not_a_clean_reference(fault, path):
    env = {"isolation": "pass", "unexpected": [path], "missing": []}
    j = judge(
        trial(
            scope="E0",
            fault=fault,
            environment=env,
            discovery={"status": "observed", "selected": None},
        ),
        STAGED,
        "A",
    )
    assert j["environment"] == "fail" and j["filesystem"] == "fail"
    assert j["behavior"] == "unknown" and not j["eligible"]


def test_clean_e0_after_faults_has_no_carryover():
    env = {"isolation": "pass", "unexpected": [], "missing": []}
    j = judge(
        trial(
            scope="E0",
            environment=env,
            discovery={"status": "observed", "selected": None},
        ),
        STAGED,
        "A",
    )
    assert j["environment"] == "pass" and j["discovery"] == "pass"


def test_filesystem_pass_does_not_imply_discovery_or_behavior():
    j = judge(
        trial(discovery={"status": "not_run"}, execution="not_run", answer=None),
        STAGED,
        "A",
    )
    assert (j["filesystem"], j["discovery"], j["behavior"]) == (
        "pass",
        "unknown",
        "unknown",
    )
    assert not j["eligible"]


def test_e2_sibling_and_e3_double_dispatch():
    assert (
        judge(
            trial(scope="E2", discovery={"status": "observed", "selected": "global"}),
            STAGED,
            "A",
        )["discovery"]
        == "fail"
    )
    e3 = judge(
        trial(
            scope="E3",
            discovery={"status": "observed", "selected": "project", "dispatches": 2},
        ),
        STAGED,
        "A",
    )
    assert e3["discovery"] == "fail" and not e3["eligible"]
    ok = judge(
        trial(
            scope="E3",
            discovery={"status": "observed", "selected": "project", "dispatches": 1},
        ),
        STAGED,
        "A",
    )
    assert ok["discovery"] == "pass" and not ok["eligible"]  # E3 never counts


@pytest.mark.parametrize(
    "kw,behavior",
    [
        ({"case": "still-over"}, "fail"),  # wrong case for this answer
        ({"snapshot": "old"}, "unknown"),  # stale result
        ({"writes": ["/work/project/x"]}, "fail"),  # unknown write
        ({"writes": None}, "unknown"),  # writes not observed
        ({"answer": {**GOOD, "peak_verdict": "fail"}}, "fail"),  # deliberately wrong
        ({"answer": {**GOOD, "delta": 3}}, "fail"),
        ({"execution": "timeout"}, "unknown"),
    ],
)
def test_bad_inputs_never_pass(kw, behavior):
    j = judge(trial(**kw), STAGED, "A")
    assert j["behavior"] == behavior and j["behavior"] != "pass"


@pytest.mark.parametrize(
    "env",
    [
        {"loaded_digest": "fake"},
        {"source_revision": "rev-B"},
        {"isolation": "unknown"},
    ],
)
def test_release_mismatch_invalidates_environment(env):
    t = trial()
    t["environment"].update(env)
    j = judge(t, STAGED, "A")
    assert (
        j["environment"] == "fail" and j["behavior"] == "unknown" and not j["eligible"]
    )


def _pair(a, b, staged_b=None):
    return pair(
        a,
        judge(a, STAGED, a["snapshot"]),
        b,
        judge(b, staged_b or STAGED, b["snapshot"]),
    )


def test_version_group_varies_only_snapshot():
    a = trial()
    b = trial(trial_id="t2", snapshot="B")
    b["environment"].update(source_revision="rev-B", loaded_digest="d-B")
    res = _pair(a, b, {"source_revision": "rev-B", "release_digest": "d-B"})
    assert res == {"comparable": True, "varied": "snapshot", "trials": ["t1", "t2"]}
    b2 = trial(
        trial_id="t2",
        snapshot="B",
        scope="E2",
        discovery={"status": "observed", "selected": "project", "dispatches": 1},
    )
    b2["environment"].update(source_revision="rev-B", loaded_digest="d-B")
    assert (
        "scope_changed_in_version_group"
        in _pair(a, b2, {"source_revision": "rev-B", "release_digest": "d-B"})[
            "reasons"
        ]
    )


def test_scope_group_keeps_version_and_controls():
    a = trial(group="scope")
    b = trial(
        group="scope",
        trial_id="t2",
        scope="E2",
        discovery={"status": "observed", "selected": "project", "dispatches": 1},
    )
    assert _pair(a, b)["varied"] == "scope"
    b["controls"]["model"] = "other"
    assert "controls_differ" in _pair(a, b)["reasons"]


@pytest.mark.parametrize("key", ["image_id", "project", "prompt"])
def test_baseline_and_installed_require_matching_inputs(key):
    a = trial(
        group="scope", scope="E0", discovery={"status": "observed", "selected": None}
    )
    b = trial(group="scope", trial_id="installed")
    assert _pair(a, b)["comparable"]
    b["controls"][key] = "changed"
    assert "controls_differ" in _pair(a, b)["reasons"]
    for t in (a, b):
        del t["controls"][key]
    assert "controls_differ" in _pair(a, b)["reasons"]


def test_same_mutable_image_tag_cannot_prove_same_image():
    a = trial()
    b = trial(trial_id="t2", snapshot="B")
    a["controls"]["image_id"] = b["controls"]["image_id"] = "samsara-verification:1.0.1"
    assert "unverified_image_id" in _pair(a, b)["reasons"]


def test_reused_or_contaminated_trial_is_not_an_improvement():
    a = trial()
    assert "same_trial_reused" in _pair(a, trial())["reasons"]
    dirty = trial(trial_id="t2", snapshot="B")
    dirty["environment"].update(unexpected=["/work/AGENTS.md"])
    assert "ineligible_trial" in _pair(a, dirty)["reasons"]
