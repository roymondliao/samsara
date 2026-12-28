"""Retention selection policy for the T17 capacity transaction (T18).

select_removals(inventory, required_bytes, protected) -> [(relpath, reason), ...]

Pure function: no I/O, no lock, no deletion. T17 calls it under its lock with
one snapshot, then re-verifies and deletes each entry and recounts.

Only rows that T17 enriched with trusted metadata and that are completed,
exclusive, owned, versioned, non-temp and not protected are eligible. Order:
oldest completed_at first, ties broken by owner and path. If the eligible set cannot
cover required_bytes, nothing is selected (no pointless partial deletion; T17
then returns no_space). Anything unclear stays protected.
"""

from __future__ import annotations

from pathlib import PurePosixPath
from collections.abc import Iterable, Mapping


def _int(value) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def skip_reason(row: Mapping, protected: Iterable[str]) -> str | None:
    """Why a row is not eligible, or None if it may be removed."""
    path = row.get("path")
    if not isinstance(path, str) or not path:
        return "no path"
    rel = PurePosixPath(path)
    if (
        rel.is_absolute()
        or not rel.name
        or rel.as_posix() != path
        or ".." in rel.parts
        or "\\" in path
        or rel.name == ".quota.lock"
        or rel.name.startswith(".quota-tmp-")
    ):
        return "unsafe path"
    if path in protected:
        return "protected"
    if row.get("temp") is not False:
        return "temp or unknown temp state"
    if not _int(row.get("bytes")) or row["bytes"] <= 0:
        return "unknown size"
    if row.get("completed") is not True:
        return "not completed"
    if row.get("exclusive") is not True:
        return "shared or unknown ownership"
    if not isinstance(row.get("owner"), str) or not row["owner"]:
        return "no owner"
    if not isinstance(row.get("version"), str) or not row["version"]:
        return "no version"
    if not _int(row.get("completed_at")):
        return "no completed_at"
    return None


def explain(inventory, required_bytes, protected) -> dict:
    """Decision evidence: selected plan, skipped rows with reasons, coverage."""
    protected = frozenset(protected or ())
    skipped, eligible = [], []
    for row in inventory or ():
        why = skip_reason(row, protected)
        if why is None:
            eligible.append(row)
        else:
            skipped.append((row.get("path"), why))
    eligible.sort(key=lambda r: (r["completed_at"], r["owner"], r["path"]))
    need = required_bytes if _int(required_bytes) else 0
    plan, freed = [], 0
    for row in eligible:
        if freed >= need:
            break
        plan.append(
            (
                row["path"],
                f"oldest completed exclusive (completed_at={row['completed_at']},"
                f" owner={row['owner']}, bytes={row['bytes']})",
            )
        )
        freed += row["bytes"]
    covered = freed >= need
    return {
        "plan": plan if covered and need > 0 else [],
        "freeable": sum(r["bytes"] for r in eligible),
        "required": need,
        "covered": covered,
        "skipped": skipped,
    }


def select_removals(inventory, required_bytes, protected) -> list[tuple[str, str]]:
    return explain(inventory, required_bytes, protected)["plan"]
