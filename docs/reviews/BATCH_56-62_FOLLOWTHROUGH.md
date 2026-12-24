# Batches 56–62 — follow-through and corrections (wave 3)

Companion to `BATCH_56-62_ROADMAP.md`. Written 24 Dec 2026 by the synthesis, at `dce0a19`. People
are named by role: the admin, the keeper (full access) and the members (four, since 18–19 Dec).
Evidence labels as in the roadmap: observed, computed, proved, implemented.

## 1. Corrections the synthesis made to the passes

| Finding or row | Pass said | Synthesis | Evidence |
|---|---|---|---|
| CT60-01 | "4 owned films missing from all 7 sets they belong in" | **5 films**, 7 memberships, 7 sets (R5's own list names five: a 1957 war film twice, a 1948 western twice, a 2006 crime film, a 1959 thriller, a 2018 drama). Severity and fix unchanged | computed (1 SELECT, 20:13 UTC) |
| R3 hypothesis: an unexpected error in the morning model check stops every check after it | hypothesis | **Proved, and wider.** The daily check runs its 16 checks in one loop with no guard per check; driven with the key check raising, the loop stopped and the 3 checks after it (cinemas, shops, TMDB age) never ran. The daily check runs unguarded in the 08:00 job, before its commit, so the whole morning stops, as in CR56-01. The key check's own trigger is narrow (it catches the SDK's status and connection errors), but any of the 16 checks raising does the same. **Joins CR56-01 in AS1**; no new finding | proved (scratch probe, real `evaluate` and `check_assistant_key`, no database); implemented (`run_reminders._run`) |
| DS57-01 | the stopped-sale-check shape "also explains" the 30 nights of `attempted 0` in the per-want shop search | **That lead is the empty Wanted list**: the admin removed the agents' test wants on 24 Nov (#396); 0 live wants of 13 since 24 Nov 18:47. DS57-01 stands on its own | observed (orchestrator 16:35; re-read 20:17) |
| CT60-02 | 57 programme films this week; 3 unverified with 58 showings | Counts move with each 08:00 programme. At 20:15 UTC: the same 3 listings carry 62 showings (45, 13, 4), and a fourth unverified listing (a Vue title with a year in brackets, 2 showings) was not judged. Substance holds | observed |
| CT60-02's review queue | "oldest since 21 Nov" | holds: 9 review films with showings from today, the oldest first seen 21 Nov; 96 in review in all, 87 with no showing left (§3) | observed |
| Pack lead 2 (#439) | 2 pages "failed at write time"; queue 167 | returned to the queue at the 02:04–02:06 fetch, as #437 designed; **the page shows 160** (167 rows, 7 of them for copies removed before 22 Dec). STATUS and OWNER-ACTIONS said 165 | observed (R5; re-read 20:17: 167 rows, 160 on live copies) |
| Pack lead 7 | Zavvi's 6 and Arrow's 31 old deals still read live | rows have no expiry, but the page hides a shop deal two days after it was last seen | implemented (R6) |
| Pack, AJ1 gates | signed-in 39 | signed-in 50 | implemented (R1) |
| R4 lens brief | household exemption "Art. 2(2)(c)" | UK GDPR Art. 2(2)(a) | primary source (R4) |
| STATUS, 24 Dec (AR1) | Closest to complete leads with a Kubrick film "on Wanted" | cannot be: Wanted has been empty since 24 Nov and Home's flag reads only live wants, so no "On Wanted" shows | observed (R5, R7) |
| #443, STATUS and OWNER-ACTIONS §1e | "256 of 256 with a distinct picture"; §5.9 met | true of the stored column; the Deals card never draws it. Re-open §1e until a phone shows them (MK61-01, UX62-01) | implemented, observed on the harness |
| Orchestrator, MK61-03 | 2 deal pushes at 18:23 | 2 pushes of the wrong film (the admin and the keeper, 1 device each), plus each person's daily eBay summary in the same minute (4 rows) | observed |
| Scope note | members asked the assistant twice | once (2 model calls); corrected at the pack (`fa51b81`) | observed |

**No severity changed.** The wave stands at 36 findings: 0 High, 0 Med-High, 16 Medium, 20 Low.
CR56-01 widened by R3's proved hypothesis is still latent (45 of 47 daily checks ok, the 24 Dec
08:00 run clean), so it stays Medium; it is the first batch.

## 2. Re-verification of every Medium and headline number

