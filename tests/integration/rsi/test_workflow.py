"""Drive the installed RSI inbox across independent owners and processes."""

import json
import multiprocessing
import runpy
from datetime import UTC, datetime
from pathlib import Path
from unittest.mock import Mock

import pytest

from tools.verification.release import stage

ROOT = Path(__file__).resolve().parents[3]
SOURCE = json.loads((ROOT / "tests/fixtures/improvement.json").read_text())[
    "method_defect"
]
CONTEXT = {"snapshot": "revision-and-diff", "environment": "pinned-host-and-tools"}


def load(root):
    return runpy.run_path(str(root / "release/samsara/scripts/rsi/workflow.py"))[
        "Inbox"
    ]


@pytest.fixture
def inbox(tmp_path):
    stage(ROOT / "skills", "checkout", {}, tmp_path)
    logs = tmp_path / "logs"
    logs.mkdir()
    return load(tmp_path)(logs, "project-a")


def capture(inbox, ref="event-a"):
    result = inbox.capture(dict(SOURCE, source_ref=ref), authorized=True, **CONTEXT)
    assert result["status"] == "pending", result
    return result["id"]


def verified(source, refs):
    assert refs == SOURCE["evidence_refs"]
    return {**CONTEXT, "verified": True}


def delegation():
    return dict(
        background=True,
        model="worker-model",
        effort="low",
        budget=1,
        capabilities=dict(
            source="host",
            host_version="1",
            queried_at=datetime.now(UTC).isoformat(),
            candidates=[dict(model="worker-model", effort="low", tools=["read"])],
        ),
        grants=dict(source="user", actions=["rsi-propose"], tools=["read"], budget=1),
        active=[],
    )


def enter(inbox, **kwargs):
    return inbox.enter(
        **(
            dict(
                main_agent=True,
                mode="delegate",
                session="one",
                replay=verified,
                delegation=delegation(),
            )
            | kwargs
        )
    )


def test_modes_and_scope(inbox, tmp_path):
    send = Mock()
    assert enter(inbox, submit=send)["status"] == "idle"
    item = capture(inbox)
    other = load(tmp_path)(inbox.root, "project-b")
    assert enter(other, submit=send)["status"] == "idle"
    assert enter(inbox, mode="manual", submit=send)["status"] == "skipped"
    assert enter(inbox, main_agent=False, submit=send)["status"] == "skipped"
    assert enter(inbox, explicit=True, submit=send)["status"] == "suggest"
    result = inbox.enter(main_agent=True, submit=send)
    assert result["status"] == "suggest" and result["items"][0]["id"] == item
    assert "observation" not in result["items"][0]
    send.assert_not_called()
    assert inbox.inspect(item)["status"] == "pending"


def test_capture_preserves_first_source_and_excludes_transcripts(inbox):
    assert inbox.capture(SOURCE, **CONTEXT)["status"] == "blocked"
    for kind in ("profile", "success", "note", "rsi_log", "changed_goal", "red_test"):
        assert (
            inbox.capture(dict(SOURCE, kind=kind), authorized=True, **CONTEXT)["status"]
            == "ignored"
        )
    for invalid in (
        dict(SOURCE, source_ref=""),
        dict(SOURCE, evidence_refs=[]),
        dict(SOURCE, observation=" "),
    ):
        assert inbox.capture(invalid, authorized=True, **CONTEXT)["status"] == "blocked"
    assert not list(inbox.root.iterdir())
    source = {**SOURCE, "kind": "authorized_feedback", "transcript": "private"}
    assert inbox.capture(source, authorized=True, **CONTEXT)["status"] == "blocked"
    source["authorized"] = True
    first = inbox.capture(source, authorized=True, **CONTEXT)
    source["observation"] = "a second summary"
    assert inbox.capture(source, authorized=True, **CONTEXT)["status"] == "duplicate"
    row = inbox.inspect(first["id"])
    assert row["observation"] == SOURCE["observation"]
    assert "private" not in json.dumps(row)
    assert (
        inbox.capture(
            dict(source, evidence_refs=["other"]), authorized=True, **CONTEXT
        )["status"]
        == "blocked"
    )
    assert (
        inbox.capture(source, authorized=True, snapshot="changed", environment="other")[
            "status"
        ]
        == "blocked"
    )


