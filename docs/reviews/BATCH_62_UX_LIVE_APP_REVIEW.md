# Batch 62 — Product and UX of the live app (wave 3, pass R7)

**Pass R7** · reviewed SHA `dce0a19` (`dce0a197ca631056ee1ce29d7a3b7551294bd38d`) · lens: product
designer, with a six-person scorecard (kept in scratch, never committed) · read-only · paid calls:
none · 24 Dec 2026. People are named by role only: the admin, the keeper (full access) and the
members (four, since 18–19 Dec).

**Honesty clause.** This lens sees about six days of member use (18–24 Dec), not the fourteen
#418 planned. Reads leave no row, so how often a member opens the app is unknown. The rebuilt
movie night has never run for real (last night 6 Nov); it and the trip flow are judged from the
code and a walk. Every screen below was observed on the e2e harness (the built front end at
`dce0a19`, the real API, a throwaway Postgres, the fake outside world) at 390 × 844, light and
dark, a fresh browser context per route, with **synthetic** people, diaries, sets and deals
shaped like the live ones. No production screen was opened signed in.

## 1. Summary
Grade **B**. The screens a person opens each day now agree with what the app decided: the
daily push and the Home it opens say the same thing, Home puts the collection first for all six,
and a member is offered nothing outside their gates on the seven screens AK2 guards. What lags is
everything around those screens: acceptance read on stored rows rather than on a phone (UX62-01),
and a member's first week that still assumes two people (UX62-02).
1. **Correct and safe:** yes on what was walked; no zod parse failure, page error or failed API
   read on 35 screen loads (only expected 404s for absent profile photos).
2. **Honest:** Home's set lines are true on the harness and make no "on Wanted" claim with Wanted
   empty; three surfaces still speak as if Wanted were used (UX62-03); the admin is told to ask
   themselves (UX62-04); Deals' grey tiles were reported fixed (UX62-01).
3. **Doing its job for each person:** for the keeper and the first member, yes; for a member
   with no diary or no phone, the app neither explains nor notices (UX62-05, -06).
4. **Would a failure be noticed by the person it affects:** only for their own phone. Everything
   else reaches the admin, through the one 08:00 job (R1, R2).
5. **Cheap to change:** every fix here is minutes to half a day; the one lasting cost is a
   phone-width screenshot in each close-out that changes a screen (UX62-01).

## 2. Findings (6: 0 High, 0 Med-High, 2 Medium, 4 Low)

