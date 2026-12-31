# Delta review — 31 Dec 2026 (since wave 3, 24 Dec)

**Reviewed SHA `2165a19`** (production's API reported it at 00:15 GMT and again before this was
written) · since wave 3's `dce0a19` · read-only · paid calls: none · procedure:
`docs/agent-commands/review-wave.md`, the monthly delta review. Roles, not names: the repo is public.

**Evidence labels:** observed (a live row, a log or the screen), computed (worked out from those by
a query or script), proved (the real function or API driven), implemented (read in the code).

## Verdict

**Sound, with six findings: three Medium, three Low, no High.** A full panel is not justified now.

- **One is live:** a card high on Deals is a different film from the one it names, and it was pushed on
  30 Dec. It leaves by itself on 2 Jan.
- **Movie night holds where it matters most:** closing times, two people acting at once, the
  migrations, and who can see a watchlist. Its loose ends are in copying a night and in the hours
  after midnight.
- **Wave 3's fixes hold,** with two gaps: another film reached Deals by a second route (D63-01), and
  the names guard is still off (D63-03).
- **The three changed rules made no wrong pick** that this review could find.

## a. What changed (52 first-parent commits; 337 files under `apps/` and `packages/`; migrations 093–097)

| Work | What it changed | Lens |
|---|---|---|
| Group AS (25–29 Dec) | Wave 3's fixes: jobs watched, deals, members' first week, sets, cinemas, live writes | follow-through, rules |
| 28–29 Dec fixes | Node 24, the shared poster, Deals' "Show more", two cinema labels, shop pictures | UX, follow-through |
| AT and AU (30 Dec) | Movie night rebuilt: a list per night, upvotes, watchlists, copying, the 06:00 close | all three |

## b. Findings

### D63-01 — Medium — A different film is on Deals under the wrong name, and was pushed
- **Evidence:** observed — an eBay listing whose title says "Pitt Jolie 2005" was stored on 30 Dec at
  12:25 as *Mr. & Mrs. Smith* (**1941**), £6.36 against £18.62. It went to the admin and the shelf
  keeper in the 18:21 push. It stays on Deals until 2 Jan, 12:25.
  computed — by the app's own order it is the seventh card, the first after the backed percentages.
  proved — the app's own matcher accepts the listing for the 1941 film, and refuses the same
  listing when the year comes straight after the title.
  computed — of the 12 eBay finds that still hold the seller's own title, 1 names only another film's
  year. **Corrected on 31 Dec:** this first said 1 of 1,080. An expired find keeps the film's title, not
  the seller's, so the other 1,068 could not have shown it.
- **Why:** the matcher reads a year only when nothing but format words stand between it and the
  title. Here the age rating and two actors' surnames do. Wave 3's MK61-03 was the same harm by
  another route (a subtitle after "3D"); that fix holds.
- **What a person experiences:** a bargain on a film that is not the one named. The card and the push
  show no percentage, only "under the few asks seen" (AG6's rule, which holds), and the card does
  carry the listing's own title. Somebody who taps from the push could still buy the wrong film.
- **Fix and cost:** when a listing names a year anywhere outside the film's own title, and none is
  within a year of the film's, refuse it. **Corrected:** on 234 captured listings the matcher accepts, it
  also refuses one right disc and one more wrong film. The same matcher feeds used prices and valuations, so the batch dry-runs those too. Small:
  one rule and its wrong-product tests.

### D63-02 — Medium — A copied night brings back the film you just watched, and nobody can take it off
- **Evidence:** proved and observed — a film was chosen, the night ended, and two of its three
  upvoters logged it. "Copy to a new date" still offered it, ticked. On the new night it reads "No
  upvotes yet"; there is no control to remove it, and the API refuses ("Take your upvote back
  instead") because there is no upvote to take back.
  computed — a film stops being offered only when **every** upvoter's diary has it, and **5 of the
  7 members have no diary**. With any of those five among the upvoters, that never happens.
- **What a person experiences:** copying last night's list puts last night's film back on it, against
  decision #476 ("one already watched since the old night does not come across"). Unticking it first
  avoids it; once copied, it stays for good.
- **Fix and cost:** leave out the film the old night settled on; let anyone on the night remove a
  copied film with no upvotes. Small; no migration.

### D63-03 — Medium — The names guard is still off, and as built it cannot be switched on with every name
- **Evidence:** observed — the repository secret it needs is not set, so every CI run since 29 Dec
  has checked nothing (DS57-03 stays open).
  proved — run by hand with the seven members' first names over everything since wave 3 (29,731
  added lines), it reports 47 matches, 18 of them since 29 Dec. All 47 come from one name that is also
  an ordinary word. The other six names give none.
  computed — **no member's name was added to a public file or commit message in that range.**
