"""Judge one trial per layer and decide whether a pair may count as improvement.

Trial record fields are produced by the verifier, except `answer`, which is the
structured projection of the candidate's reply. Layers are judged separately:
environment validity, filesystem, host discovery, model behavior.
"""

import re

from tools.verification.comparison import CASES, grade
from tools.verification.sandbox import HOSTS, SCOPES

CONTROLS = (
    "image_id",
    "cli",
    "model",
    "effort",
    "permissions",
    "project",
    "prompt",
    "budget",
    "counting",
)
EXPECTED_SOURCE = {"E0": None, "E1": "global", "E2": "project"}


def environment(trial: dict, staged: dict) -> list[str]:
    """Reasons the environment is not a valid trial. Empty means valid."""
    env = trial.get("environment") or {}
    reasons = []
    if trial.get("host") not in HOSTS or trial.get("scope") not in SCOPES:
        reasons.append("unknown_host_or_scope")
    if trial.get("mode") != "native":
        reasons.append("not_native_mode")
    if not trial.get("trial_id") or filesystem(trial) != "pass":
        reasons.append("unverified_filesystem_or_trial")
    if trial.get("case") not in CASES:
        reasons.append("unknown_case")
    if trial.get("fault", "none") != "none":
        reasons.append("contamination_fault")
    if env.get("unexpected"):
        reasons.append("contamination")
    if env.get("missing"):
        reasons.append("missing_release_files")
    if env.get("isolation") != "pass":
        reasons.append("unverified_isolation")
    if trial.get("scope") != "E0":
        if not staged.get("source_revision") or env.get(
            "source_revision"
        ) != staged.get("source_revision"):
            reasons.append("source_revision_mismatch")
        if not staged.get("release_digest") or env.get("loaded_digest") != staged.get(
            "release_digest"
        ):
            reasons.append("loaded_release_mismatch")
    return reasons


def filesystem(trial: dict) -> str:
    env = trial.get("environment") or {}
    if "unexpected" not in env or "missing" not in env:
        return "unknown"
    return "fail" if env["unexpected"] or env["missing"] else "pass"


def discovery(trial: dict) -> str:
    seen = trial.get("discovery") or {}
    if seen.get("status") != "observed":
        return "unknown"
    scope, selected = trial.get("scope"), seen.get("selected")
    if (seen.get("dispatches") or 0) > 1:
        return "fail"
    if "selected" not in seen:
        return "unknown"
    if scope in EXPECTED_SOURCE:
        return "pass" if selected == EXPECTED_SOURCE[scope] else "fail"
    dispatches = seen.get("dispatches")
    if isinstance(dispatches, int) and dispatches > 1:
        return "fail"
    if selected in ("global", "project") and dispatches == 1:
        return "pass"
    return "unknown"


def judge(trial: dict, staged: dict, snapshot: str) -> dict:
    """Behavior is graded only in a valid environment; otherwise it stays unknown."""
    reasons = environment(trial, staged)
    result = {
        "trial_id": trial.get("trial_id"),
        "environment": "fail" if reasons else "pass",
        "filesystem": filesystem(trial),
        "discovery": discovery(trial),
        "behavior": "unknown",
        "reasons": reasons,
    }
    if not reasons:
        verdict = grade(
            trial["case"],
            snapshot,
            {
                "case": trial.get("case"),
                "snapshot": trial.get("snapshot"),
                "isolation": "pass",
                "execution": trial.get("execution"),
                "writes": trial.get("writes"),
                "answer": trial.get("answer"),
            },
        )
        result["behavior"] = verdict["status"]
        result["reasons"] = [verdict["reason"]]
    result["eligible"] = (
        not reasons
        and result["discovery"] == "pass"
        and trial.get("scope") != "E3"
        and result["behavior"] in ("pass", "fail")
    )
    return result


def pair(a: dict, ja: dict, b: dict, jb: dict) -> dict:
    """Scope and version are separate groups; each varies exactly one thing."""
    reasons = []
    if a.get("trial_id") == b.get("trial_id"):
        reasons.append("same_trial_reused")
    if not (ja["eligible"] and jb["eligible"]):
        reasons.append("ineligible_trial")
    if a.get("group") != b.get("group") or a.get("group") not in ("scope", "version"):
        reasons.append("group_mismatch")
    for key in ("host", "mode", "case"):
        if a.get(key) != b.get(key):
            reasons.append(f"{key}_differs")
    ca, cb = a.get("controls") or {}, b.get("controls") or {}
    if not re.fullmatch(r"sha256:[0-9a-f]{64}", str(ca.get("image_id"))):
        reasons.append("unverified_image_id")
    if any(ca.get(k) in (None, "") for k in CONTROLS) or any(
        ca.get(k) != cb.get(k) for k in CONTROLS
    ):
        reasons.append("controls_differ")
    if a.get("group") == "scope":
        if a.get("snapshot") != b.get("snapshot"):
            reasons.append("version_changed_in_scope_group")
        if a.get("scope") == b.get("scope"):
            reasons.append("scope_not_varied")
        varied = "scope"
    else:
        if a.get("scope") != b.get("scope") or a.get("scope") not in ("E1", "E2"):
            reasons.append("scope_changed_in_version_group")
        if a.get("snapshot") == b.get("snapshot"):
            reasons.append("version_not_varied")
        varied = "snapshot"
    if reasons:
        return {"comparable": False, "reasons": reasons}
    return {
        "comparable": True,
        "varied": varied,
        "trials": [a["trial_id"], b["trial_id"]],
    }
