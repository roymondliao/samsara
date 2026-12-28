"""T21: model upgrade (A/B) and capability retirement (B/C) trial.

Standard library only. Nothing here calls a model: `runner` is injected, so a
stand-in proves only the control flow. C is built in a throwaway copy; the B
source tree is never edited or deleted. Costs come from T08 `selected_cost`
(file bytes), never from a host token count.
"""

from skills.samsara.scripts.rsi.decisions import apply
import hashlib
import re
from copy import deepcopy
import importlib.util
import json
import shutil
from pathlib import Path

_CATALOG = Path(__file__).resolve().parents[1] / "context/catalog.py"


def _catalog():
    spec = importlib.util.spec_from_file_location("t21_catalog", _CATALOG)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def digest(root):
    root = Path(root)
    return {
        p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in sorted(root.rglob("*"))
        if p.is_file() and "__pycache__" not in p.parts
    }


def run_arm(name, root, model, cases, runner, sessions, count_source="file-bytes"):
    """Run every fixed case in a new session. Session reuse makes the arm invalid."""
    results, gaps = [], []
    for case in cases:
        try:
            r = runner(
                Path(root),
                model,
                deepcopy({"id": case["id"], "input": case.get("input")}),
            )
        except Exception as e:  # a crash is a compatibility failure, not a result
            r = {"error": str(e)}
        sid = r.get("session")
        if not sid or sid in sessions:
            gaps.append(f"{name}/{case['id']}: session not fresh")
        sessions.add(sid)
        if r.get("model") != model:
            gaps.append(f"{name}/{case['id']}: host reported model {r.get('model')}")
        if r.get("fresh") is not True or r.get("profile_clean") is not True:
            gaps.append(f"{name}/{case['id']}: scope or session unverified")
        results.append(
            {
                "injection": r.get("injection"),
                "case": case["id"],
                "expected": case["expected"],
                "predicted": r.get("predicted"),
                "loaded": r.get("loaded"),
                "error": r.get("error"),
                "session": sid,
            }
        )
    cost = _catalog().selected_cost(root)
    return {
        "arm": name,
        "model": model,
        "harness": digest(root),
        "inputs": [c["id"] for c in cases],
        "count_source": count_source,
        "cost": cost["index_bytes"],
        "results": results,
        "gaps": gaps,
    }


def score(arm):
    s = {"tp": 0, "fn": 0, "fp": 0, "tn": 0, "unknown": 0, "errors": 0}
    for r in arm["results"]:
        if r["error"]:
            s["errors"] += 1
        elif type(r["predicted"]) is not bool:
            s["unknown"] += 1
        else:
            s[
                {
                    (True, True): "tp",
                    (True, False): "fn",
                    (False, True): "fp",
                    (False, False): "tn",
                }[(r["expected"], r["predicted"])]
            ] += 1
    return s


def compare(base, cand, vary):
    """Candidate minus base. Only `vary` ("model" or "harness") may differ."""
    reasons = list(base["gaps"] + cand["gaps"])
    if base["inputs"] != cand["inputs"]:
        reasons.append("inputs differ")
    if base["count_source"] != cand["count_source"]:
        reasons.append("count source differs")
    for k in ("model", "harness"):
        same = base[k] == cand[k]
        if k == vary and same:
            reasons.append(f"{k} did not change")
        if k != vary and not same:
            reasons.append(f"{k} also changed")
    sb, sc = score(base), score(cand)
    if sb["unknown"] or sc["unknown"]:
        reasons.append("some predictions unknown")
    if sb["errors"] or sc["errors"]:
        reasons.append("compatibility failure")
    delta = {k: sc[k] - sb[k] for k in sb} | {"cost": cand["cost"] - base["cost"]}
    if reasons:
        return {"status": "unattributable", "reasons": reasons, "base": sb, "cand": sc}
    return {"status": "comparable", "delta": delta, "base": sb, "cand": sc}


def regressed(cmp, gate):
    """Gate is fixed before the run, e.g. {"fn": 0, "fp": 0, "cost": 0}: max allowed increase."""
    return [k for k, limit in gate.items() if cmp["delta"].get(k, 0) > limit]


def disable_check(b_root, c_root, name, c_arm, global_roots=(), source_before=None):
    """Evidence that `name` was really off in C. Missing evidence -> unknown, not pass."""
    fails, gaps = [], []
    if source_before is not None and digest(b_root) != source_before:
        fails.append("B source hash changed")
    if (Path(c_root) / name).exists():
        fails.append("candidate still present in C")
    for p in Path(c_root).rglob("*"):
        if p.is_file() and f"{name}/" in p.read_text(errors="ignore"):
            fails.append(f"dangling reference: {p.relative_to(c_root).as_posix()}")
    for g in global_roots:
        if (Path(g) / name).exists():
            fails.append(f"global copy: {g}")
    for r in c_arm["results"]:
        if r["loaded"] is None:
            gaps.append(f"{r['case']}: actual load list unknown")
        elif name in r["loaded"]:
            fails.append(f"{r['case']}: candidate index/description still injected")
        for channel in ("index", "descriptions", "tools", "hooks", "global", "history"):
            members = (r.get("injection") or {}).get(channel)
            if not isinstance(members, list):
                gaps.append(f"{r['case']}: {channel} unknown")
            elif name in members:
                fails.append(f"{r['case']}: {channel} still references {name}")
    status = "fail" if fails else "unknown" if gaps else "pass"
    return {"status": status, "fails": fails, "gaps": gaps}


