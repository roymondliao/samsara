# Samsara V2

[繁體中文](README.zh-TW.md)

Samsara is a harness for collaboration between people and coding agents.

1. **Before Coding — Do the right thing.** Agree on the problem, project constraints and how to recognize success.
2. **After Coding — Verify the right thing was done.** Check the implementation against those criteria and show what the evidence covers and what remains uncertain.
3. **Continuous Improvement — Get better over time.** Use corrections and missed defects to improve project tests and identify reusable improvements to how agents work.

The coding agent uses the project's language, framework and tools to implement the change. Samsara supplies decision criteria through Principles, coordinates work through Playbooks and offers reusable tools through Skills.

**Development preview** — [Samsara](skills/samsara/SKILL.md) is the only public skill. Both the native plugin and the standalone skill include the data tools and the optional formal verification interface. Instructions are written in English and responses use your language. Native subscription trials remain unverified. See the [implementation review](changes/2026-12-25_samsara-v2/implementation-review.md) for scope.

## Install with `npx skills`

Use Node.js 22.20 or later with `npx`. Choose one installation scope. The [skills CLI](https://github.com/vercel-labs/skills#quick-start) can fetch Samsara directly from GitHub.

**One project.** From the root of the project where you want to use Samsara, install for Codex and check that `samsara` appears in the list.

```sh
npx skills add roymondliao/samsara --skill samsara --agent codex
npx skills list
```

**All projects for your user account.** For example, install globally for Claude Code.

```sh
npx skills add roymondliao/samsara --skill samsara --agent claude-code -g
npx skills list -g
```

Use either `--agent codex` or `--agent claude-code` with either scope. Omit `--agent` to choose interactively.

**Testing a local branch.** The GitHub commands use the default branch. To try an unmerged change, run this from the target project and replace the path with the skill directory in your local Samsara checkout.

```sh
npx skills add /path/to/samsara/skills/samsara --skill samsara --agent codex
```

## Start a conversation

In a new session, select `samsara`. Use the same entry for [guidance](skills/samsara/references/getting-started.md) and for work.

| Try | What to expect |
|---|---|
| Invoke `samsara` on its own | One question with suggested starting points. You can answer in your own words. |
| “How do I ask Samsara to verify a fix?” | A short explanation and a prompt you can reuse. Verification waits for your request. |
| “Plan a booking API. No edits.” | Go straight to planning and leave files untouched. |

## Design and verification

- [Acceptance results and gaps](changes/2026-12-25_samsara-v2/acceptance.md)
- [Product requirements](changes/2026-12-25_samsara-v2/requirements.md)
- [System design](changes/2026-12-25_samsara-v2/system-design.md)
- [Design baseline](docs/v2/07-design-baseline.md) and [discussion site](docs/v2/html/README.md)

## Plan and deliver a feature

Try “We need a room booking API. Plan the first behavior a partner can try. No edits.” Samsara starts with a [demonstrable slice](skills/samsara/playbooks/delivery-planning.md), including what a caller should see and what must stay true when requests compete. For a new project, ask for a [minimal starting structure](skills/samsara/playbooks/project-kickoff.md). For an existing app, ask which [modules and writers](skills/samsara/playbooks/architecture-design.md) are affected.

Try “The booking was saved but the reply timed out. Do we need a new queue?” Samsara [checks what the current design can guarantee](skills/samsara/principles/right-sized-engineering.md) and [traces the retry](skills/samsara/principles/idempotency.md). A useful check counts actual bookings after a retry and verifies that a separate request still works.

Later, ask “Creation merged. Can we start cancellation, and what still needs checking?” The [handoff](skills/samsara/references/project-tracking.md) distinguishes a usable ID contract from evidence of concurrent safety. A status question leaves the tracker unchanged.

## Work with pull requests

Use the same `samsara` entry. Name the repository and PR when the target could be ambiguous.

| Request | Where the agent stops |
|---|---|
| “Write the PR description. Don't publish it.” | Return text using the project's template or the [bundled template](skills/samsara/references/pull-request-template.md). |
| “Use gh to open a PR against main.” | [Check the outgoing changes and open the PR](skills/samsara/playbooks/opening-a-pr.md). Confirm the link and head revision. |
| “Check PR #42 once.” | [Report status](skills/samsara/playbooks/babysit.md) without starting a watch. |
| “Watch PR #42 until CI finishes. Report only.” | Monitor within the host's capabilities. Leave code and threads untouched. |
| “Which review comments are valid?” | [Check each claim](skills/samsara/references/review-triage.md) against the current change and report the evidence privately. |
| “Can we merge PR #42?” | [Assess readiness](skills/samsara/playbooks/shipping.md). A merge needs a separate instruction. |

For [stacked PRs](skills/samsara/references/dependency-planning.md#land-dependent-pull-requests), a queued parent still blocks its children. Once it lands, check each child's actual destination and remaining changes before relying on earlier results.

## Check a shared understanding

Use the same `samsara` entry for [knowledge transfer](skills/samsara/playbooks/knowledge-transfer.md). Try these requests separately or together.

- “We call both steps ‘booked’. [Reframe the terms](skills/samsara/references/reframe.md) using our API and glossary.”
- “In your own words, [restate the goal](skills/samsara/references/in-your-own-words.md). What if the request is accepted but the room is unavailable?”
- “I lost track of the plan. [Draw the prerequisites](skills/samsara/references/visual-explanation.md#draw-a-backward-plan) for sending a confirmation. Mark alternatives and missing evidence.”

A single fact can stand on its own. For a dependency, ask for an inline diagram. When the reader needs to vary conditions and the task allows a file, Samsara favors [offline interactive HTML](skills/samsara/references/interactive-html.md). Asking for a diagram alone keeps the answer in the conversation.

Try “Make a standalone HTML file showing how CI, approval and a rebase affect PR readiness.” Open the [repository example](changes/2026-12-31_visual-explanation/pr-readiness.html) locally to explore simulated outcomes.

## Security and privacy

Try “Only owners may download their exports. Trace the web and background paths. Plan only.” [Threat modeling](skills/samsara/playbooks/threat-modeling.md) follows the data to its recipients. When you authorize implementation, the agent uses the project's own controls and tests both permitted and denied outcomes, including downstream effects.

For a read-only check, ask “Review the outgoing commits and release files for secrets and private data. Keep approved author details. Report locations without values.” The [review](skills/samsara/playbooks/security-review.md) separates observed findings from unchecked material. [Agent guidance](skills/samsara/references/agent-security.md) cannot enforce host isolation or replace access controls.

## Running tools

Planning and discussion require no Python setup. On macOS and Linux the bundled launcher uses local CPython 3.12–3.14 for comparison and evidence checks, and 3.14 for the other data operations. No third-party Python packages are needed. If Python is missing, ask Samsara to prepare the environment and resume the comparison. Downloads require permission. The launcher never installs software. Storage and background work also need a trusted host integration. See the [runtime contract](skills/samsara/references/runtime.md).

## Working with other agents

Try “Have two workers propose approaches to cancellation. Compare their failure cases and combine the strongest parts.” Samsara provides [collaboration guidance](skills/samsara/playbooks/delegate.md). Your harness manages agents and permissions. Ordinary delegation needs no Python setup. The main conversation checks the combined result.

## Samsara memory

With trusted host support, the first authorized update creates [Samsara memory](skills/samsara/principles/memory.md) under `~/.samsara/memory/`. Samsara sessions using the same home share this store. Project records are scoped by project ID. Native harness memory stays separate. Installation alone creates no memory files.

## Improving Samsara

Ask Samsara to “list pending RSI items for this project.” The default `suggest` mode only flags items. Choose `manual` to skip automatic checks. With explicit grants and host support, `delegate` can send one item to a read-only background worker on the first eligible task. Each item has one owner across sessions. See [requirements and recovery](skills/samsara/references/rsi.md).

Try “Two reviews missed the same side effect. Do we need another rule?” Samsara [checks the cause](skills/samsara/references/improvement-strategies.md) before suggesting a change. It can recommend keeping or retiring guidance. A shorter prompt alone cannot establish that a safeguard still works.

## Verification

Try “The PR was rebased. Which results still apply, and who checked them?” Samsara checks [each claim against the current candidate](skills/samsara/references/evidence-validity.md). For a payment retry, an [independent check](skills/samsara/references/independent-verification.md) can use settled charges to catch a duplicate that two successful responses would hide.

Try “A user can change an order from one item to two. What cases did I miss? Plan only.” Samsara can [expand the example](skills/samsara/references/scenario-expansion.md), identify decisions the project already covers and show where different policies would affect the user. Confirmed behavior guides tests and, when useful, formal checks.

Try “Check that adding GET /health preserved existing routes.” The [verification playbook](skills/samsara/playbooks/verification.md) starts with the failure to catch, selects checks for that risk and reports the evidence and remaining gaps. A few HTTP requests can expose an overly broad route. Other claims may need concurrency tests, fault injection, measurements or a combination of methods.

For optional formal checks, ask Samsara to check a named invariant in a standalone TLA+ model or audit a Lean theorem. [Formal verification](skills/samsara/tools/formal-verification/TOOL.md) uses preinstalled TLA+ tools 1.7.4 with Java, or Lean 4.34.1. Run only trusted files in an approved environment. Model checks and proofs have their own scope. Keep implementation tests.

## Development

Use the Python version in `.python-version` and uv. The browser tests require Chromium.

```sh
uv sync --locked
source .venv/bin/activate
uv run pre-commit install
uv run playwright install chromium
uv run pytest
uv run pre-commit run --all-files
```

Install the Git hook once per clone so Gitleaks checks staged changes before each local commit. CI skips Gitleaks. To scan local history separately, run `uv run pre-commit run --hook-stage manual gitleaks-history --all-files`.

See [Samsara verification](changes/2026-12-25_samsara-v2/evaluation-environment.md) for offline checks and opt-in Docker trials.

## Release metadata

`.claude-plugin/marketplace.json` is the version source of truth. Only run sync-version when preparing an intentional version change. Check the metadata from an activated project environment.

```sh
uv run -m tools.release.commands sync-version --check
uv run -m tools.release.commands check-version
```
