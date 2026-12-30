# Delegate

Use when the main agent wants a host-provided agent to do part of an authorized task. Follow the [delegation principle](../principles/delegation.md).

Before preparing the brief, check [agent security](../references/agent-security.md). Where isolation is required, confirm it with the host before dispatch. Withhold sensitive work if credentials or external actions cannot be restricted. A worker's assurances cannot establish the boundary.

## Needs

- **request**: `operation_id`, input `snapshot`, `action`, `role`, `model`, `effort`, `tools`, `writes` (relative paths), `budget`, completion `evidence`; optional ordered `fallbacks`.
- **capabilities**: from the host: `source`, `host_version`, `queried_at`, `candidates` (model, effort, tools), `unknown` items.
- **grants**: `source` (not the delegate), allowed `actions`, `tools`, `paths`, remaining `budget`.
- **active**: unfinished operations with `operation_id` and `writes`.

## Steps

1. Resolve aliases and links against the actual checkout. Use canonical relative POSIX paths, including active writes. If exclusivity cannot be enforced, serialize writes. Re-fetch capabilities and grants from the host now. Do not reuse an earlier list.
2. Use the [runtime contract](../references/runtime.md) for `dispatch-preflight` with request, capabilities, grants and active. The [check](../scripts/dispatch/preflight.py) cannot issue grants.
3. Branch on `decision`:
   - `allow`: send exactly `selected` and the request fields to the host. A listed downgrade already passed every limit.
   - `deny`: do not send. Report `reasons`; narrow the request or ask the user for authority.
   - `unknown`: do not send. Re-query what is missing or stale, then repeat from step 1.
4. After the host answers (or does not), run `dispatch-record-reply` with request, selected and reply and keep the result with the operation.
5. If there is no reply or `status` is `unknown`, the operation stays active. Resume by the same `operation_id` after verifying effects; never resend under a new id.

## Stop

Stop on deny, on a second unknown for the same gap, or when the budget is spent. Never start another agent without authorization; the preflight does not call the host.

## Return

Decision and reasons, requested vs effective configuration with differences, the Effect record, and what remains unverified (for example: a test double proves nothing about a real host).

## Example

Grants allow `edit` under `src/a`; active op `op-1` writes `src/a/x.py`. Request `op-2` writes `src/a`. Result: `deny`, reason "overlaps active op-1". Change the request to `src/b`, verify an existing grant for `src/b`, rerun: `allow`.
