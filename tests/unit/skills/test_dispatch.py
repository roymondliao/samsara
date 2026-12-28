import copy
import importlib.util
import json
from datetime import datetime
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
SAMPLES = json.loads((ROOT / "tests/fixtures/dispatch.json").read_text())
NOW = datetime.fromisoformat(SAMPLES["now"])


@pytest.fixture(scope="module")
def pf():
    path = ROOT / "skills/samsara/scripts/dispatch/preflight.py"
    spec = importlib.util.spec_from_file_location("preflight", path)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture
def case():
    return copy.deepcopy(
        {k: SAMPLES[k] for k in ("request", "capabilities", "grants", "active")}
    )


class HostDouble:
    """Controllable host: reports capabilities/grants and answers a send."""

    def __init__(self, case, reply):
        self.case, self.reply, self.sent = case, reply, []

    def query(self):
        return copy.deepcopy(self.case["capabilities"]), copy.deepcopy(
            self.case["grants"]
        )

    def send(self, request, selected):
        self.sent.append((request["operation_id"], selected))
        return self.reply


def run(pf, c, **kw):
    return pf.preflight(
        c["request"], c["capabilities"], c["grants"], c["active"], now=NOW, **kw
    )


def test_available_allows_requested_config(pf, case):
    out = run(pf, case)
    assert out["decision"] == "allow"
    assert out["selected"] == {
        "model": "big",
        "effort": "high",
        "tools": ["read", "write"],
    }


def test_revoked_after_query_is_denied_and_not_sent(pf, case):
    host = HostDouble(case, reply=None)
    caps, grants = host.query()
    assert (
        pf.preflight(case["request"], caps, grants, case["active"], now=NOW)["decision"]
        == "allow"
    )
    case["grants"]["actions"] = []  # user revokes before dispatch
    caps, grants = host.query()
    out = pf.preflight(case["request"], caps, grants, case["active"], now=NOW)
    assert out["decision"] == "deny"
    assert host.sent == []


def test_host_rejects_unlisted_config(pf, case):
    case["capabilities"]["candidates"] = [
        {"model": "other", "effort": "low", "tools": ["read", "write"]}
    ]
    out = run(pf, case)
    assert out["decision"] == "deny" and out["selected"] is None


def test_downgrade_only_when_fallback_still_fits(pf, case):
    case["capabilities"]["candidates"].pop(0)
    out = run(pf, case)
    assert out["decision"] == "allow"
    assert out["selected"]["model"] == "small"
    case["grants"]["tools"] = ["read"]  # fallback would need ungranted write
    assert run(pf, case)["decision"] == "deny"


def test_silent_downgrade_keeps_difference(pf, case):
    out = run(pf, case)
    reply = {
        "status": "done",
        "receipt": "r-2",
        "after": "sha256-1111",
        "effective": {"role": "worker", "model": "small", "effort": "medium"},
    }
    rec = pf.record_reply(
        case["request"],
        out["selected"],
        HostDouble(case, reply).send(case["request"], out["selected"]),
    )
    assert rec["requested"]["model"] == "big"
    assert rec["effective"]["model"] == "small"
    assert rec["differs"] == ["effort", "model"]


def test_invisible_effective_is_unknown_not_requested(pf, case):
    out = run(pf, case)
    rec = pf.record_reply(
        case["request"], out["selected"], {"status": "done", "receipt": "r-2"}
    )
    assert rec["effective"] == {
        "role": "unknown",
        "model": "unknown",
        "effort": "unknown",
    }
    assert rec["differs"] == []


def test_lost_reply_stays_unknown(pf, case):
    out = run(pf, case)
    rec = pf.record_reply(case["request"], out["selected"], None)
    assert rec["status"] == "unknown"
    assert rec["effect"]["receipt"] is None and rec["effect"]["after"] == "unknown"
    case["active"].append({"operation_id": "op-2", "writes": ["src/b"]})
    assert run(pf, case)["decision"] == "deny"  # must resume, not resend


@pytest.mark.parametrize(
    "writes", [["src/a"], ["src/a/x.py"], ["src/./a/../a/x.py"], ["src"]]
)
def test_overlap_with_active_is_denied(pf, case, writes):
    case["grants"]["paths"].append("src")
    case["request"]["writes"] = writes
    assert run(pf, case)["decision"] == "deny"


@pytest.mark.parametrize(
    "writes", [["other"], ["../src/b"], ["/abs/src/b"], ["src/bb"]]
)
def test_write_outside_grant_is_denied(pf, case, writes):
    case["request"]["writes"] = writes
    assert run(pf, case)["decision"] == "deny"


def test_over_budget_is_denied(pf, case):
    case["request"]["budget"] = 11
    assert run(pf, case)["decision"] == "deny"


def test_stale_capabilities_are_unknown(pf, case):
    case["capabilities"]["queried_at"] = "2026-12-26T09:00:00+00:00"
    assert run(pf, case)["decision"] == "unknown"


def test_missing_provenance_is_unknown(pf, case):
    del case["capabilities"]["host_version"]
    assert run(pf, case)["decision"] == "unknown"


def test_unknown_capability_is_unknown(pf, case):
    case["capabilities"]["unknown"] = ["high"]
    assert run(pf, case)["decision"] == "unknown"


def test_no_self_grant_and_no_recursive_dispatch(pf, case):
    c = copy.deepcopy(case)
    c["grants"]["source"] = "worker"
    assert run(pf, c)["decision"] == "deny"
    c = copy.deepcopy(case)
    c["request"]["role"] = "allocator"
    assert run(pf, c)["decision"] == "deny"
    c = copy.deepcopy(case)
    for x in (
        c["request"]["tools"],
        c["grants"]["tools"],
        c["capabilities"]["candidates"][0]["tools"],
    ):
        x.append("dispatch")
    assert run(pf, c)["decision"] == "deny"


def test_missing_request_field_is_unknown(pf, case):
    del case["request"]["evidence"]
    assert run(pf, case)["decision"] == "unknown"


def test_overlapping_write_sample_is_denied(pf, case):
    s = SAMPLES["conflict"]
    case["request"].update(operation_id=s["operation_id"], writes=s["writes"])
    case["grants"]["paths"].append("src/a")
    case["active"] = s["active"]
    assert run(pf, case)["decision"] == "deny"


@pytest.mark.parametrize("bad", [True, -1, float("nan"), float("inf")])
def test_invalid_budget_blocks_dispatch(pf, case, bad):
    case["request"]["budget"] = bad
    assert run(pf, case)["decision"] != "allow"


@pytest.mark.parametrize("stamp", ["invalid", "2027-01-01T00:00:00+00:00"])
def test_invalid_capability_time(pf, case, stamp):
    case["capabilities"]["queried_at"] = stamp
    assert run(pf, case)["decision"] == "unknown"


def test_expired_grants_and_unknown_active_scope(pf, case):
    case["grants"]["expires_at"] = case["now"] if "now" in case else SAMPLES["now"]
    assert run(pf, case)["decision"] == "deny"
    del case["grants"]["expires_at"]
    case["active"] = [{"operation_id": "elsewhere"}]
    assert run(pf, case)["decision"] == "unknown"