All reads 24 Dec, 20:10–20:20 UTC: about 33 projected `SELECT`s through `mcu_readonly` (3 refused by
the wrapper or Neon and re-sent), 1 `gh` read, 1 unauthenticated GitHub request (status only), and one
scratch probe. Code read in the review worktree at `dce0a19`.

| Claim | Result |
|---|---|
| CR56-01: the daily Needs you push loops over every person with no guard, inside the unguarded part of the 08:00 job | **holds** (implemented; R1 proved it in a throwaway clone) |
| DS57-01: the 03:00 job beats before the sale check; a live shop deal is one seen within 2 days and the freshness check counts live shop deals older than 2 days, so it cannot fire | **holds** (implemented) |
| DS57-02: nothing outside the 08:00 job reads its beat; Home says "hasn't run" after 26 h | **holds**: two workflows (CI, backup); the stale window is 26 h (implemented) |
| DS57-03 / PV59-02: members' first names in public files | **holds**: STATUS 7 lines, DECISIONS 2, the ledger 2, four web and shared test files (about 13 lines). One member's name is also a common word in older film files: a guard needs an allow-list (computed, names never printed) |
| DS57-05: 8 backups kept, oldest 1 Dec | **holds** (`gh`): 1, 6, 11, 12, 12, 13, 20, 23 Dec; 4 scheduled, 4 by hand |
| DS57-06: the artifact list answers without signing in | **holds**: HTTP 200 |
| AI58-01: the prompt says the app is used by exactly two people | **holds**, and it names the two owners (implemented) |
| AI58-02: the reply stream catches only the SDK's status and connection errors | **holds** (implemented; R3 proved the escape) |
| PV59-01: any signed-in person reads any active person's page with their last ten diary entries | **holds**: the route takes any signed-in caller ("for anyone signed in"); R7 observed it as a member on the harness |
| PV59-03: no remove on the People screen; diary questions block a hand delete | **holds**: no remove, erase or delete control; the question's person key is `RESTRICT` |
| CT60-01: owned films credited to a set's person, missing from the set | **holds at 7 memberships in 7 of 40 sets; 5 films, not 4** (§1) |
| CT60-02: three listings split from their film; review films prompt nobody | **holds** (§1) |
| MK61-01: 264 of 287 live shop deals show the placeholder | **holds**: 287 live (101 Films 151, Arrow 135, Second Sight 1), 23 matched to a film, all 287 with a stored picture; the card draws only a matched film's poster |
| MK61-02: all 135 Arrow deals compare against RRP | **holds**: £18 against £24.99 (65) or £19.99 (5), £25 (61) or £22 (4) against £29.99 |
| MK61-03: a different film pushed as a 61% eBay deal at 18:23 | **holds**: one deal, matched to the 1968 film, pushed to the admin and the keeper, both sent |
| UX62-01 / UX62-02 | observed on the harness by R7; their parts above (MK61-01, PV59-01, AI58-01) hold |
| OWNER-ACTIONS: the first member's onboarding | **settled by evidence**: the first member's 3 diary cards answered, last 24 Dec 08:19, 0 open |
| Wanted list | 0 live of 13, last removed 24 Nov 18:47 |

**Open points from the brief:**
- **CT60-01's cause** stays unproven: the TMDB and eBay keys exist only in Railway's environment,
  and `railway run` was granted for R3's canary only. AS8's first step reads the 5 films' TMDB
  records there, at the owner's word. No `railway run` was made by the synthesis.
- **`railway run --service api`** passed the API's secrets at 17:02 and not at 17:04–17:05 with no
  deploy between (R3). A note only: re-check before the next canary.

## 3. Settle by rule before asking (#407)

Every question this roadmap could put to the admin or the keeper, dry-run read-only.
**100 settle by rule, 0 left for you.** What a rule would write waits for the owner's word at
these counts.

**The cinema review queue (CT60-02): 96 films in review.**

| Rule | Settles | Sample |
|---|---|---|
| 1. The listing has ended (no showing from today): nothing a person sees changes | 87 | 33 titles, all from 15 Nov–23 Dec runs |
| 2. One candidate, the exact title | 2 | GFT's *The Bishop's Wife* → the 1947 film; a seasonal short → its 2012 film |
| 3. A candidate first shown in UK cinemas within 30 days of the listing's first showing wins (first-run) | 5 | *King* at three cinemas → the film released 24 Dec, not a 2019 namesake; *The Cat in the Hat* at two → the Dec 2026 film, not the 2003 one |
| 4. After a strand prefix ("Toddler Club:"), the candidate with five times the next one's votes | 2 | Everyman's toddler screening → the 2013 animated film; a seasonal reissue → the 2000 film (7× the next) |

