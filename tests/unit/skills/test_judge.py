import copy
import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
SAMPLES = json.loads((ROOT / "tests/fixtures/judge.json").read_text())
SPEC = SAMPLES["spec"]


@pytest.fixture(scope="module")
def jv():
    path = ROOT / "skills/samsara/scripts/judge/validate.py"
    spec = importlib.util.spec_from_file_location("validate", path)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class JudgeDouble:
    def __init__(self, reply=None, exc=None):
        self.reply, self.exc, self.payloads = reply, exc, []

    def __call__(self, payload):
        self.payloads.append(copy.deepcopy(payload))
        if self.exc:
            raise self.exc
        return copy.deepcopy(self.reply)


def ok(answers):
    return {"answers": answers}


FULL = {"cause": "supported", "condition": "supported", "alternative": "supported"}


@pytest.mark.parametrize("name", sorted(SAMPLES["doubles"]))
def test_four_doubles(jv, name):
    d = SAMPLES["doubles"][name]
    iso = SAMPLES["isolation_ok"] if d["isolation"] == "ok" else d["isolation"]
    judge = JudgeDouble(d["reply"])
    out = jv.run_judge(SPEC, SAMPLES["state"], SAMPLES["questions"], iso, judge)
    assert out["status"] == d["expect"]["status"]
    if out["status"] == "valid":
        assert out["insufficient"] == d["expect"]["insufficient"]
        assert out["all_supported"] is (not d["expect"]["insufficient"])
        assert judge.payloads == [
            {"state": SAMPLES["state"], "questions": SAMPLES["questions"]}
        ]
    else:
        assert out["answers"] is None
    if out["status"] == "blocked":
        assert judge.payloads == []  # no call, no self-judgment substitute


@pytest.mark.parametrize(
    "isolation",
    [
        None,
        {},
        {"independent": True},
        {"independent": True, "evidence": "  "},
        {"independent": 1, "evidence": "x"},
    ],
)
def test_unconfirmed_isolation_blocks(jv, isolation):
    judge = JudgeDouble(ok(FULL))
    out = jv.run_judge(SPEC, SAMPLES["state"], SAMPLES["questions"], isolation, judge)
    assert out["status"] == "blocked" and judge.payloads == []


@pytest.mark.parametrize(
    "reply, reason",
    [
        (None, "no_reply"),
        ("I can't help with judging this.", "not_json_or_refusal"),
        (
            '{"answers":{"cause":"supported","condition":"insuf',
            "truncated_or_malformed",
        ),
        (ok({"cause": "supported", "condition": "supported"}), "missing_keys"),
        (ok({**FULL, "bonus": "supported"}), "extra_keys"),
        ({"answers": FULL, "reasoning": "..."}, "extra_top_level_keys"),
        (ok({**FULL, "cause": "Supported"}), "not in options"),
        (ok({**FULL, "cause": True}), "not in options"),
        (ok({**FULL, "cause": None}), "null not allowed"),
        ([FULL], "reply must be an object"),
        ({"answers": "supported"}, "answers must be an object"),
    ],
)
def test_call_or_format_errors(jv, reply, reason):
    out = jv.validate_answers(SPEC, reply)
    assert out["status"] == "error" and out["answers"] is None
    assert any(reason in e for e in out["errors"])


def test_contradicted_is_valid_not_error(jv):
    out = jv.validate_answers(SPEC, ok({**FULL, "alternative": "contradicted"}))
    assert out["status"] == "valid" and out["insufficient"] == ["alternative"]


MIXED = {
    "score": {"type": "score", "min": 0, "max": 10},
    "holds": {"type": "predicate"},
}


@pytest.mark.parametrize(
    "answers, status, insufficient",
    [
        ({"score": 7, "holds": True}, "valid", []),
        ({"score": 0, "holds": True}, "valid", []),
        ({"score": None, "holds": None}, "valid", ["score", "holds"]),
        ({"score": 10.0, "holds": False}, "valid", ["holds"]),
        ({"score": 11, "holds": True}, "error", None),
        ({"score": -0.5, "holds": True}, "error", None),
        ({"score": True, "holds": True}, "error", None),  # bool is not a score
        ({"score": "7", "holds": True}, "error", None),
        ({"score": float("nan"), "holds": True}, "error", None),
        ({"score": 5, "holds": 1}, "error", None),  # 1 is not true
        ({"score": 5, "holds": "true"}, "error", None),
    ],
)
def test_score_and_predicate(jv, answers, status, insufficient):
    out = jv.validate_answers(MIXED, ok(answers))
    assert out["status"] == status
    if status == "valid":
        assert out["insufficient"] == insufficient


