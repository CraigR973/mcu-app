# Batch ledger

The single batch source of record. Each batch is a small, shippable unit driven by
`docs/agent-commands/` (`batch-start` → `batch-verify` → `phase-closeout`).
Close-out is **automatic after a green gate** (`DECISIONS.md` #24, superseding #13).

**Tier:** 🟢 Mid · 🟡 Large · 🔴 XL · **Status:** planned · in-progress · shipped
Strike the row through and set status on close-out.

## Model and effort

Named by **what the batch needs**, then mapped to each tool. The need is stable; model
names are not — the roadmap still carries 98 phase annotations naming "Sonnet 4.6", a model
that no longer exists under that name, which is the decay this split exists to avoid.
`docs/house-standard.md` already says model choice belongs in "small external tables"
rather than in the master doc, so this is where it lives.

| Need | When | Claude Code | Codex |
|---|---|---|---|
| **Deep** | Silent failure modes, irreversible actions, credentials, a public surface, or a spec you expect to be wrong | Opus 5 | GPT-5.6 Sol |
| **Standard** | Ordinary feature work against a clear spec, caught by tests when wrong | Sonnet 5 | GPT-5.6 Terra |
| **Light** | Mechanical, well-specified, small blast radius | Haiku 4.5 | GPT-5.6 Luna |

*Lineups current as of 2026-09-08. On Codex, **GPT-5.5** is the legacy fallback if 5.6 is
unavailable — it is built for multi-step agentic work, so treat it as Terra-equivalent and
raise the effort a step to compensate.*

**No batch is Light.** These are all real features on live data; the row is kept for
mechanical follow-ups and for sub-tasks inside a batch, not because anything here qualifies.

### Effort

Both tools run the same five-step ladder. Claude writes the fourth step `xhigh`; Codex
writes it `Extra High`. The tables below use each tool's own spelling, so a cell can be
copied straight into the setting.

| Claude Code | Codex | Used here for |
|---|---|---|
| `medium` | Medium | Doc restructuring, charts over data already collected, small independent UI |
| `high` | High | **The default.** Ordinary feature work — most batches |
| `xhigh` | Extra High | Irreversible actions, credentials, a public surface, or a known-bad spec |
| `max` | Max | Silent wrong data at scale, or net-new security-critical infrastructure — **three batches** |

**`high` is the baseline, not the exception.** Claude's guidance calls it "the standard
default for many models and agentic workflows ... complex coding and multi-step reasoning",
and Codex describes its High the same way. So an ordinary feature batch is `high`; `medium`
is for work genuinely closer to drafting than to engineering.

*Codex additionally offers **Ultra**, which is not a rung on this ladder — it is automated
delegation across parallel subagents. Reach for it **inside** a batch whose work genuinely
splits, once the shape is settled: **19** is six independent retailer scrapers and **34** is
four independent mailbox parsers. Do not start there — both batches are `Max`/`Extra High`
in the table because the framework each one hangs off has to be right first, and delegating
that is how six scrapers end up with six different silent bugs.*

### How the group rows are set

**A group runs at the strictest setting any of its batches asks for.** The values in the
group manifest are *derived from* the batch rows, not typed independently — so Group F
reads `Opus 5 · max` because Batch 19 does, and Group D reads `Opus 5 · xhigh` because
Batch 15 does even though Batch 14 is `Sonnet 5 · high`.

If you change a batch's setting, re-derive its group's. They are two views of one fact and
the batch row is the one that governs.

### Effort tracks risk, not size

The two are routinely different, and this list has already proved it. **Batch 8 was tiered
🟢 Mid — the smallest of the three shipped on 2026-09-08 — and was by far the most
dangerous**: four defects, every one of which passed the build, the types and 46 tests.
Batch 7, tiered 🟡 Large, went almost clean. Size predicted how long they took and nothing
about the care they needed.

What did predict difficulty: **a failure that does not announce itself** (a paused query
looks like a hang, not an error), **a spec that contradicts itself** (13.9's last-write-wins
against Batch 8's own acceptance criterion), and **a third-party default that is reasonable
for other apps and wrong for this one**.

So the column is set from blast radius and silence. Where it disagrees with the tier, the
disagreement is the point:

- **11** 🟢 → Deep · xhigh — VAPID credentials, and a push that never arrives looks like no news
- **15** 🟢 → Deep · xhigh — permanent delete, irreversible, on 1,857 live rows
- **17** 🟡 → Deep · xhigh — a secret-token `.ics` URL is an unauthenticated public surface
- **19** 🔴 → Deep · **max** — the risk note says a layout change *"does not error — it selects
  the wrong node and persists a plausible wrong number"*, and that number then feeds alerts
- **24** 🟡 → Deep · xhigh — a wrong-edition barcode match is wrong data that looks right
- **27** 🟡 → Deep · xhigh — the app's only public surface; the ledger already says it needs
  its own security review
- **31** 🔴 → Deep · **max** — tool definitions calling this API, and the second consumer that
  `DECISIONS.md` #12 says would reopen the envelope question
- **33** 🔴 → Deep · **max** — two people's live mailbox tokens, with encryption at rest that is
  net-new to this repo

**A group runs at the highest model and effort any of its batches asks for**, so the column
lives per batch here and is not repeated in the group manifest.

---

## Build to first deployment

| # | Batch | Tier | Claude Code | Codex | Status | Covers phases from `MCU_Architecture_v2.1_FINAL.md` §16 | Result |
|---|---|---|---|---|---|---|---|
| ~~1~~ | ~~New spine foundations~~ | ~~🟡~~ | — shipped | — shipped | **shipped** | ~~re-lands **0.1, 0.2, 0.3**; carries **0.6**~~ | PR #1 · `0910428`, `15ed148` |
| ~~2~~ | ~~Deploy spine + CI gate~~ | ~~🟡~~ | — shipped | — shipped | **shipped** | ~~re-lands **0.5**; **implements §15, which was never a phase**~~ | `d4190ac` · API live, `/health` serves the SHA |
| ~~3~~ | ~~Auth — PIN + JWT~~ | ~~🟡~~ | — shipped | — shipped | **shipped** | ~~**supersedes 0.4** (Supabase Auth) per `DECISIONS.md` #11~~ | `e89a9c6` · lockout proved on Postgres in CI |
| ~~4~~ | ~~Domain layer + re-import~~ | ~~🔴~~ | — shipped | — shipped | **shipped** | ~~re-lands **1.1, 1.3–1.8**; **fixes the §3.4 location columns 1.2/1.3 omitted**~~ | 1,857 items imported, 1,733 sectioned; 14 trigger tests running in CI |
| ~~5~~ | ~~Read surface **+ identify flow**~~ | ~~🔴~~ | — shipped | — shipped | **shipped** | ~~re-lands **2.1–2.7**; **adds the in-app film picker** (`DECISIONS.md` #33)~~ | `a731b8c` · 1,857 items browsable; search median 20 ms; 757 films identifiable in-app |
| ~~6~~ | ~~Location + facets **+ watch log**~~ | ~~🟡~~ | — shipped | — shipped | **shipped** | ~~**3.6** (re-scoped), **8.1** (re-scoped); delivers §6.2's unkept promise; **adds §3.7's `watch_log`, which no phase owned**~~ | `1067a72` · Front 2nd shelf answers in 20 ms; 1,855 of 1,857 items sectioned |
| ~~7~~ | ~~Write surface~~ | ~~🟡~~ | — shipped | — shipped | **shipped** | ~~re-lands **3.1**; adds **3.2, 3.5, 3.11**~~ | `c808964` · 1,857 items untouched; audit log survives a hard delete of its target; 331 CI tests, zero skips |
| ~~8~~ | ~~PWA + offline~~ | ~~🟢~~ | — shipped | — shipped | **shipped** | ~~**13.8, 6.5, 13.9** pulled forward~~ | `c310d0f` · installable, collection cached, offline edits land on reconnect; **four defects found only by driving it with the network off** |
| ~~9~~ | ~~Onboarding repair~~ | ~~🟢~~ | — shipped | — shipped | **shipped** | ~~repairs **2.8**~~ | `4de32c3` · six honest steps; **the notifications step was dropped, not fixed — it still has nothing behind it** |

> **All 23 shipped phases are accounted for above.** Their ✅ marks in §16 now mean
> "specified and shipped on the old spine" — not "present in the running app". Re-tick
> them as each batch re-lands them; do not assume a ✅ phase needs no work.

### Batch 1 — New spine foundations
**Goal:** the new spine exists and is green; nothing user-visible changes.
Clone app-starter's structure onto a branch. Apply **all six corrections** in
`docs/part-e-migration.md` on the way in. `config.py` with fail-closed validation;
async `database.py` + asyncpg with the house pool settings; `models/` package;
`conftest.py` harness.
**Acceptance:** `ruff`, `mypy`, `pytest` and `pnpm -r test` green. `config.py` **refuses to boot** with an empty secret in a non-development environment — asserted by a test. No `create_engine`, no flat `models.py`, no leaked `coach`/`daily-loop` identifiers remain.

### Batch 2 — Deploy spine + CI gate
**Goal:** the app is deployed and provably serving the commit we think it is.
Dockerfile (migrate-on-boot, exit on failure), current Railway IaC
(`.railway/railway.ts`), `vercel.json` **with both header fixes**. New Neon project
(database only; no Neon Auth). New Alembic baseline `001`; schemas land with their owning
batches rather than reviving speculative tables. CI: lint · typecheck · pytest against a Postgres service · **migration check
(`upgrade head` then `downgrade base`)** · web build/test · dependency audit.
**Acceptance:** `/api/v1/health` returns the **expected commit SHA**, not merely 200. `/api/v1/health/ready` returns 503 when the DB is unreachable. CI's migration job proves the baseline reverses. No routes exist beyond health — nothing is publicly reachable yet.

### Batch 3 — Auth — PIN + JWT
**Goal:** Craig and Mark can log in; nobody else can.
the-coupon's implementation: bcrypt PIN, HS256 access/refresh with separate secrets,
SHA-256-hashed refresh rows, **durable Postgres lockout counters with a separate limiter
session**, the short weak-PIN blocklist, `pin_hash IS NULL` = *no credential*. slowapi
limits per endpoint. Seed two profiles. Web `AuthContext` + `ProtectedRoute`.
**Acceptance:** 5 failed PINs lock the account for 15 minutes, and the lock **survives a process restart** — the defect app-starter ships. No public sign-up route exists. Docs/OpenAPI are off in production.

### ~~Batch 4 — Domain layer + re-import~~ 🔴 **shipped**
**Goal:** all 1,857 items are in the new database **with structured location**.
Port `tmdb/`, `matching/`, `spreadsheet/` unchanged. New models — `Movie`, `MovieCredit`,
`CollectionItem` **with `location`, `section`, `shelf`** per roadmap §3.4. Port `0015`'s
12 `op.execute` trigger blocks onto the new baseline, plus the `soft_delete()` trigger.
Re-run the importer.
**Acceptance:** row count = 1,857. `SELECT count(*) WHERE section IS NOT NULL` is non-trivial and `section` values fall in {Front, Back, Lounge, Garage, Digital}. `--dry-run` diffed against `matching_eval.csv` before the live run. The 13 derived-field trigger tests **run in CI** against the Postgres service — not skipped.

### ~~Batch 5 — Read surface + identify flow~~ 🔴 **shipped**
**Goal:** Mark can browse the collection on his phone, and every film shows something —
either its metadata or the way to supply it.
List (paginated), detail, copies, tsvector search. **camelCase DTOs and shared zod schemas
that the web app actually `.parse()`s** (`DECISIONS.md` #12) — schemas ship with the
endpoint. Web shell, grid, detail page, search.

**The identify flow** (`DECISIONS.md` #33). Batch 4 left **757 films unidentified, carrying
764 items** — 41% of the catalogue would otherwise render as blank detail pages, which
contradicts this batch's own goal. They need no flag column: they are exactly
`movies.tmdb_id IS NULL`, and their `title` is the spreadsheet title to search with.
- `GET /api/v1/movies/{id}/candidates` — runs the existing `MatchingEngine` against the
  stored title, live, returning the top five **with poster, year and overview**, plus a
  free-text query parameter for "none of these" (which is the only route for the 136 rows
  TMDB returned nothing for).
- `POST /api/v1/movies/{id}/identify` — takes the chosen `tmdb_id`, calls `get_movie_full`,
  fills every §3.2 column and the credits, sets `tmdb_id`. The `search_vector` trigger fires
  on its own from the title/overview update.
- The same picker, reachable from an **already-identified** film, is what fixes the
  wrong-sibling matches (`STATUS.md` gotcha 1b) without a third change to the ranking.
- **Either user can identify a film**, not admins only (#33).

**Acceptance:** the deployed app renders 1,857 items at 60fps and a search returns in <150ms. Every response the web app consumes is parsed through `packages/shared`; zero `as Promise<T>` casts on API responses. **No film renders an empty detail page** — an unidentified one shows the picker. Identifying a film from the UI populates its poster, overview, cast and `search_vector`, and it is then findable by a search term that only appears in the fetched metadata. Correcting an already-identified film works by the same route.

### ~~Batch 6 — Location + facets~~ 🟡 **shipped**
**Goal:** the app answers "where is this disc?"
`section`/`shelf` filter params and UI. Complete the facet set `FilterBar` lacks — decade
range, watched status, rating. (Phase 8.1 re-scoped; the LLM version stays dropped.)
**Acceptance:** "show me everything on the Front 2nd shelf" works end to end — the §6.2 promise, unimplementable since April.

**Tier moved 🟢 → 🟡 before any code was written, because "watched status" had nothing
behind it.** §3.7 designs `watch_log` and §6.5 lists its endpoints, but **no phase in §16
creates it** — checked against all 96 phase headings — while Batch 37 is defined as "inert
until `watch_log` has ~a year of history". The facet was a missing feature, not a facet.
Owner decision to build it here (`DECISIONS.md` #35), which also unblocks Batch 37.

**The 124 unsectioned rows are settled** (`DECISIONS.md` #34). 122 of them are four named
cabinets, now in the section vocabulary and backfilled; the remaining two are
"(In with The Killing)", which names a disc rather than a place, and one row with no
location. 1,855 of 1,857 items now carry a section, up from 1,733.

### ~~Batch 7 — Write surface~~ 🟡 **shipped**
Add / edit / soft-delete collection items, duplicate detection, condition tracking, with
`admin_actions` audit writes.
**Acceptance:** changes persist; deleted items appear in trash; the audit log records actor, action and target and survives deletion of the target row (`DECISIONS.md` #5).

**`admin_actions` did not exist on the new spine** — gotcha 4's speculative-table warning
in reverse. Created by migration `008` with `target_id` as TEXT and no foreign key
(`DECISIONS.md` #5, which supersedes §3.20's UUID column). The criterion is proved by a
test that disables the soft-delete trigger and genuinely destroys the row.

**Three scope calls, all recorded in `DECISIONS.md` #37–39.** Writes are admin-only, as
§3.1's own acceptance criterion requires. Optimistic UI is Batch 8's phase 6.5, not this
batch's — building rollback here would mean building what Batch 8 explicitly rejects. The
trash is one table with no permanent delete; §13.5 keeps the destructive half.

**Two defects found that a green build could not have shown.** The first create-body
validator never ran when the field was absent, so a body naming no film 500'd instead of
422'ing — caught in CI by this batch's own test. And driving the pages in a browser found
every list claiming to be *empty* when its request had merely been paused; that one is
fixed app-wide and matters most for Batch 8.

### ~~Batch 8 — PWA + offline~~ 🟢 **shipped**
Port `sw.ts` (with the iOS deadlock fix), manifest, `useOnlineStatus`, `OfflineBanner`,
`/offline`. Optimistic UI via the-coupon's queued/unconfirmed reconciliation — **not**
naive optimistic-with-rollback. Offline write queue adapted to multiple entity types.
**Acceptance:** the app installs to a phone home screen, browses cached collection data with the network off, and an edit made offline lands once reconnected without overwriting a newer change.

**Phase 13.9's "last-write-wins" contradicted this batch's own acceptance criterion** and
lost. A queued edit flushed on reconnect *is* written last, so last-write-wins is exactly
what "without overwriting a newer change" forbids. Replaced by an optimistic-concurrency
check (`DECISIONS.md` #42). Phase 6.5's acceptance names the wanted list, which is Batch
18 and does not exist; re-scoped to the collection writes Batch 7 built.

**Four defects, none of which a green gate could show.** React Query *pauses* mutations
when it believes the app is offline, so `mutationFn` never ran and the queue — which
lives inside it — was never reached; the same pause stops a query issuing the fetch the
service worker exists to answer. A 5xx on a write was treated as a refusal and the write
discarded. A 5xx on the profile load signed the person out and destroyed the session the
queued writes were made under. And `updated_at` used `NOW()`, which is *transaction*
time, so the new concurrency token never advanced and the guard passed anything. All four
were found by running the built app against a stub API that could be switched off.

### ~~Batch 9 — Onboarding repair~~ 🟢 **shipped**
Prune `StepEmailConnect` (Stage 10 dropped). `StepInstallPWA` and `StepNotifications` now
have real infrastructure behind them.
**Acceptance:** every step of the wizard does what it says. No step reads a property nothing sets.

**Half of that second sentence was wrong.** `StepInstallPWA` does now have infrastructure —
Batch 8's manifest and service worker let `beforeinstallprompt` fire. **`StepNotifications`
does not**: there is no VAPID key, no subscription, no endpoint to store one and no
`push_subscription` column, and push is Batch 11. It also offered toggles for six features
that do not exist yet. Dropped rather than ported, because keeping it would have broken
this batch's own acceptance criterion (`DECISIONS.md` #50).

**A fourth dead step that gotcha 5 never listed:** the catalogue step read `d?.meta?.total`
— the `{data, meta, errors}` envelope `DECISIONS.md` #6 removed — so it rendered a loading
skeleton for ever.

Result: **six steps for an admin, five for a viewer**, every one of them backed. Completion
is `profiles.onboarding_completed_at_utc` (migration `010`), the column Batch 3 removed the
wizard for the lack of.

### Batch 10 — Architecture doc split + §17 reconciliation
**Goal:** `MCU_Architecture_v2.1_FINAL.md` stops being the place anyone has to go to find
out what's actually true. It is the deferred half of `REVIEW_PLAN_2026-09-07.md` Part C,
which specifies: *"Convert `MCU_Architecture_v2.1_FINAL.md` (2,639 lines) into
`ARCHITECTURE.md` + a roadmap doc; retire `session-log.md.txt` into the STATUS/DECISIONS
pattern."* No acceptance criteria were ever written for this batch when the ledger row was
added; this section supplies them before work starts.

- **Split.** Extract the durable design/reference material (stack choices, schema
  rationale, non-batch-specific spec) out of `MCU_Architecture_v2.1_FINAL.md` into a new
  `ARCHITECTURE.md`. `docs/phase-batches.md` already *is* the roadmap doc the review plan
  asked for — this batch confirms that rather than authoring a second one.
- **§17 reconciliation.** The "Resolved Decisions" table (50 rows, April) gets a verdict
  per row: still current as designed / superseded (cite the `DECISIONS.md` # or batch that
  overrode it) / not yet built. No row is deleted outright — the table becomes a dated
  record with each entry's current status attached, the same treatment gotcha 0 already
  gives `docs/part-b-audit.md` and `docs/part-d-roadmap.md`.
- **Retire `session-log.md.txt`.** `DECISIONS.md` already says entries 1–8 were
  reconstructed from it on 2026-09-07. Confirm nothing else in it is un-migrated, then
  remove it from the working tree (git history keeps it).
- **Fix cross-references.** `AGENTS.md`/`CLAUDE.md` currently point at
  `MCU_Architecture_v2.1_FINAL.md` as one of the "read these first" docs and instruct
  "never read it whole." Update those pointers to the new split.

**Acceptance:**
1. `ARCHITECTURE.md` exists and holds the durable design content; `MCU_Architecture_v2.1_FINAL.md` is either removed or reduced to a superseded stub pointing at its replacement.
2. Every one of §17's 50 rows carries an explicit current-status verdict, not just its original April resolution.
3. `session-log.md.txt` no longer exists in the working tree, and nothing it uniquely held is lost — verified by confirming its content is covered by `DECISIONS.md`/`STATUS.md` before deletion.
4. `AGENTS.md` and `CLAUDE.md`'s "Source of truth" table point at the new doc(s), not the retired one.
5. No code changes; the standard CI gate (lint/typecheck/test/build) stays green because nothing it exercises changed.

This batch touches no hosting/credentials and performs no destructive data operation, so
automatic close-out applies once the gate is green.

### ~~Batch 12 — Box sets + smart collections~~ 🟢 **shipped**
**Covers phases 11.3, 11.4, 11.5.** Their goals and acceptance criteria, recovered
**verbatim** from `MCU_Architecture_v2.1_FINAL.md` §16 at `d94a6b8~1` — Batch 10 removed
§16 and the ledger did not carry the criteria forward, so `batch-start.md` step 2's
"restate them verbatim" had nothing to read (`DECISIONS.md` #54).

> **Phase 11.3: Box Set CRUD**
> - Admin creates a box set, adds collection_items
> - Series linking
> - **Acceptance:** Admin creates "Columbia Noir Vol 4" with 4 items
>
> **Phase 11.4: Box Set Display & Completion**
> - Box set grid view
> - Per-set completion ("3 of 4")
> - **Acceptance:** Browsing box sets shows all with status
>
> **Phase 11.5: Smart Collections**
> - Create/edit/delete smart collections
> - Dynamic filter evaluation
> - Pin to dashboard
> - **Acceptance:** Creating "Unwatched 4Ks from 2010s" lists correct films and updates live

Schema per §3.23 (`smart_collections`), §3.24 (`box_sets`) and §3.25 (`box_set_items`);
endpoints per §6.5's own table. Two shapes differ from the tables as drawn and both are
recorded in migration `011`'s docstring: `box_sets` gains `deleted_at` (house convention;
the row groups real discs), and both new parents gain `updated_at` with `009`'s trigger.

**`sub_category` is neither read nor rewritten.** 627 live items carry one across 106
distinct values, and it is tempting to seed box sets from the ~30 matching /box|vol|set/.
It would be wrong: the same column holds "Clint Eastwood" (64 items) and "Hitchcock" (30),
which are groupings of a person's work rather than boxes. §11.3's acceptance is
*"Admin creates …"* precisely because the judgement is a person's.

This batch touches no hosting/credentials and performs no destructive data operation, so
automatic close-out applies once the gate is green.

### ~~Batch 13 — Completion sets~~ 🟡 **shipped**
**Covers phases 11.1 and 11.2**, verbatim from `MCU_Architecture_v2.1_FINAL.md` §16 at
`d94a6b8~1` (`DECISIONS.md` #54):

> **Phase 11.1: Completion Sets Data & Refresh**
> - Seed director, franchise, award sets
> - Weekly refresh job from TMDB collections
> - **Acceptance:** Refresh job runs live against TMDB and populates `completion_sets` with ≥ 20 sets (directors, franchises, awards); Hitchcock set lists every Hitchcock film TMDB returns; re-running after a TMDB change updates the affected rows.
>
> **Phase 11.2: Completion Insights UI**
> - Progress bars per set
> - Missing films list with posters
> - Bulk "add missing to wanted list"
> - **Acceptance:** Opening Insights shows ≥ 20 sets with owned/missing counts

**Three things in that spec do not hold, all recorded rather than worked around.**

1. **"Bulk add missing to wanted list" was dropped.** The wanted list does not exist —
   §3.5 designs `wanted_list`, **Batch 18** builds it, and `/watchlist` is a "coming soon"
   stub. Shipping the button would ship a control that does nothing (`DECISIONS.md` #50,
   `STATUS.md` gotcha 5). 11.2's acceptance criterion does not mention it. **Batch 18 owns
   adding it.**
2. **"awards" has no source.** TMDB has no awards API, so a Best Picture set has to be
   typed by hand — which is what §3.15's `curated_list` type is for. Not built here.
3. **"franchises" needs a column this app does not have.** TMDB's `belongs_to_collection`
   is returned by `get_movie_full` and never stored, so learning it for the 1,086
   identified films is a schema change plus a 1,086-call backfill — its own piece of work.

**What the sets are built from instead: the collection's own credits.** `movie_credits`
already holds real TMDB person ids, so the top 20 directors and top 20 actors by owned
count give 40 sets with no name-matching step to get wrong — which matters, because
gotcha 1b is the record of what fuzzy TMDB matching did to this app once already.

**"Weekly" is not scheduled by this batch.** A Railway cron is a hosting change and stays
explicit. `src/scripts/refresh_completion_sets.py` and `POST /insights/completion/refresh`
are what a schedule would call; wiring one is an owner action.

### ~~Batch 14 — Stats + export~~ 🟢 **shipped**
**Covers phases 13.1, 13.2, 13.3, 13.4**, verbatim from §16 at `d94a6b8~1`
(`DECISIONS.md` #54):

> **Phase 13.1: Stats Dashboard** — Format breakdown pie · Genre bar chart · Decade distribution · Most-watched · Collection value over time. **Acceptance:** Stats page loads in < 1s with all charts populated
>
> **Phase 13.2: Activity Feed** — Timeline of recent additions, watches, price drops, loans. **Acceptance:** Home dashboard shows last 20 events across all users
>
> **Phase 13.3: Collection Export (CSV, JSON)** — Full collection export endpoints · Download links. **Acceptance:** CSV opens cleanly in Excel; JSON is valid
>
> **Phase 13.4: Collection Export (PDF, HTML)** — Printable PDF with posters · "Coffee table" HTML style. **Acceptance:** PDF looks presentation-ready; HTML prints well

**"All charts populated" cannot be literally true, and the page says so rather than
drawing zeros.** Measured against live Neon before any code was written: `watch_log` holds
**0 rows** and `purchase_price`/`purchase_date` are NULL on **all 1,857** items, because
the spreadsheet never carried a price. So "most watched" and "collection value over time"
have no data — while formats, genres, decades and sections all do. Both empty charts state
what they are waiting for, and the response carries `itemsWithPrice` so an empty series can
distinguish "nothing recorded" from "nothing bought". An empty chart reads as a broken
chart; that is gotcha 19's lesson applied to a dashboard.

**Two of §13.2's four feed sources do not exist yet** — price drops are Batch 20, loans are
Batch 15. Both write into the same endpoint when they land.

**There is no server-side PDF renderer, by decision** (`DECISIONS.md` #62). Every option
needs system libraries in an image **Railway builds and CI does not**, so a missing shared
object fails a deploy rather than a pull request. `/export/collection.html` is laid out for
print and the browser's own "Save as PDF" produces the file — one artifact for both halves
of §13.4, with no dependency the gate cannot prove.

### ~~Batch 15 — Trash, audit UI, lending~~ 🟢 **shipped**
**Covers phases 13.5, 13.6, 12.5**, verbatim from §16 at `d94a6b8~1`
(`DECISIONS.md` #54):

> **Phase 13.5: Trash & Restore UI** — List soft-deleted items per table · Restore / permanently delete actions. **Acceptance:** Deleted item in Trash; restoring brings it back with full state
>
> **Phase 13.6: Admin Audit Log UI** — Filterable log of all admin actions. **Acceptance:** Making 5 test changes shows 5 entries with correct diffs
>
> **Phase 12.5: Lending Tracker** — Mark as lent / returned · Loans page · Reminder notifications for overdue. **Acceptance:** Lending a disc shows it in Loans; overdue triggers a push

**12.5's second acceptance clause cannot be met and no substitute was shipped.** "Overdue
triggers a push" needs push, and there is no VAPID key, no subscription store and no
endpoint — that is **Batch 11**, which stops for an owner credential checkpoint. An overdue
loan is shown in red and counted; `loans.reminder_sent` exists for Batch 11 to write and
nothing reads it. A toggle promising a notification that never arrives is the defect Batch
9 refused to ship (`DECISIONS.md` #50).

**The permanent delete is the first irreversible operation in this app**, and the mechanism
matters more than the endpoint (`DECISIONS.md` #64). `003`'s `soft_delete` trigger rewrites
every DELETE, so the destroy path has to get past it — and **not** with
`ALTER TABLE ... DISABLE TRIGGER`, which is persistent and *global*: a process death
between disabling and re-enabling would make every delete in the app permanent while the
trash kept showing an empty page. Migration `013` makes the trigger skip on a
transaction-scoped `SET LOCAL`, turned off again immediately so it covers one statement.

**`wanted_list` is absent from the trash, not empty.** §6.30 names it; Batch 18 builds it.
The API refuses the table name rather than answering "nothing here".

### ~~Batch 16 — Watch providers + recommendations~~ 🟢 **shipped**
**Covers phases 7.1 and 7.2**, verbatim from §16 at `d94a6b8~1` (`DECISIONS.md` #54):

> **Phase 7.1: TMDB Watch Providers Integration** — `GET /api/v1/movies/{id}/streaming` · Region-aware (user's streaming_region) · Display on detail page. **Acceptance:** For a popular film, UK streaming options shown correctly
>
> **Phase 7.2: Recommendations & New Releases** — TMDB `/recommendations` on detail page · Flag as owned / wanted / unowned · New releases feed filtered by collected genres. **Acceptance:** Detail page shows 10+ recommendations with correct ownership flags

**`profiles.streaming_region` did not exist.** §7.1 says "user's streaming_region"; the only
region column in the schema was `collection_items.region_code`, which is a disc's Blu-ray
region — a different thing entirely. Migration `014` adds it, defaulting to `GB`, with a
CHECK on the two-letter shape because TMDB answers an unrecognised key with an **empty map
rather than an error**: a lower-cased "gb" would make every film appear to stream nowhere.

**"Wanted" was dropped from the ownership flags.** §7.2 lists "owned / wanted / unowned";
the wanted list is §3.5 and **Batch 18** builds it. Two states are what the app can
distinguish today, and the zod enum has exactly two so a third cannot be rendered by
accident.

**Nothing is cached.** Streaming rights move constantly, so a stale answer is a wrong
answer with a confident face. Contrast `completion_sets`, which caches precisely because a
filmography barely changes.

### ~~Batch 17 — Release calendar + iCal~~ 🟡 **shipped**
**Covers phases 7.3 and 7.4**, verbatim from §16 at `d94a6b8~1` (`DECISIONS.md` #54):

> **Phase 7.3: Release Calendar Data Source** — Populate release_calendar from TMDB upcoming + curated sources · Filter by genres of interest. **Acceptance:** Live ingestion run populates `release_calendar` with ≥ 30 rows spanning the next 3 months (not seeded data); Calendar page renders them.
>
> **Phase 7.4: Calendar UI & iCal Feed** — Monthly calendar view · `/api/v1/calendar.ics` endpoint · Subscribe button with copy-link. **Acceptance:** Subscribing in Apple Calendar successfully displays events

**7.4's acceptance cannot be verified from here** — it needs a real calendar app on a real
device. What *was* verified: the feed serves 200 with no `Authorization` header, 32 events,
correct escaping and 75-octet folding, and the document is well-formed RFC 5545. **Owner
action: subscribe in Apple Calendar and confirm the events appear.**

**"Curated sources" is two things, not four.** §6.33 names Criterion and boutique-label
announcements, award ceremonies and sale events. Only the last has a source this app can
reach without a scraper, so sale events are a small dated list in `services/calendar.py`
and **boutique-label announcements are left to Batch 19's scraper framework** — not
half-built here.

**The `.ics` URL is the app's first unauthenticated surface**, and is treated as a
credential: 256 bits of entropy, stored SHA-256-hashed like a refresh token, one live token
per person enforced by a partial unique index, rotated on every subscribe, `noindex` and
`no-store`, and a revoked token answering identically to a never-existent one. The feed
carries no personal data at all — a test asserts it.

**A security review of this batch found a real content-injection hole in the serialiser**
(`DECISIONS.md` #73). Nothing writes `release_calendar.url` yet; **Batch 19's scrapers are
what would have armed it.**

### ~~Batch 18 — Wanted list + retailers~~ 🟢 **shipped**
**Covers phases 5.1 and 5.2**, verbatim from §16 at `d94a6b8~1` (`DECISIONS.md` #54):

> **Phase 5.1: Wanted List CRUD** — Add, edit, remove endpoints · Wanted list page UI with cards · Preferred format, max price, currency. **Acceptance:** Adding to wanted list from detail page and listing it works both ways
>
> **Phase 5.2: Retailer Management** — `retailers` CRUD UI · Admin adds retailer with base URL, deals URL, selectors · Seeded default retailers. **Acceptance:** Admin adds a new retailer; it's saved and enabled

**This batch pays four debts.** Every one of them was deferred here because §3.5 had no
table, and each was recorded rather than fudged at the time:

| Batch | What it deferred | Now |
|---|---|---|
| 13 | §11.2's "bulk add missing to wanted list" — dropped | the button exists on a completion set |
| 15 | the `wanted_list` trash tab — the API **refused** the name | a real tab, with `retailers` beside it |
| 16 | §7.2's third ownership state — a two-value enum | `owned` / `wanted` / `unowned`, with a badge |
| 17 | `release_calendar.is_wishlist_match` — created, never written | still unwritten; left to whichever batch next touches ingestion |

**Seeded retailers arrive with no selectors, and the UI says so.** §5.2 asks for "seeded
default retailers" and §3.16 names six; a seeded row is a name and a URL, not a working
scraper. Inventing CSS nobody has run against a live page would be worse than none — the
ledger's own risk note for Batch 19 is that a wrong selector *"does not error — it selects
the wrong node and persists a plausible wrong number"*. `configuredCount` is 0 and the page
says why.

**Seeding is an endpoint, not a migration**, so it is idempotent, re-runnable and
inspectable — a migration that inserts rows makes `downgrade` ambiguous and CI cannot prove
either direction.

### ~~Batch 19 — Scraper framework~~ 🔴 **shipped; acceptance met 2026-09-09 (`DECISIONS.md` #111)**
**Covers phases 5.3 and 5.4**, verbatim from §16 at `d94a6b8~1` (`DECISIONS.md` #54):

> **Phase 5.3: Scraper Framework** — Generic CSS scraper that uses retailer config · Built-in scrapers for HMV, Amazon UK, Blu-ray.com, Zavvi, Arrow, CEX · Error handling with retry and auto-disable after 3 fails. **Acceptance:** Each built-in scraper runs against the **live** retailer and persists ≥ 1 `price_checks` row per scraper for a real wanted item; total `price_checks` rows after the run verified > 0.
>
> **Phase 5.4: Test Scraper Tool** — "Test scraper" button in retailer UI · Runs selectors against live page, displays sample results. **Acceptance:** Admin validates a new retailer before enabling

**Neither acceptance criterion is met by this batch, by design.** Both require live
requests to real shops, which `group-start.md` makes a hard stop:

> "A batch whose acceptance requires **live third-party requests** (scraper runs against
> real retailers, live eBay or mailbox calls) stops before those runs. The owner performs
> them. Fixture-backed tests may run unattended; live ones may not."

That is Group F's own **checkpoint: live scraper acceptance runs**, which sits between this
batch and Batch 20. The framework is built and fixture-tested; the runs are the owner's.

**The whole batch is shaped by one sentence in its risk note** — *"a layout change does not
error — it selects the wrong node and persists a plausible wrong number, which then feeds
price-drop alerts and aggregates. Build a per-scraper 'last known good shape' assertion, not
just a success/fail counter."* `services/scraping/extract.py:check_shape` is that
assertion, and a result failing it is a **failure**, never data (`DECISIONS.md` #79).

**A built-in reports `verified: false` until a live page-shape check passes**, and the UI
says so. A selector nobody has run against a live page is a guess, and the honest state of a
guess is unverified (#80). Those checks ran on 2026-09-09: **five shops passed** — Zavvi,
Arrow (on its UK domain), 101 Films, Second Sight and Powerhouse — and **four are
permanently unverified**, because HMV and CEX disallow the search routes, Amazon blocks
automated access, and Blu-ray.com is a catalogue rather than a shop (#91). They stay listed
with the reason rather than being deleted. eBay takes the general-market role on approval.

**The framework fetches URLs a person typed, which is a new kind of surface for this app.**
`services/scraping/fetcher.py` resolves the host and refuses anything not publicly
routable — re-checked at **every redirect hop**, because httpx would otherwise follow a 302
into an internal address (#81).

### ~~Batch 27 — Gift links~~ 🟡 **shipped**
**Covers phases 12.1 and 12.2**, verbatim from §16 at `d94a6b8~1` (`DECISIONS.md` #54):

> **Phase 12.1: Gift Link Creation** — CRUD for gift_links · Filter configuration · Slug-based public URL. **Acceptance:** Admin creates a link; visiting the slug renders public list
>
> **Phase 12.2: Public Gift Page** — Read-only rendering with posters and retailer links · No auth required · Basic filters visible to viewer. **Acceptance:** Non-logged-in visitor can browse Dad's wanted list

**§3.21's slug design was not followed, deliberately.** It says *"id | UUID (PK) | Public
slug used in the URL"*, and §6.26's worked example is `/gift/a8f3b2c1` — **eight hex
characters, 32 bits**. That is enumerable, and what would be enumerated is a named person's
wish list. The slug is its own column holding 128 bits (`DECISIONS.md` #83).

**The public response model is deliberately unrelated to the admin one** (#85). It could
share a base and must not: the risk of this feature is one admin field reaching the public
page because a model was reused. In particular the page never says **what the recipient
already owns** — a film can be wanted *and* owned (a DVD-to-4K upgrade), Batch 18 shows that
to the admin, and it has no business on a page shown to family.

**Every reason a link does not work answers identically** — missing, expired, deactivated
and revoked are one 404 with one body, so a visitor cannot learn whether a guessed slug was
ever real (#86).

**The slug is stored in plaintext, unlike Batch 17's feed token** (#84). That is a reasoned
difference, not an inconsistency: a gift link exists to be re-shared and re-shown, which
hashing would make impossible.

**Security review: run, and it found four things.** The ledger's own note says this batch
"needs its own security review", and the owner asked for it before close-out. An independent
pass verified all six intended properties with file-and-line evidence and reported **no
security findings at its confidence bar**. What it did surface were real defects, all fixed
here:

| Found | Severity | Fixed by |
|---|---|---|
| `_retailer_links` ran **inside** the per-film loop, re-reading the whole `retailers` table per film — 50 identical queries for a 50-film page, on the unauthenticated endpoint | performance | hoisted; a test asserts exactly one `FROM retailers` per page |
| **The service worker cached `no-store` responses.** `sw.ts` matched any GET under `/api/v1/` by pathname alone, so a gift page a family member opened was stored for 24h in *their* browser against the API's explicit instruction — and the route's own comment claiming "the API sets no `Cache-Control`" had become false | correctness / privacy | the route now matches same-origin only and excludes both capability URLs; the stale comment is corrected |
| `Decimal("NaN")` **parses**, so the `<= 0` guard raised `InvalidOperation` rather than the `try` catching it — a 500 on an admin-only field in **Batch 18's already-merged code** | bug | `is_finite()` check; a test covers NaN, Infinity and sNaN |
| `view_count += 1` was a read-modify-write in Python | correctness | atomic `SET view_count = view_count + 1`; a test asserts the SQL |

Two things the review named as conscious trade-offs rather than defects: the slug is stored
in plaintext (`DECISIONS.md` #84 — a gift link must be re-shareable, unlike Batch 17's feed
token), and it transits request logs the way any path parameter does.

### ~~Batch 36 — Command palette + shortcuts~~ 🟢 **shipped**
**Covers phases 6.3 and 6.4**, verbatim from §16 at `d94a6b8~1` (`DECISIONS.md` #54):

> **Phase 6.3: Command Palette (⌘K)** — Modal with fuzzy search · Indexes films, pages,
> actions, recent items · Keyboard navigation. **Acceptance:** ⌘K opens instantly; typing
> "blade" surfaces Blade Runner films; Enter navigates
>
> **Phase 6.4: Keyboard Shortcuts** — Global shortcuts (g+h, g+c, /, n, ., ?) · Help modal
> listing all shortcuts (triggered with ?). **Acceptance:** All documented shortcuts work;
> help modal shows all

`1425f91` — a Cmd/Ctrl+K palette indexing every page, the admin-only write action, and
films (reusing Batch 5's `/search`, not a re-implementation), plus recently-viewed films
tracked in localStorage. All ten `g`-chord/`/`/`n`/`?`/Esc shortcuts and the help modal
are centralized in one `useKeyboardShortcuts` hook; `SearchBar`'s pre-existing `/`
handler now defers to it (`mcu:focus-search`) instead of the two owning the same key.

**One fact in §7.5's fuller shortcut table had decayed, so it was dropped rather than
built wrong**: `.` is specified to open AI-assistant chat, and the palette's "recent
conversations with the AI assistant" index depends on the same feature — both depend on
Batch 31, which is still planned, not shipped. Same treatment Batches 8/9 gave dead
onboarding steps that outlived their backing feature.

**Verified live in a browser** (Ctrl+K open, empty-state page index, fuzzy filter
narrowing "wanted" to one result, Enter navigating and closing, Escape closing, a `g s`
chord landing on `/stats`) against the dev server with `VITE_SKIP_AUTH`, since the local
API wasn't running. **Not independently browser-verified**: `?` and `/` — the browser
automation tool cannot synthesize a real `key: '?'`/`key: '/'` keydown (confirmed via a
raw listener: `shift+/` and `/` both arrive as `key: ''` through it) — and "typing
'blade' surfaces Blade Runner", since no local API/Postgres was running to search
against. Both rest on the 27 new unit/integration tests, which dispatch real
`KeyboardEvent`s and mock the search endpoint directly.

### Batch 37 — On-this-day + rewatch 🟢
**Covers Phase 11.6**, recovered verbatim from §16 at `d94a6b8~1`
(`DECISIONS.md` #54):

> **Phase 11.6: On-This-Day & Rewatch Memories** 🟢 Sonnet 4.6
> - On-this-day query from watch_log
> - Rewatch suggestions (highly-rated, not recently watched)
> - Optional daily push
> - **Acceptance:** If a watch was logged a year ago, today's dashboard surfaces it

`watch_log` was built early in Batch 6 (`DECISIONS.md` #35), but the feature remains
inert until it has enough history to produce a real anniversary. The acceptance criterion
must therefore be proved with a date-controlled test fixture, not by waiting a calendar
year. The optional daily push depends on Batch 11's VAPID-key checkpoint; it is deferred
to that batch and is not part of Batch 37's acceptance criterion.

This batch touches no hosting/credentials and performs no destructive data operation, so
automatic close-out applies once the gate is green.

---

## Criteria recovered for the 2026-09-09 overnight run

`DECISIONS.md` #54 requires a planned batch's criteria to be written here **before** any code
is written. Six were recovered verbatim from §16 at `d94a6b8~1` on 2026-09-09; **Batch 20's and
Batch 35's were missed and were recovered the same way on 2026-09-10**, when the run reached
them and `STATUS.md`'s claim that all eight were present turned out to be wrong.

### Batch 11 — Notifications + push 🟢
**Covers Phases 6.1, 6.2 and 5.11:**

> **Phase 6.1: Notification Preferences** 🟢
> - Per-category toggles
> - Digest mode and quiet hours
> - **Acceptance:** Disabling "deals" stops deal pushes; quiet hours suppress evening alerts
>
> **Phase 6.2: Multi-Device Push Subscriptions** 🟢
> - Per-device subscription records
> - Test notification button
> - **Acceptance:** Admin connects phone + laptop; both receive pushes; removing one doesn't silence the other
>
> **Phase 5.11: Sale Season Calendar Events** 🟢
> - Seeded data for Prime Day, Black Friday, Boxing Day, Criterion Flash Sale, etc.
> - Pre-sale push notifications
> - **Acceptance:** Test date set 2 weeks before a seeded event triggers a reminder

**The credential landed on 2026-09-09 and its names are now fixed by what is in Railway:**
`VAPID_PUBLIC_KEY`, `VAPID_PRIVATE_KEY`, `VAPID_SUBJECT`. The key pair was verified to match.
`VITE_VAPID_PUBLIC_KEY` is deliberately **not** yet set on Vercel — it is a build-time Vite
variable, so it does nothing until this batch ships code that reads it. Setting it is a
hosting change and therefore an owner action at the end of this batch, not during it.

**6.2's acceptance cannot be met by an agent.** "Admin connects phone + laptop; both receive
pushes" needs two real devices holding real subscriptions. Build the per-device subscription
records and the test-notification button, prove the send path against a stub push service,
and **defer the criterion to the owner** — the same shape as Batch 19. Say so plainly in the
close-out rather than implying it passed.

**6.1 and 5.11 are provable tonight** with a date-controlled fixture, which is Batch 37's
pattern: quiet hours and "two weeks before a seeded event" are both clock questions.

**This batch owes two debts.** Batch 15 shipped §12.5's "overdue loan triggers a push"
without the push, and Batch 19 deferred price-drop notifications here. Both land now.

### Batch 30 — AI assistant, client + caps 🟡
**Covers Phases 9.1 and 9.7:**

> **Phase 9.1: Claude API Client** 🟢
> - Anthropic SDK integration
> - System prompt scaffolding
> - Token + cost logging per message
> - **Acceptance:** Simple text prompt returns a response; tokens logged
>
> **Phase 9.7: Usage Caps** 🟢
> - Per-user daily message / cost cap
> - Graceful "limit reached" message
> - **Acceptance:** Sending over the cap blocks with clear messaging; resets next day

`ANTHROPIC_API_KEY` was set in Railway on 2026-09-09. **The default cap is 50 messages per
person per day** (owner, 2026-09-09), editable in the app afterwards — a starting value, not
a commitment.

**Do not guess a model id.** The April spec predates the current lineup by two generations.
The Claude 5 family is current: `claude-opus-5`, `claude-sonnet-5`, `claude-fable-5-1`, plus
`claude-haiku-4-5-20251001`. Sonnet 5 is the sensible default for an assistant answering
questions about a film collection; the id belongs in config, not scattered through the code.

**9.1's acceptance spends real money on the owner's key.** One live call is enough to satisfy
it — do not loop.

### Batch 31 — AI assistant, tools + chat 🔴
**Covers Phases 9.2, 9.3 and 9.4:**

> **Phase 9.2: Tool Definitions** 🔴
> - Tool schemas for major endpoints (search, add_wanted, log_watch, etc.)
> - Role-aware tool filtering (admin vs viewer)
> - **Acceptance:** Tool list differs correctly between admin and viewer
>
> **Phase 9.3: Chat UI** 🟢
> - Conversation list and detail
> - Streaming response display
> - Floating chat button on every page
> - **Acceptance:** User sends message, streamed response renders progressively
>
> **Phase 9.4: Tool Execution with Confirmation** 🟢
> - When Claude calls a write tool, UI confirms before executing
> - **Acceptance:** "Add X to wanted list" prompts confirmation; cancelling aborts

**This is the batch `DECISIONS.md` #12 warned about** — the second consumer that would reopen
the response-envelope question. It does not: tools call the same endpoints the web app calls,
through the same schemas. If a tool wants a shape no endpoint returns, that is a finding to
report, not a reason to add an envelope.

**9.4's confirmation is a safety boundary, not a nicety.** A write tool must not execute
before the user confirms, and cancelling must leave nothing behind. Batch 36's command
palette already dropped its AI-conversations index waiting for this batch.

### Batch 32 — Voice input 🟢
**Covers Phase 9.5:**

> **Phase 9.5: Voice Input** 🟢
> - Web Speech API integration
> - Mic button, transcribes to text input
> - **Acceptance:** Tapping mic, speaking a query, sends correct transcription

**Depends on Batch 31 existing** — the transcription is sent to the chat input, so building it
first is a microphone button wired to nothing. `microphone=(self)` has been live in
`vercel.json` since Batch 2, so no hosting change is needed.

**Its acceptance needs a human speaking into a microphone** and is therefore **deferred to the
owner**, like 6.2.

### Batch 25 — Photo uploads 🟢
**Covers Phase 3.10:**

> **Phase 3.10: Photo Uploads** 🟢
> - Upload to Supabase Storage (max 5 per item, 5MB each)
> - Camera capture or file picker on mobile
> - Gallery display on detail page
> - **Acceptance:** Upload succeeds; photos appear in gallery; deletion works

**The storage line in that phase is dead.** There is no Supabase project (`DECISIONS.md` #17)
and the owner settled storage as **Neon** on 2026-09-09 — photo bytes in Postgres, served
through the API. That makes three changes to the phase as written:

- **A new `item_photos` table**, not §3.4's `photo_urls` JSONB array of external URLs.
- **A ~300 KB per-photo cap after server-side resize** (owner, 2026-09-09). The spec's raw
  5 MB × 5 × 1,857 ≈ 46 GB is not sensible in a database that is 35 MB today; at 300 KB the
  worst case is ≈ 2.8 GB and the realistic case under 200 MB.
- **No CSP change is needed.** Images come from the API origin, which `connect-src` already
  allows — so the second half of Group H's `vercel.json` note is retired. Serve them with a
  strong `ETag`/`Cache-Control` so Batch 8's service worker caches them; there is no CDN in
  front of Postgres.

### Batch 20 — Price scraping + drop alerts 🟡
**Covers Phases 5.5, 5.6 and 5.8:**

> **Phase 5.5: Daily Price Scraping Job** 🟢
> - APScheduler job running daily
> - Iterates through active wanted items × enabled retailers
> - Inserts price_checks rows
> - **Acceptance:** First overnight run completes; same-day `price_checks` row count ≈ (active wanted items × enabled retailers) within ≤ 10% failure margin; failures logged with retailer + reason.
>
> **Phase 5.6: Price Drop Trigger & Push Notification** 🔴
> - Postgres trigger after price_check insert: if price ≤ max_price and not notified, queue push
> - Web Push via pywebpush with VAPID
> - Service worker shows notification
> - **Acceptance:** Setting max_price above current price and running scrape triggers a push on test device
>
> **Phase 5.8: Daily Aggregation Job** 🟢
> - Nightly job rolls price_checks > 90 days old into price_history_daily
> - **Acceptance:** After backdating test data, rows > 90 days are aggregated and raw rows removed

**Recovered late.** `STATUS.md` claimed all eight of the overnight batches had their criteria
here; only six did. These are verbatim from §16 at `d94a6b8~1`, like the others.

**Four things the April spec no longer knows.**

- **5.5's acceptance is superseded by `DECISIONS.md` #112**, decided before this batch was
  built and on the evidence of #111's live run. It now reads: *the same-day row count is ≈
  (attempted pairs − not-stocked pairs) within a ≤ 10% failure margin, with every failure
  logged with its retailer and reason.* As originally written it assumed every shop stocks
  every film, which no shop does — 7 wants × 5 shops predicted 35 rows and the correct
  answer was 6.
- **"APScheduler job running daily" is dead.** `DECISIONS.md` #60 rules out an in-process
  scheduler: it runs once per container, so a second instance silently doubles every scrape.
  The schedule is a Railway cron and therefore an owner action. This batch ships the endpoint
  and leaves the cron on `OWNER-ACTIONS.md` — which is also why *"first overnight run
  completes"* cannot be met by an agent.
- **5.6's "Postgres trigger" cannot work as described.** A trigger runs inside the
  transaction and cannot make an HTTP request to a push service; at most it could write a
  queue row. Batch 11 already built that queue — the `notifications` outbox — so the drop
  detection belongs in the scrape path, writing a `deals`-category notification. "Web Push
  via pywebpush" is likewise superseded: #115 implements RFC 8291 on `cryptography`, and the
  service worker already shows the notification.
- **5.6's acceptance needs a real device** and is **deferred to the owner**, like 6.2. What
  can be proved here is that a price at or below `max_price` queues exactly one notification,
  that a second scrape at the same price queues none, and that the payload reaches the send
  path.

**One category question this batch settles.** §3.19 designs `price_drops` and `deals` as
*separate* toggles — the first for the wanted list, the second for Batch 22's deals feed.
Batch 11 shipped a single `deals` category, matching §6.1's own acceptance wording
("disabling deals stops deal pushes"), and this batch is its sender. **Batch 22 owns adding a
second category for the feed** if it wants one; it must not quietly reuse this one.

**5.8 needs a table that does not exist.** §3.18 designs `price_history_daily` — `wanted_id`,
`retailer_id`, `date`, `min_price`, `max_price`, `avg_price`, `check_count` — and nothing has
created it. Its acceptance ("after backdating test data") is fully provable in CI, unlike the
other two.

### Batch 20b — Shops that answer 429 🟡 — **shipped: first half 2026-10-01 (`548160f`, [#19](https://github.com/CraigR973/mcu-app/pull/19)), second half 2026-10-02 (`abc17d6`, [#25](https://github.com/CraigR973/mcu-app/pull/25)); read back 3 Oct: a minute's wait does not get past the limit**
**As shipped (second half), live 2 Oct 23:51 UTC with migration 045:** a refused request waits for the shop's
`Retry-After` (up to 90 s, never less than the usual 2 s; a missing, unreadable or longer value
keeps 2 s and says so) before its one retry; the sale-page check follows the same rule;
`scrape_runs.refusals` records each refusal's ask, wait and whether the retry got through, and
the job's summary counts them; the nightly run commits before each request and checks a pooled
connection before reuse; "Run now" keeps 2 s. Local gate and CI green first time (1,750 API
tests, warnings unchanged at 178; web 464, shared 123).

**The first night under the second half, 3 Oct 03:03–03:31 UTC (read back the same morning;
the second half's last criterion).** No shop switched off. 40 asked, 6 priced, 25 refused.
**27 refused requests waited the 60 seconds asked; 2 got through** (Powerhouse's Romper
Stomper, Second Sight's Bad Lieutenant) **and 25 were refused again**: 101 Films 9 of 9,
Powerhouse 8 of 9, Second Sight 8 of 9. On 2 Oct the 2-second retry got 4 of 29 through, so
waiting is no better. Every one of the 52 refused requests said `retry-after 60; server
cloudflare; title "Too many requests"`, none `cf-mitigated`. Each Shopify shop refused its first
request (Powerhouse 03:03:23, 101 Films 03:12:36, Second Sight 03:22:26), 101 Films after nine
minutes in which the app asked it nothing. The run took 28 minutes, against 2.
- **So the limit is not this app's to wait out: most refusals survive a minute.** The one option
  left is a fixed outbound address for `cron-scrape`, a Railway setting and so a hosting
  change: Craig's call (`OWNER-ACTIONS.md` 28). Whether a fixed address cures it is not proved.
- **22c waits on that call:** a sale's further pages at Second Sight would meet the same limit.
- 101 Films and Second Sight are `blocked` (Second Sight's count still 1); Powerhouse priced one
  want and is `success`. Batch 21 is unchanged.

**As shipped (first half):** the fetcher raises a refusal for a `429`, carrying `Retry-After`,
`cf-mitigated`, `server` and the page's title; the runner logs each refused request
(`scrape_refused`), keeps refusals out of the auto-disable count, and records a shop that only
refused as `blocked`, its count left alone. A genuine failure beside refusals still counts.
No migration: Batch 16's CHECK already allowed `blocked`. Local gate and CI green first time
(1,719 API tests, warnings unchanged at 178; web 458, shared 119). ~~**Open:** the 2 Oct
03:00 UTC check read back~~ **read back 2 Oct: no shop switched off; every refusal a 60 s
`Retry-After`** (below). **The second half is built from that one night**, at Craig's word on
2 Oct 23:28 UTC, so the 3 Oct check is its first night (#240). 101 Films and Powerhouse went
back to 0 failures on 2 Oct.

**Written 30 Sep at Craig's word ("yes, write a batch for this"); builds at his go, after the
1 Oct 03:00 UTC shop check, which is its first evidence.** Opus 5 · high / GPT-5.6 Sol ·
High: request pacing against live shops. Criteria authored 30 Sep, before any code (#54).

**Found 30 Sep** (Batch 21's session): the 03:00 UTC shop check got `429 Too Many Requests` on
21 of 33 checks, from Second Sight, 101 Films and Powerhouse, the three Shopify shops. Zavvi
and Arrow answered normally, and the six nights before had no `429` at all. 101 Films and
Powerhouse each took a consecutive failure, and **three such nights would switch a working
shop off**. The run asked 33 questions against 22 on earlier nights, with one second between
requests to the same shop; two wants added on 30 Sep (Batch 21's) take 1 Oct's to about 50.

**Diagnosis, 1 Oct (read-only: `scrape_runs`, `retailers`, the `cron-scrape` logs of both
nights, and the fetcher).** This is the first criterion below, written before any code.

| Night | Refused | 101 Films | Powerhouse | Second Sight | Zavvi, Arrow |
|---|---|---|---|---|---|
| 30 Sep, 8 wants | 21 of 33 | 8 of 8 | 7 of 8 | 6 of 8 | none |
| 1 Oct, 10 wants | 29 of 42 | 10 of 10 | 10 of 10 | 9 of 10 | none |

- **Which shops:** the three Shopify shops, every failure a `429`. No other reason appeared.
- **After how many requests: none.** The run goes shop by shop, so a shop's first request of
  the night comes after a quiet day, and both nights each Shopify shop refused that first
  request and its retry two seconds later. The few that got through came mid-list (1 Oct:
  only Second Sight's Romper Stomper). So **this run's own pace is not what trips the limit**,
  and a longer pause alone is unlikely to cure it. Something changed between the 29 and 30
  Sep checks: perhaps Railway's shared outbound address, perhaps the shops' platform now
  refusing a client that names itself a price checker (`USER_AGENT`). The logs cannot say.
- **How quickly:** 1 Oct's run took 125 s. Powerhouse 03:02:43–03:03:15, Zavvi to 03:03:31,
  101 Films to 03:04:03, Arrow to 03:04:16, Second Sight to 03:04:48. A refused want costs
  two requests two seconds apart, then the one-second pause: about 3 s a want, ~30 s a shop.
- **`Retry-After`: unknown.** The fetcher raises on any status from 400 with the code alone
  (`fetcher.py`, "The page answered 429") and keeps no headers, and the job logs only its
  summary, never a request. The batch has to record it.
- **Auto-disable is one night away:** 101 Films and Powerhouse stand at 2 consecutive
  failures and Second Sight at 1, so a third refused night (2 Oct, 03:00 UTC) switches 101
  Films and Powerhouse off.
- **It also holds up Batch 21**, whose third want needs a Shopify shop's price.

**The first night under the first half, 2 Oct 03:04 UTC (read back the same night; the
first half's last criterion).** No shop was switched off: 101 Films and Powerhouse each got a
price and went back to 0 failures, and Second Sight was recorded `blocked` with its count
held at 1. 42 asked, 7 priced, 25 refused (Powerhouse 9, Second Sight 9, 101 Films 7), Zavvi
and Arrow none. **Every refusal said the same: `retry-after 60; server cloudflare; title "Too
many requests"`**, and none carried `cf-mitigated`. So it is a rate limit asking for a
minute, not a challenge page or a block.

- **Still refused from the first request.** Each Shopify shop's first request of the night
  (Powerhouse 03:04:10, 101 Films 03:04:41, Second Sight 03:05:50) was refused, after a day
  in which the app asked them nothing. Whatever fills the limit is not this run's pace:
  most likely traffic sharing Railway's outbound address.
- **The limit leaks.** 54 refused requests in all; 4 of the 29 retries two seconds later got
  an answer (Powerhouse's Romper Stomper, priced; 101 Films' Castle Freak, priced, and two
  more), and Second Sight answered Romper Stomper first time.
- **What it suggests for the second half:** honour `Retry-After` (60 s, bounded) before the
  one retry, instead of the 2 s pause. A refused night would take up to about 30 minutes
  (29 refused wants × 60 s), unattended at 03:00. If refusals survive a minute's wait, the
  limit is the shared address's, and only a different outbound address would cure it, a
  Railway setting and Craig's call. 22c's extra pages would meet the same limit, so it
  waits for that answer.
- **Batch 21 is unchanged:** still 2 of the 3 wants (Dog Soldiers has Zavvi only).

**Split in two at Craig's word, 1 Oct ("2) yes"), after that diagnosis.** The first half
ships before the 2 Oct check, so no shop is switched off by refusals; the pacing half, and
22c after it, wait for two nights of the evidence the first half records.

**First half — acceptance:**
- A `429` is a refusal, not a broken scraper: it never counts towards auto-disable. A shop
  whose requests were all refused or answered "not here" is recorded as `blocked` (a status
  Batch 16 declared and nothing used), its failure count left as it was.
- Each refusal records what the shop sent back: `Retry-After`, `cf-mitigated`, `server` and
  the page's title, in the run's failure record and in a log line per refused request.
- The run's record still names every shop and want refused, and the job's summary counts
  them.
- Tests. Gate green.
- The first scheduled check after the merge is read back from `scrape_runs` and the job's
  log: no shop switched off by `429`s, and what the refusals carried.

**Second half — acceptance, rewritten 2 Oct 23:40 UTC from the 2 Oct night, before any code
(#54).** The proposal Craig said go to on 2 Oct, built from one night rather than two at his
word, so the 3 Oct check is its first night (#240). It replaces the 30 Sep draft, whose
per-shop pause the diagnosis ruled out: the shops refuse the first request of the night, so
spacing this run's own requests cannot be the cure.
- A refused request waits for the shop's `Retry-After` before its one retry, instead of two
  seconds, bounded at 90 seconds; a missing or larger value keeps today's pause and says so
  in the refusal's record. Still one retry, still sequential per shop.
- The sale-page check (22b) follows the same rule.
- The run's record says, for each refusal, whether the retry after the wait got through.
- **The nightly run holds no database transaction while it waits, and checks a connection
  before reusing it.** A refused night can leave the database untouched for ten minutes at a
  time (one shop's ten wants), longer than a network path reliably keeps an idle connection;
  a dropped connection would lose the whole night. *(Added from reading the runner: the
  proposal did not cover it.)*
- **"Run now" on /retailers keeps today's two-second pause**, and its record says it did: a
  run from the phone cannot hold a request open for half an hour. Only the scheduled check
  and the sale-page check wait.
- The first scheduled check after the merge is read back: refusals that survive a minute's
  wait are named. If most do, tell Craig, with the remaining option: a fixed outbound address
  for Railway, a hosting change and his call.
- Tests (a refused request's wait is bounded, honoured and reported). Gate green.

*Its cost, as stated on 2 Oct:* a refused night may take up to about 30 minutes at 03:00,
unattended (3 shops × 10 wants × a minute). 22c still waits for this half's read-back.

### Batch 35 — Movie night 🔴
**Covers Phases 8.3 and 8.4:**

> **Phase 8.3: Movie Night Session Start** 🟢
> - Session creation with filters
> - Invite URL for second user
> - **Acceptance:** Session created; second user joins via URL
>
> **Phase 8.4: Movie Night Swipe & Match** 🔴
> - Swipe-like UI (cards, left/right gestures)
> - Real-time sync via Supabase Realtime
> - Match detection, notification to both
> - **Acceptance:** Both users swiping on the same film triggers a match notification

**Recovered late**, with Batch 20's, for the same reason.

**Three things the April spec no longer knows.**

- **"Real-time sync via Supabase Realtime" is superseded by `DECISIONS.md` #113.** There is
  no Supabase project — #17 moved the database to Neon — and the owner settled this as
  Postgres `LISTEN`/`NOTIFY` with SSE to the browser. No new service, no new credential, no
  hosting step. **#113's constraint is the one to respect:** `LISTEN` occupies a connection,
  so the listener must not borrow from the request pool for the life of a session, or the
  pool exhausts and the whole app appears to hang.
- **"Notification to both" now has a transport.** Batch 11 shipped Web Push and a
  `movie_night` category, so a match can genuinely notify. Whether the *acceptance* is met by
  an agent depends on how the match is signalled: an in-app match rendered over SSE is
  provable here; a **push received on a device** is not, and is deferred like 6.2 and 5.6.
- **"Invite URL for second user" has a second user.** Mark's PIN was set on 2026-09-09, so
  both profiles can sign in — which is what a two-person acceptance criterion needs.

### Batch 23 — Specs scraper + display 🟡
**Covers Phases 3.7, 3.8 and 3.9:**

> **Phase 3.7: Blu-ray.com Specs Scraper** 🔴
> - Scrape video_specs, audio_specs, special_features, region_code, release_label
> - Handle multiple editions (prompt admin to pick)
> - Cache URL for future re-syncs
> - Unit tests with mocked Blu-ray.com HTML
> - **Acceptance:** Scraper run against 10 known **live** Blu-ray.com URLs persists correct specs to the matching `collection_items` rows; row counts verified — not just unit tests against fixture HTML.
>
> **Phase 3.8: Spec Display & Quality Badges** 🟢
> - Badge components for resolution, HDR, audio
> - Displayed on collection cards and detail page
> - Hover/tap shows full spec list
> - **Acceptance:** A 4K disc with Dolby Vision + Atmos shows three distinct coloured badges
>
> **Phase 3.9: Spec-Based Filtering** 🟢
> - Filter panel: "Dolby Atmos only", "Dolby Vision 4K only", "Arrow Video", "Region-free"
> - URL-encoded so filters are bookmarkable
> - **Acceptance:** Applying "Dolby Vision" filter reduces list to only DV-capable discs

**Read `DECISIONS.md` #108 and #110 together before writing a line.** #110 is the governing
one: this is an **owner-accepted risk, not a permitted access**. #108's closing claim that it
"stays inside what the site allows" was wrong — absence from `robots.txt` is not permission,
and the site's Legal Notices prohibit automated reuse.

**#110's bounds are the specification here.** Exact release URLs only; never the disallowed
search routes; no authentication, no images/scripts/advertising, no prices, reviews, ratings
or member content; no republished dataset, no IP rotation, no CAPTCHA solving, no evasion of
an access control. Requests sequential and conservatively rate-limited. Successful results
cached indefinitely rather than refreshed automatically. **Every derived row records its
source URL and fetch time** so the data can be identified and removed. A `403`, a `429`, an
explicit objection or a hosting complaint **halts the whole integration**, and resuming needs
a new owner decision.

**Three extraction facts, measured against a real page on 2026-09-09** (`#108`):

- The page **also carries prices** — a list price and an Amazon price, in the same document.
  #91 ruled those out as third-party numbers nobody can pay, and #110 forbids extracting
  them. The temptation is unusually close to hand.
- **Audio and subtitles appear twice** in the flattened text, behind `(more)`/`(less)`
  toggles. Extraction must target the DOM node, not the page text.
- **`Special Features` was absent** from that page despite being one of 3.7's five fields, so
  it is nullable rather than assumed.

**The ten URLs come from browse pages** (owner, 2026-09-09), which `robots.txt` does not
disallow — only `/search/` and `/movies/search.php` are. List every URL fetched in the
close-out report.

### Batch 28 — eBay integration 🔴
**Covers phases 4.1 and 4.3**, verbatim from §16 at `d94a6b8~1` (`DECISIONS.md` #54):

> **Phase 4.1: eBay API Integration** — eBay Browse API client (OAuth app credentials) ·
> Search sold listings endpoint · Median price calculation for title + format + UK.
> **Acceptance:** Querying "Blade Runner 2049 Blu-ray" returns a reasonable UK median price
>
> **Phase 4.3: eBay Listing Creation** — Option A (preferred): eBay Sell API draft listing
> creation · Option B (fallback): pre-filled eBay listing URL · Admin publishes from eBay.
> **Acceptance:** A draft listing appears in admin's eBay account (or URL opens with
> prefilled fields)

**Three things about those criteria are already known to be wrong, and are recorded here so
the batch does not rediscover them.**

**"Search sold listings endpoint" cannot be built.** `DECISIONS.md` #16 settled this in
April and #126 re-confirmed it: Marketplace Insights is closed to new applicants, and since
late August 2026 sold listings need a login. Built against **active listings**, labelled
**"current asking prices"**.

**Phase 4.3's Option A describes something eBay does not do.** There is no API to create a
Seller Hub *draft*: an Inventory API offer is invisible until it is **published**, at which
point it is a live listing with a buyer on the other end, not a draft for review. Option A
would also require storing a refreshing eBay **user** token for a real selling account and
opting that account into business policies — the same class of secret Batch 33 is
deliberately sequenced late for. **Option B is the primary path, not the fallback**, and
inverting §5.6's stated preference is a decision the batch must record. ⚠️ **Nobody has yet
confirmed the pre-filled URL still accepts prefill parameters** — `ebay.co.uk/sl/prelist/suggest`
is the current entry point, and an attempt to check it from an agent was served an error
page rather than the form. **Check that in a browser before starting the batch**: if prefill
is gone, 4.3 has no remaining path and Batch 28 is 4.1 alone.

**"A reasonable UK median price" is not one number.** See #129 — segment by format and
`conditionId`, report the sample size, and treat a result failing the match assertion as a
failure rather than data. Sandbox cannot prove this criterion (its GB catalogue is empty),
so **4.1's acceptance is a live production call** — an owner-run acceptance in the same
shape as Batch 19's, not something an unattended agent signs off.

**What is already built and proven**, ahead of the batch: a production keyset, the
client-credentials token mint (`expires_in` 7200 — token caching is net-new versus
`src/tmdb/`, whose token is static), and `POST|GET /api/v1/ebay/account-deletion`
(`DECISIONS.md` #127). The client belongs in a new `src/ebay/` package modelled on
`src/tmdb/`, **not** as a retailer in Batch 19's scraper framework: eBay is a fixed host
with a typed API, `check_shape` exists for HTML drift, and #16's accepted ToS exposure
covers retailers rather than eBay.

## Criteria recovered for the seven remaining batches *(2026-09-11)*

`DECISIONS.md` #54 says a planned batch's criteria are recovered verbatim from §16 at
`d94a6b8~1` and written here **before** any code is written, and that whoever runs a batch
does this first. Batch 28's were recovered on 2026-09-10 and are above. These are the other
seven — **21, 22, 24, 29, 33, 34 and 38** — recovered together on 2026-09-11 so that no
remaining batch starts without something to verify against.

**One deliberate deviation from verbatim, following Batch 11's precedent:** the tier emoji
is kept and the `Sonnet 4.6` / `Opus` annotation is dropped. Those names are the decay this
ledger exists to stop; the model each batch actually needs is in the table above.

**Nothing here was re-authored.** Where the repo or the live system already contradicts a
criterion, that is recorded *underneath* the quote, never folded into it.

### Batch 21 — Price history charts 🟢
**16 Nov, wave 2 (#383): waits for AG5.** Two of its three films are wrong-film wants carrying
another film's shop prices (MK53-03, CT52-04); AG5 hides them and checks the year. Build only
after AG5.
**8 Nov reconciliation:** 46 finished real cron days, 0 top-level run errors. Three active
wanted IDs now have two shops on two scheduled days or more: Castle Freak (101 Films 28,
Zavvi 19), Dog Soldiers (Second Sight 20, Zavvi 12), Dead Man's Shoes (Second Sight 24,
Zavvi 19). The old two-want numeric blocker is superseded. **Identity still blocks a
trustworthy third film:** Dead Man's Shoes remains the 1940 row/TMDB 416920 against the
review's documented 2004 shop-price association. Review that identity/history scope before
building. Zavvi's latest retained points are 12 Oct; do not label historical quotes fresh.
No identity write, provider read or chart implementation ran. Current report:
`docs/reviews/outstanding-work-reconciled-2026-11-08.md`. Older observations below are dated history.

**Wave 1 review, 12 Oct:** still two wants qualify (Castle Freak; Dead Man's Shoes), and Dog
Soldiers stays one Second Sight day short while the Shopify shops refuse. **Dead Man's Shoes'
want sits on the 1940 film while its shop prices are the 2004 film's** (R4, R5): settle it with
the film page's Correct match before charting it.

**Status 26 Sep (Group U, step 6): the clock started on 24 Sep.** The scheduled scrape first
ran at 03:04 UTC that day, after the jobs fix (#204), and had three days by 26 Sep; the
seventh is the 30 Sep run. The check below still applies: count `trigger=cron` days in
`scrape_runs` before starting, not the calendar.

**Checked 1 Oct (`live_sql`): the days hold, the breadth does not.** Eight `trigger=cron` days
(24 Sep–1 Oct), none errored. **Two** wants have prices from two shops on two days or more:
Castle Freak (101 Films 8 days, Zavvi 8) and Dead Man's Shoes (Second Sight 9, Zavvi 8). Dog
Soldiers has Zavvi on one day and Bad Lieutenant nothing; Zavvi and Arrow found no more of
them, so the shops left to price them are the Shopify ones, refusing since 30 Sep (20b). So
21 does not start on 2 Oct unless those shops answer.

**Checked 4 Oct (`live_sql`): still two.** Eleven `trigger=cron` days (24 Sep–4 Oct). Castle
Freak (Zavvi 11, 101 Films 9) and Dead Man's Shoes (Zavvi 11, Second Sight 9) qualify; Dog
Soldiers has Zavvi on 4 days and Second Sight on 1, one Second Sight day short. Craig left the
fixed outbound address for now (`OWNER-ACTIONS.md` 28, #247), so the Shopify shops stay
mostly refused; **the route to a third is a want that both Zavvi and Arrow sell**, Craig's to
add, which qualifies two nights later.

**Covers Phase 5.7:**

> **Phase 5.7: Price History Charts** 🟢
> - Chart per wanted item showing price over time across retailers
> - Recharts line chart
> - **Acceptance:** After 7+ days of **real scheduled scrapes** (not back-dated fixtures), chart renders multi-retailer time-series for ≥ 3 wanted items.

**The clock has not started, and the criterion is a wall-clock gate.** Measured against live
Neon on 2026-09-11: `scrape_runs` holds **one** row and its trigger is `manual`;
`price_checks` holds **14** rows across **two** days — 2026-09-09 (8) and 2026-09-10 (6) —
both hand-run. `cron-scrape` was applied on 2026-09-10 at `0 3 * * *` and **has produced no
row**, 19 hours past its first scheduled fire. So §5.5 is not merely pending, and 5.7 cannot
begin until seven days of `trigger=cron` runs exist. **Check `scrape_runs` before starting,
not the calendar.**

**"Not back-dated fixtures" is in the criterion for a reason** — do not seed the table to
reach green. That is the guardrail in `AGENTS.md`, stated inside the acceptance text itself.

**The other half of the criterion is already satisfied.** `price_checks` covers **8 distinct
wanted items** across **5 retailers**, against a floor of 3 — so when the days exist, the
breadth will too.

**"Recharts line chart" conflicts with a shipped decision, and the batch must resolve it
out loud.** Batch 14 drew §13.1's charts in CSS and wrote down why, in `StatsPage.tsx`:
*"No chart library"* — three of its four populated charts are "a label and a proportion",
which a flex row expresses exactly. A multi-retailer time-series is **not** that shape. So
this batch either adds the charting dependency Batch 14 declined or hand-rolls SVG;
`apps/web/package.json` carries neither Recharts nor any other charting library today.
Whichever way it goes is a `DECISIONS.md` entry, not a silent `pnpm add`.

### Batch 22 — Deals feed 🟡
**Covers Phases 5.9 and 5.10:**

> **Phase 5.9: Deals Scraper & Feed** 🔴
> - Scrape retailer deals pages (not just wanted items)
> - Match to TMDB, store in `deals` table
> - Skip already-owned
> - **Acceptance:** Deals scraper run against live retailer pages populates the `deals` table with ≥ 20 rows from ≥ 3 retailers; UI renders them with posters; "skip already-owned" verified against the real `collection_items` table.
>
> **Phase 5.10: Deal Filtering & Actions** 🟢
> - Filters: genre, discount %, retailer, format
> - One-tap dismiss / add to wanted list
> - **Acceptance:** Admin can curate the deals feed; dismissed items don't reappear

**5.9's acceptance is a live third-party run, so it is an owner action** — the same shape as
Batch 19's checkpoint and Batch 23's §3.7, and `docs/agent-commands/group-start.md` puts
live retailer runs in the owner's hands. The ToS exposure itself is already accepted for
retailers (`DECISIONS.md` #16); what stays the owner's is pressing the button.

**The `deals` table does not exist** — verified against live Neon on 2026-09-11. It is a
net-new migration, not an existing table to fill.

**"≥ 3 retailers" is reachable and the ceiling is known.** 10 retailers are seeded, **5 are
enabled and verified**, and 4 were ruled out permanently by page-shape checks on 2026-09-09
(`DECISIONS.md` #91). Amazon is among the four that are out.

**The risk note above applies in full.** A deals page that changes layout does not error —
it selects the wrong node and stores a plausible wrong discount, which then feeds the feed.
Batch 19's `check_shape` is the pattern; extend it rather than adding a bare success counter.

### ~~Batch 22b — Retailer sale pages that work~~ 🟡 **shipped 2026-09-30 (`eb51568`)**
**Acceptance: eight of eight met; §5.9's own acceptance stays Craig's run** (`OWNER-ACTIONS.md`
1e). Zavvi reads its "2 for £30 4K" listing, at Craig's pick (the criterion below is
amended to say so), and Second Sight its sale collection's compare-at price, both proved
against three trimmed captures of the real pages (#224). `check_page_shape` is unchanged,
line for line. Arrow's, Powerhouse's and 101 Films' configs are unchanged and pinned by a
test. "Check sale pages" and "Save deals" are on /retailers, admin-only, the response
parsed by `dealsRunSchema`; browser check at 375 and 1,280 px from a captured real dry run.
Production's retailer rows carry the new configuration (apply-built-ins, 13:44 UTC: three
values changed, none set by hand). Local gate and CI green, after a pre-existing red
(PyJWT's advisories) was fixed on its own branch first (`6a8197b`).

**Found on the way, fixed where they live (#225, #226):** the deals runner handed the
same-site guard a URL, which failed every one of Second Sight's and 101 Films' own
listings; a card at a single price was kept as a deal; the film matcher missed titles with
a shop's word ("includes", "download") or a remake's year ("The Mummy (2017)"); and
#153's "Zavvi's title is a heading" came from a test helper. **What a check should show
today**, from the captures against the real collection: 5 deals from 2 shops, 7 already
owned. §5.9's ≥ 20 from ≥ 3 is out of reach from the first page of two shops.

**Proposed and started 28 Sep at Craig's word, for `OWNER-ACTIONS.md` 1e. Group U, step 3b.**
Opus 5 · high / GPT-5.6 Sol · High: scraper selectors against live markup, where Batches 19
and 22 each found real defects. Criteria authored 28 Sep, before any code, so `DECISIONS.md`
#54 is met rather than waived.

**Found 13 Sep** (`STATUS.md` Log): Batch 22's sale-page scrape has never written a row.
Zavvi's deals URL (`/sale.list`) 404s; its real page is `/c/offers/flash-deals/film/`, with
Current price / RRP pairs. Second Sight's sale collection has real Regular/Sale pairs (Dog
Soldiers £24.99 → £17.99), but the selector does not match that theme, so `check_page_shape`
rightly refused the whole page. Arrow and Powerhouse offer only bundles ("2 for £40", "3 for
20% off"). 101 Films had nothing on sale. And nothing on screen runs the scrape:
`runDealsScrape` is in the web client, but no page calls it.

**Craig's choice (28 Sep):** fix Zavvi and Second Sight, and add a button so he can run the
scrape from his phone. Arrow and Powerhouse stay as they are: the feed holds one disc's
was/now price, and a bundle has none, so no bundle extraction is built. 101 Films stays as it
is: correct, with nothing on sale.

**Acceptance:**
- ~~Zavvi's deals URL is its live flash-deals film page~~ Zavvi's deals URL is its "2 for
  £30 4K" listing, and its selectors read that page's price pair. *Amended at Craig's word,
  30 Sep:* on 28-30 Sep the flash-deals page was a landing page of two carousels, six discs,
  five of them already owned. He chose to read the two listings its carousels lead to and
  take the larger: "2 for £30 4K", 169 discs with each disc's own price and RRP (the other,
  "Awards Winners", held two).
- Second Sight's selectors read its sale collection's Regular/Sale pair.
- Both are proven by tests against trimmed copies of the real pages, saved as fixtures
  beside `zavvi_search_two_price_shapes.html`.
- `check_page_shape` is not weakened.
- Arrow, Powerhouse and 101 Films are unchanged.
- An admin-only "Check sale pages" on the Retailers page previews (a dry run, which writes
  nothing) and shows the three numbers and each shop's found, kept and reasons. "Save deals"
  appears only after a preview. The response parses through a zod schema in
  `packages/shared`.
- Production's retailer rows carry the new configuration after the deploy.
- Tests. Gate green.

**The live requests, and their bounds** (Craig's go, 28 Sep): read-only fetches of Zavvi's
flash-deals film page and Second Sight's sale collection, and their second pages only if the
fix needs pagination. A handful, at least 5 seconds apart, with the scraper's own
User-Agent; stop at a 403, a 429, a bot wall or a CAPTCHA. Everything else runs against the
fixtures. **§5.9's live acceptance (≥ 20 deals from ≥ 3 retailers) stays Craig's run**, from
the new button.

### Batch 22c — Every page of a sale 🟡
**Replaced 22 Dec by Group AP (#438), drafted and not approved.** Zavvi, whose pages this was
written for, was removed that day.

**Wave 1 review, 12 Oct:** with no job running it, the one manual run's six Zavvi deals of
30 Sep stayed on the Deals page, undated, for 11 days. X1 expires a shop's deal two days
after it was last seen, so a reopened 22c should schedule the check, not rely on the button.

**Parked 4 Oct, with `OWNER-ACTIONS.md` 28, at Craig's word ("yes lets leave it for now",
#247).** A sale's further pages at Second Sight meet the same refusals as the nightly check,
and the one hosting fix Railway offers needs its Pro plan without being sure to work. It
builds again only if Craig reopens 28.

**Written 30 Sep at Craig's word ("2) yes"); builds at his go, after 20b, whose pacing it
uses.** Opus 5 · high / GPT-5.6 Sol · High: selectors against live markup again. Criteria
authored 30 Sep, before any code (#54).

**Found 30 Sep** (22b): the sale-page check reads the first page of each shop's sale.
Zavvi's "2 for £30 4K" listing runs to 169 discs over seven pages, twelve served on each,
and Second Sight's sale collection to 80 over five. From the first pages a check finds about
5 new deals, against §5.9's 20.

**Acceptance:**
- The check follows each shop's next-page link until the last page, a page with no cards,
  or 10 pages a shop, whichever comes first. The link is a per-shop selector in the built-in
  sale config; both pages captured for 22b carry it as `a[aria-label='Next page']`.
- Requests to one shop keep 20b's pacing, at least 5 seconds apart. A `403` or `429` stops
  that shop, keeps what its earlier pages found, and says so on its line.
- `check_page_shape` judges each page; a page it refuses stops that shop there and is
  reported. It is not weakened.
- Each shop's line says how many pages were read. The new field parses through the zod
  schema, defaulted for an API a deploy behind.
- Arrow, Powerhouse and 101 Films are unchanged: no next-page selector, so one page.
- Proven by tests against trimmed captures of real later pages, each shop's last page among
  them. The live requests are bounded as 22b's were: a handful, at least 5 seconds apart,
  the scraper's own User-Agent, stopping at a `403`, a `429`, a bot wall or a CAPTCHA.
- A check still finishes within two minutes.
- Production's retailer rows carry the new configuration after the deploy.
- Tests. Gate green.

### Batch 24 — Barcode scan + lookup 🟡
**Covers Phases 3.3 and 3.4:**

> **Phase 3.3: Barcode Scanner UI** 🟢
> - Camera access via `getUserMedia`
> - quagga2 or zxing-js barcode reading
> - Display scanned UPC, ready for lookup
> - **Acceptance:** Scanning a real Blu-ray barcode on mobile returns a valid EAN in < 2 seconds
>
> **Phase 3.4: Barcode → TMDB Lookup** 🔴
> - `POST /api/v1/barcode/lookup` endpoint
> - UPC-to-title resolution (try cached mapping, then eBay/Amazon UPC search, then TMDB)
> - Confirmation UI before adding
> - **Acceptance:** Scanning a common Blu-ray returns the correct movie; unknown UPCs prompt manual search

**3.3's acceptance is an owner action.** "Scanning a real Blu-ray barcode on mobile … in
< 2 seconds" needs a phone, a real disc and a stopwatch. An agent can build the decode path
and prove it against fixture images; it cannot sign off the live timing. Say so in the
close-out rather than letting a green gate imply it.

**No hosting change is needed.** `camera=(self)` has been in the `Permissions-Policy` header
since Batch 2 — verified in `vercel.json` on 2026-09-11. This supersedes the group table's
older note that Batch 24 was blocked on a `vercel.json` fix; it never was.

**3.4's lookup chain shipped with one extra certain leg and the unavailable half named
correctly.** It is **confirmed cache → exact collection barcode → eBay Browse → TMDB**:
an already-owned product is a free exact answer before a seller-title search spends quota.
**Amazon does not work** — it is one of the four shops #91 ruled out permanently — so eBay
is the recorded replacement (`DECISIONS.md` #148).

**The confirmation UI is mandatory, not a nicety.** The risk note above expects a low hit
rate on unknown discs and wrong-edition matches; the criterion's own second half — "unknown
UPCs prompt manual search" — is the same requirement stated from the other side.

**`collection_items.barcode` was the scanned value's existing home.** The scanner uses
ZXing `^0.21.3`, pinned below its Node-24 release and loaded only after the camera action.
The real-phone timing and common/unknown-product observations remain owner acceptance in
`OWNER-ACTIONS.md` 1d; shipment on 2026-09-12 deferred those observations, not the criteria.

### Batch 29 — Format upgrade + sale tracking 🟢
**Covers Phases 4.2 and 4.4:**

> **Phase 4.2: Format Upgrade Flow** 🟢
> - After duplicate detection "it's an upgrade" path
> - Flag old format as superseded
> - Show suggested sell price from 4.1
> - Admin adjusts or accepts
> - **Acceptance:** Upgrade path completes in ≤ 3 taps; old item marked `listed_for_sale`
>
> **Phase 4.4: Listing Status Management** 🟢
> - "Mark as sold" action on listed items
> - Auto-archive from active collection
> - **Acceptance:** Marking sold removes from active views, remains in audit/trash

**4.2 depends on Batch 28 and the group order must not be inverted.** "Show suggested sell
price from 4.1" is the eBay median; without Batch 28 there is nothing to show. That
dependency *is* Group I's ordering.

**The schema is already there — this is the rare criterion that needs no migration.**
`collection_items` carries `listing_status`, `ebay_listing_url` and `listing_price`, and a
CHECK constrains the status to `in_collection` / `listed_for_sale` / `sold` / `donated`.
Verified live on 2026-09-11: all **1,857** rows are `in_collection`, so every transition
this batch writes will be the first of its kind. `listed_for_sale`, the exact string the
criterion names, is already a legal value.

**4.4's second half is already served.** Batch 15 shipped trash and the audit UI and proved
an audit trail outliving its subject through a permanent delete, so "remains in audit/trash"
is a wiring job against existing machinery rather than new infrastructure.

**Duplicate detection, which 4.2 hangs off, shipped in Batch 7** as §3.5.

### Batch 33 — Email accounts + OAuth 🔴
**Covers Phases 10.1, 10.2, 10.3 and 10.4:**

> **Phase 10.1: Email Account Model & Encryption** 🔴
> - Supabase Vault or encryption-at-rest for credentials
> - email_accounts CRUD endpoints
> - **Acceptance:** Credentials round-trip through encryption; DB never stores plaintext
>
> **Phase 10.2: Gmail OAuth Flow** 🔴
> - Consent screen, read-only scope
> - Token storage, refresh handling
> - **Acceptance:** Admin connects Gmail; token refreshes automatically
>
> **Phase 10.3: Outlook OAuth Flow** 🔴
> - Microsoft Graph integration
> - **Acceptance:** Admin connects Outlook successfully
>
> **Phase 10.4: Generic IMAP Connector** 🟢
> - IMAP client for iCloud, Yahoo, custom
> - App-specific password input form
> - Instructions linked per provider
> - **Acceptance:** Admin connects an iCloud account using an app password

**This group is deprioritised, not ready.** `OWNER-ACTIONS.md` #7 took Group K off the queue
on 2026-09-09 pending Google and Microsoft OAuth app registrations. Nothing here starts
until the owner says so.

**"Supabase Vault" names a product this app does not use.** There is no Supabase project —
the re-scaffold removed it (`DECISIONS.md` #5, #11) and #113 settled the last thing that
still named it. Encryption at rest is the app's own to build, and every remaining `supabase`
string in the source is a comment explaining its absence.

**The risk note above is stale on one point and it matters.** It says *"Encryption at rest
is net-new — app-starter ships no `cryptography` dependency"*. That was true when written
and is not now: **`cryptography>=50.0.0` has been a direct dependency since Batch 11**, which
needs ECDH and AES-GCM for RFC 8291 Web Push (`apps/api/src/services/webpush.py`). The
library is present and pinned in both locks. **Key management is still net-new** — where the
key lives, how it rotates, and what happens on a key the app cannot read — and that, not the
dependency, is why this batch is `max` effort.

**The sequencing rule holds and its precondition is met.** #16 requires this to land after
Batch 3's rate limiting and fail-closed config, which shipped.

**`email_accounts` does not exist** — verified live on 2026-09-11.

### Batch 34 — Email parsers + scanning 🔴
**Covers Phases 10.5, 10.6, 10.7 and 10.8:**

> **Phase 10.5: Retailer Email Parsers** 🟢
> - Templates for eBay, Amazon, HMV, Zavvi order confirmations
> - Extract title, price, date
> - **Acceptance:** Each parser passes against (a) a fixture sample email in unit tests AND (b) at least one **real received email** from the admin's connected mailbox, both producing correct structured output.
>
> **Phase 10.6: LLM Fallback Parser** 🔴
> - Claude API call to extract order fields from unfamiliar email templates
> - **Acceptance:** A novel retailer's email is parsed into structured data
>
> **Phase 10.7: Scheduled Scan Job** 🟢
> - Per-account scheduled scan
> - Fuzzy match to wanted_list
> - purchase_candidate creation
> - **Acceptance:** Scanning a mailbox with a known wanted item creates a candidate
>
> **Phase 10.8: Candidate Review UI** 🟢
> - Review queue with confirm/dismiss actions
> - Confirm creates collection_item and removes wanted entry
> - **Acceptance:** Admin reviews and processes candidates; state updates correctly

**10.5's acceptance has two halves and only one is an agent's.** The fixture unit tests are;
*"at least one real received email from the admin's connected mailbox"* needs a connected
mailbox, which needs Batch 33, which needs the deprioritised registrations. **This is the
same trap Batch 23 fell into** — `test_specs.py`'s fixture was invented to match the parser,
so eleven tests passed against markup the site has never served (`DECISIONS.md` #122).
Capture real emails as fixtures; do not write fixtures to match the parser.

**10.6 must route through Batch 30's client, not call Anthropic directly.** That client
validates the model id against a priced list at load, checks both the message and dollar
ceilings *before* the call, and logs every call including failures. A second call path
bypasses all three — and an email scan is exactly the unattended loop those ceilings exist
for.

**10.7's schedule is a Railway cron, not an in-process timer** — `DECISIONS.md` #60, and
#119's correction that an admin-authed endpoint is not callable by a cron. It needs to be a
command, as `daily_scrape` and `run_reminders` are.

**`purchase_candidates` does not exist** — verified live on 2026-09-11.

### ~~Batch 38 — E2E suite~~ 🟢 **built 2026-10-19 ([#94](https://github.com/CraigR973/mcu-app/pull/94)); the last batch of Group X**
**Acceptance: met on Chromium and Firefox locally and on CI, and on WebKit on CI only (Playwright
has no WebKit for macOS 13, so it cannot run on Craig's Mac). Four things cannot run, and a
case is skipped on WebKit for each of two reasons; all are listed below, none dropped.** Choices,
findings and the incident are in `DECISIONS.md` #285; how to run it is `apps/e2e/README.md`.

**What was built.** `apps/e2e` boots the production web build against the real API on a throwaway
Postgres with every outside service faked (`apps/api/tests/outside_world`), in three browsers,
plus the five cron jobs run as `python -m src.scripts.<job>`. A seventh CI job, `e2e`, runs on
pull requests, `main` and by hand (not on feature-branch pushes).

**The flows, as the criteria list them (29 cases per browser, 5 job cases):**

| Flow | Case | Notes |
|---|---|---|
| login (both people) | 4 | form, Mark's first-run wizard, wrong PIN, Mark turned away from Craig's screens, sign-out |
| import | 2 | **Amended: there is no import screen or endpoint.** The case runs the real import CLI on the throwaway database (fake TMDB) and checks the screens |
| search | 2 | the top bar, and a film not owned found on TMDB |
| add via scan | 2 | typed digits take the camera's road; **the camera itself cannot run** (real-device check, `OWNER-ACTIONS.md` 1d) |
| price alert | 3 | a shop price under the limit reaches the Wanted card (X11) and the phone; **the eighth flow, T8a's eBay alert**, through the `ebay_watch` job; a listing watched by address |
| chat session | 4 | two messages on a recorded model (AI45-01, held to the wire), the Yes/No card, the cap, dictation (**skipped visibly on Firefox**) |
| movie night match | 2 | push read off the fake service, Mark opens the night by its address, the match is stored (X12a); **the tap on the notification cannot run**; the live update on an open page is **skipped visibly on WebKit** |
| CR43-05 offline replay | 1 + 3 unit | the browser case is **skipped visibly on WebKit** (the replayed POST cannot be intercepted there); three vitest cases hold it on all |
| UX48-01 cross-origin worker | 1 | cache kept under the API's origin; API stopped, a film read online opens |
| UX48-03 drift and chunk | 2 | **found: Safari's wording of a removed chunk was not recognised** (fixed) |
| never-used screens | 4 | photos, box sets, smart collections, eBay accounts (connect, return, disconnect) |
| Group X | 2 | Tell Craig reaches Craig's Needs attention row; the Archive's first 60 before the rest |
| CR43-07 the five jobs | 5 | **wider than the review said** (the shop check and reminders had not run either); in the `jobs` project |

**Skips, all visible in the report with their reason:** dictation on Firefox (no Web Speech API); on
WebKit, the lost-answer replay and the live match on an open page (Playwright's WebKit; unproven
for Safari). **Cannot run anywhere:** a real camera decode, the notification tap, speech, a real
phone.

**Guards proved to bite** (the fix reverted, the case fails): the replay's unconfirmed step
(vitest and browser), the cross-origin cache rule, the reload-once guard, the chat block filter,
a job's `main()`, the first-read race, the single flush.

**The suite also found, and Batch 38 fixed:** a person's first assistant message could 500 (two
first reads of their caps at once); `flushQueue` could run twice at once and replay a write twice;
Safari's chunk-failure wording. **Found, not fixed, `DECISIONS.md` #285:** the new-conversation
card race, a TMDB-id add whose answer is lost never settling, the raw `blu_ray` on the barcode
screen.

---

---

## Owner snag batches — from the 2026-09-14 triage

**These eight are not from the April spec, and there is no `**Phase X.Y:` heading to recover.**
They come from Craig's 11 snags (`docs/owner-snags-2026-09-14.md`), triaged against the code
and live data in `docs/owner-snags-triage-2026-09-14.md`. **The acceptance criteria below were
authored on 2026-09-15, not recovered** — `DECISIONS.md` #54 governs recovery from §16 and does
not apply. Do not go looking for a phase row; this section is the ledger entry.

The four shaping decisions are `DECISIONS.md` **#154–#157**; the Letterboxd findings are
**#158–#161**.

**Order is dependency-derived and must not be rearranged:** S4 needs S3's navigation shape, S6
needs somewhere to put the merged screen, S5 reuses S8's matcher, S7 needs S8's watch history.

---

### ~~Batch S1 — Remove Gift links~~ 🟢 **shipped 2026-09-15 (`43d1ecf`)**
**Covers snag 4.** Model: **Sonnet 5 · medium** / GPT-5.6 Terra · Medium.

~~`gift_links` holds **0 rows** and 0 views, measured against live Neon 2026-09-14. Dropping the
table therefore destroys no data and **does not trip the close-out's destructive-operation
stop**, which `AGENTS.md` scopes to "tables holding real rows". Say the row count at close-out.~~
**Re-measured immediately before the merge, 2026-09-15: still 0 rows, still 0 views.** The drop
destroyed nothing.

**Acceptance — all eight met:**
- ~~`/gift-links` and the public `/gift/:slug` route are gone, with the nav item and every client
  function in `lib/api.ts`.~~ ✅ Both 404 in the running built bundle; eight client functions gone.
- ~~`routers/gift.py`, `schemas/gift.py` and `models/gift_link.py` are removed and the router is
  deregistered from `main.py`.~~ ✅
- ~~`services/trash.py` no longer registers `gift_links`, and a test proves restore still works
  for every remaining table.~~ ✅ `test_every_remaining_table_can_still_be_restored` walks
  `TRASH_TABLES` itself rather than a hand-written list, so it cannot fall behind the registry.
- ~~The `/api/v1/gift/` cache exclusion is out of `sw.ts` without reopening the bug its comment
  records.~~ ✅ The same-origin guard and the `.ics` exclusion both stay.
- ~~The gift zod schemas and their tests are gone from `packages/shared`.~~ ✅
- ~~A migration drops the table, and CI's `upgrade head` → `downgrade base` reverses cleanly.~~
  ✅ Migration `030`; its downgrade recreates the table in full, because `018.downgrade` drops a
  table that must exist by the time the reversal reaches it.
- ~~`grep -ri gift apps/ packages/` returns only historical mentions in docs and comments.~~ ✅
  Plus migrations `018` and `030` themselves, which are the record of the table and its removal.
- ~~Gate green.~~ ✅ **One CI failure on the way:** the new test's retailer fixture said
  `scraper_type="generic"`, which `ck_retailers_scraper_type` refuses — a bug that can only
  appear against real Postgres (`STATUS.md` gotcha 3). Fixed in `43d1ecf`; green on the re-run.

### ~~Batch S2 — App-feel fixes~~ 🟢 **shipped 2026-09-15 (`baef542`)**
**Covers snags 3 and 9.** Model: **Sonnet 5 · medium** / GPT-5.6 Terra · Medium.

Both causes were measured on the deployed app at 375×812, not inferred (`triage` §3, §9).

**Acceptance — five of five met in code; two real-device checks remain open below.**
- ~~Form controls compute **≥ 16px** at touch widths — verified by reading the computed style in
  a browser, not only by asserting the class.~~ ✅ **16px measured at 375×812** against the
  shipped stylesheet, across ten real class combinations — `.form-control`, `.select-control`,
  `FilterBar`'s `CONTROL_CLS`, `CommandPalette`, `SearchBar`, a bare input, and one deliberately
  styled `text-xs` to prove the floor wins the cascade. Desktop is unchanged at 14px.
- ~~`html` and `body` compute `touch-action: manipulation`.~~ ✅ Both, read from the browser.
- ~~**Pinch-zoom still works.** The viewport meta gains no `user-scalable=no` and no
  `maximum-scale`; a test or a recorded check proves it.~~ ✅ Meta is byte-identical; four tests
  in `viewport-meta.test.ts` read the real `index.html` and fail on either shortcut.
- ~~The Letterboxd link resolves to `letterboxd.com/imdb/<imdbId>` when `imdbId` is present and
  to search only when it is null. Both branches tested.~~ ✅ Six tests in `external-links.test.ts`.
- ~~Gate green.~~ ✅ First time, no CI failures.

> **⚠️ Two checks remain open and are Craig's, exactly as this row warned.** An agent cannot
> observe either, and **the green gate above does not stand in for them**:
>
> 1. **On the phone: does tapping a field still zoom, and does double-tapping still zoom?**
>    The causes are fixed and measured in a desktop browser at phone width; the *behaviour* is
>    iOS Safari's and only a real iPhone shows it. Also worth confirming the thing this batch
>    protected: **pinch-zoom should still work**.
> 2. **Does a Letterboxd link now open the Letterboxd app?** That is universal-link handling on
>    the device, controlled by nothing in this codebase. The prerequisite is done — the link is
>    a *film* link now instead of a search — so the check is finally meaningful.
>
> **Coverage to expect on check 2:** 1,091 of 1,854 films carry an IMDb id, so ~59% open the
> film's own page and the rest still land on a search until they are identified. A film that
> searches is not a bug in this batch.

### ~~Batch S3 — Navigation shape~~ 🟡 **shipped 2026-09-15 (`a3409f1`)**
**Covers snags 5, 11 and 1.** Model: **Opus 5 · high** / GPT-5.6 Sol · High. `DECISIONS.md` #154.

**Acceptance — ten of ten met.**
- ~~Home, Stats and Insights are one reading page at `/dashboard`; `/stats` and `/insights`
  redirect to it rather than 404.~~ ✅ Both redirects confirmed in the browser.
- ~~Box sets, Collections, Deals and Loans are **hidden from the menu while their table is
  empty** and appear once it is not. **Both states tested**~~ ✅ Tested at three levels and
  **seen in a browser in both states**: `8` destinations with all four counts at 0, `12` with
  all four non-zero. Nine API tests cover each table's empty and non-empty case, including the
  three that would be wrong in a subtler way — a soft-deleted box set must not count, a
  dismissed deal must not, a *returned* loan must.
- ~~Notifications and AI settings are one `/settings` page, and AI settings is in the menu.~~
  ✅ Two tabs; the three old paths redirect, each onto its own tab.
- ~~A signed-in non-admin sees **8** sidebar destinations.~~ ✅ Counted in the DOM at 375×812:
  Movies · Wanted · Movie night · Coming soon · Calendar · Home · Assistant · Settings.
- ~~Search is gone from the shell header's mobile second row and reachable from the bottom bar
  on every screen.~~ ✅ No visible search input in the header at 375px; the bottom bar reads
  Archive · **Search** · Home · Movie night · More, and opens a sheet with the field focused.
- ~~`FilterBar` collapses to a single button below `sm`.~~ ✅ **One control** in the bar at
  375px, measured; all nine reappear when expanded.
- ~~`/` opens the merged Home.~~ ✅
- ~~Empty sections inside the merged page hide rather than render empty.~~ ✅ On this day,
  Worth a rewatch and Pinned collections render nothing at all today. **The two empty charts
  are hidden too**, with their reasons collected into one line beneath — see the note below.
- ~~Export moves to Admin.~~ ✅ `/export`, admin-only.
- ~~Gate green, **plus a real browser pass at 375×812**~~ ✅ Green first time. The browser pass
  drove the real bundle against a scratch stub of the API, using the repo's own DEV-only
  `VITE_SKIP_AUTH` (compiled out of production builds), because a signed-in view needs Craig's
  PIN. Nothing from that harness is in the tree.

> **One judgement call worth flagging.** "Empty sections hide" and Batch 14's *"an empty chart
> reads as a broken chart, so say what it is waiting for"* pull in opposite directions for
> Most watched and Spend over time. Both are honoured: the panels are **hidden**, and their
> explanations — *"nothing logged yet"*, *"the imported spreadsheet never carried a price"* —
> are collected into a single muted line under the charts. Two empty frames on a page whose
> complaint was emptiness would have been the complaint.

> **Three test expectations changed.** The command palette no longer indexes 'Stats', and
> `g s` — "go to stats" — now goes to `/settings`, because stats is a section of `/dashboard`
> that `g h` already reaches. Each is the batch's own point rather than a concession, and the
> palette assertion was **strengthened**: it now also proves 'Stats' and 'Insights' are gone
> from the index rather than merely renamed.

### ~~Batch S4 — Quick add within reach~~ 🟡 **shipped 2026-09-15 (`45ec4fa`)**
**Covers snags 7 and 8.** Model: **Opus 5 · high** / GPT-5.6 Sol · High. `DECISIONS.md` #155.

The eBay sell-offer already exists (Batch 29). **This batch is reach, not capability.**

**Acceptance — six of six met.**
- ~~A quick-add entry point on Home and in the bottom bar, **visible below 640px**.~~ ✅ Both
  seen at 375×812: a button on Home (where `/` lands since S3) and an accented **Add** slot in
  the bottom bar. The header's own button keeps `hidden sm:inline-flex` on purpose — two add
  controls in the scarcest space the app has would be one too many.
- ~~`/collection/add` is reachable by a `viewer` — the route guard **and** the API.~~ ✅ The
  route is `AppShell` now, and the page was **opened as a viewer in a browser**: heading, scan
  button and search field all render, no access denial. **Five endpoints moved for the page to
  work, not one** — `/tmdb/search`, `/collection/duplicate-check`, `POST /collection`,
  `/barcode/lookup`, `/barcode/confirm`.
- ~~`POST /api/v1/ebay/price-estimate` and `/ebay/listing-url` accept a `viewer`; tests assert
  **200, not 403**.~~ ✅ Two tests, both asserting 200 with a body.
- ~~Trash, Audit log, Retailers and Admin still refuse a viewer; tests assert **403**.~~ ✅ —
  **with one correction to the criterion, in the code's favour.** `GET /api/v1/retailers` is
  **200** for a viewer and has been since Batch 18, deliberately: *"reads are open to both
  people — Mark can reasonably want to see what is being looked for"*. "Retailers refuses a
  viewer" is true of the **page** (`/retailers` is `AdminShell`), not of the read endpoint.
  Every retailer *write* is admin-only, and that is what the test asserts.
- ~~The upgrade → "List for sale" flow is reachable from the add flow, not only from the film
  page afterwards.~~ ✅ — **and this criterion found the defect the others would have missed.**
  The flow already ran add → "this is an upgrade" → film page with a one-tap button. But that
  button calls `PUT /collection/{id}/listing`, which the criterion does not name and which was
  still `AdminUser`: Mark would have seen the prompt, fetched the price, pressed the button and
  got a 403. **Found by following the button rather than the criterion.**
- ~~Gate green, plus a browser pass at 375×812.~~ ✅ Browser pass driven **as a viewer**, by the
  method `DECISIONS.md` #169 records.

**Two test expectations flipped**, both required by the criteria: a viewer posting to
`/collection` is a **201**, and a viewer listing a superseded disc for sale is a **200**. The
old test name *"a viewer cannot sell a disc"* was doing too much work — that endpoint covers
both "I have listed this" and "this is gone", and the first is half the flow snag 7 is about.

**One CI failure, in this batch's own new tests.** The add test built a disc for the film it
then tried to add, so `POST /collection` answered **409 duplicate** before the role check ever
ran — it would have passed for the wrong reason the day the widening was reverted. Fixed in
`45ec4fa`. Both failures were invisible locally, where the 49 Postgres-backed tests in that
file skip.

**The API moves with the UI, never after it.** A button that appears while its endpoint still
403s is worse than no change. Eight endpoints moved in the same commit as the route guard.

### ~~Batch S8 — Watch history, the backfill~~ 🔴 **shipped 2026-09-15 (`0a8c813`)** · ⏸ **live import waits for Craig**
**Covers snag 10b.** Model: **Opus 5 · xhigh** / GPT-5.6 Sol · Extra High. `DECISIONS.md` #160, #161.

Both diaries are already retrieved and sit in `.letterboxd-export/` (gitignored — personal
data, never commit them): **Craig 1,173 entries, Mark 1,149, 2,322 total.**

**Acceptance — seven of seven met.**
- ~~An importer reads a Letterboxd `diary.csv`-shaped file and writes `watch_log` rows.~~ ✅
  `services/letterboxd/` — reader, matcher and importer, split so S5 reuses all but the reader.
- ~~**Idempotent on `ViewingId`** — a second run of the same file writes zero new rows.
  Tested.~~ ✅ Migration `031` adds `watch_log.letterboxd_viewing_id`, unique per person and
  partial on NOT NULL. **One column serves both sources**: the feed's
  `letterboxd-watch-<id>` guid wraps the same number, so **S5's no-double-count criterion is
  met here** — tested — rather than discovered after 2,322 rows are in.
- ~~Matching is exact on `tmdb_id` where present, else normalised title + year.~~ ✅ And **the
  year is a tie-breaker, never a filter** — filtering is the artifact #158 records.
- ~~**Ambiguous matches are offered, never guessed** — tested against a `Death on the Nile`
  fixture~~ ✅ — **and the count is 28, not 6. See the correction below.**
- ~~A film matching an **unidentified** row is identified: `tmdb_id`, year, poster, runtime and
  cast filled, and each identification reported.~~ ✅ Reuses `services/identification.py`,
  extracted from `routers/movies.py` so an imported identification and a hand-made one cannot
  drift. A TMDB match the engine calls ambiguous is **refused and reported**, and the watch is
  still written.
- ~~A **dry-run** mode reports every count without writing.~~ ✅ `dry_run=True` is the
  *default*, and a dry run never touches TMDB.
- ~~Gate green against fixtures.~~ ✅ **One CI failure**, in this batch's own new test — it
  constructed a tie the engine can legitimately break (the diary's year settles it), so the
  assertion was wrong and the code was right. Fixed in `0a8c813`, with a second test pinning
  the behaviour CI demonstrated.

> **⚠️ Correction to `DECISIONS.md` #160: ambiguities are 28, not 6** — see #174. Measured by
> running *this* matcher over both real diaries against live Neon:
>
> | | measured | #160 said |
> |---|---|---|
> | Links straight to an owned film | 969 | 950 |
> | Owned but unidentified → identify | 586 | 580 |
> | **Ambiguous** | **28** | **6** |
> | Not in the collection | 739 | 786 |
> | Watches of owned films | **1,555 (66%)** | 1,530 (66%) |
> | Distinct films identified | **397** | 396 |
>
> **This matcher is the stricter of the two.** #160's pass did not collapse parenthetical
> disambiguators or rotate trailing articles, so `Mummy, The (Brendan Fraser)`, `(Original)`
> and `(Tom Cruise)` looked like three unrelated titles and a diary entry for *The Mummy*
> matched **none** — counted as "not in the collection" rather than as a question. That is the
> whole 47-row difference: **22 silent misses became 22 explicit questions.** All 15 distinct
> ambiguities are genuine; the collection really holds two *Dunkirk*s, two *Titanic*s, two
> *Lion King*s and three *Mummy*s. 66% is unchanged, which is the check that it scales.

> **⏸ The live import is Craig's and was not run.** `OWNER-ACTIONS.md` **1i** has the two
> commands. It writes **~1,555 watch rows** and, with `--identify`, **overwrites ~397 existing
> `movies` rows**. `--identify` is a separate flag from `--write` on purpose: writing watches
> is additive and reversible, identification rewrites rows that already exist and merges two
> into one where the collection holds both.

### ~~Batch S5 — Watch history, ongoing~~ 🟡 **shipped 2026-09-15 (`834c3f1`)** · ⏸ **first live fetch waits for Craig**
**Covers snag 10a.** Model: **Opus 5 · high** / GPT-5.6 Sol · High. `DECISIONS.md` #156, #158, #159.

**Acceptance — seven of seven met.**
- ~~Reads `letterboxd.com/<user>/rss` and parses `letterboxd:watchedDate`, `letterboxd:rewatch`,
  `letterboxd:memberRating`, `tmdb:movieId` and `guid`.~~ ✅ 18 parser tests. **It matches on
  local names and ignores namespace prefixes** — see the caveat below.
- ~~**Reuses S8's matcher and writer.** No second matching implementation~~ ✅ S5 added
  `feed.py` and `sync.py` and **nothing else**. The feed reader's only job is to produce the
  same `DiaryEntry` the file reader produces.
- ~~**Cannot double-count across sources**~~ ✅ Tested end to end: import the viewing from the
  *file*, then sync the *feed*, and the second writes zero. The guid wraps the same number
  `watch_log.letterboxd_viewing_id` already stores (#176).
- ~~A **null rating is valid**~~ ✅ The fixture's *Collector* entry carries no `memberRating`
  at all — an ordinary entry, and Mark's look exactly like it.
- ~~A manual "sync now" works with no cron~~ ✅ `letterboxd_syncs.trigger` already accepts
  `cron`, so adding one when the Railway crons are fixed needs no migration.
- ~~The UI states **when the sync last ran**.~~ ✅ **Seen in a browser at 375×812**: *"Last
  synced 3 days ago · 4 new"*, with the watch count beside it. A **failed** run keeps its row
  and reads *"— and it failed"* with the reason; a feed that comes back full at 50 is surfaced
  as a **cadence warning**, not a success.
- ~~Gate green against fixtures.~~ ✅ **One CI failure**, in the lint job alone: CI's mypy
  resolves `db.scalar(...)` as `Any` where this machine's does not (`STATUS.md` gotcha 21).
  pytest against real Postgres was green on the first run.

> **⏸ The first live fetch is Craig's** — `OWNER-ACTIONS.md` **1j**. It is one button press,
> and it is also what settles the caveat below.
>
> **The fixture is constructed from a measurement, not captured from the wire.** The element
> names come from `OWNER-ACTIONS.md` 1f's reading of both real feeds across 100 entries; the
> exact namespace URIs and nesting were never captured, because capturing them needs a live
> request. `AGENTS.md` says to work from real payloads — where that is not available
> unattended, the honest substitute is **a parser with no opinions about the parts that were
> not measured**: it matches local names, ignores prefixes, and falls back to RSS's own
> `<title>`. A test renames every prefix and points the namespaces at nonsense URIs to prove
> it does not care.

**Identification is deliberately not attempted**, though every feed entry carries a TMDB id.
That rewrites `movies` rows — the operation S8 put in the owner's hands — and doing it from a
button, repeatedly, would take that decision back without asking.

### ~~Batch S6 — Physical release dates~~ 🟡 **shipped 2026-09-15 (`b5b3796`)**
**Covers snag 2.** Model: **Opus 5 · high** / GPT-5.6 Sol · High.

`RELEASE_TYPES` has carried `4k_uhd_release` and `blu_ray_release` since Batch 17 and
**nothing has ever written either** — `services/calendar.py` hardcoded `"theatrical"`.
*(The row said "all 32 live rows are cinema dates"; measured, it is **30 theatrical plus 2
`sale_event`** from Batch 11's seeding. The point stands: no physical row had ever existed.)*

**Acceptance — six of six met.**
- ~~`tmdb/client.py` gains a `release_dates` method; GB **type 5 (Physical)** is ingested as
  `blu_ray_release` / `4k_uhd_release`.~~ ✅ Ingested **beside** the cinema date, not instead
  — one film, two rows. **TMDB type 5 says "Physical" and no more**, so `classify_physical`
  reads the free-text note; every string it matches was read off live TMDB.
- ~~Calendar and Coming soon are one screen; `/calendar` and `/discover` both resolve to
  it.~~ ✅ `/discover` redirects; confirmed in a browser.
- ~~Physical releases lead; cinema dates are kept and visibly distinct.~~ ✅ Seen at 375×812:
  a **Coming to disc** section above the month, and an accented **4K UHD** badge against a
  muted **In cinemas** one.
- ~~**A film with no physical date is still visible, not silently dropped.** Tested.~~ ✅ —
  **and it is not an edge case, it is almost every film.**
- ~~Ingestion stays idempotent on `(tmdb_id, release_type, region)`.~~ ✅ `candidates` is
  rekeyed on `(tmdb_id, release_type)` because one film now yields up to three rows. Two
  type-5 entries of one format collapse to one row and **the earliest date wins**.
- ~~Gate green, plus a browser pass.~~ ✅

> **📉 The real coverage number, as this row demanded: 1%.** Measured against live TMDB on
> 2026-09-15 over three pages of `/movie/upcoming` GB — **1 of 58 forthcoming films had a GB
> physical date at all**, and that one's note said 'DVD'. Across a 60-film sample of the
> collection itself it is **11%** (7 of 60), against 68% for cinema dates.
>
> **So the disc section leads and will usually be empty.** When it is, the page states the
> number rather than rendering an empty frame or implying no discs are coming — which is
> precisely the failure mode this row named. The feature is correct and thin, and it fills in
> as TMDB's contributors add dates.

**One CI failure, and it was a staging mistake rather than a code one.** The first commit
carried *only* the two page deletions: `git add` was handed the already-removed paths along
with everything else, and it aborts the whole invocation on a pathspec that matches nothing —
with `2>/dev/null` hiding the error. **The same trap S1 hit.** Fixed in `b5b3796`.

**A signed-in non-admin now sees 7 sidebar destinations, not S3's 8** — merging two more is
this batch's own criterion. Fourteen → eight → seven.

### ~~Batch S7 — Movie night rebuild~~ 🔴 **shipped 2026-09-15 (`804744f`)**
**Covers snag 6.** Model: **Opus 5 · xhigh** / GPT-5.6 Sol · Extra High. `DECISIONS.md` #157.

What existed was a random swipe deck over the collection. Two of Craig's five points were met;
the other three needed the input side replaced.

**Acceptance — six of six met.**
- ~~Anyone in a session can **suggest** a film, and everyone can vote on anyone's suggestion.~~
  ✅ New `movie_night_suggestions`, and **a vote is cast on a suggestion rather than on a
  film** — which is what makes both halves true. Tested with the *viewer* suggesting and both
  people voting.
- ~~**Films outside the Archive can be suggested**, with streaming availability.~~ ✅ Seen at
  375×812: *The Matrix*, "Streaming on Netflix", "Not in the collection — this one would be a
  rental." `Match.movie_id` is nullable, because there is nothing on the shelf to point at.
- ~~Opening a card shows the film's full details — cast, runtime, genres, and a link to its
  page.~~ ✅ Seen: *"2h 50m · Crime · Drama"*, *"Starring Al Pacino, Robert De Niro"*,
  *"Suggested by Mark"*, *"Open its full details"*.
- ~~A card shows **whether the other participants have watched it, and when**.~~ ✅ Seen:
  *"Mark saw this on 2026-03-04"*. **Everyone except the person asking** — "have I seen it" is
  on the film's own page. **Reads empty until S8's import runs**, which is why #157 put S7
  after S8.
- ~~Sessions still work for 3+ people, and a match still requires **everyone**.~~ ✅ Unchanged:
  `issubset` was already right, and is one of the two points Batch 35 met.
- ~~`candidate_movies`'s unseeded `func.random()` no longer contradicts its docstring.~~ ✅
  **Seeded rather than the claim deleted.** Ordering on `md5(session_id ‖ movie_id)` is stable
  per session, different between sessions and identical for everyone in one — without
  `setseed()`, which is connection state that would leak into whatever ran next on that
  connection. Two tests: same session twice, and two sessions differing. *(No standalone
  `fix/` branch had landed; `git log --all` was checked.)*
- ~~Gate green, plus a browser pass.~~ ✅ **Green first time**, migration reversal included.

> **The migration is additive, because the tables hold real rows.** 13 votes across **2
> sessions that were still open**, measured against live Neon. Nothing is dropped and no
> column is rewritten: `movie_id` is *relaxed* to nullable, and a backfill gives each existing
> vote a suggestion so those two sessions keep working rather than becoming history. The CHECK
> is "one of `movie_id` or `suggestion_id`", not "`suggestion_id NOT NULL`" — a constraint
> that only holds where a backfill happened to succeed fails on the one database where it did
> not.

**One expectation changed on purpose: a card no longer vanishes when you swipe it.** Batch 35
removed it because the deck was private; a shortlist everyone is adding to is a list you
re-read. **The privacy property it protected is kept** — `myVote` is built from the caller's
own votes alone, and a test asserts the other person's vote is still invisible.

---

## Go live — the collection refresh *(2026-09-16)*

**Not from the April spec and not from the 2026-09-14 snag triage.** This comes from
`DECISIONS.md` #192, found on 2026-09-15 when Craig proposed a fresher import of his dad's
spreadsheet before go live. The acceptance criteria below were **authored 2026-09-16, not
recovered** — there is no `**Phase X.Y:` heading behind them and `DECISIONS.md` #54 does
not apply.

---

### ~~Batch 39 — Collection refresh~~ 🟡 **shipped 2026-09-16 (`b1db470`)**
**Covers `OWNER-ACTIONS.md` 1k, option A.** Model: **Opus 5 · xhigh** / GPT-5.6 Sol · Extra High.
`DECISIONS.md` #192, #193.

**🟡 by size, `xhigh` by blast radius and silence** — the same disagreement Batches 15, 17,
24 and 27 carry, and for Batch 15's exact reason: this operates on all **1,857 live
collection rows**. Two of its failure modes announce nothing at all.

**The problem.** Re-running `import_collection.py` over live data refreshes nothing. Items
deduplicate on `import_source_row` — the spreadsheet **line number** — and the 1,857 discs
occupy lines 2–1867 with exactly 9 gaps, which are the 9 blank rows `STATUS.md` gotcha 0
records. Every non-blank line is claimed, so every disc is skipped however much its row
changed. Meanwhile the *film* upsert runs independently of that check and is
`ON CONFLICT (tmdb_id) DO NOTHING` — and a NULL `tmdb_id` does not conflict — so a title
TMDB can now match gets a brand-new `movies` row **with no discs on it**.

**Why rebuilding the discs is safe**, re-measured 2026-09-16: `collection_items` holds no
app-created data **apart from 10 Blu-ray.com spec records**. 0 photos, 0 notes, 0 purchase
prices, 0 loans, 0 barcodes, and `listing_status` is `in_collection` on all 1,857.
**Nothing references a `collection_items.id` either** — `box_set_items`, `loans` and
`item_photos` are all empty, and the audit log has zero rows targeting an item. The
valuable data hangs off `movies`: 1,555 watches, 11 wanted-list rows, 40 completion sets,
45,600 credits. A replace that never touches `movies` keeps all of it.

**Craig accepted losing those 10 specs from the active collection on 2026-09-16** (#195).
The old rows and their specs still land in Trash for 90 days, but the new items start
without them. The importer does not transfer specs by `import_source_row`: spreadsheet
position is the unstable identity this batch exists to replace, so doing that would risk
attaching edition-specific specs to the wrong new disc.

**Acceptance — nine of nine met.**
- ~~Live source rows block re-import and Trash rows do not.~~ ✅ Query and both states
  tested. Migration 034 replaces the all-history unique index with a live lookup index so
  full-state restore remains possible even when a replacement reused the sheet line.
- ~~`--replace-items` soft-deletes every live item in the import transaction and reports
  the count; no flag leaves the old path unchanged.~~ ✅ One locked transaction for the
  replace, one transaction per item for the unchanged path, both tested.
- ~~`--replace-items --dry-run` reports its count and removes nothing.~~ ✅ Tested.
- ~~A replaced row lands in Trash and `restore-row` brings it back.~~ ✅ Postgres CI restores
  the complete old row even while a replacement has the same `import_source_row`.
- ~~Watch history survives and existing movie metadata is not overwritten.~~ ✅ Tested in
  Postgres with both identified and unidentified watched films.
- ~~An identified replacement deduplicates onto the existing movie.~~ ✅ One TMDB id, one
  movie row, replacement item attached to it.
- ~~Derived fields and copy counts ignore the soft-deleted rows.~~ ✅ Postgres CI sees the
  replacement Blu-ray as the sole live copy and recalculates `best_format_owned`.
- ~~Unidentified watched films block replacement with counts and `--identify` guidance;
  `--accept-split` is explicit override.~~ ✅ Refusal and override both tested; the final
  transaction locks items, movies and watches before repeating the guard.
- ~~Gate green.~~ ✅ Feature branch and `main` CI green; migration 034 upgraded and reversed.

> **⏸ The live run is the owner's, and it needs a spreadsheet that does not exist yet.**
> Ship the mechanism and the dry run, then stop — the same shape as S8. The real run
> soft-deletes 1,857 rows, which `docs/agent-commands/group-start.md` puts squarely in the
> owner's hands.

> **⚠️ Ordering constraint: `--identify` must run first — and this batch is what enforces
> it.** `OWNER-ACTIONS.md` 1i step 2. 397 unidentified films currently carry **586 watch
> rows**, and they are exactly the messy-titled ones — `African Queen, The`, `39 Steps The
> (Robert Donat)` — that exact-title dedup will miss the moment the new sheet tidies them.
> Give them a real `tmdb_id` first and the reload deduplicates on the id instead.
>
> **Running the replace before the identification is the one sequence that silently splits
> history from discs**, which is why the guard above is an acceptance criterion rather than
> a note. Until this batch ships, **nothing stops that sequence at all** — the constraint
> lives only in prose, in this entry and in `OWNER-ACTIONS.md` 1k.

---

### Batch 42 — The guard counts discs lost 🟢
**Sharpens Batch 41's guard.** Model: **Opus 5 · high** / GPT-5.6 Sol · High.
`DECISIONS.md` #199.

**The problem.** Batch 41's `orphan_risk` asked which watched films end without a disc.
Against production that named five, and two were not at risk: *Project Hail Mary* (watched,
never owned on disc) and *Misery* (already split between two rows today). A guard whose
override is one flag must not name films nothing is happening to.

**Acceptance.**
- A watched film that holds no live disc today is not reported as losing one.
- A watched film that does hold one still is — the narrowing cannot silently disable it.
- A film whose only disc is already in Trash does not count.
- Gate green with the Postgres tests running.

---

### Batch 41 — An unsettled row reuses the film we hold 🟡
**Unblocks the refresh in `OWNER-ACTIONS.md` 1k.** Model: **Opus 5 · xhigh** /
GPT-5.6 Sol · Extra High. `DECISIONS.md` #198.

**🟡 by size, `xhigh` by what it stands in front of** — the 1,857-row replacement.

**The problem, measured rather than predicted.** The 2026-09-18 dry run of the fresh
spreadsheet would have duplicated **401 films and stranded 587 watch rows**, silently.
`upsert_unmatched_movie` reused an existing film only via `title = %s AND tmdb_id IS NULL`,
and Batch 40's identification run had just given 395 films a `tmdb_id`. Batch 39's guard
passed it, because that guard counts *unidentified* films holding watches — which was 1.

**Acceptance.**
- A row TMDB cannot settle attaches to the live film of that title, identified or not.
- A title identification tidied (`Thing, The` → `The Thing`) still resolves, through the
  same `normalise_title` the diary matcher uses.
- A title naming two live films mints a new row and is reported — offered, never guessed.
- An exact title beats a normalised collision.
- `orphan_risk` refuses the replacement when any watched film would end without a disc,
  names the films, and is overridden only by `--accept-split`.
- Its resolution mirrors the write path — `tmdb_id` for a matched row, the index for an
  unsettled one — so it is a check rather than a second opinion.
- A dry run reports the same refusal and the same reuse counts a real run would.
- Gate green with the Postgres tests running rather than skipping.

> **⏸ The live replacement stays the owner's.** This batch only makes it safe to consider.

---

### Batch 40 — Identification on a re-run 🟢
**Unblocks `OWNER-ACTIONS.md` 1i step 2, which unblocks 1k.** Model: **Opus 5 · xhigh** /
GPT-5.6 Sol · Extra High. `DECISIONS.md` #197.

**🟢 by size, `xhigh` by consequence.** The change is one hoisted branch in
`run_import`. What it re-enables is not small: a run that rewrites title, year, poster,
runtime and cast on ~396 live `movies` rows carrying **582 watch rows between them**, and
deletes a row wherever the collection turns out to hold the same film twice.

**The problem.** `--identify` cannot reach anything. The already-imported check sits
*above* the match, so once step 1 wrote the 1,555 watches on 2026-09-15 every entry
short-circuits on its `letterboxd_viewing_id` before the matcher runs. Measured against
live Neon on 2026-09-17: **Craig 593 already imported, films identified 0; Mark 962
already imported, films identified 0.** The flag reports a clean run and does nothing.

**Why no test caught it.** Every S8 identification test identifies on a *first* run — the
one case where writing watches and identifying films are separable. The sequence that
breaks it is the sequence the live database is actually in: watches first, identification
second.

**Acceptance.**
- Identification reaches a film whose watches are already imported, and that run writes
  **zero** watch rows.
- `would_write` still means "rows a real run would insert" — already-imported entries do
  not inflate it.
- A dry run reports how many films it would identify, and their local titles, while
  spending **no** TMDB calls. It cannot say what each becomes; that stays true.
- A film whose identification **fails** reports one failure line, not one per watch.
- A later entry for a film that identification merged away follows the surviving row
  rather than fetching and re-merging it.
- Gate green, with the Postgres-backed tests running rather than skipping.

> **⏸ The live run is the owner's.** Shipping this batch does not identify anything. The
> run rewrites ~396 rows and makes ~800 live TMDB calls, which
> `docs/agent-commands/group-start.md` puts in Craig's hands — and it is the ordering
> constraint Batch 39's guard enforces, so it must precede the collection refresh.

---

## Owner snag batches — from the 2026-09-23 reconciliation

**Not from the April spec, and there is no `**Phase X.Y:` heading to recover.** They come
from Craig's 14 snags of 23 Sep, reconciled against the code and live data in
`docs/owner-snags-2026-09-23.md`. **The criteria below were authored on 2026-09-23**, so
`DECISIONS.md` #54 does not apply. The shaping decisions are **#200–#203**.

**Status: approved by Craig on 2026-09-23** ("2) yes"). T1 and the scheduled-jobs fix have
shipped. The batches run in order and close out one at a time.

**Order is dependency-derived:** T2 → T3 → T4 → T5 → T6 → T7 → T8. T4 needs T2's search and
T3's top bar. T6 and T8 share the eBay client. T6, T7 and T8 each end in a scheduled job, so
they want the scheduled-jobs fix below first.

---

### ~~T1 — Session renewal~~ **shipped 2026-09-23 (`aa112bd`) as a fix, not a batch**
Covers snag 5. `DECISIONS.md` #200. CI green, with 1,175 passed and the four new Postgres
tests among them. Production serves `aa112bd` with `db: ok`.

**Live check owed:** a renewal row in `refresh_tokens` the next time either person's
24-hour access token lapses (Craig's lapses at 18:46 UTC on 23 Sep). A renewal's row is
created in the same instant its predecessor is revoked.

### ~~Scheduled jobs never start~~ **fixed 2026-09-23 (`aeb87aa`) at Craig's go** — `DECISIONS.md` #204
**One CI failure on the way:** a new test left the session secrets to the environment, so it
raised locally, where there are none, and not in CI, which sets them. Fixed in `aeb87aa`,
after reproducing CI's variables locally. **Still owed:** the first real runs, at 03:00 and
08:00 UTC on 24 Sep. A `scrape_runs` row with `trigger=cron` is the proof.

Found on 23 Sep from read-only Railway logs. Both crons fire on time (03:00 and 08:00 UTC)
and crash on import. `Settings()` refuses to start in production without
`JWT_ACCESS_SECRET`, `JWT_REFRESH_SECRET` and a non-localhost `FRONTEND_ORIGIN`.
`.railway/railway.ts` passes none of them to the job services, and no job uses them: only
`auth.py` and the CORS set-up in `main.py` read them. Every scheduled run has crashed.
`scrape_runs` holds a single manual row, from 10 Sep.

**Proposed:** a job profile. The job scripts declare themselves before importing settings,
and the fail-closed check skips the web-only secrets for a job while still refusing an empty
database URL. Tests prove the API still refuses to boot without them. Code only, no hosting
change. **Switching it on starts the nightly shop price checks and the 08:00 reminder
pushes for the first time.** Opus 5 · xhigh / GPT-5.6 Sol · Extra High, because it edits the
fail-closed configuration.

### ~~T2 — One search~~ 🟡 **shipped 2026-09-23 (`fe409f3`)**
**Acceptance: eight of eight met.** Browser check at 375×812 used the dev-only
`VITE_SKIP_AUTH` and a scratch API stub, as #169 did; nothing from it is in the tree.
There were no CI failures. Along the way: a zod/API mismatch that failed the page of any
film with no disc left, and a duplicate native clear button on every search box (#205).

**Covers snags 4, 6, 14 and 10d.** Opus 5 · high / GPT-5.6 Sol · High. It merges two sources,
and a missed or mislabelled owned film is wrong data that looks right.

**Acceptance:**
- Picking a result in the phone search sheet closes the sheet and shows the film. Tested.
- Each owned result shows the signed-in person's own "Seen <date>" (their latest watch) or
  "Not seen". `lastWatchedAt` ships in the API response and its zod schema together, and is
  tested for two people with different histories.
- Films not in the collection follow the owned ones, labelled "Not in the collection". They
  never duplicate an owned film.
- Unowned results show UK subscription streaming services where TMDB has them. Lookups are
  limited to the first few results and cached. A failed lookup loses the provider line,
  never the result.
- Tapping an unowned film opens a film card with the overview, where to watch (stream, rent
  or buy), "Add to Wanted", and "Suggest for movie night" when a night is open.
- Movie night's "Suggest a film" uses the same live search.
- Offline, owned results still come from the cache, and the TMDB half says it needs a
  connection.
- Gate green, and checked in a browser at 375×812.

### ~~T3 — Navigation and the Archive row~~ 🟡 **shipped 2026-09-23 (`90d6994`)**
**Acceptance: nine of nine met.** Measured in a browser: at 375px the row is 343px
wide in a 343px space with no overflow, and all five bar labels are 11px with none
truncated. At 768, 1024 and 1280px there is no overflow either. The browser pass used
the dev-only `VITE_SKIP_AUTH` and a scratch API stub (#169). **One CI failure:** a
Postgres-backed test pins every key a saved collection sends, and needed the two new
runtime keys. Fixed in `90d6994`. Decisions in #206.

**Covers snags 1, 2, 12, 13 and 10a.** Opus 5 · high / GPT-5.6 Sol · High. `DECISIONS.md` #201.

**Acceptance:**
- Below 1024px the bottom bar has five slots: Home · Archive · (+) Add · Movie night · Search.
  Labels are at least 11px and none truncates at 375px, measured.
- Below 1024px there's no slide-out menu: the top-left menu button and "More" are gone.
  Desktop keeps its sidebar.
- The phone top bar shows the page's title, a back arrow on sub-pages, and the person's
  initial, which opens a "You" page.
- The "You" page lists every destination not in the bar, and honours hide-when-empty (#154)
  and admin-only items. A test proves every destination is reachable from the bar or the
  "You" page.
- On phones the kicker, title and description block isn't rendered, because the title is in
  the top bar. Desktop keeps its page headers.
- The Archive's controls are one row at every width: Filters with its active count, Sort,
  the film count (once) and the layout switch.
- Runtime filter: from and to minutes in the Filters panel, `runtimeMin` and `runtimeMax` in
  the API and in smart collections, shown as a chip. Films with no runtime are excluded when
  either bound is set, as the rating filter already does. Tested.
- The command palette and keyboard shortcuts still reach every destination.
- Gate green, and checked in a browser at 375×812 and at desktop width.

### ~~T4 — Movie night~~ 🔴 **shipped 2026-09-23 (`99b04c0`)** · ⏸ **two-phone check waits for Craig**
**Acceptance: six of seven met; the seventh is the owner's**, as written. CI was green
first time, with all 8 new Postgres tests. The browser pass at 375×812 (dev-only
`VITE_SKIP_AUTH` and a scratch stub) found two things, both fixed before the commit:
the floating assistant button covered the deck's Add button, and Chrome wrote "Sept".
**Found on the way:** movie-night notifications were only ever queued, so no match
had ever reached a phone (#207).

**Covers snags 10b, 10e and 11.** Opus 5 · xhigh / GPT-5.6 Sol · Extra High, because a push
that never arrives looks like no news (Batch 11's reason). Needs T2 and T3.

**Acceptance:**
- Opening a night shows the shortlist: every suggestion with its poster, title, who suggested
  it and your own vote. "Start swiping" opens the deck at your first undecided film. Other
  people's votes stay hidden until a match (#157).
- The deck's buttons read "Skip" and "Add", with icons. Swiping and arrow keys are unchanged.
- "Send to <other person>" adds them to the night and queues a push that opens
  `/movie-night/<id>`. It honours notification preferences and quiet hours, and is
  deduplicated per night.
- "Share link" uses the phone's share sheet, with copying as the fallback. After sign-in, the
  link lands on that night (tested: login returns to it).
- The invited person sees the night in their list before opening anything.
- **Owner check, not an agent's:** the push arrives on both phones and opens the night, on
  Craig's iPhone and Mark's Android. This also closes Batch 11's open 6.2.
- Gate green, and a browser pass.

### ~~T5 — Releases~~ 🟡 **shipped 2026-09-23 (`1e08f40`)**
**Acceptance: seven of seven met.** **Live run, recorded:** 140 created, 1 updated, 19
unchanged, 44 skipped (cinema outside the genres), 28 of 28 disc films found, and no
errors. That matches the 28 TMDB listed that morning. **One CI failure:** the background
refresh, started by a calendar read in an unrelated test, committed rows into the shared
test database. It was fixed with a test guard in `1e08f40` (#208).

**Covers snag 9.** Opus 5 · high / GPT-5.6 Sol · High.

**Acceptance:**
- Ingestion asks TMDB's discover endpoint by release type for GB: physical (type 5) and
  cinema (types 2 and 3), six months ahead. It reads each physical film's own GB type-5 date
  and classifies 4K against Blu-ray as today. On 23 Sep TMDB listed **28** GB disc releases
  to 31 Dec, where the current lookup finds none.
- Disc releases aren't genre-filtered. Cinema dates keep §7.3's genres of interest.
- "Coming to disc" lists the next releases from today, whichever month is on screen.
- Home opens with the next few disc releases, hidden when there are none.
- The calendar stays fresh without a schedule. When it's read (the page or the `.ics` feed)
  and the last refresh is more than 24 hours old, a refresh runs in the background, one at a
  time. This doesn't breach #60: nothing is scheduled in-process, and a read triggers
  idempotent work.
- A live run is recorded with its counts. A run that writes far fewer than TMDB lists is a
  failure to investigate, not a coverage figure.
- Gate green, and a browser pass.

### ~~T6 — Collection value~~ 🟡 **shipped 2026-09-23 (`9acd0ee`)**
**Acceptance: all met, and the first live run waits for Craig, as the criterion says**
(`OWNER-ACTIONS.md` 19). One search per film and format (1,454 for 1,457 discs), each
stored with price, sample size, basis and date; migration 036 reversed in CI. Runs spend
at most 750 calls per UTC day, carry on next time and record their counts. Fewer than
three listings is "not priced". Home shows the total; each copy shows its stored value
beside the live check. Gate: 1,271 API tests in CI, none skipped, and a browser pass at
375px. **CI failed once:** strict mypy, which the documented local command never ran
(#209). **First live run, 24 Sep, at Craig's word:** 748 calls, 639 films and formats priced,
108 not priced, 707 due on 25 Sep; 641 of 1,457 discs priced, £11,844.31. A dropped
connection stopped the first of the day's two runs at call 574, fixed in `e256d65` (#211).

**Covers snag 7.** Opus 5 · high / GPT-5.6 Sol · High.

**Acceptance:**
- A valuation run prices every live physical disc with the existing estimator, leaving out
  downloads. It makes one eBay call per film and format, and stores each disc's price, sample
  size, basis and date. The migration is reversible.
- Runs are resumable and budgeted. Each stops at a set share of the 5,000-a-day allowance,
  carries on next time, and records its counts.
- A disc with too few matched listings is marked "not priced", never guessed.
- Home shows the total "at current eBay asking prices", how many discs are priced, and the
  date. A film's page shows its stored estimate beside the on-demand check.
- **The first full live run is Craig's to authorise**, because it spends about 1,460 eBay
  calls. Monthly refreshes need the scheduled jobs, plus eBay keys on the job service, which
  is a hosting change and his.
- Gate green.

### ~~T7 — Blu-ray.com backfill~~ 🔴 **shipped 2026-09-24 (`160f842`; sharper matching `bfc28e7`)**
**Acceptance: met, with the nightly job waiting on Craig's hosting step** (`OWNER-ACTIONS.md`
17). Three batches were run by hand and checked on 24 Sep: 314 Brave searches (about $1.57,
inside the month's free credit), 188 pages fetched five seconds apart, **178 discs with
specs**, and no halts or failures. **The 10 Sep records were all checked against their pages
and none was a UK edition**, so none was copied; 9 of those 10 discs got UK specs fetched
fresh, and Fight Club waits for Craig. The year check caught 10 pages for remakes and 2
doubtful identifications. **136 discs wait for Craig**, 43% of those searched (#213). CI
failed once, on the shared package's type-check, which the local gate lacked (#212).

**Covers snag 3.** Opus 5 · xhigh / GPT-5.6 Sol · Extra High. A wrong-edition match is wrong
data that looks right (Batch 24's reason), and the work runs under a risk acceptance (#110).
`DECISIONS.md` #202.

**Acceptance:**
- The 10 old spec records are restored onto the matching new discs, each one checked by its
  source URL.
- For each Blu-ray and 4K disc without specs, the outside search API proposes exact
  Blu-ray.com release pages, and only URLs that pass #110's release-page predicate count. A
  single strong match on title, year, format and UK edition is accepted. Anything else waits
  in a confirm queue in the app.
- Nothing is fetched until a page is accepted. Fetching runs in bounded nightly batches under
  #110's pacing and halt rules, with provenance on every row.
- Search spend is capped per run and counted.
- The Dolby Vision, Atmos and Region-free filters stay hidden while no disc has specs
  (#154's rule).
- Coverage is reported against the ~1,250 Blu-ray and 4K discs.
- **Owner steps first:** a Brave Search API account and key (a credential), and the job
  service's environment.

### ~~T9 — Identify the unmatched films~~ 🔴 **shipped 2026-09-25 (`4d16723`)**
**Acceptance: nine of nine met.** Craig read the dry run and said go on 25 Sep. The live run
applied his approved plan once: **156 identified, 166 for Craig, 35 set aside** (34 TV, 1
test row), 0 left alone and 0 failed. 80 Brave searches were recorded: the plan's 26 and the
54 of two unapplied dry runs. Films with a disc and no TMDB match went from 357 to 201.
Nothing merged; the 10 would-be merges wait on the Identify films page, which was checked in
a browser against the live data. **Knock-ons:** T7's second look settled 9 discs of
identified films, all now with specs. The Disc specs queue went from 136 to 197, because the
same batch searched 148 new discs. 133 valuations fell due, 41 were re-priced with the day's
last eBay calls, and 92 stay due. Local gate and CI green on the branch and on `main`; there
were no failures at close-out. Choices: #214. Live results: #215.

**Craig's request, 25 Sep**, after T7 showed these films are 41% of the Disc specs queue.
Opus 5 · xhigh / GPT-5.6 Sol · Extra High. It rewrites the film identities that discs and
watches hang off, and #194, #198 and #199 are the silent failures this area has already
produced.

**Today (25 Sep):** 366 live films have no TMDB match. 357 own a disc, 244 of them Blu-ray
or 4K; 1 has watch history; none has a year. The titles fall into kinds:
- typos: "Peepiing Tom", "Beaue Geste (1939)";
- remakes with nothing to choose between them: "Lolita", "Emma", "Mutiny on The Bounty";
- notes the search cannot use: "Kingdom of the Crystal Skull, The - Indiana Jones",
  "Enforcer, The (Humphrey Bogart}";
- a year outside brackets: "Murder by Decree 1979";
- TV series: "Steptoe & Son - Complete Series", "Dynasties";
- at least one test row: "Test 15.04.26".

**Acceptance:**
- A **dry run** classifies every unidentified film with a live disc and writes nothing:
  identify (with the evidence), ask Craig (with the candidates and why), or set aside (a TV
  series or not a film).
- The matcher uses what a title carries: a year in or out of brackets; a person named in
  brackets, checked against each candidate's TMDB credits; a series name after a dash; and
  brackets that do not close.
- A title TMDB cannot find gets **one** Brave web search for its TMDB page. The page's id is
  then confirmed through TMDB's own API. These searches count against Brave's monthly
  ceiling.
- **Automatic only when one TMDB film is a strong match**, and a year or a person agrees
  whenever TMDB holds another film of the same title. A match that would merge into a film
  the collection already has is never automatic: it waits for Craig with both films shown.
- Everything else waits on an **Identify films** page. Craig can pick a candidate, search
  again with a corrected title, mark the row as a TV series or not a film, or skip it. Each
  is one tap.
- Every identification is audited with the title it replaced, so it can be undone. Watch
  history moves with the film, as `apply_identification` already does, and #194/#198's
  guards hold.
- **The live run is Craig's to authorise** after he has read the dry run.
- Afterwards, T7's second look re-decides the discs whose film now has a year, and
  valuations that failed on a messy title are due again. Report films identified, and the
  Disc specs queue before and after.
- Gate green.

### ~~T10 — Search again for discs whose film was identified~~ 🟢 **shipped 2026-09-26 (`db75229`)**
**Acceptance: five of five met.** A batch run by hand on 26 Sep searched the 5 qualifying
discs first; 2 settled (The Fellowship of the Ring got specs; Dr. Strangelove's page is
accepted, its fetch answered 301). The run recorded both numbers. Local gate and CI green
first time; migration 039 applied. Only 5 discs qualified, not ~70: most cleaned titles
already read as TMDB's (#217).

**Proposed 26 Sep at Craig's word (#216), who said go the same day.** Opus 5 · high /
GPT-5.6 Sol · High. Small, but it spends Brave searches and moves discs in Craig's queue.
**Criteria authored 2026-09-26**, so `DECISIONS.md` #54 does not apply.

**Why:** T9's live run identified 156 films. T7's second look settled 9 of the 18 queued
discs of those films. The other 9 still wait, because their saved search results came from
the old, misspelt titles and the second look never searches again (#213, #215). The 61
queued discs of films still waiting on Identify films will be in the same position once
Craig identifies them.

**Acceptance:**
- A spec batch searches again, once, each queued disc (waiting for Craig, without specs,
  and not decided by him) whose film was identified after the disc was searched. The search
  uses the film's corrected title, and the matcher judges the new results as for any disc.
- "Once": a disc searched after its film's latest identification is not searched again.
  A page that failed its year check for a disc is never accepted for it again.
- These searches count in the batch's 150 and the month's 1,500, and go before discs never
  searched. The batch report says how many discs were searched again and how many settled.
- A disc Craig has decided on, or one with specs, is never searched again.
- Tests ship with it. Gate green.

### ~~T8 — Mark's eBay~~ **split on 2026-09-26 into T8a and T8b at Craig's word** (#216)
*Kept as the record of what was split. T8a and T8b below carry every criterion.*

**Covers snag 8.** Opus 5 · max / GPT-5.6 Sol · Max. It's the first personal third-party
account token this app holds (#142), and it spends money. `DECISIONS.md` #203.

**Acceptance:**
- "Connect eBay" in settings uses eBay's authorization-code consent with the fewest scopes.
  The token is encrypted at rest with a key from the environment, and disconnecting deletes
  it. Only the account's owner sees their eBay data.
- The app shows his watch list (Trading API `GetMyeBayBuying`) and his selling list
  (`GetMyeBaySelling`, active and sold).
- Price targets can be set on any watched item or saved search and are checked on a
  schedule. When one is met, a push arrives with a one-tap link. For auctions, the alert
  offers to set the target as a maximum bid on eBay, and eBay's own bidding takes over.
- Deal scan: new GB 4K and Blu-ray listings well below the film's usual asking price. Films
  on his Wanted list come first, and owned films are skipped unless the listing would be an
  upgrade. Finds go to the Deals page and arrive as a push, within a set share of the eBay
  allowance.
- The app never stores his eBay password or drives eBay's website. Automatic purchase stays
  off unless eBay grants Buy API access, which would be a separate decision.
- **Owner steps first:** OAuth settings in eBay's developer portal (redirect URL and RuName),
  the encryption key in Railway, and eBay keys on the job service.

### ~~T8a — eBay price alerts and the deal scan~~ 🟡 **shipped 2026-09-26 (`e2142b7`)**
**Acceptance: met, with the schedule waiting on Craig's config apply** (`OWNER-ACTIONS.md` 23).
Targets on a listing or on a film and format; a deal scan of eBay's newest UK Blu-ray and 4K
listings; no password or sign-in; Craig's OK given on 26 Sep. A read-only dry pass against live
eBay found 2 deals in the previous six hours for 25 calls. The film-page clause of the first
criterion was wrong and is amended below. CI failed once, on three new database tests that
read objects a refused request had expired (T9's lesson), then passed. The browser check found
and fixed an older Deals bug. Choices: #218.

**Proposed 26 Sep: Craig chose to split T8 (#216), and said go the same day.** Opus 5 ·
xhigh / GPT-5.6 Sol · Extra High. It spends a daily share of the eBay allowance on its own
and pushes to both phones. It signs nobody in and holds no personal token, which is why it is
not T8's max. **Criteria authored 2026-09-26 from T8's.** Covers the half of snag 8 that
needs no sign-in. `DECISIONS.md` #203.

**Acceptance:**
- A price target can be set on any eBay listing (a pasted link; ~~or a listing from the
  film page's eBay check~~, which shows medians and not listings, so the film page sets a
  saved search instead, #218) or on a saved search (a film and a format). Targets are checked on a
  schedule with the app's own eBay access. When one is met, a push arrives with a one-tap
  link. For an auction, the alert offers the target as a maximum bid to set on eBay, and
  eBay's own bidding takes over (#203).
- Deal scan: new GB 4K and Blu-ray listings well below the film's usual asking price. Films
  on the Wanted list come first, and owned films are skipped unless the listing would be an
  upgrade. Finds go to the Deals page and arrive as a push. The scan keeps to a set daily
  share of the eBay allowance that leaves the valuation's 750 calls and the film page's
  checks untouched.
- The app never asks for an eBay password or drives eBay's website. Automatic purchase
  stays off (#204).
- **Owner step:** the schedule is a job declared in `.railway/railway.ts` with the eBay keys
  by reference. Craig applies it, because that is a hosting change, so the merge waits for
  his OK, as T7's did. If `OWNER-ACTIONS.md` 17's apply has not happened by then, one apply
  starts both.
- Gate green.

### ~~T8b — Connect eBay: Mark's watch and selling lists~~ 🟡 **shipped 2026-10-04 (`2995b26`, [#33](https://github.com/CraigR973/mcu-app/pull/33))**
**Acceptance: met, with the first live sign-in Craig's** (`OWNER-ACTIONS.md` 29): it is what
proves the base scope is enough for eBay's two list calls, which were built and tested against
eBay's documented answers. Built at Craig's go of 4 Oct (#245); merged at his OK the same day,
because it changes `.railway/railway.ts`; no config apply is needed. Verified in production at
10:28 UTC: the merge SHA, `db: ok`, migration 047 at head, and the read-only role refused both
new tables. Each person connects their own eBay; their watch list, saved searches and selling
list are read live; a watched item or a saved search becomes a T8a alert, the saved search's
film found on Wanted or in the collection. The browser check and review found five faults,
fixed before the merge. Choices: #246.

**Proposed 26 Sep (#216). The eBay checkpoint passed on 3 Oct (`OWNER-ACTIONS.md` 18); at
Craig's word it starts after V9 merges, because both add a migration (#243). Group U, step 5. U4 was applied on its own on 28 Sep, so T8b's Railway change gets its own
apply.** Opus 5 · max / GPT-5.6 Sol ·
Max. It's the first personal third-party account token this app holds (#142). **Criteria
authored 2026-09-26 from T8's.**

**Acceptance:**
- "Connect eBay" in settings uses eBay's authorization-code consent with the fewest scopes.
  The token is encrypted at rest with a key from the environment, and disconnecting deletes
  it. Only the account's owner sees their eBay data.
- The app shows his watch list (Trading API `GetMyeBayBuying`) and his selling list
  (`GetMyeBaySelling`, active and sold).
- T8a's price targets can also be set on his watched items and his eBay saved searches.
- The app never stores his eBay password or drives eBay's website.
- **Owner steps first** (`OWNER-ACTIONS.md` 18): OAuth settings in eBay's developer portal
  (redirect URL and RuName) and the encryption key in Railway.
- **The owner steps' values, fixed 30 Sep** so Craig could set them before T8b is built
  (#227). T8b uses these rather than choosing its own:
  - the RuName's Auth accepted URL `https://mcu-app-fawn.vercel.app/settings/ebay/connected`
    and Auth declined URL `https://mcu-app-fawn.vercel.app/settings/ebay/declined`: web
    routes, so the page that receives eBay's code already holds the person's session and
    hands the code to the API with it;
  - the Privacy policy URL `https://mcu-app-fawn.vercel.app/privacy`, a public page T8b adds;
  - `EBAY_RUNAME` on `api`, the RuName eBay generates, sent as the `redirect_uri`;
  - `EBAY_TOKEN_KEY` on `api`, 32 random bytes in base64 (`openssl rand -base64 32`), from
    which T8b derives the key that encrypts the stored token.
- **Both variables are declared with `preserve()` in `.railway/railway.ts`.** Set in the
  console but undeclared, the next `config apply` would delete them (#124).
- Gate green.

## What is left — Group U, planned 26 Sep

**Proposed 2026-09-26 at Craig's request ("batch up all the remaining work"), and regrouped at
his word the same day. He said go on U1 → U2 the same day, with his yes to U2's column; the
rest still waits on the gates below.** Criteria authored 2026-09-26, so
`DECISIONS.md` #54 does not apply. This section is the whole remaining sequence: the new U
batches, the three older batches still open (21, T8b, 38), the two parked ones (33, 34), and
one item to close. **Since 30 Sep, Group V's table is the whole remaining sequence**; it keeps
every gate below and moves 38 to the very end. **Since 5 Oct, Group W runs before 38** (#249).

**The order, and what gates each:**

| Step | Batch | Gate |
|---|---|---|
| 1 | ~~U1 → U2~~ — moved Blu-ray.com pages, then editions | **go given 26 Sep**, U2's column included. **Both shipped:** U1 `cb1111f`, U2 `52fcced` |
| 2 | ~~U3 — three small calls: the assistant button, `/debug`, the brand assets~~ | **picks given 26 Sep; shipped** `e116ef2` |
| 3 | ~~U4 — re-price the collection on its own~~ | **shipped 28 Sep** `3974733`, fortnightly (#222, #223); applied the same evening |
| 3b | ~~22b — retailer sale pages that work (Zavvi, Second Sight, a "Check sale pages" button)~~ | **shipped 30 Sep** `eb51568` (#224–#226); the live check and save are Craig's, `OWNER-ACTIONS.md` 1e |
| 3c | ~~20b — shops that answer 429~~ | **shipped:** first half 1 Oct (`548160f`, [#19](https://github.com/CraigR973/mcu-app/pull/19)), at his "2) yes": a `429` no longer counts towards auto-disable, and each refusal records what the shop sent; second half 2 Oct (`abc17d6`, [#25](https://github.com/CraigR973/mcu-app/pull/25)), from one night's evidence at his word (#240): a refusal waits for `Retry-After` before its retry. **Read back 3 Oct: 2 of 27 got through after a minute; the remaining option, a fixed outbound address, is Craig's** (`OWNER-ACTIONS.md` 28). Criteria under Batch 20b |
| 3d | 22c — every page of a sale | **parked 4 Oct with `OWNER-ACTIONS.md` 28, at Craig's word** (#247); written 30 Sep. Criteria under Batch 22 |
| 4 | 21 — price history charts | **go given 28 Sep**; its 30 Sep session found only 2 wanted items priced by more than one shop, against 3. **Craig chose to add wants (30 Sep):** Bad Lieutenant and Dog Soldiers, both 4K, added that evening (#227). Starts once 3 wants have prices from two shops on two days or more, 2 Oct at the earliest. **1 Oct: 2 of 3**; the third needs a Shopify shop, refusing since 30 Sep (20b). **4 Oct: still 2 of 3** (Castle Freak, Dead Man's Shoes); Dog Soldiers is one Second Sight day short. With 28 left for now, the route is a want both Zavvi and Arrow sell, Craig's to add (#247) |
| 5 | ~~T8b — Connect eBay~~ | **shipped 4 Oct** `2995b26`; the first live sign-in is Craig's (`OWNER-ACTIONS.md` 29) |
| 6 | 38 — the end-to-end suite | last, so it pins the flows as they end up |
| — | 33 → 34 — Email | parked with `OWNER-ACTIONS.md` 7 |

**How they are grouped, and why** (Craig's word, 26 Sep):

- **U1 then U2, back to back on one go.** Both work from the Blu-ray.com page each disc settled
  on. U1 first means U2 fills editions from pages already corrected, and one live spec batch
  checks both. They stay two batches with two close-outs.
- **U3 carries three small calls in one batch.** The brand assets were U5; they joined the
  assistant button and `/debug` because all three are small, all wait on a pick Craig can make
  in one sitting, and one browser check verifies them. One close-out instead of two. This is a
  merge, which the grouping rule below does not grant on its own; Craig chose it.
- **U4 and T8b share a Railway config apply when the timing allows.** Both need one. If Craig's
  eBay set-up (item 18) happens before prices fall due on 24 Oct, one apply covers both; if not,
  U4 ships alone before 24 Oct.
- **21, T8b and 38 stay alone.** 21 waits only on the calendar, T8b is the one at max effort
  with a personal token, and 38 must be last.

~~**To close rather than build:** `OWNER-ACTIONS.md` 14, the before/after screenshots of the
10 Sep redesign.~~ **Closed at Craig's word, 28 Sep (#222).** Batch T3 had replaced that
navigation (#201), so the pair would have recorded a design that is gone.

**Craig's own work is not batched here**; it is in `OWNER-ACTIONS.md`, grouped there by
sitting: accounts (22, 18, 9), a phone session (16b, 3, 1d, 1h, 1j, 1c), the two queues
(Identify films, Disc specs), and one live run (1e).

### ~~U1 — Blu-ray.com pages that have moved~~ 🟢 **shipped 2026-09-26 (`cb1111f`)**
**Acceptance: six of six met.** A redirect is followed once, only to the same release number,
five seconds after the first request, and a `403` or `429` to it halts everything; anywhere
else, or a second redirect, sends the disc straight back to Craig with the address (#219).
Local gate and CI green first time (1,547 API tests against Postgres). **Live, 26 Sep:** a
batch run by hand at 14:35 UTC settled Dr. Strangelove's disc at 14:37: its page answered
`301` to a new name for release 117642, the fetcher followed it, and the disc's page and its
specs' source are now the new address. The batch: 148 Brave searches, 88 accepted, 89 pages
fetched, 83 with specs, 6 sent back (all the year check), no failures. 430 of 1,250 discs have
specs; 323 wait for Craig.

**Proposed 26 Sep.** Opus 5 · xhigh / GPT-5.6 Sol · Extra High: small, but it is #110's
ground, what the fetcher may request. Replaces the separate task offered on 26 Sep.

**Found 26 Sep (#217):** the fetcher treats a `301` from Blu-ray.com as a failed load. A page
whose address moved (Dr. Strangelove's, accepted that day) is retried in three batches and
then sent back to Craig.

**Acceptance:**
- A fetch answered with a redirect follows it once, and only when the new address passes
  #110's release-page predicate for the **same release number**. The redirect counts as a
  request under #110's spacing, and a `403` or `429` still halts everything.
- The disc's accepted page and its specs' source become the new address.
- A redirect anywhere else sends the disc straight back to Craig with the reason, rather than
  after three nights.
- Dr. Strangelove's disc settles on the first batch after the merge, checked live.
- A `DECISIONS.md` entry says why this stays inside #110.
- Tests ship with it. Gate green.

### ~~U2 — Record and show each copy's edition~~ 🟡 **shipped 2026-09-26 (`52fcced`)**
**Acceptance: four of four met.** Migration 041 adds a free-text edition to each copy, set and
corrected on the copy form. It is filled only where the settled page is certainly the copy
(#220); the backfill wrote **83 editions, all from pages that were the one UK edition the
search found** (none yet from pages Craig chose or pasted), matching the dry run exactly. The
archive list carries each film's editions in one grouped query (6 queries for all 1,866 films,
as for 20), with zod defaults for cached responses. "Collector edition" is relabelled
"Sub-category", since it holds the spreadsheet's groupings. Browser check at 375 and 1,280 px;
local gate and CI green first time (1,593 API tests against Postgres).

**Proposed 26 Sep; needs Craig's yes, because it adds a column.** Opus 5 · high / GPT-5.6
Sol · High. Replaces `OWNER-ACTIONS.md` 12.

**Found 26 Sep:** item 12 assumed an edition to show; **no copy records one**. What exists:
the Blu-ray.com page each of the 347 specced discs settled on names its edition in brackets
(258 plain; Masters of Cinema 11, Indicator 11, HMV Exclusive 11, and so on), and 346 carry
the studio as their label. The page is not always the copy: when several UK editions matched,
the matcher took the plain one (#212).

**Acceptance:**
- Each copy can hold an edition (free text, like the Wanted list's `preferred_edition`),
  set and corrected on the copy form.
- It is filled from the settled Blu-ray.com page only where that page is certainly the copy:
  Craig chose or pasted it, or it was the one UK edition the search found. Nothing is guessed.
- Browsing shows it on a film that has one: an additive list field, all a film's editions
  in one query and not one per film, with its zod schema; a cached response without it still
  parses.
- Tests ship with it. Gate green.

### ~~U3 — Three small calls: the assistant button, `/debug`, the brand assets~~ 🟢 **shipped 2026-09-26 (`e116ef2`)**
**Acceptance: four of four met.** Craig's picks, built (#221): no floating assistant button,
a top-bar icon beside the person's initial instead (and a top-bar link on a desktop), the five
bottom tabs still five; `/debug` in development builds only, proved by a test that builds the
production bundle, which proves the `VITE_SKIP_AUTH` bypass compiled out too; and pick B for
the brand files, 25 third-party images untracked and ignored, still on disk, with tests that
fail if one is tracked again. At 375 px nothing on Settings, Price alerts, Identify films, the
Archive (grid, list, compact) or a film page (four tabs) sits under anything, hit-tested
control by control; the check found and fixed two older faults (Settings' switch knobs, the
film page's tab counts). The shipped icons rebuild from a clean clone: every SVG byte for byte,
38 of 42 PNGs pixel for pixel, four within 2 of 255 levels. **Left for Craig, not blocking:**
36 tracked images built from stills or posters, four of which the live site serves (#221).
Local gate and CI green first time (1,593 API tests against Postgres, 408 web tests).

**Proposed 26 Sep; waits for Craig's three picks. Carries what was U5.** Sonnet 5 · medium /
GPT-5.6 Terra · Medium.

- **The floating assistant button still covers controls on a phone** (`OWNER-ACTIONS.md`
  11; seen again on 26 Sep over the Price alerts page). The item's three ways out predate the
  top bar: a sixth tab now conflicts with Craig's five (#201). **Proposed instead: an
  assistant icon in the top bar, beside the person's initial, and no floating button.**
- **`/debug` is public in production** (`OWNER-ACTIONS.md` 13). Its one button throws an
  error to test error reporting. **Proposed: development builds only**, the way
  `VITE_SKIP_AUTH` is compiled out.
- **The brand assets are in the repo after all** (`OWNER-ACTIONS.md` 15, corrected 26 Sep):
  all 195 files, 56 MB, since `fb6ecbd` on 10 Sep, third-party stills and posters included;
  the repository was private then (public since 10 Nov, #382; corrected in AG9). **Proposed: stop tracking the third-party images and ignore
  their folders (B).** Rewriting history to remove them (C) is Craig's to run.

**Acceptance:**
- Craig's three choices, built.
- At 375 px no control on Settings, Price alerts, Identify films or a film page sits under
  anything.
- The third-party images are handled as Craig picks. With B: they are no longer tracked,
  their folders are ignored, they stay on disk, no new still or photograph can be committed,
  and the shipped icons still regenerate from a clean clone as far as the concept masters
  allow. *(Corrected 26 Sep: this line said "no film still or photograph enters history",
  which has not been possible since 10 Sep.)*
- Tests. Gate green.

### ~~U4 — Re-price the collection on its own~~ 🟢 **shipped 2026-09-28 (`3974733`)**
**Acceptance: three of three met** (#223). `cron-values` runs the Home button's valuation at 04:00
UTC on the 1st, 2nd, 15th and 16th, fortnightly at Craig's word (#222), with the eBay keys by
reference; it spends nothing when nothing is due and stays inside the day's 750 calls. The
merge waited for Craig's OK; the agent then ran the pinned plan (1 to add, 1 known change,
0 to destroy) and applied it at his word. Local gate and CI green first time (1,595 API tests
against Postgres). First run 1 Oct with nothing due; first with work 1 Nov.

**Proposed 26 Sep; needs Craig's yes, and his config apply starts it.** Sonnet 5 · medium /
GPT-5.6 Terra · Medium. `OWNER-ACTIONS.md` 19's optional cron.

**Built 28 Sep on `feat/u4-fortnightly-revaluation` (#223); the merge waits for Craig's OK
(`OWNER-ACTIONS.md` 24).** **Craig's yes, 28 Sep, with a change (#222): fortnightly, not daily.** "Repricing bi weekly is
enough." The first criterion below is amended to match: the job runs at 04:00 UTC on the 1st,
2nd, 15th and 16th, two mornings a fortnight, because a day's share prices about half the
collection and the whole of it falls due together.

Prices fall due 30 days after they were taken, the first on 24 Oct. Today only the Home button
re-prices them. **If T8b is ready before 24 Oct, its Railway change and this one go in one
apply;** otherwise this ships alone before 24 Oct.

**Acceptance:**
- A `cron-values` job in `.railway/railway.ts` runs `python -m src.scripts.value_collection`
  ~~daily at 04:00 UTC~~ at 04:00 UTC on the 1st, 2nd, 15th and 16th (#222), with the eBay keys
  by reference. On a day with nothing due it spends nothing, and it stays inside the day's 750
  calls.
- The merge waits for Craig's OK, as T8a's did; the plan should add one service and destroy
  nothing.
- Gate green.

## Group V — the 30 Sep snags, planned 30 Sep

**Planned 2026-09-30 from Craig's nine snags of that day**, reconciled against the code in
`docs/owner-snags-2026-09-30.md`, with his answers of the same evening (#228) and his shape
for the plan (#229). **Criteria authored 2026-09-30**, so `DECISIONS.md` #54 does not apply.
**Status: written into the plan at Craig's word ("just write into the plan"); go given 30 Sep
for an overnight run of V1 → V3 → V4 → V5 → V6, one pull request per batch (#230).** Its
prompt is `docs/group-v-overnight.md`. `main`'s red (`urllib3`) was fixed and this plan merged
the same evening, before the run ([#4](https://github.com/CraigR973/mcu-app/pull/4)). V7 onwards
wait as the table says.

**Model tiers.** This section names models by the tiers this ledger already uses: **top tier**
is the two models on Group U's row in "Batch groups" (Claude Code's and Codex's), **mid tier**
the two on Batch 21's row. Only the models are taken from those rows; each batch sets its own
effort, written as each tool spells it: Claude Code `medium`, `high`, `xhigh`, `max`; Codex
Medium, High, Extra High, Max.

**Two merges, Craig's choice (#229):** V2 is merged into V1, and V10 into V9, as U5 was into U3.
V2 and V10 are retired as batch names; their criteria are carried in V1 and V9 below.

**This table is now the whole remaining sequence**, in six sittings plus 21. A sitting runs
its batches back to back, and each batch keeps its own gate and close-out. Group U's open
batches keep their gates unchanged.

| Sitting | Batches, in order | Gate | Claude Code | Codex |
|---|---|---|---|---|
| 1 | V1 top bar, tints, back arrows, Loans → V3 movie night → V4 Craig's house → V5 Highlights | **Go given 30 Sep** for the overnight run, with V6 after it (#230); the production host allowed first (`OWNER-ACTIONS.md` 25) | top tier · high (from V4) | top tier · High |
| 2 | ~~V6 bid trial~~ → **Craig ran it and picked neither (1 Oct, #237)** → ~~V7 value from bids~~ (shelved) → ~~V8 Deals "usual" price~~ (shipped 2 Oct, `37e7c0a`) | **Done** | top tier · xhigh (from V6, V7) | top tier · Extra High |
| 3 | ~~V9 reviews: links, lines and scores~~ | **Shipped 3 Oct (`d1c3bf7`, [#30](https://github.com/CraigR973/mcu-app/pull/30))**, on Craig's Mac; AVForums links only and owned films followed to the reviewed edition, at his word (#241) | top tier · max | top tier · Max |
| 4 | ~~20b shops that answer 429~~ (first half `548160f`, 1 Oct) → ~~20b's second half~~ (`abc17d6`, 2 Oct) → 22c every page of a sale | **20b done; 22c parked:** the 3 Oct read-back showed a minute's wait gets 2 of 27 past the limit, and on 4 Oct Craig left the fixed outbound address for now (`OWNER-ACTIONS.md` 28, #247) | top tier · high | top tier · High |
| — | 21 price history charts | Starts itself once 3 wants have two shops' prices on two days (Group U); **2 of 3 on 4 Oct**, the third waiting on a want Zavvi and Arrow both sell, since 28 is left for now (#247) | mid tier · medium | mid tier · Medium |
| 5 | ~~T8b Connect eBay~~ | **Shipped 4 Oct (`2995b26`, [#33](https://github.com/CraigR973/mcu-app/pull/33))** at Craig's go and OK; the first live sign-in is his (`OWNER-ACTIONS.md` 29) | top tier · max | top tier · Max |
| 6 | 38 the end-to-end suite | Last, after every V batch and Group W (#249) | mid tier · high | mid tier · High |
| — | 33 → 34 Email | Parked (`OWNER-ACTIONS.md` 7) | top tier · max | top tier · Max |

**Each batch on its own** (what a batch needs if it is run outside its sitting):

| Batch | Covers | Size | Claude Code | Codex |
|---|---|---|---|---|
| ~~V1~~ | ~~Snags 7, 5 and 3: the top bar's background and the tints, back arrows, Loans always shown~~ | ~~🟡~~ | ~~mid tier · high~~ | **Shipped 30 Sep** (`13791c2`, [#6](https://github.com/CraigR973/mcu-app/pull/6)). |
| ~~V3~~ | ~~Snag 4: movie night on one screen~~ | ~~🟡~~ | ~~mid tier · high~~ | **Shipped 1 Oct** (`0b29e58`, [#8](https://github.com/CraigR973/mcu-app/pull/8)). |
| ~~V4~~ | ~~Snag 6: Craig's house~~ | ~~🟡~~ | ~~top tier · high~~ | **Shipped 1 Oct** (`f7a66f8`, [#10](https://github.com/CraigR973/mcu-app/pull/10)). |
| ~~V5~~ | ~~Snag 9: Highlights on Home~~ | ~~🟡~~ | ~~mid tier · high~~ | **Shipped 1 Oct** (`f1b497c`, [#12](https://github.com/CraigR973/mcu-app/pull/12)). |
| ~~V6~~ | ~~Snag 2, step one: the bid trial~~ | ~~🟡~~ | ~~top tier · xhigh~~ | **Shipped 1 Oct** (`153d45b`, [#14](https://github.com/CraigR973/mcu-app/pull/14)). Craig ran the trial and picked neither (#237). |
| ~~V7~~ | ~~Snag 2: value from live bids~~ **shelved 1 Oct, #237** | 🔴 | top tier · xhigh | top tier · Extra High |
| ~~V8~~ | ~~Snag 1: the Deals "usual" price~~ **shipped 2 Oct (`37e7c0a`)** | 🟡 | top tier · high | top tier · High |
| ~~V9~~ | ~~Snag 8, and V5's fourth row: reviews~~ **shipped 3 Oct (`d1c3bf7`)** | 🔴 | top tier · max | top tier · Max |

*Why those efforts.* V4 writes a migration against a live table's CHECK, and migrations are
where this repo's green local gates have hidden faults (gotchas 15 and 18). V6 and V7 change
what the collection's value means for 1,457 discs and spend live eBay calls. V9 opens a new
scraping surface under a widened risk acceptance (#110, #228), the kind of work Group F's
scrapers did at `max`. The rest is interface work with clear criteria.

**Craig's steps, inside the batches** (#229), not before them:

- **Sitting 2:** once V6 is live, the sitting stops and asks Craig to tap "Try bid prices" on
  Home, then to choose a blend or bids only from its report. It carries on to V7 with his pick.
- **Sitting 3:** V9 starts by asking Craig to allow blu-ray.com and avforums.com in the
  environment's network settings (the 30 Sep session could reach neither). It asks him to
  raise Brave's monthly limit only if the month's credit has run out when it gets there.
- **Sitting 1:** the two-phone match check for V3 is still Craig's, as T4's was.

**Running a sitting from a cloud session** (checked 30 Sep, #230):

- **Each batch lands through a pull request.** Its own `feat/` (or `fix/`) branch from `main`,
  a pull request, CI green, then the session merges it with a merge commit, verifies
  production, and lands the close-out's docs through a second pull request. Craig said yes on
  30 Sep. CI runs on pushes to `main`, `feat/**`, `fix/**` and `chore/**`, and on pull
  requests.
- **The whole gate runs in the container.** `/usr/bin/python3.12 -m venv apps/api/.venv`, then
  `pip install --require-hashes -r apps/api/requirements-dev.lock`; `pnpm install
  --frozen-lockfile` on the container's Node 22. A throwaway local Postgres 16
  (`/usr/lib/postgresql/16/bin`, run as the `postgres` user) takes the API suite from 583
  skipped to none: 1,634 passed on 30 Sep. CI's Postgres 17 stays the authority.
- **The close-out's health check needs `api-production-a8fe.up.railway.app`**, which the
  30 Sep session's network policy refused. Craig allows it before a run
  (`OWNER-ACTIONS.md` 25); without it a run stops before its first merge.

**Why this order.** Sitting 1 needs nothing from anyone and is what Craig sees every day; V1
comes first because it fixes a fault visible on every page, and V1's back arrows change the
same top bar. Sitting 2's trial is quick to build, so the pick can be made early. V8 averages
V7's eBay figure, so it follows V7 rather than being built twice. *(V7 was shelved on 1 Oct,
#237, so V8 averages today's eBay figure, the asking prices.)* Sitting 3 waits on nothing,
but its first step is Craig's. Group U's 20b and 22c keep their gate and slot in when it
clears. 38 moves from after T8b to the very end, so it pins the flows sittings 1 and 2 change.

### ~~V1 — Top bar, tints, back arrows and Loans~~ 🟡 **shipped 2026-09-30 (`13791c2`, [#6](https://github.com/CraigR973/mcu-app/pull/6))**
**Acceptance: all met.** The five steps (12, 14, 88, 94, 96) are in the theme and all 20
classes in the built stylesheet; `theme/opacity-steps.test.ts` fails on any step the theme
lacks, naming file and line, and with the theme change reverted it lists exactly the 20. On a
phone only the four bottom tabs and You are top-level; every other page has the arrow, which
falls back to You for a page You lists and to the parent otherwise. The film page's Back
returns to where it was opened from (the Archive with no history) and hides below 1024 px.
Loans is always listed, for both; the navigation test moved from eight to nine. Browser check
at 375 and 1280 px, light and dark, against the real API on a throwaway local Postgres (#231).
Local gate and CI green first time (1,634 API tests, web 428, shared 114). **Nothing is left
open.** The bars are 94% and 96% opaque as the redesign asked, so a faint shadow of the page
shows through the bottom bar in the light theme; fully solid is a one-class change if Craig
wants it.

**Covers snags 7, 5 and 3. Carries what was V2 (#229).** Mid tier · high / mid tier · High.
Sitting 1, first. **The top bar has had no background since 10 Sep (`9afc173`):**
`bg-background/94` names an opacity step Tailwind 3 does not have, so the class is never built,
and only the blur is left. 20 classes in 10 files share the fault: the bottom tab bar (`/96`),
every tinted badge and notice (`/12`), the format badges (`/14`) and the filled buttons' hover
(`/88`). The back arrows change the same top bar, which is why V2 joined it.

**Acceptance:**
- The missing steps (12, 14, 88, 94, 96) are added to the Tailwind theme, so all 20 classes
  are built as written. Proved by the built stylesheet containing them.
- A test fails when any class in `apps/web/src` names an opacity step the theme lacks, so a
  dropped class cannot recur silently.
- On a phone the top-level pages are the four bottom-tab pages (Home, Archive, Add, Movie
  night) and You. Every other page shows the top bar's back arrow. It goes back through
  history; with none (a notification, a link) it goes to You for a page listed there, and to
  the page's parent otherwise.
- The film page's back button returns to where the person came from, and to the Archive when
  there is no history. Below 1024 px it is hidden, since the top bar's arrow does that job.
- **Loans is always listed, for Mark and Craig** (#228), in the sidebar and on the You page.
  Box sets, Collections and Deals keep hiding while empty (#154). The navigation test's count
  moves, with the reason beside it. Lending and "Mark returned" stay admin-only.
- Browser check at 375 px, light and dark: the top and bottom bars are opaque with content
  scrolled under them; the Deals discount badge, a movie-night vote chip and a format badge
  show their tint; Wanted, Deals and Settings opened from You show the arrow and return to You;
  a film opened from Deals returns to Deals, at 375 px and at 1280 px.
- Gate green.

### ~~V2 — Back arrows, and Loans always shown~~ **merged into V1 at Craig's word, 30 Sep (#229)**
Its criteria are V1's now. The name is retired, as U5's was.

### ~~V3 — Movie night on one screen~~ 🟡 **shipped 2026-09-30 (`0b29e58`, [#8](https://github.com/CraigR973/mcu-app/pull/8))**
**Acceptance: all met but the two-phone check, which is Craig's** (`OWNER-ACTIONS.md` 16b, as
T4's was). A night is the shortlist alone: each film has one Add / Added control, and Added takes
the vote back as a vote of `false` (#232). The deck, its gestures, its arrow keys and its "N of
M" count are gone; "Start swiping" is "Start movie night". Tapping a film opens its synopsis,
runtime, genres, cast, who else in the night has seen it and when, where it streams, and a link
to its page, in the row. The API's vote and match logic is unchanged; the one server string that
still said swipe, the push that sends a night, now names the shortlist. **Tests removed, and
why:** "says 'Skip' and 'Add' in the deck" (the deck and Skip are gone), "leaves arrow keys with
an editable field and votes only from the deck" (the arrow keys went with the deck), and "opens
on the shortlist, with your own vote on each film" (rewritten for the list); nine list tests,
one page test and two API tests replace them. Browser check at 375 and 1280 px on the rig (#231),
with a two-person match across two browser contexts: announced to both, 2 pushes queued, and not
announced again after a take-back and re-add. Local gate and CI green first time (1,636 API
tests, web 435).

**Covers snag 4.** Mid tier · high / mid tier · High. Sitting 1, second. Craig chose the list
over the swipe deck (#228), which retires Phase 8.4's "swipe-like UI" and #207's arrow-key rule.

**Acceptance:**
- A night is one screen, the shortlist. Each film has one Add / Added control; tapping Added
  takes the vote back. The swipe deck, its gestures, its arrow keys and its "N of M" count are
  removed, and "Start swiping" is renamed where it starts a night.
- Tapping a film opens its details in the row: synopsis, runtime, genres, cast, who else has
  seen it and when, where it streams, and a link to its page.
- A match is still everyone adding the same film, announced once, with its push. The other
  person's votes stay hidden (#157). The API does not change: `record_vote` already replaces
  a vote.
- The deck's tests are replaced by tests of voting on the list, and the close-out names each
  test removed and why: a feature removed, not a test weakened.
- Browser check at 375 px and 1280 px. The two-phone match check is Craig's, as T4's was.
- Gate green.

### ~~V4 — Craig's house~~ 🟡 **shipped 2026-09-30 (`f7a66f8`, [#10](https://github.com/CraigR973/mcu-app/pull/10))**
**Acceptance: all met.** "Craig's house" is in `SECTIONS` (no shelves), in the parser (with the
apostrophe, without it, or an iPhone's curly one), and in `ck_collection_items_section` through
migration 042, which doubles the apostrophe where 007's pasting would have ended the SQL string;
it writes no rows, and its downgrade clears `section` on those rows before narrowing the CHECK
and leaves `location` alone. `test_craigs_house.py` proves the clause, the constraint Postgres
holds, and a real downgrade and upgrade with a disc there, inside a rolled-back transaction: the
round trip CI's empty schema cannot make (#233). The copy form offers every section through the
facets' new `allSections`; the Archive's filter still lists only places that hold a disc.
Browser check at 375 px on the rig: Local Hero moved to Craig's house, then found alone by the
section filter. Also: the assistant's browse tool names every section (it had missed the
cabinets since Batch 6). Local gate and CI green first time (1,655 API tests, web 439).
**Nothing is left open.** No disc is in Craig's house yet: the first move is Craig's.

**Covers snag 6.** Top tier · high / top tier · High. Sitting 1, third. "Craig's house is
fine" (#228): that name, one place with no shelves, counted like any other disc.

**Acceptance:**
- "Craig's house" is a section: in `SECTIONS`, in the location parser (typing "Craig's house"
  or "Craigs house" lands there), and in the `ck_collection_items_section` CHECK through a
  reversible migration. The apostrophe is escaped in the SQL, with a test: migration 007's
  `_check_clause` pastes names inside quotes and would break on it.
- The copy form's Section picker offers every section, including one with no discs yet. The
  Archive's section filter still lists only sections that hold a disc.
- The migration writes no rows. Its downgrade clears `section` on rows using the new name
  before narrowing the CHECK, and leaves `location` alone, as 007's does.
- Browser check at 375 px: a disc moved to Craig's house, then found by the section filter.
- Gate green.

### ~~V5 — Highlights on Home~~ 🟡 **shipped 2026-10-01 (`f1b497c`, [#12](https://github.com/CraigR973/mcu-app/pull/12))**
**Acceptance: met; the open check closed on 1 Oct.** The four statements, captured from
`highlights()` as #234 did, ran under `EXPLAIN (ANALYZE, BUFFERS)` on production's own rows
through `live_sql`, four times each: medians **3.5, 0.8, 2.9 and 10.3 ms** (planning 1.7, 0.2,
0.7 and 2.9 ms more), against the scratch run's 3.1, 0.8, 1.9 and 8.4. **The same shapes:**
sequential scans at ~2,000 rows, index scans on the joins, every page a shared-buffer hit.
Most rewatched's extra millisecond is mostly its sequential scan of production's `movies`,
13 MB for 1,888 rows (1.4 ms); most valuable joins 1,303 priced discs to `movies` twice by
index, against a planner estimate of 7. About 23 ms of database time for the endpoint, so
still no cache (§17 row 33).

**As shipped:** Home has a Highlights panel after "Worth a
rewatch": up to 12 posters a row, each opening its film, from one request,
`GET /api/v1/highlights`. **Top rated** is films on the shelf (`owned_copy()`) at 4½ or 5 stars
by each person's highest rating, each poster naming whose; the row says "Rated 4½ or 5 stars by
Craig. Mark has not rated any films.", built from who has rated anything, so it stays true when
Mark starts. **Most rewatched** counts viewings in both diaries, twice or more, and says whose
("Craig 3 · Mark 1"). **Most valuable discs** are owned physical discs at their stored
film-and-format value, through the `owned_valued_discs()` the collection's total now shares,
with the basis, listings and date. A row with nothing in it is not shown, nor the panel when all
three are empty. **The query plans were read at production's counts, not on its rows:**
`EXPLAIN (ANALYZE, BUFFERS)` on the endpoint's own SQL against a scratch Postgres seeded to
`STATUS.md`'s figures gave 3.1, 0.8, 1.9 and 8.4 ms, the endpoint 22 ms median (#234). Browser
check at 375 px, light and dark, on the rig. Local gate and CI green first time (1,662 API
tests, web 448, shared 117). ~~Open: the same plans against production's own rows~~ — read on
1 Oct, above. "Best reviewed" stays V9's.

**Covers snag 9.** Mid tier · high / mid tier · High. Sitting 1, last. "A mix of all" (#228).

**Acceptance:**
- Home gains a Highlights panel of short poster rows, each film opening its page:
  - **Top rated:** films on the shelf rated 4½ or 5 stars, with whose rating it is. Craig rates
    on Letterboxd and Mark does not (#159), so the row says so rather than implying both.
  - **Most rewatched**, across both diaries.
  - **Most valuable discs**, at their stored value, with its basis.
  - **Best reviewed** is V9's to add, once review scores exist.
- A row with nothing in it is not shown.
- One request for the panel, its query plan read against the real row counts.
- Browser check at 375 px.
- Gate green.

### ~~V6 — Trial: pricing from live bids~~ 🟡 **shipped 2026-10-01 (`153d45b`, [#14](https://github.com/CraigR973/mcu-app/pull/14))**
**Acceptance: met; the run and the pick are Craig's.** Home has an admin-only "Try bid prices"
after "What it's worth": up to 100 priced, owned films and formats, a third each on 4K, Blu-ray
and DVD, one search each with `buyingOptions:{FIXED_PRICE|AUCTION}`. It claims a
`valuation_runs` row (trigger `trial`, migration 043), so its calls come out of the day's 750
and it never overlaps a valuation run; **it saves no prices** (a test snapshots
`disc_valuations`). An auction counts only with a bid and past the valuation's own matcher
(`ebay/bids.py` makes the current bid the listing's price); three make a bid price. The report
answers each question below, by format and overall, compares bids with the asking price from
the same search, and is kept on the run row (`valuation_runs.report`) and served by
`GET /collection/value/bid-trial` (#235). **No live eBay request was made:** the tests and the
375 px rig check used payloads built from the captured Blade Runner 2049 search, its one
auction edited to carry bids. Local gate and CI green first time (1,683 API tests, web 458,
shared 119). **Open, Craig's:** tap "Try bid prices" (about 100 of the day's 750 lookups), read
the report, and pick a blend or bids only, which starts V7 (`OWNER-ACTIONS.md` 26).

**Covers snag 2, first step.** Top tier · xhigh / top tier · Extra High. Sitting 2, first.
"Lets trial first" (#228). Sold prices stay out of reach, signed in or not (#16, #126, #228).
**The sitting stops here** once V6 is live: Craig taps "Try bid prices" on Home and picks a
blend or bids only from its report (#229).

**Acceptance:**
- An admin-only "Try bid prices" on Home searches eBay once per film and format for a sample
  of up to 100 priced films across 4K, Blu-ray and DVD, asking for Buy It Now and auctions
  together (`buyingOptions:{FIXED_PRICE|AUCTION}`). Its calls count against the day's
  valuation share (#209). **It saves no prices.**
- An auction counts only with at least one bid, and passes the same matcher: standard edition,
  the right film and format, a UK seller.
- The report says, by format: how many films had three or more auctions with bids; for those,
  the bid median against the asking median; how many of those auctions end within 24 hours;
  whether sharing the 200 results with auctions cost Buy It Now listings; and what the sampled
  discs total on each basis.
- The report is kept where a later session can read it, not only shown once.
- Gate green. The run is Craig's, and his pick of blend or bids only follows it.

### ~~V7 — Value from live bids~~ 🔴 **shelved 2026-10-01 at Craig's word ("1) neither", #237)**
**Shelved:** V6's trial (below) found no film with a bid price, so a blend would equal
today's asking prices and bids only would value nothing. Values stay on asking prices. The
criteria stay below, unbuilt, in case bids are ever thick enough to be worth a second look.

**Covers snag 2.** Top tier · xhigh / top tier · Extra High. Sitting 2, after Craig's pick.
Written for a blend; a pick of bids only changes the second point.

**V6's trial, run by Craig on 1 Oct at 14:14 UTC** (read with `live_sql` from
`valuation_runs.report`, run `6edadb88`). eBay answered all 100 searches. **No film has a bid
price:** 12 films had any matching auction with a bid, the most on one film was 2 (The Da
Vinci Code, 4K), and a price needs 3.

| | 4K | Blu-ray | DVD | All |
|---|---|---|---|---|
| Films searched | 34 | 33 | 33 | 100 |
| With a bid price | 0 | 0 | 0 | 0 |
| Matching auctions with a bid | 10 | 3 | 0 | 13 |
| … ending within 24 hours | 0 | 1 | 0 | 1 |
| Matching auctions, no bid | 8 | 31 | 71 | 110 |
| Auctions the matcher turned away | 47 | 86 | 65 | 198 |
| Searches cut at 200 | 5 | 8 | 13 | 26 |
| Places auction-only listings took in them | 29 | 81 | 88 | 198 |
| Films that lost their asking price | 0 | 0 | 0 | 0 |
| Stored (asking, last run) | £1,054.73 | £527.19 | £285.40 | £1,867.32 |
| Today's asking | £1,057.60 | £546.12 | £299.62 | £1,903.34 |
| Bids only | £0, 0 discs | £0 | £0 | £0 |
| Blend | all asking | all asking | all asking | £1,903.34 |

**Bids against asking** cannot be compared: no film has both. **What it means for the pick:**
today a blend values every disc exactly as asking prices do, and bids only values none.
Sharing the 200 places cost no film its asking price.

**Acceptance:**
- The valuation's one search per film and format reads Buy It Now and auctions together.
  Auctions count only with a bid, and only within the time-to-end window V6's report supports.
- A disc is valued on current bids when three or more auctions with bids stand behind it, and
  on asking prices otherwise. Each stored value records its basis and sample size; the
  migration is reversible.
- Home shows the total split by basis ("£X from bids on N discs, £Y from asking prices on M
  discs"), and each disc's value says which.
- The Deals "usual" figure (`ebay_price_refs`) follows the same rule, so the two cannot
  disagree.
- Every disc is re-priced on the new basis within two of the fortnightly mornings, at 750
  calls a day (#223), or sooner from Home's Update values.
- Gate green.

### ~~V8 — The Deals "usual" price~~ 🟡 **shipped 2026-10-02 (`37e7c0a`, [#22](https://github.com/CraigR973/mcu-app/pull/22))**
**Acceptance: met.** An eBay find's "usually" is the average of eBay's figure (asking
prices) and each watched shop's latest price for the film on the format from the nightly
check's last seven days, like for like: the same format, read off the listing priced, and
a standard edition by the eBay matcher's own rule (#239). eBay's figure alone where no shop
has one, which is most finds. The scan judges the 70% rule against that figure and keeps
its parts in `deals.usual_sources` (migration 044, applied in production). The card reads
"£4.75 with postage · usually £18.00" with "eBay £16.00 before postage · Zavvi £20.00"
beneath; a find stored before V8 reads as eBay alone. "Sold on eBay" on the eBay card and
"Sold listings on eBay" under each disc's stored value on the film page open eBay's sold
listings in a new tab, searched with the same words as the asking prices. Browser check at
375 px, light and dark, against the real API on the throwaway test database (#169). Local
gate and CI green first time (1,724 API tests, warnings 177; web 463, shared 123).
Production reported the merge SHA at 03:36 UTC with `db: ok`. The like-for-like rule (#239)
kept at Craig's word, 2 Oct ("yes keep").

**Covers snag 1.** Top tier · high / top tier · High. Sitting 2, last. **V7 is shelved (#237),
so eBay's figure is today's: the asking-price median in `ebay_price_refs`.**

**Acceptance:**
- An eBay find's "usually" is the average of eBay's figure for the film and format (asking
  prices, V7 being shelved) and
  the latest price from each watched shop that stocks it, from the nightly check within the
  last 7 days. With no shop price, eBay's figure alone. Sold prices are not part of it (#228).
- The card says what the figure is: "£P with postage · usually £U", and beneath it where £U
  comes from ("eBay £A before postage · Zavvi £B").
- The 70% rule (`DEAL_RATIO`) compares with the new figure.
- The eBay deal card and the film page's value each link to eBay's own sold listings for the
  film and format. They open in the person's browser, where eBay asks for a sign-in.
- Shop prices exist only for Wanted films, because the nightly check reads only the Wanted
  list. Asking the shops about every eBay find is left out: it multiplies requests to shops
  already answering 429 (20b).
- Gate green.

### ~~V9 — Reviews: links, lines and scores~~ 🔴 — **shipped 2026-10-03 (`d1c3bf7`, [#30](https://github.com/CraigR973/mcu-app/pull/30))**
**As shipped, live 22:47 UTC on 3 Oct with migration 046:** `film_reviews` holds each
site's review of a film and format (its page, Brave's title and line, and for Blu-ray.com
the review's scores under its own headings with when they were read); `review_runs` counts
every Brave search into the month's total (#202). Adding a want searches both sites once
the response has gone; the nightly `cron-specs` job, after the spec batch, searches the
wants still without a review, seeds a row for each owned film and format from its spec
page, and reads up to 150 Blu-ray.com pages five seconds apart, following a page's link to
the edition that carries the review (#241). AVForums is links only, and the app says why.
Wanted items and the film page show "Reviews: Blu-ray.com · AVForums" with Brave's line and
the scores once read; Home's Highlights has its fourth row, "Best reviewed": owned films by
Blu-ray.com's Overall, for a format on the shelf. Browser check at 375 px, light and dark
(#169's method); it found Brave's line unclamped, fixed before the merge. **First nightly
run, 4 Oct 02:01–02:16 UTC, read back at 02:40:** finished, no halt; 20 Brave searches
found 16 reviews (Blu-ray.com 10 of 10 wants, AVForums 6), and 150 Blu-ray.com requests
scored 81 reviews (8 wanted films', 73 owned), with 3 showing none and 1 another year's
film (Dead Man's Shoes, catalogued as the 1940 film). 651 owned films and formats wait,
about five more nights. **Open:** AVForums' scores (forbidden; Craig chose links only) and
AVForums for owned films (a higher Brave budget, Craig's call).

**Runs on Craig's Mac, at his word on 2 Oct** (`docs/next-mac-session.md`, after 20b's second
half): the Mac reaches blu-ray.com and avforums.com, so the network step below is not needed.

**Covers snag 8 (all three options) and V5's fourth row. Carries what was V10 (#229).** Top
tier · max / top tier · Max. Sitting 3, alone. It opens a new scraping surface under #110 as
widened by #228, which is why it runs at Group F's effort.

**Before any code, 3 Oct 00:00–00:20 UTC, on the Mac (#241).** Two Brave searches for Dog
Soldiers (4K) and two Blu-ray.com pages, one request each, saved as fixtures; AVForums'
`robots.txt` (one request) and its terms (read in a browser after the app's client got a
`403`).
- **AVForums forbids automated access.** Its terms, §3.6: "You may not access these Services
  through automated or programmatic means (such as through a content scraper) without prior
  permission from us"; its `robots.txt` says the same of scraping; and it answers the app's
  client with Cloudflare's "Just a moment…" challenge, an access control #110 forbids
  evading. **Links only, at Craig's word ("Links only"), and the app says why.** Brave
  finds its reviews directly: "Dog Soldiers 4K Blu-ray Review | AVForums" at
  `/reviews/<slug>.<id>/`, its line a quote from the review.
- **Blu-ray.com's review lives on one edition's page, and Brave cannot say which.** Brave
  returns release pages, every one with the same boilerplate line. The UK 4K release's page
  (315545) has no review: every score `0.0`, and "No review exists for this particular
  release" above links to the editions that have one. The US 4K page (314666), Brave's first
  hit, carries it: "Blu-ray review" scores Movie 3.5, Video 4K 4.0, Video 2K 4.5, Audio 3.5,
  Extras 5.0, Overall 4.0, out of 5, beside a members' rating that is never read.
- **So "for owned films … if the capture shows the review lives there" is false for the
  page found for specs**, which is the UK release. At Craig's word ("Yes, follow the link"),
  owned films follow that page's link to the reviewed edition of the same format: up to two
  paced requests per film and format, about 1,060 in all, 150 a night, no searches. Wanted
  films do the same from the page Brave proposes.

**Acceptance:**
- **Craig's steps come first, inside the batch (#229).** The session asks Craig to allow
  blu-ray.com and avforums.com in the environment's network settings (the 30 Sep session could
  reach neither). It asks him to raise Brave's monthly limit only if the month's credit has run
  out when it gets there.
- **Before any code:** a Blu-ray.com review page and an AVForums review page are captured as
  real fixtures, and AVForums' terms and robots.txt are read. If AVForums forbids automated
  access, it stays links-only and the app says so; its scores would then need another decision.
- **Finding:** when a film is added to Wanted, and once for those already there, Brave is
  searched for its review on Blu-ray.com and on AVForums. A result is kept only if it is that
  site's review of that film, and of that format on Blu-ray.com. Finding a review sends no
  request to either site. Searches count towards the month's Brave total (#202) under a cap of
  their own, and a failed search leaves the want as it was, to try again.
- **Showing:** each Wanted item and film page shows "Reviews: Blu-ray.com · AVForums" as links,
  with Brave's one-line description of each and, once read, the review's scores.
- **Scores:** Blu-ray.com's out of 5 and AVForums' out of 10, each under the site's own
  headings, read once per review and stored with the page address and the time.
- **#110's other bounds hold unchanged:** exact page addresses only, no search routes,
  sequential and paced, a 403 or 429 halts the integration, and every stored row names its
  source so it can be removed.
- **For owned films,** Blu-ray.com's scores come from the release pages already found for
  specs, if the capture shows the review lives there, paced like the spec batch and needing no
  searches. AVForums' for owned films only if Craig raises Brave's budget.
- V5's Highlights gains its "Best reviewed" row.
- Gate green.

### ~~V10 — Review scores~~ **merged into V9 at Craig's word, 30 Sep (#229)**
Its criteria are V9's now. The name is retired.

## Group W — the 5 Oct snags, planned 5 Oct

**Planned 2026-10-05 from Craig's seven snags of that day**, reconciled against the code in
`docs/owner-snags-2026-10-05.md`, with his answers the same day (#249). **Criteria authored
2026-10-05**, so `DECISIONS.md` #54 does not apply. **Go given 5 Oct for W1 → W2 → W3, a pull
request per batch**, run on Craig's Mac. Model tiers are Group V's: top tier is the two models
on Group U's row in "Batch groups", mid tier the two on Batch 21's row.

| Sitting | Batches, in order | Gate | Claude Code | Codex |
|---|---|---|---|---|
| 1 | ~~W1 search and top bar~~ (`9dd6805`) → ~~W2 Home~~ (`0a87625`) → ~~W3 lend and borrow~~ (`3ad71eb`) | **Go given 5 Oct** (#249) | top tier · high (from W3) | top tier · High |

**Each batch on its own:**

| Batch | Covers | Size | Claude Code | Codex |
|---|---|---|---|---|
| ~~W1~~ | ~~Snags 1 and 5: the search keyboard, the top bar~~ | ~~🟢~~ | ~~mid tier · high~~ | **Shipped 5 Oct** (`9dd6805`, PR 38) |
| ~~W2~~ | ~~Snags 3, 4, 6 and 7: Home as rows, the collection first~~ | ~~🟡~~ | ~~mid tier · high~~ | **Shipped 5 Oct** (`0a87625`, PR 39) |
| ~~W3~~ | ~~Snag 2: lend and borrow, from Loans with the scanner~~ | ~~🟡~~ | ~~top tier · high~~ | **Shipped 5 Oct** (`3ad71eb`, PR 42) |

*Why those efforts.* W3 writes a migration (one nullable column on `loans`, which held 0 rows
on 5 Oct), widens who may write loans, and changes the reminder job; V4 ran its migration at
top tier · high. W1 and W2 are interface work with clear criteria.

**How each lands, on Craig's Mac:** its own `feat/` branch from `main`, a pull request, CI
green, then a merge commit; production `/api/v1/health` must report the merge SHA and
`/health/ready` `db: ok`; the close-out's docs land through a second pull request (#230's
method). **Browser checks use #169's method:** the DEV-only auth bypass and a scratch stub of
the API, both kept out of the tree, since the Mac has no local Postgres. **The iPhone is
Craig's:** W1's keyboard and top bar go into `OWNER-ACTIONS.md` when W1 ships.

### ~~W1 — The search keyboard and the top bar~~ 🟢 **shipped 2026-10-05 (`9dd6805`, [#38](https://github.com/CraigR973/mcu-app/pull/38))**
**Acceptance: met; the iPhone checks are Craig's (`OWNER-ACTIONS.md` 30).** Search's sheet is
built and its box focused inside the tap (`flushSync`); a test listening on `window` at the
end of the same click finds the box focused, and failed against the old code. The top bar
takes the bottom bar's surface and shadow, its back arrow and assistant icon at full
strength: at 375 px dark `33,28,23` against the page's `18,15,13`, light `254,253,251`
against `246,244,238`. 1,280 px checked in both themes. Browser check by #169's method with
the stub's data read from production, read-only (#250). Local gate green (API 1,188 passed,
644 skipped without Postgres; web 502, shared 131); CI green first time; production reported
the merge SHA at 15:08 UTC with `db: ok`, 25 minutes after the merge: Railway's builds from GitHub were
queuing (its incident that afternoon). cron-scrape's deployment failed at Railway's image push in
the same incident; its previous one, with the same API code, stayed live, and the next merge
redeploys it. **Open:** the keyboard and the bar's look on an
iPhone, and Craig's screenshot if the bar still looks faded (the light theme's status bar).
**Follow-up, 5 Oct** ([#44](https://github.com/CraigR973/mcu-app/pull/44)): Craig, dark theme, "still faded when i hit search". The search
sheet covers the top bar while open and had kept the page's colour; it takes the bar's surface
now, measured `33,28,23` for both at 375 px.


**Covers snags 1 and 5.** Mid tier · high / mid tier · High. Sitting 1, first.

**Snag 1.** The bottom bar's Search builds its sheet after the tap and focuses the box one
animation frame later. iOS raises the keyboard only for a focus made while the tap is being
handled, so Craig's iPhone needs a second tap on the box.

**Snag 5.** V1's background is built, but the top bar sits above the page's scrolling region,
not over it, so it shows the page's own colour either way: 94% of the page's colour over the
page's colour is the page's colour. Measured at 375 px on 5 Oct in both themes. The bar reads
as part of the page, its back arrow and assistant icon in the muted colour, while the bottom
bar is a lighter panel with a shadow. Whether Craig's "faded" is that, or iOS drawing the clock
and battery in white over the light theme's cream bar (`black-translucent`), waits on his
screenshot (`docs/owner-snags-2026-10-05.md`, snag 5).

**Acceptance:**
- Tapping Search opens the sheet with its box focused **before the tap's handler returns**: a
  test clicks Search and finds the box focused without running an animation frame. The
  `mcu:focus-search` event stays the way in, as the `/` shortcut already uses it.
- The phone's top bar is a raised panel, distinct from the page in both themes: the bottom
  bar's surface (`popover`) and a shadow. Its back arrow and assistant icon are drawn at full
  strength. Measured at 375 px, light and dark: the bar's colour differs from the page's.
- At 1,280 px the top bar still sits correctly beside the sidebar (checked, not redesigned).
- `OWNER-ACTIONS.md` gains Craig's iPhone check: Search opens with the keyboard up, and the top
  bar no longer looks faded. If it still does, his screenshot settles the status-bar question.
- Browser check at 375 and 1,280 px, light and dark.
- Gate green.

### ~~W2 — Home: every section a row, the collection first~~ 🟡 **shipped 2026-10-05 (`0a87625`, [#39](https://github.com/CraigR973/mcu-app/pull/39))**
**Acceptance: met.** Home runs The collection (number cards, then chart cards) → Coming to disc →
Top rated → Most rewatched → Most valuable discs → Best reviewed → On this day → Worth a rewatch →
Completion → Pinned collections → Recent activity, every section but the last a row that scrolls
sideways (one `Shelf` component), each hidden while empty and showing its own error. Most watched,
Home's own Add a disc, and the bid trial with "Update values" are gone from Home; the last two
are Admin's **Collection value** (`/valuation`, admin-only), and Home keeps the total as the Worth
card. Completion's cards run fewest-missing first and "All 40" opens `/insights`, the full view
again. **Found and fixed on the way:** tapping a set on Home showed the whole list instead of that
set (Home swapped in a second copy of the list, which started with nothing open). Browser check at
375 and 1,280 px, light and dark, as Craig and as Mark, with every row filled from production's
data read read-only (#250) and then every row empty. Local gate green (API 1,188 passed, 644
skipped without Postgres; web 515, shared 131); CI green first time; production reported the merge
SHA at 16:41 UTC with `db: ok`. **Nothing is left open.**


**Covers snags 3, 4, 6 and 7.** Mid tier · high / mid tier · High. Sitting 1, second. Craig's
answers (#249): the collection first, and the bid trial to Admin with "Update values".

**Today (5 Oct):** eleven sections, top to bottom: Add a disc, Coming to disc, On this day,
Worth a rewatch, Highlights (four poster rows), What it's worth, the bid trial (Craig only), The
collection (tiles, charts and Most watched), Completion (all 40 sets), Recent activity (20) and
Pinned collections. Only Highlights' rows scroll sideways. Most watched repeats Most rewatched:
8 of its 10 films were in both on 5 Oct.

**Acceptance:**
- Home's order: **The collection** (number cards for films, discs, worth, watched and
  identified, then chart cards for formats, where they live, genres, decades, and spend over
  time when it has data) → Coming to disc → Top rated → Most rewatched → Most valuable discs →
  Best reviewed → On this day → Worth a rewatch → Completion → Pinned collections → Recent
  activity. **This replaces T5's "Home opens with the next few disc releases".**
- Every section but Recent activity is a titled row that scrolls sideways and snaps, as
  Highlights' rows do. Recent activity stays a short list at the foot.
- Each row still hides while it has nothing in it (#154), and an error still shows its own
  panel.
- Coming to disc's cards are posters with the date and the format; a film on the shelf opens
  its page; "All releases" stays.
- Completion's cards run closest to complete first, and a link carrying the count opens
  today's full view, filters included.
- **Most watched is gone from Home**, with its "Not shown yet" line. The stats API is
  unchanged, so an older web build still parses it.
- **Home has no "Add a disc" at any width.** The bottom bar keeps its Add below 1,024 px and the
  top bar its button from 1,024 px.
- **The bid trial and "Update values" leave Home** for an admin-only Admin tool, "Collection
  value", which carries both, the trial's report as today. Home's worth card shows the total to
  both people and hides from a viewer until there is one, as today. #237's "the trial stays on
  Home" is superseded; the trial can still be run again.
- Browser check at 375 and 1,280 px, light and dark, with every row filled and with none.
- Gate green.

### ~~W3 — Lend and borrow, from Loans with the scanner~~ 🟡 **shipped 2026-10-05 (`3ad71eb`, [#42](https://github.com/CraigR973/mcu-app/pull/42))**
**Acceptance: met; a live camera scan and the first real loans are Craig's (`OWNER-ACTIONS.md`
30).** Either person lends, borrows and marks returned, in the API and on screen. Migration 048
adds `loans.borrower_profile_id` (nullable, on delete set null), and a borrow names the person
by it, the name read from the profile; exactly one way of naming a borrower, an unknown profile
refused. Overdue reminders go to both people, the borrower in their own words. Loans' "Lend or
borrow" finds the disc by a search of your own films or a barcode (camera or typed) that
resolves to a film, then lists its discs; choosing the film remembers the code, and nothing
writes a barcode onto a disc. "Mark returned" became "Returned"; loan dates read "5 Oct
2026". Browser check at 375 and 1,280 px, light and dark, as Mark and as Craig, with a film's
real data read read-only (#250). Local gate green (API 1,188 passed, 650 skipped without
Postgres; web 524, shared 131); **CI ran the six new database tests for the first time, green**,
and reversed migration 048; production reported the merge SHA at 16:53 UTC with `db: ok`.


**Covers snag 2.** Top tier · high / top tier · High. Sitting 1, last. Craig's answer (#249):
both lend and borrow.

**Today (5 Oct):** a loan is one disc with a free-text borrower. Lending and "Mark returned" are
admin-only in the API and on screen; Mark reads Loans and nothing more; there is no borrow, and
Loans cannot start a loan. Overdue reminders go to the admin only. **0 loans have ever been
recorded.** The scanner lives on Add a disc. **0 of 1,880 owned discs store a barcode** and 1
code is remembered, so a disc's first scan resolves through eBay (one of the shared 5,000 calls
a day, at most 60 an hour a person) to a film.

**Acceptance:**
- **Both people lend, borrow and mark returned.** `POST /loans` and `PUT /loans/{id}/return`
  accept either signed-in person, and tests prove a viewer can do both. The API moves with the
  screens, as #155 did.
- **Borrow records the borrower as the person.** Migration 048 adds
  `loans.borrower_profile_id`, nullable, a foreign key to `profiles`; `borrower_name` keeps the
  name as text. A loan to anyone else leaves it null. Upgrade and downgrade are proved in CI;
  `mcu_readonly`'s table-level grant already covers a new column.
- `LoanResponse` gains `borrowerProfileId`. The shared schema defaults it to null, so a web
  build ahead of the API still parses.
- **Loans gets "Lend or borrow":** scan (camera or a typed code) or search your own films →
  that film's discs on the shelf → pick one → "I'm borrowing it", or "Lend to …" with a name; a
  due date is optional either way. A disc already out offers "Returned" instead. A scan that
  matches nothing on the shelf says so. Choosing the film a scan found remembers the code
  through the existing confirm step; **no loan writes a barcode onto a disc.**
- The film page offers Lend and Borrow on each disc, and Returned on one that is out, to both
  people.
- **Overdue reminders go to both people**, each worded for them: a borrower who is one of them
  reads "You've had *Heat* since 2 October; it was due back 3 days ago", and everyone else
  reads today's wording, "Craig has had *Heat* since 2 October; …". Still once per loan
  (`reminder_sent`).
- "Mark returned" becomes "Returned", since Mark is a person here.
- The model's comment that neither person borrows from the other is corrected.
- Browser check at 375 px, light and dark: lend, borrow and return from Loans by typed code and
  by search, and from the film page, as each person. A live camera scan is Craig's.
- Gate green.

## Group X — the wave 1 review, planned 12 Oct

**Planned 2026-10-12 from the wave 1 full review** (Batches 43–48: six passes at `527522d`,
`docs/reviews/BATCH_43-48_ROADMAP.md` and its packages X1–X12; each finding id points into
its pass report in `docs/reviews/`). **Criteria authored 2026-10-12** from the roadmap, so
`DECISIONS.md` #54 does not apply. **Written into the plan at Craig's word ("do rows and
merge", 12 Oct, #253); each sitting starts at his go, and he starts X1 himself.** **Regrouped
the same day at his word (#255): five sittings, X4 inside the late-October one, and the first
run as one group. eBay's licence (MK47-04) is an accepted risk (#254).** Numbers are
as re-checked on 12 Oct: re-verify them, per `batch-start.md` step 3. Model tiers are Group
V's: top tier is the two models on Group U's row in "Batch groups", mid tier the two on Batch
21's row. **The cases X1, X5 and X9 test against are in `docs/reviews/BATCH_43-48_EVIDENCE.md`.**
The review's other working files (`scratchpad/wave-1/`, gitignored) exist only on Craig's Mac,
so X7 (R3's probe) and Batch 38 (R6's rig) run there or rebuild what they need.

| Sitting | Batches, in order | Gate | Claude Code | Codex |
|---|---|---|---|---|
| 1 | ~~X1 eBay scan~~ (`7979e19`) → ~~X2 failures reach Craig~~ (`857ee8f`) → ~~X3 push heals itself~~ (`adcae0d`) — **done 12 Oct** | Craig's go, as one group (`/group-start X · 1`); **X1 before 21 Oct 16:35 UTC**. MK47-04 is settled (#254), so X1's close-out does not stop | top tier · high | top tier · High |
| 2 | ~~X7 assistant repair~~ (`aa6946d`) → ~~X8 offline, drift and failure words~~ (`e991281`) — **done 13 Oct** | Craig's go | top tier · high | top tier · High |
| 3 | ~~X6 value as used copies~~ (`51c81ff`, 14 Oct) → ~~X4 weekly dump and restore drill~~ (`87a734b`, 14 Oct) → ~~X5 watch history~~ (`19c9aad`, 14 Oct; its live data steps at Craig's word) | X6: used-copy values (#256), before 1 Nov 04:00 — **shipped 14 Oct**. X4: Actions artifacts (#257); stops for Craig's credential steps. X5: after X4, by 31 Oct; its live data steps at his word | top tier · xhigh (from X4 and X5) | top tier · Extra High |
| 4 | ~~X9 catalogue truth~~ → ~~X10 one title rule, owned twins~~ (`f8de7ab`, 18 Oct) — **done** | Craig's go; their data steps at his word | top tier · xhigh (from X9) | top tier · Extra High |
| 5 | ~~X11 Wanted shop prices~~ (18 Oct) → ~~X12 polish and terms~~ (X12a–c, 18 Oct) | Craig's go | mid tier · high | mid tier · High |
| — | ~~38 the end-to-end suite~~ — **built 19 Oct** (#285) | Craig's go, last; six cases added by the review | mid tier · high | mid tier · High |

**Each batch on its own:**

| Batch | Covers | Size | Claude Code | Codex |
|---|---|---|---|---|
| ~~X1~~ | ~~CR43-01 ≡ MK47-02, MK47-01, MK47-06, MK47-07, CR43-06; MK47-04's steps~~ | ~~🟡~~ | ~~top tier · high~~ | ~~top tier · High~~ |
| ~~X2~~ | ~~DS44-01, DS44-05, UX48-02 (the screens)~~ | ~~🟡~~ | ~~top tier · high~~ | ~~top tier · High~~ |
| ~~X3~~ | ~~DS44-02, UX48-02 (Settings)~~ | ~~🟢~~ | ~~top tier · high~~ | ~~top tier · High~~ |
| ~~X4~~ | ~~DS44-03~~ | ~~🟢~~ | ~~top tier · xhigh~~ | ~~top tier · Extra High~~ |
| ~~X5~~ | ~~Craig's 11 Oct watch-history choice, CT46-02, UX48-04, CT46-01's diary share~~ | ~~🔴~~ | ~~top tier · xhigh~~ | ~~top tier · Extra High~~ |
| ~~X6~~ | ~~MK47-03~~ | ~~🟡~~ | ~~top tier · high~~ | ~~top tier · High~~ |
| ~~X7~~ | ~~AI45-01 to AI45-08~~ | ~~🟡~~ | ~~top tier · high~~ | ~~top tier · High~~ |
| ~~X8~~ | ~~UX48-01, UX48-03, CR43-04, DS44-04, DS44-07~~ | ~~🟡~~ | ~~top tier · high~~ | ~~top tier · High~~ |
| ~~X9~~ | ~~CT46-01, CT46-03, CT46-05, CR43-02~~ | ~~🔴~~ | ~~top tier · xhigh~~ | ~~top tier · Extra High~~ |
| ~~X10~~ | ~~CR43-03, CT46-04~~ | ~~🟢~~ | ~~top tier · high~~ | ~~top tier · High~~ |
| ~~X11~~ | ~~MK47-05~~ (#281) | ~~🟡~~ | ~~mid tier · high~~ | ~~mid tier · High~~ |
| ~~X12~~ | ~~UX48-05, UX48-06, UX48-07, CT46-06, CT46-07, DS44-06, the rest of CR43-08~~ (#282, #283, #284) | ~~🟡~~ | ~~mid tier · high~~ | ~~mid tier · High~~ |

*Why those efforts.* `xhigh` where a batch writes live data or holds a credential: X4 (a dump
role and a secret), X5 (a backfill of 756 diary entries and film records with no copies, as
Batch 40 ran), X9 (identification on live rows, as 39–41 ran). X7 is top tier although R3
proposed mid: it changes the write confirmation and the money caps. X11 and X12 are interface
work with clear criteria.

**How each lands:** as Group W did: its own `feat/` or `fix/` branch from `main`, a pull
request, CI green, a merge commit, then production `/api/v1/health` reporting the merge SHA
with `db: ok`. **Each batch ships its own guards** (the roadmap's section e lists all twenty).
**Live data steps** (X5's backfill and re-pointing, X9's settling, X10's leftover rows) stop
for Craig's word with the row count, as `group-start.md` requires.

### ~~X1 — eBay: unblind the scan, name the right disc, say how fresh~~ 🟡 **shipped 2026-10-12 (`7979e19`, [#48](https://github.com/CraigR973/mcu-app/pull/48))**
**Acceptance: met, every criterion; **seen in production:** the first scheduled pass after the deploy (20:23 UTC) read 2,709 listings, 10 pages plus the one-off search of the 10 Wanted films, found 21 deals (each the right film on a read-only check) and pushed 5, its mark set 10 minutes before its start. 9 of the 21 are *Romper Stomper* against a £19.00 usual, which looks like a high usual rather than nine bargains; noted for X6/X11, not changed here.** The mark is the pass's start less 10
minutes, never a listing's date, and reading it ignores any mark later than the reading pass's
start, so production's 21 Oct row stopped counting on the deploy with no data write. The
matcher refuses another year after the title (±1, past format words), incomplete items, a
Blu-ray that names 4K, Region A/1 Blu-rays and television; crafted titles for all 25 wrong
products go through the scan's path (22 refused, the 3 no rule can see pushed under their own
title). A used listing meets only used listings; a shop price is a ceiling on a New listing's
usual (#239 amended). One item call re-checks a find before its push. The push and the card
name the listing's title and condition and "asking prices, n listings"; every card says
"Seen 30 Sep"; a shop's deal leaves two days after it was last seen (the six Zavvi deals of
30 Sep left on the deploy: 0 live shop deals at 19:05 UTC); an expired eBay find keeps its
price and film and loses the listing's title, image and condition. TMDB's 429 follows the
scraper's bounded rule and a last-try refusal answers 503. Migration 049 (three nullable
columns), live at 049, the read-only role reading them with no grant of its own. Choices in
#258; MK47-04 stands accepted (#254). Local gate green (API 1,237 passed, 657 skipped without
Postgres, and the full suite against a local Postgres 16, 1,884 passed with one collection test
that fails there on unchanged `main` too; web 527, shared 132); CI green; production reported
the merge SHA at 19:03 UTC with `db: ok`. The Deals card was checked in a browser at 375 px
against a local API, which moved eBay titles from one line to three.

**Covers CR43-01 ≡ MK47-02 (High), MK47-01 (High), MK47-06, MK47-07 and CR43-06 (Low), and
MK47-04's freshness and deletion steps.** Top tier · high. Sitting 1, first. **Must land before
21 Oct 16:35 UTC**, when the stored mark stops blinding the scan by itself and the gap since
9 Oct can no longer be read.

**Found 11 Oct, re-checked 12 Oct (`live_sql`):** every scan run from 9 Oct 02:21 to 12 Oct
06:24 (39 of 39) read one page and 0 listings. The stored "newest listing" is 21 Oct 16:35:01,
taken from one listing dated 12 days ahead by the 9 Oct 00:22 run: the scan keeps the newest
listing date it sees with no ceiling, and reads from the maximum over every run ever.
Separately, 25 of the 265 finds of 26 Sep–9 Oct were another product (14 another film, 7 a disc
with no case, 2 a Blu-ray scored as 4K, 2 Region A), 14 of the 60 pushes delivered to Craig
were among them, and 227 of the 265 were judged against the New median whatever the listing's
condition (`BATCH_43_CODE_REVIEW.md`, `BATCH_47_PRICES_VALUE_DEALS_REVIEW.md`).

**Acceptance:**
- A run never stores a mark later than its own start: the mark is the run's start less a
  margin (about 10 minutes, for eBay's indexing), never a listing's date. A listing dated in
  the future is still read and judged; it cannot move the mark.
- Reading the mark ignores any stored value later than the current run's start, so
  production's 21 Oct row stops blinding the scan with no data write; the first run after the
  deploy reads back as far as its page cap allows.
- A four-digit year after the film's title, with nothing but brackets and format words
  between, must be the film's year ±1: "Halloween (2018)", "Road House 1989", "Wonder Woman
  1984" and "IF Blu-ray (2024)" are refused for the 1978, 1948, 2017 and 1968 films.
- Incomplete items are refused ("disc only", "no case", "case only", "no disc", "empty"). A
  Blu-ray titled "not a 4K", "not 4K" or "remastered in 4K" is not a 4K; a Region A or Region 1
  Blu-ray is refused (Region B and region-free pass); a TV "complete series" or "season" is not
  the film.
- A used listing (Like new, Very good, Good, Acceptable) is judged only against used listings:
  its own condition group when it has 3 or more, else the pooled used groups when they have 3
  or more, else it is not a deal. Never against the New median, and never against a group whose
  median is above New's (#239 amended).
- A shop's price never raises a usual: it can lower a New listing's usual, as a ceiling, and
  never enters a used listing's (MK47-06; #239 amended).
- A deal push names the listing's own title and condition and says "asking prices, n
  listings"; the Deals card shows the same. A find is re-checked with one item call before its
  push; a find that has ended or sold out is not pushed and leaves the page.
- Every deal card says when its price was last seen ("Seen 30 Sep"). A shop's deal expires two
  days after it was last seen, so the six Zavvi deals of 30 Sep leave the page on the deploy.
  An expired eBay deal keeps its price, dates and film and loses the listing's title and image
  (eBay API licence §8.1.2, §3.1(b)).
- The first fixed run also searches each wanted film once (about 10 calls), through the same
  matcher and checks, to recover what the gap hid for the films that matter most.
- The TMDB client's wait on a 429 follows the scraper's bounded rule (#238): `Retry-After`
  honoured up to 90 seconds, dates parsed; a refusal on the last try is a 503 with the "TMDB
  didn't answer" wording, not a 500.
- MK47-04 is settled: an accepted risk, at Craig's word on 12 Oct (#254). The re-check, the
  age line and the deletion steps above are what bound it; X1's close-out cites #254 and
  needs no decision.
- **Guards (CI):** a listing dated in the future never moves the mark, on write or on read;
  titles crafted from the 25 wrong-product finds (`docs/reviews/BATCH_43-48_EVIDENCE.md`,
  section 1) never match, except the three no title rule can tell apart (*Maggie* and the two
  *Titanic* 3D sets), whose push and card must name the listing's own title and condition; a
  used listing never meets the New median. Each fails when its fix is reverted.
- **Seen in production:** the first scheduled run after the deploy reads listings
  (`listings_seen > 0`), read with `live_sql`.
- Tests. Gate green.

### ~~X2 — Failures reach Craig~~ 🟡 **shipped 2026-10-12 (`857ee8f`, [#50](https://github.com/CraigR973/mcu-app/pull/50))**
**Acceptance: met; the first scheduled check runs at 08:00 UTC on 13 Oct, and until then
Home's row says "The daily check hasn't run yet".** A check inside the 08:00 reminders job
reads only tables the app writes and records each result in `health_checks`: each job's
heartbeat or last run within its cadence (daily jobs 26 hours, eBay 5, the valuation 17 days),
the eBay scan reading listings in one of its last six runs, each person's live device and last
three days not all undelivered, readiness (written by the API at boot), the spec integration,
the database under half its 1 GB, a PIN lock in the last day, Identify proposals older than a
fortnight and identified films a disc page or review puts in another year, and deals older
than their source's freshness. A new problem appears in a "Needs attention" row at the top of
Home (admin) and is pushed once, in an `attention` category with no toggle; the row also says
when the check itself has not run for a day. Every job writes a heartbeat each run, "nothing
due" and "budget spent" included; `cron-scrape` exits 0 when shops only refused; Price alerts
says "read 0 new listings, 33 checks in a row"; Deals stays in the menu and its empty page says
when eBay and each shop last answered; repeated PIN locks in a day escalate (15 minutes, 1
hour, 4 hours, 24 hours). Migration 050: `job_heartbeats` and `health_checks`, granted to the
read-only role, guarded, and two profile columns. Choices in #259. Local gate green (API 1,241
passed, 676 skipped without Postgres, and 1,902 passed against a local Postgres 16, its five
failures also failing on unchanged `main`; web 531, shared 135); CI green; production reported the merge SHA at 22:30 UTC with `db: ok`; alembic at 050, the API's boot heartbeat written with push, the assistant and eBay configured, and the read-only role reading both tables and both columns while `pin_hash` stays withheld. Home's row,
Deals' empty page and Price alerts' line were checked in a browser at 375 px against a local
API, which removed a doubled "since".

**Covers DS44-01 (High), UX48-02's screens (High) and DS44-05 (Low).** Top tier · high.
Sitting 1, after X1.

**Found 11 Oct:** none of the seven failures since 9 Sep reached anyone. Error reporting runs
only with a DSN, and none is set; `cron-scrape` exits non-zero whenever a shop refuses, so
Railway shows it Crashed every night; the spec, valuation and eBay jobs write no row when
nothing is due, so idle and stopped look alike; Price alerts reported the blind scan as "Last
check 19:20"; Deals leaves the menu when its source fails (`BATCH_44_…`, `BATCH_48_…`).

**Acceptance:**
- A daily check runs inside the 08:00 reminders job (no new Railway service), reads only tables
  the app already writes, and records each result. Its checks: each job's last run or heartbeat
  within its cadence; the eBay scan read listings in at least one of its last six runs; each
  person holds a live device and their last three days of notifications are not all suppressed;
  the spec integration is not halted; readiness reports every field configured; the database is
  under half its cap; any profile locked in the last day; Identify proposals older than a
  fortnight and identified films whose disc page or review names another year (CT46-03); no
  deal older than its source's freshness (eBay 3 days, shops 2). X7 adds the assistant's
  failure count.
- A new problem reaches Craig two ways: a "Needs attention" row at the top of Home (admin),
  naming it in words (R6's wording, UX48-02), and one push when it first appears, not every
  morning it persists. The row works when push is what broke.
- The spec, valuation and eBay jobs write a heartbeat row when nothing is due or no budget is
  left.
- `cron-scrape` exits 0 when every failure is a shop's refusal (#240: refusals are not
  failures), and non-zero for anything else.
- Price alerts shows how many listings the last checks read ("read 0 new listings, 33 checks
  in a row"); the scan's run answer carries the count, through `packages/shared`.
- Deals stays in the menu when empty, its empty state saying when each source last answered
  (#154 and #165 amended for Deals alone; box sets and collections keep hide-when-empty).
- Repeated PIN lockouts in a day escalate (15 minutes, 1 hour, 4 hours, 24 hours), and a
  lockout appears in the attention row.
- Any new table is granted to `mcu_readonly`, guarded, per `AGENTS.md`.
- **Guards:** every check above has a test with crafted rows that trip it and rows that pass;
  `cron-scrape`'s exit code on refusals alone.
- Tests. Gate green.

### ~~X3 — Push that heals itself~~ 🟢 **shipped 2026-10-12 (`adcae0d`, [#52](https://github.com/CraigR973/mcu-app/pull/52))**
**Acceptance: met; a real phone re-subscribing after a refusal is Craig's to see (an
agent's browser cannot hold a push subscription).** A 404 or 410 now keeps the device as
revoked, `revoked_reason` "refused" (migration 051; a person's removal is "removed"), and
registering the same endpoint revives it. On every open, and on the worker's subscription
change, the app shell asks `POST /notifications/subscriptions/status` what the server holds
for this browser and registers the phone again when the server lacks it or holds it as
refused, with a fresh subscription for a refused endpoint; a removed device is left alone, and
no permission prompt is ever raised. Settings says "Notifications are on for this device" only
when the server holds it live, otherwise "This phone stopped getting notifications on 8 Oct.
Turn them on again." with Turn on; a banner stays on every page while a person's last device
was refused and none is live; the worker's comment is now true. The eBay run records finds
delivered, not queued. Choices in #260. Local gate green (API 1,241 passed, 681 skipped without
Postgres, and 1,907 against a local Postgres 16 with the same five environment failures as
unchanged `main`; web 542, shared 137); CI green; production reported the merge SHA at 23:06
UTC with `db: ok`, alembic at 051, both live devices untouched. The banner was checked in a
browser at 375 px against a local API.

**Covers DS44-02 (High) and UX48-02's Settings line.** Top tier · high. Sitting 1, after X2.

**Found 11 Oct:** Mark's phone was dropped on its first push (24 Sep) and Craig's on 8 Oct. A
404 or 410 deletes the device with an info log; Settings reads the browser's own subscription,
so it showed "Notifications are on for this device" above "No devices are registered yet";
nothing registers a device again (the worker's comment says the page does; the hook only reads
local state); the eBay run counts queued pushes as pushed. Both phones were re-registered by
hand on 11 Oct.

**Acceptance:**
- On app open, and when the worker reports a subscription change, the page compares this
  browser's subscription with the server's devices for the signed-in person. When the server
  lacks it, or holds it as refused, the page registers this phone again, with a fresh
  subscription when the old endpoint was refused. The worker's comment becomes true.
- Settings says "Notifications are on for this device" only when the server holds this device
  live; otherwise it says when they stopped ("This phone stopped getting notifications on
  8 Oct. Turn them on again.") and offers Turn on.
- A device the push service refuses is kept as revoked (`revoked_at_utc`), not deleted, and
  registering the same endpoint again revives it. When a person's last device goes, they see a
  banner in the app until they turn notifications on, and X2's row names it for Craig.
- The eBay run records pushes delivered, not queued.
- **Guards:** tests for re-registration when the server lacks the device or holds it as
  refused, both Settings states, the refused-device path and the count.
- Tests. Gate green.

### ~~X4 — Weekly dump and restore drill~~ 🟢 **shipped 2026-10-14 (`87a734b`, [#67](https://github.com/CraigR973/mcu-app/pull/67))**
**Acceptance: met, every criterion, and seen in production.** The credential steps were done by
a session at Craig's word ("option 2", #268): the `mcu_backup` role with a generated password,
the `BACKUP_DATABASE_URL` secret, and an age key pair whose private half is on the Mac (a copy
off the Mac is his, `OWNER-ACTIONS.md`). Every Sunday 03:30 UTC `.github/workflows/backup.yml`
copies every table through the role, one CSV per table plus a manifest in one read-only
snapshot, encrypts it to `.github/backup-age-recipient.txt`, keeps it 90 days and the newest
8. The role reads no credential: migration 053 grants 48 of 56 tables whole and `profiles` and
`movie_night_sessions` without `pin_hash` and `invite_token`, and the copy refuses to run if the
catalogue says otherwise or a table is ungranted. The drill (the 1st, and every manual run)
restores the copy into a throwaway Postgres before encryption, checks it is at the code's head,
and compares every table's rows; a failure fails the run, which GitHub emails. **First run, by
hand after the deploy:** 49 tables, 99,822 rows, 26 MB (about 0.11 GB a month of egress),
drill passed, 7.7 MB encrypted; downloaded and decrypted on the Mac with the private key, no PIN
hash in it. Runbook `docs/restore-runbook.md`. Choices in #268. Local gate green (API 1,316
passed, 718 skipped without Postgres; against a local Postgres 16, 2,023 passed and the same 2
collection tests that fail there on unchanged `main`; web 571, shared 141); CI green, the two
end-to-end backup tests among 2,034 passed on Postgres 17; production reported the merge SHA,
web and API, with `db: ok` and every field configured; live at 053.

**Covers DS44-03 (High).** Top tier · xhigh. Sitting 3, after X6 (#255). **Storage: encrypted
GitHub Actions artifacts, at Craig's word on 12 Oct (#257); lands before X5.** Its credential
steps are Craig's, and the sitting stops for them.

**Found 11 Oct:** Neon's free plan (1 GB cap) restores within 6 hours, keeps one manual
snapshot and offers no scheduled backups; no dump, export or restore runbook exists
(ARCHITECTURE §9.9's weekly dump never came across the re-scaffold). Craig left the manual
snapshot for now on 12 Oct, which is why X4 precedes X5.

**Acceptance (with Actions artifacts):**
- A weekly GitHub Actions schedule dumps the database through a dedicated role that never
  reads a credential (PIN hashes, refresh tokens, eBay tokens, push devices, invite tokens),
  encrypts the dump to a public key in the repo (the private key stays with Craig), uploads it
  as an artifact kept 90 days, and keeps the newest 8.
- A monthly drill restores the newest dump into a throwaway Postgres in the runner, checks
  Alembic is at head, and compares row counts per table with the dump's manifest; a failure
  fails the workflow, which GitHub emails to Craig.
- A restore runbook in `docs/` (restore into a Neon branch, check, switch) says a restore signs
  both people out, asks for push again, and how sign-in is restored.
- Craig's steps are listed and not done by an agent: the role's password, the repository
  secret, the key pair. The role's grants land in a guarded migration, as `mcu_readonly`'s did.
- Egress stays near 0.4 GB a month of Neon's free 5 GB.
- **Guard:** the monthly drill.
- Tests for any code (the manifest comparison). Gate green.

### ~~X5 — Watch history: films not owned, the backfill, the year rule~~ 🔴 **shipped 2026-10-14 (`19c9aad`, [#69](https://github.com/CraigR973/mcu-app/pull/69)); live data steps done 12 Nov (#369), the doubtful entries wait for Craig**
**12 Nov, 20:30 GMT: the backfill and the corrections are written, at Craig's word (#369).**
The proposal is `docs/reviews/watch-history-recovery-proposal-2026-11-12.md`. After a backup
(run 43299415327) and an identical re-check, Craig 488 and Mark 161 diary entries were
written: the 635 re-checked entries plus 14 now plain, from amended plan copies. 421 films
with no copies were added and filled in from TMDB, and the 7 misattributed watches were moved.
Read back clean. Open: 87 doubtful entries and 8 doubtful corrections (`OWNER-ACTIONS.md` 1j).
The paragraphs below are history.

**8 Nov live reconciliation:** Mark's username is null/no sync; Craig's weekly cron is
healthy. **12 Nov:** Mark's username was saved 9 Nov (#354) and his first natural sync ran
10 Nov 08:04 UTC: 50 read, 42 written, 8 already imported, no error; recount his absent IDs
before any proposal. Saved non-doubtful plan IDs: Craig 480 absent/13 present, Mark 158 absent/0 present;
638 absent total, not an approved write count. All seven proposed watch corrections still
occupy their old movies. Revalidate current duplicates/targets and present exact source/write
scope before Craig's decision. The old 651/105/7/8 plan counts below remain historical.

**Acceptance: met in code, in CI and on production's read-only role; three live data steps are
Craig's** (`OWNER-ACTIONS.md`). The feed attaches by TMDB id only and a film not in the
catalogue gets a row with no copies, kept out of Home's counts, the movie night deck and the
completion counts (`owned_film`, #269); each watch keeps the feed's TMDB id (054, live, both
roles reading it). A known year more than one apart excludes a title candidate (#158 amended;
guarded in CI). The diary import no longer uses `MatchingEngine`. The weekly sync runs in the
08:00 job (`trigger = cron`), and the Watch history tab says the feed holds 50 entries and the
app syncs weekly. **Dry runs on 14 Oct (read-only):** backfill Craig 493 watches (436 on 397
films to add) and 86 doubtful, Mark 158 (101 on 95) and 19 doubtful; the 15: 7 to move, 8
doubtful. **Waiting for Craig's word:** the two backfill applies (651 watches), the 7 moves, and
storing Mark's username (`markr973`, #253); then both press Sync now. Local gate green (API
1,319 passed, 721 skipped without Postgres; against a local Postgres 16, 2,029 passed and the
same 2 collection tests that fail there on `main`; web 572, shared 141); CI green; production
reported the merge SHA, web and API, with `db: ok`.

**Covers Craig's decision of 11 Oct (`docs/reviews/BATCH_43-48_REVIEW_SCOPE.md`, "Decisions
during the passes"), CT46-02 (Medium), UX48-04 (Medium) and CT46-01's diary share.** Top tier ·
xhigh. Sitting 3, last. **After X4; by 31 Oct**, so a sync then still reaches back past
14 Sep for Mark (his 50-entry feed stops reaching back around 10–19 Nov).

**Found 11 Oct:** 15 imported watches sit on a different film of the same name (a 2013 film on
the 1995 one; `docs/reviews/BATCH_43-48_EVIDENCE.md`, section 3); the diary matcher drops the leading
article, and "the year breaks a tie, never excludes" (#158, #160) holds even when both years
are known; the RSS sync falls back to titles when the feed's TMDB id is not owned; films not
owned are skipped by design, and 756 dated diary entries were never recorded. Mark has no
Letterboxd username stored; Craig synced once on 11 Oct (4 written, all right).

**Acceptance:**
- The sync attaches each feed entry by its TMDB id. A film not in the catalogue gets a film
  record with no copies, kept out of collection counts and value as wanted films are, and the
  watch goes on it. The feed never falls back to a title.
- Wherever a title is matched (the diary file import, the backfill), a candidate whose year is
  known and differs from the entry's by more than one is excluded; a row with no year keeps
  #158's "never excludes" (#158 amended).
- Each watch row keeps the feed's TMDB id (a new nullable column, granted to `mcu_readonly`).
- The backfill imports every dated diary entry not yet recorded, from the two diary files on
  the Mac (756 entries: Craig 579, Mark 177; about 680 films), matched with T9's care; doubtful
  matches go to Craig, not into the table. **Dry run first; the live run at Craig's word, with
  the row count.** Undated "watched" films and watchlists are out of scope (Craig's choice).
- The 15 misattributed watches are re-pointed to their real films at Craig's word, from a
  dry-run list.
- The diary import no longer uses `MatchingEngine` (CT46-01's share).
- Mark's Letterboxd username is stored (Craig gave it on 12 Oct; `OWNER-ACTIONS.md` 1j names
  it). The app lets only each person set their own, so this is a one-row data step at Craig's
  word (#253).
- A weekly sync for each person with a username runs inside the 08:00 reminders job (no new
  Railway service), recorded with `trigger=cron`.
- The Watch history tab says "Letterboxd's feed holds your last 50 diary entries. The app syncs
  weekly; last synced …".
- **Guards:** a known, different year excludes a candidate (CI); the weekly sync.
- Tests. Gate green. Then both people press Sync now, or the first weekly run does it.

### ~~X6 — Value the shelf as used copies~~ 🟡 **shipped 2026-10-14 (`51c81ff`, [#65](https://github.com/CraigR973/mcu-app/pull/65))**
**Acceptance: met, every criterion, in code, in CI and in a browser; the live values arrive with
the runs of 15 and 16 Oct 04:00 UTC.** A disc's value is its used listings' median with three
or more, else New's median times the used-to-New factor, measured per format from the stored
values (median ratio over films with three or more of each, capped at 1.00; 0.60 until 20
films) and re-applied to every New-based value at each run's end. Every value from before X6
(all 1,454 live rows at the deploy) is due at once and counts nowhere until re-priced, so Home
has no total, then a partial one, until 16 Oct. The matcher now refuses another film's word
before the title everywhere (the deal scan's rule, shared, its window 4 → 6 and its seller
words widened with labels), Staffel and mini-series as television unless the title is a TV
series, "Not 4K UHD" on a 4K search, and reads "Steelbooks" as a collector edition; the 12 crafted
wrong products of R5 never price a film, and reverting any rule fails that guard. Home, Admin
and Most valuable say "as used copies"; Most valuable shows each value's listings and range;
the film page says how its value was reached; the sale panel and upgrade prompt pre-fill from
the used value. Migration 052 (eight nullable columns, two checks), live at 052, the read-only
role reading them with no grant of its own. #256 amends #209; choices in #267. Local gate green
(API 1,302 passed, 716 skipped without Postgres; the full suite against a local Postgres 16,
2,007 passed and 2 collection tests that fail there on unchanged `main` too; web 571, shared
141); CI green; production reported the merge SHA, web and API, with `db: ok` and every field
configured. Checked in a browser at 375 px against a local API with seeded values: Home's
total and Most valuable, Admin, and the film page's four states (used, New-based, not priced,
before X6) with the sale panel's pre-fill. Not live-tested: the film page's "What is it worth?"
against real eBay (it spends a lookup; the tests use captured searches).

**Covers MK47-03 (Medium).** Top tier · high. Sitting 3, first. **Value basis: used copies, at
Craig's word on 12 Oct (#256, amending #209; #237's asking prices stand); lands before 1 Nov
04:00**, the first re-pricing with work since 26 Sep, or the new-copy values stand
until about 1 Dec.

**Found 11 Oct, re-checked 12 Oct:** 965 of the 1,300 priced discs, £21,843 of £23,604 (92.5%),
are medians of New listings; where both exist, a used copy asks 0.48–0.71 of New; valued as
used, the total is roughly £12,800–£17,200. 7 of 20 live re-searches mixed in another product
(TV box sets, a sequel, "Spider Labyrinth" for *Labyrinth*), four of the six highest values
among them.

**Acceptance:**
- An owned disc's value is the median of used listings when there are 3 or more; otherwise
  New's median times the measured used-to-New factor for its format. Home and the film page
  say "as used copies".
- The estimator refuses a content word before the title (the deal scan's "title opens the
  listing" rule), TV words (series, season, staffel) unless the film is a series, and a listing
  titled "not 4K" on a 4K search; "Steelbooks" is not a standard edition.
- Most valuable shows each value's listing count and range; the sale panel pre-fills from the
  used value.
- #256 amends #209 (12 Oct); X6's close-out cites it and needs no decision.
- **Guard (CI):** R5's crafted titles never price a film.
- Tests. Gate green.

### ~~X7 — The assistant answers more than once~~ 🟡 **shipped 2026-10-13 (`aa6946d`, [#54](https://github.com/CraigR973/mcu-app/pull/54))**
**Acceptance: met in code and in a browser; a real follow-up to the real model is Craig's to
send (`OWNER-ACTIONS.md` 2), because it spends his money and needs his sign-in.** Stored and
replayed blocks keep only the SDK's request fields for their type (`chat.request_block`), on
write and on read, so the six stored conversations continue with no data write; a test drives
real SDK blocks (thinking, a streamed text block, a tool call) through the real client over a
stubbed transport and checks the second request. The write tools and the prompt say the app
shows a Yes/No card; the prompt names the person and their London date and no disc count. The
film a write is about is settled before the card (an id from a result, an exact title and
year, or the one TMDB film with that title), so a shared title or an unknown film comes back
as a question, and the card names "Halloween (2018)" and the date. A message sent while a card
waits closes it as declined first; the web locks the box meanwhile. Tool results are a compact
view (title, year, formats, place, watched), totals first, 25 a page; releases take a window
and a kind; a cut counts what it left out. Every failed call leaves a usage row with status and
type; 400, 401, 402, 403, 404, 413 and a 429 without `retry-after` read "The assistant isn't
working right now; Craig has been told."; the daily check names failures in the last day. The
allowance is checked before every model call under a per-person advisory lock, the fifth round
is sent with `tool_choice: none`, four tools run per round, caps stop at 200 messages and $10,
and a zero cost cap is refused (a stored zero reads as $2). One confirmation claims its row in
one guarded update; a failed write is `failed`. Cost is priced by the configured id; the 5.5
family is allowed and Fable 5.1's cache read corrected. #261 records the write tools behind a
card; #262 the rest. R3's probe is kept as `src/scripts/assistant_canary.py`, at Craig's word
at each delta review. Local gate green (API 1,261 passed, 705 skipped without Postgres, and
1,956 against a local Postgres 16 with one collection test that fails there on unchanged
`main` too; web 545, shared 137); CI green (1,966 passed, none skipped); production reported
the merge SHA `4b38214` with `db: ok`. Seen at 375 px against a local API: the card naming the
2018 film and its date, the locked box, one watch row written on Yes, the box unlocked. **Not
seen:** a live follow-up (no read-only role on this Mac, and no sign-in).

**Covers AI45-01 (High), AI45-02 and AI45-03 (Med-High), AI45-04 (Medium) and AI45-05 to
AI45-08 (Low).** Top tier · high (R3 proposed mid; raised for the write confirmation and the
money caps). Sitting 2, first.

**Found 11 Oct, re-checked 12 Oct:** every follow-up fails with a 400, because each answer is
stored as the SDK's full block dump, whose text blocks carry the SDK-only `parsed_output`, and
is replayed (all 5 stored answers carry it; proved by R3's paid probe and by SDK 1.4.0's own
dump). The write tools cannot be completed from ordinary words; lists are cut at 6,000
characters before their totals (the app's example question saw 13 of 162 films); a failed chat
call leaves no usage row and tells the person to rephrase.

**Acceptance:**
- Stored and replayed assistant content carries only the API's request fields for each block
  type, on write and on read, so the six stored conversations continue.
- The write tools' descriptions and the system prompt say the app shows a Yes/No card, so the
  model calls the tool directly; the prompt gives today's date (Europe/London) and who is
  asking, and no stale disc count.
- The input is disabled while a card waits; the server refuses a new message while a call is
  pending, or closes the call as declined first.
- Tool results are a compact view (title, year, formats, place, watched), totals first, with a
  page argument; releases take a date window and a type filter; a cut-off says how many were
  left out.
- Every failed call is logged with its status and error type. 400, 402, 403, 404, 413 and a 429
  with no retry-after read "The assistant isn't working right now; Craig has been told."; a
  daily count feeds X2's check.
- Caps are checked and reserved before every model call, resumes included; a blank or 0 cost
  cap means "off" or is refused, and both caps have upper bounds; the last round is forced to
  answer (`tool_choice: none`); tool calls per round are capped.
- One confirmation writes once: the pending row is claimed in one guarded update before the
  write, and a failed write is marked `failed`.
- Decades are described as decades; add-to-wanted accepts a TMDB match as the web does; a
  shared title passes the film id the model saw, or asks.
- Cost is priced by the configured id; the 5.5 family is on the allow-list.
- A decision records Part D 9.4's change: the model holds two write tools, behind a card.
- **Guards:** real SDK blocks through store and replay, keys checked against the SDK's request
  types (CI); each tool's visible text carries its total (CI); R3's probe
  (`scratchpad/wave-1/r3/probes/`) kept as a monthly five-question canary, about $0.08, run at
  Craig's word at each monthly delta review.
- Tests. Gate green.

### ~~X8 — Offline, version drift and failure words~~ 🟡 **shipped 2026-10-13 (`e991281`, [#56](https://github.com/CraigR973/mcu-app/pull/56))**
**Acceptance: met, every criterion; a phone in a garage with no signal is Craig's to see.** The
worker keeps API reads from the configured API origin as well as the page's (the rule is
`lib/api-cache-route.ts`, guarded by its test and by the production-build test reading the
built worker), each person's in their own partition, and sign-out deletes the cache. Seen in a
browser: the bundle built with `VITE_API_URL=http://127.0.0.1:8000` and served on
`localhost:4173` cached 20 answers, all from the API's origin; with the API stopped, a film read
online opened from the cache. One describer (`lib/describe-error.ts`, behind
`queryErrorMessage`, and the seven places that showed `error.message` directly) says "No signal
— showing what's saved.", "The archive had a problem. Try again in a minute." or "This screen
needs the newest version." with a Reload banner; a failed chunk reloads once a minute at most.
`UnhandledErrorMiddleware` answers a crash with a 500 inside CORS. Readiness reports `tmdb` and
`brave`; `phase-closeout.md` step 8 now checks every field and the web's `/version.json`
(emitted by the build). The contract test (`apps/web/src/contract.test.ts`) walks all 140-odd
parsing functions in `api.ts` against `packages/shared/openapi.json`, held fresh by
`test_openapi_snapshot.py`; the API now declares the 158 lower bounds the web assumed and the
audit log's five actions; a planted enum value fails it. The CSP names
`api-production-a8fe.up.railway.app` and drops Supabase and Sentry: **a `vercel.json` header
change**, live after the merge. Choices in #263. Local gate green (API 1,268 passed, 705 skipped
without Postgres; 1,962 against a local Postgres 16, one collection test excluded that fails
there on unchanged `main`; web 561, shared 137); CI green (1,973 passed, none skipped);
production: API and web both at `92273e3`, `db: ok`, all five services `configured`, the live
worker carrying the API host, CORS answering the web's origin. Two expectations changed with the
criteria and are recorded here: the CSP test and `test_deployment_config.py` had pinned the
wildcard Railway host and Supabase this batch removes.

**Covers UX48-01 (High), UX48-03 and DS44-04 (Medium), CR43-04 and DS44-07 (Low).** Top tier ·
high. Sitting 2, after X7.

**Found 11 Oct:** the worker caches API reads only when the request's origin is the page's
own; production's API is on Railway and the page on Vercel, so it has never kept an answer,
and offline the app shows "You can still browse" above "Failed to fetch" (Batch 8 was verified
through the dev proxy, where they share an origin). A 500 arrives without CORS headers and
reads as no signal; a newer API's enum value turns a page into raw JSON; a chunk missing after a
deploy fails until a full reload; readiness omits TMDB and Brave; nothing compares the web
build's commit with the API's; the CSP allows any Railway app and Supabase.

**Acceptance:**
- The worker caches API reads from the configured API origin, keeping each person's cache
  apart and clearing it at sign-out; proved in a browser with the built bundle against a
  cross-origin API (offline, a film read online opens from cache).
- One error describer replaces raw error text: no signal ("No signal — showing what's saved"),
  a server fault ("The archive had a problem. Try again in a minute."), out of date ("This
  screen needs the newest version", with Reload).
- A failed chunk load reloads the page once.
- Error answers carry CORS headers, so a 500 is not read as no signal.
- Readiness reports TMDB and Brave (presence only); the close-out procedure checks every
  readiness field is configured and that the served web bundle's release is the merged commit.
- A CI contract test compares the API's OpenAPI with the compiled shared schemas: enums,
  nullability, minimums.
- The CSP names the one API host and drops Supabase, and Sentry until it is on. It is a
  `vercel.json` header change: say so in the close-out.
- **Guards:** the cross-origin worker rule (CI, and a case in Batch 38); the contract test
  (CI); the gate's two checks.
- Tests. Gate green.

### ~~X9 — Catalogue truth~~ 🔴 **shipped 2026-10-16 ([#79](https://github.com/CraigR973/mcu-app/pull/79)); the re-check's live run is Craig's (`OWNER-ACTIONS.md` 32)**
**Acceptance: met in code, criterion by criterion; the live re-check and the queue are Craig's.**
Choices in `DECISIONS.md` #275.
**The live re-check ran 16 Oct on Craig's Mac (item 32):** 1,486 copies, 384 disagreements,
all raised as doubts at his word. **Of the 30 known wrong copies, 19 were already corrected
(14 by Mark that afternoon), 10 appear, 0 are missed, and King Kong [1976] was not
re-checked:** its film was identified on 15 Oct, so a wrong copy beside a right one on that
film is outside the re-check. The morning's run, before Mark's fixes, missed Holy Grail and
House on the River (an obscure film's exact title; a grouping never counts against a film).
- **The identify run** takes its id before the loop and reloads by it after a rollback;
  `test_the_live_run_records_a_tmdb_failure_and_carries_on` injects a `ConnectError` and the run
  finishes with it recorded. Identify, specs, reviews, valuation and eBay each have a
  failure-injection test (the reviews one is new).
- **The dry run over the old paths' films** is `scripts/recheck_identifications`: every owned
  copy the import or the diary identified that neither T9 nor a person has since, its own sheet
  row asked of T9 (no Brave), a verdict each, and a report that names each of the 30 known wrong
  copies as appearing, already corrected (Y3's pass corrected the series among them), or missed
  and why. `--apply` puts every disagreement into Identify as a doubt with its evidence, at
  Craig's word. **Built and tested in CI, not yet run on live data:** no cloud session reaches
  TMDB or the live database, so the run is item 32.
- **A copy moves to another film** on its own (`POST /identify/copies/{id}/move`), made from
  TMDB's record if the collection lacks it, audited on the copy and undone from the recent
  list; Craig's copy cards and a doubt naming one copy of a film with others offer it.
- **A disc page or review** for the copy's own title (by T9's rule) in another year raises a
  doubt instead of only "pick the right page" (migration 057, `identify_doubts`); the film page
  shows "Identification in doubt" while one is open.
- **Editions** the spec job inferred read "Probably …" with their source until either person
  confirms or retypes them (migration 058, `edition_source`); release names are compared with
  T9's rule too ("Vol." is "Volume", numerals agree). Of the review's three examples, Kill Bill
  and Mission: Impossible now match; *Star Wars: Episode IX* against *The Rise of Skywalker*
  does not, since T9 requires the numbers to agree.
- **`MatchingEngine`** no longer decides or ranks in the refresh, Correct match or Identify's
  search; `test_the_engine_decides_nothing_in_the_app_any_more` holds it to that. The class
  stays for its evaluation script and X10's title work.
- **Craig settles the queue**: nothing is re-identified by the batch; the apply only raises
  doubts, and it waits for his word.
- **Guards:** the failure-injection tests; the namesake and article cases through the refresh
  and Correct match; the daily check counts doubts a fortnight old beside year conflicts.
- Local gate green (API 2,148 passed, none skipped; shared 146; web 602); CI and production in
  the close-out.
**Covers CT46-01 (High), CT46-03 and CR43-02 (Medium) and CT46-05 (Low).** Top tier · xhigh.
Sitting 4, first. Before any future sheet import or refresh, which would match with the old
engine.

**Found 11 Oct, re-checked 12 Oct:** 30 copies are confidently the wrong film (27 of 1,115
matched by the 8 Sep import, 3 of 404 by the diary import, 0 of 156 by T9; all 29 film rows
unchanged on 12 Oct; `docs/reviews/BATCH_43-48_EVIDENCE.md`, section 2). The old engine keeps a
leading article, scores an exact namesake above the real film, floors any containing title at
0.9 and reads one results page, so #31's tie never fires. 36 spec lookups carry "the page is
for a 1957 film … pick the right page", 8 of them on these films. The identify run's error
handler reads the run after a rollback and crashes on its first failure (`MissingGreenlet`).

**Acceptance:**
- The identify run takes its id before the loop and reloads by it after a rollback; a test
  injects a TMDB error, and the run continues and records it. Each run loop (identify, specs,
  reviews, valuation, eBay) has a failure-injection test.
- A dry run of T9's `Identifier` over the films the old paths decided (1,109 import-matched,
  397 diary-identified; no Brave; free TMDB calls, spread over nights if needed) puts every
  disagreement into Identify with its evidence. All 30 of R4's known wrong copies appear, or
  the batch says why one does not.
- A copy can be moved to another film ("this copy is another film"), undoable and audited;
  3 of the 30 share their film row with a right copy.
- A disc page or review naming the copy's own sheet title in another year adds an Identify
  proposal instead of "pick the right page", and the film page shows "identification in
  doubt" while one is open.
- An edition inferred by the spec job reads "probably …" with its source until a person
  confirms it; release names are compared with T9's title rule (Vol./Volume, numerals).
- `MatchingEngine` no longer decides or ranks in the collection refresh, the film page's
  Correct match list or Identify's search (the diary import's use goes in X5).
- Craig settles the queue with his taps; the batch stops before any bulk change for his word.
- **Guards:** the failure-injection tests (CI); the engine's namesake and article cases (CI);
  X2's daily counts of year conflicts and old proposals.
- Tests. Gate green.

### ~~X10 — One title rule, and owned twins found~~ 🟢 **shipped 18 Oct (`f8de7ab`, [#86](https://github.com/CraigR973/mcu-app/pull/86), #280); the 12 leftover rows trashed at Craig's word the same day**
**Acceptance: met, criterion by criterion, as amended 18 Oct.** (1) `services/title_key.py` holds
T9's `fold`, moved unchanged, and two levels, `WORDS` and `TITLE`; Search's and the add form's
lookalike (`services/lookalike.py`), the spec page check, the diary and refresh index and review
finding use it, and `canonical_title`, Letterboxd's `normalise_title`, reviews' `normalise` and
the "&" patch are gone. `tests/test_title_key.py` runs 21 pairs, R1's eight among them, through
every site. Review finding now splits a page title into the film's words and its format words
before folding, so *Rocky IV 4K Blu-ray* still finds *Rocky IV*. (2) **The dry-run diff**, old
against new keys over all 1,939 live films: identification's fold is identical for every title
(0 moves); the diary and refresh index and the spec check change on 0 pairs; Search's lookalike
gains 3 pairs (*Steptoe & Son* 1972 ~ 1962, *The Batman* ~ *Batman*, and the leftover *Outlaw
Josey Wales* row ~ the 1976 film), none of them an owned unidentified film, so nothing it shows
changes today; review finding loses 1 (*Alien³* no longer takes *Alien*'s pages). (3) The add
form asks the duplicate check with the film's title and year, and shows "You may already own
this" with Open it. (4) The duplicate check and the add carry `barcodeCopy`; an unconfirmed add
under a barcode on an owned copy is refused 409, and the prompt names the copy, says a box of two
formats is one copy and links to it. (5) `src.scripts.remove_leftover_films`, dry run by default,
`--apply --expect N`; the live dry run found 12, and at Craig's word `--apply --expect 12` put all 12 in the Trash (item 34). Local gate green (API 1,571 passed, 789
skipped without Postgres; the full suite on a throwaway Postgres bar the two known stale-edit
tests; web 629, shared 154); checked at 375 px against a seeded local API. CI green (14 checks);
production API and web reported `f8de7ab` with `db: ok`.

**Covers CR43-03 and CT46-04 (Medium).** Top tier · high. Sitting 4, after X9.

**Re-measured 18 Oct, read-only, before code; slimmed at Craig's word the same day (#280).**
At `7584d8d` and on live data: (1) the four title rules still disagree on 7 of R1's 8 pairs
(R1's probe re-run unchanged) — **holds**. (2) The 5 split films are each one row now, merged
by Mark's identifying; unidentified owned films fell from 210 to 1 (set aside, not a film) —
**gone**, so the lookalike check stays only as cheap insurance for the next import or
title-only add. (3) 0 owned copies share a barcode (6 carry one at all); the scan already says
"This exact barcode is already in the collection" but names no copy — **mostly gone**. (4) 9
copy-less rows from the 18 Sep refresh remain, each unidentified and holding only a copy binned
on 18 Sep, plus 3 of the same kind since — **holds**, and shows nowhere in the app.

**Acceptance, as amended 18 Oct (#280).** Each original criterion is kept or narrowed; none
dropped:
- One title-key module (`services/title_key.py`) with named strictness levels — `WORDS` (a
  page's words: "&" and "and", accents, apostrophes, numerals; order and article kept) and
  `TITLE` (a catalogue entry: brackets, a trailing year, edition words and library order
  removed, then folded and its leading article dropped) — built from T9's `fold`, which moves
  there unchanged. Used by the catalogue's lookalike check (Search, and now the add form), the
  spec page check, the Letterboxd and refresh index, and review finding; T9's `compare` reads
  the same `fold`. `canonical_title`, Letterboxd's `normalise_title` and reviews' `normalise`
  are gone, and the spec check's "&" patch with them. R1's pair table, with namesake and
  article cases, is the test.
- A dry-run diff of old against new keys over every live title lists, per site, each pair of
  live films whose sameness changes; identification's own comparison is unchanged by
  construction, so 0 identifications move, or the diff lists each for Craig.
- The add form, whether the film came from the search or a barcode, says "you may already
  own this" when an unidentified owned title has the same `TITLE` key and no other year:
  Search's check, shared.
- A barcode already on an owned copy is named before another copy is added: which copy (film,
  formats, place), that a box holding two formats is one copy (#101), and a link to it.
- The leftover rows are listed with their count after the merge and removed only at Craig's
  word, never in the merge.
- **Guard (CI):** the pair table, and a test that each site gives the table's answer.
- Tests. Gate green.

**The criteria as written on 12 Oct:**

**Found 11 Oct:** four title rules (the catalogue matcher, T9, the Letterboxd matcher, review
finding) disagree on 7 of 8 pairs and are patched per site; 5 films are split across two rows
(*Sorcerer* wanted while owned as a download); the add form and the barcode flow mark "in
collection" by TMDB id only, so an unidentified twin is invisible; two copies of one film were
added under one barcode; 8 film rows with no copies were left by the 18 Sep refresh.

**Acceptance (12 Oct, superseded by the amended list above):**
- One title-key module with named strictness levels, built from T9's comparison (numerals,
  both sides of a colon, "&" and "and", accents, leading articles), used by all four sites; the
  per-site patches are gone; R1's pair table is its test.
- An identify dry-run diff shows no identification moves, or lists each move for Craig.
- The add form and the barcode flow use Search's lookalike check (unidentified owned titles)
  for "you may already own this".
- A barcode already on a copy warns before another copy is added (#101's combo).
- The 8 leftover rows are removed at Craig's word, with the count shown first.
- **Guard (CI):** the pair table.
- Tests. Gate green.

### ~~X11~~ — Wanted: shop prices shown, alerts without a limit 🟡 — **shipped 18 Oct (#281)**
**Covers MK47-05 (Medium).** Mid tier · high. Sitting 5, first.

**Found 11 Oct:** 1 of 10 wants has a price limit, and a shop alert needs one; shop prices are
stored nightly and shown nowhere; the three Shopify shops answer Cloudflare 429s to every
request, costing 28–31 minutes a night.

**Acceptance:**
- The Wanted page shows each want's latest price per shop, with its date.
- A want with no price limit alerts on a shop price under the film's usual (V8's).
- A shop that refused every request for a week is asked weekly, not nightly, until
  `OWNER-ACTIONS.md` 28; a nightly run takes minutes, not half an hour.
- Tests. Gate green.

**Re-measured 18 Oct, read-only against live (nothing built yet; waits for Craig's go).** What
still holds, and what changed since 11 Oct:
- *Holds:* 1 of 10 active wants has a limit (Cross of Iron, £14); 8 of 10 name no format. No
  API or screen shows a stored shop price. The nightly run took 26–29 minutes on every night
  from 3 to 18 Oct (2 minutes before 3 Oct); 25–28 refusals a night, each waited 60 s.
- *Changed:* no shop refuses **every** request. On each of the last 9 nights 101 Films,
  Powerhouse and Second Sight each had 5–10 of 10 wants refused twice, but each also had a
  retry get through on some nights (Second Sight priced a want on 18 Oct, Powerhouse on 15 Oct,
  101 Films on 13 Oct). Read literally the weekly criterion matches no shop today.
- *Changed:* the shops now give 1–2 prices a night, not 5–7. Zavvi has priced nothing since 12
  Oct (`no_results` on every want since; 74 checks before). Not X11's to fix; noted for Craig.
- *Changed:* `retailers.scrape_frequency` already exists and the admin screen edits it, but
  `run_scrape` never reads it, and every live shop holds the default `weekly`. Making the
  runner honour it as it stands would move Zavvi and Arrow to weekly too.
- *Changed:* V8's "usual" exists as `ebay_price_refs` per film and format (fresh for 14 days;
  all 10 wants' films were last priced 12 Oct, so they go stale on 26 Oct unless the scan
  refreshes them). A want with no format has no usual to compare against until the format is
  read off the shop's own listing, as `ebay_watch/usual.py` does.

**Amended criteria (the original wording kept above; each change stated):**
- The Wanted page shows each want's latest price per shop, with its date. *(unchanged; adds the
  listing's title and link, so a "Limited Edition" price is not read as the standard disc.)*
- A want with no price limit alerts on a shop price under the film's usual (V8's). *(Amended:
  "usual" is the stored usual for the format and standard edition of the listing the shop
  priced; no stored fresh usual means no alert, and nothing calls eBay from the shop check.
  An alert still fires only on the way down, as a limit's does. A want with a limit is as
  before.)*
- A shop that refused every request for a week is asked weekly... *(Amended, pending Craig's
  choice: "refused every request" becomes "refused at least half of a night's requests, twice
  each, on each of its last seven asked nights", which the three shops meet today. Weekly means
  the scheduled check skips it for six nights; "Run now" still asks every shop. The mechanism
  (a counter column on `retailers`, or the runner honouring `scrape_frequency`) is Craig's
  choice at the go: either way the shops start nightly and the first weekly skip comes after
  seven refused nights, unless he says to seed it, which writes live rows.)* A scheduled run
  without those shops takes about 3 minutes.
- Tests. Gate green. *(unchanged)*

**Acceptance: met in code, criterion by criterion (18 Oct, #281).** Shop prices with dates and
links on the Wanted card (web and API tests; seen at 375 px against a seeded throwaway
database). No-limit alert under the stored usual: eight cases (under, at and over, no ref,
stale ref, other format, limited edition, once per drop) plus a limit's unchanged. Weekly ask:
the rule, the counter, the skip without a request, "Run now" asking every shop, and a night
that answers resetting it. **Not yet seen live:** every shop's counter starts at 0, so the
half-hour night ends only after the seventh scheduled refusing check (about 26 Oct), unless
Craig says to seed it. Migration 060 adds `retailers.refused_nights`; both read-only roles
already read the table, and the grant is repeated for the column. Gate: ruff, mypy, API pytest
(2,372 passed, the two known stale-edit tests failing on a throwaway pgserver as on `main`, 9
skipped), `pnpm -r test` (631 web), shared typecheck and build, web lint (10 warnings, none
added), typecheck and build. OpenAPI snapshot regenerated.

### X12 — Polish and terms 🟡
**Covers UX48-05 (Medium), UX48-06, UX48-07, CT46-06, CT46-07, DS44-06 and the rest of CR43-08
(Low).** Mid tier · high. Sitting 5, after X11.

**Acceptance:**
- Home's "Films owned" counts films with a copy (1,869 on 11 Oct, not 1,891); copies read
  "1,889: 1,466 discs, 422 downloads"; the two "Digital" figures say what each counts.
- One date helper ("11 Oct", "11 Oct 2026") across screens; the movie-night shortlist reads
  title, year and poster from the film; a match is stored on the session and shown on the night
  page; a copy's shelf is printed once.
- Labels and badges at least 12 px; list links padded to 44 px; the dark primary button at
  least 4.5:1; axe-core passes on the screens R6 measured.
- JSON answers compressed; the Archive list selects only the columns it shows, and its first
  screen renders before the rest.
- TMDB's logo and "not endorsed" notice in Settings; the JustWatch credit under watch
  providers.
- A spec lookup's Brave results are deleted once it is decided (the accepted address kept);
  TMDB fields older than 150 days are refreshed inside the calendar refresh, before 8 Mar 2027.
- Completion sets count the top ten billed and drop shorts and compilations; the refresh is
  re-run.
- The dead Supabase-era `/migrations/001_profiles.sql` is deleted; `*.xlsx` is ignored by git;
  `DECISIONS.md`'s duplicate #28 is noted; `group-start.md`'s "close-out is explicit (#13)"
  is corrected to #24.
- A "Tell Craig" line on Mark's You page lands in X2's attention row.
- Tests. Gate green.

**Re-measured 18 Oct, read-only against live and the code (nothing built; waits for Craig's
go on the split below).** What holds, what has moved, what has gone:
- *Gone:* `AGENTS.md`'s stale summaries and `docs/agent-commands/README.md`'s "never automatic"
  (CR43-08's first half): both already read correctly. The API's "Films" count already counts
  films with an owned copy (X5, #269); only the labels remain.
- *Moved:* live counts are 1,923 copies (1,335 discs, 588 downloads) over 1,899 films with a
  copy, not 1,889 / 1,466 / 422 / 1,869. "Digital" is 588 in Formats (copies carrying the
  download format) and 454 in Where they live (copies kept in the Digital section).
  Criterion 1 is written as "copies N: discs, downloads" with the live numbers, not those of
  11 Oct.
- *Holds:* no JSON compression; 80 date-formatting sites across the web (several forms); 18
  `text-[9-11px]` sites; no TMDB logo or "not endorsed" notice and no JustWatch credit; root
  `/migrations/001_profiles.sql` exists and nothing reads it; `*.xlsx` is not ignored (the two
  untracked spreadsheets are the proof); `group-start.md` still says "(#13)"; `DECISIONS.md` has
  two #28s; no match is stored on a movie-night session; nothing tells Craig from Mark's You
  page (X2's `/attention` reads the daily check only).
- *Holds, live data:* Brave results kept on decided lookups: 10,306 on 851 done lookups, 850 of
  them the accepted address, so **9,456 would be deleted** (the 5,210 on the 422 lookups
  still needing a person stay); TMDB fields: none older than 150 days yet (oldest 8 Sep,
  1,051 films that day; first crosses 150 days on 5 Feb 2027), 17 films with a TMDB id and
  no sync date; completion sets: 40 (20 and 20), all last refreshed 8 Sep (Bess Flowers 353
  members, Christopher Nolan 19), `candidate_people` still counts any billing position.

**X12 is more than a day (about three), so it is split into three batches, each closed out on
its own, in this order** (proposed 18 Oct; amended here, not dropped, criterion by criterion):
- **X12a, counts, dates and the movie night** (UX48-05, the "Tell Craig" line) — **shipped 18
  Oct (#282)**: Home's labels
  and the two Digital figures; one date helper across the 80 sites; the shortlist reading title,
  year and poster from the film; a match stored on the session (migration) and shown on the
  night page; a copy's shelf once; the "Tell Craig" line into X2's attention row. About a day.
- **X12b, phone polish and speed** (UX48-06, UX48-07) — **shipped 18 Oct (#283)**: 12 px floor, 44 px list links, the dark
  primary button at 4.5:1, axe-core on R6's screens (the rig is on this Mac), JSON compression,
  the Archive list's columns and first screen first. About a day.
- **X12c, terms and tidying** (CT46-06, CT46-07, DS44-06, CR43-08's rest) — **shipped 18 Oct (#284; fix
  `e109b98`); both live steps ran at Craig's word the same day**: TMDB's logo and
  notice, the JustWatch credit, Brave results deleted once decided, the 150-day TMDB refresh,
  completion sets by top ten billed without shorts, the dead file, `*.xlsx`, #28, group-start.
  About a day; **two live steps at Craig's word, count first:** deleting 9,456 Brave results,
  and re-running the completion-set refresh (40 sets).

## Group Y — Mark's requests, planned 13 Oct

**Planned 2026-10-13 from Mark's request, relayed by Craig:** edit discs after adding them, and
move them between shelves. Craig's answers the same day (#264): Mark edits and moves copies,
Mark deletes them too, and moving several discs at once is its own batch. **Criteria authored
2026-10-13**, so `DECISIONS.md` #54 does not apply. Model tiers are Group V's. Lands as Group W
did: a `feat/` branch, a pull request, CI green, a merge commit, production `/api/v1/health`
reporting the merge SHA with `db: ok`.

| Batch | Covers | Size | Gate | Claude Code | Codex |
|---|---|---|---|---|---|
| ~~Y1~~ | ~~Mark edits, moves and deletes copies~~ (`4840711`) | ~~🟢~~ | **shipped 13 Oct** | ~~top tier · high~~ | ~~top tier · High~~ |
| ~~Y2~~ | ~~Move several discs at once, from anywhere~~ (`e0b5bad`) | ~~🟡~~ | **shipped 13 Oct** | ~~top tier · high~~ | ~~top tier · High~~ |
| ~~Y3~~ | ~~TV series identified from TMDB, and the ones matched as films found~~ (`ef62257`) | ~~🟡~~ | **shipped 15 Oct** | ~~top tier · high~~ | ~~top tier · High~~ |
| ~~Y4~~ | ~~Mark settles the doubts from the film page~~ ([#81](https://github.com/CraigR973/mcu-app/pull/81), #276) | ~~🟡~~ | **shipped 16 Oct** | ~~top tier · high~~ | ~~top tier · High~~ |
| ~~Y5~~ | ~~Mark's 16 Oct points: series discs added and moved, Film Noir, a disc added by its title~~ (#277) | ~~🟡~~ | **shipped 17 Oct** | ~~top tier · high~~ | ~~top tier · High~~ |
| ~~Y6~~ | ~~Doubts on a film with no copy~~ (#279) | ~~🟢~~ | **shipped 18 Oct** | ~~top tier · high~~ | ~~top tier · High~~ |

*Why those efforts.* Both change who may write the collection. Y2 adds a write endpoint with
partial success and one audit row per copy, and its stale-edit handling is #42's rule applied
to many rows.

### ~~Y1 — Mark edits, moves and deletes copies~~ 🟢 **shipped 2026-10-13 (`4840711`, [#59](https://github.com/CraigR973/mcu-app/pull/59))**
**Acceptance: met.** `PUT` and `DELETE /collection/{id}` take either person; a test has Mark
move a disc to Craig's house and delete it, with both audit rows naming him, and a second has
him refused a restore (403) that Craig's succeeds. The film page shows him Edit copy, Mark
damaged, Add a copy and the upgrade prompt, and still hides the eBay check, the sale panel,
photo uploads and the item history. Move to trash asks first. Browser check at 375 px as Mark
by #169's method (stub API in the scratchpad, `.env.local` deleted after): moved Front 2nd →
Back Top, the `PUT` carrying `baseUpdatedAt`; two-tap delete. Local gate green (API 1,268
passed, 706 skipped without Postgres; web 564; shared 137); CI green first time, pytest 1,974
passed against Postgres with none skipped. The OpenAPI snapshot changed in two descriptions
only. Production reported `4840711` with `db: ok` and every field `configured`, and the web's
`/version.json` the same commit. **Open:** Mark trying it on his phone; asking him whether he
moves whole shelves decides Y2.


**Covers Mark's request.** Since #155 Mark can add a disc but not correct it, and a disc's
location is its section and shelf on the same edit form, so he could not move one either.

**Acceptance:**
- `PUT /collection/{id}` and `DELETE /collection/{id}` take either person (`CurrentUser`).
  Each change writes an audit row naming the person who made it.
- Still Craig's, and still refused to Mark with 403: listing the Trash, restoring from it,
  the audit log, retailers. A test proves Mark deletes a disc and cannot restore it, and
  Craig can.
- The film page shows Mark Edit copy, Mark damaged, Add a copy and the upgrade prompt. It
  still hides from him the live eBay check, the sale panel, photo uploads and the item
  history.
- Move to trash asks before it deletes, for both people. Mark's confirmation says only Craig
  can bring the disc back.
- Mark's edit goes through the same offline-aware path as Craig's, `baseUpdatedAt` included.
- Tests, API and web. Gate green. Browser check at 375 px as Mark: edit a copy, move it, ask
  to delete it.

### Y1 follow-up — Mark's first feedback, fixed 2026-10-13 (`2ef3b8a`, [#63](https://github.com/CraigR973/mcu-app/pull/63))
Both on 12 Angry Men (`DECISIONS.md` #266). **A shelf-only edit kept the old text**, so the film
page showed two places: the copy form now clears the text for a new shelf as it did for a new
section, and the API recomposes text that names a different place from the pickers. Read-only
check: 1 of 1,885 live discs disagreed, this one. **The delete question hid its own Yes** below
a phone's fold with Save in its place, and nothing was deleted: the footer is now only the
question, "Yes, move to trash" and "Keep it". Two API tests, a CopyForm interaction test, the
film page's delete test extended. CI green first time; production reported `2ef3b8a`.

### ~~Y2 — Move several discs at once, from anywhere~~ 🟡 **shipped 2026-10-13 (`e0b5bad`, [#61](https://github.com/CraigR973/mcu-app/pull/61))**
**Acceptance: met.** A Move discs page in The archive's menu for both people; W3's finder
extracted to `FilmFinder` and shared with Loans (its 4 tests unchanged and green). A film with
one disc goes straight into the tray, one with several asks which. The tray lives in
`localStorage` on the phone. `POST /collection/move` takes up to 200 discs with a required
`baseUpdatedAt` and a place each, answers `moved` / `unchanged` / `stale` / `not_found`,
resolves every place before writing, and writes one `update` audit row per disc moved; five
Postgres tests cover the viewer's move with audit rows, partial success, an exact undo
including free text, a bad section writing nothing, and the duplicate and ceiling refusals.
Browser check at 375 px as Mark by #169's method: Heat added by search, Alien by a typed
barcode with its two discs to choose from; three moved (two moved, one already there); "Move
them back" sent each disc's own previous place with its new version. The check found two
wording faults, fixed before the merge: the report now names the disc ("Alien (DVD)"), and the
empty button reads "Move discs". The route pin (`test_health.py`) and the nav list's tests
gained the new route and destination. Local gate green (API 1,268 passed, 711 skipped without
Postgres; web 568; shared 139); CI green first time, pytest 1,979 passed with none skipped.
**Open:** Mark using it on his phone, the camera scan included (the browser check typed the
barcode; the camera path is W3's, unchanged).


**Covers the rest of Mark's request.** Rewritten 13 Oct at Craig's word (#265): the discs come
from anywhere, not from one shelf, so the first draft's "filter to a shelf, then select" is
replaced by a tray. **Scanning included**, at Craig's choice, knowing a scan names the film,
not the copy, for discs with no barcode stored.

**Acceptance:**
- **A Move discs page**, in the archive's menu for both people. Find a disc by searching your
  films or scanning its barcode, with the finder Loans' "Lend or borrow" uses (W3), shared
  rather than copied.
- **Copies, not films.** A film with one disc on the shelf goes straight into the tray and the
  finder is ready for the next. A film with several asks which, each shown with its format,
  edition and place.
- **The tray** lists each disc with where it is now, keeps its picks across searches and
  visits on that phone, and takes a disc out or clears.
- **One place for all of them.** Section from the whole vocabulary (V4), then a shelf where the
  section has any. One request.
- **Partial success.** `POST /collection/move` takes up to 200 discs, each with the `updatedAt`
  it was picked at and its own place. It answers per disc: moved, unchanged (already there,
  nothing written), stale (changed elsewhere since it was picked, left alone, #42), or not
  found (deleted, sold or unknown). A stale or missing disc does not stop the others. Every
  place is resolved before anything is written, so an unknown section refuses the whole
  request. Its own response shape, as #6 allows.
- **Audited per disc.** One `update` audit row per disc moved, naming the actor, with the
  edit's own diff.
- **Either person**, as Y1 made editing.
- **The report** says how many moved and where, which were already there, which changed on
  the other phone (and where they are now; they stay in the tray at their new version), and
  which are no longer in the collection.
- **Move them back** returns each moved disc to its own previous place, free-text location
  included, through the same endpoint.
- **Online only.** Offline the button is off and says why; the tray waits on the phone.
- The Archive, the facet counts and each film's copies refresh after a move.
- Tests: the endpoint's cases against Postgres (partial success, undo exact, a bad section
  writes nothing, one disc named once, the ceiling); the page's one-disc, several-disc, report,
  undo and offline cases. Gate green. Browser check at 375 px as Mark: find two discs, move
  them, see the report, move them back.

### ~~Y3 — TV series identified from TMDB, and the ones matched as films found~~ 🟡 **shipped 2026-10-15 (`ef62257`, [#75](https://github.com/CraigR973/mcu-app/pull/75))**
**Acceptance: met, but for the one check only production can make.** Migration 056 adds
`movies.tmdb_tv_id` and `identify_lookups.media_type`; it went up, down to base and up again
locally and in CI. Nine Postgres tests in `test_tv_series.py`: Mark identifies a set-aside series
from its page (series offered, its own id, cast, creators, genres filed under War, the alias,
the audit's `tmdbTvId`, gone from "Still to identify"); a film corrected to a series and back; a
second copy merged into the row holding the series; Craig undoes one from the Identify films page,
and the undo refuses a series identified again since; a series leaves Craig's queue and cannot be
set aside; streaming from the series providers; TMDB's 404 changes nothing; a card says `tv`.
Seven in `test_series_check.py`: the rule (Band of Brothers named, Fargo left alone, a "TV"
grouping or a series spreadsheet title enough alone), failures noted, the report escaped, and the
HTTPS path's compiled SQL the same rows as the session's. Web: the panel's series group first and
a series chosen by its own kind, the not-a-film note, no Letterboxd link for a series, the card's
tag; shared: an answer from before Y3 still parses. Browser check at Pixel 7 as Mark against a
seeded database and a stand-in TMDB: Broadchurch identified from "Still to identify", Band of
Brothers corrected from the 1998 film to the 2001 series, both cards "TV series", the count 2 → 1.
Local gate green (API 2,101 passed with Postgres, none skipped; web 592; shared 143); CI green
first time on the PR and on `main`. Shipped with #272's two fixes, the same feedback's points 3
and 4. **Production:** Craig read `/api/v1/health` reporting `ef62257` and `/health/ready` with
`db: ok` and every field `configured`, and `version.json` the same commit; this session's network
policy refused both hosts. **Open:** the first live series identification, the check of TMDB's
real `/tv/{id}` answer (no TMDB key here); Mark working through the series; Craig's read-only
`find_series_as_films` run (`OWNER-ACTIONS.md` item 31).


**Covers Mark's feedback of 15 Oct, points 1 and 2** (`OWNER-ACTIONS.md` item 31, built at
Craig's word the same day). The 12 titles left under "Still to identify" are series; T9 set 34
more aside as TV (#214) because the app matched films only; and some series were matched to a
film of the same name (Band of Brothers, 11.22.63). Lands on `claude/brave-tesla-4y6zvv` with
#272's two fixes, through a pull request, as Group Y does. **Criteria authored 2026-10-15.**

**Acceptance:**
- **A series has its own TMDB id.** Migration 056 adds `movies.tmdb_tv_id` (unique) and
  `identify_lookups.media_type` (`film` or `tv`). `tmdb_id` stays a film's only: TMDB numbers
  films and series separately, and about 40 modules read `tmdb_id` as a film's. Both tables are
  granted to `mcu_readonly` and `mcu_backup` whole, so the new columns need no grant, and
  neither holds a credential.
- **Identify a series from its page**, either person. `GET /movies/{id}/candidates` returns
  TMDB's series beside its films (`seriesCandidates`, up to 5, each with its first-air year);
  `POST /movies/{id}/identify` takes `mediaType: "tv"`. A series fills in title, first-air year,
  overview, poster, backdrop, rating, genres (TV genres also filed under the film genre they
  match, so the genre filter finds them), IMDb id, trailer, cast and creators, with `is_tv`
  true, so values keep pricing it by the series rules. It is audited, keeps the title it
  replaced as an alias, merges into a row that already holds the series, and undoes from the
  Identify films page as a film's identification does.
- **A film corrected to a series, and back.** "Correct match" offers series too. Identifying a
  film row as a series clears its film id, and the reverse clears the series id; undo restores
  either.
- **"Still to identify" and the badge** count a film identified when it has either id, and
  list the 34 set aside as TV, since they can now be identified. A title set aside as not a
  film stays out. Craig's Identify films queue and its counts leave out a series identified.
  The identify panel shows series first for a title set aside as TV or already a series.
- **A series' page:** "TV series" on its card and list row; streaming offers from TMDB's series
  providers; no Letterboxd link and no price alert, which are films' (unchanged, as before Y3).
- **Finding the series matched as films:** `src.scripts.find_series_as_films`, read-only (a
  `READ ONLY` transaction, closed before TMDB is asked), checks every identified owned film
  against TMDB's series index and reports the suspects with a link to each film's page: a series
  of the same title (`titles.compare`, `same_title`) that has at least five times the film's
  votes and at least 50, or a disc grouped "TV", or a replaced spreadsheet title in T9's series
  words. It changes nothing; Mark or Craig correct each from its page.
- Tests: the migration up and down; identify a series, merge into one, undo, correct a film to
  a series and back, against Postgres; the candidates' series; the filter, badge and queue
  counts; the detection rule on stand-in TMDB answers; the panel's series group and the card's
  tag. Gate green. Browser check at Pixel 7 size as Mark: identify a set-aside series from its
  page against a stand-in TMDB.
- **The TMDB series payload is not checked against a real answer here:** the cloud session has
  no TMDB key. The model follows TMDB's published `/tv/{id}` shape with every field optional,
  and the first live identification (Broadchurch) is the check.

### Y3 follow-up — the series pass, built 2026-10-15 at Craig's word
`DECISIONS.md` #274. Craig asked for #273's two steps to be done for him; this session could reach
neither TMDB nor the live database, and he chose a pass he runs at the Mac. `src.scripts.
identify_series`: a read-only dry run proposes a TMDB series for each title "Still to identify"
(the Archive's rule, moved to `services/identify/waiting.py`) where TMDB leaves no doubt, and
writes a plan and a report; `--apply` identifies exactly that plan, re-checking each title, audited
`auto`, undoable, never merging. Eight tests in `test_series_pass.py`, two against Postgres; they
caught a would-merge title reading its holder's name after the rollback had expired it. Local gate
green (API 2,109 passed with Postgres; web 592; shared 143). **Open:** Craig's sitting at the Mac,
`OWNER-ACTIONS.md` item 31.

### ~~Y4 — Mark settles the doubts from the film page~~ 🟡 **shipped 2026-10-16 ([#81](https://github.com/CraigR973/mcu-app/pull/81))**
**Acceptance: met, criterion by criterion; production in the close-out.** Five Postgres tests in
`test_mark_settles_doubts.py` (the filter, flag and facet; every doubt on the film page with its
copy and proposal; Mark keeps, audited as him, and Craig sees and undoes it; the undo refused
once the film changed; Mark searches and moves one copy, and is still refused the queue, the
doubts list, the overview, the recent list, undo and correcting a doubt). Web: the filter's
option and chip, the card's flag, the film page's rows and actions for Mark, a kept row with
Mark's name. Two X9/Y1 web assertions changed with #276, flagged in the PR. Local gate green
(API 1,388 passed, Postgres tests skipped on the Mac; shared 149; web 611); the identification
and health tests (63) also ran against a throwaway local Postgres. Browser check at 375px against
seeded local data: Mark filtered "In doubt (2)", kept one, opened Move only this copy; Craig saw
"kept as right · Mark" and undid it ("In doubt" 2 → 3); no console or server errors.

**Asked by Craig, 16 Oct, after item 32 raised 384 doubts:** "can we add them for Mark to
verify in the app?" He chose the full version and said go the same evening (#276). Mark has
worked through the unidentified films from their pages (#271–#273); the doubts were Craig's
alone, on Identify films. Top tier · high: it opens three Craig-only routes to Mark. **Criteria
authored 2026-10-16.**

**Acceptance:**
- **Mark finds them.** The Archive's identification filter offers "In doubt (N)" beside "Still
  to identify": identified films with an open doubt. `GET /movies?inDoubt=true` and the facets'
  `inDoubtMovieCount`; each list item carries `inDoubt`, and a card or row says "In doubt".
- **The film page lists every open doubt**, one row each, with its note, the copy it names and
  T9's proposal where it has one, where it showed only the oldest.
- **Either person settles one there:** **It's right** (keep), **Correct match** (already both,
  #273; settles every doubt), and **Move only this copy** where the doubt names one copy of a
  film with others. Keep, move and the TMDB search the move uses open to any signed-in person;
  each audit row carries who. The rest of Identify (queue, doubts list, recent, undo, set
  aside) stays Craig's.
- **Craig can see and undo Mark's decisions:** a kept doubt is listed under Recently identified
  ("kept as right") with who, and its undo opens the doubt again, refused once the film has
  changed since. Every recent row shows who.
- **Guards:** Postgres tests that Mark keeps and moves, audited as him; that he is still refused
  the rest of Identify; the filter, facet and flag; the film page's list; a keep undone and the
  refusal. Web tests for the filter, the flag, the film page's actions for Mark and a kept row.
- Tests. Gate green; production `/api/v1/health` on the merge SHA with `db: ok`.

### ~~Y5 — Mark's 16 Oct points~~ 🟡 **shipped 2026-10-17**
**Acceptance: met, criterion by criterion; production in the close-out; the backfill waits for
Craig (item 33).** Nine Postgres tests in `test_y5_series_noir_title.py` (series apart on the
add form, page two read; a series made once then found, the duplicate prompt, a trashed one
restored; two references refused; a copy moved to a series as Mark, the doubt settled, the
repeat refused, Craig's undo removing the series; a move to a held series, and a move with no
media type a film's; keywords stored on an add; `keywordId` on `/movies` and a saved
collection; the backfill's dry run, apply, 404 and changed row; a title-only add set aside as
Mark, off "Still to identify", found again) and twelve unit tests in `test_y5_units.py`.
Migration 059 up, down and up on a throwaway pgserver with both roles present: both granted
`SELECT` on the column, neither `UPDATE`. Web: the add form's series, title-only and barcode
cases and a pre-Y5 answer; the move panel's series and opened search; Identify films' series
move; Film Noir's option, place, chip and clearing; the saved filter and its words. One API
assertion gained the new key (`test_smart_collections_api.py`, the wire carries every filter,
as T3's runtime did); the two TMDB fakes gained `search_tv`. Local gate green (API 1,400
passed without Postgres; 2,163 passed against pgserver, bar the two stale-edit tests that fail
there on `main` too; shared 152; web 622). TMDB checked live for the three: *Life* → tv 16946
first of five, *Tinker Tailor* → 35430, *Name of the Rose* → 86343. Browser check at 375px
against seeded local data and live TMDB: Mark filtered Film Noir (3 of 8); opened each
doubt's move already searched; moved Tinker Tailor's Blu-ray to the 1979 series (made with its
keywords); added Band of Brothers as a series and *A Day in the Life* by its title; Craig saw
"one copy moved · Mark" and undid it (series gone, both copies back, doubt open); Identify
films offered BBC's *Life* to move. No server errors. Found and fixed on the way: overviews
were never clamped on the add form (`block` overrode `line-clamp`), and the series sat below
twenty films, so a "N TV series, below ↓" link jumps to them.


**Asked by Mark through Craig, 16 Oct; Craig approved all three parts the same day (#277).**
Mark found three series discs catalogued on the same-named film beside a right copy (BBC's
*Life* Blu-ray on *Life* (2017), the 1979 *Tinker Tailor* Blu-ray on the 2011 film, the 2019
*Name of the Rose* Blu-ray on the 1986 film), each with an open re-check doubt naming the copy,
and "Move only this copy" and the add form offer films only. He asked for a Film Noir filter;
Craig chose TMDB's keyword 9807 "film noir" over IMDb's genre and the sheet's groupings (224 of
the 1,850 identified owned films carry it; 35 of the 48 sheet "noir" groupings). And John
Krish's *A Day in the Life* (BFI Blu-ray) is not on TMDB as one title, so it cannot be added.
Top tier · high: it adds a migration, a live backfill and a third and fourth way to name a
film on the add form. **Criteria authored 2026-10-16.**

**Acceptance:**
- **Series on the add form.** `GET /tmdb/search` answers TMDB's series in their own list
  (`series`, up to 5, ranked by T9's series rule, each saying whether the collection holds it);
  `results` stays films, so an app cached before Y5 never offers a series as a film.
  `POST /collection` and `GET /collection/duplicate-check` take `tmdbTvId`: the copy goes on
  the collection's row for that series, or one made from TMDB's record (metadata and credits as
  Correct match writes them), restored from the Trash as a film's is. The duplicate prompt
  holds for a series as for a film.
- **Series for "Move only this copy".** `GET /identify/films/{id}/search` answers
  `seriesCandidates` beside `candidates`; `POST /identify/copies/{id}/move` takes
  `mediaType: "tv"`, moving the copy to the collection's row for that series or one made from
  TMDB's record. The audit row names both ends, the doubt about the copy is settled, and the
  undo on Recently identified puts it back and removes a series row nothing else points at.
- **One tap from the doubt.** A doubt's "Move only this copy" opens already searched, on the
  title the doubt was raised from (the sheet's, carried as `searchHint`), and lists series
  marked "TV series" beside films, so moving the copy is the next tap. Identify films' doubt
  card offers the same series moves from its search. Checked against TMDB for
  the three: *Life* → tv 16946, *Tinker Tailor* → tv 35430, *Name of the Rose* → tv 86343, each
  offered. The three moves themselves are Craig's, in the app.
- **Film Noir.** Migration 059 adds `movies.tmdb_keyword_ids integer[]`, null meaning not
  fetched, granted to `mcu_readonly` and `mcu_backup` in the guarded block. `get_movie_full`
  and `get_tv_full` append `keywords`; `movie_metadata_values` and `tv_metadata_values` set the
  ids (null when the record carries no keywords block, an empty list when TMDB has none), so
  every add, identification and move fills it. `GET /movies?keywordId=` filters by it, and a
  saved collection's filters carry `keywordId`. The Archive's genre filter offers "Film Noir"
  (keyword 9807), with its chip, beside the genres.
- **The backfill.** `src.scripts.fill_keywords` fills the column for live identified films and
  series whose ids are null, one `/movie/{id}/keywords` (or `/tv/{id}/keywords`) call each, at
  8 a second; a dry run by default (it reads TMDB and reports how many would fill and how many
  are noir, writing nothing), `--apply` at Craig's word. Rerunnable: it touches only null rows,
  and a film TMDB no longer has is counted and left null.
- **Add by title.** The add form's search offers "Add “…” by its title" for a disc TMDB does not
  have. `POST /collection` (and the duplicate check) take `title` as a fourth reference: the
  copy goes on a new title-only film, set aside as not a film (audited, by whoever added it),
  or on the live title-only film already set aside under that title, so a second copy meets
  the duplicate prompt. Such a film is not on "Still to identify" and is not flagged
  "Identify". With a scanned barcode held, a series or a title-only add skips the barcode
  confirmation (the barcode still goes on the copy, which the next scan finds).
- **Guards:** Postgres tests for adding a series (new and existing), the duplicate prompt for
  one, moving a copy to a series and undoing it, the series search answers, the keyword filter,
  the backfill's dry run and apply, adding by title (new, reused, kept off "Still to
  identify"), and the migration's grants; unit tests for the metadata translation. Web tests
  for the add form's series and title-only adds, the move panel's series and opened search,
  the genre filter's Film Noir and its chip. Browser check at 375px against seeded local data.
- Tests. Gate green; production `/api/v1/health` and `version.json` on the merge SHA with
  `db: ok`. Then the backfill waits for Craig's word.


### ~~Y6 — Doubts on a film with no copy~~ 🟢 **shipped 2026-10-18**
**Acceptance: met, criterion by criterion; production in the close-out.** Six Postgres tests in
`test_y6_doubts_without_copy.py` (the only copy binned, then restored, with the daily check;
the named copy binned beside another; sold and unsold; a doubt naming no copy as each copy
goes; a named copy on another film; two doubts on one film counted once, the three counts
agreeing). One existing test changed its setup, not its assertion: the daily check's doubt in
`test_identify_doubts.py` was on a film with no copy, exactly what #279 hides, so it gained a
DVD. Shared and web tests for `films` and the header's words; the OpenAPI snapshot regenerated.
Local gate green (API 1,401 passed without Postgres; 2,174 passed against a throwaway pgserver,
bar the two stale-edit tests that fail there on `main` too; shared 153; web 624). Browser check
at 375px against seeded local data: Identify films read "Identified, in doubt 3" and "In doubt
(3 films, 4 doubts)", the Archive "In doubt (3)"; binning the documentary's only disc made it
2 and "2 films, 3 doubts"; restoring it from the Trash brought back 3 and the film page's
doubt with its copy. No console or server errors.


**The fault, 17–18 Oct.** A re-check doubt named a copy that #278's plan then binned (the old
Ghostbusters 2 disc, catalogued on *Time Is But a Window: Ghostbusters 2 and Beyond*). The film
had no owned copy left, so the Archive's "In doubt" filter, its search and the film page never
showed it, while Identify films' overview still counted it and its doubts list could only show
it with 0 copies. Craig could not find it anywhere; it was cleared by hand on 18 Oct
(`settle_doubts`), so live data has no open doubts. The cause: Identify films and the daily check
read "open, on a live identified film", while the Archive and the film page also need an owned
copy. **Craig chose option A, widened (#279), 18 Oct**, over settling the doubt when its copy is
binned (B). Top tier · high: it changes what five surfaces count. **Criteria authored
2026-10-18.**

**Acceptance:**
- **One rule for a doubt that shows** (`showing_doubt()` in `services/identify/doubts.py`): open,
  on a live identified film, and still about something owned. A doubt naming a copy shows while
  that copy is an owned copy of the film (not binned, not sold, still on that film); a doubt
  naming no copy shows while the film has an owned copy.
- **Every surface uses it:** Identify films' doubts list and its total, the overview's
  "Identified, in doubt", the daily check's fortnight-old count, the Archive's "In doubt" filter
  and count, the card and row flag, and the film page's list and flag.
- **Nothing is written when a copy goes.** Binning or selling the copy hides its doubt, by any
  path (the copy's Delete, the tray, `settle_doubts`, a merge, marking sold); restoring it from
  the Trash or unselling it shows the doubt again, as it was.
- **The counts agree.** The overview counts films, so it equals the Archive's "In doubt (N)";
  the daily check counts films whose showing doubt is a fortnight old, so it is never more. The
  doubts list says how many films and how many doubts when they differ
  (`IdentifyDoubtsResponse.films`, optional in the shared schema, so the web still parses an
  API from before Y6 while the two deploy).
- **Guards:** Postgres tests for a doubt whose copy is binned (film has no copy, and film has
  another copy), sold, restored from the Trash, and a film-level doubt whose last copy goes;
  the overview, the Archive count and the daily check agreeing; two doubts on one film counted
  once. Shared and web tests for the films count and its words. Browser check at 375px against
  seeded local data.
- Tests. Gate green (pytest without Postgres, and against a throwaway pgserver bar the two
  stale-edit tests that fail there on `main` too); production `/api/v1/health` and
  `version.json` on the merge SHA with `db: ok`. No live data step.

## Post-launch — sequenced, not scheduled

Revised 2026-09-07 by `DECISIONS.md` #16: all of Part D's drops are reinstated except 9.6.

| # | Batch | Tier | Claude Code | Codex | Status | Phases |
|---|---|---|---|---|---|---|
| ~~10~~ | ~~Architecture doc split + §17 reconciliation~~ | ~~🟢~~ | — shipped | — shipped | **shipped** | ~~Part C deferred half~~ | `d94a6b8` · `ARCHITECTURE.md` split off with §16 replaced by a pointer to this ledger; all 50 §17 rows carry a reconciled status; `session-log.md.txt` retired |
| ~~11~~ | ~~Notifications + push~~ | ~~🟢~~ | — shipped | — shipped | **shipped** | ~~6.1, 6.2, 5.11~~ | `36d3efa` + `69d263e` · Web Push on RFC 8291/8292 over one new dependency; three tables and an outbox that makes §6.1 observable — a disabled category leaves a `suppressed` row naming itself, quiet hours leave one due next morning. **Two debts paid**: §12.5's overdue-loan push (unmet since Batch 15) and Batch 9's dropped onboarding step. `VITE_VAPID_PUBLIC_KEY` is **no longer needed** — the API serves the key, derived from the private half (#114). Live: `push: configured` on `/health/ready`. **6.2 not met — needs two real devices** |
| ~~12~~ | ~~Box sets + smart collections~~ | ~~🟢~~ | — shipped | — shipped | **shipped** | ~~11.3, 11.4, 11.5~~ | `881f444` · 3 tables, 7 endpoints; a saved collection and the filter bar evaluate through one function; "Unwatched 4Ks from the 2010s" listed 40 real films in the browser |
| ~~13~~ | ~~Completion sets~~ | ~~🟡~~ | — shipped | — shipped | **shipped** | ~~11.1, **11.2**~~ | 40 sets built live from TMDB, 0 errors; Hitchcock 12 of 61 (TMDB returns 65 director credits, 4 are screen tests); **"add to wanted list" dropped — Batch 18 owns it** |
| ~~14~~ | ~~Stats + export~~ | ~~🟢~~ | — shipped | — shipped | **shipped** | ~~13.1, 13.2, 13.3, 13.4~~ | stats **344 ms median** against live Neon (criterion: <1s); CSV/JSON/HTML export all 1,857 discs; **2 of 5 charts have no data and say so** |
| ~~15~~ | ~~Trash, audit UI, lending~~ | ~~🟢~~ | — shipped | — shipped | **shipped** | ~~13.5, 13.6, 12.5~~ | permanent delete proved on live data — row gone, cascade fired, **audit trail outlived its subject**, 1,857 discs untouched; **"overdue triggers a push" not met — Batch 11 owns push** |
| ~~16~~ | ~~Watch providers + recommendations~~ | ~~🟢~~ | — shipped | — shipped | **shipped** | ~~7.1, 7.2~~ | live: *North by Northwest* shows HBO Max + 6 rent + 6 buy in GB; **20 recommendations, 7 already on the shelf**; **"wanted" dropped — Batch 18 owns it** |
| ~~17~~ | ~~Release calendar + iCal~~ | ~~🟡~~ | — shipped | — shipped | **shipped** | ~~7.3, 7.4 — secret-token `.ics` URL~~ | live ingestion put **32 rows** in `release_calendar`, re-run idempotent; feed serves unauthenticated with hashed rotating tokens. **A security review found and closed a URL content-injection hole.** Apple Calendar check is an owner action |
| ~~18~~ | ~~Wanted list + retailers~~ | ~~🟢~~ | — shipped | — shipped | **shipped** | ~~5.1, 5.2 (full scope)~~ | §3.5 and §3.16 built; **four debts from Batches 13, 15, 16 and 17 paid**; 6 default retailers seeded, **0 configured — selectors are Batch 19's** |
| ~~19~~ | ~~**Scraper framework**~~ | ~~🔴~~ | — shipped | — shipped | **shipped** | ~~**5.3, 5.4**~~ | framework, nine built-ins, retry + auto-disable, SSRF-guarded fetcher, fixture tests. Page-shape checks (2026-09-09) verified **5 shops** and ruled out 4 permanently (#91); the runner's relative-URL and `written`-count defects were fixed then (#94). **Acceptance met 2026-09-09** (`DECISIONS.md` #111): all five shops `success`, zero failures, one or more `price_checks` rows each |
| ~~20~~ | ~~Price scraping + drop alerts~~ | ~~🟡~~ | — shipped | — shipped | **shipped** | ~~5.5, 5.6, 5.8~~ | `464e495` · `/scrapers/daily` is the whole schedule (#60 rules out an in-process timer) and **`scrape_runs` records every run** — the counts #112's corrected criterion is stated in, plus each failure with its retailer and reason. Drop alerts fire on the **transition** below `max_price`, not nightly while it stays there, and name any substituted format or edition. §5.8 rolls 90-day-old checks into `price_history_daily` and deletes them, in one transaction. **5.6 met 2026-09-10** — *"Cross of Iron is £12.99"* sent and delivered to a real device; the second person's copy correctly `suppressed` for `no_subscriptions`. **5.5 still open**: `cron-scrape` is applied and scheduled `0 3 * * *`, and the criterion is met by the first `scrape_runs` row reading `trigger=cron` |
| 21 | Price history charts | 🟢 | Sonnet 5 · medium | GPT-5.6 Terra · Medium | planned | **5.7** — needs 7 real days of data after B20 |
| ~~22~~ | ~~Deals feed~~ | ~~🟡~~ | — shipped | — shipped | **shipped** | ~~5.9, 5.10 — RSS **and** scraped sources~~ | `c190129` · **5.10 met; 5.9 built, its acceptance is the owner's** — a live run against real sale pages (`OWNER-ACTIONS.md` 1e). Net-new `deals` table (029), applied in production. The batch's risk note needed a **page-level** check, not a per-card one: Batch 19's strongest rule is "does the title match the film asked for" and a deals page has no film asked for, so `check_page_shape` replaces it with agreement across the page (#150). "Skip already-owned" is format-aware — an upgrade is never already-owned (#151). Sale-page **selectors** are Batch 19's verified ones; the **URLs** all ship `verified: False`, and four of the five enabled shops had none at all, so "≥ 3 retailers" was previously unreachable (#152). Found on the way: Zavvi's `url` selector points at an `<h3>`, so every deal would have been unclickable and collided on `''` (#153). CI red once on a **pre-existing flaky** SearchBar test, fixed on its own `fix/` branch (`92c96bb`) and merged first |
| ~~23~~ | ~~Specs — scraper + display~~ | ~~🟡~~ | — shipped | — shipped | **shipped** | ~~3.7, 3.8, 3.9~~ | #110's bounds are **enforced in code, not described**: exact-release-URL predicate, sequential 5s-spaced requests, `403`/`429`/`451` halts the whole integration to a **database row** nothing in the runner can clear, provenance columns on every derived row, and `DELETE /specs` to make it reversible. No price, rating or review is extracted — the parser reads an allow-list and a test proves the sets disjoint. Badges and filters shipped. **Live: 0 pages ever fetched**  **§3.7 was run on 2026-09-10 (`#121`) and found the scraper broken**: ten pages fetched, nothing extracted, because the parser looked for `<strong>` rows and the site serves `<span class="subheading">` sections — and `test_specs.py`'s fixture had been invented to match the parser, so eleven tests passed against markup the site has never served. A second bug surfaced on the re-run: one audio track stored where the page listed six, on a page that wraps them in a `<span>`. Both fixtures are captured pages now and a test asserts they stay captured (`#122`). **Met on the third pass: 10 rows of 1,857, 10 distinct URLs, no halt.** `apply_specs` checks `is_empty` first, so two broken passes wrote nothing at all.|
| ~~24~~ | ~~Barcode — scan + lookup~~ | ~~🟡~~ | — shipped | — shipped | **shipped** | ~~3.3, 3.4 — confirmation UI mandatory~~ | `590504d` · Scan-first mobile UI with typed fallback; GS1 check-digit guard; confirmed cache → exact owned barcode → eBay → TMDB resolution; duplicate warning and mandatory human confirmation before a mapping or disc is written. Production serves the merge with `db: ok` and `ebay: configured`. **Physical acceptance remains open by explicit owner deferral:** real-phone decode in <2 seconds, correct common-disc match and unknown-code manual fallback (`OWNER-ACTIONS.md` 1d) |
| ~~25~~ | ~~Photo uploads~~ | ~~🟢~~ | — shipped | — shipped | **shipped** | ~~3.10~~ | Bytes in Postgres (Neon, owner 2026-09-09), a real `item_photos` table rather than §3.4's external-URL JSONB. **A phone's 4032×3024 lands at ~240 KB** — measured, not asserted. The target is `photo_target_kb` **config**, so the number `OWNER-ACTIONS.md` reserved is now an env var rather than a migration. Every upload re-encoded: EXIF applied then dropped, alpha onto white, bomb refused. **No CSP change was needed** — the note is retired |
| ~~26~~ | ~~Shelf QR~~ | ~~🟢~~ | — dropped | — dropped | **dropped** | ~~12.3, 12.4~~ — Batch 6's location filter solved the retrieval problem it existed for (`DECISIONS.md` #109) |
| ~~27~~ | ~~Gift links~~ | ~~🟡~~ | — shipped | — shipped | **shipped** | ~~12.1, 12.2 — high-entropy slug, rate limiter, `noindex`~~ | `888dae7` · 128-bit slug (not §3.21's UUID PK, not §6.26's 32-bit example); four failure modes answer identically; public model carries **no** ownership, ids, slug or counts. Verified anonymously in a browser |
| ~~28~~ | ~~**eBay integration**~~ | ~~🔴~~ | — shipped | — shipped | **shipped** | ~~**4.1, 4.3** — active listings, not sold comps. Browse verified live (`total=308`, `EBAY_GB`); **the effort is the match filter, not the median** — a naive median over that query is **149% high** (`DECISIONS.md` #129)~~ | `b2a6c27` · **4.3 met** — Option A does not exist (no API creates a Seller Hub draft), so Option B is primary and prefill was confirmed in a browser: the parameter is `title`, while `keyword`/`q`/`sugKw` fail **silently** (#142). **4.1 built, its acceptance NOT met — a live production call, and the owner's** (`group-start.md`; the ledger's own words: not something an unattended agent signs off). Proven instead against two captured 200-listing payloads: naive £24.74 against a matched £9.99 from 29 plain Blu-rays. Two guards were wrong first time and the fixtures caught both (#143). Sold comps remain unobtainable; every surface says "current asking prices" · **4.1's acceptance met 11 Dec, the owner's** (`OWNER-ACTIONS.md` 1c): "Heat Blu-ray" read 200 listings and the match filter kept 19 |
| ~~29~~ | ~~Format upgrade + sale tracking~~ | ~~🟢~~ | — shipped | — shipped | **shipped** | ~~4.2, 4.4~~ | `f215bf3` · **both criteria met.** No migration, as predicted. **A sold disc keeps its row** — soft-deleting it would hand it to §6.30's 90-day trash purge and destroy the record of what it fetched, so `owned_copy()` does the removing instead, replacing **eighteen** hand-written filters across seven routers (#145). Three defects found: the endpoint wrote **no audit row** (`listing_status` was unaudited, so the diff was empty), a bespoke `listing_sold` action type is refused by §3.20's closed CHECK, and `copyCount` was `ge=1` so selling your only copy 500'd the film's page (#146, #147). CI red once — a test borrowed a disc from the catalogue, which exists on Neon and not in CI's empty Postgres |
| ~~30~~ | ~~AI assistant — client + caps~~ | ~~🟡~~ | — shipped | — shipped | **shipped** | ~~9.1 + 9.7~~ | `ecb00dd` · Anthropic SDK on `claude-sonnet-5`, **the id validated at load against a priced list** so a typo fails at boot and an unpriced model is refused too (it would work, and log every call as free). Adaptive thinking + effort, since `budget_tokens` is a 400 on the Claude 5 family. Two ceilings — messages and dollars — checked **before** the call, refusing with a 200 and a sentence. Every call logged including failures; a failure does not spend an allowance. Live: `ai: configured`. **9.1's live call is an owner action** |
| ~~31~~ | ~~AI assistant — tools + chat~~ | ~~🔴~~ | — shipped | — shipped | **shipped** | ~~9.2, 9.3, 9.4~~ | `fe1db05` · Manual agent loop, **suspended across an HTTP boundary** so §9.4's confirmation can be answered by a person in a later request — a pending call is a row, not an in-memory future. Tools dispatch to the same endpoint functions the web app calls (#12 stays closed). **"Write" and "admin-only" are separate axes**: `log_watch` writes and a viewer keeps it. SSE chat with a floating button on every page. Cancelling leaves nothing behind, asserted against the table |
| ~~32~~ | ~~Voice input~~ | ~~🟢~~ | — shipped | — shipped | **shipped** | ~~**9.5**~~ | On-device Web Speech API — nothing is uploaded, and `microphone=(self)` was already live so no hosting change. **Dictation fills the input and never sends**: the engine mishears, and reading it back is both the safety net and the only way "correct transcription" is checkable. TS declares none of this API, so the used surface is declared in-repo. Interim results are **rebuilt, not appended** — the bug that yields "where where is where is Heat". **9.5's acceptance needs a person speaking — owner action** |
| 33 | **Email — accounts + OAuth** | 🔴 | **Opus 5 · max** | **GPT-5.6 Sol · Max** | planned | **10.1, 10.2, 10.3, 10.4** |
| 34 | **Email — parsers + scanning** | 🔴 | **Opus 5 · xhigh** | **GPT-5.6 Sol · Extra High** | planned | **10.5, 10.6, 10.7, 10.8** |
| ~~35~~ | ~~Movie night~~ | ~~🔴~~ | — shipped | — shipped | **shipped** | ~~**8.3, 8.4**~~ | Postgres `LISTEN`/`NOTIFY` + SSE (#113), **not** Supabase Realtime — no new service, no credential, no hosting step. One dedicated listening connection, opened on the first watcher and closed with the last, per #113's pool warning. **A match is derived, never stored** (gotcha 1b); the rule is "everyone here", not "two". The other person's votes are invisible. **8.4's notification arriving on a device is an owner action** |
| ~~36~~ | ~~Command palette + shortcuts~~ | ~~🟢~~ | — shipped | — shipped | **shipped** | ~~6.3, 6.4~~ | `1425f91` · Ctrl/Cmd+K palette (pages, admin actions, films via Batch 5's search, recent items) + centralized shortcuts hook; `.` and the AI-conversations index dropped — Batch 31 isn't built |
| ~~37~~ | ~~On-this-day + rewatch~~ | ~~🟢~~ | — shipped | — shipped | **shipped** | ~~**11.6**~~ | `50a4828` · caller-scoped anniversary memories and high-rated, not-recently-watched suggestions; date-controlled Postgres test proves a watch from a year ago appears on the dashboard |
| ~~38~~ | ~~E2E suite~~ | ~~🟢~~ | — built | — built | **built** | ~~13.10~~ | #94 · Playwright on Chromium, Firefox and WebKit against the production bundle with every outside service faked; five cron jobs run as Railway runs them (`DECISIONS.md` #285) |

## Group Z — what the end-to-end suite found, planned 19 Oct

**Planned 2026-10-19 from Batch 38's findings** (`DECISIONS.md` #285, items c, d, e and g), at
Craig's word to batch up the follow-ups. **Criteria authored 2026-10-19**, so `DECISIONS.md` #54
does not apply. One batch, because the four are small and each is proved by a case that already
exists or is a few lines from one. Model tier is Group V's top tier. Lands as Group Y did: a
`feat/` branch, a pull request, CI green **including the `e2e` job**, a merge commit, production
`/api/v1/health` reporting the merge SHA with `db: ok`. **Re-verify each fault in the code first**
(`batch-start.md` step 3): the four were measured on 19 Oct and the code may have moved.

| Batch | Covers | Size | Gate | Claude Code | Codex |
|---|---|---|---|---|---|
| ~~Z1~~ | The four faults below — **built 20 Oct (#287)** | 🟡 | Craig's go | top tier · high | top tier · High |

### Z1 — Four faults the end-to-end suite found
**Built 20 Oct at Craig's go (`DECISIONS.md` #287).** Re-verified first at `1faf99a`: all four
still present. **Amended, none dropped:** criterion 2 widened to a series add and a title-only
add (same fault, same call); criterion 3's grep found three more sentences with a stored code
(the Trash, the price-alert push, the offline banner), all fixed, and listed the admin-only,
CLI and CSV strings left as they are. **Each fix shown to bite by reverting it:** the vote race
test failed on night 2 at natural timing; three server format tests failed; six vitest cases
and the offline e2e case (on the TMDB-id add) failed; two vitest cases and the chat e2e case
failed. The chat card case runs in the real order again; the TMDB-id variant runs inside the
existing replay case, so no new skip.

**Why top tier.** Two are races (a client state race, a server write skew) where a fix that
passes the obvious case can leave the real one open, and one changes how the offline queue
settles a write.

**Found 19 Oct, all measured, none yet fixed:**

1. **The Yes/No card can vanish (client race).** `AiChatPage` copies the conversation record's
   `pendingToolCalls` over its own state whenever that record arrives. On a first message in a
   brand-new conversation the record is fetched as the conversation opens, and a slow answer can
   land *after* the stream has raised the card, writing an empty list over it. The write stays
   pending on the server; reopening the conversation shows the card. Seen on Firefox and WebKit
   on CI runners, not on a fast machine.
2. **A disc added by TMDB id, whose answer is lost, never settles (offline queue).** `reconcile`
   in `lib/sync.ts` returns "unknown" when the queued create has no `movieId`, which is every add
   made from a TMDB search for a film the catalogue has not seen. The banner says "we'll check
   rather than send it twice" and cannot; only Discard clears it. `GET /collection/duplicate-check`
   already answers "which copies of this TMDB id exist", so the read-back needs no new endpoint.
3. **The barcode screen shows a raw code.** "already owned on blu_ray" (`services/barcode.py`
   builds the evidence from the stored format codes). Every other screen says "Blu-ray".
4. **Two likes cast together can both miss the match (server write skew).** `detect_match` reads
   the votes without locking, so two transactions that commit within milliseconds each see only
   their own like and neither announces. Unproven in production (a real pair is seconds apart);
   seen once under CI timing.

**Acceptance:**
- **1.** A conversation record that arrives while a reply is streaming, or after the stream has
  raised a card, never removes that card; a record read on opening a conversation still restores
  a card left pending. A browser case sends the **first message in a new conversation** with the
  record held back until after the card appears, and the card stays (the `chat.spec.ts` card case
  today opens the conversation first to avoid this; it returns to the real order). Fails on the
  old code.
- **2.** A queued create with a TMDB id and no film id is read back through the duplicate check:
  landed settles it, absent returns it to `queued`, unreachable leaves it unconfirmed. Vitest
  cases for each, and the `offline.spec.ts` replay case gains a variant that adds by TMDB id.
  Fails on the old code.
- **3.** The barcode screen names formats as the rest of the app does ("Blu-ray", "4K UHD",
  "DVD"), through the one formatter the Archive uses; a test fails if the evidence string holds a
  stored code. Check the other places a stored code reaches a sentence (`grep` for
  `formats.join` in `apps/api/src` and the web) and fix or list what is found.
- **4.** Recording a vote takes a lock on the night (`SELECT … FOR UPDATE` on the session row)
  so detection sees the other person's committed like. A Postgres test casts both likes from two
  sessions at once, many times, and every run ends with exactly one match and one announcement;
  it fails on the old code. No migration.
- **Guards.** Each fix is shown to bite by reverting it. The `e2e` job is green on all three
  browsers with no new skip.
- Tests. Gate green. `STATUS.md`, this entry and `DECISIONS.md` updated.

**Not in Z1, and why.** The two WebKit skips (the lost-answer replay, the live match on an open
page) wait on Craig's two-phone check (`OWNER-ACTIONS.md` 16b): if Safari does not show the live
match, that becomes a batch of its own (a polling fallback). Stopping the existing double CI run
(push and pull request on every commit) is a separate small workflow change, Craig's call.

---

## Group AA — the 20 and 21 Oct snags, planned 21 Oct

**Planned 2026-10-21 from Craig's 23 points of 20 Oct and two more on 21 Oct**, reconciled
against the code in `docs/owner-snags-2026-10-20.md`, where his answers are recorded; the values
and deals picks are `DECISIONS.md` #289 and #290. **Criteria authored 2026-10-21:** the bullets
under each batch below are its acceptance criteria, so `DECISIONS.md` #54 does not apply.
**Re-verify each point in the code first** (`batch-start.md` step 3): the code was read at
`0dfec18` on 20 Oct. **Sitting 1 began at Craig's go; AA10a's first live eBay pass was read
back on 22 Oct (`OWNER-ACTIONS.md` 36). AA10b's code shipped 23 Oct; its live re-price remains
the owner checkpoint. Sitting 2 was authorised while that readback remains open: AA1 and AA8
shipped 23 Oct, and AA2 shipped 25 Oct.** The later sittings wait for Craig's go.

**How each lands** (Group Y's way, on Craig's Mac or from Codex): its own `feat/` branch from
`main`, a pull request, CI green **including the `e2e` job**, a merge commit, production
`/api/v1/health` on the merge SHA with `/health/ready` `db: ok`. One batch per branch and per
pull request, in the order below; never two at once (`group-start.md`).

**Models, named.** Top tier is **Opus 5** in Claude Code and **GPT-5.6 Sol** in Codex; mid tier
is **Sonnet 5** and **GPT-5.6 Terra** (Group U's and Batch 21's rows in "Batch groups"). A
sitting runs at the strictest setting any of its batches asks for, so one model and effort
cover the whole sitting.

| Sitting | Batches, in order | Claude Code | Codex | Checkpoints (the run stops for Craig) |
|---|---|---|---|---|
| 1 | AA10a the sold-price store → AA10b deals and values on the used figure | Opus 5 · `xhigh` | GPT-5.6 Sol · Extra High | AA10a's first live pass read back after deploy; Home's total before and after AA10b's re-price, reported |
| 2 | AA1 quick fixes → AA8 the artwork → AA2 Home rows | Sonnet 5 · `high` | GPT-5.6 Terra · High | AA1: the top bar's before-and-after screenshot, before its merge. AA2: the completion-set refresh that fills headshots is a live step at Craig's word, after the merge |
| 3 | AA4 movie night → AA5 a night's film details → AA6 feeling lucky | Opus 5 · `high` | GPT-5.6 Sol · High | None |
| 4 | AA7 profile pictures → AA11 lend and borrow | Opus 5 · `high` | GPT-5.6 Sol · High | AA11: the four-state story shown to Craig and signed off before building |
| 5 | AA3 the collection section → AA9 the assistant page (both reviews) | Opus 5 · `high` | GPT-5.6 Sol · High | Each stops after its report for Craig's picks; their builds are planned from them |
| ~~6~~ | ~~AA10c settle the stand-in~~ — **done 22 Nov `b677735`** (PR 175, #394) | ~~Opus 5 · `high`~~ | ~~GPT-5.6 Sol · High~~ | ~~Needs about four weeks of AA10a's recorded sales~~ — the owner's word on the measure, "Keep lower quartile" |

*Why that grouping* (Craig's yes, 21 Oct). AA10a first so the 90 days of sales start filling
(about half the collection reaches three sales by late January); AA10b joins it because it
shares the valuation and scan code and needs AA10a's figure, which also lands the deals fix a
sitting sooner (cost: AA10b at Extra High). AA1 and AA8 both change the top bar and AA8 and AA2
both Home's header, so they run together, AA8 between. The two reviews share a method and stop
for picks. AA7 and AA11 each add a migration and touch no other sitting's files. Grouping is not
merging: each batch keeps its own branch and pull request, so any one can be reverted.

**Each batch on its own:**

| Batch | Covers (snag numbers) | Size | Claude Code | Codex |
|---|---|---|---|---|
| ~~AA1~~ | ~~2, 3, 6, 8, 10, 14, 15: start page, top bar, Top rated, best-reviewed title, film tabs, our disc first~~ — **shipped 23 Oct `4cc207d`** ([PR #103](https://github.com/CraigR973/mcu-app/pull/103)); each iPhone re-add remains an owner action | 🟢 | Sonnet 5 · `high` | GPT-5.6 Terra · High |
| ~~AA2~~ | ~~5, 7, 11, 12, 13: attention links, activity moved, picture and sound, headshots, missing films~~ — **complete 25 Oct `836df95`** ([PR #105](https://github.com/CraigR973/mcu-app/pull/105)); [PR #107](https://github.com/CraigR973/mcu-app/pull/107) (`98a04ed`) fixes unchanged-set metadata. Craig authorised the follow-up live refresh: 0 creates, 39 metadata updates, 1 unchanged, 0 removals and 0 errors; read-only proof found portraits on all 40 sets | 🟢 | Sonnet 5 · `high` | GPT-5.6 Terra · High |
| ~~AA3~~ | ~~9: the collection section, reviewed then rebuilt~~ | **shipped 27 Oct** `1c73d90` ([#115](https://github.com/CraigR973/mcu-app/pull/115)) | Opus 5 · `high` | GPT-5.6 Sol · High |
| ~~AA4~~ | ~~16, 17, 18, 20: suggest first, two lists, a planned time, add from a film~~ — **shipped 25 Oct `6e9629d`** ([PR #108](https://github.com/CraigR973/mcu-app/pull/108)) | 🟡 | Opus 5 · `high` | GPT-5.6 Sol · High |
| ~~AA5~~ | ~~19: each film’s details on a night, IMDb’s score~~ — **shipped 25 Oct `8f47f39`** ([PR #109](https://github.com/CraigR973/mcu-app/pull/109)) | 🟡 | Opus 5 · `high` | GPT-5.6 Sol · High |
| ~~AA6~~ | ~~21: feeling lucky, alone on Home and in a night~~ — **shipped 25 Oct `54dbc07`** ([PR #110](https://github.com/CraigR973/mcu-app/pull/110)) | 🟡 | Sonnet 5 · `high` | GPT-5.6 Terra · High |
| ~~AA7~~ | ~~4: profile pictures~~ — **shipped 26 Oct `e6e5e16`** ([PR #111](https://github.com/CraigR973/mcu-app/pull/111)) | 🟡 | Opus 5 · `high` | GPT-5.6 Sol · High |
| ~~AA8~~ | ~~1: the artwork in the app~~ — **shipped 23 Oct `6b039bf`** ([PR #104](https://github.com/CraigR973/mcu-app/pull/104)) | 🟢 | Sonnet 5 · `high` | GPT-5.6 Terra · High |
| ~~AA9~~ | ~~22: the assistant page, reviewed then rebuilt~~ — **shipped 28 Oct `aecdf8d`, PR #116**; historical summary reconciled 8 Nov | 🟡 | Opus 5 · `high` | GPT-5.6 Sol · High |
| ~~AA10~~ | 23, 24: what a disc really sells for, a design note — **written 21 Oct (`8a33c19`)** | 🔴 | — done | — done |
| ~~AA10a~~ | ~~23, 24: record used listings and their sales, value on sales~~ — **shipped 22 Oct `eb315c2`** ([PR #100](https://github.com/CraigR973/mcu-app/pull/100)); Craig's first live pass read back: 598 searches, 6,179 active listings, 0 sold yet, 1,399 pairs still due under the daily cap | 🔴 | Opus 5 · `xhigh` | GPT-5.6 Sol · Extra High |
| AA10b | 23, 24: deals and values on the used stand-in — **code live 23 Oct `deccd87`; campaign/read-back verified 8 Nov**. The 1 Nov job finished 0 failed/0 remaining. Home £14,739.54, 1,309 priced/162 checked-unpriced/2 unchecked/61 sales-backed over 1,473 physical copies; two later additions due. Before £16,867.11 was 1,469 copies, scope-qualified; no extra owner press. No new close-out or AA10c. | 🟡 | Opus 5 · `high` | GPT-5.6 Sol · High |
| ~~AA10c~~ | ~~23: the stand-in settled from recorded sales~~ — **shipped 22 Nov `b677735`** ([PR #175](https://github.com/CraigR973/mcu-app/pull/175), #394): the lower quartile stays (typical miss 15.9% against 16.9%, 187 discs); no stored value changed | **shipped** | ~~Opus 5 · `high`~~ | ~~GPT-5.6 Sol · High~~ |
| ~~AA11~~ | ~~25: lend and borrow as it happens — asked for, out, back, shelved~~ — **shipped 26 Oct `b1075ec`; closed out 27 Oct; navigation repairs `30f3607`, `0b4a416`** ([PR #112](https://github.com/CraigR973/mcu-app/pull/112), [PR #114](https://github.com/CraigR973/mcu-app/pull/114)) | **shipped** | ~~Opus 5 · `high`~~ | ~~GPT-5.6 Sol · High~~ |

*Why those efforts.* AA10a adds a table of eBay data under a licence risk (#254, #289), a job
and about 600 calls a day: an irreversible-feeling store and a public provider, so `xhigh`.
AA4, AA5, AA7 and AA11 write migrations; AA10b and AA10c change every stored value, which is
money and shows on Home. AA1, AA2, AA6 and AA8 are interface work over data the app holds.

### AA1 — Quick fixes 🟢
- **3.** The manifest's `start_url` is `/`. `OWNER-ACTIONS.md` gains: each iPhone removes and
  re-adds the app.
- **2.** Every screen, dark theme (answer 7). Likely cause: the bar is a lighter brown-grey
  (`--popover`, 11% lightness) over a near-black page (6%), with the iOS clock on it. The bar takes
  the page's own near-black (or darker) with a crisp bottom rule, confirmed by a before-and-after
  screenshot at 375 px sent to Craig before merging; a test pins the bar's surface token.
- **6.** Top rated leaves Home. Worth a rewatch stays (it uses the viewer's own ratings, and hides
  for Mark as now).
- **8.** Home's collection row gains a "Browse the archive" link (answer 2).
- **10.** The row is titled for the disc ("Best discs", or as Craig words it) and its caption
  says it scores picture, sound and extras, not the film.
- **14.** The film page's tabs never scroll up and down; at 375 px all four show whole with no
  sideways scroll (shorter labels or a fitted grid); a test at 375 px.
- **15.** Where to watch opens with "On the shelf": each owned copy's format, location and loan,
  then Streaming. A download names where it is.
- Tests. Gate green. Browser check at 375 px, both themes.

### ~~AA2 — Home rows~~ 🟢 **complete 25 Oct (`836df95`, [PR #105](https://github.com/CraigR973/mcu-app/pull/105)); portrait metadata fix (`98a04ed`, [PR #107](https://github.com/CraigR973/mcu-app/pull/107)) and Craig's owner-authorised refresh populated all 40 stored TMDB portraits**
- **5.** Each Needs attention line opens the screen that fixes it (Identify, Disc specs, Retailers,
  Settings' devices, the assistant settings, Admin's jobs); a line with nothing in the app to do
  (server set-up, database size) says what to do instead. One map from check key to place, with a
  test that every key has an entry.
- **7.** Recent activity moves to the You page (answer 6); Home keeps no copy of it.
- **11.** Each best-reviewed card says what the disc is strongest at, from the stored sub-scores
  (picture from Video 4K or 2K, sound from Audio, extras), with the scores on tap.
- **12.** Completion cards show the person's TMDB headshot, stored by the set refresh, initials
  when TMDB has none. **Craig authorised the live refresh on 25 Oct:** 39 metadata updates,
  1 unchanged set, 0 creates/removals/errors; read-only production evidence confirms portraits
  on all 40 sets.
- **13.** A set's page lists its missing films on their own, each with Add to wanted (or
  "Wanted" when it is), each opening its TMDB film page; the bulk button stays. Mark sees it too
  if Wanted is shared (checked when the batch starts).
- Tests. Gate green. Browser check at 375 px.

### ~~AA3 — The collection section~~ 🟡 **shipped 27 Oct (`1c73d90`, [PR #115](https://github.com/CraigR973/mcu-app/pull/115))**
A UI/UX review of Home's collection row as its own report (`docs/reviews/`), with mock-ups, sent
to Craig; the build is planned from his picks. No code before his picks.

**27 Oct — picks received, build planned (#299):** Compact summary; count/label/value
corrections approved; **keep watched and identified with clearer definitions**.
See `docs/reviews/aa3-collection-review-2026-10-27.md` and
`docs/reviews/aa3-build-plan-2026-10-27.md`, with the selected layout. The plan proposes two
additive stats-response fields (physical copies and physical/download overlap); Craig
approved the extension and build before implementation. Shipped in PR #115 (`1c73d90`):
five metrics without swiping, explicit physical/download overlap, both diary/match meanings,
expandable charts and full-width Archive action. All ten clean local commands passed
(2,491 API, zero skips; 157 shared; 708 web), all seven PR/merge CI jobs passed
(40531726901 / 40533923150), and API/web exact merge SHA plus full readiness passed.
Read-only production counts agreed; fixture screenshots inspected. No live data/price write,
provider request or migration. Real-phone observation remains owner-only. See
`docs/reviews/aa3-verification-2026-10-27.md` for criterion evidence and every failure/repair.
AA9 review is next after final close-out docs proof; sitting 6 excluded.

### ~~AA4 — Movie night: suggest first, two lists, a planned time~~ 🟡 **shipped 25 Oct (`6e9629d`, [PR #108](https://github.com/CraigR973/mcu-app/pull/108))**
- **16, 17.** The night opens with Suggest a film; below it "Suggested" (people's picks, who and
  when), then "Stuck for ideas? A random shortlist" (the Archive's picks).
- **18.** A night takes an optional planned date and time (one nullable `planned_start_utc`,
  shown in the person's time, in the list of nights and in the invite push). Migration granted to
  `mcu_readonly` and `mcu_backup` as `CLAUDE.md` says.
- **20.** A film page (owned or a TMDB page) offers "Add to movie night" when a night is open,
  choosing the night when more than one is.
- Tests (the e2e movie-night case updated, not loosened). Gate green.

### ~~AA5 — The film’s details on a night~~ 🟡 **shipped 25 Oct (`8f47f39`, [PR #109](https://github.com/CraigR973/mcu-app/pull/109))**
- **19.** Each film on a night shows, for each person: when they last watched it and their own
  rating (the app's, which already holds their Letterboxd ratings from the diary sync; "not
  rated" otherwise); where to watch it (shelf location first, else streaming); runtime; IMDb's
  score; a Letterboxd link. Letterboxd's average is not shown: it has no public API.
- **IMDb's score** comes from IMDb's daily `title.ratings` file, matched on the stored IMDb id,
  inside an existing nightly job (no new Railway service, so no hosting change). New columns
  granted as above.
- Tests. Gate green.

### ~~AA6 — Feeling lucky~~ 🟡 **shipped 25 Oct (`54dbc07`, [PR #110](https://github.com/CraigR973/mcu-app/pull/110))**
- **21.** "Feeling lucky" deals one film at a time until someone takes one: on Home for the person
  alone (the Archive, optionally unwatched by them), and on a night, where taking it adds it to
  the night's suggestions. Skipped films are not dealt again in that run.
- Tests. Gate green.

**Result:** one-film draws on Home and a night, caller-scoped unwatched filtering,
per-run exclusions and vote-preserving suggestion promotion. All seven PR CI jobs green
(40229655987); production API/web report `54dbc07`, database ready, all integrations configured.
Craig approved the one-path route-inventory addition; equality and access assertions remain.
See `docs/reviews/aa6-verification-2026-10-25.md`. Sitting 3 is complete; stop before sitting 4.

### ~~AA7 — Profile pictures~~ 🟡 **shipped 26 Oct (`e6e5e16`, [PR #111](https://github.com/CraigR973/mcu-app/pull/111))**
- **4.** An uploaded photo (answer 3). A person's picture shows wherever their initial does now (top bar, You,
  movie night, activity), the initial when there is none. If uploaded: stored in Postgres as copy
  photos are, resized, size-capped. Migration granted as above.
- Tests. Gate green.

**AA7 close-out:** caller-owned private photo upload/replacement/removal, all avatar surfaces,
initial fallbacks, migration 068 and read-role/credential boundaries verified. PR CI
40299605767 passed all seven jobs. Production API and web serve `e6e5e16`, db ready and
all integrations configured. Real-phone selection remains unverified. AA11's four-state story was approved before its implementation. See `docs/reviews/aa7-verification-2026-10-25.md`.

### ~~AA8 — The artwork~~ 🟢 **shipped 23 Oct (`6b039bf`, [PR #104](https://github.com/CraigR973/mcu-app/pull/104))**
- **1.** The app-icon art (the original screen-print emblem, not built from stills) shows in the
  app: Home's header and the loading screen, at the size it shows on a phone's Home Screen
  (about 60 px). **Asked 21 Oct: the art in place of the vector marks too** — the top bar (28 px
  today, 36 px from now) and the sidebar (40 px); a phone-size comparison was sent to Craig, and
  he said yes, 21 Oct. The 16 px favicon and the notification badge stay vector, where the art is
  noise. `BrandMark`'s tier table and its test change with the pick.
- **The MARKS photo hero** (the compact five-image edition) is a full-width banner at the top of
  Home, and **is served only to a signed-in person**: the two heroes leave `public/brand/`, so
  they stop being fetchable by anyone. Never on sign-in or any public screen. Supersedes #140 with
  a new decision; the source-level test moves to the new boundary (photo art on Home and
  onboarding only, never public) at Craig's word, 21 Oct.
- Tests. Gate green. Browser check at 375 px and 1,280 px.

### ~~AA9 — The assistant page~~ 🟡 **shipped 28 Oct (`aecdf8d`, [PR #116](https://github.com/CraigR973/mcu-app/pull/116))**
As AA3: a review report first, then a build planned from Craig's picks.

**AA9 close-out (#300):** the separate review/report and three interactive layouts were delivered,
and the run stopped before planning. Craig selected Conversation first and Include shared
corrections. The plan and build preserve roles/caps/model/API shapes, exact-film cards and
stale-read protection. Recent chats, truthful AI-call/availability states, multiline drafts,
origin-bound streams, guarded reload recovery, named deletion and safe readable answers shipped.
Deletion finishing after navigation refreshes cache without reopening the old page.

Clean `bcc80f3`: all ten commands, API 2,492 (zero skips), shared 157, web 728; full local
Chromium 47, Firefox 46 plus documented dictation skip, cron six. Final PR CI 40584011191 and
merge CI 40661157229 passed all seven jobs, including WebKit (45 plus its two existing skips).
Production API/web exact `aecdf8d`, db ready, all five integrations configured and served
assistant bundle verified. No live model/provider call, production chat, migration, hosting,
credential or collection-data write. Phone/keyboard/speech and a live follow-up remain Craig's.
Unsent drafts are page memory, not durable browser storage. Full failures, acceptance and
fixture captures: `docs/reviews/aa9-verification-2026-10-27.md`.
**Sitting 5 is complete. Sitting 6 is excluded. AA10b's final-total checkpoint remains open.**

### ~~Assistant starter repair — separate prerequisite fix (#331, 2 Nov)~~ **shipped 2 Nov (`7b67375`, [PR #126](https://github.com/CraigR973/mcu-app/pull/126))**

**Shipped; final documentation proof remains part of the handoff.** This is a separate fix branch/PR from green
main, not a new sitting or part of AB6. Preserve cinema branch/draft PR #125 and the
original Mark/375×500 Chromium trace. Cause is not assumed from the failed value check.

**Goal:** establish and repair the mechanism that leaves a starter click with an empty
composer, without weakening existing first-screen, draft, role or viewport guarantees.

**Acceptance criteria:**
- Demonstrate the cause with browser/event evidence and a regression that fails before
  the repair and passes afterwards; no timeout increase, skip or retry-to-green.
- A single starter activation fills and focuses the composer without creating a chat or
  making a model call; manual scrolling must not move its target during activation.
- Existing dark/light, Craig/Mark, four-viewport, multiline-draft, history/recovery and
  role assertions remain intact; non-empty conversations retain latest-answer navigation.
- All ten local gate commands, full available local browser/jobs suites and all seven
  exact-head PR/merge CI jobs pass; exact production API/web SHA and readiness are verified.
- No provider/live-source request, production data/configuration/credential change or other
  sitting. AB6 resumes afterwards; fresh source acceptance and production actions retain
  their explicit owner stops. Physical-phone/keyboard/speech acceptance remains Craig's.

**Result:** empty-landing scrolling inserted Latest answer and clipped the measured click
point by 48px. Follow/latest controls now require messages; empty availability changes
leave scroll position alone. Both regressions fail before and pass after. Clean 7b67375:
all ten checks (API 2,549/no skips, shared 159/web 737); local Chromium 62, Firefox 61 plus
one documented skip, jobs six. Exact-head PR CI 41512031733 passes all seven jobs, including
WebKit 60 plus its two documented skips. Merged 7b67375; exact production API/web SHA,
db ok and all five integrations configured. Report/portable evidence:
docs/reviews/assistant-starter-repair-2026-11-02.md. Final main/docs checks are recorded in
PR #126 before handoff. No phone/model/source/data/hosting claim; AB6's exact acceptance
and production checkpoints stay explicit, AB7/AA10c/other sittings unstarted.

### ~~AA10 — What a disc really sells for: values and deals, a design note~~ 🔴 **written 21 Oct (`8a33c19`, `docs/reviews/values-and-deals-2026-10-21.md`)**
- **23, 24.** One note, not code, because both rest on the same missing number: eBay gives only
  asking prices, never sold ones (#16, #228). A value is a used asking median; a deal is 30%
  under an asking median, which is often just the going rate.
- **The proposal to test:** keep each used listing seen, by eBay item id, on a weekly pass; a
  listing that vanishes before its end date most likely sold. The value becomes the median of
  "probably sold" prices with postage over 90 days, falling back to the lower quartile of current
  used asks; a deal must beat that figure, not the asking median. Mark's rule (mean of the 3
  lowest in 3 months) and today's rule are computed beside it.
- **The note gives, on live data:** the three rules side by side for a sample of discs, checked
  against eBay's sold listings read by Craig or Mark on the website; last month's deals re-judged
  under each; the extra eBay calls (inside the daily budget or not); and the options with costs.
- The build is planned from Craig and Mark's pick.

**Picked 21 Oct: option 3, every recommendation (#289); the hand check dropped (#290).** Built as three batches:

### AA10a — The sold-price store 🔴
- A table of used listings seen (eBay item number, film, format, price, postage, condition code,
  first and last seen, sold or ended, sold count): **no title, no image** (#289). Rows older than
  90 days after they end are deleted. Migration granted to `mcu_readonly` and `mcu_backup`.
- A weekly pass records each tracked disc's used Buy It Now listings and checks each vanished one
  once by item number: sold ("out of stock" with a sold count) or ended unsold. **It runs inside
  an existing cron job** so no Railway service is added; if it cannot, adding one is a hosting
  change and stops for Craig. About 600 calls a day, inside the 5,000.
- A disc with 3 or more sales in 90 days is valued at their median, postage in, labelled "based
  on N sales"; Home says how many values rest on sales.
- Tests (sold, withdrawn, a relisted item, the 90-day window, the budget). Gate green. The first
  live pass is read back after deploy.

### AA10b — Deals and values on the used figure 🟡
**8 Nov read-back:** the scheduled campaign finished 1 Nov with 0 failed/0 remaining.
Home's 8 Nov snapshot is £14,739.54 over 1,473 physical copies (1,309 priced,
162 checked-unpriced, 2 unchecked, 61 sales-backed). The two due pairs were later additions;
no extra owner press is needed. Before £16,867.11 covered 1,469 copies, so this is a
scope-qualified Home comparison, not a pure re-pricing delta. Evidence:
`docs/reviews/scheduled-cinema-and-repricing-verification-2026-11-08.md`. No new close-out,
stand-in switch or AA10c work is performed by this documentation reconciliation.

**No hand check (#290).** The stand-in is the lower quartile of current used Buy It Now asks,
postage in, until AA10c settles it from recorded sales.
- Every deal, New included, is judged against the disc's figure (sales when AA10a has them, else
  the stand-in) and must be 10% or more under it. A deal card says what it was judged against.
- Values without 3 sales use the stand-in; the change lands at one re-price, with Home's total
  before and after reported to Craig.
- Tests (the note's own cases: Deep Red New at £15.49 is not a deal; Reservoir Dogs 4K at £3.99
  is). Gate green.

### AA10c — The stand-in settled from recorded sales ✅ **shipped — 22 Nov (`b677735`, [PR #175](https://github.com/CraigR973/mcu-app/pull/175), #394)**
**Result:** started 22 Nov, four weeks of sales being complete on 19 Nov (#394 amends #290's
date). On 187 discs with 3+ sales the lower quartile's typical miss is 15.9% (bias +4.8%) against
the used median's 16.9% (+2.0%); the owner kept the lower quartile, so no value changed and Home
stays £14,782.41. Deals: 6 of 14 checkable live deals at or above recorded sales; 36% since 23 Oct.
Report: `docs/reviews/aa10c-stand-in-2026-11-22.md`.

**From 25 Nov**, once AA10a has about four weeks of sales (#290). Replaces the hand check.
- **Its read-back also checks the deals (MK53-04, wave 2, #383):** how many live deals sit at or
  above their disc's recorded sales, against 16 Nov's fifth to a third of the checkable ones.
- For every disc with recorded sales, compare the lower-quartile stand-in and today's used
  median against the median of its sales; report both errors (median and spread) to Craig.
- Keep the closer one as the stand-in; if it is the median, switch and re-price at the next run,
  reporting Home's total before and after.
- Tests for the comparison. Gate green.

### AA11 — Lend and borrow as it happens ✅ **shipped — 26 Oct (`b1075ec`, [PR #112](https://github.com/CraigR973/mcu-app/pull/112))**
- **25.** A loan runs **asked for → out → back, not shelved → shelved**. Craig asks in the app
  for a film with a needed-by date (Mark gets a push; Craig's word, 21 Oct), or records taking it
  himself. Either person
  marks it back (left at Mark's, or collected). Mark gets a "to put back" list, and putting one
  back confirms or changes its shelf. Loans and the film page say which state a copy is in.
- The story is shown to Craig as a short flow first and signed off before building. Migration
  (state, needed-by, returned-by, shelved-at, all nullable) granted as above.
- Tests (the e2e loans case extended). Gate green.

**AA11 shipment proof:** story and one pinned PATCH path approved before their changes.
Ten local gate commands pass at the repair source; Chromium 38, Firefox 37 plus the documented
dictation skip, cron six. All seven repair PR and merge jobs pass (40414279164, 40479165450),
including WebKit 36 plus its two documented skips, Postgres 17 without skips, migration
reversal and deployment-image boot. API/web served exact merge `0b4a416`, db ready and
push/AI/eBay/TMDB/Brave configured. Read-only checks preserve all four old Out loans and
copy places with new metadata NULL; both read-role grants and withheld credentials pass.

Earlier CI stopped on WebKit sign-out navigation (40390928359), repaired separately in
PR #113, then Firefox offline initial navigation (40409200298), repaired in PR #114.
Both repairs wait for rendered lazy screens; non-worker login isolation matches the existing
suite. Every original outcome assertion, worker-enabled offline case and zero-retry setting
is retained. No extra skip or timeout change. See `docs/reviews/aa11-verification-2026-10-26.md`
for all failures and criterion evidence. Real-phone picture selection, request push receipt
and physical handovers remain owner observations. Sitting 4 is complete; do not start sitting 5.

---

## Group AB — the 28 Oct snags, grouping approved 28 Oct

**Sitting 1 complete, 29 Oct.** Planning PR #117 (`d413b4d`) preserved all three approved commits
and passed review/CI before clean-main implementation. AB1 shipped PR #118 (`ad2c992`).
Craig approved Summary cards/wording and the exact stats contract (#303) before AB2 shipped
PR #119 (`c187ed7`). Final docs CI 40793684816 exposed a movie-night seeding race; the group
stopped and Craig approved separate repair #304. PR #120 (`bf0eb36`) passed full clean local,
seven-job PR/merge CI and exact API/web SHA/full readiness. Original failure and one unrelated
local shop-alert timeout remain audited; no push assertion or gate was weakened.
**Sitting 2 complete, 29 Oct: AB3 shipped PR #121 (`5cfa467`) after all four owner picks (#306).**
Full local gate/E2E, seven-job exact-head PR/main CI and exact production API/web SHA/full
readiness passed. Live category/preference/grant readback preserves withheld credentials.
Genuine later Mark addition and Craig's real-phone receipt remain owner acceptance.
Evidence: `docs/reviews/ab3-verification-2026-10-29.md`.
**Sitting 3 complete, 31 Oct: AB4 shipped PR #122 (`df6824a`), production iPhone accepted.**
Affected iPhone 16 Pro Max/iOS 27.0.1 reproduced installed blur independently of MCU;
owner measured 32px and approved the exact header/Search scope (#308). Native sample
preview then original production MCU are confirmed sharp in Archive/Search/both themes,
keyboard normal. Approved re-add (#309/#310) cold-launches/resumes Home without login,
sync or notification problems; launch resolved through installation refresh, no navigation
repair. Old bundle/internal target was not inspected. Full local/seven-job PR CI
41150581181, main CI 41151986202 and 41152283641, exact API/web SHA/full readiness and
read-only bootstrap smoke pass. Subsequent close-out docs retain exact-head verification.
Evidence and failure audit: `docs/reviews/ab4-verification-2026-10-30.md`.
Sitting 4 complete 31 Oct: AB5 report accepted (#313) and merged PR #123 (b9f7dd7),
exact-head seven-job PR CI and API/web version/readiness verified. Free official links,
all nine retained, Film first future concept. One approved historical GET returned 403;
original programme evidence remains unmet and is excluded from report close-out only.
Programme feasibility is unproven. Sitting 5 requires re-planning; AA10c excluded. Report: docs/reviews/ab5-cinema-feasibility-2026-10-31.md.
Later 31 Oct (#314): Craig authorised direct-scraping permission/access investigation before
exact sample approval. Six-family findings and proposed unexecuted four-request independent-
cinema diagnostic: docs/reviews/ab-cinema-scraping-investigation-2026-10-31.md. All nine venues
remain; source permissions, exact samples and concrete build contract are still gates.
The unapproved links-only proposal is parked; AB6/AB7 scope/status is not rewritten here.
Subsequent explicit all-website scraping authorisation (#315) supersedes the investigation-
only/sample stop for the completed attempts, including restrictive sites. Four venues
yielded real times (GFT 20/Vue 31/Everyman 11/Science Centre 53; 115 rows total). Four ODEON
queue redirects and Cineworld schedule 403 leave five source gaps. All nine remain intended;
no reduced-coverage build follows. Results/revised prerequisites:
docs/reviews/ab-cinema-scrape-results-2026-10-31.md. AB6/AB7 still need complete source/build
acceptance; no app implementation, paid source, access-control bypass or AA10c is authorised.
Later browser comparison (#316) supplies real times for the remaining five via the in-app
browser: Kilmarnock 15/Quay 28/Braehead 25/East Kilbride 18/Silverburn 25, 111 additional rows.
All nine now have specimens (226 rows across different times/windows). Normal Chrome/Safari
was unavailable; a reliable deployable collector is not yet proved. Source feasibility has
improved: re-plan/prove collection and approve the complete build contract before AB6/AB7.
Evidence: docs/reviews/ab-cinema-browser-comparison-2026-10-31.md. Batch status stays planned.
Repeat/runtime research (#317): all nine repeat (177 unchanged identities/starts), all
disappeared rows past. GFT/Vue/Everyman/Cineworld/Science Centre answer from actual Railway
Linux; four ODEON pages 403 and one observed anonymous API 401. API has no browser. No
remote install/DB/file/config change. Proposed exact temporary-worker experiment, full
schema/API/job/refresh/retention/year/navigation contract and AB6a/AB6b split are in
docs/reviews/ab-cinema-ingestion-contract-2026-10-31.md; **unapproved**. Stop for hosting
approval before the experiment, then re-plan/accept the full build before implementation.
This note adds no batch row or scope approval. Source audit:
docs/reviews/ab-cinema-repeatability-2026-10-31.md and JSON. AA10c/other sittings excluded.
Temporary hosting explicitly approved (#318) and experiment completed with a runtime block
(#319): three non-root/sandbox-enabled Chromium launches fail before any cinema request.
All temporary services removed within 15m55s; six original deployments/API/readiness
unchanged. Stop at the three-failure limit. The proposed Railway browser stage is on hold;
re-plan runtime/security from docs/reviews/ab-cinema-hosted-browser-probe-2026-10-31.md before
another attempt or application build. Sandbox-off/alternative hosting/full contract/AB6
split remain unapproved. No ODEON source availability result is inferred from a launch failure.
**1 Nov compatible-runtime planning (#320):** continued the recommended sandbox-preserving
research route, not a host go. Proposed one 30m Vercel Sandbox VM/1 CPU/2 GB/iad1 with
deny-all launch preflight before four-venue source work; no persistence/ports/app credentials.
Compute estimate US$0.0852006 plus transfer/tax; account plan/quota and compatibility remain
unverified. Existing project/team confirmed read-only; no VM created. Exact new hosting
checkpoint: docs/reviews/ab-cinema-vm-proposal-2026-11-01.md. No implementation row/split
is accepted; AB6/AB7 still stop for full contract approval. AA10c/other sittings excluded.
**1 Nov one-off VM approved/completed (#321):** “proceed” authorises the exact proposed
experiment only. One VM/one launch confirms namespace/seccomp status, but a probe label
predicate defect stops before any cinema request. VM stopped after 4m13.490s, no snapshot/
public route/running VM. Corrected guard/negative regressions pass offline (eight checks).
No replacement VM or source retry; exact fresh hosting checkpoint and result:
docs/reviews/ab-cinema-vm-result-2026-11-01.md and JSON. Full app contract/AB6 split/AB6/AB7
remain unapproved. No other sitting follows; no source availability verdict from probe failure.
**1 Nov replacement authorised/completed (#322):** one same-limits VM, complete remote
sandbox/renderer/local-rendering preflight passes; then four ODEON main-page GETs return
403, no samples/rows/repeat. One VM/two launches, stopped after 3m31.070s; no running VM/
snapshot/public route/persistence. Eight offline checks pass; raw-log truncation and unavailable
post-stop process exit status retained. Source availability failed in this tested configuration,
not universally. Stop/re-plan the four ODEON source/coverage/cost route before full contract/
AB6 split/AB6/AB7 approval. No identical VM retry or provider/account/payment implied.
Current result and checkpoint: docs/reviews/ab-cinema-vm-source-result-2026-11-01.md and JSON.
**1 Nov feed research chosen (#323):** owner delegates the planning direction; research
feed access, no manual or paid provider acceptance. Six candidates compared; UK Cinema API
Lite is the first enquiry candidate (£9.99/month displayed, ten cinemas), not a verified
nine-venue source. Formats omitted; trial billing/VAT/retention/upstream freshness unresolved.
Earlier £0 subscription pick unchanged. Unsent supplier enquiry/.eml prepared; stop before
contact/account/trial/key/payment/live feed sampling, then exact full contract approval.
Report: docs/reviews/ab-cinema-feed-research-2026-11-01.md. No batch/split/source scope change;
AB6/AB7 remain unstarted, AA10c/other sittings excluded.
**1 Nov £0 reaffirmed/free source obtained (#324):** paid-provider enquiry (#323) parked.
CinemaTimes dated HTML returns 869 rows/1–7 Nov across all four ODEON venues, with identical
local/existing-Railway body and programme hashes. No new browser/runtime/hosting/app/data
change. JSON-LD capped at 50/page; parse HTML. Kilmarnock's 34 official IDs/times agree;
two title conflicts include a double bill. Upstream twice-daily sync, full horizon, original
year, cancellation/DST and sustained access remain explicit gaps. What’s On four 429s,
no retries. Propose original AB6 → AB7, one branch/PR each; withdraw browser-dependent
AB6a/AB6b recommendation. Full revised source/build/recurring execution/cost contract is
still an owner checkpoint. £0 subscription, no new hosting/paid enquiry/trial/payment.
Report/audit: docs/reviews/ab-cinema-free-source-results-2026-11-01.md and JSON.
AB6/AB7 remain unstarted; no AA10c or other sitting.
**2 Nov complete revised contract prepared (#325):**
docs/reviews/ab-cinema-build-contract-2026-11-02.md supersedes the old contract/amendments.
All nine/Film first; proposed original AB6 → AB7/two PRs, six HTTP adapters/five tables,
read API and daily refresh after the existing 08:00 UTC maintenance job, no new hosting/
credentials/configuration. Daily cadence, 30-hour observation/36-hour evidenced-upstream
stale limits, variable horizons, ten-year Older films rule, uncertainty/Unconfirmed and
navigation choices need owner approval. £0 data; existing hosting usage unmeasured.
Four local repeats: 707 rows/667 retained IDs/starts; four unexplained missing future
Braehead starts, no cancellation claim. Audit: ab-cinema-source-repeat-2026-11-02.json.
“Proceed” covered preparation, not the resulting full contract. Implementation stays
planned/unstarted; exact live dry-run/write/enable gates persist. No AA10c/other sitting.
**2 Nov newer/any-older filter request (#326):** revise the same proposed contract to
All films/New releases/Older films/Unclassified, withdrawing the unapproved ten-year rule.
Propose evidenced first UK run versus returning/reissue films of any age; classify per
showing, independently of original-year confidence. Unknown evidence stays explicit.
API query becomes releaseCategory, replacing olderOnly in the draft. No new source/cost/
hosting/app change; exact definitions and complete contract approval still stop AB6/AB7.
**2 Nov contract accepted/sitting 5 implementation authorised (#327):** Craig's “proceed”
accepts the complete revised contract including #326 run-category definitions. Integrate
planning through normal review/CI/production SHA proof, then original AB6 → AB7, one branch/
PR each. No further full-contract approval is pending. Exact live dry-run/read/count/write/
enable gates remain; collection seeds disabled. All nine/Film first/£0 data retained; no
new hosting/configuration/credential/paid tier, no AA10c or other sitting.
Source: eight points in `docs/owner-snags-2026-10-28.md`, reconciled against source/live
`3e07c19`. Phone-readable proposal: `docs/reviews/group-ab-plan-2026-10-28.md`.
Criteria below were authored on 28 Oct, not recovered from April. Re-verify at batch start.

**Seven batches, five separately authorised sittings.** One branch/PR and full normal
verification/close-out per implementation batch; clean local `main` between batches,
sequential execution, no stacked branches or parallel agents. A sitting's approval does
not approve the next. Preserve AA10b's final-total checkpoint and all existing owner
actions; AA10c is excluded. All three approved planning commits reached `main` through
reviewed, seven-job-green PR #117 (`d413b4d`) before AB1 began; their history is preserved.

Settings preserve this ledger's existing model mapping, rather than reviewing current
product lineups. Deep = Opus 5 / GPT-5.6 Sol; Standard = Sonnet 5 / GPT-5.6 Terra. The
strictest batch sets its sitting's effort. Resolve an unavailable model with Craig.

| Sitting | Ordered work and checkpoints | Claude Code / Codex |
|---|---|---|
| 1 | ~~AB1~~ (`ad2c992`) → ~~AB2~~ (`c187ed7`), complete; separate race repair PR #120 (`bf0eb36`); both owner picks approved before AB2 build | Opus 5 `high` / GPT-5.6 Sol High |
| 2 | ~~AB3~~ (`5cfa467`), complete; all four pre-build picks approved, real-phone receipt remains owner acceptance | Opus 5 `high` / GPT-5.6 Sol High |
| 3 | ~~AB4~~ (`df6824a`), complete 31 Oct; native production header/Search/both themes/keyboard accepted; approved re-add cold-launch/resume Home | Opus 5 `high` / GPT-5.6 Sol High |
| 4 | ~~AB5~~ report complete (b9f7dd7); programme feasibility unproven, free links / Film first picked | Opus 5 `high` / GPT-5.6 Sol High |
| 5 | ~~AB6~~ (`72ff0bd`, final354f34c) → ~~AB7~~ (PR128/bf70319 +67d22ec +190906ac); complete4Nov after accepted source/coverage/cost/contract checkpoints; all normal gates and actual programme/UI proof | Opus 5 `xhigh` / GPT-5.6 Sol Extra High |

Sitting 1 shares Home's surface and tests. AB3 introduces an event/preference; AB4 needs
the installed phone. Neither needs to hold up the confirmed Home fixes. Cinema discovery
must establish feasibility before promising a nine-venue build; AB7 consumes AB6's contract.
Cost: five sittings, owner stops and full gate/CI/deployment per implementation batch.
Cinema fees, request load and ongoing maintenance cost remain unknown until AB5.

| Batch | Scope and size | Claude Code / Codex | Status | Result |
|---|---|---|---|---|
| ~~AB1~~ | ~~Actionable attention and correct links (snag 5), 🟡~~ | ~~Opus 5 `high` / GPT-5.6 Sol High~~ | **shipped** | PR #118, merge `ad2c992`; current actionable identification, read-time reconciliation, precise destinations/guidance and mutation/replay refresh. Full local/PR/main gates and exact API/web SHA/readiness; live read-only queue/doubt comparison agrees at zero. |
| ~~AB2~~ | ~~Collection meanings, watched coverage and breakdown (snags 2, 3, 7), 🟡~~ | ~~Opus 5 `high` / GPT-5.6 Sol High~~ | **shipped** | PR #119, merge `c187ed7`; approved Summary cards, exact owned-watch count, older-response Unavailable, profile cache isolation and mutation/replay refresh. Full local/PR/main gates and API/web exact SHA/readiness; live read-only comparison agrees for both people. |
| ~~AB3~~ | ~~Mark's new-title notifications (snag 4), 🟡~~ | ~~Opus 5 `high` / GPT-5.6 Sol High~~ | **shipped** | PR #121, merge `5cfa467`; approved Mark-only first-owned-title trigger, default-on preference, atomic outbox/receipt and retry/concurrency safety. Full local/PR/main gates and exact API/web SHA/full readiness; live credential-safe grants/category/preferences verified. Genuine later add/real-phone receipt remains owner acceptance. |
| ~~AB4~~ | ~~iPhone launch and top bar (snags 1, 6), 🟡~~ | ~~Opus 5 `high` / GPT-5.6 Sol High~~ | **shipped 31 Oct** | PR #122, merge df6824a: owner-approved measured 32px header/Search gap, native original production Archive/Search sharp in both themes and keyboard normal. Approved re-add restores cold launch Home and preserves Home resume without problems; no navigation repair. Full local/seven-job PR/main CI, exact API/web SHA/full readiness and read-only bootstrap smoke pass. All AB4 owner checks met; old bundle/internal launcher mechanism uninspected. |
| ~~AB5~~ | ~~Nine-cinema source feasibility (snag 8, report), 🟡~~ | ~~Opus 5 `high` / GPT-5.6 Sol High~~ | **report complete** | PR #123, merge `b9f7dd714ed44d55d9a445195bd51ff02159dc20`; nine-venue report, official programme targets, source/cost/maintenance findings and concepts. Free links / Film first selected, all nine retained. Craig accepted report complete with programme feasibility unproven (#313): real programme/older-film/booking/horizon/cancellation evidence remains unmet after one approved historical GET returned 403, no retry. Seven-job PR CI 41205867259 and exact API/web/readiness pass; final handoff proof in PR #123. No app build; next build needs revised scope/separate go. |
| ~~AB6~~ | ~~Cinema programme ingestion, 🔴~~ | ~~Opus 5 `xhigh` / GPT-5.6 Sol Extra High~~ | **shipped** | PR125/merge72ff0bd,3Nov; ten clean local/exact PR41678065707/main41681152577 seven-job gates, API2621/no skips/C63/F62+1/W61+2/jobs6. Exact API/web/full readiness; actual071/grants/withheld credentials. Railway all-nine63GET/all200/1838-row artifact validated, exact3mapping import/enable9;163 source films/core counts unchanged. Both-profile real filters pass1739 future at check, New0/Older1/unclassified1738; partial horizons/unknowns explicit. Token reference only applied/API drift untouched; source fees0/resources unpriced. Final354f34c/exact seven-job CI41683888744/API+web/full readiness passed before separate AB7. Proof: ab6-railway-acceptance-2026-11-03.md. |
| ~~AB7~~ | ~~Local-cinema discovery screen (conditional), 🟡 provisional~~ | ~~Sonnet 5 `high` / GPT-5.6 Terra High~~ | **shipped** | PR128/bf70319 + same-branch display follow-up67d22ec and causal Home readiness190906ac,4Nov; clean ten local/API2621/no skips/shared167/web757, exact manual41753476409 all7/C70/F69+1/W68+2/jobs6/all18 cinema cases. Exact API/web/full readiness; real Craig/Mark/both375px themes/16 filtered API-render reads match1,617 future showings/141 groups, all Unclassified/New0/Older0, nine enabled/partial coverage explicit. No source request/domain write; unknown identity/year/run retained. Next scheduled access unproved, fees0/resources unpriced. Final main verification stamp in PR128; report ab7-implementation-2026-11-03.md. |

Deep/high: AB1 has silent wrong actions despite passing tests; AB2 needs meaning/design
review; AB3 needs transactional/idempotent notifications; AB4 must challenge unsuccessful
diagnoses; AB5 must establish source feasibility. AB6 is Extra High because unfamiliar
sources can silently persist wrong showtimes. AB7 becomes Standard against an accepted
contract. Revalidate AB6/AB7 scope, size and criteria from AB5 before a build go; split
source adapters further if warranted, with Craig's revised-plan approval.

### AB1 — Needs attention must describe something actionable

- Reproduce the reported 1 waiting proposal and 48 year disagreements with zero actionable
  queue/doubts. Health checks use the destination's current ownership, identity and
  unresolved-state rules. Never delete historical evidence just to hide warnings.
- Regress resolved/kept/moved/binned/sold cases, still-owned unresolved cases and a genuine
  old proposal. A resolved old lookup cannot keep a warning alive.
- Resolution refreshes attention. Reconcile/refresh the server's saved daily result as
  needed; browser invalidation alone cannot fix a false saved warning. Preserve operational
  checks and once-per-new-problem push behaviour; no fabricated live check or notification.
- Links reach the correct settings tab/list: eBay, assistant, identification and jobs.
  Owner-only issues give guidance. Another person's device warning must not imply that
  Craig's own device settings repair it. Test the destination's content, not just hrefs.
- Full local gate/E2E, exact-head seven-job PR/main CI and production SHA/readiness;
  read-only live comparison of attention versus its actionable lists.

### AB2 — Collection descriptions, watched coverage and visible breakdown

**Shipped 29 Oct in PR #119 (`c187ed7`); Craig approved Summary cards/wording and the exact one-field
contract (#303) before build.** See
`docs/reviews/ab2-collection-review-2026-10-28.md`: Summary cards (recommended) versus
Plain rows, with the exact one-field stats proposal. Build plan:
`docs/reviews/ab2-build-plan-2026-10-28.md`. All acceptance criteria below remain in force.

- **Checkpoint before build:** present phone-size layout/wording alternatives; stop for
  Craig's pick. Recommendation: short descriptions, owned-watched coverage, small visible
  breakdown preview and expandable full charts. Existing five meanings stay available.
- Watched becomes the signed-in person's distinct watched currently owned titles against
  current owned titles. Rewatches/extra copies count once; downloads count; sold/donated/
  binned copies follow the canonical ownership rule. Preserve the diary and account privacy.
- Propose additive `ownedWatchedMovies` in existing stats/shared-zod contracts, preserving
  `watchedMovies` as the whole-diary metric. Obtain exact API approval with layout picks;
  old/cached responses cannot invent zero when the new field is absent.
- Explain titles/copies, overlapping formats, value coverage and matching. Keep identified
  meaning intact. Record a scoped supersession of #299 for watched and chosen presentation.
  Preserve format/location/genre/decade data and missing-spend caveats, without re-pricing.
- Regress both counts after watches and collection changes, account isolation, old responses
  and chosen design at 375 px/both themes. Full gate/E2E, exact-head CI and production
  readback; live snapshot numbers are examples, not pinned expected counts. No data rewrite.

### AB3 — Notify other people when Mark adds a new film

**Shipped 29 Oct, PR #121 (`5cfa467`), after all four owner picks (#306).**
Approved contract: `docs/reviews/ab3-owner-checkpoint-2026-10-29.md`.
Verification: `docs/reviews/ab3-verification-2026-10-29.md`. Genuine later Mark addition
and Craig's real-phone receipt remain owner acceptance; no fabricated production push.

- **Checkpoint before build:** approve the exact trigger, stable identification of Mark,
  preference/contract change and wording. Recommended: first currently owned copy of a
  title; an extra edition alone does not notify. Do not silently generalise to all senders,
  compare mutable display names, or assume every viewer is Mark.
- Each other active profile gets one event; Mark gets none. Link to the title. Cancelled,
  failed and duplicate-refused additions send nothing. Edits, imports, restores, identity
  corrections and historic additions do not trigger a retrospective flood.
- Queue atomically with the collection addition in the existing outbox. Concurrent adds,
  offline replay and lost-response retries cannot duplicate the event. Delivery failure
  cannot roll back a committed add. Prove these cases against real Postgres and fake push.
- Proposed category `collection_additions`; DB `collection_additions_enabled`; JSON
  `collectionAdditionsEnabled`; default on. Preserve existing quiet-hours/digest/device/
  suppression rules. Approve the exact additive migration/DTO/shared-schema plan first;
  guarded read/backup grants must preserve withheld credential columns.
- Full gate/E2E/exact-head CI and production SHA/readiness. A genuine later addition and
  real-phone receipt remain owner acceptance; no production test film or fabricated push.

### ~~AB4 — Installed-iPhone launch and blurred top bar~~ 🟡 **shipped 31 Oct (`df6824a`, PR #122)**

**Acceptance met:** affected-device reproduction/measurement before approved repair; native
original production Archive/Search sharp in both themes, keyboard normal. Approved re-add
restores Home cold launch and preserves Home resume; no launch repair. Full gates, exact
PR/main CI and production SHA/readiness pass. Old installed bundle/internal target remains
uninspected historical evidence, not a claimed vendor mechanism. No AB4 owner check remains.

- Establish affected phone/browser mode, served version, re-add history, theme, Search
  state and cold launch versus page resumption. Live `/` manifest and opaque CSS already
  exist; neither is a successful reproduction of the reported problem.
- **Checkpoint:** obtain affected-device observations, then show the cause and proposed
  repair before changing launch/navigation/iOS chrome. If re-adding fixes launch, record
  that without inventing a code repair. If evidence is unavailable, report the open criterion.
- Preserve login returns, notification/deep links, back/offline behaviour, normal resume
  state, safe areas and search keyboard focus. Never force every foreground/navigation
  event to Home. Separate the app header from the iOS clock/battery region and modal dimming.
- Compare actual device before/after, both themes and Search states. Any code repair gets
  full gate/E2E/exact-head CI and production SHA/readiness. Keep device acceptance open
  until observed; token-level tests cannot close a real-iPhone appearance report.

### AB5 — Can the nine cinemas supply reliable programmes?

**Report complete 31 Oct (#313), PR #123 merged b9f7dd7:** free official programme links,
all nine retained, Film first future concept. Craig explicitly accepted closing the report
with real programme/older-film/booking/horizon/cancellation evidence unmet after the one
approved sample returned 403. The original criteria below remain the historical contract;
this exception closes only the report, never asserts source feasibility or waives AB6 gates.

- Report on all nine intended venues: Odeon Kilmarnock, Glasgow Silverburn Cineworld,
  Odeon Glasgow Quay, Odeon Braehead, Odeon East Kilbride, Glasgow Science Centre,
  Glasgow Film Theatre, Everyman Glasgow and Vue St Enoch. Verify current identities;
  do not silently substitute a branch or promise unsupported venues.
- Per source: showtimes/reissue coverage, representative real shape, stable film/screening
  identity, booking links, horizon, freshness/cancellations, access permissions, authentication,
  licence/retention, request limits and fees. Public-source research is intended; any live
  integration/sample run stops for exact read-scope approval under `group-start.md` first.
  No bulk scraper, production ingest, account purchase, geolocation or credential change.
- Distinguish original film year from reissue/event date and unknown metadata. Check older-
  release coverage against real approved programme examples; absent evidence is a gap,
  never proof a venue has nothing showing. Do not guess provider payloads for fixtures.
- Propose source options, phone-size concept, freshness/failure policy, coverage matrix,
  fees/request load/maintenance and revised AB6/AB7 scope. Reduced venue coverage needs
  Craig's decision. **Stop after the report** for source, cost, coverage and concept picks.
- Report-only completion needs document/source verification, not an invented app gate or
  deploy. No schema/API/job/hosting choice is approved by discovery alone.

### AB6 — Cinema programme ingestion (shipped 3 Nov)

**Production accepted and shipped PR125/merge72ff0bd under #334.** All ten clean local
checks/API2621/no skips/shared167/web738, exact PR41678065707 and main41681152577 seven
jobs C63/F62+1/W61+2/jobs6 pass. Exact API/web/full readiness, actual071/nine disabled
seeds/role credential guards pass. Fresh Railway63GET/all200/57.076s/all-nine1838-row
artifact validates; exact1838-row/3mapping import and enable9 completed. Catalogue/diary/
auth counts unchanged. Both-profile actual filtered programme reads pass;1739 future
showings/152 groups at check, New0/Older1/Unclassified1738. Partial source horizons and
unknown identity/year/upstream age remain explicit; next scheduled run is not claimed
observed. Only existing-job token reference applied; API drift untouched; no source fee,
resource use unpriced. Final handoff CI/readiness must pass before separate AB7 starts.
Report: docs/reviews/ab6-railway-acceptance-2026-11-03.md (exact JSON/snapshot/write proof).

The older implementation/source/owner-stop entries below retain their dated evidence;
standing334 and this actual production acceptance supersede their known-stage stops,
not their failed sample hashes or unresolved data facts.

**Standing completion approval #334, 3 Nov, supersedes the known authorisation stops below.**
Craig approves the cause-first repair and all known remaining cinema feature stages.
PR #127 code3d71b71/final-main62467f4 closes the 47px WebKit poster collapse with full
local/PR/main/final-doc seven-job gates and exact production API/web/full readiness.
Normal merge into preserved AB6; docs histories retained, no code conflict. Focused
integrated checks precede the accepted public-page-first Vue implementation. Bounded
all-nine evidence, source-specific corroborated mappings, prepared existing-job reference,
disabled deploy/programme-only import/nine-row enable and AB7 remain sequential evidence
gates, not repeated permission questions. No fee/service/credential/coverage/category
concession or unrelated API restart drift; no other sitting. Historical reports below
retain what was unapproved at their dates; #334 accepts their prepared known next stages,
not unproved source facts. No source/production cinema action from this integration.


**3 Nov absolute CI stop:** report-only 282eb9e PR CI 41643751573 has six passing jobs,
E2E failure: C62/F61+1/W59+one failure+2/jobs6. WebKit film-page random-pick promotion
never reaches expected Suggested voted title; saved page remains film detail. Trace
records click/no suggestion POST, cause unconfirmed. App/shared/hosting code identical
to prior green a1604e8; no contemporaneous main reproduction or flakiness claim. No rerun,
assertion/timeout/skip waiver or implementation. Full artifact/trace and sanitised evidence
retained. Separate cause-first investigation/minimal repair proposal:
docs/reviews/ab6-vue-session-ci-stop-2026-11-03.md, UNAPPROVED. Own fix branch/PR from
verified green main, full normal code-only close-out then normal preserved AB6 integration/
reverification. Earlier source build question is on hold: build-only acceptance cannot
approve this repair or clear the observed CI failure. A later documentation CI pass cannot
waive it. All-nine/source-build/production gates below remain; no other sitting.


**3 Nov report-only Vue experiment completed (#333), build amendment awaits owner:**
Craig approved the exact two-GET/45-second anonymous public-page/session plan. Clean
a1604e8/all-seven PR CI 41611271232 before execution. At 13:14 UTC both GETs return 200;
page sets ordinary state, same-session 4 Nov programme has 48 sessions/15 films. Actual
481,312 bytes/1.454s; no retry/extra source/TMDB/DB/implementation/production action.
Session cause/recurrence remain unproved versus changed time/cache. Source facts support
three director comparisons, but metadata records remain provider-scoped; real read-only
mapping gate refuses Vue picks. All 48 Unclassified; earlier failed all-nine artifact stays
failed, no splicing. Full report/audit/facts:
docs/reviews/ab6-vue-session-investigation-2026-11-03.md/JSON.
Concrete revised build in docs/reviews/ab6-vue-session-build-amendment-2026-11-03.md is
UNAPPROVED/unimplemented: one ordinary public-page GET per active Vue pass before its selected
today/tomorrow date GETs, same in-memory client, inside unchanged total/sub/body/time/rate
caps. Preserve nine venues/strict identity/categories/whole-Vue failure and all-nine gate.
Cost: one bounded GET within existing totals/full verification cycle, £0 source fees and
resource use unpriced. Stop for that build go; completed research permission is spent.
Further fresh all-nine/actual row/identity/mapping and exact config/deployment/import/enable
remain separate owner checkpoints. No AB6 close-out/AB7/AA10c/other sitting.


**3 Nov fresh live gate unmet (#332):** one owner-approved read on clean a038709 after
all seven PR CI 41550182406 jobs passed. Actual 62 GETs/12 metadata/6,135,897 bytes/60.197s;
eight venues/1,800 rows. Vue 3 Nov succeeds/49 rows, 4 Nov 401 stops host; failed prefix
quarantined/no retry. All rows Unclassified/no verified global identity/complete dates.
Three unapproved metadata candidates lack independent corroboration; one ambiguous record,
backlog 143. Exact artifact loader refuses all-nine import; disposable counts/nine disabled
flags unchanged. Full report/audit/complete normalised snapshot:
docs/reviews/ab6-acceptance-read-2026-11-03.md/JSON and compressed snapshot alongside.
The accepted today/tomorrow feasibility is unmet: stop/re-plan before implementation.
Recommend only the concrete report-only two-GET/45-second ordinary anonymous Vue page/session
plan in docs/reviews/ab6-vue-session-plan-2026-11-03.md, UNAPPROVED/unrun. Session state is
an unproved hypothesis; completed one-pass permission covers no further request. No silent
eight-venue/today-only/failed-prefix/category concession. Changed build needs accepted revised
contract; further fresh all-nine/row/identity review and exact configuration/deployment/
import/mapping/nine-row enable remain owner stops. No AB6 close-out/AB7/AA10c/other sitting.
Historical accepted scope and verification follow; they do not override this live result.

**Contract accepted 2 Nov (#327).** Complete source/build basis:
`docs/reviews/ab-cinema-build-contract-2026-11-02.md`, including #326 release-category filters.
Start after planning integration on clean green main. Real all-nine coverage/dry-run/count/
write/enable checkpoints remain; historic evidence does not prove complete horizons.
Re-plan if source feasibility changes scope. No new paid service, hosting or credential.

**2 Nov research complete (#329), revised build accepted (#330):** the approved report-only gap pass
observed Vue for 2–3 Nov, then 4 Nov 401/no retry; TMDB provided three metadata candidates
and confirmed free non-commercial use with attribution. No new verified mapping or current
first-run classification, no fresh eligible all-nine artifact. The concrete amendment in
docs/reviews/ab6-free-gap-investigation-2026-11-02.md is accepted for implementation:
Vue two-date limit, bounded/cached metadata within existing caps, reviewed identities,
strict categories retained, and preparation of an existing-job token-reference diff/plan.
Token-reference read-only plan succeeds (0 add/2 change/0 destroy); no apply. Amended full
local ten-command gate passes. The observed assistant Chromium failure was an absolute
verification stop; approved separate #331 repair PR #126/7b67375 establishes the 48px
empty-log clipping cause and repairs it without weakening assertions. All repair local/
PR/main/final-doc gates and exact API/web 6d0f676/readiness pass. Green main merges into
preserved PR #125 as 5b02ab8. All ten clean checks/API 2,609/no skips/shared 167/web 738,
exact local C62/F61+1/jobs6 and all seven PR CI 41547976591 jobs (W60+2) pass. Final
documentation-head proof is in PR #125. Current report/JSON:
docs/reviews/ab6-post-assistant-verification-2026-11-03.md; exact fresh read proposal:
docs/reviews/ab6-next-acceptance-read.md. Actual config apply/new live pass/deployment/
import/mapping/enable remain separate owner decisions.
The completed investigation is not a renewed source permission or an AB7 go.

- Implement approved sources/coverage from approved real specimens. Programmes are separate
  from the release calendar and owned catalogue; browsing creates no copies or diary entries.
- Preserve stable identity/bookings, deduplicate ingestion/source overlap and handle
  cancellations. UTC storage and Europe/London display/DST must agree. Original release
  year, reissue date and missing identity/year remain distinct; ambiguous film matches stay
  unresolved rather than being linked to the wrong catalogue title.
- Failed/empty/stale/partial/healthy refreshes have distinct coverage/timestamps. Bound
  requests and retention. A stale screening cannot masquerade as bookable; a fetch failure
  cannot mean “nothing showing”. Follow approved licence, rate and attribution conditions.
- Authenticated shared-zod API, approved route-inventory additions, guarded read/backup
  grants and reversible migration. Reuse existing jobs only if suitable; hosting/variables/
  credentials need owner approval. Update the architecture map when the pipeline changes.
- Real-Postgres/provider-fixture/job/DST/failure regressions, full gate/exact-head seven-job
  CI and production SHA/readiness. Stop before approved live acceptance runs; report actual
  venue coverage and freshness without a blanket “nine cinemas work” assertion.

### AB7 — Find a film showing nearby (shipped 4 Nov)

**Shipped4Nov: PR128/bf70319 + same-branch display67d22ec/Home readiness190906ac under327/330/334.**
All local/exact manual seven-job gates and real both-profile/theme production programme
checks pass; final code/docs main verification is stamped in PR128. Source gaps/unknowns
and next scheduled access remain explicit accepted limits. Original criteria/history follow.

**Authorised within sitting 5 (#327); waits for accepted AB6.** Film first and the full
contract including #326 categories are accepted. Do not start before AB6 closes on clean
green main with actual source/coverage acceptance and exact live checkpoints met.

- One view grouped by film, with approved venue selection, date/time and validated booking
  links. Multiple venues/showtimes remain distinct under a film. Show coverage and freshness;
  booking opens the venue, never buys a ticket. Preserve the current disc/release calendar.
- Include current new releases and older/reissue screenings, with the proposed
  All films/New releases/Older films/Unclassified selector (#326). Final run-category
  definitions are accepted in #327; Older films has no ten-year cut-off.
  Keep watched older favourites discoverable. Ownership and personal watch status may explain relevance; “older”
  cannot mean “unwatched”. Clearly label uncertain identity/year; no paid/model ranking assumed.
- Honest loading/empty/failed/stale/partial states. Settle navigation in the picked design,
  retain route/access assertions and seek approval for intentional inventory additions.
- Fixtures-backed browser → API → programme flow, personal watch isolation, multiple
  venues/showtimes, bookings and provider failure at 375 px/both themes. Full gate/exact-
  head seven-job CI/production SHA/readiness. Actual programme reads need separate live
  acceptance authorisation; show the delivered coverage, including any approved gaps.

## Group AC — the 4 Nov snags, drafted 4 Nov

**Drafted 4 Nov at Craig's word (#335); all four sittings authorised the same day, to run
in order.** The eight points and their reconciliation against the code are in
`docs/owner-snags-2026-11-04.md`. Seven batches in four sittings: one branch and PR per
batch with normal verification and automatic close-out, clean `main` between batches,
sequential, no stacked branches. Craig's go ("work on all these sittings sequentially")
covers every sitting; each owner checkpoint still stops the run until he answers. AA10c and
existing owner actions stay outside the group.

Settings: Deep = Opus 5.5 / GPT-5.6 Sol; Standard = Sonnet 5.5 / GPT-5.6 Terra. Claude
Code's tiers move from the 5 to the 5.5 models; Codex names are unchanged. The strictest
batch sets its sitting's effort. Resolve an unavailable model with Craig.

| Sitting | Ordered work and checkpoints | Claude Code / Codex |
|---|---|---|
| 1 | AC1 → **checkpoint: Craig picks AC2's mock-ups** → AC2 | Opus 5.5 `high` / GPT-5.6 Sol High |
| 2 | AC3, stopping after its dry run for **Craig's review before the live write** | Opus 5.5 `xhigh` / GPT-5.6 Sol Extra High |
| 3 | AC4 → AC7 | Opus 5.5 `high` / GPT-5.6 Sol High |
| 4 | **checkpoint: AC5's tables, states and wording** → AC5 → **checkpoint: AC6's switch and wording** → AC6 | Opus 5.5 `xhigh` / GPT-5.6 Sol Extra High |

Sittings 1 and 2 are independent and can run in either order. Sitting 3 needs 2: posters,
badges and one entry per film come from AC3's identities. Sitting 4 needs 3: trips start
from AC4's film page and the digest opens AC4's view. Cost: seven PRs, each with the full
local gate, seven-job CI and a production deploy, and four owner stops.

| Batch | Scope and size | Claude Code / Codex | Status |
|---|---|---|---|
| ~~AC1~~ | ~~"Needs you" on Home for each person (point 2), 🟡~~ | ~~Opus 5.5 `high` / GPT-5.6 Sol High~~ | **shipped** 4 Nov: PR #130, merge `57afee172aae2b0c62298f37c023c775641406ad`. `GET /api/v1/needs-you` (no migration) and Home's row for everyone; shelf keepers = admins + `MARK_PROFILE_ID`. Local API 2,632 on Postgres, shared 169, web 772, C71/F70+1 local; PR CI 41858935671 all seven, C71/F70+1/W69+2/jobs6. Live read-only check after deploy: Craig sees 2 to give back and 2 to put back, Mark 2 to ask Craig for and the same 2 to put back. Push and phone rendering not observed. |
| ~~AC2~~ | ~~Home redesign: one ledger, varied modules, sharper banner (points 1, 8), 🟡~~ | ~~Opus 5.5 `high` / GPT-5.6 Sol High~~ | **shipped** 5 Nov: PR #131, merge `f7968a719b893b403b25aaceeac5f59ddf76a6ca`. Craig's picks A, T1 and Feeling lucky in the featured film (#337); one ledger, one featured film, three rows and a short Closest to complete list, no film twice; banner T1 58 KB WebP kept on the device. Measured at 375 px: banner 2,057,722 → 60,092 B, layout shift Craig 0.234 → 0.000, Mark 0.219 → 0.012. Local API 2,635, shared 170, web 796, C75/F74+1; PR CI 42001355662 all seven. Changed expectations reported in the PR. Phone rendering is Craig's observation. |
| ~~AC3~~ | ~~Cinema film identities and first run versus rerun (point 6), 🔴~~ | ~~Opus 5.5 `xhigh` / GPT-5.6 Sol Extra High~~ | **shipped** 6 Nov: PR #132, merge `22cffef1a91d9a342bc62ab9847635730dad8f0a`. #335's identity rule with Craig's famous-classic rule (#339); runs labelled with their reasons; 48 TMDB requests a run; Craig's review list on Identify films. Dry run 5 Nov: 72 of 96 films linked, 7 to review, 1 unlinked, 16 events. First live run 6 Nov: 16 films linked, 246 showings first run, 1 title to review, 65 lookups queued (to about 10 Nov). **Owed read-back complete 8 Nov:** eight confirmed future Rocky reruns across four ODEONs, UK release 1977 · rerun. Metadata 29 pending; remaining source identities/review and phone observations stay separate. Craig's #340 close-out is unchanged. Local API 2,657, shared 175, web 804, C77/F76+1; PR CI 42046772647 all seven; main CI 42082987196. Phone rendering is Craig's observation. |
| ~~AC4~~ | ~~Movie night's At the cinema view and a page per film (point 3), 🟡~~ | ~~Opus 5.5 `high` / GPT-5.6 Sol High~~ | **shipped** 6 Nov: PR #133, merge `5804a87b029dc75bad8a2ba2bc8e9b59a50acfb3`. The Cinemas page is Movie night's At the cinema view (`/cinemas` redirects): This week and Coming up film first, each film with poster, run badge, cinemas and next showing; listings not yet matched and events as rows; run, day and cinema filters in the address; cinemas listed only to a date named. A page per film (`/movie-night/cinema/<key>`, stable for a listing once linked) lists every showing by day then cinema, each time a chip with its format that checks tickets under AB7's rule. Past screenings fold; Plan a cinema trip sits beside Start a screening; Home's At the cinema is a poster strip. Two read routes with zod, no migration (#341); a listing gathers its own source's rows of one title (#342). Local API 2,666, shared 183, web 828, C82/F81+1, jobs 6; PR CI 42190841726 all seven (C82/F81+1/W80+2/jobs6); main CI 42192850416. Live read-back after deploy: both people get 16 linked films this week, all with posters, 92 listings not yet matched (1 waiting for Craig's check) and 24 events; GFT and Vue list to 7 Nov, the ODEONs to 12 Nov, the rest the fortnight; Clayface's page has 9 showings, all with ticket links. Changed test expectations are listed in the PR. Phone rendering is Craig's observation. |
| ~~AC5~~ | ~~Cinema trips: invite, reply, suggest another time (point 4), 🔴~~ | ~~Opus 5.5 `xhigh` / GPT-5.6 Sol Extra High~~ | **shipped** 7 Nov: PR #135, merge `6384c61c4aa0528ca5c7152d8ba55d9ce9699d2e`. Craig's checkpoint answer "Approve all 8" (#345), built as #346: migration 072 (`cinema_trips`, `cinema_trip_invitees`; guarded grants to both roles; the downgrade refuses while a trip exists). Propose from a time on AC4's film page to anyone active; Going, Not going or Another time; the proposer accepts or keeps a suggestion, moves the trip, invites more and cancels, each write against the trip's revision under a row lock. Six pushes under the Movie night switch, deduplicated by revision; the morning-of reminder in the 08:00 UTC pass, `too_late` when quiet hours or digest mode would hold it. Trips on their own page, the film page, Movie night (past folded), Needs you (trip items first) and Home's top slot. Local API 2,702 on Postgres (no skips), shared 200, web 877, C89/F88+1, jobs 7; PR CI 42375136720 and main CI 42376631323, each all seven green (Chromium 89; Firefox 88 + 1 allowed skip; WebKit 87 + 2 allowed skips; jobs 7). Live read-back after deploy: Migration 072; both tables empty; both roles have SELECT; both people have 0 upcoming/past trips, no Needs you trip items and no next trip; 137 confirmed future Wild Horse Nine showings. Two Needs you tests' whole-answer expectations gained the two new empty fields (reported in the PR). Phone rendering and push receipt are Craig's observation; the first real trip is his to propose. |
| AC6 | Daily digest of new cinema films (point 7), 🟡 | Opus 5.5 `high` / GPT-5.6 Sol High | **deployed 7 Nov; acceptance open**, PR #136, `46aaba5309bca4d5b4b62ef4a9ec5786f594b5be` (#348, #349). All eight checkpoint recommendations/model substitution approved. Full local/seven-job PR gates and live 073/both-role grants/defaults/silent baseline pass. The final documentation CI click race was separately approved/repaired in PR #137 (#350), merge `7c536d9c99ebd0102a875f099e4bbc29bbbefc06`: local API2741/shared200/web891/C94/F93+1/jobs8 and exact PR CI42400083769 all seven (C94/F93+1/W92+2/jobs8); API/web/full readiness match 18:43 UTC. Final main/handoff CI/parity stamp in PR #137. **Unstruck:** first naturally scheduled qualifying digest/outbox/claim and phone receipt/tap pending; no manual production refresh/digest/trip/feed action. Full evidence/failures in the AC6 implementation and calendar-repair reports.  **8 Nov:** natural 08:04 run evaluated empty; 0 appearances/outbox/claims. Positive delivery/phone acceptance stays open. Exact current main/API/web `417471a`, code CI42402887825 all seven and full readiness pass. **12 Nov:** the natural 9–12 Nov runs each sent a qualifying digest to both people (1, 4, 4 and 2 films; every notification `sent`, one device each), so positive scheduled delivery is proved; unstruck only for Craig's phone receipt/tap. |
| ~~AC7~~ | ~~Separate disc and cinema release calendars (point 5), 🟢~~ | ~~Sonnet 5.5 `high` / GPT-5.6 Terra High~~ | **shipped** 6 Nov: PR #134, merge `5e570bca16f06f9d1c1044804173aef716842649`. Releases is two calendars (#343): Disc releases at `/calendar` (Coming to disc, then the month's 4K, Blu-ray and sale dates with All / 4K UHD / Blu-ray / Sale events chips) and Cinema releases at `/calendar/cinema` (the month's UK cinema dates, then Coming soon), the month in the address. A cinema release showing at one of the nine opens its AC4 film page by TMDB id, never a title. The month endpoint's additive `types` filter with zod; feeds per calendar (`calendar=disc|cinema`), the all-types feed unchanged; one press gives all three links on the one token (#344). Refresh from TMDB and Home's Coming to disc unchanged; no migration. Local API 2,675, shared 186, web 843, C86/F85+1, jobs 6; PR CI 42275791028 all seven (C86/F85+1/W84+2/jobs6). Live read-back after deploy: November holds 18 disc dates (6 4K, 9 Blu-ray, 3 sales) and 79 cinema dates; both people get 6 November releases linked to film pages; 87 listings not matched yet, said on the page. No expectation changed; two typed fixtures gained `tmdbId: null`. Phone rendering is Craig's observation. |

*Why those settings.* AC3 is Extra High because it writes identity links and run labels
across the live programme; a wrong link mislabels showings silently and feeds AC6's pushes.
AC5 is Extra High for two new tables, several people's replies changing one record, and
pushes. AC1 decides who sees what; AC6 adds a preference column and must never push twice.
AC2 and AC4 are Deep for design judgement: the bar is premium, not merely working. AC7
alone needs only Standard; its sitting runs at AC4's setting.

*Choices made while drafting, open to Craig's overrule.* Trip pushes reuse the existing Movie
night switch, so AC6 adds the only new switch. The phone tab stays "Movie night"; the
Cinemas page becomes its At the cinema view and `/cinemas` redirects there. "The people who
keep the shelves" are admins plus Mark's stable profile id (`MARK_PROFILE_ID`, AB3) until
an onboarding plan defines something better.

### AC1 — "Needs you" on Home, for each person 🟡

- A "Needs you" row at the top of Home for every signed-in person, hidden when empty,
  listing only what that person can act on now: discs back but not shelved, and discs asked
  for awaiting handover, for the people who keep the shelves (#335); loans past their due
  date, or out 14 days or more with no due date, for the borrower and the people who keep
  the shelves; and, once AC5 ships, cinema trip invitations awaiting this person's reply.
- Each item names the film and the action and opens the exact place. "Put back" uses the
  existing confirm flow, including choosing another shelf; no second write path.
- Craig's operational "Needs attention" row is unchanged and stays admin-only.
- Derived from existing loan rows: no migration. A profile-scoped read (a new endpoint or
  an additive field) with its zod schema in `packages/shared`, in the same PR. Legacy loans
  with no state keep reading as Out.
- Regress: each item type; each audience (a shelf keeper, a borrower, a third active
  profile who sees no shelf jobs); confirming clears the item for everyone; empty, offline
  and failed states; 375px in both themes.
- Full gate and E2E; after deploy, a read-only production comparison against the loans for
  both people. On 4 Nov that shows Pulp Fiction and Rosemary's Baby to put back, and
  Halloween and The Silence of the Lambs out since 18 Oct.

### AC2 — Home that feels premium: one ledger, varied modules, a sharper banner 🟡

- **Checkpoint before build:** 375px mock-ups in both themes with real production figures
  and real posters — two or three Home directions and two banner treatments — then stop for
  Craig's picks. No production change before them.
- The collection becomes one ledger: titles as the single headline figure; copies with
  on-disc and digital in one line; estimated value as the second figure, its method behind
  a tap; watched as a progress bar against owned titles; formats as one stacked bar that
  opens the full breakdown. Each fact appears once. "Matched on TMDB" leaves Home; it stays
  in Identify films and its existing attention checks.
- The page follows the picked direction: AC1's row and the next planned screening at the
  top (AC4 and AC5 add cinema items to the same slot); one featured film; at most four
  sideways rows; one short caption per row or an info tap; no film repeated across Home's
  rows in one load.
- The banner follows the picked treatment, exported as responsive WebP or AVIF of at most
  200 KB at 3×, theme-aware if picked, still served only after sign-in, cached on the device
  so Home shows no grey flash after the first load, with its aspect ratio reserved.
- No more requests than today; AB7's guard on early taps stays. Measure banner weight and
  layout shift before and after.
- Existing Home tests keep their meaning; an expectation that must change is reported, not
  quietly rewritten. Full gate and E2E at 375px and 320px, both themes, both people.

### AC3 — Cinema films identified, and first runs told from reruns 🔴
**8 Nov read-back obtained:** eight confirmed future Rocky reruns, TMDB 1366, across
four ODEONs; stored reason UK release 1977 · rerun. This fulfils the owed positive
production classification read-back under #340. Morning eligible programme: 1,134 first-run /
8 rerun / 247 unclassified showings. Metadata reports 29 pending lookups; 27 future
source-film rows unverified, 9 in review across Ramayana, Tabby McTat and The Devils.
No mapping repair; phone/filter rendering remains owner observation. Evidence:
`docs/reviews/scheduled-cinema-follow-up-2026-11-08-1130.md`.


- Implements #335's rule, superseding the run rule in #326, #327 and #330.
- Each programme film is matched to TMDB automatically: by the source's own TMDB or IMDb
  id where given; otherwise by title plus at least one corroborating fact (year, runtime or
  director) with one clear winner. Ambiguous or conflicting candidates go to a short admin
  review list and stay unlinked until resolved. Live events (theatre, opera, concerts,
  quizzes) and double bills are recognised and never linked to a film.
- The metadata budget rises enough to clear the backlog (164 films waiting on 4 Nov) within
  days and keep pace with new films, within TMDB's limits and the existing per-run request
  caps; the plan states the numbers. The 30-day positive and 7-day negative caches stay. No
  new service, fee or credential.
- Each linked showing is labelled from TMDB's UK cinema release date: first run within 16
  weeks before the showing, or after it; rerun at 12 months or more before, or when the
  cinema labels it a reissue, anniversary or restoration; anything else Unclassified. The
  stored reason is shown ("UK release 1975 · rerun").
- Existing columns hold links, categories and evidence; no migration is expected. If one
  proves necessary, stop and ask.
- **Checkpoint before the live write:** a read-only dry run over the live programme
  reporting films linked, sent to review and left unlinked, and the category counts, with
  twenty sample links and twenty sample labels for Craig to check. Then the live backfill
  and the daily run.
- **Checkpoint answered (5 Nov, #339):** go, with Craig's famous-classic rule on: a title
  matching one film with 1,000+ TMDB votes, when every other film of that title has fewer
  than 100, counts as agreeing. The backfill rides the 08:00 runs.
- Regress: remakes sharing a title, foreign and alternative titles, anniversary labels,
  previews before UK release, films 4–12 months after release, events, a wrong year from a
  source, a source id that disagrees with the title.
- Full gate and E2E; after deploy, read back identity and category counts live and confirm
  the run filters return first runs and reruns where the programme has them.

### AC4 — Movie night with an At the cinema view, and a page per film 🟡

- Movie night collapses ended and past screenings under "Past screenings (n)", closed by
  default; open and planned ones stay on top. "Plan a cinema trip" sits beside "Start a
  screening".
- Movie night gains two views, At home and At the cinema. The Cinemas page becomes the At
  the cinema view; `/cinemas` redirects there and the navigation entries follow.
- At the cinema is film-first: "This week" and "Coming up" (later dates, as far as sources
  list), each film with poster, run badge, number of cinemas and next showing; filters for
  run type, cinema and date. It says which cinemas are listed only to a date (GFT and Vue,
  two days, on 4 Nov) and keeps the existing coverage, staleness and ticket-link rules.
- A film page lists every showing across the nine, grouped by day then cinema, times as
  chips with format (IMAX, 3D and so on), each with "Check tickets". AC5 adds "Propose a
  trip" here.
- Home's "At the cinema" card becomes a poster strip of this week's films.
- A new film-first read endpoint with its zod schema in the same PR; no migration.
- Full gate and E2E at 375px, both themes, both people, with partial and stale coverage.

### AC5 — Cinema trips: invite, reply, suggest another time 🔴

- **Checkpoint before build:** Craig approves the exact tables, states and push wording.
- **Checkpoint answered (7 Nov, #345):** all eight as recommended
  (`docs/reviews/ac5-owner-checkpoint-2026-11-06.md`): the morning-of reminder, reply pushes to
  the proposer only, the proposer's own move, "Invite more" and "Keep this time", the suggester
  Going on acceptance, and Needs you and Home's top slot for trips.
- A trip holds its proposer, the chosen showing (film, cinema, time and booking link, kept
  as a snapshot), invitees picked from any active profile in any number, and one reply per
  invitee: Invited, Going, Not going, or Another time (another showing of the same film).
  No guests and no reply link that works without sign-in (#335).
- Everyone on a trip sees everyone's reply. The proposer can accept a suggested time: the
  trip moves, other replies reset to Invited and everyone is told. The proposer can cancel.
  A showing the source withdraws or cancels is flagged on the trip.
- Pushes for invitation, reply, change, cancellation and a reminder before the showing,
  under the existing Movie night switch, through the outbox with retry-safe
  de-duplication.
- Trips appear on Movie night (past ones collapsed), on the film page, and in AC1's "Needs
  you" while awaiting this person's reply. "Propose a trip" appears on AC4's film page and
  behind Movie night's "Plan a cinema trip".
- Two new tables, a reversible migration, and guarded `mcu_readonly` and `mcu_backup` grants
  in the same block; no credential columns.
- Regress: simultaneous replies, a reply after cancellation, two suggested times at once,
  an accepted suggestion, a withdrawn showing, three profiles on one trip.
- Full gate and E2E with two signed-in people; push receipt on a phone stays Craig's
  observation.

### AC6 — A daily digest of new films at your cinemas 🟡
**8 Nov read-back:** first natural post-deployment refresh completed 08:04 UTC, partial
coverage, all nine venue observations successful. The 8 Nov digest evaluated empty;
appearances/outbox/claims remain 0/0/0 at 11:55 GMT. The separate 7 Nov missed-day marker
is not a second successful current-day evaluation. **12 Nov read-back:** the 9, 10, 11 and
12 Nov refreshes each found qualifying films (1, 4, 4 and 2) and sent one digest to each
person, every notification `sent` to one device: positive scheduled delivery is proved. Keep
AC6 unstruck only for Craig's phone receipt/tap. No test send or refresh.
Current evidence: `docs/reviews/scheduled-cinema-follow-up-2026-11-08-1130.md`.


**Deployment, 7 Nov:** PR #136, `46aaba5`; #348 approves all eight recommendations.
Code/local/PR CI and production migration/grant/baseline evidence pass. **Acceptance remains
open** until a naturally scheduled qualifying digest is read back; phone receipt is Craig's.
The row and heading remain unstruck. Full evidence: `docs/reviews/ac6-implementation-2026-11-07.md`.

- **Checkpoint before build:** Craig approves the wording and the new preference.
- After the daily refresh, each person with the switch on gets at most one push naming
  films seen for the first time anywhere among the nine, de-duplicated by AC3's identities,
  with run labels, opening "New this week" in At the cinema. Nothing new means no push. A
  film that returns after 30 days or more out of the programme counts as new again;
  otherwise never twice.
- A new Cinemas switch in Notification settings, default on, with "Older films only". Quiet
  hours and digest mode apply.
- New preference column or columns, a reversible migration and guarded grants.
- Safe under a retried, partial or failed refresh: at most one push per person per day, and
  a venue whose collection failed adds nothing.
- Full gate and E2E; after deploy, the first scheduled digest is read back in the outbox,
  never sent by hand. Phone receipt is Craig's observation.

### AC7 — Separate disc and cinema release calendars 🟢

- Releases becomes two calendars: Disc releases (4K and Blu-ray, with sale events as a
  filter) and Cinema releases (UK opening dates), each with its own month view. Home's
  "Coming to disc" stays disc-only.
- A cinema release showing at one of the nine links to its AC4 film page.
- The month endpoint gains an additive type filter with its zod schema. The subscription
  feed can be per calendar; the existing all-types feed keeps working.
- Admin "Refresh from TMDB" is unchanged. Full gate and E2E at 375px, both themes.

## Batch groups

**Grouping rule:** batches share a group when they touch the same files, share a
verification method, or have a dependency between them. Within a group the order is
dependency-derived and **must not be changed**. A group is authorisation to run its
batches back to back — it is **not** permission to merge them together.

Run with `/group-start <id>`. A **checkpoint** is an owner action the agent stops for.

| Group | Ordered batches and checkpoints | Claude Code | Codex | Why it is a group |
|---|---|---|---|---|
| — | 1 · solo | — shipped | — shipped | Foundation; everything downstream depends on it being right |
| — | **checkpoint: provision Neon + Railway + Vercel** → 2 | — shipped | — shipped | Hosting/credential change; first deployment deserves eyes |
| — | 3 · solo | — shipped | — shipped | Auth is security-critical |
| — | ~~4 · solo~~ | — shipped | — shipped | ~~🔴 XL, and a 1,857-row data operation~~ · **shipped** |
| **A** | 5 → 6 | — shipped | — shipped | Same files (`routers/movies.py`, `FilterBar.tsx`, shared schemas); 6 depends on 5 |
| **B** | ~~7~~ → ~~8~~ → ~~9~~ | — shipped | — shipped | Dependency chain: offline queue needs write endpoints; onboarding needs the PWA |
| — | ~~10 · solo~~ | — shipped | — shipped | Large mechanical restructure of a 2,639-line doc |
| — | ~~**checkpoint: generate VAPID keys + set them in Railway**~~ **met 2026-09-09** → ~~11~~ | — shipped | — shipped | ~~Credential change, so it stops for the owner. Solo: push shares no files with 10 or 12, and everything that *consumes* it (20, 22, 37) is far downstream~~ · **shipped.** The checkpoint's second half — a Vercel variable — turned out not to be needed at all (#114) |
| ~~**C**~~ | ~~12~~ → ~~13~~ | — shipped | — shipped | ~~Same domain (sets/collections); 13 reuses 12's UI patterns~~ · **shipped** |
| ~~**D**~~ | ~~14~~ → ~~15~~ | — shipped | — shipped | ~~Both admin-facing read surfaces, same verification shape~~ · **shipped** |
| ~~**E**~~ | ~~16~~ → ~~17~~ | — shipped | — shipped | ~~Both TMDB-driven, same client, 17 reuses 16's patterns~~ · **shipped** |
| **F** | ~~18~~ → ~~19~~ → ~~**checkpoint: live scraper acceptance runs**~~ **met 2026-09-09** → ~~20~~ | **Opus 5 · max** | **GPT-5.6 Sol · Max** | Dependency chain, same files. 5.3's acceptance needs live retailer hits — owner performs those. **All three shipped; the checkpoint cleared 2026-09-09 (#111) and 20 shipped 2026-09-10.** Group F is complete |
| — | 21 · solo | Sonnet 5 · medium | GPT-5.6 Terra · Medium | Hard 7-day wall-clock gate after Batch 20 |
| **G** | ~~22~~ (`c190129`) → ~~23~~ | — shipped | — shipped | Both consume the scraper framework from 19. **23 built 2026-09-10**; its §3.7 live run waits for the owner |
| **H** | ~~24~~ (`590504d`) → ~~25~~ | — shipped | — shipped | ~~**Both blocked on the same two `vercel.json` fixes**~~ — **neither fix was needed.** `camera=(self)` has been live since Batch 2, and photos are served from the API origin that `connect-src` already allows. **25 shipped 2026-09-10**; ~~24 (barcode) still waits on eBay~~ — **24 is unblocked as of 2026-09-10** (`OWNER-ACTIONS.md` #5: eBay Browse needs no partner approval, `DECISIONS.md` #126). Its remaining gate is a person with a phone and a disc, not a credential |
| — | ~~26 · solo~~ | — dropped | — dropped | ~~Conditional on Batch 6 proving insufficient~~ — **Batch 6 proved sufficient; dropped** (`DECISIONS.md` #109) |
| — | ~~27 · solo~~ | — shipped | — shipped | ~~The app's only public surface; needs its own security review~~ · **shipped; reviewed, four defects found and fixed.** (It is in fact the *second* public surface; Batch 17's `.ics` feed came first) |
| **I** | ~~**checkpoint: eBay production API application**~~ **cleared 2026-09-10** → ~~28~~ (`b2a6c27`) → ~~29~~ (`f215bf3`) | — shipped | — shipped | 29 consumes 28. **The checkpoint's premise was false** — Browse needs no partner approval, only a self-service keyset (`DECISIONS.md` #126). Nothing gates the group |
| ~~**J**~~ | ~~30~~ → ~~31~~ | — shipped | — shipped | ~~Strong dependency, same files; caps must exist before tools~~ · **both shipped 2026-09-10.** Group J is complete |
| — | ~~32 · solo~~ | — shipped | — shipped | ~~Small and independent~~ · **shipped 2026-09-10** |
| **K** | **checkpoint: Google + Microsoft OAuth app registration** → 33 → 34 | **Opus 5 · max** | **GPT-5.6 Sol · Max** | 34 consumes 33; credential setup gates the group |
| — | ~~35 · solo~~ | — shipped | — shipped | ~~🔴, needs Supabase Realtime — net new integration~~ · **shipped 2026-09-10 on `LISTEN`/`NOTIFY` instead (#113); no integration was needed** |
| — | ~~36 · solo~~ (`1425f91`) | — shipped | — shipped | ~~Already two phases in one batch~~ · **shipped** |
| — | ~~37 · solo~~ (`50a4828`) | — shipped | — shipped | ~~Table exists since Batch 6; inert until it has ~a year of history~~ · **shipped** |
| — | ~~38 · solo~~ (PR #94) | — built | — built | ~~Formalises work written across earlier batches~~ · **built 19 Oct** (#285) |
| **S** | ~~S1~~ → ~~S2~~ → ~~S3~~ → ~~S4~~ → **~~S8~~ → ~~S5~~** → ~~S6~~ → ~~S7~~ | **Opus 5 · xhigh** | **GPT-5.6 Sol · Extra High** | **Complete — all eight shipped 2026-09-15.** The 2026-09-14 owner snags. Ordered by dependency: S4 needs S3's navigation shape, S6 needs somewhere to put the merged screen, S5 reuses S8's matcher, S7 needs S8's watch history. **No blocking checkpoint** — the two owner actions (S8's live import, S5's first live fetch) sit *inside* their batches and stop there, so the group runs end to end. `xhigh` derived from S8 and S7 |
| — | ~~39 · solo~~ (`b1db470`) | — shipped | — shipped | The go-live collection refresh (`DECISIONS.md` #192). Solo: it touches the import path alone, and its live run waits on a spreadsheet that does not exist yet. 🟡 by size, `xhigh` by blast radius — 1,857 live rows, and two failure modes that announce nothing · **shipped** |
| — | ~~40 · solo~~ (`78dc054`) | — shipped | — shipped | Unblocks 1i step 2 and therefore 39's live run (`DECISIONS.md` #197). Solo: one function in the diary importer, and it must land before any identification run. 🟢 by size, `xhigh` by what it re-enables — ~396 live `movies` rows rewritten, 582 watches behind them · **shipped** |
| — | ~~41 · solo~~ (`2d2858c`) | — shipped | — shipped | The refresh's second silent failure mode, found by running 39's dry run for real (`DECISIONS.md` #198). Solo, and it must land before any `--replace-items`. 🟡 by size, `xhigh` by blast radius — 401 films and 587 watch rows were one command away from coming loose · **shipped** |
| — | ~~42 · solo~~ (`00bdcd9`) | — shipped | — shipped | Precision fix to 41's guard (`DECISIONS.md` #199). Solo and small. 🟢 — but it protects the one thing standing in front of the 1,857-row replacement, and a guard that cries wolf is worse than none · **shipped** |
| **T** | ~~T1~~ → ~~jobs fix~~ → ~~**checkpoint: go**~~ **given 2026-09-23** → ~~T2~~ → ~~T3~~ → ~~T4~~ → ~~T5~~ → ~~T6~~ → ~~**checkpoint: search API account**~~ → ~~T7~~ → ~~T9~~ → ~~T10~~ → ~~T8a~~ → ~~**checkpoint: eBay OAuth set-up + encryption key**~~ **passed 3 Oct** → ~~T8b~~ (`2995b26`, 4 Oct) | **Opus 5 · max** | **GPT-5.6 Sol · Max** | The 2026-09-23 owner snags. **Approved 2026-09-23**; T1 (a fix, `aa112bd`), T2–T7 and **T9 (`4d16723`, 2026-09-25)** shipped. **Craig split T8 on 2026-09-26 and added T10 (#216)**, and said go the same day. **T10 (`db75229`) and T8a (`e2142b7`) shipped on 2026-09-26**; the eBay checkpoint passed on 3 Oct, and **T8b (`2995b26`) shipped on 2026-10-04**, after V9 (#243). Ordered by dependency: T4 needs T2's search and T3's top bar; T6 and T8 share the eBay client. `max` is derived from T8b |
| **U** | ~~U1~~ → ~~U2~~ → ~~U3~~ → ~~U4~~ → ~~22b~~ → ~~20b~~ (first half `548160f`, 1 Oct; second half `abc17d6`, 2 Oct, read back 3 Oct) → 22c (parked 4 Oct with `OWNER-ACTIONS.md` 28, #247) → 21 (go given 28 Sep; from 2 Oct at the earliest) → ~~T8b~~ (`2995b26`, 4 Oct) → ~~38~~ (built 19 Oct, PR #94) | **Opus 5 · xhigh** | **GPT-5.6 Sol · Extra High** | **Proposed 2026-09-26, regrouped at Craig's word the same day. He said go on U1 → U2 the same day, U2's column included; U3 onwards wait on their gates. U1 (`cb1111f`) and U2 (`52fcced`) shipped 2026-09-26, and U3 (`e116ef2`) the same evening at his three picks. U4 (`3974733`) shipped and was applied on 28 Sep. 22b (`eb51568`), added at Craig's word on 28 Sep, shipped on 30 Sep.** Everything left after Group T, in "What is left — Group U, planned 26 Sep" above. U1 and U2 share the Blu-ray.com pages; U3 carries three small calls, the brand assets included (a merge Craig chose); U4 and T8b can share one Railway apply. `xhigh` is derived from U1; T8b keeps its own `max` |
| **V · 1** | ~~V1~~ → ~~V3~~ → ~~V4~~ → ~~V5~~ | top tier · high | top tier · High | **Sitting 1 of Group V, written into the plan 2026-09-30 at Craig's word (#229); go given for an overnight run, a pull request per batch (#230).** The 30 Sep snags, in "Group V — the 30 Sep snags, planned 30 Sep" above; V2 is merged into V1 (Craig's choice). No checkpoint; the two-phone check for V3 is Craig's. Same verification throughout, a browser check at 375 px; V1 carries the top-bar fix and the back arrows because they change the same file. `high` and the top tier are derived from V4; V1, V3 and V5 alone need only the mid tier. Model tiers are defined at the head of Group V |
| **V · 2** | ~~V6~~ → ~~checkpoint: Craig taps "Try bid prices" and picks~~ (neither, 1 Oct) → ~~V7~~ (shelved, #237) → ~~V8~~ (`37e7c0a`, 2 Oct) | top tier · xhigh | top tier · Extra High | **Sitting 2 of Group V. V6 shipped 1 Oct in the overnight run (`153d45b`, #230); Craig ran it on 1 Oct and picked neither: V7 is shelved (#237). V8 shipped on 2 Oct on asking prices (`37e7c0a`, #239); the sitting is done.** Same eBay pricing code throughout (`src/ebay/estimate.py`, `services/valuation.py`, `services/ebay_watch/refs.py`), and each needs the one before: V7 builds on V6's report and V8 averages V7's figure. `xhigh` is derived from V6 and V7; V8 alone is `high` |
| — | ~~V9~~ · shipped 3 Oct (`d1c3bf7`, PR #30) | top tier · max | top tier · Max | Complete as recorded in the detailed V9 entry. AVForums remains links-only; no new source or score work. |
| **W** | ~~W1~~ (`9dd6805`) → ~~W2~~ (`0a87625`) → ~~W3~~ (`3ad71eb`) | top tier · high | top tier · High | **The 5 Oct snags, written into the plan 2026-10-05 with Craig's answers and go (#249).** One sitting, a pull request per batch, on Craig's Mac. Criteria and each batch's model and effort are in "Group W — the 5 Oct snags, planned 5 Oct" above. `high` and the top tier are derived from W3, whose migration and loan permissions need them; W1 and W2 alone need only the mid tier. The iPhone checks are Craig's |
| **X · 1** | ~~X1~~ (`7979e19`) → ~~X2~~ (`857ee8f`) → ~~X3~~ (`adcae0d`) — **done 12 Oct** | top tier · high | top tier · High | **The wave 1 review's first sitting, written into the plan 12 Oct at Craig's word (#253), and run as one group (#255).** Craig starts it himself; X1 must land before 21 Oct 16:35 UTC. MK47-04 is settled (#254), so X1's close-out does not stop for it. Same theme throughout: what reaches each person, and what tells Craig. Criteria in "Group X — the wave 1 review, planned 12 Oct" above |
| **X · 2** | ~~X7~~ (`aa6946d`) → ~~X8~~ (`e991281`) — **done 13 Oct** | top tier · high | top tier · High | Both change what a person sees when something fails (the assistant's errors, then every screen's) |
| **X · 3** | ~~checkpoint: Craig's yes on the value basis~~ (yes, 12 Oct, #256) → ~~X6~~ (`51c81ff`, 14 Oct) → ~~checkpoint: his credential steps~~ (storage decided, #257; done by a session at his word, 14 Oct, #268) → ~~X4~~ (`87a734b`, 14 Oct) → ~~X5~~ (`19c9aad`, 14 Oct) | top tier · xhigh | top tier · Extra High | Dated: X6 before the 1 Nov re-pricing, X5 by 31 Oct. **X4 joined it at Craig's word (#255):** its one tie is landing before X5 writes live data. X6 goes first, so a stall on X4's credentials cannot hold up its date. X5's live data steps stop for his word inside it. `xhigh` from X4's credentials and X5's backfill |
| **X · 4** | ~~X9~~ → ~~X10~~ — shipped 16–18 Oct | top tier · xhigh | top tier · Extra High | Detailed batch records are authoritative; 8 Nov reconciliation: one visible owned-catalogue doubt remains, not an unstarted implementation sitting. |
| **X · 5** | ~~X11~~ → ~~X12~~ — shipped 18 Oct | mid tier · high | mid tier · High | Complete under #281–284; Batch 38 built 19 Oct (#285). No new implementation sitting. |
| **Z** | ~~Z1~~ — built 20 Oct (#287) | top tier · high | top tier · High | Four E2E findings were built 20 Oct; the former not-started summary is superseded by its detailed row. No new implementation. |
| **AA** | 1: ~~AA10a~~ (`eb315c2`) → AA10b (code `deccd87`; campaign/read-back verified 8 Nov) · 2: ~~AA1~~ (`4cc207d`) → ~~AA8~~ (`6b039bf`) → ~~AA2~~ (`836df95`, portrait fix `98a04ed`) · 3: ~~AA4~~ (`6e9629d`) → ~~AA5~~ (`8f47f39`) → ~~AA6~~ (`54dbc07`) · 4: ~~AA7~~ (`e6e5e16`) → ~~AA11~~ (`b1075ec`; navigation repair `0b4a416`) · 5: ~~AA3~~ (`1c73d90`) → ~~AA9~~ (`aecdf8d`) · 6: ~~AA10c~~ (`b677735`) | **by sitting** (Group AA's table) | **by sitting** (Group AA's table) | **Sitting 5 complete, 28 Oct: AA3 PR #115 (`1c73d90`) and AA9 PR #116 (`aecdf8d`), each with its own review stop, owner picks, build plan and full close-out. Final PR/merge seven-job CI and exact production API/web SHA/full readiness passed. AA9's complete repair record is in its verification report; real-phone/live-AI observations remain open. Sitting 6 done 22 Nov: AA10c (`b677735`, PR #175).** AA10b campaign finished 1 Nov, 0 failed/0 remaining; 8 Nov Home read-back £14,739.54 over 1,473 physical copies, 1,309 priced/162 checked-unpriced/2 unchecked/61 sales-backed. Two post-completion additions are due; no extra press. Before £16,867.11 was 1,469 copies, so retain the scope caveat. No new batch close-out; AA10c shipped 22 Nov (`b677735`, #394): the lower quartile stays. AA2's owner-authorised follow-up refresh completed 25 Oct: 39 metadata updates, 1 unchanged, no creates, removals or errors; all 40 sets now have stored TMDB portraits. Run one batch at a time, `/group-start AA · <sitting>`: the sittings differ in model, so the group is not one setting |
| **AB** | 1: ~~AB1~~ (`ad2c992`) → ~~AB2~~ (`c187ed7`) · 2: ~~AB3~~ (`5cfa467`) · 3: ~~AB4~~ (`df6824a`) · 4: ~~AB5~~ (`b9f7dd7`, report) · 5: ~~AB6~~ (`72ff0bd`) → ~~AB7~~ (`190906ac`) | By sitting: Group AB table | By sitting: Group AB table | **All five sittings complete; sitting5 complete4Nov under327/330/334.** Sittings1–4 retain AB1/ad2c992, AB2/c187ed7 and separate seeding repair PR120/bf0eb36; AB3/5cfa467 with genuine push receipt still owner acceptance; AB4/df6824a with native production iPhone/header/Search/themes/keyboard and approved cold-launch/re-add accepted; AB5 report PR123/b9f7dd7 accepted313 with feasibility then unproved. Standing334 covers separate prerequisite repairs PR126/127, accepted public-page-first amendment and real all-nine source gates. AB6 PR125/72ff0bd/final354f34c: exact all7 gates/deploy, fresh63GET/all200/1838-row source artifact/three corroborated mappings/import/enable9/roles/core counts/both-profile reads; failed prefixes not spliced. AB7 PR128/bf70319 plus same-branch observed-format fix67d22ec and causal Home readiness190906ac: all ten local/exact manual41753476409 all7/C70/F69+1/W68+2/jobs6/all18 cinema cases, actual both-profile/theme/16-filter production reads and exact API/web/full readiness. Current4–17Nov1,617 future showings/141 groups, New0/Older0/all Unclassified, partial horizons/unknown identity/year/source age explicit. Source fees0/resources unpriced; next scheduled/future access unproved. No new PR, source pass, destructive catalogue/diary write, unrelated hosting change, AA10c or other sitting. Exact final main stamp in PR128. |
| **AC** | 1: ~~AC1~~ (`57afee1`) → ~~checkpoint: AC2 mock-ups~~ → ~~AC2~~ (`f7968a7`) · 2: ~~AC3~~ (`22cffef`) (~~checkpoint: dry run~~) · 3: ~~AC4~~ (`5804a87`) → ~~AC7~~ (`5e570bc`) · 4: ~~checkpoint: AC5 schema~~ → ~~AC5~~ (`6384c61`) → ~~checkpoint: AC6 switch~~ → AC6 (`46aaba5`, deployed; its phone acceptance open) | By sitting: Group AC table | By sitting: Group AC table | **Implementation deployed through AC6 and the separate calendar repair, 7 Nov; reconciled 8 Nov.** AC3 positive production rerun read-back is complete (eight future Rocky showings). AC6's scheduled digest sent for real on 9–12 Nov (read back 12 Nov), so only Craig's phone receipt/tap stays open; AC5 real trip/phone observations remain separate. Original owner checkpoints were answered before their builds; no new batch is authorised by this summary. |
| **AE** | 1: ~~AE1~~ (`aa4242e`) → ~~AE2~~ (`f0827ff`) → ~~AE3~~ (`1b19579`) · 2: ~~AE4~~ (`ae36c41`) → ~~AE5~~ (`8641036`) → ~~AE6~~ (`4b93f06`) · 3: ~~AE7~~ (`9eeee8f`) · 4: ~~AE8~~ (`d3fbaf6`) → ~~AE9~~ (`ce4b73a`) · 5: Craig's picks (11 Nov) → ~~AE10~~ (`6c62136`) | By sitting: Group AE table | By sitting: Group AE table | **Drafted 9 Nov from Craig's 8 Nov feedback (#355); go given 9 Nov. Done 11 Nov: all ten batches shipped, AE10 last (`6c62136`).** The sittings do not depend on each other and run in order of value; within each the order is fixed. The checkout must be clean before sitting 1. |
| **AF** | ~~AF1~~ (`057086f`) → ~~AF2~~ (`06eb330`) → ~~AF3~~ (`aeb2dbb`) → ~~AF4~~ (`c2f080e`), one sitting | By batch: Group AF table | By batch: Group AF table | **Drafted 13 Nov from Craig's 13 Nov snags (#372); go given 13 Nov. Done 13 Nov: all four batches shipped, AF4 last (`c2f080e`).** The phone checks are Craig's (`OWNER-ACTIONS.md`). |
| **AG** | 1: ~~AG1~~ (`1e14283`) → ~~AG2~~ (`efa5f9b`) · 2: ~~AG3~~ (`879860e`) → ~~AG7~~ (`8a4b337`) · 3: ~~AG4~~ (`fec8628`) → ~~AG5~~ (`fd9286f`) · 4: ~~AG6~~ (`40fb147`, PR 180) · 5: ~~AG11~~ (`25c1870`) → ~~AG8~~ (`6b0320b`) → ~~AG9~~ (`cbc43a4`) → ~~AG10~~ (`d33f70f`) | By sitting: Group AG table | By sitting: Group AG table | **Planned 16 Nov from the wave 2 review (#383), written at the owner's go; each sitting starts at the owner's go. Sitting 1 started at the owner's go on 16 Nov, 23:15 GMT; AG1 shipped 17 Nov (`1e14283`, #384); AG2 shipped 17 Nov (`efa5f9b`, #385). Sitting 1 is done. Sitting 2 started at the owner's go on 17 Nov, about 09:05 GMT; AG3 shipped 17 Nov (`879860e`, #386); AG7 shipped 17 Nov (`8a4b337`, #387). Sitting 2 is done. Sitting 3 started at the owner's go on 17 Nov; AG4 shipped 17 Nov (`fec8628`, #388); AG5 shipped 18 Nov (`fd9286f`, #389). Sitting 3 is done. Sitting 5 started at the owner's word on 19 Nov ("Go, with the fix"); AG11 shipped 19 Nov (`25c1870`, #390); AG8 shipped 19 Nov (`6b0320b`, #391); AG9 shipped 20 Nov (`cbc43a4`, #392); AG10 shipped 20 Nov (`d33f70f`, #393) after the owner's word on its entry chunk ("Just cap it"). Sitting 5 is done.** The order is the roadmap's: the two Med-High code fixes first, AG4 before onboarding a third person, AG6 after AA10c's read-back. Run one sitting at a time, `/group-start AG · <sitting>`: the sittings differ in model and effort. |
| **AH** | ~~AH1~~ (`b9b85d8`, PR 177) → ~~AH1 follow-up~~ (`8970c66`, PR 178) · ~~AH3~~ (`12c6307`, PR 179) · ~~AH2~~ (`e6275c0`, PR 181) | By batch: Group AH table | By batch: Group AH table | **Drafted 24 Nov from Mark's answers (#396). AH1 shipped 24 Nov at the owner's go ("Yes, build it"; `b9b85d8`, #397); its follow-up the same evening at the owner's word ("Mark should also be able to change or remove mine"; `8970c66`, #398). AH2 and AH3 at the owner's yes, 25 Nov (#400).** While AG6 holds the main checkout they are built in a separate worktree, and they merge only after AG6 has, so its unattended close-out is undisturbed. |
| **AI** | ~~AI1~~ (`058ed08`, PR 187) → ~~AI2~~ (`01ec399`, PR 188) → ~~AI3~~ (`2d2a9a8`, PR 190) → ~~AI4~~ (`59824aa`, PR 191) → ~~AI5~~ (`579cea3`, PR 192) | By batch: Group AI table | By batch: Group AI table | **Drafted 11 Dec from the owner's three pickups; he answered "Yes, all six" (#406).** One at a time, each closing out after a green gate. AI1's live effect is the first 02:00 `cron-specs` run after its merge; AI3 seeds the diary questions after a backup run. |
| **AJ** | AJ1 → AJ2 → AJ3 → AJ4 | By batch: Group AJ table | By batch: Group AJ table | **Done 15 Dec, from the owner's go on 14 Dec (#411–#413): AJ1 shipped 15 Dec (PR 196), AJ2 15 Dec (PR 197), AJ3 15 Dec (PR 198), AJ4 15 Dec (PR 199).** Rights, then what a member sees and is sent, then the way in (the People screen and setup links), so a person can be added only once everything behind it is ready; then a new person's Letterboxd history, for those who use it |
| **AK** | ~~AK1~~ (`9ca136b`, PR 201) → ~~AK2~~ (`414e50b`, PR 202) | By batch: Group AK table | By batch: Group AK table | **Drafted 15 Dec from the monthly delta review (D55-01, D55-02); the owner said "Yes to all four" the same day (#418).** One at a time, each closing out after a green gate. AK1's live effect is the next 08:00 check; AK2 lands before the first person is added |
| **AL** | ~~AL1~~ (`4eb8f8b`, PR 203) → ~~AL2~~ (`91b3a3c`, PR 205) → ~~AL3~~ (`9aba7fb`, PR 206) → ~~AL4~~ (`f780778`, PR 207) → ~~AL5~~ (`b99f97d`, PR 208), then a fix (`973b3a9`, PR 209, #429) | By batch: Group AL table | By batch: Group AL table | **Drafted 19 Dec from the movie night review; the owner said "Build all five" the same day, with its three rule changes (#422).** One at a time, each closing out after a green gate. AL4 adds columns; nothing stored is changed |
| **AM** | ~~AM1~~ (`acfff3f`, PR 204) | ~~½ day~~ | ~~Opus 5.5 `high`~~ | **Shipped 20 Dec.** Signed-in members read collection prices and valuations (#428). |
| ~~**AN**~~ | ~~AN1 → AN2~~ | By batch: Group AN table | By batch: Group AN table | **Shipped 22 Dec, ahead of the 25 Dec schedule (#432, #433).** Drafted 21 Dec, after the owner asked "what about confirming if tickets were booked?"; the owner said "Yes, build it" the same day, to building it once the weekly Claude limit resets on 25 Dec (#430).** One at a time, each closing out after a green gate. A scheduled task (`build-group-an`) starts it at 02:10 on 25 Dec |
| **AO** | AO1 | By batch: Group AO table | By batch: Group AO table | **Done 22 Dec.** Drafted when the owner asked to write up a night with picks that nobody settles (#427, #434); his go was "Build it as recommended". AO1 shipped (`b1c1c5c`, PR 213, #435). |
| **AP** | ~~AP1~~ → AP2 *(only if needed)* | By batch: Group AP table | By batch: Group AP table | **AP1 live 23 Dec (`4b8d7d2`, PR 216, #440); shop settings saved (#441); first real run 246 deals (#442); 101 Films' pictures fixed (#443, PR 217): 256 deals from 3 shops, all with pictures. §5.9 met; Group AP done.** A production rehearsal with them in memory read 247 deals from 3 shops. AP2 is not needed on that evidence. Replaces parked 22c. |

**Group S is defined in "Owner snag batches — from the 2026-09-14 triage" above, not in the
April spec.** Its criteria were authored 2026-09-15; there is no `**Phase X.Y:` heading to
recover and `DECISIONS.md` #54 does not apply to it.

**Net: 37 batches → 24 sessions.** Eleven groups absorb 24 batches; 13 stay solo.
*Was 38 → 25 until Batch 26 was dropped on 2026-09-09 (`DECISIONS.md` #109).*

*Batch 11 had no row here at all until 2026-09-08, and the arithmetic hid it: the old
line claimed groups absorbed 25 batches when the rows only ever added to 24, so the
totals reached 38 while one batch was listed nowhere. Found when Batch 9 dropped the
wizard's notifications step and handed 11 an obligation (`DECISIONS.md` #50) — at which
point "when does 11 run?" had no answer.*

## Risk notes carried by owner decision (`DECISIONS.md` #16)

- **Batch 19/20/22 (scraping).** Six retailer scrapers to build and keep working. A layout change does not error — it selects the wrong node and persists a plausible wrong number, which then feeds price-drop alerts and aggregates. Build a per-scraper "last known good shape" assertion, not just a success/fail counter. Phase 5.3's acceptance criterion requires live-retailer runs; keep those out of CI and run them manually.
- **Batch 33 (email credentials).** Stores two people's live mailbox tokens. Must land **after** Batch 3's rate limiting and fail-closed config, never before. ~~Encryption at rest is net-new — app-starter ships no `cryptography` dependency.~~ **Corrected 2026-09-11:** `cryptography>=50.0.0` has been a direct dependency since Batch 11, which needs it for RFC 8291 Web Push. The library is not net-new; **key management is** — where the key lives, how it rotates, and what a key the app cannot read does to the rows behind it.
- **Batch 28 (eBay).** Sold-comp data is unobtainable; the UI must say "current asking prices" — and that is now *doubly* true, since eBay put sold listings behind a login wall in late August 2026, walling the scrape-it fallback as well as forbidding it. ~~Production API access is an application, not a given — start it early, it gates the batch.~~ **Superseded 2026-09-10 (`DECISIONS.md` #126): Browse works on a self-service keyset and gates nothing.** The real risk moved: a keyword search returns the 4K, the steelbook and a double-bill alongside the disc you asked for, so **the match filter is the batch, not the median** — measured at **149% overstatement** on live data, and `condition` cannot do the segmenting because it is a localised display string (#129).
- **Batch 24 (barcode).** Expect a low hit rate on unknown discs and wrong-edition matches. Confirmation UI is mandatory.

## Dropped — not scheduled

**9.6 Voice Output (TTS)**, per `DECISIONS.md` #16, and **12.3 / 12.4 Shelf QR**, per #109 —
Batch 6's `section`/`shelf` filter answers the retrieval question printed codes were for.

13.11 remains folded into every UI batch's definition of done rather than existing as a
phase — the work happens, the phase does not.

**Reinstating a dropped phase is a `DECISIONS.md` entry, not a quiet edit to this file.**

## AD1 — Mark's three assigned identity reviews — approved 8 Nov 2026

**State: deployed 9 Nov via PR 138 / b3e7966; owner acceptance open and unstruck.**
All seven exact-head PR CI jobs 42631974308 pass, including WebKit; API 2,754/zero skips,
shared 200/web 898, C97/F96+1/W95+2/jobs8. Production parity/full readiness 14:32:44 and
074/both SELECT grants/credential exclusions pass. Three exact Mark review assignments
and creation audits verified independently 14:33:46; revision 1/no answers. No notification,
identity/copy/history correction or watch write. Actual Mark answers and real-phone
acceptance stay open. All seven jobs also pass on main code42635525786/final42636433778;
exact f633605 API/web/full readiness verified14:58, final stamp PR138. Decision354 separately
authorised the guarded one-row username save, completed18:33 UTC; independent read-back
confirms markr973/active viewer/zero syncs/972 watches. First eligible natural slot10Nov08:00
UTC; it ran 08:04 UTC and wrote 42 (8 already imported, no error; read back 12 Nov). No manual sync/job, feed request or
watch write. Historical apply/corrections and further implementation remain separate.
`docs/reviews/ad1-release-and-mark-setup-checkpoints-2026-11-09.md` is the current evidence.

Single bounded batch; Craig replied “approve” to the three-card contract in
`docs/reviews/mark-needs-you-and-setup-proposal-2026-11-08-1347.md`.
Model: current Codex session, no model switch or subagents; high effort.
Scope: assigned review storage/API, three typed catalogue questions, Home and review page.
No grouped specs/phone work, role promotion, notifications, identity repair or watch import.
No commit, push, merge, deployment or live assignment in this build sitting; those prior
explicit boundaries remain. Preserve all existing documentation edits in this checkout.
The dirty-tree start is intentional under Craig's preserve-checkout instruction, not a
claim of a clean batch gate.

Acceptance criteria:
1. Mark sees the three exact reviews; another viewer sees none of them.
2. Craig can inspect responses; forged cross-profile reads/writes fail.
3. Uncertainty stays open; answering does not repair catalogue identities.
4. Stale targets do not permit silent corrections; existing authorised resolutions are recognised.
5. Overflow exposes every task; normal loan/trip behaviour remains intact.
6. Assignment is idempotent, answers are revision-guarded and audited, and review history is preserved.
7. Migration/grants, full local gate and role-aware browser flows pass; unrun CI/deploy/phone gates stay explicit.

## Group AE — Craig's 8 Nov feedback, drafted 9 Nov

**Drafted 9 Nov from Craig's 18 points and his six answers (#355). Craig gave the go at
about 21:00 GMT on 9 Nov ("yes codex is done").** The points and their reconciliation against the code are in
`docs/reviews/feedback-reconciliation-2026-11-08.md`. Ten batches in five sittings: one branch
and PR per batch with normal verification and automatic close-out (#24), clean `main` between
batches, sequential, no stacked branches. Point 11 (pricing accuracy) needs no new batch: AA10c
from 25 Nov answers it. Asking Mark about three copies is Craig's (`OWNER-ACTIONS.md`).

**Before sitting 1 the checkout must be clean** (close-out conditions 3 and 4). At 19:30 GMT on
9 Nov it held the 8 Nov reconciliation's uncommitted record corrections (`STATUS.md`,
`OWNER-ACTIONS.md`, this file), five untracked 8 Nov reports, a local docs commit not yet
pushed (`b92d710`, Mark's username save) and this plan with #355. Once Craig confirmed Codex
had finished, one docs-only commit settled them, pushed with `b92d710` before sitting 1, and
two stray blank lines were dropped.

Settings: Deep = Opus 5.5 / GPT-5.6 Sol; Standard = Sonnet 5.5 / GPT-5.6 Terra. The strictest
batch sets its sitting's effort. Resolve an unavailable model with Craig.

| Sitting | Ordered work and checkpoints | Claude Code / Codex |
|---|---|---|
| 1 | AE1 → AE2 → AE3 | Opus 5.5 `high` / GPT-5.6 Sol High |
| 2 | AE4 → AE5 → AE6; AE4's owed enable and read-back the morning after it deploys (done 11 Nov, 09:19 GMT) | Opus 5.5 `xhigh` / GPT-5.6 Sol Extra High |
| 3 | AE7 | Opus 5.5 `xhigh` / GPT-5.6 Sol Extra High |
| 4 | AE8 → AE9 | Opus 5.5 `high` / GPT-5.6 Sol High |
| 5 | **checkpoint: Craig picks from AE10's sketch** (all five, 11 Nov) → AE10 (done 11 Nov) | Opus 5.5 `xhigh` / GPT-5.6 Sol Extra High |

The sittings do not depend on each other, so the order is by value: the copy trap Mark has
already hit, then Home, cinema, search, people, and movie night last because it waits for
Craig's picks. AE10's sketch is made at the start of the run, so Craig can answer while
sittings 1–4 run; only sitting 5 waits. Within a sitting the order is fixed: AE3 follows AE2 on
the same Home page, AE5's view needs AE4's tenth cinema, and AE9 links the names AE8 labels.
Cost: ten PRs, each with the full local gate, seven-job CI and a production deploy; one owner
stop (the movie night picks); one live write (enabling the Omniplex, covered by #355).

| Batch | Scope and size | Claude Code / Codex | Status |
|---|---|---|---|
| ~~AE1~~ | ~~A copy's formats: one box or a separate copy (point 10), 🟢 ~1.5 h~~ | ~~Sonnet 5.5 `high` / GPT-5.6 Terra High~~ | **shipped** 9 Nov: PR 139, merge `aa4242ebf248841cd975e3fb9ca2bec617768766` |
| ~~AE2~~ | ~~Home: the rewatch card, the estimate note, Highlights opens on Recently added (points 1, 2, 15, 17), 🟢 ~2.5 h~~ | ~~Sonnet 5.5 `high` / GPT-5.6 Terra High~~ | **shipped** 10 Nov: PR 140, merge `f0827ff09cdb989d8215f07c90b12ae28965693c` |
| ~~AE3~~ | ~~Closest to complete names what is missing; a film can be set not to count (point 3), 🟡 ~3 h~~ | ~~Opus 5.5 `high` / GPT-5.6 Sol High~~ | **shipped** 10 Nov: PR 141, merge `1b19579866b170241553c1f37987e8b153966198` |
| ~~AE4~~ | ~~Cinema sources: TMDB's own budget, three title patterns, the Omniplex (points 7, 18), 🔴 3–5 h~~ | ~~Opus 5.5 `xhigh` / GPT-5.6 Sol Extra High~~ | **shipped** 10 Nov: PR 142, merge `ae36c41130d213820270a682fd3609598d2584b4`; the Omniplex switched on 11 Nov, 09:19 GMT, and read back |
| ~~AE5~~ | ~~The day-by-day cinema view, All / None, folded sections (points 4, 8, 13), 🟡 ~3 h~~ | ~~Opus 5.5 `high` / GPT-5.6 Sol High~~ | **shipped** 10 Nov: PR 143, merge `8641036fd8a813ba34abf59d75ddd2a4d31198df` |
| ~~AE6~~ | ~~Cinema film page: IMDb and Letterboxd; who has seen it when inviting (points 5, 6), 🟡 ~2.5 h~~ | ~~Opus 5.5 `high` / GPT-5.6 Sol High~~ | **shipped** 10 Nov: PR 144, merge `4b93f06d72bb3467b32cb687cdc36e86f0143051` |
| ~~AE7~~ | ~~Search that finds what you mean (point 12), 🔴 3–4 h~~ | ~~Opus 5.5 `xhigh` / GPT-5.6 Sol Extra High~~ | **shipped** 11 Nov: PR 148, merge `283d5bfbd1eab264627d84bbe76fe6d455680adc`; ranking fix PR 149, `9eeee8f0b11d3a1074e34413615c568ab5137f49` |
| ~~AE8~~ | ~~Needs you shared, each item labelled by owner (point 16), 🟡 2–3 h~~ | ~~Opus 5.5 `high` / GPT-5.6 Sol High~~ | **shipped** 10 Nov: PR 145, merge `d3fbaf615d8da6510746f7cebd02ccc40cf52451` |
| ~~AE9~~ | ~~A page for each person (point 14), 🟡 3–5 h~~ | ~~Opus 5.5 `high` / GPT-5.6 Sol High~~ | **shipped** 11 Nov: PR 146, merge `ce4b73ac55a5116d22f896c79a35af4431d6b361` |
| ~~AE10~~ | ~~Movie night that reaches a match (point 9), 🔴 sketch ~0.5 h, then 4–8 h~~ | ~~Opus 5.5 `xhigh` / GPT-5.6 Sol Extra High~~ | **shipped** 11 Nov: PR 151, `6c621366431684a83e11afd164cecacd263ee450` |

**About 28–38 hours of agent work**, plus 30–60 minutes of gate per batch (5–10 hours across
the ten).

*Why those settings.* AE4 is Extra High: it changes what feeds every morning's identity links and
AC6's pushes, and adds a source; a wrong link mislabels showings silently. AE7 is Extra High: it
adds two database extensions to production through the boot migration and changes the search
behind every screen. AE10 is Extra High for several people's state on one night and its pushes,
as AC5 was. AE3 (a new table) and AE8 (who sees what) are Deep High; AE5, AE6 and AE9 are Deep
for design judgement, the premium bar. AE1 and AE2 alone need only Standard; they run at their
sitting's setting.

*Choices made while drafting, open to Craig's overrule.*

- Highlights opens on Recently added on every visit; the last tab picked is not remembered, so
  new additions are always the first thing seen. Order: Recently added, Most valuable, Most
  rewatched, Best discs.
- Closest to complete gets the report's options a and b (name the missing films with a Want
  button; a per-film "Doesn't count"), not franchise sets or ordering by recent change.
- "Doesn't count" can be set by either person and undone, and is per set, so the film still
  counts in other sets.
- TMDB gets its own cap of 120 requests a run, separate from the unchanged 120-request ceiling on
  cinema sites, rather than one larger shared ceiling.
- The date strip opens on Today and keeps the existing all-days view as its last option. Times
  already past today are hidden.
- A combo pack stays one copy. "Separate copy" opens Add a copy with the new format chosen and
  leaves the existing copy alone. A new copy has no default format.
- Needs you's shared list is for the people who keep the shelves (Craig and Mark); a later
  onboarded profile still sees only their own.
- The person page shows photo, films watched this year and in total, the last ten diary entries
  with ratings, copies they added recently, their wants and their loans. Your own name opens You.
- Search aliases are a short fixed list in code, reviewed in the PR.

### AE1 — A copy's formats: one box or a separate copy 🟢

**Shipped 9 Nov, 23:47 GMT: PR 139, merge `aa4242ebf248841cd975e3fb9ca2bec617768766`; production health and readiness on it.** Every
criterion below is met. A newly ticked second disc asks at Save. "A separate copy" saves nothing
and opens Add a copy at `?movie=<id>&format=<code>`; other edits are not kept, and the question
says so. A new copy starts with no format, and Add says to choose one. The duplicate check asks
again per format, so a 4K over a Blu-ray reads as an upgrade. "Add another copy" reads "Add as a
separate copy". Beyond the criteria, a film's own Add a copy opens on that film with the finder
still beneath it, and an add refreshes the film's copy count (#356). CI's first E2E run caught the
finder hidden under a chosen film (Codex's film-navigation case); fixed in the same PR.
Screenshots: `docs/reviews/assets/ae1-2026-11-09/`.

- Ticking a second disc format on an existing copy asks "One box with both discs, or a separate
  copy?" before saving. One box saves the combo as today. Separate copy leaves the existing copy
  unchanged and opens Add a copy for the same film with the new format chosen.
- A new copy starts with no format; saving without one says to choose a format. No silent
  Blu-ray.
- Digital formats are not disc formats and do not trigger the question.
- The duplicate prompt ("This is an upgrade" / "Add another copy") keeps its meaning; its words
  say "separate copy" where that is what they mean.
- No migration and no change to stored copies. King Arthur: Legend of the Sword and Silent
  Running stay as they are until Mark answers (`OWNER-ACTIONS.md`).
- Regress: the combo save, the separate-copy path, a required format on add, the offline queue,
  375 px in both themes; E2E covers the separate-copy path.
- Full gate and E2E; after deploy, health and readiness on the merged SHA.

### AE2 — Home: the rewatch card, the estimate note, Highlights opens on Recently added 🟢

**Shipped 10 Nov, 04:38 GMT: PR 140, merge `f0827ff09cdb989d8215f07c90b12ae28965693c`; production health and readiness on it.** Every
criterion below is met. Highlights opens on Recently added every visit (additive `recentlyAdded` on
`GET /highlights`, zod defaulted, OpenAPI snapshot rewritten). Cards read "Mark · 5 Nov · 4K UHD";
then Most valuable, Most rewatched, Best discs. The featured film has poster and title side by
side, both opening it, with its buttons on one row beneath ("Start again" an icon mid-run). The
estimate's method opens the width of the card. Home's "no film twice" checks now count places, not
links (#357). Read-only check 10 Nov: 60 owned copies with an added date (60 films, 10 Oct–5 Nov), as at 8 Nov; Recently added opens on Titanic (Mark · 5 Nov · Blu-ray), Contagion (Mark · 4 Nov · 4K UHD) and Targets (Mark · 2 Nov · Digital). Screenshots: `docs/reviews/assets/ae2-2026-11-10/`.

- **Worth a rewatch (point 1):** poster and title side by side at the top; "Open the film",
  "Deal another" and, when shown, "Start again" on one row across the full card beneath,
  unwrapped at 375 px; "Only films I haven't watched" under the row; no empty band under the
  poster. Poster and title open the film too.
- **How this estimate works (point 17):** opens as a full-width panel under both figures, not
  inside the left half; closed by default as now.
- **Recently added (points 2 and 15, #355):** the first Highlights tab, newest first, from owned
  copies added in the app (the spreadsheet's rows carry no added date), each card naming who
  added it, when and the format ("Mark · 5 Nov · 4K UHD"). A film appears once, at its newest
  copy; copies in Trash or no longer owned are left out; twelve cards, as the other tabs have.
  Order: Recently added, Most valuable, Most rewatched, Best discs; it opens on Recently added
  every visit. With nothing added in the app the tab hides and the next one opens, as today.
- An additive field on the Highlights read, with its zod schema in `packages/shared` in the same
  PR; existing fields unchanged.
- Regress: each tab; loading, empty, offline and failed states; both people; 375 px in both
  themes.
- Full gate and E2E; after deploy, a read-only check that Recently added matches the newest owned
  copies with an added date (60 such copies, 10 Oct–5 Nov, at 8 Nov's count).

### AE3 — Closest to complete names what is missing; a film can be set not to count 🟡

**Shipped 10 Nov, 05:19 GMT: PR 141, merge `1b19579866b170241553c1f37987e8b153966198`; production health and readiness on it.** Every
criterion below is met. Migration 075 adds `completion_exclusions` (guarded grants to both roles in
one block; the downgrade refuses while a row exists). Home's row names up to three missing films
with Want (Craig's: the Wanted route is admin-only) and Doesn't count (either person). The set page
lists what does not count, struck through, with Count it again. Counts leave them out, so a set
whose only missing films do not count is complete and leaves the row. Audited as `create` and
`delete` on `completion_exclusions` (#358). Read-only after deploy (`mcu_readonly`): migration 075 is live, `completion_exclusions` is empty and both roles can read it; the row's sets read Eastwood 39 of 40 (Piano Blues), Kubrick 12 of 13 (Fear and Desire) and Hitchcock 48 of 54 (The Pleasure Garden, The Mountain Eagle and Downhill named, +3 more). Screenshots: `docs/reviews/assets/ae3-2026-11-10/`. Nothing was set not to count in production.

- Each set in Home's Closest to complete names its missing films, up to three, with "+N more"
  opening the set; each has a Want button using the existing wanted-list path, and a film already
  wanted reads "Wanted".
- "Doesn't count" on a missing film, for lost films, TV episodes and alternate versions. Either
  person can set it, and "Count it again" undoes it. It is per set: the film still counts in
  other sets. Each change is audited in `admin_actions`.
- A set whose only missing films do not count reads complete and leaves the row; the set's own
  page lists them, struck through.
- One migration: a small table (set, film, who, when) with a UUID key and UTC timestamps; guarded
  SELECT grants to `mcu_readonly` and `mcu_backup` in one block; the downgrade refuses while a row
  exists.
- The completion read's changes carry their zod schema in the same PR.
- Regress: setting Eastwood's Piano Blues not to count moves the row on, and undoing it restores
  the row; both people see the same; offline and failed states; 375 px in both themes.
- Full gate and E2E; after deploy, the table exists and is empty, both roles can read it, and the
  row names Eastwood's, Kubrick's and Hitchcock's missing films as live data has them. The agent
  sets nothing not to count in production.

### AE4 — Cinema sources: TMDB's own budget, three title patterns, the Omniplex 🔴

**Shipped 10 Nov, 10:25 GMT: PR 142, merge `ae36c41130d213820270a682fd3609598d2584b4`; production health and readiness on it.** Every
criterion below is met, the owed morning step included (11 Nov). TMDB lookups have their own 120 a run beside the
sites' unchanged 120, and the run report records both. The three titles read as asked. The
Omniplex is a tenth cinema (migration 076, switched off). Found while building: the morning run
read only switched-on cinemas, so a new one could never earn the fresh coverage the enable step
needs. A cinema awaiting its first enable is now read beside a switched-on cinema on its own source,
and stays out of every view and the digest until enabled (#359). Read-only after deploy (`mcu_readonly`): migration 076, ten cinemas with nine switched on, and the Omniplex off with no enable in `admin_actions`, so the 11 Nov 08:00 UTC run reads it.

**Owed step done 11 Nov, 09:19 GMT (#355 the word).** Coverage, read-only: the 08:00 UTC run
(08:04–08:05 GMT) read the Omniplex while off, 311 showings, seven days observed (11–17 Nov), none
failed, so seven fresh accepted days by the enable step's own test, as each ODEON had; no earlier
enable. Enable: the existing `refresh_cinemas --enable --confirm-count 1`, actor Craig, run inside
the live API container over `railway ssh` as AB6's was, at 09:19:31 GMT: `{"changed": 1}` and one
`admin_actions` row (Craig, `collectionEnabled` false to true). No manual refresh; nothing else
enabled. Read-back, read-only (`mcu_readonly`, READ ONLY transactions; the cinema view loads no
profile), 09:19–09:22 GMT: the venue on, nothing left awaiting a first enable; Craig's and Mark's
films lists, as the deployed code (`34539fe`) builds them, each carry its 311 times across 29 films,
all with a ticket link, and every cinema's times match the 2,266 stored showings still to start;
the lookup queue at 0 pending; the run report's `siteRequests` 52 and `metadataRequests` 32, each
within its 120; the nine unchanged (on, one audit each from 3 Nov, the same showing counts).

- **Budget (#355, changing AC3's 48 in #335):** TMDB lookups get their own cap of 120 requests a
  run, separate from the unchanged 120-request ceiling on cinema-site reads, which the programme
  still spends first. The run report records both counts. The caches are unchanged (30 days for a
  film found, 7 for one not found), and the run's deadline still stops it.
- **Title cleaner:** "Access Film Club: The Grand Budapest Hotel" links to the film as a special
  screening; "Arthur Christmas (15th Anniversary)." loses its trailing full stop before the
  suffix rule, so it reads as an anniversary showing; "CBeebies Panto 2026: Treasure Island" is
  an event and never links to a film. A regression test per real title; no other identity rule
  changes (#335, #339).
- **The Omniplex, Renfrew Street (#355):** a tenth venue, read from its CinemaTimes page as the
  four ODEONs are. The reader accepts Omniplex's booking host and showtime ids alongside ODEON's
  and still rejects any other host. The web app's booking allow-list and short names include it,
  and the "all nine" wording counts the venues instead. The end-to-end suite's fake listings gain
  an Omniplex page. One more page read a morning, inside the unchanged ceiling.
- **Enabling stays guarded:** the existing enable step needs fresh accepted coverage, so the
  Omniplex shows only after a natural morning run has read it. The morning after deploy: a
  read-only check of its coverage, then the existing enable command for exactly one venue,
  audited, then a read-back. #355 is the word for this one write; no manual refresh.
- Regress: CinemaTimes fixtures for ODEON and Omniplex; a foreign booking host rejected; the three
  titles; the TMDB cap independent of the programme's count; the run report's two counts.
- Full gate and E2E; after deploy, health and readiness. **Owed the next morning, without holding
  the sitting:** the Omniplex's coverage accepted and the venue enabled; its showings in both
  people's cinema filter; the lookup queue at or near zero; both counts within their caps; the
  nine unchanged.

### AE5 — The day-by-day cinema view, All / None, folded sections 🟡

**Shipped 10 Nov, 14:26 GMT: PR 143, merge `8641036fd8a813ba34abf59d75ddd2a4d31198df`; production health and readiness on it.** Every
criterion below is met. A sticky date strip leads At the cinema, today chosen on arrival and kept
in the address; a day lists each film's times by cinema as chips that book under AB7's rule, past
times hidden, and offers tomorrow once today is done; All / None head the Cinemas list; listings
and events fold with their counts. Not web only, as sized: the films list carried start times
without formats or ticket links, so each slot gained an additive `times`, in the same response
(#360). Read-only after deploy (`mcu_readonly`), 14:27 GMT: the films list as the deployed code builds it carries 181 of today's times for Craig and for Mark, exactly the 181 stored showings still to start at switched-on cinemas, 180 with a ticket link. Screenshots: `docs/reviews/assets/ae5-2026-11-10/`.

- **Day by day (point 4):** a date strip is the top control of Movie night's At the cinema view,
  sticky while scrolling. Today is selected on arrival; the strip runs as far as any cinema
  lists, a day with nothing showing greyed out, and the existing all-days view stays as its last
  option. The day is kept in the address, as the other filters are.
- With a day picked, each film lists that day's times grouped by cinema, each time a chip with its
  format that opens the booking page under AB7's rule. Times already past today are hidden; when
  none are left today, the view says so and offers tomorrow.
- The run and cinema filters stay, under the strip.
- **All / None (point 8):** at the top of the Cinemas list; with none ticked, the existing "Select
  at least one cinema" shows.
- **Folded sections (point 13):** "Not matched to a film yet · N" and "Events and double bills · N"
  are closed by default, with the count in the heading.
- No new request: every showing is already in what the view loads.
- Regress: switching days; an empty day; a cinema listing only to an earlier date; past times
  today; ten cinemas; 375 px in both themes. E2E updated for Today as the default.
- Full gate and E2E; after deploy, a read-only check of today's times for both people against the
  stored showings.

### AE6 — Cinema film page: IMDb and Letterboxd; who has seen it when inviting 🟡

**Shipped 10 Nov, 15:02 GMT: PR 144, merge `4b93f06d72bb3467b32cb687cdc36e86f0143051`; production health and readiness on it.** Every
criterion below is met. A matched film's page links to Letterboxd by its TMDB id and to IMDb when
its id is known (an additive `imdbId` on the film facts); a listing gets a Letterboxd search only,
an event neither. Asked for a film page's address, the invite list gives each person's latest
watch by movie night's rule (S7), found by TMDB id; Propose a trip and a trip's Invite more say
"Seen · 12 Mar 2024" or "Not seen" beside each person (#361). Read-only after deploy (`mcu_readonly`), 15:02 GMT: the deployed rule for three listed films matches the watch rows. Almost Famous: Craig not seen, Mark 27 Mar 2025. Elf: Craig 24 Dec 2013, Mark 23 Dec 2023. Prisoners: Craig 5 Feb 2026 (the later of two), Mark not seen. Screenshots:
`docs/reviews/assets/ae6-2026-11-10/`.

- **Links (point 5):** a matched film's cinema page links to IMDb (when its IMDb id is known) and
  to Letterboxd (`letterboxd.com/tmdb/<id>`), opening outside the app; an unmatched listing gets
  a Letterboxd search link only. The film-facts read gains an additive `imdbId`, with zod, in the
  same PR.
- **Who has seen it (point 6):** "Who to invite" in Propose a trip shows beside each person
  "Seen · 12 Mar 2024" (their latest watch) or "Not seen", from their watch history, for a matched
  film; an unmatched listing shows neither. The same rule as movie night's "who else has seen
  it" (S7), so nothing new is exposed.
- Regress: matched and unmatched; several watches show the latest; a person with none; 375 px in
  both themes.
- Full gate and E2E; after deploy, a read-only check of both people's seen dates against their
  watch rows for three matched films. Mark's diary is current only from his first sync (#354;
  first eligible 10 Nov, 08:00 UTC).

### AE7 — Search that finds what you mean 🔴

**Shipped 11 Nov, 03:00 GMT: PR 148, merge `283d5bfbd1eab264627d84bbe76fe6d455680adc`, and its ranking fix, PR 149, `9eeee8f0b11d3a1074e34413615c568ab5137f49`;
production health and readiness on it.** Every criterion below is met. Migration 077 added
`pg_trgm`, `unaccent`, `search_fold()` and four trigram indexes. Search ranks the same title, one
starting so, one close in whole words, a person, a title that only starts a word like it, then the
full-text match; a short alias list. The read-back after PR 148 found "bond" opening on Of Human
Bondage and Bonnie and Clyde; PR 149 fixed the order before close-out (#366). The migration, the
search tests and `ae7.spec.ts` were proved in CI only, as pgserver has neither extension (#362).
Read-only after deploy (`mcu_readonly`, the deployed search), 03:00 GMT: migration 077, `pg_trgm` 1.6 and `unaccent` 1.1 installed, and EXPLAIN shows the trigram indexes in use. Each 8 Nov search opens on the right films: godf and godfathr on The Godfather trilogy, jurasic on Jurassic Park, hitchcok on Hitchcock (2012) and the two Hitchcock series and then his films, spiderman on Spider-Man (2002), leon on Léon, lotr on the three Lord of the Rings films, and bond on the Bond films, Joan of Arc 30th. On the server godfathr takes 4 ms, hitchcok 13 ms and bond 61 ms.

- One migration (#355): Postgres's `pg_trgm` and `unaccent` extensions, an immutable
  accent-folding function, and trigram indexes for titles and people's names; a downgrade that
  removes what it added. The app's Neon role can create both: a read-only check on 9 Nov found it
  a member of `neon_superuser`, with both extensions available and neither installed.
- Title matches rank first (exact, then starts-with, then close), then the existing full-text
  matches on cast, crew, genre and plot.
- These searches, each failing on 8 Nov, find the right films first: "godf", "godfathr",
  "jurasic", "hitchcok", "spiderman", "leon" (Léon) and "lotr"; and "bond" lists the Bond films
  before Joan of Arc.
- Aliases are a short fixed list in code (LOTR, T2, MI and the like), reviewed in the PR.
- Every existing search keeps working: filters, paging, the search page and the top bar's search.
  The response shape is unchanged, or additive with zod.
- `docs/restore-runbook.md` names the two extensions. There is no new table, so the backup's
  grants are unchanged.
- Regress: the examples above as tests on real Postgres; accents and hyphens; an empty and a
  one-letter query; ranking ties.
- Full gate and E2E (the boot job proves the migration on CI's Postgres); after deploy, both
  extensions installed on production and an `EXPLAIN` through the read-only role showing the
  indexes used.

### AE8 — Needs you shared, each item labelled by owner 🟡

**Shipped 10 Nov, 19:39 GMT: PR 145, merge `d3fbaf615d8da6510746f7cebd02ccc40cf52451`; production health and readiness on it.** Every
criterion below is met. Craig and Mark share one Needs you, their own first, each item saying
whose it is (an additive `owner` on loan and trip items; reviews by assignee). A shelf job is each
keeper's own; a disc the other keeper has, or a request the reader made, is the other's; another
keeper's trip items show only on trips the reader is on; reviews are readable by both and
answerable only by the assignee. Home keeps five, with one link to Needs you, which lists
everything for both (#363). Read-only after deploy (the app's own role in a READ ONLY transaction), 19:39 GMT: Craig and Mark get the same items: the two overdue loans Craig has, labelled Craig for both; Mark's three reviews, answerable only by Mark; no upcoming trips. That matches the tables' 2 open loans, 3 reviews and 0 upcoming trips. Screenshots: `docs/reviews/assets/ae8-2026-11-10/`.

- **#355 supersedes the private visibility in #351 and AC1's per-person list (#336) for the
  people who keep the shelves.** Craig and Mark each see every item for both, their own first,
  each labelled "You" or with the other's name. A later onboarded profile still sees only their
  own.
- An item offers its action only to whoever can act now: loan jobs to both shelf keepers, as
  today; a trip reply only to its invitee; an assigned review's answer only to its assignee
  (#351's answer rules unchanged). Another person's item opens its page to read.
- Home keeps its five-item limit; the overflow lists every item for both, labelled.
- Pushes are unchanged: nobody is pushed about another person's item.
- An additive owner field per item (id and name), with zod; existing clients keep working.
- Regress: each item type for Craig, Mark and a third active profile; AD1's forged cross-profile
  write tests still refuse; empty, offline and failed states; 375 px in both themes.
- Full gate and E2E; after deploy, a read-only check that both readers get the same labelled
  list, matching the loan, trip and review rows.

### AE9 — A page for each person 🟡

**Shipped 11 Nov, 01:17 GMT: PR 146, merge `ce4b73ac55a5116d22f896c79a35af4431d6b361`; production health and readiness on it.** Every
criterion below is met. One read, `GET /api/v1/people/{id}`, open to anyone signed in and
read-only, with nothing from Settings; the page at `/people/<id>`, your own opening You. Needs
you's labels, a trip's people, movie night's people and Most rewatched's names lead to it (#365).
Read-only after deploy (the app's own role in a READ ONLY transaction), 01:17 GMT: Craig reads Mark's page as 201 films this year and 918 ever, ten diary entries to 9 Nov, his ten latest copies (of 60 added in the app), no wants and no discs; Mark reads Craig's as 64 this year and 501 ever, ten diary entries to 27 Oct, no copies added in the app, 10 wants and the 2 discs he has. Every count matches the tables. Screenshots: `docs/reviews/assets/ae9-2026-11-10/`.

- A page per active person: photo and name; films watched this year and in total; the last ten
  diary entries with ratings; copies they added recently; their wants; their loans. Read-only.
  Your own name opens You.
- Names and avatars link to it: Needs you's labels, movie night, trips and Most rewatched.
- Never shown: PINs, sessions, notification settings, connected accounts or anything else from
  Settings.
- One new read with its zod schema; no migration.
- Regress: your own page and another's; a person with no diary; an inactive profile not found;
  375 px in both themes.
- Full gate and E2E; after deploy, a read-only check of both pages' counts against live data.
  Mark's diary is current from his first sync (#354).

### AE10 — Movie night that reaches a match 🔴

**Shipped 11 Nov, 23:04 GMT: PR 151, fast-forwarded to `6c621366431684a83e11afd164cecacd263ee450`; production health and
readiness on it.** Every criterion below is met: all five proposals, built B, A, D, C, E, with
migration 078's three nullable columns (#368). Three commits: the feature; a fix CI found in the
new spec's own check (a boolean read back as "True"); and a fix CI's Firefox found in the start
form, whose Start button moved down 30 px as "Who's watching" loaded, so a quick click or tap
missed it. The migration, the full database suite and `ae10.spec.ts` were proved in CI only
(#362). Read back on production at 23:05 GMT through the read-only role: migration 078's three columns are readable by the read-only and backup roles, and `invite_token` is still withheld; the open 6 Nov night, untouched, closes at the first visit to Movie night, which nobody had made yet.

- **Checkpoint before build:** a 375 px sketch in both themes, with real data, of the report's
  five proposals (invite when starting; a shorter shortlist with filters that matter on the
  night; the other person's progress without their picks; at the match, where the disc is and
  "Log it for both of you"; closing nights nobody touched), with a recommendation. Made at the
  start of the run; Craig picks; no build before his answer.
- **Sketch made 9 Nov** (`docs/reviews/ae10-movie-night-sketch-2026-11-09.md`, a private design
  canvas for Craig). Real usage corrected the report: one night did match (The Exorcist, 11 Oct,
  from eight films Craig put forward). Recommendation: all five, about 8 h, built B, A, D, C, E;
  the smaller option A, B and D is about 6 h. Two catches the build owns: "in neither diary" is
  not "unseen", and "Log it for both" must merge with the Letterboxd sync, which skips only
  viewing ids it already holds.
- **Craig's picks, 11 Nov: all five, about 8 h, built B, A, D, C, E.** His go on the data
  changes followed the same day: three nullable columns (migration 078), "Log it for both"
  writing to both diaries with the sync merging, and untouched nights closing themselves,
  starting with the open 6 Nov night. The sketch's canvas link no longer opens on this account
  ("artifact not found"); the build worked from this entry and the sketch's file.
- **Acceptance**, each held by an API test (`test_movie_night_ae10.py`), a web test and, where
  a browser matters, `apps/e2e/specs/ae10.spec.ts`:
  - **B, the shortlist:** a night is dealt at most ten films: up to four someone in the night
    rated 4½ or 5 (Home's "Worth a rewatch"), the rest in nobody in the night's diary, never TV,
    in the same stable shuffle. Films people put forward sit above, in their own section. Each
    dealt film says why ("Worth a rewatch · Craig 5/5", "In neither diary"). The start form's
    year box is gone; its filters are Under two hours (a known running time of 120 minutes or
    less), In neither diary, 4K (an owned 4K copy) and one genre, shown on the night as chips.
  - **A, invite when starting:** the start form lists who can be sent a night, nobody ticked
    (as "Propose a trip", #345); whoever is ticked is put in the night and pushed at once, with
    the night dealt first so both diaries count. One push per person per night still holds;
    a name that cannot be sent refuses the start rather than sending fewer.
  - **D, at the match:** the match names each copy's place and the running time, on the night
    and in the vote that makes it. "Log it for both of us" writes one viewing per person in the
    night, dated that day in London, a rewatch for whoever had a viewing already; a second tap,
    on either phone, writes nothing. A film nobody owns gets its row with no copy; a film in the
    Trash is refused. The Letterboxd import gives an entry to an app-logged viewing of the same
    person and film within a day (closest date first) instead of adding a second row; a dry run
    claims nothing.
  - **C, progress without picks:** each other person's line says how many films they have
    added and whether they are choosing now (the night open in the last five minutes, stamped
    by its reads, votes, suggestions and stream, and read again every minute while on screen),
    or that they have not opened it. Their picks stay hidden (#157), and the live vote event no
    longer names the film.
  - **E, closing:** an open night with no votes closes two days after it started, or after its
    planned start; computed when nights are listed or opened and before anything changes one,
    with no new job. `ended_at_utc` is when it became due; its list stays. A night anyone voted
    on stays open until ended.
- Fixed whatever he picks: the other person's votes stay hidden until a match (#157); no push is
  sent twice; a closed night keeps its history.
- Size 4–8 h, by the picks.

## Group AF — Craig's 13 Nov snags, drafted 13 Nov

**Drafted 13 Nov from Craig's 8 snags and his answers (#372). Go given 13 Nov ("Go"); done 13 Nov, all four batches shipped.** The snags and
their reconciliation against the code and live data are in
`docs/reviews/feedback-reconciliation-2026-11-13.md`; a phone copy of this plan is
`docs/reviews/group-af-plan-2026-11-13.md`. Four batches in one sitting: one branch and PR per
batch with normal verification and automatic close-out (#24), clean `main` between batches,
sequential, no stacked branches.

**Before AF1 the checkout must be clean** (close-out conditions 3 and 4). At 18:20 GMT on 13 Nov
it held only this plan's docs commit (the report, #372, this section, `STATUS.md`), committed and
not yet pushed: it is pushed at the go, before AF1 branches. `main` is green: PR 152 (`73e825e`,
#371) turned the dependency audit green at 15:03 GMT.

Settings: Deep = Opus 5.5 / GPT-5.6 Sol. The order is by value and dependency: AF1 is the mislabel
Craig sees every day at the top of Home; AF2 is Home's next card; AF3 is the cinema; AF4 touches
every page, and its end-to-end cases walk AF2's set page and AF3's cinema pages, so it comes last.
Cost: four PRs, each with the full local gate, seven-job CI and a production deploy; no owner stop
and no live write.

| Batch | Scope and size | Claude Code / Codex | Status |
|---|---|---|---|
| ~~AF1~~ | ~~Needs you: Mark puts every disc back; Needs attention folded in (snags 1, 2), 🟡 3–4 h~~ | ~~Opus 5.5 `high` / GPT-5.6 Sol High~~ | **shipped** 13 Nov: PR 153, merge `057086f5dcbdeab1c5bddd7742e54c261dc78383` |
| ~~AF2~~ | ~~Closest to complete: names on Home, a tidy set page (snag 3), 🟡 2–3 h~~ | ~~Opus 5.5 `high` / GPT-5.6 Sol High~~ | **shipped** 13 Nov: PR 154, merge `06eb33033926581d00a0e29c73c058d8d526e994` |
| ~~AF3~~ | ~~At the cinema: All days by default, older films first on Home, a film's day strip (snags 5–8), 🟡 ~3.5 h~~ | ~~Opus 5.5 `high` / GPT-5.6 Sol High~~ | **shipped** 13 Nov: PR 155, merge `aeb2dbbfffc8c5e7e4d7f3c0a8c1c86dc87c04ad` |
| ~~AF4~~ | ~~Back keeps your place (snag 4), 🟡 3–4 h~~ | ~~Opus 5.5 `xhigh` / GPT-5.6 Sol Extra High~~ | **shipped** 13 Nov: PR 156, merge `c2f080e0ddbd33c35acbe4a3d13fc4f373de064f` |

**About 12–15 hours of agent work**, plus 30–60 minutes of gate per batch (2–4 hours across the
four).

*Why those settings.* AF1 changes the API's rule for who owns an item and what both people see at
the top of Home: Deep High, as AE8 was. AF2 and AF3 are layout and design judgement on screens both
people use daily: Deep High for the premium bar, as AE5 was. AF4 is Extra High: it touches
navigation on every page, a restore at the wrong moment jumps the page under a thumb, and its hard
cases (pages still loading, the Archive's virtual grid, filters that replace the address) fail
silently.

*Choices made while drafting, open to Craig's overrule.*

- **Every put-back is Mark's**, whoever borrowed the disc and whoever recorded it back (#372).
  Handing a disc over stays as #363 has it: Mark's when Craig asked for it, each keeper's own
  otherwise. Chasing an overdue loan stays each keeper's own.
- **Loans is unchanged:** either person can still confirm a disc shelved there; only Needs you's
  owner, label and wording change. If Mark's profile were ever inactive, a put-back falls back to
  each keeper's own rather than vanishing.
- **App rows sit after Craig's own items and before Mark's**, in amber, each opening where its
  Needs attention line opens now, or saying what to do where there is nowhere to open. "The daily
  check has not run" is an App row too. A Tell Craig line is a row labelled Mark, with Clear beside
  it. The Needs you page lists App rows for Craig too. A failed read of the app's checks leaves the
  App rows out, as a failed read hides Needs attention today.
- **Home's Closest to complete keeps three sets.** Each block is name, count and bar, then one line
  naming up to three missing films and "+N"; the whole block opens the set.
- **The set page lists missing films** with a small poster, title and year (wrapping), TMDB as a
  small link, then Want and Doesn't count side by side; "Add all N to Wanted" under the Missing
  heading; padded once; Not counted and On the shelf unchanged.
- **Home's cinema strip:** older films soonest showing first, then the rest in today's order
  (widest first); twelve posters, then a See all tile; films already elsewhere on Home still left
  out.
- **At the cinema's address:** no day means All days; a picked day, today included, is
  `?day=YYYY-MM-DD`; `?day=all` and a day already gone read as All days. "Nothing more today"
  shows only when today is picked.
- **A film's page:** a strip of only the days the film is on, plus All days. It opens on the day
  picked on the main page, carried in the film's link, or otherwise on the film's first day. A
  picked day replaces the address rather than adding to history, so Back leaves the film page in
  one step.
- **Back keeps your place on Back and Forward only.** A newly opened page starts at the top; a
  filter change keeps the place; a link to a heading still scrolls to it. Positions last for the
  browser session, so they survive a reload but not closing the app.

### AF1 — Needs you: Mark puts every disc back; Needs attention folded in 🟡

**Shipped 13 Nov: PR 153, merge `057086f5dcbdeab1c5bddd7742e54c261dc78383` (#373); production health and readiness on it.** Every
criterion below is met. Read back at 20:10 GMT through the API's own read in a READ ONLY
transaction: Craig's Needs you holds Halloween and The Silence of the Lambs as Mark's to put back,
and Mark's holds them as his own. CI's first full end-to-end run found App rows pushing Mark's items off
Home's five (AE8, all three browsers); fixed in the same PR, so App rows now come on top of the
five people's items rather than in their place.

- **Every put-back is Mark's (snag 1, #372):** a disc back but not shelved is Mark's item. Mark
  sees "Put back {film}", labelled You. Craig sees "Mark to put back {film} · Returned {date} ·
  goes to {shelf}", labelled Mark (the label opens Mark's page), after his own items. Supersedes
  #363's first bullet for putting a disc back.
- Handing over and chasing an overdue loan keep #363's rule. Loans is unchanged.
- **One Needs you for Craig (snag 2, #372):** Home's top has one card: his own items, then each of
  the daily check's problems as a row labelled App, then Mark's items. Each App row goes where its
  Needs attention line went. A Tell Craig line is a row labelled Mark, with Clear. The count and
  "See all" include them. The separate Needs attention card is gone.
- **Mark's Home is unchanged:** no App rows, and the app's checks stay readable by Craig alone.
- The put-back rule is the API's; the App rows are web only, from the reads Home already makes.
- Regress: AB1, AC1 and Tell Craig's end-to-end cases move to the merged card (an expectation
  change by #372, not a route to green); AE8's ownership cases; 375 px in both themes for both
  people.
- Full gate and E2E; after deploy, health and readiness on the merged SHA. The API's own Needs you
  read for each person, run against production in a READ ONLY transaction as AE8's read-back was
  (#363), shows the two discs Craig returned on 12 Nov as Mark's, unless Mark has shelved them by
  then.

### AF2 — Closest to complete: names on Home, a tidy set page 🟡

**Shipped 13 Nov, 21:02 GMT: PR 154, merge `06eb33033926581d00a0e29c73c058d8d526e994` (#374); production health and readiness on it.**
Every criterion below is met. Home's sets are one block each, naming what is missing; a set's
page lists its missing films with Want and Doesn't count side by side, apart and inside their
row at 320, 375 and 390 px (AE3's end-to-end case).

- **Home (snag 3, #372):** three sets, each one block: name, count and bar, then one line,
  "Missing: {film}, {film}, {film} +N", titles whole up to the line's width. No buttons; the block
  opens the set. Supersedes AE3's buttons on Home (#358).
- **The set page:** padded once on a phone. Missing films are a list: a small poster, title and
  year (wrapping, never cut), a small TMDB link, then Want (Craig's) and Doesn't count side by
  side. "Add all N to Wanted" sits under the Missing heading. Not counted and On the shelf are
  unchanged.
- **Nothing bunches:** at 320, 375 and 390 px no button overlaps another or leaves its row,
  checked by hit-testing in the end-to-end case, as AE's 375 px checks do.
- Mark sees no Want, as now, and his Doesn't count works from the set page.
- AE3's end-to-end case moves its Doesn't count click to the set page (#372).
- Web only; no API change.
- Full gate and E2E; after deploy, health and readiness on the merged SHA.

### AF3 — At the cinema: All days by default, older films first on Home, a film's day strip 🟡

**Shipped 13 Nov, 22:49 GMT: PR 155, merge `aeb2dbbfffc8c5e7e4d7f3c0a8c1c86dc87c04ad` (#375); production health and readiness on it.**
Every criterion below is met. Every way into At the cinema, Movie night's "See what's on"
included, opens on All films, All days; Home's strip leads with the week's older films and ends
with See all; a film's page has the day strip, opening on the day carried or its first day.

- **Opens on All films, All days (snags 6 and 8):** every way in with no day in the address
  (Home's strip and card, Movie night's tab and "See what's on", the menu, a film page's "See what
  is on") opens on All days: This week, then Coming up, then listings and events. The strip stays
  pinned at the top. Supersedes #360's default.
- **Home's strip leads with older films (snag 5, #372):** older films first, soonest showing first,
  then the rest as now; up to twelve posters, then a See all tile opening At the cinema.
- **A film's page has the strip (snag 7):** one shared strip for both pages: the days the film is
  on, plus All days; a day shows that day's cinemas and times; it opens as the drafting choice
  above says.
- Propose a trip and Your trips are unchanged.
- AE5, AC4 and AC5's end-to-end cases change from "opens on today" to All days (#372).
- Web only; no API change.
- Full gate and E2E; after deploy, health and readiness on the merged SHA.

### AF4 — Back keeps your place 🟡

**Shipped 13 Nov, 23:29 GMT: PR 156, merge `c2f080e0ddbd33c35acbe4a3d13fc4f373de064f` (#376); production health and readiness on it.**
Every criterion below is met in CI's three browsers; iOS Safari and the Home Screen app are
Craig's to try (`OWNER-ACTIONS.md`). The Archive's virtual grid resets itself to the top as it
mounts, so a restored place is held briefly and put back; a page opened afresh forgets history's
"default" step, which an earlier visit may have used.

- **Back returns you to where you were (snag 4):** the phone's back arrow, a page's own back
  button, and the browser's Back and Forward put the page where it was once it is drawn. A newly
  opened page starts at the top. A filter change that replaces the address keeps the place. A link
  to a heading still scrolls to it.
- It covers the app's scrolling panel on every page, the Archive's grid and list (a scroll box of
  their own), and a completion set opened in place of Home.
- A page that has grown shorter since lands as far down as it can, and does not jump later.
- End-to-end in all three browsers: Archive → film → Back; Home → set → Back; At the cinema → film
  → Back; a newly opened page starts at the top.
- CI's WebKit is not iOS Safari: a check on Craig's phone goes into `OWNER-ACTIONS.md` at
  close-out.
- Web only.
- Full gate and E2E; after deploy, health and readiness on the merged SHA.

## Group AG — the wave 2 review, planned 16 Nov

**Planned 16 Nov from the wave 2 full review** (Batches 49–54: six passes at `1668071`,
`docs/reviews/BATCH_49-54_ROADMAP.md` and its packages AG1–AG10; each finding id points into its
pass report in `docs/reviews/`). **Criteria authored 16 Nov** from the roadmap, so `DECISIONS.md`
#54 does not apply. **Written into the plan at the owner's go (16 Nov, #383). Each sitting starts
at the owner's go: the rows are a plan, not a go.** The assistant is kept, so AG8 is in. AG0, the
owner's jobs, is at the top of `OWNER-ACTIONS.md`. Numbers are as re-checked on 16 Nov: re-verify
them, per `batch-start.md` step 3. The review's working files (`scratchpad/wave-2/`, gitignored)
exist only on the Mac.

Settings: Deep = Opus 5.5 / GPT-5.6 Sol; Standard = Sonnet 5.5 / GPT-5.6 Terra.

| Sitting | Batches, in order | Gate | Claude Code | Codex |
|---|---|---|---|---|
| 1 | AG1 the 08:00 job survives → AG2 every scheduled thing watched | The owner's go; first. AG2 by 5 Feb 2027 at the latest | Opus 5.5 `high` | GPT-5.6 Sol High |
| 2 | AG3 say it where people look → AG7 one title fold | The owner's go | Sonnet 5.5 `high` | GPT-5.6 Terra High |
| 3 | AG4 found for the film it is → AG5 wants know their film | The owner's go; their live data steps at the owner's word | Opus 5.5 `xhigh` | GPT-5.6 Sol Extra High |
| 4 | ~~AG6 deals: the right disc, a fair figure, sensible pushes~~ **shipped 26 Nov (`40fb147`)** | From 25 Nov, after AA10c's read-back, and once the viewer has been asked about pushes; its live data step at the owner's word. **Met 24 Nov; the owner's go for 25 Nov (#396)** | Opus 5.5 `xhigh` | GPT-5.6 Sol Extra High |
| 5 | AG11 a want's question clears → AG8 the assistant, kept → AG9 security and records → AG10 polish | The owner's go (19 Nov, "Go, with the fix") | Opus 5.5 `high` (from AG11, AG8 and AG9) | GPT-5.6 Sol High |

**Each batch on its own:**

| Batch | Covers | Size | Claude Code | Codex |
|---|---|---|---|---|
| ~~AG1~~ | ~~CR49-01~~ | ~~🟢 ~½ day~~ | ~~Opus 5.5 `high`~~ | **shipped** 17 Nov: PR 163, merge `1e14283c901d3fd0028cdc91caa9ab45ecba7742` |
| ~~AG2~~ | ~~DS50-01, CR49-04, DS50-05, MK53-02's noticing half~~ | ~~🟡 ~1 day~~ | ~~Opus 5.5 `high`~~ | **shipped** 17 Nov: PR 164, merge `efa5f9b63ec7320970698ab8bda0ec3a265fefcc` |
| ~~AG3~~ | ~~CT52-01, UX54-01, UX54-02, UX54-03~~ | ~~🟡 ~1 day~~ | ~~Sonnet 5.5 `high`~~ | **shipped** 17 Nov: PR 165, merge `879860e48d150d4558c461b7f36a4a991b27939f` |
| ~~AG4~~ | ~~CR49-02, CR49-05, CT52-02, CT52-03~~ | ~~🔴 ~2½ days~~ | ~~Opus 5.5 `xhigh`~~ | **shipped** 17 Nov: PR 167, merge `fec86286e54dd516f047d5eacf2a4de7acce2db8` |
| ~~AG5~~ | ~~CT52-04, MK53-03~~ | ~~🟡 ~1 day~~ | ~~Opus 5.5 `xhigh`~~ | **shipped** 18 Nov: PR 168, merge `fd9286fd0f17066a13e86a44c8036942b398bf7f` |
| ~~AG6~~ | ~~MK53-01, MK53-02's search half, MK53-04, MK53-05, MK53-06~~ | ~~🟡 ~1½ days~~ | ~~Opus 5.5 `xhigh`~~ | **shipped** 26 Nov: PR 180, merge `40fb147c6b10e1c085cccab1fc4c234077b4a072`; its live step waits for the owner's word; Zavvi not repairable (no DNS address) |
| ~~AG7~~ | ~~CR49-03, CT52-05~~ | ~~🟢 ~½ day~~ | ~~Sonnet 5.5 `high`~~ | **shipped** 17 Nov: PR 166, merge `8a4b33751f6657e81f72183d7414f61f3289f48b` |
| ~~AG8~~ | ~~AI51-01, AI51-03, AI51-04; UX54-06's label~~ | ~~🟡 ~¾ day~~ | ~~Opus 5.5 `high`~~ | **shipped** 19 Nov: PR 171, merge `6b0320b254f0c955e6394586cda0a1978482cbfe` |
| ~~AG9~~ | ~~DS50-02, DS50-03, DS50-04~~ | ~~🟢 ~½ day~~ | ~~Opus 5.5 `high`~~ | **shipped** 20 Nov: PR 172, merge `cbc43a4dde4a1aaadecf9ef5ad3bc28dabcb6e2d` |
| ~~AG10~~ | ~~UX54-04, UX54-05~~ | ~~🟢 ~¾ day~~ | ~~Sonnet 5.5 `high`~~ | **shipped** 20 Nov: PR 174, merge `d33f70f45d05c4873bdf6345404ba98af76acb95` |
| ~~AG11~~ | ~~The owner's word, 19 Nov~~ | ~~🟢 ~¼ day~~ | ~~Opus 5.5 `high`~~ | **shipped** 19 Nov: PR 169, merge `25c187080b5f0f8bc2407b9e3afdd2384a2bcb7a` |

**About 10 days of agent work** by the roadmap's sizes, plus 30–60 minutes of gate per batch.

*Why those settings.* Deep wherever a failure is silent or touches identity, auth or the jobs both
people rely on: AG1 and AG2 change the 08:00 job and the daily check, AG8 changes what the
assistant stores, AG9 changes the login lockout. `xhigh` where a batch writes live data or changes
a table's shape, as X5 and X9 did: AG4 (one identity mechanism across every table with a film id,
and any backfill it needs), AG5 (a migration widening the want question's checks, and a pass that
hides stored prices), AG6 (push delivery to both people, and a pass over stored push rows). AG3,
AG7 and AG10 are interface work, or one rule with crafted pairs as its tests. The roadmap set AG4–AG6
at `high` and AG9 on the mid tier; they are raised here, open to the owner's overrule (#383).

**How each lands:** as Group AF did: its own `feat/` or `fix/` branch from a green `main`, a pull
request, CI's seven jobs green, a fast-forward merge (`phase-closeout.md`), then production health
on the merged SHA with `db: ok`. **Each batch ships its own guards** (the roadmap's section e lists
fifteen). **Live data steps** (AG4's backfill, if its mechanism needs one; AG5's pass over stored
prices; AG6's pass over stored push rows) stop for the owner's word with the row count, as
`group-start.md` requires.

*Choices made while drafting, open to the owner's overrule.*

- **The assistant is kept (#383).** AG8 also labels its header icon (UX54-06), since an unlabelled
  icon is part of why it goes unused. No retire trigger. Its paid canary is not a batch criterion:
  it runs once a Railway token works, at the owner's word.
- **Pushes follow roadmap decision 4,** including its per-person Wanted-only choice; the viewer is
  asked before AG6 starts.
- **Wave 1's scorecard leaves the tree in AG9,** and the two files that name it are reworded.
- **Sitting 5 holds AG8, AG9 and AG10,** which the roadmap left to any sitting. **AG11 joined it
  first** at the owner's word on 19 Nov ("Go, with the fix").
- **Settings raised from the roadmap's** (above).

### AG1 — The 08:00 job survives one person's failure 🟢

**Shipped 17 Nov, 00:03 GMT: PR 163, merge `1e14283c901d3fd0028cdc91caa9ab45ecba7742` (#384); production API and web on it, `db: ok`, every readiness field `configured`.** Every criterion below is met in CI, the end-to-end job included. Not yet seen live: the next 08:00 run (each person's sync row if due, and the digest sent).

CR49-01 (Med-High). `proved` in a throwaway clone: the Letterboxd sync's error handler rolls back,
then reads `person.id`; async SQLAlchemy raises, the first error is lost, the second person is
skipped, and the job's later steps (delivery, the reminders heartbeat, the cinema refresh, the
digest) never run. The run row is rolled back too, so the person stays due and the crash repeats
every morning. No live occurrence on 16 Nov.

- **The sync takes the person's id before the `try`,** and records a failure on a committed run
  row, so a failed person is not left due for the same crash each morning.
- **`_run` guards the Letterboxd phase as it guards the cinema phase:** one person's failure leaves
  the other person's sync and every later step running. AG2 then watches the job.
- Test: a failure for the first of two people; the second syncs and the job carries on to the
  digest.
- Guards in CI: no ORM attribute read after `rollback()` inside an `except`; every run loop survives
  an injected failure, Letterboxd's included.
- Full gate and E2E (its jobs project runs the 08:00 job); after deploy, health and readiness on the
  merged SHA. The next 08:00 run read back: each person's sync row, and the digest sent.

### AG2 — Every scheduled thing watched 🟡

**Shipped 17 Nov, 00:59 GMT: PR 164, merge `efa5f9b63ec7320970698ab8bda0ec3a265fefcc` (#385); production API and web on it, `db: ok`, every readiness field `configured`.** Every criterion below is met in CI, the end-to-end job included. Not yet seen live: the next daily check's row for each of the eight, the first 08:00 run's TMDB refresh (the 24 never-synced films first), and the backup's first heartbeat (Sunday 22 Nov).

DS50-01 (Med-High), CR49-04 and DS50-05 (Low), MK53-02's noticing half. `observed`: four cinemas
failed with 0 rows on every run 12–16 Nov while all 16 daily-check rows read OK; 14 of 14 cinema
runs since 3 Nov were `partial`, nine with no failed venue; one shop has given no price since
12 Oct and reads "no results" nightly; 1,064 films were last synced 60+ days ago (oldest 8 Sep),
and 24 identified films never. At `1668071` the check watched 4 of 8 scheduled things; PR 161
added the cinemas.

- **One rule, not a list:** every scheduled thing writes a heartbeat with its cadence and a failure
  figure, and the daily check reads every heartbeat.
- **A CI test lists the cron modules and the scheduled workflows,** and fails on one the check does
  not read.
- **Newly watched:** the 08:00 job (stale after 26 h); the weekly backup (its last run within
  8 days); the TMDB refresh, moved into the 08:00 job (an App row when a film passes 165 days since
  its last sync, and the 24 never-synced films picked up by the job); a cinema switched off after a
  refusal.
- **`partial` means a venue read less than its source can read** (#381's first question). A run in
  which every venue read what its source offers is `ok`.
- **A shop that answers off its search path, or with nothing for every want N nights running,
  counts as refused,** so the weekly ask names it.
- By 5 Feb 2027 at the latest, when the 1,064 films start crossing 150 days.
- Full gate and E2E; after deploy, health and readiness on the merged SHA. The next daily check read
  back: a row for each of the eight scheduled things.

### AG3 — Say it where people look 🟡

**Shipped 17 Nov, 10:27 GMT: PR 165, merge `879860e48d150d4558c461b7f36a4a991b27939f` (#386); production API and web on it, `db: ok`, every readiness field `configured`.** Every criterion below is met in CI, the end-to-end job included (its first run failed on the new case's own setup, fixed in the PR). Not yet seen live: the 18 Nov 08:00 digest's closing line, if any cinema is unread, and either phone.

CT52-01, UX54-01, UX54-03 (Medium), UX54-02 (Low). `observed` through the read-only rig: At the
cinema names four stale cinemas only after the last film (about line 490 of 506), and their times
look like any other; Home's strip and the digest say nothing; a phone that stops getting pushes is
shown on its own notification settings and to the admin, not on its owner's Home; the admin's Home
opens on two rows labelled with the viewer's name whose next move is the admin's.

- **One "N cinemas not read since <date>" line,** from the stale test the film page already uses, at
  the top of At the cinema (beside the cinema filter) and under Home's strip heading.
- **A stale time says "stale"** in words, not only by a missing tint.
- **The digest says "N cinemas not read today"** when any are.
- Guard in CI (web): every cinema card reader uses the one stale test.
- **A person's own Home says when their phone gets no notifications** ("This phone is not getting
  notifications · Turn on"), from the check that already tells the admin.
- **Needs you rows are labelled by whose move it is,** the admin's own first, as AF1 orders
  put-backs; the control that assigns reviews moves to the admin's tools.
- 375 px in both themes, for both people.
- Full gate and E2E; after deploy, health and readiness on the merged SHA.

### AG4 — Found for the film it is 🔴

**Shipped 17 Nov, 21:57 GMT: PR 167, merge `fec86286e54dd516f047d5eacf2a4de7acce2db8` (#388); production API and web on it, `db: ok`, every readiness field `configured`.** The owner chose the stamp. Every criterion below is met in CI, the end-to-end job included. The backfill ran at deploy at the owner's word: 31,754 rows stamped, 40 `stale`, as previewed and read back. Not yet seen live: the first nightly sweep forgetting the 40 (`cron-specs`, about 02:00 UTC on 18 Nov) and the daily check's two duplicate-copy rows (the 08:00 run).

CR49-02, CT52-02, CT52-03 (Medium), CR49-05 (Low). `observed`: a copy moved to the 1971 film still
carries the 1975 sequel's disc page and specs (a move is in neither #378's nor #380's re-lookup); a
phantom import copy sits on the 2005 *King Kong* beside the real one; two *Hitchcock* (2012)
Blu-rays share film, format and disc page. `implemented`: the eBay sold store is in no mechanism; an
undo defeats the time rule; a merge hard-deletes a film and drops its cinema link (`SET NULL`).

- **One mechanism for every fact found for a film:** each derived row stamped with the TMDB id it
  was found for, or one `identity_changed` hook that identify, undo, merge and move all call. The
  batch-start chooses and records it, amending #378 and #380: a move is a correction for its copy,
  and a merge carries every link.
- **A move forgets its copy's disc page and specs; an undo and a merge are corrections too.**
- **The eBay sold store joins the mechanism.**
- **A merge moves every link to the surviving film,** the cinema link included.
- Guards in CI: every table with a film id is registered with the mechanism; every foreign key to
  `movies` is moved by a merge or listed as dropped.
- **A Needs you row when two live physical copies share film, format and disc page** (a daily-check
  guard; two groups on 16 Nov, both in the owner's jobs).
- Before onboarding a third person.
- Any backfill on live rows stops for the owner's word with the row count.
- Full gate and E2E; after deploy, health and readiness on the merged SHA.

### AG5 — Wants know their film 🟡

**Shipped 18 Nov, 01:16 GMT: PR 168, merge `fd9286fd0f17066a13e86a44c8036942b398bf7f` (#389); production API and web on it, `db: ok`, every readiness field `configured`.** Every criterion below is met in CI, the end-to-end job included, but one, which is the owner's: the admin putting *Bad Lieutenant* on the viewer's Needs you (`OWNER-ACTIONS.md`). The pass over stored prices was given the owner's word (82 of 274, on two wants) and runs in the 03:00 shop job. The spec's year rule alone reaches none of *Dead Man's Shoes*' 54 prices, whose listings name no year; a second rule, a want that has asked which film needs a year, reaches them (#389). Not yet seen live: the 03:00 pass and the 08:00 check's row.

CT52-04 (recast) and MK53-03 (Medium). `observed`: shop prices are matched to a want by title,
because the shop extractor drops a year as noise. The 2009 *Bad Lieutenant* want holds 27 prices of
the 1992 film's 4K since 12 Oct, and one became a push on 22 Oct; the *Dead Man's Shoes* want holds
53 prices of another film's disc (26 since 12 Oct). The app's own question confirmed that want's
film on 15 Nov: the want stays, and its prices are the defect. The want question is built for one
film (its database checks allow two answers; its wording is fixed in `services/assigned_reviews.py`).

- **A shop title's year must meet the want's film** (±1, as the eBay rule has it); a mismatch is
  recorded as another film, not a price. Guard in the shop job and in CI.
- **One pass over stored prices hides the mismatched ones** (a live write: at the owner's word, with
  the count).
- **Any want can ask "which film?":** the want question is generalised, and a migration widens its
  database checks (a data-shape change, amending #351), granting any new column to `mcu_readonly`
  and `mcu_backup` as the agent instructions require. The question is raised when a want's shop
  years disagree.
- ***Bad Lieutenant* goes on the viewer's Needs you,** assigned by the admin (#383); its entry in
  `OWNER-ACTIONS.md` then closes.
- Batch 21's charts wait for this batch.
- Full gate and E2E; after deploy, health and readiness on the merged SHA.

### AG6 — Deals: the right disc, a fair figure, sensible pushes 🟡

MK53-01, MK53-02, MK53-04, MK53-05 (Medium), MK53-06 (Low). `observed`: 7 of 124 deal pushes named
another film or product (five same-title films told apart only by cast names, "Mastered in 4K", one
disc of a set). 94 of 318 deals rest on exactly three asks, and 105 on a scaled New price; a fifth to
a third of the checkable deals sat at or above recorded sales. Up to five pushes a day go to both
people, 121 of 124 of them upgrades, about a quarter at night. 502 stored push rows keep listing
words.

- From 25 Nov, after AA10c's read-back, once the viewer has been asked about the push plan.
  **Met 24 Nov (#396):** AA10c was read back on 22 Nov, and Mark agreed the plan; the owner's go
  for 25 Nov. The owner removes the agents' test wants before AG6 deploys, since Wanted finds will
  push at once. The dark shop is Zavvi, switched off since 20 Nov: re-check its search before
  repairing it (on 18 Nov its own site had no working search address).
- **The wrong disc is refused:** "Mastered in 4K" and "ONLY" rules; a listing that names cast absent
  from the filed film but present in a same-title film's is refused; the seven titles join the
  wrong-product tests (a CI guard).
- **A percentage only on 5+ asks or 3+ sales,** amending #129.
- **Pushes per #383:** Wanted finds and finds of 40% or more at once; upgrades as one daily summary
  at 18:00 UK time; quiet hours 22:00–07:00 by default; each person may choose Wanted-only; ranked
  across the day rather than first found.
- **The dark shop's search address is repaired** (MK53-02).
- **Expired push rows are pruned or rewritten** so none keeps listing words (a live write: at the
  owner's word, with the count).
- Full gate and E2E; after deploy, health and readiness on the merged SHA.

### AG7 — One title fold 🟢

**Shipped 17 Nov, 11:27 GMT: PR 166, merge `8a4b33751f6657e81f72183d7414f61f3289f48b` (#387); production API and web on it, `db: ok`, every readiness field `configured`.** Every criterion below is met in CI, the end-to-end job included. Not yet seen live: whether the three live titles link on the 18 Nov 08:00 run (a gap in TMDB would leave one unlinked).

CR49-03 (Medium), CT52-05 (Low). `proved`: the cinema rule and `title_key` disagree on 12 of 15
crafted pairs ("Part Two" and "Part 2", "Rocky II" and "2"); three live listings slip the cinema
prefixes (a typographic apostrophe, "Curates:", a certificate bracket).

- The cinema title rule is built on `title_key.fold`.
- The 15 pairs and the three live titles join the table, and agree.
- Guard in CI: no `unicodedata.normalize` outside `title_key.py`.
- Full gate and E2E; after deploy, health and readiness on the merged SHA.

### AG8 — The assistant, kept 🟡

**Shipped 19 Nov, 23:58 GMT: PR 171, merge `6b0320b254f0c955e6394586cda0a1978482cbfe` (#391); production API and web on it, `db: ok`, every readiness field `configured`.** Every criterion below is met in CI, the end-to-end job included. `strict` was already on every tool; the batch added the app's own type check. The paid canary was not run (not a criterion). Not seen live: a real refusal from the model, and the label on a real phone.

AI51-01 (Medium), AI51-03 and AI51-04 (Low), and UX54-06's label. Kept at the owner's word (#383).
`proved` over a scripted wire: a refusal leaves a blank or cut-off answer stored as finished, the
stored empty turn should make every later message in that chat fail, and nothing counts it; model
argument types are unchecked, so a card can show less than the write stores.

- **A refusal says so:** the existing "declined" sentence, no empty turn stored, and a usage row the
  daily check counts; the five-round give-up is logged.
- **`strict` tools:** model arguments are checked against their types, and the card prints what will
  be stored.
- **The prompt's load-bearing lines are asserted** (a structural guard, not an eval).
- **Its header icon gets a label** both people can read (UX54-06).
- Guard in CI: a refusal in three shapes.
- The model stays `claude-sonnet-5` (AI51-05 stays deferred until a deprecation notice); any switch
  comes after this batch.
- Its paid canary is not a criterion: it runs once Railway access works, at the owner's word (about
  $0.08).
- Full gate and E2E; after deploy, health and readiness on the merged SHA.

### AG9 — Security and records 🟢

**Shipped 20 Nov, 00:41 GMT: PR 172, merge `cbc43a4dde4a1aaadecf9ef5ad3bc28dabcb6e2d` (#392); production API and web on it, `db: ok`, every readiness field `configured`.** Every criterion below is met in CI, the end-to-end job included; the drill's round trip runs in CI's pytest job on a test copy. Not yet seen live: the first monthly drill with the round trip (1 Dec). The real key's second copy is still the owner's.

DS50-03 (Med-High), DS50-04 (Medium), DS50-02 (Low).

- **A wrong current PIN on PIN change counts toward the login lockout,** with its rate limit; tested.
- **The monthly drill also encrypts and decrypts with a throwaway key pair,** so the tooling is
  proved without the real key. The real key's second copy is the owner's (`OWNER-ACTIONS.md`).
- **The records that still say the repo is private are corrected** (#382).
- **Wave 1's scorecard leaves the tree** (`docs/reviews/BATCH_48_SCORECARD.md`), by an ordinary
  commit with no history rewrite (#383); the scope note and the R6 report that name it are reworded.
- Full gate and E2E; after deploy, health and readiness on the merged SHA.

### AG10 — Polish 🟢

**Shipped 20 Nov, 09:55 GMT: PR 174, merge `d33f70f45d05c4873bdf6345404ba98af76acb95` (#393); production API and web on it, `db: ok`, every readiness field `configured`.** Every criterion below is met in CI, the end-to-end job included: the three controls measured at 375 px in all three browsers, the entry script inside its budget and no other first-open script over 100 kB in all three, and Home drawn in 3.3 s on the throttled phone profile in Chromium. Not yet seen: the targets on a real phone.

UX54-04 and UX54-05 (Low).

- Settings' switches, Needs you's tabs and its "Inspect the film and copies" links are 44 px tall.
- The two large script chunks are split by route (charts, the assistant, the scanner), and the build
  holds the entry chunk under a budget. **The owner's word, 20 Nov: "Just cap it".** The split was
  already true (the scanner's decoder, the assistant, the charts and every page are their own
  chunks), so the entry chunk is capped at about today's size (757 kB, 231 kB gzipped) with nothing
  moved out of it; loading Sentry's session replay later was the choice not taken (#393).
- First open is measured on a throttled phone profile in the end-to-end suite.
- Full gate and E2E; after deploy, health and readiness on the merged SHA.

### AG11 — A want's question clears once the want is the film its answer names 🟢

**Shipped 19 Nov, 20:49 GMT: PR 169, merge `25c187080b5f0f8bc2407b9e3afdd2384a2bcb7a` (#390); production API and web on it, `db: ok`, every readiness field `configured`.** Every criterion below is met in CI, the end-to-end job included, and the live read-back holds: *Dead Man's Shoes* meets the rule (answer 1940, its want's film 1940), its row kept, its 56 no-year listings still hidden. Its first CI run failed only on a pre-existing red on `main` (the end-to-end fake's name lookups bypassed by uvloop), fixed first on its own branch (PR 170, `3bf3fca`).

The owner's word, 19 Nov ("Go, with the fix"), after seeing the plan. Not from the wave 2 review.
`observed`: a want's "which film?" question is never resolved. `context()` in
`services/assigned_reviews.py` sets `resolved = False` ("not proof its price history was
repaired"), and nothing in the app applies or closes a review. *Dead Man's Shoes* was answered 1940
on 15 Nov, its want already names the 1940 film, and still it sits on the admin's Needs you as
"Apply …'s answer · awaiting correction". Every AG5 question would do the same.

- **A want question reads `resolved` when its recorded answer is the year of the want's current
  film** (an answer is always a year or "unsure", by the table's check). A resolved question leaves
  Needs you (the endpoint already drops `resolved`) and is no longer the admin's move on the web.
- **Every other case keeps its status:** an answer that does not match stays `answered`; a changed
  record that does not match stays `changed`; an unanswered or "unsure" question never resolves.
- **The question row is kept,** never deleted or soft-deleted, so the shared-title hiding
  (`wants_asked()`) and the daily check's another-film row read it as before. A test proves a
  resolved question still hides listings that name no year.
- **A decision records it** (#390 if free), naming what it amends, why it is safe now (since AG5,
  `rejudge_stored` judges every stored listing by the want's current film at each shop run), and
  that an answer still records judgement only.
- **The resolved label reads true when nothing needed changing** (*Dead Man's Shoes* needed none).
- Tests: API, the rule both ways, "unsure", and the hiding; web, the new label and the admin's move.
- No migration, no stored flag, no live write; any of those needed is a stop for the owner.
- After deploy: *Dead Man's Shoes* proved to meet the rule from live data, read-only, and its
  `OWNER-ACTIONS.md` item struck; the *Bad Lieutenant* item says what each answer does (2009 clears
  itself; 1992 cannot be applied yet: do not re-identify the film or remove the want, tell an
  agent). A "change a want's film" control is not part of AG11; it waits for the owner's word.
- Full gate and E2E; after deploy, health and readiness on the merged SHA.

## Group AH — Mark's 24 Nov answers, drafted 24 Nov

**Drafted 24 Nov from Mark's answers to Craig's message (#396).** AH1 at the owner's yes ("yes to
all 3"). It changes who may write, so it starts at the owner's go after its brief, as the owner
asks of any change to auth. AH2 exists only if Mark wants Shetland Series 5 kept separate.
Criteria authored 24 Nov, so `DECISIONS.md` #54 does not apply. AH1 shares no files with AG6 but
does share the checkout: the two never run at once.

| Batch | Covers | Size | Claude Code | Codex |
|---|---|---|---|---|
| ~~AH1~~ | ~~Mark adds to Wanted~~ | ~~🟡 ~½ day~~ | ~~Opus 5.5 `high`~~ | **shipped** 24 Nov: PR 177, merge `b9b85d8cd93ecd0595d9a1c5080590a614aa2295` |
| ~~AH1 follow-up~~ | ~~Either person changes and removes any want~~ | ~~🟢 ~¼ day~~ | ~~Opus 5.5 `high`~~ | **shipped** 24 Nov: PR 178, merge `8970c667aaff0faf8a6908c4df1664cc1bd1a598` |
| ~~AH2~~ | ~~The admin closes a question~~ | ~~🟡 ~½ day~~ | ~~Opus 5.5 `high`~~ | **shipped** 27 Nov: PR 181, merge `e6275c085fca49381dea802596d428014392e790` |
| ~~AH3~~ | ~~The identify search shows the film a copy is already on~~ | ~~🟢 ~¼ day~~ | ~~Sonnet 5.5 `high`~~ | **shipped** 26 Nov: PR 179, merge `12c63077401dd462782826b6daae52c90230719e` |

*Why those settings.* AH1 opens a write path to a role that never had one: Deep, as for any
change touching auth. AH2 changes when a person's question leaves Needs you.

### ~~AH1 — Mark adds to Wanted~~ 🟡 **shipped 24 Nov (`b9b85d8`, [PR 177](https://github.com/CraigR973/mcu-app/pull/177), #397)**

**Shipped 24 Nov: PR 177, merge `b9b85d8cd93ecd0595d9a1c5080590a614aa2295` (#397); production API
and web on it, `db: ok`, every readiness field `configured`.** Every criterion below is met in CI,
the end-to-end job included, whose three skips are the README's three. The PR's first end-to-end
run failed AA9 in all three browsers: it still expected Mark's old assistant line, which AH1
replaced, so that expectation changed with the owner's decision and #397 names it. The owned
film's page has no Want control, so "a film's page" is met by the outside-film page (#397).
Locally: ruff, mypy, the API suite against a throwaway Postgres (3,065 passed; 9 local-only skips),
shared 213 and web 1,040 tests, web lint, typecheck and build; the end-to-end suite in CI only.
Not seen: either phone.

`observed` (24 Nov, #396): Mark asked how to add to the wanted list. He cannot: `POST`, `PUT` and
`DELETE /api/v1/wanted` take `AdminUser` (Batch 18), the assistant's `add_to_wanted` is in
`ADMIN_ONLY`, and the web app hides Add from him, except on the outside-film page, whose Want
button he sees and which fails.

- **Mark can add a want** from the Wanted page, a set's missing films, a film's page and the
  outside-film page, and through the assistant (`add_to_wanted` leaves `ADMIN_ONLY`; its Yes/No
  card is unchanged). Each add records him as `added_by` and is audited to him.
- **He edits and removes the wants he added; only the admin edits or removes another person's.**
  A refusal says whose want it is. The Wanted page says who added each want.
- **The list stays one shared list.** Alerts and pushes for any want reach both people, as now;
  AG6 gives each person a Wanted-only choice.
- **The words that say Wanted is Craig's are reworded:** the empty state, onboarding, the
  assistant page's opening line, and the comment on `WantFilm`.
- **No other door opens:** a test walks every route that takes `AdminUser` and fails if a viewer
  gets past any but the three opened here (a CI guard).
- **The test expectations that a viewer is refused on these three routes change** with the
  owner's decision; each is named in the batch's decision entry, never changed quietly.
- No migration (`wanted_list.added_by` exists) and no live write.
- Tests: the API for both roles (add; edit own; edit another's, refused; remove own; remove
  another's, refused), the assistant's tool for a viewer, and the web gates for both roles. E2E: a
  viewer adds a want and removes it, and cannot remove the admin's.
- Full gate and E2E; after deploy, health and readiness on the merged SHA.

### ~~AH1 follow-up — either person changes and removes any want~~ 🟢 **shipped 24 Nov (`8970c66`, [PR 178](https://github.com/CraigR973/mcu-app/pull/178), #398)**

**The owner's word, 24 Nov evening: "Mark should also be able to change or remove mine."** It
replaces AH1's second criterion (a viewer changes only his own wants; #398 amends #397).
`PUT` and `DELETE /api/v1/wanted/{id}` take any signed-in person, whoever added the want, and the
Wanted page gives both people every want's controls. Who added a want stays on its card; every
change is audited to whoever made it; a removed want goes to the Trash, whose restore stays the
admin's. The four test expectations that changed are named in #398; the admin-route guard is
unchanged. CI's seven jobs green on PR 178, end-to-end included (the README's three skips), where
the AH1 case now has Mark remove Craig's want and reads the audit naming him. Locally: ruff, mypy,
the API suite against a throwaway Postgres (3,066 passed; 9 local-only skips), shared 213 and web
1,040 tests, web lint, typecheck and build. Production API and web on `8970c66`, `db: ok`.

### ~~AH2 — The admin closes a question~~ 🟡 **shipped 27 Nov (`e6275c0`, [PR 181](https://github.com/CraigR973/mcu-app/pull/181), #401)**

**Shipped 27 Nov, 14:43 GMT: PR 181, merge `e6275c085fca49381dea802596d428014392e790`; production API and web on it, `db: ok`,
every readiness field `configured`; migration 083 ran at deploy, and both roles read the two new
columns (`has_column_privilege`).** Every criterion below is met in CI, the end-to-end job
included (AD1's new close-and-reopen step; the README's three skips), except the move of the two
questions closed by hand on 25 Nov, which waits for the owner's word with its count (2 rows).
Locally on the code merged with AH3: ruff, mypy, migration up, down and up, the API suite against
a throwaway Postgres (3,096 passed; 9 local-only skips), shared 214 and web 1,052 tests, web lint,
typecheck and build. Not seen: either phone. Built at the owner's go after its brief ("After AG6 is
built"). **At the owner's yes, 25 Nov (#400); it changes a table's shape, so it starts at the
owner's go after its brief, and after AG6.** `observed` (25 Nov): two questions stayed on both people's Needs
you with nothing in the app to clear them. *Shetland - Series 5* was answered "keep separate", and
`context()` in `services/assigned_reviews.py` resolves it only when the copy's film holds the
Shetland series. *Dead Man's Shoes*' want was removed with the agents' test wants, so its question
read "changed" for good. Both were closed at the owner's word by a guarded, audited database
change (12:07 UTC, 25 Nov, #400), which reused `deleted_at`. This replaces the conditional AH2 of
24 Nov.

- **A question gets a closed state of its own:** `closed_at_utc` and `closed_by` on
  `assigned_reviews`, an additive migration granted to the read-only and backup roles. Closing is
  not deleting: a closed want question still hides its other film's listings (`wants_asked`).
- **The admin closes any question that is answered or whose record changed,** from Needs you and
  from the question's page. It leaves both people's Needs you at once and is audited.
- **A closed question says so on its page** ("Closed by Craig · 25 Nov"), and the admin can
  reopen it.
- **The two questions closed by hand on 25 Nov move to the closed state** (2 rows), at the owner's
  word with the count.
- Tests: the API (close, reopen, a viewer refused, the audit, a closed want question still hiding
  listings), the web (the Close control for the admin alone, the closed label), and the
  migration's grants. E2E: the admin closes a question, and both Needs yous empty.
- Full gate and E2E; after deploy, health and readiness on the merged SHA.

### ~~AH3 — The identify search shows the film a copy is already on~~ 🟢 **shipped 26 Nov (`12c6307`, [PR 179](https://github.com/CraigR973/mcu-app/pull/179), #400)**

**Shipped 26 Nov, 15:50 GMT: PR 179, merge `12c63077401dd462782826b6daae52c90230719e`; production
API and web on it, `db: ok`, every readiness field `configured`.** Every criterion below is met in
CI, the end-to-end job included, whose three skips are the README's three. Built in a separate
worktree while AG6 held the main checkout, then brought up to date with `main` twice by merge
(AG6, then its live step's docs), never by rebase, so nothing was force-pushed. Locally on the
merged code: ruff, mypy, the API suite against a throwaway Postgres (3,088 passed; 9 local-only
skips), shared 214 and web 1,048 tests, web lint, typecheck and build. Not seen: either phone.

**At the owner's yes, 25 Nov (#400).** `observed` (25 Nov): searching for the 1967 *Quatermass and
the Pit*, the film its new Blu-ray was already on, found nothing. The doubt card on Identify films
and "Move only this copy" both leave out the film the copy is already on, then say "No other films
found", so the right film looked missing.

- **When a search finds the film the copy is already on, it is shown apart** as "Already matched to
  this film", never as a move or a correction.
- **From a doubt** (Identify films' card, or "Move only this copy" in a film page's doubt) that row
  offers "It's right", which keeps the identification as the doubt's own button does.
- **From a copy card, with no doubt,** the row says the copy is already on that film, with nothing
  to press.
- **Other films and series are offered as before;** "No other films found" shows only when the
  search found neither another film nor the one it is on.
- Tests: the web, both panels, with and without a doubt. No API change.
- Full gate and E2E; after deploy, health and readiness on the merged SHA.

## Group AI — the 11 Dec pickups, drafted 11 Dec

**Drafted 11 Dec from a read-only investigation (#406); the owner answered "Yes, all six".** They
run one at a time, each closing out automatically after a green gate. AI1 and AI3 lead to live
writes: AI1's at the first 02:00 `cron-specs` run after its merge (its `redecide_queue` step looks
again at the queue with the matcher as it is), AI3's by a seeding script after a backup run.
Criteria authored 11 Dec, so `DECISIONS.md` #54 does not apply.

| Batch | Covers | Size | Claude Code | Codex |
|---|---|---|---|---|
| ~~AI1~~ | ~~Disc specs: settle by rule, search again, "No UK page"~~ | ~~🟡 ~1 day~~ | ~~Opus 5.5 `high`~~ | **shipped** 11 Dec: PR 187, merge `058ed087ab5f29009d09549ac77d932da9f14eae` |
| ~~AI2~~ | ~~Disc specs: the queue by shelf~~ | ~~🟢 ~½ day~~ | ~~Sonnet 5.5 `high`~~ | **shipped** 11 Dec: PR 188, merge `01ec399fbf85326cefe37a047ed3b6a4c0e39a11` |
| ~~AI3~~ | ~~The doubtful diary as one-tap questions~~ | ~~🟡 ~1 day~~ | ~~Opus 5.5 `high`~~ | **shipped** 12 Dec: PR 190, merge `2d2a9a8389736cd4bce3032201a24ac276c99e47` |
| ~~AI4~~ | ~~Add a disc, rebuilt from the mock-up~~ | ~~🟡 ~1 day~~ | ~~Opus 5.5 `high`~~ | **shipped** 12 Dec: PR 191, merge `59824aa7e7f6962ee252db209d3cab8c3c0ad994` |
| ~~AI5~~ | ~~The plain diary questions settled by rule~~ | ~~🟢 ~½ day~~ | ~~Opus 5.5 `high`~~ | **shipped** 12 Dec: PR 192, merge `579cea3ee987bc779cf3fb3c6f024c8397836baf` |

*Why those settings.* AI1 and AI3 write live data, where a wrong answer looks right. AI4 touches
the offline queue and the duplicate prompts, which fail quietly. AI2 is screen work over routes
that already exist.

### AI1 — disc specs: settle by rule, search again, "No UK page" 🟡

- **The matcher applies R1–R5 and N1 (#406)** after dropping a page released after the copy
  entered the catalogue and a page the year check has already rejected. Each rule has a unit
  test on made-up titles.
- **A read-only dry run over today's queue settles exactly the 99** and nothing else; its list
  goes in the PR.
- **A rule pick stays `how = auto`,** so the year check after the fetch still runs. A bounced pick
  whose page is not named for the film raises no Identify doubt (test).
- **A box-set disc takes the page's specs, never its edition** (test).
- **No-match discs get one more search with a better query:** the quoted title and year, and the
  film's UK title from TMDB where it differs. A disc still without a UK page is skipped with the
  note "No UK page on Blu-ray.com", except the three format-check discs, which get a note saying
  their format may be wrong.
- **The extra searches stay inside the nightly budget** (150), so about 160 take two nights.
- **Live:** the first 02:00 run after the merge applies it. The next morning an agent reads the
  queue back through the read-only role and reports the counts.

**Shipped 11 Dec (`058ed08`, PR 187); CI green, e2e included.** Met as written except two, both
on the safe side and recorded in #406: the dry run settles **97, not 99**, every one among the 99
(the film with no year, and Batman (1989) on 4K, whose search also found *The Batman*, stay with a
person); and **the harder search waits for TMDB**, which `cron-specs` lacks on Railway, so it runs
from the Disc specs page's button until the owner gives the job the token (`OWNER-ACTIONS.md`).
All four discs whose only UK page is in the other format get the format note, not three. Still
open: the morning read-back of the first 02:00 run.

### AI2 — disc specs: the queue by shelf 🟢

- **Discs are listed in shelf order,** with a heading and count per shelf, then by title.
- **Each offered page shows its edition** (or "Standard"), label, release date and format, with a
  link.
- **One tap accepts a page;** "No UK page" skips the disc with that note; the paste box stays.
- **A shelf's bulk tap** takes the standard release for every disc on it whose only alternative is
  packaging (SteelBook and the like), after listing them.
- **Added while building (#406): the "No UK page" list,** below the queue, where any disc marked
  so (by a person or by the second search) can be put back on its shelf with **Look again**. The
  plan told the owner a skipped disc could be put back, and no route did it.
- Tests: API order and shape, the web card, and an end-to-end case accepting one disc.
  As built: end-to-end also covers the shelf's tap, "No UK page" and Look again.

**Shipped 11 Dec (`01ec399`, PR 188); CI green, e2e included (both cases in all three browsers).**
Met as written, plus the No UK page list above. It costs the entry chunk 901 bytes raw (#406).

### AI3 — the doubtful diary as one-tap questions 🟡

- **A migration adds the kinds `diary_entry` and `diary_correction`** with their answer check;
  downgrade reverses it. No new table, so no role grants.
- **A seeding script plans** (counts and a hash), then applies after a backup run, at the counts
  the owner approved: Craig 72, Mark 10, each person only their own. A different count stops it.
- **A tap writes the watch** with its viewing id, date, rating and rewatch flag, or moves the
  corrected one. A second tap or an offline replay writes nothing twice; "None of these" writes
  nothing. Each answer is audited to its person.
- **Seeding sends no push:** the questions wait in Needs you.
- Tests: each kind, idempotency, a wrong person, a choice that was not offered, the web card, and
  an end-to-end case of Mark answering one.

**Shipped 12 Dec (`2d2a9a8`, PR 190); CI green, e2e included (all three browsers).** Met as written,
but the questions are not yet live: applying waits for a backup run and the owner's word, as the
plan put it. The read-only plan finds the approved counts. Added beyond the criteria (#406): each
person reads only their own diary questions, the admin's inspection included, and none can be
reassigned. It costs the entry chunk 70 bytes raw.

**Live 12 Dec, 10:59 GMT, at the owner's word ("Go"):** 82 asked after backup run 48965859614,
read back as Craig 72 and Mark 10, none answered.

### AI4 — Add a disc, rebuilt from the mock-up 🟡

- **One screen:** at 375 × 812, in light and dark, once a film is picked, the format, section,
  shelf and Add button all show without scrolling, with "More details" folded.
- **No jumps:** the shelf row holds its place, so choosing a section moves nothing below it.
- **Format hint:** the format is pre-ticked when the shop listings agree. The barcode answer carries
  it as a new optional field, with its zod schema.
- **After Add:** the page stays. It shows what was added, with "Open film", and the next scan is one
  tap away with format and place kept. Offline, it says the disc is queued.
- **Words:** adding by title is the last search result. "CONFIRMATION REQUIRED" and "eBay + TMDB"
  are gone.
- **#356 holds:** Add works with no format and says what is missing; the duplicate and upgrade
  prompts are unchanged; a film's own "Add a copy" keeps barcode capture.
- **End-to-end:** the 6 files that drive this screen pass in all three browsers. Their expectations
  change with the owner's approval, and the decision entry names each one.
- **Entry chunk:** measured before and after, inside the budget (#393).

**Shipped 12 Dec (`59824aa`, PR 191); CI green, e2e included (all three browsers).** Met as
written. Five existing end-to-end files changed their expectations, each named in #406;
`screens.spec.ts`'s "Add a disc" is the box set's own dialog, which AI4 leaves alone, and the
new `ai4.spec.ts` is the sixth. A browser check at 375 × 812 in light and dark, adding by
barcode, by search and by hand on a throwaway database, found three small things, fixed before
the merge: ticking a format nudged the sections 16 px, a long title cut "by its title" off the
last result, and the card ran the year into the title. The entry chunk grew 34 bytes raw.

### AI5 — the plain diary questions settled by rule 🟢

Added 12 Dec, after the 82 diary questions went live: the owner asked why the obvious ones were
not solved, and answered "Go for 1–3" to settling them by rule, Mark's too, at exact counts
(#407).

- **Five rules, tried in order, and a guard** (`src/services/diary_rules.py`): only match, famous
  one, found afresh, longer title, a year out. Each, the guard and each case left to a person has
  a unit test on made-up films; the diaries never enter git (#161).
- **A read-only plan over the open questions settles exactly Craig 69 and Mark 10, and asks
  Craig 3 again with the series first,** question by question as the 12 Dec dry run decided.
- **A settled question is answered as its person's tap answers it,** by the same code: the
  watch recorded with its viewing id, date, rating and rewatch flag, or the corrected watch
  moved. A film it did not offer is offered first, then answered. Each is audited to the owner
  with its rule and his word. No push.
- **Applying writes nothing unless** the plan's hash is the one given, its counts are the
  approved ones, and every question is still open and as the plan read it; a tap's own check
  refusing any one rolls back all (tests; the rollback's has a mutation check).
- **Live:** after the merge, a backup run with its drill, the plan through the read-only role,
  the apply, and a read-back through the read-only role.

**Shipped 12 Dec (`579cea3`, PR 192); CI green, e2e included (all three browsers, the three
known skips).** Met as written. The first full local run failed the house rule that only
`title_key` folds Unicode (`test_only_title_key_normalises_unicode`): the rules had a fold of
their own. They now read titles at its words level (#280), and the live plan, re-run read-only,
made the same 82 decisions. **Live 12 Dec, 12:29–12:31 GMT:** backup run 48973685593 first, its
drill restoring revision 084, 70 tables and 174,348 rows, every table matching; then the plan,
read-only, exactly Craig 69 and Mark 10 settled and Craig 3 asked again (hash `f257840d…`), and
the apply, in one transaction. Read back through the read-only role: 79 answered at revision 2,
Craig's 3 open at revision 2 with the series first, 75 watches recorded with their viewing ids,
the 4 corrections' watches on their new films, and 82 audit rows, all to the owner.
Criteria authored 12 Dec, so `DECISIONS.md` #54 does not apply.

## Group AJ — adding people, drafted 14 Dec

**Drafted 14 Dec from a read-only look at the code (#411). The owner answered its three choices
the same day, the second with one change: members start movie nights and cinema trips, not only
join them. AJ4 is in at the owner's word, also 14 Dec, for those who use Letterboxd; nothing new
is built for those who don't (#412, #413). The go for the run is separate and not yet given.**
New people share the one collection as full accounts, never guests (#335). The batches run one
at a time, each closing out automatically after a green gate (#24). Criteria authored 14 Dec, so
`DECISIONS.md` #54 does not apply.

**The rooms before the door.** AJ1 settles what a member may do, AJ2 what a member sees and is
sent, and AJ3 builds the way in, so a person can be added only once everything behind it is
ready. AJ4 then lets a new person who uses Letterboxd bring their history. No member exists
until the owner adds one, after AJ4.

| Batch | Covers | Size | Claude Code | Codex |
|---|---|---|---|---|
| ~~AJ1~~ | ~~Roles and rights: the member role, a named gate on every write, Mark's jobs by a stored setting~~ | ~~🔴 ~2 days~~ | ~~Opus 5.5 `xhigh`~~ | **shipped** 15 Dec: PR 196, merge `75b6f3c7c758be2a0b1a3d0b787632c24df09ac4` |
| ~~AJ2~~ | ~~What a member sees and is sent: no money, pushes to the right people, words for more than two~~ | ~~🟡 ~1.5 days~~ | ~~Opus 5.5 `high`~~ | **shipped** 15 Dec: PR 197, merge `0ffdb71b7dad8dea595d9c124a0fe701ef69a637` |
| ~~AJ3~~ | ~~People in the app: the People screen and one-time setup links~~ | ~~🔴 ~2 days~~ | ~~Opus 5.5 `xhigh`~~ | **shipped** 15 Dec: PR 198, merge `abe3b5ee93464ec71bd450db36080ad4deced301` |
| ~~AJ4~~ | ~~A new person's Letterboxd history, for those who use it, imported in the app~~ | ~~🟡 ~1 day~~ | ~~Opus 5.5 `high`~~ | **shipped** 15 Dec: PR 199, merge `0fccf2499ead1290f01d5598f2c40f21b5ff030b` |

*Why those settings.* AJ1 changes who may make every write call, and adds a value to a Postgres
enum, which cannot be taken out again while a row uses it. AJ3 adds a credential and an
unauthenticated route: the app's new way in. AJ2 decides who sees money and who is sent what,
where a wrong answer is quiet. AJ4 writes a person's own diary through AI3's and AI5's code.

**Time:** about 10–16 hours of running time over three or four sittings, about 2½ of them waiting
for CI and the deploy check. Batches of this size took 1–4½ hours each in Group AI, CI included.

**The owner's steps** (`OWNER-ACTIONS.md`, Group AJ): the go; a word with Mark before anyone is
added, as it is Mark's collection; after AJ4, the first person added from the owner's phone and
their PIN set on theirs.

### AJ1 — roles and rights 🔴

- **A migration adds `member` to `user_role` and `profiles.keeps_shelves`** (false by default,
  set true once for Mark's verified id), with a check that no member keeps the shelves. The new
  enum value is committed before anything names it. The downgrade refuses while any member
  exists, rather than promote one. The new column is granted to `mcu_readonly` and `mcu_backup`,
  guarded, as `profiles` is granted column by column.
- **Three named gates:** admin only; full access (the admin, and Mark's role, `viewer`); anyone
  signed in. **Every write route names one.** A test walks the app's routes and fails on a write
  route that names none; the four that need no sign-in (login, refresh, logout, eBay's deletion
  notice) are listed with their reasons.
- **Members keep 39 of the 67 write calls open to anyone today:** their own PIN and setup
  wizard, the assistant's chats, their own diary questions, Tell Craig, their calendar feed,
  every cinema trip and movie night call (start, join, reply, move, keep, invite, cancel, end,
  send, suggest, vote, log), Feeling lucky, their devices and notification settings, their
  photo, their own smart collections, their Letterboxd name and sync, their watch log, and
  asking to borrow a disc for themselves. **The other 28 become full access:** adding, editing,
  moving and binning discs, barcode lookups, wants, identity changes, completion exclusions,
  lending, returns and hand-overs, eBay, and the assistant's limits. A refusal is a 403 with a
  plain sentence.
- **The assistant keeps to the same rights:** a member's tool list has no `add_to_wanted`, and
  running it as a member is refused (test), since a tool list is a hint, not a boundary.
- **Mark's hard-coded id goes.** The people who keep the shelves are the admins and anyone with
  `keeps_shelves`. A disc added by someone who is not an admin pushes the admins (as now: Mark
  adds, Craig is told). Want questions go to a non-admin who keeps the shelves (Mark), else the
  admin; assigning or reassigning a question to a member is refused, except their own diary
  questions. A test fails if the id appears outside that migration and the test fixtures.
- **The web shows a member only what they can do:** no Add a disc (navigation, shortcuts,
  command palette), copy editor, Move discs, binning, want edits, lending, completion
  exclusions or identity actions; a page a member cannot use goes to Unauthorised. The setup
  wizard's words fit a member. `userRoleSchema` gains `member` in this batch, before any member
  exists.
- **Mark's rights do not change,** route by route (a test lists them), and Mark's browser flows
  pass as before.
- **End-to-end:** the suite seeds a third person, a member, with a PIN. In all three browsers the
  member starts a movie night and proposes a cinema trip, sees no Add a disc, and a direct call
  to edit a disc is refused.
- **Live:** after the merge, read back through the read-only role: `user_role` has `member`,
  Mark alone has `keeps_shelves`, and no profile is a member.

### AJ2 — what a member sees and is sent 🟡

- **A member sees no money:** what was paid, what anything is worth, a want's price limit, deals,
  prices and price history, "What is it worth?", and no eBay or exports. A test plants a
  sentinel price, value, limit and deal, walks every read route a member may call, and fails if
  any appears; a read route missing from its map fails it too, so a new route is considered.
  The assistant's read tools leave money out for a member (test).
- **Pushes go to the people they concern:** a request to borrow → the people who keep the
  shelves, never the asker; an overdue loan → those people and the borrower; price drops, sale
  seasons and release reminders (discs about to go on sale) → full access only; a disc added →
  the admins (AJ1). A member's notification settings show only what they can be sent. Each rule
  has a three-person test.
- **Movie night's Send tonight asks whom to send it to:** a list of people, nobody ticked, sent
  only to those ticked. It sent to everyone, which with two people was the other one.
- **Words for more than two:** "the other person", "both of you", "a two-person movie night",
  the lend button's "The other person gets a notification" and the privacy page's "The other
  person using it" are reworded; nothing on screen assumes exactly two people.
- **End-to-end, three people:** the member asks to borrow a disc; Craig and Mark are told, and
  the member hears nothing of others' requests; the member's settings have no deals or sales
  switches; a night sent to one ticked person reaches only them.

### AJ3 — people in the app 🔴

- **A People screen in the admin tools** lists everyone with role, state (active, paused,
  waiting for setup) and last sign-in. The admin can add a person (a display name; member or
  full access), change member ↔ full access, switch "keeps the shelves" for full access, pause
  and resume, reset a PIN, and set a member's assistant limits within the house maximum. It
  never creates, changes or pauses an admin, and never acts on the signed-in admin. Display
  names stay unique however they are written. Every change is audited.
- **A one-time setup link,** the house standard's single-use activation link: 256 random bits,
  stored only as a SHA-256 digest, used once, expiring after 48 hours, one live link per person
  (a new one revokes the last). It is shown once, with the phone's share sheet and Copy, and
  never again. The token travels in the URL's fragment (`/setup#…`), so it reaches no server
  log, Vercel's included.
- **Using it:** the page names whose account it is, takes a PIN under the existing rules (4–8
  digits, the weak list), signs the person in and opens the setup wizard. A wrong, used,
  expired or revoked link gets one refusal that does not say which. Attempts carry the durable
  limiter by address.
- **Pause** signs the person out at their next request and sends them nothing; **resume** lets
  their PIN work again; **reset** clears the PIN and signs them out everywhere, after a confirm,
  and issues a link.
- **The link table is a credential:** granted to neither role, listed in `CREDENTIAL_TABLES`, and
  proved withheld from the catalogue (`has_table_privilege`). The backup stops if a role can
  read it.
- **Restore runbook:** after a restore, the admin's PIN by `set_pin`, everyone else's by a setup
  link. `set_pin` stays as the fallback.
- **End-to-end, in all three browsers:** Craig adds "Alex" as a member; a second browser opens
  the link, sets a PIN and lands in the setup wizard; Alex starts a movie night and sees no Add a
  disc; the link's second use is refused; Craig pauses Alex, and Alex's next request signs them
  out.

### AJ4 — a new person's Letterboxd history, for those who use it 🟡

Not everyone uses Letterboxd; those who do bring their history in through it, and nothing new is
built for those who don't (the owner, 14 Dec, #412, #413). Letterboxd's feed holds a person's
last 50 diary entries, so the weekly sync never reaches a new person's earlier history; today
that needs an agent to run `import_watch_history`. All 2,397 watches in the app on 14 Dec came
from Letterboxd; none was logged in the app.

- **The setup wizard asks whether the person uses Letterboxd, skippable like the alerts step.**
  Yes takes their username, so the weekly sync keeps them current, and offers the export upload
  below; no moves on. Settings → Watch history offers both later. A person who says no is never
  synced, and nothing asks again.
- **Settings → Watch history takes the person's Letterboxd export** (the ZIP, or its
  `diary.csv`), shows the plan (entries, plain, doubtful), and imports at the person's tap: their
  own diary only.
- **Plain lines are written by the importer as the script writes them; doubtful ones become
  that person's diary questions (AI3), after AI5's rules settle what they can.** A second upload,
  or a viewing the weekly sync already wrote, is not written twice.
- **The export reaches neither git nor a log (#161),** and is not kept after the import.
- **Logging is otherwise untouched (#413).** A film page's Log a watch stays as it is; an
  outside film's page gains none, and the assistant's `log_watch` still refuses a film the
  catalogue lacks.
- **End-to-end:** a member who uses Letterboxd gives their username in the wizard, imports a
  small made-up export, sees the plan, imports, and finds one doubtful line in Needs you; a
  member who does not skips the step and is never synced.

## Group AK — the delta review's fixes, drafted 15 Dec

**Drafted 15 Dec from the monthly delta review (`docs/reviews/2026-12-15-delta-review.md`, PR 200).
The owner answered its four choices the same day: "Yes to all four" (#418).** AK1 is D55-01 with
wave 2's open model question (AI51-05); AK2 is D55-02. The batches run one at a time, each closing
out automatically after a green gate (#24). Criteria authored 15 Dec, so `DECISIONS.md` #54 does
not apply.

**Not batches.** D55-03 is the owner's: a fresh Letterboxd export uploaded once, before the first
person is added (`OWNER-ACTIONS.md`, Group AK). D55-04 is deferred until an import's audit row shows
more than 1,000 films added. The paid canary runs once inside AK1, on its branch, so it proves the
model AK1 settles. Wave 3, the full review, runs in early January, once the first member has had a
fortnight; paid cap $0.50.

| Batch | Covers | Size | Claude Code | Codex |
|---|---|---|---|---|
| ~~AK1~~ | ~~The assistant's key and model, checked every morning; the model settled~~ | ~~🟡 ~3 hours~~ | ~~Opus 5.5 `high`~~ | **shipped** 15 Dec: PR 201, merge `9ca136b42f86a5de8cbc74dec335060c13f08a2e` |
| ~~AK2~~ | ~~Member wording: five lines worded by access, and a guard~~ | ~~🟢 ~2 hours~~ | ~~Opus 5.5 `medium`~~ | **shipped** 15 Dec: PR 202, merge `414e50be730c1cbaaf39f3180281d8c51fdbe32c` |

*Why those settings.* AK1 adds the first daily check that calls an outside service, and may move the
assistant to a newer model, where a wrong request shape fails quietly for the next person to ask.
AK2 changes words only, but on the screens a member sees first, beside an entry chunk with under
1 kB left.

**Time:** about 4–5 hours of running time in one sitting, about an hour of it waiting for CI and the
deploy check.

### ~~AK1 — the assistant's key and model, checked every morning~~ 🟡 **shipped 15 Dec (`9ca136b`, [PR 201](https://github.com/CraigR973/mcu-app/pull/201), #419)**

Every criterion below is met: the check names a refused key, a refused model and a retired one, and
never sends a message; the model stays `claude-sonnet-5` (#419: Sonnet 5.5 is its own batch, on a
deprecation notice or the owner's word); the canary passed 5 of 5 for $0.0812, after a fix to its
setup. Full gate and E2E green in CI. Not seen live yet: the first 08:00 check with it (16 Dec).

D55-01 (Medium) and AI51-05. Nothing checks the assistant between uses: on 7 Dec a rejected key was
found by a person asking. The assistant answered 25 calls from 10 Sep to 11 Dec, all on
`claude-sonnet-5`, the code's default (production sets no model of its own).

- **The 08:00 check asks Anthropic about the configured model** (the Models API: free, no tokens).
  A refused key, a key without access, or a model Anthropic no longer serves becomes a Needs
  attention row and one push, like every other check. Anthropic not answering is said as such, not
  as a dead key. Skipped when the assistant is not configured: the readiness check already says so.
- **The model is settled.** Claude Sonnet 5 is still served, with no retirement date; Claude Sonnet
  5.5 is its successor at the same prices, cache reads half. Move to it if the canary passes on it
  before the merge, with the app's price table corrected; otherwise stay, and say why.
- **The canary runs once, on the branch, at the owner's word (given 15 Dec):** five asks, about
  $0.08, against a throwaway database.
- Tests: each outcome over a faked Anthropic; the check never sends a message.
- Full gate and E2E; after deploy, health and readiness on the merged SHA.

### ~~AK2 — member wording~~ 🟢 **shipped 15 Dec (`414e50b`, [PR 202](https://github.com/CraigR973/mcu-app/pull/202), #420)**

Every criterion below is met: the five lines, and a sixth of the same kind (Home's notice for a
phone getting nothing), read by access; each changed screen's test covers both levels; the
member walk (`apps/e2e/specs/ak2.spec.ts`) fails on any of seven full-access phrases; the entry
chunk is unchanged. Full gate and E2E green in CI. **Group AK is done.**

D55-02 (Low). Five lines offer a member what a member cannot do, seen on 15 Dec at 375 × 812.

- **Each line worded by access:** the setup wizard's alerts step (a member is sent no money
  pushes); Home's "titles you own"; the assistant's opening (a member adds nothing to Wanted);
  Wanted's empty state; Loans' empty state ("Ask to borrow", not "Lend or borrow").
- **Guard:** the end-to-end member walk fails on a screen that offers a member an action outside a
  member's gates (a short list of full-access phrases).
- Each changed component's test covers both access levels.
- The entry chunk stays inside its budget (under 1 kB left on 15 Dec); raising it is the owner's
  call, not a fix.
- Full gate and E2E.

## Group AL — the movie night flow, drafted 19 Dec

**Drafted 19 Dec from a UX review of movie night and cinema trips, as the person who starts one and
as the person invited (`docs/reviews/movie-night-journey-review-2026-12-19.md`, with its tap-through
mock-up). The owner said "Build all five" the same day, to a question that named the three rule
changes (#422).** The batches run one at a time, in this order, each closing out automatically after
a green gate (#24). Criteria authored 19 Dec, so `DECISIONS.md` #54 does not apply. The mock-up is
the design; where it and a criterion differ, the criterion wins.

| Batch | Covers | Size | Claude Code | Codex |
|---|---|---|---|---|
| ~~AL1~~ | ~~Trip times: one day, evening and cinema picker; the guest's reply first~~ | ~~🟢 ~1½ hours~~ | ~~Opus 5.5 `high`~~ | **shipped** 19 Dec: PR 203, merge `4eb8f8b3aa0d4c467935f8ac9ba6bf40390c03b7` |
| ~~AL2~~ | ~~Films first: the night and the match, one way to add a film, an idea is a pick~~ | ~~🟡 ~2 hours~~ | ~~Opus 5.5 `high`~~ | **shipped** 19 Dec: PR 205, merge `91b3a3c86b808e77a8bc6bfe04f5c4f14a54af68` |
| ~~AL3~~ | ~~Honest asking: told, held or not told; invitations on Home~~ **shipped** 20 Dec: PR 206, merge `9aba7fb5aec45c29a96448319ee47c13ee35289b` | 🟡 ~2 hours | Opus 5.5 `high` | - |
| ~~AL4~~ | ~~Who's in: can't make it, I'm done, the film settled on (**migration, additive**)~~ **shipped** 20 Dec: PR 207, merge `f7807789eb8171d911e9befce3ba6429de11d5b9` | 🔴 ~3 hours | Opus 5.5 `high` | - |
| ~~AL5~~ | ~~Before and after: the tab, starting from a film, "Did you watch it?", planned nights~~ **shipped** 20 Dec: PR 208, merge `b99f97d66ae0ee85fe738ee52d9eb0a1b1a56206` | 🟡 ~2½ hours | Opus 5.5 `high` | - |

*Why those settings.* AL4 changes what a match is, under concurrent picks, and adds columns to live
tables. AL2 and AL3 change what a push and a pick mean. AL1 and AL5 are mostly screens.

**Time:** about 11 hours of running time, about an hour of each batch waiting for CI and the deploy
check, going by the last five batches.

**For every batch.** Full gate and E2E. The wording tests (`movie-night.spec.ts`, `ae10.spec.ts`,
`ac5.spec.ts`, the two page tests, `NeedsYouRow.test.tsx`, `test_movie_night*.py`) change with the
words the owner approved, never to reach green. The entry chunk stays inside its budget (under 400
bytes left on 19 Dec), so a new sheet or screen loads on demand. Each screen is looked at at
390 × 844 before its batch closes.

### ~~AL1 — trip times~~ 🟢 **shipped 19 Dec (`4eb8f8b`, [PR 203](https://github.com/CraigR973/mcu-app/pull/203), #423)**

Finding 4, and the first of the smaller ones. Screens, and the invitation push's one question.

- **One picker** for proposing, suggesting another time and moving: a day, then Evening (from 17:00,
  the cinema's own time) or All day, each with its count, then the times by cinema. It opens on the
  day picked on the film's page, or on the trip's own day. A day with no evening time shows the
  whole day.
- **A day with many times folds** to one row a cinema, with its count; a tap opens one.
- **When proposing, the choice and Send stay in view** while the times scroll.
- **A guest is asked "Can you make it?" first.** Check tickets is a plain link until they are going,
  then the main button. The organiser's page keeps it as the main button.
- "Can't make it" replaces "Not going", as the nights will say it, and the push asks what the page
  asks.
- Measured on the real programme at 390 × 844: the largest film's busiest evening, before and after.

### ~~AL2 — films first~~ 🟡 **shipped 19 Dec (`91b3a3c`, [PR 205](https://github.com/CraigR973/mcu-app/pull/205), #424)**

Findings 1 and 7, the layout half of 6, and the smaller ones about words and cut titles.

- **An opened night starts with its films:** its people in one strip (presence, how many each has
  picked, inviting), one line of what to do, then the list, with at least four whole films on a
  390 × 844 screen and every title in full.
- **One "Add a film" sheet** holds the search and Feeling lucky. A film added goes to the top of
  everyone's list, marked as that person's idea.
- **Your idea is your pick**, written with it by the API, so it can complete a match. Ideas put
  forward before this batch are left as they are.
- **A match is the first thing on the page**, whole, however the page was opened.
- **One set of words** on every screen, push and the assistant: movie night (not screening or
  session), pick, add a film.

### ~~AL3 — honest asking~~ 🟡 **shipped 20 Dec (`9aba7fb`, [PR 206](https://github.com/CraigR973/mcu-app/pull/206), #425)**

Findings 3 and 5, and the smaller one about links.

- **Each person on a night or a trip reads as told, held until their quiet hours end, or not told
  yet**, from the notification rows already kept; nothing new is stored. "Not told yet" carries the
  link to share, and why.
- **An open night you were asked to is on Home**, in Needs you, with who asked, who else and how many
  films, until you have opened it; then as a night in progress until it ends.
- **A link opened signed out says what it is** before the sign-in form, naming nobody. A link to a
  night that is over says so.

### ~~AL4 — who's in~~ 🔴 **shipped 20 Dec (`f780778`, [PR 207](https://github.com/CraigR973/mcu-app/pull/207), #426)**

Finding 2 and the rest of 6. Rules changed by #422.

- **Migration, additive:** a "can't make it" time and a "done" time per person, and the film settled
  on per night. No existing row changes; downgrade drops the columns. Guarded grants (#268).
- **"Can't make it" and "I'm done"**, each undone with a tap; the others see both.
- **A match is a film picked by everyone who is in, at least two of them.** You are in once you start
  a night, open it or pick, and out when you can't make it. Every film agreed on is listed, and a
  pick taken back takes its film out.
- **"Watch this tonight" settles it:** picking closes, everyone in is told once, and it can be undone.
- **Once everyone in is done with no match**, the closest films show, with who picked them. Before
  that the API never sends another person's picks (#186).
- Two people picking, settling, leaving or finishing at once leave one answer (tested on Postgres).

### ~~AL5 — before and after~~ 🟡 **shipped 20 Dec (`b99f97d`, [PR 208](https://github.com/CraigR973/mcu-app/pull/208), #427)**

Finding 8 and the rest of the smaller ones.

- **The tab leads with what is coming up** (open nights, then the next trips), then starting one (who,
  when, and the filters behind "Narrow it down"), then past nights by their film.
- **A film's page starts a night** with that film as the first idea, or adds it to an open one.
- **"Did you watch it?"** on Home the day after a settled night, once: both, just me, or we didn't.
  Nothing is logged unless someone says so, and the match no longer logs.
- **A planned night** is reminded about on the day, can be given a new time by whoever started it, with
  everyone told, and asks before it is ended for everyone.

## Group AM — read-only collection prices and values, 19 Dec

| Batch | Outcome | Size | Model | Result |
|---|---|---|---|---|
| ~~AM1~~ | ~~Members can see prices paid, individual estimates and the collection estimate~~ | ~~½ day~~ | ~~Opus 5.5 `high`~~ | **Shipped 20 Dec** (`acfff3f`, PR 204, #428). Member reads and denied writes covered in the browser and API suites. |

### AM1 — collection figures for signed-in members

- On a film's page, a member can see each owned copy's recorded purchase price and stored
  estimated used value. Home shows the stored collection estimate and its coverage.
- The signed-out API refuses those reads. Member accounts still cannot add or edit discs,
  set prices or start a valuation. Market alerts, shop prices and resale tools retain their
  existing access rules.
- The member's collection summary reads stored values. It never starts a run, changes a run's
  state or calls eBay. The phone-width browser check uses a signed-in member.

## Group AN — cinema trips, before and after, drafted 21 Dec

**Drafted 21 Dec, after the owner asked "what about confirming if tickets were booked?" on 20 Dec.
The owner said "Yes, build it" on 21 Dec, to a question that asked to write this up then, and to build
it and put it live when the weekly Claude limit resets on 25 Dec (#430).** The batches run one at a
time, in this order, each closing out automatically after a green gate (#24). Criteria authored 21
Dec, so `DECISIONS.md` #54 does not apply. The first trip it serves is the one on 28 Dec; nothing
about that trip is changed by hand. Examples use the test accounts' names, never a member's.

| Batch | Covers | Size | Claude Code | Codex |
|---|---|---|---|---|
| ~~AN1~~ | ~~Tickets booked: who has a ticket, said once, seen by everyone going (**migration, additive**)~~ | ~~🟡 ~2 hours~~ | ~~Opus 5.5 `high`~~ | **Shipped 22 Dec** (`be12ff0`, PR 210, #432), ahead of the 25 Dec schedule |
| ~~AN2~~ | ~~"Did you watch it?" the morning after a trip, as after a night (**migration, additive**)~~ | ~~🟡 ~1½ hours~~ | ~~Opus 5.5 `high`~~ | **Shipped 22 Dec** (`3d684f3`, PR 212, #433), ahead of the 25 Dec schedule |

*Why those settings.* Both add a table to live data and change what a trip shows; AN1 adds pushes and
a reminder.

**Time:** about 3½ hours of running time, about an hour of each batch waiting for CI and the deploy
check, going by Group AL.

### ~~AN1 — tickets booked~~ 🟡 **shipped 22 Dec (`be12ff0`, [PR 210](https://github.com/CraigR973/mcu-app/pull/210), #432)**

Check tickets opens the cinema's own page, and the app never learns what happened there, so nobody
can see whether anyone has booked. On 21 Dec three people were going to the 28 Dec trip, with nothing
to say whether there were tickets.

- **Anyone going can say they have booked:** whoever proposed the trip (who always counts as going)
  or anyone whose reply is Going. Two answers: "For everyone going" and "Just mine". A ticket is kept
  per person, with who said so and the trip's revision. "For everyone going" covers everyone going at
  that moment, and nobody who says Going afterwards.
- **It is asked when it is likely to be true:** back on the trip's page after Check tickets, the page
  leads with "Did you book?" ("For everyone going", "Just mine", "Not yet"). Otherwise a Tickets line
  under Who's going offers it until everyone going has a ticket.
- **Everyone going sees it:** on the trip, "Tickets: Craig booked for everyone", or per person ("Mark
  has a ticket · Sam: not yet"). The next-trip card on Home and the trip's line on the Movie night tab
  say "Tickets booked" or "Tickets not booked yet". Check tickets stays, as a plain link once
  everyone going has a ticket.
- **The others going are told once**, under the Movie night switch and its quiet hours, never
  whoever said it: "Craig booked the tickets for <film>" (for everyone) or "Mark booked a ticket for
  <film>" (just theirs). A retry sends nothing twice; the push's key carries the trip's revision.
- **Nobody forgets:** if nobody going has a ticket at the 08:00 pass on the day before the showing (by
  the cinema's own date), whoever proposed the trip is reminded once: "Nobody has booked tickets for
  <film> tomorrow". The morning-of reminder adds "Tickets: Craig booked for everyone." or "Nobody has
  said they booked tickets."
- **Mistakes and changes:** whoever said it can take it back (Undo), which removes exactly what that
  answer wrote. Moving a trip that has tickets warns first ("Craig has booked tickets for 19:10.
  Moving the trip does not change them."); the new time asks again, and the old tickets show as for
  the old time until taken back. Calling one off warns that tickets were booked. Nothing is asked once
  the showing has started.
- **Every write as every trip write** (#346): the trip's row is locked first, the write names the
  revision it was made against, and one against an old time is refused in words.
- **Data:** one new table, additive, with the guarded grants to `mcu_readonly` and `mcu_backup` (#268,
  `CLAUDE.md`); it holds no credential. Its downgrade refuses while a ticket exists, as 072's does.
- **Tests:** API (who may say it, for everyone and just mine, the revision, one push, the day-before
  reminder only when nobody has a ticket, the morning-of words, Undo, move and cancel), web (each
  wording), and a browser case as the proposer and as somebody asked, at 390 × 844.

### ~~AN2 — "Did you watch it?" after a trip~~ 🟡 **shipped 22 Dec (`3d684f3`, [PR 212](https://github.com/CraigR973/mcu-app/pull/212), #433)**

Only nights at home ask it (#427). A trip that went ahead is never followed up, so nothing reaches
anyone's diary.

- **Asked the morning after:** from 06:00 London on the day after the showing (the cinema's own date),
  in Home's Needs you, of everyone who was going, for a week and for as long as nobody has said on the
  trip's page; no push. Not for a cancelled trip, and not of somebody whose diary already has the film
  that day.
- **The same answers and rules as a night's** (#427): everyone, just me, or we didn't. The first
  answer stands and a contrary one is refused in words; "Just me" leaves the others to be asked; Undo
  removes exactly what that answer wrote; the viewing is dated the showing's date, and is a rewatch
  as a night's would be.
- **Only for a film:** a trip whose film key is a TMDB film is asked. A cinema listing with no TMDB
  film (an event or a live screening) is not.
- **The trip's page after the showing** says what was said ("You and Mark saw it"), with Undo for
  whoever answered.
- **Data:** additive, with the guarded grants (#268); no credential.
- **Tests:** API (who is asked and when, the first answer, just me, Undo, a cancelled trip, a listing
  with no film, somebody whose diary already has it), web, and a browser case at 390 × 844.

## Group AO — a night nobody settles, drafted 22 Dec

**Drafted 22 Dec, when the owner asked to "write up the unsettled movie night idea". #427 left it
open, and it was offered on 20 Dec. Not approved: nothing starts before the owner's go and his answers
to the three choices below (#434).** One batch, closing out automatically after a green gate (#24).
Criteria authored 22 Dec, so `DECISIONS.md` #54 does not apply. Examples use the test accounts'
names, never a member's.

| Batch | Covers | Size | Claude Code | Codex |
|---|---|---|---|---|
| ~~AO1~~ | ~~A night with picks that nobody settles closes by itself, and the morning after asks what was watched (**no migration expected**)~~ | ~~🟡 ~2½ hours~~ | ~~Opus 5.5 `high`~~ | **Shipped 22 Dec** (`b1c1c5c`, PR 213, #435); migration 091 was needed after all |

*Why those settings.* It changes when nights close, which every read of a night runs first, and it
settles a film by rule for people who never chose one.

**Time:** about 2½ hours of running time, about an hour of it waiting for CI and the deploy check.

**What happens today** (`services/movie_night/closing.py`, #355, #427). A night closes by itself in two
cases. With no picks at all, it closes two days after it started, or after its planned time. With a
film settled, it closes at 06:00 London the next morning, when "Did you watch it?" begins. **A night
where somebody picked a film but nobody settled on one stays open until somebody taps End.** Until
then it is a night in progress on the Home of everyone who was in, its link still works, and nobody
is ever asked whether they watched anything.

**What live data shows** (read-only, 22 Dec). There have been 11 nights since 10 Sep, and none is
open now. The 7 with no picks closed by themselves. **All 4 with picks were never settled**: the
nights of 10 Sep, 11 Sep, 22 Sep and 11 Oct were each ended by hand, after 3, 11, 12 and 14 days. None
had a match or logged a film. All four came before settling existed (AL4, 19 Dec), and no night has
been started since 6 Nov, so the current flow has not yet met this case. AO1 changes no existing
night.

### The owner's three choices

1. **What happens after.** *Recommended: C.*
   - **A. Close only.** The night closes by itself and nothing is asked. About 1 hour. Home stops
     showing a stale night, but a film watched that evening never reaches anyone's diary.
   - **B. Close, and a single match settles by rule.** When everyone picked one film, the app takes
     that as the film (#407), and AL5's "Did you watch it?" follows as usual. About 1½ hours.
   - **C. B, plus one question when it is not that clear.** With several matches, or none, Home asks
     "Did you watch one of these?" once. About 2½ hours.
2. **When it closes.** *Recommended:* at 06:00 London on the morning after its planned evening; with no
   planned time, at 06:00 on the morning after its last pick. A night is one evening, and that is when
   a settled night closes too. *Rejected:* two days after the last pick, as an untouched night does,
   which leaves Home showing a night in progress for two days after everyone has gone to bed.
3. **A nudge before it closes.** *Recommended: none.* The alternative is a push at the planned time to
   whoever started the night, when there is a match and no film: "You all picked Heat. Settle on it?"
   It is left out because the match push already tells everyone the moment there is one, and the
   morning-after rule catches what that misses.

### AO1 — a night nobody settles (as recommended: 1C, 2, no nudge)

- **It closes by itself:** an open night with at least one pick and no film settled closes at 06:00
  London on the morning after its planned evening, or, with no planned time, the morning after its
  last pick. Its `ended_at_utc` is when it became due, as now. This is worked out when nights are read,
  with no new job (#355). Home's read leaves the night as it is (AL3), but stops showing it as in
  progress once it is due.
- **One match settles by rule (#407):** if exactly one film is a match at that moment (picked by
  everyone who is in, at least two of them; `agreement.py`), the night is settled on it, by nobody,
  as of the moment it closed. AL5's question then runs as for a night somebody settled: the same
  people, from the same morning, for the same week, with the same answers and rules. The night's page
  says "Settled by itself: everyone picked Heat."
- **The diary settles it too (#407):** for each person, if exactly one of the films picked that night
  is already in their diary within a day of the evening (from Letterboxd, say), that is their answer,
  and they are not asked.
- **Otherwise, one question:** with several matches, or with none, Home's Needs you asks everyone who
  was in "Did you watch one of these?". It lists the matches, or, with no match, up to three films with
  the most picks (ties go to the film picked first), and offers "None of these". Choosing a film settles
  the night on it, in the name of whoever chose, and AL5's answers follow on the same card: for
  everyone, just me, or we didn't. "None of these" speaks for everyone who was in, as "We didn't" does.
  The first answer stands, and two at once make one, because the night's row is held while it is
  written. It is asked for a week, with no push, as AL5's question is.
- **Not asked:** anybody who said they can't make it.
- **Mistakes:** whoever chose a film can take the choice back until anybody has answered "Did you watch
  it?" for it. After that, AL5's Undo applies, as now.
- **Data:** no migration is expected. The settled film, who settled it and each person's answer
  already have columns (AL4, and migration 088). If the build finds it needs one, it is additive, with
  the guarded grants (#268).
- **Tests:** API: the closing time both ways, across both changes of the clocks; a single match settled
  by rule; several matches; no match; the diary rule; "None of these"; two answers at once; somebody
  who can't make it. Web: each wording. A browser case at 390 × 844 for a night closed with two
  matches, from Home's question to the diary.

## Group AP — a fuller sale-pages check, drafted 22 Dec

**Drafted 22 Dec, when the owner chose "Build a fuller check" for `OWNER-ACTIONS.md` §1e. Not
approved: nothing starts before the owner's go (#438).** It reopens what parked Batch 22c meant to
do (#247) and replaces 22c. One batch, closing out automatically after a green gate (#24), and an
optional second only if the first's production run finds fewer than three shops with deals.
Criteria authored 22 Dec, so `DECISIONS.md` #54 does not apply.

| Batch | Covers | Size | Claude Code | Codex |
|---|---|---|---|---|
| ~~AP1~~ | ~~Every page of a sale, at the three shops that sell single discs today; the check runs nightly (**no migration expected**)~~ **Live 23 Dec, `4b8d7d2`, PR 216 (#440)** | 🟡 ~4 hours | Opus 5.5 `high` | GPT-5.6 Sol · High |
| AP2 *(only if needed)* | HMV's film offers as a fourth sale shop | 🟡 ~2 hours | Opus 5.5 `high` | GPT-5.6 Sol · High |

*Why those settings.* Selectors are fitted to live markup, and a page-level guard against wrong
prices is loosened in one exact case, which is where a wrong number would get in.

**Time:** AP1 about 4 hours of running time, about an hour of it waiting for CI and the deploy check.

**What happens today.** The Check sale pages button on /retailers reads the first page of each
enabled shop's sale, and nothing runs it on a schedule. Live holds 6 deals, all from Zavvi, which
was removed on 22 Dec. A deal expires two days after it was last seen (X1), so a single tap's deals
are gone in two days.

**What each shop's sale page yields today** (read-only, 22 Dec, from Craig's Mac through the app's
own fetcher and reader; nothing saved; owned copies checked against a read-only copy of live):

| Shop | Today |
|---|---|
| 101 Films | A sale is on: 155 discs over 4 pages. **The check keeps none.** Its "was" price sits in `.was .money`, which the stored selector misses, so page 1 reads as a price list; pages 2–4 are a flat £8 tier, which the "one shared price node" guard refuses. With both corrected: **141 kept, 4 skipped as owned.** Only 3 match a catalogued film, one wrongly. |
| Arrow Video | **Its stored sale address answers 404.** Arrow's shop moved to the platform Zavvi used; its offers are two listings, "3 for £45" Blu-ray (360 discs, 12 a page) and "2 for £40" 4K. Each disc has its own price and RRP, so a single disc is a deal the feed can hold. Three pages of each: **52 kept, 19 skipped as owned.** Today's guards refuse those pages too: every card shows £18 and the same 28%. |
| Second Sight | 79 discs over 5 pages, but **only 1 is discounted** (Dog Soldiers 4K, £17.99, was £24.99). Pages 2–5 list full-price discs. |
| Powerhouse Films | The page is a sale that ended on 28 Oct; no disc cards read. |
| HMV *(disabled)* | Its stored sale address answers 404. Its "4K Ultra HD & Blu-ray offers" page lists 327 discs, each with "Was £x Now £y". No reader exists for it. Its robots rules allow the page. |

**Is ≥ 20 deals from ≥ 3 shops reachable?** Today, yes: about 194 from 101 Films, Arrow and Second
Sight. It is fragile. 101 Films' sale is seasonal and usually absent, and Second Sight supplies the
third shop with a single disc. A quiet week could give about 50 from Arrow alone. **Recommendation:
keep the criterion, and count it met on the first production run that reaches it.** Build AP2 only if
AP1's run finds fewer than three shops. *Rejected:* lowering the bar to two shops. Arrow's standing
offers would meet ≥ 20 alone, so a two-shop bar no longer tests that the check reads several shops.

**Pages.** At most 5 pages for each listing, stopping at the first page with no cards or with no
card it has not already seen. That is 4 at 101 Films, 5 at Second Sight and 10 across Arrow's two
listings, under 25 requests a night at 20b's pacing. Arrow's full listings run to about 30 pages and
would add almost nothing new each night.

**Not proven:** these fetches ran from a home connection. In early October the three label shops
(Second Sight, 101 Films, Powerhouse) mostly refused requests from Railway (#247). The nightly
price check has recorded no refusal since then (`refused_nights` 0 at every enabled shop, last read
24 Nov), but no sale page beyond the first has been asked for from production.

### AP1 — every page of a sale

- **More than one page:** the check reads each listing's later pages through a per-shop page
  parameter (`page` at Shopify shops, `pageNumber` at Arrow), up to 5 pages. It stops at the first
  page with no cards or no new card. A refusal (`403`, `429`, a bot wall) stops that shop, keeps what
  its earlier pages found, and says so on its line. Requests to one shop stay at least 5 seconds apart
  (20b).
- **More than one listing per shop:** a shop's sale config can name several listing addresses, as
  Arrow's two offers do. They are held in the retailer's existing `scraper_config` JSON, so no
  migration is needed.
- **Each page is judged on its own,** as now. One refused page stops that shop there and is reported;
  pages already read keep their deals.
- **A flat-price page is a sale, not a broken selector, in one case only.** *As built (#440):* every
  card has its own title and link, no two cards share either, and at least 5 carry a "was" price
  above their price. The "same price" and "same discount" guards then pass a page of distinct discs
  at one price, as at Arrow (£18) and 101 Films (£8). With no "was" price on any card, or with cards
  that repeat, the page is refused as now. A test proves the guards still refuse one card read as
  every card. *(Drafted as "every card scoped by the item selector": the reader always scopes by
  it, so that alone would have relaxed every page.)* A later page with no "was" price at all is the
  full-price end of a sale collection (Second Sight's pages 2–5), counted as not discounted.
- **Shop by shop:** 101 Films' price and "was" selectors corrected; Arrow's sale address replaced by
  its two offer listings with selectors for its new markup; Second Sight read to 5 pages; Powerhouse
  unchanged (one page; it yields nothing outside its sales); HMV stays disabled (AP2).
- **A short title inside a longer one is not a match.** "In The Name Of The King" matched the
  catalogued "The King" today, which could skip a deal as already owned. A film matches only when the
  listing's remaining words are the shop's own (format, edition, a year), not a longer title.
- **It runs every night,** inside the existing daily scrape job, so deals stay current and expire two
  days after a sale ends (X1). No new Railway service.
- **What a person sees:** each shop's line on /retailers says how many pages it read. The new field
  parses through the zod schema in `packages/shared`, defaulted for an API a deploy behind.
- **Production's retailer rows** take the new config through the app's own retailer route, run in the
  live API container over `railway ssh` at Craig's word, as Zavvi's removal was. It is a write to live
  data, not a hosting change.
- **Tests:** trimmed captures of today's real pages (101 Films pages 1 and 2, Second Sight pages 1
  and 5, Arrow's two listings at pages 1 and 2, and each listing's empty last page); the flat-price
  case passes and the banner case fails; a refusal on page 3 keeps pages 1–2; the matcher case above.
  Live requests stay bounded as 22b's were: a handful, at least 5 seconds apart, the scraper's own
  User-Agent, stopping at a `403`, a `429`, a bot wall or a CAPTCHA.
- **§5.9's acceptance** is the first production run after the deploy: the dry-run button's three
  numbers, then Save deals, then /deals showing them. That run is Craig's tap or, at his word, the
  nightly job. Count it met at ≥ 20 deals from ≥ 3 shops, and say so with the counts.

### AP2 — HMV as a fourth sale shop *(only if AP1's run finds fewer than three shops)*

- HMV's "4K Ultra HD & Blu-ray offers" listing, read to 5 pages, with selectors for its "Was £x Now
  £y" cards fitted to a captured page; HMV's sale row is enabled only after a dry run from production
  reads it cleanly.
- Its robots rules are read again before the build; a refusal or bot wall from production leaves it
  disabled, and says so.
- Tests against trimmed captures, as AP1.

## Group AQ — a daily "Needs you" push, approved 23 Dec

**Approved 23 Dec by the owner, with three choices (#444): 1) real tasks only, 2) a Settings
switch, on by default, 3) nobody skipped for having opened the app today.** One batch, closing out
automatically after a green gate (#24). Criteria authored 23 Dec, so `DECISIONS.md` #54 does not
apply. The first real push is the 24 Dec 08:00 morning job; nothing is sent by hand.

| Batch | Covers | Size | Claude Code | Codex |
|---|---|---|---|---|
| ~~AQ1~~ | ~~One morning push to each person with a task of their own in Needs you, and a switch for it (**one additive migration**)~~ **Shipped 23 Dec** (`1c122a3`, PR 218, #444) | 🟡 ~2 hours | Opus 5.5 `high` | GPT-5.6 Sol · High |
| ~~AQ2~~ | ~~Home's Needs you shows only what is on the person looking; everyone's items move to the Needs you page, as "Yours" and "Waiting on others" (**web only, no migration**)~~ **Shipped 23 Dec** (`3598344`, PR 219, #445) | 🟢 ~1½ hours | Opus 5.5 `high` | GPT-5.6 Terra · High |
| ~~AQ3~~ | ~~A phone not getting notifications is its owner's item: off Craig's Home, on the Needs you page under "Waiting on others", labelled with them (**API field + web, no migration**)~~ **Shipped 23 Dec** (`335dd05`, PR 220, #446) | 🟢 ~45 min | Opus 5.5 `high` | GPT-5.6 Terra · High |
| ~~AQ4~~ | ~~Every finished question (resolved or closed), not only diary ones, folds into "Questions done" at the foot of the Needs you page (**web only, no migration**)~~ **Shipped 24 Dec** (`66f67c4`, PR 222, #447) | 🟢 ~45 min | Opus 5.5 `high` | GPT-5.6 Terra · High |

*Why those settings.* It pushes every person every morning from live rows, so a wrong count or
another person's item reaching someone is the failure; a test cannot see a real phone.

### ~~AQ1 — the daily Needs you push~~ 🟡 **shipped 23 Dec (`1c122a3`, [PR 218](https://github.com/CraigR973/mcu-app/pull/218), #444)**

- **Who:** every active person with at least one item of their own, one push each, from the
  existing 08:00 reminders job (`run_reminders`). Nobody is skipped for having opened the app.
- **What counts, the person's own only:** loan items whose owner is them (put back, hand over,
  overdue; Mark owns every put back, AF1); their own review questions still open for them to
  answer; their own cinema trip items (an invitation to answer, a suggestion or a withdrawn
  showing as proposer); movie nights they were asked to and have not opened.
- **Never counted:** "Did you watch it?" (night and trip), the next screening, the next trip, a
  night in progress, another person's item, and a question they have answered (the admin's move).
- **One rule, two readers:** the loan counting moves from the router to a service the endpoint
  and the push both read.
- **The push:** one kind of item, "4 discs to put back"; several, "3 things need you". The body
  names up to three, then "and 2 more". It opens Home. Its dedupe key is the person and the day,
  so a second run that day sends nothing. It goes through `queue_notification`, so quiet hours,
  digest mode, a paused person and the switch apply.
- **The switch:** a new `daily_reminder` category and `notification_preferences` column, default
  on; Settings → Notifications shows "Daily reminder" to everyone. Off suppresses only this push,
  with a recorded reason. The migration is additive and reversible, with the guarded grants.
- **Tests:** each kind counted; another person's item never counted; Mark's put back, not Craig's;
  excluded kinds; nothing to do, no push; a paused person; the switch off; a second run; each
  wording. Web: the switch renders, saves and parses. E2E: the reminders job pushes it once.

### ~~AQ2 — Home shows only what is on you~~ 🟢 **shipped 23 Dec (`3598344`, [PR 219](https://github.com/CraigR973/mcu-app/pull/219), #445)**

**Approved 23 Dec by the owner (#445):** "I don't expect to see other peoples actions on my home
screen, as an admin I should be able to see it somewhere else but not on my homescreen". His
choices: the rule is everyone's, not only his; both shelf keepers still see each other's items on
the Needs you page.

- **Home's Needs you card:** only rows on the reader: their own loan items, questions, trip
  items, invitations and "Did you watch it?", the admin's own "Apply Mark's answer", and Craig's
  App rows. Another keeper's items, a question waiting on the admin, and another keeper's trip
  items leave Home. The count, the five shown and "See all" count the reader's own only. With
  nothing on the reader the card is hidden; the next screening and night cards are unchanged.
- **The Needs you page** ("Everything waiting") becomes two lists: "Yours" (the same rows as
  Home, all of them) and "Waiting on others", each row still saying whose it is.
- **Unchanged:** the API (each item already carries its owner), who may act on what, Loans, the
  daily push (already own-only, #444).
- **Tests:** web: Home leaves another keeper's put back, hand over and trip out, and keeps the
  reader's own and the App rows; the page lists both sections; the count is the reader's own.

### ~~AQ3 — Somebody else's phone is theirs, not the App's~~ 🟢 **shipped 23 Dec (`335dd05`, [PR 220](https://github.com/CraigR973/mcu-app/pull/220), #446)**

**Approved 23 Dec by the owner (#446):** after AQ2, two App rows stayed on his Home, "… has no
phone getting notifications" for two members; asked whether those are not for the people
themselves, he said "Yes, move them".

- **The attention read** names whose phone a `person:<id>:notifications` problem is about
  (`aboutProfileId`, `aboutName`); null on every other problem. A person since removed is
  nobody's, so their row stays the App's.
- **Needs you:** that row is the person's (`own: false`, labelled with them, the label opening
  their page), so Home leaves it out and the page lists it under "Waiting on others". Craig's own
  phone stays an App row on his Home. Each person already sees their own phone notice on their
  Home (AG3).
- **Unchanged:** the daily check, the one-off push to Craig when a phone stops, every other App
  row.
- **Tests:** API: the field names the phone's owner and no other problem. Web: the row is the
  person's, the reader's own stays the App's, an older API's row stays the App's; Home leaves it
  out and hides an empty card; the page lists it under "Waiting on others".

### ~~AQ4 — Every finished question folds away~~ 🟢 **shipped 24 Dec (`66f67c4`, [PR 222](https://github.com/CraigR973/mcu-app/pull/222), #447)**

**Approved 24 Dec by the owner (#447):** the Titanic question is settled (the app reads it as
resolved) yet its card still headed the questions on the Needs you page, because only diary
questions folded away (AI3, #406). Offered folding every finished question or deleting the one
record, he said "Fold them all".

- **The fold:** every question already resolved or closed when the page opens, of any kind, sits
  in "Questions done (N)" at the foot of the page, as full cards, so Close and Reopen still work
  there. One answered on the page stays in place, saying what its tap did, until the page is
  opened again (AI3's rule, unchanged).
- **A link to a finished question** (`?review=<id>`) opens the fold with that card selected.
- **Unchanged:** the API, what counts as finished, Home, the daily push. No data is changed.
- **Tests:** web: a resolved and a closed non-diary question fold; an open one does not; the count;
  a link to a folded one opens the fold.

## Group AR — Home puts the collection first, drafted 24 Dec

**Drafted 24 Dec, after the owner asked whether the next cinema trip should be so front and centre
on Home when the app is for the home collection, why an upcoming cinema trip shows under Movie
night's "At home", and whether "Closest to complete" could be better. He said "Draft and dry-run"
to a question offering to draft these as a batch and dry-run a rule for 4 (#448). He said "Go on
both" on 24 Dec; they run one at a time, AR1 then AR2.** Criteria authored 24 Dec, so `DECISIONS.md` #54 does not apply.
Each closes out automatically after a green gate (#24) once started. Examples use live figures read
on 24 Dec, read-only.

| Batch | Covers | Size | Claude Code | Codex |
|---|---|---|---|---|
| ~~AR1~~ | ~~The next cinema trip leaves Home's top slot except the day before and the day itself; trips move from Movie night's "At home" to "At the cinema"; "Closest to complete" leads with the film that finishes a set, then the closest actor set and what is complete (**web only, no migration**)~~ **Shipped 24 Dec** (`5d5e936`, PR 223, #449) | 🟡 ~2 hours | Opus 5.5 `high` | GPT-5.6 Terra · High |
| ~~AR2~~ | ~~An actor's set stops counting films they appear in only as themselves or in archive footage; then one refresh of the sets at the owner's word, at the dry run's counts (**API rule, no migration; the refresh rewrites 18 sets' member lists**)~~ **Shipped 24 Dec** (`871ea93`, PR 224, #450); the refresh waits for the owner's word | 🟢 ~1 hour | Opus 5.5 `high` | GPT-5.6 Terra · High |

*Why those settings.* AR1 moves things both people look at every day and changes what several
existing Home and Movie night tests assert; AR2 changes what every actor set counts, and its
refresh rewrites live rows.

### ~~AR1 — Home puts the collection first~~ 🟡 **shipped 24 Dec (`5d5e936`, [PR 223](https://github.com/CraigR973/mcu-app/pull/223), #449)**

**Home's top slot.** On 24 Dec the slot under Needs you held "Next · Avengers: Doomsday · Sun 28 Dec
· Silverburn", because a trip takes it whenever it is sooner than the next movie night (#345), however
far off.
- **The next trip takes the top slot only on the day before it and on the day itself** (London
  dates), labelled "Next cinema trip", not "Next". Otherwise the next movie night has the slot, as
  now; with neither, nothing.
- **Otherwise the next trip is one line at the head of "At the cinema"**, above its poster strip:
  "Your trip: Avengers: Doomsday · Sun 28 Dec, 19:10 · Silverburn", opening the trip. With no films
  to show, the plain "At the cinema" way in carries the same line.
- **Unchanged:** a trip item that needs the person (an invitation, booking, "Did you watch it?") is
  a Needs you row and stays at the top; the daily push; the API (it already sends `nextTrip`).

**Movie night page.** "At home" listed upcoming trips under "Coming up" and past trips at its foot;
"At the cinema" showed none.
- **"At home" is movie nights only:** "Coming up" holds the open nights; past trips leave.
- **"At the cinema" opens with "Your trips"** (the upcoming trip cards) above the day strip, and ends
  with the past trips fold. Each hidden when there are none.

**Closest to complete.** On 24 Dec its three rows were Clint Eastwood 39 of 40, Stanley Kubrick 12
of 13, Alfred Hitchcock 48 of 54, the same three every day until a disc is bought. It ranks by fewest
films missing, so director sets (13 to 122 films) always beat actor sets (50 to 159): the best actor
set, Tom Cruise 30 of 55, was 12th. David Lean, 15 of 15, sorts to the bottom and is never seen.
- **The lead: the films that would finish a set.** Each set one film from complete, at most two,
  as the film's poster, title and year, "completes Stanley Kubrick · 12 of 13", and "On Wanted" when
  it is. With no set one film away, the closest set with up to three missing shows them as posters
  ("2 films from finishing Billy Wilder"); otherwise the closest set as today's row.
- **Then the closest actor set** as a row (name, count, bar, the missing named), unless the lead is
  already one. Then the next closest set not yet shown, so three sets in all, as now.
- **Then "Completed"**: complete sets by name and count, up to three, then "+N"; hidden when none.
- **Unchanged:** a tap opens the set in place (AF4); "All 40" opens the full view; Want and "Doesn't
  count" stay on the set's page (#374); the API (it already sends each set's first missing films,
  with `wanted`).

**Tests:** web: the trip takes the slot the day before and on the day and not two days out; the
line in "At the cinema" with and without films; "At home" lists no trip; "At the cinema" lists
upcoming and past trips; the lead with one, two and no sets one film away; the closest actor row;
"Completed" with none, one and four. Existing Home and Movie night tests that assert a trip in the
old places are changed with this decision and listed in it. E2E: the specs reading a trip on Home or
"At home" read it in its new place.

### ~~AR2 — an actor's set leaves out appearances as themselves~~ 🟢 **shipped 24 Dec (`871ea93`, [PR 224](https://github.com/CraigR973/mcu-app/pull/224), #450); the refresh waits for the owner**

**The dry run, read-only, 24 Dec** (`scratchpad/completion-rule-dryrun/`, each set's person read
from TMDB, the sets and owned films through the read-only role). 40 sets, 2,686 members, 842 owned,
none marked "Doesn't count" yet. Five rules were tried over the missing films:

| Rule | Missing it drops | Owned it drops | Verdict |
|---|---|---|---|
| Actor appears as Self, Himself, Herself, or in archive footage | 233 | 0 | **Recommended** |
| TMDB "TV Movie" genre | 150 | 2 (Murder with Mirrors) | Not a rule: also real dramas (Laura 1955, The Sunset Limited) |
| Documentary, actor sets | 266 | 0 | Not a rule: adds narrated films (Inside Job) over the first |
| Documentary, director sets | 21 | 0 | Not a rule: Capra's *Why We Fight*, real films |
| Narrator or host only | 34 | 1 | Not a rule: mixed |

**233 settle by rule; no question is left for anyone.** The rule touches 18 of the 20 actor sets:
Clint Eastwood's goes from 48 of 105 to 48 of 59, Harrison Ford's from 23 of 88 to 23 of 59, Tom
Cruise's from 30 of 55 to 30 of 45. Samples: *Kurosawa's Way* (2011, Eastwood as Self), *AFI's 100
Years… 100 Thrills* (2001, Ford as Self - Host), *Public Enemies: The Golden Age of the Gangster
Film* (2008, Bogart in archive footage). **Piano Blues (2003), the one film keeping Eastwood's
director set from complete, is caught by no recommended rule:** it is a documentary he directed, on
DVD in *The Blues* set. "Doesn't count" on the set's page is the way to leave it out.

- **The rule:** an actor's credit whose character names Self, Himself, Herself or Themselves as a
  word, or says "archive footage", is not a member of their set, beside the shorts and compilations
  rule (Batch X12c). Director sets are unchanged.
- **The refresh:** after the merge, one refresh of the sets (the admin's Refresh on the Completion
  page, which spends TMDB calls), **at the owner's word**, expecting 233 members fewer across 18
  actor sets and no owned film lost. Read back the counts; a different count stops and is reported.
- **Tests:** API: a Self, Himself, Herself and archive-footage credit each leave an actor's set; a
  real role and a director's documentary stay; the shorts rule unchanged.

## Group AS — the wave 3 review, approved 24 Dec (#452)

**Drafted 24 Dec from the wave 3 full review** (Batches 56–62: seven passes at `dce0a19`,
`docs/reviews/BATCH_56-62_ROADMAP.md` and its packages AS1–AS11; each finding id points into its
pass report in `docs/reviews/`; re-verification and the #407 dry runs in
`BATCH_56-62_FOLLOWTHROUGH.md`). **Criteria authored 24 Dec** from the roadmap, so `DECISIONS.md`
#54 does not apply. **Approved 24 Dec, 21:13 GMT: the owner took all nine roadmap decisions
as recommended (#452).** Each sitting starts at the owner's go; sitting 1's is given. Numbers are as re-checked on 24 Dec: re-verify them, per
`batch-start.md` step 3. The review's working files (`scratchpad/wave-3/`, gitignored) exist only on
the Mac. People are named by role: the admin, the keeper, the members.

**Built 24–29 Dec (#464, #468): all eleven batches are live.** AS7's guard checks nothing until the
owner adds its repository secret (OWNER-ACTIONS).

Settings: Deep = Opus 5.5 / GPT-5.6 Sol; Standard = Sonnet 5.5 / GPT-5.6 Terra.

| Sitting | Batches, in order | Gate | Claude Code | Codex |
|---|---|---|---|---|
| 1 | AS1 the morning job carries on → AS2 the sale check says when it stops → AS7 names out, and a guard | Go given 24 Dec (#452); first. AS7 needs the owner's repository secret (decision 2) | Opus 5.5 `high` (AS7 Sonnet 5.5 `high`) | GPT-5.6 Sol High (AS7 Terra High) |
| 2 | AS3 deals show what they are → AS10 the assistant says what happened | The owner's go | Opus 5.5 `high` (AS10 `medium`) | GPT-5.6 Sol High (AS10 Medium) |
| 3 | AS5 a member's first week → AS6 told, and able to leave | The owner's go and decision 1; AS5's canary run (~$0.08) and each erase at the owner's word | Opus 5.5 `high` (AS6 `xhigh`) | GPT-5.6 Sol High (AS6 Extra High) |
| 4 | AS8 sets and pages agree → AS9 listings find their film | The owner's go and decisions 6–8; every live write at the owner's word at the dry run's counts | Opus 5.5 `high` | GPT-5.6 Sol High |
| 5 | AS4 a "was" the app has seen → AS11 live writes and backups by tool | Decision 4 for AS4; the owner's go | Opus 5.5 `xhigh` (AS11 `high`) | GPT-5.6 Sol Extra High (AS11 High) |

**Each batch on its own:**

| Batch | Covers | Size | Claude Code | Codex |
|---|---|---|---|---|
| ~~AS1~~ | ~~CR56-01 (with R3's proved hypothesis), DS57-02, UX62-04~~ **Shipped 25 Dec** (`eff7af2`, PR 226, #453); the next 08:00 beat read back after 25 Dec 08:00 | 🟡 ~½ day | Opus 5.5 `high` | GPT-5.6 Sol High |
| ~~AS2~~ | ~~DS57-01, MK61-04~~ **Shipped 25 Dec** (`112870d`, PR 227, #454); the first `sale-check` beat read back after 26 Dec 03:00 | 🟢 ~½ day | Opus 5.5 `high` | GPT-5.6 Sol High |
| ~~AS3~~ | ~~MK61-01, MK61-03, MK61-05, MK61-06, MK61-07, UX62-01, UX62-03~~ **Shipped 25 Dec** (`d5f05d9`, PR 228, #455); §1e waits for the owner's phone; the next nightly unlinks 2 deals (read back after 26 Dec 03:00) | 🟡 ~1 day | Opus 5.5 `high` | GPT-5.6 Sol High |
| ~~AS4~~ | ~~MK61-02 (decision 4)~~ **Shipped 27 Dec** (`5e68831`, PR 232, #460); the first night's rows and Arrow's multibuy read back after 28 Dec 03:00 | 🟡 ~½ day | Opus 5.5 `xhigh` | GPT-5.6 Sol Extra High |
| ~~AS5~~ | ~~PV59-01, UX62-02, AI58-01, AI58-05, UX62-05, UX62-06 (decision 1)~~ **Shipped 25 Dec** (`47e55ec`, PR 230, #457); its canary ran after close-out, 7 of 7 for $0.0982 (#459); 1 member's empty-diary line read back after 26 Dec 08:00 | 🟡 ~1 day | Opus 5.5 `high` | GPT-5.6 Sol High |
| ~~AS6~~ | ~~PV59-03, PV59-04~~ **Shipped 25 Dec** (`71e33cd`, PR 231, #458); no erase run on live data (each is the owner's word); the 18 working copies wait for the owner | 🟡 ~1 day | Opus 5.5 `xhigh` | GPT-5.6 Sol Extra High |
| ~~AS7~~ | ~~DS57-03, PV59-02 (decision 2)~~ **Shipped 29 Dec** (PR 243, `92144fa`, #468); the guard says it checked nothing until the owner adds the `MEMBER_NAMES` secret (OWNER-ACTIONS) | 🟢 ~1 hour | Sonnet 5.5 `high` | GPT-5.6 Terra High |
| ~~AS8~~ | ~~CT60-01, CT60-03, CT60-05, CR56-02 (decisions 6, 8)~~ **Shipped 27 Dec** (`87e0bc6`, PR 234, #462); 31 box labels and 3 copies' disc pages written live 27 Dec at the owner's word (#464); the owner refreshed the sets on 28 Dec | 🟡 ~1 day | Opus 5.5 `high` | GPT-5.6 Sol High |
| ~~AS9~~ | ~~CT60-02, CT60-04 (decision 7)~~ **Shipped 27 Dec** (`5d24d7b`, PR 235, #463); its one live write, the waiting cinema films, was not needed: the owner settled them by tap on 28 Dec | 🟡 ~1 day | Opus 5.5 `high` | GPT-5.6 Sol High |
| ~~AS10~~ | ~~AI58-02, AI58-03~~ **Shipped 25 Dec** (`80708c0`, PR 229, #456); the first real failure row read when one happens | 🟢 ~½ day | Opus 5.5 `medium` | GPT-5.6 Sol Medium |
| ~~AS11~~ | ~~DS57-04, DS57-05~~ **Shipped 27 Dec** (`0e56347`, PR 233, #461); the first real run of the keep-by-kind step read back after 1 Jan 04:30 UTC (expected: one copy deleted, 11 Dec's by hand); the wrapper's first real use was AS8's two writes, 27 Dec (#464) | 🟢 ~½ day | Opus 5.5 `high` | GPT-5.6 Sol High |

**About 8 days of agent work** by the roadmap's sizes, plus 30–60 minutes of gate per batch.
**Not batches:** CR56-03 (one London-time helper) is deferred until the next feature that needs a
London day, or any clock-change defect (next change 28 Mar 2027). DS57-06 (the backups listed on
the public repo) is decision 3. AI58-04 is an owner action with a date (`OWNER-ACTIONS.md`).

*Why those settings.* Deep wherever a failure is silent or touches what a person may see: AS1 and
AS2 change the 08:00 and 03:00 jobs and the daily check; AS5 changes what the model is told and
what members read of each other; AS8 and AS9 decide which film a fact belongs to. `xhigh` where a
batch deletes live rows or adds a table: AS6's erase, AS4's price table. AS7 is text edits and one
CI step; AS10 is one function's error mapping, proved by R3's probe.

**How each lands:** its own `feat/` or `fix/` branch from a green `main`, a pull request, CI's seven
jobs green, a fast-forward merge (`phase-closeout.md`), then production health on the merged SHA
with `db: ok`. **Each batch ships its own guards** (the roadmap's section e lists fifteen). **From
AS3 on, any batch whose acceptance names a screen** closes out only after a harness screenshot at
390 × 844, light and dark, has been read (AS3 builds the helper). **Live data steps** stop for the
owner's word with the row count, as `group-start.md` requires.

*Choices made while drafting, open to the owner's overrule.*
- **Sitting order:** the 08:00 job first (it carries every other alarm), then the sale check, then
  the names guard while it is cheap; deals before members because AS3 builds the close-out
  screenshot every later screen batch uses.
- **CR56-01 stays in this group**, not the fast lane: the owner did not ask for one, and no harm
  has happened (45 of 47 checks ok on 24 Dec).
- **R3's proved hypothesis joins AS1** rather than a row of its own: the same unguarded front half
  of the same job.
- **AS5 assumes decision 1's recommendation (disclose).** If the owner narrows instead, add about
  half a day and re-read AS5's first criterion.
- **No history rewrite in AS7** (decision 2); a rewrite is the owner's alone.

### ~~AS1 — The morning job carries on, and someone outside it notices~~ 🟡 **shipped 25 Dec (`eff7af2`, [PR 226](https://github.com/CraigR973/mcu-app/pull/226), #453)**

CR56-01 (Medium), with R3's hypothesis as the synthesis proved it; DS57-02 (Medium); UX62-04 (Low).
One person's failing read in the daily Needs you push escapes the reminders pass, and any of the
sixteen daily checks raising stops the checks after it; both run before the 08:00 job's first
commit, so the whole morning stops, and Home says "hasn't run" only after 26 hours, on read.

- **Each person in the daily push is guarded:** a failure is logged, counted on the reminders
  heartbeat, and the next person is pushed. Test: one of three people's read raises; the other two
  are pushed and the job carries on.
- **Each daily check is guarded:** a raising check becomes its own App row naming the check and
  the exception's type (never its text), and the rest run. Test: the key check raises; the
  cinemas, shops and TMDB checks still run and are recorded.
- **The push and the check are named guarded steps** of the 08:00 job, their failures on the beat
  (amends #384: the job's own queries may stay unguarded).
- **A watcher outside the job:** the eBay job (its own service, every two hours) pushes the admin
  once when the reminders or daily-check beat is older than 26 hours. Test: an aged beat pushes
  once, a fresh one does not, a second run does not push again.
- **The admin's own rows speak to them:** "Check this scheduled job in Railway", "Your phone is not
  getting notifications"; names stay for "Waiting on others". A component test.
- Full gate and E2E; after deploy, health and readiness on the merged SHA; read back the next
  08:00 beat.

*Shipped (#453): each person and each check runs inside its own savepoint; a raising check is the
row `check:failed:<name>`; "daily push" and "daily check" are named guarded steps on the beat; the
eBay job pushes the admin once past 26 hours (`services/morning_watch.py`); the admin's rows say
"Check this scheduled job in Railway." and "Your phone is not getting notifications." All met but
the last criterion's read-back of the next 08:00 beat, which waits for 25 Dec 08:00.*

### ~~AS2 — The sale check says when it stops~~ 🟢 **shipped 25 Dec (`112870d`, [PR 227](https://github.com/CraigR973/mcu-app/pull/227), #454)**

DS57-01 (Medium), MK61-04 (Low). The 03:00 job beats before the sale check runs; the freshness
check cannot fire for a shop deal; Arrow's sale is read to the 5-page cap every night (120 deals =
two listings × five pages × twelve), with no stop reason.

- **The sale check beats after it runs**, with per-shop kept counts, and is listed in
  `heartbeat.SCHEDULED` so the CI pin covers it.
- **A daily row per sale shop:** fails when a shop that kept deals in the last week keeps none for
  two nights running.
- **The shop branch of the freshness check** compares against the last sale run, not the page's own
  two-day window. Its test covers a shop deal, not only eBay.
- **A stop reason at the cap:** "stopped at the 5-page limit; the sale may be longer" when the last
  allowed page still gave new cards, counted in the shop's row. Raising the cap is the owner's
  (#438). Tests for each path; reverting the beat's order fails one.

*Shipped (#454): the `sale-check` heartbeat, written after the check, the ninth in
`heartbeat.SCHEDULED` (`inside:cron-scrape`, 26 hours), carrying each sale shop's kept, found,
pages, page limit and empty nights; the row `sale:<shop id>` (kept deals in 7 days, none in the last
2 nightly runs); the freshness check's shop half names shop deals on the page that the last
completed sale run saw none of; "Stopped at the 5-page limit; the sale may be longer." with the
limit unchanged. Moving the beat before the check fails 2 tests. All met, the limit counted in each
shop's entry on the beat rather than as a Home row (a choice in #454); the first production beat is
read back after 26 Dec 03:00.*

### ~~AS3 — Deals show what they are, and close-outs see a phone~~ 🟡 **shipped 25 Dec (`d5f05d9`, [PR 228](https://github.com/CraigR973/mcu-app/pull/228), #455)**

MK61-01, MK61-03, UX62-01 (Medium); MK61-05, MK61-06, MK61-07, UX62-03 (Low). 264 of 287 live sale
cards draw the placeholder though all 287 store the shop's picture; titles are cut to one line; a
different film was pushed as a 61% eBay deal on 24 Dec; a yearless shop title linked a namesake.

- **The close-out screenshot, first:** a helper in `apps/e2e` that saves a harness screenshot of a
  named screen at 390 × 844, light and dark; a line in `batch-verify.md`: any batch whose
  acceptance names what a person sees reads one before close-out. Used here on Deals.
- **A shop deal draws its stored picture** when it has no film poster (lazy, no referrer, the
  placeholder on error); titles wrap to two lines. A web test; the screenshot shows pictures.
  OWNER-ACTIONS §1e is ticked again only when the owner's phone shows them.
- **The eBay subtitle rule reads past a format word** ("3D") when the film has no 3D release. Tests
  with the 24 Dec title and with a genuine 3D Blu-ray of a film that had one; both join the
  wrong-product tests.
- **Equal yearless matches stay unmatched** (#151). A test with the 24 Dec namesake pair.
- **The members' estimate is dated** ("checked 29 Oct – 24 Dec") in the summary and on Home.
- **While Wanted is empty:** one line on Deals and Wanted ("Nothing is on Wanted, so only upgrades
  are searched"), and the sale-season push says so and opens Deals. Whether to use Wanted again is
  the owner's.

### ~~AS4 — A "was" price the app has seen~~ 🟡 **shipped 27 Dec (`5e68831`, [PR 232](https://github.com/CraigR973/mcu-app/pull/232), #460)**

MK61-02 (Medium). Every shop "was" gets a struck price, a green badge and the sort; all 135 Arrow
deals compare against RRP; of 4 live deals with recorded earlier prices, 2 are the shop's everyday
price. As recommended (the owner may choose otherwise):

- **RRP is said as "RRP £x"**, with no strike and no badge; Arrow's multibuy is named on its cards.
- **A badge only when the app has seen the higher price** at that shop in the last 28 days;
  otherwise "the shop says was £x". "At this price since <date>" once unchanged for 28 days.
- **One price a night per sale address**, in a small new table (a migration; the guarded grant
  block for `mcu_readonly` and `mcu_backup`); the sort uses backed percentages only.
- Tests for each label; reverting the badge rule fails one. Extends AG6 (#399) to shops.

### AS5 — A member's first week 🟡 *(decision 1)*

PV59-01, UX62-02, AI58-01 (Medium); AI58-05, UX62-05, UX62-06 (Low). Every signed-in person reads
every other's last ten diary entries with ratings, wants and loans, and setup says "your own watch
history"; the assistant's prompt still says "exactly two people" and offers a member wants and price
limits; a friend's page reports, as a shortfall, actions no member has; an empty diary is explained
to nobody.

- **Disclosure (decision 1):** one line in setup and the Letterboxd step ("everyone using the app
  sees what you watched and your ratings") and on the Privacy page. The highlights read stops
  returning per-person ratings and "not rated by" names no screen shows.
- **The person page words a member's sections by access** (no "wants nothing yet" or "added no
  copies" for a member); Recent activity drops the admin's housekeeping for everyone but the admin.
- **A role-aware prompt:** who is asking and their access (no wants, money hidden and said as
  hidden, not missing); "exactly two people" and the owners' names dropped; the allowance said as
  questions, resetting at London midnight. Tests assert the member paragraph.
- **An empty diary is named:** a sync with a username that reads 0 entries keeps that on the
  person, shown on their Watch history and to the admin on the People screen.
- **The phone notice names the morning reminder first.**
- **Guards:** AK2's e2e member walk extends to the person page and Recent activity; two member asks
  join the canary (the capability ask, a want), run once on the branch at the owner's word (~$0.08).

### ~~AS6 — Being told, and able to leave~~ 🟡 **shipped 25 Dec (`71e33cd`, [PR 231](https://github.com/CraigR973/mcu-app/pull/231), #458)**

PV59-03 (Medium), PV59-04 (Low). The only Privacy page is about eBay; there is no remove; pausing
keeps every row and leaves the person in Home's rows; a diary question's `RESTRICT` key blocks a
hand delete; no retention rule.

- **A members' section on the Privacy page**, linked from setup and You: what is held, who sees it,
  where it goes (Anthropic for assistant questions; the weekly encrypted copy, per decision 3), how
  to leave, and that copies age out with the backups.
- **"Remove and erase" for the admin on the People screen:** a dry-run count per table, then one
  audited transaction (questions reassigned or deleted first). Each real use at the owner's word.
- **Paused and removed people** leave Home's rows and the activity feed.
- **A runbook line:** after a hand fetch is applied, keep the plan file, delete the intermediates.
  The 18 existing files go at the owner's word.
- Tests: the erase's dry run and transaction on a seeded person; a paused person absent from Home.

*Shipped (#458): the dry run reads its plan from the schema and counts other people's rows; the
erase runs at its exact counts in one transaction with one audit row of counts, access and id;
it needs a pause first and stops on an open loan. No migration. Never run on live data.*

### ~~AS7 — Names out of public files, and a guard~~ 🟢 *(decision 2)* **shipped 29 Dec ([PR 243](https://github.com/CraigR973/mcu-app/pull/243), `92144fa`, #468); its secret is the owner's to add**

DS57-03, PV59-02 (Medium). Members' first names, beside what the app said of them, in `STATUS.md`
(7 lines), `DECISIONS.md` (2), this ledger (2) and four web and shared test files, since 23 Dec.

- **Roles replace the names** in those records; invented names in the fixtures; the agent
  instructions' opening ("a private, two-person … app") corrected.
- **A CI step** reads the names from a repository secret (the owner adds it, one command) and fails
  on a match in a change's added lines, printing the file and line number, never the name; an
  allow-list for a name that is also a common word.
- **No history rewrite** (a destructive operation, the owner's alone).

### ~~AS8 — Sets and disc pages agree with what is owned~~ 🟡 *(decisions 6, 8)* **shipped 27 Dec (`87e0bc6`, [PR 234](https://github.com/CraigR973/mcu-app/pull/234), #462); two of its three live writes ran 27 Dec at the owner's word (#464), and the owner refreshed the sets on 28 Dec**

CT60-01 (Medium); CT60-03, CT60-05, CR56-02 (Low). 7 memberships missing in 7 of the 40 sets, all of
5 owned films, each missing from every set it belongs in, with no reason recorded; 3 4K copies show
a Blu-ray's specs after a format change; AR2's rule edges; the specs rule's own title key.

- **First step, at the owner's word (decision 8):** read the 5 films' TMDB records inside Railway's
  environment (`railway run`, reads only) and say which of the refresh's drop rules took each.
- **The refresh records why** it dropped each credit of an owned film; **a check** in the refresh and
  the daily check names an owned film credited to a set's person but missing from the set. Then the
  cause is fixed and the sets refreshed at the owner's word, at the dry run's counts.
- **A format change** (4K ↔ Blu-ray ↔ DVD) forgets the page fields and re-queues the copy; the
  3 copies re-queued at the owner's word. A test per door.
- **AR2's rule anchored:** "Self" as a whole segment, plus "Interviewee", "Presenter",
  "(archival)", "Myself"; "Future Self" and "Self-Made Man" stay. Tests from R5's 30 names.
- **The specs rule's title key is built on `title_key.fold`**; the guard widened to "no title
  compared outside `title_key`", with named exemptions; the queue dry-run before and after.
- **Box-set labels (decision 6):** discs that disagree inside one box show no label; a later page
  for such a disc follows the rule. The write clears 31 labels in 4 boxes, at the owner's word.

### ~~AS9 — Cinema listings find their film~~ 🟡 *(decision 7)* **shipped 27 Dec (`5d24d7b`, [PR 235](https://github.com/CraigR973/mcu-app/pull/235), #463); its live write, the review films, was not needed: the owner settled them by tap on 28 Dec**

CT60-02 (Medium), CT60-04 (Low). Three listings this week sit apart from their verified film ("The
IMAX Experience", "(IMAX)", a studio's possessive); review films are counted nowhere, the oldest
since 21 Nov; Vue's after-midnight showings are dropped (7 of the last 10 `partial` runs).

- **Three title rules**, tested on the three listings.
- **A listing joins a verified film** when its cleaned title and date window match exactly one
  verified film showing at another cinema.
- **Review films older than a week** on the admin's Needs you and in the daily check.
- **The 9 open review films settled by decision 7's rules** through the app's own path, at the
  owner's word at that count (87 more have ended and need nothing).
- **Vue's early hours:** a showing listed under the requested day up to the early hours of the next
  is kept under its real date. A fixture of one 00:30 showing.

### AS10 — The assistant says what happened 🟢

AI58-02 (Medium), AI58-03 (Low). A reply stream that drops midway escapes the chat loop with no
usage row and the daily check stays green; a mid-stream overload, a spend limit, a tier cap and
billing all read "the admin has been told".

- **A transport error in the stream** becomes a recorded connection failure (the person's wording
  unchanged). A test drops a stream after its first words.
- **The error's own type is read before the status**, so a mid-stream overload says "try again in
  a minute"; spend limits and billing are named in the admin's row.

### ~~AS11 — Live writes and backups by tool~~ 🟢 **shipped 27 Dec (`0e56347`, [PR 233](https://github.com/CraigR973/mcu-app/pull/233), #461)**

DS57-04, DS57-05 (Low). Of five hand-run live writes on 23–24 Dec, 2 left an audit row; the backups
keep the newest 8 of any kind, so they reach back 23 days, not eight weeks.

- **One wrapper for a hand-run live write:** refuses unless the last backup is under a set age or a
  named snapshot is given, refuses a dry-run hash or count that differs, writes one `admin_actions`
  row with the owner's words and the counts. Tests for each refusal.
- **Backups kept by kind:** the newest 8 scheduled copies plus the newest 3 hand copies; one line
  in `docs/restore-runbook.md`.

## Group AT — one list for movie night, approved 30 Dec (#474)

The owner asked for it in chat: one big list to add to and upvote, any film, the dealt ten only as
inspiration, no jump away from a film's page, and no morning-after question, since logging is done
on Letterboxd. Two releases, in order.

### ~~AT1 — the film page stays put, and nothing asks "Did you watch it?"~~ **shipped 30 Dec (`46c913c`, [PR 249](https://github.com/CraigR973/mcu-app/pull/249), #474)**

- Adding to a night from a film's page, owned or not, stays there: "Added to …" with a link to the
  night. Starting a night from there does the same.
- No "Did you watch it?" anywhere, for a night or a cinema trip: Home, Needs you, the night's page,
  the trip's page. Its routes answer 404 and no diary entry is written by a night or a trip.
- Nothing is dropped from the database, and earlier viewings stay.
- The full gate and the end-to-end job pass.

### ~~AT2 — one big list~~ **shipped 30 Dec (`fff7182`, [PR 250](https://github.com/CraigR973/mcu-app/pull/250), #474); phone check is the owner's**

- The movie night tab opens on one list everybody shares. Adding any film (shelf or not) is first
  on the page; adding one already listed is an upvote; a tap upvotes or takes it back; one a person
  per film; upvotes show who.
- The dealt films are under "Stuck for ideas?" and join the list only when someone adds one.
- "Plan a night" is optional and ranks the list by the upvotes of whoever is coming. Anyone going
  can make the final pick. Matching, "I'm done" and the closest films are gone.
- A film's page says "Add to the list" and stays.
- A person's upvote clears when the film next appears in their diary.
- Past suggestions start the list with their suggester's upvote only; dealt films do not. Old picks
  stay private. Old nights and their data are kept.
- Phone screens at 390 × 844, light and dark, read before close-out; the full gate passes.

## Group AU — a list per night, and watchlists, approved 30 Dec (#475)

The owner asked for it in chat after using the one shared list. Two releases, in order.

### ~~AU1 — a night ends by its date, and Add says what it adds~~ **shipped 30 Dec (`96ab75b`, [PR 251](https://github.com/CraigR973/mcu-app/pull/251), #475)**

- Every open night closes at six the morning after its planned day, or after the day it was started
  when it has none, or after it was settled on if that came later.
- The movie night list opens its search from a button reading "Add a film", focused and ready.
- The full gate and the end-to-end job pass.

### ~~AU2 — a list per night, past nights and watchlists~~ **shipped 30 Dec (`052a6b9`, [PR 252](https://github.com/CraigR973/mcu-app/pull/252), #475); phone check is the owner's**

- Each night has its own films and upvotes; nothing is shared between nights unless copied.
- A film's page names the night it adds to; with several coming up it asks which; with none it
  offers a watchlist or planning a night. It stays on the page.
- Past nights open, show their list, and copy to a new date with people, films and upvotes.
- Watchlists: made with one or more other people, seen only by them; anyone on one adds and removes
  films; its maker chooses the people. A night shows each as an expandable section to add from.
- The films on the shared list become a watchlist for the people on it. Nothing is dropped.
- Phone screens at 390 × 844, light and dark, read before close-out; the full gate passes.

### ~~AU3 — a copied night starts with no upvotes~~ **shipped 30 Dec (`1bfad4c`, [PR 253](https://github.com/CraigR973/mcu-app/pull/253), #476)**

- Copying a past night brings its people and films, and nobody's upvotes.
- A copied film stays on the list with no upvote on it, and can be upvoted, taken back and chosen.
- A film watched since the old night does not come across.
- The full gate and the end-to-end job pass.

### ~~AU4 — choose which films a copied night brings~~ **shipped 30 Dec (`b8446f9`, [PR 254](https://github.com/CraigR973/mcu-app/pull/254), #477)**

- "Copy to a new date" lists the films that can come, all ticked, with "Select none" and "Select all".
- Only the ticked films are on the new night.
- The full gate and the end-to-end job pass.

## Group AV — the delta review's fixes, approved 31 Dec (#478)

The owner's go, in chat, on the delta review of 31 Dec ([PR 255](https://github.com/CraigR973/mcu-app/pull/255),
findings D63-01 to D63-06). Three releases, in this order, each closed out before the next is merged.

### ~~AV1 — a year anywhere in a listing's title (D63-01) · Opus 5.6 `xhigh`~~ **shipped 31 Dec (`5715f8f`, [#256](https://github.com/CraigR973/mcu-app/pull/256))**

- A listing whose title names another film's year anywhere after the film's name is refused, by the deal
  scan, the usual price, the used prices, the valuations and a person's own price target.
- A year beside a word about the edition or the disc's release is still not read, and a series is exempt.
- Measured on real listing titles before it ships; every right disc it refuses is named.
- The full gate passes.

### ~~AV2 — movie night's loose ends (D63-02, -04, -05, -06) · Opus 5.6 `high`~~ **shipped 31 Dec (`f330597`, [#257](https://github.com/CraigR973/mcu-app/pull/257))**

- Copying a night leaves out the film it settled on, and anyone on the night can take off a copied film
  that has no upvotes.
- A night from before 30 Dec shows the films people put forward, and they can be copied.
- Between midnight and six a night still running is not filed as past: a film's page can add to it. A
  night started in those hours says when it closes.
- Anyone can leave a watchlist. If its maker goes, whoever has been on it longest takes over. Being added
  is a line on Home, no push. The Privacy page says who sees a watchlist.
- No migration. Phone screens at 390 × 844, light and dark, read before close-out; the full gate and the
  end-to-end job pass.

### ~~AV3 — the names guard and ordinary words (D63-03) · Sonnet 5.6 `medium`~~ **shipped 31 Dec (`8c76ba0`, [#258](https://github.com/CraigR973/mcu-app/pull/258))**

- The guard can be given every member's name without failing on ordinary code, including a name that is
  also an ordinary word; that name written as a name still fails it.
- Proved with invented names in its tests, and by hand over everything since 24 Dec with the real ones.
- `OWNER-ACTIONS.md` gives the instruction that works.
