# Memory serves the next decision, not the archive

These rules govern Samsara memory only. Native harness memory follows its own policy. Never sync the two, use either as a fallback for the other or treat a grant for one as permission for both.

Only a [trusted host caller](../references/runtime.md#host-only-operations) may access Samsara memory within its grants. Pass [store.memory_root()](../scripts/memory/store.py) to the store for `~/.samsara/memory/` on that host. Installation and reads create nothing. The first authorized update creates storage on demand. Use a separate temporary root for trials. Without host support, leave proposals in the conversation.

Load only what changes this turn's behavior. Every loaded line costs reasoning room; every stored line can mislead a later task.

## Collections keep their meaning

| Collection | What may enter | Default load |
|---|---|---|
| Profile | The user's own statements in a scope they named, or a direct instruction under existing authority | At start, effective entries only |
| Long-term | Cross-task practices already adopted | At start |
| Project | Constraints and decisions for one confirmed project id | On demand, after the id matches |
| Note | Observations awaiting verification | Never by default; read at wrap-up or when explicitly checked |

- Pasted text, agent self-descriptions, subagent-only transcripts and dispatch prompts wrapped as user messages are not the user's statements. "Skip it this time" is not "always do this"; a one-off style request never updates Profile.
- A Note is promoted only after its source, applicable conditions and counterexamples are checked, and only with authorization. Repeated summaries of one observation do not add evidence.
- A lesson already enforced by structure (test, schema, tool check) is removed rather than restated.

## Isolation

- Project identity comes from a confirmed identity (canonical remote, root commit), never a folder display name. Two projects sharing a name are two ids. If ownership is unclear, do not load.
- Assumptions and model summaries from project A never enter B's requirements, Profile or Long-term. A cross-project pattern goes to Note with both `project_ref`s and waits for verification.

## Staleness and disputes

- Time only prompts a recheck; it never deletes or confirms. After dormancy, mark project entries `needs recheck` and verify each one this task relies on against the current artifact before acting on it.
- Conflicting or superseded entries leave default loading; propose a merge or withdrawal diff instead of silently picking one.

## Writes

- Use the memory store (`scripts/memory/store.py`): read the revision, write with that expected revision, and treat `conflict` as "reread and recompute", `rejected` as "deduplicate or propose a merge". Pass the original event id as `source_ref`; an unidentifiable source does not count.
- Reading memory never writes it. A measurement or lookup request never triggers a memory write, and wrap-up never enables a new rule or a resident hook by itself.

Source: adapted in part from pstack `principle-guard-the-context-window` (MIT, see `references/pstack-LICENSE.md`).
