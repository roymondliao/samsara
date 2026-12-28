"""Single owner of the logs-root capacity check and write (T17).

commit_write(root, request, cleanup=None) -> dict

request keys:
  operation_id      non-empty str
  target            path relative to root
  expected_version  sha256 hex of current target, or None if it must not exist
  content           bytes to write
  additional_peak   worst-case bytes added on top of current usage (>= len(content))

Result: {"status": written|no_space|conflict|io_error, "reason", "used_before",
         "used_after", "need", "removed", "version"}; unknown fields stay None.

cleanup (T18 policy) is called as cleanup(inventory, required_bytes, protected)
under the lock with one snapshot; it only returns [(relpath, reason), ...].
T17 re-verifies and deletes. Stdlib only; one cross-process lock per root.
"""

from __future__ import annotations

import fcntl
import hashlib
import os
import re
import stat
import time
import tempfile
from pathlib import Path, PurePosixPath

LIMIT = 100_000_000
LOCK_NAME = ".quota.lock"
TMP_PREFIX = ".quota-tmp-"
CHUNK = 1 << 16
LOCK_TIMEOUT = 10.0


class Unmeasurable(Exception):
    pass


def _result(status, reason, **kw):
    out = {
        "status": status,
        "reason": reason,
        "used_before": None,
        "used_after": None,
        "need": None,
        "removed": [],
        "version": None,
    }
    out.update(kw)
    return out


def _sha(path: Path):
    try:
        h = hashlib.sha256()
        with open(path, "rb") as f:
            for block in iter(lambda: f.read(CHUNK), b""):
                h.update(block)
        return h.hexdigest()
    except FileNotFoundError:
        return None


def _raise(error):
    raise error


def snapshot(root) -> list[dict]:
    """All regular files under root (incl. lock, temp, attachments) with bytes.

    Symlinks or special files make the root unmeasurable (never followed).
    """
    root = Path(root)
    items = []
    for dirpath, dirnames, filenames in os.walk(
        root, followlinks=False, onerror=_raise
    ):
        for name in list(dirnames) + filenames:
            p = Path(dirpath) / name
            st = os.lstat(p)
            rel = p.relative_to(root).as_posix()
            if stat.S_ISLNK(st.st_mode):
                raise Unmeasurable(f"symlink: {rel}")
            if stat.S_ISDIR(st.st_mode):
                continue
            if not stat.S_ISREG(st.st_mode) or st.st_nlink != 1:
                raise Unmeasurable(f"special file: {rel}")
            items.append(
                {
                    "path": rel,
                    "bytes": st.st_size,
                    "temp": name.startswith(TMP_PREFIX),
                    "identity": (st.st_dev, st.st_ino, st.st_mtime_ns),
                }
            )
    return sorted(items, key=lambda i: i["path"])


def usage(root) -> int:
    return sum(i["bytes"] for i in snapshot(root))


def _check_root(root, *, observation=False) -> Path | str:
    root = Path(root)
    if not root.is_absolute():
        return "root must be absolute"
    if root.is_symlink() or not root.is_dir():
        return "root missing, not a directory, or a symlink"
    home = Path.home().resolve()
    if root.resolve() != root or root == Path("/"):
        return "canonical non-root directory required"
    if root.is_relative_to(home) and not (
        observation and root == home / ".samsara/logs"
    ):
        return "refusing to use home or / as logs root"
    return root


def _check_target(root: Path, target) -> Path | str:
    if not isinstance(target, str) or not target:
        return "target must be a non-empty relative path"
    rel = PurePosixPath(target)
    if (
        not rel.name
        or rel.as_posix() != target
        or rel.is_absolute()
        or any(p in ("", ".", "..") for p in rel.parts)
    ):
        return "target escapes root"
    if rel.name == LOCK_NAME or rel.name.startswith(TMP_PREFIX):
        return "target name reserved"
    cur = root
    for part in rel.parts[:-1]:
        cur = cur / part
        if cur.is_symlink() or (cur.exists() and not cur.is_dir()):
            return f"unsafe parent: {cur.relative_to(root).as_posix()}"
    full = root.joinpath(*rel.parts)
    if full.is_symlink() or (full.exists() and not full.is_file()):
        return "target is not a regular file"
    return full


def _acquire(root: Path, timeout: float):
    fd = os.open(root / LOCK_NAME, os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW, 0o600)
    deadline = time.monotonic() + timeout
    while True:
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            return fd
        except BlockingIOError:
            if time.monotonic() >= deadline:
                os.close(fd)
                return None
            time.sleep(0.005)
        except OSError:
            os.close(fd)
            raise


def _write_chunk(f, data: bytes) -> None:
    """Controlled write step; tests may wrap it to observe disk independently."""
    f.write(data)
    f.flush()


