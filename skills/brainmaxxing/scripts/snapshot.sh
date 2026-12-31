#!/bin/sh
# Concatenate all .md files in a directory into a single snapshot file.
# Usage: snapshot.sh <dir> <output-file>
# Each file is delimited with === path === headers.
# Guards: fails before touching <output> if <dir> is not a directory; refuses an
# output path inside a git work tree; writes to a temp file and moves it into place.
set -eu

dir="${1:?Usage: snapshot.sh <dir> <output-file>}"
output="${2:?Usage: snapshot.sh <dir> <output-file>}"

if [ ! -d "$dir" ]; then
  echo "snapshot.sh: not a directory: $dir" >&2
  exit 1
fi

repo="$(git -C "$dir" rev-parse --show-toplevel 2>/dev/null || true)"
if [ -n "$repo" ]; then
  repo="$(cd "$repo" && pwd -P)"
  out_dir="$(cd "$(dirname "$output")" 2>/dev/null && pwd -P || true)"
  case "$out_dir/" in
    "$repo"/*)
      echo "refusing to write a snapshot inside the repo ($repo); use a /tmp-style path outside the repo" >&2
      exit 1
      ;;
  esac
fi

tmp="${output}.tmp.$$"
list="${output}.list.$$"
trap 'rm -f "$tmp" "$list"' EXIT HUP INT TERM
find "$dir" -name '*.md' -type f -not -path '*/node_modules/*' | sort > "$list"
while IFS= read -r f; do
  printf '=== %s ===\n' "$f" >> "$tmp"
  cat "$f" >> "$tmp"
  printf '\n\n' >> "$tmp"
done < "$list"
rm -f "$list"
mv "$tmp" "$output"
trap - EXIT HUP INT TERM
echo "$output"
