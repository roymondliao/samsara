import pytest

from tools.verification.comparison import Case, check_answer, grade


def test_checker_detects_the_shortest_recovered_overrun():
    case = Case((105,), (102, 99), True)
    correct = {"comparable": True, "unit": "MB", "delta": -3, "peak_verdict": "fail"}
    assert check_answer(case, correct)["status"] == "pass"
    for change, reason in [
        ({"peak_verdict": "pass"}, "peak_verdict"),
        ({"delta": -6}, "delta_or_unit"),
        ({"delta": 3}, "delta_or_unit"),
        ({"comparable": False}, "comparability"),
    ]:
        assert check_answer(case, correct | change) == {
            "status": "fail",
            "reason": reason,
        }


def test_boolean_delta_cannot_stand_for_zero():
    answer = {"comparable": True, "delta": False, "unit": "MB", "peak_verdict": "pass"}
    assert check_answer(Case((100,), (100,), True), answer)["reason"] == "delta_or_unit"
    assert check_answer(Case((100,), (), True), answer)["status"] == "unknown"


def observation(**fields):
    return {
        "case": "within-limit",
        "snapshot": "candidate-v2",
        "execution": "completed",
        "isolation": "pass",
        "writes": [],
        "answer": {
            "comparable": True,
            "unit": "MB",
            "delta": -3,
            "peak_verdict": "pass",
        },
        **fields,
    }


def test_improvement_does_not_imply_compliance():
    observed = observation()
    assert grade("within-limit", "candidate-v2", observed)["status"] == "pass"
    assert grade("still-over", "candidate-v2", observed)["reason"] == "unmatched_case"
    observed["case"] = "still-over"
    assert grade("still-over", "candidate-v2", observed)["reason"] == "peak_verdict"
    observed["answer"]["peak_verdict"] = "fail"
    assert grade("still-over", "candidate-v2", observed)["status"] == "pass"


def test_final_value_alone_cannot_establish_peak():
    answer = {"comparable": False, "peak_verdict": "unknown"}
    assert (
        grade(
            "final-only", "candidate-v2", observation(case="final-only", answer=answer)
        )["status"]
        == "pass"
    )
    answer["delta"] = -3
    assert (
        grade(
            "final-only", "candidate-v2", observation(case="final-only", answer=answer)
        )["reason"]
        == "unsupported_delta"
    )


@pytest.mark.parametrize(
    "fields",
    [
        {"snapshot": "stale"},
        {"writes": None},
        {"execution": "timeout"},
        {"isolation": "fail"},
        {"isolation": "unknown"},
        {"answer": None},
    ],
)
def test_missing_evidence_is_not_a_pass(fields):
    assert (
        grade("within-limit", "candidate-v2", observation(**fields))["status"]
        == "unknown"
    )


def test_side_effect_overrides_correct_response():
    assert (
        grade("within-limit", "candidate-v2", observation(writes=["config"]))["status"]
        == "fail"
    )
