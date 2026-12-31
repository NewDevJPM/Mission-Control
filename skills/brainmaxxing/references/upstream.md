# Upstream mapping — poteto/brainmaxxing → org brainmaxxing

Source: https://github.com/poteto/brainmaxxing (MIT, Copyright (c) 2026 Lauren Tan), cloned 2026-12-31 (261 KB, 16 principles, 6 skills, 2 Claude Code hooks).

| Upstream | Here |
| --- | --- |
| `brain/` vault at repo root, Obsidian wikilinks `[[section/note]]` | `<repo>/.agents/memory/` with `MEMORY.md` index in the org's existing annotated-link style (`- [Title](note.md) — takeaway`); `principles.md` + `principles/*.md` |
| `.claude/hooks/inject-brain.sh` (SessionStart prints `brain/index.md`) | Capy injects repo `AGENTS.md` automatically → the "Agent memory (brain)" section (`templates/agents-section.md`) is the injection. Optional Claude Code hook script kept only where a repo uses Claude Code |
| `.claude/hooks/auto-index-brain.sh` (PostToolUse rewrites `brain/index.md` as bare wikilinks) | Not used: our `MEMORY.md` carries one-line descriptions and existing notes; `scripts/check-memory-index.sh` reports unindexed notes instead and the agent edits the index |
| Skills `brain`, `reflect`, `meditate`, `ruminate` | one org skill `brainmaxxing` (sections 1–5) |
| Skills `plan`, `review` | not installed — Capy `plan` skill / `pr-review-desk` cover them; upstream plans went to `brain/plans/`, which rda-platform `no-plan-bloat` forbids in the tree |
| Principles (16 files) | copied verbatim into the skill `principles/` and the org brain `principles/`, and into each repo vault |

Original files kept verbatim: `principles/*.md`, `LICENSE`, `scripts/extract-conversations.py`. `scripts/snapshot.sh` is adapted: it validates <dir> before touching <output> (fail-fast, nonzero exit on a missing vault) and writes through a temp file + rename. `scripts/check-memory-index.sh` is ours. Ruminate output: always extract transcripts outside the repo (`~/.capy/work/brain-ruminate/`) or gitignore them — never commit raw sessions. Hook template `templates/claude-settings-sessionstart.json` quotes `"$CLAUDE_PROJECT_DIR/.claude/hooks/inject-memory.sh"` because Claude Code runs shell-form hooks in the session's current directory (an unquoted cwd-relative path exits 127 after a resume from a subdirectory).
