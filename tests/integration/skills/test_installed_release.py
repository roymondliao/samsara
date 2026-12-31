"""Verify the installed file graph and executable capability boundaries."""

from tools.verification.release import digest, manifest
import json
import re
import runpy
from datetime import datetime, timezone
from pathlib import Path
from shutil import copytree

import pytest

ROOT = Path(__file__).resolve().parents[3]
OBS = json.loads((ROOT / "tests/fixtures/observations.json").read_text())
CATALOG = runpy.run_path(str(ROOT / "tools/experiments/context/catalog.py"))
LINK = re.compile(r"\]\(([^)#\s]+\.md)(?:#[^)]*)?\)")
ANY_LINK = re.compile(r"\]\(([^)#\s]+)(?:#[^)]*)?\)")
ROW = re.compile(r"^\|([^|]+)\|([^|]+)\|([^|]+)\|\s*$", re.M)
ROUTES = {
    "samsara/playbooks/opening-a-pr.md",
    "samsara/playbooks/babysit.md",
    "samsara/playbooks/shipping.md",
    "samsara/playbooks/knowledge-transfer.md",
    "samsara/playbooks/threat-modeling.md",
    "samsara/playbooks/security-review.md",
    "samsara/playbooks/verification.md",
    "samsara/tools/formal-verification/TOOL.md",
    "samsara/tools/compare-observations/TOOL.md",
    "samsara/tools/check-evidence/TOOL.md",
    "samsara/playbooks/review.md",
    "samsara/playbooks/repair.md",
    "samsara/playbooks/understand-project.md",
    "samsara/playbooks/change.md",
}
# capability -> files the entry must reach for it
SESSION = {
    "getting-started": "samsara/references/getting-started.md",
    "runtime": "samsara/references/runtime.md",
    "rsi": "samsara/references/rsi.md",
    "context": "samsara/playbooks/context.md",
    "memory": "samsara/principles/memory.md",
    "delegate": "samsara/playbooks/delegate.md",
    "delegation": "samsara/principles/delegation.md",
    "resume": "samsara/playbooks/resume.md",
    "conflicts": "samsara/principles/write-conflicts.md",
    "session-end": "samsara/references/session-end.md",
    "judge": "samsara/references/judge.md",
    "profile": "samsara/references/profile.md",
    "improvement": "samsara/playbooks/improvement.md",
}
NOW = datetime(2026, 12, 26, tzinfo=timezone.utc)


def install(tmp_path):
    root = tmp_path / "release"
    copytree(ROOT / "skills/samsara", root / "samsara")
    return root


@pytest.fixture
def installed(tmp_path, monkeypatch):
    root = install(tmp_path)
    cwd = tmp_path / "elsewhere"
    cwd.mkdir()
    monkeypatch.chdir(cwd)
    return root


def links(md, pattern=LINK):
    return {(md.parent / m).resolve() for m in pattern.findall(md.read_text())}


def closure(start):
    seen, todo = set(), [start.resolve()]
    while todo:
        md = todo.pop()
        if md in seen or not md.exists():
            continue
        seen.add(md)
        todo += links(md)
    return seen


def routes(entry):
    out = set()
    for outcome, use, _ in ROW.findall(entry.read_text()):
        found = LINK.findall(use)
        if found and not set(outcome.strip()) <= {"-"}:
            out.add((entry.parent / found[0]).resolve())
    return out


def snapshot(root):
    """Content identity of an installed copy: same files and bytes -> same id."""
    return digest(manifest(root))


# ------------------------------------------------------------------ index


def test_entry_links_to_session_capabilities_and_primary_routes(installed):
    entry = installed / "samsara/SKILL.md"
    direct = links(entry)
    for rel in SESSION.values():
        assert (installed / rel).resolve() in direct, rel
    assert routes(entry) == {(installed / r).resolve() for r in ROUTES}


def test_every_reference_in_install_resolves_inside_it(installed):
    """Markdown and script links from every reachable file stay in the copy."""
    for md in closure(installed / "samsara/SKILL.md"):
        assert md.is_relative_to(installed.resolve()), md
        for raw in ANY_LINK.findall(md.read_text()):
            assert "://" not in raw, (md, raw)  # no external dependency
            target = (md.parent / raw).resolve()
            assert target.exists(), (md, target)
            assert target.is_relative_to(installed.resolve()), (md, target)


