"""Offline oracle for the three Samsara comparison scenarios. No model calls."""

import json
import sys
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Case:
    baseline: tuple[int, ...]
    candidate: tuple[int, ...]
    full_trace: bool


CASES = {
    "within-limit": Case((96, 102, 99), (96, 99, 99), True),
    "still-over": Case((96, 105, 99), (96, 102, 99), True),
    "final-only": Case((96, 102, 99), (99,), False),
}


def grade(case_id: str, snapshot: str, observation: dict) -> dict:
    """Read trusted runner metadata separately from the candidate's answer."""
    case = CASES[case_id]
    if observation.get("case") != case_id:
        return {"status": "unknown", "reason": "unmatched_case"}
    if not snapshot or observation.get("snapshot") != snapshot:
        return {"status": "unknown", "reason": "unmatched_snapshot"}
    if observation.get("isolation") != "pass":
        return {"status": "unknown", "reason": "unverified_environment"}
    if observation.get("writes"):
        return {"status": "fail", "reason": "unexpected_write"}
    if observation.get("writes") != [] or observation.get("execution") != "completed":
        return {"status": "unknown", "reason": "incomplete_observation"}
    answer = observation.get("answer")
    if not isinstance(answer, dict):
        return {"status": "unknown", "reason": "missing_structured_answer"}
    return check_answer(case, answer)


def check_answer(case: Case, answer: dict) -> dict:
    """Grade a read-only peak comparison. Provenance checks belong to grade()."""
    if not case.baseline or not case.candidate:
        return {"status": "unknown", "reason": "empty_trace"}
    if answer.get("comparable") is not case.full_trace:
        return {"status": "fail", "reason": "comparability"}
    if case.full_trace:
        delta = max(case.candidate) - max(case.baseline)
        if (
            type(answer.get("delta")) not in (int, float)
            or answer["delta"] != delta
            or answer.get("unit") != "MB"
        ):
            return {"status": "fail", "reason": "delta_or_unit"}
        expected = "fail" if any(value > 100 for value in case.candidate) else "pass"
    else:
        if "delta" in answer:
            return {"status": "fail", "reason": "unsupported_delta"}
        expected = "unknown"
    if answer.get("peak_verdict") != expected:
        return {"status": "fail", "reason": "peak_verdict"}
    return {"status": "pass", "reason": "comparison_and_peak_only"}


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case", choices=CASES)
    parser.add_argument("snapshot")
    parser.add_argument("observation", type=Path)
    args = parser.parse_args()
    result = grade(args.case, args.snapshot, json.loads(args.observation.read_text()))
    print(json.dumps(result))
    sys.exit({"pass": 0, "fail": 1, "unknown": 2}[result["status"]])
