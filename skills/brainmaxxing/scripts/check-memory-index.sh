#!/bin/sh
# Read-only: list vault notes that are not referenced from MEMORY.md directly
# or through one level of index links (e.g. MEMORY.md -> principles.md -> principles/*.md).
# Usage: check-memory-index.sh <vault-dir>
vault="${1:?Usage: check-memory-index.sh <vault-dir>}"
index="$vault/MEMORY.md"
if [ ! -f "$index" ]; then
  echo "no MEMORY.md in $vault" >&2
  exit 0
fi
links="$(mktemp)"
first="$(mktemp)"
trap 'rm -f "$links" "$first"' EXIT
grep -oE '[A-Za-z0-9._/-]+\.md' "$index" | sort -u > "$first"
cp "$first" "$links"
while IFS= read -r rel; do
  f="$vault/$rel"
  if [ -f "$f" ] && [ "$f" != "$index" ]; then
    grep -oE '[A-Za-z0-9._/-]+\.md' "$f" >> "$links" 2>/dev/null || true
  fi
done < "$first"
find "$vault" -name '*.md' -type f -not -name 'MEMORY.md' | sort | while IFS= read -r f; do
  base="$(basename "$f")"
  rel="${f#"$vault"/}"
  if ! grep -qF "$base" "$links"; then
    echo "unindexed: $rel"
  fi
done
exit 0