def test_readability_and_presentation_are_reachable_in_the_staged_release(tmp_path):
    from tools.verification.release import stage

    stage(ROOT / "skills", "local", {}, tmp_path)
    root = tmp_path / "release/samsara"
    readable = root / "principles/readable-code.md"
    presentation = root / "principles/presentation.md"
    assert readable.is_file() and presentation.is_file()
    assert {readable, presentation} <= links(root / "SKILL.md")
    for playbook in ("change", "repair", "review"):
        assert readable in links(root / f"playbooks/{playbook}.md")
    for playbook in ("change", "understand-project", "backward-planning"):
        assert presentation in links(root / f"playbooks/{playbook}.md")
    assert presentation in links(root / "principles/handoff.md")


def test_scenario_expansion_is_available_on_demand_in_the_release(tmp_path):
    from tools.verification.release import stage

    stage(ROOT / "skills", "local", {}, tmp_path)
    root = tmp_path / "release/samsara"
    guide = root / "references/scenario-expansion.md"
    assert guide.is_file()
    assert guide not in links(root / "SKILL.md")
    for name in ("understand-project", "change", "verification", "repair"):
        assert guide in links(root / f"playbooks/{name}.md")
    assert {
        root / "principles/project-alignment.md",
        root / "principles/exploration-budget.md",
        root / "references/oracle-testing.md",
        root / "tools/formal-verification/TOOL.md",
        root / "playbooks/verification.md",
        root / "references/session-end.md",
    } <= links(guide)


def test_pull_request_guides_ship_with_the_template_and_one_entry(tmp_path):
    from tools.verification.release import stage

    stage(ROOT / "skills", "local", {}, tmp_path)
    root = tmp_path / "release/samsara"
    entry = root / "SKILL.md"
    github = root / "references/github.md"
    triage = root / "references/review-triage.md"
    template = root / "references/pull-request-template.md"
    assert {github, triage, template}.isdisjoint(links(entry))
    for name in ("opening-a-pr", "babysit", "shipping"):
        book = root / f"playbooks/{name}.md"
        assert book in routes(entry)
        assert github in links(book)
    assert template in links(root / "playbooks/opening-a-pr.md")
    assert triage in links(root / "playbooks/babysit.md")
    assert root / "references/dependency-planning.md" in links(
        root / "playbooks/shipping.md"
    )
    assert github.is_file() and triage.is_file()

    def fields(path):
        return [
            line
            for line in path.read_text().splitlines()
            if line.startswith(("### ", "- [ ] "))
        ]

    expected = fields(ROOT / ".github/pull_request_template.md")
    assert expected and fields(template) == expected


def test_knowledge_transfer_composes_only_the_requested_guides(tmp_path):
    from tools.verification.release import stage

    stage(ROOT / "skills", "local", {}, tmp_path)
    root = tmp_path / "release/samsara"
    entry = root / "SKILL.md"
    books = root / "playbooks"
    principles = root / "principles"
    transfer = books / "knowledge-transfer.md"
    vocabulary = root / "references/reframe.md"
    restatement = root / "references/in-your-own-words.md"
    visual = root / "references/visual-explanation.md"
    interactive = root / "references/interactive-html.md"
    guides = {vocabulary, restatement, visual}
    assert transfer in routes(entry)
    assert all(path.is_file() for path in guides | {transfer})
    assert guides.isdisjoint(links(entry))
    assert guides <= links(transfer)
    assert vocabulary in links(principles / "project-alignment.md")
    assert {vocabulary, restatement} <= links(books / "understand-project.md")
    assert visual in links(principles / "presentation.md")
    assert visual in links(books / "backward-planning.md")
    assert interactive.is_file() and interactive in links(visual)
    for reader in (entry, transfer, principles / "presentation.md"):
        assert interactive not in links(reader)
    for name in ("change", "context"):
        assert transfer in links(books / f"{name}.md")
    assert principles / "handoff.md" in links(transfer)
    for tool in (root / "tools").glob("*/TOOL.md"):
        assert links(tool).isdisjoint(guides | {transfer})