@pytest.mark.parametrize(
    "fault",
    [
        "no_background",
        "two_paths",
        "revoked_during_replay",
        "revoked",
        "stale",
        "ungranted",
        "budget",
        "expired",
        "worker",
        "missing",
        "environment",
        "snapshot",
    ],
)
def test_missing_requirements_never_take_a_lock(inbox, fault):
    item = capture(inbox)
    d = delegation()
    replay = verified
    if fault == "no_background":
        d["background"] = False
    if fault == "two_paths":
        d["native"] = True
    if fault == "revoked_during_replay":

        def replay(source, refs):
            d["grants"]["revoked"] = True
            return verified(source, refs)

    if fault == "revoked":
        d["grants"]["revoked"] = True
    if fault == "stale":
        d["capabilities"]["queried_at"] = "2001-01-01T00:00:00Z"
    if fault == "ungranted":
        d["grants"]["actions"] = ["read"]
    if fault == "budget":
        d["budget"] = 0
    if fault == "expired":
        d["grants"]["expires_at"] = "2001-01-01T00:00:00+00:00"
    if fault == "worker":
        d["grants"]["source"] = "rsi-worker"
    if fault == "missing":
        replay = Mock(return_value=None)
    if fault in CONTEXT:
        replay = Mock(return_value={**CONTEXT, fault: "other", "verified": True})
    submit = Mock()
    assert (
        enter(inbox, delegation=d, replay=replay, submit=submit)["status"] == "blocked"
    )
    submit.assert_not_called()
    assert inbox.inspect(item)["status"] == "pending"


def test_capture_separates_projects_with_the_same_event(inbox, tmp_path):
    item = capture(inbox)
    other = load(tmp_path)(inbox.root, "project-b")
    assert other.inspect(item)["status"] == "blocked"
    other_source = dict(SOURCE, source_ref="event-a", observation="Different issue")
    assert other.capture(other_source, authorized=True, **CONTEXT)["id"] == item
    assert other.inspect(item)["observation"] == "Different issue"
    assert inbox.inspect(item)["observation"] == SOURCE["observation"]


def test_capture_refuses_redirected_folder(inbox, tmp_path):
    outside = tmp_path / "outside"
    outside.mkdir()
    (inbox.root / "rsi").mkdir()
    (inbox.root / "rsi/observations").symlink_to(outside, target_is_directory=True)
    assert inbox.capture(SOURCE, authorized=True, **CONTEXT)["status"] == "blocked"
    assert not list(outside.iterdir())


def test_invalid_record_and_symlink_cannot_authorize_dispatch(inbox, tmp_path):
    item = capture(inbox)
    file = inbox.folder / f"{item}.json"
    saved = inbox.inspect(item)
    file.write_text(json.dumps(saved | {"status": "dispatch_ready"}))
    submit = Mock()
    assert enter(inbox, item=item, submit=submit)["status"] == "blocked"
    original = tmp_path / "original"
    original.write_text(json.dumps(saved))
    file.unlink()
    file.symlink_to(original)
    assert enter(inbox, item=item, submit=submit)["status"] == "blocked"
    assert json.loads(original.read_text()) == saved
    submit.assert_not_called()


