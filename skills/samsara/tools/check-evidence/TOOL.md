# Check evidence

Read only. Fix the required claims, criteria source, target snapshot (including local changes), inputs and conditions independently of the proposed answer. Validate the checker on a known good and a known bad case first. Withdraw conclusions if either control is misclassified.

- Verify each observation's source, execution, snapshot, metric, unit and scope. Reject skipped cases, author-only assurances, agreement without evidence, stale results, changed criteria, and exit codes without observations. Preserve gaps and continue checking for counterexamples.
- Any valid counterexample fails its claim. Otherwise missing or conflicting necessary evidence means unknown. Pass only within the verified scope. An empty requirement set is unknown. Aggregate all claims in order of precedence **fail > unknown > pass**, retaining every gap.
- Return `verdicts` with `claim`, `status`, `evidence`, `gaps` per claim, plus `overall` and remaining gaps.

Supply independent criteria, requirements, evidence and snapshot to the [checker](scripts/check.py). Use `==` for typed equality. Use `<=` for a finite numeric limit with the same nonempty `conditions.method` and matching conditions on the requirement and observation.

For a series, both sides must specify the same `conditions.statistic` (`max`, `min` or `last`). Reference an included numeric trace by `#/traces/<id>`. The tool recomputes the statistic. A metric name carries no sampling semantics. Do not infer missing conditions from the answer. Verify source independence and collection coverage separately.

Check [reach and calibration](../../principles/evidence.md) before using the result. Supply separate required claims for independently observed prerequisites. A missing prerequisite leaves the affected conclusion unknown. A rejected control invalidates the check and does not by itself demonstrate a product failure.

Stop at the verdict. Never modify criteria, take corrective action or authorize adoption.

## Request format

Consult the [v1 input schema](input.schema.json) when composing a request. Send the integer literal `1` for `v`. The launcher rejects `1.0`, duplicate keys, non-finite numbers and requests over 1 MiB. Missing evidence can still yield `unknown` for a valid request. Never invent missing values.

## Structured example

Follow the [runtime contract](../../references/runtime.md). Run `/bin/sh "$SKILL_ROOT/scripts/run.sh" check-evidence`.

Input on stdin

```json
{"v":1,"input":{"requirements":[{"claim":"target","metric":"duration","unit":"ms","op":"<=","limit":10,"conditions":{"method":"replay","statistic":"max"}}],"criteria":{"source":"spec#target"},"evidence":[{"source":"#/traces/A","snapshot":"A","metric":"duration","unit":"ms","conditions":{"method":"replay","statistic":"max"},"value":12,"claim":"target","kind":"observation","status":"ran"}],"snapshot":"A","traces":{"A":[8,12,7]}}}
```

Expected stdout

```json
{"v":1,"op":"check-evidence","status":"ok","result":{"verdicts":[{"claim":"target","status":"fail","evidence":["#/traces/A"],"gaps":[]}],"overall":"fail","gaps":[]}}
```
