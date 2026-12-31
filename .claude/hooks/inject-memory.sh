#!/bin/sh
# Claude Code SessionStart hook: print the repo brain index (templates/claude-hook-inject-memory.sh).
# Install at .claude/hooks/inject-memory.sh and register it in .claude/settings.json SessionStart.
root="${CLAUDE_PROJECT_DIR:-$(pwd)}"
index="$root/.agents/memory/MEMORY.md"
if [ -f "$index" ]; then
  echo "Agent memory (brain) index — read the relevant notes and principles before acting:"
  echo ""
  cat "$index"
fi
