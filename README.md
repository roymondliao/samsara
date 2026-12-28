# Samsara V2

[繁體中文](README.zh-TW.md)

Samsara is a harness for collaboration between people and coding agents.

1. **Before Coding — Do the right thing.** Agree on the problem, project constraints and how to recognize success.
2. **After Coding — Verify the right thing was done.** Check the implementation against those criteria and show what the evidence covers and what remains uncertain.
3. **Continuous Improvement — Get better over time.** Use corrections and missed defects to improve project tests and identify reusable improvements to how agents work.

The coding agent uses the project's language, framework and tools to implement the change. Samsara supplies decision criteria through Principles, coordinates work through Playbooks and offers reusable tools through Skills.

**Development preview** — [Samsara](skills/samsara/SKILL.md) is the only public skill. Ask it to compare observations or check evidence directly. The plugin and `npx skills add . --skill samsara` from the checkout root include the data tools and the optional formal verification interface. Skills are authored in English and respond in the user’s language. Native subscription trials remain unverified. See the [implementation review](changes/2026-12-25_samsara-v2/implementation-review.md) for scope.

- [Acceptance results and gaps](changes/2026-12-25_samsara-v2/acceptance.md)
- [Product requirements](changes/2026-12-25_samsara-v2/requirements.md)
- [System design](changes/2026-12-25_samsara-v2/system-design.md)
- [Design baseline](docs/v2/07-design-baseline.md) and [discussion site](docs/v2/html/README.md)

## Running tools

Planning and discussion require no Python setup. On macOS and Linux the bundled launcher uses local CPython 3.12–3.14 for comparison and evidence checks, and 3.14 for the other data operations. No third-party Python packages are needed. If Python is missing, ask Samsara to prepare the environment and resume the comparison. Downloads require permission. The launcher never installs software. Storage and background work also need a trusted host integration. See the [runtime contract](skills/samsara/references/runtime.md).

## Improving Samsara

Ask Samsara to “list pending RSI items for this project.” The default `suggest` mode only flags items. Choose `manual` to skip automatic checks. With explicit grants and host support, `delegate` can send one item to a read-only background worker on the first eligible task. Each item has one owner across sessions. See [requirements and recovery](skills/samsara/references/rsi.md).

## Verification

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
