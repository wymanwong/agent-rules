---
name: batch-rewrite
description: Rewrite many text items under one shared tone, length, and format policy. Use when the user asks for 批次改寫, batch rewrite, bulk tone change, or multi-item copy editing.
---

# Batch Rewrite（批次改寫）

Apply the prompt in [prompt-templates/05_批次改寫.md](../../prompt-templates/05_批次改寫.md).

## Instructions

1. Lock a single style spec (tone, audience, length, must-keep facts) before rewriting.
2. Rewrite each item independently; do not merge items unless asked.
3. Do not invent promises, numbers, or dates; mark gaps with［待補］.
4. Preserve product names, links, and code unless the rules require translation.
5. Default to Traditional Chinese unless a target language is specified.

## Examples

- `/batch-rewrite 改成簡潔商務語氣` + numbered paragraphs → `### 1`…`### N` results.
- “把三封客訴回覆統一成溫和但明確的語氣” → one spec block + three rewrites.
