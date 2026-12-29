# MCU App — Agent Instructions

> **This is the canonical instruction file for ALL coding agents on this repo
> (Claude Code, Codex, etc.).** `CLAUDE.md` is a symlink to this file. Codex reads
> `AGENTS.md` natively. Keep everything cross-tool here — never put a decision or a
> convention somewhere only one tool can see.

**Mark's Cinematic Universe (The Real MCU)** — Craig and Mark's film-collection app, used by the
members they invite as well. Nobody can sign up for themselves, but **this repository is
public**: write a member by role, never by name ("Conventions", below). It catalogues about 1,900
copies (4K / Blu-ray / DVD discs and downloads), enriched from TMDB, imported from a spreadsheet.

## Source of truth — read these first

| Doc | Holds |
|---|---|
| `STATUS.md` | Where we are *right now* + the next step + gotchas. **Read at the start of every session; update at the end.** Entries that have left Now are in `docs/status-archive.md`. |
| `DECISIONS.md` | Why things are the way they are. **Don't re-litigate a settled decision; append a new one that supersedes it if you change course.** |
| `docs/house-standard.md` | The cross-project engineering standard, extracted from `garmin-coach`, `the-coupon`, `wc_2026_predictor` and `app-starter`. Graded by what the code does, not what its docs claim. |
| `REVIEW_PLAN_2026-09-07.md` | The in-flight review of this app and its roadmap, and the decisions taken. |
| `ARCHITECTURE.md` | The April 2026 design spec — data model, API design, integrations, feature detail, frontend design system, security, ops, conventions, glossary, deployment strategy — split from `MCU_Architecture_v2.1_FINAL.md` in Batch 10. **Never read it whole** — grep for a `Phase X.Y` heading or `## N.` section and read a small window. `DECISIONS.md`/`STATUS.md` are the authority where it conflicts with them; §17 carries a reconciled status per decision. |
| `OWNER-ACTIONS.md` | **Everything blocked on Craig** — credentials, live runs, devices, choices that aren't an agent's to make. **Read it before picking work, and never work around an item on it.** |
| `docs/phase-batches.md` | **The single batch source of record** — what each batch is, its acceptance criteria, which batches run together, and **which model and effort each needs**. Read it to choose what to work on. |
| `docs/agent-commands/` | The real command procedures. `.claude/commands/` holds thin wrappers only. |
| `docs/agent-commands/review-wave.md` | How a full review (a panel of expert passes) or a monthly delta review runs. Reports, scope notes and roadmaps live in `docs/reviews/`. |

**Cross-tool rule:** the repo is the single source of truth. Claude Code has a private
memory store; treat it as a convenience cache only — every durable fact must also live
in these in-repo docs so Codex and future sessions can see it.

## Current state — read STATUS.md, but in one line

