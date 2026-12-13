# Daily Skills

Agent Skill wrappers for the five prompt templates in `../prompt-templates/`.

| Skill directory | Triggers on |
|-----------------|-------------|
| `knowledge-extract/` | summarize, extract insights, 知識提煉 |
| `roleplay/` | roleplay, mock interview, 角色扮演 |
| `structured-output/` | structured output, JSON-only, 結構化產出 |
| `stepwise-reason/` | chain of thought, 逐步推理 |
| `batch-rewrite/` | batch rewrite, 批次改寫 |

Each folder contains a `SKILL.md` with YAML `name` + `description` frontmatter so Claude Code / compatible agents can auto-select the skill from the description.

Install with `../install-prompt-templates.sh`.