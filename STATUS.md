# STATUS — Mission-Control (NewDevJPM fork)

> **Read this file first** after `README.md` and `AGENTS.md`. It is the living state of this fork:
> `Now`, `Next`, `Blocked`, and an append-only `Log`.
>
> **Before you finish any session**, append one dated entry to `## Log` at the bottom: what changed,
> what is next, blockers, and how it was verified. **Append only — never rewrite, reorder or delete
> earlier entries.** Update `## Now` / `## Next` / `## Blocked` only if they actually changed.
>
> **Improve the instructions you used.** If `AGENTS.md`, a doc or this file was wrong, thin or
> confusing, fix it in the same change and note that in your Log entry. The next agent starts from
> the latest entry and `## Next`.
>
> State only what you checked (path, command, commit sha). Mark anything else `unverified`.
> Never write secrets, real database URLs, customer data or chat transcripts here.

## Now
- 2026-12-20 — This repo is a **public fork** (`isFork=true`) of `milind-soni/OpenMausBot` (parent reported by GitHub API; repo created 2026-12-16; homepage `https://www.mausbot.com/`). Default branch `main` is at `7dbfb76` (2026-12-16T23:37:53+05:30, upstream commit "fix(data): key the small-box DuckDB budget by database and hold it across a call (#9942)"); no NewDevJPM-authored commits exist on `main`. Source: `git log`, `git log --author=NewDevJPM`, GitHub API.
- 2026-12-20 — GitHub compare `milind-soni:main...NewDevJPM:main`: status `behind`, `ahead_by: 0`, `behind_by: 178`. This fork's `main` has no local changes and trails upstream by 178 commits. Source: `gh api repos/NewDevJPM/Mission-Control/compare/milind-soni:main...NewDevJPM:main`.
- 2026-12-20 — The only local addition found is remote branch `origin/mission-control-tab`, commit `0f9a187` (2026-12-16T17:16:15-06:00, NewDevJPM) "feat(settings): add Mission Control tab to Plan & billing": 8 files, +597/-2 (`server/routes/mission-control.ts`, `server/routes/mission-control.test.ts`, `shared/mission-control.ts`, `src/components/settings/MissionControl.tsx`, `src/components/settings/MissionControl.dom.test.ts`, `src/components/settings/pages/AccountPages.tsx`, `src/locales/en.json`, `server/routes/table.ts`). No open PR on this repo as of the 2026-12-20 check (`gh pr list`). Unverified: whether this branch is deployed or used on any host.
- 2026-12-20 — Local `check_repo.py .` reports a pre-existing `secrets.hygiene` finding in upstream files: `docs/superpowers/plans/2026-08-31-06-memory-surface.md` (openai/anthropic-key-shaped example), `shared/publish-scrub.vectors.json` (github-token-shaped scrub test vector), `src/github-sign-in-preview.tsx` (github-token-shaped preview fixture). All three were inspected with values redacted: they are synthetic example/test tokens from upstream, not credentials. Remote mode scans docs only and passes. Left unchanged (upstream code/tests; docs-only sweep).
- 2026-12-20 — Upstream is `https://github.com/milind-soni/OpenMausBot` (Apache-2.0; `enterprise/` source-available separately). Registry row `mission-control`: Nate decides keep vs archive. Local docs added in this sweep: fork notice in `README.md`, extended `AGENTS.md`, this `STATUS.md`, `docs/README.md`.

## Next
- [ ] Nate: decide keep-vs-archive for this fork and record it in the registry (`docs/source-of-truth/registry.md` row `mission-control`). If archiving, archive; if keeping, keep syncing upstream.
- [ ] If keeping and the local tab is wanted: open a PR from `mission-control-tab` (after rebasing/merging current upstream `main` into it), then run `pnpm install --frozen-lockfile && pnpm typecheck && pnpm lint && pnpm test` in CI and review the Mission Control tab diff.
- [ ] Decide whether to catch `main` up to upstream (178 commits behind on 2026-12-20) via a normal merge; never force-push shared branches.
- [ ] Confirm the three upstream synthetic token fixtures are acceptable to the local rubric (remote passes); do not edit upstream tests/fixtures just to satisfy the local scan without an owner-approved reason.
- [ ] Keep the README fork notice, `.env.example` and `docs/README.md` current if local additions or upstream tracking change.

## Blocked
- Keep-vs-archive decision for the fork — owner: Nate — next action: decide and record in the registry — since 2026-12-16.
- Local code checks (`pnpm typecheck`, `pnpm lint`, `pnpm test`) were not run in the docs-only sweep: dependencies are not installed on the sweep machine (repo ~825 MB) and no code changed. Unverified for `mission-control-tab`; CI will run them on a PR — owner: next code change/CI.
- Local rubric `secrets.hygiene` false positives in upstream fixtures — owner: Nate/upstream — next action: decide whether to allowlist synthetic upstream fixtures in the checker; no action taken in docs sweep.

