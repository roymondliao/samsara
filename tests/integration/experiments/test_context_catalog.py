"""variant construction, counting and gap rules on synthetic trials.

No host, model or network is used. Host-dependent claims stay unverified.
"""

import json
import runpy
from pathlib import Path

import pytest

from tools.experiments.context import catalog

ROOT = Path(__file__).resolve().parents[3]
TRIALS = json.loads((ROOT / "tests/fixtures/context_trials.json").read_text())["trials"]
BY_ID = {t["request_id"]: t for t in TRIALS}
COMPARE = runpy.run_path(
    str(ROOT / "skills/samsara/tools/compare-observations/scripts/compare.py")
)["compare"]


@pytest.fixture
def variants(tmp_path):
    targets = ["samsara"]
    small = catalog.build_variant(ROOT / "skills", targets, tmp_path / "small", 0)
    large = catalog.build_variant(ROOT / "skills", targets, tmp_path / "large", 40)
    return tmp_path, small, large


def test_only_unrelated_count_changes(variants):
    tmp, small, large = variants
    shared = {k: v for k, v in large["files"].items() if not k.startswith("filler-")}
    assert shared == small["files"] and small["files"]
    assert (
        sum(k.endswith("SKILL.md") and k.startswith("filler-") for k in large["files"])
        == 40
    )
    lean_cost, large_cost = (
        catalog.file_cost(tmp / "small"),
        catalog.file_cost(tmp / "large"),
    )
    target = "samsara"
    assert lean_cost["skills"][target] == large_cost["skills"][target]
    assert large_cost["index_total"] > lean_cost["index_total"]
    assert large_cost["index_total"] - lean_cost["index_total"] == sum(
        c["index_bytes"] for n, c in large_cost["skills"].items() if n != target
    )
    assert lean_cost["count_source"] == "file-bytes"


def test_refuses_non_empty_root(variants):
    tmp, _, _ = variants
    with pytest.raises(FileExistsError):
        catalog.build_variant(ROOT / "skills", [], tmp / "large", 1)


def test_summary_separates_hosts_and_invalid():
    s = catalog.summarize(TRIALS)
    assert s["claude"]["small"] == {
        "total": 1,
        "valid": 1,
        "correct": 1,
        "tool_correct": 1,
        "invalid": 0,
        "unverified": 0,
    }
    assert s["claude"]["large"]["valid"] == 2
    assert s["claude"]["large"]["correct"] == 1
    assert s["claude"]["large"]["tool_correct"] == 1
    assert s["codex"]["small"] == {
        "total": 2,
        "valid": 0,
        "correct": 0,
        "tool_correct": 0,
        "invalid": 1,
        "unverified": 1,
    }


def test_unselected_body_reads():
    names = ["samsara"] + [f"filler-{i:03d}" for i in range(40)]
    v = {
        i: catalog.unselected_body_verdict(BY_ID[i], names)
        for i in ("syn-1", "syn-2", "syn-3", "syn-5")
    }
    assert v["syn-1"]["status"] == "pass"
    assert v["syn-2"]["status"] == "fail"
    assert "read unselected body: filler-007" in v["syn-2"]["gaps"]
    # no read evidence: never "not loaded"
    assert v["syn-3"]["status"] == "unknown"
    assert "no body-read evidence" in v["syn-3"]["gaps"]
    assert "host injection source unknown" in v["syn-3"]["gaps"]
    no_source = dict(BY_ID["syn-1"], source=None)
    assert catalog.unselected_body_verdict(no_source, names)["status"] == "unknown"


def test_unknown_count_is_not_zero():
    obs, gap = catalog.index_observation(BY_ID["syn-4"], "x")
    assert obs is None and "unknown" in gap


def test_comparison_rules():
    a, ta = catalog.index_observation(BY_ID["syn-1"], "small")
    b, tb = catalog.index_observation(BY_ID["syn-2"], "large")
    traces = ta | tb
    ok = COMPARE(a, b, traces, allowed_changes=("variant",))
    assert ok["comparable"] and ok["delta"] == 1800 and ok["unit"] == "tokens"
    # uncontrolled variant change is refused
    assert not COMPARE(a, b, traces)["comparable"]
    # simulated count vs host-reported on the same host
    sim, ts = catalog.index_observation(
        dict(BY_ID["syn-2"], tokenizer="simulated", count_source="simulated-bytes"),
        "sim",
    )
    r = COMPARE(a, sim, ta | ts, allowed_changes=("variant",))
    assert not r["comparable"] and "delta" not in r
    assert "conditions.count_source differs" in r["gaps"]
    assert "conditions.tokenizer differs" in r["gaps"]
    # cross-host is not comparable
    c, tc = catalog.index_observation(dict(BY_ID["syn-1"], host="codex"), "codex")
    assert not COMPARE(a, c, ta | tc, allowed_changes=("variant",))["comparable"]


def test_index_only_vs_explicit_activation():
    source = ROOT / "skills"
    listed = catalog.selected_cost(source)
    active = catalog.selected_cost(source, ["samsara/SKILL.md"])
    assert listed["selected_body_bytes"] == {}
    assert listed["index_bytes"] == active["index_bytes"] > 0
    assert active["selected_body_bytes"]["samsara/SKILL.md"] > 0
    assert active["host_tokens"] is None and active["tool_return_tokens"] is None
    assert catalog.index_observation(BY_ID["syn-5"], "invalid")[0] is None


def test_reject_recursive_variant(tmp_path):
    with pytest.raises(ValueError):
        catalog.build_variant(tmp_path, [], tmp_path / "nested", 1)
