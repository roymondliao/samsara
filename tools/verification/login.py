"""Subscription preflight for real-host trials. Verifier side only.

The verifier never starts OAuth, never reads credentials and only runs Docker on explicit interactive login.
A human starts the Login Container and confirms in a
local interactive terminal. Real model invocation stays disabled: this module
has no invoke wiring of its own, and `run_round` only calls an injected
`invoke` after every check passes.
"""

import json
import os
import re
import sys
import subprocess
import tempfile
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

HOSTS = {"claude": ["claude", "auth", "login"], "codex": ["codex", "login"]}
CHECKS = ("clean_restart", "subscription_source", "isolation", "no_api_fallback")
LOG_KEYS = (
    "round",
    "host",
    "profile",
    "generation",
    "confirmed_at",
    "state",
    "reason",
    "phase",
    "behavior",
    "model_requests",
    "execution",
    "cleaned",
)
SECRET = re.compile(r"@|https?://|token|secret|bearer|sk-|code=", re.IGNORECASE)
PROFILE = re.compile(r"^[a-z0-9-]{1,32}$")


class Store:
    """Confirmation records only, outside the project, 0700/0600."""

    def __init__(self, root: Path, project_root: Path):
        root, project_root = root.resolve(), project_root.resolve()
        if root.is_relative_to(project_root):
            raise ValueError("store must be outside the project")
        self.root = root / "samsara-login"

    def _path(self, host: str, profile: str) -> Path:
        if host not in HOSTS or not PROFILE.match(profile):
            raise ValueError("unknown host or non-anonymous profile id")
        path = self.root / host / f"{profile}.json"
        if path.resolve() != path:
            raise ValueError("linked login path")
        return path

    def read(self, host: str, profile: str) -> dict | None:
        path = self._path(host, profile)
        return json.loads(path.read_text()) if path.exists() else None

    def write(self, host: str, profile: str, record: dict) -> None:
        path = self._path(host, profile)
        path.parent.mkdir(parents=True, mode=0o700, exist_ok=True)
        os.chmod(self.root, 0o700)
        os.chmod(path.parent, 0o700)
        with tempfile.NamedTemporaryFile(mode="w", dir=path.parent, delete=False) as f:
            json.dump(record, f)
        os.replace(f.name, path)

    def remove(self, host: str, profile: str) -> None:
        self._path(host, profile).unlink(missing_ok=True)


def volume(host, profile, generation):
    if (
        host not in HOSTS
        or not PROFILE.fullmatch(profile)
        or not re.fullmatch("[a-f0-9]{32}", generation)
    ):
        raise ValueError("invalid profile generation")
    return f"samsara-auth-{host}-{profile}-{generation}"


def login_container_argv(host, profile, image, generation, *, verify=False):
    if not re.fullmatch(r"[a-z0-9][a-z0-9._:/-]*@sha256:[0-9a-f]{64}", image):
        raise ValueError("image must be pinned by digest")
    name = volume(host, profile, generation)
    cmd = HOSTS[host]
    if verify:
        cmd = (
            ["claude", "auth", "status"]
            if host == "claude"
            else ["codex", "login", "status"]
        )
    config = "CLAUDE_CONFIG_DIR" if host == "claude" else "CODEX_HOME"
    return [
        "docker",
        "run",
        "--rm",
        "-it",
        "--pull=never",
        "--log-driver=none",
        "--read-only",
        "--cap-drop=ALL",
        "--security-opt=no-new-privileges",
        "--user=10001:10001",
        "--tmpfs",
        "/tmp",
        "--tmpfs",
        "/home/agent:uid=10001,gid=10001,mode=0700",
        "-e",
        "HOME=/home/agent",
        "-e",
        config + "=/auth",
        "-e",
        "ANTHROPIC_API_KEY=",
        "-e",
        "OPENAI_API_KEY=",
        "-e",
        "ANTHROPIC_AUTH_TOKEN=",
        "-v",
        name + ":/auth",
        "--entrypoint",
        cmd[0],
        image,
        *cmd[1:],
    ]


def begin_login(store: Store, host: str, profile: str) -> str:
    """Each new login gets a new generation; any previous confirmation is dropped."""
    generation = uuid4().hex
    store.write(
        host,
        profile,
        {
            "host": host,
            "profile": profile,
            "generation": generation,
            "confirmed_at": None,
            "checks": {},
        },
    )
    return generation


def confirm(store: Store, host: str, profile: str, generation: str, terminal) -> str:
    """Only a local interactive terminal can confirm. Cancel or timeout discards."""
    record = store.read(host, profile)
    if not record or record["generation"] != generation or record["confirmed_at"]:
        return "login_required"
    if not terminal.isatty():
        return "awaiting_user_confirmation"
    try:
        answer = terminal.prompt(
            f"{host}/{profile}: account, org and plan verified in the login container? [yes/no] "
        )
    except TimeoutError, EOFError, KeyboardInterrupt:
        answer = None
    if answer != "yes":
        store.remove(host, profile)
        return "login_required"
    record["confirmed_at"] = datetime.now(UTC).isoformat(timespec="seconds")
    store.write(host, profile, record)
    return "preflight_pending"


def record_checks(
    store: Store, host: str, profile: str, generation: str, checks: dict
) -> None:
    record = store.read(host, profile)
    if not record or record["generation"] != generation or not record["confirmed_at"]:
        raise ValueError("no confirmed login for this generation")
    record["checks"] = {k: checks.get(k) is True for k in CHECKS}
    store.write(host, profile, record)


