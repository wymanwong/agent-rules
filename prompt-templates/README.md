# Prompt Templates

Portable daily prompt arsenal (Traditional Chinese bodies) for Claude Code / Cursor.

| File | Skill / slash | Purpose |
|------|---------------|---------|
| `01_知識提煉.md` | `knowledge-extract` · `/knowledge-extract` | Distill material into reusable knowledge cards |
| `02_角色扮演.md` | `roleplay` · `/roleplay` | Stay in a named role and scene |
| `03_結構化產出.md` | `structured-output` · `/structured-output` | Fixed-schema Markdown / JSON output |
| `04_逐步推理.md` | `stepwise-reason` · `/stepwise-reason` | Explicit step-by-step reasoning before conclusions |
| `05_批次改寫.md` | `batch-rewrite` · `/batch-rewrite` | Batch rewrite under one style policy |

## Install to Claude Code home

```bash
./install-prompt-templates.sh
```

This copies the five files to `~/.claude/prompt-templates/` and optionally links matching slash commands under `~/.claude/commands/`.

## Notes

Bodies are original reusable templates aligned to the five daily-use categories (知識提煉、角色扮演、結構化產出、逐步推理、批次改寫). They are not a verbatim copy of any third-party book chapter.
