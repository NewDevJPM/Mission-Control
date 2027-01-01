# Docs index — Mission-Control (NewDevJPM fork of OpenMausBot)

Read `AGENTS.md` first (rules and limits), then `STATUS.md` (living state for this fork). This page
indexes the upstream docs and the local fork docs. Files and git are the truth; if a doc disagrees
with the code, the code wins and the doc should be fixed in the same change.

## Fork-local docs (NewDevJPM additions)

| Doc | What it covers |
| --- | --- |
| `README.md` (repo root, fork notice at top) | Upstream front door + who this fork is, where upstream lives, what is added locally (`mission-control-tab` branch) |
| `AGENTS.md` (repo root) | Upstream agent notes (verification, DESIGN.md, comment rules) + fork hard limits, checks, pitfalls, where things live, skills, recursive append |
| `STATUS.md` (repo root) | Fork state: upstream tracking, local branch diff, keep-vs-archive decision for Nate, append-only Log |
| `.env.example` (repo root) | Config manifest for Compose/self-hosting (`OMB_*`, `ENGINES`, image, volumes, relay token); names and comments only, never real values |
| `.agents/memory/MEMORY.md` | Agent brain index (principles and project notes) + `principles.md`/`principles/`; skill copy at `skills/brainmaxxing/SKILL.md`; `.claude/hooks/inject-memory.sh` SessionStart hook |

## Start here (upstream)

| Doc | What it covers |
| --- | --- |
| `CONTRIBUTING.md` | Dev setup, ground rules, PR expectations, "keep it green" (`pnpm typecheck && pnpm test`) |
| `DESIGN.md` | Visual/behavioral design rules for the app (`src/`); required reading for any UI change |
| `SECURITY.md` | Security policy and reporting |
| `LICENSE`, `LICENSING.md`, `NOTICE`, `CLA.md`, `CODE_OF_CONDUCT.md` | Apache-2.0 license, enterprise source-available exception, attribution, contributor sign-off, code of conduct |
| `docs/verification/README.md` and recipes in `docs/verification/` | Isolated-fixture verification with `pnpm control:omb`: launch, doctor, screenshots/evidence; never mutate the live app or user data |
| `docs/ci.md` | CI layout and what runs where |
| `docs/runtime-contract.md` | Runtime contract between harness, UI and engines |
| `docs/releasing.md` | Release process and versioning |

## Agents, engines, tools and memory

| Doc | What it covers |
| --- | --- |
| `docs/bot-api.md`, `docs/agents-tool-bridge.md`, `docs/skills-api.md` | Bot API, agent tool bridge and skills API |
| `docs/grok-build.md`, `docs/opencode-go.md`, `docs/custom-engines.md`, `docs/headless-cli.md`, `docs/cli-onboarding.md` | Engines (Grok Build, OpenCode, custom CLI binaries), headless CLI verbs and first-run setup |
| `docs/mcp-server.md`, `docs/custom-mcp-servers.md`, `docs/composio.md` | MCP server, custom MCP servers, Composio app integrations |
| `docs/tool-selection.md`, `docs/decision-model.md`, `docs/approval-levels.md`, `docs/thread-models.md` | Tool selection, decision model, approval levels, per-thread models |
| `docs/memory.md`, `docs/files.md`, `docs/desktop-library.md`, `docs/org-library.md` | Memory, files, desktop library and org library |
| `docs/computer-use-integration.md`, `docs/bot-box.md`, `docs/browser-packaging.md` | Computer use, bot box/computer, browser packaging |
| `docs/image-generation.md`, `docs/video-generation.md`, `docs/voice-mode.md`, `docs/meeting-notes.md` | Media generation, voice mode and meeting notes |
| `docs/presets.md`, `docs/feature-flags.md`, `docs/usage-caps.md`, `docs/cloud-turn-cap.md` | Presets, feature flags, usage caps and cloud turn caps |

## Bots, threads, routines and proactivity

