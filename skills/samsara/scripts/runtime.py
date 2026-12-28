"""One bounded JSON request to a bundled, data-only operation."""

import json
import math
import runpy
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MAX_BYTES = 1 << 20
OPERATIONS = {
    "compare-observations": (
        "tools/compare-observations/scripts/compare.py",
        "compare",
    ),
    "check-evidence": ("tools/check-evidence/scripts/check.py", "check"),
    "dispatch-preflight": ("scripts/dispatch/preflight.py", "preflight"),
    "dispatch-record-reply": ("scripts/dispatch/preflight.py", "record_reply"),
    "judge-validate": ("scripts/judge/validate.py", "validate_answers"),
    "evaluation-prepare": ("scripts/evaluation/exchange.py", "prepare"),
    "evaluation-match": ("scripts/evaluation/exchange.py", "match"),
}


def unique(pairs):
    obj = dict(pairs)
    if len(pairs) != len(obj):
        raise ValueError("duplicate field")
    return obj


def finite(text):
    number = float(text)
    if not math.isfinite(number):
        raise ValueError("non-finite")
    return number


def fields(obj, required, optional=""):
    if not isinstance(obj, dict):
        raise ValueError("object required")
    keys = set(required.split())
    if not keys <= obj.keys() <= keys.union(optional.split()):
        raise ValueError("fields")


def strings(values):
    if not isinstance(values, list) or not all(isinstance(v, str) for v in values):
        raise ValueError("expected string array")


def records(values, allowed):
    if not isinstance(values, list):
        raise ValueError("array required")
    for record in values:
        fields(record, "", allowed)


def typed(obj, names, types):
    for key in names.split():
        if key in obj and type(obj[key]) not in types:
            raise ValueError("unexpected type")


def validate_conditions(record):
    typed(record, "conditions", (dict,))
    typed(record.get("conditions", {}), "method statistic", (str,))


def validate_evidence(op, data):
    observation = "source snapshot metric unit conditions value"
    if op == "compare-observations":
        fields(data, "baseline candidate traces", "allowed_changes")
        strings(data.get("allowed_changes", []))
        for key in ("baseline", "candidate"):
            fields(data[key], "", observation)
            typed(data[key], "source snapshot metric unit", (str,))
            validate_conditions(data[key])
            typed(data[key], "value", (int, float))
    else:
        fields(data, "requirements criteria evidence snapshot", "traces")
        fields(data["criteria"], "", "source source_kind author_modified")
        typed(data["criteria"], "author_modified", (bool,))
        typed(data["criteria"], "source source_kind", (str,))
        records(data["requirements"], "claim metric unit op limit expected conditions")
        records(
            data["evidence"],
            observation
            + " id claim kind status worktree_changed command_exit_only author_only",
        )
        for rule in data["requirements"]:
            typed(rule, "claim metric unit op", (str,))
            validate_conditions(rule)
            typed(rule, "limit", (int, float))
        for item in data["evidence"]:
            typed(item, "id source metric unit kind claim status", (str,))
            typed(item, "worktree_changed command_exit_only author_only", (bool,))
            validate_conditions(item)
        typed(data, "snapshot", (str, dict))
    typed(data, "traces", (dict,))


def validate_dispatch(op, data):
    config = "model effort tools"
    if op == "dispatch-record-reply":
        fields(data, "request selected reply")
        fields(data["selected"], "model effort", "tools")
        typed(data["selected"], "model effort", (str,))
        strings(data["selected"].get("tools", []))
        if data["reply"] is not None:
            fields(data["reply"], "", "operation_id effective receipt after status")
            typed(data["reply"], "operation_id receipt status", (str,))
            if "effective" in data["reply"]:
                fields(data["reply"]["effective"], "", "role model effort tools")
                typed(data["reply"]["effective"], "role model effort", (str,))
                strings(data["reply"]["effective"].get("tools", []))
    else:
        fields(data, "request capabilities grants active")
        caps, grants = data["capabilities"], data["grants"]
        fields(caps, "", "source host_version queried_at candidates revoked unknown")
        fields(
            grants,
            "",
            "source actions tools budget paths models efforts expires_at revoked",
        )
        for obj in (caps, grants):
            typed(obj, "revoked", (bool,))
            typed(obj, "budget", (int, float))
            typed(obj, "source host_version queried_at expires_at", (str,))
            for key in ("actions", "tools", "paths", "models", "efforts", "unknown"):
                if key in obj:
                    strings(obj[key])
        records(caps.get("candidates", []), config)
        records(data["active"], "operation_id writes")
        for entry in [*caps.get("candidates", []), *data["active"]]:
            typed(entry, "operation_id model effort", (str,))
            strings(entry.get("tools", []))
            strings(entry.get("writes", []))
    request = data["request"]
    fields(
        request,
        "",
        "operation_id snapshot action role model effort tools writes budget evidence fallbacks deliver forbid",
    )
    typed(request, "operation_id action role model effort", (str,))
    typed(request, "budget", (int, float))
    for key in ("tools", "writes", "deliver", "forbid"):
        strings(request.get(key, []))
    records(request.get("fallbacks", []), config)
    for fallback in request.get("fallbacks", []):
        typed(fallback, "model effort", (str,))
        strings(fallback.get("tools", []))


