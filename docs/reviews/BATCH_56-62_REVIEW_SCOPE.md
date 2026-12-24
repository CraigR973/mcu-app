# Batches 56–62 — full-app review (wave 3)

Opened 24 Dec 2026, a week before it was due (1 Jan, `DECISIONS.md` #418). Reviewed SHA `dce0a19`
(`dce0a197ca631056ee1ce29d7a3b7551294bd38d`): production's `/api/v1/health` and the web's
`version.json` both reported it at check-in (15:59 GMT); `/api/v1/health/ready` read `db: ok` with
push, AI, eBay, TMDB and Brave configured; `main`'s CI is green on it.

- **Since wave 2** (`1668071`, 16 Nov): 206 first-parent commits; 595 files under `apps/` and
  `packages/` (+62,029 −6,979); 14 migrations (079–092); decisions #381–#450.
- **Since the delta review** (`6d0d712`, 15 Dec): 77 commits, PRs 200–224, 276 files (+32,011
  −4,607), 6 migrations (087–092), decisions #418–#450.

## The app, in one screen

- **Who, and the job.** Six people. The admin (builds and runs it) and the shelf keeper (full
  access) since September; **four members since 18–19 Dec**, who browse the collection, ask to
  borrow, join movie nights and cinema trips, and see no prices beyond the stored collection
  figures (#428). An installed web app on phones. The job: what is owned and where (1,949
  copies), who has one on loan (2 open), what to watch together, what is on at the cinema (10
  venues), and what to buy at a fair price.
- **Decisions it makes for them.** Which film and edition each copy is, and which film each
  screening is; each disc's page and specs, now partly **settled by rule** (#406, #439); which
  diary lines are which film (AI5, applied to new people's imports); what each actor's and
  director's set holds (**AR2**, #450); whether a price is a deal (**AP1**'s sale pages, eBay, the
  shops); what each person's Needs you holds and **the daily push** that names it (**AQ**,
  #444–#447); when a movie night or trip closes and who is asked "Did you watch it?" (AL, AN, AO).
- **What it changes outside itself.** Web push to phones and a calendar feed. Reads TMDB, eBay,
  Brave, Blu-ray.com, the shops, the cinemas' listings and Anthropic's Models API (daily, free,
  AK1). Selling is a pre-filled eBay link; no money moves.
- **Data and how sensitive.** PIN hashes, setup links (hashed), **six people's watch histories
  (3,186 watches; 774 imported for members since 19 Dec)**, diary questions, assistant chats,
  loans with borrowers' names, push subscriptions, eBay tokens (encrypted). Personal, not
  special-category, and **now held about people other than the two owners**. The repo is public
  (since 10 Nov, kept so on 16 Nov), so every committed report is written for publication.
- **AI.** One assistant (Claude Sonnet 5 through the Anthropic SDK; read tools and confirmed
  write tools; a member's tools strip money and withhold adding wants). 29 model calls ever,
  $0.23; 4 since 15 Dec (2 by members).
- **Where it runs.** Neon (216 MB), Railway (the API and five cron jobs: specs 02:00, shops and
  the sale check 03:00, values 04:00 on set days, reminders, the daily push and the cinema
  programme 08:00, eBay every two hours), Vercel (the web app, a PWA).
- **What has gone wrong since wave 2.** A rejected assistant key found only when someone asked
  (7 Dec, D55-01 → AK1); 101 Films' sale cards saved without pictures (#442 → #443); a phone said
  to be broken when it was not (#429); one person never opening a night blocked everyone's match
  (AL4); a flaky push test (PR 221). Five hand-run writes to live data on 23–24 Dec (#439,
  #441, #442, #443's re-run, #450), each at the owner's word, from inside the live container.

## The panel

| Batch | Pass | Lens | Prefix | Model · effort |
|---|---|---|---|---|
| 56 | R1 | Code and architecture | CR | Opus 5.5 · high |
| 57 | R2 | Data, security and ops | DS | Opus 5.5 · high |
| 58 | R3 | AI and LLM engineering | AI | Opus 5.5 · high, paid probe |
| 59 | R4 | Members' privacy and data protection (new) | PV | Opus 5.5 · high |
| 60 | R5 | Catalogue integrity, with cinema identity | CT | Opus 5.5 · high |
| 61 | R6 | Prices, value and deals | MK | Opus 5.5 · high |
| 62 | R7 | Product and UX, six-person scorecard | UX | Opus 5.5 · high |

Order: the pack (Sonnet 5.5 · high), then R1 → R7 one at a time, then the synthesis (Opus 5.5 ·
extra-high). Nothing at max. Finding IDs take the batch (`CR56-01` … `UX62-10`); reports go to
`docs/reviews/BATCH_<n>_<NAME>.md`.

**Why each lens is here, and the change it weighs most.**
- **R1 code:** 206 commits since this lens last looked. The night and trip state machines (AL,
  AN, AO), the shared Needs you rules behind both the page and the daily push (AQ), London-day
  windows across the clock change (AO1's 06:00, AR1's day before, AN2's morning after), AP1's page
  guards; revert-the-fix probes on the ten riskiest fixes since 16 Nov.
- **R2 data, security and ops:** would a failure reach anyone: the daily push, the sale check
  inside the scrape job, the model check. The five hand-run live writes (backup first, dry-run
  hash, audit row, a way back). Grants for migrations 087–092; backups over them; Railway logs
  and the crons (the token works again).
- **R3 AI:** the assistant as a member meets it (tools withheld, money stripped, message cap);
  whether AK1's morning check says each failure truly; the model's move trigger (#419). The
  canary once, and one member-role probe.
- **R4 members' privacy (new; the catalogue's candidate lens):** catches harm no other lens owns:
  what each person can see of another's watches, ratings, questions, phone and chats; what
  leaves the app (the public repo, logs, push text on a lock screen, backups); what pausing or
  removing a person takes with them. #421 (fetching a new person's diary by hand) is settled and
  not re-argued: only its data minimisation is checked.
- **R5 catalogue:** #439's 33 rule-settled disc pages (each one's year check since 23 Dec); AR2's
  233 removals and the 24 Dec refresh against the rule, Gary Oldman's new set and Claude Rains's
  removed one; AR1's "completes <set>" claims; the members' imported watches; trips' films.
- **R6 prices and deals:** AP1's 256 deals from three shops. Is each "was" price a genuine earlier
  price by UK reference-pricing guidance (Arrow's RRP reader; the flat-price rule relaxed twice)?
  101 Films' borrowed pictures; "(BLU)" and "Dual Format" called Blu-ray; owned 4K upgrades kept;
  the members' read-only collection figures (#428).
- **R7 UX:** one story across the passes. Home and Needs you after AQ2–AQ4 and AR1; the rebuilt
  movie night and trips; the member's wording (AK2); phone width, light and dark. A six-person
  scorecard (admin, keeper, four members), kept in scratch.

**Considered and rejected.** Cinema listings on its own (identity in R5, the feed's health in
R2, as in wave 2). Statistics (no claims of effects; usual prices are R6's). Coaching, strength,
sports medicine (no training or health data). Money and the ledger (no money moves). Performance
and the PWA (R7 and R1). Privacy folded into R2 (the cheaper option: one pass fewer, but R2
reads operations, not what one person sees of another).

## The five questions

1. Is it correct and safe?
2. Is it honest with its user: does what they read match what the app decided and what the data
   shows?
3. Is it doing its job for each person: knowing what is owned, finding it, borrowing it,
   watching together, going to the cinema, buying well?
4. Would a failure be noticed, by the app, by the admin and by the person it affects?
5. Can it be run and changed cheaply: complexity, cost, data, hosting?

**Weight most:** Groups AK, AQ, AP (AP1), AR (AR1, AR2) and the Disc specs settled by rule (#439);
the first members' real use; whether a failure reaches the person it affects; wave 2's 32
findings and the delta's 4.

## Live state at check-in (24 Dec, read-only)

- **The UX lens sees about six days of member use (18–24 Dec), not the fourteen #418 planned.**
  What the members did, as the rows show it: 774 watches imported, none logged by hand; 3 diary
  cards answered (24 Dec); one assistant question (19 Dec: two model calls, $0.019); two members
  invited to the 28 Dec cinema trip, both going (replied 19 Dec). (Corrected after the pack: the
  check-in said two assistant asks.) Reads leave no row, so how often a member opens the app is unknown.
- **The rebuilt movie night has never run for real:** the last night was started on 6 Nov; AL1–AL5
  and AO1 shipped 19–22 Dec.
- **Two of the four members' phones have received nothing since 20 Dec** (daily check, 24 Dec
  08:03); 10 pushes to members suppressed since 18 Dec. AQ3 shows it to them, not on the admin's
  Home.
- Jobs: all nine heartbeats healthy (24 Dec); 45 of 47 daily checks ok (the two are the phones
  above); the weekly backup and its drill ran 23 Dec. Neon 216 MB.
- One owner action now settled by evidence: the first member's three diary cards are answered
  (last on 24 Dec), the only step left in "Close the first member's onboarding".

## Pre-review findings (each labelled; each seeded into a named pass)

- **P1 — observed: members' first names, with what the app says of them, are in public tracked
  files.** Whose phone gets nothing and who has questions to answer, in 7 lines of `STATUS.md`, 2 of
  `DECISIONS.md` and 2 of the ledger, and as fixtures with a live date in 3 web tests. Wave 2's
  rule kept names out of review reports only. → R4, with R2.
- **P2 — observed: the rebuilt movie night and the trip flow have almost no real use to judge**
  (above). → R7 and R1 judge them from the code and a walk, and say so.

## Decisions at scoping (the owner, 24 Dec, 16:10 GMT: "Go as recommended")

1. **Panel:** seven lenses, wave 2's six plus members' privacy (R4, Batch 59, a new lens written
   from the skill's lens template); one pass at a time.
2. **Production access:** read-only, as below.
3. **Paid cap:** $0.50 for the wave (#418): the assistant canary once and one member-role probe in
   R3, about $0.20 in all.
4. **Batch numbers:** 56–62, the next free numbers in `docs/phase-batches.md` (49–54 were wave 2;
   55 the delta review's `D55-` findings).
5. **Unattended run, starting now:** one orchestrator session starts each step as a linked
   session, one at a time; each step paces itself on the 5-hour window and resumes itself after
   the reset; the Mac is held awake for the run. Expected to finish early on 25 Dec.

**Production access:** the database only through `mcu_readonly` with
`src.scripts.live_sql`, projected and windowed, credential tables counted from
`pg_stat_user_tables`, never selected. Railway only through read-only CLI calls (`deployment
list`, `logs`, `config plan`), plus `railway run` for the canary, whose chat lives in a
throwaway local database. Outside services by reads only, logged per call: TMDB ≤ 100, eBay
Browse ≤ 50, shop and cinema pages ≤ 20, Brave 0 (paid credit), Letterboxd 0. No write to live
data, no Railway or Vercel change, nothing sent to anyone.

**Paid cap:** $0.50 for the whole wave (#418): the canary once (about $0.08, it stops at $0.25)
and one member-role probe in R3 (at most $0.15). Anthropic's key is read only inside `railway
run`, never printed.

## Live constraints

- No protected window (the 28 Dec cinema trip is not a freeze). The owner may build on `main`
  meanwhile: every pass judges `dce0a19` from the review worktree.
- Claude Pro: the week at 62% at check-in (resets Sun 27 Dec, 17:00 GMT); the 5-hour window at
  34% (resets 18:40 GMT). Each step runs to the 5-hour limit and resumes itself after the reset;
  above 85% of the week it finishes its section and stops until the weekly reset.
  **Raised to 90% by the owner at 19:25 GMT on 24 Dec** ("Yes, up to 90%"), for every step left in
  the wave, so the synthesis could land the same night.
- The repo is public: roles, not names, in committed text; the scorecard, screens and extracts
  stay in scratch. The Mac is held awake for the run, lid open.

## Guardrails

The skill's `RULES.md` and the hard rules in `docs/agent-commands/review-wave.md`, as they apply
here: read-only; never `cd`; the database only through the read-only role, never
`DATABASE_URL`; tests with `env -u DATABASE_URL`; no personal data committed; one step at a time.
A fix found mid-review ships only as its own small batch through the normal gate, at the
owner's yes. Questions for the owner, the keeper or a member are first dry-run against explicit
rules, read-only (#407): "N settle by rule, M left for you".

## Paid-call log

| When (UTC) | Pass | Purpose | Model | Tokens in / out | Cost |
|---|---|---|---|---|---|
| 24 Dec 17:02 | R3 | the assistant canary, once (9 calls, 5/5 pass; throwaway local DB) | claude-sonnet-5 | 35,853 / 1,280 | $0.0845 |
| 24 Dec 17:06 | R3 | member-role probe, 5 asks in 4 chats as a seeded member (6 calls; throwaway local DB, reads read-only) | claude-sonnet-5 | 18,582 / 999 | $0.0472 |
| | | **Wave total** (cap $0.50; R3's stop $0.40) | | 54,435 / 2,279 | **$0.1317** |

## Outside-call budget (final, 24 Dec, at the synthesis)

| Service | Cap | Used | By |
|---|---|---|---|
| TMDB | 100 | 0 | — |
| eBay Browse | 50 | 0 | — |
| Shop and cinema pages | 20 | 0 | — (R6 read two robots files and legal sources as documentation) |
| Brave | 0 | 0 | — |
| Letterboxd | 0 | 0 | — |
| Anthropic (paid) | $0.50 | **$0.1317** | R3: the canary once, one member probe |

Uncapped and logged (LAUNCH rule 5): read-only `gh` calls (R1 5, R2 8, the synthesis 1); primary
sources read as documentation (R2, R3, R4, R6); one unauthenticated GitHub request for the
artifact list's status (R2, and again at the synthesis). `railway run` once, for R3's canary and
probe; Railway's read-only `deployment list` and `logs` (R2, R6). No production write anywhere.