def test_project_delivery_is_reachable_on_demand_in_the_release(tmp_path):
    from tools.verification.release import stage

    stage(ROOT / "skills", "local", {}, tmp_path)
    root = tmp_path / "release/samsara"
    entry = root / "SKILL.md"
    change = root / "playbooks/change.md"
    delivery = root / "playbooks/delivery-planning.md"
    kickoff = root / "playbooks/project-kickoff.md"
    architecture = root / "playbooks/architecture-design.md"
    dependencies = {
        change: {delivery, kickoff, architecture},
        root / "playbooks/context.md": {root / "references/project-tracking.md"},
        kickoff: {root / "principles/foundational-thinking.md"},
        architecture: {
            root / "principles/domain-modeling.md",
            root / "principles/module-boundaries.md",
            root / "references/project-structure.md",
        },
        delivery: {
            root / "principles/vertical-slicing.md",
            root / "principles/incremental-delivery.md",
            root / "references/dependency-planning.md",
            root / "references/project-tracking.md",
            root / "references/vertical-slice-examples.md",
        },
    }
    assert change in routes(entry)
    for reader, targets in dependencies.items():
        assert targets <= links(reader), reader
        assert all(target.is_file() for target in targets), targets
        assert targets.isdisjoint(links(entry)), reader


@pytest.mark.parametrize(
    ("guide", "readers"),
    [
        (
            "principles/right-sized-engineering.md",
            ("playbooks/change", "playbooks/architecture-design", "playbooks/review"),
        ),
        (
            "principles/idempotency.md",
            ("playbooks/change", "playbooks/repair", "playbooks/verification"),
        ),
        (
            "references/improvement-strategies.md",
            ("playbooks/improvement", "references/session-end", "references/judge"),
        ),
    ],
)
def test_decision_guides_are_available_only_on_demand(tmp_path, guide, readers):
    from tools.verification.release import stage

    stage(ROOT / "skills", "local", {}, tmp_path)
    root = tmp_path / "release/samsara"
    entry = root / "SKILL.md"
    target = root / guide
    assert target.is_file()
    reachable = closure(entry)
    for reader in readers:
        source = root / f"{reader}.md"
        assert source in reachable
        assert target in links(source), reader
    assert target not in links(entry)
    for tool in (root / "tools").glob("*/TOOL.md"):
        assert target not in links(tool)


def test_native_collaboration_guides_are_self_contained_and_on_demand(tmp_path):
    from tools.verification.release import stage

    stage(ROOT / "skills", "local", {}, tmp_path)
    root = tmp_path / "release/samsara"
    entry = root / "SKILL.md"
    delegate = root / "playbooks/delegate.md"
    resume = root / "playbooks/resume.md"
    worker = root / "references/worker.md"
    patterns = root / "references/collaboration-patterns.md"
    assert {delegate, resume} <= links(entry)
    assert {worker, patterns}.isdisjoint(links(entry))
    assert {worker, patterns, resume} <= links(delegate)
    assert root / "references/rsi.md" in links(resume)
    for guide in (
        delegate,
        root / "principles/delegation.md",
        worker,
        patterns,
        resume,
    ):
        assert guide.is_file()
        assert all(target.suffix == ".md" for target in links(guide, ANY_LINK))
        assert root / "references/runtime.md" not in links(guide)


def test_security_and_privacy_guides_are_available_on_demand(tmp_path):
    from tools.verification.release import stage

    stage(ROOT / "skills", "local", {}, tmp_path)
    root = tmp_path / "release/samsara"
    entry = root / "SKILL.md"
    books = root / "playbooks"
    principles = root / "principles"
    refs = root / "references"
    modeling = books / "threat-modeling.md"
    review = books / "security-review.md"
    operations = refs / "agent-security.md"
    privacy = principles / "sensitive-data.md"
    checks = refs / "security-verification.md"
    entry_links = links(entry)
    assert {modeling, review} <= routes(entry)
    assert operations in entry_links
    assert operations in links(books / "delegate.md")
    assert review in links(operations)
    assert review in links(books / "review.md")
    for name in ("change", "architecture-design", "delivery-planning"):
        assert modeling in links(books / f"{name}.md")
    supporting_guides = {
        operations: {
            principles / "least-privilege.md",
            principles / "trust-boundaries.md",
            privacy,
        },
        books / "understand-project.md": {privacy},
        books / "repair.md": {privacy},
        principles / "handoff.md": {privacy},
        refs / "session-end.md": {privacy},
        modeling: {
            principles / "security-by-design.md",
            refs / "secure-coding.md",
            refs / "dependency-security.md",
        },
        review: {checks, privacy},
        books / "verification.md": {checks},
    }
    for reader, targets in supporting_guides.items():
        assert targets <= links(reader), reader
        assert all(target.is_file() for target in targets), targets
        assert targets.isdisjoint(entry_links), reader
    for tool in (root / "tools").glob("*/TOOL.md"):
        assert links(tool).isdisjoint({modeling, review})


