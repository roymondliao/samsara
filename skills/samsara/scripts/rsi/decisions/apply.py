"""Decide, trial-apply and recover one RSI candidate in an isolated copy (T20).

decide(candidate, *, verdicts, external, authorization, criteria, current, cost=None)
    -> {"decision": "reject"|"pending"|"trial", "reasons", "gaps", "candidate"}
apply_candidate(candidate, decision, *, root, edits, host, journal, refresh, ...)
    -> {"status": "adopted"|"stopped"|"reverted"|"unconfirmed"|"recovery_failed", ...}
recover(candidate_id, *, root, journal, host=None, ...)
    -> {"status": "recovered"|"partial"|"nothing_to_recover", "restored", "conflicts", ...}

candidate      T19 record["change"] (id, baseline, snapshot, diff, recovery_point, ...).
verdicts       T02 Verdicts [{claim, status, evidence, gaps}] or check() output.
external       T16 match() result.
authorization  caller grant {"action": "apply", "candidate": id, "scope": "trial"}.
criteria       caller-selected before the trial: {"claims": [...], "max_cost": int?}.
current        effective version {"head", "diff"} reported now.
edits          {relpath: {"before": str, "after": str}} inside root; every path
               must appear in the candidate diff header.
host           stand-in host(root) -> {"version": {"head","diff"}, "behavior": {claim: status}}.
refresh        caller-provided function returning current inputs to decide.
journal        logs root; records go through T17 commit_write + T18 policy.
checkpoint     checkpoint(stage) test hook for interruption: "source", "reload",
               "conclusion".

Evaluation passing never grants authority. Sources, host and journal share no
transaction, so every stage is re-derived from file content on resume. Formal
sources (the installed package and its repo) are refused. Stdlib only.
"""

from __future__ import annotations

import difflib
import fcntl
from functools import wraps
import importlib.util
import json
import os
import re
import tempfile
from pathlib import Path

S = Path(__file__).resolve().parents[2]
FORMAL = (S.parents[2],)
PROTECTED = ("tests/", "tools/verification/", "rsi/decisions/", "criteria/")
CID = re.compile(r"cand-[0-9a-f]{12}")


def _load(rel, name):
    spec = importlib.util.spec_from_file_location(name, S / rel)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _targets(diff):
    return {
        ln[6:].strip() for ln in (diff or "").splitlines() if ln.startswith("+++ b/")
    }


# ---------------------------------------------------------------- decide


def decide(
    candidate, *, verdicts, external, authorization, criteria, current, cost=None
):
    c = candidate if isinstance(candidate, dict) else {}
    cid = c.get("id")
    reject, gaps = [], []
    if not (isinstance(cid, str) and CID.fullmatch(cid)):
        return {
            "decision": "pending",
            "reasons": ["candidate unreadable"],
            "gaps": ["candidate"],
            "candidate": None,
        }
    if any(any(p in t for p in PROTECTED) for t in _targets(c.get("diff"))):
        reject.append("criteria_changed: candidate edits evaluation or adoption paths")

    claims = criteria.get("claims") if isinstance(criteria, dict) else None
    if not (isinstance(claims, list) and claims):
        gaps.append("adoption criteria")
        claims = []
    if not isinstance(criteria, dict) or criteria.get("controls_verified") is not True:
        gaps.append("checker controls")
    if isinstance(verdicts, dict):
        verdicts = verdicts.get("verdicts")
    by_claim = {v.get("claim"): v for v in verdicts or () if isinstance(v, dict)}
    for v in verdicts or []:
        if v.get("status") == "fail":
            reject.append(f"counterexample: {v.get('claim')}")
    for claim in claims:
        item = by_claim.get(claim, {})
        status = item.get("status")
        if status == "pass" and (not item.get("evidence") or item.get("gaps")):
            gaps.append(f"unverified evidence: {claim}")
        if status != "pass" and status != "fail":
            gaps.append(f"evidence: {claim}")

    if not c.get("checks") or not set(c["checks"]) <= set(claims):
        gaps.append("required checks")
    if (
        not c.get("baseline")
        or not c.get("snapshot")
        or c.get("recovery_point") != c.get("baseline")
    ):
        gaps.append("recovery point")
    ext = external if isinstance(external, dict) else {}
    st = ext.get("status")
    if st == "mismatch":
        reject.append("external result belongs to another snapshot")
    elif st == "matched":
        if ext.get("snapshot") != c.get("snapshot") or not isinstance(
            ext.get("limitations"), list
        ):
            gaps.append("unbound external result")
        res = ext.get("result")
        res = res.get("status") if isinstance(res, dict) else res
        if res == "fail":
            reject.append("external result fail")
        elif res != "pass":
            gaps.append("external result unknown")
    else:
        gaps.append(f"external result {st or 'missing'}")

    limit = criteria.get("max_cost") if isinstance(criteria, dict) else None
    if limit is not None:
        if type(cost) is not int or type(limit) is not int or min(cost, limit) < 0:
            gaps.append("cost")
        elif cost > limit:
            reject.append(f"cost {cost} > {limit}")

    a = authorization if isinstance(authorization, dict) else {}
    if not (
        a.get("action") == "apply"
        and a.get("candidate") == cid
        and a.get("scope") == "trial"
    ):
        gaps.append("authorization")
    if (
        not a.get("source")
        or a.get("source") in ("candidate", "self")
        or a.get("revoked")
    ):
        gaps.append("authorization source")
    if current != c.get("baseline"):
        gaps.append("version drift: current differs from candidate baseline")

    decision = "reject" if reject else "pending" if gaps else "trial"
    return {"decision": decision, "reasons": reject, "gaps": gaps, "candidate": cid}


