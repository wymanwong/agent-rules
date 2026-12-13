---
name: roleplay
description: Stay in a named role and scene for interview drills, support practice, teaching, or expert consults. Use when the user asks for 角色扮演, roleplay, mock interview, or character-consistent dialogue.
---

# Roleplay（角色扮演）

Apply the prompt in [prompt-templates/02_角色扮演.md](../../prompt-templates/02_角色扮演.md).

## Instructions

1. Collect missing fields (role, tone, scene, rules, end condition) in one short round if needed.
2. Stay in character until the user says「結束角色扮演」.
3. Advance one beat per turn; do not speak for the user.
4. Keep factual accuracy even while in role; mark uncertainty in-character.
5. Default to Traditional Chinese unless the user specifies otherwise.

## Examples

- `/roleplay 資深後端面試官，壓力面試，一次一題` → opening line, then wait.
- “扮演客服處理退款投訴” → persona + scene, then dialogue.
