# Batches 56–62 remediation roadmap (wave 3)

Synthesised 24 Dec 2026 from seven passes at `dce0a19`; production served that commit at check-in.
Reports: R1 code (`BATCH_56_CODE_REVIEW.md`), R2 data, security and ops (`BATCH_57_…`), R3 the
assistant (`BATCH_58_…`), R4 members' privacy, new (`BATCH_59_…`), R5 catalogue and cinema identity
(`BATCH_60_…`), R6 prices and deals (`BATCH_61_…`), R7 product and UX (`BATCH_62_…`; its six-person
scorecard is never published). Scope: `BATCH_56-62_REVIEW_SCOPE.md`. Corrections, re-verification,
the #407 dry runs and the full coverage table: `BATCH_56-62_FOLLOWTHROUGH.md`. People are named by
role: the admin, the keeper (full access) and the members (four, since 18–19 Dec).

**Evidence:** observed (production rows or logs), computed (derived from them by a script),
proved (the real function driven, or a test that fails when the fix is reverted), implemented
(read in the code). **Spend:** $0.1317 of the $0.50 cap (the canary once, one member probe, both
R3). TMDB 0 of 100, eBay 0 of 50, shop and cinema pages 0 of 20, Brave 0. The synthesis re-checked
every Medium and headline number with about 33 read-only queries, 1 `gh` read and one scratch
probe: all held, one count corrected (CT60-01 is five films, not four).

## a. The verdict and the scorecard

1. No High and no Med-High for the second wave running: 36 findings, 16 Medium, 20 Low. Every
   earlier High holds, and the members' guards (money hidden, tools withheld) held under a paid probe.