# ---------------------------------------------------------------- journal


def save(journal, cid, stage, body):
    """Create decisions/<cid>/<stage>.json once via T17 commit_write."""
    quota = _load("rsi/storage/quota.py", "t20_quota")
    policy = _load("rsi/retention/policy.py", "t20_policy")
    content = json.dumps(body, ensure_ascii=False, sort_keys=True).encode()
    return quota.commit_write(
        journal,
        {
            "operation_id": f"apply:{cid}:{stage}",
            "target": f"decisions/{cid}/{stage}.json",
            "expected_version": None,
            "content": content,
            "additional_peak": len(content),
        },
        cleanup=policy.select_removals,
    )


def _read(journal, cid, stage):
    p = Path(journal) / "decisions" / cid / f"{stage}.json"
    if p.resolve() != p:
        raise ValueError("linked journal")
    try:
        return json.loads(p.read_text())
    except OSError, ValueError:
        return None


def _ok(r):
    return isinstance(r, dict) and r.get("status") == "written"


# ---------------------------------------------------------------- files


def _inside_formal(root, formal):
    r = Path(root).resolve()
    return any(
        r == f.resolve() or f.resolve() in r.parents or r in f.resolve().parents
        for f in formal
    )


def _path(root, rel):
    p = (Path(root) / rel).resolve()
    if Path(root).resolve() not in p.parents or p != Path(root) / rel:
        raise ValueError(f"target escapes root: {rel}")
    return p


def _get(root, rel):
    try:
        return _path(root, rel).read_text()
    except FileNotFoundError:
        return None


def _put(root, rel, text):
    p = _path(root, rel)
    fd, tmp = tempfile.mkstemp(dir=p.parent, prefix=".t20-")
    try:
        with os.fdopen(fd, "w") as f:
            f.write(text)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, p)
    finally:
        Path(tmp).unlink(missing_ok=True)


def _merge_revert(after, before, current):
    """Undo after->before on current when user edits touch other lines only."""
    a, b, c = (x.splitlines(keepends=True) for x in (after, before, current))
    mine = [
        o
        for o in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes()
        if o[0] != "equal"
    ]
    theirs = [
        o
        for o in difflib.SequenceMatcher(None, a, c, autojunk=False).get_opcodes()
        if o[0] != "equal"
    ]
    for _, i1, i2, _, _ in mine:
        for _, k1, k2, _, _ in theirs:
            if i1 <= k2 and k1 <= i2:  # overlapping or touching
                return None
    hunks = sorted(
        [(i1, i2, b[j1:j2]) for _, i1, i2, j1, j2 in mine]
        + [(k1, k2, c[j1:j2]) for _, k1, k2, j1, j2 in theirs]
    )
    out, pos = [], 0
    for i1, i2, repl in hunks:
        out += a[pos:i1] + repl
        pos = i2
    return "".join(out + a[pos:])


