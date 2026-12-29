# Select context and hand off memory

For a project progress question or a delivery handoff, use [project tracking](../references/project-tracking.md) with the authorized project records. A status-only request ends with the current evidence, blockers and next step. No persistent memory is required.

Memory access requires a [trusted host caller](../references/runtime.md#host-only-operations) and an authorized isolated storage root. Without them, work from current evidence and leave proposed updates in the conversation. Do not access a live HOME store.

Use at session start, on task switch, when resuming after interruption or compaction, or when context approaches host capacity. Apply [memory.md](../principles/memory.md), [evidence.md](../principles/evidence.md), and [handoff.md](../principles/handoff.md). Do not enable unapproved background hooks or persistent preference updates.

**Inputs:** current task route and grants from [SKILL.md](../SKILL.md), memory snapshot from [store.py](../scripts/memory/store.py), confirmed `project_id` (if any), host context limit, generation reserve, and token visibility.

1. **Load minimal active context.** Exclude disputed entries and unconfirmed `notes` first. Read active `profile` and `long-term` records relevant to the task. Confirm `project_id` before reading `project` memory on demand; never cross project boundaries or match by display name alone. Inject only collection name and relevant `content`, fetching `id` or timestamps only when editing, reconciling, or checking staleness.
2. **Flag dormant or stale items.** Keep aged project records queryable, but mark dormant entries (for example, idle past the recheck window) as needing verification against current files or git history before relying on them.
3. **Recover pending work with minimal state.** In a new session, reconstruct only the goal, active grants, key decisions, open gaps, pending items, and artifact locations. Do not replay full transcripts or redo completed work.
4. **Budget capacity and compaction.** Use `400,000` tokens as the design trigger, bounded by host capacity: `effective_trigger = min(400_000, host_limit - generation_reserve)`. Reduce or compact early when remaining headroom reaches `generation_reserve`; never wait for 400k on a smaller host window. Size phases and keep raw payloads out of the main thread when context tightens. If host token count or limit is unavailable, report `unknown`—never substitute `0` or file-byte proxies as host tokens, and never claim compaction occurred unless it actually happened.
5. **Re-enter safely after compaction.** Preserve current grants, goal, decisions, open gaps, completed operation IDs, and evidence locations across compaction. On re-entry, verify inherited claims against real artifacts; keep matching evidence, recheck changed revisions, and never re-execute completed side effects or extend authority. Distinguish interpretation corrections from goal changes per [handoff.md](../principles/handoff.md).

**Stop and return:** loaded collections (with revisions and `project_id`), excluded or stale items with gaps, capacity status (`ok`, `compact_needed`, `compacted`, or `unknown`), and the preserved handoff state. Stop any project-specific load when `project_id` cannot be confirmed.
