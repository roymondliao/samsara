"""Project-scoped RSI observations and durable, exclusive claims across host turns."""

import hashlib
import json
import re
import runpy
from datetime import UTC, datetime
from functools import wraps
from pathlib import Path
from uuid import uuid4

HERE = Path(__file__).resolve().parent
QUOTA = runpy.run_path(str(HERE / "storage/quota.py"))
DISPATCH = runpy.run_path(str(HERE.parent / "dispatch/preflight.py"))
DEFAULT_MODE = json.loads((HERE.parents[1] / "references/defaults.json").read_text())[
    "rsi"
]["mode"]
ITEM = re.compile(r"obs-[0-9a-f]{64}")
MAX_RECORD = 16384
SOURCE_FIELDS = (
    "id",
    "kind",
    "source_ref",
    "observation",
    "evidence_refs",
    "snapshot",
    "environment",
)


def _valid_observation(row):
    refs = row.get("evidence_refs")
    return (
        row.get("kind") in ("method_defect", "authorized_feedback")
        and all(
            _text(row.get(key))
            for key in ("source_ref", "observation", "snapshot", "environment")
        )
        and isinstance(refs, list)
        and bool(refs)
        and all(map(_text, refs))
    )


def _digest(text):
    return hashlib.sha256(text.encode()).hexdigest()


def _text(value):
    return isinstance(value, str) and bool(value.strip())


def _blocked(reason):
    return {"status": "blocked", "reason": reason}


