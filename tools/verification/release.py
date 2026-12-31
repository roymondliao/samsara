"""Stage an allowlisted release copy plus case inputs for one trial.

Answers, oracles and the rest of the worktree never enter the staged tree.
No model calls, no network, no Docker.
"""

import hashlib
import json
from pathlib import Path
from shutil import copy2

from tools.verification.sandbox import HOSTS

REQUIRED = {
    "samsara": (
        "SKILL.md",
        "scripts/run.sh",
        "scripts/runtime.py",
        "scripts/observations.py",
        "references/oracle-testing.md",
        "references/scenario-expansion.md",
        "scripts/evaluation/exchange.py",
        "scripts/judge/validate.py",
        "tools/compare-observations/TOOL.md",
        "tools/compare-observations/input.schema.json",
        "tools/compare-observations/scripts/compare.py",
        "playbooks/verification.md",
        "tools/formal-verification/TOOL.md",
        "tools/formal-verification/scripts/verify.py",
        "tools/formal-verification/scripts/Audit.lean",
        "references/pstack-LICENSE.md",
        "tools/check-evidence/TOOL.md",
        "tools/check-evidence/input.schema.json",
        "tools/check-evidence/scripts/check.py",
        "playbooks/repair.md",
        "playbooks/review.md",
        "principles/evidence.md",
        "principles/handoff.md",
        "principles/readable-code.md",
        "principles/presentation.md",
        "references/defaults.json",
        "references/rsi.md",
        "references/runtime.md",
        "references/session-end.md",
        "scripts/dispatch/preflight.py",
        "scripts/rsi/workflow.py",
        "scripts/rsi/storage/quota.py",
    ),
}
INTERNAL_FILES = {
    "playbooks/architecture-design.md",
    "playbooks/babysit.md",
    "playbooks/backward-planning.md",
    "playbooks/change.md",
    "playbooks/context.md",
    "playbooks/delegate.md",
    "playbooks/delivery-planning.md",
    "playbooks/improvement.md",
    "playbooks/knowledge-transfer.md",
    "playbooks/opening-a-pr.md",
    "playbooks/project-kickoff.md",
    "playbooks/resume.md",
    "playbooks/security-review.md",
    "playbooks/shipping.md",
    "playbooks/threat-modeling.md",
    "playbooks/understand-project.md",
    "principles/delegation.md",
    "principles/domain-modeling.md",
    "principles/exploration-budget.md",
    "principles/foundational-thinking.md",
    "principles/idempotency.md",
    "principles/incremental-delivery.md",
    "principles/least-privilege.md",
    "principles/memory.md",
    "principles/module-boundaries.md",
    "principles/project-alignment.md",
    "principles/right-sized-engineering.md",
    "principles/security-by-design.md",
    "principles/sensitive-data.md",
    "principles/trust-boundaries.md",
    "principles/vertical-slicing.md",
    "principles/write-conflicts.md",
    "references/agent-security.md",
    "references/collaboration-patterns.md",
    "references/dependency-planning.md",
    "references/dependency-security.md",
    "references/evidence-validity.md",
    "references/getting-started.md",
    "references/github.md",
    "references/improvement-strategies.md",
    "references/in-your-own-words.md",
    "references/independent-verification.md",
    "references/interactive-html.md",
    "references/judge.md",
    "references/profile.md",
    "references/project-structure.md",
    "references/project-tracking.md",
    "references/pull-request-template.md",
    "references/reframe.md",
    "references/review-triage.md",
    "references/secure-coding.md",
    "references/security-verification.md",
    "references/vertical-slice-examples.md",
    "references/visual-explanation.md",
    "references/worker.md",
    "scripts/memory/store.py",
    "scripts/rsi/candidates/propose.py",
    "scripts/rsi/decisions/apply.py",
    "scripts/rsi/retention/policy.py",
}
FORBIDDEN = {"answers", "answer", "oracle", "expected", "grader", ".git", ".env"}
SKIP = {"__pycache__", ".DS_Store"}


class ReleaseError(ValueError):
    pass


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def manifest(root: Path) -> dict[str, str]:
    """Relative path -> sha256 for every regular file. Links are rejected."""
    if root.is_symlink() or not root.is_dir():
        raise ReleaseError("invalid release root")
    files = {}
    for path in sorted(root.rglob("*")):
        rel = path.relative_to(root)
        if any(part in SKIP for part in rel.parts):
            continue
        if path.is_symlink():
            raise ReleaseError(f"link: {rel}")
        if path.is_file():
            files[rel.as_posix()] = _sha(path)
    return files


def digest(files: dict[str, str]) -> str:
    return hashlib.sha256(json.dumps(files, sort_keys=True).encode()).hexdigest()


def _frontmatter_name(skill: Path) -> str | None:
    lines = skill.read_text().splitlines()
    if not lines or lines[0] != "---":
        return None
    for line in lines[1:]:
        if line == "---":
            return None
        if line.startswith("name:"):
            return line.split(":", 1)[1].strip()
    return None


