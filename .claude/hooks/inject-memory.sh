#!/bin/bash
set -euo pipefail
root="${CLAUDE_PROJECT_DIR:-$(cd "$(dirname "$0")/../.." && pwd)}"
printf '%s\n' "## Repo memory (.agents/memory/MEMORY.md)"
cat "$root/.agents/memory/MEMORY.md"
