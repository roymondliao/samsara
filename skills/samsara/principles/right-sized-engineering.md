# Choose the simplest design that keeps its promises

Apply Occam's razor when a change adds lasting complexity or removes a safeguard. Among designs that meet the same requirements and invariants, prefer the one that leaves users and maintainers with the least work. A clear local edit needs no alternatives report.

1. Name the outcome, who depends on it and a failure that must remain impossible or detectable. Trace the existing path first. Can reuse, deletion or a narrower change deliver the outcome?
2. Remove each proposed layer, dependency, setting or copy of state in turn. Which current behavior, protection or maintenance need breaks? For a new prerequisite, identify its [first consumer](foundational-thinking.md). Defer speculative uses until a concrete trigger appears.
3. Challenge each viable option with the same input and failure. Eliminate any that lose a required guarantee, including compatibility, privacy, safe recovery or independent verification. Ask who would still catch a missing result after simplification.
4. Compare what remains. Count decisions callers must make, concepts maintainers must learn, sources of truth to reconcile, failure consequences and the work to reverse the choice. A shorter diff can leave more work elsewhere.

Give the decision, the decisive tradeoff and what would change it. Stop when the remaining complexity has a job. In review, connect a proposed simplification to an actual cost and show how the smaller design preserves behavior.

For example, a report read by two screens can use one query. A second stored copy adds refresh and repair work. If the report must later show exactly what a customer signed, a mutable query loses that guarantee. Preserve the signed snapshot and verify that later edits leave it unchanged.