def trial(
    *,
    root,
    cases,
    runner,
    old,
    new,
    gate,
    candidate,
    work,
    global_roots=(),
    out=None,
    switch=None,
):
    """A old/B new on the same harness; only a regression opens B/C; then restore B."""
    root, work = Path(root), Path(work)
    if (
        not re.fullmatch(r"[a-z0-9][a-z0-9-]*", candidate)
        or not (root / candidate / "SKILL.md").is_file()
    ):
        raise ValueError("unknown skill")
    if (
        work.resolve().is_relative_to(root.resolve())
        or work.is_symlink()
        or work.exists()
    ):
        raise ValueError("use a fresh isolated work directory outside the source")
    if any(p.is_symlink() for p in root.rglob("*")):
        raise ValueError("linked input")
    if (
        not cases
        or not gate
        or set(gate) - {"fn", "fp", "cost"}
        or any(type(limit) is not int or limit < 0 for limit in gate.values())
    ):
        raise ValueError("provide fixed cases and regression limits")
    if out and not Path(out).resolve().is_relative_to(work.resolve()):
        raise ValueError("record outside work directory")
    sessions, rec = set(), {"candidate": candidate, "gate": gate}
    before = digest(root)

    def fresh(name, model, disabled=False):
        path = work / name

        def skip(folder, names):
            return (
                {"__pycache__", candidate}
                if disabled and Path(folder) == root
                else {"__pycache__"}
            )

        shutil.copytree(root, path, ignore=skip)
        pinned = digest(path)
        arm = run_arm(name, path, model, cases, runner, sessions)
        if pinned != arm["harness"]:
            arm["gaps"].append("trial files changed")
        return arm

    a = fresh("A", old)
    b = fresh("B", new)
    rec["arms"] = [a, b]
    rec["ab"] = ab = compare(a, b, "model")
    if any(r["error"] for r in a["results"] + b["results"]):
        rec["status"] = "compatibility_failure"
    elif ab["status"] != "comparable":
        rec["status"] = "unattributable"
    elif not rec.setdefault("regressed", regressed(ab, gate)):
        rec["status"] = "stop_below_gate"
    else:
        c_root = work / "C"
        if switch:
            trial_candidate = switch["candidate"]
            current = switch["refresh"]
            decision = apply.decide(trial_candidate, **current())
            applied = apply.apply_candidate(
                trial_candidate,
                decision,
                root=switch["root"],
                host=switch["host"],
                journal=switch["journal"],
                edits=switch["edits"],
                refresh=current,
            )
            rec["activation"] = applied
            if applied["status"] != "adopted":
                return {
                    **rec,
                    "status": "unattributable",
                    "permanent_delete": False,
                    "recommendation": "keep",
                }
        try:
            if switch and switch["disabled"]() != candidate:
                return {
                    **rec,
                    "status": "unattributable",
                    "permanent_delete": False,
                    "recommendation": "keep",
                }
            c = fresh("C", new, disabled=True)
        finally:
            if switch:
                rec["recovery"] = apply.recover(
                    switch["candidate"]["id"],
                    root=switch["root"],
                    host=switch["host"],
                    journal=switch["journal"],
                )
        rec["arms"].append(c)
        rec["bc"] = compare(b, c, "harness")
        rec["disable"] = disable_check(root, c_root, candidate, c, global_roots, before)
        b2 = fresh("B-restored", new)
        rec["arms"].append(b2)
        same = [x["predicted"] for x in b2["results"]] == [
            x["predicted"] for x in b["results"]
        ]
        rec["restore"] = {
            "source_unchanged": digest(root) == before,
            "same_result": same,
            "gaps": b2["gaps"],
        }
        ok = rec["disable"]["status"] == "pass" and rec["bc"]["status"] == "comparable"
        if switch:
            ok = (
                ok
                and rec["recovery"]["status"] == "recovered"
                and switch["disabled"]() is None
            )
        ok = (
            ok
            and same
            and not b2["gaps"]
            and b2["harness"] == before
            and all(
                r["loaded"] and candidate in r["loaded"]
                for r in b["results"] + b2["results"]
            )
        )
        rec["status"] = "retirement_compared" if ok else "unattributable"
    rec["source_unchanged"] = digest(root) == before
    if not rec["source_unchanged"]:
        rec["status"] = "unattributable"
    rec["permanent_delete"] = False
    rec["recommendation"] = "keep"
    if rec["status"] == "retirement_compared":
        delta = rec["bc"]["delta"]
        if all(delta[k] <= 0 for k in ("fn", "fp", "cost")) and any(
            delta[k] < 0 for k in ("fn", "fp", "cost")
        ):
            rec["recommendation"] = "review_for_retirement"
    if out is not None:
        Path(out).parent.mkdir(parents=True, exist_ok=True)
        Path(out).write_text(json.dumps(rec, indent=2, sort_keys=True))
    return rec
