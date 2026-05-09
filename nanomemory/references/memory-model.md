# NanoMemory Memory Model

NanoMemory stores agent memory as plain Markdown so agents and humans can inspect, edit, and version it without a database.

Every memory entry should use this line format:

```text
YYYY-MM-DD HH:MM:SS: memory content.
```

## Working Memory

Working memory is short-term, project-scoped state. Keep one file per project at `memory/working/<project>/working.md`.

Store:

- Active goals and next steps.
- Current implementation state.
- Blockers and unresolved decisions.
- Condensed context that should be reloaded frequently.

Read working memory before each model response when the project is known. After each conversation turn, decide whether new progress, blockers, or condensed context should be written.

When new working memory is written, decide whether older entries are obsolete and should be deleted with `delete --store working --project <name> --timestamp <ts>`, and whether any content should be promoted to long-term memory. Do not store long transcripts. Keep working memory under 20 entries.

## Episodic Memory

Episodic memory is global event history. Store it in one file at `memory/episodic/episodic.md`.

Store:

- Meetings and user conversations.
- Completed tasks.
- Debugging sessions.
- Time-bound decisions or milestones.

Before appending, read the existing file and delete stale or invalid entries with `delete --store episodic --timestamp <ts>` if needed. Keep episodic memory under 50 entries.

## Semantic Memory

Semantic memory is global durable knowledge. Store it in one file at `memory/semantic/semantic.md`.

Store:

- User preferences.
- Project facts.
- Stable technical decisions.
- Domain knowledge that should outlive one task.

Before appending, read the existing file and delete stale or invalid entries with `delete --store semantic --timestamp <ts>` if needed. Keep semantic memory under 50 entries.

## Promotion and Cleanup

Before compacting working memory, decide whether any content should be promoted:

- Promote events and completed work to episodic memory.
- Promote stable facts, preferences, and conventions to semantic memory.
- Delete long-term memory entries that are obsolete, contradicted, or no longer useful with `delete --store <episodic|semantic> --timestamp <ts>`.
- Keep only concise current state and next steps in working memory. To consolidate entries, write a merged entry then delete the originals by timestamp.
