"""Read-only arithmetic for observations backed by local numeric traces."""

import runpy
from pathlib import Path

helper = Path(__file__).resolve().parents[3] / "scripts/observations.py"
if not helper.is_file() or helper.resolve() != helper:
    raise ImportError("missing or redirected observation helper")
observations = runpy.run_path(str(helper))
finite = observations["finite"]
trace_gap = observations["trace_gap"]


def gaps_for(obs, traces):
    for field in ("source", "snapshot", "metric", "unit"):
        if not isinstance(obs.get(field), str) or not obs[field].strip():
            yield field
    if not finite(obs.get("value")):
        yield "value"
    if gap := trace_gap(obs, traces):
        yield gap


def compare(baseline, candidate, traces, allowed_changes=()):
    sources = [baseline.get("source"), candidate.get("source")]
    gaps = [
        f"{role}.{gap}"
        for role, obs in (("baseline", baseline), ("candidate", candidate))
        for gap in gaps_for(obs, traces)
    ]
    for key in ("metric", "unit"):
        if baseline.get(key) != candidate.get(key):
            gaps.append(f"{key} differs")
    left, right = baseline.get("conditions"), candidate.get("conditions")
    if isinstance(left, dict) and isinstance(right, dict):
        controlled = set(allowed_changes) - {"method", "statistic"}
        for key in sorted(left.keys() | right.keys()):
            if (
                key not in left
                or key not in right
                or (key not in controlled and left[key] != right[key])
            ):
                gaps.append(f"conditions.{key} differs")
    if not gaps:
        try:
            delta = candidate["value"] - baseline["value"]
            if finite(delta):
                return {
                    "comparable": True,
                    "delta": delta,
                    "unit": candidate["unit"],
                    "sources": sources,
                }
        except OverflowError:
            pass
        gaps.append("non-finite delta")
    return {"comparable": False, "gaps": gaps, "sources": sources}