- **What happens:** following the instruction in `OWNER-ACTIONS.md` with all seven names would turn
  CI's first job red on ordinary code, and the allow list takes phrases, not a common word. That
  instruction also still says six members.
- **Fix and cost:** six names can be set now, safely. For a name that is an ordinary word, match it
  only when capitalised and not opening a sentence. Very small.

### D63-04 — Low — Nights from before 30 Dec say "No films were listed", and copying them brings none
- **Evidence:** observed — on 4 of the 13 past nights people put films forward (20, 8, 2 and 2). Each
  now shows an empty list, and "Copy to a new date" says "No films left to bring". So copying a list
  works on none of the 13 real nights; it will work on every night from now on.
  computed — nothing is lost: all 32 entries are on the watchlist made from the old shared list.
- **What a person experiences:** a sentence that is not true, on 29 Dec's night above all.
- **Fix and cost:** for a night with no list, read the films people put forward at the time. They are
  still stored, so no live write and no migration. Small.

### D63-05 — Low — Between midnight and six, a night still running is filed as past
- **Evidence:** observed, at 00:32 on the harness — a night planned for the evening before, still
  open: the Movie night tab lists it under "Nights with no film"; a film's page says "No movie night
  is coming up"; Home says "Movie night in progress".
  proved — a night started "for tonight" after midnight closes at six that same morning.
- **Why:** the server closes a night at six; the web app still turns the page at midnight. **This is
  CR56-03's trigger** (London days worked out separately in many places), and it has now fired.
- **What a person experiences:** nobody can add a film from its page after midnight, during the night.
- **Fix and cost:** the web asks whether the night is open, not what day it is; a night started
  before six says when it will close. Small, built with D63-02.

### D63-06 — Low — You cannot leave a watchlist, are not told you are on one, and Privacy does not mention it
- **Evidence:** proved — only the maker can change who is on a watchlist; no route lets a person
  remove themselves; being added sends nothing. If the maker's account is erased, nobody left can
  rename it, delete it or change its people.
  observed — the Privacy page covers movie nights joined, but not watchlists, or that everyone on one
  sees who upvoted what. The one live watchlist holds three people and 32 films.
- **What a member experiences:** a list with their name on it that they did not ask for and cannot leave.
- **Fix and cost:** a "Leave this watchlist" control; if the maker goes, whoever has been on it
  longest takes over; one line in Privacy. Small. Whether to notify is a choice (section h).

**Too small to count:** an ended night is titled "Tonight" for up to 12 hours; a watchlist's "Name and
people" and "Delete" sit below every film, about six screens down on the live one.

## c. Checked and holding

**Movie night (code and data)**
- **Migrations 095–097 carried everything:** 32 entries put forward became 31 films with 32 upvotes; one
  film was added since. STATUS says "32 upvotes", which is the stored rows. The screen shows 30: two
  are used up, because that person has since logged the film.
- **Closing at six:** 7 cases across both clock changes, the database and the code agreeing.
- **Two people at once:** three people adding one film make one card with three upvotes; two choosing
  different films give one winner and one clear refusal.
- **Nothing assumes the old single list:** the assistant has no movie night tools, and merging or
  deleting a film moves or guards its list entries.

**Privacy (the real API, driven as people not on the list)**
- A member, and the admin, not on a watchlist: 404 on all nine calls that touch it. 14 night routes: 404.
- 154 other reads as those two people (122 answered, the rest refused or invalid): no mention of its
  name, its id or its film.
