# Batch 60 — Catalogue integrity, with cinema identity (wave 3, pass R5)

**Pass R5** · reviewed SHA `dce0a19` · lens: an archivist and cataloguer (what a Blu-ray.com
database editor does by hand) · read-only · paid calls: none · outside calls: none. People are
named by role only: the admin, the keeper (full access) and the members (four, since 18–19 Dec).

## 1. Summary
Grade **B+**. What the rules decided alone is right: all 31 disc pages settled by rule on 23 Dec
passed their year check at the 02:04–02:08 fetch and match their copy's format, the two that
failed went back to the queue, and the members' 774 imported watches show no wrong film. The
defects sit where nothing compares the result with what is owned: four owned classics are missing
from all seven sets they belong in, so "Completed: David Lean 15 of 15" is a set of 16 (CT60-01);
three cinema listings sit apart from their film and the review queue prompts nobody (CT60-02).
1. **Correct and safe:** #439's 31 pages 31 of 31 right film by year, 31 of 31 right format;
   992 of 995 pages across the collection match their copy's format (CT60-03 the 3).
2. **Honest with its user:** set counts are one short in 7 of 40 sets (CT60-01); Home's
   "completes" lines hold today only because each missing film is owned.
3. **Doing its job:** members' watches land on the right film (0 of 774 dated before the film's
   year; 21 of 21 namesake cases consistent); the 28 Dec trip's film agrees with the live listing.
4. **Would a failure be noticed:** no check compares sets with owned credits (CT60-01), names a
   cinema film waiting for review (CT60-02) or a recurring Vue gap (CT60-04).
5. **Run and changed cheaply:** every fix here is an hour to half a day; the one structural gap
   is that the set refresh records none of its reasons (CT60-01).

## 2. Findings (5: 0 High, 0 Med-High, 2 Medium, 3 Low)

### CT60-01 — Medium — Four owned classics are missing from every set they belong in, so seven sets count one short
- **Evidence:** computed — every owned film whose stored credits make the set's person its
  director, or a top-ten-billed actor not as themselves, checked against `member_tmdb_ids`: 7
  memberships missing across 7 of the 40 sets, all of 4 films, each film missing from *every* set
  it belongs in — a 1957 war film from both its director's set and its lead actor's, a 1948
  western from both its director's and its star's, a 2006 crime film from one actor's, a 1959
  thriller from its director's, and a 2018 drama from its director's. observed — all are owned
  (one copy or more), identified, with the credit stored (director; billing 0–1). implemented —
  `select_members` drops a credit for six reasons (TMDB's `video` flag, the discover list of
  films ≤ 40 minutes, job, billing, AR2's self rule, no date or votes) and records none of them;
  `refresh_sets` logs only per-person errors. Because a film drops out for every person at once,
  the cause is in the film's own TMDB record or the shorts list, not in AR2's rule (its regex
  leaves none of these roles). TMDB not read to confirm (no key outside the run environment).
- **What the user or operator experiences:** Home's "Completed: David Lean 15 of 15" is a set of
  16 with one owned film nobody can see in it; the Eastwood director set reads 39 of 40 when 40 of
  41 are owned, Hitchcock 48 of 54 for 49 of 55. The "completes <set>" claims hold today only
  because every missing film is owned; a missing film that is *not* owned would never be named.
  AR2's read-back ("823 owned memberships before and after") could not see it: it compares the
  sets with themselves.
- **Fix and cost:** make the refresh say why it dropped each credit of an *owned* film (one line
  per drop in its result), and add a check, in the refresh and the daily check, that names an
  owned film credited to a set's person but missing from the set. Then fix the cause the log
  shows. Half a day with tests.
- **Where it goes:** new row in the remediation group; it is the guard AR2 lacked.

### CT60-02 — Medium — Three films this week slip the cinema title rules, and no prompt names a cinema film waiting a month for review
- **Evidence:** observed — of the 57 programme films with showings from 24 Dec, 47 are verified,
  6 wait in review, 3 are `unverified` and 1 is an event. The 3 unverified are films the app
  already knows under another listing: Cineworld's "Dune: Part Three - The IMAX Experience" (41
  showings, from 2 Dec) beside the verified film at five other cinemas; Everyman's "Disney's Hexed"
  (4, from 8 Dec) beside "Hexed" at five; Cineworld's "ZERO A.D." (13, from 24 Dec) beside "Zero
  A.D.: The Birth of Christ". proved — the real `read_title`, driven with those listing titles,
  leaves "- The IMAX Experience", "(IMAX)" and "Disney's" in the search; only "IMAX 2D (12A)"-style
  suffixes are stripped. implemented — the programme groups an unverified film under its own source
  key, so it is listed as a separate title with no film page, owned or seen mark; only `review`
  films reach the Identify page's cinema list (`cinemas/review`), and neither state is counted on
  Needs you, the daily push, Home or the daily check (`identify:waiting` reads catalogue proposals
  only). Two review films have waited since 21 and 25 Nov (34 and 17 showings); 96 films are in
  review in all, 179 unverified.
