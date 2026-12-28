"""Pre-dispatch check for delegated work.

preflight() never calls the host. It decides whether the main agent may hand
one request to the host right now. "allow" only means the host may accept it;
what actually ran is recorded separately by record_reply().
"""

from __future__ import annotations

import math
import posixpath
from datetime import datetime, timedelta, timezone

UNKNOWN = "unknown"
REQUIRED = (
    "operation_id",
    "snapshot",
    "action",
    "role",
    "model",
    "effort",
    "tools",
    "writes",
    "budget",
    "evidence",
)
CONFIG = ("model", "effort", "tools")
DISPATCH_TOOLS = {"dispatch", "delegate", "spawn_agent"}
DEFAULT_MAX_AGE = timedelta(minutes=10)


def _norm(path):
    """Return a normalized relative POSIX path, or None if it escapes the root."""
    if (
        not isinstance(path, str)
        or not path
        or path.startswith("/")
        or "\\" in path
        or ":" in path
        or "\x00" in path
    ):
        return None
    p = posixpath.normpath(path)
    if p == ".." or p.startswith("../"):
        return None
    return "" if p == "." else p


def _within(child, parent):
    return parent == "" or child == parent or child.startswith(parent + "/")


def _overlap(a, b):
    return _within(a, b) or _within(b, a)


def _ts(value):
    try:
        t = datetime.fromisoformat(value)
    except TypeError, ValueError:
        return None
    return t if t.tzinfo else None


def _fits(config, candidate):
    return (
        config["model"] == candidate.get("model")
        and config["effort"] == candidate.get("effort")
        and set(config["tools"]) <= set(candidate.get("tools", ()))
    )


def _check_config(config, caps, grants, reasons):
    """Return True if this model/effort/tools combination is offered and permitted."""
    if config["model"] in caps.get("unknown", ()) or config["effort"] in caps.get(
        "unknown", ()
    ):
        reasons.append(f"capability unknown for {config['model']}/{config['effort']}")
        return None
    if not any(_fits(config, c) for c in caps.get("candidates", ())):
        reasons.append(
            f"no current candidate offers {config['model']}/{config['effort']} with tools {sorted(config['tools'])}"
        )
        return False
    extra = set(config["tools"]) - set(grants.get("tools", ()))
    if extra:
        reasons.append(f"tools not granted: {sorted(extra)}")
        return False
    if DISPATCH_TOOLS & set(config["tools"]):
        reasons.append("delegate may not dispatch further agents")
        return False
    return True


