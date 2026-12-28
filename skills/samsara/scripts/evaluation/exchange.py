"""Offline handoff to an external evaluator and snapshot matching (T16).

Stdlib only. No network: ``prepare`` builds a payload dict for the caller to
send; ``match`` checks a reply against the exact tested snapshot.
"""

from copy import deepcopy

SNAPSHOT_KEYS = ("head", "diff")
REPLY_KEYS = ("snapshot", "result", "limitations")


def _text(value):
    return isinstance(value, str) and bool(value.strip())


def _snapshot_gaps(snapshot):
    if not isinstance(snapshot, dict) or snapshot.keys() - set(SNAPSHOT_KEYS):
        return ["snapshot"]
    return [f"snapshot.{k}" for k in SNAPSHOT_KEYS if not _text(snapshot.get(k))]


def _valid_refs(items):
    return isinstance(items, list) and all(
        isinstance(item, dict) and item.keys() == {"ref"} and _text(item["ref"])
        for item in items
    )


def _cost(value):
    return (
        isinstance(value, dict)
        and value.keys() == {"tokens"}
        and type(value["tokens"]) is int
        and value["tokens"] >= 0
    )


def prepare(snapshot, allowed, artifacts):
    """Only pre-approved references, never raw attachments or entire log trees."""
    gaps = _snapshot_gaps(snapshot)
    checks = {
        "purpose": ("purpose", _text),
        "candidate": ("candidate", _text),
        "artifacts": ("artifacts.*.ref", _valid_refs),
        "logs": ("logs.*", lambda ids: isinstance(ids, list) and all(map(_text, ids))),
        "cost": ("cost", _cost),
    }
    if not isinstance(artifacts, dict) or not isinstance(
        allowed, (list, tuple, set, frozenset)
    ):
        return {
            "status": "blocked",
            "request": None,
            "gaps": ["invalid input"],
            "rejected": [],
        }
    rejected = []
    for key, value in artifacts.items():
        if key not in checks:
            rejected.append("unrecognized field")
            continue
        permission, validate = checks[key]
        if permission not in allowed or not validate(value):
            rejected.append(key)
    gaps.extend(k for k in ("candidate", "purpose") if k not in artifacts)
    if gaps or rejected:
        return {
            "status": "blocked",
            "request": None,
            "gaps": gaps,
            "rejected": rejected,
        }
    return {
        "status": "ready",
        "request": deepcopy({"snapshot": snapshot, **artifacts}),
        "gaps": [],
        "rejected": [],
    }


def _valid_result(result):
    if isinstance(result, dict):
        if result.keys() != {"scope", "status"} or not _text(result["scope"]):
            return False
        result = result["status"]
    return result in ("pass", "fail", "unknown")


def match(snapshot, response, local=None):
    """Classify a reply as matched, missing, mismatch or invalid.

    ``local`` (this run's own Verdict) is passed through unchanged so it can be
    shown even without a reply. ``formal`` is the external result only when
    matched; otherwise ``"unknown"`` and no formal improvement may be claimed.
    """
    out = {
        "local": local,
        "result": None,
        "limitations": None,
        "gaps": [],
        "formal": "unknown",
    }
    own = _snapshot_gaps(snapshot)
    if response is None:
        return {**out, "status": "missing", "gaps": own + ["external result"]}
    if not isinstance(response, dict):
        return {**out, "status": "invalid", "gaps": own + ["response"]}
    gaps = own + [k for k in REPLY_KEYS if k not in response]
    if "snapshot" in response:
        gaps += [f"response.{g}" for g in _snapshot_gaps(response["snapshot"])]
    if "limitations" in response and (
        not isinstance(response["limitations"], list)
        or not all(map(_text, response["limitations"]))
    ):
        gaps.append("limitations")
    if "result" in response and not _valid_result(response["result"]):
        gaps.append("result")
    if gaps:
        return {**out, "status": "invalid", "gaps": gaps}
    if response["snapshot"] != snapshot:
        return {**out, "status": "mismatch", "gaps": ["snapshot differs"]}
    return {
        **out,
        "status": "matched",
        "snapshot": deepcopy(snapshot),
        "result": deepcopy(response["result"]),
        "limitations": deepcopy(response["limitations"]),
        "formal": deepcopy(response["result"]),
    }