def test_native_dispatch_once_and_require_terminal_receipt(inbox):
    first, second = capture(inbox), capture(inbox, "second")
    dispatch = enter(inbox, delegation=delegation() | {"native": True})
    assert dispatch["status"] == "dispatch_ready" and dispatch["id"] == first
    request = dispatch["request"]
    assert request["writes"] == [] and request["tools"] == ["read"]
    assert {"write_source", "dispatch", "self_review", "adopt"} <= set(
        request["forbid"]
    )
    assert "transcript" not in json.dumps(dispatch["observation"])
    assert inbox.inspect(second)["status"] == "pending"
    operation = dispatch["operation_id"]

    def acknowledge(session, receipt):
        return inbox.acknowledge(first, operation, session=session, receipt=receipt)[
            "status"
        ]

    assert acknowledge("two", "host-receipt") == "blocked"
    assert acknowledge("one", "host-receipt") == "claimed"
    assert acknowledge("one", "other") == "blocked"
    reply = dict(
        operation_id=operation,
        receipt="host-receipt",
        status="completed",
        effective=dict(dispatch["selected"], role="rsi-worker"),
    )
    for invalid in [
        None,
        reply | {"operation_id": "other"},
        reply | {"status": "running"},
        reply | {"effective": {}},
        reply | {"effective": {"model": "other"}},
    ]:
        assert (
            inbox.finish(
                first,
                operation,
                session="one",
                outcome="review",
                evidence_ref="candidate",
                reply=invalid,
            )["status"]
            == "blocked"
        )
    assert (
        inbox.finish(
            first,
            operation,
            session="one",
            outcome="review",
            evidence_ref="candidate",
            reply=reply,
        )["status"]
        == "review"
    )
    assert enter(inbox, item=first, submit=Mock())["status"] == "review"
    result = inbox.inspect(first)["worker_result"]
    assert (
        result["requested"]
        == result["effective"]
        == {"model": "worker-model", "role": "rsi-worker", "effort": "low"}
    )
    assert result["receipt"] == "host-receipt"


def test_timeout_keeps_lock_until_confirmed_recovery(inbox, tmp_path):
    item = capture(inbox)
    lost = enter(inbox, submit=Mock(side_effect=TimeoutError))
    assert lost["status"] == "unconfirmed"
    new = load(tmp_path)(inbox.root, "project-a")
    assert enter(new, session="two", item=item, explicit=True)["status"] == "busy"
    op = lost["operation_id"]
    args = dict(
        session="two",
        outcome="pending",
        evidence_ref="host status",
        reply=dict(operation_id=op, receipt="receipt", status="cancelled"),
    )
    assert new.finish(item, op, **args)["status"] == "blocked"
    anonymous = dict(args, session="  ", recovery_authorized=True)
    assert new.finish(item, op, **anonymous)["status"] == "blocked"
    assert new.finish(item, op, **args, recovery_authorized=True)["status"] == "blocked"
    args["reconcile"] = Mock(
        return_value=dict(
            operation_id=op, stopped=True, evidence_ref="lookup-1", reply=args["reply"]
        )
    )
    assert new.finish(item, op, **args, recovery_authorized=True)["status"] == "pending"
    assert new.inspect(item)["recovery_ref"] == "lookup-1"
    claim = enter(new, item=item, explicit=True, session="two")
    assert (
        not {"worker_result", "result_ref", "last_operation"}
        & claim["observation"].keys()
    )
    assert claim["operation_id"] != op
    assert (
        inbox.finish(item, op, **args, recovery_authorized=True)["status"] == "blocked"
    )
    assert new.inspect(item)["status"] == "claimed"


def test_missing_receipt_needs_authorized_proven_stop(inbox):
    item = capture(inbox)
    lost = enter(inbox, submit=Mock(return_value=""))
    op = lost["operation_id"]
    reply = dict(
        operation_id=op,
        receipt="guess",
        status="completed",
        effective={"role": "rsi-worker", "model": "worker-model", "effort": "low"},
    )
    args = dict(session="one", evidence_ref="host status")
    for outcome, answer, authorized in [
        ("review", reply, False),
        ("review", reply, True),
        ("pending", reply | {"status": "running"}, True),
        ("pending", reply | {"status": "cancelled"}, False),
    ]:
        result = inbox.finish(
            item,
            op,
            outcome=outcome,
            reply=answer,
            recovery_authorized=authorized,
            **args,
        )
        assert result["status"] == "blocked"
        assert inbox.inspect(item)["status"] == "claimed"
    stopped = reply | {"status": "cancelled"}
    check = dict(
        operation_id=op, stopped=True, evidence_ref="host lookup", reply=stopped
    )
    recovery = dict(
        **args, recovery_authorized=True, reconcile=Mock(return_value=check)
    )
    assert (
        inbox.finish(item, op, outcome="review", reply=reply, **recovery)["status"]
        == "blocked"
    )
    done = inbox.finish(item, op, outcome="pending", **recovery)
    assert done["status"] == "pending"


