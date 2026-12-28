"""Malformed or incomplete verifier evidence must never be upgraded to a pass."""

import runpy
from pathlib import Path

import pytest

VERIFY = runpy.run_path(
    str(
        Path(__file__).resolve().parents[3]
        / "skills/samsara/tools/formal-verification/scripts/verify.py"
    )
)


def message(code, body, level=0):
    return f"@!@!@STARTMSG {code}:{level} @!@!@\n{body}\n@!@!@ENDMSG {code} @!@!@\n"


SUCCESS = message(2193, "Model checking completed. No error has been found.")
STATS = message(
    2199, "6 states generated, 3 distinct states found, 0 states left on queue."
)
END = message(2186, "Finished")


@pytest.mark.parametrize(
    ("code", "log"),
    [
        (0, ""),
        (0, SUCCESS + END),
        (0, STATS + END),
        (0, SUCCESS + STATS),
        (0, SUCCESS + STATS + END[:-7]),
        (0, SUCCESS + STATS.replace("0 states left", "1 states left") + END),
        (0, SUCCESS + STATS.replace("3 distinct", "0 distinct") + END),
        (0, message(2110, "Invariant broken.", 1) + SUCCESS + STATS + END),
        (13, message(2110, "Invariant broken.", 1) + END),
        (255, SUCCESS + STATS + END),
    ],
)
def test_require_complete_matching_tlc_evidence(code, log):
    assert VERIFY["tlc_result"](code, log)["status"] == "unknown"


def test_tlc_trace_keeps_loop_back_and_state_order():
    log = message(2116, "Temporal properties were violated.", 1)
    steps = ["1: <Initial predicate>", "2: <Claim>", "1: Back to state: <Claim>"]
    log += (
        message(2217, steps[0], 4)
        + message(2217, steps[1], 4)
        + message(2122, steps[2], 4)
    )
    assert VERIFY["tlc_result"](13, log + END)["trace"] == steps


def test_check_list_must_match_the_requested_scope():
    config = b"INIT Init\nNEXT Next\nINVARIANTS\n A B\nPROPERTY Progress\n"
    check = VERIFY["checks"]
    assert check(config, ["Progress", "A", "B"]) == {
        "A": "invariant",
        "B": "invariant",
        "Progress": "property",
    }
    for invalid in [
        config,
        config + b"CHECK_DEADLOCK FALSE",
        config.replace(b"NEXT Next", b""),
    ]:
        with pytest.raises(ValueError):
            check(invalid, ["A", "B"] if invalid == config else ["A", "B", "Progress"])
