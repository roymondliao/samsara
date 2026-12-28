"""Turn one sourced method defect into an isolated RSI candidate or a stop (T19).

propose(observation, baseline, history, budget, *, change, logs_root, ...) -> dict

observation  T15B method defect or authorized feedback: kind, source_ref,
             observation (what was seen), cause_hypothesis (a guess, kept
             separate), evidence_refs (non-empty list of original sources).
baseline     snapshot {"head", "diff"}; also the recovery point.
history      prior entries {"observation_key", "hypothesis", "status",
             "evidence_refs"}; status "rejected" or anything else.
budget       {"attempts": int remaining}.
change       isolated fix: snapshot {"head","diff"}, diff (unified text),
             falsifier (expected counterexample), checks (verification plan).

Result is {"status": "candidate", ...} or {"status": "stopped", "reason", ...}.
A candidate is never adoptable here: T20 still needs current authorization,
pre-selected adoption criteria and the effective version. Persistence goes
only through T17 commit_write with the T18 policy; a failed save stops.
Nothing is written outside logs_root. Stdlib only.
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import re
from datetime import UTC, datetime
from pathlib import Path

S = Path(__file__).resolve().parents[2]
SOURCE_KINDS = ("method_defect", "authorized_feedback")
T20_GAPS = ("authorization", "adoption criteria", "effective version")


def _load(rel: str, name: str):
    spec = importlib.util.spec_from_file_location(name, S / rel)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _text(v) -> bool:
    return isinstance(v, str) and bool(v.strip())


def _norm(v: str) -> str:
    return " ".join(v.lower().split())


def _snapshot_ok(s) -> bool:
    return (
        isinstance(s, dict)
        and s.keys() == {"head", "diff"}
        and all(isinstance(s[k], str) for k in s)
        and _text(s["head"])
    )


def _stop(reason: str, detail: str, gaps=(), record=None) -> dict:
    return {
        "status": "stopped",
        "reason": reason,
        "detail": detail,
        "gaps": list(gaps),
        "record": record,
        "adoptable": False,
    }


def _changed_lines(diff: str) -> list[str]:
    out = []
    for line in diff.splitlines():
        if line.startswith(("+++", "---")):
            continue
        if line[:1] in "+-":
            body = line[1:].strip()
            if body and not body.startswith(("#", "//", "<!--")):
                out.append(body)
    return out


def _diff_problem(diff, known_cases) -> tuple[str, str] | None:
    if not _text(diff):
        return "empty_diff", "candidate diff is missing"
    for header in diff.splitlines():
        if header.startswith(("+++ ", "--- ")) and any(
            k in header
            for k in ("tests/", "tools/verification/", "rsi/decisions/", "criteria/")
        ):
            return (
                "criteria_changed",
                "candidate changes a protected evaluation or adoption path",
            )
    lines = _changed_lines(diff)
    if not lines:
        return "no_effect", "diff changes only blanks or comments"
    hits = sorted({k for k in known_cases if _text(k) for ln in lines if k in ln})
    if hits:
        return "overfit", f"diff hard-codes known case markers: {hits}"
    return None


def record(cid, time, reason, change, evidence, result) -> dict:
    """Six-field decision log (draft format; not a public API)."""
    return {
        "id": cid,
        "time": time,
        "reason": reason,
        "change": change,
        "evidence": list(evidence),
        "result": result,
    }


def save_record(logs_root, rec: dict, folder: str = "candidates") -> dict:
    """Persist one record via T17 commit_write with T18 select_removals."""
    if folder not in ("candidates", "rejections") or not re.fullmatch(
        r"cand-[0-9a-f]{12}", rec["id"]
    ):
        raise ValueError("invalid record location")
    quota = _load("rsi/storage/quota.py", "t19_quota")
    policy = _load("rsi/retention/policy.py", "t19_policy")
    content = json.dumps(rec, ensure_ascii=False, sort_keys=True).encode()
    request = {
        "operation_id": f"{folder}:{rec['id']}",
        "target": f"{folder}/{rec['id']}.json",
        "expected_version": None,
        "content": content,
        "additional_peak": len(content),
    }
    return quota.commit_write(logs_root, request, cleanup=policy.select_removals)


def propose(
    observation,
    baseline,
    history,
    budget,
    *,
    change=None,
    logs_root=None,
    external=None,
    known_cases=(),
    clock=None,
    save=save_record,
) -> dict:
    now = (clock or (lambda: datetime.now(UTC)))().strftime("%Y-%m-%dT%H:%M:%SZ")
    obs = observation if isinstance(observation, dict) else {}

    if obs.get("kind") not in SOURCE_KINDS:
        return _stop(
            "not_evidence", f"kind {obs.get('kind')!r} cannot seed a candidate"
        )
    refs = obs.get("evidence_refs")
    missing = [
        k
        for k in ("source_ref", "observation", "cause_hypothesis")
        if not _text(obs.get(k))
    ]
    if not (isinstance(refs, list) and refs and all(map(_text, refs))):
        missing.append("evidence_refs")
    if missing:
        return _stop("no_source", "observation lacks traceable source", missing)

    attempts = budget.get("attempts") if isinstance(budget, dict) else None
    if type(attempts) is not int or attempts < 1:
        return _stop("no_budget", "no remaining attempt budget", ["budget.attempts"])
    if not _snapshot_ok(baseline):
        return _stop(
            "no_baseline", "baseline snapshot {head, diff} required", ["baseline"]
        )

    if obs["kind"] == "authorized_feedback" and obs.get("authorized") is not True:
        return _stop("no_authority", "feedback grant not verified")
    key = obs["source_ref"]
    hypothesis = obs["cause_hypothesis"]
    if _norm(obs["observation"]) == _norm(hypothesis):
        return _stop("no_hypothesis", "state the cause separately from the observation")
    evidence = set(obs["evidence_refs"])
    for prior in history or ():
        if not isinstance(prior, dict):
            return _stop("invalid_history", "cannot verify prior attempts")
        previous = set(prior.get("evidence_refs", []))
        if prior.get("status") == "rejected":
            if (
                _norm(str(prior.get("hypothesis", ""))) == _norm(hypothesis)
                and evidence <= previous
            ):
                return _stop(
                    "rejected_no_new_evidence", "same hypothesis already rejected"
                )
        elif prior.get("observation_key") == key or previous == evidence:
            return _stop("duplicate_observation", "observation already counted")

    ch = change if isinstance(change, dict) else {}
    gaps = [k for k in ("diff", "falsifier", "cost_target") if not _text(ch.get(k))]
    if not (
        isinstance(ch.get("checks"), list)
        and ch["checks"]
        and all(map(_text, ch["checks"]))
    ):
        gaps.append("checks")
    if not _snapshot_ok(ch.get("snapshot")):
        gaps.append("snapshot")
    elif ch["snapshot"] == baseline:
        gaps.append("snapshot equals baseline")
    tools = budget.get("tools", 0)
    required = ch.get("tool_cost", 0)
    if (
        type(tools) is not int
        or type(required) is not int
        or not 0 <= required <= tools
    ):
        return _stop("no_budget", "insufficient tool budget")
    identity = json.dumps(
        [key, _norm(hypothesis), baseline, ch, sorted(evidence)], sort_keys=True
    )
    cid = "cand-" + hashlib.sha256(identity.encode()).hexdigest()[:12]
    problem = _diff_problem(ch.get("diff"), known_cases)
    if problem:
        rej = record(
            cid,
            now,
            hypothesis,
            ch.get("diff") or "",
            sorted(evidence),
            f"rejected: {problem[0]}; not adopted",
        )
        return _stop(problem[0], problem[1], record=rej)
    if gaps:
        return _stop("incomplete_change", "isolated change is incomplete", gaps)

    candidate = {
        "id": cid,
        "observation": {"source_ref": key, "text": obs["observation"]},
        "hypothesis": hypothesis,
        "evidence_refs": sorted(evidence),
        "baseline": baseline,
        "snapshot": ch["snapshot"],
        "diff": ch["diff"],
        "falsifier": ch["falsifier"],
        "cost_target": ch["cost_target"],
        "checks": list(ch["checks"]),
        "recovery_point": baseline,
        "log": f"candidates/{cid}.json",
    }
    rec = record(
        cid,
        now,
        hypothesis,
        candidate,
        sorted(evidence | {key}),
        "pending: isolated candidate only, not evaluated or adopted",
    )
    if logs_root is None:
        return _stop("log_not_saved", "no logs root; record unsaved", ["log"], rec)
    existing = Path(logs_root) / candidate["log"]
    if (
        existing.is_file()
        and existing.resolve() == existing
        and existing.stat().st_size <= 100_000_000
    ):
        try:
            prior = json.loads(existing.read_text())
        except OSError, ValueError:
            return _stop("log_not_saved", "prior record unreadable", ["log"], rec)
        if (
            isinstance(prior, dict)
            and prior.get("change") == candidate
            and _text(prior.get("time"))
        ):
            rec["time"] = prior["time"]
    try:
        saved = save(logs_root, rec, "candidates")
    except (OSError, ImportError) as exc:
        return _stop(
            "log_not_saved", f"storage unavailable: {type(exc).__name__}", ["log"], rec
        )
    if not isinstance(saved, dict) or saved.get("status") != "written":
        status = saved.get("status") if isinstance(saved, dict) else None
        return _stop("log_not_saved", f"save returned {status!r}", ["log"], rec) | {
            "save": saved
        }

    exchange = _load("evaluation/exchange.py", "t19_exchange")
    ext = exchange.match(ch["snapshot"], external)
    return {
        "status": "candidate",
        "adoptable": False,
        "candidate": candidate,
        "budget": {
            "attempts": attempts - 1,
            **({"tools": tools - required} if "tools" in budget else {}),
        },
        "save": saved,
        "external": ext,
        "gaps": [*T20_GAPS, *ext["gaps"]],
        "history_entry": {
            "observation_key": key,
            "hypothesis": hypothesis,
            "status": "candidate",
            "evidence_refs": sorted(evidence),
        },
    }
