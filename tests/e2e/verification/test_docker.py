import os

import pytest

from tools.verification.images import build_image, docker
from pathlib import Path
import subprocess

from tools.verification import sandbox
from tools.verification.sandbox import smoke
from tools.verification.release import stage, trial_files

ROOT = Path(__file__).resolve().parents[3]


pytestmark = pytest.mark.skipif(
    os.getenv("SAMSARA_DOCKER_TEST") != "1", reason="opt-in Docker smoke"
)


def test_fresh_container_and_deliberate_contamination() -> None:
    trials = smoke()
    image = build_image()
    assert {r["image"] for r in trials} == {image}
    assert (
        docker("image", "inspect", "--format", "{{.Config.User}}", image)
        == "10001:10001"
    )
    assert len({r["container"] for r in trials}) == len(trials) == 16
    faults = {
        "home": ["/home/agent/.samsara/memory/profile.jsonl"],
        "parent": ["/work/AGENTS.md"],
        "project": ["/work/project/.mcp.json"],
        "none": [],
    }
    for row in trials:
        assert row["native_behavior"] == "not_run"
        assert row["missing"] == []
        assert row["unexpected"] == faults[row["fault"]]
        assert row["filesystem"] == ("pass" if row["fault"] == "none" else "fail")


def test_release_files_match_in_every_install_scope(tmp_path):
    a, b = tmp_path / "a", tmp_path / "b"
    for dest in (a, b):
        stage(
            ROOT / "skills",
            "local",
            {"observations.json": ROOT / "tests/fixtures/observations.json"},
            dest,
        )
    with (b / "release/samsara/SKILL.md").open("a") as f:
        f.write("\nTest B\n")
    image = build_image()
    for host in sandbox.HOSTS:
        for scope in sandbox.SCOPES:
            files = trial_files(a, host, scope, b)
            result = sandbox.trial(image, host, scope, files=files)
            assert result["filesystem"] == "pass", result


def test_native_plugin_lifecycles_and_uninstalled_controls():
    image = build_image()
    result = subprocess.run(
        ["sh", "tools/verification/packages.sh"],
        cwd=ROOT,
        text=True,
        stdout=subprocess.PIPE,
        check=True,
    )
    assert f"Verification image {image}" in result.stdout.splitlines()
    for host in sandbox.HOSTS:
        assert f"{host} matched inputs" in result.stdout.splitlines()


def test_claim_survives_owner_exit_and_rejects_late_completion(tmp_path):
    """The first owner's late result cannot release the second owner's claim."""
    stage(ROOT / "skills", "local", {}, tmp_path)
    driver = tmp_path / "entry.py"
    driver.write_text("""
import runpy, sys
from pathlib import Path
Inbox = runpy.run_path("/work/release/samsara/scripts/rsi/workflow.py")["Inbox"]
box = Inbox(Path.home() / ".samsara/logs", "service")
step = sys.argv[1]
old_id = Path("/work/first-operation")
if step == "claim":
    source = dict(kind="method_defect", source_ref="source-1",
                  observation="missed peak", evidence_refs=["trace-1"])
    box.capture(source, snapshot="base", environment="image", authorized=True)

def replay(source, refs):
    return dict(verified=True, snapshot="base", environment="image")

def check(operation):
    return dict(operation_id=operation, stopped=True, evidence_ref="stop-1")

item = box.enter(main_agent=True)["items"][0]["id"]
def claim(owner):
    return box.enter(main_agent=True, explicit=True, session=owner, item=item, replay=replay)

if step == "claim":
    result = claim("first")
    old_id.write_text(result["operation_id"])
elif step == "compete":
    result = claim("second")
elif step in ("unauthorized", "recover"):
    result = box.finish(item, old_id.read_text(), session="second", outcome="pending",
                        evidence_ref="retry", recovery_authorized=step == "recover",
                        reconcile=check)
elif step == "reclaim":
    result = claim("second")
    assert result["operation_id"] != old_id.read_text()
elif step == "late":
    result = box.finish(item, old_id.read_text(), session="first", outcome="review",
                        evidence_ref="late-result")
    assert box.inspect(item)["claim"]["owner"] == "second"
print(step, result["status"])
""")
    archive = subprocess.check_output(
        ["tar", "-cf", "-", "release", "entry.py"], cwd=tmp_path
    )
    result = subprocess.run(
        [
            "docker",
            "run",
            "--rm",
            "--pull=never",
            "-i",
            "--network=none",
            "--read-only",
            "--cap-drop=ALL",
            "--security-opt=no-new-privileges",
            "--tmpfs",
            "/tmp",
            "--tmpfs",
            "/work:uid=10001,gid=10001,mode=0700",
            "--tmpfs",
            "/home/agent:uid=10001,gid=10001,mode=0700",
            build_image(),
            "bash",
            "-ec",
            """tar -xf -
        cd /opt/checks
        source .venv/bin/activate
        for step in claim compete unauthorized recover reclaim late; do
            uv run --no-sync --offline /work/entry.py "$step"
        done""",
        ],
        input=archive,
        stdout=subprocess.PIPE,
        check=True,
        timeout=40,
    )
    assert result.stdout.splitlines() == [
        b"claim claimed",
        b"compete busy",
        b"unauthorized blocked",
        b"recover pending",
        b"reclaim claimed",
        b"late blocked",
    ]