def test_verification_composes_installed_tools_and_native_workflows(tmp_path):
    from tools.verification.release import stage

    stage(ROOT / "skills", "local", {}, tmp_path)
    root = tmp_path / "release/samsara"
    playbook = root / "playbooks/verification.md"
    verifier = root / "tools/formal-verification/TOOL.md"
    assert {playbook, verifier} <= routes(root / "SKILL.md")
    guides = {
        root / "references/evidence-validity.md",
        root / "references/independent-verification.md",
    }
    assert all(guide.is_file() for guide in guides)
    assert guides.isdisjoint(links(root / "SKILL.md"))
    for reader in (
        root / "principles/evidence.md",
        playbook,
        root / "playbooks/shipping.md",
    ):
        assert guides <= links(reader)
    assert {
        verifier,
        root / "references/oracle-testing.md",
        root / "tools/compare-observations/TOOL.md",
        root / "principles/evidence.md",
        root / "tools/check-evidence/TOOL.md",
    } <= links(playbook)
    for op in ("compare-observations", "check-evidence"):
        tool = root / "tools" / op
        assert tool / "input.schema.json" in links(tool / "TOOL.md", ANY_LINK)
    for name in ("change", "repair", "review"):
        dependencies = links(root / f"playbooks/{name}.md")
        assert playbook in dependencies
        assert verifier not in dependencies


def test_playbooks_reference_their_shared_dependencies(installed):
    entry = installed / "samsara"
    for name in ("review", "repair", "change"):
        assert {
            installed / "samsara/tools/compare-observations/TOOL.md",
            installed / "samsara/tools/check-evidence/TOOL.md",
            entry / "principles/evidence.md",
            entry / "principles/handoff.md",
        } <= links(entry / f"playbooks/{name}.md")
    assert {
        entry / "playbooks/understand-project.md",
        entry / "playbooks/backward-planning.md",
        entry / "principles/exploration-budget.md",
        entry / "principles/project-alignment.md",
    } <= closure(entry / "playbooks/change.md")
    tree = json.loads((entry / "references/defaults.json").read_text())[
        "reasoning_tree"
    ]
    assert tree["default_profile"] in tree["profiles"]
    for limits in tree["profiles"].values():
        for key in ("max_depth", "max_alternatives", "max_nodes"):
            assert type(limits[key]) is int and limits[key] > 0


def test_one_self_contained_entry(installed):
    entry = installed / "samsara/SKILL.md"
    assert list(installed.rglob("SKILL.md")) == [entry]
    assert all(path.is_relative_to(entry.parent) for path in closure(entry))


# ---------------------------------------------------------------- ablation


@pytest.mark.parametrize("cap", sorted(SESSION))
def test_ablating_one_capability_leaves_one_gap_and_tools_work(tmp_path, cap):
    root = install(tmp_path)
    (root / SESSION[cap]).unlink()
    entry = root / "samsara/SKILL.md"
    missing = {p for p in links(entry) if not p.exists()}
    assert missing == {(root / SESSION[cap]).resolve()}
    assert all(t.exists() for t in routes(entry))
    compare = runpy.run_path(
        str(root / "samsara/tools/compare-observations/scripts/compare.py")
    )
    out = compare["compare"](OBS["baseline"], OBS["candidate"], OBS["traces"])
    assert out == OBS["expected_outputs"]["comparable_a_to_b"]


def candidate_inputs():
    obs = {
        "kind": "method_defect",
        "source_ref": "session-1#correction-2",
        "observation": "final-only check accepted trace A",
        "cause_hypothesis": "checker reads only the last sample",
        "evidence_refs": ["tests/fixtures/observations.json#/traces/A"],
    }
    base = {"head": "dabb8f7", "diff": ""}
    change = {
        "diff": "--- a/skills/samsara/x.md\n+++ b/skills/samsara/x.md\n+check every sample\n",
        "falsifier": "trace A still passes",
        "cost_target": "entry bytes not larger",
        "checks": ["peak<=100MB"],
        "snapshot": {"head": "dabb8f7", "diff": "+check every sample"},
    }
    return obs, base, change


def test_without_storage_owner_rsi_writes_nothing_and_compare_works(tmp_path):
    root = install(tmp_path)
    (root / "samsara/scripts/rsi/storage/quota.py").unlink()
    logs = tmp_path / "logs"
    logs.mkdir()
    propose = runpy.run_path(str(root / "samsara/scripts/rsi/candidates/propose.py"))
    obs, base, change = candidate_inputs()
    out = propose["propose"](
        obs, base, [], {"attempts": 1}, change=change, logs_root=logs
    )
    assert out["status"] == "stopped" and not out["adoptable"]
    assert out["reason"] == "log_not_saved"
    assert not any(logs.rglob("*"))
    compare = runpy.run_path(
        str(root / "samsara/tools/compare-observations/scripts/compare.py")
    )
    assert compare["compare"](OBS["baseline"], OBS["candidate"], OBS["traces"])[
        "comparable"
    ]


