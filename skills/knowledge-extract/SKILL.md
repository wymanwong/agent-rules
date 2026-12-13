---
name: knowledge-extract
description: Distill long text, notes, meetings, or docs into reusable knowledge cards with evidence, actions, terms, and open questions. Use when the user asks to summarize, extract insights, 知識提煉, or turn material into durable notes.
---

# Knowledge Extract（知識提煉）

Apply the prompt in [prompt-templates/01_知識提煉.md](../../prompt-templates/01_知識提煉.md).

## Instructions

1. Treat user-provided material (paste or `@file`) as the only evidence base.
2. Follow the template rules: label [事實] vs [推論], never invent missing facts, mark gaps as「材料未涵蓋」.
3. Emit the template’s Markdown sections in Traditional Chinese unless the user requests another language.
4. If `$ARGUMENTS` / the user message is empty, ask once for the source material and optional focus question, then stop.

## Examples

- `/knowledge-extract` with a meeting transcript → one-line summary, 3–7要点, action list, glossary, open questions, tags.
- “幫我知識提煉呢份 PR 討論” → same structure grounded only in the thread.