- On it but not its maker: 403 for renaming, deleting and changing people.
- No push or notice names a watchlist or its films; the calendar and assistant code never read one.

**Screens (390 × 844; admin light, keeper dark, member light)**
- Home, Needs you and Deals read clean. A member sees no money and is refused Deals. "Show more"
  reaches the last deal. An RRP is called an RRP.

## d. Follow-through: wave 3's 36 findings

**33 shipped or settled, 1 partly, 2 open.** All seven CI jobs are green at the reviewed SHA, which holds
each fix's own tests; the last column is the evidence beyond that.

| Finding | Status | Fresh evidence |
|---|---|---|
| CR56-01 one person stops the 08:00 job | holds | 30 Dec beat: no failed step, check or person |
| CR56-02 a sixth title key | holds | its CI guard is in place and green |
| CR56-03 London time in 16 files | **trigger fired** | D63-05; still 16 files |
| DS57-01 the sale check can stop unseen | holds | its own beat, 30 Dec 03:02: 257 deals, 3 shops |
| DS57-02 nothing watches the 08:00 job | holds | the eBay job calls the watcher first; it ran at 00:23 today |
| DS57-03 nothing stops names going public | **open** | D63-03 |
| DS57-04 hand-run live writes | holds | both writes since have an audit row with count, word and backup |
| DS57-05 backups reach 23 days | shipped | 8 copies, back to 6 Dec; its first prune is due 1 Jan |
| DS57-06 backups listed publicly | accepted | decision #452; Privacy says so |
| AI58-01 the prompt predates members | holds | the prompt states a member's access; canary 7 of 7 on 25 Dec, code unchanged since |
| AI58-02 a dropped reply leaves no trace | shipped | no real failure yet: 6 calls since 24 Dec, none failed |
| AI58-03 failure wording | shipped | in the code; no real case yet |
| AI58-04 the model's retirement | read today | Claude Sonnet 5 is active, retired no sooner than 30 Jun 2027 |
| AI58-05 the allowance's words | holds | the screen says "assistant calls"; the reset is UK midnight |
| PV59-01 diaries shown, untold | holds | Privacy says everyone sees them, with ratings |
| PV59-02 names in public files | holds | none added since 24 Dec |
| PV59-03 no notice, no way to leave | shipped | Privacy and "Remove and erase" are there; never used for real |
| PV59-04 working copies on the Mac | **partly** | the runbook is right; the 18 files are still the owner's to clear |
| CT60-01 owned films missing from sets | holds | my own query: 0 missing without a reason |
| CT60-02 listings split from their film | holds | 71 of 73 current listings have their film |
| CT60-03 a format change keeps the page | holds | its daily check is ok |
| CT60-04 Vue after midnight | shipped | no late showing listed yet |
| CT60-05 set rule edges | holds | 109 owned places left out, each with a reason |
| MK61-01 shop pictures not drawn | holds | 304 of 305 live shop deals have an allowed picture; the other is Second Sight's |
| MK61-02 every "was" a saving | holds | section e |
| MK61-03 a different film as a deal | rule holds; **harm recurred** | D63-01 |
| MK61-04 Arrow read to the cap, silently | holds | the beat says two shops hit the limit |
| MK61-05 yearless namesakes | holds | 19 shop deals linked to a film; none looks wrong |
| MK61-06 Wanted empty, untold | holds | Wanted is still empty; Deals says so |
| MK61-07 the estimate has no date | holds | Home dates it |
| UX62-01 "done" judged on rows | holds | the step is in the close-out; 9 browser specs use it |
| UX62-02 a member's first week | holds | walked as a member: no two-person wording |
| UX62-03 speaks as if Wanted is used | holds | same line as MK61-06 |
| UX62-04 the admin in the third person | holds | its tests; no admin row was failing to read |
| UX62-05 an empty diary, unexplained | holds | its line is in the code and tests |
| UX62-06 the phone notice omits the push | holds | seen on Home: "Your morning reminder…" |

