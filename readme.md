# NanoMemory

Markdown-backed memory for AI agents. Three stores, one Python script, no database.

## Design

Most agent memory systems over-engineer the storage layer. NanoMemory takes the opposite approach: memory is just plain Markdown files that agents and humans can read, edit, and version directly. The model reads a file and extracts what it needs — the same way it reads source code.

Three stores cover the common cases:

| Store | Scope | What to put here |
|---|---|---|
| **Working** | Per-project | Current goals, blockers, next steps, in-progress decisions |
| **Episodic** | Global | Completed tasks, meetings, time-bound events |
| **Semantic** | Global | User preferences, stable conventions, durable project facts |

## Limits

Kept intentionally small so memory stays signal, not noise:

- Working memory: **20 entries** per project
- Episodic / semantic: **50 entries** each
- Every entry: **200 characters max** (~100 CJK / ~200 English words)

The CLI warns when a store exceeds its limit.

## Entry Format

```
YYYY-MM-DD HH:MM:SS: memory content.
```

Timestamps are second-precision so each entry is uniquely addressable for deletion.

## File Layout

```
memory/
  working/<project>/working.md
  episodic/episodic.md
  semantic/semantic.md
```

## Usage

```bash
# Initialize
python nanomemory/scripts/memory.py init

# Read
python nanomemory/scripts/memory.py read --store working --project my-app
python nanomemory/scripts/memory.py read --store episodic
python nanomemory/scripts/memory.py read --store semantic

# Write
python nanomemory/scripts/memory.py write --store working --project my-app --text "Refactoring auth module; next: update tests."
python nanomemory/scripts/memory.py write --store episodic --text "Shipped v1.2 to production."
python nanomemory/scripts/memory.py write --store semantic --text "User prefers concise bullet-point summaries."

# Delete by timestamp (repeat --timestamp for batch delete)
python nanomemory/scripts/memory.py delete --store semantic --timestamp "2026-05-09 14:23:01"
python nanomemory/scripts/memory.py delete --store episodic --timestamp "2026-05-09 14:23:01" --timestamp "2026-05-08 09:11:44"
```

Pass `--from-file <path>` instead of `--text` to read content from a file, or `--from-file -` for stdin.

Pass `--memory-root <path>` to use a memory directory other than `./memory`.

## Compact (merge entries)

To consolidate several working memory entries into one, write the merged entry first, then delete the originals by timestamp:

```bash
python nanomemory/scripts/memory.py write --store working --project my-app --text "Auth refactor done; integration tests next."
python nanomemory/scripts/memory.py delete --store working --project my-app \
  --timestamp "2026-05-09 10:00:00" \
  --timestamp "2026-05-09 11:30:00"
```

## Agent Workflow

1. **Before responding** — read working memory for the current project.
2. **After each turn** — decide what's worth keeping. Write concise entries; skip anything derivable from the filesystem or git history.
3. **When working memory gets noisy** — promote durable facts to episodic/semantic, delete stale entries, or consolidate related entries.
4. **When recalling** — read the relevant store and extract the information directly.

See [nanomemory/SKILL.md](nanomemory/SKILL.md) for the full agent skill definition and [nanomemory/references/memory-model.md](nanomemory/references/memory-model.md) for detailed guidance on choosing memory types.

## Requirements

Python 3.8+, no dependencies.
