# Run a bundled operation

Use this for a selected structured operation or explicit setup. No probing on install, ordinary planning or unrelated work. Use the active host-provided installation, never a guessed checkout. The relative [launcher](../scripts/run.sh) and [runner](../scripts/runtime.py) belong to that same copy.

## Invoke

1. Confirm command and data access. Resolve the directory containing the active SKILL.md to an absolute path. In the examples, `SKILL_ROOT` stands for that path, not a presumed environment variable. Pass paths as quoted arguments.
2. Run `/bin/sh "$SKILL_ROOT/scripts/run.sh" <operation>` with one UTF-8 JSON object on stdin, at most 1 MiB. Use a data channel, never interpolate input into shell syntax, argv or generated code. If the host cannot send it safely, report the gap. Do not create project files or copy sensitive data into diagnostics.
3. Require exactly one complete JSON response with `v: 1`, the same `op`, and an exit code consistent with its status. For exit 0 require `status: ok` and interpret `result`. A comparison can be incomparable, a verdict unknown or failed, a dispatch denied, or an exchange blocked. Verify the source and snapshot independently before using any result.
4. Exit 2 means invalid input or operation. Exit 3 means a missing or unsafe resource. Exit 127 with a matching `blocked` response and `runtime_missing` means no compatible interpreter. A shell error, timeout, truncated output or mismatch is unverified. Never infer a verdict or repeat a possible side effect.

The envelope is `{"v":1,"input":{...}}`. Only use the named operations below. Supply the listed fields inside `input`. Preserve the actual execution evidence, not just the expected output.

| Operation | Input | Boundary |
|---|---|---|
| `compare-observations` | [Two observations and traces](../tools/compare-observations/TOOL.md) | Delta only |
| `check-evidence` | [Rules, sources and snapshot](../tools/check-evidence/TOOL.md) | Scoped verdicts |
| `dispatch-preflight` | [request, capabilities, grants, active](#dispatch-data) | Check supplied data only. No dispatch |
| `dispatch-record-reply` | request, selected, reply (null if lost) | Compare requested and effective settings |
| `judge-validate` | [spec, response](judge.md) | Validate answers. Cannot certify independence |
| `evaluation-prepare` | [snapshot, allowed, artifacts](../scripts/evaluation/exchange.py) | Prepare approved references locally |
| `evaluation-match` | snapshot, response, optional local | Match a result. No external calls |

## Dispatch data

These compatibility checks validate supplied records. They never start a worker or grant authority. Ordinary native collaboration needs neither operation. The RSI inbox uses the same [checks](../scripts/dispatch/preflight.py) internally for background proposals.

- The host supplies `capabilities` (source, host_version, queried_at, candidates with model, effort and tools), `grants` (source, actions, tools, paths and budget) and `active` operations (operation_id and writes). Keep missing or stale information unknown.
- A structured `request` identifies operation_id, snapshot, action, role, model, effort, tools, writes, budget and evidence. For RSI the inbox builds it. An allowed request proves no execution.

## Prepare only when needed

- Probe only requested operations. For general setup check comparison and evidence checking. A compatible 3.12 or 3.13 installation needs no upgrade for those two tools.
- Use `/bin/sh "$SKILL_ROOT/scripts/run.sh" --probe <operation>` for explicit setup and after a change. Require exit 0, `probe: true` and the actual CPython version. This checks loading, not the business result.
- macOS and Linux require a POSIX shell. Comparison and evidence checks accept CPython 3.12, 3.13 or 3.14. Other operations require 3.14. The launcher searches standard system locations on the host PATH and, if available, local uv-managed installations offline. It never installs dependencies, activates a project venv or modifies the plugin.
- If a foreground task needs a missing interpreter, confirm the gap and explain the proposed download, provider and destination. Use existing explicit permission if it covers the change. Otherwise offer assisted setup, self-setup or skipping. Do not prompt during background maintenance or after a refusal.
- Example in the user's language — “I can use uv to download Python 3.14 into your user account without changing this project or PATH. May I do that and resume the comparison?” If the user prefers to prepare it themselves, give the applicable command and recheck when ready.
- With permission and a trusted uv installation, use `uv python install --no-config --no-bin 3.14` from a neutral directory with default user storage and trusted download settings. Check for custom mirrors or installation overrides first. Do not change PATH, the project, the plugin or shell settings. Without uv, follow the user's approved Python provisioning method. Do not silently add a package manager or elevate privileges.
- Probe again. On success resume only the still-authorized, unchanged read-only request that never started, once. For setup alone report readiness and stop. If setup fails, report what changed, the gap and remaining work. Do not loop or treat installation as permission to write, delegate or adopt.

## Optional formal verification

For an authorized standalone model or theorem use [formal verification](../tools/formal-verification/TOOL.md). Its explicit `--formal` mode takes file paths and target names, requires Python 3.14 and separately provisioned verifiers, and runs outside the seven JSON operations. Do not send source text on stdin. Do not invoke it for routine checks.

## Host-only operations

[Samsara memory](../principles/memory.md), independent judging and RSI claims, background dispatch, trials and recovery require a trusted host caller with scoped storage, grants and verifiable callbacks. The shell interface cannot supply them. Do not construct Python snippets, invent receipts, or assert authorization in JSON. Without a trusted caller, return a scoped finding or proposal without side effects. Keep uncertain jobs claimed and reconcile before retrying.