def status(store: Store, host: str, profile: str, probe: dict) -> tuple[str, str]:
    """Recomputed every round from a fresh native probe; never from a prior `ready`."""
    record = store.read(host, profile)
    if not record:
        return "login_required", "first_login"
    if probe.get("host") != host or probe.get("profile") != profile:
        return "login_required", "other_host_or_profile"
    if (
        record.get("host") != host
        or record.get("profile") != profile
        or record.get("revoked")
    ):
        return "login_required", "invalid_record"
    if probe.get("generation") != record["generation"]:
        return "login_required", "generation_changed"

    def invalidate(reason):
        store.write(
            host,
            profile,
            {**record, "confirmed_at": None, "revoked": True, "checks": {}},
        )
        return "login_required", reason

    if probe.get("logged_in") is not True:
        return invalidate("logged_out_or_revoked")
    if probe.get("same_identity") is not True:
        reason = "renewal_unverified" if probe.get("renewed") else "account_changed"
        return invalidate(reason)
    if probe.get("expired") is not False and probe.get("renewed") is not True:
        return invalidate("expired")
    if not record["confirmed_at"]:
        return "awaiting_user_confirmation", "not_confirmed"
    if probe.get("billing") != "subscription" or any(
        probe.get(k) is not True for k in CHECKS
    ):
        return "preflight_pending", "live_checks_missing"
    checks = record.get("checks") or {}
    if not checks.get("no_api_fallback", False) and "no_api_fallback" in checks:
        return "preflight_pending", "api_fallback"
    missing = [k for k in CHECKS if checks.get(k) is not True]
    if missing:
        return "preflight_pending", "unverified:" + ",".join(missing)
    return "ready", "ok"


def redact(event: dict) -> dict:
    out = {}
    for key in LOG_KEYS:
        if key not in event:
            continue
        value = event[key]
        if isinstance(value, str) and SECRET.search(value):
            value = "[redacted]"
        if isinstance(value, list):
            value = ["[redacted]" if SECRET.search(str(v)) else v for v in value]
        out[key] = value
    return out


def run_round(
    store, host, profile, probe, authorization, budget, invoke, cleanup, log
) -> dict:
    """One trial round. Blocked rounds make zero model requests."""
    round_id = uuid4().hex[:12]
    state, reason = status(store, host, profile, probe)
    record = store.read(host, profile) or {}
    if state == "ready" and (authorization or {}).get("trial_approved") is not True:
        state, reason = "ready", "no_trial_authorization"
    elif state == "ready" and not (type(budget) is int and budget > 0):
        state, reason = "ready", "no_budget"
    event = {
        "round": round_id,
        "host": host,
        "profile": profile,
        "generation": record.get("generation"),
        "confirmed_at": record.get("confirmed_at"),
        "state": state,
        "reason": reason,
        "model_requests": 0,
        "cleaned": [],
    }
    if reason != "ok":
        event.update(phase="blocked", behavior="unknown", execution="not_run")
    else:
        event.update(
            phase="invoked",
            behavior="unknown",
            execution="completed",
            model_requests=None,
        )
        try:
            event["model_requests"] = invoke(round_id).get("requests")
        except TimeoutError:
            event["execution"] = "timeout"
        except KeyboardInterrupt, InterruptedError:
            event["execution"] = "interrupted"
        finally:
            prefix = f"samsara-trial-{round_id}"
            cleaned = list(cleanup(round_id))
            event["cleaned"] = [v for v in cleaned if v == prefix + "-container"]
            if not cleaned or any(not c.startswith(prefix + "-") for c in cleaned):
                event["reason"] = "cleanup_out_of_scope"
    log(redact(event))
    return redact(event)


class _Tty:
    def isatty(self) -> bool:
        return sys.stdin.isatty() and sys.stdout.isatty()

    def prompt(self, text: str) -> str:
        return input(text).strip()


def main(argv: list[str]) -> int:
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("login", "remove"))
    parser.add_argument("host", choices=HOSTS)
    parser.add_argument("profile")
    parser.add_argument("--image", default="")
    args = parser.parse_args(argv)
    tty = _Tty()
    if not tty.isatty() or os.environ.get("CI"):
        parser.error("human terminal required")
    host, profile = args.host, args.profile
    store = Store(Path.home() / ".local/state", Path(__file__).resolve().parents[2])
    current = store.read(host, profile)

    def discard(gen):
        subprocess.run(
            ["docker", "volume", "rm", volume(host, profile, gen)], check=True
        )
        store.remove(host, profile)

    if args.action == "remove":
        if (
            current
            and tty.prompt(
                "Remove this test profile and its isolated Docker volume? [yes/no] "
            )
            == "yes"
        ):
            discard(current["generation"])
        return 0
    if current:
        parser.error("remove the existing profile before re-enrolling")
    if tty.prompt(f"Start {host} OAuth for test profile {profile}? [yes/no] ") != "yes":
        return 1
    image = args.image
    generation = uuid4().hex
    commands = [
        login_container_argv(host, profile, image, generation, verify=verify)
        for verify in (False, True)
    ]
    name = volume(host, profile, generation)
    subprocess.run(
        ["docker", "volume", "create", name], check=True, stdout=subprocess.DEVNULL
    )
    accepted = False
    try:
        record = {
            "host": host,
            "profile": profile,
            "generation": generation,
            "confirmed_at": None,
            "checks": {},
        }
        store.write(host, profile, record)
        for command in commands:
            subprocess.run(command, check=True)
        accepted = confirm(store, host, profile, generation, tty) == "preflight_pending"
        if accepted:
            print("preflight_pending")
        return 0 if accepted else 1
    finally:
        if not accepted:
            discard(generation)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