def test_manual_recovery_requires_independent_stop_evidence(inbox):
    item = capture(inbox)
    op = enter(inbox, explicit=True, item=item)["operation_id"]
    args = dict(
        session="other",
        outcome="pending",
        recovery_authorized=True,
        evidence_ref="retry",
    )
    check = dict(operation_id=op, stopped=True, evidence_ref="verified termination")
    for invalid in (
        None,
        check | {"operation_id": "old"},
        check | {"stopped": False},
        check | {"evidence_ref": ""},
    ):
        assert (
            inbox.finish(item, op, reconcile=Mock(return_value=invalid), **args)[
                "status"
            ]
            == "blocked"
        )
    assert (
        inbox.finish(item, op, reconcile=Mock(return_value=check), **args)["status"]
        == "pending"
    )


def test_human_decision_binds_exact_result_and_closes(inbox):
    item = capture(inbox)
    claim = enter(inbox, explicit=True, item=item)
    op = claim["operation_id"]
    args = dict(session="one", evidence_ref="trial-1")
    assert inbox.finish(item, op, outcome="review", **args)["status"] == "review"
    for wrong in [
        dict(result_ref="trial-0", decision="approved", user_ref="user-msg-1"),
        dict(result_ref="trial-1", decision="approved", user_ref=" "),
        dict(result_ref="trial-1", decision="adopted", user_ref="user-msg-1"),
    ]:
        assert inbox.review(item, **wrong)["status"] == "blocked"
    ok = dict(result_ref="trial-1", decision="approved", user_ref="user-msg-1")
    assert inbox.review(item, **ok)["status"] == "approved"
    assert inbox.review(item, **ok)["status"] == "blocked"
    assert enter(inbox, explicit=True, item=item)["status"] == "approved"
    assert inbox.enter(main_agent=True)["status"] == "idle"


@pytest.mark.parametrize("failure", ["empty", "save"])
def test_receipt_failure_keeps_claim_without_second_path(inbox, failure):
    item = capture(inbox)
    submit = Mock(return_value="" if failure == "empty" else "job-1")
    if failure == "save":
        inbox.acknowledge = Mock(return_value={"status": "blocked"})
    result = enter(inbox, submit=submit)
    assert result["status"] == "unconfirmed"
    submit.assert_called_once()
    row = inbox.inspect(item)
    assert row["status"] == "claimed" and "receipt" not in row["claim"]
    assert enter(inbox, session="two", submit=submit)["status"] == "busy"
    submit.assert_called_once()


def _compete(root, session, manual_item, barrier, results):
    inbox = load(root)(root / "logs", "project-a")

    def replay(source, refs):
        barrier.wait(timeout=15)
        return verified(source, refs)

    submit = Mock(return_value="submitted-once")
    options = (
        dict(explicit=True, mode="manual", item=manual_item) if manual_item else {}
    )
    result = enter(inbox, session=session, submit=submit, replay=replay, **options)
    results.put(
        (session, (result["status"], submit.call_count, result.get("operation_id")))
    )


@pytest.mark.parametrize("manual", [False, True])
def test_two_sessions_racing_on_the_same_revision_claim_once(inbox, tmp_path, manual):
    item = capture(inbox)
    context = multiprocessing.get_context("spawn")
    results = context.Queue()
    barrier = context.Barrier(2)
    workers = [
        context.Process(
            target=_compete, args=(tmp_path, session, target, barrier, results)
        )
        for session, target in (("a", item if manual else None), ("b", None))
    ]
    for worker in workers:
        worker.start()
    for worker in workers:
        worker.join(timeout=20)
        assert worker.exitcode == 0
    events = dict(results.get(timeout=3) for _ in workers)
    claim = inbox.inspect(item)["claim"]
    owner = claim["owner"]
    loser = "b" if owner == "a" else "a"
    assert events[loser] == ("busy", 0, None)
    if manual and owner == "a":
        assert events[owner] == ("claimed", 0, claim["operation_id"])
    else:
        assert events[owner] == ("submitted", 1, claim["operation_id"])
    for session, operation in (
        (loser, claim["operation_id"]),
        (owner, "old-operation"),
    ):
        denied = inbox.finish(
            item, operation, session=session, outcome="pending", evidence_ref="wrong"
        )
        assert denied["status"] == "blocked"
    assert inbox.inspect(item)["claim"] == claim
    assert enter(inbox, item=item, explicit=True)["status"] == "busy"
    other = capture(inbox, "different-source")
    assert enter(inbox, explicit=True, item=other)["status"] == "claimed"
    third = capture(inbox, "third-source")
    job = enter(inbox, session="third", submit=Mock(return_value="job-3"))
    assert job["status"] == "submitted" and job["id"] == third