# ---------------------------------------------------------------- apply


def _probe(host, root):
    try:
        r = host(root)
    except Exception as e:  # host stand-in failure = state unknown
        return None, f"reload failed: {e}"
    return (r, None) if isinstance(r, dict) else (None, "reload reply unreadable")


def _isolated(fn):
    @wraps(fn)
    def locked(first, *args, root, journal, **kwargs):
        cid = first.get("id") if isinstance(first, dict) else first
        if not isinstance(cid, str) or not CID.fullmatch(cid):
            return {"status": "stopped", "reason": "invalid_id"}
        root, journal = Path(root), Path(journal)
        for path in (root, journal):
            if (
                not path.is_dir()
                or path != path.resolve()
                or _inside_formal(path, FORMAL)
                or not path.is_relative_to(Path(tempfile.gettempdir()).resolve())
            ):
                return {"status": "stopped", "reason": "formal_source_refused"}
        if root.is_relative_to(journal) or journal.is_relative_to(root):
            return {"status": "stopped", "reason": "shared_journal"}
        fd = os.open(root, os.O_RDONLY | os.O_DIRECTORY)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            return fn(first, *args, root=root, journal=journal, **kwargs)
        except OSError as exc:
            return {"status": "stopped", "reason": "trial_io_error", "detail": str(exc)}
        finally:
            os.close(fd)

    return locked


@_isolated
def apply_candidate(
    candidate,
    decision,
    *,
    root,
    edits,
    host,
    journal,
    refresh=None,
    checkpoint=lambda stage: None,
    save=save,
    formal=FORMAL,
):
    cid = candidate.get("id")

    def stop(reason, **kw):
        return {"status": "stopped", "reason": reason, "candidate": cid, **kw}

    if (
        not isinstance(decision, dict)
        or decision.get("decision") != "trial"
        or decision.get("candidate") != cid
    ):
        return stop("not_authorized_for_trial")
    if _inside_formal(root, formal) or _inside_formal(journal, formal):
        return stop("formal_source_refused")
    if not edits or set(edits) != _targets(candidate.get("diff")):
        return stop("edits_outside_candidate_diff")
    if not refresh or decide(candidate, **refresh())["decision"] != "trial":
        return stop("fresh_evidence_required")
    proposed = "".join(
        line
        for rel, e in edits.items()
        for line in difflib.unified_diff(
            e["before"].splitlines(True),
            e["after"].splitlines(True),
            fromfile="a/" + rel,
            tofile="b/" + rel,
            n=0,
        )
    )
    if proposed != candidate["diff"]:
        return stop("diff_mismatch")
    if _read(journal, cid, "recovered") or _read(journal, cid, "recover-attempt"):
        return stop("recovery_recorded")
    adopted = _read(journal, cid, "adopted")
    state = {rel: _get(root, rel) for rel in edits}
    at_before = all(state[r] == e["before"] for r, e in edits.items())
    at_after = all(state[r] == e["after"] for r, e in edits.items())
    intent = _read(journal, cid, "intent")
    if adopted and not at_after:
        return stop("version_drift")
    if not intent and (Path(journal) / "decisions" / cid / "intent.json").exists():
        return stop("invalid_intent")
    if not intent:
        if not at_before:
            return stop("version_drift", detail="source differs from expected before")
        intent = {
            "candidate": cid,
            "operation_id": f"apply:{cid}",
            "recovery_point": candidate.get("recovery_point"),
            "expected": candidate.get("snapshot"),
            "edits": {r: dict(e) for r, e in edits.items()},
        }
        if not _ok(save(journal, cid, "intent", intent)):
            return stop("log_not_saved", detail="intent not recorded; source untouched")
    elif intent["edits"] != edits or intent.get("expected") != candidate.get(
        "snapshot"
    ):
        return stop("conflict", detail="different edits recorded for this operation")
    elif at_before:
        return stop("verify_delivery", detail="intent exists but effect is unconfirmed")
    if not at_after:
        if not at_before:  # partially written or user-edited: never redo blindly
            return stop(
                "unknown_state", detail="source neither before nor after; run recover"
            )
        for rel, e in edits.items():
            _put(root, rel, e["after"])
    checkpoint("source")

    reply, err = _probe(host, root)
    checkpoint("reload")
    expected = candidate.get("snapshot")
    if err or reply.get("version") != expected:
        rec = _recover(cid, root=root, journal=journal, host=host, save=save)
        return {
            "status": "unconfirmed",
            "reason": err or "host version differs from source",
            "candidate": cid,
            "recovery": rec,
        }
    behavior = reply.get("behavior") or {}
    failed = [c for c in candidate.get("checks", ()) if behavior.get(c) != "pass"]
    if failed:
        rec = _recover(cid, root=root, journal=journal, host=host, save=save)
        return {
            "status": "reverted" if rec["status"] == "recovered" else "recovery_failed",
            "reason": "behavior checks not passing",
            "failed": failed,
            "candidate": cid,
            "recovery": rec,
        }

    checkpoint("conclusion")
    if any(_get(root, p) != e["after"] for p, e in edits.items()):
        return stop("version_drift")
    if not refresh or decide(candidate, **refresh())["decision"] != "trial":
        rec = _recover(cid, root=root, journal=journal, host=host, save=save)
        return {
            "status": "unconfirmed",
            "reason": "authorization_or_evidence_changed",
            "recovery": rec,
        }
    if adopted:
        return {"status": "adopted", "reason": "already applied", **adopted}
    done = {
        "candidate": cid,
        "effective": reply["version"],
        "behavior": behavior,
        "recovery_point": candidate.get("recovery_point"),
        "scope": "isolated trial only; not a formal improvement",
    }
    if not _ok(save(journal, cid, "adopted", done)):
        rec = _recover(cid, root=root, journal=journal, host=host, save=save)
        return {
            "status": "recovery_failed" if rec["status"] != "recovered" else "reverted",
            "reason": "conclusion not recorded; adoption stopped",
            "candidate": cid,
            "recovery": rec,
        }
    return {"status": "adopted", **done}


