"""Run a credential-free filesystem preflight. Never run a model or project code."""

import json
import base64
import hashlib
import shlex
from pathlib import Path
from uuid import uuid4

from tools.verification.images import build_image, docker

ROOT = Path(__file__).parent
HOSTS = {"claude": ".claude", "codex": ".agents"}
SCOPES = ("E0", "E1", "E2", "E3")
FAULTS = ("none", "home", "parent", "project")


def expected_files(host: str, scope: str) -> set[str]:
    if scope not in SCOPES:
        raise ValueError(scope)
    suffix = f"{HOSTS[host]}/skills/probe/SKILL.md"
    paths = set()
    if scope in ("E1", "E3"):
        paths.add(f"/home/agent/{suffix}")
    if scope in ("E2", "E3"):
        paths.add(f"/work/project/{suffix}")
    return paths


def trial(
    image: str,
    host: str,
    scope: str,
    fault: str = "none",
    *,
    files: dict[str, bytes] | None = None,
) -> dict:
    expected = expected_files(host, scope)
    script = (ROOT / "probe.sh").read_text()
    if files is not None:
        script = script.replace('case "$2" in', "case E0 in")
        commands = []
        expected = set()
        for name, data in files.items():
            path = Path(name)
            if (
                not name.startswith(("/home/agent/", "/work/project/"))
                or ".." in path.parts
                or "\n" in name
            ):
                raise ValueError("invalid target")
            encoded = base64.b64encode(data).decode()
            commands.append(f"mkdir -p {shlex.quote(str(path.parent))}")
            commands.append(f"printf %s '{encoded}' | base64 -d > {shlex.quote(name)}")
            expected.add(f"{hashlib.sha256(data).hexdigest()}  {name}")
        script = (
            script.split("# Return paths")[0]
            + "\n".join(commands)
            + '\nfind "$HOME" /work -type f -exec sha256sum {} +\n'
        )
    if fault not in FAULTS:
        raise ValueError(fault)
    name = "samsara-check-" + uuid4().hex
    mount = "rw,noexec,nosuid,nodev,uid=10001,gid=10001,mode=0700,size=8m"
    container = docker(
        "create",
        "--name",
        name,
        "--pull=never",
        "--network=none",
        "--read-only",
        "--cap-drop=ALL",
        "--security-opt=no-new-privileges",
        "--user=10001:10001",
        "--pids-limit=64",
        "--memory=128m",
        "--tmpfs",
        "/home/agent:" + mount,
        "--tmpfs",
        "/work:" + mount,
        "-i",
        image,
        "sh",
        "-s",
        "--",
        host,
        scope,
        fault,
    )
    try:
        output = docker("start", "-ai", container, stdin=script)
        state = json.loads(docker("inspect", "--format", "{{json .State}}", container))
        if state["Status"] != "exited" or state["ExitCode"] != 0:
            raise RuntimeError(f"probe did not complete: {container}")
        observed = set(output.splitlines())
        return {
            "host": host,
            "scope": scope,
            "fault": fault,
            "image": image,
            "container": container,
            "unexpected": sorted(observed - expected),
            "missing": sorted(expected - observed),
            "filesystem": "pass" if observed == expected else "fail",
            "native_behavior": "not_run",
        }
    finally:
        docker("rm", "-f", container)


def smoke() -> list[dict]:
    image = build_image()
    results = []
    for host in HOSTS:
        for scope in SCOPES:
            results.append(trial(image, host, scope))
        for fault in FAULTS[1:]:
            results.append(trial(image, host, "E0", fault))
        results.append(trial(image, host, "E0"))
    return results


if __name__ == "__main__":
    results = smoke()
    print(json.dumps(results, indent=2))
    if any((r["fault"] == "none") != (r["filesystem"] == "pass") for r in results):
        raise SystemExit(1)