def request_for(op):
    raw = sys.stdin.buffer.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError("too large")
    packet = json.loads(
        raw.decode("utf-8"),
        object_pairs_hook=unique,
        parse_constant=finite,
        parse_float=finite,
    )
    fields(packet, "v input")
    if type(packet["v"]) is not int or packet["v"] != 1:
        raise ValueError("version")
    data = packet["input"]
    if op in ("compare-observations", "check-evidence"):
        validate_evidence(op, data)
    elif op.startswith("dispatch-"):
        validate_dispatch(op, data)
    elif op == "judge-validate":
        fields(data, "spec response")
        typed(data, "spec", (dict,))
        typed(data, "response", (dict, str, type(None)))
        for question in data["spec"].values():
            fields(question, "", "type options supported min max allow_null")
            typed(question, "allow_null", (bool,))
    elif op == "evaluation-prepare":
        fields(data, "snapshot allowed artifacts")
        strings(data["allowed"])
        fields(data["artifacts"], "", "purpose candidate artifacts logs cost")
        fields(data["snapshot"], "", "head diff")
        if "artifacts" in data["artifacts"]:
            records(data["artifacts"]["artifacts"], "ref")
        if "cost" in data["artifacts"]:
            fields(data["artifacts"]["cost"], "", "tokens")
    elif op == "evaluation-match":
        fields(data, "snapshot response", "local")
        fields(data["snapshot"], "", "head diff")
        if data["response"] is not None:
            fields(data["response"], "", "snapshot result limitations")
            if "snapshot" in data["response"]:
                fields(data["response"]["snapshot"], "", "head diff")
    return data


def run(mode, op):
    relative, function = OPERATIONS[op]
    path = ROOT / relative
    if not path.is_file() or path.resolve() != path:
        return 3, {"status": "blocked", "reason": "resource_missing"}
    handler = runpy.run_path(str(path))[function]
    if mode == "probe":
        return 0, {"status": "ok", "runtime": sys.version.split()[0], "probe": True}
    try:
        inputs = request_for(op)
        result = handler(**inputs)
    except (
        ValueError,
        TypeError,
        KeyError,
        AttributeError,
        OverflowError,
        RecursionError,
    ):
        return 2, {"status": "invalid", "reason": "invalid_request"}
    if op == "judge-validate":
        result.pop("raw", None)
    return 0, {"status": "ok", "result": result}


def formal(op, args):
    path = ROOT / "tools/formal-verification/scripts/verify.py"
    if path.resolve() != path or not path.is_file():
        return 3, {"status": "blocked", "reason": "resource_missing"}
    return runpy.run_path(str(path))["verify"](op, args)


def main(mode="", op="", *args):
    formal_request = mode == "formal" and op in ("tla-check", "lean-check")
    data_request = mode in ("probe", "execute") and op in OPERATIONS and not args
    if not (formal_request or data_request):
        print('{"v":1,"op":"","status":"invalid","reason":"operation"}')
        return 2
    try:
        code, payload = formal(op, args) if formal_request else run(mode, op)
        response = json.dumps(
            {"v": 1, "op": op, **payload}, allow_nan=False, separators=(",", ":")
        )
    except (OSError, ImportError, SyntaxError, KeyError):
        code = 3
        response = json.dumps(
            dict(v=1, op=op, status="blocked", reason="resource_unavailable")
        )
    except Exception:
        code = 1
        response = json.dumps(
            dict(v=1, op=op, status="error", reason="execution_failed")
        )
    print(response)
    return code


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:]))
