#!/bin/bash
# Install daily prompt templates + slash commands for Claude Code

set -euo pipefail

ROOT="$(cd "$(dirname "$0")" && pwd)"
SRC="$ROOT/prompt-templates"
DEST="${HOME}/.claude/prompt-templates"
CMD_DEST="${HOME}/.claude/commands"

echo "Installing prompt templates"
echo "==========================="

if [ ! -d "$SRC" ]; then
  echo "Error: prompt-templates/ not found at $SRC"
  exit 1
fi

mkdir -p "$DEST" "$CMD_DEST"

copied=0
for f in \
  "01_知識提煉.md" \
  "02_角色扮演.md" \
  "03_結構化產出.md" \
  "04_逐步推理.md" \
  "05_批次改寫.md"
do
  if [ ! -f "$SRC/$f" ]; then
    echo "Missing: $SRC/$f"
    exit 1
  fi
  cp "$SRC/$f" "$DEST/$f"
  copied=$((copied + 1))
done

# Slash command wrappers (English names match project-rules)
declare -A MAP=(
  ["knowledge-extract"]="01_知識提煉.md"
  ["roleplay"]="02_角色扮演.md"
  ["structured-output"]="03_結構化產出.md"
  ["stepwise-reason"]="04_逐步推理.md"
  ["batch-rewrite"]="05_批次改寫.md"
)

for cmd in "${!MAP[@]}"; do
  src_file="${MAP[$cmd]}"
  cat > "$CMD_DEST/$cmd.md" <<EOF
# ${cmd}

Load and follow the prompt template at ~/.claude/prompt-templates/${src_file}

User input:
\$ARGUMENTS
EOF
done

# Soft-link skills if Claude Code user skills dir exists or can be created
SKILLS_DEST="${HOME}/.claude/skills"
mkdir -p "$SKILLS_DEST"
for skill in knowledge-extract roleplay structured-output stepwise-reason batch-rewrite; do
  if [ -d "$ROOT/skills/$skill" ]; then
    rm -rf "$SKILLS_DEST/$skill"
    cp -R "$ROOT/skills/$skill" "$SKILLS_DEST/$skill"
  fi
done

echo "Copied $copied templates → $DEST"
echo "Slash commands → $CMD_DEST ({knowledge-extract,roleplay,structured-output,stepwise-reason,batch-rewrite}.md)"
echo "Skills → $SKILLS_DEST"
echo ""
echo "List templates:"
ls -1 "$DEST"
