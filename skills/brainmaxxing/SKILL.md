---
name: brainmaxxing
description: Persistent project and org memory loop — read the vault before acting, reflect after corrections or discoveries, meditate to audit and prune, ruminate to mine past sessions. Use before novel work in a repo, after a mistake or correction, when a repo has .agents/memory/ (index MEMORY.md), or when auditing memory. Vaults: repo .agents/memory/ and the org brain at org-dev-s-workspace/brain/.
---

# Brainmaxxing — persistent memory and learning loop

Installed org skill (2026-12-31; adopted by Nate: "Need this implemented … Across the board"). Adapted from poteto/brainmaxxing by Lauren Tan (MIT; `LICENSE` kept; source https://github.com/poteto/brainmaxxing). The original is a markdown vault an agent reads at session start and writes to after learning something, plus six Claude Code skills and two hooks. Our adaptation: vault path `.agents/memory/` (the convention rda-platform, tagalog-buddies, jordan-property-portal and rockforddaycareandacademy already use), one skill covering the four loops (brain, reflect, meditate, ruminate). Upstream `plan` and `review` are not installed because Capy's `plan` skill and `pr-review-desk` already cover them.

## Where the memory lives

| Vault | Path | What goes in |
| --- | --- | --- |
| Repo brain | `<repo>/.agents/memory/` — index `MEMORY.md` | project knowledge: invariants, gotchas, decisions, subsystem notes; `principles.md` + `principles/*.md` (16 engineering principles) |
| Org brain | `~/.capy/drive/org-dev-s-workspace/brain/` | shared principles, cross-project lessons (`lessons.md`), Capy platform gotchas (`capy-gotchas.md`) |
| Repo-local skill copy | the repo's own skill folder — `<repo>/.agents/skills/brainmaxxing/` by default, else `skills/brainmaxxing/` or `.cursor/skills/brainmaxxing/` where that is the repo's convention (one copy only) | so Codex, Claude Code and Replit agents in the repo find the loop too |

Repo rules win. Plans, progress logs, per-change summaries and proof screenshots never go in a repo tree (rda-platform `no-plan-bloat` fails them); plans live in git history or Capy Drive `plans/`.

## 1. Start — read first

Before acting in a repo: read `.agents/memory/MEMORY.md`, then the notes and principles for what you touch. Read the principle fresh when a decision is non-trivial; do not rely on memorized text. For cross-project work read the org brain `index.md`. A repo with no vault yet gets one from `.agents/skills/brainmaxxing/`.

## 2. Brain — writing rules

- One topic per file, lowercase-hyphenated name, ~50 lines max, bullets over prose, no preamble, no frontmatter, plain markdown title.
- Every note is reachable from `MEMORY.md`: add `- [Title](file-name.md) — one-line takeaway` in the existing style. Never let a script rewrite the annotated index.
- Durability test: would this help a different task? Yes → brain note. Plan-specific → do not write it. Skill issue → update the skill. Follow-up work → backlog item.
- Routing order: structural enforcement (lint rule, test, script — see `principles/encode-lessons-in-structure.md`), then skill update, then brain note, then backlog item.
- Never write secrets, credentials, tokens, personal data or untrusted blobs; describe config by shape.

## 3. Reflect — after every task or correction

Run at wrap-up, after a mistake or correction, or when you learned something that changes how the next agent works. Read `MEMORY.md`; scan the session for mistakes and corrections, preferences, codebase knowledge, tool quirks, decisions and rationale, friction, repeated manual steps; skip trivial or already-captured items; route each learning; update the index. End the report with:

```
## Reflect Summary
- Brain: files created or updated, one line each
- Skills: skill files changed, one line each
- Structural: rules, scripts or checks added
- Todos: follow-ups filed
```

## 4. Meditate — periodic audit and prune

Quality bar: a note earns its place only if high-signal (the next agent would reliably get it wrong without it), high-frequency, or high-impact. A lean, precise brain beats a bloated one.

1. Snapshot: `sh scripts/snapshot.sh <vault> /tmp/brain-snapshot.md`.
2. Audit every note: outdated (points at code or decisions that no longer exist — check the repo), redundant, low-value, verbose, orphaned.
3. Synthesize: missing links, tensions between principles, recurring patterns worth a new principle (must be independent, evidenced by 2+ notes, actionable).
4. Check skills against the principles; route skill changes to the skill's owner or Skill Capture (HOME-253).
5. Apply the changes, verify the index, report the diff.

A Captain can delegate the audit to a fresh crew thread; a crew thread can run it on one vault itself. Prompt spec: `references/meditate-agent-prompts.md`.

## 5. Ruminate — mine past sessions

For a periodic pass: past Capy sessions via `tools.thread.list` and `tools.thread.get(transcript)`, or the obelisk memory snapshot (skill `obelisk-memory`); Claude Code JSONL transcripts with `python3 scripts/extract-conversations.py <dir> /tmp/brain-transcripts --batches N`. Extract uncaptured corrections, preferences and knowledge; skip what the vault already covers; route findings through the reflect routing. Keep vaults lean; never dump transcripts into them.

## Scripts and templates

- `scripts/snapshot.sh <dir> <out>` — concatenate every `.md` in a vault for auditing; `<out>` must be outside the repo (for example `/tmp/brain-snapshot.md`; the script refuses repo paths and exits nonzero on a missing directory).
- `scripts/check-memory-index.sh <vault>` — read-only: lists vault notes not referenced in `MEMORY.md`; fix by adding index lines.
- `scripts/extract-conversations.py` — upstream Claude Code JSONL extractor (Claude Code only); its output dir must be outside the repo (for example `/tmp/brain-transcripts`; the script refuses repo paths).
- `templates/agents-section.md`, `templates/claude-section.md` — ready sections for a repo's `AGENTS.md` / `CLAUDE.md` (adapt the skill path if the repo keeps skills outside `.agents/skills/`, e.g. `skills/` or `.cursor/skills/`; repos with an append-only `STATUS.md` Log still get their dated entry).
- `templates/claude-hook-inject-memory.sh` + `templates/claude-settings-sessionstart.json` — Claude Code SessionStart hook that prints `.agents/memory/MEMORY.md`; install the hook only where `.claude/` already exists (merge into existing settings without clobbering keys); a repo with only `CLAUDE.md` gets the `# Brain` section, not a new `.claude/` folder.

## Attribution

Adapted from [poteto/brainmaxxing](https://github.com/poteto/brainmaxxing) (MIT, Copyright (c) 2026 Lauren Tan); `LICENSE` retained. Changes: `.agents/memory/` vault path, Capy loop and scripts, no auto-rewrite index hook, no plans folder in repos. Upstream mapping: `references/upstream.md`.
