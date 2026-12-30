# Operational judgment

Run deterministic checks first. For residual questions, fix a spec before asking. The caller retains criteria version, snapshot, source links, actual model, effort, cache policy and usage. Confirm a separate, fresh subagent context with host evidence. Missing independence blocks the call. Never substitute the main agent's assessment.

Send only `state` and `questions`. Include allowed values in each question. Strip model names, candidate labels, expected answers, scoring hints and unrelated history. Only a trusted host may [run the Judge](../scripts/judge/validate.py). Use [the runtime](runtime.md) operation `judge-validate` with the fixed spec and response to check the answer format. The isolation proof must include independent and fresh_context set to true, executor set to subagent and a verifiable evidence reference. A caller-provided assertion alone cannot establish independence.

Accept exactly `{"answers":{...}}` with all and only the question keys. A choice uses listed strings. A score is finite within its bounds, never a boolean. A predicate is boolean. Score and predicate permit null by default. Set allow_null explicitly to override. A permitted null means insufficient evidence. A refusal, truncation, duplicate key or wrong type is an error.

For a reusable failure, [distinguish possible causes](improvement-strategies.md#locate-the-failure) before drafting questions. Ask separately about cause, reproduction condition and alternative. Allow supported, contradicted or insufficient for each. Advance only if all three are supported. Keep every other valid result scoped to the task. Repeated summaries cannot establish recurrence.

When [comparing an instruction change](improvement-strategies.md#compare-the-effect), the caller verifies actual exposure and controls outside the blind payload. Judge only the residual behavior in the supplied state. Keep missing observations unknown. An independent answer cannot authorize a trial or adoption.

For calibration, disable caching and freeze inputs, criterion, model and effort. Vary one factor at a time. Swap order or paraphrase without changing meaning. Flag order-sensitive judgments and check verbosity bias. Report consistency, accuracy against independent answers, unknown rate and invocation errors separately. These are diagnostics, not adoption thresholds.