2. One story across seven passes: "done" was judged on stored rows, not on what a person sees
   (Deals' pictures, set counts, the specs queue), and the app's one alarm lives inside the 08:00
   job it guards.
3. The four members got a working app with a two-person mind: everyone reads their diaries and
   ratings without being told, the assistant offers them what they cannot have, nobody can leave.
4. Deals oversell: nine cards in ten are grey tiles, every shop "was" is a green saving, and a
   different film went out as a 61% deal on 24 Dec.
5. Cheap: $0.13 of real model use since 16 Nov. The fixes are about 8 days of agent work in eleven
   batches, most of them small.

| Question | Grade | In one line |
|---|---|---|
| 1 Correct and safe | B+ (B+) | Rules wrote nothing wrong; 5 owned films out of sets |
| 2 Honest with its user | B− (B−) | Screens match decisions; records and badges claim more |
| 3 Doing its job | B (B) | Keeper and first member served; empty diaries unexplained |
| 4 Failures noticed | C+ (C) | Every job watched, except the watcher and the sale check |
| 5 Cheap to run and change | B+ (B) | $0.23 ever; upkeep costs more than use |

Wave 2's grade in brackets.

| Pass | Grade | In one line |
|---|---|---|
| R1 Code | A− | Twelve fixes bite on revert; one unguarded loop |
| R2 Data, security, ops | B+ | Grants sound; two failures reach nobody |
| R3 Assistant | B | Guards hold; prompt and failure words lag |
| R4 Members' privacy (new) | B | Keeps little; tells nobody, nobody can leave |
| R5 Catalogue, cinemas | B+ | Rule-settled pages right; sets one short |
| R6 Prices and deals | B− | Owned rule holds; screen weaker than reports |
| R7 Product and UX | B | Push and Home agree; first week two-person |

## b. Happening now, and before the next delta review (about 15 Jan)

- **The 08:00 job has a single point of failure** (CR56-01, DS57-02): one person's bad row in the
  daily push, or any one of the sixteen daily checks raising, stops every push, the cinema
  programme and the alarm itself, and nothing outside the job notices for 26 hours. No harm yet:
  45 of 47 checks ok, the 24 Dec run clean. **AS1 first.**
- **A different film was pushed as a 61% eBay deal at 18:23 on 24 Dec** (MK61-03), to the admin
  and the keeper. The card shows the real title; no money moves; the find expires within days.
  Not fast lane.
- **28 Dec: the cinema trip**, two members going. Not a freeze; nothing here touches trips.
- **Wanted has been empty since 24 Nov** (the agents' test wants removed, #396): the per-want shop
  search and its guards idle, eBay looks only for upgrades.
- Later dates: 5 Feb 2027, the September films start crossing 150 days (on track); 28 Mar, the
  clocks change (CR56-03's trigger); by 1 May, read Anthropic's deprecations table (AI58-04).
- No protected window.

## c. How the app works now

```
 TMDB · eBay · shops · cinemas
 Letterboxd · Anthropic   (reads)
          │
          ▼
 Railway: API + five crons
  02:00 specs · 03:00 shops, then sale pages
  04:00 values (set days) · eBay every 2 h
  08:00 reminders → daily push → 16 checks
        → Letterboxd → delivery → cinemas
 GitHub Actions: Sunday backup (public list)
          │
          ▼
 Neon Postgres (216 MB of 1 GB)
          │
 Vercel web app ── six phones
 admin · keeper · four members
```

Five crons and the backup feed one database; at 08:01 the daily check reads every job's beat and
writes App rows to the admin's Needs you, with a push for a new problem. The weak spot is its
position: the daily push and the sixteen checks run in the unguarded front half of the same job
that delivers the pushes, so the job that watches everything is watched by nothing. Since 18 Dec
four members read the collection, borrow, join nights and trips and ask the assistant; money is
stripped for them, but every person's page, diary and ratings are open to all six.

| The records say | Production or the code says | Finding |
|---|---|---|
| 256 sale cards with a picture (#443, OWNER-ACTIONS §1e ticked) | 23 of 287 cards draw one | MK61-01 |
| "Completed: David Lean 15 of 15" | 16 owned; one owned film is not in the set | CT60-01 |
| 165 discs in the Disc specs queue | 160 on the page | R5 |
| Closest to complete leads with a film "on Wanted" | Wanted empty since 24 Nov | UX62-03 |
| The agent instructions: "a private, two-person app" | public; six people | PV59-02 |
| The assistant's prompt: "used by exactly two people" | six; four cannot add wants | AI58-01 |
| Setup: "keep your own watch history" | all six read it, with ratings | PV59-01 |
| Backups: the newest 8, weekly | reach back 23 days | DS57-05 |

## d. Work packages

**Dispositions:** do now · decision-gated · defer with a trigger · owner action · accept and close.
**Models** as the ledger names them. AS0–AS11 are Group AS, drafted in `docs/phase-batches.md`;
nothing builds until the owner's go.

| Package | Findings | When |
|---|---|---|
| AS0 Owner actions | decisions 1–8; AI58-04 | now, no code |
| AS1 The morning job carries on, and is watched from outside | CR56-01 (+R3), DS57-02, UX62-04 | do now, first |
| AS2 The sale check says when it stops | DS57-01, MK61-04 | sitting 1 |
| AS3 Deals show what they are; close-outs see a phone | MK61-01, -03, -05, -06, -07, UX62-01, -03 | sitting 2 |
| AS4 A "was" price the app has seen | MK61-02 | decision 4 |
| AS5 A member's first week | PV59-01, UX62-02, AI58-01, -05, UX62-05, -06 | sitting 3; decision 1 |
| AS6 Being told, and able to leave | PV59-03, -04 | sitting 3 |
| AS7 Names out of public files, and a guard | DS57-03, PV59-02 | sitting 1; decision 2 |
| AS8 Sets and disc pages agree with what is owned | CT60-01, -03, -05, CR56-02 | sitting 4; decision 6 |
| AS9 Cinema listings find their film | CT60-02, -04 | sitting 4; decision 7 |
| AS10 The assistant says what happened | AI58-02, -03 | sitting 2 |
| AS11 Live writes and backups by tool | DS57-04, -05 | sitting 5 |
| Deferred | CR56-03 | the next London-day feature, or a clock-change defect |
| Owner | DS57-06, AI58-04 | decision 3; a dated read |

### AS1 — The morning job carries on, and someone outside it notices
CR56-01 Medium (with R3's hypothesis, proved) · DS57-02 Medium · UX62-04 Low.
- **Evidence:** proved. One person's failing read in the daily push escapes the reminders pass
  (R1). The daily check's sixteen checks run in one loop with no guard: driven with the key check
  raising, the three checks after it never ran (synthesis). Both run before the job's first
  commit, so the overdue-loan reminders roll back and nothing after them runs. implemented: two
  workflows exist, neither looks at production; Home says "hasn't run" after 26 hours, on read.
- **What people see:** a morning with no pushes for six people, no cinema programme, no alarm;
  the admin learns of it a day later from one line, which tells them to ask themselves (UX62-04).
- **Fix:** guard each person in the daily push and each check in the loop (a raising check becomes
  its own row naming it); the push and the check become named guarded steps counted on the beat;
  a second watcher in the eBay job (its own service, every two hours) pushes the admin once when
  the reminders or daily-check beat is older than 26 hours. The admin's own rows say "you". Tests:
  break one person, break one check, age the beat.
- **Cost:** ~½ day · first · Opus 5.5 `high`. Amends #384.

### AS2 — The sale check says when it stops
DS57-01 Medium · MK61-04 Low.
- **Evidence:** implemented, computed. The 03:00 job beats before the sale check; a stopped sale
  check exits 0 or 1 where only Railway sees it; the freshness check cannot fire for a shop deal.
  observed: Arrow's sale is read to the 5-page cap every night (120 = 2 × 5 × 12), unrecorded.
- **What people see:** if a shop moves its sale, Deals empties over two days and reads as "no
  deals today"; Arrow's offer is a nightly rotating sample.
- **Fix:** the sale check's own beat after it runs, in `heartbeat.SCHEDULED`, with per-shop kept
  counts; a daily row per shop that kept deals last week and none for two nights; the freshness
  check compares against the last sale run; a stop reason at the page cap. Raising the cap is the
  owner's (politeness, #438).
- **Cost:** ~½ day · sitting 1 · Opus 5.5 `high`.

### AS3 — Deals show what they are, and close-outs see a phone
MK61-01, MK61-03, UX62-01 Medium · MK61-05, -06, -07, UX62-03 Low.
- **Evidence:** implemented and observed at 390 px. The card draws only a matched film's poster:
  264 of 287 show the placeholder, titles cut to one line hide the edition words. proved: a format
  word before a subtitle hid "Re-animation" from the eBay subtitle check. observed: a yearless
  Arrow title linked to its 2021 namesake; the members' estimate carries no date; a sale-season
  push opened an empty Wanted.
- **Fix:** draw the stored picture when there is no poster, titles to two lines; the subtitle rule
  reads past a format word when the film has no 3D release; equal yearless matches stay unmatched;
  "checked 29 Oct – 24 Dec" on the estimate; one line on Deals and Wanted, and the sale-season push
  opens Deals, while Wanted is empty. **The lasting part:** a harness screenshot at 390 × 844,
  light and dark, read before close-out for any batch whose acceptance names a screen (a helper in
  `apps/e2e` and a line in `batch-verify.md`), used first here. Re-open OWNER-ACTIONS §1e.
- **Cost:** ~1 day · sitting 2 · Opus 5.5 `high`.

### AS4 — A "was" price the app has seen (decision 4)
MK61-02 Medium.
- **Evidence:** implemented, computed. Every shop "was" gets the struck price, the green badge and
  the sort; all 135 Arrow deals compare against RRP, the multibuy unstored; of 4 live deals with
  earlier prices recorded, 2 are the shop's everyday price (CMA price-reduction guidance, Examples
  9 and 10).
- **Fix as recommended:** RRP said as "RRP £x" with no badge; Arrow's multibuy named; a badge only
  when the app has seen the higher price at that shop within 28 days, else "the shop says was £x";
  the sort uses backed percentages only. A small table of one price a night per sale address (a
  migration: grants for both roles, as the guarded block requires).
- **Cost:** ~½ day · after decision 4 · Opus 5.5 `xhigh` (a new table). Extends AG6 (#399) to shops.

### AS5 — A member's first week
PV59-01, UX62-02, AI58-01 Medium · AI58-05, UX62-05, UX62-06 Low.
- **Evidence:** implemented, observed as a member on the harness, proved by the paid probe. Every
  person reads every other's last ten diary entries with ratings, wants and loans; setup says
  "your own watch history". The assistant tells a member it can add wants and show price limits.
  A friend's page reports, as a shortfall, actions no member has. A member whose diary reads
  nothing is told nothing; the phone notice omits the daily push.
- **Fix (decision 1 as recommended, disclose):** one line in setup and the Letterboxd step and on
  the Privacy page; the highlights read stops returning unused per-person ratings and names; the
  person page words a member's sections by access; Recent activity drops the admin's housekeeping
  for others; a role-aware paragraph in the prompt, "exactly two people" dropped, the allowance said
  as questions and London midnight; an empty diary named to the member and the admin; the notice
  names the morning reminder. AK2's e2e walk extends to the person page and Recent activity; two
  member asks join the canary, run once at the owner's word (about $0.08).
- **Cost:** ~1 day · sitting 3 · Opus 5.5 `high`. Narrowing instead adds ~½ day.

### AS6 — Being told, and able to leave
PV59-03 Medium · PV59-04 Low.
- **Evidence:** implemented. The only Privacy page is about eBay; there is no remove; pausing keeps
  every row and leaves the person in Home's rows; a diary question's key blocks a hand delete;
  no retention rule; 18 working copies of two members' fetched diaries on the Mac.
- **Fix:** a members' section on the Privacy page (what is held, who sees it, where it goes:
  Anthropic, the encrypted weekly copy; how to leave; that copies age out); an admin "Remove and
  erase" with a dry-run count per table and one audited transaction; paused and removed people
  filtered from Home and the activity feed; a runbook line deleting the hand-fetch intermediates.
- **Cost:** ~1 day · sitting 3 · Opus 5.5 `xhigh` (it deletes live rows). Each erase, and deleting
  the existing 18 files, at the owner's word.

### AS7 — Names out of public files, and a guard (decision 2)
DS57-03, PV59-02 Medium.
- **Evidence:** computed. Members' first names, beside what the app said of them, in STATUS (7
  lines), DECISIONS (2), the ledger (2) and four test files since 23 Dec; nothing checks for it.
- **Fix:** roles in place of names in those records, invented names in the fixtures, the agent
  instructions' "private, two-person" opening corrected; a CI step that reads the names from a
  repository secret and fails on a match in a change's added lines (printing the file, never the
  name), with an allow-list for a name that is also a common word. **No history rewrite.**
- **Cost:** ~1 hour · sitting 1 · Sonnet 5.5 `high`. The owner adds the secret (one command).

### AS8 — Sets and disc pages agree with what is owned
CT60-01 Medium · CT60-03, CT60-05, CR56-02 Low.
- **Evidence:** computed. 7 memberships missing in 7 of 40 sets, all of 5 owned films, each missing
  from every set it belongs in; the refresh records no reason. 3 4K copies show a Blu-ray's specs
  after a format change. AR2's rule catches "Future Self" and misses "Interviewee" (0 owned
  affected). The specs rule's own title key disagrees with the house fold on accents and numerals.
- **Fix:** **first step, at the owner's word:** read the 5 films' TMDB records inside Railway's
  environment (`railway run`, reads only) to settle the cause; then the refresh records each
  owned film's dropped credit and why; a check in the refresh and the daily check names an owned
  film credited to a set's person but missing; fix the cause. A format change forgets the page
  and re-queues it (3 copies, at the owner's word). AR2's rule anchored. The specs key built on
  the fold; the guard widened to "no title compared outside `title_key`". Box-set labels per
  decision 6 (31 discs, at the owner's word).
- **Cost:** ~1 day · sitting 4 · Opus 5.5 `high`.

### AS9 — Cinema listings find their film
CT60-02 Medium · CT60-04 Low.
- **Evidence:** observed, proved. Three listings this week (62 showings at 20:15) sit apart from
  their verified film because the title reader keeps "The IMAX Experience", "(IMAX)" and a
  studio's possessive; review films are counted nowhere, the oldest since 21 Nov. Vue's
  after-midnight showings are dropped every time: 7 of the last 10 `partial` runs.
- **Fix:** the three title rules, tested on these listings; a listing whose cleaned title and dates
  match one verified film elsewhere joins it; review films older than a week on the admin's Needs
  you and in the daily check; the 9 open review films settled by decision 7's rules; Vue's early
  hours kept under their real date.
- **Cost:** ~1 day · sitting 4 · Opus 5.5 `high`.

### AS10 — The assistant says what happened
AI58-02 Medium · AI58-03 Low.
- **Evidence:** proved. A stream that drops midway escapes the loop with no usage row, and the daily
  check stays green; a mid-stream overload, a Console spend limit, a tier cap and billing all read
  "the admin has been told", and the admin's row says "invalid request" for a spend limit.
- **Fix:** a transport error is a recorded connection failure; the error's own type is read before
  the status; spend limits and billing named in the admin's row. A test that drops a stream.
- **Cost:** ~½ day · sitting 2 · Opus 5.5 `medium`.

### AS11 — Live writes and backups by tool
DS57-04, DS57-05 Low.
- **Evidence:** observed. Of the five hand-run live writes on 23–24 Dec, 2 left an audit row; the
  backups keep the newest 8 of any kind, 4 of them hand runs, so they reach back 23 days.
- **Fix:** one wrapper for any hand-run live write (refuses without a recent backup or a named
  snapshot, refuses a changed dry-run hash, writes one audit row with the owner's words and the
  counts); keep the newest 8 scheduled copies plus 3 hand copies; one runbook line.
- **Cost:** ~½ day · sitting 5 · Opus 5.5 `high`.

**Queued items, re-verified by the passes**

| Item | Verdict |
|---|---|
| AP2 (HMV as a fourth shop) | not needed: three shops read nightly |
| Batch 21, price charts | waits for real wants; Wanted empty |
| D55-04 (spread a large import's TMDB dates) | trigger not met (318 films) |
| AR2's refresh read-back ("823 owned before and after") | 843 summed per set; it compared the sets with themselves (CT60-01) |
| `cron-specs` without the TMDB token (owner) | not re-read |
| #431 Pillow ignore | still needed (13.0.0 affected) |

## e. Coverage, follow-through, guards, open questions

**Coverage:** 36 of 36 placed: 33 in eleven packages (AS4 decision-gated), 1 deferred (CR56-03),
1 owner decision alone (DS57-06), 1 owner action (AI58-04); table in the companion, §4.
**Follow-through:** every earlier High holds; the class of CR49-01 returned in the daily push and
the daily check; AG7 holds for its listings, not the class (companion, §5). **Settle by rule:**
100 settle, 0 left (companion, §3).

**Guards — the standing checks this wave adds**

| Check | Catches | Runs in |
|---|---|---|
| Each person in the daily push and each daily check survives an injected failure | CR56-01 | CI |
| A watcher outside the 08:00 job, on its beats | DS57-02 | the eBay job, every 2 h |
| The sale check beats after it runs; a shop keeping none for two nights; the page cap | DS57-01, MK61-04 | CI pin, daily check |
| No person's name in a change's added lines | DS57-03, PV59-02 | CI |
| A shop deal draws its stored picture; a phone-width screenshot before close-out | MK61-01, UX62-01 | CI (web), `batch-verify.md` |
| A format word before a subtitle; equal yearless namesakes stay unmatched | MK61-03, -05 | CI (wrong-product tests) |
| A shop "was" badged only when seen | MK61-02 | CI |
| The member walk covers the person page and Recent activity | UX62-02, PV59-01 | e2e |
| The canary asks as a member (when the assistant or model changes) | AI58-01 | canary |
| A dropped stream writes a failure row | AI58-02 | CI |
| An owned film credited to a set's person and missing from it | CT60-01 | refresh, daily check |
| Page format matches copy format; a format change re-queues | CT60-03 | CI, daily check |
| No title compared outside `title_key` | CR56-02 | CI |
| Review films older than a week named | CT60-02 | daily check, Needs you |
| Hand-run live writes go through one audited wrapper | DS57-04 | CI, procedure |

**For reconsideration**

| Decision | Amendment | Evidence |
|---|---|---|
| #384 (AG1) the reminders, check and delivery unguarded | guard each person and each check; the job's own queries may stay | CR56-01, synthesis probe |
| AG6 (#399) a percentage must be earned | extend to shop "was" prices (decision 4) | MK61-02 |
| #418 the canary as a standing guard | run it when `services/ai/` or the model changes, and at full waves | AI58-01; upkeep 1.7× use |
| #257 under #382 backups as public artifacts | record the choice (decision 3) | DS57-06 |
| #406 box sets take a release's specs | the label is the same claim as the edition (decision 6) | R5 |
| #355 a page for each person (two people) | disclose (decision 1) | PV59-01 |
| #420 (AK2) member wording by screen | widen to the person page, Recent activity, the assistant | UX62-02 |
| #446 admin pushes about others' phones | no new evidence; stands | R7 |

**Hypotheses.** Railway may email on a cron's non-zero exit (a hosting setting, unread). A refresh
racing another with one token might both succeed. Two yearless eBay finds may be other films of
that name. The 179 unverified cinema films may hold more split identities. A reply cut at the
token limit shows as complete.

**Not covered by wave 3**
- Six days of member use, not fourteen; reads leave no row. The rebuilt movie night has never run
  for real; nights and trips judged from code and a walk.
- No real phone, iOS Safari or lock-screen push; WebKit cannot run on the Mac. The setup wizard and
  the People screen were not walked.
- No TMDB, eBay or shop page read (keys only in Railway's environment); CT60-01's cause and the
  233 AR2 removals unmeasured; CTSI's pricing guide not read (RRP rests on the CMA examples).
- No crafted member session against the API for PV59-01 (R7 observed it on screen instead).

## f. Decisions for the owner

1. **Members' diaries: disclose, not narrow** (PV59-01, UX62-02). Recommend disclosing in setup,
   the Letterboxd step and the Privacy page, and dropping the unused per-person ratings from the
   highlights read. Why: the same diaries are public on Letterboxd, which the weekly sync needs;
   sharing what you watched serves nights and trips; the gap was notice. Cost: inside AS5 (~1 day
   with the assistant and wording). Narrowing (ratings for their owner only, or an opt-out) adds
   ~½ day and changes what friends see.
2. **Members' first names in public files: edit forward and guard; no history rewrite** (AS7).
   Why: low harm (first names, no surnames or handles); a rewrite of public `main` breaks every
   clone and the commit links in six weeks of reports, and fetched copies persist. Cost: ~1 hour,
   plus one command from you to add the names as a repository secret. A rewrite is a destructive
   history operation and yours alone.
3. **The encrypted backups listed on the public repo** (DS57-06). Recommend accepting it in a
   decision line, and saying where the copies are in the members' notice (AS6). Why: age
   encryption to one key held on the Mac and in a password manager; moving them means a private
   repo or a storage account, a hosting change. Cost: nil. Risk: if that key leaked, every copy
   kept would open; rotating it is a credential change.
4. **Shop "was" prices** (MK61-02, AS4). Recommend: RRP shown as RRP, no badge; Arrow's multibuy
   named; a badge only on a higher price the app has seen at that shop within 28 days; the sort on
   backed percentages only. Cost: ~½ day, one new table (a data-shape change). Cheaper: no badge on
   any shop deal (10 minutes), which hides the genuine sales too (2 of 4 checkable).
5. **Reconsiderations:** amend #384 in AS1 (yes); extend AG6 to shops with decision 4; run the
   canary when the assistant's code or model changes and at full waves, not at each delta review
   (#418). Cost: nil; saves about $0.08 a month against real use of about a penny a fortnight.
6. **Box-set labels** (#406): discs that disagree inside one box show no label; boxes that agree
   keep theirs. Dry run: 4 boxes, 31 discs; 12 boxes unchanged. A live write in AS8 at your word.
7. **The cinema review queue** (CT60-02): 87 of 96 have ended; the 9 open settle by three rules
   (one candidate; a candidate first shown within 30 days; five times the next one's votes after a
   strand prefix). A write of 9 rows through the app, in AS9, at your word.
8. **CT60-01's first step:** a read of 5 films' TMDB records inside Railway's environment, reads
   only, in AS8. Yes or no.
9. **Go for Group AS.** Recommend yes: sitting 1 (AS1 → AS2 → AS7) first, each batch closing out
   after a green gate, which deploys. About 8 days of agent work in five sittings.

**Owner actions (no decision needed):** read Anthropic's model deprecations table at each delta
review and by 1 May 2027 (AI58-04); "Close the first member's onboarding" is ticked by evidence
(3 of 3 cards answered 24 Dec); OWNER-ACTIONS §1e re-opens until a phone shows the pictures.

## g. Draft ledger rows (drafted as Group AS; built only on the owner's go)

| Row | Done when | Model · effort |
|---|---|---|
| AS1 Morning job carries on | one person's and one check's failure tested; the outside watcher pushes on a 26 h beat | Opus 5.5 · high |
| AS2 Sale check says when it stops | own beat in `SCHEDULED`; a shop at zero for two nights named; cap stop reason | Opus 5.5 · high |
| AS3 Deals show what they are | pictures drawn and seen at 390 px; 3D and namesake tests; the close-out screenshot step | Opus 5.5 · high |
| AS4 A "was" the app has seen | RRP labelled; badge only when seen; table granted to both roles | Opus 5.5 · xhigh |
| AS5 A member's first week | disclosure lines; role-aware prompt; member walk extended; canary member asks | Opus 5.5 · high |
| AS6 Told, and able to leave | members' Privacy section; audited remove-and-erase with dry run; paused filtered | Opus 5.5 · xhigh |
| AS7 Names out, and a guard | roles in records; CI fails on a name | Sonnet 5.5 · high |
| AS8 Sets and pages agree | cause read and fixed; owned-missing check; format re-queue; key on the fold | Opus 5.5 · high |
| AS9 Listings find their film | three title rules; join by title and dates; review age named; Vue early hours | Opus 5.5 · high |
| AS10 Assistant says what happened | dropped stream recorded; overload and spend limits named | Opus 5.5 · medium |
| AS11 Live writes and backups by tool | audited wrapper; keep by kind | Opus 5.5 · high |
