#!/bin/sh
# Read-only: list vault notes that are not referenced in MEMORY.md.
# Usage: check-memory-index.sh <vault-dir>
vault="${1:?Usage: check-memory-index.sh <vault-dir>}"
index="$vault/MEMORY.md"
if [ ! -f "$index" ]; then
  echo "no MEMORY.md in $vault" >&2
  exit 0
fi
find "$vault" -name '*.md' -type f -not -name 'MEMORY.md' | sort | while IFS= read -r f; do
  base="$(basename "$f")"
  rel="${f#"$vault"/}"
  if ! grep -qF "$base" "$index"; then
    echo "unindexed: $rel"
  fi
done
exit 0
