"""Read-only verdicts: independent criteria x evidence bound to one snapshot."""

import runpy
from pathlib import Path

helper = Path(__file__).resolve().parents[3] / "scripts/observations.py"
if not helper.is_file() or helper.resolve() != helper:
    raise ImportError("missing or redirected observation helper")
observations = runpy.run_path(str(helper))
finite = observations["finite"]
trace_gap = observations["trace_gap"]

ORDER = ("fail", "unknown", "pass")


def _rejection(item, req, snapshot, traces):
    """Return why an evidence item cannot support req, or None if usable."""
    if item.get("snapshot") != snapshot or item.get("worktree_changed"):
        return "stale snapshot"
    if item.get("kind") != "observation":
        return f"{item.get('kind') or 'unlabeled'} is not an observation"
    if item.get("command_exit_only"):
        return "no behavioral observation"
    if item.get("author_only"):
        return "author self-assessment only"
    if item.get("status") != "ran":
        return f"case {item.get('status') or 'not run'}"
    if not isinstance(item.get("source"), str) or not item["source"].strip():
        return "missing source"
    if item.get("metric") != req.get("metric") or item.get("unit") != req.get("unit"):
        return f"metric {item.get('metric')}/{item.get('unit')} does not cover {req.get('metric')}/{req.get('unit')}"
    conditions = item.get("conditions")
    if req.get("conditions") and req["conditions"] != conditions:
        return "conditions differ"
    value = item.get("value")
    if req["op"] == "==" and (
        value is None or type(value) is not type(req["expected"])
    ):
        return "missing or mistyped value"
    if item["source"].startswith("#/traces/") or (
        isinstance(conditions, dict) and "statistic" in conditions
    ):
        if not req.get("conditions"):
            return "missing trace criterion"
        return trace_gap(item, traces)
    if req["op"] == "<=":
        if not finite(value):
            return "non-finite value"
        required = req.get("conditions") or {}
        method = required.get("method")
        if not isinstance(method, str) or not method.strip():
            return "missing measurement method"
    return None


def _violates(req, value):
    return value > req["limit"] if req["op"] == "<=" else value != req["expected"]


def verdict(req, criteria, evidence, snapshot, traces=None):
    claim = req.get("claim")
    gaps, used = [], []
    source = criteria.get("source")
    if (
        not isinstance(source, str)
        or not source.strip()
        or criteria.get("author_modified")
        or criteria.get("source_kind") in ("author-only", "self-report")
    ):
        gaps.append("criteria not independent")
    if not snapshot or not claim or not req.get("metric") or not req.get("unit"):
        gaps.append("missing scope")
    valid_rule = (req.get("op") == "<=" and finite(req.get("limit"))) or (
        req.get("op") == "==" and req.get("expected") is not None
    )
    if not valid_rule:
        gaps.append("unsupported or incomplete criterion")
    if gaps:
        return {"claim": claim, "status": "unknown", "evidence": [], "gaps": gaps}

    failing = False
    for item in evidence:
        if item.get("claim") != claim:
            continue
        reason = _rejection(item, req, snapshot, traces)
        if reason:
            gaps.append(f"{item.get('source') or item.get('id')}: {reason}")
            continue
        used.append(item["source"])
        failing = failing or _violates(req, item["value"])
    if not used:
        gaps.append(f"no usable evidence for {claim}")
    status = "fail" if failing else ("pass" if used and not gaps else "unknown")
    return {"claim": claim, "status": status, "evidence": used, "gaps": gaps}


def check(requirements, criteria, evidence, snapshot, traces=None):
    """fail > unknown > pass; no requirements -> unknown. Gaps kept even on fail."""
    verdicts = [verdict(r, criteria, evidence, snapshot, traces) for r in requirements]
    if not verdicts:
        return {
            "verdicts": [],
            "overall": "unknown",
            "gaps": ["no required conditions"],
        }
    overall = min((v["status"] for v in verdicts), key=ORDER.index)
    gaps = [f"{v['claim']}: {g}" for v in verdicts for g in v["gaps"]]
    return {"verdicts": verdicts, "overall": overall, "gaps": gaps}
