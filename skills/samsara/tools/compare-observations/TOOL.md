# Compare observations

Use when asked to verify measurement comparability or run this tool. For a difference between supplied numbers alone, answer at the entry. Never substitute arithmetic for a blocked or incomplete comparison.

Take a baseline and a candidate. Each needs a retrievable source, snapshot, metric, unit, conditions and finite numeric value. Take an optional list of explicitly controlled condition keys.

1. Verify sources, snapshots and coverage independently. Each observation must reference an included numeric series by `#/traces/<id>`, name its collection method in `conditions.method` and specify `conditions.statistic` (`max`, `min` or `last`). The [calculation](scripts/compare.py) recomputes that statistic. Metric names are project-defined.
2. Match metric, unit, method, statistic and condition keys. Use `allowed_changes` only for other deliberately varied conditions. Never convert units silently or guess how data was collected.
3. Return candidate minus baseline with units and sources for comparable inputs. Otherwise report the gaps without a delta. For a compliance decision the caller can separately [check evidence](../check-evidence/TOOL.md) against an independent criterion.

Stop after comparison. Never write files, judge compliance or trigger another workflow.

## Request format

Consult the [v1 input schema](input.schema.json) when composing a request. Send the integer literal `1` for `v`. The launcher rejects `1.0`, duplicate keys, non-finite numbers and requests over 1 MiB. A valid request can still yield `comparable: false`. Never invent missing values.

## Structured example

Follow the [runtime contract](../../references/runtime.md). Run `/bin/sh "$SKILL_ROOT/scripts/run.sh" compare-observations`.

Input on stdin

```json
{"v":1,"input":{"baseline":{"source":"#/traces/A","snapshot":"A","metric":"duration","unit":"ms","conditions":{"method":"replay","statistic":"max"},"value":12},"candidate":{"source":"#/traces/B","snapshot":"B","metric":"duration","unit":"ms","conditions":{"method":"replay","statistic":"max"},"value":9},"traces":{"A":[8,12,7],"B":[8,9,7]}}}
```

Expected stdout

```json
{"v":1,"op":"compare-observations","status":"ok","result":{"comparable":true,"delta":-3,"unit":"ms","sources":["#/traces/A","#/traces/B"]}}
```
