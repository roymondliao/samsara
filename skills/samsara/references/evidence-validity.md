# Can an earlier observation support this decision?

Compare one claim at a time. Keep the original observation and its provenance intact. Never relabel a run with a newer revision.

1. Identify the claim, criterion, original result and how it was obtained. Find the actual artifact or service exercised, including local changes, base, configuration, inputs and checker. Compare only dependencies that could change the answer.
2. Identify what changed and how it could reach the observation. Check both the behavior and the ability to detect a violation. A change to a test can invalidate a verdict even if the product is unchanged.
3. **Reuse** only when the relevant contract, behavior, conditions and detection still match. Cite the comparison. **Recheck** affected claims on the current candidate, including any mandatory fresh checks. If equivalence cannot be established and no new observation is available, report **unknown** and the smallest missing check.

When a check requires an exact snapshot, a mismatch still needs a current observation. An equivalence argument cannot override the check or turn its unknown result into a pass.

Keep an applicable counterexample visible even when other evidence is missing. A failure on an older version is a regression case to replay when the affected path changes. It does not decide the new result by itself.

## When commits move

Compare the old and new base-to-head changes and the integrated result. For a rebased commit, `git patch-id --stable` on each diff can help locate the corresponding change. A match can hide whitespace differences and says nothing about a changed base, dependencies or runtime. Inspect the actual artifacts or rerun the affected path. Never waive checks required for the current head or merge candidate.

## Examples

| Change | What survives |
|---|---|
| A release changes only the package manifest | An unchanged resource can retain its content check. Verify package selection and loading again if the manifest controls them. |
| A benchmark uses a new data set | Preserve the old measurement with its conditions. Remeasure both variants under comparable conditions before claiming improvement. |
| The implementation changes but the formal model, assumptions and proof inputs stay fixed | Keep the result for the model. Recheck the implementation against the modeled behavior. |