Rule 4 is the weakest; a person could see those 2 instead. The 9 writes go through the app's own
"this is the film" path.

**Box-set labels (#406, R5's reconsideration): 16 boxes with a label from a single release's page.**

| Rule | Settles | Sample |
|---|---|---|
| A box whose discs all show one label keeps it | 12 boxes | the Batman, Muppets and John Carpenter boxes |
| Inside one box, discs that disagree on the label show none | 4 boxes, 31 discs | the Evil Dead box (three labels on three discs), the Bond box (18 one label, 1 another), the Kubrick box (4 and 1), a Daniel Craig box (2 and 2) |

A majority rule was weighed and not proposed: it writes a guess (the label of the box's own
release is not stored). The rule's write clears 31 labels.

**CT60-05 (AR2's rule edges):** the stored credits of the set actors' top-ten roles hold no
character that either the current rule or a tightened one ("Self" as a whole segment, plus
"Interviewee", "Presenter", "(archival)", "Myself") would change: 0 owned, 0 questions.

**Members:** none (R4). **The admin's decision on visibility, names and backups** is a policy
choice, not a batch of questions; it is in the roadmap's section f.

## 4. Coverage — every wave 3 finding placed

Packages are Group AS's draft names (`docs/phase-batches.md`); the owner's go writes them.

| Finding | Sev | Package | Disposition |
|---|---|---|---|
| CR56-01 one person's failing read stops the 08:00 job (with R3's proved hypothesis) | Med | AS1 | do now, first |
| CR56-02 a sixth title key in the Disc specs rules | Low | AS8 | do now |
| CR56-03 London time in 16 files | Low | — | defer; trigger: the next feature with a London day, or any clock-change defect (next change 28 Mar 2027) |
| DS57-01 the sale check can stop with every check green | Med | AS2 | do now |
| DS57-02 nothing outside the 08:00 job notices it not running | Med | AS1 | do now, first |
| DS57-03 nothing stops names reaching the public repo | Med | AS7 | do now; decision 2 |
| DS57-04 hand-run live writes rely on habit | Low | AS11 | do now |
| DS57-05 backups reach back 23 days, not 8 weeks | Low | AS11 | do now |
| DS57-06 encrypted backups downloadable from the public repo | Low | — | decision 3 (accept in a decision line, or move: a hosting change) |
| AI58-01 the prompt predates members | Med | AS5 | do now |
| AI58-02 a dropped reply leaves no trace | Med | AS10 | do now |
| AI58-03 failure wording: overload, spend limits | Low | AS10 | do now |
| AI58-04 the move trigger arrives by email only | Low | — | owner action with a date (by 1 May 2027) |
| AI58-05 the allowance says "messages", counts calls, resets in UTC | Low | AS5 | do now |
| PV59-01 each person's diary and ratings shown to all six, untold | Med | AS5 | do now; decision 1 |
| PV59-02 members' first names in public files and history | Med | AS7 | do now (edit forward); decision 2 |
| PV59-03 no notice, no way to leave | Med | AS6 | do now |
| PV59-04 hand-fetch working copies kept on the Mac | Low | AS6 | do now (a runbook line; the existing files at the owner's word) |
| CT60-01 owned films missing from their sets | Med | AS8 | do now; its first step at the owner's word |
| CT60-02 cinema listings split from their film; review prompts nobody | Med | AS9 | do now; the 9 writes at the owner's word |
| CT60-03 a format change keeps the old disc page | Low | AS8 | do now (3 copies re-queued at the owner's word) |
| CT60-04 Vue's after-midnight showings dropped | Low | AS9 | do now |
| CT60-05 AR2's rule edges | Low | AS8 | do now (0 owned affected) |
| MK61-01 shop pictures stored, never drawn | Med | AS3 | do now; re-open OWNER-ACTIONS §1e |
| MK61-02 every shop "was" shown as a saving | Med | AS4 | decision 4 |
| MK61-03 a different film pushed as a 61% deal | Med | AS3 | do now |
| MK61-04 Arrow read to the page cap, silently | Low | AS2 | do now |
| MK61-05 a yearless shop title links a namesake | Low | AS3 | do now |
| MK61-06 with Wanted empty, deals find only upgrades, untold | Low | AS3 | do now (one line); using Wanted again is the owner's |
| MK61-07 the members' estimate has no date | Low | AS3 | do now |
| UX62-01 "done" judged on stored rows, not a phone | Med | AS3 (the close-out step) | do now |
| UX62-02 a member's first week still speaks to two people | Med | AS5 | do now; decision 1 |
| UX62-03 three surfaces speak as if Wanted is used | Low | AS3 | do now |
| UX62-04 the admin's own rows in the third person | Low | AS1 | do now |
| UX62-05 an empty diary explained to nobody | Low | AS5 | do now |
| UX62-06 the phone notice omits the daily push | Low | AS5 | do now |

**Totals:** 36 placed: 33 in eleven packages (AS4 decision-gated), 1 deferred with a trigger
(CR56-03), 1 owner decision alone (DS57-06), 1 owner action (AI58-04). Four of the 33 also carry
an owner decision: PV59-01 and UX62-02 (decision 1), DS57-03 and PV59-02 (decision 2).

## 5. Earlier findings, as the passes corrected them

The pack's table (wave 1's 44, wave 2's 32, the delta's 4) stands, with these changes:

| Item | Pack | Now | By |
|---|---|---|---|
| Every earlier High | holding | holding: no pass reopened one | R1–R7 |
| CR49-01 / AG1 (one person stops the 08:00 job) | fixed | fixed for the Letterboxd sync (revert fails 2 tests); **the class returned** in the daily push and the daily check (CR56-01) | R1, synthesis |
| CR49-03 / AG7 one title fold | fixed | fixed for cinemas (4 tests fail on revert); not sealed as a class (CR56-02, CT60-02) | R1, R5 |
| CR49-04 `partial` | in question | 7 of the last 10 partial runs are one Vue gap (CT60-04); 14 of 21 since 15 Nov are real reader breaks | R5 |
| DS50-03 repo hygiene | claimed | secret scanning and push protection on; generic patterns, validity checks and Dependabot off; `main` unprotected | R2 |
| DS44-03 / DS50-04 backups | fixed | open and decrypting; depth decayed to 23 days (DS57-05) | R2 |
| AI51-02 canary against real use | $0.0812 vs $0.126 | paid upkeep $0.2129 since 16 Nov vs real use $0.1261 | R3 |
| AI51-04 canary schedule | no schedule | still none, by design (#418); AK1's daily check is the standing guard | R3 |
| CT52-05 / AG7 cinema titles | fixed | the three named listings fixed; three new ones this week (CT60-02) | R5 |
| MK53-02 / CT52-04 dormant guards | dormant | dormant while Wanted is empty (MK61-06) | R6 |
| UX54-04 44 px targets | claimed | holds under touch (3 minor misses) | R7 |
| UX54-05 entry chunk | budgeted | 704,210 B raw, 221,067 B gzip (90%, 92% of budget) | R7 |
| D55-02 / AK2 member wording | claimed | holds on its seven screens; the person page, Recent activity and the assistant are outside it (UX62-02) | R7 |
| D55-04 a large import's TMDB dates | trigger not met | not met (318 films since 18 Dec) | R5 |

**Wave 2's coverage claim held for placement, not delivery** (the pack): the canary's monthly
schedule and the dormant shop guards never ran. This roadmap names a standing check for each
guard it proposes, and where it runs.

## 6. Guards

Wave 2's fifteen: 13 run as written; the "every run loop survives an injected failure" guard
covers the Letterboxd loop only (CR56-01); "no `normalize` outside `title_key`" catches a copy,
not a new rule (CR56-02). The quiet guard the pack named ("a shop job that attempts nothing") is
DS57-01's per-shop row. The fifteen this wave adds are in the roadmap's section e.

## 7. Synthesis probe log

| When (UTC) | What | Size |
|---|---|---|
| 20:10 | scratch probe: the real daily-check loop with the key check raising (no database, nothing written) | 16 checks, 3 never ran |
| 20:11–20:20 | `mcu_readonly`: set misses; cinema films by identity, this week's listings, review films and their candidates; box-set labels; AR2's rule against a tightened one; live shop deals, Arrow prices, the 18:23 deal and its pushes; members' diary cards; the specs queue; Wanted | about 33 SELECTs (3 refused and re-sent) |
| 20:14 | names in tracked files (scratch script; counts per file, never a name) | 1 run |
| 20:16 | `gh api` the repo's artifacts; one unauthenticated request for the same list (status only) | 1 + 1 |

Outside services: TMDB 0, eBay 0, shop and cinema pages 0, Brave 0, Letterboxd 0. Paid calls: 0.
No `railway run`. Nothing written anywhere real; no transaction left open (`live_sql` sends one
statement per call).