def preflight(
    request, capabilities, grants, active, *, now=None, max_age=DEFAULT_MAX_AGE
):
    """Return {"decision": allow|deny|unknown, "reasons": [...], "selected": config|None}.

    Callers must pass capabilities and grants re-fetched right before dispatch.
    """
    reasons = []
    denied = unknown = False
    now = now or datetime.now(timezone.utc)

    missing = [k for k in REQUIRED if request.get(k) in (None, "")]
    if missing:
        return {
            "decision": UNKNOWN,
            "reasons": [f"request missing {missing}"],
            "selected": None,
        }

    # Capability list provenance and freshness.
    for key in ("source", "host_version", "queried_at"):
        if not capabilities.get(key):
            reasons.append(f"capabilities missing {key}")
            unknown = True
    queried = _ts(capabilities.get("queried_at"))
    if queried is None or queried > now or now - queried > max_age:
        reasons.append("capability list is stale; re-query the host")
        unknown = True

    # Grants must come from an authority other than the delegate.
    if not grants.get("source"):
        reasons.append("grants missing source")
        unknown = True
    elif grants["source"] in (request["role"], "delegate", "self"):
        reasons.append("grants may not be self-issued by the delegate")
        denied = True
    if request["role"] == "allocator":
        reasons.append("recursive allocator selection is not allowed")
        denied = True
    if request["action"] not in grants.get("actions", ()):
        reasons.append(f"action {request['action']!r} not granted (absent or revoked)")
        denied = True

    if grants.get("revoked") or capabilities.get("revoked"):
        return {
            "decision": "deny",
            "selected": None,
            "reasons": ["authority or candidate revoked"],
        }
    if "expires_at" in grants:
        expires = _ts(grants["expires_at"])
        if expires is None or expires <= now:
            return {
                "decision": "deny",
                "selected": None,
                "reasons": ["expired or invalid grant"],
            }
    if not isinstance(active, list) or any(
        not isinstance(op, dict)
        or not op.get("operation_id")
        or not isinstance(op.get("writes"), list)
        for op in active
    ):
        return {
            "decision": UNKNOWN,
            "selected": None,
            "reasons": ["active scopes unknown"],
        }
    if not isinstance(request["writes"], list) or not isinstance(
        request["tools"], list
    ):
        return {
            "decision": UNKNOWN,
            "selected": None,
            "reasons": ["invalid tools or targets"],
        }
    remaining = grants.get("budget")
    if any(
        type(v) not in (int, float) or not math.isfinite(v) or v < 0
        for v in (remaining, request["budget"])
    ):
        reasons.append("remaining budget unknown")
        unknown = True
    elif request["budget"] > remaining:
        reasons.append(f"budget {request['budget']} exceeds remaining {remaining}")
        denied = True

    # Write scope: inside grants, no overlap with unfinished operations.
    granted = [_norm(p) for p in grants.get("paths", ())]
    for raw in request["writes"]:
        w = _norm(raw)
        if w is None:
            reasons.append(f"write path invalid or escapes root: {raw!r}")
            denied = True
            continue
        if not any(g is not None and _within(w, g) for g in granted):
            reasons.append(f"write {w!r} outside granted paths")
            denied = True
        for op in active:
            if op.get("operation_id") == request["operation_id"]:
                continue
            for other in op.get("writes", ()):
                o = _norm(other)
                if o is None or _overlap(w, o):
                    reasons.append(
                        f"write {w!r} overlaps active {op.get('operation_id')} at {other!r}"
                    )
                    denied = True
    if any(op.get("operation_id") == request["operation_id"] for op in active):
        reasons.append(
            "operation_id already sent with unknown result; reconcile effects, do not resend"
        )
        denied = True

    # Requested configuration, then pre-declared fallbacks only if each still passes.
    selected = None
    if not denied:
        options = [{k: request[k] for k in CONFIG}] + list(request.get("fallbacks", ()))
        for i, option in enumerate(options):
            if not isinstance(option, dict) or option.keys() - set(CONFIG):
                continue
            config = {k: option.get(k, request[k]) for k in CONFIG}
            if not isinstance(config["tools"], list) or set(config["tools"]) - set(
                request["tools"]
            ):
                continue
            if any(
                config[k] not in grants.get(k + "s", [config[k]])
                for k in ("model", "effort")
            ):
                continue
            ok = _check_config(config, capabilities, grants, reasons)
            if ok:
                selected = config
                if i:
                    reasons.append(
                        f"downgraded to fallback {i}: {config['model']}/{config['effort']}"
                    )
                break
            if ok is None:
                unknown = True
                break
        if selected is None and not unknown:
            denied = True

    if denied:
        return {"decision": "deny", "reasons": reasons, "selected": None}
    if unknown:
        return {"decision": UNKNOWN, "reasons": reasons, "selected": None}
    return {"decision": "allow", "reasons": reasons, "selected": selected}


def record_reply(request, selected, reply):
    """Keep requested vs effective configuration. Never copy requested into effective.

    reply is whatever the host returned, or None if no reply arrived.
    """
    reply = reply or {}
    if reply.get("operation_id", request["operation_id"]) != request["operation_id"]:
        reply = {}
    reported = reply.get("effective") or {}
    effective = {k: reported.get(k) or UNKNOWN for k in ("role", "model", "effort")}
    requested = {
        "role": request["role"],
        **{k: selected[k] for k in ("model", "effort")},
    }
    diff = sorted(
        k for k in requested if effective[k] != UNKNOWN and effective[k] != requested[k]
    )
    receipt = reply.get("receipt")
    return {
        "operation_id": request["operation_id"],
        "requested": requested,
        "effective": effective,
        "differs": diff,
        "effect": {
            "operation_id": request["operation_id"],
            "target": list(request["writes"]),
            "before": request["snapshot"],
            "after": reply.get("after", UNKNOWN),
            "receipt": receipt,
        },
        "status": reply.get("status", UNKNOWN) if receipt else UNKNOWN,
    }
