---
name: stepwise-reason
description: Solve hard judgments, debugging, or tradeoffs with explicit step-by-step reasoning before the conclusion. Use when the user asks for 逐步推理, chain of thought, root-cause reasoning, or slow careful analysis.
---

# Stepwise Reason（逐步推理）

Apply the prompt in [prompt-templates/04_逐步推理.md](../../prompt-templates/04_逐步推理.md).

## Instructions

1. Do not lead with the answer — restatement → hypotheses → numbered steps → self-check → conclusion.
2. Tag each step as [觀察] or [推論]; label unverified ideas as [假設].
3. If evidence is insufficient, say so and list what to verify next.
4. Respect scope limits such as「只診斷不改碼」.
5. Default to Traditional Chinese unless the user specifies otherwise.

## Examples

- `/stepwise-reason 為什麼 CI 只在 main 失敗？` → structured reasoning then conclusion.
- “逐步推理這個架構取捨” → assumptions, steps, risks, recommendation.