| Doc | What it covers |
| --- | --- |
| `docs/pausing-bots.md`, `docs/idle-reclaim.md`, `docs/routine-schedules.md`, `docs/proactive-routines.md` | Pausing bots, idle reclaim, routine schedules and proactive routines |
| `docs/sentinel.md`, `docs/notification-and-proactivity-qa.md`, `docs/check-backs.md` (verification) | Sentinel checks, notification/proactivity QA, check-backs |
| `docs/team-board.md`, `docs/team-cloud.md`, `docs/team-files.md`, `docs/team-incidents.md`, `docs/team-sharing.md`, `docs/team-slack.md` | Team board, cloud, files, incidents, sharing and Slack |
| `docs/org-library.md`, `docs/organization-branding.md`, `docs/multi-device.md` | Org library, organization branding and multi-device setup |

## Phone, desktop and companion clients

| Doc | What it covers |
| --- | --- |
| `docs/phone-push.md`, `docs/phone-web-app.md`, `docs/phone-relay-server.md` | Push notifications, phone web app install/pairing, relay server |
| `docs/ios-companion.md`, `docs/ios-privacy.md` | iOS companion app and its privacy notes |
| `docs/desktop-companion.md`, `docs/desktop-chat-links.md`, `docs/linux-desktop.md` | Desktop companion, chat links and Linux desktop beta |

## Self-hosting, deploy and cloud

| Doc | What it covers |
| --- | --- |
| `docs/self-hosting.md`, `docs/deploy-vps.md`, `docs/byo-vps.md` | Install paths (npx, Docker, service), VPS deployment and bring-your-own VPS |
| `docs/cloud-pro.md`, `docs/analytics.md`, `docs/announcements.md` | MausBot Cloud Pro, analytics (what is sent and which hosts are contacted), announcements |
| `docs/bitwarden.md`, `docs/avatar-storage.md` | Bitwarden integration, avatar storage |

## Localization and design/specs

| Doc | What it covers |
| --- | --- |
| `docs/localization.md`, `docs/localization-it.md`, `docs/localization-pt-br.md` | Localization pipeline, Italian and Brazilian Portuguese locales |
| `docs/design/` | Design notes (`copy-to-my-cloud.md`, `self-hosted-design.md`, `threads-in-sqlite.md`, issue designs 1635/1641/1688/1706) |
| `docs/specs/` | Tight specs (`aside-injection-seams.md`, `steer-vs-queue.md`, `steer-sigterm-audit.md`) |
| `docs/plans/` | Historical implementation plans (dated 2026-08-18 onward); context only, git has the outcomes |
| `docs/superpowers/` | Plans/specs artifacts (`docs/superpowers/plans/2026-08-31-06-memory-surface.md` is a doc referenced by the memory layer; contains synthetic token examples) |
| `docs/requirements/`, `docs/keep-chatting/` | Requirement notes and keep-chatting material |
| `docs/assets/`, `docs/screenshots/`, `docs/pr-screenshots/`, `docs/verification/assets`, `docs/verification/evidence`, `docs/verification/images` | Sponsor logos, app screenshots, PR screenshots and verification evidence |

## Skills and tooling folders

| Path | What it covers |
| --- | --- |
| `skills/*/SKILL.md` | Repo skills to open before matching work: `openmausbot-docs`, `create-verification-skill`, `phone-connection`, `phone-harness`, `connected-app-pages`, `data-dashboards`, `animated-avatar`, `publish-to-netlify`, `script-burgers`, `social-posts`, `video-studio`, `wrap-api` |
| `scripts/` | Build, verification, MCP and control scripts (`scripts/control-omb.ts`, `scripts/mcp-server.ts`, `scripts/doctor.mjs`, `scripts/check-*.mjs`) |
| `.github/workflows/` | CI, docs, packaging, release, docker, connector and platform workflows |
| `src/`, `server/`, `shared/`, `electron/`, `packages/`, `apps/`, `native/`, `relay/`, `connector/`, `cloudflare/`, `deploy/`, `enterprise/`, `evals/`, `third_party/` | App UI, harness server, shared wire types, desktop shell, workspace packages, docs site, native helpers, relay, connectors, Cloudflare, deploy config, enterprise (separate license), evals and third-party notices |