def _protect_task(fn):
    @wraps(fn)
    def guarded(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except (OSError, KeyError, TypeError, ValueError, AttributeError) as error:
            return _blocked(f"RSI unavailable: {type(error).__name__}")

    return guarded


class Inbox:
    """The trusted main conversation owns the inbox. Workers only return proposals."""

    def __init__(self, root, project):
        if not _text(project):
            raise ValueError("confirmed project identity required")
        self.root = Path(root)
        self.folder = self.root / "rsi/observations" / _digest(project)

    def _check_folder(self):
        if (
            isinstance(QUOTA["_check_root"](self.root, observation=True), str)
            or self.folder.resolve() != self.folder
        ):
            raise ValueError("unsafe observation path")

    def _path(self, item):
        self._check_folder()
        if not ITEM.fullmatch(item):
            raise ValueError("invalid observation id")
        path = self.folder / f"{item}.json"
        if path.is_symlink() or (
            path.exists() and (not path.is_file() or path.stat().st_nlink != 1)
        ):
            raise ValueError("unsafe observation file")
        return path

    def _read(self, item):
        path = self._path(item)
        with path.open("rb") as stream:
            raw = stream.read(MAX_RECORD + 1)
        if len(raw) > MAX_RECORD:
            raise ValueError("oversized observation")
        row = json.loads(raw)
        if (
            not _valid_observation(row)
            or row["id"] != item
            or item != "obs-" + _digest(row["source_ref"])
            or row["status"]
            not in ("pending", "claimed", "review", "approved", "rejected")
            or (row["status"] == "claimed") != ("claim" in row)
        ):
            raise ValueError("observation identity mismatch")
        return row, hashlib.sha256(raw).hexdigest()

    def _save(self, row, revision):
        data = json.dumps(row, sort_keys=True, ensure_ascii=False).encode()
        if len(data) > MAX_RECORD:
            return _blocked("oversized observation")
        if self.root == Path.home().resolve() / ".samsara/logs":
            if self.root.resolve() != self.root:
                return _blocked("unsafe logs directory")
            self.root.mkdir(parents=True, mode=0o700, exist_ok=True)
        request = {
            "operation_id": row["id"],
            "target": self._path(row["id"]).relative_to(self.root).as_posix(),
            "expected_version": revision,
            "content": data,
            "additional_peak": len(data),
        }
        result = QUOTA["commit_write"](self.root, request, lock_timeout=0.25)
        if result["status"] == "conflict":
            return {"status": "busy", "id": row["id"]}
        if result["status"] != "written":
            return _blocked(result["status"])
        return {"status": row["status"], "id": row["id"]}

    @_protect_task
    def capture(self, source, *, snapshot, environment, authorized=False):
        """Store only the approved replay fields. A repeated event never reopens work."""
        if authorized is not True:
            return _blocked("capture not authorized")
        if not isinstance(source, dict):
            return _blocked("invalid source")
        kind = source.get("kind")
        if kind not in ("method_defect", "authorized_feedback"):
            return {"status": "ignored"}
        if kind == "authorized_feedback" and source.get("authorized") is not True:
            return _blocked("feedback not authorized")
        ref = source.get("source_ref")
        evidence = source.get("evidence_refs")
        if not _valid_observation(
            dict(source, snapshot=snapshot, environment=environment)
        ):
            return _blocked("missing original evidence or replay context")
        item = "obs-" + _digest(ref)
        row = {
            "id": item,
            "kind": kind,
            "source_ref": ref,
            "observation": source["observation"],
            "evidence_refs": sorted(set(evidence)),
            "snapshot": snapshot,
            "environment": environment,
        }
        if self.root.exists() and self._path(item).exists():
            saved, _ = self._read(item)
            if any(saved[k] != v for k, v in row.items() if k != "observation"):
                return _blocked("source identity conflict")
            return {"status": "duplicate", "id": item}
        return self._save(
            {**row, "time": datetime.now(UTC).isoformat(), "status": "pending"}, None
        )

    def _outstanding(self):
        if not self.root.exists():
            return []
        self._check_folder()
        rows = []
        for path in self.folder.glob("obs-*.json"):
            row, _ = self._read(path.stem)
            if row["status"] in ("pending", "claimed", "review"):
                rows.append({key: row[key] for key in ("id", "time", "status")})
        return sorted(rows, key=lambda row: (row["time"], row["id"]))

    @_protect_task
    def inspect(self, item):
        row, _ = self._read(item)
        return row

    @staticmethod
    def _prepare_dispatch(operation, row, delegation, submit):
        if not delegation or delegation.get("background") is not True:
            return _blocked("background dispatch unavailable")
        if delegation.get("native") is True:
            if submit is not None:
                return _blocked("ambiguous dispatch path")
        elif not callable(submit):
            return _blocked("missing submit callback")
        request = {
            "operation_id": operation,
            "role": "rsi-worker",
            "action": "rsi-propose",
            "snapshot": row["snapshot"],
            "evidence": row["evidence_refs"],
            "tools": ["read"],
            "writes": [],
            "deliver": ["hypothesis", "diff", "counterexample", "control", "cost"],
            "forbid": ["write_source", "dispatch", "self_review", "adopt"],
            **{k: delegation.get(k) for k in ("model", "effort", "budget")},
        }
        if type(request["budget"]) is not int or request["budget"] <= 0:
            return _blocked("positive dispatch budget required")
        result = DISPATCH["preflight"](
            request,
            delegation.get("capabilities") or {},
            delegation.get("grants") or {},
            delegation.get("active"),
        )
        if result["decision"] != "allow":
            return _blocked(result["reasons"])
        return {"mode": "delegate", "request": request, "selected": result["selected"]}

    @_protect_task
    def enter(
        self,
        *,
        mode=DEFAULT_MODE,
        explicit=False,
        item=None,
        main_agent=False,
        session=None,
        replay=None,
        delegation=None,
        submit=None,
    ):
        """Pick at most one item. submit must enqueue and return without waiting."""
        if (
            main_agent is not True
            or type(explicit) is not bool
            or mode not in ("manual", "suggest", "delegate")
        ):
            return {"status": "skipped"}
        if not explicit and mode == "manual":
            return {"status": "skipped"}
        if not item:
            rows = self._outstanding()
            if not rows:
                return {"status": "idle"}
            if explicit or mode == "suggest" or not delegation:
                return {"status": "suggest", "items": rows}
            item = next((r["id"] for r in rows if r["status"] == "pending"), None)
            if not item:
                return {
                    "status": "suggest"
                    if any(r["status"] == "review" for r in rows)
                    else "busy",
                    "items": rows,
                }
        if not explicit and mode != "delegate":
            return {"status": "suggest", "items": self._outstanding()}
        row, revision = self._read(item)
        if row["status"] != "pending":
            return {
                "status": "busy" if row["status"] == "claimed" else row["status"],
                "id": item,
            }
        if not _text(session) or not callable(replay):
            return _blocked("missing owner or replay check")
        try:
            verified = replay(row["source_ref"], list(row["evidence_refs"]))
        except Exception:
            return _blocked("replay check unavailable")
        if (
            not isinstance(verified, dict)
            or verified.get("verified") is not True
            or any(verified.get(key) != row[key] for key in ("snapshot", "environment"))
        ):
            return _blocked("unverified evidence or changed environment")

        operation = "rsi-" + uuid4().hex
        claim = {"operation_id": operation, "owner": session, "mode": "manual"}
        if not explicit:
            dispatch = self._prepare_dispatch(operation, row, delegation, submit)
            if dispatch.get("status") == "blocked":
                return dispatch
            claim.update(dispatch)
        saved = self._save({**row, "status": "claimed", "claim": claim}, revision)
        if saved["status"] != "claimed":
            return saved
        owned = {**saved, "operation_id": operation}
        observation = {key: row[key] for key in SOURCE_FIELDS}
        if explicit:
            return {**owned, "observation": observation}
        return self._dispatch(owned, claim, observation, submit)

    def _dispatch(self, owned, claim, observation, submit):
        request = claim["request"]
        if submit is None:
            return {
                **owned,
                "status": "dispatch_ready",
                "request": request,
                "selected": claim["selected"],
                "observation": observation,
            }
        try:
            receipt = submit(request, claim["selected"], observation)
        except Exception:
            return {**owned, "status": "unconfirmed"}
        if not _text(receipt):
            return {**owned, "status": "unconfirmed"}
        saved = self.acknowledge(
            owned["id"], owned["operation_id"], session=claim["owner"], receipt=receipt
        )
        return {
            **owned,
            "status": "submitted" if saved["status"] == "claimed" else "unconfirmed",
            "receipt": receipt,
        }

    @_protect_task
    def acknowledge(self, item, operation_id, *, session, receipt):
        """Bind the host's job handle to the running operation before leaving the turn."""
        row, revision = self._read(item)
        claim = row.get("claim", {})
        if (
            claim.get("owner") != session
            or claim.get("operation_id") != operation_id
            or claim.get("mode") != "delegate"
            or not _text(receipt)
            or claim.get("receipt", receipt) != receipt
        ):
            return _blocked("unmatched receipt")
        claim["receipt"] = receipt
        return self._save(row, revision)

    @_protect_task
    def finish(
        self,
        item,
        operation_id,
        *,
        session,
        outcome,
        evidence_ref,
        reply=None,
        recovery_authorized=False,
        reconcile=None,
    ):
        """Release only after confirmed terminal effects. Reconcile before retrying."""
        row, revision = self._read(item)
        claim = row.get("claim", {})
        if row["status"] != "claimed" or claim.get("operation_id") != operation_id:
            return _blocked("stale claim")
        if not _text(session):
            return _blocked("missing session")
        if not _text(evidence_ref) or outcome not in ("pending", "rejected", "review"):
            return _blocked("missing disposition or evidence")
        row.pop("recovery_ref", None)
        missing_receipt = claim["mode"] == "delegate" and not claim.get("receipt")
        if session != claim["owner"] or missing_receipt:
            if recovery_authorized is not True:
                return _blocked("recovery not authorized")
            if not callable(reconcile):
                return _blocked("independent recovery check required")
            try:
                check = reconcile(operation_id)
            except Exception:
                return _blocked("recovery check unavailable")
            if (
                not isinstance(check, dict)
                or check.get("operation_id") != operation_id
                or check.get("stopped") is not True
                or not _text(check.get("evidence_ref"))
            ):
                return _blocked("unconfirmed recovery")
            if claim["mode"] == "delegate":
                if reply is not None and reply != check.get("reply"):
                    return _blocked("conflicting recovery evidence")
                reply = check.get("reply")
            row["recovery_ref"] = check["evidence_ref"]
        row.pop("worker_result", None)
        if claim["mode"] == "delegate":
            if (
                not isinstance(reply, dict)
                or reply.get("operation_id") != operation_id
                or not _text(reply.get("receipt"))
                or (not missing_receipt and claim["receipt"] != reply["receipt"])
            ):
                return _blocked("reconcile dispatch")
            effect = DISPATCH["record_reply"](
                claim["request"], claim["selected"], reply
            )
            if effect["status"] not in ("completed", "cancelled", "not_sent", "failed"):
                return _blocked("reconcile dispatch")
            if outcome == "pending" and effect["status"] == "completed":
                return _blocked("completed work requires a disposition")
            if outcome == "review" and (
                effect["status"] != "completed"
                or effect["differs"]
                or "unknown" in effect["effective"].values()
            ):
                return _blocked("unverified worker result")
            row["worker_result"] = {
                key: effect[key]
                for key in (
                    "operation_id",
                    "requested",
                    "effective",
                    "differs",
                    "status",
                )
            }
            row["worker_result"]["receipt"] = reply["receipt"]
        del row["claim"]
        row.update(status=outcome, last_operation=operation_id, result_ref=evidence_ref)
        return self._save(row, revision)

    @_protect_task
    def review(self, item, *, result_ref, decision, user_ref):
        """Record a human disposition. This grants no apply or publication rights."""
        row, revision = self._read(item)
        if (
            row["status"] != "review"
            or result_ref != row["result_ref"]
            or decision not in ("approved", "rejected")
            or not _text(user_ref)
        ):
            return _blocked("unmatched human decision")
        row.update(status=decision, user_ref=user_ref)
        return self._save(row, revision)