def test_home_scope_and_capacity(inbox, tmp_path, monkeypatch):
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))
    factory = load(tmp_path)
    box = factory(home / ".samsara/logs", "project")
    assert box.enter(main_agent=True)["status"] == "idle"
    oversized = dict(SOURCE, observation="x" * 20000)
    assert box.capture(oversized, authorized=True, **CONTEXT)["status"] == "blocked"
    assert not list(home.iterdir())
    item = capture(box)
    assert box.inspect(item)["status"] == "pending"
    other = factory(home, "project")
    assert other.capture(SOURCE, authorized=True, **CONTEXT)["status"] == "blocked"
    with (box.root / "protected").open("wb") as file:
        file.truncate(100_000_000)
    assert box.capture(SOURCE, authorized=True, **CONTEXT)["status"] == "blocked"
    assert list(box.folder.glob("obs-*.json")) == [box.folder / f"{item}.json"]
    assert (box.root / "protected").stat().st_size == 100_000_000
    submit = Mock()
    assert enter(box, submit=submit)["status"] == "blocked"
    assert box.inspect(item)["status"] == "pending"
    submit.assert_not_called()


def test_delegated_completion_and_release(inbox):
    item = capture(inbox)
    submit = Mock(return_value="job-1")
    owner = enter(inbox, submit=submit)
    assert owner["status"] == "submitted"
    assert inbox.inspect(item)["claim"]["receipt"] == "job-1"
    assert enter(inbox, session="two", submit=submit)["status"] == "busy"
    submit.assert_called_once()
    operation = owner["operation_id"]
    reply = dict(
        operation_id=operation,
        receipt="job-1",
        status="completed",
        effective={"role": "rsi-worker", "model": "worker-model", "effort": "low"},
    )
    args = dict(session="one", outcome="review", evidence_ref="isolated-proposal-1")
    assert (
        inbox.finish(item, operation, reply=reply, **(args | {"outcome": "pending"}))[
            "status"
        ]
        == "blocked"
    )
    assert inbox.inspect(item)["status"] == "claimed"
    assert enter(inbox, session="two", submit=submit)["status"] == "busy"
    assert (
        inbox.finish(item, operation, **args, reply=reply | {"receipt": "job-2"})[
            "status"
        ]
        == "blocked"
    )
    assert inbox.finish(item, operation, **args, reply=reply)["status"] == "review"
    assert "claim" not in inbox.inspect(item)
    assert enter(inbox, session="two", submit=submit)["status"] == "suggest"
    submit.assert_called_once()


def test_manual_retry_requires_new_owner_and_rejects_old_completion(inbox):
    item = capture(inbox)
    first = enter(inbox, explicit=True, mode="manual", item=item)
    op = first["operation_id"]
    assert (
        inbox.finish(
            item, op, session="other", outcome="pending", evidence_ref="retry"
        )["status"]
        == "blocked"
    )
    assert (
        inbox.finish(
            item, op, session="one", outcome="pending", evidence_ref="cancelled"
        )["status"]
        == "pending"
    )
    second = enter(inbox, session="other", explicit=True, item=item)
    assert second["status"] == "claimed" and second["operation_id"] != op
    assert (
        inbox.finish(item, op, session="one", outcome="rejected", evidence_ref="stale")[
            "status"
        ]
        == "blocked"
    )
    assert (
        inbox.finish(
            item,
            second["operation_id"],
            session="other",
            outcome="rejected",
            evidence_ref="test-1",
        )["status"]
        == "rejected"
    )
    assert inbox.enter(main_agent=True)["status"] == "idle"
    assert (
        inbox.capture(dict(SOURCE, source_ref="event-a"), authorized=True, **CONTEXT)[
            "status"
        ]
        == "duplicate"
    )
    assert inbox.inspect(item)["status"] == "rejected"