- **What the user or operator experiences:** anyone looking up the Dune IMAX showings at the
  nearest multiplex finds them under a second, unmarked "film"; a trip planned from it would carry
  the source key, not the film. The admin is never told a listing needs a decision.
- **Fix and cost:** add "the IMAX experience", "(IMAX)" and a studio's possessive ("Disney's",
  "Pixar's") to the title rules, with tests from these three listings (an hour); when a listing's
  cleaned title and date window match one verified film at another cinema, join it (half a day);
  count review films older than a week on the admin's Needs you and in the daily check (an hour).
  CT52-05 found the same shape; AG7 fixed the three listings it named, not the class.
- **Where it goes:** new row in the remediation group, with CT60-04.

### CT60-03 — Low — A format change keeps the old format's disc page: three 4K copies show a Blu-ray's specs
- **Evidence:** computed — of 995 live copies with a Blu-ray.com page, 992 have a page of their own
  format (671 Blu-ray, 321 4K) and 3 are 4K copies holding a plain Blu-ray page (a 1994 thriller,
  a 2011 thriller, a 2010 thriller). observed — each was changed from Blu-ray to 4K by a person
  after its page was fetched (`admin_actions` updates on 23 Oct, 25 Oct and 5 Nov, `formats` from
  `blu_ray` to `4k_uhd`). implemented — the copy update writes `formats` and touches nothing the
  page gave the copy; `forget_page_fields` runs only when the film changes (AG4, `found_for`) or
  when a person clears the page, so nothing queues a new lookup for the new format.
- **What the user or operator experiences:** the copy's detail shows 1080p video and the Blu-ray's
  audio and features for a 4K disc. No check names it: the daily "copies:same-page" check groups by
  page, not by format, and the Disc specs page lists only discs with no page.
- **Fix and cost:** when `formats` changes the format label the page was chosen for (4K ↔ Blu-ray
  ↔ DVD), forget the page fields and put the copy back in the spec queue; a one-off sweep for the 3.
  A test per door. About an hour. This is CT52-02's door (the film changed) for the format.
- **Where it goes:** new row in the remediation group, with the "every door joins the re-lookup"
  rule (AG4) extended to the format.