## Log
<!-- Append new entries at the bottom. Never edit, reorder or delete existing entries. -->

### 2026-12-20 — B2 Wave 1 sweep (Capy, Global View Tracking) — elite-repo docs standard
- changed: added a fork notice to `README.md` (fork, upstream URL, what is added locally on `mission-control-tab`, upstream tracking and behind count, dated fork status); added `STATUS.md` and `docs/README.md` (full docs index); extended `AGENTS.md` with fork context, hard limits, rule-to-command checks, pitfalls with reasons, where-things-live map, skills (`skills/*/SKILL.md`) and recursive-append rule. Docs only; upstream code, tests, config and workflows untouched.
- next: Nate decides keep-vs-archive; if keeping, PR `mission-control-tab` and catch `main` up to upstream via merge.
- blocked: keep-vs-archive decision (owner Nate); local `pnpm` checks not run (no deps installed, docs-only change).
- verified: `python3 check_repo.py .` local (checker copy from Global View Tracking drive) after change: 100% Elite (21 passed, 0 failed, 2 meta skipped) except pre-existing local `secrets.hygiene` upstream fixtures noted in `## Now`; `git diff --check` clean; rubric before 52% (12/23) remote main.
### 2026-12-31 — Brainmaxxing memory install (Skill Capture, HOME-253)
- changed: installed the brainmaxxing memory system — `.agents/memory/` vault (index `MEMORY.md`, `principles.md`, 16 `principles/*.md` verbatim from the org skill), repo-local skill copy at `skills/brainmaxxing/` (this repo's `skills/` convention, one copy), the `## Agent memory (brain)` section in the fork-local router of `AGENTS.md`, and a Claude Code SessionStart hook (`.claude/hooks/inject-memory.sh` + `.claude/settings.json`). Docs/tooling only; no upstream code, tests or config changed.
- next: agents read `.agents/memory/MEMORY.md` before editing and add topic notes via the reflect step as project knowledge accrues.
- blocked: `python3 check_repo.py .` documented in AGENTS.md is not present in this checkout — owner: fork maintainer — next action: add the checker copy or update the AGENTS.md command; not run here.
- verified: `git diff --check` clean; `.claude/settings.json` parses; `.claude/hooks/inject-memory.sh` prints the header and `MEMORY.md`. `pnpm` checks not run (docs-only change, dependencies not installed).
### 2026-12-31 — Brainmaxxing follow-up: re-sync skill copy from updated org skill (HOME-6067 review)
- changed: re-synced `skills/brainmaxxing/` (27 files) from the updated org skill (fixed `scripts/check-memory-index.sh` now follows one level of index links; new `templates/claude-hook-inject-memory.sh` and `templates/claude-settings-sessionstart.json`; updated `SKILL.md` and section templates), replaced `.claude/hooks/inject-memory.sh` and `.claude/settings.json` with the org templates, and pointed `## Skills to open` at the memory-loop skill so it no longer claims no `SKILL.md` exists. Docs/tooling only.
- next: unchanged.
- blocked: unchanged.
- verified: `diff -qr` matches the org skill; `sh skills/brainmaxxing/scripts/check-memory-index.sh .agents/memory` reports no unindexed notes; `.claude/settings.json` parses and the hook prints the header + `MEMORY.md`; `git diff --check` clean.
### 2026-12-31 — Brainmaxxing follow-up 2: script guards, .gitignore, doc pointers (HOME-6065 review)
- changed: hardened the repo-local skill scripts (`snapshot.sh`, `extract-conversations.py`) to refuse output paths inside a git work tree so vault snapshots and extracted transcripts must go to a `/tmp`-style path (SKILL.md scripts section says so), added a `.gitignore` block for brainmaxxing outputs (`brain-snapshot*.md`, `brain-transcripts/`, `transcripts/`, `extracted-conversations/`), and added `.agents/memory` + `skills/brainmaxxing` pointers to `AGENTS.md` where-things-live, `README.md` and `docs/README.md`. Docs/tooling only; the script guard is repo-local hardening until the org skill adopts it.
- next: unchanged.
- blocked: unchanged.
- verified: guard behavior tested (snapshot/extract refuse repo paths and accept `/tmp` paths); `sh -n` and `py_compile` pass; repo checks re-run; `git diff --check` clean.
### 2026-12-31 — Brainmaxxing follow-up 3: snapshot.sh guard hardening (HOME-6070 review)
- changed: `snapshot.sh` now fails nonzero before touching `<output>` when `<dir>` is not a directory, refuses an output path inside a git work tree, and writes via a temp file + `mv` so a failed run never truncates an existing file. Same repo-local guard as follow-up 2; org skill copy still needs the same guard.
- next: unchanged.
- blocked: unchanged.
- verified: `snapshot.sh /nonexistent-dir /tmp/x.md` exits 1 and leaves the existing file untouched; in-repo output exits 1 with README byte-identical; `/tmp` output writes atomically; `sh -n` passes.
### 2026-12-31 — Brainmaxxing follow-up 4: SKILL.md re-sync from org, backtick artifact fixed (HOME-6094 review)
- changed: re-copied `skills/brainmaxxing/SKILL.md` from the current org skill (23:24Z: skill-folder row allows the repo's own skill folder; SessionStart hook only where `.claude/` exists), restored backticks where the org copy has a literal `%BT%` escaping artifact (reported to Skill Capture), and kept the repo-local `/tmp`-style output guidance on the `snapshot.sh` / `extract-conversations.py` bullets. The two scripts keep the repo-local out-of-repo guards; the other 25 skill files match the org skill byte-for-byte.
- next: unchanged.
- blocked: unchanged.
- verified: no `%BT%` in the copy; `diff -qr` vs org shows only `SKILL.md` (intentional `/tmp` guidance + backtick fix) and the two guarded scripts; `sh -n` and `py_compile` pass; `git diff --check` clean.
### 2026-12-31 — Brainmaxxing follow-up 5: re-sync to final org skill revision (23:3xZ)
- changed: replaced the repo-local skill copy with the final canonical org `brainmaxxing` skill (27 files, 37,798 B; `SKILL.md` sha256 `750fe929d916e3ce4adddcaf5e3e81ae77594be362c69cb9092f896e45f07149`, `scripts/snapshot.sh` `6d52f04d28ce0b757fe6c4f9ea9f921056f039c9faa0d02366e9c92b5d2f2bb8`, `scripts/check-memory-index.sh` `c286da2ffc3110799f7b5531ccf7667ea0e3389bed2ce61e2b42a157dd0c2bd7`), dropping the earlier repo-local script/SKILL edits in favor of the canonical fixed `snapshot.sh` (validates `<dir>`, atomic temp + rename) and ruminate guidance (`<out>` outside the repo, e.g. `~/.capy/work/brain-ruminate/`). The `.gitignore` brainmaxxing outputs block is kept.
- next: unchanged.
- blocked: unchanged.
- verified: `diff -r` against the canonical dir is clean (0 differences); `sh -n` and `py_compile` pass; `check-memory-index.sh .agents/memory` reports 0 unindexed; `snapshot.sh /nonexistent-dir /tmp/x.md` exits 1 without touching the existing file; repo checks re-run; `git diff --check` clean.
### 2026-12-31 — Brainmaxxing follow-up 6: hook uses $CLAUDE_PROJECT_DIR; check_repo.py added (HOME-6066 review)
- changed: `.claude/settings.json` SessionStart command now runs `"$CLAUDE_PROJECT_DIR"/.claude/hooks/inject-memory.sh` so the hook works when the session cwd is a subdirectory (the org template still has the cwd-relative form; reported to Skill Capture); added `check_repo.py` (copy of `org-dev-s-workspace/source-of-truth/check_repo.py`) so `python3 check_repo.py .` in AGENTS.md works, and corrected the stale `handoffs/spine/check_repo.py` path in AGENTS.md §2. Docs/tooling only; no upstream code, tests or config changed.
- next: unchanged.
- blocked: local `python3 check_repo.py .` reports the pre-existing `secrets.hygiene` FAIL from upstream synthetic fixtures documented in §3 (same 5 files on `origin/main`); none of the added brainmaxxing files are flagged.
- verified: hook run from `server/` with `CLAUDE_PROJECT_DIR` prints the header + `MEMORY.md`; `python3 check_repo.py .` → 20 passed / 1 failed (pre-existing secrets.hygiene) / 2 skipped; `git diff --check` clean.
### 2026-12-31 — Brainmaxxing follow-up 7: org hook template fix synced (HOME-253)
- changed: synced `skills/brainmaxxing/templates/claude-settings-sessionstart.json` and `references/upstream.md` from the current canonical org skill (hook command now the quoted `"$CLAUDE_PROJECT_DIR/.claude/hooks/inject-memory.sh"`), and replaced the repo's `.claude/settings.json` with that template verbatim so SessionStart survives a session cwd in a subdirectory. No other files changed.
- next: unchanged.
- blocked: unchanged.
- verified: hook command runs from `server/` with `CLAUDE_PROJECT_DIR` set (prints header + `MEMORY.md`, exit 0); `.claude/settings.json` parses and equals the org template; `diff -r skills/brainmaxxing` vs the canonical org skill is clean; `git diff --check` clean.
