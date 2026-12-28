"""Deterministic checks for an operational Judge call.

The caller fixes `spec` before asking. The judge sees only state and
questions and must return {"answers": {...}} with exactly the spec keys.

Spec per question key:
  {"type": "choice", "options": [...], "supported": "supported"}
  {"type": "score", "min": 0, "max": 10}        # number in range or null
  {"type": "predicate"}                          # true, false or null

Results:
  valid   -> answers kept verbatim; `insufficient` lists keys that are not
             fully supported (other choice, null score/predicate, false).
  error   -> invocation/format failure; answers are NOT judgments.
  blocked -> isolation not confirmed; the judge was not called and no
             self-judgment substitute is produced.
"""

import copy
import json
import math

CHOICE, SCORE, PREDICATE = "choice", "score", "predicate"


def _is_number(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def check_spec(spec):
    """Return a list of spec problems (empty when usable)."""
    if not isinstance(spec, dict) or not spec:
        return ["spec must be a non-empty object"]
    problems = []
    for key, q in spec.items():
        kind = q.get("type") if isinstance(q, dict) else None
        if kind == CHOICE:
            opts = q.get("options")
            if (
                not isinstance(opts, list)
                or not opts
                or any(not isinstance(v, str) or not v.strip() for v in opts)
                or len(set(opts)) != len(opts)
            ):
                problems.append(f"{key}: choice needs unique options")
            elif q.get("supported", "supported") not in opts:
                problems.append(f"{key}: supported value not in options")
        elif kind == SCORE:
            lo, hi = q.get("min"), q.get("max")
            if not (_is_number(lo) and _is_number(hi) and lo <= hi):
                problems.append(f"{key}: score needs numeric min <= max")
        elif kind != PREDICATE:
            problems.append(f"{key}: unknown type {kind!r}")
    return problems


def _error(reasons, raw):
    return {"status": "error", "errors": reasons, "answers": None, "raw": raw}


def _unique_object(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("duplicate keys")
    return result


def validate_answers(spec, response):
    """Validate a judge reply (dict or raw text) against a fixed spec."""
    problems = check_spec(spec)
    if problems:
        return _error(["spec: " + p for p in problems], response)
    if response is None:
        return _error(["no_reply"], response)
    data = response
    if isinstance(response, str):
        text = response.strip()
        try:
            data = json.loads(text, object_pairs_hook=_unique_object)
        except ValueError:
            kind = (
                "truncated_or_malformed"
                if text.startswith("{")
                else "not_json_or_refusal"
            )
            return _error([kind], response)
    if not isinstance(data, dict):
        return _error(["reply must be an object"], response)
    extra_top = sorted(set(data) - {"answers"})
    if extra_top:
        return _error([f"extra_top_level_keys: {extra_top}"], response)
    answers = data.get("answers")
    if not isinstance(answers, dict):
        return _error(["answers must be an object"], response)

    errors = []
    missing = sorted(set(spec) - set(answers))
    extra = sorted(set(answers) - set(spec))
    if missing:
        errors.append(f"missing_keys: {missing}")
    if extra:
        errors.append(f"extra_keys: {extra}")

    insufficient = []
    for key, q in spec.items():
        if key not in answers:
            continue
        v = answers[key]
        kind = q["type"]
        if v is None and q.get("allow_null", kind != CHOICE) is True:
            insufficient.append(key)
            continue
        if v is None:
            errors.append(f"{key}: null not allowed")
            continue
        if kind == CHOICE:
            if isinstance(v, bool) or v not in q["options"]:
                errors.append(f"{key}: {v!r} not in options")
            elif v != q.get("supported", "supported"):
                insufficient.append(key)
        elif kind == SCORE:
            if not _is_number(v):
                errors.append(
                    f"{key}: score must be a number or null, got {type(v).__name__}"
                )
            elif not q["min"] <= v <= q["max"]:
                errors.append(f"{key}: score {v} outside [{q['min']}, {q['max']}]")
        else:  # predicate
            if v is False:
                insufficient.append(key)
            elif v is not True:
                errors.append(f"{key}: predicate must be true, false or null")
    if errors:
        return _error(errors, response)
    return {
        "status": "valid",
        "answers": copy.deepcopy(answers),
        "insufficient": insufficient,
        "all_supported": not insufficient,
    }


def isolation_confirmed(proof):
    """Host must positively attest a separate context; anything else is unconfirmed."""
    return (
        isinstance(proof, dict)
        and proof.get("independent") is True
        and proof.get("fresh_context") is True
        and proof.get("executor") == "subagent"
        and isinstance(proof.get("evidence"), str)
        and bool(proof["evidence"].strip())
    )


def run_judge(spec, state, questions, isolation, ask):
    """Call an isolated judge through `ask(payload) -> reply`.

    Never falls back to the caller judging itself. `ask` receives only
    {"state", "questions"}; spec, criteria versions and model info stay
    with the caller.
    """
    frozen = copy.deepcopy(spec)
    if not isolation_confirmed(isolation):
        return {
            "status": "blocked",
            "errors": ["isolation_unconfirmed"],
            "answers": None,
        }
    problems = check_spec(frozen)
    if not problems and (
        not isinstance(questions, dict) or set(questions) != set(frozen)
    ):
        problems = ["questions keys differ from spec"]
    if problems:
        return _error(["spec: " + p for p in problems], None)
    payload = {"state": copy.deepcopy(state), "questions": copy.deepcopy(questions)}
    try:
        reply = ask(payload)
    except Exception as exc:  # invocation failure, not a judgment
        return _error([f"invocation: {type(exc).__name__}: {exc}"], None)
    return validate_answers(frozen, reply)


def summarize(runs, truth):
    """Separate consistency, correctness and unknown rate over repeated runs.

    runs: [{"conditions": {...}, "variant": str, "result": validate output}]
    truth: {key: expected answer} from an independent reference.
    Conditions (model, effort, prompt, criteria, input, cache) must be equal
    and cache must be off; `variant` (option order, paraphrase) is the only
    controlled difference. No thresholds are applied here.
    """
    if not runs or not truth:
        return {"comparable": False, "reason": "no runs"}
    base = runs[0].get("conditions")
    if (
        not isinstance(base, dict)
        or base.get("cache") is not False
        or not base.get("model")
        or not base.get("effort")
    ):
        return {"comparable": False, "reason": "cache must be explicitly off"}
    if any(r.get("conditions") != base for r in runs):
        return {"comparable": False, "reason": "conditions differ beyond variant"}
    valid = [r["result"] for r in runs if r["result"].get("status") == "valid"]
    n, keys = len(runs), sorted(truth)
    out = {"comparable": True, "runs": n, "error_rate": (n - len(valid)) / n}
    if not valid:
        out.update(consistency=None, accuracy=None, unknown_rate=None)
        return out
    cells = [(a["answers"], k) for a in valid for k in keys]
    # Unknown = "insufficient" or null; "contradicted"/false are definite answers.
    unknown = sum(1 for ans, k in cells if ans[k] is None or ans[k] == "insufficient")
    correct = sum(1 for ans, k in cells if ans[k] == truth[k])
    agree = sum(
        1 for k in keys if len({json.dumps(a["answers"][k]) for a in valid}) == 1
    )
    out.update(
        consistency=agree / len(keys) if len(valid) > 1 else None,
        accuracy=correct / len(cells),
        unknown_rate=unknown / len(cells),
    )
    return out