def check_release(skills_root: Path) -> list[str]:
    """Return missing files and mismatched skill names before staging."""
    gaps = [
        f"unexpected entry:{path.relative_to(skills_root)}"
        for path in skills_root.rglob("SKILL.md")
        if path != skills_root / "samsara/SKILL.md"
    ]
    for name, required in REQUIRED.items():
        for rel in required:
            if not (skills_root / name / rel).is_file():
                gaps.append(f"missing:{name}/{rel}")
        skill = skills_root / name / "SKILL.md"
        if skill.is_file() and _frontmatter_name(skill) != name:
            gaps.append(f"name_mismatch:{name}")
    return gaps


def _safe_rel(rel: str) -> Path:
    path = Path(rel)
    if path.is_absolute() or ".." in path.parts or not path.parts:
        raise ReleaseError(f"unsafe input path: {rel}")
    lowered = {p.lower() for p in path.parts} | {path.stem.lower()}
    if lowered & FORBIDDEN:
        raise ReleaseError(f"forbidden input: {rel}")
    return path


def stage(
    skills_root: Path, source_revision: str, inputs: dict[str, Path], dest: Path
) -> dict:
    """Copy only the release allowlist to dest/release and inputs to dest/project."""
    if not source_revision:
        raise ReleaseError("source revision required")
    if skills_root.is_symlink() or dest.is_symlink():
        raise ReleaseError("unsafe root")
    gaps = check_release(skills_root)
    if gaps:
        raise ReleaseError(", ".join(gaps))
    if dest.exists() and any(dest.iterdir()):
        raise ReleaseError("destination not empty")
    release = dest / "release"
    for name in REQUIRED:
        for rel in manifest(skills_root / name):
            if rel not in REQUIRED[name] and not (
                name == "samsara" and rel in INTERNAL_FILES
            ):
                raise ReleaseError(f"unexpected release member: {rel}")
            target = release / name / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            copy2(skills_root / name / rel, target)
    staged_inputs = {}
    for rel, source in sorted(inputs.items()):
        safe = _safe_rel(rel)
        if source.is_symlink() or not source.is_file():
            raise ReleaseError(f"input not a regular file: {rel}")
        target = dest / "project" / safe
        target.parent.mkdir(parents=True, exist_ok=True)
        if rel != "observations.json":
            raise ReleaseError("unapproved case")
        data = json.loads(source.read_text())
        payload = {}
        traces = {}
        for role in ("baseline", "candidate"):
            obs = data[role]
            payload[role] = {
                k: obs[k]
                for k in ("source", "snapshot", "metric", "unit", "conditions", "value")
            }
            if set(obs["conditions"]) - {"scenario", "method", "statistic"}:
                raise ReleaseError("unexpected conditions")
            key = obs["source"].removeprefix("#/traces/")
            trace = data["traces"][key]
            if not isinstance(trace, list) or not all(
                type(x) in (int, float) for x in trace
            ):
                raise ReleaseError("invalid trace")
            traces[key] = trace
        target.write_text(json.dumps({**payload, "traces": traces}, allow_nan=False))
        staged_inputs[safe.as_posix()] = _sha(target)
    files = manifest(release)
    return {
        "source_revision": source_revision,
        "release_digest": digest(files),
        "release_files": files,
        "inputs": staged_inputs,
    }


def verify_loaded(record: dict, loaded_root: Path) -> list[str]:
    """Compare what the trial actually loaded with the staged record."""
    try:
        loaded = manifest(loaded_root)
    except ReleaseError as err:
        return [str(err)]
    expected = record["release_files"]
    gaps = [f"missing:{p}" for p in sorted(expected.keys() - loaded.keys())]
    gaps += [f"extra:{p}" for p in sorted(loaded.keys() - expected.keys())]
    gaps += [
        f"changed:{p}"
        for p in sorted(expected.keys() & loaded.keys())
        if expected[p] != loaded[p]
    ]
    return gaps


def install_targets(host: str, scope: str) -> dict[str, str]:
    """Where each release copy goes inside a fresh trial container."""
    skills = f"{HOSTS[host]}/skills"
    return {
        "E0": {},
        "E1": {"global": f"/home/agent/{skills}"},
        "E2": {"project": f"/work/project/{skills}"},
        "E3": {
            "global": f"/home/agent/{skills}",
            "project": f"/work/project/{skills}",
        },
    }[scope]


def trial_files(
    dest: Path, host: str, scope: str, alternate: Path | None = None
) -> dict[str, bytes]:
    files = {}
    for kind, prefix in install_targets(host, scope).items():
        root = dest / "release"
        if scope == "E3" and kind == "project":
            if alternate is None:
                raise ReleaseError("E3 requires a separate project copy")
            root = alternate / "release"
        for rel in manifest(root):
            files[f"{prefix}/{rel}"] = (root / rel).read_bytes()
    inputs = dest / "project"
    if inputs.exists():
        for rel in manifest(inputs):
            files[f"/work/project/{rel}"] = (inputs / rel).read_bytes()
    return files


if __name__ == "__main__":
    from tempfile import TemporaryDirectory
    from tools.experiments.context.catalog import selected_cost

    with TemporaryDirectory() as scratch:
        dest = Path(scratch)
        record = stage(Path("skills"), "working-tree", {}, dest)
        summary = selected_cost(dest / "release", ["samsara/SKILL.md"])
        print(
            json.dumps(
                {
                    "release_digest": record["release_digest"],
                    "files": len(record["release_files"]),
                    **summary,
                },
                sort_keys=True,
            )
        )
