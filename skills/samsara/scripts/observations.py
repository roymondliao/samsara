"""Check a reported statistic against a numeric series from the same request."""

import math


def finite(value):
    return type(value) is int or (type(value) is float and math.isfinite(value))


def trace_gap(item, traces):
    conditions = item.get("conditions")
    if not isinstance(conditions, dict):
        return "missing conditions"
    method = conditions.get("method")
    if not isinstance(method, str) or not method.strip():
        return "missing measurement method"
    source = item.get("source")
    if not isinstance(source, str) or not source.startswith("#/traces/"):
        return "unresolved source"
    key = source.removeprefix("#/traces/")
    if not key.strip() or not isinstance(traces, dict):
        return "missing trace"
    series = traces.get(key)
    if not isinstance(series, list) or not series or not all(map(finite, series)):
        return "invalid trace"
    match conditions.get("statistic"):
        case "max":
            expected = max(series)
        case "min":
            expected = min(series)
        case "last":
            expected = series[-1]
        case _:
            return "missing or unsupported statistic"
    if not finite(item.get("value")) or item["value"] != expected:
        return "value differs from trace"
    return None