def _run_cleanup(root, cleanup, items, need, protected, metadata):
    for item in items:
        info = metadata.get(item["path"], {})
        if (
            item["temp"]
            or info.get("completed") is not True
            or info.get("exclusive") is not True
            or not info.get("owner")
            or info.get("version") != _sha(root / item["path"])
        ):
            protected.add(item["path"])
            continue
        for key in ("completed", "exclusive", "owner", "completed_at", "version"):
            item[key] = info.get(key)
    removed = []
    by_path = {i["path"]: i for i in items}
    plan = cleanup([dict(i) for i in items], need, frozenset(protected)) or []
    for entry in plan:
        rel = entry[0] if isinstance(entry, (tuple, list)) else entry
        item = by_path.get(rel)
        if item is None or rel in protected or item["temp"]:
            continue  # not from this snapshot or protected: skip
        p = root / rel
        try:
            st = os.lstat(p)
        except FileNotFoundError:
            continue
        if (
            not stat.S_ISREG(st.st_mode)
            or st.st_nlink != 1
            or st.st_size != item["bytes"]
            or (st.st_dev, st.st_ino, st.st_mtime_ns) != item["identity"]
            or isinstance(_check_target(root, rel), str)
            or _sha(p) != item["version"]
        ):
            continue  # changed since snapshot: keep
        try:
            os.unlink(p)
        except OSError:
            continue
        removed.append(rel)
        need -= item["bytes"]
        if need <= 0:
            break
    return removed


def commit_write(root, request, cleanup=None, *, lock_timeout=LOCK_TIMEOUT):
    """A startup request performs only the locked capacity check and optional cleanup."""
    if not isinstance(request, dict):
        return _result("io_error", "invalid request")
    try:
        return _commit(root, request, cleanup, lock_timeout)
    except (OSError, Unmeasurable, ValueError, TypeError) as error:
        return _result("io_error", str(error))


def _commit(root, request, cleanup, lock_timeout):
    startup = request.get("startup") is True
    target = request.get("target")
    observation = (
        not startup
        and isinstance(target, str)
        and bool(
            re.fullmatch(
                r"rsi/observations/[a-f0-9]{64}/obs-[a-f0-9]{64}\.json",
                target,
            )
        )
    )
    r = _check_root(root, observation=observation)
    if isinstance(r, str):
        return _result("io_error", r)
    root = r
    req = (
        {"operation_id": "startup", "content": b"", "additional_peak": 0}
        if startup
        else request
    )
    op = req.get("operation_id")
    content = req.get("content")
    peak = req.get("additional_peak")
    if not isinstance(op, str) or not op:
        return _result("io_error", "operation_id required")
    if not isinstance(content, (bytes, bytearray)):
        return _result("io_error", "content must be bytes (no unbounded stream)")
    if not isinstance(peak, int) or isinstance(peak, bool) or peak < len(content):
        return _result("io_error", "additional_peak must be int >= len(content)")
    full = None if startup else _check_target(root, req.get("target"))
    if isinstance(full, str):
        return _result("io_error", full)
    content = bytes(content)
    new_version = hashlib.sha256(content).hexdigest()

    fd = _acquire(root, lock_timeout)
    if fd is None:
        return _result("conflict", "lock unavailable")
    tmp = None
    try:
        try:
            items = snapshot(root)  # re-read under lock; never trust pre-lock view
        except (Unmeasurable, OSError) as e:
            return _result("io_error", f"unmeasurable: {e}")
        used = sum(i["bytes"] for i in items)
        current = None if full is None else _sha(full)
        if current == new_version:  # retry of an already-applied write
            return _result(
                "written",
                "already applied",
                used_before=used,
                used_after=used,
                need=0,
                version=current,
            )
        if current != req.get("expected_version"):
            return _result(
                "conflict", "version mismatch", used_before=used, version=current
            )
        need = max(0, used + peak - LIMIT)
        removed = []
        if need and cleanup is not None and not observation:
            protected = {LOCK_NAME, *request.get("protected", ())}
            if full is not None:
                protected.add(full.relative_to(root).as_posix())
            removed = _run_cleanup(
                root, cleanup, items, need, protected, request.get("metadata", {})
            )
            try:
                used = usage(root)
            except (Unmeasurable, OSError) as e:
                return _result("io_error", f"unmeasurable: {e}", removed=removed)
            need = max(0, used + peak - LIMIT)
        if need:
            return _result(
                "no_space",
                f"need {need} more bytes",
                used_before=used,
                used_after=used,
                need=need,
                removed=removed,
                version=current,
            )
        if full is None:
            return _result(
                "ready", "startup check", used_after=used, need=0, removed=removed
            )
        full.parent.mkdir(parents=True, exist_ok=True)
        budget = peak
        try:
            with tempfile.NamedTemporaryFile(
                dir=full.parent, prefix=TMP_PREFIX, delete=False
            ) as f:
                tmp = Path(f.name)
                for i in range(0, len(content), CHUNK):
                    part = content[i : i + CHUNK]
                    if len(part) > budget:
                        raise OSError("write exceeds reserved peak")
                    budget -= len(part)
                    _write_chunk(f, part)
                os.fsync(f.fileno())
            os.replace(tmp, full)
            tmp = None
            dir_fd = os.open(full.parent, os.O_RDONLY)
            try:
                os.fsync(dir_fd)
            finally:
                os.close(dir_fd)
        except OSError as e:
            return _result(
                "io_error",
                f"write failed: {e}",
                used_before=used,
                removed=removed,
                version=current,
            )
        after_version = _sha(full)
        try:
            after = usage(root)
        except Unmeasurable, OSError:
            after = None
        if after_version != new_version or after is None or after > LIMIT:
            return _result(
                "io_error",
                "post-write verification failed",
                used_before=used,
                used_after=after,
                removed=removed,
                version=after_version,
            )
        return _result(
            "written",
            "ok",
            used_before=used,
            used_after=after,
            need=0,
            removed=removed,
            version=after_version,
        )
    finally:
        if tmp is not None:
            try:
                os.unlink(tmp)
            except OSError:
                pass
        fcntl.flock(fd, fcntl.LOCK_UN)
        os.close(fd)
