# Batch 57 — Data, security and operations review (wave 3, pass R2)

**Pass R2** · reviewed SHA `dce0a19` (`dce0a197ca631056ee1ce29d7a3b7551294bd38d`) · lens: security and
site-reliability engineer · read-only · paid calls: none · 24 Dec 2026.

## 1. Summary

Grade **B+**. Rights, grants and secrets are sound with six people; the weak point is the watching:
two failures would reach nobody, and the app's only alarm lives inside the job it guards.
1. **Correct and safe:** yes. Every column migrations 079–092 added is readable by both roles; the
   56 withheld columns are exactly the credential tables and columns; refresh tokens rotate.
2. **Honest:** a stopped sale check would read as "no deals today" (DS57-01).
3. **Doing its job:** backups run weekly and open, but reach back 23 days, not 8 weeks (DS57-05).
4. **Would a failure be noticed:** not for the sale check (DS57-01), and not for the 08:00 job
   itself, whatever stops it (DS57-02); see the table below §2.
5. **Cheap to run:** 216 MB of Neon's 1 GB; nothing stops names entering the public repo
   (DS57-03), and live writes rely on habit (DS57-04).

## 2. Findings (6: 0 High, 0 Med-High, 3 Medium, 3 Low)

### DS57-01 — Medium — The nightly sale check can stop finding deals with every check green
- **Evidence:** implemented — the 03:00 job (`scripts/daily_scrape.py`) beats the `scrape` heartbeat
  *before* it runs AP1's sale check, so the beat says "ran" whatever the sale check then does. A
  sale check that throws sets exit code 1, which only Railway sees; a shop whose sale page answers
  with nothing usable is reported on a log line and leaves the exit code at 0 (by design, so
  Powerhouse's stale page does not turn every night red). The one check that could notice,
  `deals:freshness`, counts deals that are *on the page* and older than two days; a shop deal
  leaves the page two days after it was last seen (`models/deal.live_deal`, `SHOP_DEAL_FRESH_FOR`),
  so for shops the two conditions cannot both hold. Its only test exercises an eBay deal.
  computed — all 293 shop deals carry no expiry; evaluating the page's rule and the check's rule at
  27 Dec 08:01 with no sale run after 24 Dec: the page would show 0 of today's 287 shop deals and
  the check would count 0. observed — the per-want shop search, the other half of the same job, has
  written `attempted 0` every night since 25 Nov (the Wanted list is empty, so that is truthful),
  and nothing says so either: the same "ran, nothing done" shape.
- **What the user or operator experiences:** if a shop moves its sale page, or the sale reader
  breaks, the Deals page empties over two days and reads as "no deals today". The admin's daily
  check stays green; no push; the cause sits in a Railway log nobody reads. AP1 is three days old
  and the most-changed reader in the app (#440, #442, #443 in two days).
- **Fix and cost:** small. Give the sale check its own beat after it runs, with per-shop kept
  counts; a daily check row per sale shop that fails when a shop that kept deals last week keeps
  none for two nights; rewrite the shop branch of `deals:freshness` to compare against the last
  sale run rather than the page's own window; one test per path, reverted-fix proof. About two
  hours. Add the sale check to `heartbeat.SCHEDULED` so the CI pin covers it.
- **Where it goes:** new row in the remediation group, after CR56-01.

### DS57-02 — Medium — Nothing outside the 08:00 job notices when the 08:00 job does not run
- **Evidence:** implemented — the daily check, the push that carries its alerts, and the reminders
  all run inside one Railway cron service (`cron-reminders`, `scripts/run_reminders.py`). Every
  other job's silence is caught by that check; that job's own silence is caught by nothing that
  runs: the only signal is Home's "The daily check hasn't run", shown on read after 26 hours
  (`CHECK_STALE_AFTER`). A failure in a later guarded step (cinema programme, digest, TMDB refresh)
  is written to the beat "for tomorrow's check to name", about 24 hours later. The repo has two
  workflows (CI and backup); neither looks at production. observed — the 24 Dec run started at
  08:03, ran every step and delivered 6 pushes (Railway log of the deployment live at 08:00).
- **What the user or operator experiences:** R1's CR56-01 is one way in (one person's bad row stops
  the job). The same silence follows from any cause: Railway's cron not firing, a failed deploy of
  that one service, a missing variable, the database refusing at 08:00. Then no reminders, no
  daily push, no cinema programme, no alerts, for six people, until the admin opens the app on the
  next day and reads one line. Guarding the push loop (CR56-01's fix) closes one cause, not the class.
- **Fix and cost:** small. A second watcher in a different process: the eBay job (every two hours,
  its own service) reads the `reminders` and `daily check` beats and pushes the admin once when
  either is older than 26 hours; or a scheduled workflow that asks a read-only health route and
  fails, so GitHub emails the owner. One test that ages the beat and proves the push. About an hour.
- **Where it goes:** new row, paired with CR56-01 (same morning, same test file).

### DS57-03 — Medium — Nothing stops a person's name or data reaching the public repo
- **Evidence:** observed (counts only, no value printed) — the members' first names appear in
  tracked files at `dce0a19`: `STATUS.md` (about 10 lines across the four), `DECISIONS.md` and the
  ledger (1 each), and web test fixtures (3 files); a few hits are a film title that shares a name,
  so the exact count is R4's. The owners' names are on about 470 files each, by long habit.
  implemented — `CLAUDE.md`/`AGENTS.md`, the first file every agent reads, still opens "a private,
  two-person film-collection app" and names both owners; #382's rule ("no names … in new docs") is
  held only by agents remembering it; no CI step or hook checks for it. The names landed within
  five days of the members joining, in the project's own status and decision records.
- **What the user or operator experiences:** four people who never chose a public repo have their
  first names, next to what the app said about them (whose phone gets nothing, who owes answers),
  readable by anyone and kept in git history after any edit. Taking them out of history is a
  history rewrite, which this project keeps explicit and the owner's.
- **Fix and cost:** small for the guard. A CI step that reads the six names from a repository
  secret and fails on any match in the change's added lines (printing the file, never the name),
  with an allow-list for the owners' existing uses if the owner wants one; correct `CLAUDE.md`'s
  first lines. About an hour. Whether to edit or rewrite what is already public is R4's judgement
  and the owner's decision.
- **Where it goes:** new row; R4 (PV) owns the privacy judgement and the clean-up.

### DS57-04 — Low — Hand-run live writes: the safeguards are habit, not a tool
- **Evidence:** observed — the five writes of 23–24 Dec against `admin_actions` by minute: #439
  (34 rows, 00:11) and #441 (3 rows, 09:27) are audited; #442 (09:58), #443's re-run (~13:10) and
  #450's rebuild (24 Dec 12:43) left no row. A backup ran at 00:09 on 23 Dec, two minutes before
  #439 (a hand dispatch with the drill, deliberately first); #450 ran 36 hours after it, with a
  read-only snapshot of the 40 sets instead. implemented — #441 notes the settings route "writes no
  audit row", so going through the container script was what gave one; nine routers with gated
  writes have no audit call of their own (shop settings, specs and valuation among them; cinemas
  and eBay reach audited services), where the audit helper says "every write path in the
  collection surface". The shop-settings route is the one a live write used.
- **What the operator experiences:** nothing went wrong: each write had the owner's word at the dry
  run's counts, and #442–#443 ran the nightly job's own code early. But the record of what changed
  live, and the way back, depend on which agent ran it and from what shell (`railway ssh` into the
  live API container, which holds every secret and a read-write connection).
- **Fix and cost:** small. One wrapper for any hand-run live write: refuses unless the last backup
  is under a set age (or a named snapshot is given), refuses a dry-run hash or count that differs,
  and writes one `admin_actions` row with the owner's words and the counts. Half a day, with tests.
- **Where it goes:** new Low row; defer until the next hand-run live write if the owner prefers.

### DS57-05 — Low — "Keep the newest 8" counts hand runs, so the backups reach back 23 days, not 8 weeks
- **Evidence:** observed (`gh`, read-only) — 8 artifacts held, oldest 1 Dec; four of the eight are
  hand dispatches (11, 12 ×2 and 23 Dec). Every scheduled run since 29 Nov succeeded; the one
  failure (22 Nov) was re-run the same day (#395). Scheduled runs fire 6–19 hours after their
  03:30 slot (GitHub's queue), well inside the 192-hour beat. The 20 Dec scheduled run is there.
- **What the operator experiences:** a slow fault found after three weeks (a rule that rewrote rows,
  a bad import) has no clean copy to go back to; with no hand runs it would have had eight weeks.
- **Fix and cost:** trivial. Keep by kind: the newest 8 scheduled copies plus the newest 3 hand
  copies (or keep by age). Ten minutes in `backup.yml`, one line in the runbook.
- **Where it goes:** new Low row, with DS57-04.

### DS57-06 — Low — The encrypted backups are downloadable from the public repo
- **Evidence:** observed — the repo's artifact list answers an unauthenticated request (HTTP 200)
  and names 8 `db-backup-*` artifacts of 13–15 MB; GitHub's documentation requires only "read
  access to the repository" to download one, which a public repo gives. implemented — each is an
  age-encrypted dump (no credential column), so its safety rests on one private key (on the Mac,
  second copy in a password manager, #257). Not tested: no download attempted. The run logs show
  only table and row totals.
- **What the operator experiences:** nothing today. #257 chose Actions artifacts on 12 Oct, while
  the repo was private; #382 kept the repo public on 16 Nov without weighing the artifacts; since
  18–19 Dec the copies hold four more people's watch histories and questions.
- **Fix and cost:** the owner's choice: accept it in a decision line (strong encryption, one key),
  or move the copies off the public repo (a private repo's Actions, or object storage), which is a
  hosting change.
- **Where it goes:** for reconsideration of #257 under #382 (§5); no code row unless the owner moves them.

### Would a failure reach anyone? (headline question 1)

| Failure | What notices, and who reads it |
|---|---|
| A shop or cinema slow, down or refusing | a row per shop (weekly after repeated refusals) and per venue, at 08:01; admin's Needs you, push when new |
| TMDB or eBay stale | `tmdb:age` (165 days), `ebay:listings`; same path |
| Assistant key rejected, model retired | AK1's morning ask of the Models API (R3 judges the wording); same path |
| Any other job crashed or its cron stopped | its beat goes stale, named at the next 08:01; same path |
| **The 08:00 job itself not running** | nothing that runs; Home's line on read after 26 h (**DS57-02**) |
| **The sale check stopped, or a shop job doing nothing** | nothing (**DS57-01**) |
| Database filling | `database:size` at 512 MB of Neon's 1 GB (216 MB now); writes fail at the cap |
| Backup failed or not opening | `backup` beat within 192 h; monthly drill restores and decrypts; GitHub's failure email |
| Web and API out of step | no daily check compares them; the close-out compares commit SHAs by hand |
| A member's phone never registered | their own row on their Home (AQ3), under "Waiting on others" for the rest; 2 members since 20 Dec |

The person a failure affects hears of it only for their own phone; for everything else the admin
is the only reader, and only through the 08:00 job's push, which is DS57-02's single point.

## 3. Follow-through corrections (rows of the pack's table in this lens)

| Row | Pack says | Corrected to | Evidence |
|---|---|---|---|
| LIVE §2, backup | 20 Dec scheduled run unseen | ran, success, 09:37 UTC; every scheduled run since 29 Nov succeeded | observed (`gh`) |
| LIVE §5, Neon plan | 1 GB unverified | Free plan 1 GB a project, writes fail at the cap, 5 GB egress a month (compute suspended past it), 6 h restore window; Neon pages dated 23 Dec | documentation read |
| §6, write-set audit | partial | 2 of 5 audited (#439, #441); confirmed by minute | observed |
| DS50-03 hygiene | claimed on | secret scanning and push protection on; generic patterns, validity checks, Dependabot alerts and updates off; `main` unprotected | observed (`gh`) |
| #431 Pillow ignore | remove when fixed | still needed: newest Pillow 13.0.0 is the last affected (OSV, 22 Dec) | documentation read |
| Grants, 079–092 | to check | every new column readable by both roles; the 56 withheld columns are exactly the 7 credential tables and 2 credential columns in `backup.py` | observed (catalogue, no credential selected) |
| P1 counts | STATUS 7, DECISIONS 2, ledger 2 | roughly STATUS 10, DECISIONS 1, ledger 1, 3 web tests; some hits are film titles: R4 settles | observed (counts) |
| Credential tables | 168 refresh rows | 168 live (revoked rows kept, none pruned), setup links 4, phones 9, calendar 2, eBay 0 | observed (`pg_stat_user_tables`) |

## 4. Queued and parked items in this lens, re-verified

| Item | Verdict |
|---|---|
| DS44-01 / DS50-01 failures reach the admin | accurate for every job but the 08:00 one (DS57-02) and the sale check (DS57-01) |
| DS44-02 a phone dies silently | accurate; each person's phone row is theirs (AQ3) |
| DS44-03 / DS50-04 copy outside Neon, drill opens it | accurate; depth decayed to 23 days (DS57-05) |
| DS50-02 PIN-change guess counts | accurate (R1 proved it) |
| DS50-05 TMDB within 165 days | on track (pack: oldest 107 days) |
| Owner: generic secret scanning | still off (optional) |
| `cron-specs` without `TMDB_READ_TOKEN` | not re-read (no `config plan` run); the 23 Dec spec job still raised its two year doubts |

## 5. For reconsideration · Hypotheses · Limitations · Probe log

**For reconsideration.** #257 (backups as Actions artifacts) was decided while the repo was
private; #382 kept it public without weighing them. New evidence: the artifact list is public and
the copies now hold four members' data (DS57-06). #384 with R1: the 08:00 job's unguarded part now
also carries the only alert path (DS57-02).

**Hypotheses (not verified).**
- Railway may email on a cron's non-zero exit; if the owner gets those, DS57-01's thrown case and
  part of DS57-02 are covered by mail, not by the app. Not checked (a hosting setting).
- A refresh reads its row without a lock, so two refreshes racing with one token might both
  succeed; a reused revoked token is refused but does not end the session family. Low impact.
- Hand-off to R4: the phone rows' stored message names the member; push titles reach lock
  screens; the backups (DS57-06) and the names in the repo (DS57-03).

**Limitations.** No revert-the-fix probes or test runs: DS57-01's dead branch is shown by reading
the two rules and by evaluating them on live rows, not by a failing test. No artifact downloaded.
`railway config plan` not run. Railway logs read for one 08:00 run only. Neon egress not measured
(#257's 0.11 GB a month not re-derived). The 21 of 40 `partial` cinema runs (CR49-04) left to R5.

**Probe log** (all read-only; nothing written; no transaction left open: `live_sql` runs one
statement per call):

| Probe | Size |
|---|---|
| Catalogue: columns either role cannot read (twice; `information_schema` hides them, `pg_attribute` used) | 56 rows |
| `pg_stat_user_tables` for six credential tables | 6 rows |
| `admin_actions` since 22 Dec by minute, type, table | 9 rows |
| `deals` by eBay/shop and expiry | 2 rows |
| Shop deals at 27 Dec under the page's and the check's rules | 1 row |
| `profiles` display names and roles, to scratch, for counts only | 6 rows |
| `admin_actions` column names (one refused query on a wrong column) | 7 rows |
| Railway: `deployment list --service cron-reminders`; `logs` of the 24 Dec 08:00 deployment | 11; 19 lines |
| `gh`: backup runs; artifacts; one run log to scratch; repo security settings; branch protection; Dependabot alerts (plus one 404 on a mistyped name) | 7 calls |
| Unauthenticated artifact list (HTTP status only) | 1 |
| Documentation reads: Neon plans and pricing; GitHub artifacts page; PyPI Pillow; OSV advisory | 5 |

Outside calls: no TMDB, eBay, shop, cinema, Brave or Letterboxd call. Paid calls: none.