### CT60-04 — Low — Vue's after-midnight showings are dropped every time, and that is 7 of the last 10 `partial` runs
- **Evidence:** observed — `cinema_screenings` since 1 Nov: 0 showings at Vue starting 00:00–03:00
  London, against 24 at three ODEONs (latest 20 Dec 00:45); the 7 runs on 15–19 and 22–23 Dec are
  `partial` only because of Vue's "showing differs from the requested civil date" (`failed:
  false`). implemented — `parse_vue` asks Vue for one civil day, Vue lists a 00:30 showing under
  the evening before, and the parser drops it as an error; the next day's answer does not carry it.
  Of the 21 `partial` runs since 15 Nov, 14 are real reader breaks (ODEON 15–16 Nov, a timeout and a
  500 on 20 and 23 Nov, CinemaTimes 2–13 Dec) and 7 are this. The daily check's venue row stayed ok
  throughout.
- **What the user or operator experiences:** late shows at Vue (a launch week's midnight
  screenings) are missing from the programme; and "partial", which CR49-04 rebuilt to mean "a
  cinema read less than its source can", is again mostly one known gap nobody acts on.
- **Fix and cost:** accept a showing up to the early hours of the next civil day when Vue lists it
  under the requested day (store it under its real date), with a fixture of one 00:30 showing. An
  hour.
- **Where it goes:** with CT60-02.

### CT60-05 — Low — AR2's rule takes "Future Self" and "Self-Made Man" out, and keeps "Interviewee" and "(archival)" in
- **Evidence:** proved — the real `_as_self_or_archive`, driven with 30 crafted character names:
  "Self", "Himself", "Herself (archive footage)", "Self - Narrator" and "Self (voice)" leave, as
  meant; "Mr. Selfridge", "Narrator", "Host" stay, as meant; but "Self-Made Man", "Older Self",
  "Future Self", "Self-Destruct Voice" and "The Man Himself" also leave (a hyphen or a preceding
  word is a word boundary), and "Interviewee", "Presenter", "Jesse James (archival)" and "Myself"
  stay. computed — no owned film is affected: every owned top-ten credit of a set's actor that is
  missing from the set is one of CT60-01's 7, none a self role; in all 121,009 stored credits only
  2 real roles match the rule outside its intended start ("Musician - Himself", "Billy Bush (Self)",
  both truly self). The 233 removed missing films were not re-read (no TMDB key outside the run
  environment), so false removals among them are unmeasured.
- **What the user or operator experiences:** nothing today; a time-travel film's lead credited as
  "Future Self" would vanish from an actor's missing list without a trace.
- **Fix and cost:** anchor the rule to the start of the credit ("Self", "Himself (…)", "… (archive
  footage)") and add the three documentary words; tests from these names. Under an hour; fold into
  CT60-01's refresh log so a drop says which rule took it.
- **Where it goes:** with CT60-01.

## 3. Follow-through corrections (rows of the pack's table in this lens)
| Row | Pack or docs say | Corrected to | Evidence |
|---|---|---|---|
| #439 queue | 167 (pack); 165 (STATUS, OWNER-ACTIONS) | **160 on the page**: 167 `needs_you` rows less 7 for copies removed 14 Oct–18 Dec, which the page's scope leaves out; "199 became 165" counted those 7 and dropped the 2 that came back | computed (the page's own `coverage` scope) |
| #439's 2 returns | failed the year check "at write time" | failed at the 02:04–02:06 fetch, as #437 designed; each also raised an Identify doubt the admin kept | observed |
| #439's 31 | to judge | 31 of 31 fetched, year check passed, page format = copy format (9 4K, 22 Blu-ray); 12 are box-set copies taking a single release's specs, as #406 allows | observed |
| AR2 read-back | "823 owned memberships before and after" | 843 now (summed per set, 24 Dec 18:xx); method unstated, not chased | observed |
| AR1 "on Wanted" | STATUS: Fear and Desire "(Kubrick, on Wanted)" | cannot be: 0 live wants since 24 Nov, and Home's flag reads only live wants, so it shows no "On Wanted" today | observed, implemented |
| Actor set change | Oldman in, Rains out "unrelated to the rule" | holds: owned top-ten credits Oldman 20, Rains 19; seven actors tie at 20 for the last places, broken by name, so one copy bought or sold moves a set | computed |
| 9 films, no copy or watch | members' import? | all created 8–9 Sep: the old test wants' films (one, a 1940 namesake of a 2004 film, is CT52-04's); none from the members | observed |

## 4. Queued and parked items in this lens, re-verified
| Item | Verdict |
|---|---|
| CT52-02 / AG4 (a moved copy keeps the old page) | accurate: `found_for` forgets page fields on a film change; the format door is CT60-03 |
| CT52-05 / AG7 (cinema titles slip the fold) | decayed: the three named listings fixed; three new ones slip this week (CT60-02) |
| CR56-02 (S1's own title key) | accurate and harmless here: the 7 "exact title" picks all passed their fetch |
| D55-04 (spread first sync dates after a >1,000-film import) | trigger not met: 318 films added since 18 Dec |
| OWNER-ACTIONS "Disc specs: 165 discs" | decayed: 160 (above) |

## 5. For reconsideration · Hypotheses · Limitations · Probe log
**For reconsideration (#406, box sets take a release's specs):** the page also writes the copy's
`release_label`, so one box set's three discs show three labels (Sony, StudioCanal, Optimum), and
the Bond box shows Fox and Warner. #406 keeps the edition off the copy; the label is the same kind
of claim. Leave it to the owner whether box-set copies should keep a label at all.

**Hypotheses:** CT60-01's cause is a TMDB-side flag on those four films (the `video` flag or the
≤ 40-minute discover list) — one TMDB read per film would settle it. The 179 unverified cinema films
hold more split identities than the 3 with showings this week.

**Limitations:** no TMDB, Blu-ray.com or cinema page read (no key outside the run environment; the
caps were left for R6). The 233 AR2 removals were not re-read, so false removals among missing
films are unmeasured (owned: 0). Editions on the 31 pages judged from stored rows, not the pages.
Member watches judged by date and namesake checks, not against their diaries. No probe wrote
anything; no throwaway database was needed.

**Probe log** (production read-only through `mcu_readonly`, one statement per call; nothing left in
a transaction):
| Probe | Size |
|---|---|
| #439's 34 lookups with copies, labels, fetch times | 34 rows |
| box-set copies with labels and pages; page format vs copy format (all 995) | 55 + 3 rows |
| audit rows of the 3 format-changed copies | 7 + 7 rows |
| completion sets: shape, Lean and Kubrick members, closest sets, owned-credit misses, ranking | 40, 28, 8, 7, 24 rows |
| stored characters matching AR2's rule beyond its start | 2 rows |
| members' syncs, watches by stratum, namesakes, dates before release, questions | 5, 2, 21, 3, 3 rows |
| films with no copy or watch | 9 rows |
| cinema runs' per-venue errors since 14 Nov; after-midnight showings by venue | 86, 10 rows |
| programme films with future showings, identity, review age; the trip vs its showing | 57, 9, 1 rows |
| Disc specs counts and scope | 4 queries |
| ~45 SELECTs in all (a few refused by the wrapper and re-sent) | |
| Real-function probes from scratch (`_as_self_or_archive`, `read_title`, `same_title`) | 30 + 12 inputs |
Outside calls: none. Paid calls: none.