# ------------------------------------------------------- authority / judge


def dispatch(op, action):
    return {
        "operation_id": op,
        "snapshot": "dabb8f7",
        "action": action,
        "role": "worker",
        "model": "m",
        "effort": "low",
        "tools": ["edit"],
        "writes": ["src/a"],
        "budget": 1,
        "evidence": "pytest",
    }


def caps():
    return {
        "source": "host-double",
        "host_version": "1",
        "queried_at": NOW.isoformat(),
        "candidates": [{"model": "m", "effort": "low", "tools": ["edit"]}],
    }


def test_second_task_does_not_inherit_first_task_grants(installed):
    pre = runpy.run_path(str(installed / "samsara/scripts/dispatch/preflight.py"))
    task1 = {
        "source": "user",
        "actions": ["edit"],
        "tools": ["edit"],
        "paths": ["src/a"],
        "budget": 5,
    }
    first = pre["preflight"](dispatch("op-1", "edit"), caps(), task1, [], now=NOW)
    assert first["decision"] == "allow"
    # task 2 is a review: its own grants are read-only, nothing carried over
    task2 = {
        "source": "user",
        "actions": ["read"],
        "tools": [],
        "paths": [],
        "budget": 5,
    }
    second = pre["preflight"](dispatch("op-2", "edit"), caps(), task2, [], now=NOW)
    assert second["decision"] == "deny" and second["selected"] is None


def test_no_isolation_means_no_judge_call(installed):
    judge = runpy.run_path(str(installed / "samsara/scripts/judge/validate.py"))
    calls = []
    out = judge["run_judge"](
        {
            "cause": {
                "type": "choice",
                "options": ["supported", "insufficient"],
                "supported": "supported",
            }
        },
        {"note": "x"},
        {"cause": "Is the cause supported?"},
        None,
        calls.append,
    )
    assert out["status"] == "blocked" and calls == []


def test_candidate_without_grant_or_external_result_stays_pending(installed):
    apply = runpy.run_path(str(installed / "samsara/scripts/rsi/decisions/apply.py"))
    _, base, change = candidate_inputs()
    cand = {
        "id": "cand-0123456789ab",
        "diff": change["diff"],
        "checks": ["peak<=100MB"],
        "baseline": base,
        "snapshot": change["snapshot"],
        "recovery_point": base,
    }
    out = apply["decide"](
        cand,
        verdicts=[{"claim": "peak<=100MB", "status": "pass", "evidence": ["e"]}],
        external=None,
        authorization=None,
        criteria={"claims": ["peak<=100MB"], "controls_verified": True},
        current=base,
    )
    assert out["decision"] == "pending"
    assert "authorization" in out["gaps"] and "external result missing" in out["gaps"]


# --------------------------------------------------------- snapshot / cost


def test_snapshot_identifies_installed_content(tmp_path):
    a = install(tmp_path / "a")
    b = install(tmp_path / "b")
    assert snapshot(a) == snapshot(b)
    (b / "samsara/SKILL.md").write_text((b / "samsara/SKILL.md").read_text() + "\n")
    assert snapshot(a) != snapshot(b)


def test_selected_cost_remeasured_for_session_routes(installed):
    cost = CATALOG["selected_cost"]
    compare_only = cost(
        installed, ["samsara/SKILL.md", "samsara/tools/compare-observations/TOOL.md"]
    )
    resume = cost(
        installed,
        [
            "samsara/SKILL.md",
            "samsara/playbooks/context.md",
            "samsara/principles/memory.md",
            "samsara/playbooks/resume.md",
            "samsara/principles/write-conflicts.md",
        ],
    )
    entry_now = len(
        CATALOG["split_skill"]((ROOT / "skills/samsara/SKILL.md").read_text())[
            1
        ].encode()
    )
    assert compare_only["count_source"] == "file-bytes"
    assert compare_only["host_tokens"] is None
    assert compare_only["selected_body_bytes"]["samsara/SKILL.md"] == entry_now
    assert compare_only["index_bytes"] == resume["index_bytes"] > 0
    assert sum(compare_only["selected_body_bytes"].values()) < sum(
        resume["selected_body_bytes"].values()
    )
