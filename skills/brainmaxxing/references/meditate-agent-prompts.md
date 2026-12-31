# Meditate audit prompts (adapted from upstream references/agents.md)

Use a fresh reader with no stake in the notes. Give it only the snapshot file and the vault path; it returns a report, no edits.

## Auditor (read-only)

Inputs: `/tmp/brain-snapshot.md` (from `scripts/snapshot.sh`), the vault path, the repo's `AGENTS.md` (or `CLAUDE.md`).
Prompt:
- Parse the snapshot using its `=== path ===` headers as the on-disk file list.
- Cross-reference each note against the current repo: do the files, routes, tables, flags and decisions it names still exist? Only this step needs repo reads.
- Flag each note as **outdated** (references gone or changed), **redundant** (same as another note), **low-value** (fails both: next agent would reliably get it wrong without it AND it recurs or causes real damage), **verbose**, or **orphaned** (not linked from `MEMORY.md` or another note).
- Audit `AGENTS.md` / `CLAUDE.md` for sections that duplicate or contradict the vault.
- Return a markdown report grouped by category with file paths and one-line reasons.

## Reviewer (after the auditor, only if 3+ actionable items)

Inputs: brain snapshot, `AGENTS.md`, the auditor report, `principles.md`, and the org skill `brainmaxxing/SKILL.md`.
Prompt:
- **Synthesis:** missing links; tensions between principles; notes that should merge.
- **Distillation:** recurring patterns that reveal an unstated principle — candidate must be independent, evidenced by 2+ notes, and actionable.
- **Skill review:** does any note contradict a skill or ask for a rule that should be structural (lint rule, check, script)? Route those to the skill owner (Skill Capture HOME-253), not the vault.
- Return a prioritized change list (edit/delete/merge/add, exact file paths).
