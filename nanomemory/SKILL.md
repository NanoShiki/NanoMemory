---
name: nanomemory
description: Markdown-backed working, episodic, and semantic memory for agent skills. Use when an agent needs to read project working memory before responding, remember useful content after a conversation turn, record events, prune stale memories, or store user preferences and project facts.
---

# NanoMemory

## Overview

Use NanoMemory to maintain three Markdown memory stores for an agent: project-scoped working memory, one global episodic memory file, and one global semantic memory file. The bundled script is the source of truth for creating, reading, writing, and deleting memory files.

Resolve script paths relative to this skill directory. Run commands from the user's active workspace unless they provide a different `--memory-root`.

## Memory Workflow

- Before each model response, read working memory for the current project when a project name is known.
- After each conversation turn, decide whether anything should be remembered. If yes, extract concise memory content and write it with the script.
- When writing working memory, decide whether stale working memory should be deleted and whether any working memory should be promoted to episodic or semantic memory.
- Before context compression or handoff, promote durable events/facts to episodic or semantic memory as needed, prune stale long-term memories if necessary, then consolidate working memory entries by writing a merged entry and deleting the originals.
- When the user asks you to recall something or when long-term context would help, read the relevant memory file and extract the information yourself.

## Memory Types

- Working memory: short, project-specific state such as current goals, compressed context, blockers, decisions in progress, and next steps. Keep it concise because it may be loaded into context often.
- Episodic memory: global event history such as meetings, completed work, decisions made at a point in time, and notable actions.
- Semantic memory: global stable facts such as user preferences, recurring constraints, project facts, domain knowledge, and long-lived conventions.

If a fact is both current-project state and long-term knowledge, write a concise version to working memory and a durable version to semantic memory.

All memory entries use this simple line format:

```text
YYYY-MM-DD HH:MM:SS: memory content.
```

## Hard Limits

- Working memory: max **20 entries** per project.
- Episodic and semantic memory: max **50 entries** each.
- Every entry: max **200 characters** (~100 CJK characters or ~200 English words).

When a limit is exceeded, use `delete` to remove stale entries, or consolidate multiple related entries into one before appending a new one. The script will warn when a file exceeds its limit.

## What NOT to Write

Do not store:

- Code snippets, file contents, or anything readable directly from the filesystem.
- Information already in git history or derivable from `git log` / `git blame`.
- Temporary state that only matters within the current conversation turn.
- Secrets, credentials, API keys, or private keys.
- Verbose transcripts or step-by-step logs — extract only the durable fact or decision.
- Anything already documented in CLAUDE.md or project README files.

## Project Naming

Use the **basename of the working directory** as the project name (e.g., if the workspace is `/home/user/my-app`, use `my-app`). This ensures working memory is consistently located across sessions. Only use a different name when the user explicitly specifies one.

## Commands

The memory root defaults to `./memory` in the current working directory. Pass `--memory-root <path>` to use another location.

```bash
python nanomemory/scripts/memory.py init

# Read
python nanomemory/scripts/memory.py read --store working --project my-app
python nanomemory/scripts/memory.py read --store episodic
python nanomemory/scripts/memory.py read --store semantic

# Write (append)
python nanomemory/scripts/memory.py write --store working --project my-app --text "Implemented CLI skeleton; next step is testing."
python nanomemory/scripts/memory.py write --store episodic --text "Shipped v1.0 to production."
python nanomemory/scripts/memory.py write --store semantic --text "User prefers concise bullet-point summaries over prose."

# Delete entries by timestamp (repeat --timestamp to delete multiple at once)
python nanomemory/scripts/memory.py delete --store working --project my-app --timestamp "2026-05-09 14:23:01"
python nanomemory/scripts/memory.py delete --store episodic --timestamp "2026-05-09 14:23:01" --timestamp "2026-05-08 09:11:44"
python nanomemory/scripts/memory.py delete --store semantic --timestamp "2026-05-07 10:00:00"
```

Use `--from-file <path>` instead of `--text` for longer memory bodies. Use `--from-file -` to read the body from standard input.

## File Layout

NanoMemory creates this layout under the memory root:

```text
memory/
  working/<project>/working.md
  episodic/episodic.md
  semantic/semantic.md
```

Working memory is project-scoped. Episodic and semantic memory are global single files.

## Writing Rules

- Store only information likely to help future work.
- Prefer concise, concrete entries over verbose descriptions.
- After writing working memory, delete stale entries or consolidate related entries (write a merged entry, then delete the originals) if the file is getting noisy.
- Promote completed events to episodic memory and stable facts/preferences to semantic memory when they should outlive the current project state.
- Before appending episodic or semantic memory, read the relevant file and delete any obsolete or contradicted entries with `delete --store <store> --timestamp <ts>`.

## Reference

Read `references/memory-model.md` when you need more detail on choosing memory types and compaction behavior.
