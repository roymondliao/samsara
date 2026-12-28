import json
import runpy
from pathlib import Path

import pytest


@pytest.fixture
def case():
    root = Path(__file__).resolve().parents[3]
    compare = runpy.run_path(
        str(root / "skills/samsara/tools/compare-observations/scripts/compare.py")
    )["compare"]
    data = json.loads((root / "tests/fixtures/observations.json").read_text())
    return compare, data, data["baseline"], data["candidate"], data["traces"]


def test_directions_and_controls(case):
    compare, data, a, b, traces = case
    expected = data["expected_outputs"]
    before = json.dumps(data)
    assert compare(a, b, traces) == expected["comparable_a_to_b"]
    assert compare(b, a, traces) == expected["comparable_b_to_a"]
    for key, variant in data["variants"].items():
        result = compare(a, variant, traces)
        if key == "candidate_zero_value":
            assert result == expected["comparable_a_to_zero"]
        else:
            assert not result["comparable"] and result["gaps"] and "delta" not in result
    assert json.dumps(data) == before


@pytest.mark.parametrize("trace", [[], None, [True], [96, 102, 99], [float("nan")]])
def test_invalid_or_contradictory_trace(case, trace):
    compare, _, a, b, traces = case
    traces["B"] = trace
    assert "delta" not in compare(a, b, traces)


def test_controlled_change_requires_both_values(case):
    compare, _, a, b, traces = case
    a["conditions"]["build"] = "before"
    assert "delta" not in compare(a, b, traces, ["build"])
    b["conditions"]["build"] = "after"
    assert "delta" not in compare(a, b, traces)
    assert compare(a, b, traces, ["build"])["delta"] == -3


@pytest.mark.parametrize("value", [None, True, "0", float("inf"), float("nan")])
def test_only_real_numbers(case, value):
    compare, _, a, b, traces = case
    assert "delta" not in compare(a, dict(b, value=value), traces)


@pytest.mark.parametrize(
    "key,value",
    [
        ("unit", "MiB"),
        ("metric", "final"),
        ("snapshot", " "),
        ("source", "#/traces/missing"),
    ],
)
def test_missing_or_incompatible_observation(case, key, value):
    compare, _, a, b, traces = case
    result = compare(a, {**b, key: value}, traces)
    assert not result["comparable"] and "delta" not in result


@pytest.mark.parametrize("field, value", [("statistic", "last"), ("method", "single")])
def test_allowed_changes_cannot_override_measurement_contract(case, field, value):
    compare, _, a, b, traces = case
    b["conditions"][field] = value
    result = compare(a, b, traces, allowed_changes=[field])
    assert not result["comparable"] and "delta" not in result
    assert f"conditions.{field} differs" in result["gaps"]
