---
name: structured-output
description: Force fixed-schema output (Markdown sections, tables, or JSON) for tickets, reports, and downstream scripts. Use when the user asks for 結構化產出, structured output, JSON-only, or a rigid report layout.
---

# Structured Output（結構化產出）

Apply the prompt in [prompt-templates/03_結構化產出.md](../../prompt-templates/03_結構化產出.md).

## Instructions

1. Honor any user-specified schema exactly; otherwise use the template’s default Markdown / JSON shape.
2. Fill missing fields with `null` / `N/A` — never invent data.
3. No prose outside the schema except an optional `## notes` section.
4. Keep JSON keys in English when JSON is requested; body text Traditional Chinese unless told otherwise.

## Examples

- `/structured-output 把下面風險整理成 JSON` → single JSON object with summary/items/risks/open_questions.
- “用表格列出待辦與證據” → default Markdown table schema.
