# Agent instructions

Shared skills live in `.agents/skills/`. Cursor and other agents load that folder. Claude Code reads the same folders through `.claude/skills`.

## Brain

The `brain/` directory is an Obsidian vault for persistent memory across sessions.

- Read brain files relevant to the task before acting.
- Write after mistakes, corrections, or notable codebase learnings.
- Keep one topic per file. Use directories with `[[wikilink]]` indexes.
- Delete outdated notes and stale artifacts.