The app is **live** on the `app-starter` spine (#5, #10) and its people use it from their
phones. The wave 1 review (12 Oct, `docs/reviews/`) found 44 issues; their remediation is
Group X in `docs/phase-batches.md`, and STATUS.md says which batch is next.

## Stack

FastAPI + SQLAlchemy + Postgres (Neon) + Alembic / React 18 + Vite + Tailwind +
shadcn/ui. Auth: display name + PIN + JWT, no public sign-up.
Hosting: Neon (Postgres) + Railway (API) + Vercel (web) — live since Batch 2.

## Bash discipline

- **Never `cd`.** This repo has **autoenv** installed: `cd apps/api` sources
  `apps/api/.env` and triggers an interactive allow/deny prompt that will hang or
  mislead an agent. Use absolute paths and `git -C` everywhere.
- **Python is 3.12.** The system python is older (3.9 on the Mac, 28 Dec) — always use
  `apps/api/.venv/bin/python3.12`.
- **Node is the line `.nvmrc` names (24), through `scripts/with-node.sh`** (#465, #466), from the
  repo root: `scripts/with-node.sh pnpm -r test`. A fresh shell has not loaded nvm, so it has
  no `node` or a newer one. Never write an installed version's folder into a command.
- `DATABASE_URL` lives in `apps/api/.env.local` (gitignored) — the live Neon connection —
  **on the Mac.** In a cloud session it is the throwaway test database (next section).

## Cloud sessions (`DECISIONS.md` #236)

- **The startup hook readies the gate** (`.claude/hooks/session-start.sh`, cloud only): the
  API venv, the pnpm workspace, Postgres 16 on `localhost:5433` with `mcu_test` at head, and
  `DATABASE_URL` pointing at it for the session. The Mac's paths above do not apply there:
  Python 3.12 is on `PATH`, and so is Node 24, which the hook puts ahead of the image's 22
  (#472; not seen in a cloud session yet). `scripts/with-node.sh` runs on that Node; if pnpm
  warns "Unsupported engine", the image has no `/opt/node24/bin`.
- **No Postgres connection leaves a cloud container**; its proxy carries HTTPS only. Read the
  live database with `PYTHONPATH=apps/api apps/api/.venv/bin/python3.12 -m
  src.scripts.live_sql "<one SELECT>"` (`--explain` for a plan, `--json` for rows), which
  uses the read-only role in `NEON_READONLY_URL`. Never print that variable. Writes to live
  data are not a cloud session's to make: they go through the app, or a Railway job, at
  Craig's word.
- **The read-only role, `mcu_readonly`, has no default privileges**, so a new table stays
  unreadable until its migration grants it, guarded so CI's database (which has no such
  role) still migrates: `DO $$ BEGIN IF EXISTS (SELECT FROM pg_roles WHERE rolname =
  'mcu_readonly') THEN GRANT SELECT ON <table> TO mcu_readonly; END IF; END $$`. Never grant
  a table or column that holds a credential. **Prove one is withheld from the catalogue**
  (`has_column_privilege`, `has_table_privilege`), never by selecting it.
- **The backup role, `mcu_backup`, is granted the same way, in the same block** (X4, #268):
  every new table or column, guarded, unless it holds a credential, which instead goes in
  `CREDENTIAL_TABLES` or `CREDENTIAL_COLUMNS` in `apps/api/src/services/backup.py`. The weekly
  copy (`.github/workflows/backup.yml`) stops and names any table or column the role cannot
  read, and any credential it can; a restore is `docs/restore-runbook.md`.
- **Railway:** with `RAILWAY_TOKEN` set (or `RAILWAY_API_TOKEN`, after `railway link -p
  "$RAILWAY_PROJECT_ID" -e production`), `railway config plan` runs from the repo root.
  `config apply` still waits for Craig's word in the chat ("Still explicit", below). On 22 Nov
  (CLI 5.74.0) the plan read "already up to date", where since 26 Sep it had shown the API's
  restart policy, and since 2 Nov AB6's TMDB reference too (`docs/status-archive.md`, 22 Nov).
  Launch the CLI directly, never through `env` (`.railway/README.md`).
- **A cron job's logs belong to the deployment that ran it.** Every merge to `main` redeploys
  each job, so `railway logs --service cron-scrape` often shows an empty deployment. Find the
  one live at the run's time with `railway deployment list --service <job>`, then
  `railway logs <deployment-id> --service <job> --lines 500`.
- Still Craig's, wherever the session runs: his phones, his word on hosting and data
  changes, and the environment's settings. The one-off setup is `docs/mac-cloud-setup.md`.

## Conventions

- **`/api/v1/` prefix** on every router, declared on the `APIRouter`, not inline in paths.
- **camelCase JSON, snake_case DB.** Write camelCase field names directly in the Pydantic
  response models — no `alias_generator`. (Decision #6.)
- **No `{data, meta, errors}` envelope.** Return the model or list directly. Batch
  endpoints with genuine partial-success semantics get their own shape. (Decision #6.)
- **The web app parses every API response through a zod schema in `packages/shared`.**
  Fetch as `unknown`, then `.parse()`. Schemas ship with the endpoint — a schema added
  later never gets added. (Decision #6.)
- **UTC everywhere.** Naive-UTC columns, `DateTime(timezone=False)`, `_utcnow()` =
  `datetime.now(UTC).replace(tzinfo=None)`, and the `*_utc` suffix on domain timestamp
  columns. Correct at the wire with a `UtcDatetime` annotation, not at each call site. A
  column's database default is `UTC_NOW` (`src/models/base.py`), never `func.now()`, which
  writes the session's local time (#288); a test fails on any other clock default.
- **UUID primary keys**, `deleted_at` soft deletes, `admin_actions` for audit.
- Branches `feat/`/`fix/`/`chore/`; Conventional Commits; small commits (`git log` is a handoff).
- **Tests ship with every change.**
- **A member is written by role, never by name,** in every tracked file, commit message and pull
  request: this repository is public, and they did not choose that. "One member", "two members";
  in a test, an invented name. CI's names guard (`scripts/names-guard.py`, the first job's first
  step) fails a change whose added lines hold one, and gives the file and line, never the name. It
  sees a name only once it is pushed, and until the owner adds `MEMBER_NAMES` (`OWNER-ACTIONS.md`)
  it says that it checked nothing. A film or film person who shares a name goes in
  `scripts/names-guard-allow.txt` as a whole phrase (`DECISIONS.md` #468).
- **A live write run by hand goes through `docs/agent-commands/live-write.md`** (one wrapper:
  dry run, the owner's word at its counts and hash, a backup under 24 h or a snapshot, one
  audited apply); never a new script that opens the database (`DECISIONS.md` #461, #464).

## Commands

Backend (absolute paths — never `cd`):
```
apps/api/.venv/bin/python3.12 -m pytest apps/api/tests
apps/api/.venv/bin/ruff check apps/api && apps/api/.venv/bin/ruff format --check apps/api
PYTHONPATH=apps/api apps/api/.venv/bin/mypy --config-file apps/api/pyproject.toml apps/api/src
```
Frontend / shared (Node 24):
```
scripts/with-node.sh pnpm -r test
scripts/with-node.sh pnpm --filter @mcu/shared typecheck
scripts/with-node.sh pnpm --filter @mcu/shared build
scripts/with-node.sh pnpm --filter @mcu/web lint
scripts/with-node.sh pnpm --filter @mcu/web typecheck
scripts/with-node.sh pnpm --filter @mcu/web build
```
End-to-end suite (a throwaway Postgres in `E2E_DATABASE_URL`; `apps/e2e/README.md` has the setup):
```
scripts/with-node.sh pnpm --filter @mcu/e2e e2e [chromium|firefox|webkit|jobs]
```
Alembic:
```
PYTHONPATH=apps/api apps/api/.venv/bin/alembic --config apps/api/alembic.ini <cmd>
```

**`pnpm -r test`, not `--filter @mcu/web test`** — the filtered form skips
`packages/shared` entirely, so a shared-schema regression passes locally by never running.

### What a green run currently proves — and does not

Batch 2 replaced the old gate, on 4 Oct a sixth job joined it (`DECISIONS.md` #248), and Batch 38
added a seventh (#285). CI is seven jobs: API lint/typecheck, API pytest **against a real
Postgres 17 service**, `upgrade head` → `downgrade base` migration reversal, **the image Railway
deploys** (built from the Dockerfile, every cron job's module imported in it, then booted as
production runs it, migrating first, until `/api/v1/health/ready` says `db: ok`), web
lint/typecheck/test/build, a Python + pnpm dependency audit, and **the end-to-end job** (below).
A green run proves the API migrates, reverses cleanly and boots from its real image, and that a
database was genuinely reachable while the tests ran. `test_derived_field_triggers.py` runs in
that job with no skips (16 tests on 4 Oct); a green run that skips them is a failure being hidden.

**The end-to-end job** (`apps/e2e`, its `README.md`) boots the production web build in Chromium,
Firefox and WebKit against the real API on a real Postgres, with every outside service faked
(`apps/api/tests/outside_world`), and runs the five cron jobs as `python -m src.scripts.<job>`.
It runs on pull requests, on pushes to `main` and by hand, **not on a push to a feature
branch**: a PR commit already runs CI twice. **A green run with the e2e job skipped (a plain
feature-branch push) has not run the app in a browser.** A skipped case in its report is a
defect unless its reason is one of the three in `apps/e2e/README.md`: Firefox has no dictation,
and Playwright's WebKit cannot lose the replayed write's answer or show a live match on an open
page (unproven for Safari, `DECISIONS.md` #285). WebKit runs on Craig's Mac (since
27 Dec), but a full run there can stall on a new window's blank first page, so CI's run is the record.

**It still does not prove four things.** (1) The image boots with CI's throwaway values,
not production's variables, so a variable missing on Railway still surfaces only at deploy
(STATUS's "Anything that lives only in a Railway variable has no test"). (2) The fake outside
world is the suite's own idea of TMDB, eBay, Brave, the shops and the model: a provider changing
its answers is found by the nightly jobs and the monthly canary, not by this. (3) A real camera
reading a real barcode, the tap on a real push notification, and speech. (4) A real phone: iOS
Safari's zoom, a garage with no signal, `OWNER-ACTIONS.md`.

## Close-out protocol — **automatic after a green gate**

**This project overrides the global default in `~/.claude/CLAUDE.md`**, as `the-coupon` and
`garmin-coach` do. Since 2026-09-07 (`DECISIONS.md` #24, superseding #13) a batch closes
out automatically once the gate is green — no slash command needed. `/phase-closeout <ids>`
still works and runs the same procedure.

**Because pushing `main` is what deploys, an automatic close-out deploys to production
without a second confirmation.** That is intended.

Fire only when **all** of these hold; if any fails, stop and report rather than close out:

1. Every `batch-verify.md` command green locally, from a clean tree.
2. Every acceptance criterion for the batch demonstrably met, criterion by criterion.
3. The working tree holds nothing beyond this batch.
4. `main` was green before the batch began. A pre-existing red is fixed on its own `fix/`
   branch and closed out first — never folded into the batch.
5. **After the merge**, production `/api/v1/health` reports the **merged commit SHA** and
   `/api/v1/health/ready` reports `db: ok`.

**Still explicit — never auto-run:**

- **Hosting or credential changes.** Railway variables and domains, Vercel env and domains,
  Neon, anything that would land in `.railway/railway.ts`.
- **Destructive data or history operations.** History rewrite, force push, dropping or
  rewriting columns and tables holding real rows, or re-running the collection import over
  live data.

*Why those two stay manual:* the gate proves the code, not the infrastructure around it. It
cannot catch a wrong `FRONTEND_ORIGIN`, a domain on the wrong port, or an import that
overwrites 1,866 rows — the first two are real events from Batch 2's own close-out.

## CI

```
gh run list --limit 1
gh run view <run-id> --log-failed
```
Use `gh`. **Never put a token in a tracked file** — a PAT was committed here in April
2026 and had to be revoked.

## Questions for Craig and Mark (`DECISIONS.md` #407)

- **Settle by rule before asking.** Before a plan puts a batch of questions in front of Craig
  or Mark (Needs you cards, review queues, doubtful matches), dry-run explicit rules over them
  read-only and ask only about what no rule settles. Show "N settle by rule, M left for you",
  with each rule and a sample of what it decides. On 12 Dec, five rules settled 79 of the 82
  diary questions an earlier plan had sent to them.
- What a rule would write to live data still waits for Craig's word, at the dry run's exact
  counts.

## Guardrails

- Never weaken the gate to reach green. Deleting a test, loosening an assertion, changing
  an expected value to match what the code now emits, adding `type: ignore` or an
  eslint-disable to silence rather than solve — all forbidden *as a route to green*. If
  green genuinely requires changing a test's expectations, that is a decision to report,
  not to take.
- A pre-existing red on `main` is fixed on its own `fix/` branch and closed out first,
  never folded into the batch.
- Never force-push, never amend a pushed commit, never bypass hooks.
- Stage files explicitly — never `git add .` or `git add -A`.
- Don't touch hosting configuration unless the work explicitly requires it.

## Session handoff

At the **end** of a session: (1) update `STATUS.md` — overwrite the "Now" block and
prepend a dated line to the "Log"; (2) append any durable decision to `DECISIONS.md`
(what + why); (3) commit. The next agent — Claude or Codex — starts from a known state.
