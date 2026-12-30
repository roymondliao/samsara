# Repair a reproducible defect

Fix the expected behavior, scope and baseline snapshot using the [evidence principle](../principles/evidence.md). An investigation ends with findings unless a change is authorized.

Before replaying a write, timeout or partial operation, [reconcile its effects](../principles/idempotency.md). Reproduce uncertain or destructive effects in isolation. Keep live retries and compensation within explicit authority.

1. Reproduce the deviation under controlled conditions. Preserve the trigger sequence and reproducible observations. For [sensitive data](../principles/sensitive-data.md), use synthetic fixtures and safe references. Keep restricted originals at their approved source. If reproduction fails, report what was ruled out and what is missing. A passing candidate alone cannot establish a repair.
2. Identify a falsifiable cause and an observation that distinguishes competing explanations. Check whether the triggering state is legitimate. Handle valid inputs where they fail. For an impossible state, trace its producer before adding retries, clamps or guards. Search for the same cause in adjacent paths. If two fixes sharing one premise fail the same check, pause. Write down that premise and test an observation that would differ if it were false before trying a third fix. Retain a failing example and a normal case that must still work. [Select a check](verification.md) that can distinguish the suspected cause from alternatives.
   If an earlier check passed, investigate why it missed the defect separately from the product cause. Replay the failing input with the old checker, locate the [verification gap](../references/oracle-testing.md) and strengthen the project check within scope. Confirm it detects the old failure before judging the fix.
   If the defect suggests a wider class of failures, [vary the triggering scenario](../references/scenario-expansion.md). Preserve the smallest failing history and avoid changing unrelated behavior.
3. Make the smallest justified change within scope. [Check readability](../principles/readable-code.md) at the failure branch. Update the snapshot and replay both cases under the same load, order and method. Reject fixes that merely disable all normal operations.
4. Check each required behavior, normal case and interaction against the contract. Use native results directly where sufficient. A smaller error can still violate the contract.
5. For structured checks as needed, [compare observations](../tools/compare-observations/TOOL.md) under fixed conditions or [evaluate explicit criteria](../tools/check-evidence/TOOL.md).

[Hand off](../principles/handoff.md) the counterexample, results, limits and recovery steps. Do not declare success with missing evidence or publish automatically.
