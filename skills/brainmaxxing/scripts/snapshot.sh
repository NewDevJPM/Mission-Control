#!/bin/sh
# Concatenate all .md files in a directory into a single snapshot file.
# Usage: snapshot.sh <dir> <output-file>
# Each file is delimited with === path === headers.
# Adapted from poteto/brainmaxxing: validates <dir> before touching <output> and writes atomically.
set -eu

dir="${1:?Usage: snapshot.sh <dir> <output-file>}"
output="${2:?Usage: snapshot.sh <dir> <output-file>}"

if [ ! -d "$dir" ]; then
  echo "snapshot.sh: not a directory: $dir" >&2
  exit 1
fi

tmp="${output}.tmp.$$"
: > "$tmp"
find "$dir" -name '*.md' -type f -not -path '*/node_modules/*' | sort | while IFS= read -r f; do
  printf '=== %s ===\n' "$f" >> "$tmp"
  cat "$f" >> "$tmp"
  printf '\n\n' >> "$tmp"
done
mv "$tmp" "$output"

echo "$output"
