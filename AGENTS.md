# OpenMausBot agent notes

Before claiming a server or conversation change works, follow
[`docs/verification/README.md`](docs/verification/README.md). Always launch an
isolated fixture; never verify mutations against the user's live app or data.

UI changes follow [`DESIGN.md`](DESIGN.md).

## Comments

Write a comment only for what the code cannot say:

- a license or attribution notice;
- a fact forced by something outside this code (a vendor, CLI, OS, browser,
  Electron or protocol behaviour), with its version when it has one;
- the doc comment of a public contract: the wire types in `shared/`, the
  driver interface, the preload bridge, `config.json` fields people edit;
- a link to an upstream issue;
- a security invariant or a known open risk.

Do not narrate what the next line does, restate a name, record history ("used
to", "no longer", PR or issue numbers, plan or slice names: git has it), point
at other files, draw banners or leave commented-out code. When our own code
needs a paragraph to explain a surprise, change the code instead: a better
name, a type, an extracted function, one shared helper. A rule ("never X",
"must match Y") belongs in a type, a test or a lint rule. Never suppress a lint
rule that guards correctness; fix the code.

More specific `AGENTS.md` files override this note within their directories.

---

# Fork-local router (NewDevJPM/Mission-Control)

This repo is Nate's (`NewDevJPM`) public fork of `milind-soni/OpenMausBot`. The upstream notes above
still bind. This section adds the fork context, limits, checks and paths.

## Agent memory (brain)

This repo keeps a brain in `.agents/memory/`: `MEMORY.md` is the index and `principles.md` (with `principles/`) holds the engineering principles. Skill: `brainmaxxing`; repo-local copy at `skills/brainmaxxing/SKILL.md`. Claude Code loads `MEMORY.md` at session start via `.claude/hooks/inject-memory.sh`.

- **Before editing:** read `.agents/memory/MEMORY.md` and the notes and principles for what you touch.
- **After a mistake, a correction, or a notable discovery:** run the reflect step — update or add one topic note under `.agents/memory/`, add its line to `MEMORY.md`, and route anything reusable to the org skill bank (Skill Capture HOME-253). Encode rules structurally when you can (lint rule, test, script); a brain note is for judgment calls.
- **Keep it lean:** one topic per file, ~50 lines max, bullets over prose, no secrets, no plans or per-change summaries in the tree.

## Fork context
- Upstream: `https://github.com/milind-soni/OpenMausBot` (Apache-2.0; `enterprise/` has its own
  source-available license). Local fork: `https://github.com/NewDevJPM/Mission-Control`.
- `main` is upstream commit `7dbfb76` (2026-12-16) with no local commits; GitHub compare on
  2026-12-20 showed `main` is 178 commits behind upstream `main`.
- The only local addition found is unmerged remote branch `mission-control-tab` (commit `0f9a187`,
  2026-12-16): a Mission Control tab in Settings → Plan & billing (`server/routes/mission-control.ts`,
  `server/routes/mission-control.test.ts`, `shared/mission-control.ts`,
  `src/components/settings/MissionControl.tsx`, `src/components/settings/MissionControl.dom.test.ts`,
  `src/components/settings/pages/AccountPages.tsx`, `server/routes/table.ts`, `src/locales/en.json`).
- Living state and docs index: `STATUS.md`, `docs/README.md`; config manifest: `.env.example`.

## 1. Hard limits
- **Never print or commit secrets** — API keys, tokens, passwords, real `.env` files, credentialed database URLs, customer data. `.env.example` holds names/comments only; host secrets live outside git.
- **Never push to `main`** (or upstream) from fork work; work on a branch and open a pull request. Never rewrite history or force-push shared branches; never rewrite upstream commits.
- **Never verify mutations against the user's live app or data** — always launch an isolated fixture per `docs/verification/README.md` (`pnpm control:omb`, temp data dir/home, fake engine).
- **Never remove or alter license, attribution or CLA terms** — Apache-2.0 (`LICENSE`, `NOTICE`, `NOTICE` third-party terms, `LICENSING.md`, `CLA.md`) must stay; `enterprise/` stays under its own license.
- **No live sends, payments, publishing, production database writes or user-data exports** from fork changes without Nate's quoted approval.
- **Keep upstream code quality rules** — comments only for what code cannot say (see above); never suppress a lint rule guarding correctness; UI changes follow `DESIGN.md`; do not weaken tests.
- **Scope:** docs/fork-local additions stay isolated; do not rewrite upstream files beyond the change needed; do not delete branches another PR/branch is based on.

## 2. Checks (rule to command)
| Rule / area | Check |
| --- | --- |
| Fork doc standard (README fork notice / AGENTS / STATUS / docs index / env manifest) | `python3 check_repo.py .` using the checker copy at `check_repo.py` (canonical: `org-dev-s-workspace/source-of-truth/check_repo.py` on the captain drive) |
| TypeScript typecheck (upstream rule; requires `pnpm install`) | `pnpm typecheck` |
| Lint (upstream rule; `oxlint --deny-warnings .`) | `pnpm lint` |
| Tests (upstream rule; `vitest run` + broker/electron/packaged-server) | `pnpm test` |
| Isolated verification fixture | `node --experimental-strip-types scripts/control-omb.ts launch`, then `pnpm control:omb doctor --url http://127.0.0.1:PORT` per `docs/verification/README.md` |
| Docs site build and lint (docs paths) | `.github/workflows/docs.yml`: `pnpm --filter @openmausbot/docs types:check`, `lint`, `pnpm docs:build` |
| Whitespace / JSON sanity | `git diff --check` |

The docs-only sweep on 2026-12-20 ran `python3 check_repo.py .` and `git diff --check` only;
`pnpm` checks were **not** run because dependencies are not installed on the sweep machine and no
code changed. Run the matching upstream check for any code change and let CI report.

## 3. Pitfalls with reasons
- **This is a fork of upstream and lags it** — `main` tracks upstream commit `7dbfb76` and was 178 commits behind on 2026-12-20. If bringing upstream changes in, merge upstream `main` normally; never rebase/force-push shared branches. Open fork changes against this fork, not upstream.
- **`mission-control-tab` is unmerged and unpushed to a PR** — commit `0f9a187` sits on `origin/mission-control-tab`; its tests exist in the branch (`server/routes/mission-control.test.ts`, `src/components/settings/MissionControl.dom.test.ts`) and must run after rebasing on upstream.
- **Local secret scan flags upstream synthetic fixtures** — `docs/superpowers/plans/2026-08-31-06-memory-surface.md`, `shared/publish-scrub.vectors.json` and `src/github-sign-in-preview.tsx` contain fake token-shaped examples from upstream; local `check_repo.py .` reports `secrets.hygiene` FAIL while remote mode passes. Never print those values; do not edit upstream fixtures without an owner-approved reason.
- **Huge repo, real install cost** — ~825 MB with pnpm workspace; `pnpm install` pulls many packages and Node 24/pnpm 10.33 are required (`package.json`). Do not run `pnpm test` or builds blind on a small machine; prefer CI.
- **`enterprise/` has a separate license** — source-available under `enterprise/LICENSE`, not Apache-2.0; the open-source edition is the rest. Never copy enterprise files into upstream-style contributions.
- **Generated screenshots/evidence** — docs/screenshots, docs/pr-screenshots and shots/ hold committed evidence for upstream PRs; only add evidence where the upstream docs workflow and review expect it.
- **Local `git push` uses `git.capy.ai` proxy** — pushes and PR creation work; repo topics/metadata PATCH returned 403 from this machine's integration token (not a fork issue).
- **Docs-only sweep must not change `.env.example` semantics** — it is the upstream Compose/self-host manifest (`OMB_*`, images, volumes, relay token); names and comments only, no real values.

## 4. Where things live
- Fork docs: `STATUS.md`, `docs/README.md`, fork notice in `README.md`, `.env.example`; `check_repo.py` — Elite repo rubric checker copy.
- Agent memory (brain): `.agents/memory/MEMORY.md` (index) + `principles.md` / `principles/`; memory-loop skill copy at `skills/brainmaxxing/SKILL.md`; Claude Code SessionStart hook at `.claude/hooks/inject-memory.sh`.
- Upstream docs: `docs/README.md` index, `docs/verification/README.md` (isolated fixture verification), `DESIGN.md` (UI rules), `CONTRIBUTING.md`, `SECURITY.md`, `LICENSING.md`.
- App UI: `src/`; harness server: `server/`; shared wire types/contracts: `shared/`; desktop shell: `electron/`.
- Workspace packages: `packages/`, `apps/`, `apps/docs/`; native helpers: `native/`; relay: `relay/`; connectors: `connector/`; Cloudflare: `cloudflare/`; deploy: `deploy/`; enterprise (separate license): `enterprise/`; evals: `evals/`; third-party notices: `third_party/`.
- Tooling: `scripts/` (including `scripts/control-omb.ts`, `scripts/doctor.mjs`, `scripts/mcp-server.ts`, `scripts/check-*.mjs`), `.github/workflows/`, `skills/`, `.claude/skills/`.
- Config: `.env.example`, `pnpm-workspace.yaml`, `package.json`, `electron-builder.yml`, `compose.yaml`, `tsconfig*.json`.

## 5. Run and verify
```bash
# docs-only / fork docs check (no install needed)
python3 check_repo.py .
git diff --check

# code changes (Node 24+, pnpm 10.33)
pnpm install --frozen-lockfile
pnpm typecheck
pnpm lint
pnpm test
```
`docs/verification/README.md` covers mutating verification without touching a user's live app or
data. `pnpm docs:build` builds the docs site when `apps/docs/**` changes.

## 6. Skills to open
Open the skill before the work it names:
- `skills/openmausbot-docs/SKILL.md` — docs site/content work.
- `skills/create-verification-skill/SKILL.md` — writing verification recipes/fixtures.
- `skills/phone-connection/SKILL.md`, `skills/phone-harness/SKILL.md` — phone pairing/relay work.
- `skills/connected-app-pages/SKILL.md`, `skills/data-dashboards/SKILL.md`, `skills/animated-avatar/SKILL.md`, `skills/video-studio/SKILL.md` — UI/media features.
- `skills/publish-to-netlify/SKILL.md`, `skills/social-posts/SKILL.md`, `skills/script-burgers/SKILL.md`, `skills/wrap-api/SKILL.md` — publishing/promo/API work.
- `.claude/skills/verify-omb/SKILL.md` — verifying server/conversation changes on an isolated fake-engine instance.
- `.claude/skills/windows-release/SKILL.md` — Windows desktop build/release work.
- `skills/brainmaxxing/SKILL.md` — the memory loop (brain, reflect, meditate, ruminate); see Agent memory above.
Section 1 limits and the upstream notes above still win when a skill disagrees.

## 7. Recursive append (required on every session)
1. Read `STATUS.md` first after this file. Its `## Next` and the latest `## Log` entry are where you start.
2. Do the work on a branch; run `python3 check_repo.py .` and `git diff --check` before and after (plus the matching upstream `pnpm` check for code changes).
3. Before you finish, append one dated entry to `STATUS.md` → `## Log`: what changed, what is next, blockers (owner + next action), how you verified it. Append only — never rewrite, reorder or delete history. Update `## Now` / `## Next` / `## Blocked` only if they changed.
4. If an instruction here or in a doc was wrong or thin, fix it in the same change and say so in the Log entry.