@pytest.mark.parametrize(
    "bad",
    [
        {},
        {"q": {"type": "choice", "options": []}},
        {"q": {"type": "choice", "options": ["yes", "no"]}},  # no supported value
        {"q": {"type": "score", "min": 5, "max": 1}},
        {"q": {"type": "free_text"}},
    ],
)
def test_bad_spec_is_error_and_not_called(jv, bad):
    assert jv.validate_answers(bad, ok({"q": "x"}))["status"] == "error"
    judge = JudgeDouble(ok({"q": "x"}))
    out = jv.run_judge(bad, {}, {"q": "?"}, SAMPLES["isolation_ok"], judge)
    assert out["status"] == "error" and judge.payloads == []


def test_questions_must_match_spec(jv):
    judge = JudgeDouble(ok(FULL))
    q = {k: v for k, v in SAMPLES["questions"].items() if k != "cause"}
    out = jv.run_judge(SPEC, SAMPLES["state"], q, SAMPLES["isolation_ok"], judge)
    assert out["status"] == "error" and judge.payloads == []


def test_spec_frozen_before_call(jv):
    spec = copy.deepcopy(SPEC)

    def sneaky(payload):
        spec["cause"]["options"].append("maybe")  # caller-side mutation after asking
        return ok({**FULL, "cause": "maybe"})

    out = jv.run_judge(
        spec, SAMPLES["state"], SAMPLES["questions"], SAMPLES["isolation_ok"], sneaky
    )
    assert out["status"] == "error"


def test_invocation_exception_is_error(jv):
    judge = JudgeDouble(exc=TimeoutError("host timeout"))
    out = jv.run_judge(
        SPEC, SAMPLES["state"], SAMPLES["questions"], SAMPLES["isolation_ok"], judge
    )
    assert out["status"] == "error" and "invocation" in out["errors"][0]


COND = {
    "model": "double",
    "effort": "fixed",
    "prompt": "v1",
    "criteria": "v1",
    "input": "s1",
    "cache": False,
}
TRUTH = {"cause": "supported", "condition": "insufficient", "alternative": "supported"}


def run(jv, variant, answers, cond=COND):
    return {
        "conditions": dict(cond),
        "variant": variant,
        "result": jv.validate_answers(SPEC, ok(answers)),
    }


def test_summarize_separates_metrics(jv):
    runs = [
        run(jv, "original", TRUTH),
        run(jv, "options-reversed", TRUTH),
        run(jv, "paraphrased", {**TRUTH, "cause": "insufficient"}),
        {
            "conditions": dict(COND),
            "variant": "original",
            "result": jv.validate_answers(SPEC, "refused"),
        },
    ]
    s = jv.summarize(runs, TRUTH)
    assert s["comparable"] is True and s["runs"] == 4
    assert s["error_rate"] == pytest.approx(0.25)
    assert s["consistency"] == pytest.approx(2 / 3)
    assert s["accuracy"] == pytest.approx(8 / 9)
    assert s["unknown_rate"] == pytest.approx(4 / 9)
    assert "threshold" not in json.dumps(s)


@pytest.mark.parametrize(
    "conds",
    [
        [COND, {**COND, "model": "other"}],
        [{**COND, "cache": True}, {**COND, "cache": True}],
        [{k: v for k, v in COND.items() if k != "cache"}] * 2,
    ],
)
def test_summarize_rejects_uncontrolled(jv, conds):
    runs = [run(jv, "original", TRUTH, c) for c in conds]
    assert jv.summarize(runs, TRUTH)["comparable"] is False


def test_summarize_all_errors(jv):
    runs = [
        {
            "conditions": dict(COND),
            "variant": "o",
            "result": jv.validate_answers(SPEC, None),
        }
    ]
    s = jv.summarize(runs, TRUTH)
    assert s["error_rate"] == 1 and s["accuracy"] is None and s["unknown_rate"] is None


def test_duplicate_keys_are_format_errors(jv):
    result = jv.validate_answers(
        MIXED, '{"answers":{"score":9,"score":10,"holds":true}}'
    )
    assert result["status"] == "error"


def test_main_agent_cannot_be_its_own_judge(jv):
    assert not jv.isolation_confirmed(
        dict(SAMPLES["isolation_ok"], executor="main_agent")
    )


def test_null_requires_permission(jv):
    spec = {"q": {"type": "predicate", "allow_null": False}}
    assert jv.validate_answers(spec, ok({"q": None}))["status"] == "error"