### UX62-01 — Medium — "Done" is judged on stored rows, not on the screen a person reads
- **Evidence:** observed (harness, the keeper's Deals at 390 × 844, light and dark) — six sale
  cards seeded the way 264 of the 287 live ones are (a shop's picture stored, no catalogued film):
  each card draws the grey placeholder, and its title is cut to one line, so "Harbour Lights
  (1961) …" and "Night Shift Double Bill …" lose exactly the words that name the edition. With no
  picture and no edition words, a card says little more than a title stem and a price. This is R6's
  MK61-01 seen on a phone, plus the truncation, which R6 could not see from code. The same shape
  runs through three other passes: #443's "256 of 256 with a picture" was read on the stored
  column (MK61-01); AR2's read-back compared the sets with themselves (CT60-01); the Disc specs
  count was stated as 165 on two records when the page shows 160 (R5's correction). implemented —
  `docs/phase-batches.md` acceptance lines for AP1 and AR2 name rows and counts; none names a screen
  at phone width, and STATUS's own close-out line for #443 says "Not seen on a phone".
- **What the user or operator experiences:** the keeper opens Deals on a phone and sees a column
  of identical grey tiles with half-titles; the admin's records say the pictures were fixed twice.
- **Fix and cost:** draw the stored picture when there is no film poster and let the title wrap to
  two lines (R6's hour, plus ten minutes). The lasting part is the gate: any batch whose
  acceptance mentions what a person sees adds one harness screenshot at 390 × 844, light and dark,
  read before close-out (the walk in this pass took about 15 minutes to set up and 10 to run).
  Half a day to write the helper into `apps/e2e` once.
- **Where it goes:** with MK61-01 in the deals package; the screenshot rule as a line in
  `batch-verify.md`.

### UX62-02 — Medium — AK2 fixed the member's screens, but the rest of a member's first week still speaks to two people
- **Evidence:** observed (harness, a member signed in, light and dark) — the person page of the
  admin and of another member shows their last ten diary entries, each "rated N" and "rewatch",
  watch counts, wants and discs out (R4's PV59-01, now seen on a screen, not only in code). You →
  Recent activity lists other people's watches by name and the admin's own housekeeping ("edited
  loans", "added loans"). Another member's page says they "want nothing yet" and "have added no
  copies in the app yet", two things a member cannot do. implemented — the setup line says a member
  can "keep your own watch history" (`OnboardingPage.tsx`); the assistant's prompt still says the app
  is "used by exactly two people" (R3's AI58-01, proved). What holds (observed): on the seven screens
  AK2 guards, none of its seven full-access phrases appears; Deals answers a member "Access denied";
  the member's nav has no Add; the member's Wanted, Loans and Settings read by access.
- **What the user or operator experiences:** a member who joined to borrow discs reads that their
  watches are "your own", then finds the other five can read every rating; the assistant offers to
  add a want; a friend's page reports, as if a shortfall, actions no member has.
- **Fix and cost:** one member read-through, not three fixes: R4's disclosure line in setup and on
  the Privacy page; the person page says "Members don't add copies or wants" (or hides those two
  sections for a member); Recent activity drops admin housekeeping for anyone but the admin; R3's
  role-aware prompt. Extend AK2's e2e walk to the person page and Recent activity. About half a day
  with PV59-01 and AI58-01 together.
- **Where it goes:** one row with PV59-01 and AI58-01 ("a member's first week"), after the
  morning-job rows.

### UX62-03 — Low — Wanted has been empty for a month, and three surfaces still speak as if it is in use
- **Evidence:** observed (production, read-only) — on 12 Dec at 08:03 the admin and the keeper were
  each sent "Boxing Day Sales starts in 14 days", opening the Wanted page; the body (harness, same
  job) reads "Now is a good time to check your wanted list". Wanted has had 0 live rows since
  24 Nov (STATE's 16:35 re-check). observed (harness) — a member's Wanted reads "Nothing on the
  wanted list yet"; Home's "On Wanted" label appears only when a set's missing film is wanted, so
  with Wanted empty Home makes no such claim: **STATUS's "on Wanted" example is stale, the screen is
  true.** R6's MK61-06: with Wanted empty, eBay looks only for upgrades and no screen says so.
- **What the user or operator experiences:** a sale push sends two people to an empty list; Deals
  shows only upgrades without saying why.
- **Fix and cost:** when Wanted is empty, the sale-season push says "Nothing is on Wanted" and opens
  Deals; one line on Deals and Wanted (MK61-06's ten minutes). Whether Wanted is still wanted is
  the owner's call. About an hour with a test.
- **Where it goes:** with MK61-06; defer if the owner retires Wanted.

### UX62-04 — Low — The admin's own rows speak of the admin in the third person
- **Evidence:** observed (harness, the admin's Home and Needs you) — App rows, which only the admin
  sees, end "Ask <the admin, by name> to check this scheduled job in Railway" on three jobs, and the
  admin's own phone row reads "<the admin, by name> has no phone getting notifications". implemented
  — the attention read (`attentionRows`) is enabled only for the admin role.
- **What the user or operator experiences:** the one person who can act is told to ask themselves.
  Small, but it is the first block of their Home on any morning something has stopped.
- **Fix and cost:** "Check this scheduled job in Railway" and "Your phone is not getting
  notifications" for the reader's own rows; keep names for "Waiting on others". Twenty minutes and
  a component test.
- **Where it goes:** new Low row, with the next Home or Needs you work.

### UX62-05 — Low — A member whose diary reads nothing is told nothing, and so is the admin
- **Evidence:** observed (production, read-only, by role) — of the four members, one has a
  Letterboxd name, 0 watches and one sync ever (manual, 19 Dec: 0 entries read, 0 written, no
  error); the weekly sync has not run for them since. observed (harness, the member's Watch
  history) — the panel shows the last sync's date and "0 watches logged", nothing more; "Read 0,
  wrote 0" appears only on the screen of a sync just run. A failed sync prints the stored exception
  text as it is (on the harness, a Python connection error's own words); production has stored no
  sync error ever, so this is latent. Home shows "You've watched 0%, 0 of N titles" (observed on the harness for a member with no
  watches) and no reason. No daily-check row, Needs you row or People-screen line names a person
  whose diary returns nothing; `identify` and the phone rows are the only per-person checks.
- **What the user or operator experiences:** the member set up Letterboxd and sees an empty
  history, with nothing to say whether the name is wrong, the diary private, or nothing logged;
  the admin finds out only by asking. "Would the app notice they were stuck?" No.
- **Fix and cost:** when a sync with a username reads 0 entries, keep the fact on the person: their
  Watch history says "Letterboxd returned no diary entries for that name: check it is right and
  your diary is public"; the People screen shows the same line to the admin. An hour with tests.
- **Where it goes:** new Low row with UX62-02 ("a member's first week").

### UX62-06 — Low — The phone notice names what a member will miss, but not the one push members now get
- **Evidence:** observed (harness, every member's Home, light and dark) — "This phone is not
  getting notifications · Cinema trips, loans and movie nights will not reach you"; the keeper's and
  admin's say "Cinema trips, loans and finds". implemented — the line is fixed text in
  `PhoneNotice.tsx` (AK2's member wording); AQ1's daily Needs you push (#444) came later and is not
  in it, though it is a member's main push (one of the first two daily pushes went to a member,
  `LIVE.md` §4). observed — two members' phones have never been registered (production, 20 Dec on).
- **What the user or operator experiences:** a member weighing whether to turn notifications on is
  not told the morning reminder of their own questions and loans exists.
- **Fix and cost:** name it first: "Your morning reminder, cinema trips, loans and movie nights".
  Ten minutes and the component test.
- **Where it goes:** with UX62-04.

### The moments, followed end to end (headline question 1)

| Moment | What the walk and the data show |
|---|---|
| The 08:03 push, tapped | Holds. The job run on the harness wrote "1 question to answer · <title> in your diary" for a member and "1 disc to put back · <title>" for the keeper, both opening Home; Home's Needs you led with the same item, same words, light and dark. A member with nothing of their own got no push (as #444 says). |
| A member's first week | Collection first (AR1 holds for every role); the phone notice second for anyone without a phone; then the story breaks on privacy and two-person wording (UX62-02) and on an empty diary nobody explains (UX62-05). |
| A phone that never registered | The person's own Home says so (AG3); the admin sees it under "Waiting on others" (AQ3); the admin is still pushed once when it starts, as #446 records the owner chose. The member is not told what the daily push would bring (UX62-06). |
| A failure on the morning | The person a failure affects hears nothing: one bad row stops every push (CR56-01), nothing outside the job notices (DS57-02), a member's failed assistant reply is told "the admin has been told" while the admin's check stays green (AI58-02, -03). R1–R3 own the fixes; the UX cost is that silence reads as "nothing needs you". |
| Buying | Deals is grey placeholders with half-titles (UX62-01), every shop "was" a green saving (MK61-02), a sale push to an empty Wanted (UX62-03). |
| Movie night, trips | Not run for real since 6 Nov (P2). On the walk a member can start a night and choose who is in from all six; the night's "told / held / not told" (AL3) is the only word on an invitee with no phone. The 28 Dec trip's two invitees have had pushes delivered (`LIVE.md` §4). Judged from code and one screen, not use. |

## 3. Follow-through corrections (rows of the pack's table in this lens)

| Row | Pack says | Corrected to | Evidence |
|---|---|---|---|
| UX54-04 44 px targets | claimed (#393) | **holds under a touch pointer**: 10 screen loads, 3 misses (Home's featured title link 28 px tall, "All 3" 30 px wide, a loan's title link 24 px; each row has a larger control beside it). Under a fine pointer controls are 36 px by design (`index.css`) | observed, harness with touch emulation |
| UX54-05 entry chunk | budget 780,000 / 240,000 | the built entry chunk is **704,210 B raw, 221,067 B gzip** (90% and 92% of budget) | computed from the harness build at `dce0a19` |
| Contrast | not measured | muted and label text **≥ 4.84:1 in dark, ≥ 5.47:1 in light** on every screen walked (WCAG AA 4.5:1) | observed, computed per screen |
| D55-02 / AK2 | claimed + guard exists | holds on screen: none of the seven phrases on Home, the assistant, Wanted, Loans, Settings, Needs you, film pages; the gap is off those screens (UX62-02) | observed |
| LIVE §2 / STATUS "on Wanted" | a line on Home may be untrue | Home is true: the label needs a wanted film; STATUS's example is stale | observed + implemented |
| R1's hypothesis "2 discs to put back · Heat" | open | by design: the title counts tasks, the body names distinct films; honest | implemented (`daily_wording`) |

## 4. Queued and parked items in this lens, re-verified

| Item | Verdict |
|---|---|
| The owner's words since 16 Nov | **#445/#446** (Home only yours, phones theirs): fixed on Home and Needs you, push to the admin kept by choice. **#448/#449** (trip front and centre): fixed; the collection leads for every role. **#429** (phone said broken): the own-phone line is true on the harness. **#408** (the duplicate prompt), **#405** (the dropped rating), **#430** (tickets booked), **#422** (clunky night): not walked with real use; code and R1's tests only. **#407** (solve them): Disc specs and diary questions settled by rule; the member's one open question reads plainly. |
| AQ4 "Questions done" | not exercised: no finished question on the walk; R1 proved the fold |
| Nothing queued in this lens | — |

## 5. For reconsideration · Hypotheses · Limitations · Probe log

**For reconsideration.** #420 (AK2) scoped a member's wording to screens with full-access
actions; the person page, Recent activity and the assistant's own words were outside it
(UX62-02, AI58-01). #446 kept the admin's push for another person's phone: still the case at
`dce0a19` (observed on the harness), consistent with the decision; no new evidence against it.

**Hypotheses (not verified).** A sale whose disc is the film that finishes a set (Home's "One film
from finishing") can never meet it on Deals, because a set's missing films are not catalogued, so
the deal reads "Not matched"; production has no such pair today (computed: 0 of the one set one
film away). Home is long for a member (about 2,300 px at 390 wide) whose lower half (value, Highlights, sets) is built for collecting, not borrowing; not judged
without use data.

**Limitations.** Six days of member use; reads leave no row. No real phone, no iOS Safari, no
lock-screen push (the harness decrypts pushes; none was delivered here, every person had no
device). WebKit cannot run on this Mac. The movie night and trip flows were not run through. The
setup wizard was not walked this time (the delta review walked it on 15 Dec; PV59-01 quotes its
line). The People screen's route was mistyped in the walk (404), so it was not seen. Cinema
screens were empty on the harness (no programme seeded).

**Probe log.**
- Harness: the e2e harness at `dce0a19` from the review worktree (dependencies installed offline into
  the worktree, gitignored), a throwaway pgserver in scratch, Chromium headless, two runs: 35 screen
  loads (desktop pointer) and 10 (touch emulation), a fresh context per route; synthetic people
  (three members added through the admin's own route), diaries, one diary question, two loans,
  three sets, six sale deals; `run_reminders` run once as Railway runs it. The 08:00 job reached for
  two synthetic Letterboxd feeds and the fake world refused both (nothing left the machine).
- Production, read-only (`mcu_readonly`): 7 projected SELECTs (pushes by role and category since
  15 Dec; sale-season pushes, 8 rows; set shapes, 3 rows; set films against live deals, counts;
  diary syncs by role since 18 Dec; diary sync error kinds, 0 rows); 2 refused (push subscriptions
  are withheld from the role, as they should be). Nothing written; no transaction left open.
- Outside calls: none. Paid calls: none. `gh`: none.
