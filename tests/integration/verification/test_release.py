"""allowlisted release copy, recorded version, no fake skill."""

import json
from pathlib import Path
from shutil import copytree

import pytest

from tools.verification.release import (
    ReleaseError,
    check_release,
    install_targets,
    stage,
    verify_loaded,
)

ROOT = Path(__file__).resolve().parents[3]
SKILLS = ROOT / "skills"
INPUT = ROOT / "tests/fixtures/observations.json"


@pytest.mark.parametrize(
    "resource",
    [
        "principles/readable-code.md",
        "principles/presentation.md",
        "playbooks/verification.md",
        "tools/formal-verification/TOOL.md",
        "tools/formal-verification/scripts/verify.py",
        "tools/formal-verification/scripts/Audit.lean",
        "references/pstack-LICENSE.md",
        "tools/check-evidence/TOOL.md",
        "tools/check-evidence/input.schema.json",
        "tools/check-evidence/scripts/check.py",
        "tools/compare-observations/TOOL.md",
        "tools/compare-observations/input.schema.json",
        "tools/compare-observations/scripts/compare.py",
        "references/rsi.md",
        "references/runtime.md",
        "scripts/run.sh",
        "scripts/runtime.py",
        "scripts/observations.py",
        "references/oracle-testing.md",
        "references/scenario-expansion.md",
        "scripts/judge/validate.py",
        "scripts/evaluation/exchange.py",
        "references/defaults.json",
        "references/session-end.md",
        "scripts/dispatch/preflight.py",
        "scripts/rsi/workflow.py",
        "scripts/rsi/storage/quota.py",
    ],
)
def test_missing_required_resource_blocks_staging(tmp_path, resource):
    skills = copytree(SKILLS, tmp_path / "skills")
    relative = f"samsara/{resource}"
    (skills / relative).unlink()
    with pytest.raises(ReleaseError, match=f"missing:{relative}"):
        stage(skills, "local", {}, tmp_path / "trial")


def test_release_is_staged_with_inputs_only(tmp_path):
    rec = stage(SKILLS, "source-revision", {"observations.json": INPUT}, tmp_path / "t")
    staged = {
        p.relative_to(tmp_path / "t").parts[0] for p in (tmp_path / "t").rglob("*")
    }
    staged_data = json.loads((tmp_path / "t/project/observations.json").read_text())
    assert set(staged_data) == {"baseline", "candidate", "traces"}
    assert set(staged_data["traces"]) == {"A", "B"}
    assert staged == {"release", "project"}
    assert set(rec["inputs"]) == {"observations.json"}
    assert {k.split("/")[0] for k in rec["release_files"]} == {"samsara"}
    assert [k for k in rec["release_files"] if k.endswith("/SKILL.md")] == [
        "samsara/SKILL.md"
    ]
    assert not any(
        "tests/" in k or "tools/verification/" in k for k in rec["release_files"]
    )


@pytest.mark.parametrize("extra", ["another", "samsara/tools/compare-observations"])
def test_extra_entry_blocks_staging(tmp_path, extra):
    skills = copytree(SKILLS, tmp_path / "skills")
    folder = skills / extra
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "SKILL.md").write_text("---\nname: duplicate\n---\n")
    with pytest.raises(ReleaseError, match="unexpected entry"):
        stage(skills, "local", {}, tmp_path / "trial")


@pytest.mark.parametrize(
    "name",
    [
        "answers/key.json",
        "oracle.py",
        "expected.json",
        "../escape.json",
        "/abs.json",
        ".git/config",
    ],
)
def test_answers_and_escapes_stay_outside(tmp_path, name):
    with pytest.raises(ReleaseError):
        stage(SKILLS, "rev", {name: INPUT}, tmp_path / "t")


def test_fake_skill_cannot_stand_in_for_release(tmp_path):
    fake = tmp_path / "fake"
    (fake / "samsara").mkdir(parents=True)
    (fake / "samsara/SKILL.md").write_text("---\nname: samsara\n---\nfake\n")
    assert check_release(fake)
    with pytest.raises(ReleaseError):
        stage(fake, "rev", {}, tmp_path / "t")


def test_loaded_copy_drift_is_detected(tmp_path):
    rec = stage(SKILLS, "rev", {}, tmp_path / "t")
    loaded = tmp_path / "loaded"
    copytree(tmp_path / "t" / "release", loaded)
    (loaded / "samsara/SKILL.md").write_text("---\nname: samsara\n---\nswapped\n")
    (loaded / "samsara/extra.md").write_text("x")
    gaps = verify_loaded(rec, loaded)
    assert "changed:samsara/SKILL.md" in gaps and "extra:samsara/extra.md" in gaps


def test_missing_revision_rejected(tmp_path):
    with pytest.raises(ReleaseError):
        stage(SKILLS, "", {}, tmp_path / "t")


@pytest.mark.parametrize("host,folder", [("claude", ".claude"), ("codex", ".agents")])
def test_install_targets_follow_scope(host, folder):
    assert install_targets(host, "E0") == {}
    assert install_targets(host, "E1") == {"global": f"/home/agent/{folder}/skills"}
    assert install_targets(host, "E2") == {"project": f"/work/project/{folder}/skills"}
    assert set(install_targets(host, "E3")) == {"global", "project"}


def test_release_matrix(tmp_path):
    from tools.verification import sandbox
    from tools.verification.release import trial_files

    a, b = tmp_path / "a", tmp_path / "b"
    for dest in (a, b):
        stage(SKILLS, "local", {"observations.json": INPUT}, dest)
    with (b / "release/samsara/SKILL.md").open("a") as f:
        f.write("\nTest B\n")
    for host in sandbox.HOSTS:
        for scope in sandbox.SCOPES:
            files = trial_files(a, host, scope, b)
            assert sum(k.endswith("/samsara/SKILL.md") for k in files) == len(
                install_targets(host, scope)
            )
            if scope == "E3":
                assert (
                    len(
                        {v for k, v in files.items() if k.endswith("/samsara/SKILL.md")}
                    )
                    == 2
                )


def test_stray_reference_cannot_leak_answers(tmp_path):
    skills = copytree(SKILLS, tmp_path / "skills")
    (skills / "samsara/references/local.json").write_text(
        '{"answers":"not for candidate"}'
    )
    with pytest.raises(ReleaseError):
        stage(skills, "local", {}, tmp_path / "trial")