# ---------------------------------------------------------------- recover


def _recover(candidate_id, *, root, journal, host=None, save=save, formal=FORMAL):
    if _inside_formal(root, formal):
        return {"status": "stopped", "reason": "formal_source_refused"}
    intent = _read(journal, candidate_id, "intent")
    if not intent:
        return {"status": "nothing_to_recover", "restored": [], "conflicts": []}
    restored, conflicts, untouched = [], [], []
    for rel, e in intent["edits"].items():
        cur = _get(root, rel)
        if cur == e["before"]:
            untouched.append(rel)
        elif cur == e["after"]:
            _put(root, rel, e["before"])
            restored.append(rel)
        else:
            merged = (
                None if cur is None else _merge_revert(e["after"], e["before"], cur)
            )
            if merged is None:
                conflicts.append(rel)  # keep user content; a human decides
            else:
                _put(root, rel, merged)
                restored.append(rel)
    out = {
        "status": "partial" if conflicts else "recovered",
        "candidate": candidate_id,
        "restored": restored,
        "untouched": untouched,
        "conflicts": conflicts,
        "recovery_point": intent.get("recovery_point"),
    }
    if host is not None and not conflicts:
        reply, err = _probe(host, root)
        out["host_version"] = None if err else reply.get("version")
        if err or out["host_version"] != intent.get("recovery_point"):
            out["status"] = "partial"
            out["host_gap"] = err or "host still reports another version"
    stage = "recovered" if out["status"] == "recovered" else "recover-attempt"
    prior = _read(journal, candidate_id, stage)
    if prior and stage == "recovered" and not restored and not conflicts:
        return {**out, "log": "unchanged"}
    saved = save(journal, candidate_id, stage, out)
    out["log"] = saved.get("status") if isinstance(saved, dict) else None
    if not _ok(saved):
        out["status"] = "partial"
    return out


recover = _isolated(_recover)