**Earlier triggers:** D55-04 (an import of over 1,000 films) has not fired. The Pillow exemption (#431)
stays: 13.0.0 is still the newest and has no fix. Price charts (Batch 21) still wait for real wants.

## e. The three rules that now decide for people

| Rule | Live picks against it | Changed by a person since |
|---|---|---|
| A shop's saving (AS4) | 305 shop deals; no price has dropped in 3 nights of records, so 0 savings are due | 0 (no deal has ever been dismissed) |
| Which film a listing is (AS9, #470) | 73 current listings: 71 matched, each read by eye, none wrong; 1 is an event, 1 has no film | 0 automatic picks; 10 waiting cards answered on 28 Dec |
| What a set holds (AS8) | 40 sets, 850 owned places; all five films that were missing are back; Lean is 16 of 16 | 0 ("Doesn't count" has never been used) |

AS4's first real test is a shop price that falls. Until then the only percentages on Deals are eBay's.

## f. Read-backs due

- **#470, met:** "Dune: Part Three - IMAX 2D (12A) - Open Caption" found its film at 08:03 on 30 Dec.
- **Daily check, 30 Dec:** 43 of 43 app rows ok. Of 16 rows about people, 4 are not: each is someone
  whose phone gets no notifications.
- **Jobs:** ten beats, no failures. One shop has given no deals for five nights; its sale ended on 28 Oct, so
  the check is quiet by design.
- **Still waiting:** Vue's first showing after midnight (AS9); the assistant's first real failure (AS10);
  the 1 Jan backup (AS11).

## g. Proposed batches (nothing is built or added to the ledger)

| Batch | Fixes | Risk | Model and effort |
|---|---|---|---|
| 1. A year anywhere in a listing's title | D63-01 | Decides for people: dry-run on stored finds, prices and valuations first | Opus 5.6 `xhigh` |
| 2. Movie night's loose ends | D63-02, -04, -05, -06 | Web and API, no migration | Opus 5.6 `high` |
| 3. The names guard and ordinary words | D63-03 | CI only | Sonnet 5.6 `medium` |

Each is small. Most of the wait is CI: about 40 minutes on the pull request and 40 more on `main`.

**New standing checks:** a CI wrong-product case for a year late in a title (batch 1); a browser case
that copies a night after its film was watched, and one at 00:30 (batch 2); the guard's own test with
a name that is an ordinary word (batch 3).

## h. Decisions

1. **Build batch 1 first?** Recommend yes: it is the only finding that has already misled someone.
2. **Build batch 2?** Recommend yes, before the next real movie night.
3. **Build batch 3, and set the names secret?** Recommend yes: set the six names that are not ordinary
   words now, and the seventh once batch 3 ships.
4. **Tell a person when they are added to a watchlist?** Recommend a line on their Home, no push.

**Escalation:** not now. No High, and the changed deciding rules were checked here and held. By the 6–8
week cadence the next full panel falls between 4 and 18 Feb.

## i. Choices made on the owner's behalf

- Findings are numbered D63 (wave 3 ended at Batch 62).
- D63-04 is Low, not Medium, because no film was lost.
- D63-02 is Medium because most members keep no diary, so it is the usual case.
- The guard was run by hand with the real names, kept in a gitignored file and deleted afterwards.
- STATUS.md's "32 upvotes" was left alone: this branch holds only the report.
- D63-01's place on Deals was first drafted as "top card, 66%", from the stored row. The app's own
  ordering corrected it before this was written up: wave 3's lesson, still worth having.

## j. Not covered, and the probe log

- **Not covered:** a real phone; Firefox and WebKit by hand (CI ran both, green); real eBay, shop or
  cinema pages; the assistant asked anything; an erase on real data; catalogue, valuation and
  assistant code beyond the follow-through.
- **Not certain:** some eBay finds name no year and share a title with another film (*Ghost in the Shell*,
  *Robin Hood*, *Village of the Damned*). Nothing the app stores can say whether they are right.
- **Not swept for watchlist leaks:** the calendar feed's own address and routes needing an id the harness
  had none of. Their code was read instead.
- **Production:** read-only role only, small reads. `health_checks`' messages about people were not
  read. Nothing written, nothing sent.
- **Local:** the browser harness on its own throwaway Postgres; 74 screenshots, kept out of the repo.
