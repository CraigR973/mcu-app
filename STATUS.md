# STATUS — MCU App

## Now

**29 Dec: two cinema labels no longer hide a film (#470, PR 245).** "Preview: The History of
Concrete" (GFT, 29 Dec 20:40) and "Dune: Part Three - IMAX 2D (12A) - Open Caption" (the Science
Centre, 10 Jan) each sat apart from their film, because the title rules knew neither label. Both now
read as the film's own title; so do "Open Captioned" and "Open Captions". A label counts only when a
colon, a dash or brackets set it off, so *The Preview Murder Mystery* and *The Open Caption* keep
their names. The time itself now says "Open captions", as it says IMAX (#463): the film page's "Listed
as" line names the listing, not which of the cinema's times it is. **Read over all 383 titles of the
1,277 live listings, before and after: those two change and nothing else.** No live write: a lookup
made under the old title is asked again, so the 08:00 job of 30 Dec applies it. A red `main` (#471,
below) held the merge past this morning's, so *The History of Concrete*'s one showing, tonight, has no
film. No migration or paid call. **Next:** housekeeping, then the read-backs under Next.

**29 Dec: main's browser job is steady again (#471, PR 246). No app code changed.** It went red on Deals'
merge (run 52468892903), in WebKit only, for two reasons, both in the tests. *Deals:* the case tapped a
deal further down within 400 ms of Back, while the app still holds the place it put back. The driver's
own scroll was undone three times, and its fourth try left the deal half off the top, where dismissing
it makes the browser scroll back one row to keep the rest still. The case now turns the wheel, as a
reader does, and checks that position too. *Dictation:* 1 of the last 32 browser jobs landed on a
machine whose WebKit has no speech engine, where the app rightly hides the button. The case checks
that, supplies a stand-in and requires the button as before, and prints a line when it happens. *And:*
the harness no longer waits for a page already left, which failed the eBay accounts case once.

**29 Dec: Deals reaches every deal, 60 at a time (#469, PR 244, `f0e2ea6`).** It sent its first 60 and no way to

the rest: 60 of 288 on 29 Dec, 60 of 101 Films' 151. A **Show more** button under the last card brings
the next 60 until none are left, inside any filter; a changed filter starts again at the first 60. The
page asks for one longer list (120, 180, 240) rather than a second page, so a deal dismissed or found in
between can neither repeat one nor skip one. The API no longer stops at 200, and deals alike in
everything keep one order. **Back from a film finds your filters and your place,** both lost until now:
they live in the address. A build that sends no number gets the first 60 as before, and the answer's
shape is unchanged, so the shared schema is too. App-wide, a page opened straight after a filter changed
the address now comes back to its place. Browser case green in Chromium and WebKit on the Mac; Firefox
would not start there, so CI's run is its record. **Not tried on a real iPhone.** No migration, live
write or paid call. **Next:** two cinema titles, then housekeeping, each its own PR.

**29 Dec: members are written by role in the public files, and CI looks for their names (AS7, PR 243,
`92144fa`, #468).** The last batch of Group AS. The 11 record lines that named a member now say "one member" or
"two members", and the test fixtures use invented names; every other match was read and is a film, a
film person or a chance string. CI's first job now begins with a names guard: it fails a change whose
added lines hold a member's first name, and gives the file and line, never the name. **It checks
nothing yet:** the names are a repository secret the owner has still to add (OWNER-ACTIONS), and until
then each run says so in a warning. It reports a name after it is pushed, so roles come first
(`AGENTS.md`, Conventions). Proved with invented names, 44 tests. No screen, migration, live write or
paid call. **Next:** Deals past its first 60, two cinema titles, then housekeeping, each its own PR.

**28 Dec: every poster in the app keeps its size when its picture fails (#467, PR 242).** The fault
fixed on Home that afternoon was in ten more places, the movie-night match card the worst ("Watch
this tonight" jumped 56 px). The shared `Poster` now draws a 2:3 box and the picture fills it, so one
change covers every screen that uses it, and Home's own wrapper is gone. Three film posters did not use
it and do now: Releases, the film page's recommendations and a set's films in Insights. They had no
placeholder at all, so a failed one stayed a small square with a broken-picture mark. Measured in WebKit
at all 38 uses, with posters failing one at a time and all at once: everything tappable moves 0 px. The
loaded pictures are the same to the pixel, but for the posters of "Which film was it?" and "Did you
watch it?", which stand 1 px taller: WebKit had been drawing them short. New browser case on the match
card, red in WebKit without the change. **Not tried on a real iPhone.** **Left as it was:** a shop's own
picture on Deals (gotcha 39). Web only: no migration, no live write, no paid call. **Next:** AS7 once its
secret is there.

**28 Dec, 15:14 GMT: "Deal another" on Home stays put (`42597d5`, PR 241), and last night's
read-backs are done.** WebKit (Safari's engine) draws a failed picture square until its placeholder
loads, whatever ratio its style asks for. So Home's featured poster went from 120 to 80 px, the
button under it jumped 31 px, and a tap released in that instant was lost. The link round the poster
held its box, until the shared `Poster` did (above). A new browser case holds that instant open: red in WebKit
without the fix, green with it. **The same fault moved buttons in ten more places,**
fixed since, above. *Read back, read-only:* AS8's three copies were found as 4K and their pages read at
02:02. AS4's first night wrote 333 prices from 3 shops at 03:01, with Arrow's multibuys ("2 for
£40", "3 for £45"). AS9's three listings found their film at 08:02 (*ZERO A.D.* by the join), and
Home's two rows went up with a push each. The admin then picked every waiting cinema film by tap, so
**AS9's live write is not needed**. **Not seen yet:** a Vue showing after midnight; it has listed
none. **Found on the way:** two listings of one showing each find no film, because "- Open Caption"
(the Science Centre, 10 Jan) and "Preview:" (GFT, 29 Dec) are not labels the title rules know (they
are since 29 Dec, above). No migration, no live write, no paid call. **Next:** AS7 once its secret is there.

**28 Dec: the app builds and tests on Node 24 (#466).** `.nvmrc`, CI and `package.json` (`24.x`)
moved from 20 (PR 240, `258509c`), and Vercel's build from 26: its log says so, read with
`vercel inspect <deployment> --logs`, and production's API and web report the merge. Cloud sessions stay on Node 22 with a pnpm warning until
a line in the startup hook (OWNER-ACTIONS). This settles the Node item in the paragraph below.

**28 Dec, 01:25 GMT: Group AS's four small follow-ups are live.** The owner started each as a session of
its own. *Job times* (PR 236, `5090379`): `scripts/push-window.sh`, joined to every push to `main`,
refuses one within ten minutes of a Railway job and names the next clear minute. *Canary* (PR 237,
`72c7117`): it names only the secret that is missing and where that comes from; the Mac's whole
command is in `review-wave.md`, unproven past the first model call, because no canary was run.
*Flaky tests* (PR 239, `34b9459`, tests only): an id under a unique index comes from a counter, and
AS10's browser cases wait for the chat's usage row. *Node* (PR 238, `52279ba`, #465): `.nvmrc` says
`20`, the docs run `scripts/with-node.sh`, and `AGENTS.md` names the live-write wrapper. No
migration, no live write, no paid call. **Two things found on the way, both waiting for the owner**
(OWNER-ACTIONS): in WebKit, Home's featured poster shrinks for an instant when its picture fails to
load, so "Deal another" jumps and a tap can miss (PR 239's first CI run failed on it,
`movie-night.spec.ts:235`); and CI tests on Node 20, which ended on 30 Apr 2026, while Vercel builds
the web on Node 26, because `package.json` accepts any newer Node (#465). **Next:** the read-backs on
28 Dec, below, then AS7 once its secret is there.

**27 Dec, 22:25 GMT: Group AS is finished: ten of its eleven batches live, and AS8's first two live
writes done (#464).** In the order they landed: AS1 (`eff7af2`), AS2 (`112870d`), AS3 (`d5f05d9`),
AS10 (`80708c0`), AS5 (`47e55ec`), AS6 (`71e33cd`), AS4 (`5e68831`), AS11 (`0e56347`), AS8 (`87e0bc6`)
and AS9 (`5d24d7b`), each green on CI's seven jobs and checked on production. **AS7 was skipped:** its
repository secret `MEMBER_NAMES` is still missing; nothing depends on it. *Live writes, at the owner's
word:* the 31 labels of four box sets at 21:08 GMT and the disc pages of 3 copies (9 rows) at 21:09,
through AS11's wrapper, its first real use, and read back. **Waiting for the owner** (OWNER-ACTIONS,
Group AS): the sets' refresh, one tap on Completion; the cinema films to check (10 cards on 27 Dec, 9
settled by rule and *Nine to Five* not), by tap or at a word on the day's count; AS7's secret; the
database owner password; how far back the backups reach; whether Deals goes past its first 60; the
sale check's 5-page limit; Deals looked at on the phone; the 25 Dec 08:00 item closed; a member's
empty diary; the diary working copies. **To read back, read-only:** after 28 Dec 02:10 the 3 copies
searched as 4K; after 03:00 AS4's first night of prices; after 08:00 AS9's three listings, Vue's run
and Home's two new rows ("Next" says what each should show). **Next:** those read-backs, then AS7 once
its secret is there. Nothing else is queued to build.

**27 Dec, 21:24 GMT: AS9 live, cinema listings find their film (`5d24d7b`, PR 235, #463).** Group AS's
tenth batch, sitting 5, at the owner's go (#452). *Titles:* "The IMAX Experience", "(IMAX)" and a
studio's possessive are no longer read as part of a film's name, a film really called that is
looked for first, and a kept "not found" is not reused when the title now asks something else.
*Join:* a listing TMDB has no film for joins the one identified film another cinema shows in the
same days under its title, or its title before a colon; decided once in the refresh, before the
digest (amends #327 and #342). *Vue:* a showing before 05:00 listed under the evening before is kept
under its real date. *Review:* cinema films over a week on the admin's list are one row on Home and
one push. No migration, nothing asked of a cinema or TMDB. **One live write waits for the owner's
word, not applied** (OWNER-ACTIONS): the review films decision 7's rules settle. **Expect at the
08:00 job on 28 Dec:** the three listings of the review on their films' pages, Vue's early hours
kept, and two new App rows on the admin's Home: this one, and AS8's owned films missing from sets
(its other row is not due, since that write is done). **Next:** the owner's word on AS9's write, and
the owner's own tap on "Refresh from TMDB" on Completion, all that is left of AS8's three; AS7 waits
for its secret.

**27 Dec, 19:17 GMT: AS8 live, sets and disc pages agree with what is owned (`87e0bc6`, PR 234, #462).**
Group AS's ninth batch, sitting 5, at the owner's go (#452). **Three live writes waited for
the owner's word when this was written; the first two ran at 21:08 GMT (#464):** 31 release labels
in 4 boxes, the disc pages of 3 copies changed from Blu-ray to 4K, and the sets' refresh. *Sets:*
TMDB's list of a person's shorts took 5 owned films out of 7 sets; it now only nominates, and a
film's own length decides. Each rule that leaves an owned film out is recorded with the set and said
by the refresh; the refresh and the daily check name one missing with no reason. *Format:* an edit
that changes what a copy is looked up as forgets its disc page in the same transaction and queues it
again. *Boxes:* discs that disagree on a label show none. *Titles:* the specs queue uses the shared
fold, with a guard on every other comparison. No migration, no live write, nothing asked of TMDB or
Blu-ray.com. **Expect at the next 08:00 check** two new App rows on the admin's Home and a push
each, until those writes: 5 owned films missing from Completion's sets, and 3 copies with another
format's disc details. **Next:** the owner's word on the three writes; then AS9, which stops at its own.

**27 Dec, 17:05 GMT: AS11 live, live writes and backups by tool (`0e56347`, PR 233, #461).** Group AS's
eighth batch, sitting 5, at the owner's go (#452). A live write run by hand is now a *step* (a module
in `src/live_steps`) handed to one wrapper. Its dry run is read-only and gives counts, rows, a hash
and a snapshot file; its apply is one transaction that refuses any other count or hash, no words
from the owner, no backup under 24 hours old (or a snapshot of those very rows), a plan applied
before, a second live write at once or a row changed meanwhile, checks that it wrote the plan and
nothing else, and leaves one `live_writes` row on the Audit log. `--put-back` undoes a write from
its snapshot. The procedure is `docs/agent-commands/live-write.md`; a test fails a new script that
opens the database beside it. **Backups are kept by kind:** the newest 8 scheduled copies (about six
weeks back) and the newest 3 run by hand; the Privacy page says so. No migration, no live write, no
live step shipped, no backup started or deleted. **Not yet seen:** the keep-by-kind step's first
real run (after 1 Jan 04:30 UTC) and the wrapper's first real use. **Next:** AS8, then AS9, whose live
writes go through it and stop for the owner's word.

**27 Dec, 14:30 GMT: AS4 live, a "was" price the app has seen (`5e68831`, PR 232, #460).** Group AS's
seventh batch, sitting 5, on the new Mac at the owner's go (#452, decision 4). A shop's card on
Deals has a struck price and a percentage only when the app itself saw a higher price at that
address in the last 28 days, and says when. An RRP reads "RRP £x", any other earlier price "the
shop says was £x", a price unchanged for 28 days "At this price since <date>", and a listing's
multibuy is named from the page's own breadcrumb. The order and the discount filters use backed
percentages only. The 03:00 sale check writes every believable card's price to a new table,
`sale_prices` (migration 094, one row a night per address, kept 28 days, both roles granted); it
starts empty, no backfill. eBay finds' labels are unchanged. **From today Deals reads:** 119 "RRP"
(Arrow), 152 "the shop says was" (101 Films 151, Second Sight 1), no badge until a price falls
after 28 Dec, no "At this price since" before 25 Jan. Each label pictured at 390 × 844. No live
write, no paid call, no shop asked. **Not yet seen:** the first night's rows and Arrow's multibuy
read from its live page (read back after 28 Dec 03:00). **Next:** AS11, live writes and backups by
tool; then AS8 and AS9, which stop at their live writes.

**25 Dec, 16:20 GMT: Group AS's unattended run paused for a move to a new machine; 6 of its 10
batches live.** From 24 Dec 21:30 it landed AS1 (`eff7af2`), AS2 (`112870d`), AS3 (`d5f05d9`),
AS10 (`80708c0`), AS5 (`47e55ec`) and AS6 (`71e33cd`), one sub-agent each, every one green on CI's
seven jobs and checked on production. AS7 was skipped: its repository secret `MEMBER_NAMES` is
missing (OWNER-ACTIONS); nothing depends on it. **Next, in order: AS4 → AS11 → AS8 → AS9**, AS8 and
AS9 stopping at their live writes (4 boxes and 31 discs; 9 cinema rows) for the owner's word.
AS5's canary ran at 12:41 after its close-out: 7 of 7, $0.0982 of the run's $0.25 (#459 corrects
#457). **The 25 Dec 08:00 job did not run:** AS3's merge and docs push at 07:57–07:59 redeployed it
as it came due; AS1's watcher pushed the admin once at 10:21. Pushes now keep clear of each job's
time (gotcha 38). **Read back:** after 26 Dec 03:00, AS2's first `sale-check` beat and AS3's 2
cleared deal links; after 26 Dec 08:00, AS1's beat fields (`failedSteps`, `needsYouFailed`,
`checksFailed`) and AS5's member's empty-diary line.

**25 Dec, 15:18 GMT: AS6 live, being told and able to leave (`71e33cd`, PR 231, #458).** Group AS's
sixth batch, sitting 3, at the owner's go (#452). The admin's People screen offers "Remove and
erase…" on a paused person: a dry run counts each table (read from the schema, with how many rows
are other people's), then one transaction erases at those exact counts once their name is typed,
and one audit row keeps counts, access and id, never the name. Diary questions to them are deleted
first (the `RESTRICT` key), other questions move to the admin, and their name kept as text on
loans and earlier audit entries becomes "Someone who left". It refuses an active person, an open
loan and any admin. No migration. **Never used on live data:** each real erase is the owner's word
(OWNER-ACTIONS). Paused and removed people leave Home's Most rewatched, Recently added's names and
Recent activity. The Privacy page has a members' section (what is kept, who sees it, where it goes:
Anthropic, the weekly copy kept newest 8 and none past 90 days; how to leave), linked from setup's
Welcome and a You row. The hand-fetch runbook keeps the applied plan and deletes the intermediates;
the 18 existing working copies (two members) wait for the owner, none deleted. Nine views pictured
at 390 × 844. No live write, no push sent.

**25 Dec, 11:54 GMT: AS5 live, a member's first week (`47e55ec`, PR 230, #457).** Group AS's
fifth batch, sitting 3, at the owner's go and decision 1 (disclose). Setup's Welcome, its Letterboxd
step, Settings' Watch history and a new Privacy section say "Everyone using the app sees what you
watched and your ratings."; the highlights read sends no ratings and no "not rated by" names. The
person page carries access: a member's says "Members don't add copies or wants." Recent activity
keeps the admin's housekeeping to the admin. The assistant's prompt names the asker's access (a
member: no want tool and no other way, money hidden and said as hidden), drops "exactly two people"
and the owners' names, and the allowance is said as assistant calls, resetting at midnight, UK
time. Migration 093 (`profiles.letterboxd_read_nothing_utc`, guarded grants to both roles) keeps a
sync that read nothing on the person: Watch history names it, the People screen tells the admin.
The phone notice names the morning reminder first. Eight screens pictured at 390 × 844. **The canary
ran after close-out** (12:41, from `main`): 7 of 7 asks passed, $0.0982 (#459; the branch's two
tries had stopped before any model call). No backfill: 1 member's empty-diary line appears after the 26 Dec 08:00
weekly sync if it reads nothing again. No live write, no push sent.

**25 Dec, 09:45 GMT: AS10 live, the assistant says what happened (`80708c0`, PR 229, #456).** Group
AS's fourth batch, sitting 2, overnight at the owner's go (#452). A reply that drops after its
first words (the SDK's HTTP library raises its own `TransportError`, which the SDK does not wrap)
is now a recorded connection failure: the person reads the connection sentence as before, the usage
row says "connection error, dropped mid-reply", costs nothing and is not counted. Before, it escaped
the chat loop with no row and the daily check stayed green. The error's own type is read before
the HTTP status, so an overload that arrives mid-reply (status 200) says "Try again in a minute."
A spend limit set in the Console (400 `invalid_request_error`), the tier's monthly spend cap (429
`enforced_spend_limit_reached`) and billing (402) are named in the usage row, and the admin's App
row leads with the cause ("A lost connection cut off the assistant's reply at …"), because Home's
phone shot showed a cause written last cut off. Members and the keeper read what they read before
for money limits. The fake model can now drop a reply or fail it mid-stream; the chat and the
admin's Home were pictured at 390 × 844, light and dark. No migration, no live write, no paid call,
no push. Live: 1 assistant error ever (7 Dec, 401), 29 calls. **Not yet seen:** a real failure of
these kinds in production. Next: sitting 3 (AS5 → AS6) at the owner's go and decision 1.

**25 Dec, 07:59 GMT: AS3 live, Deals show what they are and close-outs see a phone (`d5f05d9`, PR
228, #455).** Group AS's third batch, sitting 2, overnight at the owner's go (#452). A shop deal
with no film poster draws the picture it stores (lazy, no referrer, the placeholder on error);
titles wrap to two lines. The eBay subtitle rule reads past "3D" when a subtitle follows it (the
24 Dec −61% push of the 2012 film is refused now; "Avatar 3D Blu-ray" still matches). Equal
yearless namesakes stay unmatched (#151) and a deal's link is each night's match: the read-only
dry run says **2 links clear at the next sight** (Arrow's Candyman, wrongly the 2021 film, and
Dressed to Kill, rightly 1980 but with a 1946 namesake). Home's estimate says "Checked <from> –
<to>" from the stored prices, members too. While Wanted is empty (since 24 Nov) Deals, Wanted and
the sale-season push say "Nothing is on Wanted, so only upgrades are searched on eBay." and the
push opens Deals. **The lasting part:** `phoneShots()` in `apps/e2e` pictures a harness screen at
390 × 844, light and dark, and `batch-verify.md` asks for one before any close-out whose
acceptance names what a person sees; Deals' pictures were read before this close-out. No
migration, no live write, no paid call, no shop or eBay asked. **Not yet seen:** the owner's phone
(OWNER-ACTIONS §1e, re-opened); the 2 links clearing (read back after 26 Dec 03:00). Next: AS10,
the assistant says what happened.

**25 Dec, 05:34 GMT: AS2 live, the sale check says when it stops (`112870d`, PR 227, #454).** Group
AS's second batch, overnight at the owner's go (#452). The 03:00 job now writes the sale check's own
heartbeat, `sale-check`, after the check has run (before, the job's one beat came first, so a
stopped check read "ran"): the check breaking is its failure, and each sale shop's night rides in it
(kept, found, pages, the page limit, empty nights in a row). It is the ninth scheduled thing the
daily check watches (26 hours). A new daily row per sale shop fails when a shop that kept deals in
the last week kept none for two nights running; the freshness check's shop half now names shop deals
on the page that the last sale run saw none of (before, it could not fire for a shop deal). A
listing read to the 5-page limit with new cards still coming says "Stopped at the 5-page limit; the
sale may be longer." (Arrow's two listings, every night); the limit is unchanged and the owner's
(#438, now in OWNER-ACTIONS). Production and web report the commit, `db: ok`, every field
configured. No migration, no live write, no paid call, no shop asked. **Not yet seen:** the first
`sale-check` beat (read back after 26 Dec 03:00; Arrow expected at the limit). Next: AS7, names out
of public files, and a guard.

**25 Dec, 00:34 GMT: AS1 live, the 08:00 job carries on and the eBay job watches it (`eff7af2`, PR
226, #453, amending #384).** Group AS's first batch, overnight at the owner's go (#452). One
person's failing read in the daily Needs you push now skips that person alone (logged, counted on
the job's beat, the rest pushed), and a daily check that raises becomes its own App row naming the
check and the exception's type ("The daily check could not run its … check (KeyError); the other
checks ran."), the rest still running; both inside savepoints, so a database error keeps the
overdue-loan reminders queued before it. "Daily push" and "daily check" are named guarded steps on
the `cron-reminders` beat. The eBay job (every two hours) first checks the 08:00 job's beat and the
daily check's last run: past 26 hours it pushes the admin once ("Needs attention"). The admin's App
rows say "Check this scheduled job in Railway." and "Your phone is not getting notifications."
Production and web report the commit, `db: ok`, every field configured. No migration, no live
write, no paid call. **Not yet seen:** the first 08:00 beat this code writes (read back after 25 Dec
08:00); a real phone getting the watcher's push. Next: AS2, the sale check says when it stops.

**24 Dec, ~21:20 GMT: the owner answered wave 3, all nine choices as recommended (#452); PR 225
merged (`06a8849`) and production runs it.** Group AS is approved. Members' diaries are disclosed,
not narrowed (AS5). Names leave public files with a guard and no history rewrite (AS7, which needs
the owner's repository secret when it starts). The encrypted backups stay listed publicly, by
decision. A shop "was" price gets a badge only when the app has seen it (AS4). #384 is amended in
AS1, AG6 extends to shops, and #418's canary runs on assistant changes and at full waves. The
box-set label rule (4 boxes, 31 discs) and the 9 cinema rows are written in AS8 and AS9 at these
counts; AS8 may read 5 films' TMDB records inside Railway. Next: sitting 1 (AS1 → AS2 → AS7). Its
go is given; it starts when the owner sets the timing, because the week's allowance stood at 82%
against the standing 85% stop (resets Sun 27 Dec, 17:00 UTC).

**24 Dec, ~20:45 GMT: wave 3, the full review, is done (Batches 56–62, #451); Group AS is drafted,
not approved.** Seven passes at `dce0a19` and a synthesis: 36 findings, 0 High, 0 Med-High, 16
Medium, 20 Low (`docs/reviews/BATCH_56-62_ROADMAP.md`, its follow-through beside it). What matters
most: the 08:00 job stops for everyone if one person's read in the daily push, or any one of the
sixteen daily checks, raises, and nothing outside the job notices for 26 hours (AS1, first); Deals
draws 23 of 287 sale pictures although every row stores one (#443's "256 of 256" read the column,
so OWNER-ACTIONS §1e is re-opened); the members' diaries and ratings are read by all six people
untold, and nobody can leave (AS5, AS6); every shop "was" price is shown as a saving (AS4, the
owner's choice); a different film went out as a 61% eBay deal at 18:23. **Records corrected:** the
Disc specs queue shows 160, not 165; Wanted has been empty since 24 Nov, so Home shows no "On
Wanted" (the AR1 entry below is corrected). The first member's onboarding is closed by evidence (3
of 3 diary cards answered). Paid calls $0.1317 of the $0.50 cap; TMDB, eBay and shop pages 0.
Next: the owner's nine choices (roadmap section f), then sitting 1 (AS1 → AS2 → AS7) at the owner's
go. The review's docs-only PR merges on the owner's word.

**24 Dec, 12:43 GMT: the completion sets refreshed at the owner's word ("Run the rebuild", #450).** Inside
the live API container over `railway ssh`, after a read-only snapshot of all 40 sets (2,686 members,
`scratchpad/completion-rebuild/before.json`): 1 created (Gary Oldman, 72), 34 updated, 5 unchanged, 1
removed (Claude Rains), 0 errors. Read back: every set's size matches the shipped-code dry run exactly
(Eastwood actor 48 of 59, Ford 23 of 58, Cruise 30 of 45); 18 sets changed films; 0 owned films left
any set (823 owned memberships before and after). Not seen on a phone. Next: wave 3, early January.

**24 Dec, ~12:55 GMT: AR2 live, an actor's set leaves out appearances as themselves (`871ea93`, PR
224, #450).** A cast credit as Self, Himself, Herself, Themselves, or in archive footage no longer
counts in an actor's set. Nothing changes on screen until the sets are refreshed, which waits for the
owner's word. **What that refresh would do (read-only, through the shipped code):** 233 members leave
18 actor sets, none owned (Eastwood 105 → 59, Ford 88 → 58, Cruise 55 → 45); Gary Oldman's set joins
and Claude Rains's leaves (owned-count ranking, unrelated to the rule); 10 members join and 5 leave
elsewhere from TMDB. Next: the owner's word on the refresh; wave 3 due early January (#418).

**24 Dec, ~11:40 GMT: AR1 live, Home puts the collection first (`5d5e936`, PR 223, #449).** The next
cinema trip has Home's top slot only the day before and on the day; otherwise it is one line at the
head of Home's "At the cinema" (the 28 Dec Avengers: Doomsday trip reads there until 27 Dec). Movie
night's "At home" is nights only; "At the cinema" opens with "Your trips". Closest to complete leads
with the film that finishes a set: today Fear and Desire (Kubrick; *corrected 24 Dec, wave 3: not on
Wanted, which has been empty since 24 Nov, so no "On Wanted" shows*) and Piano Blues (Eastwood), then Tom Cruise's set, then "Completed: David Lean 15 of 15". Web only. Not seen on a
phone. Next: AR2, then the owner's word on the sets' refresh.

**24 Dec, 09:42 GMT: AQ4 live, every finished question folds away (`66f67c4`, PR 222, #447).** The
settled Titanic question (resolved) no longer heads the questions on the Needs you page: every
question resolved or closed when the page opens, of any kind, sits in "Questions done (N)" at its
foot, full cards, Close and Reopen still there. Web only, no data changed. **The first daily push
read back (AQ1):** 08:03, two sent, one device each: Mark "4 discs to put back" (Christmas Vacation
was handed over at 18:23 on 23 Dec; Titanic resolved), one member "3 questions to answer". Not seen
on a phone. Next: wave 3, the full review, due early January (#418).

**23 Dec, 22:13 GMT: AQ3 live, somebody else's phone is theirs (`335dd05`, PR 220, #446).** After
AQ2 two App rows stayed on Craig's Home, two members' phones not getting notifications;
the owner: "Yes, move them". The attention read names whose phone it is, and Needs you shows it
as that person's, under "Waiting on others" on the Needs you page. Each person already sees their
own phone notice on their Home. Before it merged, a flaky API test from AQ1 was fixed on its own
branch (PR 221, `b398106`): the overdue-loan push test read either of Sam's two pushes. Production
and web report the commit, `db: ok`. Not seen on a phone. Next: read back the first daily push,
24 Dec 08:00 (AQ1; expected Mark and one member).

**23 Dec, 19:36 GMT: AQ2 live, Home shows only what is on you (`3598344`, PR 219, #445).** The
owner: other people's actions belong somewhere else, not on Home. Home's Needs you card now holds
only the reader's own rows (and Craig's App rows); the Needs you page lists "Yours", then
"Waiting on others", each still labelled. The rule is everyone's; both keepers still see each
other's items on the page. Web only. Production and web report the commit, `db: ok`. Not seen on
a phone. Next: read back the first daily push, 24 Dec 08:00 (AQ1).

**23 Dec, 17:15 GMT: AQ1 live, a daily "Needs you" push and its switch (`1c122a3`, PR 218, #444).**
The 08:00 reminders job now sends each active person with a task of their own one push: "4 discs
to put back" for one kind, "3 things need you" for several, naming up to three, opening Home, once
a day (key `needs-you-daily:<person>:<date>`). Counted: their own loan items (Mark owns every put
back), open questions, trip items, unopened movie night invitations. Never: "Did you watch it?",
what is next, a night in progress, another person's item, or a question already answered. Settings
→ Notifications has "Daily reminder", on for everyone (migration 092). The loan rules now live in
`services/needs_you.py`, read by the endpoint and the push. Production reports the commit, `db: ok`;
read back: head 092, 6 of 6 switches on, column granted to both roles, credentials still withheld,
0 daily pushes yet. **Would go out at 08:00 on 24 Dec (read-only, 23 Dec):** Mark, "6 things need
you" (4 to put back, Christmas Vacation to hand over to Craig, the Titanic question); one member,
"3 questions to answer" (their diary cards). Craig and three more members: nothing. **Not
verified:** a real phone receiving it, and the first send itself. Next: read back the 24 Dec 08:00
run.

**23 Dec, 13:10 GMT: 101 Films' sale pictures fixed and §5.9 met (`a885168`, PR 217, #443).** A deal's
picture is now looked for beside its card when not inside it (only while that ancestor holds this one
card), lazy-loaded addresses are read with `{width}` filled; "(BLU)" and "Dual Format" name a Blu-ray;
a five-card flat-price page needs four "was" prices, not five. Re-run in the live container at the
owner's word: **256 deals from 3 shops, 16 owned**: 101 Films 151 from 4 pages, Arrow 104 from 10,
Second Sight 1. Read back: **every one of the 256 has its own picture**. Not seen on a phone yet.
Next: none for sale pages; tonight's job repeats the check.

**23 Dec, 09:58 GMT: the first real sale check after AP1, at the owner's word (#442): 246 deals from
3 shops, 15 skipped as owned.** Run inside the live API container (the same call as /retailers' Save
deals). 101 Films 140 from 3 pages (page 4 refused by the same-price guard, as rehearsed), Arrow 105
from 10 pages, Second Sight 1, Powerhouse no cards. Read back: 246 saved; the 11 owned films among
them are all 4K upgrades of a Blu-ray or download, kept by design. **§5.9's counts and owned-skip are
met; its posters are not, for 101 Films:** 0 of its 140 carry a picture (its cards' image is a
lazy-loaded `data-src` with a `{width}` placeholder, outside the `.product-info-inner` card), so those
cards show none; Arrow 105 of 105, Second Sight 1 of 1. Next: a small fix for 101 Films' pictures,
with its "(BLU)"/"(Dual Format)" titles (7 rejected as merchandise) and its page-4 refusal.

**23 Dec, 09:28 GMT: the new sale-page settings saved to the shops' rows at the owner's word (#441).**
The app's own `apply-built-ins` assignments, run inside the live API container with a field diff and
an audit row per shop. A dry run first changed exactly 3 shops and nothing else: Arrow (its multibuy
address and both listings, 5 pages, the `rrp` "was" reader), 101 Films (5 pages, the corrected "was"
reader), Second Sight (5 pages). Read back through the read-only role: all three as built, 3 audit rows.
**Next:** the first run, the owner's tap on /retailers or tonight's job, meets §5.9 (≥ 20 deals from
≥ 3 shops; the rehearsal read 247).

**23 Dec, 00:35 GMT: AP1 live, every page of a sale at three shops, every night (`4b8d7d2`, PR 216,
#440).** Each listing is read to 5 pages, 5 s apart; Arrow's two multibuy listings and 101 Films' flat
£8 tier now pass the guards; the daily scrape job runs the check after the prices. A rehearsal from
production with the new shop settings in memory read **247 deals from 3 shops, 14 owned, no refusal**,
nothing saved. **Next, the owner's word:** save the settings to the shops' rows (`apply-built-ins` in
the live container), then the first run meets §5.9. Until then the nightly check saves only Second
Sight's one deal.

**23 Dec, 00:20 GMT: the Disc specs queue settled by rule at the owner's word (`78df8b3`, PR 215, #439).**
34 of the 199 waiting discs: 33 took the matcher's page (`accepted`, `how = auto`) and 1 import was
skipped, written inside the live API container over `railway ssh` after a backup. The live plan matched
the approved one exactly (33 and 1, hash `08b14704f884`). Read back: 33 accepted, 1 skipped, 165 left
for the owner, 34 audit rows. Next: the nightly batch fetches the 33 pages (5 s apart) and checks each
page's year; a wrong film goes back to the owner. **AP1 (sale pages) is built, PR 216, in CI.**

**22 Dec, 23:10 GMT: two owner choices worked up, read-only; nothing written to live data (#437, #438).**
**Disc specs:** 34 of the 199 waiting discs settle by four rules, 165 stay for the owner. The write waits
for his word at exactly 33 pages and 1 skip; it would run inside the live API container over
`railway ssh`, and each page is then fetched and year-checked by the nightly batch. **Sale pages:** Group
AP drafted, not approved. Today 101 Films, Arrow and Second Sight could give about 194 deals, but the
current check would keep 1: 101 Films' selectors miss its sale, and Arrow's sale address now answers
404. AP1 reads up to 5 pages a listing and runs nightly; AP2 (HMV) only if needed. Fetches were from
the Mac, not Railway.

**22 Dec, 22:39 GMT: room in the web's entry chunk again (`028683f`, PR 214, #436).** The pages' calls and
schemas left the one script a first open must download: 779,681 bytes to 704,167 (239,253 to 221,597
gzipped), about 10% and 8% under the unchanged budget (#393). The shell's own calls are in
`lib/api-core.ts` and its schemas in `@mcu/shared/core`; a test fails if the shell imports `lib/api.ts`
again. Nothing a person sees changed. Production reports the commit; all seven checks passed.

**22 Dec: AO1 live, a movie night nobody settled asks what was watched (`b1c1c5c`, PR 213, #435); Group AO
done.** A night with picks and no film now closes at 06:00 London the morning after. One match is
taken as the film; otherwise Home asks "Did you watch one of these?" with up to three films. Migration
091 added one column. Unproven on a real iPhone.

**22 Dec: Group AN live, cinema trips before and after (AN1 `be12ff0` PR 210 #432, AN2 `3d684f3` PR 212
#433).** Built ahead of the 25 Dec schedule. A trip says who has booked tickets, and from 06:00 the
day after it asks everyone who went "Did you watch it?", as after a movie night. Next: nothing in
Group AN. The scheduled task `build-group-an` (02:10, 25 Dec) must be paused or deleted, or it will
try to build Group AN again; this session could not reach it.

**22 Dec: CI's dependency audit ignores one Pillow advisory (#431).** GHSA-rr9w-vmjp-9cg9, published at
00:26, is in Pillow's ImageMath, which the app never calls, and no Pillow fixes it yet. It turned the
audit red on every branch. The owner said to ignore it; take the flag out when a fixed Pillow ships.
Group AN is being built now, ahead of the 25 Dec schedule.

**21 Dec, 14:16 GMT: Group AN drafted, cinema trips before and after (#430).** A trip will say who has
booked tickets, and ask "Did you watch it?" the morning after. The owner said "Yes, build it", to a
build once the weekly Claude limit resets at 02:00 on 25 Dec (93% used on 21 Dec). A scheduled task
on the Mac, `build-group-an`, starts it at 02:10 on 25 Dec, and the Mac is held awake until then.

**20 Dec, 15:26 GMT: what the app says of your own phone is true (`973b3a9`, PR 209, #429).** Found on the
last walk of the movie night flow. Somebody who turned notifications on went on being told, for up to
three days, that nothing was arriving; a push too late to be worth sending counted as a broken phone;
and "You'll be told the moment there's a match" was promised in quiet hours, when it is not sent.

**20 Dec, 12:33 GMT — read-only collection values shipped (`acfff3f`, PR 204, #428).**
Signed-in members see prices paid and stored used-value estimates on Owned copies and the
estimated collection total on Home. The member role cannot add or edit discs, change prices
or start a valuation. All seven PR checks passed and both production services reported the
release commit. A real member's phone has yet to be checked with these figures.

**20 Dec, 11:57 GMT: AL5 shipped, before and after (`b99f97d`, PR 208, #427); Group AL is done.** The
Movie night tab leads with the open nights and the next trips, then starting one, then past nights by
their film. A film's page starts a night with that film on it first. Nothing is logged on the night:
from six the next morning Home asks everyone who was in whether they watched it, once, and the settled
night closes itself. A planned night is reminded about on its day, can be given a new time by whoever
started it, and asks before it is ended for everyone. Not seen on a real iPhone. **For the owner:** a
night with picks that nobody settles still stays open, and is never asked about (#427).

**20 Dec, 10:47 GMT: AL4 shipped, who's in (`f780778`, PR 207, #426).** A match no longer waits for
somebody who never opens the night: it needs everyone who is in, two at least. Anybody can say they
can't make it, from Home or the night, and take it back. "I'm done" says you have finished; when
everyone has and nothing matched, the films that came closest show with who picked each. One tap
settles on the film, which closes picking and tells the others. Also fixed, both met since AL2: a
sheet lost what was being typed whenever the night behind it was read again (its first CI run caught
it), and the top bar could slide off a night's page. Not seen on a real iPhone.

**20 Dec, 01:16 GMT: AL3 shipped, honest asking (`9aba7fb`, PR 206, #425).** "Sent" is no longer
said of somebody nothing reached. A night and a cinema trip each say whether a person has been told,
is held until their quiet hours end, or has not been told and why, with the link to send one tap
away. A night somebody was asked to waits at the top of their Home until they open it, and then as
the one in progress. The link to a night that is over says so, as the sign-in page says what a link
is for. Not seen on a real iPhone.

**19 Dec, 20:26 GMT: AL2 shipped, films first (`91b3a3c`, PR 205, #424).** A movie night opens on
its films: five whole ones on the first phone screen, where there were none. Who is in is one strip
(how many each has picked, who is choosing now, Ask someone); search and Feeling lucky are one "Add a
film" sheet; a film put forward is also its owner's pick, so it can make the match; and a match is the
first thing on the page. Also fixed: a failed push no longer gives an error to the person who made
the match, and a night is read again whenever it is opened. Not seen on a real iPhone.

**19 Dec, 14:51 GMT: AL1 shipped, trip times (`4eb8f8b`, PR 203, #423).** Proposing a trip,
suggesting another time and moving one share one picker: a day, its evening or the whole of it, then
the times by cinema, with the choice, the people and the button always in view. The largest film's
busiest evening went from 21.6 screens of scrolling to 1.4. Someone invited is asked "Can you make
it?" first; the tickets button follows a yes. Not seen on a real iPhone.

**19 Dec, 11:50 GMT: the movie night flow reviewed end to end, and its fixes are Group AL, at the
owner's go (#422).** He found the journey clunky; the review walked it on a phone-sized screen as
the person who starts a night or a cinema trip and as the person invited
(`docs/reviews/movie-night-journey-review-2026-12-19.md`, with a tap-through mock-up). The worst: a
night opens with none of its ten films on screen; one person who never opens it blocks everyone's
match; "Sent" shows when nothing arrived; planning a trip to *Avengers: Doomsday* means passing 949
times. He said "Build all five", with three rules changed. **Seen on the way:** the first real
cinema trip (28 Dec) told only one of the two people asked; the other has no phone registered, and
the app says only "No reply yet" (AL3 fixes the wording; the owner is telling them himself).

**19 Dec — the second member's onboarding is complete.** All 42 Letterboxd viewings are in MCU,
verified through the read-only role after importing 42 watches and adding 5 films. The owner
confirmed on the member's phone that they can start a movie night, Add a disc and prices are
hidden, and the phone is listed under Settings → Notifications → Devices.

**18 Dec — the first member joined.** Read-back on 19 Dec found 729 Letterboxd watches and
3 private diary questions still open. The first member's phone checks and the owner's word with
Mark still await confirmation. Wave 3, the full review, is due 1 Jan 2027, with a $0.50 paid cap.

**16 Dec: a new person's Letterboxd history is fetched by hand, once, as the owner's and Mark's
were (#421).** The owner chose it knowing Letterboxd's terms (updated December 2026) forbid
scrapers, and accepts the risk. The app still never scrapes (#161): a session fetches the person's
public diary pages in the built-in browser and brings them in through `import_watch_history`,
`apply` at the owner's word (`docs/letterboxd-by-hand-runbook.md`). The owner's export upload
(D55-03) is no longer needed before the first person.

**15 Dec, 21:51 GMT: AK2 shipped, a member's screens worded by access (`414e50b`, PR 202, #420);
Group AK is done.** The five lines the delta review saw, and a sixth of the same kind, now read
by access: a member is promised loans, movie nights and cinema trips (not price drops), sees a
share of the titles in the collection (not titles they own), is offered no addition to the
wanted list, and is pointed to Ask to borrow. Full access reads what it read before. The member
walk in the browser suite fails if any of seven full-access phrases reaches a member's screen.

**15 Dec, 21:04 GMT: AK1 shipped, the assistant's key and model asked of Anthropic every morning
(`9ca136b`, PR 201, #419).** The 08:00 check asks the Models API about the configured model (free,
no tokens): a refused key, a key refused the model, or a model Anthropic no longer serves becomes a
Needs attention row and one push; no answer is said as such, never as a dead key. **The model stays
`claude-sonnet-5`** (AI51-05 settled): it is still served, and Sonnet 5.5 checks that the system
prompt is unchanged since each thinking block, while this app's carries today's date, so a chat
continued the next day could fail. The move is its own batch, on a deprecation notice or the
owner's word (about half a day). **The canary ran for the first time:** its first run stopped
before asking anything (a second Craig in its throwaway database, fixed in AK1); the second passed
all five asks for $0.0812. Not seen live yet: tomorrow's 08:00 check with the new row. **Next:**
AK2, member wording.

**15 Dec, 18:24 GMT: the owner said "Yes to all four" (#418); the delta review merged (PR 200)
and its fixes are Group AK.** AK1: the 08:00 check asks Anthropic about the assistant's key and
model, and the model question (AI51-05) is settled, with the paid canary run once on the branch.
AK2: the five member lines worded by access, with a guard. Then wave 3, the full review, in early
January once the first member has had a fortnight. The owner's own step: a fresh Letterboxd
export uploaded once before the first person is added (D55-03).

**15 Dec, 17:00 GMT: the monthly delta review, since wave 2 (`docs/reviews/2026-12-15-delta-review.md`;
its PR waits for the owner's word).** Three lenses over the 129 merges since 16 Nov: data, security
and ops; catalogue integrity; a member's first day at phone width. Adding people opened no gap, and
the rules that now decide alone were right every time they could be checked (106 of 106 disc pages;
79 of 79 diary picks fit their rule). Four findings, no High: D55-01 Medium, nothing checks the
assistant between uses (the canary has never run; AI51-05's trigger fired on 16 Nov with no row);
D55-02 Low, five lines offer a member what a member cannot do; D55-03 Low, the upload has read only
a January 2023 export (an owner job: upload a fresh one); D55-04 Low, a very large diary's films
fall due for TMDB together. Read-only; no paid call. **Next:** the owner's four choices in the
report's section g.

**15 Dec, 10:14 GMT: AJ4 shipped, a person's Letterboxd history (`0fccf24`, PR 199, #412, #413,
#417), the last batch of Group AJ, which is now done.** The setup wizard asks, after Alerts,
whether the person uses Letterboxd, as skippable as the alerts step: no moves on and stores
nothing, so that person is never synced and never asked again; yes takes their username, so the
weekly sync keeps them current, and offers their export. Settings → Watch history offers both
later. The export (Letterboxd's ZIP, or its `diary.csv`) is read in memory, matched in the
background through X5's planner and AI5's rules, shown as counts, and imported only at the
person's tap: plain lines are written, doubtful ones become that person's diary questions in
Needs you, and one audit row records the counts. Each line's short link decodes to its viewing
id (base 62 of ten times the id, plus 1; measured on Craig's own export, 755 of 755), the feed's
key too, so a second upload or a viewing the sync already wrote is not written twice. The file
reaches no disk, git or log: `httpx` and `httpcore` now log at WARNING app-wide, as a TMDB
search's URL carries the title searched for. The welcome line names nobody. **Changes for Craig
and Mark today:** Settings → Watch history gains "Bring in your whole diary"; nothing else they
use changes. Production API and web on `0fccf24`, `db: ok`. **Read back through the read-only
role:** no migration (head still 086), and the same two people, both active. **Watch:** the
import's job lives in the API process's memory, so a deploy mid-import stops it, and uploading
again finishes it; Letterboxd does not publish the short-link encoding, and one line that does
not decode as a diary entry's refuses the whole file. **Next:** Group AJ's owner steps
(`OWNER-ACTIONS.md`): a word with Mark, then the first person added from Craig's phone.

**15 Dec, 08:16 GMT: AJ3 shipped, people in the app (`abe3b5e`, PR 198, #411, #416), the third
batch of Group AJ.** Admin → People lists everyone with access, state (active, paused, waiting
for setup) and last sign-in. The admin adds a person, member or full access, and is shown a
one-time setup link once, with Share and Copy: 256 random bits, stored only as SHA-256 in
`setup_links` (migration 086), used once, 48 hours, one live per person, carried in the URL's
fragment so no server logs it. The setup page names whose account it is, takes a PIN twice,
signs the person in and opens the wizard; a wrong, used, expired or revoked link gets one
sentence. Pause and reset sign a person out at their next request (`profiles.session_version`,
carried in the token as `sv`), and a paused person is sent nothing. Names stay unique through
`title_key.fold`. The restore runbook now gives the admin's PIN by `set_pin` and everyone
else's by a new link. **Found on the way:** the web's contract test, once it read the new
module, found the API never said `expiresIn` is positive or a member's message cap at least 0;
both are now stated. **Changes for Craig and Mark today:** an Admin → People entry for Craig;
nobody is signed out by the deploy (tokens without `sv` count as 0). Production API and web on
`abe3b5e`, `db: ok`. **Read back through the read-only role:** migration 086; `setup_links` there and withheld from both the read-only and the backup role (proved from the catalogue, `has_table_privilege`); `session_version` granted to both; the same two people, Craig (admin) and Mark (full access, keeps the shelves), both active at version 0, so no one was signed out. **Watch:** the entry
chunk is 779,682 bytes of its 780,000 budget (238,742 of 240,000 gzipped); AJ4's wizard step and
upload must load lazily, as the wizard and Settings already do. The wizard's welcome still says
the archive is catalogued "for Craig and Mark"; AJ4, which adds the wizard's Letterboxd step,
rewords it. **Next:** AJ4, a new person's Letterboxd history.

**15 Dec, 04:44 GMT: AJ2 shipped, what a member sees and is sent (`0ffdb71`, PR 197, #411, #415),
the second batch of Group AJ.** A member sees no money: the 11 reads that are wholly money
(value, deals, eBay, exports, retailers) are full access, and money inside a page a member may
read leaves the API emptied (`src/member_view.py`, 9 fields, `null`/`[]`/`0` so every answer
still parses). A test plants a sentinel price, value, limit, shop price and deal and walks all
63 reads a member may call with a real member token; an unmapped read or a new money field
fails it. The assistant's read tools strip the same. Pushes go to the people they concern
(`services/audiences.py`): a borrow request to the shelf keepers, never the asker; an overdue
loan to the keepers and the borrower; price drops, eBay finds, sales and releases to full
access. Settings offer only what a person can be sent. Send tonight is tick-then-send, and the
API refuses a send naming nobody. Words written for two now read for any number, and a web and
an API test fail on a phrase that only makes sense with two. **Found on the way:** two older
browser cases and eight API tests sent a night to nobody named; they now name Mark. Two
leftovers of two-person wording (Needs you's "either of you", the match push's "You both")
were found by a last sweep, fixed, and are now guarded. **Changes for Craig and Mark today:**
none to what they are sent; Mark's settings no longer show the "Mark's additions" switch, which
only ever told Craig. Production API and web on `0ffdb71`, `db: ok`. **Read back through the
read-only role:** two people, Craig (admin) and Mark (full access, keeps the shelves), so every
push AJ2 routes still reaches the same two; no member yet, so the money filter has nothing to
change live. **Watch:** the web's entry chunk is 779,110 bytes of its 780,000 budget (238,554 of 240,000
gzipped); AJ3's People screen and setup page must load lazily to fit. **Next:** AJ3, the People
screen and one-time setup links.

**15 Dec, 03:12 GMT: AJ1 shipped, roles and rights (`75b6f3c`, PR 196, #411, #414), the first
batch of Group AJ at the owner's go.** A `member` role and `profiles.keeps_shelves` (migration
085). Every write route names one of three gates (4 public, 50 admin, 28 full access, 39 anyone
signed in), and a test fails on a write that names none. A member is refused the 28 in one plain
sentence, may only ask to borrow a disc, and the assistant withholds `add_to_wanted`. Mark's
hard-coded id is gone: his jobs ride on `keeps_shelves`, and a disc added by anyone but an admin
pushes every active admin. The web offers a member nothing they cannot do; the end-to-end suite
seeds Sam, a member. **Found on the way:** CI's first run with a third person failed in Firefox,
as movie night's Start moved while the people loaded (the 11 Nov bug again); Start now waits for
them. Production API and web on `75b6f3c`, `db: ok`. **Read back through the read-only role:**
migration 085, roles admin, viewer and member, Mark alone keeps the shelves, no member yet, the
column granted to both roles. **Next:** AJ2, what a member sees and is sent.

**14 Dec, 21:51 GMT: Group AJ drafted, adding people (#411–#413); the go is separate.** The
owner said the app's work is done and asked for the plan to add more people; there was none (#335
left it for after AG4, shipped 17 Nov). The owner answered its three choices: new people share the
one collection; a new member role browses, keeps their own diary, starts and joins movie nights
and cinema trips, and asks to borrow a disc, but changes no discs or wants; and the admin adds
people in the app, each choosing a PIN through a one-time setup link. AJ1 (roles and rights) →
AJ2 (no money for members, pushes to the right people, words for more than two) → AJ3 (the People
screen and setup links) → AJ4 (a new person's Letterboxd history, for those who use it; nothing
new for those who don't, #412, #413), one at a time, each closing out on a green gate. **Found on
the way:** anyone can raise their own assistant limits to $10 a day, and members will not set
theirs. **Still the owner's:** the go (about 10–16 hours of running time), and a word with Mark
before anyone is added. Docs only; no code, data, hosting or credential change.

**14 Dec, 10:43 GMT: the IMAX is read through its box office again (`471a3a1`, PR 195, #410).**
Since early December the IMAX page has linked its Ticket Tailor box office only by Ticket Tailor's
short address (`buytickets.at`), which the reader did not follow. So from 7 Dec it read just The
Polar Express, the one film the page linked on its own. Its last showing was at 15:45 on 13 Dec, so
the 19:59 hand-run and the 08:00 run on 14 Dec read no IMAX showings; the IMAX's alert opened and
its push reached Craig at 03:00. Never read: Dune: Part Three (previews at 19:00 and 22:45 on 15
Dec, then 20 showings 16–22 Dec) and the Dune: Part Two reissue (its last showing 18:45 on 14 Dec).
A short link is now read as the address it redirects to, never fetched, and the box office is read
on every run, whatever the page links. A live dry run at 10:41 on 14 Dec read 23 showings in 5
requests, with no errors. The merge came at 10:40, not 00:12 when CI went green: the session
stalled overnight. Production API and web on `471a3a1`, `db: ok`. **Read in production at 12:10
GMT, by hand at the owner's word ("Yes, run it now"):** the IMAX added its 23 showings, each with
its Ticket Tailor link, and its alert, open since 19:59 on 13 Dec, cleared. The previews' film is
unverified, so At the cinema shows them as their own listing beside Dune: Part Three.

**13 Dec, 19:58 GMT: the duplicate prompt asks, and Add saves (`c7930e6`, PR 193, #408).** The
owner tried AI4's Add a disc on his phone and found it better, but a scanned 4K of a film he owns
on Blu-ray went in at the "You already own this" prompt's first tap, before he could give its
place (he set it on the copy under a minute later). The prompt's buttons now only answer: "This is an
upgrade" or "A separate copy", the second pressed until the other is chosen; Add saves the disc
with its place and the answer. **The owner's AI items, done 13 Dec:** his last 3 diary questions
answered, and "Run a batch now" ran the harder search for the 140 discs with no UK page: 11 found
their page, 123 are now "No UK page", 6 wait for him, so 199 disc specs are left (333 before).
**Still the owner's:** telling Mark his 10 diary questions are done, and the 199 disc specs, shelf
by shelf. Production API and web on `c7930e6`, `db: ok`.

**13 Dec, 16:40 GMT: the four ODEONs and the Omniplex are read again (PR 194, `2152854`,
#409).** From 2 Dec every morning refused all five CinemaTimes cinemas (ODEON Braehead, East
Kilbride, Glasgow Quay and Kilmarnock, and the Omniplex on Renfrew Street) with "No dated
CinemaTimes programme sections": CinemaTimes rebuilt its pages between 1 and 2 Dec and renamed
the blocks the parser looked for. At the cinema emptied for them once their stored times ran out
(the ODEONs' last on 10 Dec, the Omniplex's on 7 Dec). The parser now finds a showing's day and
film by what the page's parts hold, not their class names, and still refuses a page it cannot
read plainly. Every earlier recorded page reads row for row as before; a dry run on the five live
pages of 13 Dec read 1,779 showings with no errors. **Read in production at 19:59 GMT, by hand
at the owner's word:** the 08:00 job's cinema part alone, inside the live API container, read
the same 1,779 showings (1,561 still to start, each with a ticket link), and the five cinema
alerts, failing since 2 Dec, cleared. **New, and not from this fix:** the IMAX read no showings,
so its alert opened and one push to Craig is queued. Its page lists Dune: Part Three from 15 Dec,
but no showing dates its reader finds.

**12 Dec, 12:31 GMT: AI5 shipped (`579cea3`, PR 192, #407), and 79 of the 82 diary questions
are settled by rule, at the owner's word ("Go for 1–3").** The owner asked why the obvious ones
weren't solved. Five rules now settle a line whose film is plain from its title, its year and
TMDB's vote counts: only match 53, famous one 15, found afresh 4, longer title 5, a year out 2.
Each was answered as its person's tap answers it (75 watches recorded with their viewing ids, 4
corrected watches moved) and audited to the owner with its rule. **Mark's 10 were settled too,
the one exception to AI3's rule that only a diary's person answers (#407).** Backup run
48973685593 went first (drill: 084, 70 tables, 174,348 rows, every table matching). Craig's last
3 are film-or-series lines, asked again with the series first. No push was sent. **Still the
owner's:** those 3, telling Mark his 10 are done, a try of Add a disc on his phone, and the one
Disc specs tap from AI1.

**12 Dec, 10:59 GMT: the 82 diary questions are live, at the owner's word ("Go", #406).** Backup
run 48965859614 went first; its drill restored revision 084, 70 tables and 174,184 rows, every
table matching. A fresh read-only plan found the approved counts, Craig 72 and Mark 10. Its hash
had moved since 00:20 by one label: TMDB now names a different co-director first for a film
offered in one of Mark's corrections. The questions, people and films were the same, so the new
hash was applied. Read back through the read-only role: Craig 69 entries and 3 corrections, Mark
9 and 1, none answered, 82 audit rows, each on its own person. No push was sent; they wait in
Needs you. **Still the owner's:** answering them (and telling Mark his 10 are there), a try of
Add a disc on his phone, and the one Disc specs tap from AI1.

**12 Dec, 06:02 GMT: AI4 shipped (`59824aa`, PR 191, #406), so all four Group AI batches are in;
Add a disc fits one phone screen.** Once a film is picked, by scan or by title, its format,
section, shelf and the Add button show without scrolling, with the rest folded under "More
details". A scan ticks the format when two thirds of the shop listings agree. After Add the page
stays, says what went in with "Open film", and keeps format and place for the next disc.
**Disc specs: tonight's 02:03 run settled 94 discs by rule**; 3 more it picked failed the year
check on their page and wait for a person, so 333 are left (427 before). **Still the owner's:**
a try of Add a disc on his phone. The 82 diary questions went live at 10:59 (above).

**12 Dec, 01:30 GMT: AI3 shipped (`2d2a9a8`, PR 190, #406); the doubtful diary is ready to ask, one
tap per line, once the owner says go.** Two new Needs you question kinds: a diary entry, whose film
tap records the watch with its Letterboxd viewing id, date, rating and rewatch flag, and a
correction, whose tap moves the watch. "None of these" records nothing. Each person sees only their
own. **The 82 questions (Craig 72, Mark 10) were not live yet (they went live at 10:59):** `seed_diary_questions apply` writes
them after a backup run, at the owner's word, which the plan asked for separately. A read-only plan
at 00:20 found exactly the approved counts. **Main was red overnight and was fixed first
(`0246952`, PR 189):** the end-to-end leak check read the fake world's call log mid-append. Next:
the owner's word on the diary questions, then AI4, Add a disc.

**11 Dec, 21:40 GMT: AI2 shipped (`01ec399`, PR 188, #406); Disc specs now goes shelf by shelf.**
Each shelf opens on its own, in the collection's order, and each UK page says what it is (Standard or
its edition, label, date, format). A shelf's tap takes the standard release for every disc whose other
UK pages are all SteelBooks and the like. "Skip" is now **No UK page**, and a list below the queue puts
such a disc back with **Look again**. Next: AI3, the doubtful diary as one-tap questions.

**11 Dec, 20:50 GMT: AI1 shipped (`058ed08`, PR 187, #406); tonight's 02:00 run settles 97 waiting
discs by rule.** `cron-specs` takes a second look at the 427 discs waiting on Disc specs: 97 settle by
rule, 48 of them box-set discs (specs only, never an edition), every one among the 99 the owner
approved; the film with no year and Batman (1989) on 4K stay with a person. 13 get a sharper reason.
**The harder search for about 140 discs with no UK page needs TMDB, and `cron-specs` has no TMDB token
on Railway:** it runs when the owner taps **Run a batch now** on Disc specs, or once he gives the job
the token (`OWNER-ACTIONS.md`, Group AI). Next: AI2, the queue by shelf. Tomorrow morning an agent
reads the 02:00 run back through the read-only role.

**11 Dec, 19:40 GMT: Group AI starts; 13 diary entries written at the owner's word (#406).** The
owner asked for three pickups (disc specs, the doubtful diary, Add a disc), read-only first; he
answered the plan "Yes, all six". Written: backup run 48850675624 (drill passed), an identical
re-check, then Craig's 6 and Mark's 3 diary entries that now match one catalogue film exactly, and
4 corrected watches moved (Salem's Lot (1979) by a one-off, as its row has no TMDB id). Read back
through the read-only role: 13 of 13 as planned. Next, AI1 to AI4 one at a time
(`docs/phase-batches.md`, Group AI). AI1's rules apply at the first 02:00 `cron-specs` run after
its merge; AI3 seeds 82 diary questions (Craig 72, Mark 10) after its merge and a backup run.

**11 Dec, 09:20 GMT: what a disc is worth, proved live (`OWNER-ACTIONS.md` 1c, Phase 4.1's
acceptance).** At 09:15 UTC the owner pressed **What is it worth?** on Heat (1995)'s Blu-ray: eBay
answered "Heat Blu-ray" with 200 listings, and the match filter kept 19 in 6 groups, as the nightly
run kept 17 of 200 on 1 Dec (stored value £7.38). The figure shown is not logged; the owner reported
the check done. Heat stands in for the criterion's *Blade Runner 2049*, which the owner has only on
4K. §17's eBay row and Batch 28's row say so.

**11 Dec, 09:15 GMT: the rating fix proved live (#405).** At 09:11 UTC the owner asked "i watched
heat last night, log it, 4 stars", the 9 Dec ask word for word: the card's `log_watch` call carried
`rating` 4.0 and last night's date (10 Dec) for Heat (1995). The owner tapped No, so nothing was
written. Two calls to `claude-sonnet-5`, no error, $0.015 in all, so Anthropic accepts the new tool
definitions.

**11 Dec, 09:03 GMT: the assistant must decide every field of a card, so a stated rating reaches
it (PR 186, `d5f481e`, #405).** On 9 Dec "log it, 4 stars" made a log card with no rating: `rating`
was optional and the model left it out. Every argument of the two write tools (`log_watch`,
`add_to_wanted`) is now required, and all but the title may be null, which means "not said" and
stores what a left-out argument stored before. Read tools are unchanged. A new test pins the write
tools' shape (it failed on the old one), another that nulls store nothing, and the monthly canary
now fails a card without the 4 stars. Local gate: API 3,098 passed, the 9 `test_collection_refresh`
cases skipping on the throwaway Postgres's socket (CI ran all 3,107); web 1,054, shared 214. CI's
seven jobs green on the PR, end-to-end in three browsers with only the 3 permitted skips. Production
API and web on `d5f481e`, `db: ok`, every readiness field `configured`. **Only a real ask proves it:
every assistant message sends these definitions, so if Anthropic refused them the assistant would
stop for both people.** The owner's one ask passed at 09:11 UTC (above). `main`'s runs on the merge
and on this record are the next batch's condition 4.

**9 Dec, 18:45 GMT: three owner phone checks passed; what a disc is worth still waits.** On the
owner's iPhone at 18:29–18:30 UTC the assistant answered a question and its follow-up in the same
chat (X7's fix, live), and a log request showed the right card, declined; five calls, no error. The
mic filled the box ("Do we own heat in 4K"). The barcode scan passed on 7 Dec, confirmed now:
Spider-Man: Across the Spider-Verse's Blu-ray (5050630604036) and a food packet's EAN-8 (42014706),
both in the API's log. Two findings. No live price check reached the server between 6 and 9 Dec, so
**What is it worth?** (`OWNER-ACTIONS.md` 1c) still needs one press; that check never needed the
assistant, and this morning's note saying the key unblocked it was wrong. Pressed 11 Dec (above). And the log card dropped
the owner's "4 stars": the model left `rating` out of its `log_watch` call. Fixed 11 Dec (above,
#405).

**9 Dec, 09:35 GMT: the assistant works again, on a new key.** The owner made a key in the Claude
Console and set it on the `api` service; Railway redeployed at 09:24 UTC with the code unchanged
(`48c8649`). The owner's first question, at 09:30 UTC, made two calls to `claude-sonnet-5` (a
tool call, then the answer), both with no error in `ai_usage_log`, $0.017 in all. No call
was made between 18 Oct and 7 Dec, so when the old key died is unknown: nothing tests the key
between calls. Unblocked for the owner's phone: what a disc is worth (`OWNER-ACTIONS.md` 1c), the
13 Oct follow-up in the same chat (item 2) and the mic's round trip (item 3).

**7 Dec, 12:40 GMT: the assistant is down: Anthropic rejects the app's API key.** Found in the
owner's phone checks. `ai_usage_log` holds one failed call, 7 Dec 12:31 UTC, `401
authentication_error: invalid x-api-key`; the last that worked was 18 Oct 19:43 (15 ever). No code,
SDK (`anthropic` 1.4.0, unchanged since) or config change since 18 Oct touches the key, and the
repo's history holds no Anthropic key, so the key itself was revoked, deleted or changed in
Railway. Replacing it is the owner's, a credential and a Railway variable (`OWNER-ACTIONS.md`). The
readiness check's `ai: configured` only means the variable is set, so it stayed green. The same
sitting passed on a real iPhone: AF1–AF4 (Needs you, Closest to complete, At the cinema, Back keeps
your place), both zoom fixes with pinch still working, and a Letterboxd link opening the app. The
owner finds the Add a disc screen clunky, to fix later; the scan's four observations and the mic's
transcription are not yet confirmed.

**5 Dec, 12:10 GMT: the backup key is off the Mac, an owner step open since 14 Oct.** Its key line
is the password of the `mcu-backup.local` entry in Apple Passwords. Copied back out, it matched the
Mac's key exactly, by a check that prints only match or differ; iCloud Keychain sync is on, read
from the Mac's settings, and the entry shows on the owner's iPhone. The Mac's key is the private
half of `.github/backup-age-recipient.txt`. `docs/restore-runbook.md` now rebuilds the key file
from the entry: tested against throwaway folders, the rebuilt key decrypts data sent to the
backups' key, a second run leaves the file untouched, and a wrong or empty clipboard says so.
With alert 1 closed on 4 Dec, the owner's quick jobs left are telling Mark about Wanted and the
phone checks (`OWNER-ACTIONS.md`).

**4 Dec, 21:20 GMT: one owner step done: secret-scanning alert 1 closed as revoked.** The owner
closed it at 21:14 UTC; read back from GitHub at 21:17, with no alert open. It was for the April
token (`OWNER-ACTIONS.md` item 9), dead (401) since before 16 Nov. `main`'s last runs, on 2 Dec,
are green, and both dependency audits were clean on 4 Dec. The build queue holds only batches
waiting on data (21) or parked (22c, 33, 34). Still the owner's first job: the backup key in a
password manager.

**2 Dec, 15:39 GMT: the end-to-end suite's random `ECONNRESET` fixed (PR 185, `4055347`, #404).**
The harness's uvicorn closed a connection after five idle seconds, its default, while the
harness's own Node clients still held it to use again and, unlike a browser, never send a request
again after a reset: Playwright's `route.fetch` agent has no idle limit, and Node's `fetch` counts
its four seconds only while the test process is free, so a db fixture call stretches it.
Reproduced against the harness's own uvicorn before any change: 5 of 606 requests sent
5.004–5.012 s after the last, and 93 of 120 sent straight after a db call spanning the
five-second mark, failed with `read ECONNRESET`. The harness now gives uvicorn a day's keep-alive and its control
port none, so nothing it starts closes an idle connection during a run: 0 of 606 and 0 of 120
after. A new no-browser case (`harness.spec.ts`, in `jobs`) failed on the old harness and passes on
the new. Test harness only. Local gate: API 3,105 passed, none skipped, on a throwaway Postgres;
web 1,054, shared 214. CI's seven jobs green on the PR, end-to-end in three browsers with only the
3 permitted skips, and 10 no-browser cases. Production API and web on `4055347`, `db: ok`, every
readiness field `configured`. **Production could meet the same race behind Railway's edge, which
runs uvicorn's five-second default too; six deployments' HTTP logs, 25 Nov to 2 Dec, show 9,785
requests with no 5xx and no upstream error.** Raising production's keep-alive is the owner's
optional call (`OWNER-ACTIONS.md`). `main`'s runs on the merge and on this record are the next
batch's condition 4.

**2 Dec, 10:32 GMT: `main` green again: React Router 6 to 7, at the owner's word ("Yes, upgrade
it"; PR 184, `68271ab`, #403).** It clears GHSA-x8j4-g9rr-8j87, which has no 6.x fix.
`react-router-dom` 6.30.3 became `react-router` 7.18.7 in 130 files' imports; Sentry uses its
version 7 integration. Page changes are kept as on 6 (`useTransitions={false}`): the page loader
shows at once while a page's code downloads. **The entry chunk's budget is nearly spent**: 777,525
bytes (238,086 gzipped) against 780,000 (240,000), so about 2 kB more fails the build (Next). Local
gate: API 3,105 passed, none skipped, on the throwaway Postgres; web 1,054, shared 214. The built
app checked in a browser. CI's seven jobs green on the PR, end-to-end in three browsers.
Production API and web on `68271ab`, `db: ok`, every readiness field `configured`. **`main`'s night
runs read**: the API job passed at night three times; the end-to-end job passed twice and once lost
a Firefox case to a dropped local connection, not the clock (#403). That fault was fixed at 15:39
GMT the same day (above, #404).

**2 Dec, 00:25 GMT: `main` was red again, on the dependency audit alone, until the owner's
word.** A high advisory against React Router was published at 18:28 UTC on 1 Dec
(GHSA-x8j4-g9rr-8j87: polynomial-time matching in `matchPath` and `matchRoutes` on trailing
slashes). It covers every 6.x; the web is on `react-router-dom` 6.30.3, and the fixed releases are
7.18.3 and 8.3.1, so clearing it is a major upgrade. Exposure: a crafted link could freeze the tab
of whoever opens it; nothing on the server. `pnpm audit --prod --audit-level=high` fails every CI
run until then, so it is the next batch's condition 4. Ignoring the advisory would weaken the gate
(#371 rejected that). Every other job on `main`'s 00:12 and 00:14 runs passed, the end-to-end job
still running at 00:25. Cleared at 10:32 GMT the same day (above).

**2 Dec, 00:13 GMT: the sixteen push tests that read the hour fixed, at the owner's word ("yes
merge", 1 Dec; PR 182, `16595fe`, #402).** They failed in any CI run started between 22:00 and
07:00 UK time, because since AG6 a new person's pushes wait out those hours; their people's quiet
hours are now six hours away from whenever the test runs. Tests only; no expected result changed. The whole
API suite passes at 22:05, 03:00 and 06:50 in winter and at 22:10 and 00:20 in summer time, the
harness's own false alarm aside. Local gate: API 3,105 passed, none skipped, on the throwaway
Postgres; web 1,052, shared 214. CI's seven jobs green on the PR, end-to-end included (the 3
permitted skips); `main` green on `fa6598f` and `de8e8e9` before the merge. Production API and web
on `16595fe`, `db: ok`, every readiness field `configured`. **`main`'s CI on this merge and on its
record started after midnight**: the end-to-end job's first night runs since AG6 (its seed clears
both people's quiet hours, #399, so nothing is expected). Read them before the next batch starts.

**1 Dec, 15:26 GMT: a pre-existing red fixed on its own branch (PR 183, `fa6598f`, #402): four
tests whose dates ran out.** `main`'s CI on `f2c74f6` failed AG6's owner-step test: its live find
was dated 25 Nov and lasts three days, so it had failed since 28 Nov; no run had started in
between. Three more would have followed: the trash purge on 7 Dec, Home's next screening (web) on
1 Jan, and a person's page on 1 and 2 January every year. Tests only; no expected result changed.
They were found by running both suites with every clock moved (#402). Local gate: API 3,105 passed,
none skipped, on the throwaway Postgres; web 1,052, shared 214. CI's seven jobs green on the PR,
end-to-end included (the 3 permitted skips). Production API and web on `fa6598f`, `db: ok`, every
readiness field `configured`. Sixteen API tests still failed in any run started between 22:00 and
07:00 UK time (AG6's quiet hours hold their pushes, as they should); PR 182 fixed them on 2 Dec
(above).

**1 Dec, 09:15 GMT: the valuation job's first beat with a failure count read back clean (AG2,
#385).** All read-only. (1) `cron-values` beat at 04:11, `budget spent`, `failures` 0,
`cadenceHours` 408. (2) One job run, 04:00 to 04:11, `budget_spent`, rule `used_quartile`: 748 of
750 calls, 668 priced, 80 not priced, 0 failed. (It stops at 748 because one search may take several
attempts, and it will not start one that could pass 750.) (3) The daily check read `job:cron-values`
as ok at 08:04. (4) 776 stored values are over 30 days old, newest 04:11 on 1 Dec, against 787 on
28 Nov. The count barely fell because 724 of them are 1 Nov's, which came due during and after the
run. The run recorded 512 left at 04:11; another 214 of 1 Nov's have come due since, so about 726
are due by the job's own rule, inside the 2 Dec run's 750 calls. The plain count is higher because
it takes in stored rows the job does not search (inferred: pairs no longer owned).

**27 Nov, 17:33 GMT: the two questions closed by hand on 25 Nov moved into the closed state, at
the owner's word ("Yes, move them", #401).** One guarded transaction on exact ids, kinds, answers,
revision 2 and the 25 Nov `deleted_at`, or roll back; a dry run passed every guard and rolled back
first. Both rows now have `deleted_at` null, `closed_at_utc` 25 Nov 12:07:26 UTC (their old
`deleted_at`), `closed_by` Craig and revision 3, each with an `admin_actions` row as Craig. Read
back through the app's own reads, READ ONLY: *Check Dead Man's Shoes on Wanted* and *Check
Shetland Series 5* read "Closed by Craig · 25 Nov" for both people, with Reopen for Craig only,
and Needs you holds nothing for either. The removed *Dead Man's Shoes* want counts as asked again,
so the nightly rejudge may hide some of its 61 stored listings by the year rule; that want is gone,
so nothing shows.

**27 Nov, 14:50 GMT: AH2 shipped, the admin closes a question, which is not deleting it (PR 181,
`e6275c0`, #401); Group AH is done.** Migration 083 gave a question a closed state of its own
(`closed_at_utc`, `closed_by`), and it ran at deploy. The admin closes an answered or changed
question from the review page: it leaves both people's Needs you, stays on record as "Closed by
<name> · <day>", refuses a new answer, and reopens as it read. A closed want question still hides
its other film's listings. CI's seven jobs green on the PR, end-to-end included; `main` green
before the merge. Production API and web on `e6275c0`, `db: ok`, every readiness field
`configured`; read back, read-only: migration 083 and both roles' SELECT on the new columns.
The two questions closed by hand on 25 Nov moved into the closed state at 17:33 GMT (above).

**26 Nov, 15:55 GMT: AH3 shipped, the identify search shows the film a copy is already on (PR 179,
`12c6307`, #400).** Identify films' doubt card and "Move only this copy" show the film a copy is
already on apart, as "Already matched to this film", instead of leaving it out and saying "No other
films found" (25 Nov: the 1967 *Quatermass and the Pit* looked missing). From a doubt that row
offers "It's right". No API change. Built in a separate worktree while AG6 held the main checkout,
and brought up to date with `main` twice by merge, never by rebase. CI's seven jobs green on the
PR, end-to-end included; `main` green before the merge. Production API and web on `12c6307`,
`db: ok`, every readiness field `configured`. AH2 (PR 181, #401) follows.

**26 Nov, 15:00 GMT: AG6's live step run at the owner's word ("Yes, run it", #399).** The dry run
read 554 stored deal push rows from 279 ended finds and 2 people with no quiet hours; the write
ran with those counts and changed exactly them, in one transaction. Read back read-only: 558 of
586 deal push rows are in the film's words (the 554, and 4 the pass rewrote since deploy), none
of an ended find still names its listing, none is queued; Craig and Mark both have quiet hours
22:00–07:00 and Wanted-only off. A second dry run reads 0 and 0. Nothing was deleted.

**26 Nov, 14:20 GMT: AG6 shipped, deals — the right disc, a fair figure, sensible pushes (PR 180,
`40fb147`, #399); Group AG sitting 4 is done, and with it Group AG.** The deal scan refuses
"Mastered in 4K" as a 4K, "Cut ONLY" as the set, and a listing naming someone the app holds as cast
on another film but not in the filed film's credits (writers left out): on the 290 listings pushed
since 26 Sep it refused 5, all genuinely another film, and none wrongly; Don Bluth's *Anastasia*
stays a miss. A percentage only on 5+ asks or 3+ sales, otherwise "under the few asks seen".
Pushes per #383: Wanted finds and finds 40%+ under a backed figure at once (still 5 a day at
most); the rest in one summary after 18:00 local (18:20 GMT, 19:20 in BST); Wanted-only per
person in Settings (migration 082 ran at deploy); quiet hours 22:00–07:00 for a new person. An
ended find's pushes are rewritten in the film's words from now on. **Zavvi not repaired:**
`www.zavvi.com` has no DNS address (25 Nov), and nothing was guessed. CI's seven jobs green on the
PR, end-to-end included; `main` green before the batch. Production API and web on `40fb147`,
`db: ok`, every readiness field `configured`. **Waiting on the owner's word:** the 554 stored push
rows of finds that ended before AG6 (277 finds, read-only 26 Nov) and both people's quiet hours
(neither has any, so night pushes are not yet held): `src.scripts.deal_pushes_owner_step`, a dry
run first (`OWNER-ACTIONS.md`). The Wanted list is still empty, so no Wanted find can push yet.

**25 Nov, 12:45 GMT: Needs you is empty for both people; AH3 is built, and AH2 waits for its go
(#400).** The 25 Nov 08:00 check cleared the two duplicate copies and *Bad Lieutenant*. The owner
kept *Quatermass and the Pit* (1967) at 11:59 UTC, after the nightly specs batch matched its new
Vintage Classics Blu-ray to the 1958 BBC serial's page. At the owner's word, the *Dead Man's
Shoes* question (its want removed) and the *Shetland - Series 5* question (Mark's "keep
separate" stands) were closed at 12:07 UTC by one guarded, audited database change. The app's own
Needs you read for both people, in a READ ONLY transaction, then showed nothing. AG6 began at
11:41 GMT, its scheduled 08:37 start held until the Claude app opened, and holds the main checkout.
So AH3 (the identify search shows the film a copy is already on) is built in a separate worktree,
and it and AH2 (the admin closes a question) merge only after AG6 has.

**24 Nov, 19:15 GMT: either person changes and removes any want (PR 178, `8970c66`, #398); the
test wants are gone and Mark's copy fixes are in.** At the owner's word ("Mark should also be able
to change or remove mine"), AH1's rule that a viewer changes only his own wants is gone: who added a
want stays on its card, every change is audited to whoever made it, and a removed want goes to the
Trash, whose restore stays the admin's. CI's seven jobs green on the PR, end-to-end included;
`main` green before it (both AH1 runs). Production API and web on `8970c66`, `db: ok`, every
readiness field `configured`. **Read back, read-only:** the owner removed all 10 agent test wants
at 18:47 GMT (the Wanted list is empty), and Mark made every copy fix at 13:04–13:07 GMT: one
*King Kong* (2005) 4K and one *Hitchcock* Blu-ray deleted, *King Arthur* 4K only, and *Silent
Running* split into a 4K copy and a Masters of Cinema steelbook. The three daily-check rows
(the two duplicates, *Bad Lieutenant*) leave Needs you at the 25 Nov 08:00 check; Shetland's
question stays until Series 5 joins the Shetland series, once Mark agrees. AG6 starts at 08:37 GMT.

**24 Nov, 18:20 GMT: AH1 shipped, Mark adds to Wanted (PR 177, `b9b85d8`, #397).** Anyone signed
in adds a want, from the Wanted page, a set's missing films, the outside-film page or the
assistant (`add_to_wanted` left `ADMIN_ONLY`, now empty). A viewer edits and removes only the
wants he added, the admin any, and a refusal names whose want it is; each want says who added it.
A guard pins the 63 admin-only routes and sends a viewer to each, with no database. No migration,
no live write. CI's seven jobs green on the PR, end-to-end included (the README's three skips),
after one fix: AA9 still expected Mark's old assistant line, which AH1 replaced (#397 names it).
`main` green before the batch. Production API and web on `b9b85d8` at 18:17 GMT, `db: ok`, every
readiness field `configured`. AG6's scheduled start (25 Nov, 08:37 GMT) is clear of it. Still the
owner's: telling Mark he can add, and removing the test wants before AG6 deploys.

**24 Nov, 14:00 GMT: Mark's answers are in, and the owner's four decisions follow (#396). AG6
starts on 25 Nov; AH1, letting Mark add to Wanted, waits for the owner's go after its brief.**
Mark answered all seven questions in Craig's message: the *Titanic* Blu-ray is the 1953 film;
*Bad Lieutenant*'s 4K want and shelf Blu-ray are both the 2009 film, as catalogued; one 1976 and
one 2005 *King Kong* 4K, so the second 2005 copy is a duplicate; one *Hitchcock* Blu-ray;
*Contagion*'s Blu-ray is gone; *King Arthur* is a 4K disc only; *Silent Running* is two boxes, the
Blu-ray a steelbook. He is happy with the push plan, AG6's last condition. Read back, read-only:
he had kept *Titanic* as 1953 on its film page on 15 Nov, which settled his question; his
*Shetland - Series 5* answer ("keep separate") cannot close, because the app resolves that
question only when Series 5 joins the Shetland series; and all 10 wants on the Wanted list are
agent test data under Craig's name (9 and 30 Sep, #111, #227), which Mark cannot add to (the write
routes are admin-only). At the owner's word: AG6 starts at 08:37 GMT on 25 Nov (a one-off
scheduled task on the Mac, `mcu-ag6-start-2026-11-25`); Craig removes the test wants neither
person wants before AG6 deploys; AH1 lets Mark add to Wanted; Shetland Series 5 joins the
Shetland series if Mark agrees. The copy fixes are Mark's or Craig's (`OWNER-ACTIONS.md`). No
production data was written. Production API and web were on `4cdf702`, `db: ok`, before this
commit.

**22 Nov, 14:40 GMT: the backup records its runs, fixed on its own branch (PR 176, `3609593`,
#395).** This week's scheduled backup (run 45018902339, 11:45 UTC) made its copy, then failed its
last step: the backup role is read-only by default and the heartbeat's insert was refused, so no
backup beat had ever been recorded, and the daily check would have raised a false alarm from 25 Nov.
The beat now asks for read-write; the role still writes no table (0 of 77). A test runs it through a
role that is read-only by default, as production's is: it failed on the old code with production's
error, and passes. A backup run by hand at the owner's word (run 45033426383, with the drill)
recorded the heartbeat at 14:34 UTC: `ok`, 0 failures, with the restore and the throwaway-key round
trip (71 files) passing. CI's seven jobs green on the PR; production API and web on `3609593`,
`db: ok`.

**22 Nov, 11:50 GMT: AA10c shipped, the stand-in settled from recorded sales (PR 175, `b677735`, #394); Group
AA sitting 6 is done, and with it Group AA.** Started 22 Nov rather than 25 Nov at the owner's go
(four weeks of sales were complete on 19 Nov; #394 amends #290's date). On 187 discs with 3 or more
recorded sales (786 sales), the lower-quartile stand-in's typical miss is 15.9% against today's used
median's 16.9%, so **the lower quartile stays, at the owner's word ("Keep lower quartile")**, and no
stored value changes: no re-price, nothing for the 1 Dec `cron-values` run to do differently. Home
stays £14,782.41 (1,473 discs, 1,312 priced, 194 sales-backed). The stand-in reads about 5% high per
disc, not the 9% low #290 expected. The read-back's deal check (MK53-04): 6 of 14 checkable live eBay
deals sit at or above their disc's sales median; since 23 Oct 77 of 213 (36%), against 16 Nov's 35%,
so AG6's fix is still needed, and its precondition, AA10c's read-back, is met. `src.scripts.stand_in_check`
repeats the comparison read-only. CI's seven jobs green on the PR, end-to-end included; `main` green
before the batch. Production API and web on `b677735`, `db: ok`, every readiness field `configured`.
Report: `docs/reviews/aa10c-stand-in-2026-11-22.md`.

**22 Nov, 08:50 GMT: two owner steps done; the Railway CLI's docs corrected.** Secret scanning and
push protection are on (21 Nov) and raised one alert, for the April token, dead (401) since before
16 Nov (`OWNER-ACTIONS.md` item 9). A new Railway token is saved on the Mac and tested read-only:
`railway status` reads the production project, a made-up token is refused, and `config plan` reads
"already up to date". Reaching the CLI had broken twice over, now corrected in `.railway/README.md`,
gotcha 29 and the cloud setup: Node 22.23.2 is gone from the Mac (24.21.0 replaced it), and
launching the CLI through `env` makes the IaC library check `/usr/bin/env`'s version instead of the
CLI's. The plan's at-rest reading changed: since 26 Sep it had shown the API's restart policy
(applied on 28 Sep, still reported) and since 2 Nov AB6's TMDB reference for `cron-reminders`; it
now shows neither, and both are live: the API restarts on failure up to 3 times, as
`.railway/railway.ts` says, and `cron-reminders`' TMDB lookups have succeeded on every daily run
since 4 Nov (508 of 508 requests). No apply after 2 Nov is recorded, and the owner is not sure
whether one ran. Read-backs on 21 and 22 Nov: the daily check's 39 rows have
the same 3 failing since 18 Nov (two duplicate-copy rows and the wanted *Bad Lieutenant*'s
other-film listings), each pushed once, and every job's last beat has 0 failures. The weekly backup
had not started by 08:18 UTC (GitHub started the last two Sunday runs 7–8 hours late), so its first
heartbeat is not yet read. Still the owner's: the token in the cloud environment, the backup key,
the duplicate copies and the viewer's answers.

**20 Nov, 09:55 GMT: AG10 shipped, polish (PR 174, `d33f70f`, #393); Group AG sitting 5 is done.**
Settings' switches, Needs you's "Loans" and "Cinema trips" links and its "Inspect the film and
copies" links are 44 px tall. The entry chunk is capped at about its size, nothing moved out of it,
at the owner's word ("Just cap it"): the build fails past 780,000 bytes or 240,000 gzipped. The
end-to-end suite opens Home fresh on a throttled phone profile (3.3 s in CI, Chromium; 15 s
ceiling). CI's seven jobs green on the PR, end-to-end included; `main` green on the fix's
close-out. Production API and web on `d33f70f`, `db: ok`, every readiness field `configured`.

**20 Nov, 01:16 GMT: a second pre-existing red fixed on its own branch (PR 173, `7b44185`).**
`main`'s CI on AG8's merge (`6b0320b`) failed four Needs you loan tests because the suite crossed
midnight UTC: the test module fixes `TODAY` when it loads, the route read its own clock. The route
now reads the tests' day; a simulated crossing fails the four on the old code and passes on the
new. Tests only. The same run's one WebKit failure (the lazy-chunk drift case) was re-run. The red
went unseen until after AG9 had begun (#377's lesson, missed); `main`'s next runs were green.
Production API and web on `7b44185`, `db: ok`, every readiness field `configured`.

**20 Nov, 00:41 GMT: AG9 shipped, security and records (PR 172, `cbc43a4`, #392); Group AG sitting 5
stops before AG10 for the owner's word.** A wrong current PIN on PIN change now counts toward the
login lockout, with the login's limit, and a locked profile cannot change its PIN. The monthly
backup drill encrypts and decrypts the copy with a throwaway key pair, and CI runs the same round
trip on a test copy. The records that said the repo is private are corrected, and wave 1's
scorecard left the tree by an ordinary commit. CI's seven jobs green on the PR, end-to-end
included; `main` green on AG8's close-out. Production API and web on `cbc43a4`, `db: ok`, every
readiness field `configured`. **AG10 waits:** its "split the two large chunks by route (charts,
the assistant, the scanner)" is already true (the scanner, the assistant and every page are their
own chunks); the 760 kB entry (232 kB compressed) is Sentry (its session replay alone 126 kB),
zod, the router and React, so shrinking it is a choice the ledger does not make.

**19 Nov, 23:58 GMT: AG8 shipped, the assistant kept (PR 171, `6b0320b`, #391); Group AG sitting 5
continues with AG9.** A refused chat turn now shows and stores the "declined" sentence instead of a
blank or cut-off answer that broke the chat, and the daily check counts refusals; the five-round
give-up leaves a failure row. The write tools' arguments are checked against their types and kept
in the form the card prints. Eight load-bearing prompt lines are asserted. The header icon reads
"Ask" on the phone and "Assistant" on the desktop. CI's seven jobs green on the PR, end-to-end
included; `main` green on AG11's close-out. Production API and web on `6b0320b`, `db: ok`, every
readiness field `configured`. Not run: the paid canary (not a criterion; needs a Railway token).

**19 Nov, 20:49 GMT: AG11 shipped, a want's question clears once the want is the film its answer
names (PR 169, `25c1870`, #390); Group AG sitting 5 continues with AG8.** A want's "which film?"
question reads resolved when its recorded answer is the year of the want's film now, and leaves
Needs you; an answer naming another film stays the admin's, "unsure" never resolves, and the row
is kept so its shared-title hiding holds. No migration, no stored flag, no live write. CI's seven
jobs green on the PR, end-to-end included (its first run failed only on the pre-existing red fixed
in PR 170); `main` green on the merge. Production API and web on `25c1870`, `db: ok`, every
readiness field `configured`. **Read back, read-only:** *Dead Man's Shoes* meets the rule (answer
1940, its want's film 1940), so it has left Needs you and its owner action is struck; its 56
no-year listings stay hidden. *Bad Lieutenant*'s owner action now says what each answer does.

**19 Nov, 20:08 GMT: a pre-existing red on `main` fixed on its own branch before Group AG sitting 5
went on (PR 170, `3bf3fca`).** Since 19 Nov the end-to-end job failed one case in all three browsers,
"price alert from a shop", on `main` as on every branch: the shop run read 0 shops. The real
`www.zavvi.com` stopped resolving on 19 Nov (`zavvi.com` still does), and the end-to-end API, run
by uvicorn on uvloop, resolved every shop's name for real: uvloop resolves in libuv, past the fake
outside world's name-lookup backstop. The fake now bars uvloop, so every process it is armed in
runs asyncio's loop and every lookup is faked; a test drives uvicorn's own loop choice and expects
the fake's address. Test harness only. CI's seven jobs green on the PR, end-to-end included;
production API and web on `3bf3fca`, `db: ok`, every readiness field `configured`. **For the
20 Nov 03:00 read-back:** live Zavvi lookups now fail as "could not be resolved" rather than 404,
still a failure, so its third failing night switches it off as expected.

**18 Nov, 08:42 GMT: read-back of the 02:00, 03:00 and 08:00 runs after Group AG sittings 1–3
(#384–#389). Everything the sittings changed landed as previewed; one new failing row, Zavvi.**
Production on `128ff06`, `db: ok`, every readiness field `configured`. AG4: the nightly sweep
(`cron-specs`, 02:03 UTC) ran with 0 failures and no `foundForError` and left 0 `stale` rows; the
37 discs searched again (37 Brave searches) found no page, so they wait on Disc specs, the
*French Connection* copy among them, off the sequel's page and stamped with the 1971 film. AG5:
the 03:00 shop run set 84 listings apart as another film's, *Bad Lieutenant* 29 by year (the 28
stored and that night's) and *Dead Man's Shoes* 55 naming no year; no new push for either want.
The 08:00 daily check (39 rows) raised the three rows the sittings meant it to: the *King Kong* 4K
and *Hitchcock* Blu-ray copies sharing a disc page, and *Bad Lieutenant* on Needs you. It also
failed `job:cron-scrape` for the first time: Zavvi's search answered 404 for all 10 of its wants
(on 17 Nov it answered off its search page; its last price was 12 Oct), and nothing in AG5 changed
how a shop is fetched. A third failing night in a row, 20 Nov at 03:00, switches Zavvi off by
itself (`FAILURE_LIMIT`), and the weekly refusal ask expected about 24 Nov will not come while it
answers 404. AG3: all ten cinemas read at 08:04, the digest's `unreadCinemas` 0 and both people's
notification rows ok, so no stale line, digest line or Home card. AG7: the *Cliff Booth* IMAX
title is now verified; the *Focker-In-Law* preview and the *RCS Curates* title are still
unverified; 123 unverified in all, as on 17 Nov. Sitting 1's open item: the check judged
`job:tmdb-refresh` on 17 Nov's own beat, ok (today's run: 0 refreshed, 0 still due). The 08:00
job: 0 failures. Read-only; nothing written in production. **Next:** the owner's steps in
`OWNER-ACTIONS.md` (ask the viewer which *Bad Lieutenant*, apply the *Dead Man's Shoes* answer,
remove the extra *King Kong* copy and check the *Hitchcock* shelf). **Zavvi, looked at on 18 Nov at the
owner's word: nothing to fix in the app.** Zavvi's own site sends a visitor with no cookies, a
browser as much as the app, from its search (301 to `/search/`, then 302) and its home page to
`/c/october/`, which answers 404; there is no working search address to move to. The shop switches
itself off after its third failing night (20 Nov, 03:00 UTC) unless the site recovers first; the
owner can switch it off sooner, or back on later, on the Retailers page (`OWNER-ACTIONS.md` has the
re-check from mid-December).

**18 Nov, 01:16 GMT: AG5 shipped, wants know their film (PR 168, `fd9286f`, #389); Group AG
sitting 3 is done.** A shop listing naming a year more than one from the want's film is kept
as another film's (`price_checks.another_film`), never read as a price, pushed or rolled up;
once a want has asked which film, a listing naming no year is too. The nightly shop job judges
the stored listings by the same rule before it reads the shops, so its first run (03:00 UTC,
18 Nov) hides 82 of 274 stored prices, at the owner's word: *Bad Lieutenant* (2009) 28 and
*Dead Man's Shoes* (1940) 54. Any want whose shops name another year can be asked which film
from Administration (migration 081 widens the question's answer check); the daily check raises
such a want on Needs you. Production API and web on `fd9286f`, `db: ok`, every readiness field
`configured`. **Read back after the 03:00 and 08:00 runs:** the 82 hidden, no new push for
either want, and the one daily-check row for *Bad Lieutenant*; then the owner asks the viewer
(`OWNER-ACTIONS.md`). The read-back queries are in the shared notes folder.

**17 Nov, 21:57 GMT: AG4 shipped, found for the film it is (PR 167, `fec8628`, #388); Group AG
sitting 3 continues with AG5.** Every fact the app finds for a film (reviews, disc values, eBay
used listings and scans, eBay usual prices, disc page lookups) is stamped with the film it was
found for; a stamp that no longer matches is forgotten and looked up again. Identify, undo, merge
and move sweep what they touched; the nightly spec job sweeps the rest first, 50 rows at most,
and counts a failure past that. A merge moves the cinema link, and CI fails on a foreign key to
`movies` not listed as moved, dropped or stamped. The daily check names two owned copies of one
film and format with one disc page. Migration 080 ran at deploy at the owner's word: 31,754 rows
stamped, 40 `stale`, as previewed and read back. The test expectations changed are listed in
#388. Production API and web on `fec8628`, `db: ok`, every readiness field `configured`. **Read
back after the 18 Nov `cron-specs` run (about 02:00 UTC) and the 08:00 run:** the 40 forgotten
and the 37 discs searched again, the *French Connection* copy off the sequel's page, and the two
duplicate-copy rows (*King Kong* 4K, *Hitchcock* Blu-ray), which stay until the owner removes the
extra copies (`OWNER-ACTIONS.md`). The read-back queries are in the shared notes folder.

**17 Nov, 11:27 GMT: AG7 shipped, one title fold (PR 166, `8a4b337`, #387); Group AG sitting 2 is
done.** The cinema title rule is built on the shared `title_key.fold`: "Part Two" meets "Part 2",
"Rocky II" meets "Rocky 2", and a typographic apostrophe, "<Name> Curates:" or a certificate such as
"(18 TBC)" no longer hides a title. CI fails on any `unicodedata.normalize` outside `title_key.py`.
No test expectation changed. Production API and web on `8a4b337`, `db: ok`, every readiness field
`configured`. **Read back after the 18 Nov 08:00 run:** whether the three titles that slipped link
(one may have no TMDB film), and the unverified count (123 on 17 Nov); AG3's stale lines and digest
closing line only if a cinema fails. The read-back queries are in the shared notes folder.
Sitting 3 (AG4, then AG5) waits for the owner's go.

**17 Nov, 10:27 GMT: AG3 shipped, say it where people look (PR 165, `879860e`, #386); Group AG
sitting 2 continues with AG7.** At the cinema and Home's strip say "N cinemas not read since <date>"
from one stale test, a stale time chip says "stale", and the digest push ends "N cinemas not read
today" when any were not. A person's own Home says when their phone gets no notifications
(`GET /api/v1/attention/mine`, the daily check's rule, live). Needs you rows are labelled by whose
move it is, the admin's own first, and the assign-reviews control is on Administration. CI's first
run failed only the new end-to-end case's own setup, fixed in the PR. Production API and web on
`879860e`, `db: ok`, every readiness field `configured`. **Read back after the 18 Nov 08:00 run:**
what the digest and Home say about any unread cinema. Not seen: either phone.

**17 Nov, 08:23 GMT: the first 08:00 run with AG1 and AG2 read back clean, and the four ODEONs are
read again (#381, #384, #385).** Production was on `fdeb954` for the run. The 08:00 job beat at
08:01 with zero failures and no failed step; one person's watch-history sync was due and ran (7
written, no error), the other's was not due (last run 15 Nov); both digests were sent at 08:03. The
TMDB refresh beat for the first time: 24 refreshed, 0 still due, no errors. The cinema run read
`healthy`, its first since at least 15 Nov: 2,495 showings against 888 on 16 Nov, no cinema failed,
the four ODEONs 1,373 of them (Braehead 437, East Kilbride 334, Glasgow Quay 457, Kilmarnock 145).
Of the 307 ODEON showings last seen 11 Nov, 153 had passed, 152 from 17 Nov were seen again, and 2
at Braehead on 17 Nov are now unconfirmed (the source never shows a whole day, so they are not
marked withdrawn); none were withdrawn or cancelled. The daily check wrote 36 rows between 08:01 and
08:03, none failing and none pushed, among them a row for each of the eight scheduled things (`job:`
for seven, and `cinema:job`). All read-only. **Still to read back:** 18 Nov's check judging the TMDB
refresh on its own beat; the backup's first heartbeat after Sunday 22 Nov's run; Zavvi reaching the
weekly ask (about 24 Nov); the valuation job's first beat with a failure count (1 Dec, its next run).

**17 Nov, 00:59 GMT: AG2 shipped, every scheduled thing watched (PR 164, `efa5f9b`, #385); Group AG
sitting 1 is done.** The daily check read four of the eight scheduled things. Now each is listed
once with its cadence (`heartbeat.SCHEDULED`), beats with a failure figure, and gets a row: the
08:00 job (26 h, and the steps, syncs and pushes that failed), the weekly backup (8 days; the
workflow records each run through `record_backup_heartbeat`, migration 079), the TMDB refresh
(moved into the 08:00 job, never-synced films first; a row past 165 days), the cinema programme,
and the four nightly jobs, each now counting its own failures. A cinema switched off after a
refusal is named. A cinema run is `partial` only when a cinema read less than its source can, so a
good morning now reads `healthy`. A shop whose search lands off its search page with nothing on it
counts as refusing, as does a night of nothing for every want, so the weekly ask names it after
seven nights; a shop asked weekly is a daily-check row. CI fails on a Railway cron or scheduled
workflow the check does not read. Production API and web on `efa5f9b`, `db: ok`, every readiness
field `configured`. **Read back:** the next daily check (a row for each of the eight: `job:` for
seven and `cinema:job`); the first 08:00 run's TMDB refresh (24 never-synced films, all watch-only,
then the stalest); the backup's first heartbeat after Sunday 22 Nov's run; Zavvi reaching the
weekly ask after seven nights (about 24 Nov).

**17 Nov, 00:03 GMT: AG1 shipped, the 08:00 job survives one person's failure (PR 163, `1e14283`,
#384); Group AG sitting 1 continues with AG2.** One person's failed watch-history sync used to
read the profile after its rollback, crash, skip the other person and stop the job before
delivery, the heartbeat, the cinema refresh and the digest (CR49-01, proved in a clone, never seen
live). The sync now records the failure on a committed run row and the next person syncs; the sync,
the cinema refresh, the cinema check and the digest each run guarded, so one step's failure is
printed and the rest still run. CI now refuses an attribute read after a rollback inside an
`except`. Production API and web on `1e14283`, `db: ok`, every readiness field `configured`.
**Read back after the 17 Nov 08:00 run:** each person's sync row, if one was due, and the digest
sent. The 08:00 run carries AG1, as the owner accepted.

**16 Nov, 22:01 GMT: wave 2's review is accepted, and its fixes are planned as Group AG (#383).**
The review (Batches 49–54, PR 162) found 32 issues: 0 High, 3 Med-High, 17 Medium, 12 Low
(`docs/reviews/BATCH_49-54_ROADMAP.md`). At the owner's go its fixes are Group AG in the ledger:
AG1–AG10 in five sittings, each started at the owner's go. Sitting 1 is AG1 (the 08:00 job survives
one person's failure), then AG2 (every scheduled thing watched). The assistant is kept, so AG8 is
in; pushes change in AG6, from 25 Nov, once the viewer has been asked. The owner's six jobs from the
review are at the top of `OWNER-ACTIONS.md`. Merged as `a680f7a` (PR 162, all seven CI jobs green
on it); production API and web on it at 22:34 GMT, `db: ok`, every readiness field `configured`.

**16 Nov, 10:46 GMT: the four ODEONs are read again, and a cinema that stops reaches Craig
(PR 161, `a2caf8c`, #381).** From 12 Nov every morning returned nothing for ODEON Braehead,
East Kilbride, Glasgow Quay and Kilmarnock: CinemaTimes now states each theatre in two blocks
with one `@id`, and the identity guard wanted exactly one. Two or more are now accepted only
when all name the branch under its own page's `@id`; another branch is still refused. The daily
check now names each switched-on cinema whose read failed or found nothing, and a quiet or
failed cinema job, and checks the cinemas again right after the 08:00 refresh. A read-only dry
run of the merged parser read all four (907 showings). **Read back on 17 Nov after the 08:00
run:** each ODEON's rows, and the 307 future ODEON showings last seen 11 Nov (those from 17 Nov
seen again or withdrawn). Production API and web on `a2caf8c`, `db: ok`.

**15 Nov, 22:43 GMT: a corrected film's discs are looked up again (PR 160, `6910e14`,
#380).** A spec batch now forgets each disc page the matcher chose before the film's match
was last corrected, and searches the disc again. Tonight's batch (about 02:00 UTC) redoes 9
discs: Salem's Lot, which shows the 2024 film's 4K disc's specs, and 8 in Craig's Disc specs
queue sent back for the year of the film they were wrongly identified as. Read them back on
16 Nov, with Salem's Lot's review. #378's first night: Bad Lieutenant's 1992 4K score is
gone and Salem's Lot was looked up again. Production API and web on
`6910e14`, `db: ok`.

**15 Nov, 10:49 GMT: main's red on AF4's At the cinema case fixed (PR 159, `962f96c`,
#379).** Main's end-to-end job had failed in WebKit on both runs after PR 158. Back was
right: the case read the place before Playwright's click scrolled the film's link again and
tapped it lower down. AF4's cases now read the place at the tap itself and draw their posters,
so none falls back to the placeholder mid-case. Test-only. Production API and web on
`962f96c`, `db: ok`.

**14 Nov, 14:49 GMT: a corrected film's reviews are looked up again (PR 158, `558d48d`,
#378).** The nightly reviews batch now forgets each review found before its film's match was
last corrected, and looks it up again. Tonight's run (about 02:00 UTC) redoes 2 live rows:
Bad Lieutenant: Port of Call New Orleans, which shows the 1992 film's score, and Salem's
Lot's verdict, reached as the 2024 film. Read both back on 15 Nov. Dead Man's Shoes waits on
Craig correcting its match to the 2004 film on its page (`OWNER-ACTIONS.md`); Batch 21 then
has its third film. Production API and web on `558d48d`, `db: ok`.

**14 Nov, 13:01 GMT: the two browser cases that turned `main` red during Group AF are fixed
(PR 157, `addf6f9`, #377).** Main's end-to-end job had failed on AF1's and Group AF's
close-out runs. Movie night was a real bug: a film page could add a film to an older open
night, from a list of nights read before the newest was started; it now reads the newest
night as the button is tapped. AF4's Archive restore now lays the grid out as it was, so the
film tapped comes back to the same place on screen. AF3 had begun on a red `main` (close-out
condition 4); close-out step 11 now waits for `main`'s runs on the merge and the docs commit.
Production API and web on `addf6f9`, `db: ok`.

**13 Nov, 23:29 GMT: Group AF is done: AF4 shipped, Back keeps your place (PR 156, `c2f080e`,
#376).** Back and Forward put each page back where it was scrolled: the app's panel, and the
Archive's grid, list and compact views, which scroll in boxes of their own. A newly opened page
starts at the top; a filter keeps the place; a set opened on Home goes back to where Home was.
Craig's eight snags of 13 Nov are all shipped (#372–#376). Not seen yet: either phone, and iOS
Safari for AF4, which CI's WebKit is not (`OWNER-ACTIONS.md`, "Try Group AF on your phone").

**13 Nov, 22:49 GMT: AF3 shipped, At the cinema opens on All days (PR 155, `aeb2dbb`, #375);
Group AF continues with AF4.** Every way into At the cinema, Movie night's "See what's on"
included, opens on All films, All days, All days leading the strip. A film's page has the same
strip, opening on the day picked or its first day. Home's strip leads with the week's older films,
soonest first, and ends with a See all tile. Production API and web on `aeb2dbb`, `db: ok`.

**13 Nov, 21:02 GMT: AF2 shipped, Closest to complete tidied (PR 154, `06eb330`, #374); Group AF
continues with AF3.** On Home each set is one block that opens it, naming up to three missing
films and "+N", with no buttons. A set's page is padded once and lists its missing films with
Want and Doesn't count side by side, wrapping rather than overlapping on the narrowest phones.
Production API and web on `06eb330`, `db: ok`. Not seen yet: either phone.

**13 Nov, 20:10 GMT: AF1 shipped, Mark puts every disc back and Needs attention is part of Needs
you (PR 153, `057086f`, #373); Group AF continues with AF2.** Craig's Needs you now reads "Mark to
put back Halloween" and "… The Silence of the Lambs", labelled Mark; Mark's reads them as his own
(read back on production through the API's own read, read only). Craig's Needs attention card is
gone: each problem the daily check finds is a row of his Needs you labelled App, on top of the five
people's items, and a Tell Craig line is a row from its sender with Clear. Mark's Home is
unchanged. CI's first run caught App rows pushing Mark's items off Home; fixed in the same PR.
Production API and web on `057086f`, `db: ok`. Not seen yet: either phone.

**13 Nov, 18:20 GMT: Craig's 8 snags are reconciled, and Group AF is drafted for his go (#372).**
Nothing in the app changed. The report is `docs/reviews/feedback-reconciliation-2026-11-13.md`,
read from the code at `c7b460c` and live data through the read-only role. Craig answered its
decisions: every put-back is Mark's (Halloween and The Silence of the Lambs, returned by Craig on
12 Nov, still read "You" for both people under #363); Needs attention folds into Needs you as App
rows for Craig; Home's Closest to complete names what is missing, with its buttons on the set's
page; Home's cinema strip leads with the week's older films (7 on 13 Nov, each at one cinema).
Group AF in `docs/phase-batches.md` is four batches in one sitting, about 12–15 hours of agent
work: AF1 Needs you, AF2 Closest to complete, AF3 At the cinema (All days by default, a film's day
strip), AF4 Back keeps your place. It waits for Craig's go; this docs commit is pushed at the go.

**13 Nov, 15:03 GMT: main's dependency audit is green again (PR 152, `73e825e`, #371).** Two
advisories against `soupsieve`, BeautifulSoup's CSS selector engine, were published on 12 Nov and
turned the audit red on `c7b460c`: CVE-2026-126190 (polynomial-time descendant combinator, CVSS
7.5) and CVE-2026-126192 (quadratic `:has()`). `soupsieve` went from 2.9.2 to 4.1 in both locks,
and nothing else changed. Its 3.0 and 4.0 breaking changes (a stricter `:has()`, template and
iframe contents) touch no selector in the code and none of the 10 shop selectors stored in
production. The full API suite passed locally on 4.1 (2,844 tests, 252 of them for the scrapers,
the deals feed and the cinema parsers). CI's seven jobs passed on PR 152, the audit and the browser tests in all three browsers included; production API and web were on `73e825e` at 15:03 GMT with `db: ok`. Its first real pages are tonight's 03:00 price scrape and the 08:00 cinema refresh.

**13 Nov, 10:01 GMT: the Mac's throwaway Postgres now runs search's migration and everything
after it (#370, closing #362).** At Craig's word, `pg_trgm` 1.6 and `unaccent` 1.1 were compiled
from the official PostgreSQL 16.2 source (24.7 MB, SHA-256 checked) against pgserver's own
`pg_config`, and installed into it: 14 files added, none replaced. A fresh local database migrated to 078 and back to base; the full API suite passed against it (2,844 tests, none skipped, in 3 min 20 s, where 1,140 of them used to skip on the Mac); and the end-to-end suite ran in Chromium on the Mac again, the first time since search's migration: 111 of 117 passed in 30.5 minutes, and the 6 that failed passed when re-run on their own (7 of 7 in 1.8 minutes), so a full local run is not yet a clean gate and CI stays the authority. After a venv rebuild,
which removes them, `scripts/pgserver-extensions.sh` puts them back. Nothing in production
changed, and CI stays the authority: pgserver is 16.2, CI runs 17.

**12 Nov, 20:30 GMT: the watch-history backfill and the seven watch corrections are written, at
Craig's word (#369).** Craig said "Yes to 1–3" to
`docs/reviews/watch-history-recovery-proposal-2026-11-12.md`. A backup was run by hand first
(run 43299415327, dump and restore drill passed, 20:22 UTC), and a fresh read-only re-check
matched the proposal entry by entry. X5's own commands then wrote 488 of Craig's diary entries
and 161 of Mark's: the 635 re-checked entries plus the 14 now-plain doubtful ones, from amended
copies of the 14 Oct plans. They added 421 films with no copies, each filled in from TMDB (421
detail requests, 0 failures), and moved the 7 misattributed watches to their real films. Read back
through the read-only role: every approved entry is written once, on the planned film, with its
date, rewatch flag, rating and TMDB id; no doubtful entry was written; no watch's TMDB id disagrees
with its film's. Watches: Craig 622 → 1,110, Mark 1,014 → 1,175. Films watched ever: 501 → 931 and
918 → 1,071. Owned films in neither diary: 764 → 669. Production stayed on `18c9c5c` with
`db: ok`. Still open, for a later pass at Craig's word: 87 doubtful diary entries (Craig 75, Mark 12) and the 8
doubtful corrections.

**12 Nov, 19:45 GMT: two records corrected from read-only production reads; nothing in the app
changed.** The daily cinema digest (AC6) has sent for real. Each morning from 9 to 12 Nov the
08:00 UTC refresh found new films, and both people got one digest, every notification `sent`
and delivered to one device: 1, 4, 4 and 2 films (Focker-In-Law; Coyote vs. Acme, How to Rob a
Bank, The Polar Express, We, The Hated + Q&A; Enemy, Hadota, Momo, Pressure; Mookuthi Amman 2,
Whispers in the Woods). So AC6's scheduled delivery is proved; only Craig's phone receipt and
the tap into New this week remain. Mark's first natural Letterboxd sync ran on 10 Nov at
08:04 UTC: 50 entries, 42 written, 8 already imported, none ambiguous, no error, so his active
watches went from 972 to 1,014, each new one carrying its viewing ID. Craig's last sync is still
8 Nov's (0 written). The saved backfill comparison (Mark 158 absent) predates Mark's sync, so it
is recounted before any proposal; a watch-history recovery proposal started in its own session
on 12 Nov, nothing merged. The 6 Nov movie night is still open: nobody has opened Movie night
since AE10 shipped.

**11 Nov, 23:04 GMT: AE10 shipped, movie night that reaches a match (PR 151 `6c62136`, #368);
Group AE is done, all ten batches.** Craig picked all five proposals. A night is dealt ten films,
not thirty at random: up to four someone in it rated 4½ or 5, the rest in neither diary, each
saying why, under the start form's new filters (Under two hours, In neither diary, 4K, a genre),
which Feeling lucky on the night keeps to as well. Who is watching is ticked as it starts and
pushed at once. The night says "Mark has added 3 · choosing now", never which films. The match
names the shelf and running time and logs it for both; the Letterboxd sync gives its entry to that
viewing instead of doubling it. A night nobody voted on closes two days after it started or its
planned start, when nights are read. Read back on production at 23:05 GMT through the read-only role: migration 078's three columns are readable by the read-only and backup roles, and `invite_token` is still withheld; the open 6 Nov night, untouched, closes at the first visit to Movie night, which nobody had made yet. Not checked yet: a real phone, and the first real
night with the new list.

**11 Nov, 17:42 GMT: WebKit's four end-to-end flakes of 10 Nov are fixed (PR 150, #367).** WebKit
cancels everything a page has in flight the moment a navigation starts. So the harness's `goto`
and `reload` now wait for the page to settle, and AC6 and the cinemas case wait for what they
claim. The E2E job ran three times on the fix, and all four projects passed each time. After the
merge, production health and readiness were on `e100508`.

**11 Nov, 09:19 GMT: the Omniplex on Renfrew Street is switched on, a tenth cinema; Group AE
sittings 1 to 4 done, AE4's owed step included.** The 08:00 UTC run (08:04–08:05 GMT) read it while
off: 311 showings over seven days (11–17 Nov), as the four ODEONs on the same CinemaTimes source.
The existing enable then switched on exactly one cinema, audited to Craig (#355, #359), and both
people's At the cinema list carries its 311 times, each with a ticket link. TMDB lookups have their
own 120 requests a run beside the cinema sites' unchanged 120 (that run: 32 and 52, none left
queued); "Access Film Club:", a full stop after an anniversary bracket and CBeebies pantos read as
asked. Closest to complete names what each set is missing, and a missing film can be set not
to count (#358); Highlights opens on Recently added (#357); a second disc asks "one box or a
separate copy?" (#356). At the cinema now opens on today: a sticky date strip, each film's times by cinema as
chips that book, past times hidden, All / None for the cinemas, and listings and events folded
(#360). A cinema film's page links to Letterboxd and IMDb, and Propose a trip says beside each
person whether they have seen it (#361). Craig and Mark now share one Needs you, each item
saying whose it is, their own first (#363). Each person has a page, read-only, that
names and faces lead to (#365). Search finds what was meant through a typo, a
missing accent or a hyphen: titles first, then people, then the text (#366). Production health
and readiness were on `34539fe` when the Omniplex was switched on. Sitting 5 (AE10) followed the
same evening, on Craig's picks. Group AE is ten batches in five sittings in
`docs/phase-batches.md` (#355); AE10's movie night sketch is
`docs/reviews/ae10-movie-night-sketch-2026-11-09.md`. Mark's answers on Contagion, King Arthur
and Silent Running are in `OWNER-ACTIONS.md`.

**9 Nov, 18:33 GMT: Mark's Letterboxd username is saved at Craig's explicit request (#354).**
A guarded one-row update saved `markr973` at 18:33:28 UTC; independent read-only verification
passed at 18:33:29. Mark remains an active viewer, sync count 0 and active watches 972.
No impersonation, permission change, feed request, manual sync/job, watch write or film create.
First eligible natural run: 10 Nov 08:00 UTC/GMT. It ran at 08:04 UTC and wrote 42
(read back 12 Nov, above); later imports can add watches and bare films. Historical backfill,
doubtful entries and corrections remain separate fresh dry-run/approval scopes.

**Release complete:** Mark's three review cards and Add a copy repair are live (PR 138, #353).
All seven exact-head jobs passed on PR 42631974308, main code 42635525786 and final handoff
42636433778. API/web served f633605ce0a10b72b4c393cd1bca91a3abb53443 with full readiness
at 14:58 GMT; schema 074, SELECT grants/credential exclusions and three frozen assignments
with three Craig creation audits verified. Mark's actual answers and phone acceptance stay
open; AD1 remains unstruck. Final release stamp is in PR 138.

**Earlier bounded preflight:** one approved GET at 14:07 GMT returned HTTP200/40,000 bytes,
50 unique entries, 9 recorded/41 absent, zero writes/retries/redirects/TMDB. Private diary
evidence stays ignored. Those counts are not a historical-apply approval or a promise of
the next natural run's counts. Existing natural sync lacks the preflight's hard transport caps.

Report: `docs/reviews/ad1-release-and-mark-setup-checkpoints-2026-11-09.md`.

**Cinema:** the natural 8 Nov refresh completed 08:04 UTC, partial coverage, all nine
venue observations successful, 29 metadata lookups pending. AC3's owed positive read-back
is now proved: eight confirmed future Rocky reruns across four ODEONs. AC6 evaluated an
empty 8 Nov day; at 11:55 GMT appearances/outbox/claims remain 0/0/0. The 7 Nov missed-day
marker is separate. Qualifying scheduled digests followed on 9–12 Nov (above); keep AC6
unstruck pending Craig's phone receipt/tap; no test send. Ramayana, Tabby McTat and The Devils remain for
cinema identity review. AC5's first real trip and phone observations remain separate.

**Re-pricing:** the 1 Nov AA10b campaign finished with 0 failed/0 remaining pairs. Its
8 Nov Home read-back was £14,739.54 across 1,473 physical copies: 1,309 priced,
162 checked-unpriced, 2 unchecked, 61 sales-backed. The two due pairs were later additions.
Before £16,867.11 covered 1,469 copies; the comparison includes scope and sales-evidence
changes. No extra Home press is needed. AA10c settled it on 22 Nov: the lower quartile stays (#394).

**Genuine older work:** both weekly Letterboxd syncs run (Craig's last on 8 Nov, Mark's first
on 10 Nov). The X5 backfill and its seven corrections were written on 12 Nov (#369). What
remains is 87 doubtful diary entries and 8 doubtful corrections. They are tiered in the
private `.letterboxd-export/recovery-2026-11-12/doubtful-review.csv` on the Mac, for a later
pass at Craig's word.

**Current owner queues:** one unmatched owned title (Shetland - Series 5), one visible
doubt (Titanic 1953 versus the disc page's 1997), and 419 disc-spec choices. The three
Y5 TV-copy moves were completed 17 Oct and remain correct; do not request them again.
Price charts now have 46 real cron days and three wants with two-shop/two-day history,
but Dead Man's Shoes still points to the documented wrong 1940 identity. Review that
association before treating it as the third trustworthy film or starting the chart build.

Positive cinema delivery was read back on 12 Nov
(above); no new automation was created. Current register:
`docs/reviews/outstanding-work-reconciled-2026-11-08.md`. Earlier time-qualified reports
remain unchanged.

## Next

*Rewritten 23 Dec: every approved batch is built and live.* Group AN shipped 22 Dec (#432, #433), AO
22 Dec (#435), AP 23 Dec with §5.9 met (#440–#443). The scheduled task `build-group-an` no longer
exists (read 23 Dec), so nothing will build AN twice. **Nothing is queued to build.**

**Waiting on a date or an event:**
- **The first daily Needs you push, 24 Dec 08:00 (AQ1, #444):** read back the `daily_reminder`
  rows (expected Mark and one member, `sent`), and whether Mark's phone showed it.
- **Group AS is built (#452, #464, #468); AS7's guard waits for its secret.** Read back on 27 Dec, all as expected:
  AS1's beat (`failedSteps` and `checksFailed` empty, `needsYouFailed` 0); AS2's first `sale-check`
  beat (26 Dec 03:03: 262 deals, 3 shops, 2 of them at the 5-page limit); AS3's "Dressed to Kill"
  cleared on 26 Dec, while "Candyman Blu-ray" had left the sale, so its wrong link stays on a row Deals
  no longer shows and clears if it returns; AS5's empty-diary line showing for 1 member. Still to read:
  - **AS8 (#462, #464), after the 02:00 disc specs run on 28 Dec:** *Clear and Present Danger*,
    *Contagion* and *Shutter Island* searched as 4K. **After 08:00:** `health_checks` `sets:missing` (5
    films, pushed once) unless the owner has refreshed the sets, and `copies:page-format` ok, since
    its write ran.
  - **AS4 (#460), after 28 Dec 03:00:** `sale_prices` holds about 350 rows for the night (Arrow, 101
    Films, Second Sight), `same_price_since` 28 Dec on all, and `offer` on Arrow's rows only, naming
    the multibuy its page shows. No offer on any Arrow row means its live breadcrumb differs from the
    platform's captured one; Deals then says no multibuy, and nothing else breaks.
  - **AS9 (#463), after the 08:00 job on 28 Dec:** the run's `report.joins` ("ZERO A.D." joined, and
    nothing unexpected), the two other listings `verified`, `health_checks` `review:cinema-films`, and
    Vue's run `healthy` the first morning it lists a 00:30 showing.
  - **AS11 (#461), after the 1 Jan 04:30 UTC backup** (GitHub starts it hours late): its "Keep the
    newest 8 scheduled copies and 3 by hand" step should delete exactly one copy,
    `db-backup-2026-12-11-48850675624`, and leave 5 scheduled (6 Dec's among them) and 3 by hand. A
    backup run by hand before then deletes 11 Dec's and 12 Dec's first instead.
  - **The cinema listing (#470), after the 08:00 job on 30 Dec:** "Dune: Part Three - IMAX 2D (12A) -
    Open Caption" `verified`, its time saying "Open captions". "Preview: The History of Concrete"
    played once, on 29 Dec, before any job could reach it.
  - **On no date:** AS10's first real assistant failure, its cause first on the admin's Home (#456);
    AS3's pictures and AS4's prices on the owner's phone (OWNER-ACTIONS).
- **Batch 21 (price history charts)** waits for real wants with two shops' prices; the test wants
  went on 24 Nov (#396).
- **The Pillow advisory flag in CI's audit (#431)** comes out when a fixed Pillow ships.
- **D55-04** (a very large diary's films falling due for TMDB together) waits until an import adds
  more than 1,000 films.
- **Parked by the owner:** email (33–34, Group K) and AP2 (HMV), not needed on AP's evidence.

**The owner's (`OWNER-ACTIONS.md`):** Group AS's open items, listed in the top entry of Now; 160 Disc specs discs (165
until wave 3's recount, 24 Dec); the Railway token in
the cloud environment, then the old token deleted; `cron-specs` given the API's `TMDB_READ_TOKEN`
(a hosting change). Not the owner's: AC6's digest tap on the next
digest that reaches the owner. (The first member's 3 diary cards were answered on 24 Dec.)

**The entry chunk has room again (#436):** 704,167 bytes (221,597 gzipped) after PR 214, against a
budget of 780,000 (240,000). A batch that grows it past the budget fails the build, and raising the
budget is the owner's decision.

**Group AG is done (#383): sitting 1 is done (AG1 `1e14283`, AG2 `efa5f9b`, #384, #385); sitting 2
is done: AG3 (`879860e`, #386) and AG7 (`8a4b337`, #387); sitting 3 is done: AG4 (`fec8628`, #388) and AG5 (`fd9286f`, #389); sitting 5 is done: AG11 (`25c1870`, #390), AG8 (`6b0320b`, #391), AG9 (`cbc43a4`, #392) and AG10 (`d33f70f`, #393).** **AG6 shipped 26 Nov
(`40fb147`, PR 180, #399), the last of the group.** Sitting 1's first 08:00 run read back
clean on 17 Nov (Now). The valuation job's first beat with a failure count was
read back on 1 Dec: 04:11, `failures` 0, `cadenceHours` 408, the 08:04 check ok (Now). Since read back: the TMDB refresh on its own beat (18 Nov) and the backup's beat
(22 Nov); Zavvi switched itself off on 20 Nov, so its weekly ask will not come.

**Group AH (24 Nov, #396): AH1 shipped 24 Nov (`b9b85d8`, #397), and its follow-up the same
evening (`8970c66`, #398): either person changes and removes any want.** AH3 (the identify search
shows the film a copy is already on) shipped 26 Nov (`12c6307`, #400); AH2 (the admin closes a
question, #401) shipped 27 Nov (`e6275c0`). Group AH is done. The 25 Nov 08:00 check cleared the two
duplicate-copy rows and *Bad Lieutenant*'s.

**Group AF is done (13 Nov, #372–#376).** Its phone checks passed on Craig's iPhone on 7 Dec
(`OWNER-ACTIONS.md`).

**Group AC implementation is deployed through AC6 and the separate calendar repair.**
AC3's post-8-Nov rerun classification read-back is complete. AC6's scheduled delivery is
proved (9–12 Nov); its phone receipt/tap and AC5's first real trip remain open; these do not authorise
another implementation batch. The onboarding changes (#411–#413) shipped 15 Dec (PRs 196–199).

**Remaining active work:** current catalogue/spec judgements (X5's doubtful diary entries were
settled in AI3 and AI5, 12–13 Dec), and real-device observations in
`OWNER-ACTIONS.md`. Group X's implementation, Batch 38, V9 and Z1 are already shipped/built;
the old queue forecast is superseded. AA10b's scheduled campaign/read-back are complete,
with the scope caveat in Now. AA10c shipped 22 Nov (#394): the lower quartile stays.

**Build backlog:** Batch 21 waits for real wants: the agents' test wants went on 24 Nov (#396), and
none has been added since (read 11 Dec). Sale pagination shipped as AP1 (#440, replacing 22c); email
(33–34) stays parked/deprioritised. A new build or multi-batch review needs its own scope and go.

**Four acceptance criteria an agent cannot meet.** Say so plainly in each close-out; never let
a green gate imply otherwise. 6.2 (two devices) · 5.6 (a price-drop push received) · 9.5 (a
spoken query) · 8.4's "notification to both", depending on how the match is signalled.

**Settled inputs, so no batch has to ask again:** the AI daily cap is **50 messages per person**
(`#112`'s neighbour, recorded in the ledger); photos are capped at **~300 KB** after
server-side resize and stored in Postgres, not an object store — **confirmed by the owner
2026-09-10, `#120`**; Batch 23 gathers its ten
Blu-ray.com URLs from browse pages under `#110`'s bounds and extracts no prices.

### Verify against the live system, not only the suite

Three times on 2026-09-09 a green gate coexisted with a broken feature: CI was green while
production had no TMDB token; the scraper "test" button showed results while saving nothing;
and phase 5.5 carried a criterion no correctly working system could satisfy. For each batch,
run the gate **and then exercise the real thing** — live API, real database, the browser where
it renders — and report what was observed rather than what passed.

### Four things the next agent should know

1. **Planned batches whose criteria have not yet been recovered need them written into the
   ledger before implementation.** Batch 10 removed §16. Recover them verbatim from
   `git show d94a6b8~1:MCU_Architecture_v2.1_FINAL.md`, grep for `**Phase X.Y:`, and write
   them into the batch's ledger section **before** writing code (`DECISIONS.md` #54).
2. **Adding a Python dependency means regenerating both locks.** CI installs with
   `pip install --require-hashes -r requirements-dev.lock`; `pyproject.toml` alone is not
   enough. The command is in each lock file's own header.
3. **The Postgres-backed tests cannot run on this machine** — no local server, no Docker — so
   650 of them skip locally (11 Oct) and run only in CI; run the suite with `env -u
   DATABASE_URL`. A throwaway local Postgres does work: `pgserver` 16.2 is in the API venv,
   and the wave 1 review ran the 60 assistant tests against one (its scripts are in
   `scratchpad/wave-1/r3/probes/`, gitignored). **Since 13 Nov pgserver carries `pg_trgm` and
   `unaccent` (#370)**, so a throwaway database migrates to head and the whole suite runs
   against it; a venv rebuild removes them, so run `scripts/pgserver-extensions.sh` again.
   Do **not** point them at production Neon to
   get local coverage. A test fixture bug on 2026-09-09 used an unresolvable host and was
   caught only because CI ran it against real Postgres; against Neon it would have passed and
   shipped hidden behind a green local run.
4. **Anything that lives only in a Railway variable has no test.** The TMDB token was missing
   for an unknown length of time behind a fully green gate. `AGENTS.md` already says the gate
   proves the code and not the infrastructure around it — the TMDB outage is what that
   sentence looks like in practice.


## Gotchas

0. **The collection is 1,857 items, not ~140 and not 1,866.** Measured by running the
   real parser over the real spreadsheet on 2026-09-07. The sheet has 1,867 rows = 1
   header + 1,866 data rows, but **9 of those data rows are entirely blank** (all nine
   columns `None`, at sheet-rows 1857–1863, 1865, 1866). The parser correctly drops them
   and returns 1,857 candidates → 1,847 distinct titles, 10 of them repeated.

   **1,866 was a trailing-blank-row artifact and was wrong everywhere it appeared** — the
   roadmap's mentions, this gotcha, and Batch 4's own acceptance criterion. Phase 1.5's
   acceptance ("parser produces 1,866 structured entries with no data loss") was therefore
   unsatisfiable as written and always had been; there is no data loss, the count was just
   wrong. Corrected in `MCU_Architecture_v2.1_FINAL.md` and `docs/phase-batches.md`
   (`DECISIONS.md` #29). **`docs/part-b-audit.md` and `docs/part-d-roadmap.md` still say
   1,866** — they are dated analysis records and are left as written per `DECISIONS.md` #16.

   `import_review.csv` (137 rows) is a *review-queue* artifact from the April import, not
   the collection. Anything that scales with catalogue size — location tracking, shelf QR
   codes, smart collections, saved filters, export, natural-language search — must be
   judged at 1,857.

0b. **FIXED AND VERIFIED IN BATCH 4, COMPLETED IN BATCH 6. The location data was
   extracted at import and then discarded** — the most consequential defect the 2026-09-07
   review found. **1,855 of the 1,857 items now carry a structured `section`, and all 1,857
   carry their `location` text**, in the live database. Batch 4 got 1,733 of them; Batch 6
   added the four cabinets to the vocabulary and backfilled the remaining 122
   (`DECISIONS.md` #34). Only 2 are unsectioned, and correctly so. **Batch 6 also made the
   data reachable** — until then the columns and the composite index existed and no
   endpoint queried them. Kept here as the record of what was wrong and how it was proved
   fixed.

   What was wrong, each link verified in April and re-verified 2026-09-07:
   - `MCU_Architecture_v2.1_FINAL.md` §3.4 **designs** `location`, `section` and `shelf`
     as first-class columns on `collection_items`.
   - `apps/api/src/spreadsheet/parser.py` **implements** the extraction — `parse_location()`
     yields `section` and `shelf`.
   - The legacy `0003_create_collection_items.py` and the pre-re-scaffold flat
     `models.py` **omitted all three columns**.
   - The importer therefore fell back to `notes = candidate.location_raw` — the **raw**
     string survived, the parsed structure was thrown away, and `notes` then held location
     for imported rows and real notes for hand-added ones with nothing to tell them apart.
   - `0015`'s `search_vector` never referenced `notes`, so the "put it in notes" workaround
     would not have made location searchable even if it had been deliberate.
   - §6.2 promises *"show me everything on the Front 2nd shelf"*. Not implementable as built.

   **What Batch 4 changed.** Migration `003` creates `location`, `section` and `shelf` as
   real columns with a CHECK constraint pinning `section` to the five §3.4 values, and a
   partial composite index on `(section, shelf) WHERE deleted_at IS NULL` — the index
   Batch 6's "Front 2nd shelf" query needs. The importer writes all three and leaves
   `notes` alone. `parse_location` also gained `E:\\Movies` → `Digital`: the digital
   library is only ever recorded as its filesystem path, so without it all 413 digital rows
   landed with `section IS NULL` and the vocabulary never produced the value §3.4 names.

   **Coverage after Batch 4 was 1,733 of 1,857** (Front 550, Back 575, Digital 413,
   Lounge 160, Garage 35), with 124 cabinets unsectioned. **Batch 6 settled that question
   by growing the vocabulary**: Top Big Cabinet 38, Top Small Cabinet 38, Fish Room
   Cabinet 26, Black Box 20 — 122 rows, leaving 2. `location` was never modified, so the
   backfill is derived and reversible.

1. **RESOLVED. The derived-field trigger tests now run in CI — 14 of them, zero skips.**
   Proved on run `34162647232`: `tests/test_derived_field_triggers.py ..............`
   against the Postgres 17 service, no `s` characters in that line.

   They were **re-authored, not resumed.** They could not be resumed: every one of them was
   written against the April schema — `movies.id` as an INTEGER TMDB id, a scalar `format`
   column, scalar `hdr_format` and `audio_formats[]` — and all three are gone under §3.4.
   All 13 original behaviours are preserved one-for-one; the 14th covers a combo pack whose
   single row holds several formats, which the old scalar column could not express.
   This was an owner decision taken at the start of Batch 4 (`DECISIONS.md` #28) precisely
   because rewriting a test to match new code is otherwise forbidden as a route to green.

1b. **RESOLVED. The matching engine used to let TMDB popularity decide which film was on
   the shelf.** Found by Batch 4's own `--dry-run`-against-`matching_eval.csv` criterion,
   which is exactly what that criterion exists for.

   The mechanism, both links verified: `engine.py` scored `original_title` as well as
   `title` and took the **max**, so a film whose *original* title matched scored
   identically to one whose displayed title did; then it sorted by
   `(confidence, popularity)`, so ties were broken by a ranking that is not stable over
   time and now favours 2025/2026 releases.

   Measured over all 1,857 titles before the fix: **687 matched rows (39.9%) had ≥2
   candidates tied at the top confidence, 652 of them with no year in the source title —
   35.1% of the collection.** `Frankenstein` → 2025 rather than the 1931 Karloff,
   `Lolita` → 1997 rather than Kubrick's 1962, `Amistad` → `Friendship (2023)`.

   **The fix** (`DECISIONS.md` #31): `title_is_exact` promotes a displayed-title match
   over an `original_title`-only one — a tiebreak that never moves a confidence — and
   `is_ambiguous` marks a leader tied with films that are not plausibly the same one.
   Ambiguous rows are **catalogued with their location** and only their identification is
   deferred to review. After the fix: 1,093 settled, 628 ambiguous, 136 unmatched.

   **The ranking is still imperfect, but Batch 5 gave it a route out.**
   `title_similarity` floors a substring match at 0.9, and a near-miss that appends a
   numeral can beat it: "french connection" scores 0.919 against "French Connection II"
   and only 0.900 against the correct "The French Connection", because a leading article
   costs more than an appended "II". **11 of the 1,093 settled rows are in this class and
   about four look wrong:**

   | sheet row | as written | chose |
   |---|---|---|
   | 550 | French Connection | French Connection **II** (1975) |
   | 1789 | X-Men 2 | X-MEN 2 - **Wolverine's story** |
   | 1831 | 11.22.63 | 11-22-63: **The Day the Nation Cried** |
   | 1254 | Planet Earth II | Planet Earth II: **A World of Wonder** |

   **These are now corrected in the app, not in the engine.** The identify picker, opened
   from an already-identified film, replaces any of them in a click (`DECISIONS.md` #33).
   A third change to the matching ranking would have cost its own measurement pass over
   all 1,857 titles and risked regressing matches that are currently right.

2. **The new migration chain starts with an intentionally empty `001`.** It has been
   proven to apply and reverse against disposable Postgres, and CI repeats both commands.
   Batch 3 owns the auth schema and Batch 4 owns the domain schema; do not put future
   tables into the baseline.

3. **`cd` is actively dangerous here.** autoenv sources `apps/api/.env` on entry and raises an interactive allow/deny prompt. Use absolute paths.

4. **~22 of the 25 tables are speculative** — created in April for roadmap stages 4–11 that were never built. Do not assume a table's existence means its feature exists. Part D decides which survive onto the new baseline.

5. **RESOLVED IN BATCH 9 — and there were four dead steps, not three.** The wizard is
   rebuilt against a real completion column (migration `010`), and every remaining step is
   backed by something that exists.

   - `StepInstallPWA` read `window.__pwaInstallPrompt`, which nothing set and nothing
     could have — there was no manifest and no service worker for `beforeinstallprompt` to
     fire against. **Batch 8 supplied both**; `usePwaInstall` now captures the event, and
     falls back to instructions on iOS, which never fires it.
   - `StepNotifications` offered to enable push against **zero** infrastructure, and still
     does: no VAPID key, no subscription, no endpoint, no `push_subscription` column.
     **Dropped, not fixed** (`DECISIONS.md` #50) — the batch definition's claim that it
     "now has real infrastructure behind it" was wrong. **Batch 11 owns bringing it back.**
   - `StepEmailConnect` was doubly dead: Stage 10 is dropped *and* this app has no email
     addresses at all, since sign-in is a display name and a PIN.
   - **The fourth, which this gotcha never listed:** the catalogue step read
     `d?.meta?.total` — the `{data, meta, errors}` envelope `DECISIONS.md` #6 removed — so
     it rendered a loading skeleton for ever. A dead read can hide behind a plausible
     loading state indefinitely.

7. **RESOLVED IN BATCH 5. The web app now parses every API response through
   `packages/shared`.** It previously imported no shared schemas at all — expected during
   the bottom-up re-scaffold, but only true because there were no read endpoints yet.
   Batch 5 shipped the schemas with their endpoints, as `DECISIONS.md` #6 requires: 7
   `.parse()` call sites and **zero `as Promise<T>` casts** on an API response. The rule
   that made this hold is that a schema ships *with* its endpoint — one added later never
   gets added.

8. **`pnpm -r test`, not `--filter @mcu/web test`** — the filtered form never runs `packages/shared`.

9. **mypy runs `strict = true` with `warn_unused_ignores`** — prefer `model_validate()` over `**spread` with a `type: ignore`.

10. **`ruff format` (not just `ruff check`) must pass** — a Phase 3.1 commit failed CI on formatting alone.

11. **A GitHub PAT was committed in April and remains in git history** (commits `4768da8`, `0bfb672`). It is dead (401) and now redacted from the working tree, but **it has not been revoked at GitHub and history has not been rewritten.** Both are outstanding owner decisions.

12. **A Railway 502 does not mean the app is down.** The public domain must target
    Railway's injected `PORT` (8080), not the Dockerfile's `EXPOSE 8000`. Pointing it at
    8000 returned a public 502 while the container was healthy and its internal
    healthcheck returned 200 throughout. `DECISIONS.md` #20; `.railway/README.md`.

13. **Run the Railway CLI on Node 22+.** Its IaC engine uses Node's type-stripping flag,
    which Node 20 rejects, so `railway config plan` fails before touching infrastructure.
    The app's own build stays on Node 20.

14. **`mcu-app.vercel.app` is somebody else's app.** The bare name was taken, so Vercel
    assigned us `mcu-app-fawn.vercel.app`. `FRONTEND_ORIGIN` was initially set to the bare
    name, which pointed the API's CORS allowlist at a stranger's deployment while excluding
    our own front end. Corrected at close-out. **Read the alias list from
    `vercel inspect`; never assume the project name is the domain.** `DECISIONS.md` #23.

15. **There is no Docker and no system Postgres on this machine.** *(Corrected 13 Nov: the
    API venv's pgserver is a throwaway local Postgres, and with #370's extensions it runs
    every migration and the DB-backed tests; gotcha 3 says how.)* Without it, migration
    changes and the DB-backed lockout tests skip locally and only execute in CI. Both of Batch 3's CI failures were migration defects invisible to a
    green local gate. **Treat a green local run as silent about anything touching SQL.**

16. **The first real write against real data is its own test stage.** Batch 4's gate was
    green, its `--dry-run` was clean, and the live import still hit three separate
    defects: the importer could not connect to any hosted database (its tests mock the
    connection), a 300-character `character_name` overflowed `VARCHAR(255)` and rolled
    back a whole item, and an idempotency key on the item's contents collapsed two
    distinct discs into one. **No test could have caught any of them** — mocks do not
    enforce column widths or unique constraints, and a dry run never writes. Budget for a
    real write, and read the import summary's error count rather than trusting its
    success lines (`DECISIONS.md` #32).

17. **A bare digit in a location string is not a shelf.** `parse_location`'s ordinal
    regex used to match any `\d+` anywhere, so `Top small cabinet (Arrow 4 Film Noir
    Classics Vol 2)` became shelf **"4th"** for four live discs. `Back 6th Shelf (Arrow 4
    Film Noir Classics Vol 1)` was right only because `re.search` returns the leftmost
    match — a correct answer for the wrong reason, which is the harder kind to notice.
    Fixed in Batch 6: a shelf needs its ordinal suffix, or the word "shelf" after the
    digit. **The general lesson is that the box-set titles in these cells are full of
    numerals**, so any future parse of `location` must anchor on structure rather than on
    finding a digit (`DECISIONS.md` #36).

18. **CI's migration job runs against an empty schema, so it cannot prove a backfill.**
    `upgrade head` → `downgrade base` proves a data migration *applies and reverses*; it
    says nothing about whether its `WHERE` clauses select the right rows, because there are
    no rows. Batch 6's `007` was checked by running its own predicates as read-only
    `SELECT`s against live Neon first — 122 sectioned, 4 shelves cleared, 2 left — and the
    post-deploy counts matched exactly. Do that for any future migration that writes data,
    and see gotcha 16 for why.

19. **A green build, green types and green tests can all coexist with a page that lies.**
    TanStack Query **pauses** a retry when it believes the app is offline: the query sits
    at `status: 'pending'`, `fetchStatus: 'paused'`, `isError: false`, with no data, and
    stays there. The usual `isLoading → isError → items.length === 0` ladder therefore
    falls through to the **empty state** — so `/trash` rendered "Nothing has been removed."
    while its request had never come back, indefinitely and confidently.

    Found by opening the page in a browser during Batch 7, with nothing failing anywhere
    else. `listState()` in `apps/web/src/lib/query-state.ts` names the fourth state so a
    list can say "waiting for the network" instead (`DECISIONS.md` #41). **Any new list
    must use it**, and Batch 8's offline banner should build on it rather than around it.

20. **A pydantic `field_validator` does not run for a field the request omits.** Batch 7's
    create body used one on `tmdbId` to enforce "exactly one of `movieId`/`tmdbId`", which
    correctly rejected a body naming *both* and silently accepted one naming **neither** —
    a 500 where a 422 belonged. Use `model_validator(mode="after")` for any rule that spans
    fields or must hold when a field is absent.

21. **`mypy` is unpinned (`>=1.11.2`), so local and CI disagree about unused ignores.**
    A `# type: ignore[arg-type]` that this machine's mypy 2.3.1 considered *necessary* was
    reported as *unused* by CI's, and `warn_unused_ignores` made that a red gate. The fix
    is to write code that needs no ignore — narrow in a loop rather than assert in a
    comprehension. **Pinning mypy is an open suggestion, not a decision taken.**

22. **A green build, green types and green tests prove nothing about behaviour with the
    network away.** Batch 8's four defects were all found by driving the built app against
    a stub API that could be switched off, with everything else passing. The most
    important: **React Query pauses queries and mutations when it thinks you are offline**
    (`networkMode` defaults to `'online'`), which silently disables both halves of an
    offline story — the mutation never runs `mutationFn`, so an offline write queue inside
    it is unreachable, and the query never issues the fetch a service worker exists to
    answer. `apps/web/src/lib/query-client.ts` sets `'always'`, and
    `query-client.test.ts` hangs if that is reverted. **Any new QueryClient must keep it.**

23. **`fetch` resolves for a 5xx, so "the server answered" and "the write was applied" are
    different questions.** A 503 comes from a gateway, a proxy, a captive portal or a
    container that is still booting as readily as from the application. Treating one as a
    refusal discards the write; treating it as certain failure and retrying duplicates it.
    It is the *unknown* case — see `DECISIONS.md` #43 — and the same reasoning is why
    only a 401 or 403 may end a session (#48).

24. **`NOW()` in Postgres is the transaction start time.** Every row written by one
    transaction gets the same value, and two updates inside one transaction are
    indistinguishable. That is fine for "created at" and wrong for "modified at" — and
    once `updated_at` became Batch 8's concurrency token it was a guard that could not
    detect anything. Migration `009` moves `set_updated_at` to `clock_timestamp()`.
    **The test harness runs each test in one transaction**, so anything that depends on
    time advancing must use `clock_timestamp()` or it will pass for the wrong reason.

25. **A service worker cannot be registered from the tooling available here.** The
    in-app browser pane refuses with "An unknown error occurred when fetching the script"
    even though the file serves correctly, and no Chrome extension is connected.
    Everything else about the PWA is verifiable — the manifest, the icons, the generated
    worker's contents, the queue end to end — but **"it caches the collection offline" and
    "it installs to a home screen" can only be confirmed on a real device.**

26. **`date.today()` reads the *server's* timezone, and this codebase is UTC everywhere
    else.** A test can therefore go red from the clock alone, with nothing changed: the
    watch-log default was computed in UTC and validated against local today, which agree on
    Railway and disagree on a British machine for the hour after midnight. Green in CI all
    day, red at 00:07 BST.

    Use `src/clock.py` — `utcnow()`, `utc_today()`, `latest_plausible_today()` — never
    `date.today()`. And for a date a *person* supplied, "in the future" means "not today
    anywhere on Earth" (UTC+14), not "later than today here": a guard on UTC today refuses
    someone in London logging tonight's film at 00:30 (`DECISIONS.md` #53).

27. **`set -a; . apps/api/.env.local` silently drops `DATABASE_URL`, and pytest then reports
    green while skipping 246 tests.** The Neon URL ends
    `?sslmode=require&channel_binding=require` — **unquoted**, so bash reads the `&` as job
    control: the assignment is backgrounded (no effect on the shell) and
    `channel_binding=require` runs as its own command. `DATABASE_URL` ends up unset, the
    database-backed tests skip rather than fail, and the run exits **0**.

    Hit during Batch 27's close-out: `301 passed, 246 skipped` looked green next to the real
    `547 passed`. Always read the count, not the colour. Export it by hand instead:

    ```
    export DATABASE_URL="$(grep '^DATABASE_URL=' apps/api/.env.local | sed 's/^DATABASE_URL=//')"
    ```

28. **`cryptography` runs at a different version here than in CI, and it is the security
    floor that forces it.** The lock pins **50.0.1**; this machine has **48.0.1** and
    cannot install the pinned one. cryptography 49+ ships no `macosx-10.15-x86_64` wheel,
    so pip falls back to a Rust source build that fails here, while CI's and Railway's
    manylinux wheels install without comment.

    The obvious fix — pin below 49 — was tried and **reverted**: 48.0.1 carries
    PYSEC-2026-3552, -3553 and -3554, and CI's dependency-audit job refused it, correctly.
    A vulnerable crypto library in production is not worth a tidy local install
    (`DECISIONS.md` #115).

    **So CI is the authority for anything touching `cryptography`**, which today means
    Web Push. A local `pytest` run exercises the same tests against a different version of
    the library, and a green local run is therefore weaker evidence than usual — the same
    caveat gotcha 15 puts on anything touching SQL. Lift this when the developer machine's
    platform tag moves past `macosx-10.15-x86_64`.

29. **Prepending Node 22 to `PATH` makes the Railway CLI vanish** (history since #466: the CLI
    is Homebrew's now, and `.railway/README.md` has the route). The error blames
    the wrong thing: `bash: railway: command not found`, which reads as "not installed".

    Two facts collide. The IaC engine needs **Node 22+** (gotcha in `.railway/README.md`),
    but the CLI is installed under **Node 20's** nvm bin — `nvm alias default` is 20 — and
    is an `#!/usr/bin/env node` script. So `PATH="…/v22.23.2/bin:$PATH" railway …` fixes
    the runtime and removes the binary, because `railway` was never in Node 22's bin.

    It is easy to miss from an agent session, where the shell is initialised from the
    user's profile and already has Node 20's bin on `PATH` — the bare `railway` form
    resolves there and fails only in the owner's terminal. **`.railway/README.md` carried
    the broken form** until 2026-09-10.

    Both halves, and it works from a shell with no nvm loaded:

    ```
    PATH="$HOME/.nvm/versions/node/v24.21.0/bin:$PATH" \
      "$HOME/.nvm/versions/node/v20.20.2/bin/railway" config plan
    ```

    **22 Nov:** Node 22.23.2 is gone from the Mac and 24.21.0 is there instead. A `PATH` entry
    naming a removed version is skipped silently, so Node 20 runs the engine and `plan` fails
    with `node: bad option: --experimental-strip-types`. Launch it directly, too, never through
    `env`: the IaC library asks whatever the shell's `$_` names for its version
    (`.railway/README.md`).

    **27 Dec, on the new Mac (#465):** the CLI is Homebrew's own binary, outside nvm, so the
    command above no longer applies. Use `NODE_VERSION=24 "$HOME/.nvm/nvm-exec" railway config plan`.

    The general rule this is an instance of: **a command that only works because of the
    ambient shell is not a command worth writing into a doc.** Test it under
    `env -i HOME="$HOME" PATH=/usr/bin:/bin bash -lc '…'` before handing it to anyone.

30. **The first version's data is no longer in the old Supabase project.** That project's
   `public` schema held it: 27 tables at Alembic `0017`, last written 27 Apr 2026, with rows
   only in `movies` (1,697), `collection_items` (1,830) and `movie_credits` (69,421). On
   2026-09-24 it was archived to
   `~/garmin-coach-snapshots/2026-09-24-mcu-v1-public-schema/` on Craig's Mac, as a
   gzipped `pg_dump` with a README giving the row counts, checksum and restore steps. It
   was then dropped to free space for Garmin Coach (garmin-coach `DECISIONS.md` #349).
   Nothing live used it, because this app has run on Neon since #17. **Restore it only into
   an empty database or a scratch schema**, because its table names are the same as this
   app's.
31. **A recorded payload can carry a real expiry, and a route that reads the wall clock turns
   it into a time bomb.** The eBay listing behind the alert tests ended at 09:06 UTC on 3 Oct
   and failed two tests on every branch (#242). A test that sends a capture through a route
   pins that route's clock to the capture's time; a service call takes `now=` explicitly. When
   a test fails on a branch that did not touch its area, check whether `main` fails the same
   way before blaming the branch.
32. **An E2E job stuck on "Install the browsers" is waiting on Ubuntu's mirror, not the suite.**
   The browsers come from the cache, but `playwright install --with-deps` fetches 181 system
   packages (114 MB) from the runner's apt mirror on every run, normally in under a minute. On 23
   Oct the mirror was slow, and the job's limit went from 40 to 90 minutes. On 11 Nov, from about
   15:00 to 16:55 UTC, the runners could not resolve `azure.archive.ubuntu.com`, and four attempts
   ran an hour each without reaching a case. Read the step's log: a run of `Ign:` lines 20 s apart,
   or `Temporary failure resolving`, means no test has run. Re-run once the mirror answers; that is
   not fishing for green.
33. **A watch's `updated_at` never changes after it is written.** `watch_log` has no
   `set_updated_at` trigger and the model no `onupdate`, so a correction that moves a watch to
   another film leaves the stamp alone (found 12 Dec, reading AI5 back). Nothing reads it today.
   To find watches a write moved, join the write's `admin_actions` rows (`changes->'moved'`), not
   the stamp.
34. **A parallel session can switch the shared checkout's branch, and uncommitted work goes with
   it.** On 13 Dec another session switched the main checkout to its own branch mid-batch, and
   this batch's uncommitted edits went along. While another session is live, run a batch in its
   own worktree: `git worktree add .claude/worktrees/<name> -b <branch> origin/main`, then
   `pnpm install` there, and run the API's tools from the main checkout's venv with
   `PYTHONPATH=<worktree>/apps/api`; without it, `src` resolves to the main checkout's code.

35. **An end-to-end case that fails between its save and listing the row for clean-up leaves a
   film behind, and a later case then fails for it.** On 13 Dec AE1 failed just after its POST,
   so `import-search`'s exact "73 films" read 74 in the same run. When `import-search` fails on
   its count, look for an earlier failure first. A case lists what it made before asserting.
36. **A cinema refresh by hand is the 08:00 job's cinema part alone.** Run `refresh_due`, then
   `run_cinema_check` and commit, inside the live API container over `railway ssh` (13 Dec). Not
   `run_reminders`, which also sends the reminders and the digest, and not `refresh_cinemas
   --write`, which refuses unless every cinema reads. The run is recorded as `cron`, the refresh's
   own trigger. The digest is decided once per London day, so a run after the morning's leaves it
   alone. A new alert's push is queued, not sent, until the next delivery (the IMAX's of 19:59
   on 13 Dec went at 03:00). Nothing withdraws a queued push whose alert has since cleared.
37. **Two sessions' full test runs at once are too much for the Mac.** On 20 Dec the web and API
   suites of two sessions took the load past 200 on four cores, and the Mac was forced off at 12:40
   (its log gives shutdown cause 3). A restart empties `/private/tmp`, the sessions' scratch folders
   included, and stops any throwaway Postgres. Read `uptime` first, run three heavy things at once
   at most, and keep scripts you will need again in the checkout's own ignored `scratchpad/`.
38. **Never push `main` as a Railway job comes due.** Every push to `main` (a merge or a docs
   commit) redeploys every Railway job, and a job whose redeploy is under way at its time is
   skipped with no log line: AS3's merge at 07:57 and docs push at 07:59 on 25 Dec meant the 08:00
   job never ran. **Keep pushes ten minutes clear each side of a job's time:** 01:50–02:10, 02:50–03:10
   and 07:50–08:10 GMT, :10–:30 past each even hour (cron-ebay, which carries the 08:00 job's watcher),
   and 03:50–04:10 on the 1st, 2nd, 15th and 16th. Railway starts a job up to five minutes late, so
   the two minutes first allowed after it (#459) ended before half the starts (#464).
   **`scripts/push-window.sh` checks this:** join it to the push
   (`scripts/push-window.sh && git push origin main`); it refuses inside a window and names the next
   clear minute (`phase-closeout.md`).

39. **WebKit draws a failed picture square until its placeholder loads,** whatever `aspect-[2/3]` asks
   for, so what sits below jumps for that instant and a tap released then is lost (it also failed
   `movie-night.spec.ts:235` in CI now and then). The shared `Poster` holds its own box since #467,
   so its callers need no wrapper: style it through `className`. A plain `<img>` sized by its ratio
   still does it, and one is left: a shop's own picture on Deals, where nothing below it moved when
   measured. Chromium never shows it: prove it in WebKit.

## Log

- **29 Dec — Two cinema labels no longer hide a film (#470, PR 245): "Preview:" before a title and "Open Caption(s|ed)" after one are read as labels, only when set off by a colon, a dash or brackets, and the time itself says "Open captions". Of all 383 live titles the two known ones change and nothing else. No live write; the 08:00 job of 30 Dec applies it.**
- **29 Dec — main's browser job is steady again (#471, PR 246): red on #469's merge, in WebKit only. The Deals case scrolls as a reader does after Back; the dictation case no longer needs CI's machine to have a speech engine; the harness no longer waits for a page already left. No app code changed.**
- **29 Dec — Deals reaches every deal (#469, PR 244, `f0e2ea6`): "Show more" asks for a list 60 longer each time, inside any filter, until none are left; the API's cap of 200 is gone and its order is total; filters and length live in the address, so Back from a film keeps them and your place, and a replaced address keeps its place on every page.**
- **29 Dec — AS7 (#468, PR 243, `92144fa`), the last of Group AS: 11 record lines name members by role, the fixtures use invented names, `AGENTS.md` no longer opens "two-person", and CI's first job looks for members' names in what a change adds. It checks nothing until the owner adds the `MEMBER_NAMES` secret, and says so.**
- **28 Dec — Every poster keeps its size when its picture fails (#467, PR 242): the shared `Poster` holds its own 2:3 box, so nothing under one moves in WebKit (up to 56 px before for one failure, on the match card). Compared before and after in WebKit at each of its 38 uses, three of them plain pictures until now (Releases, recommendations, a set's films). Home's own wrapper from PR 241 is gone; its browser case stays, with a new one on the match card.**
- **28 Dec — "Deal another" on Home stays put when the featured film's picture fails (PR 241, `42597d5`): the link round the poster holds its box, with a WebKit case that is red without it (gotcha 39).**
- **28 Dec — Group AS read back, read-only: the 3 copies found as 4K (02:02), 333 prices from 3 shops (03:01), the 3 cinema listings on their film and Home's two rows raised (08:02). The admin settled the waiting cinema films by tap, so AS9's live write is not needed. Two single showings still find no film ("- Open Caption", "Preview:").**
- **28 Dec — Node 24 (#466): `.nvmrc`, CI's three Node jobs and `package.json` (`24.x`) moved from 20, so CI tests the line that builds the web and Vercel's build comes down from 26. The bundle is byte-for-byte the same size. Cloud sessions stay on 22 with a pnpm warning (`OWNER-ACTIONS.md`). PR 240, `258509c`; production on it and Vercel's build log showing 24, both read 28 Dec.**
- **28 Dec — Node commands follow `.nvmrc` (#465, PR 238, `52279ba`): it says `20`, and the docs run `scripts/with-node.sh` in place of an installed version's folder; the Railway plan asks nvm for Node 24 and finds Homebrew's CLI. `AGENTS.md` names the live-write wrapper (#461, #464). Seen on the way: Vercel builds the web on Node 26, not the 20 that CI tests.**
- **28 Dec — Two flaky tests fixed, tests only (PR 239, `34b9459`): a test id under a unique index comes from a counter, not a random draw (14 files), and AS10's browser cases wait for the chat's usage row, which is saved after the reply ends.**
- **28 Dec — The canary names only the secret that is missing, and where it comes from (PR 237, `72c7117`): `ANTHROPIC_API_KEY` from `railway run --service api`, `NEON_READONLY_URL` from the Mac's secrets folder. `review-wave.md` has the whole Mac command, unproven past the first model call, and says seven asks.**
- **27 Dec — The job windows are now a check: `scripts/push-window.sh` runs joined to every push to `main` (`phase-closeout.md`), refuses one within ten minutes of a job's time, names the next clear minute, and a test fails if a `cronSchedule` is missing from it (gotcha 38). PR 236, `5090379`: CI's seven jobs green on the pull request and on `main`, production on that commit and ready.**
- **27 Dec — Group AS finished (#464): ten of eleven batches live, AS7 waiting for its secret. AS8's first two live writes ran at the owner's word through the new wrapper, its first real use: 31 box-set labels (21:08 GMT) and 3 copies' disc pages (9 rows, 21:09), read back. `live-write.md` now says a step runs by its module's name, and how to check Railway's server key from a new Mac.**
- **27 Dec — AS9 live (#463, PR 235, `5d24d7b`): three title rules, a listing joins the one film another cinema shows under its name, Vue's showings after midnight kept under their real date, and cinema films waiting over a week are one row on the admin's Home. One live write prepared, not applied.**
- **27 Dec — AS8 live (#462, PR 234, `87e0bc6`): TMDB's shorts list only nominates and a film's own length decides, every owned film left out of a set has its reason, the refresh and the daily check name one with none; a format change forgets the disc page and queues the copy again; discs that disagree in a box show no label; the specs queue on the shared title fold with a guard. Three live writes prepared, none applied.**
- **27 Dec — AS11 live (#461, PR 233, `0e56347`): a hand-run live write goes through one wrapper (read-only dry run, hash, a backup under 24 h or a snapshot, one checked transaction, one `live_writes` audit row, `--put-back`), with a CI guard and `live-write.md`; backups kept by kind, 8 scheduled and 3 by hand, about six weeks back; Privacy says so.**
- **27 Dec — AS4 live (#460, PR 232, `5e68831`): a shop's percentage, strike, order and filter only against a higher price the app saw at that address within 28 days; "RRP £x", "the shop says was £x", "At this price since", the multibuy named; `sale_prices` (migration 094) written nightly, kept 28 days, empty until 28 Dec 03:00.**
- **25 Dec — Group AS run paused after AS6 for a move to a new machine: 6 of 10 live, AS7 skipped for its missing secret, AS4 → AS11 → AS8 → AS9 next. AS5's canary ran at 12:41, 7 of 7 for $0.0982 (#459). A push as the 08:00 job came due made Railway skip it: gotcha 38.**
- **25 Dec — AS6 live (#458, PR 231, `71e33cd`): Remove and erase on the People screen, a dry run per table then one audited transaction at its counts (never run on live data); paused and removed people leave Home and Recent activity; a members' Privacy section linked from setup and You; the hand-fetch runbook keeps the applied plan and deletes the intermediates (18 working copies wait for the owner).**
- **25 Dec — AS5 live (#457, PR 230, `47e55ec`): setup, Letterboxd, Watch history and Privacy say everyone sees a diary; the highlights read sends no ratings; a member's page and Recent activity worded by access; a role-aware prompt with the allowance as assistant calls; an empty diary kept on the person (migration 093); the phone notice names the morning reminder; the canary did not start (`railway run` passed no secrets, $0).**
- **25 Dec — AS10 live (#456, PR 229, `80708c0`): a reply dropped midway is a recorded connection failure the daily check sees; the error's type before its status (a mid-reply overload says "try again in a minute"); spend limits, the tier cap and billing named, the admin's row leading with the cause.**
- **25 Dec — AS3 live (#455, PR 228, `d5f05d9`): a shop deal draws its stored picture, titles wrap to two lines; the eBay subtitle rule reads past "3D"; equal yearless namesakes stay unmatched and a deal's link is each night's match (2 clear at the next sight); the estimate is dated; an empty Wanted is said on Deals, Wanted and the sale push; the phone-width close-out screenshot (`phoneShots()`, `batch-verify.md`).**
- **25 Dec — AS2 live (#454, PR 227, `112870d`): the sale check beats its own heartbeat after it runs, the ninth scheduled thing; a daily row per sale shop (kept last week, none two nights); the freshness check's shop half compares against the last sale run; "Stopped at the 5-page limit" said, the limit unchanged (#438).**
- **25 Dec — AS1 live (#453, PR 226, `eff7af2`): each person in the daily push and each daily check guarded; the push and the check named guarded steps on the beat (#384 amended); the eBay job pushes the admin once when the 08:00 job is past 26 hours quiet; the admin's own rows say "you".**
- **24 Dec — The owner answered wave 3 (#452): all nine choices as recommended; PR 225 merged (`06a8849`); Group AS approved, sitting 1 (AS1 → AS2 → AS7) next at the owner's timing.**
- **24 Dec — Wave 3, the full review (Batches 56–62, #451): 36 findings, none High or Med-High; Group AS drafted, not approved; the Disc specs queue is 160, not 165; OWNER-ACTIONS §1e re-opened (sale pictures stored, never drawn); the first member's onboarding closed by evidence.**
- **24 Dec — completion sets refreshed at the owner's word (#450): Oldman in, Rains out, 18 sets changed, 0 owned lost, sizes as the dry run.**
- **24 Dec — AR2 live (#450, PR 224, `871ea93`): actor sets leave out appearances as themselves or in archive footage; the refresh that applies it (233 members, 18 sets, 0 owned) waits for the owner.**
- **24 Dec — AR1 live (#449, PR 223, `5d5e936`): the next cinema trip leaves Home's top slot except the day before and the day; trips move to Movie night's At the cinema; Closest to complete leads with the film that finishes a set.**
- **24 Dec — Group AR drafted (#448), not started: Home puts the collection first (AR1, web only) and actor sets leave out appearances as themselves (AR2; read-only dry run: 233 missing films, 18 sets, 0 owned).**
- **24 Dec — AQ4 live (#447, PR 222, `66f67c4`): every finished question folds into "Questions done". The first daily push read back: Mark and one member, sent 08:03, one device each.**
- **23 Dec — AQ3 live (#446, PR 220, `335dd05`): another person's phone not getting notifications is their Needs you row, off Craig's Home. PR 221 fixed AQ1's flaky overdue-push test first (it read either of Sam's two pushes; failed twice on PR 220's push run).**
- **23 Dec — AQ2 live (#445, PR 219, `3598344`): Home's Needs you shows only the reader's own items; everyone's are on the Needs you page as "Yours" and "Waiting on others". Supersedes AE8 for Home; 7 Home tests and 3 browser specs changed with it. The owner confirmed AQ1's open-only question rule ("keep it as it is").**
- **23 Dec — AQ1 live (#444, PR 218, `1c122a3`): one morning push per person summing up their own Needs you, a "Daily reminder" switch on by default, migration 092. Main's previous run had hung in e2e until the 90-minute timeout on a docs-only commit; re-run green before the merge. First send 24 Dec 08:00, unverified on a phone.**
- **23 Dec — STATUS's Next rewritten (nothing queued to build; `build-group-an` confirmed gone) and the Disc specs count in OWNER-ACTIONS corrected to 165.**
- **23 Dec — 101 Films' pictures, (BLU)/(Dual Format) titles and its five-card last page fixed (#443, PR 217, `a885168`). Live re-run: 256 deals from 3 shops, every one with a picture; §5.9 met, OWNER-ACTIONS §1e ticked.**
- **23 Dec — First real sale check after AP1 at the owner's word (#442): 246 deals from 3 shops, 15 owned skipped, 11 owned 4K upgrades kept. §5.9's counts met; 101 Films' 140 deals have no picture (image reader misses its lazy-loaded images).**
- **23 Dec — Sale-page settings saved to Arrow, 101 Films and Second Sight at the owner's word (#441), in the live container; dry run changed exactly those 3, read back with 3 audit rows. §5.9 waits on the first run.**
- **23 Dec — AP1 live (#440, PR 216, `4b8d7d2`): sale pages read to 5 pages a listing, Arrow's multibuy listings and 101 Films' corrected selector, a flat-price case for the guards, the short-title matcher fix, the check nightly in the daily scrape job. Production rehearsal, nothing saved: 247 deals from 3 shops, 14 owned. Saving the shop settings waits for the owner.**
- **23 Dec — Disc specs settled by rule at the owner's word (#439, PR 215, `78df8b3`): 33 pages accepted as the matcher's own and 1 import skipped, in the live container over `railway ssh` after a backup; plan hash matched; read back 165 left for the owner.**
- **22 Dec — Group AP drafted, not approved (#438): a fuller sale-pages check. Read-only evidence: 101 Films 141 deals over 4 pages (the check keeps none), Arrow 52 from 3 pages of each of two new offer listings (its stored address 404s), Second Sight 1, Powerhouse 0 (an ended sale), HMV 327 listed with no reader. Recommends keeping ≥ 20 from ≥ 3 shops; replaces parked 22c.**
- **22 Dec — Disc specs rules dry run (#437), read-only: 34 of 199 settle by rule (exact title 7, one release listed twice 3, alternative titles counted as plain 23, an import skipped 1); 165 left for the owner. Two rules dropped for picking wrong cuts or films. Write waits for the owner's word at exactly these counts, plan hash `08b14704f884`.**
- **22 Dec — the owner: email import (Group K, batches 33–34) stays parked; the four optional tweaks (API keep-alive 75 s, no percentage on New-ask deals, 18:00 summary all year, Vercel preview env) are not wanted, since none offers a benefit.**
- **22 Dec — the pages' calls and schemas left the web's entry chunk (`028683f`, PR 214, #436): 779,681 → 704,167 bytes, budget unchanged; Administration is a lazy page; `entry-imports.test.ts` guards the split.**
- **22 Dec — Zavvi removed at the owner's word (www.zavvi.com no longer resolves): the app's own remove-shop route, run as Craig inside the live API container over `railway ssh`; soft delete with one `admin_actions` row, read back with 9 shops left.**
- **22 Dec — owner actions walked through with the owner, one at a time: Mark's member-access talk done; the first member's phone checks dropped (3 diary cards stay theirs); both "tell Mark" items and the Letterboxd backup dropped; Zavvi to be removed (www.zavvi.com no longer resolves); pushes reach Craig's phone, so AC6's digest arrives, and its tap is checked on the next one (none since 16 Dec: no new films for him); a disc-specs rules dry run and a fuller sale-pages batch draft asked for. Mark's Titanic card had already left Needs you (its disc kept, Nov).**
- **22 Dec — records: Group W's three batch rows (W1–W3) struck in the batch plan; they shipped 5 Oct (PRs 38, 39, 42) but were never crossed out.**
- **22 Dec — AO1 shipped (`b1c1c5c`, PR 213, #435): a night with picks that nobody settles closes at six the morning after and asks which film was watched; migration 091 (one additive column); Group AO done.**
- **22 Dec — Group AO drafted (#434): a night with picks that nobody settles closes by itself, and the morning after asks what was watched; waiting for the owner's go and three choices.**
- **22 Dec — records: Group V's five batch rows (V1, V3–V6) struck in the batch plan; they shipped 30 Sep–1 Oct (PRs 6–14) but were never crossed out.**
- **22 Dec — AN2 shipped (`3d684f3`, PR 212, #433): a cinema trip asks "Did you watch it?" the morning after; Group AN done, ahead of the 25 Dec schedule. Its first CI run caught a test comment one character over the line limit.**
- **22 Dec — AN1 shipped (`be12ff0`, PR 210, #432): a cinema trip says who has booked tickets, ahead of the 25 Dec schedule. Its first CI runs caught a type error in the new browser case and the morning-of reminder case still expecting the old words.**
- **22 Dec — fix (#431): CI's dependency audit ignores GHSA-rr9w-vmjp-9cg9 (Pillow ImageMath, unused here, no fix yet) on the owner's word; remove it when a fixed Pillow ships.**
- **21 Dec, 14:16 GMT — Group AN drafted (#430): tickets booked on a cinema trip, and "Did you watch it?" after one; to be built from 02:10 on 25 Dec, when the weekly Claude limit resets.**
- **20 Dec, 15:26 GMT — fix shipped (`973b3a9`, PR 209, #429): somebody who turns notifications on is believed at once, a push that was never tried does not count against a phone, and nobody is promised word of a match their phone will not bring.** Found on the last walk of Group AL; older than it, and made likelier by AL4.
- **20 Dec, 12:33 GMT — read-only collection values shipped (`acfff3f`, PR 204, #428).**
  Members can see three stored collection figures. The first CI run caught an entry bundle
  63 bytes above budget. Loading the summary with Home put it back under.
- **20 Dec, 11:57 GMT — AL5 shipped (`b99f97d`, PR 208, #427): what's coming up leads the tab, a film's page starts a night, "Did you watch it?" the morning after, and planned nights reminded about, moved and called off. Group AL is done.**
- **20 Dec, 10:47 GMT — AL4 shipped (`f780778`, PR 207, #426): a match needs everyone who is in, not everyone asked; can't make it, I'm done, the closest films, and the film settled on.** Its first CI run failed on a real defect: a sheet lost the focus, and what was being typed, whenever the page behind it was drawn again. Fixed for every sheet in the app.
- **20 Dec, 01:16 GMT — AL3 shipped (`9aba7fb`, PR 206, #425): told, held or not told, on nights and trips; a night waits on Home for whoever was asked; a link to a night that is over says so.**
- **19 Dec, 20:26 GMT — AL2 shipped (`91b3a3c`, PR 205, #424): a movie night opens on its films, one way to add one, an idea is a pick, and a match comes first.** Its first CI run stopped at the browser suite's own type check, which the local checks had left out (now in `batch-verify.md`).
- **19 Dec, 14:51 GMT — AL1 shipped (`4eb8f8b`, PR 203, #423): one picker for a trip's time, and the guest asked first.**
- **19 Dec, 11:50 GMT — the movie night flow reviewed for both people; its fixes drafted as Group AL at the owner's go, with three rules changed (#422).**
- **19 Dec — the second member completed onboarding.** Read-only verification found all 42
  Letterboxd viewings in MCU after the approved import, with 5 films added. The owner confirmed
  the phone checks.
- **16 Dec — a new person's Letterboxd history fetched by hand, the owner's choice (#421); the runbook written; D55-03's export upload no longer needed.**
- **15 Dec, 21:51 GMT — AK2 shipped (`414e50b`, PR 202, #420): a member's screens worded by access, with a guard on the member walk; Group AK done.**
- **15 Dec, 21:04 GMT — AK1 shipped (`9ca136b`, PR 201, #419): the assistant's key and model checked every morning; the model stays Sonnet 5; the canary passed 5 of 5 ($0.0812).**
- **15 Dec, 18:24 GMT — the delta review merged (PR 200); the owner's four answers drafted as Group AK (#418).**
- **15 Dec, 17:00 GMT — the monthly delta review (D55-01 to D55-04); its PR waits for the owner's word.**
- **15 Dec, 10:14 GMT — AJ4 shipped (`0fccf24`, PR 199, #417); Group AJ done.** The wizard's
  skippable Letterboxd step; the export read in memory, planned in the background and imported
  at a tap (plain lines written, doubtful ones to Needs you); one key shared with the feed, so
  nothing is written twice; no title in any log (`httpx` held at WARNING). Live read-back clean.
- **15 Dec, 08:16 GMT — AJ3 shipped (`abe3b5e`, PR 198, #416).** The People screen and one-time setup links (SHA-256 only, 48 hours, used once, one live per person, in the URL's fragment), pause and reset that sign a person out at their next request, names unique through `title_key.fold`, and the restore runbook's PINs by link. The contract test made the API state two bounds it had left unsaid. Live read-back clean.
- **15 Dec, 04:44 GMT — AJ2 shipped (`0ffdb71`, PR 197, #415).** No money for a member (11 reads
  full access, 9 fields emptied from a member's JSON, a sentinel walk over all 63 member reads),
  each push to the people it concerns, settings by what a person can be sent, Send tonight by
  ticks, and words for any number with a guard on both sides. A last sweep found two two-person
  phrases; fixed and guarded. Live read-back clean.
- **15 Dec, 03:12 GMT — AJ1 shipped (`75b6f3c`, PR 196, #414).** The member role, a named gate on
  every write, Mark's jobs by `keeps_shelves`, and the web hiding what a member cannot change. A
  third seeded person showed movie night's Start moving as the people loaded; fixed. Live
  read-back clean.
- **14 Dec, 21:51 GMT — AJ4 without any-film logging, at the owner's word (#413).** "We don't
  even need to let people who don't have letterboxd log films in the app." Out: Log a watch on an
  outside film's page, and the assistant's wider `log_watch`. Kept: the wizard's Letterboxd step
  and the export import. A read-only count found all 2,397 watches in the app came from
  Letterboxd (Craig 1,192, Mark 1,205); none was logged in the app. AJ4 back to about 1 day, the
  run to about 10–16 hours. Docs only, so no gate run.
- **14 Dec, 17:55 GMT — AJ4 in, at the owner's word (#412).** "Not everyone will have letterboxd
  but those that do we should go with it." A read of the code found that a person without
  Letterboxd can log a watch only of a film the catalogue holds, so AJ4 also gives an outside
  film's page Log a watch, and the assistant's `log_watch` the same reach; the setup wizard gains
  a skippable Letterboxd step. AJ4 grows to about 1½ days, the run to about 11–17 hours, and the
  first person is added after AJ4. Docs only, so no gate run.
- **14 Dec, 13:50 GMT — Group AJ drafted: adding people (#411).** A read-only look at the code:
  no way to add a person in the app (migration 002 and `set_pin` only); 67 of 121 write calls
  open to any signed-in person; Mark's jobs on Mark's id (#306); six kinds of push to everyone but
  the person who acted; assistant limits anyone can raise to $10 a day. The owner answered three
  choices: one collection; a member role that starts and joins nights and trips; setup links in
  the app. Written: Group AJ in `docs/phase-batches.md`, #411, `OWNER-ACTIONS.md`, and a phone
  copy, `docs/reviews/group-aj-plan-2026-12-14.md`. No code, so no gate run.
- **14 Dec, 12:15 GMT — the cinema refresh run by hand, at the owner's word ("Yes, run it
  now").** The 08:00 job's cinema part alone, inside the live API container over `railway ssh`,
  with #410 deployed (`e40bcf9`), 12:09:10–12:10:17 GMT: run `healthy`, ten cinemas, 2,530 rows,
  48 site and 3 metadata requests, no cinema failed. The IMAX added 23 showings on 9 days, 14–22
  Dec, each with its Ticket Tailor link: the Dune: Part Two reissue at 18:45 that night, Dune: Part
  Three's previews at 19:00 and 22:45 on 15 Dec (its own listing, its film unverified), and Dune:
  Part Three's 20 showings 16–22 Dec. The cinema check found no problems: the IMAX's alert, open
  since 19:59 on 13 Dec, cleared; no new alert and no push queued.
- **14 Dec, 10:43 GMT — the IMAX read through its box office (PR 195, `471a3a1`, #410), at the
  owner's word ("Yes, fix it").** Ticket Tailor's short links (`buytickets.at/gscimax[/<id>]`) are
  read as the address they redirect to, and the box office is read every run. Local gate green (API
  3,213 passed, web and shared 1,289); PR CI run 49180386450 green with the browser suite, only its
  three allowed skips. The session stalled after CI went green at 00:12, so the merge came at 10:40,
  after the 08:00 run, which read no IMAX showings. The same run, the first scheduled since #409,
  read the five CinemaTimes cinemas' 1,678 showings, their alerts staying clear. Production on
  `471a3a1`, `db: ok`; main CI run 49267358992 still running at 10:43.
- **13 Dec, 20:10 GMT — the cinema refresh run by hand, at the owner's word ("run a refresh by
  hand tonight once it's deployed").** The 08:00 job's cinema part alone (the refresh, then the
  cinema check; no reminders, digest or delivery), inside the live API container over `railway
  ssh`, with the fix deployed, 19:57:50–19:59:06 GMT: run `healthy`, ten cinemas, 2,552 rows, 45
  site and 23 metadata requests. The five CinemaTimes cinemas read 1,779 showings, 1,561 still to
  start, all with a ticket link, and their five alerts cleared. The day's digest was decided at
  08:00, so the run left it alone. The check opened one new alert: the IMAX read no showings
  ("Event structured dates unavailable"), and its push waits for Craig's next delivery. Read back
  through the read-only role (Gotcha 36).
- **13 Dec, 19:58 GMT — the duplicate prompt asks, and Add saves (PR 193, `c7930e6eeae3c1047262a0c29e9c2374e6658332`,
  #408).** Local, against throwaway Postgres: API 3,203 passed, 9 skipped; web 1,072, shared
  217; e2e Firefox 130 passed, 1 skipped (dictation); Chromium 130 passed and 1 box-sets flake
  (its link not shown 10 s after Create; 3 of 3 fresh runs of the spec pass). The first e2e run
  failed on the new AE1 assertion (the API files a typed location under its section), which
  also left a film behind for the import case (Gotcha 35); fixed in `ce5d0e3`. Five of the new
  tests fail with the old save-on-answer put back. CI's seven jobs on the PR green, e2e Chromium 131,
  Firefox 130 + 1 skipped, WebKit 129 + 2 skipped (the README's three reasons), jobs 11
  passed; main moved (PR 194, #409) and was merged in, no force-push. **This session was the
  one that switched the shared checkout mid-way through #409 (Gotcha 34).** OWNER-ACTIONS: the
  Disc specs tap, the 3 diary answers and the Add a disc try ticked.
- **13 Dec, 16:40 GMT — the four ODEONs and the Omniplex read again (PR 194,
  `2152854946fe79e19e68e4e2c8d53ea473dd154e`, #409).** Local: the full gate against a throwaway
  Postgres (API 3,203 passed, 9 skipped, the collection-refresh cases that need a disposable
  database; web 1,068, shared 217). CI's seven jobs on the PR, e2e in three browsers with the
  three known skips; production API, web and `cron-reminders` on the merge. A dry run of the
  parser on the five live pages (5 of 5, 1,779 showings, no errors). Mid-batch a parallel session
  switched the shared checkout to its own branch, carrying this batch's edits; the batch moved to
  a worktree (Gotcha 34).
- **13 Dec, 13:10 GMT — docs: "settle by rule before asking" is now in `AGENTS.md` (#407).** The
  12 Dec lesson had lived only in one agent's private memory. A re-check of the 11–12 Dec work
  found nothing left: main, CI and production on `bd7c4be`; Craig's 3 diary questions open and
  333 disc specs waiting, both the owner's; three local throwaway test databases stopped.
- **12 Dec, 12:31 GMT — AI5 shipped (`579cea3`, PR 192, #407); 79 diary questions settled by rule,
  at the owner's word ("Go for 1–3"):** CI green (e2e in three browsers, the three known skips).
  Backup run 48973685593, drill passed (084, 70 tables, 174,348 rows). Plan, read-only: Craig 69
  and Mark 10 settled, Craig 3 asked again, none left; hash `f257840d…`. Apply 12:29:46–12:30:50,
  one transaction, no push. Read back: Craig 66 + 3 and Mark 9 + 1 answered at revision 2; Craig's
  3 open at revision 2, series first; 75 new watches, all with viewing ids; 4 moved watches on
  their new films, found through their audit rows (gotcha 33); 82 audit rows, all to the owner.
- **12 Dec, 10:59 GMT — 82 diary questions live, at the owner's word ("Go", #406):** backup run
  48965859614, drill passed (084, 70 tables, 174,184 rows). Re-plan, read-only: Craig 72, Mark 10;
  hash `6bf8f11f…` (00:20's `06ff57d1…`; one TMDB co-director label differed). Apply: 82 asked,
  0 already, no push. Read back: Craig 69 + 3, Mark 9 + 1, none answered, 82 audit rows.
- **12 Dec, 06:02 GMT — AI4 shipped (`59824aa`, PR 191, #406):** Add a disc on one screen, the
  format from the shop listings, the page staying after Add. CI green (e2e in three browsers);
  API and web on the merged SHA, ready with db ok. Entry chunk +34 bytes raw. Disc specs' 02:03
  run: 97 picked by rule, 94 written, 3 sent back by the year check; 333 left for a person.
- **12 Dec, 01:30 GMT — AI3 shipped (`2d2a9a8`, PR 190, #406):** the diary kinds (migration 084,
  live), the tap that writes or moves the watch, own-only reading, the seeding script and the
  one-tap card. CI green (e2e in three browsers, only the README's WebKit skips); API and web on
  the merged SHA, ready with db ok. Entry chunk +70 bytes raw. Seeding not yet run: it waits for
  the owner's word.
- **12 Dec, 01:25 GMT — main fixed (`0246952`, PR 189):** the re-run of main's CI on `d708f80`
  passed the earlier apt 403, then failed one Chromium case in the leak check, "Unterminated string
  in JSON": `support/world.ts` parsed the fake world's log while a line was half-written. Only
  complete lines count now, with a harness case. API and web on the merged SHA.
- **11 Dec, 21:40 GMT — AI2 shipped (`01ec399`, PR 188, #406):** the queue by shelf, the shelf's tap,
  No UK page and Look again. CI green (e2e both cases in three browsers); API and web on the merged SHA,
  ready with db ok. Entry chunk +901 bytes raw, about 1.5 kB left. Main green on AI1's merge and docs.
- **11 Dec, 20:50 GMT — AI1 shipped (`058ed08`, PR 187, #406):** the matcher's rules R1–R5 and N1,
  box-set discs settled for their specs, a harder search where TMDB is set up, and a batch that
  starts for a second look alone. CI green (e2e 27 min); API and web on the merged SHA, ready with
  db ok. Read-only dry run over the live queue: 97 settle, none outside the plan's 99.
- **11 Dec, 19:34 GMT — 13 doubtful diary items written at the owner's word (#406):** 9 entries
  (Craig 6, Mark 3) and 4 moved watches, after backup run 48850675624 and an identical re-check;
  read back 13 of 13. The other 82 become AI3's questions.
- **11 Dec, 09:20 GMT — what a disc is worth, proved live (`OWNER-ACTIONS.md` 1c):** Heat's
  Blu-ray, 200 listings read and 19 matched, as on 1 Dec; Phase 4.1's acceptance met.
- **11 Dec, 09:15 GMT — the rating fix proved live (#405):** the owner's "log it, 4 stars" made a
  card carrying `rating` 4.0 and last night's date; declined, nothing written; two calls, no error.
- **11 Dec, 09:03 GMT — the assistant keeps a stated rating on its card (PR 186, `d5f481e`,
  #405):** every write-tool argument is required, null when not said. Production on `d5f481e`,
  `db: ok`; the owner's one ask proves it live.
- **9 Dec, 18:45 GMT — three owner phone checks passed:** the assistant's follow-up and log card,
  the mic, and the barcode scan (7 Dec, confirmed). What a disc is worth still needs one press of
  its button; the log card dropped a stated rating.
- **9 Dec, 09:35 GMT — the assistant works again on a new key:** the owner replaced it in Railway
  (redeployed 09:24 UTC); the owner's first question made two calls with no error in `ai_usage_log`.
- **7 Dec, 12:40 GMT — the assistant is down: Anthropic rejects the app's key** (401, `invalid
  x-api-key`, last good call 18 Oct). Replacing it is the owner's. Phone checks AF1–AF4, zoom and
  Letterboxd passed on a real iPhone.
- **5 Dec, 12:10 GMT — the backup key is off the Mac:** the `mcu-backup.local` entry in Apple
  Passwords holds its key line, checked to match; the restore runbook rebuilds the key file from it.
- **4 Dec, 21:14 GMT — secret-scanning alert 1 closed as revoked, by the owner** (the April token,
  `OWNER-ACTIONS.md` item 9). Read back from GitHub; no alert open.
- **2 Dec, 15:39 GMT — the end-to-end suite's random `ECONNRESET` fixed (PR 185, `4055347`,
  #404).** The harness's API never closes an idle connection during a run. Production on
  `4055347`, `db: ok`.
- **2 Dec, 10:32 GMT — React Router 6 to 7, at the owner's word (PR 184, `68271ab`, #403).**
  `main`'s dependency audit green again. Production on `68271ab`, `db: ok`. The entry chunk has
  about 2 kB left.
- **2 Dec, 00:25 GMT — `main` red on the dependency audit:** a React Router advisory published
  1 Dec, 18:28 UTC, with no 6.x fix. The upgrade waits for the owner's word.
- **2 Dec, 00:13 GMT — the sixteen push tests that read the hour fixed, at the owner's word
  (PR 182, `16595fe`, #402).** The API job may run at any hour again. Production on `16595fe`,
  `db: ok`.
- **1 Dec, 15:26 GMT — a pre-existing red fixed (PR 183, `fa6598f`, #402): four tests whose dates
  ran out.** Found by running both suites with every clock moved. Sixteen push tests that fail
  between 22:00 and 07:00 wait for the owner's word (PR 182).
- **1 Dec, 09:15 GMT — the 1 Dec valuation run's beat read back clean (AG2, #385).** `failures` 0,
  `cadenceHours` 408; run `budget_spent` on `used_quartile` (748 calls, 0 failed); the 08:04 check
  ok; 776 stored values over 30 days old, about 726 of them for the 2 Dec run.
- **27 Nov, 17:33 GMT — The two 25 Nov questions moved into the closed state, at the owner's word
  (#401).** 2 rows, revision 3, audited as Craig; both read "Closed by Craig · 25 Nov"; Needs you
  is empty for both.

- **27 Nov, 14:50 GMT — AH2 shipped (PR 181, `e6275c0`, #401); Group AH done.** The admin closes and
  reopens a question; migration 083 ran. The two 25 Nov rows wait for the owner's word.
- **26 Nov, 15:55 GMT — AH3 shipped (PR 179, `12c6307`, #400).** The identify search shows the film a
  copy is already on, with "It's right" from a doubt. Production on `12c6307`, `db: ok`.
- **26 Nov, 15:00 GMT — AG6's live step run at the owner's word.** 554 push rows rewritten in the
  films' words; both people given quiet hours 22:00–07:00. Read back clean; a second dry run reads 0.

- **26 Nov, 14:20 GMT — AG6 shipped (PR 180, `40fb147`, #399); Group AG done.** Cast, "Mastered in
  4K" and "Cut ONLY" rules; percentages only when backed; at-once/18:00-summary/Wanted-only
  pushes; ended pushes rewritten. The stored-row pass and both people's quiet hours wait for the
  owner's word. Zavvi has no DNS address. Production on `40fb147`, `db: ok`.
- **25 Nov, 12:45 GMT — Needs you empty for both; AH3 built in a worktree; AH2 waits (#400).** Two
  stuck questions closed by an audited database change at the owner's word; *Quatermass* kept.
- **24 Nov, 19:15 GMT — either person changes any want (PR 178, `8970c66`, #398).** The test wants
  are gone (the owner, 18:47) and Mark's copy fixes are in (13:04–13:07). Production on `8970c66`.
- **24 Nov, 18:20 GMT — AH1 shipped (PR 177, `b9b85d8`, #397).** Mark adds to Wanted and changes
  only his own wants; a guard pins the 63 admin-only routes. Production on `b9b85d8`, `db: ok`.
- **24 Nov, 14:00 GMT — Mark's answers in; the owner's four decisions (#396).** AG6 starts 25 Nov
  (scheduled, 08:37 GMT); the test wants go before it deploys; AH1 (Mark adds to Wanted) waits
  for its go; Shetland Series 5 joins the series if Mark agrees. No production write.
- **22 Nov, 14:40 GMT — the backup's heartbeat fixed (PR 176, `3609593`, #395).** The record step
  asks for read-write; the backup role stays read-only by default and writes no table. A hand-run
  backup recorded its beat: `ok`, 0 failures.
- **22 Nov, 11:50 GMT — AA10c shipped (PR 175, `b677735`, #394); Group AA sitting 6 done.** The
  lower quartile stays the stand-in (typical miss 15.9% against 16.9% on 187 discs); no value changed.
- **22 Nov, 09:30 GMT — the 2 Nov Railway change is live.** `cron-reminders`' TMDB lookups have
  worked on every daily run since 4 Nov, so the plan's "already up to date" is right.
- **22 Nov, 08:50 GMT — two owner steps done; the Railway CLI's docs corrected.** Secret scanning
  on; a new Railway token tested read-only; Node 24 and no `env` wrapper for the CLI; the plan now
  reads "already up to date". The weekly backup's first heartbeat is not in yet (GitHub runs late).
- **20 Nov, 09:55 GMT — AG10 shipped (PR 174, `d33f70f`, #393); sitting 5 done.** 44 px targets on
  Settings and Needs you; the entry chunk capped ("Just cap it"); first open measured throttled.
- **20 Nov, 01:16 GMT — a midnight-crossing test defect fixed (PR 173, `7b44185`).** Needs you's
  loan tests and their route now read one day; it had failed `main`'s run on AG8's merge.
- **20 Nov, 00:41 GMT — AG9 shipped (PR 172, `cbc43a4`, #392).** PIN-change guesses count toward
  the lockout; the drill opens the copy with a throwaway key; private-repo records corrected;
  wave 1's scorecard removed by an ordinary commit. AG10 stops for the owner's word.
- **19 Nov, 23:58 GMT — AG8 shipped (PR 171, `6b0320b`, #391).** The assistant says when it declines
  and the chat carries on; arguments type-checked; prompt lines guarded; the header icon labelled.
- **19 Nov, 20:49 GMT — AG11 shipped (PR 169, `25c1870`, #390).** A want's question clears once the
  want is the film its answer names; *Dead Man's Shoes* read back as resolved, nothing written.
- **19 Nov, 20:08 GMT — a pre-existing red on `main` fixed (PR 170, `3bf3fca`).** The fake outside
  world bars uvloop, whose resolver bypassed its name-lookup backstop; the real `www.zavvi.com`
  stopped resolving on 19 Nov and failed the shop price-alert case in all three browsers.
- **18 Nov, afternoon — Zavvi looked at, at the owner's word: nothing to fix in the app.** Its own
  site sends every cookieless visitor, browser or app, to a dead October page (404). The shop
  switches itself off on 20 Nov unless the site recovers; the re-check is in `OWNER-ACTIONS.md`.
  Read-only; nothing written in production.
- **18 Nov, 08:42 GMT — read-back: the 02:00, 03:00 and 08:00 runs after Group AG sittings 1–3
  (#384–#389).** Production on `128ff06`. AG4's sweep left 0 stale rows (37 discs searched again,
  none accepted); AG5 set 84 shop listings apart with no new push; the daily check raised its three
  new rows and failed `job:cron-scrape` on Zavvi's 404s. Cinemas all read, digest 0 unread.
  Read-only; nothing written in production.
- **18 Nov, 01:16 GMT — AG5 shipped (PR 168, `fd9286f`, #389); sitting 3 of Group AG done.** A want's shop prices are its film's: another film's listing is kept apart, and any want can ask which film. 82 stored prices hide at the 03:00 run, at the owner's word. Production on `fd9286f`, `db: ok`.
- **17 Nov, 21:57 GMT — AG4 shipped (PR 167, `fec8628`, #388).** Every fact found for a film is stamped with it; a stale stamp is forgotten and looked up again, by identify, undo, merge, move and a nightly sweep. Migration 080 stamped 31,754 live rows, 40 `stale`. Production on `fec8628`, `db: ok`.
- **17 Nov, 11:27 GMT — AG7 shipped (PR 166, `8a4b337`, #387); sitting 2 of Group AG done.** The cinema title rule reads the shared fold; three listing decorations no longer slip it. Production on `8a4b337`, `db: ok`.
- **17 Nov, 10:27 GMT — AG3 shipped (PR 165, `879860e`, #386).** Cinemas not read are said on At the cinema, Home's strip and the digest; a person's own phone with no notifications is said on their Home; Needs you rows are labelled by whose move it is. Production on `879860e`, `db: ok`.
- **17 Nov, 08:23 GMT — read-back: the first 08:00 run with AG1 and AG2, and the ODEON fix (#381,
  #384, #385).** Production on `fdeb954`. The 08:00 job: zero failures, one sync due and run, both
  digests sent. The TMDB refresh: 24 refreshed, 0 still due. The cinema run `healthy` with 2,495
  showings (888 on 16 Nov), the four ODEONs 1,373; of 307 stale ODEON showings, 153 passed, 152 seen
  again, 2 unconfirmed, none withdrawn. The daily check: 36 rows, none failing, eight for the
  scheduled things. Read-only; nothing written in production.
- **17 Nov, 00:59 GMT — PR 164 merged: AG2, every scheduled thing watched (`efa5f9b63ec7320970698ab8bda0ec3a265fefcc`, #385).**
  A fast-forward of `main`. CI's seven jobs green on the PR's last commit, the end-to-end job
  included (skips as on `main`); production API and web on the merged commit, `db: ok`, every
  readiness field `configured`. Group AG sitting 1 done.
- **17 Nov, 00:03 GMT — PR 163 merged: AG1, the 08:00 job survives one person's failure (`1e14283c901d3fd0028cdc91caa9ab45ecba7742`, #384).**
  A fast-forward of `main`. CI's seven jobs green on the PR, the end-to-end job included (skips as on
  `main`); production API and web on the merged commit, `db: ok`, every readiness field `configured`.
- **16 Nov, 22:34 GMT — PR 162 merged: the wave 2 review and its rows (`a680f7a9dc535e4dca25ac55ee937458a5c1ac42`).** A fast-forward
  of `main`. CI's seven jobs green on the PR's last commit, the end-to-end job included; production
  API and web report the merged commit, `db: ok`, and push, ai, ebay, tmdb and brave `configured`.
- **16 Nov, 22:01 GMT — wave 2's rows written at the owner's go (#383).** Group AG: AG1–AG10 in
  five sittings. The assistant is kept (AG8 in); pushes follow roadmap decision 4 once the viewer
  has been asked; wave 1's scorecard leaves the tree in AG9; AG4–AG6 raised to `xhigh` and AG9 to
  the top tier. Batch 21 waits for AG5; AA10c's read-back gains the deal check. The owner's six
  jobs are at the top of `OWNER-ACTIONS.md`.
- **16 Nov, 19:14 GMT — wave 2 review synthesised (Batches 49–54); its PR is open and waits for the
  owner's go.** 32 findings: 0 High, 3 Med-High (the 08:00 job's Letterboxd error path; the daily
  check watching 4 of 8 jobs, cinema half fixed by PR 161; the repo public, kept so, #382), 17 Medium,
  12 Low. Roadmap `docs/reviews/BATCH_49-54_ROADMAP.md`: packages AG0–AG10 (draft names) and ten
  decisions for the owner. No paid call; the assistant canary not run (Railway token rejected).
  Ledger rows wait for the go.
- **16 Nov, 10:46 GMT — the four ODEONs read again; the daily check watches the cinemas (PR 161,
  `a2caf8c754f58b7636ae752687b17a06c7a5222a`, #381).** Local: the full gate against a throwaway
  Postgres (API 2,865 passed, web 1,007, shared 209). CI's seven jobs on the PR; production on
  the merge; a read-only dry run of the merged parser on the live pages (4 of 4, 907 showings).
- **15 Nov, 22:43 GMT — a corrected film's discs are looked up again (PR 160, `6910e14f88f05decf8fd8138fdbb0ca16ba3735b`,
  #380).** Local: the full gate against a throwaway Postgres (API 2,846 passed, web 1,007,
  shared 209). CI's seven jobs on the PR; production on the merge.
- **15 Nov, 10:49 GMT — main's red on AF4's At the cinema case fixed (PR 159, `962f96c57d56a6626ae63d72584c917c4f08851b`,
  #379).** Local: each AF4 case five times in Chromium and in Firefox, 40 of 40; e2e
  typecheck; the full gate (API 2,841 passed, web 1,007, shared 209). CI's seven jobs on the
  PR, WebKit included; production on the merge.
- **14 Nov, 14:49 GMT — a corrected film's reviews are looked up again (PR 158, `558d48da172c142d9b55096ab97da828575d1740`,
  #378).** Local: the full API suite against a throwaway Postgres (2,841 passed), ruff,
  format, mypy; `pnpm -r test` (web 1,007, shared 209), lint, typecheck, build. CI's
  seven jobs on the PR; production on the merge.
- **14 Nov, 13:01 GMT — main's red during Group AF fixed (PR 157, `addf6f9853ba58ef99e06abbf0593a2d45e3d67a`, #377).** A film
  page adds to the night just started; Back lays the Archive grid out as it was. Local: `pnpm
  -r test` (web 1,007, shared 209), lint, typecheck, build; movie night ×20, AF4's cases
  ×5 in Chromium. CI's seven jobs on the PR; production on the merge.
- **13 Nov, 23:29 GMT — AF4 shipped (PR 156, `c2f080e0ddbd33c35acbe4a3d13fc4f373de064f`, #376); Group AF done.** Back keeps
  your place. Local: unit tests for the memory and the router side, `pnpm -r test` (web 1,001,
  shared 209), lint, typecheck, build; four end-to-end cases, then the full Chromium suite (121
  passed). CI's seven jobs passed; production on the merge.
- **13 Nov, 22:49 GMT — AF3 shipped (PR 155, `aeb2dbbfffc8c5e7e4d7f3c0a8c1c86dc87c04ad`, #375).** At the cinema opens on All
  days; a film's page has the day strip; Home's strip leads with older films. Local: `pnpm -r
  test` (web 989, shared 209), lint, typecheck, build; AE5, AC4, AC5, AC7, AE6, cinemas and
  Home's layout case in Chromium. CI's seven jobs passed; production on the merge.
- **13 Nov, 21:02 GMT — AF2 shipped (PR 154, `06eb33033926581d00a0e29c73c058d8d526e994`, #374).** Closest to complete names what
  is missing on Home with no buttons; a set's page is a list with room for both buttons. Local:
  `pnpm -r test` (web 983, shared 209), lint, typecheck, build; AE3 and Home's layout case in
  Chromium. CI's seven jobs passed; production health, readiness and web on the merge.
- **13 Nov, 20:10 GMT — AF1 shipped (PR 153, `057086f5dcbdeab1c5bddd7742e54c261dc78383`, #373).**
  Every put-back is Mark's in Needs you; Needs attention folds into Craig's Needs you as App rows.
  Local: ruff, mypy, the full API suite on pgserver (2,837 passed), web 980 and shared 209, AB1, AC1,
  AE8, AE9 and Tell Craig in Chromium. CI's first run failed AE8 in all three browsers (App rows
  filled Home's five); fixed, then all seven jobs passed. Production health, readiness and web on
  `057086f`; the two returned discs read back as Mark's.
- **13 Nov, 18:20 GMT — Craig's 8 snags reconciled; Group AF drafted (#372).** Read-only: code at
  `c7b460c`, live loans, cinema runs and health checks through the read-only role. Craig's
  answers: every put-back is Mark's; Needs attention into Needs you; Closest to complete's buttons
  off Home; older films first in Home's cinema strip. Four batches wait for his go. Docs only,
  committed on `main`, not pushed.
- **13 Nov, 15:03 GMT — soupsieve 2.9.2 → 4.1 (PR 152, `73e825e49e58d1228882defe3cf4ca0db7e20ae3`, #371).** Main's audit failed
  on `c7b460c` over CVE-2026-126190 and CVE-2026-126192, both published 12 Nov; 2.10 fixes only
  the second, so 4.1. Only `soupsieve`'s lines changed in both locks. No selector in the code or
  the 10 stored shop selectors uses what 3.0 and 4.0 changed. Local: ruff, mypy, the full API
  suite on a local Postgres (2,844). CI's seven jobs passed on PR 152, the audit and the browser tests in all three browsers included; production API and web were on `73e825e` at 15:03 GMT with `db: ok`. Its first real pages are tonight's 03:00 price scrape and the 08:00 cinema refresh. The Mac installed only `soupsieve`, hash-checked; a full
  dev-lock install still fails on `cryptography` 50.0.1 (gotcha 28).
- **13 Nov, 10:01 GMT — pgserver gains `pg_trgm` and `unaccent` (#370, closing #362).** Built
  with PGXS from the checked 16.2 source, at Craig's word; 14 files added to pgserver, none
  replaced. A fresh local database migrated to 078 and back to base; the full API suite passed against it (2,844 tests, none skipped, in 3 min 20 s, where 1,140 of them used to skip on the Mac); and the end-to-end suite ran in Chromium on the Mac again, the first time since search's migration: 111 of 117 passed in 30.5 minutes, and the 6 that failed passed when re-run on their own (7 of 7 in 1.8 minutes), so a full local run is not yet a clean gate and CI stays the authority. New `scripts/pgserver-extensions.sh` repeats it after a venv rebuild. No
  production change.
- **12 Nov, 20:30 GMT — watch-history backfill and corrections written, at Craig's word (#369).**
  The proposal was prepared read-only (19:44 UTC reads); Craig replied "Yes to 1–3". Backup
  run 43299415327 passed its drill at 20:22 UTC, and the re-check at 20:23 was identical.
  `import_watch_history apply` ran on the amended plans (Craig `598b8acf…`, Mark `b9a864a3…`;
  originals unchanged). Craig: 488 written, 371 films added and filled, 13 already recorded,
  0 skipped (20:24–20:28 UTC). Mark: 161 written, 45 films, 3 already recorded, 0 skipped
  (20:29). `repoint_watches apply`: 7 moved, 5 films (20:30). The read-back is clean (Now).
  87 doubtful entries and 8 doubtful corrections are left for a later pass. No code change.
- **12 Nov, 19:45 GMT — records corrected from production reads (read-only).** The cinema
  digest (AC6) sent a qualifying digest to both people each morning from 9 to 12 Nov, every
  notification `sent` to one device (1, 4, 4, 2 films): scheduled delivery proved, phone
  receipt/tap still Craig's. Mark's first natural Letterboxd sync, 10 Nov 08:04 UTC: 50 read,
  42 written, 8 already imported, no error (active watches 972 → 1,014). STATUS, OWNER-ACTIONS
  and the batch list said neither had happened; corrected in place, the 8 Nov register left as
  written. No live write, provider call or code change.
- **11 Nov, 23:04 GMT — AE10 shipped (PR 151, `6c621366431684a83e11afd164cecacd263ee450`; #368); Group AE done.** Movie night
  that reaches a match, all five of Craig's picks, built B, A, D, C, E; migration 078 (three
  nullable columns, granted column by column to the read-only and backup roles). Local gate green
  (ruff, mypy, API 1,703 without a database, 136 movie night, Feeling lucky, Letterboxd and watch
  history tests on the throwaway Postgres with the columns added by hand, shared 209, web 973,
  builds); the migration, the database suite and `ae10.spec.ts` in CI only (#362). CI's first run
  failed the new spec's closing case (a boolean read back as "True", not "t") and, in WebKit
  only, Home's Feeling lucky, whose click sent no request (passed on both later runs; trace lost
  when GitHub's artifact service failed, so a new WebKit flake on record, not a fix). GitHub's
  Actions incident then stranded the second run's two runs in the queue for 50 minutes; they
  could be neither cancelled nor re-run, so CI was dispatched by hand on the same commit. That run
  found a real bug: the start form's Start moved down 30 px as "Who's watching" loaded, and
  Firefox's quick click in the profile picture case missed it; the form now holds one picker
  row's height while loading. Third run: all seven jobs green, E2E Chromium 117, Firefox 116 (+1
  documented skip), WebKit 115 (+2), jobs 9. Fast-forwarded to main; health, readiness and
  version.json on `6c62136`. Read back on production at 23:05 GMT through the read-only role: migration 078's three columns are readable by the read-only and backup roles, and `invite_token` is still withheld; the open 6 Nov night, untouched, closes at the first visit to Movie night, which nobody had made yet.
- **11 Nov, 17:42 GMT — WebKit's four end-to-end flakes fixed (PR 150, `e100508533d4d0d8ecbce36de79da293ac27c906`, #367).**
  The four 10 Nov failures (AE2's cinema case, AE4's sign-out, AC1's Needs you, AC6's settings) had
  one cause, read from their traces: WebKit cancels everything a page has in flight when a
  navigation starts. A save was lost, a cancelled chunk made the app reload over the case's goto,
  and twice the navigation itself failed with WebKit's internal error, with 16 and 12 loads
  cancelled under it. The harness's `goto` and `reload` now wait for the page to settle: nothing in
  flight and nothing started for 500 ms. A fetch counts once its answer arrives, as does a
  service-worker answer, and after 15 s the case fails, naming what it waited on. `goBack` and
  `goForward` move within the page and are left alone. AC6 waits for the server's answer before
  reloading, the cinemas case waits for its screen, the poster case holds only the film page's
  images, and `settle.spec.ts` holds a save while a reload is asked for. No retry or skip. The local
  gate was green on `e100508` from a clean tree (ruff, mypy, API 1,702 without a database, shared,
  web 964, builds, e2e types); the suite runs in CI only (#362). The first CI run failed 59 cases at
  the ceiling: Chromium never reports an unread 404 fetch as finished, AA9 goes Back mid-answer, and
  the poster hold caught the night page's own fallbacks. `e100508` fixed those, and the E2E job then
  passed three times (43017829727 attempts 1 and 4, 43043892379 attempt 3): Chromium 115 passed,
  Firefox 114, WebKit 113 and jobs 9 each time, with only the documented skips. Four more attempts
  never reached the suite because the runners could not resolve Ubuntu's mirror from about 15:00 to
  16:55 UTC (gotcha 32). Health, readiness and version.json on `e100508`.
- **11 Nov, 09:19 GMT — The Omniplex switched on, AE4's owed step (#355, #359).** The 08:00 UTC
  run (08:04–08:05 GMT, `partial` as on the four mornings before) read ten cinemas, the Omniplex
  among them while off: 311 showings added, seven days observed (11–17 Nov), none failed. By the
  enable step's own test (observed, not failed, read within 30 hours, today or later) it had seven
  fresh accepted days, as each of the four ODEONs had, and no earlier enable in `admin_actions`.
  At 09:19:31 GMT the existing command, `refresh_cinemas --enable --confirm-count 1` with Craig as
  actor, run inside the live API container over `railway ssh` as AB6's enable was, switched on
  exactly one cinema: `{"changed": 1}`, one `admin_actions` row (Craig, `collectionEnabled` false
  to true). No manual refresh; nothing else enabled. Read-only after (`mcu_readonly`, READ ONLY
  transactions), 09:19–09:22 GMT: the Omniplex on and no cinema left awaiting a first enable; Craig's
  and Mark's films lists, as the deployed code (`34539fe`) builds them, each carry its 311 times
  across 29 films, all with a ticket link, and every cinema's times match the 2,266 stored showings
  still to start; the run's report (its own log line) says `siteRequests` 52 and `metadataRequests`
  32, 84 in all, with 0 lookups pending; the nine others unchanged (on, one audit each from 3 Nov,
  the same showing counts). The web's cinema filter starts with every cinema, so the Omniplex shows
  for both without a change of filter.
- **11 Nov, 03:00 GMT — AE7 shipped (PR 148, `283d5bfbd1eab264627d84bbe76fe6d455680adc`; ranking fix PR 149, `9eeee8f0b11d3a1074e34413615c568ab5137f49`;
  #366); sittings 1 to 4 done.** Search that finds what you mean: migration 077 (`pg_trgm`,
  `unaccent`, `search_fold()`, four trigram indexes), six tiers (the same title, starting so, close in
  whole words, a person, a title that only starts a word like it, the text) and a short alias list.
  Local gate green without a database (ruff, mypy, API 1,702, shared 206, web 964, builds); the
  migration, the search tests and `ae7.spec.ts` ran in CI only (#362). PR 148's first CI run proved
  the migration and the 21 search tests, but the spec's clean-up only moved its copies to the Trash,
  so `import-search`'s count failed; a second commit cleaned up for good, then all seven jobs green.
  Its read-back on production found "bond" opening on Of Human Bondage, Bonnie and Clyde,
  Bonekickers and Rita, Sue and Bob Too, above the Bond films: PR 149 makes a title close only in
  whole words, its seven jobs green. Health, readiness and version.json on `9eeee8f`. Read-only after deploy (`mcu_readonly`, the deployed search), 03:00 GMT: migration 077, `pg_trgm` 1.6 and `unaccent` 1.1 installed, and EXPLAIN shows the trigram indexes in use. Each 8 Nov search opens on the right films: godf and godfathr on The Godfather trilogy, jurasic on Jurassic Park, hitchcok on Hitchcock (2012) and the two Hitchcock series and then his films, spiderman on Spider-Man (2002), leon on Léon, lotr on the three Lord of the Rings films, and bond on the Bond films, Joan of Arc 30th. On the server godfathr takes 4 ms, hitchcok 13 ms and bond 61 ms.
- **11 Nov, 01:17 GMT — AE9 shipped (PR 146, `ce4b73ac55a5116d22f896c79a35af4431d6b361`, #365); sitting 4 done.** A page for each
  person: films watched this year and ever, the last ten diary entries, copies added lately, wants
  and loans, read-only and with nothing from Settings; your own opens You; Needs you's labels, a
  trip's people, movie night's people and Most rewatched's names lead to it. Local gate green
  (API 2,783 on Postgres, web 964, shared 206; AE9, AE8, AC1, AD1, AC5, movie night, cinemas, AC2
  and AE2 in Chromium and Firefox, where AC1's and AC2's first cases timed out while the Mac
  swapped and passed on rerun). CI's first run met the runner change fixed by #364; with that fix
  merged in and a commit testing the trip and movie night links, its seven jobs green. Health,
  readiness and version.json on `ce4b73a`. Read-only after deploy (the app's own role in a READ ONLY transaction), 01:17 GMT: Craig reads Mark's page as 201 films this year and 918 ever, ten diary entries to 9 Nov, his ten latest copies (of 60 added in the app), no wants and no discs; Mark reads Craig's as 64 this year and 501 ever, ten diary entries to 27 Oct, no copies added in the app, 10 wants and the 2 discs he has. Every count matches the tables.
- **11 Nov, 00:21 GMT — CI's end-to-end job pinned to Ubuntu 24.04 (PR 147, `86ca20119378ee82b3d4e1b881f79aa59b2bf331`, #364).**
  GitHub's `ubuntu-latest` became Ubuntu 26.04 late on 10 Nov, and Playwright 1.60.0 installs no
  browsers there, so AE9's PR met an E2E job that stopped before its first case; its six other jobs
  passed on 26.04. Main's 19:54 UTC run was the last on 24.04, green. The E2E job now runs on
  `ubuntu-24.04`; the other six, and the weekly backup, stay on `ubuntu-latest`. PR 147's seven
  jobs green; on 24.04 Chromium 108, Firefox 107 and WebKit 106 passed with only the three
  documented skips, and the jobs 9. Health, readiness and version.json on `86ca201`.
- **10 Nov, 19:54 GMT — Session handoff, mid sitting 4.** AE9 (a page for each person) is built on
  `feat/ae9-person-pages`: three wip commits on `71596ca`, unpushed, its PR body in
  `scratchpad/ae9-pr-body.md`. Its local gate had passed ruff and mypy when the session stopped;
  rerun it whole. AE7 (search) is drafted on `feat/ae7-search`: four wip commits on `784d23a`,
  unpushed, its PR body in `scratchpad/ae7-pr-body.md`. Rebase it on main after AE9 and prove it in
  CI (#362). Still owed: the Omniplex's one enable after the 11 Nov 08:00 UTC run (#355, #359), and
  Craig's picks for AE10. WebKit hit four unrelated flakes in CI today (AE2's cinema case, AE4's
  sign-out, AC1's Needs you, AC6's settings), each green on the next run: a fix for its own branch.
  Read-back and close-out helpers: `scratchpad/handoff-2026-11-10/` (gitignored).
- **10 Nov, 19:39 GMT — AE8 shipped (PR 145, `d3fbaf615d8da6510746f7cebd02ccc40cf52451`, #363).** Needs you shared by the two who keep
  the shelves: every keeper's items for both, their own first, each saying whose it is; another
  keeper's trip items only on trips the reader is on; reviews readable by both, answerable only by
  the assignee; Home's five, then one link to Needs you, which lists everything. Local gate green
  (API 2,780 on Postgres, web 957, shared 205; AE8, AC1, AD1, loans and AC5 in Chromium, the first
  four in Firefox); CI's seven jobs green. Health, readiness and version.json on `d3fbaf6`.
  Read-only after deploy (the app's own role in a READ ONLY transaction), 19:39 GMT: Craig and Mark get the same items: the two overdue loans Craig has, labelled Craig for both; Mark's three reviews, answerable only by Mark; no upcoming trips. That matches the tables' 2 open loans, 3 reviews and 0 upcoming trips.
- **10 Nov, 15:02 GMT — AE6 shipped (PR 144, `4b93f06d72bb3467b32cb687cdc36e86f0143051`, #361); sitting 2 done but for the Omniplex's
  owed enable.** A matched cinema film links to Letterboxd by TMDB id and to IMDb; a listing gets a
  Letterboxd search; Propose a trip and Invite more say "Seen · date" or "Not seen" by movie
  night's rule, found by TMDB id. Local gate green; CI's seven jobs green. Health, readiness and
  version.json on `4b93f06`. Read-only after deploy (`mcu_readonly`), 15:02 GMT: the deployed rule for three listed films matches the watch rows. Almost Famous: Craig not seen, Mark 27 Mar 2025. Elf: Craig 24 Dec 2013, Mark 23 Dec 2023. Prisoners: Craig 5 Feb 2026 (the later of two), Mark not seen. Main's run on AE5's merge
  commit met a fourth WebKit flake, in AC6's settings case (the page reloaded before its save
  landed); main's next run was green.
- **10 Nov, 14:26 GMT — AE5 shipped (PR 143, `8641036fd8a813ba34abf59d75ddd2a4d31198df`, #360).** At the cinema day by day: a sticky
  date strip with today chosen, a day's times by cinema as chips that book under AB7's rule, past
  times hidden and "See tomorrow" once today is done; All / None; listings and events folded with
  counts. Each slot of the films list gained an additive `times`. Local gate green (API 2,775 on
  Postgres, web 948, shared 204; the cinema specs in Chromium and Firefox). Chromium's full suite
  passed but for AE5's own two cases, whose fixture met coverage an earlier case had left; it now
  sets those rows aside and restores them, and passed in suite order. CI's seven jobs green.
  Health, readiness and version.json on `8641036`. Read-only after deploy (`mcu_readonly`), 14:27 GMT: the films list as the deployed code builds it carries 181 of today's times for Craig and for Mark, exactly the 181 stored showings still to start at switched-on cinemas, 180 with a ticket link. Main's run on AE4's merge commit met a third WebKit internal error
  on a page load today (AC1's Needs you case, then AE4's sign-out case and AE2's cinema case
  before it); main's next run was green. Each is a different unrelated case: a flake to fix on
  its own branch.
- **10 Nov, 10:25 GMT — AE4 shipped (PR 142, `ae36c41130d213820270a682fd3609598d2584b4`, #359).** TMDB's own 120 lookups a run
  beside the sites' 120, both in the run report; three title rules; the Omniplex as a tenth cinema
  (migration 076, off), read by the morning run while it awaits its first enable and out of every
  view and the digest until then. Local gate green, the jobs rehearsal included (the Omniplex read
  while off, then enabled alone). CI's first run caught a jobs case still counting nine cinemas,
  which the local run of only the two new jobs cases had missed: fixed in `ae36c41` (the full
  jobs project, 9 of 9, then run locally). Its re-run met a WebKit internal error loading a page
  in the unrelated sign-out case; one re-run of that job was green. Health, readiness and
  version.json on `ae36c41`. Read-only after deploy (`mcu_readonly`): migration 076, ten cinemas with nine switched on, and the Omniplex off with no enable in `admin_actions`, so the 11 Nov 08:00 UTC run reads it. AE3's records were committed after this merge, so AE4's pushed
  branch was never rewritten. Owed after the 11 Nov 08:00 UTC run: the Omniplex's coverage, its
  one enable, read-back.
- **10 Nov, 05:19 GMT — AE3 shipped (PR 141, `1b19579866b170241553c1f37987e8b153966198`, #358); sitting 1 done.** Migration 075
  (`completion_exclusions`); Home's Closest to complete names up to three missing films with Want
  and Doesn't count; the set page strikes through what does not count, with Count it again.
  Local gate green (completion API 29 of 29 on Postgres, web 937, shared 204, E2E Chromium and
  Firefox); CI's seven jobs green. Health, readiness and version.json on `1b19579`. Read-only after deploy (`mcu_readonly`): migration 075 is live, `completion_exclusions` is empty and both roles can read it; the row's sets read Eastwood 39 of 40 (Piano Blues), Kubrick 12 of 13 (Fear and Desire) and Hitchcock 48 of 54 (The Pleasure Garden, The Mountain Eagle and Downhill named, +3 more). Screenshots: `docs/reviews/assets/ae3-2026-11-10/`.
- **10 Nov, 04:38 GMT — AE2 shipped (PR 140, `f0827ff09cdb989d8215f07c90b12ae28965693c`, #357).** Recently added first in
  Highlights (newest owned copies added in the app, "Mark · 5 Nov · 4K UHD"); the featured film's
  poster and title open it, its buttons on one row; the estimate's method full width. Local gate
  green (web 930, shared 202, Highlights API tests 11 of 11 on Postgres, E2E Chromium 19 of 19 on
  Home's cases); CI's seven jobs green. Health, readiness and version.json on `f0827ff`. Read-only check 10 Nov: 60 owned copies with an added date (60 films, 10 Oct–5 Nov), as at 8 Nov; Recently added opens on Titanic (Mark · 5 Nov · Blu-ray), Contagion (Mark · 4 Nov · 4K UHD) and Targets (Mark · 2 Nov · Digital).
- **9 Nov, 23:47 GMT — AE1 shipped (PR 139, `aa4242ebf248841cd975e3fb9ca2bec617768766`, #356).** One box or a separate copy at
  Save; no default format on a new copy; duplicate check per format; Add a copy opens on its film.
  Local gate green (web 920+, shared 200, API 1693 with no database; E2E Chromium 13 of 13 on the
  affected cases); CI seven jobs green after one fix (the finder kept under a chosen film, which
  Codex's film-navigation case caught). Health, readiness and version.json on `aa4242e`.
- **9 Nov, 21:10 GMT — Group AE go.** Craig answered "yes codex is done" to the go and the
  Codex question. One docs-only commit of the outstanding records (8 Nov reconciliation
  corrections, five 8 Nov reports, #355 and the plan), pushed with `b92d710`; two stray blank
  lines dropped. AE10's sketch next, then sitting 1.
- **9 Nov, 19:30 GMT — Craig's 8 Nov feedback: six answers (#355), Group AE drafted.**
  18 points reconciled read-only on 8 Nov against code at `417471a` and live data; Craig agreed
  to all six recommendations on 9 Nov. Group AE: ten batches in five sittings, waiting for his
  go, with one owner stop (the movie night picks) and one live write (enabling the Omniplex).
  Read-only check: the app's Neon role can create `pg_trgm` and `unaccent`. Uncommitted, beside
  the 8 Nov reconciliation's edits.
- **9 Nov, 18:33 GMT — Mark username saved at Craig's explicit request (#354).**
  Guarded exact one-row save of markr973 at 18:33:28 UTC; independent read-only verification
  at 18:33:29 confirms active viewer, zero syncs and 972 active watches. No feed request,
  manual job, watch write, film create, impersonation or permission change. First eligible
  natural slot 10 Nov08:00 UTC, no intervening sync assumed; outcome still unproved.
  Historical apply/corrections and Mark/phone acceptance stay open. Prior release all-seven
  PR/main/final-head CI and exact f633605 API/web/full readiness completed14:58; stamp PR138.
  Documentation handoff committed locally; no further deployment or batch close-out.

- **9 Nov, 14:36 GMT — AD1 code and exact three assignments deployed (#353, PR 138).**
  Merge b3e7966; PR CI 42631974308 all seven green including WebKit, API 2,754/no skips,
  shared 200/web 898, C97/F96+1/W95+2/jobs8. Production parity/full readiness passed
  14:32:44; 074/grants/credential exclusions and zero migration-created reviews checked.
  Exact three service assignments/creation audits and independent read-back pass 14:33:46;
  no answers/notifications/catalogue or watch writes. One approved feed GET: 50 entries,
  9 present/41 absent, zero writes; Mark enable remains separate. Main code CI and final
  documentation CI/parity stamp follow in PR 138. Real Mark/phone acceptance stays open.
  Connector 403 and older-Git guard failure are retained in the dated release report;
  gh/compatible Git succeeded without changed permissions or weakened gates. Unrelated
  reports and reconciliation remain preserved/unpublished; no additional batch or automation.

- **9 Nov, 14:08 GMT — exact release and single-feed preflight approved (#353).**
  Craig replied “yes to both”. App/navigation commits begin; unrelated files preserved.
  One bounded RSS GET completed14:07: HTTP200/40,000 bytes/50 unique diary entries,
  9 already recorded/41 viewing IDs absent, no writes/retries/redirects/TMDB. Username
  enable remains separate. Exact candidate PR CI/WebKit/deploy/assignment remain pending.

- **9 Nov, 10:00 GMT — release and Mark setup checkpoints prepared, not approved.**
  All 30 final candidate hashes match; main/exact seven-job CI/API/web/full readiness pass,
  production073/no review table. Read-only exact targets/active Mark revalidated; username
  null/no sync/972 active watches. Proposed release freezes 42 paths/three commits and
  excludes unrelated reports/reconciliation hunks. Candidate CI/WebKit/deploy/assignment
  remain unrun. Separate one-GET preflight awaits approval; no username save or job trigger.
  No application edits, git writes, provider request or live write. Report: `docs/reviews/ad1-release-and-mark-setup-checkpoints-2026-11-09.md`.

- **9 Nov, 00:02 — bounded Add a copy follow-up complete, unreleased.** Controlled Firefox
  proved a 36 px movie-night insertion during pointer press; reserved 44 px fixes it.
  All runnable local checks pass: API2754, shared200/web898, Chromium97,
  Firefox96 + allowed dictation skip, jobs8; source fingerprint intact. Production remains
  417471a/migration073/no review table with full readiness. Report and 375 px fake preview
  saved; all prior edits/reports preserved. No git publication, deployment or live write.

- **8 Nov, 15:35 GMT — AD1 three-review build; stop at Firefox blocker.** Craig approved the three-card contract (#351). Built assigned review storage/074, private revision-guarded/audited API, Home overflow/full review page and explicit administrator assignment; Mark keeps his role. Local API 2,754/no skips, shared200/web898, all static/build, fresh reversal/grant guards, Chromium95 and fake jobs8 pass. Firefox93+one allowed dictation skip+one Add a copy click/navigation failure; new review flow passes both browsers. Exact cause unproved; no blind retry/force-click/timeout or assertion change/unrelated repair. All fixture/route-wrapper/incomplete-seed failures and remedies retained. Current source fingerprint28 files; main/API/web still417471a, latest main CI42402887825 all seven, every readiness field passes at15:26, production073 and review table absent. No live write/provider request, commit, push, merge or release. All original reports/checkout work preserved; separate feedback report untouched. Blocker/next bounded scope: `docs/reviews/ad1-firefox-add-copy-blocker-2026-11-08.md`; full build evidence: `docs/reviews/ad1-mark-review-cards-implementation-2026-11-08.md`. Mark's setup remains prepared, not enabled.
- **8 Nov, 13:47 GMT — Mark review-card/setup preparation.** Craig requested the outstanding choices on Mark's Needs you and his setup preparation. Existing Needs you derives loans/trips; no assignable checklist. Saved concrete three-card storage/API/visibility/answer contract and optional specs/phone extension, pending the consequential-change checkpoint; no cards live yet. Read-only Mark revalidation: active viewer, username null, no sync; 158 saved non-doubtful viewing IDs absent, 57 existing/owned targets live, 23 formerly new entries now in catalogue, 78 entries across 74 film IDs still absent; six of seven saved corrections belong to Mark. Prepared one-feed preflight, own-profile username save and natural-cron path, separating historical apply and holding 19 doubtful entries. Manual Sync now's broader TMDB metadata work is disclosed. No source request, account enable, implementation, live write, commit or release. Proposal: `docs/reviews/mark-needs-you-and-setup-proposal-2026-11-08-1347.md`; all prior work preserved.
- **8 Nov — owner-authorised records/outstanding-work reconciliation, read-only.** Current main/API/web `417471a`, code CI 42402887825 and full readiness pass. Natural cinema evaluation is empty; eight future Rocky reruns prove AC3's owed read-back; AC6 positive delivery/phone acceptance stays open. AA10b campaign and scope-qualified read-back are recorded without another price run. Live records show Mark's username unset/no sync; 638 absent non-doubtful saved viewing IDs and seven still-unmoved correction targets; a fresh proposal is required before writes. Current owned catalogue: Shetland Series 5 unmatched, one Titanic doubt, 419 spec choices. Three exact Y5 TV copies moved 17 Oct remain on their target series, so those stale asks are removed. Charts now have 46 cron days and three numerical qualifiers, but Dead Man's Shoes' 1940 association remains unresolved. Current status/owner/ledger summaries corrected locally; no provider call, implementation, live write, new automation, commit, push, merge or deployment. Evidence: `docs/reviews/outstanding-work-reconciled-2026-11-08.md`; earlier three reports preserved.

- **7 Nov — approved calendar-readiness repair deployed (#350, PR #137, `7c536d9`).** Complete clean-tree local and seven-job exact-head PR gates pass; API/web/full readiness match at 18:43 UTC. Retained original click-race evidence, Mac contention failures and reminder-fixture ECONNRESET correction; no relaxed assertions/retries/skips/timeouts. Final main/handoff exact-SHA CI/parity stamp is in PR #137 before session completion. 073/grants/defaults/silent baseline read back; zero appearances/days/claims/outbox. AC6 remains unstruck pending natural qualifying digest/phone evidence; no manual production action or next batch.

- **7 Nov — separate calendar-readiness repair approved (#350).** Craig replied “approve”
  to the saved five-point proposal. Own fix branch/PR, native disabled readiness, honest
  loading, deterministic held-response pointer regression and unchanged feed assertions;
  full gates and exact production proof required. No live calendar-token/hosting/data change.

- **7 Nov — AC6 final gate blocked; calendar race diagnosed before repair.** Main `196f2d6`
  serves from API/web with full readiness but CI 42393261032 has 6 green jobs and a Firefox
  failure in existing AC7 calendar subscription. AC6 passes in C/F/W and all 8 job cases pass.
  Trace shows no subscription POST; programme content replaces loading/empty panels between
  pointer-down/up. Controlled Firefox reproduction moves the button y=587 → 1128.5 and sends
  0 POSTs. No blind retry/test delay/skip/assertion change. Saved a separate readiness-fix
  proposal, cost 60–90 minutes mostly gates; asked Craig because this request is AC6 only.
  No unrelated application repair or production calendar-token action performed. Handoff
  on AC6 feature branch; deployment main stays `196f2d6` red until the blocker is addressed.

- **7 Nov — AC6 deployed; acceptance remains open (#348, #349).** All eight recommendations
  approved, implemented on its own branch and merged in PR #136 at `46aaba5`. Local API 2,741
  passed with zero skips, shared 200, web 881, all static/build checks and C90/F89+1/jobs8;
  seven-job PR CI 42391299778 adds W88+2, only the three documented browser skips. API/web
  SHA/full readiness and read-only migration 073/grant/baseline checks pass at 16:46 UTC:
  278 aliases, 23 identities, no appearances/days/claims/cinema outbox. Both people's defaults
  and Movie night preserved; credential privileges withheld. First natural qualifying digest
  and phone receipt/tap remain unverified; no manual refresh/push/trip or hosting change.
  Ledger remains unstruck; PR #136 carries the final handoff exact-SHA verification record.

- **7 Nov — AC6 checkpoint prepared, not implemented (#347).** Saved eight concrete owner
  recommendations in `docs/reviews/ac6-owner-checkpoint-2026-11-07.md`; recorded the approved
  model substitution separately from the still-open build checkpoint. Fetched main, confirmed
  exact seven-job CI 42379182157 and API/web SHA `746b2302` plus full readiness. Explicitly
  read-only production aggregates verified migration 072, nine successful venue collections,
  eight without complete dates, 22 linked future identities and 0 older-film showings.
  No code, schema, source fetch, hosting or production data change. Full local gate/E2E not
  run for this documentation-only checkpoint. AC3's post-8-Nov read-back and AC5's phone
  observations remain separate. Next: Craig's answer, recorded before build.

- **7 Nov — AC5 shipped; close-out completed from the handoff (#345, #346).** PR #135,
  merge `6384c61c`. Exact PR CI 42375136720 and main CI 42376631323: all seven jobs green,
  including API 2,702 with no skips, shared 200, web 877; Chromium 89, Firefox 88 + 1 allowed
  skip, WebKit 87 + 2 allowed skips, jobs 7. Verified the inherited local gate logs, including
  the full API re-run after the invitation-ordering test fix. Production API/web served
  `6384c61c`; database ready and all integrations configured. Read-only live read-back: migration
  072, both tables empty, both role grants, both people's empty trip/Needs you/next-trip reads;
  neither role can read `profiles.pin_hash` or the whole profiles table. Applied the prepared
  close-out docs and architecture map. No production trip or notification created.
  **Build failures, fixed before merge:** clearing a suggestion wrote JSON null where the
  constraint requires SQL NULL; the model now uses `none_as_null`, covered by keep/move tests.
  One new invitation test assumed write order for equal timestamps; corrected to compare sets,
  then the full API suite passed. Two existing whole-answer assertions gained the new empty
  fields; two web mocks gained the trip read. Existing 11 web lint warnings remain.
  **Still unverified:** phone rendering and real trip push receipt, Craig's to observe when
  proposing a real trip; AC6 remains at its separate owner checkpoint. Evidence and acceptance
  checklist: `docs/reviews/ac5-closeout-2026-11-07.md`.

- **7 Nov — AC5's owner checkpoint drafted; sitting 4 stops for Craig.** Exact tables, states,
  transitions, push wording and placement in `docs/reviews/ac5-owner-checkpoint-2026-11-06.md`.
  Read-only live facts: 2 active profiles, nine venues enabled, 2,518 confirmed and 15 unconfirmed
  showings, none withdrawn or cancelled. Found in passing: a digest due at 09:00 local waits for
  the next 08:00 UTC pass, so in GMT it can arrive a day late (existing behaviour, not AC5's).
- **6 Nov — AC7 shipped (#343, #344): separate disc and cinema release calendars; sitting 3
  done.** PR #134, merge `5e570bca`; PR CI 42275791028 all seven (C86/F85+1/W84+2/jobs6). Local,
  from a clean tree: API 2,675 on Postgres (no skips), shared 186, web 843, lint 0 errors (the 11
  warnings as before), C86/F85+1, jobs 6. Production API and web at `5e570bca`, readiness all
  configured. Live read-back: November disc 18 and cinema 79; both people get 6 releases linked to
  film pages; 87 listings not matched yet. No test expectation changed; two typed fixtures gained
  `tmdbId: null`. **An agent slip:** one `cd` into `apps/api` (against AGENTS.md) let autoenv print
  `apps/api/.env`, which holds the live Neon owner URL, into the session transcript; nothing was
  committed or sent elsewhere, and rotating it is Craig's call. The Mac stalled once mid-run
  (memory pressure); one local e2e run failed at start-up when the API was not ready in 60 s, and
  the rerun passed.
- **6 Nov — AC4 shipped (#341, #342): At the cinema, film first, and a page per film.** PR #133,
  merge `5804a87b`; PR CI 42190841726 all seven (C82/F81+1/W80+2/jobs6), main CI 42192850416. Local,
  from a clean tree: API 2,666 on Postgres, shared 183, web 828, lint 0 errors, C82/F81+1, jobs 6.
  Merged after AC3's close-out (`be370cb`), docs only. Production API and web at `5804a87b`,
  readiness all configured. Live read-back: both people get 16 linked films this week, all with
  posters, 92 listings not yet matched (1 waiting for Craig's check) and 24 events; GFT and Vue list
  to 7 Nov, the ODEONs to 12 Nov, the rest the fortnight; Clayface's page has 9 showings, all with
  ticket links. Changed test expectations are listed in the PR; phone rendering is Craig's
  observation.
- **6 Nov — AC3 closed out at Craig's word ("Close AC3 now"), reruns not yet seen live
  (#340).** The first live run (08:01–08:03 UTC) read all nine cinemas and spent 48 TMDB
  requests, all answered, on 18 lookups; the 19th ran out of budget mid-film and retries the
  next run. 16 films linked, 246 showings first run, 1 title to review, 65 lookups queued. Every
  rerun film is still queued, so the rerun filter returns none; the agent recommended holding
  AC3 open until one shows. Two linked showings stay Unclassified, both rightly: Minions &
  Monsters is between first run and rerun, and one Wild Horse Nine row is a stale duplicate
  Everyman re-keyed on 4 Nov.

- **5 Nov — Craig: "Go, rule on" for AC3 (#339).** The famous-classic rule is in: a title matching one
  film with 1,000+ TMDB votes, when every other film of the title (read or not) has fewer than 100,
  counts as agreeing. With it the dry run links exactly the six films Craig saw. Local: API 2,657,
  shared 175, web 804; full e2e Chromium 77 and Firefox 76 + the allowed dictation skip.

- **5 Nov — AC3 built, PR #132 open, stopped at its checkpoint.** #335's identity rule, run
  labels with their reasons, 48 TMDB requests a run, and Craig's review list on Identify films.
  Found while checking the diff: 15 live films held lookups from AB6's narrower rule (5
  ambiguous, 9 single matches, 1 not found), which would have been reused for up to 30 days and
  the ambiguous ones called "no film with this title"; AC3 now looks them up again. Also kept
  unlinked: a double bill or conflict the source flags, and a film not yet looked up. Local: API
  2,653, shared 175, web 804; e2e for the cinema and AC3 specs in Chromium and Firefox. The first
  dry run read AB6's stored links back as cinema ids (3 films); the final one does not.

- **5 Nov — AC2 shipped (#338): Home as one ledger, a featured film and banner T1.** Craig
  picked A, T1 and Feeling lucky in the featured film from side-by-side mock-ups (#337). PR #131
  merge `f7968a71`; CI 42001355662 all seven (the first run failed AA8's private-hero case, which still
  pinned the old image; it now holds T1 at both widths). Local: API 2,635, shared 170, web 796,
  e2e Chromium 75 and Firefox 74 + 1 allowed skip. Changed test expectations are listed in the
  PR. Phone rendering is Craig's observation.
- **4 Nov — AC1 shipped; AC2's picks made (#336, #337):** `GET /api/v1/needs-you` and Home's
  "Needs you" row for everyone (shelf keepers: admins and `MARK_PROFILE_ID`); each item opens
  Loans on that disc's own confirm flow. No migration. Local: API 2,632 on a throwaway
  Postgres, shared 169, web 772, e2e Chromium 71 and Firefox 70 + 1 allowed skip. PR #130 CI
  41858935671 all seven (C71/F70+1/W69+2/jobs6); production API and web at `57afee17`,
  readiness all configured; live read-only re-read matches both people's loans. Craig then
  picked AC2's direction A, banner T1 and Feeling lucky in the featured film from
  side-by-side mock-ups. Phone rendering of the row is an owner observation.
- **4 Nov — the 4 Nov snags reconciled; Group AC drafted (#335):** eight owner points
  checked against the code at production `b6940227` with read-only live reads. Craig
  accepted every recommendation, widening cinema trip invitees to any active profile
  because more people may be onboarded (never guests). #335 supersedes the strict run rule
  of #326/#327/#330. Report `docs/owner-snags-2026-11-04.md`; ledger "Group AC". Docs only;
  no code, data, hosting or credential change; no sitting authorised.
- **4 Nov — final sitting5 Home integration repair accepted:** actual failed main41748981329
  trace plus controlled555px contrast establishes initial stats-layout movement losing the
  native checkbox click; identical-runtime passing af run does not dismiss it. Same branch/
  PR128 repair190906ac guards Home pick/cinema entry using existing cached readiness, no
  extra request/reorder/timer/forced click/changed assertion. Ten clean local/all seven
  manual41753476409 gates pass/API2621/shared167/web757/C70/F69+1/W68+2/jobs6, committed C8/F8.
  Exact API/web/full readiness; both people/themes actual Home hold/release/native-check/
  navigation and16 cinema filters pass,1,617 future/141 groups all Unclassified/New0/Older0.
  No source request/domain write/count change. Final code/docs main CI/deploy stamp PR128.
  Known failures/unproved transport cause and accepted coverage/recurring/device gaps stay
  in reports; standing334 fulfilled, AA10c/other sittings untouched.

- **4 Nov — Group AB sitting5 complete (#327/#330/#334):** AB6 PR125/final354f34c closed
  before separate AB7 PR128/bf70319; production format-code finding corrected on the same
  branch67d22ec after exact full manual CI41746792947, no extra PR or sitting. All ten local
  checks/API2621/no skips/shared167/web757, C69/F68+1/W67+2/jobs6 and18 cinema cases pass.
  Exact API/web/full readiness; both profiles/themes/all16 live filter reads match1,617
  future showings/141 groups, all Unclassified/New0/Older0, partial horizons and nine
  enabled. Human format/screen labels; source data/categories/bookings unchanged, no source
  request/domain mutation/page error. Private profile photos excluded from public evidence.
  Fees0/resources unpriced/next recurring run unproved. Final exact main stamp in PR128.
  All failures and accepted gaps retained in the AB7 report. AA10c/other sittings untouched.

- **3 Nov — AB6 production accepted/shipped PR125,72ff0bd:** all local/exact PR/main seven-job gates; exact API/web/full readiness. Railway63GET/all200/all-nine1838 artifact, exact3mapping import/enable9; core catalogue/diary/auth counts unchanged. Real both-profile/all-filter reads and read/backup credential guards pass. New0/Older1/unclassified remainder and partial horizons retained. Final handoff verification then AB7, no new owner go under334.

- **3 Nov — AB6 fresh all-nine acceptance:** code87af261/full local and seven PR gates; one63GET/all200 pass accepts1843 rows, three corroborated mappings, honest Older1/New0/Unclassified1842. Exact local import/enable rehearsal passes. Existing-job token reference only applied; unrelated API drift remains. Production baseline revision070/112,304,128bytes; no cinema tables yet. Standing #334 continues through disabled deployment/import/enable/read proof then AB7.

- **3 Nov — Verified repair main integrated normally into preserved AB6 (#334).**
  PR #127 code3d71b71/final-main62467f4 closed with all local/PR/main/final-doc gates
  and exact API/web SHA/full readiness. Only STATUS/DECISIONS conflict; retain both
  source/repair histories, no code conflict. Source public-page-first amendment and
  known remaining feature stages accepted under standing completion go. Focused
  integrated verification precedes implementation; no new source/production action.

- **3 Nov — Movie-night click prerequisite shipped, PR #127/3d71b71 (#334).** Controlled
  pre-fix WebKit proves poster height 141→94px (47px); reserve parent 2:3 geometry and
  fit image so error/fallback cannot move click target. New regression and original
  vote/promotion case pass on all browsers; no assertion/timeout/skip waiver. Ten clean
  local commands/API2549/shared159/web737, full local C63/F62+1/jobs6; seven PR CI
  41665030709 jobs including W61+2. Exact production API/web/db ok/five integrations
  verified. Final merged-code/docs CI/deployment proof pending before preserved AB6
  integration. Two probe animation measurements/type narrowing corrected and retained.
  No source/model/production data/config action; standing feature-completion go continues.

- **3 Nov — AB6 report-head CI fails; stop for separate movie-night repair go.**
  Exact 282eb9e/PR CI 41643751573: six jobs pass, C62/F61+1/W59+one failure+2/jobs6.
  WebKit film-page random-pick promotion remains on film page after add click; voted
  title absent from Suggested. Trace records click/no suggestion POST, cause unconfirmed.
  App/shared/hosting code unchanged from prior green a1604e8; affected blobs identical
  to main. No rerun, test waiver or code repair. Full failure artifact and sanitised
  evidence saved. Propose separate fix branch/PR from verified green main, cause/regression
  before minimal repair/full gates/code-only deployment, then normal AB6 integration.
  UNAPPROVED; source build question held. Vue's successful #333 two-GET research remains
  factual evidence, not all-nine acceptance/production permission or a new build go.

- **3 Nov — Vue ordinary anonymous session experiment complete (#333), no implementation.**
  On clean a1604e8/all-seven CI 41611271232, approved two GETs both return 200: public page
  sets session state; same-session 4 Nov response yields 48 sessions/15 films. 481,312 bytes/
  1.454s, no retry/redirect/extra request or cookie/header-value/raw-body storage. Session
  causality remains unproved versus changed time/cache. Three director comparisons support
  later candidate review, but source-specific metadata/mapping/all-nine gates remain unmet;
  all rows Unclassified, old failed artifact unchanged. Report/audit/facts saved. Concrete
  public-page-first build amendment prepared UNAPPROVED; no app/DB/production change or
  other sitting. Stop for that build decision, not another approval of spent research.

- **2026-11-03** — **AB6 approved fresh acceptance read completed; live gate unmet (#332).**
  Clean a038709/all-seven exact PR CI 41550182406 before one bounded pass: 62 GETs,
  12 metadata, 6,135,897 bytes/60.197s. Eight venues/1,800 rows; Vue 3 Nov 49 rows then
  4 Nov 401/host stopped, prefix quarantined. All rows Unclassified, no verified identity;
  three unapproved candidates/one ambiguous/backlog 143. Exact artifact loader refuses
  all-nine import; localhost counts/nine disabled flags unchanged. Complete normalised
  artifact/hash/audit saved. No implementation, production config/data/deploy/import/enable
  or other sitting. Main/production 6d0f676 freshly verified. Two-GET/45-second report-only
  ordinary Vue session proposal saved, UNAPPROVED; stop/re-plan before implementation.

- **3 Nov — AB6 repair integration verified; stop for fresh source acceptance.** Separate
  assistant PR #126 is complete at green production/main 6d0f676. Normal merge 5b02ab8
  preserves both documentation histories; cinema API/shared/hosting/job code unchanged.
  All ten clean checks (API 2,609/no skips/shared 167/web 738), exact local C62/F61+1/jobs6
  and seven-job PR CI 41547976591 (W60+2) pass. Full portable report/evidence saved; final
  documentation-head CI checked in PR #125 before handoff. Draft/all-nine disabled;
  no new source/TMDB request, production action, AB7/AA10c/other sitting. Exact next read
  scope prepared, still unapproved; classification/current-first-run evidence stays open.

- **2 Nov — AB6 resumes after separately approved assistant repair (#331):** PR #126
  merged 7b67375; PR/merged-code 41545752108/final-doc 41545982931 all seven jobs pass,
  exact API/web 6d0f676/db ok/five integrations configured. Main merged normally into
  preserved cinema branch/PR #125. STATUS/DECISIONS conflicts retain both histories;
  app/tests merge without conflict. Full combined-tree verification next; no new source
  pass, production programme/config action or AB7/AA10c/other sitting.

- **2 Nov — Assistant starter prerequisite repair (#331), PR #126, 7b67375.** Original
  main's empty-chat scrolling inserted Latest answer and clipped the click point by 48px;
  browser/event/geometry evidence established before code. Following/latest require
  messages; both new regressions fail before/pass after, original assertions unchanged.
  All ten clean local checks (API 2,549/no skips/shared 159/web 737), local C62/F61+1/jobs6,
  seven exact PR CI jobs (W60+2) and exact code API/web/full readiness pass. Final main/docs
  CI/served proof still required before handoff, recorded in PR #126. Original/probe red
  cases and tooling failures retained in the report. Cinema PR #125 preserved; no source/
  model/live-data/hosting/credential action or other sitting.

- **2 Nov — amended AB6 verified code, unresolved local browser stop:** final 5800f5d
  passes all ten clean checks (API 2,609/no skips/shared 167/web 737), 17 new regressions,
  repeated migration/privilege proof. Exact-code CI 41501937660: all seven jobs pass. Local Chromium
  assistant starter click leaves Mark's draft empty at 375×500; 60 pass/one fail. Firefox
  60 pass/one documented skip, jobs six pass. Local run began 840e44c, before priority
  change; no exact-final local browser claim. Trace preserved, assistant source/test match
  main; cause unconfirmed/no repair/no retry/expectation weakening. Earlier gates were
  superseded for ID/date/priority guards, not counted as final passes. Stop for a separate
  repair scope decision. No live source pass/production action/AB7/AA10c.
- **2 Nov — revised AB6 build accepted (#330), implementation prepared:** Vue two-date
  coverage, bounded cached TMDB candidates and explicit corroborated mapping selections;
  no title/year shortcut, no new table/browser contract/catalogue writes. Source metadata
  survives stable refreshes; conflicts clear grouping; metadata refusals pause automatic
  reads. 56 focused checks/whole-source mypy pass before final title-guard regression;
  full clean gate/CI next. Read-only Railway plan via isolated compatible CLI succeeds
  (0/2/0, token reference plus known drift), no apply. No live pass/production action/AB7.
- **2 Nov — approved free cinema gap investigation (#329):** 13 GETs/634,850 bytes/12.921s
  on 64df306; Vue 2–3 Nov 200/73 showings, 4 Nov 401/host stopped. TMDB FAQ confirms
  £0 non-commercial/attribution basis; three metadata candidates, two corroborated by
  historical Vue director/original-title evidence, no mappings applied. No fresh eligible
  all-nine artifact/current first-run proof. Report and concrete amendment recorded;
  implementation stops for acceptance. Proposed Vue two dates/bounded cached TMDB within
  existing caps/strict categories; existing-job token-reference preparation needs approval,
  actual apply remains separate. No DB/production/config/app changes or AB7/AA10c.
- **2 Nov — approved cinema live dry-run (#328):** 49 GETs/5.06 MiB/55.122s against a
  verified disposable localhost DB; 8/9 venues yield 1,185 dated records, 1,102 future at
  preparation. Vue 401, no retry; all dates partial/unproved complete, all categories
  Unclassified. Exact artifact import refused; before/after counts and disabled flags
  unchanged, no production connection/write/deploy/enable or AB7. Source feasibility
  checkpoint reopened for Vue plus classification; concrete £0 report-only gap plan
  prepared, not approved/run. Existing code and handoff seven-job CI remain green.

- **2 Nov — AB6 code verification green, owner live gate remains:** draft PR #125/code
  483c1f6; all ten local checks, API 2,592/no skips/shared 167/web 737, exact-head seven-job
  CI 41464465764, local Chromium 61/Firefox 60+documented skip/jobs six pass. Migration/
  role privileges/credential withholding/populated rollback refusal/full reversal pass.
  Superseded checks cancelled after reviewed absence-transition fix; final checks restarted
  from clean final code. Final documentation CI evidence in PR #125. No source request,
  production deploy/write/enable or AB7/AA10c/other sitting; next is exact all-nine live
  read scope, with known category/global-identity evidence still absent in saved specimens.

- **2 Nov — AB6 implementation prepared:** five-table programme domain, six HTTP adapters,
  shared-schema authenticated GET, disabled daily child/CLI, conservative disappearance/
  booking rules and architecture map. Forty-three focused real-Postgres checks and eight
  new shared checks pass. Full gate/PR CI next. Saved real metadata currently gives no
  verified run category/global identity; live evidence and later write/enable remain
  explicit stops. Main/production unchanged at 6b4199f; no AB7/AA10c/other sitting.
  Draft PR #125 carries final verification evidence. Review also fixed Unconfirmed →
  Withdrawn on later proved complete absence, including exact dry-run prediction; the
  extended 43-check regression suite passes. Local migration/grant/credential-withholding
  proof, populated rollback refusal and empty full reversal/re-upgrade pass.

- **2 Nov — planning integrated, AB6 starts:** PR #124/main 6b4199f, clean full local gate
  and exact-head seven-job PR/main CI, exact API/web/full readiness verified. AB6 branch
  created from green main; criteria restated verbatim. App implementation starting,
  no live source/write/enable action or AB7/AA10c/other sitting.

- **2 Nov — revised contract accepted (#327):** latest “proceed” clears the full build
  contract/run-category checkpoint. Integrate planning then AB6 → AB7, one PR each.
  Live dry-run/count/write/enable remains separate, seeds disabled. Clean branch and
  c63bc06 main CI preflight verified. Planning gate/PR/integration underway; no app/data/
  hosting change at acceptance. No other sitting.

- **2 Nov — newer/any-older filter requested (#326):** current programmes already include
  new releases. Revise the proposed contract/API to All films/New releases/Older films/
  Unclassified; withdraw the ten-year cut-off. Propose evidenced first UK run versus
  returning films of any age, per-showing category/evidence and explicit unknown counts.
  Definitions/full build approval remain open. No new source request, app/data/hosting
  change or deployment. Document checks pass; application gates not run. No other sitting.

- **2 Nov — revised free build contract ready (#325):** propose original AB6 → AB7/two PRs,
  six HTTP adapters, five programme tables, daily existing-morning-job refresh and explicit
  uncertainty/freshness/horizon/year/navigation rules. £0 data; existing hosting usage
  unpriced, no new service/config/credential. Four local ODEON repeats yield 707 rows,
  667 stable IDs/starts; four missing future Braehead starts remain unexplained. Source/
  JSON/doc checks pass, application/CI/production checks not run. No build/data/hosting/
  recurring/push/PR/other-sitting action. Stop for concrete contract approval, then exact
  production dry-run/write/enable gates. Report/contract and machine audit retained.

- **1 Nov — free source works in the app runtime (#324):** Craig reaffirms £0; paid enquiry
  parked. CinemaTimes yields 869 rows/1–7 Nov across all four ODEON venues, identical local/
  Railway specimens. 34 Kilmarnock official IDs/times match; two title conflicts include a
  double bill. Eight successful GETs plus four What’s On 429s, no retries. No new hosting/
  app/data/config/subscription; full contract/freshness/identity/recurring-cost gates remain.
  Offline audit checks pass; full application/production checks not run. No push/PR.

- **1 Nov — feed research direction (#323):** public documentation compared across six
  candidates; recommend UK Cinema API Lite coverage/evaluation enquiry before signup.
  Price £9.99/month, branch coverage unproved, format omissions/trial billing/retention/
  upstream freshness unresolved. Unsent Markdown/.eml enquiry ready; no contact/account/
  trial/payment/API programme request/VM/app change. Stop at contact/source/build checkpoints.

- **1 Nov — approved replacement reaches source refusals (#322):** full remote sandbox/
  renderer/local-rendering preflight passes, then four ODEON venue GETs return 403, zero
  samples/rows/repeats. One VM/two launches, stopped after 3m31.070s, no running VM/snapshot;
  guard/upload removed. Eight offline checks pass. Raw-log truncation/post-stop exit-code
  gap retained. API c63bc06/readiness unchanged. Source-route checkpoint, no AB6/AB7/AA10c.

- **1 Nov — approved Vercel VM experiment (#321):** Chromium launches with affirmative
  namespace/seccomp status, but my check expects the wrong label and ends before source work.
  One VM/one launch/zero cinema requests, stopped after 4m13.490s, no snapshot/running VM.
  Corrected parser plus negative regressions pass; eight offline checks total. API c63bc06/
  readiness unchanged, no app deployment. Replacement VM needs a new go; no AB6/AB7/AA10c.

- **1 Nov — compatible-runtime planning (#320):** researched a sandbox-preserving Vercel
  VM option after “continue”; exact one-off scope, cost and cleanup proposal saved. Existing
  project/team confirmed read-only; plan/quota/launch compatibility unverified. No VM or
  app implementation, hosting change, production recheck, push/PR or other sitting.

- **31 Oct — isolated hosting approved and tested, startup blocked (#318/#319):** three
  non-root/sandbox-enabled Chromium launches fail before any cinema request. Sandbox
  credentials Permission denied in complete diagnostics; source comparison/two-pass test
  unrun. All temporary services removed within 15m55s/original 30m window; original six
  deployment IDs/API c63bc06/readiness unchanged. Four guard tests pass; runtime test fails.
  Setup/logging/region corrections and actual-bill/cache-purge limits retained in report.
  Stop before further runtime choice/full ingestion contract; no app/recurring job/other sitting.

- **31 Oct — repeat samples and source-only Railway probe (#317):** nine venues retain
  177 unchanged identities/starts; disappeared rows all past. Kilmarnock 34/Silverburn 53
  next-day times. Five programme sources answer from actual Linux runtime; four ODEON pages
  403, one observed anonymous schedule 401; API has no browser. No remote file/DB/config/
  install/service changes. Proposed complete build contract and temporary browser experiment
  saved; hosting/build approval remains pending. Source/document checks only; no app gate.

- **31 Oct — authorised browser comparison obtains the other five venues (#316):** in-app
  browser DOM yields Kilmarnock 15/Quay 28/Braehead 25/East Kilbride 18/Silverburn 25 time
  rows; 111 additional, 226 with the earlier four venues. Normal Chrome/Safari unavailable;
  no production-collector claim. Initial loading/navigation/locator failures and one expired
  control misclassification are preserved/corrected in the report. 110 booking IDs plus one
  explicitly expired/no-link row; sample/document checks pass. No app/hosting/push/deployment.

- **31 Oct — all-nine scraping attempts completed at Craig's explicit word (#315):** real
  times from GFT 20/Vue 31/Everyman 11/Science Centre 53 = 115 rows; four ODEON queue redirects
  and Cineworld schedule 403 remain gaps. Minimal real samples, audit, limitations and revised
  all-nine build prerequisites saved. Earlier Everyman static-load failure, GFT diagnostic
  browser filter limitation and JSON-capture instrumentation race retained, not hidden.
  Sample/document checks pass. No app, job, production write, PR/push/deployment or other sitting.

- **31 Oct — scraping investigation authorised, research complete (#314):** six-family/nine-
  venue policy matrix and exact unexecuted four-request GFT/Science Centre diagnostic saved.
  Vue automated-extraction restrictions found in embedded legal terms; Cineworld/Everyman
  reuse gates confirmed. Science Centre FOI copying clause found with programme-scope caveat;
  ODEON policy access and source permissions remain unresolved. No programme sample, contact,
  app change, PR or deployment. Links-only proposal parked, not approved; document checks pass.

- **31 Oct — sitting 5 retry stops at revised build contract:** verified AB5 accepted/merged,
  clean local/remote main c63bc06 and green exact-head CI 41207241130. No AB5 report decision
  remains, but AB6/AB7's build gate is unresolved. Prepared an unapproved concrete proposal
  for one AB6 nine-venue official-links screen and AB7 deferral; ledger and application
  unchanged. Document checks only; no provider request, deployment or other sitting.

- **31 Oct — AB5 report complete, sitting 4 closed:** owner accepted report complete /
  programme feasibility unproven (#313); PR #123 merged b9f7dd7 after exact-head seven-job
  CI 41205867259. API/web served b9f7dd7 with db ok/all readiness integrations configured.
  Ledger/architecture/handoff updated. Original real-programme evidence remains unmet,
  explicitly excluded only from report close-out; failed one-read sample and earlier
  Firefox CI timeout retained. Final documentation head follows normal exact-head main
  CI/version/readiness verification recorded in PR #123. No app build, source retry,
  purchase, next sitting or AA10c.

- **31 Oct — AB5 final report accepted (#313):** Craig replied “accept” to report complete /
  programme feasibility unproven, preserving failed/unavailable evidence and excluding
  ingestion/next sitting. PR #123 merge waits: run 41203387374 failed Firefox offline
  replay's Search title tab click; earlier run 41203332844 passed. Fresh CI required;
  no assertion/timeout/test change or claimed fix.

- **31 Oct — AB5 finalisation requested:** prepared explicit report-acceptance exception
  in docs/reviews/ab5-finalisation-2026-10-31.md, added all nine researched official
  programme targets to the report, and opened PR #123. One owner decision pending:
  finish the report with original programme evidence explicitly unmet. Normal PR CI is
  running; no merge, retry, next sitting or implementation before the relevant gates.

- **31 Oct — AB5 owner picks recorded; approved sample returned 403:** Craig chose free
  official programme links, Film first, all nine venues retained. One exact approved
  historical archive GET attempted at 12:39 UTC, HTTP 403, zero rows, no retries/alternate
  request. No paid source/build/ingestion/sitting 5/AA10c approval. Report/audit updated;
  original programme evidence remains unmet and AB5 remains open.

- **2026-10-31** — **AB5 sitting 4 public research/report delivered; owner stop.** Nine
  identities supported; UK Cinema API Lite £9.99/month candidate, Pro £49/month for
  formats/accessibility. Zero approved venue specimens, independent coverage unresolved.
  Report and two illustrative phone concepts saved; source/cost/coverage/concept picks
  and exact one-file historical specimen approval pending. No live integration/sample,
  account/purchase, app/data/hosting change, main push or deployment. AB5 remains open;
  sitting 5 and AA10c excluded. Source/tool failures retained in the report.

- **31 Oct — AB4 production iPhone accepted; sitting 3 complete:** Craig confirms original MCU Archive/Search sharp in both themes and keyboard normal after loading the production repair. Re-add launch/resume/no-problem acceptance already confirmed; no launch code repair. PR #122 df6824a, final PR CI and main df6824a/e04ba53 all seven jobs pass, exact API/web SHA/full readiness and read-only bootstrap smoke verified. Ledger/architecture/owner records closed; final close-out docs retain exact-head CI/readiness requirement. Sitting 4 and AA10c not started.

- **31 Oct — AB4 code released, production-phone after open:** exact-head PR CI 41150581181 passes all seven jobs at df6824a; PR #122 fast-forward merged/pushed to main, auto-builds ready. API/web exact merged SHA and all readiness fields pass at 00:47 UTC; read-only login/bundle smoke passes without API writes. Native sample preview and re-add launch/resume already accepted. Requested production Archive/Search/both themes/keyboard; AB4 remains unstruck until observed. No sitting 4 or AA10c.

- **31 Oct — AB4 launch resolution confirmed (#310):** Craig says yes to cold-launch Home, resumed Home and no login/sync/notification problems after the approved re-add. Native repaired sample preview appearance/keyboard already accepted. No navigation repair; original bundle/internal-target limitation retained. Pre-release main/production/Vercel target rechecked; final accumulated-docs exact-head CI and approved-code release precede the production-phone after checkpoint.

- **31 Oct — AB4 re-add overall report positive:** Craig answers “all looks fine” to the approved comparison. Requested one clarification of cold-launch Home, resumed Home and no login/sync/notification problems, without repeating tests or reinstall. Do not infer named page results yet; no release or new code.

- **31 Oct — AB4 original installation comparison approved (#309):** Craig chose “Approve removal/re-add comparison” after the fresh online/no-local-work report and explicit PIN/push/cache costs. Prepared owner steps for one original-MCU reinstall from the production root, cold launch and normal resume. Results remain pending; no code change, merge, deployment, sitting 4 or AA10c.

- **31 Oct — AB4 original-app preflight:** Craig confirms Home resumes after switching apps and no pending/blocked changes, unfinished forms or Move tray contents while online. Public manifest still starts at /; web serves f341d10. Cold launch remains Archive; retained old target remains an unproven explanation. Prepared the exact removal/re-add comparison with local-state/PIN/push costs, awaiting owner approval. No removal, source change, merge or deployment.

- **30 Oct — AB4 native preview observations confirmed:** Craig confirms Home Screen: yes and normal Search keyboard after reporting Archive/Search sharp in both themes. Original-app normal resume and fresh online/local-state checks requested before any separate re-add decision; no removal, merge or production deployment. Evidence-only documentation remains local pending owner checkpoints.

- **30 Oct — AB4 owner reports all four actual-app preview states sharp:** Craig replies “all are sharp” to Archive/Search in both themes. Record all four appearance observations, with explicit Home Screen status and keyboard still unanswered; original MCU stays installed. Verified review head 97b36e4 / CI 41044309324 passes all seven jobs; full and focused results plus both corrected readiness failures remain in the audit. Documentation only, held locally at the owner checkpoint; no product change, production release, removal/re-add, AB4 completion, sitting 4 or AA10c.

- **30 Oct — AB4 cross-engine checks pass; existing offline test readiness corrected:** 14bfbb1 CI 41042161988 passes all nine AB4 browser cases but fails the Chromium lost-answer offline test: immediate queue read [] before async IndexedDB persistence; later snapshot already shows Show change (pending > 0). Added an exact-state wait before retaining the original queued-state assertion, all lost-answer/copy-count checks and timeouts/retries/skips unchanged. No offline app-code change. Focused AB4/offline and final corrective full CI follow; retain red history and stop after a third E2E failure, never rerun to fish for green. Phone/launch acceptance and production hold remain.

- **30 Oct — AB4 final-head WebKit setup race stopped:** d8fb9cd CI 41039699513 failed the new non-Apple standalone case at page.reload (Frame load interrupted); earlier 90dc73d run 41039099660 passed all seven jobs. Trace retains initial auth/lazy Home graph still in flight when test reloaded. Added a visible real-Home prerequisite before that first reload, with no app change, expectation/timeout/retry/skip change; focused verification and exact-head CI follow. Failure is not hidden by the earlier pass; phone/launch checkpoints and production hold remain.

- **30 Oct — AB4 approved repair verified locally; actual-app preview checkpoint:** shared 32px header/Search clearance implemented at 4f2a12b after exact owner approval (#308). Ten-command clean gate passes; API first skipped 9 socket-host-guarded cases, then all 2,549 pass on verified disposable localhost without changing guards/tests; shared 159/web 736 and E2E types pass. Actual compiled-app preview AB4-3 uses read-only sample endpoints, no live account/collection; protected dark/light geometry/focus, worker reload and read/write isolation smoke pass, final dpl_EcQczpRG6CkZq1g5r6maaek4pFZE READY. Production remains f341d10/full readiness. Chromium 61/Firefox 60 + documented dictation skip/jobs 6 pass; draft PR #122 carries exact-head CI; actual iPhone/launch acceptance remains separate; no production merge, original app removal, AB4 completion, sitting 4 or AA10c.

- **30 Oct — AB4 exact 32px repair approved (#308):** Craig selected Approve 32px repair, including older Apple standalone phone-layout scope and screen-space cost. Implemented one shared safe-area clearance for header/Search, tagged before React mounts; no navigation/status metadata/API/schema change. Focused browser geometry/focus checks and full verification in progress. Real-phone after/light/Search and Archive-launch/re-add checkpoints remain open; sitting 4/AA10c excluded.

- **30 Oct — AB4 clearance measured, repair checkpoint prepared:** Craig reports 32px from AB4-2. Saved concrete header/Search proposal with Apple standalone/phone-layout/non-zero-top-inset targeting, explicit older-Apple scope and 32px content cost; no app code until owner approval. Light/Search/full-app after remain unconfirmed, and Archive launch remains separate from repair/re-add approval. Fresh fetched main/latest CI/API/web exact f341d10/full readiness green. Documents only, no new diagnostic or production deployment, app gate, PR or push; sitting 4/AA10c excluded.

- **29 Oct — AB4-1 standalone reproduction confirmed; AB4-2 measurement ready:** Craig reports Home Screen: yes and Relative/Sticky/Fixed all blurry; prior all-sharp/no result was not standalone. Fresh installed sample reproduces without MCU data/cache; positioning does not remove the effect on this phone. Built isolated 0–48px clearance test AB4-2; 14 desktop value/theme combinations, controls/Search/geometry and protected preview/manifest checks pass. Preview dpl_62BHZu2cktSq22iSTf3dtgjkxrmk READY, temporary link in chat; project settings and production f341d10/readiness unchanged. Await smallest sharp clearance before proposing app repair; no production/app change, sitting 4 or AA10c.

- **29 Oct — AB4 diagnostic mode corrected; launch comparison confirmed:** Craig says AB4 Test panel Home Screen: no, so the earlier all-sharp modes were browser-only, not a failed standalone reproduction. Corrected the current diagnosis/next step; proper Open as Web App installation and Home Screen: yes precede interpreting the test. Real MCU returns to Archive even after leaving it on Home before swipe-away/reopen. No product repair or new deployment; sitting 4/AA10c excluded.

- **29 Oct — AB4-1 owner result: “sharp for all”:** Relative, Sticky and Fixed all reported sharp; the diagnostic baseline did not reproduce MCU blur, so it does not justify a positioning repair. Asked for its Home Screen status-panel value and original MCU Home → swipe away → reopen destination. Actual test mode/theme, installed bundle and cause remain unverified; no app repair, new deployment or acceptance claim. Sitting 4/AA10c excluded.

- **29 Oct — AB4 iOS/Safari comparison and controlled diagnostic:** Craig confirms iOS 27.0.1 and sharp dark header in Safari versus blurred installed app. WebKit source excludes relative bars from fixed/sticky edge classification; exact phone mechanism still needs a controlled comparison. Built sample-only AB4-1 with three equal-height header modes, both themes/Search; six desktop geometry combinations and protected preview/manifest checks pass, no phone clarity claim. Preview dpl_9nYYXk3kta54rvg2CH6Vs3bmeHSQ READY; temporary share link in chat. One CLI --skip-domain rejection corrected while retaining preview target; original failure retained. API/web f341d10/full readiness and project configuration unchanged. Await phone result, then cause/repair checkpoint; no production repair, sitting 4 or AA10c.

- **29 Oct — AB4 screenshot received and inspected:** dark Archive, Search closed, title/icon and upper avatar softened while system icons/list are sharper. Unmodified personal image retained in gitignored scratchpad; fingerprint and source research recorded in the checkpoint report. Current source declares no header blur, but that and peer iOS 27 reports do not prove this installed device’s cause. Asked for exact iOS and same-phone dark Safari comparison before any repair. No product change, gate, push or deployment; sitting 4/AA10c excluded.

- **29 Oct — AB4 owner evidence extended:** Craig reports reopening reaches Archive, dark theme, blur always visible. Source history confirms AA1 changed manifest /movies → / on 23 Oct, consistent with an old installation target but not proof of this device’s retained state. Screenshot, exact installed/iOS versions and separate resume/Search comparisons remain open; no cause or repair established. Documents only; sitting 4/AA10c excluded.

- **29 Oct — Group AB sitting 3 authorised; AB4 device checkpoint open:** clean fetched main `f341d10`, all seven main CI jobs (40891874070) and exact public API/web SHA/full readiness verified; manifest starts at /. Craig reports Home Screen app, iPhone 16 Pro Max, “latest ios” without exact version, not re-added since launch change, blur just below clock/battery area. Installed version, theme/Search state, cold-launch/resume comparison and image remain missing; cause unestablished, no repair proposed. Documents only on `fix/ab4-iphone-diagnosis`; no AB4 full gate, push, PR or deployment. Resume at affected-device evidence, not sitting 4 or AA10c.

- **29 Oct — Group AB sitting 2 complete, AB3 live:** four pre-build picks approved (#306); PR #121 (`5cfa467`), clean full local gate (2,549 API/no skips, 159 shared, 736 web), Chromium 58/Firefox 57+existing skip/jobs six, exact-head seven-job PR and merge CI including WebKit 56+two existing skips. Production API/web exact merge/full readiness/401 and credential-safe live grant/preference/category readback passed. Zero initial receipts/events; no production test addition/push. Genuine Mark-add/Craig-phone receipt remains owner acceptance. Every failure retained in the verification report. Stop before sitting 3 and AA10c.

- **29 Oct — Group AB sitting 2 preflight; owner checkpoint, no implementation:** Craig authorised AB3 with explicit stops. Clean main `588e552`, latest CI 40858327603 successful, exact production API/web SHA/full readiness verified. Read-only profile query confirms stable Mark UUID. Saved four concrete picks, including additive retry ID/receipt proposal needed by lost-response safety, in `docs/reviews/ab3-owner-checkpoint-2026-10-29.md`. Documents only on `feat/ab3-mark-additions`; no full AB3 gate, PR, migration, deployment, live write or push. Resume after picks, not sitting 3 or AA10c.

- **29 Oct — Group AB sitting 1 complete after approved separate race repair:** PR #120 (`bf0eb36`), all clean local/PR/merge gates and exact API/web SHA/full readiness. First seeding now serialises per night; deterministic commit/rollback tests and unchanged invite pushes pass. The unrelated first local shop-alert timeout and passing timed diagnostics remain recorded with cause unconfirmed. Original planning history preserved; AB1/AB2 approved checkpoints honoured. Stop before sitting 2 and AA10c; phone and AA10b owner checks remain open.

- **29 Oct 2026** — Craig approved the separate movie-night seeding-race repair, deterministic concurrency regression and full gates. Preserved local handoff 5a1ccad on fix/movie-night-seeding-race; no schema/API change or broader sitting approval. Plan/evidence: docs/reviews/movie-night-seeding-race-2026-10-29.md.

- **29 Oct 2026** — **Final AB2 close-out blocked on CI 40793684816.** Six jobs passed; existing Chromium invite-push case failed. Artefact proves concurrent candidate/Send shortlist seeding caused a uniqueness violation and HTTP 500 before notification delivery. All AB2 cases passed in all engines. No gate weakening, skip or re-run; separate serialisation/concurrency-regression fix proposed for Craig's go under group-start's red-CI stop. Diagnostic handoff local only. Sitting 2/AA10c remain excluded.

- **29 Oct 2026** — **AB2 shipped; Group AB sitting 1 complete.** PR #119, merge `c187ed7`; owner-approved Summary cards/wording and exact owned-watch stats contract (#303), full clean local gate/E2E and seven-job exact-head PR/main CI (40791938628). API/web exact merged SHA/full readiness and read-only live count comparison passed. No migration, re-price, history write or provider/model call. All repairs in the AB2 verification report. Sitting 2/AA10c not started; owner phone/value checks remain.

- **28 Oct 2026** — **AB2 built to approved Summary cards and exact contract.** Clean 8e61dd6: all ten checks passed (2,523 API/158 shared/732 web, no API skips); full Chromium 54/Firefox 53 plus existing skip/cron six passed. Read-only current-live comparison agrees at Craig 482 and Mark 878 of 1,903, diary 500/879 unchanged. PR/merge/production proof next; sitting 2/AA10c excluded.

- **28 Oct 2026** — Craig approved AB2 Summary cards/wording and the exact ownedWatchedMovies contract in chat. Recorded #303 and concrete build plan before code; no broader sitting or data-write approval.

- **28 Oct 2026** — **AB2 review delivered; build stops for two owner picks.** Summary cards
  (recommended) and Plain rows have phone-size light/dark previews and a read-only live
  snapshot. Exact one-field stats proposal preserves whole-diary history and treats an absent
  older field as unavailable. Prototype checks passed, including narrow layouts, carousel,
  full breakdown, per-person examples and older responses. No product implementation or
  AB2 push/merge/deploy. AB1 final main `86e7d56` has seven-job CI and exact production proof.
  Sitting 2 and AA10c remain excluded.

- **28 Oct 2026** — **AB1 shipped; AB2 owner checkpoint next.** Planning PR #117 preserved
  all three approved commits; PR #118 (`ad2c992`) fixes false identification attention and
  destinations without deleting evidence or fabricating a daily check/push. Clean full local
  gate/E2E, seven-job PR/main CI and exact API/web SHA/full readiness passed. Live read-only
  comparison is 0/0/0 despite the saved historical 1/48. The complete failure/repair record is
  `docs/reviews/ab1-verification-2026-10-28.md`. AB2 requires layout/API approval before build;
  sitting 2 and AA10c remain excluded.

- **28 Oct — Group AB grouping approved (#301):** Craig confirmed the five-sitting grouping and requested model/effort for each. Preserved settings: sittings 1–4 Opus 5 high / GPT-5.6 Sol High; sitting 5 Opus 5 xhigh / GPT-5.6 Sol Extra High. Plan lists each separately with five copy-ready prompts. Detailed owner picks and all execution go decisions stay open. Documentation validation only; no implementation, push, merge or deploy.

- **28 Oct — Group AB proposed at Craig's request:** seven batches/five separately authorised sittings, canonical ledger criteria/models/efforts and a phone-readable plan. Home corrections share sitting 1; notifications and iPhone diagnosis stand alone; cinema feasibility precedes conditional ingestion/screen builds. Owner stops cover design/API, event/preference/migration, real device and source/coverage/cost/build contracts. No implementation, provider research, app gate, push, merge or deployment; documentation checks only. AA10b/AA10c and existing device checkpoints preserved. Wait for grouping approval and a named sitting's go.

- **28 Oct — eight new owner snags reconciled:** report `docs/owner-snags-2026-10-28.md`, source/live SHA `3e07c19`, green main CI 40663082493 and db ready. Read-only application functions prove false identification attention (1 + 48 reported; actionable queue/doubts both 0). Owned watched: Craig 482 and Mark 878 of 1,903; existing diary totals 500/879. No collection-add push sender; descriptions/charts exist, charts collapsed; iPhone launch/top bar remain open despite live `/` manifest and opaque header CSS. Nine cinema venues captured, source feasibility not researched. Focused 42 tests passed with harness warnings; full gate/E2E/phone checks not run. Documentation only; no build, provider call, live write, push, deploy or sitting 6. Full proposed run needs Craig's go.

- **28 Oct — Group AA sitting 5 complete:** AA9 shipped in PR #116 (`aecdf8d`) after Craig's two picks (#300), following AA3's separate review/build/close-out. Final clean gate: API 2,492 (zero skips), shared 157, web 728; local Chromium 47, Firefox 46 plus documented dictation skip, cron six. Final PR CI 40584011191 and merge CI 40661157229 passed all seven jobs, including WebKit. Exact production API/web merge SHA, full readiness and served assistant bundle verified. The deletion/unmount regression was reproduced and fixed before merge; every repair is retained in the AA9 report. Real-phone/live-AI and AA10b owner checks stay open. No sitting 6.

- **27 Oct — AA9 review checkpoint:** AA3 final docs head `b904457` passed all seven jobs (40535930619, one same-commit infrastructure restart) and exact production API/web SHA/full readiness. Started a separate AA9 review branch, wrote the assistant report and three interactive layouts, and confirmed the blank landing condition with the installed query library. Current-app phone browser proof was blocked by the in-app browser; local fixture HTTP/CORS/readiness passed, no bypass or live provider call. Mock-ups and local interactions checked at 320/375 px; prototype repairs and all limits are in the report. Stopped for two picks before any assistant build plan/code; no sitting 6.

- **27 Oct — AA3 shipped:** PR #115, merge `1c73d90`; five collection metrics, direct physical/overlap counts and expandable breakdowns (#299). Clean local gate (2,491 API / 157 shared / 708 web), all seven exact-head PR/merge CI jobs, API/web exact SHA and full readiness passed. Read-only production counts agreed; no live write/provider call. Full failure/repair record and fixture screenshots in the AA3 verification report. AA9 review next after final docs proof; owner phone checks and AA10b remain open; no sitting 6.

- **27 Oct — AA3 picks and build plan:** Craig selected Compact summary, approved the corrections, and retained watched/identified with clearer definitions. Recorded #299 and wrote the build plan plus selected five-number mock-up. Proposed two additive counts in the existing stats response, preserving old fields and handling deployment skew without invented zeros. Stopped before product implementation under Craig's data-shape rule; no migration, data write, re-price, provider call, merge or deploy. Existing main `c454518` remains green. Full implementation gate not run; AA9/sitting 6 not started.

- **27 Oct — AA3 review checkpoint, Group AA sitting 5:** Craig authorised AA3 → AA9 with a stop after each review before build planning; sitting 6 excluded. Verified clean current main, seven-job CI 40480668409 and exact API/web baseline SHA `c454518` with full readiness. Wrote the collection review and three interactive layout mock-ups. Fresh read-only counts proved the 134 physical/download overlap, 500 diary versus 482 owned watches for Craig, and 879 versus 878 for Mark. No product change, provider call, live write, build plan, close-out or deployment. AA3 remains open awaiting three picks; AA9 has not started. Full local implementation gate deferred to an authorised build.

- **27 Oct — AA11 close-out completed after both navigation repairs.** PR #114 (`0b4a416`), seven green PR and merge jobs (40414279164, 40479165450); ten local commands, Chromium 38, Firefox 37 plus documented dictation skip, cron six. Exact API/web merge readiness and four-loan/read-role preservation verified. Earlier failures retained in the report. Sitting 4 complete; sitting 5 not started; phone observations remain owner-only.

- **26 Oct — AA11 second CI stop.** Login repair PR #113 passed seven jobs and shipped. Merge CI 40409200298 then failed Firefox's unchanged offline lost-answer case at initial film navigation (`NS_BINDING_ABORTED`), before replay. All loan/sign-out cases passed. Production exact `65abd7e`, full readiness and four-loan/grant preservation verified. Handoff local only; no rerun, no offline-test edit, no sitting 5. Wait for Craig to resume.

- **26 Oct — AA11 shipment verified before the second CI stop.** PR #113 (`30f3607`), seven green PR jobs (40407597236); all ten local checks, Chromium 38, Firefox 37 plus documented skip, cron six. Exact API/web merge readiness and four-loan/read-role preservation verified. Prior WebKit failure retained in the report. Sitting 4 close-out was subsequently blocked by merge CI 40409200298; sitting 5 not started. Owner phone observations remain open.

- **26 Oct — Final AA11 close-out stopped on red CI after shipment.** PR #112 and merge CI
  green; API/web serve `0d757ed` ready, all four old loans preserved. Final documentation CI
  40390928359 failed on WebKit's internal navigation error opening You in the unchanged
  sign-out case. Loan cases pass in all three browsers. Honoured group-start's CI-red stop;
  downloaded evidence and saved a local-only handoff. No retry or sitting 5 work.

- **26 Oct — Group AA sitting 4 complete.** AA11 PR #112 merged `b1075ec` after the approved
  story, narrow route-inventory gate and resumed browser verification. Full local/seven-job
  CI gates green; exact API/web merge SHA, readiness and all four existing loans/places
  preserved. Read-role grants and withheld credentials verified. Earlier browser failures
  fixed with behaviour assertions retained. No sitting 5 work or synthetic production writes.

- **26 Oct — AA11 built, not shipped; stopped at the group command's three-attempt limit.**
  Story and one pinned route approved before implementation. Local API 2,480 passed / 9 known
  skips; types and focused UI green. Browser reached request push, handover and return, then
  failed selecting the shelf Section by exact label. Full gate and close-out incomplete.
  Existing branch retained; four production loans unchanged/Out. Sitting 5 excluded.

- **26 Oct — AA7 final proof complete; AA11 story prepared, waiting for Craig.** Final main
  `d19b7d8`, CI 40304689184, all seven jobs green; both production hosts exact SHA and full
  readiness. New local AA11 branch holds only story/checkpoint docs. Read-only preflight:
  four loans, all out. Story separates needed-by from return-due, leaves lent date unset
  until handover, and keeps the four loans out. No AA11 code/migration/live write, no sitting 5.

- **26 Oct — AA7 shipped (`e6e5e16`, PR #111); AA11 story checkpoint is next.** Local gate:
  API 2,473 plus nine documented Unix-socket import-guard skips, shared 155, web 693;
  Chromium 37, Firefox 36 plus its dictation skip, jobs six. All seven PR CI jobs passed.
  API/web exact merge SHA and complete readiness verified. Local photo reversal/grants and
  credential-withholding checks passed; real-phone selection remains unverified. The prior
  rendering failure was a URL-constructor test stub, corrected after Craig resumed. Migration
  formatting was fixed; connector PR creation 403 used the configured gh CLI. AA11 awaits
  story sign-off, and sitting 5 is unstarted.

- **26 Oct — AA7's two private photo routes approved and recorded.** Updated only the
  pinned path inventory and generated OpenAPI description; no existing path changed.
  All 16 health/snapshot tests passed. AA7's debugging stop remains in force; no push, PR,
  merge or deployment. AA11 and sitting 5 unstarted.

- **25 Oct — Group AA sitting 4 stopped during AA7 (unshipped).** Five new API tests pass
  on disposable Postgres; migration 068 applies. Web typecheck fails on activity's absent
  actor id; two avatar tests fail, reproduced over three runs. Stopped under group-start's
  three-attempt rule. Two-path inventory approval pending. Full gate/e2e/CI/production
  unrun. AA11 and sitting 5 unstarted. Evidence: `docs/reviews/aa7-verification-2026-10-25.md`.

- **25 Oct — AA6 shipped and sitting 3 complete** (PR #110, `54dbc07`): Feeling lucky on Home and a night, no repeat within a run, personal unwatched pool and vote-preserving suggestion promotion. PR CI 40229655987 all seven green; API/web exact merge SHA and full readiness verified. Route-list addition owner-approved. AA4/AA5 stay closed; sitting 4 not started.

- **25 Oct — AA6 route-list decision approved:** Craig approved adding only `/api/v1/feeling-lucky` to the pinned route set and said continue. Existing assertions remain intact; the full API gate is rerunning before PR/CI/deployment. Sitting 4 remains unauthorised.

- **25 Oct — AA6 implemented, owner decision pending:** one-film draws on Home and a night, per-run exclusions, personal unwatched filter and vote-preserving suggestion promotion. Shared 154/web 688, lint/types/build, Chromium 36, Firefox 35 plus documented skip, cron six pass. API 2,467 passed, nine local skips, one expected-route inventory failure. Exact one-path allowlist addition awaits Craig; no PR/CI/deploy. Existing branch retained; sitting 4 untouched.

- **25 Oct — AA5 shipped** (PR #109, `8f47f39`): personal film details, suggestion metadata and bounded daily IMDb cache in the existing nightly job. CI 40210873854 all seven green; production SHA/readiness and migration/role checks passed. First live scores await the scheduled job. AA6 next; no sitting 4.

- **25 Oct — AA5 implemented:** personal history, owned-copy places, external-film metadata and bounded IMDb refresh in the existing nightly job; local gate verified, PR CI and production verification next.

- **25 Oct — AA4 shipped** in PR #108 (`6e9629d`), PR CI 40203779045 all seven jobs green. Railway and Vercel serve the merge SHA; readiness is db ok and every integration configured. Read-only production checks prove migration 066, unchanged unplanned nights and both roles’ planned-time grant with invite-token refusal. AA5 → AA6 next; stop before sitting 4.

- **25 Oct — AA4 implemented for authorised sitting 3:** local API retry 2,435 passed, 9 Unix-socket collection-import skips; shared/web 154/680 passed; Chromium 33, Firefox 32 (one documented dictation skip), jobs 5 passed. Migration 066 reverses to base and re-upgrades; both read-only roles gain planned time and remain unable to read invite tokens. Final 3-case Chromium pass passed; PR CI and deployment pending. AA5/AA6 unstarted; no sitting 4.

- **2026-10-25 (AA2 portrait refresh, owner-authorised)** — The dry run read TMDB only and proposed 0 creates, 39 metadata updates and 0 removals, with 1 unchanged set and 0 errors. Craig authorised that exact write; it applied the same counts. Read-only production evidence then found 40 completion sets and 40 non-null `personProfilePath` values, refreshed from 13:39:28 to 13:39:54 UTC. No eBay call was made. AA2's headshot criterion is met; AA10b remains open and sitting 3 has not started.
- **2026-10-25 (AA2 portrait metadata fix, PR #107)** — `98a04ed` makes completion-set refreshes update stored metadata whenever the TMDB answer differs, even with the same title and membership; its Postgres regression starts with a cleared portrait and requires exactly one metadata-only update. Local API 1,595 passed with 846 expected database skips; web/shared 676 passed; lint, type checks and production build passed. All seven PR jobs passed. The first post-merge E2E run had one Chromium timeout waiting for an existing movie-night control; its Firefox equivalent passed and WebKit's documented skip remained. One full CI retry passed all seven jobs. Railway and Vercel both serve `98a04ed`; readiness is `db: ok` with every integration configured. The live refresh is still a new owner checkpoint; no eBay call was made. AA10b remains open and sitting 3 has not started.
- **2026-10-25 (AA2 live completion-set refresh, owner-authorised)** — The required dry run made live TMDB reads only and reported 1 create, 1 remove, 39 unchanged and 0 errors. Craig authorised that exact write; it completed with the same counts and 0 errors. Readback found 40 sets and 40 new `last_refreshed` timestamps, but only 1 stored `personProfilePath`. AA2's refresher updated metadata only when a set's membership changed, so the 39 unchanged rows still show initials. Do not claim the headshot criterion or re-run the live refresh until the narrow metadata fix is deployed and Craig authorises a new live run. No eBay call was made; AA10b remains open and sitting 3 has not started.
- **2026-10-25 (AA2 shipped, Group AA sitting 2)** — [PR #105](https://github.com/CraigR973/mcu-app/pull/105) merged as `836df95`: Needs attention now opens the repair screen for every actionable check and gives owner guidance for server-only work; Recent activity moved from Home to You; Best discs names the strongest stored picture, sound or extras score and expands to show its sub-scores; and completion sets separate missing films from owned ones, link each missing film to TMDB and show the shared Wanted state. The refresh that stores optional TMDB person portraits was not run: it remains Craig's separate live checkpoint. Local API 1,595 passed with 845 expected Mac database skips; web/shared 676 passed; lint, type checks and builds passed. All seven PR and postmerge CI jobs passed, including Postgres 17, image boot, Chromium, Firefox, WebKit and jobs. Railway and Vercel both serve `836df95`; readiness is `db: ok` and every integration is configured. AA10b's re-price remains open. Sitting 3 has not started.
- **2026-10-24 (security fix, PR #106)** — The dependency audit newly reported Zod's high-severity memory-exhaustion advisory. Zod moved from 3.25.76 to 4.6.7 in the web and shared packages; explicit string keys preserve every record schema, and the API/web contract guard now uses Zod 4's schema definitions. Local API 1,595 passed with 845 expected Mac database skips; web/shared 826 passed; lint, type checks and builds passed. All seven PR jobs passed, including Postgres 17, image boot, Chromium, Firefox, WebKit and jobs. Railway and Vercel both serve `900290b`; readiness is `db: ok` and every integration is configured. AA2 remains unmerged and its live completion-set refresh remains Craig's checkpoint.
- **2026-10-23 (AA8 shipped, Group AA sitting 2)** — [PR #104](https://github.com/CraigR973/mcu-app/pull/104) merged as `6b039bf`: the original screen-print emblem now appears at app scale in the top bar, sidebar and loading screen while the 16 px favicon and notification badge remain vector. Home shows the five-image MARKS banner only after bearer-token authentication; its photo files no longer ship as public Vercel assets. The browser proof passed at 375 px and 1,280 px. Local API 1,595 passed with 845 expected Mac database skips; web/shared 672 passed; Chromium 32 passed, Firefox 31 passed with its documented speech skip, and jobs 5 passed. All seven PR and postmerge CI jobs passed, including WebKit. Railway and Vercel both serve `6b039bf`; readiness is `db: ok`, every integration is configured, and anonymous artwork access returns 401. AA10b's re-price remains open; AA2 is next and its live completion-set refresh remains Craig's checkpoint.
- **2026-10-23 (AA1 shipped, Group AA sitting 2)** — [PR #103](https://github.com/CraigR973/mcu-app/pull/103) merged as `4cc207d`: the PWA starts on Home after each iPhone removes and re-adds it; the dark top bar matches the page with a clear lower rule; Home no longer shows Top rated, labels Best discs accurately and links to the Archive; film tabs fit at 375 px; and Where to watch starts with owned copies. Local API 1,593 passed with 845 expected Mac database skips; web/shared 673 passed; lint, type checks and production build passed. Chromium, Firefox and jobs passed locally; Mac WebKit is unavailable. All seven PR and postmerge CI jobs passed, including WebKit. Railway and Vercel both serve `4cc207d`; readiness is `db: ok` and every integration is configured. AA10b's re-price remains open; AA8 is next, and AA2's live refresh remains Craig's checkpoint.
- **2026-10-23 (AA10b owner pass started; after-total pending)** — Craig pressed **Home → Collection value → Update values** once. Read-only production queries found one AA10b admin run, `budget_spent`: 748 calls, 675 priced pairs, 73 not priced, 0 failed, 719 remaining. A separate read-only query matching Home's effective-value rule found 1,469 physical discs, 1,314 priced, 0 sales-backed and £15,961.05 total. This is interim against the £16,867.11 before total. The scheduled valuation job runs on 1, 2, 15 and 16 of each month at 04:00 UTC, so its next continuation is 1 Nov, with 2 Nov available if needed. Do not press again or close AA10b until the final readback.
- **2026-10-23 (AA10b code shipped; owner checkpoint open)** — [PR #101](https://github.com/CraigR973/mcu-app/pull/101) merged as `deccd87` after the separate browser CI timeout repair, [PR #102](https://github.com/CraigR973/mcu-app/pull/102) (`2df5778`). The used Buy It Now lower quartile includes postage; every eBay find, New included, needs to be at least 10% under the disc's used figure. Earlier eBay finds remain stored but are withheld until re-judged. The owner-started re-price covers every existing film-format pair and continues within the 750-call daily share. Local API 1,593 passed with 845 Mac database skips; web/shared 671 passed; lint, type checks and builds passed. All seven PR and postmerge jobs passed, including Postgres 17, image boot, Chromium, Firefox, WebKit and jobs. Production API and web serve `deccd87` with `db: ok` and all integrations configured. No AA10b live re-price was run; Craig's before/after Home total remains open.
- **2026-10-23 (CI gate repair before AA10b)** — The docs-only main run at `92c494d` hit its 40-minute E2E job limit while Ubuntu was still downloading Playwright dependencies; the rerun was cancelled after the cause was confirmed. PR #102 raised only that job limit to 90 minutes, kept all browser cases, and passed the full gate. Main's exact `2df5778` run and production SHA/readiness also passed before AA10b was merged. AA10b's first Postgres run found six failures (owner-run gate fixtures, a legacy shop reference, and an old deal freshness fixture); its second found one invalid scaled-value test fixture. The third passed without relaxing the gate.
- **2026-10-22 (AA10a first live pass, owner checkpoint cleared)** — Craig pressed Home's
  **Start used-sale tracking**. Read-only production queries found one admin run: 598 of 600
  calls, 598 searches, 6,179 distinct active listings, 0 sold/ended, no error, status
  `budget_spent`. 1,399 of 1,997 tracked pairs remain due. The three new tables have the
  read-only and backup grants; no title or image column was stored. Home's pre-AA10b total
  is £16,867.11 (1,290 of 1,469 discs priced; no sales-backed values yet).
- **2026-10-22 (AA10a, Railway recovery)** — Railway's account showed GitHub connected and
  the API watching `main`, but no deployment for two merges. A single **Deploy latest commit**
  caught the API up to `159ec624`; `/health` and `/health/ready` passed. PR #100 then merged
  as `eb315c2`; the GitHub trigger automatically deployed it, migration `063 → 064` ran, and
  API and web served the exact merge SHA with readiness green. The first live used-sale pass
  is still Craig's owner checkpoint; AA10b has not started.
- **2026-10-21 (AA10a follow-up)** — An item absent from search but still active on its
  item page is rechecked once after each later weekly search while absent, so an eventual
  sale or withdrawal is found. A database regression test covers this and same-week deduping.
- **2026-10-21 (AA10a, PR #100)** — Built the used-listing store, bounded weekly checks
  inside the existing eBay job, sales-backed values, Admin first-pass control and Home sales
  count. Local API (2,423 passed, 9 environment skips), web (670), shared (154), Chromium,
  cron jobs and migration reversal passed on throwaway Postgres and scripted eBay; all seven
  exact-code PR CI jobs passed at `eacc1cc`. No live eBay pass or production change;
  Railway's build pause blocks close-out and AA10b.
- **2026-10-21 (fix)** — The dependency audit went red on `main` with no change of ours: 8 new
  Pillow advisories (fixed in 13.0.0) and 1 certifi. Both locks regenerated with only those two
  upgraded (Pillow 12.3.0 → 13.0.0, certifi 2026.7.22 → 2026.10.19). Photo tests pass on 13
  with deprecation warnings as errors; API 1,589 passed locally (837 skipped without Postgres);
  `pip-audit` clean.
- **2026-10-21 (plan, #289, #290)** — Craig's 25 snags reconciled and planned as Group AA
  (AA1–AA11, AA10a–c). AA10's note written from live data, read only (128 eBay calls). Option 3
  picked: record sales, judge every deal against the used figure, 10% under. The hand check
  dropped: an agent may not read eBay's site (#228), so AA10c settles the stand-in from recorded
  sales from 25 Nov. No code changed.

- **2026-10-20 (fix, #288)** — Two stale-edit tests failed on a Europe/London Postgres, on
  `main` too. Cause: 54 naive-UTC columns defaulted to a bare `now()` (session-local time)
  while the `set_updated_at` trigger writes UTC, so under BST a new disc's first edit looked
  older than its original and a stale edit was accepted. Migration `063` sets every one to
  `timezone('utc', now())`; a catalogue guard and two Tokyo-zone tests fail on the old schema.
  Full API suite green on a London and a UTC database. Neon's live zone not checked (no
  read-only URL on the Mac).
- **2026-10-20 (Batch Z1, #287)** — Re-verified the four faults at `1faf99a` (all present; the
  card race worse than recorded, the raw codes in three more places). Locked the night's row while
  a vote is recorded, added one server format formatter tied to the web's list, read a TMDB-id,
  series or title add back through the duplicate check, and set aside conversation records asked
  for before the latest stream ended. Race test on two real connections (40 nights), format,
  read-back and card tests; the chat e2e case back to the real order and the offline case adding
  by TMDB id too. Each fix reverted once and seen to fail. Gate and e2e (Chromium, Firefox) run on
  the scratchpad Postgres; WebKit on CI.
- **2026-10-19 (Batch 38, #285)** — Re-measured read-only first (import has no screen; CR43-05 and
  CR43-07 still open, CR43-07 wider than the review said). Built the harness, one fake outside
  world (httpx, httpx2 and a socket backstop, failing closed), 29 browser cases, 5 job cases, three
  unit cases for the replay and one for the flush, and the `e2e` job. One request with a fake key
  reached api.anthropic.com from the Mac before the SDK's own HTTP library was covered (disclosed
  in #285). Fixed what the suite found (first-read race on `ai_settings`, concurrent queue flush,
  Safari's chunk wording). Green on CI on all three browsers after eight runs of fixing browser
  differences; WebKit cannot run locally. Guards proved by reverting seven fixes.
- **2026-10-18 (X12c live steps)** — At Craig's word: Brave results pruned (dry run 9,456 of 15,516, applied with `--expect 9456`, 6,060 left, every `done` lookup keeps its accepted page) and the completion-set refresh run (dry run, then live: 22 created, 14 updated, 4 unchanged, 22 removed, 0 errors).
- **2026-10-18 (X12c, #284)** — Re-measured read-only (9,456 of 15,516 Brave results qualify; no TMDB
  field is 150 days old; 40 completion sets last refreshed 8 Sep). Built TMDB logo and notice,
  JustWatch credit, results pruning at settle plus a one-off script, the 150-day refresh, top-ten
  billing and shorts filter, and the tidying. One expectation changed (a spec test now keeps the
  accepted page only). TMDB's logo downloaded at Craig's word.
- **2026-10-18 (X12b, #283)** — Ran R6's walker against the current build and a seeded throwaway
  database, before and after. 12 px floor and guard test, `.list-link`, whole-row activity link,
  gzip, `LIST_COLUMNS`, the Archive's two-step load (4 tests). One expectation changed
  (`MobileTabBar` 11 px to 12 px). Gate green bar the two known pgserver stale-edit tests.
- **2026-10-18 (X12a, #282)** — Re-measured first (live copies 1,923; the films count and agent
  summaries already fixed), split X12 in three at Craig's word, built X12a: Home's labels and
  `downloadCopies`, `formatDate` family and a guard test, `placeLabel`, film-sourced movie-night
  face and a stored match (061), Tell Craig (062). Tests: 8 web files extended, 6 API. Two
  expectations changed because a response gained a field (reported in #282).
- **2026-10-18 (X11, #281)** — Re-measured read-only first: 1 of 10 wants has a limit; the
  nightly run 26-29 minutes every night since 3 Oct; no shop refused every request, so the
  weekly criterion became "half its requests, seven scheduled checks running", at Craig's word.
  Built: shop prices on the Wanted card, alerts under the stored usual with no limit, the
  counter and the weekly skip. Tests: 8 alert cases, 6 refusal cases, 3 API, 2 web. Gate green
  bar the two known pgserver stale-edit tests; checked at 375 px.
- **2026-10-18 (X10, #280)** — Re-measured read-only before code, then slimmed at Craig's word:
  title rules still 7 of 8 apart; 0 of 5 splits left; 1 owned film unidentified; 0 shared
  barcodes; 12 leftover rows. Built the title-key module (T9's fold moved unchanged; `WORDS` and
  `TITLE`), moved every site onto it, and guarded it with a 21-pair table run through each site.
  Diff over 1,939 live films: 0 identification moves, 0 index changes, 3 new Search lookalike
  pairs (none an owned unidentified film), *Alien³* no longer matched to *Alien*'s reviews. The
  add form's duplicate check names an unidentified twin and a barcode's copy; the add refuses an
  unconfirmed barcode clash. Merged `f8de7ab`, production verified. At Craig's word,
  `remove_leftover_films --apply --expect 12` trashed the 12 (item 34): 1,939 → 1,927 live films.
  Gate green bar the two known stale-edit tests on pgserver; checked at 375 px.
- **2026-10-18 (Y6, #279)** — Craig chose option A, widened, over settling a doubt when its
  copy is binned. `showing_doubt()` in `services/identify/doubts.py` is the one predicate for
  Identify films' list, overview and the daily check, the Archive's filter, count and flag, and
  the film page. The overview and daily check count films; `/identify/doubts` adds `films`.
  Gate green bar the two known stale-edit tests on pgserver; browser-checked at 375px.

- **2026-10-17 (#278, the 378 doubts)** — Settled from one plan Craig agreed, with Mark's
  word: 370 kept, 6 corrected, 1 copy moved (French Connection), 1 copy binned (Ghostbusters
  2's old 4K). `src.scripts.settle_doubts` applies it through the app's own actions, audited as
  Craig; the dry run on live data checked all 378 with none skipped and no merge needed.

- **2026-10-17 (item 33, Y5's keyword backfill)** — At Craig's word, on the Mac, after Y5
  merged (`99cee5e`, production on it with `db: ok`). Dry run: 1,905 rows, 225 noir (1930s 7,
  1940s 115, 1950s 98, 1960s 4, *Dead Again* 1991), 24 with no keywords, 0 missing. `--apply`
  wrote 1,904 in about 30 minutes (one row at a time to Neon); one TMDB miss was written by a
  second run. Read-only check after: 0 unfilled, 225 noir, all with a live copy.

- **2026-10-17 (Y5, #277)** — Mark's 16 Oct points, approved by Craig 16 Oct. Series on the add
  form (`series`, `tmdbTvId`) and for "Move only this copy" (`seriesCandidates`, `mediaType`),
  made or found by `tmdb_tv_id` as Y3 identifies one, from one shared module
  (`services/film_rows.py`); the series search reads two pages. A doubt's move opens searched on
  its `searchHint`; Identify films' doubt card moves to a series too. Film Noir: migration 059,
  `movies.tmdb_keyword_ids` (null = not fetched), GIN-indexed and granted to both roles;
  `keywordId` on `GET /movies` and saved collections; `src.scripts.fill_keywords` is the
  backfill, not yet run. Add by title: a fourth film reference, set aside `not_film` by whoever
  added it. Found on the way: the add form's overviews were never clamped (`block` overrode
  `line-clamp`). Tests: nine Postgres tests in `test_y5_series_noir_title.py` and twelve unit
  tests, run here against a throwaway pgserver too; web and shared tests for each part. Two
  stale-edit tests in `test_collection_write_api.py` fail against pgserver on `main` as well,
  and pass in CI.

- **2026-10-16 (Y4, #276)** — Mark settles identification doubts from the film page, at Craig's
  word after item 32 raised 384. Keep, move one copy and the move's TMDB search take either
  person; the rest of Identify stays Craig's. The Archive's "In doubt (N)" filter and an "In
  doubt" flag find them; the film page lists every open doubt with its copy, T9's proposal and
  the three actions. A keep is now listed under Recently identified and undone there, and every
  row says who. Two earlier web assertions changed with the decision: Mark now sees "This copy
  is another film" on a copy card, and no longer "Craig will settle which film this is".
  Tests: five Postgres tests in `test_mark_settles_doubts.py`, run here against a throwaway
  pgserver as well as in CI; web and shared tests for the filter, flag, panel and kept row.
- **2026-10-16 (owner action 32, X9's live re-check)** — On Craig's Mac at his go. The sheet is
  the 18 Sep refresh's `… 02.02.26 (1).xlsx` (1,880 rows; rows 550, 614, 878 and 1831 checked;
  the 20 Sep "corrected" copy differs only in rows 302 and 816). The morning dry run re-checked
  1,508 copies (401 disagreements) and missed 2 of the 30: Holy Grail and House on the River
  exactly match an obscure film's title, and T9 never counts a grouping against a film. Mark
  then identified 25 films (13:34–15:23 UTC), fixing 14 of the 30 and both misses, so the run
  was repeated. The first repeat lost 508 lookups when the Mac slept with its lid shut (a failed
  lookup reads as "nothing" and raises no doubt) and was discarded. **The clean run (18:10 UTC):
  1,486 copies, 8,759 TMDB calls; 1,102 agree, 5 different, 3 series, 3 not offered, 373
  unsure, 0 nothing; 52 without a sheet row, 0 on another grouping; 0 of the 30 missed.** The
  apply raised 384 doubts (0 kept before, 0 changed). King Kong [1976] stays outside the
  re-check, because its film was identified on 15 Oct; it and Ghostbusters 2 each have a
  duplicate copy from Mark's adds.
- **2026-10-16 (X9, #275, [#79](https://github.com/CraigR973/mcu-app/pull/79))** — Catalogue
  truth, built in a cloud session at Craig's go. The identify run survives a TMDB failure, and
  all five run loops have failure-injection tests. The refresh, Correct match and Identify's
  search use T9's identifier, and a CI guard keeps `MatchingEngine` out of `src`.
  `identify_doubts` (057) holds "this film may be the wrong one": the spec and review jobs raise
  doubts, the Identify page lists them, and the film page says so. Keep, re-identify (undo
  reopens) or move one copy (undoable). `edition_source` (058) shows inferred editions as
  "Probably …" until confirmed, and release names use T9's rule too. `recheck_identifications`
  is the Mac's dry run and apply (item 32). Local gate: API 2,148 passed, none skipped; shared
  146; web 602.
- **2026-10-15 (owner action 31, Y3 live series pass)** — On Craig's Mac at his go: 45 still
  to identify; The Kennedys moved to manual review, leaving 34 in the apply plan and 11 for
  Mark. Apply identified 33, left Shetland Series 5 waiting because Series 1–4 already holds
  the same TMDB series ID, and failed on 0. The first real TMDB series details parsed and
  committed. The read-only film scan checked 1,852, found 9 suspects, and had 0 TMDB failures.
  Reports and full apply log are under `~/mcu-series/`; Mark's choices remain open.
- **2026-10-15 (Y3 follow-up, #274)** — The series pass: `identify_series` proposes a TMDB series
  for each title still to identify where TMDB leaves no doubt (dry run, report), and `--apply`
  identifies exactly that plan, audited `auto`, undoable, never merging. The "still to identify"
  rule moved to `services/identify/waiting.py`. Gate: API 2,109 passed with Postgres. Craig runs it
  at the Mac (item 31): this session reaches neither TMDB nor the database.
- **2026-10-15 (close-out, `ef62257`, #75)** — Y3 and #272's fixes merged; CI green on `main`.
  This session's network policy refused the production hosts, so Craig read them: `/api/v1/health`
  `ef62257`, `/health/ready` `db: ok` with every field `configured`, `version.json` `ef62257`. Y3
  struck in `docs/phase-batches.md`; Group Y has no §17 row. Open: the first live series
  identification (TMDB's real answer), Mark's series, and item 31's read-only check.
- **2026-10-15 (Y3, Mark's TV series, #273)** — A title is identified as a TMDB series from its
  page: `tmdb_tv_id` (migration 056) beside `tmdb_id`, never in it; the panel lists series beside
  films; a film corrected to a series and back; merge and undo as a film's; streaming from TMDB's
  series providers; the 34 set aside listed again. `find_series_as_films` reports series matched
  as films, read-only, over a session or HTTPS. Browser check at Pixel 7 against a stand-in TMDB:
  Broadchurch identified from "Still to identify", Band of Brothers corrected from the film to the
  series, both cards "TV series". Gate: API 2,101 passed with Postgres, web 592, shared 143;
  migrations up, down to base and up.
- **2026-10-15 (Mark's feedback, `37a5efc`, `7e0379a`, #272)** — The Identify badge, the list
  row's "Needs identification" and the film page's "Which film is this?" now follow #271's
  filter: `setAsideAs` on list items and film pages, and a set-aside series reads "TV series".
  The Archive's open Filters panel below 1280px is a history entry ending in "Show N films",
  checked in Chromium at Pixel 7 size against a seeded throwaway database (the grid measured
  0px before). TV series identification proposed as `OWNER-ACTIONS.md` item 31. Gate: API
  2,085 passed with Postgres, web 588, shared 142.
- **2026-10-14 (Mark's feedback, `f5f63e2`, #71, #270)** — The Lounge's sides: a Side picker
  in the copy form, Move discs and the Archive filter, stored in `shelf`; migration 055 filled
  in 164 live and 160 trashed copies from their text. #266's rule no longer drops detail typed
  beside a section; it is kept after it. The add form's TMDB search shows 20 results and reads
  a trailing year (the 1974 Texas Chain Saw Massacre was 14th). Nope and Us wait for Mark.

- **2026-10-14 (X5, `19c9aad`, #69, #269)** — Watch history: the feed attaches by TMDB id and
  a film not owned gets a row with no copies, kept out of every collection count
  (`owned_film`); a known year more than one apart excludes a title match; the diary import
  no longer identifies; a weekly sync in the 08:00 job; the tab says the feed holds 50 entries.
  Migration 054, live. Dry runs (read-only): backfill 651 watches and 105 doubtful; the 15, 7
  to move and 8 doubtful. The applies and Mark's username wait for Craig's word. Sitting 3 done
  in code.
- **2026-10-14 (X4, `87a734b`, #67, #268)** — At Craig's word ("option 2") a session made the
  backup role `mcu_backup` (generated password, never shown), the `BACKUP_DATABASE_URL` secret
  and an age key pair (private half in `~/.mcu-secrets`; a copy off the Mac is Craig's). X4: a
  weekly GitHub Actions copy of every table but credentials, encrypted, kept 90 days, newest 8;
  a monthly drill restores it into a throwaway Postgres and compares rows. Migration 053, live:
  the role reads 48 of 56 tables whole and two without their credential column. First run by
  hand: 49 tables, 99,822 rows, 26 MB, drill passed; decrypted on the Mac. Runbook
  `docs/restore-runbook.md`.
- **2026-10-14 (X6, `51c81ff`, #65, #267)** — Group X sitting 3 began. X6 values each disc as a
  used copy (#256): used listings' median with three or more, else New's median times a factor
  measured per format from the stored values (0.60 until 20 films), re-applied at each run's
  end. Migration 052, live; all 1,454 stored values are due, re-priced by the 15 and 16 Oct runs.
  The shared matcher now refuses another film's word before the title, Staffel and mini-series,
  "Not 4K UHD", and reads "Steelbooks" as collector; R5's crafted wrong products never price a
  film. Gate green locally and in CI; production at `51c81ff` with `db: ok`; checked at 375 px
  against a seeded local API. The group stopped at X4's checkpoint: Craig's credential steps.
- **2026-10-13 (copy fix, `2ef3b8a`, #266)** — Mark's feedback on Y1, both on 12 Angry Men.
  (a) A shelf-only edit kept "Front 3rd shelf" over Front · 4th; the form now clears the text
  for a new shelf, and the API recomposes text naming a different place (1 of 1,885 live discs
  affected, re-saving it corrects it). (b) No delete was recorded: Y1's confirmation pushed
  "Yes" off a phone and left Save in its place; the question now stands alone with Yes and
  Keep it. CI green first time (pytest 1,981, none skipped); production and the web report
  `2ef3b8a`.
- **2026-10-13 (Y2 shipped, `e0b5bad`, #265; Group Y done)** — Move discs: find each disc by
  search or scan (W3's finder, now shared with Loans), collect them in a tray on the phone,
  move them all to one place in one request, and move them back. `POST /collection/move`
  answers per disc (moved, unchanged, stale, not found) and audits each move. Online only.
  CI green first time (pytest 1,979, none skipped); production and the web report `e0b5bad`.
- **2026-10-13 (Y1 shipped, `4840711`, #264)** — Mark's request: he adds discs (#155) but could
  not correct or move them. `PUT` and `DELETE /collection/{id}` take either person now, the
  film page shows him the copy tools, and Move to trash asks first because only Craig can
  restore. Photos, the eBay tools, the item history and the Trash stay Craig's. Y2, moving
  several copies at once, is written up and not built. CI green first time; production and
  the web report `4840711`.
- **2026-10-13 (X8 shipped, `e991281`, #263; sitting 2 done)** — The worker caches the
  cross-origin API at last (it never had in production), and sign-out clears it. Failure screens
  say "No signal", "The archive had a problem" or "needs the newest version" with Reload; a
  missing chunk reloads once; a crash's 500 carries CORS. Readiness adds TMDB and Brave; the
  close-out gate now also checks every readiness field and the web's `/version.json`. A CI
  contract test holds every `api.ts` parse to the API's OpenAPI (158 bounds moved onto the
  API). The CSP names the one API host. Production: API and web at `92273e3`, all configured.
- **2026-10-13 (X7 shipped, `aa6946d`, #261, #262)** — The assistant answers follow-ups: stored
  answers keep only the API's request fields. Writes go straight to a Yes/No card naming the
  exact film and date; a shared title asks; typing while a card waits declines it, and the box
  locks meanwhile. Results are compact, totals first, 25 a page. Failed calls leave a usage row
  and the daily check names them; the person reads "Craig has been told". Caps hold before
  every call under a per-person lock (200 messages, $10, zero refused). Production at `4b38214`,
  `db: ok`. A live follow-up is Craig's (`OWNER-ACTIONS.md` 2). New: `.claude/api-local.sh`
  runs the API on a throwaway Postgres for browser checks.
- **2026-10-12 (X3 shipped, `adcae0d`, #260; sitting 1 done)** — A device the push service
  refuses is kept as refused, and the app registers the phone again on its next open; Settings
  says "on" only when the server holds the phone live, otherwise when it stopped; a banner stays
  while a person's last device is refused; the eBay run counts pushes delivered. Migration 051.
  Production reported the merge SHA at 23:06 UTC with `db: ok`. A real phone re-subscribing is
  Craig's to see.

- **2026-10-12 (X2 shipped, `857ee8f`, #259)** — A daily check inside the 08:00 reminders job
  records every job's heartbeat, the eBay scan, each person's notifications, readiness, the
  database's size, PIN locks and identification's doubts, and tells Craig in a "Needs
  attention" row at the top of Home and one push per new problem. Every job beats each run;
  `cron-scrape` exits 0 on refusals alone; Price alerts says how many listings the last checks
  read; Deals stays in the menu; PIN locks escalate within a day. Migration 050. Production reported the merge SHA at 22:30 UTC with `db: ok`, and the API's boot heartbeat says all three readiness fields are configured.

- **2026-10-12 (X1 shipped, `7979e19`, #258)** — The eBay scan's mark is its own clock, so the
  21 Oct row stopped blinding it on the deploy; the matcher refuses another year, incomplete
  items, a Blu-ray named 4K, Region A/1 and television; a used listing meets only used listings
  and a shop price only lowers a New listing's usual; a find is re-checked before its push, and
  every deal card names its condition and when it was last seen. Migration 049. The first pass after the deploy read 2,709 listings and found 21 deals, 5 pushed. Production reported the merge SHA at 19:03 UTC with `db: ok`.

- **2026-10-12 (X6 and X4 decided, #256, #257)** — Craig's answers: owned discs are valued as
  used copies (X6, amending #209), and the weekly backup is kept as encrypted GitHub Actions
  artifacts (X4). Sitting 3 now stops only for his credential steps in X4 and his word on X5's
  live data. Docs only.

- **2026-10-12 (Group X regrouped, #254, #255)** — Craig's answers the same evening: X4 joins
  the late-October sitting as X6 → X4 → X5, so Group X runs in five sittings, not six; sitting
  1 runs as one group; eBay's API licence (MK47-04) is an accepted risk, so X1's close-out does
  not stop to ask. Docs only.

- **2026-10-12 (wave 1 review, Batches 43–48, synthesis)** — Six passes at `527522d` found 44
  findings (10 High); the roadmap (`docs/reviews/BATCH_43-48_ROADMAP.md`) groups them into 12 draft
  batches X1–X12 and names 20 standing guards. Re-checked 12 Oct: the eBay scan still blind (39 of 39
  runs since 9 Oct), 30 copies still the wrong film, pushes reaching both phones again after Craig's
  and Mark's re-subscribes on 11 Oct. Craig's go the same day: Group X written into the ledger (#253) and the
  review's pull request merged. X1 (the eBay scan) is next and should land before 21 Oct.

- **2026-10-05 (W1 follow-up, [#44](https://github.com/CraigR973/mcu-app/pull/44))** — Craig, dark theme: the top bar was still faded with
  Search open. The search sheet covers the bar while open and had kept the page's colour, so
  every tap of Search brought the faded bar back; it takes the bar's surface now. A test opens
  Search and checks it.

- **2026-10-05 (W3, [#42](https://github.com/CraigR973/mcu-app/pull/42), `3ad71eb`)** — Both people lend, borrow and mark returned. A borrow
  names the person by their profile (migration 048, `loans.borrower_profile_id`, 0 rows to
  backfill); overdue reminders go to both, the borrower reading "You've had it". Loans' "Lend or
  borrow" finds a disc by search or barcode, then lists the film's discs. Gate and CI green, CI
  running the six new database tests for the first time; production reported the merge SHA at
  16:53 UTC with `db: ok`. **Group W is done**; Craig's are the iPhone checks and a real scan
  (`OWNER-ACTIONS.md` 30).

- **2026-10-05 (W2, [#39](https://github.com/CraigR973/mcu-app/pull/39), `0a87625`)** — Home is a page of rows that scroll sideways, the collection
  first (numbers, then charts), then disc releases, the four highlight rows, memories, Completion
  (fewest missing first, "All 40" to `/insights`) and Recent activity as a list. Gone from Home:
  Most watched, its own Add a disc, and the bid trial with "Update values", now Admin's Collection
  value. Found and fixed: tapping a completion set showed the whole list. Gate and CI green;
  production reported the merge SHA at 16:41 UTC with `db: ok`.

- **2026-10-05 (W1, [#38](https://github.com/CraigR973/mcu-app/pull/38), `9dd6805`)** — Search opens with the keyboard up: the sheet is built
  and its box focused inside the tap, which is what iOS asks before it shows a keyboard. The
  top bar is a raised panel, the bottom bar's surface and shadow, its icons at full strength;
  V1's fix had been invisible because nothing scrolls under the top bar. Browser check at 375
  and 1,280 px, light and dark, with Home's data read from production read-only (#250). Gate
  and CI green; production reported the merge SHA with `db: ok` at 15:08 UTC, 25 minutes late
  because Railway's GitHub builds were queuing (its incident). cron-scrape's deployment failed
  at Railway's image push; the previous one, same API code, stays live until the next merge.
  Craig's: the two iPhone checks (`OWNER-ACTIONS.md` 30).

- **2026-10-05 (the 5 Oct snags, reconciled and planned)** — Craig raised seven snags: search
  needs a second tap for the keyboard, Craig borrowing and lending from Loans with the scanner,
  Home as carousels with the collection first, Most watched repeated in Highlights, the top bar
  still faded, Home's Add a disc, and the bid trial on Home. Each was checked against the code,
  the live database (read-only) and a 375 px render (`docs/owner-snags-2026-10-05.md`). Two
  findings mattered most: the search box is focused a frame after the tap, which iOS does not
  honour with a keyboard; and V1's top-bar fix could not change the bar's look, since nothing
  scrolls under it. His answers the same day (#249): both lend and borrow, the collection
  first, the trial to Admin, go. Group W written into the ledger.

- **2026-10-04 (housekeeping)** — At Craig's word ("yes do 1 -4 now"), four tidy-ups:
  STATUS's Now back to the current state (it had grown to about 200 lines of dated entries;
  they are at `git show e23d716:STATUS.md`) and Next to the live sequence; reconciliation rows
  34 (chat cost tracking, shipped in Batch 30) and 48 (rate limiting) brought up to date; 38
  redundant asyncio marks removed from the API tests, local warnings 152 → 0; and a sixth CI
  job that builds and boots the image Railway deploys (#248). The gate docs no longer tell an
  agent to export the Mac's `DATABASE_URL`, which is production's.

- **2026-10-04 (28 left for now)** — Craig asked what the fixed outbound address was for, and
  left it at that (#247): Railway's static addresses need Pro and may be shared, and Railway
  offers no dedicated one. 22c parked with it; 21 still 2 of 3 by the 4 Oct count.

- **2026-10-04 (T8b, [#33](https://github.com/CraigR973/mcu-app/pull/33), `2995b26`)** — Merged at Craig's OK ("yes to 1 and 3") and live at
  10:28 UTC with migration 047; CI green first time, the 10 database tests run; production
  checked as in the Now block. The first live sign-in is his (`OWNER-ACTIONS.md` 29).

- **2026-10-04 (T8b built, not merged)** — Connect eBay, each person their own (#245): the
  sign-in with a single-use, ten-minute state tied to the person; two sealed tokens per
  person; Your eBay's watch, saved-search and selling lists read live; alerts from them via
  T8a; `/privacy`; both eBay variables declared with `preserve()`. A session hit its spend
  limit mid-gate on 4 Oct and this one finished it. The browser check and review found five
  faults, all fixed; the saved-search picker now looks on Wanted too (#246). Merge waits for
  Craig's OK (`OWNER-ACTIONS.md` 29). A `cd` printed the Neon password into the transcript
  (22).

- **2026-10-04 (V9's first night)** — `cron-specs` ran the reviews batch 02:01–02:16 UTC
  after a spec batch with nothing due: 20 Brave searches, 16 reviews found (Blu-ray.com 10,
  AVForums 6), 150 Blu-ray.com requests five seconds apart, 81 reviews scored (Bad
  Lieutenant, Cross of Iron, Don't Look Now and The Third Man among the 5.0s), 3 with none,
  1 another year's film (Dead Man's Shoes, catalogued as the 1940 film). No halt. 651 owned
  films and formats wait, about five more nights. The spec backfill had nothing left to search:
  728 of 1,250 Blu-ray and 4K discs have specs, and 522 wait for Craig on Disc specs.

- **2026-10-03 (V9, [#30](https://github.com/CraigR973/mcu-app/pull/30), `d1c3bf7`)** — Reviews, found with Brave, on Wanted items and
  film pages; Blu-ray.com's scores read within #110 as #228 widened it, owned films' by
  following their spec page's link to the reviewed edition; AVForums links only (#241); Home's
  "Best reviewed". Browser check at 375 px, light and dark; it found Brave's line unclamped,
  fixed before the merge. CI's first run on 3 Oct failed two V9 tests on their own setup (a
  halt with no time; a film read after a rollback) and two eBay tests on the expired
  recording, fixed separately (#242). Gate and CI green (1,801 API tests, warnings unchanged at
  178; web 475, shared 127); production reported the merge SHA at 22:47 UTC with `db: ok`.

- **2026-10-03 (item 18 done; an expired eBay recording)** — Craig set eBay's sign-in page and
  both variables for T8b (`OWNER-ACTIONS.md` 18). They were checked by name and shape, with no
  value printed, and production stayed healthy. The recorded listing behind two eBay alert
  tests ended at 09:06 UTC and failed them everywhere. `0770bbc`
  ([#27](https://github.com/CraigR973/mcu-app/pull/27)) pins those routes' clock to the
  capture's time (#242). CI: 1,750 passed, none skipped. Live 13:18 UTC with `db: ok`. Craig
  chose to start T8b after V9 (#243).
- **2026-10-03 (20b's second half read back, and V9's capture)** — The 3 Oct shop check ran
  under 20b's second half (`abc17d6`), 03:03–03:31 UTC: 27 refused requests waited the 60
  seconds asked and 2 got through (Powerhouse's Romper Stomper, Second Sight's Bad Lieutenant);
  25 were refused again (101 Films 9 of 9, Powerhouse 8, Second Sight 8). Every refusal `429`,
  `retry-after 60`, Cloudflare, "Too many requests", no `cf-mitigated`, from each Shopify shop's
  first request. A minute's wait does no better than two seconds did (4 of 29 on 2 Oct), so the
  remaining option, a fixed outbound address, is Craig's (`OWNER-ACTIONS.md` 28). V9's capture:
  AVForums' terms (§3.6) and `robots.txt` forbid automated access and it challenges the app's
  client, so links only (Craig's word); Blu-ray.com's review lives on one edition's page, and
  owned films follow the spec page's link to it (Craig's word, #241).

- **2026-10-02 (20b, second half, [#25](https://github.com/CraigR973/mcu-app/pull/25), `abc17d6`)** —
  At Craig's "20b now, merge by 02:45" (#240), from one night's evidence: a refused request
  waits for `Retry-After` (bounded at 90 s) before its one retry, the sale-page check too;
  `scrape_runs.refusals` (migration 045) records each refusal's wait and whether the retry got
  through; the nightly run holds no transaction through a wait; "Run now" keeps 2 s. Gate and
  CI green first time (1,750 API tests, warnings unchanged at 178; web 464, shared 123);
  production reported the merge SHA at 23:51 UTC with `db: ok`, at migration 045.

- **2026-10-02 (Craig's "yes keep", and the next Mac session)** — Craig kept V8's like-for-like
  rule for shop prices (#239) and asked for a prompt to do 20b and the Blu-ray.com/AVForums work
  on his Mac: `docs/next-mac-session.md` (the shop checks since 2 Oct, 20b's second half, then
  V9; top tier at `max`). The cloud session's scheduled read-back of 3 Oct's check was cancelled
  so two sessions do not edit 20b's section at once; the Mac session reads it back first.

- **2026-10-02 (V8, [#22](https://github.com/CraigR973/mcu-app/pull/22), `37e7c0a`)** — An eBay
  find's "usually" is the average of eBay's asking price and each shop's latest like-for-like
  price from the nightly check's last week (same format, standard edition; #239), eBay's alone
  where no shop has one; the 70% rule compares with it, and its parts are stored
  (`deals.usual_sources`, migration 044). The card says "with postage · usually £U" over
  "eBay £A before postage · Zavvi £B"; "Sold on eBay" and the film page's "Sold listings on
  eBay" open eBay's sold listings. Browser check at 375 px, light and dark, against the real
  API on the throwaway test database. Gate and CI green first time (1,724 API tests; web 463,
  shared 123); production reported the merge SHA at 03:36 UTC with `db: ok`, at migration 044.

- **2026-10-02 (the first shop check under 20b's first half)** — 03:04 UTC: no shop switched
  off. 101 Films and Powerhouse each got a price and went back to 0 failures; Second Sight was
  `blocked`, its count held at 1. 25 of 42 refused, every one `429` with `retry-after 60`,
  `server cloudflare` and the title "Too many requests", no `cf-mitigated`: a rate limit asking
  for a minute, not a block. Each Shopify shop refused its first request of the night, so the
  limit is filled by something other than this run (most likely Railway's shared address);
  4 of 29 retries two seconds later got through. Suggests the second half honours
  `Retry-After` before its one retry (evidence in 20b's section). 21 still 2 of 3.

- **2026-10-01 (20b's first half, [#19](https://github.com/CraigR973/mcu-app/pull/19), `548160f`)** —
  At Craig's "2) yes": a `429` is a refusal, never a step towards auto-disable (#238). The
  fetcher raises a refusal carrying `Retry-After`, `cf-mitigated`, `server` and the page's title;
  the runner logs each refused request, records a shop that only refused as `blocked` (Batch 16's
  status, no migration) with its count untouched, and a genuine failure beside refusals still
  counts. Gate and CI green first time (1,719 API tests, warnings unchanged at 178); production
  reported the merge SHA at 19:26 UTC with `db: ok`. **And "1) neither":** V7 shelved, values stay
  on asking prices, V8 next on them (#237).

- **2026-10-01 (the cloud setup checked, and the checks that waited for the database)** —
  `OWNER-ACTIONS.md` 27 is done: from a cloud session, `live_sql` answers as `mcu_readonly`,
  read-only, 1,888 films; the six credential columns are unreadable (proved from the
  privilege catalogue: the session's own safety check refused a `SELECT pin_hash`, rightly);
  Railway 5.63.1, `config plan` at its resting `0 to add, 1 to change, 0 to destroy`. **V5's
  open check is closed:** production's plans ran at 3.5, 0.8, 2.9 and 10.3 ms with the scratch
  run's shapes. **The 1 Oct shop check was worse than 30 Sep's:** 29 of 42 refused with `429`,
  every Shopify shop from its first request, so pacing is unlikely to be the cure; 101 Films
  and Powerhouse are one refused night from auto-disable (diagnosis in 20b's section). **21's
  condition:** 8 scheduled days, but 2 of 3 wants. **Craig ran the bid trial at 14:14 UTC:** no
  film has a bid price (13 auctions with bids across 100 films, at most 2 on one), so a blend
  equals asking prices. The pick, and the go on 20b, are Craig's.

- **2026-10-01 (cloud sessions, #236)** — At Craig's "yes to all": a startup hook readies the
  gate in every cloud session (venv, pnpm, Postgres 16 with `mcu_test` at head, Railway CLI
  5.63.1); `src.scripts.live_sql` reads the live database over Neon's HTTPS endpoint with a
  read-only role; `docs/mac-cloud-setup.md` is the one-off Mac session that makes the role
  and tests a Railway token (`OWNER-ACTIONS.md` 27). From the cloud, Neon's endpoint and
  Railway's API both answered made-up credentials, so only the real ones are missing.

- **2026-10-01 (V6, [#14](https://github.com/CraigR973/mcu-app/pull/14), `153d45b`)** — "Try
  bid prices" on Home (#228, "trial first"): admin only, up to 100 priced films a third per
  format, one Buy It Now and auctions search each, out of the day's valuation share through a
  `valuation_runs` row with trigger `trial` (migration 043). An auction counts with a bid and
  past the valuation's own matcher; the report, kept on the run row, compares bids with the
  same search's asking prices and totals stored, asking, bids and blend (#235). It saves no
  prices; no live eBay request was made building it. Gate and CI green first time; production
  reported the merge SHA at 00:39 UTC with `db: ok`. The overnight run stopped here, as
  written.

- **2026-10-01 (V5, [#12](https://github.com/CraigR973/mcu-app/pull/12), `f1b497c`)** —
  Highlights on Home (#228, "a mix of all"): top rated on the shelf at 4½ or 5 with whose rating
  (the caption says Mark has rated none, from the data, #159), most rewatched across both
  diaries, most valuable discs at their stored value through the total's own
  `owned_valued_discs()`. One request, `GET /highlights`; its plans read at production's counts
  on a scratch database, 22 ms for the endpoint, so no cache (#234). Gate and CI green first
  time; production reported the merge SHA at 00:04 UTC with `db: ok`.

- **2026-09-30 (V4, [#10](https://github.com/CraigR973/mcu-app/pull/10), `f7a66f8`)** —
  "Craig's house" is a section (#228): in `SECTIONS`, the parser ("Craigs house" and an iPhone's
  curly apostrophe too) and the CHECK, through migration 042, which escapes the apostrophe 007's
  pasting would have broken on, writes no rows, and reverses by clearing `section` first. Its
  downgrade was proved against a real row in a rolled-back transaction (#233). The copy form
  offers every section (`allSections` on the facets); the filter lists only places with a disc.
  The assistant's browse tool names every section. Gate and CI green first time; production
  reported the merge SHA at 23:38 UTC with `db: ok`.

- **2026-09-30 (V3, [#8](https://github.com/CraigR973/mcu-app/pull/8), `0b29e58`)** — Movie
  night on one screen. The shortlist is the whole night: one Add / Added control per film (Added
  takes the vote back as a vote of `false`, #232), details in the row, the swipe deck, its
  gestures, arrow keys and "N of M" count removed (#228), "Start movie night" for "Start
  swiping". The push that sends a night says "N films on the shortlist". Three deck tests
  removed with the deck, named in the ledger. Two-person match on the rig: announced once to
  both, 2 pushes queued. Gate and CI green first time; production reported the merge SHA at
  23:13 UTC with `db: ok`. The two-phone check is Craig's (16b).

- **2026-09-30 (V1, [#6](https://github.com/CraigR973/mcu-app/pull/6), `13791c2`)** — The top
  bar's background and every tint, back arrows, Loans always listed. The five opacity steps the
  redesign's classes named (12, 14, 88, 94, 96) joined the Tailwind theme; a test reads every
  colour class in `apps/web/src` and fails on a step the theme lacks (it lists exactly the 20
  without the fix). On a phone only the four tabs and You are top-level; the film page's Back
  goes back through history; Loans no longer hides while empty (#228). Browser check against
  the real API on a local Postgres (#231). Gate and CI green first time; production reported
  the merge SHA at 22:48 UTC with `db: ok`.

- **2026-09-30 (`urllib3` 2.8.0, [#4](https://github.com/CraigR973/mcu-app/pull/4),
  `037d4e8`)** — `main`'s dependency audit went red at 19:26 UTC on `8e4c6a2`: `urllib3` 2.7.0,
  three CVEs, fixed in 2.8.0. Fixed on its own `fix/` branch, the first change to land through a
  pull request from a cloud session (#230). Only `urllib3` moved in either lock. Locally:
  `pip-audit` clean, the pnpm audit under its threshold, 1,634 API tests against a local
  Postgres 16, web and shared green. CI green on the push and pull-request runs. Production's
  `commitSha` not confirmed from the session (the Railway host is blocked); Craig to check.

- **2026-09-30 (Craig's nine snags reconciled; Group V planned)** — No code. Checked against
  `8e4c6a2` in `docs/owner-snags-2026-09-30.md`; his answers are #228 and the plan's shape #229
  (six sittings, V2 merged into V1 and V10 into V9, his steps inside the batches, a model tier
  and effort per batch), and his go on an overnight run, a pull request per batch, #230. One
  bug found: the top bar has had no background since 10 Sep (`bg-background/94` is not a
  Tailwind 3 step; 20 classes share the fault), V1's fix. Also found: `main` red on the
  `urllib3` audit. A cloud session ran the whole gate, the API suite against a local
  Postgres 16 (1,634 passed, none skipped). Pushed to `claude/collection-valuation-ui-ix0oww`,
  not `main`.

- **2026-09-30 (Craig's answers on 22b)** — §5.9 not met with two shops; 22c (every page of a
  sale) and 20b (shops answering `429`) written with criteria, waiting for his go; Bad
  Lieutenant (1992) and Dog Soldiers (2002), both 4K, added to Wanted through the app's own
  route for Batch 21 (no price limit); owner item 18's eBay values fixed (#227).

- **2026-09-30 (Batch 22b shipped, `eb51568`)** — Zavvi reads its "2 for £30 4K" listing, at
  Craig's pick (its flash-deals page had become six discs, five owned); Second Sight reads its
  sale collection's compare-at price; "Check sale pages" and then "Save deals" on /retailers
  (#224). Three Batch 22 faults fixed: the same-site guard, single-price cards kept as deals,
  and the film matcher's shop words and years (#225); #153's premise corrected (#226). Five
  read-only page fetches, all `200`. Local gate and CI green (5 of 5 after the PyJWT fix).
  Production serves `eb51568` with `db: ok`; the retailer rows carry the new configuration
  (apply-built-ins at 13:44 UTC, three values changed, nothing set by hand). Browser check at
  375 and 1,280 px from a captured real dry run (pane hidden, so measured, not screenshotted).
  The live check and save are Craig's (1e).

- **2026-09-30 (PyJWT 2.13.0 → 2.15.1, `6a8197b`)** — Ten advisories published after 28 Sep
  turned the CI dependency audit red on every branch, `main` included. Fixed on its own `fix/`
  branch and closed out ahead of 22b: CI green, production serves `6a8197b` with `db: ok`, and
  answers `401` to forged and malformed tokens. Only PyJWT moved in either lock.

- **2026-09-30 (Batch 21 did not start)** — Its scheduled session (08:00 UTC) found the seven
  scheduled scrapes in, but only 2 wanted items priced by more than one shop, against the 3 its
  criterion needs; it built nothing and asked Craig. It also found the 03:00 UTC shop check
  mostly refused: 21 of 33 checks answered `429` (Second Sight, 101 Films, Powerhouse).

- **2026-09-28 (Batch U4 shipped and applied, `3974733`)** — At Craig's word ("merge and run
  those commands"): merged after CI green (1,595 API tests); production serves `3974733` with
  `db: ok`. The agent wrote the Railway plan to a pinned file and read it (1 to add, the known
  `api` restart-policy change, 0 to destroy), then applied exactly that plan at 21:23 UTC;
  `cron-values` exists and built from `main`. A one-off scheduled session starts 21 at 09:00
  BST on 30 Sep.

- **2026-09-28 (Batch U4 built, not merged)** — `cron-values` re-prices the collection at 04:00
  UTC on the 1st, 2nd, 15th and 16th, the Home button's run on a schedule, with the eBay keys by
  reference (#223). Two mornings a fortnight because a day's share prices about half the
  collection. The merge waits for Craig's OK; his config apply starts it.

- **2026-09-28 (Craig's answers on Group U; the first scheduled spec batches)** — U4 yes,
  re-pricing every fortnight; 21 go, starting itself after the 30 Sep scrape; item 14 closed;
  the 36 photographic brand images kept (#222). The first scheduled spec batch (27 Sep, 02:02
  UTC) ran clean: 148 searched, 91 given specs, 15 editions filled, no page had moved. The
  second (28 Sep) stopped after 14 discs: Brave answered `402` once this month's searches
  reached 1,005, past its ~1,000 free. Batches wait for the credit to renew, or a higher
  spending limit (Craig's call, optional). 530 discs have specs, 385 wait, 335 unsearched.

- **2026-09-26 (Batch U3 shipped, `e116ef2`)** — Craig's three picks (#221): the assistant is
  a top-bar icon beside the initial and the floating button is gone; `/debug` exists in
  development builds only; the 25 third-party brand images are untracked and ignored, still on
  disk. Local gate and CI green first time (1,593 API tests against Postgres, 408 web).
  Production serves `e116ef2` with `db: ok`; the live web bundle has no `/debug` route or page.
  `main` was fast-forwarded without being checked out, because checking out the old `main`
  and merging would have deleted the images from disk. Browser check at 375 px: nothing on
  Settings, Price alerts, Identify films, the Archive or a film page sits under anything;
  two older faults found and fixed (switch knobs, film tab counts). Left for Craig: 36 tracked
  images built from stills, four served by the live site. The first scheduled `cron-specs`
  run (02:00 UTC, 27 Sep) had not happened yet, so there was nothing to check.

- **2026-09-26 (owner item 15 corrected)** — While writing the prompt for U3: the brand files
  are not untracked. All 195 under `docs/brand/` (56 MB), third-party stills and posters
  included, went into git on 10 Sep (`fb6ecbd`) and are on GitHub (a private repository then; public since 10 Nov, #382; corrected in AG9). Item
  15 and U3's brand criterion now say so; the choice is leave them, stop tracking the images,
  or also rewrite history.

- **2026-09-26 (Craig kept "Sub-category")** — His answer on U2's one open call. Checked the
  same evening: the live web app (`mcu-app-fawn.vercel.app`) serves U2's build, with the Edition
  field and "Sub-category" in the copy form and film page, and no "Collector edition" left.

- **2026-09-26 (Batch U2 shipped, `52fcced`)** — Each copy's edition (migration 041), filled
  only where its Blu-ray.com page is certainly the copy, and shown while browsing (#220). Local
  gate and CI green first time; production serves `52fcced` with `db: ok`. The backfill wrote
  83 editions, all from pages that were the one UK edition the search found, identical to the
  dry run. "Collector edition" became "Sub-category". Browser check at 375 and 1,280 px.
  Owner item 12 is done.

- **2026-09-26 (Batch U1 shipped, `cb1111f`)** — At Craig's go on U1 → U2. A moved
  Blu-ray.com page is followed once, to the same release only (#219). Local gate and CI green
  first time; production serves `cb1111f` with `db: ok`. A batch run by hand at 14:35 UTC
  settled Dr. Strangelove's disc at its new address: 148 searches, 83 discs gained specs, 6
  sent back by the year check, no failures. 430 have specs, 323 wait for Craig, Brave 838.

- **2026-09-26 (Group U regrouped)** — At Craig's word: U1 and U2 run back to back on one go;
  the brand assets (was U5) join U3's two small calls; U4 shares a Railway apply with T8b's
  when the timing allows. Six steps instead of eight. Still waits for his go.

- **2026-09-26 (the remaining work batched)** — At Craig's request: owner items 1b and 1i marked
  done (both were finished but read as open), and everything left written up as Group U with
  its gates. Found while planning: no copy records an edition, so item 12 needs a column
  first (U2). The Blu-ray.com moved-page task became U1. Waits for Craig's go.

- **2026-09-26 (the first scheduled eBay pass)** — `cron-ebay` ran at 12:21 UTC and finished:
  15 calls of 500, 363 new UK Blu-ray and 4K listings, 13 upgrades priced, 3 deals, 3 pushes
  sent to Craig (Mark's suppressed: no subscription). No alerts are set yet.

- **2026-09-26 (Railway config applied)** — The agent ran `config plan` read-only at Craig's
  request: 2 to add (`cron-specs`, `cron-ebay`), 1 to change (the API's restart policy, unset
  to `ON_FAILURE`), 0 to destroy. The Brave key was already on `api`. Craig applied at about
  10:25 UTC; both jobs were created and built. A plan afterwards still lists the restart
  policy line alone: Railway seems to keep its default as unset. The API stayed on
  `cc0c593` with `db: ok`.

- **2026-09-26 (Batch T8a shipped, `e2142b7`)** — Craig said OK to merge and to keep Price
  alerts always in the menu. Production serves `e2142b7` with `db: ok`; migration 040 is
  applied. CI failed once, on three new database tests reading objects a refused request had
  expired, and passed after the fix. The schedule waits on Craig's config apply.

- **2026-09-26 (Batch T8a built, not merged)** — eBay price alerts and the deal scan, on
  `feat/t8a-ebay-alerts`. Probing eBay live shaped it: about 200 new UK Blu-ray and 4K listings
  every two or three hours, so the scan reads them all for a few calls a pass. The browser
  check, as Mark, found an older Deals bug (a long title widened the card past a phone's
  edge), fixed. The merge waits for Craig because it declares a Railway job (#218).

- **2026-09-26 (Batch T10 shipped, `db75229`; valuations current)** — Craig said go on the
  plan. T10 searches again, once, a queued disc whose film was identified since its search.
  Local gate and CI green first time (1,467 passed); production serves `db75229` with
  migration 039. A batch run by hand searched 5 discs again and settled 2, and gave 82 discs
  specs in all; the queue went from 197 to 257 because 143 discs were searched for the first
  time. The 92 valuations T9 made due were priced: 85 priced, 7 not. Total £23,636.80.

- **2026-09-26 (T8 split; T10 added)** — Craig chose to split T8: T8a, price alerts and the
  deal scan, first; T8b, "Connect eBay", after his eBay set-up. He also chose T10: a queued
  disc whose film was identified after its search is searched again, once. All three are in
  `docs/phase-batches.md` (#216) and wait for his go on the plan.

- **2026-09-25 (Batch T9 shipped, `4d16723`: live run and knock-ons)** — At Craig's go, main
  was merged into the branch, and the local gate and CI were green. Production serves
  `4d16723` with `db: ok` and migration 038. The live run applied the approved plan once:
  156 identified, 166 for Craig, 35 set aside, 0 left alone, 0 failed, 80 Brave searches
  recorded. In one spec batch the second look settled 9 discs of identified films, and 87
  discs gained specs; the queue went from 136 to 197. One valuation pass re-priced 41
  films and formats, and 92 remain due. The Identify films page was checked in a browser
  against the live data. No failures on the way.

- **2026-09-25 (T9 built; dry run with Craig)** — T9 is built on `feat/t9-identify-films`:
  a title reader, a matcher that uses TMDB, its alternative titles and TV index, then one
  Brave search, an audited identification whose merges carry every row and can be undone,
  and the Identify films page. CI failed twice on the page's tests, which shared one session
  across requests, and passed on the third. The first dry run made two wrong calls, both
  fixed: a 2007 film for "The Devil and Daniel Webster" (the 1941 film holds that title only
  as an alternative one) and "Munch" set aside as TV off an unrelated series. The second
  lost its plan when Neon dropped a connection held through the searches; the dry run now
  holds none. The third: 156 identify, 166 for Craig, 35 set aside, 26 Brave searches. No
  nightly spec batch has run.

- **2026-09-25 (the first valuation finished)** — Day two, at Craig's 24 Sep word: 707 eBay
  calls, 620 films and formats priced, 87 not priced, none failed, nothing left due. All
  1,457 physical discs are now checked: 1,262 priced, **£22,810.28 at current asking prices**.
  Not priced: 98 of the 319 discs of unmatched films, 97 of the 1,138 of matched ones.

- **2026-09-25 (T9 written up; checks)** — Craig's session renewed silently on 24 Sep, so
  #200's fix is proven live. The 25 Sep reminder run sent no cinema pushes (#210). The
  Brave key is still not in Railway. T9, identifying the 366 unmatched films, is defined
  in `docs/phase-batches.md` and waits for Craig's go.

- **2026-09-24 (Batch T7 shipped, `160f842`, `bfc28e7`)** — T7 merged once Craig's Brave
  key was in. Three watched batches: 314 searches, 188 pages fetched, 178 discs with
  specs, no halts. None of the 10 Sep pages was a UK edition, so none was copied. The
  year check caught 10 remakes and 2 doubtful identifications. A matcher fix ("&",
  leading articles, publisher brackets) and a second look at the queue settled 10 more.
  136 discs wait for Craig. Nightly batches wait for the key in Railway and a config
  apply (#213).

- **2026-09-24 (Batch T7 built, not merged)** — Brave search proposes each disc's
  Blu-ray.com page; one UK page for the right film and format is accepted, the rest wait
  on a new Disc specs page. Nightly batches fetch under #110's rules, and the page's year
  is checked. The 10 Sep specs were mostly US pages, so they are copied only when the
  search confirms a UK edition. Branch `feat/t7-bluray-backfill` (`829737f`), CI green.
  It waits for the Brave key. The local gate gained the shared type-check and build
  after CI caught what they miss (#212).

- **2026-09-24 (the old Supabase data)** — Garmin Coach needed the space, so the first
  version's tables in the shared Supabase project were archived to Craig's Mac and dropped
  (Gotcha 30). This app's code, data and hosting did not change.
- **2026-09-24 (fixes, and T6's first valuation)** — The scheduled jobs' first real runs:
  the shop check at 03:04 UTC and the reminders at 08:04 UTC. The reminders pushed Craig 27
  releases, 23 of them cinema dates; release pushes are now disc releases only (`59808f4`,
  #210). The first valuation ran at Craig's word: 641 of 1,457 discs priced, £11,844.31 at
  asking prices. A dropped eBay connection stopped the first of its two runs at call 574;
  such failures are now retried (`e256d65`, #211). Mark's push registration expired. No
  session renewal yet, because nobody has opened the app since the tokens lapsed.

- **2026-09-23 (Batch T6 — collection value, `9acd0ee`)** — A valuation run prices each
  owned disc at current eBay asking prices with the film page's own estimator: one search
  per film and format, three listings or "not priced", 750 calls per UTC day, re-priced
  every 30 days. Home shows the total and how many discs it rests on; each copy shows its
  stored value. Migration 036 is live. Nothing is priced yet: the first full run is
  Craig's (`OWNER-ACTIONS.md` 19). CI failed once, on strict mypy, which the documented
  local command never ran; the command is fixed (#209).

- **2026-09-23 (Batch T5 — releases, `1e08f40`)** — The calendar asks TMDB for GB releases
  by type, six months ahead. Discs aren't genre-filtered. The calendar refreshes itself
  when read and more than a day old. "Coming to disc" lists the next releases from today,
  and Home leads with five. **Live run: 28 disc releases** (18 4K, 10 Blu-ray) and 131
  cinema dates, with no errors. Migration 035 is applied. CI failed once: a background
  refresh leaked rows between tests. It was fixed and green (#208).

- **2026-09-23 (Batch T4 — movie night, `99b04c0`)** — A night opens on its shortlist,
  showing your own vote on each film. The deck says Skip and Add. "Send to Mark" puts him
  in the night and pushes a notification that opens it, and Share link uses the share
  sheet. **Found:** movie-night notifications had only ever been queued, so no match had
  ever reached a phone; they now go out at once (#207). CI was green first time.
  Production serves `99b04c0` with `db: ok`. The two-phone check is Craig's.

- **2026-09-23 (Batch T3 — navigation and the Archive row, `90d6994`)** — Phones get five
  tabs (Home, Archive, Add, Movie night, Search) with 11px labels. There's no slide-out
  menu any more: the top bar shows the page's title, a back arrow below a destination, and
  your initial, which opens a new "You" page with everything else. The Archive's controls
  are one row at every width, and runtime from/to is a filter, a chip and a
  saved-collection key. CI failed once on a Postgres-only test that pins the saved-collection
  wire shape; it was fixed and green, and production serves `90d6994` with `db: ok` (#206).

- **2026-09-23 (Batch T2 — one search, `fe409f3`)** — Owned results say when *you* last
  watched them. Films not in the collection follow them, from TMDB, with a UK streaming
  line; an owned film nothing has identified is flagged rather than hidden. There's a film
  card for strangers, with Add to Wanted and Suggest for movie night, and movie night's
  suggest box uses the same live search. Picking a result on a phone now closes the
  search sheet. Fixed on the way: the web schema rejected films with no disc (#205).
  Green first time in CI (1,209 passed, the 19 new ones against Postgres), and
  production serves `fe409f3` with `db: ok`.

- **2026-09-23 (scheduled jobs fixed, `aeb87aa`; Group T approved)** — Craig said yes to the
  jobs fix and to Group T, and no to applying for eBay's Buy API. A job now runs without
  the web server's secrets, and `src.main` refuses to start as a job (#204). CI failed once
  on a new test that read secrets from the environment. It was fixed and green on the
  re-run, and production serves `aeb87aa` with `db: ok`. The first cron runs are due at
  03:00 and 08:00 UTC on 24 Sep.

- **2026-09-23 (the 23 Sep snags reconciled, and sign-in renewal fixed, `aa112bd`)** — Craig
  raised 14 snags. Each was checked against the code, live Neon (read-only) and live TMDB,
  and the results are in `docs/owner-snags-2026-09-23.md`. Found along the way:
  - **Session renewal had never worked:** 30 sign-ins and 0 renewals. Fixed on
    `fix/session-renewal`. CI was green (1,175 passed, including the 4 new Postgres
    tests), and production serves `aa112bd` with `db: ok`.
  - **Both scheduled jobs crash on import every day,** because they're missing web-only
    secrets.
  - **`release_calendar` hasn't changed since 9 Sep** and holds no physical rows. That
    contradicts S6's record, which is now corrected.

  Craig's answers:
  - fix the sign-in bug without making it a batch
  - five-tab navigation (#201)
  - Blu-ray.com option A (#202)
  - an eBay alert and auto-buy hybrid (#203)
  - diagnose the jobs

  Group T is proposed and not approved.

- **2026-09-20 (identification tidy-up — and Jack the Ripper got its disc back)** — Ran
  `--identify` over both diaries at Craig's instruction after the import above. **3 films
  identified**, all from Mark's: *Nocturnal Animals* (340666), *The Firm* (37233, retitled
  from `Firm, The`) and *The Secret Identity of Jack the Ripper* (220168).

  **The third was a merge, and it repaired a split the refresh had made.** The fresh sheet
  lists the film as plain `Jack the Ripper`, which matched nothing and arrived as a new
  title-only row carrying the disc — while the old `The Secret Identity of Jack the Ripper`
  row kept its 2 watches and no disc, one of the two genuinely-stranded films from 2026-09-18.
  Mark's diary resolved the new row to 220168, `apply_identification` found the existing row
  and merged them, and the disc and the history are back together. `movies` 1,888 → 1,887,
  and **0 orphaned watch rows** created by the merge.

  Watch rows on disc-less films: **7 → 5** (*Misery* 2, *Project Hail Mary* 2, *Crime and
  Punishment* 1 — the first two were already disc-less before any of this). **Unidentified
  films holding watch history is back to 1**, and that one is *The Pacific*, a miniseries
  TMDB's film search cannot match. Craig's diary reported 1 film to identify and identified
  0, which is that same title.

- **2026-09-20 (diary re-run after the refresh — 11 new watches)** — Additive run of both
  diaries now the 34 new films are catalogued. Craig 1, Mark 10; `watch_log` 1,555 → 1,566.
  Mark's are mostly the Agatha Christie TV films and the noir downloads the April sheet
  never listed — *Murder in Three Acts*, *Thirteen at Dinner*, *Appointment with Death*,
  *Murder Is Easy*, *Way Out West*, *Blood on Satan's Claw*. **Unidentified films holding
  watches went 1 → 3**: *The Firm* and *Nocturnal Animals* arrived in the refresh without a
  `tmdb_id` and have now been watched. `--identify` was deliberately not passed — it is a
  separate decision from writing watches (#175) and this run was authorised as the import.


- **2026-09-18 (the collection refresh ran — 1,880 discs, 0 watches lost)** — Three batches
  and one live replacement. Batch 41 (`2d2858c`) and Batch 42 (`00bdcd9`) shipped, then the
  fresh spreadsheet replaced the April catalogue: 1,857 items to Trash, 1,880 inserted, 34
  new films, **1,555 watch rows unchanged and none repointed**. All 10 Blu-ray.com spec rows
  are preserved on the Trash items as #195 accepted. 7 watch rows sit on 4 disc-less films;
  two of those were already disc-less before the run.

  **The day's real finding was between the batches.** The first dry run of the fresh sheet
  would have duplicated 401 films and stranded 587 watch rows silently, *because* of the
  identification run done correctly that morning: `upsert_unmatched_movie` reused a film
  only via `title = %s AND tmdb_id IS NULL`, and 395 films had just gained a `tmdb_id`
  (#198). Batch 39's guard passed it — it counts unidentified films holding watches, which
  was 1. Doing the right thing in the right order created the hazard, and only running the
  rehearsal and reading past the summary line caught it. Batch 42 then narrowed the new
  guard after it named two films that were never at risk (#199), on the reasoning that a
  guard with a one-flag override must not cry wolf.

  Also corrected mid-flight: two claims in Batch 40's write-up that a throwaway branch
  disproved — the per-film identification guard is about duplicate *report* lines, not TMDB
  cost, since the matcher already caches searches.


- **2026-09-17 (Batch 40 — identification on a re-run, `78dc054`)** — Craig asked
  whether to import a fresher spreadsheet. Checking the prerequisite turned up that
  `OWNER-ACTIONS.md` 1i step 2 **could not be run**: `--identify` had been unreachable
  since step 1 wrote the watches on 2026-09-15, because the already-imported check sat
  above the match. Two dry runs against live Neon proved it — Craig 593 already imported /
  0 identified, Mark 962 / 0 identified — and no test caught it, because every S8
  identification test identifies on a *first* run, the one case where the two halves are
  separable (#197). The skip now suppresses the watch row alone. Fixed two latent faults
  the change would otherwise have made common: TMDB is called once per film rather than
  once per watch (a failed identification leaves `tmdb_id` NULL and so looked like work to
  redo on every watch), and a later entry follows a row that identification merged away
  rather than writing against the deleted movie. Six tests added; CI ran **1,152 tests
  with none skipped**. A throwaway branch carrying the new tests against the *unfixed*
  importer was pushed first to confirm they actually fail — this batch exists because a
  suite asserted a design and never the sequence. **Nothing was identified and nothing was
  imported**; both live runs remain Craig's.

- **2026-09-16 (Batch 39 — guarded collection refresh shipped, `b1db470`)** — Added
  `--replace-items`: all live items move to Trash in the same locked transaction as the
  import, dry-run reports without writing, and matching/enrichment or database failure
  leaves the live collection intact. The importer now deduplicates source rows against
  live items only; migration 034 replaces the historical unique index with a live lookup
  index so a complete old row can be restored even after its sheet line is reused (#196).
  Postgres CI proves watches survive, existing movies are not overwritten, identified
  replacements reuse their movie, and derived ownership ignores old rows. **The live run
  did not happen** and remains `OWNER-ACTIONS.md` 1k after identification and a fresh sheet.
  Batch-start corrected the safety measurement from 0 specs to 10; Craig accepted losing
  those from the active collection while preserving them on the Trash rows (#195). First
  CI was red because the new test fixture used `None` where the TMDB model requires integer
  budget/revenue; fixed to TMDB's `0`, then branch and `main` gates passed. Production serves
  `b1db470162e7cab62ff1e72036a7fdba690c5c05` with `db: ok`.

- **2026-09-16 (the refresh path chosen, and written up as Batch 39)** — Docs only. Craig
  picked option 1 of `OWNER-ACTIONS.md` 1k: rebuild the discs, keep the films. Decided on a
  measurement rather than a preference — `collection_items` carries no app-created data and
  **nothing references a `collection_items.id`**, so the item identity a refresh-in-place
  would protect is protecting nothing. **Batch 39 — Collection refresh** entered in the
  ledger with criteria authored rather than recovered (#54 does not apply). Tiered 🟡 /
  `xhigh` on Batch 15's precedent: 1,857 live rows, and two silent failure modes — a missing
  `deleted_at` filter empties the collection while reporting success, and replacing before
  identifying splits 586 watches from their discs without erroring. **The live run stays the
  owner's** and waits on a spreadsheet that does not exist yet.

- **2026-09-15 (the importer cannot refresh)** — No code change. Craig proposed a fresher
  spreadsheet import before go live and asked whether identification should wait for it.
  Checking turned up that **re-running the importer over live data refreshes nothing**:
  items dedupe on the spreadsheet *line number* and all 1,857 lines are claimed, while the
  film upsert runs independently and would add orphan `movies` rows with no discs (#192).
  Identification was deferred as Craig asked — but the premise does not hold, because the
  importer cannot back-fill a `tmdb_id` onto an existing row. **A wipe-and-reload also
  stopped being free today**: 397 unidentified films now carry 586 watches and
  `watch_log.movie_id` is `RESTRICT`. Three paths written up as `OWNER-ACTIONS.md` **1k**,
  which now blocks go live. Also flagged: `.letterboxd-export/` is load-bearing for two of
  those paths and exists on one machine (#193).

- **2026-09-15 (the live watch-history import)** — Run at Craig's instruction after Group S
  closed. **1,555 watch rows written** — Craig 593, Mark 962 — matching the dry runs exactly,
  which is the check that a dry run is a rehearsal rather than a different code path that
  prints numbers. 1,101 distinct films; 245 both of them have seen. On this day, Worth a
  rewatch, Most watched and S7's "has he seen it" all have data for the first time.
  **Re-running wrote 0**, proving idempotency against production. 28 ambiguities skipped and
  written out. **Step 2 (`--identify`) deliberately not run** — it rewrites ~397 existing
  `movies` rows and deletes some (#189). **Two corrections:** #159's "Mark rates nothing" is
  true of the 50-entry RSS window and wrong about his history — he has rated 178 of 1,149
  (#190); and `OWNER-ACTIONS.md` 1i's `set -a` command could never have worked, because
  `DATABASE_URL` is unquoted and contains an `&` (#191). **Two credentials were exposed in a
  session transcript** by a careless `head` of `.env.local` — see the Now block.

- **2026-09-15 (Batch S7 — movie night rebuild)** — Group S batch 8 of 8, shipped as
  `804744f`, **green first time**. Votes moved from films onto `movie_night_suggestions`,
  which is the one change that makes three of Craig's five points possible at once (#185):
  anyone suggests, everyone votes on anyone's, and a film outside the Archive — with no
  `movies` row to key against — can be voted on at all. Cards carry cast, runtime, genres,
  who suggested it, streaming for films nobody owns, and **which other participants have
  seen it and when** (empty until S8's import runs). The unseeded `func.random()` that
  contradicted its own docstring is seeded on `md5(session_id ‖ movie_id)` rather than
  having the claim deleted (#187). **The migration is additive** — 13 votes across 2 open
  sessions — with a CHECK written for the database where the backfill did not run (#188).
  The shared list keeps what you have voted on; the other person's vote stays invisible
  (#186).

- **2026-09-15 (Group S complete)** — All eight snag batches from the 2026-09-14 triage
  shipped and deployed in one run. **Six CI failures, none reaching `main`**: four in the
  batches' own new tests (invisible locally, where the Postgres tests skip), one mypy
  strictness difference, and one that was not a code failure at all — `git add` aborting on
  a stale pathspec with its stderr suppressed, so a commit carried only two deletions
  (#184). **Four spec facts were wrong and the code was right each time** (#170, #172,
  #174, and S6's row count). Nine test expectations changed, every one required by a
  criterion and none of them a weakening. **Three owner actions wait**: `OWNER-ACTIONS.md`
  1h, 1i and 1j.

- **2026-09-15 (Batch S6 — physical release dates)** — Group S batch 7 of 8, shipped as
  `b5b3796`. `tmdb/client.py` gains `get_release_dates`; GB type 5 is ingested **beside** the
  cinema date, and Calendar merged with Coming soon at `/calendar` (`/discover` redirects).
  **Coverage measured and reported: 1%** — 1 of 58 forthcoming GB films has a physical date
  (#181), so the disc section leads, is usually empty, and says the number. `classify_physical`
  reads TMDB's free-text note because type 5 cannot distinguish 4K from Blu-ray (#182).
  **One CI failure, from `git add` aborting on a stale pathspec** with its stderr suppressed —
  the first commit carried only two deletions (#184). Sidebar 8 → 7.

- **2026-09-15 (Batch S5 — watch history, ongoing)** — Group S batch 6 of 8, shipped as
  `834c3f1`. Reads the public Letterboxd diary RSS feed and keeps `watch_log` current,
  **reusing S8's matcher and writer whole** — S5 added only `feed.py` and `sync.py`. The
  no-double-count criterion is proved end to end: import from the file, sync the feed, second
  writes zero. `letterboxd_syncs` records every run **including failures**, because a silent
  failure and a sync that never ran look identical and the 50-entry cap makes the difference
  expensive (#180). The panel says when it last ran — seen at 375×812. **The fixture is built
  from recorded element names rather than a captured payload**, so the parser is deliberately
  prefix-blind and a test proves it (#178); `OWNER-ACTIONS.md` **1j** is the one-press owner
  check that settles the real shape. **One CI failure** in the lint job: CI's mypy vs local,
  gotcha 21 again.

- **2026-09-15 (Batch S8 — watch history, the backfill)** — Group S batch 5 of 8, shipped as
  `0a8c813`. Importer, matcher and dry run for a Letterboxd diary; migration `031` adds
  `watch_log.letterboxd_viewing_id`, unique per person, which is **also S5's
  no-double-count criterion, met and tested here** (#176). **Both dry runs executed against
  production and wrote nothing**: 1,555 watches and ~397 identifiable films wait for Craig
  (`OWNER-ACTIONS.md` 1i). **#160's "6 ambiguities" is corrected to 28** (#174) — the shipped
  matcher is stricter, and 22 rows #160 scored as "not in the collection" are really
  questions; 66% unchanged. `--identify` is deliberately a separate flag from `--write`
  (#175). `_apply_identification` extracted to `services/identification.py`. **One CI
  failure**, in this batch's own test, where the code was right and the assertion wrong.

- **2026-09-15 (Batch S4 — quick add within reach)** — Group S batch 4 of 8, shipped as
  `45ec4fa`. Mark can add a disc and a phone has somewhere to do it from: an accented Add slot
  in the bottom bar and a button on Home, both visible below 640px. **Eight endpoints moved
  from `AdminUser` to `CurrentUser`**, not the three the criterion named — the eighth,
  `PUT /collection/{id}/listing`, is what "List for sale" actually calls, and without it every
  visible step of the upgrade flow would have worked and the button would have 403'd (#170).
  Editing and destroying stayed admin-only; the line is where the attribution is (#171). **One
  criterion was wrong in the code's favour** — `GET /retailers` has been open to a viewer since
  Batch 18 and the criterion meant the page (#172). **One CI failure in this batch's own test**,
  which was passing a 409 duplicate off as a role check (#173). Browser pass driven as a
  *viewer* at 375×812 by the harness method #169 records.

- **2026-09-15 (Batch S3 — navigation shape)** — Group S batch 3 of 8, shipped as `a3409f1`,
  green first time. **Fourteen sidebar destinations became eight**, by merging what was thin
  but real (Home+Stats+Insights → `/dashboard`; Notifications+AI settings → `/settings`) and
  hiding what is empty (Box sets, Collections, Deals, Loans). New `GET /nav/sections` supplies
  the four counts; an unknown count shows the item, so a slow request cannot empty the menu.
  **Both states seen in a browser at 375×812 — 8 with the counts at zero, 12 with them full.**
  `navGroups` is built by path rather than index, which is the defect that had already lost AI
  settings from every group. Search moved from the mobile header's second row to the bottom
  bar; `FilterBar` is one control at 375px; `/` opens Home; Export moved to Admin. The empty
  charts are hidden **with their explanations kept** in one line beneath (#167). The signed-in
  browser pass used the repo's DEV-only `VITE_SKIP_AUTH` plus a scratch API stub rather than a
  PIN (#169); nothing from it is in the tree. Decisions #165–#169.

- **2026-09-15 (Batch S2 — app-feel fixes)** — Group S batch 2 of 8, shipped as `baef542`,
  green first time. Form controls **14px → 16px** at touch widths, `touch-action:
  manipulation` moved from buttons alone to `html` and `body`, and the Letterboxd link
  rebuilt on `letterboxd.com/imdb/<imdbId>`. **Pinch-zoom deliberately preserved** and
  guarded by four tests on the real `index.html`, because `user-scalable=no` would have
  suppressed all three gestures at once and looked like a fix. The 16px floor sits in the
  base layer with a `:not()` that lifts it to 0-1-1 so it beats Tailwind's `text-sm` without
  `!important` — `.form-control` alone would have missed `FilterBar`, `CommandPalette` and
  `SearchBar`. Probed against the shipped stylesheet at 375px: ten class combinations, all
  16px; 14px again at desktop. The slug branch is **deleted, not demoted** — it was
  unreachable on all 1,854 rows. **Two criteria stay unmet and are Craig's** — both need a
  phone — recorded as `OWNER-ACTIONS.md` **1h** rather than implied away.

- **2026-09-15 (Batch S1 — gift links removed)** — Group S batch 1 of 8, shipped as
  `43d1ecf`. Both routes, both pages, the model, router, schemas, the eight `lib/api.ts`
  client functions, the zod schemas and their tests, the nav item and the service-worker
  cache exclusion are all gone; migration `030` drops the table. **Re-measured against live
  Neon immediately before the merge: 0 rows, 0 recorded views** — so the drop destroyed
  nothing and the destructive-operation stop did not apply. `030.downgrade` recreates the
  table in full, because `018.downgrade` drops a table that must exist by the time CI's
  reversal reaches it. Production serves `43d1ecf` with `db: ok`, and `/api/v1/gift/{slug}`
  answers 404. **One CI failure:** the new restore test's retailer fixture used
  `scraper_type="generic"` against a CHECK constraint allowing only `built_in`,
  `generic_css` and `custom` — invisible locally, where all 254 Postgres-backed tests skip
  (gotcha 3), and caught the moment CI ran it against real Postgres 17.

- **2026-09-15 (snag batches entered as Group S)** — Docs only. The eight batches from the
  triage written into `docs/phase-batches.md` with acceptance criteria **authored, not
  recovered**, plus a Group S row ordering them S1 → S2 → S3 → S4 → S8 → S5 → S6 → S7.
  `/batch-start` stops on a batch it cannot grep, so the ledger entry is what makes
  `/group-start S` possible at all. Two owner actions are scoped inside their batches rather
  than made group checkpoints: S8's live import (~1,530 watch rows and **396 `movies` rows
  overwritten** with identification data) and S5's first live RSS fetch.

- **2026-09-15 (Letterboxd history retrieved)** — No code, hosting or schema changes. Both
  diaries retrieved in full from the **public** diary pages — Craig 1,173 entries back to Dec
  2013, Mark 1,149 back to Nov 2022, **2,322 total** against RSS's 100. The earlier 403 was
  curl's TLS fingerprint, not a block. 47 paced page loads, once, outside the product; files
  gitignored in `.letterboxd-export/`. Matched live: **1,530 (66%) are films they own** and
  **396 would be identified** by the import; 6 ambiguous across 2,047 distinct films.
  **Letterboxd Pro is not needed** — `OWNER-ACTIONS.md` 1g closed unused, ~£70 saved. S8
  unblocked and resequenced ahead of S5; neither ships a scraper. `DECISIONS.md` #160, #161.

- **2026-09-14 (owner snag triage)** — Docs only: no code, hosting or data changes, and no
  decisions taken. All 11 snags investigated against the code at `8e02399`, live Neon
  (read-only `SELECT`s) and the deployed app at 375×812. Six of the capture's claims corrected;
  five of its seven open questions answered and two dissolved. Seven batches proposed, two of
  them startable with no further decision. Written up in
  `docs/owner-snags-triage-2026-09-14.md`. Three new questions for Craig: Letterboxd Pro
  (~$35/yr per account), whether Mark gets write access, and whether Movie night is rebuilt or
  accepted as built.

- **2026-09-14 (owner snag capture)** — Docs only: no code, hosting or data changes, and no
  decisions. Craig listed 11 snags — Archive header and search placement, merging Calendar and
  Coming soon, page-style zoom, removing Gift links, the menu, Movie night behaviour, quick add
  with an eBay listing offer, Mark-and-Craig-only access, Letterboxd deep links, Letterboxd
  sync, and the opening screen and bottom bar. Written up in `docs/owner-snags-2026-09-14.md`.

- **2026-09-13 (Batch 21 cron diagnosis + Batch 22 §5.9 live attempt)** — Two read-only/
  reversible investigations, no code changes, no hosting changes.

  **Batch 21: root cause found.** `railway status` shows both `cron-scrape` and
  `cron-reminders` as `Crashed`, not merely un-fired. Logs from both name the same
  `pydantic` validation error: `config.py` refuses to boot without
  `JWT_ACCESS_SECRET`/`JWT_REFRESH_SECRET`/`FRONTEND_ORIGIN`, none of which
  `.railway/railway.ts` gives the cron services — only `DATABASE_URL` and the VAPID vars are
  passed by reference from `api`. Every scheduled fire since 2026-09-10 has crashed at
  import time before doing anything. Fix is a hosting change (`railway.ts` + `config apply`)
  and stays the owner's.

  **Batch 22 §5.9: attempted live, not met.** Owner logged in; `POST
  /api/v1/deals/scrape?dryRun=true` run twice, nothing written either time.
  First run: 4 of 5 enabled retailers had `dealsUrl: null` — `apply-built-ins`'s fix
  (`493f031`) was never re-run against production after shipping, so the seeded rows
  predate it. Re-ran `POST /api/v1/scrapers/apply-built-ins` (idempotent, no destructive
  effect) and all 5 gained a `dealsUrl`. Second dry run then surfaced real per-retailer
  problems, checked live in a browser against each site's actual markup:
  - **101 Films** — URL correct; its sale collection genuinely holds 0 items right now.
  - **Arrow Video** — guessed `/collections/sale` 404s; the site has no equivalent page at
    all. Its real discounts are `/c/offers/multibuy/...` bundles ("2 for £40"), a different
    shape than a per-item was/now price.
  - **Powerhouse Films** — real sale page exists (14 pages of items) but every item shows
    only "Regular price"; its discount mechanic is a "3 for 20% off" bundle badge, same
    shape problem as Arrow.
  - **Second Sight** — real sale collection (81 products); some genuinely carry a
    Regular/Sale price pair (e.g. Dog Soldiers, £24.99 → £17.99) but the scraper's selector
    isn't matching that markup, so `check_page_shape` correctly refused the page wholesale
    rather than risk 80 false discounts.
  - **Zavvi** — configured URL 404s; the real page is `/c/offers/flash-deals/film/` and
    has genuine Current-price/RRP pairs across dozens of items, but was never tried because
    the seeded URL guess was wrong.

  **§5.9 remains open.** Getting to ≥ 20 rows / ≥ 3 retailers needs real fixes — a correct
  `dealsUrl` and a markup-matched selector per retailer — not a second live run. Arrow and
  Powerhouse may need a different extraction shape entirely (bundle discount, not was/now).
  Owner decided to stop here rather than write scraper code unreviewed; this is recorded so
  the next session doesn't re-discover it from scratch. `OWNER-ACTIONS.md` 1e updated.

- **2026-09-12 (Batch 22 — deals feed shipped)** — The feature shipped as `c190129`, then
  close-out found and repaired a real configuration path: **Apply built-ins** did not copy
  the four new sale-page URLs or their `was`/`image` selectors, so only the one previously
  seeded retailer could ever contribute deals. `493f031` fixes that merge and adds a
  regression property covering all five enabled shops. Local targeted coverage: 25 deals
  tests passed; the full local ruff/format/mypy, API, shared/web test, lint, typecheck and
  build gate was green. CI `34702596864` passed all five jobs, including real-Postgres
  migration upgrade/downgrade and pytest. Production `/health` reports `493f031` and
  `/health/ready` reports `db: ok`, `push: configured`, `ai: configured`, `ebay:
  configured`. **§5.10 is met; §5.9 remains owner acceptance** — the live sale-page run
  and its ≥20 rows / ≥3 retailers observation are `OWNER-ACTIONS.md` 1e. No hosting,
  credential, destructive-data, or history operation was performed.

- **2026-09-12 (Batch 24 — barcode scan + lookup shipped)** — Fast-forwarded and deployed
  `590504d`; feature CI `34692586230` and post-merge `main` CI `34692681855` passed all
  five jobs. Production `/health` returned the exact merge SHA, `/health/ready` returned
  `db: ok` and `ebay: configured`, and Vercel served the Add Disc route with camera
  permission scoped to self. Craig explicitly deferred the owner-only real-phone timing,
  common-disc correctness and unknown-code fallback observations until after deployment;
  they remain open in `OWNER-ACTIONS.md` 1d rather than being claimed by the green suite.
  The live eBay keyset clears the runtime blocker, but its missing Railway `preserve()`
  declarations remain owner hosting drift in 1b. Decision #149.

- **2026-09-12 (Batch 24 — barcode scan + lookup, implementation complete)** — Built the
  scan-first Add Disc flow, `POST /api/v1/barcode/{lookup,confirm}`, GS1 check-digit guard,
  exact-collection duplicate signal, eBay→TMDB candidate chain, confirmation-only mapping
  cache (migration 028), manual-title fallback and barcode persistence on the added copy.
  ZXing `^0.21.3` is Node-20-compatible and loads only when the camera is requested. Added
  unit, API, wire, state-handoff and real-decoder coverage; the latter synthesizes and
  decodes EAN-13 `5051892211475`. Local gate green: 608 API passed / 405 DB-skipped,
  88 shared + 261 web passed, ruff/format/mypy/lint/typecheck/build green; migration 028
  upgrade and downgrade SQL render. Browser-checked scan and title panels at mobile width.
  **Not closed out:** a physical phone scan under two seconds and the live common/unknown
  lookup checks remain owner actions, and Railway still reports `ebay: not_configured`.
  No hosting change, push, merge or production deployment was performed. Decision #148;
  `OWNER-ACTIONS.md` 1b/1d.

- **2026-09-12 (Batch 29 — format upgrade + sale tracking)** — Shipped `f215bf3`. **Both
  criteria met**, no migration. A sold disc keeps its row and `owned_copy()` removes it
  from the views, replacing eighteen hand-written filters across seven routers (#145);
  `listed_for_sale` still counts as owned. Three defects found: no audit row was written
  at all (`listing_status` was unaudited), a bespoke `listing_sold` action type is refused
  by §3.20's closed CHECK, and `copyCount` was `ge=1` so selling your only copy 500'd the
  film's page (#146, #147). CI red once — a test borrowed a disc from the catalogue, which
  exists on Neon and not in CI's empty Postgres. Group I is complete.

- **2026-09-12 (Batch 28 — eBay integration)** — Shipped `b2a6c27`. New `src/ebay/` package
  (Browse client with a cached application token, match filter, segmented median,
  pre-filled listing URL), two admin endpoints, an `ebay` field on `/health/ready`, and a
  **Value and resale** panel on each owned copy. **4.3 met** — Option A does not exist, so
  Option B is primary and prefill was confirmed in a browser: the parameter is `title`
  (`DECISIONS.md` #142). **4.1's acceptance NOT met — a live production call and the
  owner's.** Proven instead against two captured 200-listing payloads: naive £24.74 against
  a matched £9.99 from 29 plain Blu-rays. Two guards were wrong first time and the fixtures
  caught both (#143). **Production reports `ebay: not_configured` — the Railway keyset
  variables were never set** (`OWNER-ACTIONS.md`).

- **2026-09-11 (batch criteria recovery)** — Recovered acceptance criteria for the seven
  remaining planned batches — 21, 22, 24, 29, 33, 34, 38 — verbatim from §16 at
  `d94a6b8~1`, per `DECISIONS.md` #54, and wrote them into `docs/phase-batches.md` as a new
  section. All 69 quoted lines verified against the archived document programmatically; the
  one deliberate deviation is dropping the decayed `Sonnet 4.6` / `Opus` annotation while
  keeping the tier emoji, following Batch 11's precedent. Recorded three criteria the repo
  already contradicts (Recharts, Amazon, Supabase Vault) and corrected two stale ledger
  claims (the `cryptography` risk note, Group H's eBay block on Batch 24). `DECISIONS.md`
  #141.

  Also found, while checking Batch 21's data gate: **the nightly scrape cron has not fired.**
  Applied 2026-09-10 on `0 3 * * *`, it had produced no `scrape_runs` row by 22:26 UTC on
  2026-09-11, 19 hours past its first scheduled run. §5.5 is failing rather than pending and
  Batch 21 is blocked behind it. Recorded in `OWNER-ACTIONS.md` #1; not acted on, because
  hosting is an owner action.

  Gate green locally: 508 API tests passed, 239 web + 79 shared, ruff clean, mypy clean on
  118 files, web lint 0 errors, typecheck clean, production build passes. Docs-only change.

- **2026-09-11 (brand hierarchy correction)** — A rendered design review reversed the
  over-application of photographic identity artwork from `00414f5`. Navigation and loaders
  now use the compact vector mark; desktop sign-in uses the complete 440 px horizontal
  lockup in a restrained editorial panel; mobile sign-in no longer stretches its brand
  row; onboarding keeps the personalised poster as its sole 192 px reveal; and social
  metadata again names the rights-independent 1200×630 card. Added regression coverage for
  those boundaries and for responsive lockup proportions. PR #2 merged as `d961937` and
  main CI run `34578379338` passed all five jobs. Production was rendered from Vercel at
  1440×900 and the mobile breakpoint; Railway reported that exact SHA and `db: ok`.

  One of two duplicate pre-merge CI runs hit the existing timing-sensitive SearchBar
  assertion; the identical push run was fully green and the failed job passed unchanged on
  rerun. No expectation or test was weakened.

- **2026-09-10 (evening, continued)** — **Personalised poster now visible in authenticated header and sidebar.** LoginPage mobile header simplified (removed hero photo backdrop). Sidebar and AppLayout header now display personalised-poster-icon-512.png instead of brand marks — all authenticated navigation surfaces feature the real poster stack with stills from Mark's collection (Jaws, Double Indemnity, An American Werewolf in London). Gate green: 235 web + 79 shared tests, 508 API tests, all lint/typecheck/build clean. Commit `00414f5` deployed to main; Vercel/Railway automatic deployment in progress.

- **2026-09-10 (evening)** — **Phase 1 display fixes deployed.** Photo hero logo sizing corrected on LoginPage (desktop: w-auto min-w-full preserves aspect ratio instead of stretching; overlay opacity strengthened for text contrast). Personalised poster visibility improved across all loaders (h-32 → h-40/h-48, w-auto for aspect ratio, shadow-md for separation, centered on onboarding with responsive srcset). Gate green: 235 web + 79 shared tests, 508 API tests, all lint/typecheck/build clean. Commit `fb6ecbd` deployed to main; Vercel/Railway automatic closure in progress.

- **2026-09-10** — **The approved identity is integrated into the app.** Placeholder icons
  deleted; 18 assets installed under `apps/web/public/brand/` from the untracked design
  system via the new tracked `scripts/brand-sync.mjs`. `BrandMark`/`BrandLockup` apply the
  responsive hierarchy and follow the theme without flashing. Builder extended for the 384 px
  PWA icon, a one-colour notification badge and a rights-independent share card. Fixed the
  `sw.ts` `/icons/` path that never existed, the placeholder blue in the manifest, and a
  28 px mark under its 32 px floor. 235 web + 79 shared tests, 0 lint errors, clean
  typecheck, build passing, CLS 0 on login. `DECISIONS.md` #133–#139.

  **Headless Chrome still aborts on this macOS build** (`_NSCGSTransaction dealloc`,
  reproduced) — but the **CDP route works**: a Chrome launched with
  `--remote-debugging-port` and driven over the protocol captured all 16 branded surfaces at
  2×, no credential involved. That is the mechanism `OWNER-ACTIONS.md` #14 proposes, now
  proven, and `.claude/launch.json` gained a `web-dist` entry that serves the built bundle
  so a session can verify the artefact that ships rather than the dev server.

- **2026-09-10** — **The redesign closed out, with one deliverable knowingly incomplete.**
  Gate green locally from a clean tree and green in CI (`34502543298`): ruff, 192 files
  formatted, mypy across 118 files, **508 API tests**, **213 web + 79 shared**, 0 lint
  errors, clean typecheck, build passing. Merged to `main` and deployed. **The before/after
  screenshots did not get finished** — nine before, three after — because headless Chrome
  aborts on this macOS build and the token-injection route was correctly refused; that is
  recorded as an open deliverable (`OWNER-ACTIONS.md` #14) rather than quietly dropped.
  Three design/deployment calls went to the owner as #11–#13.

  **And for the first time the deployed web bundle was actually run, not just built.**
  Gotcha 3 has always said a green web job is no evidence the app boots — Decision #22's
  white-screen is why. Post-merge, `mcu-app-fawn.vercel.app` was loaded live: the redesigned
  login page renders, **no console errors**, and `document.title` reads `Sign in · The Real
  MCU`, which is #132's single owner working in production. At **375px: zero horizontal
  overflow, one `h1`, zero controls under 44px** — so #131's `@layer utilities` fix is real
  in the shipped bundle and not only in the suite. Authenticated surfaces were not re-checked
  post-merge; they were measured live before it.

  **`docs/brand/` was deliberately not swept into the merge.** 189 files, 56 MB, untracked,
  built in a separate session that morning — and `source-images/` is third-party film
  stills gathered as reference. The committed `VERIFICATION.md` §5 already calls its
  `stack-family/` set "approved", so `main` now references a path the repo does not
  contain; closing that gap is `OWNER-ACTIONS.md` #15, because 56 MB of binaries in
  permanent history and a redistribution question are both the owner's call, not an
  agent's.
- **2026-09-10** — **The UI redesign's live pass, and three claims that did not survive it.**
  The branch's own audit recorded contrast, touch sizing and theme integrity as addressed;
  measuring them found error text at **3.13:1**, champagne on cream at **1.92:1**, and
  `.touch-target` silently inert because it was declared in `@layer components` — Tailwind
  emits that **before** `utilities`, so at equal specificity `min-h-8` simply came later and
  won. Every control that appeared to opt into a 44px floor had been unchanged. Fixed by
  splitting each tone into surface and text tokens across Tailwind's separate `textColor`
  scale (no call site touched), moving the floor to `utilities`, and rehoming ~60 raw
  palette classes. The gate now asserts all 42 contrast pairings (#130–#132).

- **2026-09-10** — **eBay connected, and the checkpoint that was supposed to gate it did not
  exist.** Research before the batch read eBay's own Buy API page — *"intended for eBay
  partners only"* — plus forum reports of small developers being rejected, and called
  production access roughly a coin toss. It is not: a self-service production keyset calls
  Browse at 5,000/day, and `q="Blade Runner 2049 Blu-ray"` on `EBAY_GB` returned **308 live
  listings**. Group I's checkpoint, `OWNER-ACTIONS.md` #5 and — less obviously — Batch 24
  are all unblocked (#126).

  **What was built:** `GET|POST /api/v1/ebay/account-deletion`, the app's **third**
  unauthenticated route, because eBay activates no production keyset until a developer
  either subscribes to account-deletion notifications or claims a "not persisting eBay data"
  exemption that carries account suspension if claimed wrongly (#127). It reads and writes
  nothing, carries **no rate limit** on purpose — eBay polls it and reads a 429 as an outage
  — and answers **503 rather than a wrong-but-plausible digest** when unconfigured. Verified
  end to end from eBay's own servers, not just our probes.

  **The endpoint URL is a literal in `.railway/railway.ts`, not `preserve()`** (#128): eBay
  hashes the URL *it* holds into every challenge, so a byte of drift fails validation with
  nothing to show for it. Both eBay variables were declared for #124's reason — undeclared,
  `apply` would have deleted them and returned the endpoint to 503.

  **And the measurement that will shape the batch** (#129): segmenting 310 live GB listings
  for one film gives **£30.45 across everything and £12.21 for the plain Blu-ray — a 149%
  overstatement**, because the query also returns 4K editions (£50.45 median), collector
  steelbooks (£105.61) and multi-film bundles. `condition` cannot fix it — it is a localised
  display string with 16 spellings for five conditions. `conditionId` can. **"We got a
  number" is not "we got the right number"** — the same lesson as `#122` and today's
  scrape-verdict bug, arriving a third time from a different direction.

  *Left for the owner:* `railway config apply` still shows one line of **pre-existing
  drift** — `deploy.restartPolicyType (null → "ON_FAILURE")`. The live `api` service has had
  **no restart policy since Batch 2** while this repo claimed otherwise; visible only because
  today was the first `config plan` run since that file was written.

- **2026-09-10** — **Checking the retailer selectors found four bugs, and the selectors were
  mostly fine.** The first unattended-shaped run logged 11 failures out of 17. Checked
  against the live sites, one at a time:

  **Eight were not failures.** Arrow answered *"Sorry We Couldn't Find Any Results"*, 101
  Films *"0 results found"*, Second Sight the same — they do not carry those films.
  `not_stocked` required `titled_cards > 0`, so it handled *"results returned, none
  matching"* and let *"no results returned"* fall through to the failure branch. Those feed
  auto-disable: **three quiet nights would have switched a working shop off**, unattended,
  and it had not bitten only because each shop happened to price one film that night.

  **Three were real, and the opposite kind of bug.** Zavvi renders two price markups on one
  page; the selector read only the variant-wrapped one, so a genuine **£16.99** on `Castle
  Freak` was fetched, parsed and discarded. Missed alerts rather than wrong ones.

  **A third, found while fixing the second.** `_select_one` used `select_one`, which for a
  comma list returns document order, not selector order — so Second Sight's
  `".price-item--sale, .price-item--regular"` never had the sale-first precedence it was
  plainly written for. Selector lists are tried in order now.

  **A fourth, found while making the first observable.** `/retailers` computed its
  denominator as `attempted - notStocked`, but `attempted` already excludes `notStocked`
  (`#107`). The real run — 17 attempted, 23 not stocked, six discs priced — rendered as
  *"Nothing to price — no shop had any of the wants"*. A docstring and the web tests both
  asserted the wrong contract, so two sources agreed with each other and disagreed with the
  producer.

  **`#125` supersedes one clause of `#107`, and it is named rather than dropped.** #107
  decided a page with no titled listing *"still takes a strike"*, so a redesign would
  eventually auto-disable the shop. Sound reasoning, wrong premise — it assumed zero
  listings means the site changed, and the measurement says it usually means the shop was
  asked a question. The redesign case survives one level up: it makes *every* want return
  nothing, which is what the new per-retailer flag says. Visibility over auto-disable, the
  owner's call.

  **CI caught what reading did not, twice.** A CHECK constraint rejected the new
  `no_results` status — Batch 16 doing its job, a new state has to be declared. And two API
  tests failed because I had changed expectations rather than fixed bugs: `attempted`'s
  meaning is #107's, not the docstring's. Both invisible locally (gotcha 15).

  Migration `027` is applied to production; 1,857 `collection_items` untouched.
  **Tonight's 03:00 cron is the verification** — and closes §5.5 in the same run.

- **2026-09-10** — **The owner applied the crons and closed three criteria; the live rows
  say which, and which are still open.** `cron-scrape` (`0 3 * * *`) and `cron-reminders`
  (`0 8 * * *`) exist in Railway, and `railway config plan` reads `0 to add, 0 to destroy`.

  **§5.6 met.** A manual nightly run attempted 17, wrote 6, and queued 2 alerts;
  *"Cross of Iron is £12.99"* was **sent and delivered** to a real iPhone. Mark's copy of
  the same alert is `suppressed` with reason `no_subscriptions` — the outbox behaving
  correctly, and the standing evidence that §6.2 is still open.

  **§9.1 met.** Two `claude-sonnet-5` calls in `ai_usage_log` with input and output tokens
  and cost recorded, no error on either.

  **§9.5 cannot be settled from data, and that is by design.** Recognition runs in the
  browser and dictation deliberately fills the input rather than sending it, so a spoken
  question and a typed one write identical rows. Only the owner can confirm it.

  **One thing to look at, not yet acted on.** That run recorded **11 failures out of 17
  attempted**, every one *"no price found — the selector matched nothing usable"*, against
  retailers where six other lookups succeeded in the same pass. 23 more were correctly
  `not_stocked`, and no retailer was auto-disabled. It is not a regression from today, but
  after `#122` — a parser that matched its own invented fixture and nothing the site
  served — "the selector matched nothing usable" is a sentence worth taking at face value
  rather than assuming it means the shop is out of stock.

  **A permanent, benign plan diff.** `api deploy.restartPolicyType` reports as changing on
  every plan: Railway stores it absent while `restartPolicyMaxRetries: 3` persists, so
  `ON_FAILURE` appears to be the default normalised to null. It was **not** removed from
  `railway.ts` — the default is undocumented, and changing a production restart policy on a
  guess is not worth a tidy plan. The number that matters is still `0 to destroy` (`#124`).

- **2026-09-10** — **`railway config apply` would have deleted two live credentials, and
  had been able to since the day they were set.** Found by running the read-only
  `railway config plan` before adding the cron services: it read `2 to add, 3 to change,
  **2 to destroy**`, and the two were `api.ANTHROPIC_API_KEY` and `api.TMDB_READ_TOKEN`.

  Both were set in the Railway console on 2026-09-09 and never declared in
  `.railway/railway.ts`. IaC removes what the file does not declare, so it read them as
  drift. Applying would have **recreated the TMDB outage of 2026-09-09 exactly** — every
  TMDB-backed feature answering 502 behind a fully green gate — and taken the assistant
  with it. The JWT secrets were a quieter version of the same thing: declared as generated
  values but sealed, so they cannot be read back to compare, so every plan reported them as
  changing and an apply would have signed both people out. `DECISIONS.md` #124.

  All ten API variables are now `preserve()` — which names a variable without putting its
  value in the repo — and the plan reads **`2 to add, 1 to change, 0 to destroy`**.

  **The two crons are declared rather than clicked.** `cron-scrape` and `cron-reminders`
  are services in `railway.ts` sharing the API's image at a different entry point, taking
  `DATABASE_URL` and the VAPID keys **by reference** from `api` so each secret has one copy.
  `restartPolicyType` is `NEVER`: they make live requests to real shops, and retrying a
  failed night automatically would turn one bad night into three. All that is left for the
  owner is `railway config apply`, which stays his because it is a hosting change.

  *What made the trap invisible:* `.railway/README.md` warned against running `apply`
  outside close-out, which reads as caution about changes you meant to make. The hazard was
  the opposite — a change nobody authored, produced by the file's silence. The README now
  says to read the destroy count first.

- **2026-09-10** — **Writing out the owner's remaining steps found a live data-loss bug.**
  §5.6 needs a want whose `max_price` sits above its current price, and there was no way to
  set one on a want you already had: the field existed on the add form and nowhere else.

  Adding that control meant reading the update path. `PUT /api/v1/wanted/{id}` **replaces
  the row** — every field on its request model defaults to `None` — and the web app's one
  call site sent `{isActive}` alone. **Every press of "Stop looking" or "Look again" also
  nulled the format, the edition, the maximum price and the notes**, silently, in
  production, with `admin_actions` recording it faithfully as a change nobody had asked
  for. `DECISIONS.md` #123.

  The endpoint is not the bug: `PUT` means replace. The client now sends the complete
  resource with only the changed field overridden, `updateWanted` takes the row's own
  `currency` instead of hard-coding `GBP` where no caller could override it, and two tests
  pin both halves — the toggle round-trips every preference, and the endpoint's
  full-replace contract is asserted so the next person reads it as the contract rather than
  patching the API to be lenient.

  **A verification note worth keeping.** Confirming the new control had deployed by
  comparing the local bundle hash against Vercel's was wrong twice over: Vercel injects
  `VITE_API_URL`, so the hashes can never match, and Vercel answers an unknown
  `/assets/*.js` with `index.html` at **200**, which reads as "the file is there". The
  reliable check is to read the deployed `sw.js` precache manifest, fetch what it names,
  and grep for a string only the new build contains.

- **2026-09-10** — **§3.7's live run found that Batch 23's scraper had never worked, and
  the fix's own re-run found a second bug.** The owner accepted `#110`'s risk and asked for
  the run (`#121`).

  **First pass: ten pages fetched, `200` on all ten, zero specs extracted.** The parser
  looked for `<div class="row"><strong>Codec:</strong>`; the site serves
  `<span class="subheading">Video</span><br>Codec: MPEG-4 AVC<br>` — section headings with
  bare `Label: value` lines and no `<strong>` anywhere. `_label_of` returned `""` for every
  node on every page.

  **The suite could never have caught it.** `test_specs.py`'s `PAGE` was hand-written to
  match the parser. Fixture and parser agreed with each other and neither had ever met the
  site; eleven extraction tests passed against markup that has never existed. This is the
  third time this project has had a green gate over a broken feature — the missing TMDB
  token, the scraper *test* button that saved nothing, and now this.

  **Second pass: one audio track where the page lists six.** With one captured fixture the
  parser passed, but `Blade-Runner-2049-4K/189774` wraps its tracks in a `<span title="…">`
  and Fight Club's page does not, so a `_lines` reading only top-level children flattened
  all six into one string — and gave that one track a channel count belonging to the line
  below it, which is worse than storing nothing. `_flatten` recurses now. **One real page is
  a sample of one**, so the 4K page is a second fixture, kept precisely because it disagrees
  with the first about its own markup. It also carried the only HDR block of the ten, which
  the flattened version was dropping too.

  **Third pass met the criterion:** 10 rows of 1,857, 10 distinct release URLs, no halt, no
  currency symbol in any derived field.

  **What held throughout.** Every one of `#110`'s bounds — sequential requests five seconds
  apart, honest user agent, no redirect following, exact release URLs, never a `403`. And
  `apply_specs` checks `is_empty` before touching a row, so two broken passes cost twenty
  wasted requests and **no data**: a parser that stops matching the site writes nothing
  rather than blanking 1,857 rows. `DECISIONS.md` #121, #122.

  **The guard that matters more than the fix.** `TestTheFixtureIsReal` asserts the fixtures
  stay captured — provenance line present, `<span class="subheading">` rather than
  `<strong>` rows, price cell still in place. A fixture written to match the parser is the
  bug; a test that says so is the guard.

- **2026-09-10** — **The two Railway crons had nothing to run.** Found while walking the
  owner through his remaining close-out steps: `OWNER-ACTIONS.md` told him to point a cron
  at `POST /api/v1/scrapers/daily` and `POST /api/v1/notifications/run-reminders`, but both
  are `AdminUser`-authed and an access token lives 24 hours. **A cron container has no
  browser, no login and nothing to refresh, so neither endpoint was callable by a scheduler
  at all** — the owner action could not have been completed as written. Batches 11 and 20
  each shipped the endpoint half and left the command half unbuilt.

  `src/scripts/daily_scrape.py` and `src/scripts/run_reminders.py` are those jobs as
  commands, matching the precedent `#60` set with `refresh_completion_sets.py` — whose whole
  point was that scheduling should be *"one console action rather than a piece of
  engineering"*. No new credential (the container already holds `DATABASE_URL` and the VAPID
  keys) and no second authentication path on the API; the endpoints are untouched. A shared
  secret was offered as the alternative and the owner chose the scripts. `DECISIONS.md` #119.

  **The exit code is the behaviour worth testing**, because it is the only thing a scheduler
  reads: a failed retailer exits 1 and names the shop and the reason, a shop that simply does
  not stock a film exits 0, and `--dry-run` is opt-in on the scrape — a nightly job that
  defaulted to writing nothing would be indistinguishable from one that works.

  **One seam moved.** `push_sender` left `routers/notifications.py` for
  `src/services/push_transport.py`, so a scheduled job does not import FastAPI and the whole
  route table to obtain a transport; the router re-exports it and a test asserts the two
  names are one object.

  **CI cannot prove the container runs these**, because it never builds the image — so
  `test_deployment_config.py` asserts the contract they depend on instead: `WORKDIR /app`,
  `PYTHONPATH=/app`, the whole `src/` tree copied, and the command line in `OWNER-ACTIONS.md`
  matching the module that exists. A moved `WORKDIR` would otherwise break both crons
  silently, and the first sign would be a scrape that never ran.

  **Also settled with the owner:** the 300 KB photo target is now a recorded decision rather
  than an inference two docs disagreed about (`#120`), and the owner accepted `#110`'s
  Blu-ray.com risk so §3.7's live run can proceed.

- **2026-09-10** — **Batch 23 built: the Blu-ray.com spec scraper, badges and filters.**
  The last of the overnight run's eight batches.

  **#110's bounds are enforced by the code rather than described by it.** Exact release URLs
  only, with the disallowed search routes refused by name; requests sequential and five
  seconds apart, with an honest user agent and no redirect following, because #110 forbids
  evasion; a `403`, `429` or `451` **halts the whole integration** and abandons the rest of
  the batch. The halt is a database row, not a variable — one held in memory lasts until the
  next deploy, and that is precisely the promise that must not break. **Nothing in the runner
  can clear it**, and a test asserts that, because #110 says resuming needs a new owner
  decision.

  **No price, rating or review is extracted, and the page carries all three in the same
  document.** #108 calls the temptation "unusually close to hand", so the parser reads an
  allow-list of labels, the forbidden ones are named, and a test proves the two sets
  disjoint. The fixture deliberately carries a list price, an Amazon price, a rating and a
  review so their absence is demonstrated rather than promised.

  Two more of #108's measured facts changed the code: **audio is rendered twice** behind the
  `(more)`/`(less)` toggle, so extraction targets DOM nodes and de-duplicates; and **Special
  Features was absent** from a real page, so it is nullable rather than assumed.

  §3.8's badges use three genuinely distinct colours — resolution, HDR and audio are three
  different claims, and a row of identical pills makes them one blur. A disc with no specs
  renders **nothing**, not a grey "unknown": the app does not know until it has asked, and a
  placeholder that looks like data is how a catalogue starts lying.

  **§3.7's acceptance is not done and is an owner action.** It needs a live run against ten
  real URLs on a site whose terms prohibit automated access; #110 is the owner's acceptance
  of that risk rather than a permission an agent inherits, and `group-start.md` puts live
  third-party runs in the owner's hands — which is how Batch 19's checkpoint worked too.
  Production reports **0 pages ever fetched**, and `DELETE /api/v1/specs` is there to make
  the whole thing reversible.

- **2026-09-10** — **Batch 25 shipped: photos of a disc.** Bytes in Postgres, resized before
  they get there.

  §3.10 says Supabase Storage and there is no Supabase project; the owner settled storage as
  Neon, so a photo is a `BYTEA` column served by the API — and a real `item_photos` table
  rather than §3.4's `photo_urls`, which designs a list of *external* URLs there is now
  nothing to point at.

  **The resize is why the batch is shaped like this.** §3.10's raw numbers are 5 MB × 5 ×
  1,857 ≈ 46 GB, in a database that measured **36 MB** live today. A phone's 4032×3024
  photo now stores at about 240 KB — measured in a test rather than asserted in a comment.

  **A disagreement between two in-repo docs, resolved by making it cheap.**
  `OWNER-ACTIONS.md` said the 300 KB cap was "proposed… not confirmed"; `STATUS.md`'s own
  run plan and the batch ledger both listed it as *"(owner, 2026-09-09)"* under "settled
  inputs, so no batch has to ask again". No `DECISIONS.md` entry exists either way. It
  shipped at 300 KB — the number both docs name — with the target as the `PHOTO_TARGET_KB`
  **setting**, so the thing that made it an owner choice ("annoying to reverse once photos
  exist") is no longer true: changing it is one variable and a re-upload.

  **Every upload is decoded and re-encoded.** EXIF orientation applied *then dropped* —
  dropping it without applying is how a gallery fills with sideways shelves; transparency
  composited onto white rather than the default black; and Pillow's pixel ceiling refuses a
  decompression bomb, which is a tiny upload that unpacks to gigabytes.

  **Two blockers turned out not to exist.** Group H said Batches 24 and 25 were "both
  blocked on the same two `vercel.json` fixes". Neither was needed: `camera=(self)` has been
  live since Batch 2, and the photos are served from the API origin `connect-src` already
  allows. **`authFetch` did need a fix** — it forced `application/json` onto every body,
  which for multipart omits the boundary and makes the server parse nothing out of a request
  that looks perfectly normal.

  **Nothing failed in CI.** Green on the first push, 21 new tests.

- **2026-09-10** — **Batch 35 shipped: movie night.** Sessions, an invite URL, a swipe deck
  and match detection over Postgres `LISTEN`/`NOTIFY`.

  **The net-new integration turned out not to be needed.** §8.4 names Supabase Realtime and
  the ledger tiered this batch 🔴 partly for it; `DECISIONS.md` #113 replaced it with
  `LISTEN`/`NOTIFY` and SSE the day before, so it shipped with no new service, credential or
  bill.

  **#113's warning shaped the whole realtime module.** `LISTEN` holds a connection for as
  long as it listens, and taking one from the request pool for a whole movie night exhausts
  the pool and reads as the entire app hanging — Batch 8's paused query in another costume.
  One dedicated connection is opened on the first watcher and closed with the last. Unlike
  #60's cron, two containers is *correct* here: both listen on the same channel.

  **A match is derived, never stored** (gotcha 1b), with `announced_at_utc` the only derived
  state kept so it is announced once. The rule is "everyone here" rather than "two" — free
  now, and the difference between a feature that grows and one with a 2 baked in. **The
  other person's votes are invisible**: the stream says only that *a* vote happened, and a
  card vanishing because they swiped it would leak which way.

  `asyncpg-stubs` went in as a dev dependency rather than a mypy override for the module,
  and immediately earned it: asyncpg's listener callback really takes `object`, not `str`,
  because a binary-mode connection delivers bytes.

  **A stale owner action closed on the way past.** `OWNER-ACTIONS.md` still asked "what
  provides realtime for Batch 35?" — a question #113 had answered as an owner decision the
  day before. Marked done rather than asked again.

  **Nothing failed in CI.** Green on the first push, 16 new tests. §8.4's notification
  *arriving on a device* is deferred with 6.2 and 5.6; the match and both notification rows
  are proved.

- **2026-09-10** — **Batch 32 shipped: voice input.** Stage 9 is complete apart from 9.6,
  which `DECISIONS.md` #16 dropped.

  On-device recognition — the browser's engine listens and nothing is uploaded by this app.
  `microphone=(self)` had been in `vercel.json` since Batch 2, so no hosting change.

  **Dictation fills the input and never sends.** The engine mishears; a button that
  submitted on the last word would put a wrong question to the assistant with no chance to
  correct it, and would also make the acceptance criterion uncheckable — "correct
  transcription" is something only the person can confirm, by reading it.

  **Two things that would have been silent bugs.** TypeScript's DOM library declares none
  of the Web Speech API, so the used surface is declared in-repo rather than casting
  `window` to `any` — which accepts a misspelled event name and yields a mic that listens
  and reports nothing. And interim results are reassembled rather than appended: the engine
  revises earlier entries in place, so concatenating each event produces "where where is
  where is Heat".

  **9.5's acceptance is deferred** — it needs a person speaking into a microphone.

- **2026-09-10** — **Batch 31 shipped: role-aware tools, streaming chat, and confirmation
  before any write.** `fe1db05`. Group J is complete.

  **The agent loop is manual and that is the whole design.** The SDK's tool runner drives
  the cycle in one process; §9.4 requires it to stop, hand a request to a browser, and
  resume when a person answers in a *later HTTP request*. So a pending write is a row, not
  an in-memory future — the latter loses every outstanding confirmation on the next deploy.

  **Every call in a turn gets a row, including the reads.** The API insists one
  `tool_result` message answers all of an assistant message's `tool_use` blocks, so a turn
  that both searches and writes cannot send half an answer while it waits. The read runs,
  its result is held, and both go back once the write is resolved. A cancelled call is kept
  and marked, with a result the model reads as a refusal — otherwise its next sentence
  cheerfully reports success.

  **`DECISIONS.md` #12 stays closed.** Tools dispatch to the same endpoint functions the web
  app calls, which are plain async functions taking `(user, db, ...)`, and results come back
  as the same pydantic models the browser parses. No envelope was needed and none was added.

  **"Write" and "admin-only" turned out to be different questions.** Watch history is
  personal — Batch 6 and Batch 37 both scope it to the caller — so `log_watch` writes and a
  viewer keeps it. One axis would have taken it from Mark for no reason.

  Messages store raw content blocks rather than text, because replaying only the text makes
  Claude answer as though a tool call never happened, silently. `sequence` orders them:
  `NOW()` is the transaction's start time and a turn writes several rows in one (gotcha 24).
  The browser parses SSE with `fetch` rather than `EventSource`, which cannot POST or carry
  an Authorization header, and buffers across chunk boundaries — a frame routinely arrives
  split across two reads, and a parser that assumes otherwise drops text with no error.

  **Nothing failed in CI.** Green on the first push, 34 new tests.

  **A stale number corrected while verifying.** The "what the live database holds" block has
  said 3 `wanted_list` rows since 2026-09-09. It is 11, 8 of them live — the three originals
  were soft-deleted and eight boutique titles added during that evening's acceptance run
  (#111). Confirmed that nothing this session wrote to production: 1,857 items untouched,
  8 `price_checks`, and `ai_usage_log` empty.

- **2026-09-10** — **Batch 30 shipped: the Claude client and the AI usage caps.**
  `ecb00dd`. Group J is half done.

  **The model id is config, validated at load.** `docs/phase-batches.md` warned "do not
  guess a model id" — the April spec predates the current lineup by two generations. The
  validator refuses an id this app has no price for, which catches the *worse* failure as
  well as the obvious one: a wrong id 404s loudly, an unpriced one works and silently logs
  every call as free, and a cost cap counting zeros never fires.

  Two more things the spec could not have known: `budget_tokens` returns a **400** on the
  Claude 5 family (adaptive thinking plus an `effort` level replaces it), and assistant
  prefill is gone, so response shaping lives in the system prompt.

  **§9.7 enforces two ceilings, before the call.** A message count alone does not bound
  spend — the same question costs more at the end of a long conversation. Checking after
  the call would still have spent the money, and a test asserts the model is never reached
  once the cap is hit. A refusal is a 200 carrying the sentence, not a 429. The day is the
  person's local day (gotcha 26), and `cost_usd` holds six decimal places because rounding
  a sub-penny call to cents records it as free.

  **Readiness now reports `ai` alongside `push` and `db`,** and live it says `configured` —
  so the Anthropic key really is in Railway, which is the one thing a green gate could not
  have told anyone.

  **Nothing failed in CI.** All five jobs green on the first push, 34 new tests.

  **§9.1's acceptance is deferred and is a one-minute job.** It needs a live call, which
  spends the owner's money on a key held only in Railway; there is no credential on this
  machine and the deployed endpoint needs a login. Open Assistant in the sidebar, ask one
  question — the token count and cost render underneath it.

- **2026-09-10** — **Batch 20 shipped: the nightly price job, drop alerts and the 90-day
  roll-up.** `464e495`. Group F is complete.

  **§5.6 as written could not be built.** *"Postgres trigger after price_check insert …
  queue push"* — a trigger runs inside the writing transaction and cannot make an HTTP
  request. Batch 11's outbox is the queue it would have needed, so detection lives in the
  scrape path and writes a `deals` notification. `price_checks.notification_sent`, the
  column §3.6 designed for the trigger, is still the flag.

  **Alerts fire on the transition, not the condition.** A price at or below `max_price`
  stays that way until the disc is bought; alerting on it nightly would train the owner to
  ignore the category. A substituted format or edition still alerts and **says so** —
  suppressing it hides a real find, sending it silently lets "Deep Red is £15" mean the
  Blu-ray when the want was the 4K.

  **`scrape_runs` is new, and #112's criterion is unverifiable without it.** The counts the
  corrected acceptance is stated in used to exist only inside one HTTP response. They are
  now a row, with every failure carrying its retailer and reason, and a run that dies
  halfway is visible as a run that died halfway rather than as no run at all.

  **One CI failure, and it was the test that was wrong.** The not-stocked fixture used a
  generic whole-page config to exercise `DECISIONS.md` #107's detection, which only exists
  on the card-by-card path — `extract` says so in its own docstring. Batch 19's conservative
  reading is left alone and the fixture is now card-shaped, which is what every enabled
  retailer is. **Recorded because the gap is real for a hand-configured generic retailer:**
  three correct refusals in a row would auto-disable it.

  Verified live: `021` applied, both new tables present, 8 `price_checks` untouched, the new
  endpoints auth-gated. `scrape_runs` is empty and correctly so — **nothing schedules the
  job**, which is why §5.5's *"first overnight run completes"* and §5.6's *"push on a test
  device"* are both deferred to the owner.

- **2026-09-10** — **Batch 11 shipped: notifications and Web Push.** `36d3efa`, plus
  `69d263e` for the readiness check. First of the eight-batch overnight run.

  §6.1's toggles, digest mode and quiet hours; §6.2's per-device subscriptions and test
  button; §5.11's seeded sale seasons and their pre-sale reminder. Web Push is implemented
  directly on `cryptography` against RFC 8291/8292 rather than pulling `pywebpush` and its
  two companions, so `tests/test_webpush.py` can derive the message keys from the
  **receiver** side — the browser's half of the algorithm — instead of proving only that a
  library agrees with itself (`DECISIONS.md` #115).

  **Everything routes through an outbox**, which is what makes §6.1 checkable rather than
  asserted: a disabled category leaves a `suppressed` row naming itself, an evening alert
  leaves a `queued` row due at 07:00, and digest mode leaves three sharing one push. Quiet
  hours carry an IANA timezone — the one place this app is deliberately not UTC, because a
  22:00 window read in UTC is an hour wrong for the seven months of BST (gotcha 26).

  **A hosting step was removed rather than performed** (#114). The plan had the owner
  setting `VITE_VAPID_PUBLIC_KEY` on Vercel; instead the API serves the public key derived
  from the private half, so the two cannot disagree and push works the moment the code
  deploys. And because the remaining key still lives only in a Railway variable — the TMDB
  shape — `/api/v1/health/ready` now reports `push: configured | not_configured | invalid`,
  loading the key rather than checking that a string is present.

  **Two debts paid.** §12.5's overdue-loan push, unmet since Batch 15, now writes that
  batch's unused `loans.reminder_sent`. Batch 9's dropped onboarding notifications step
  (`#50`) is back against real infrastructure: 7 steps for an admin, 6 for a viewer.

  **Three defects CI caught that the local gate could not.** A partial unique index is not
  an `ON CONFLICT` arbiter unless its predicate is repeated — that took down all seven
  deduplicated paths. `UUIDPrimaryKeyMixin`'s `default=` runs when SQLAlchemy builds the
  INSERT, so a hand-built one sent a NULL primary key. And two assertions read the whole
  `notifications` table, where migration `002`'s seeded profiles mean a reminder correctly
  writes more rows than the fixture creates. All three are gotcha 15: a green local run says
  nothing about SQL.

  **The dependency audit rejected `cryptography` 48.0.1** over PYSEC-2026-3552/3553/3554.
  The `<49` pin that produced it was mine, added so this laptop could install a wheel; it
  was removed rather than defended. The cost is that this machine now runs 48.0.1 while CI
  and Railway run 50.0.1 — recorded as gotcha 28 rather than hidden.

  Verified live, not merely green: `020` applied to Neon with all three tables present,
  every notification route `401` while a made-up sibling `404`s, and `push: configured`.
  **§6.2 is deferred to the owner — it needs two real devices.** A daily cron for
  `run-reminders` is a new owner action.

- **2026-09-09** — **An audit session, not a batch session. Three beliefs about what was
  blocking the queue turned out to be false, and one production outage had been invisible
  behind a green gate.**

  **`TMDB_READ_TOKEN` had never been set in Railway.** The *Add a film* panel reported "TMDB
  search is temporarily unavailable"; TMDB was fine, and both credentials in `.env.local`
  returned 200. `config.py:70` defaults the token to `""`, so the API booted happily and sent
  `Authorization: Bearer ` on every call, which TMDB answered 401 and the routers converted
  to a 502 whose wording claimed transience. The blast radius was every TMDB-backed feature in
  the deployed app. Set the same day, along with VAPID keys and `ANTHROPIC_API_KEY`; Mark's
  PIN was set too, so both profiles can now sign in.

  **The scraper acceptance run had never saved a row.** The setup steps had been done — Arrow
  corrected to `arrowfilms.com`, five shops enabled — but `price_checks` and `wanted_list`
  were both empty, so the criterion everyone believed was met had never been attempted. It has
  now produced its **first real price**: Arrow Video, *Misery Limited Edition 4K UHD*, £25.00,
  an exact 4K match with no substitution, verified independently against the live site.

  **A 4K want answered with a Blu-ray turned out to be correct.** Zavvi has no 4K *Nope* at
  all — searched with and without the format term, the only *Nope* disc on the site is
  `/p/blu-ray/nope/`. The fallback and its `substitutedFormat` flag behaved exactly as #102
  specifies. The bare-title search also returned seven Magic: The Gathering and Disney
  t-shirts, every one correctly refused: the Jaws beach towel case, caught.

  **Three working scrapers had been auto-disabled for telling the truth** (`DECISIONS.md`
  #107). 101 Films, Powerhouse and Second Sight each returned a real catalogue page for
  *Misery*, extraction parsed it correctly, and #96's title rule refused every listing because
  none of them was the film. Three correct refusals read as three failures and switched all
  three shops off. `ScrapeOutcome.not_stocked` now separates "the shop answered and has not
  got it" from "the scraper is broken", read from card counts rather than the rejection
  message — because `check_shape` stops at "no price found" before reaching its title rules,
  and Zavvi's real answer for `?q=Nope 4K` leads with a priceless *Cujo* that would otherwise
  have been filed as a broken selector. The three shops were re-enabled with their counters
  zeroed. **Zavvi still carries 2 strikes** from a genuine throttling failure.

  **Batch 23's source settled and Batch 26 dropped** (#108, #109). Specs are scraped from a
  URL supplied per film rather than from the site's search, which `robots.txt` disallows; a
  real page was measured and returns every field §3.7 asks for. **#108's reasoning that this
  therefore "stays inside what the site allows" was wrong**, and #110 — written earlier the
  same day by a parallel session — supersedes it: absence from `robots.txt` is not
  permission, and the access proceeds as an owner-accepted risk instead. Three constraints recorded: the page also carries
  third-party prices the scrape must ignore, `(more)`/`(less)` toggles duplicate the audio and
  subtitle blocks in the flattened text, and `Special Features` can be absent. Shelf QR is
  dropped — Batch 6's location filter already answers the question it existed for. Ledger
  arithmetic re-derived rather than decremented: **37 batches → 24 sessions**.

  *Storage for Batch 25 is settled as Neon* (owner), meaning photo bytes in Postgres. The
  per-photo cap and Batch 35's realtime provider are both proposed but unconfirmed, and sit in
  `OWNER-ACTIONS.md` rather than being taken silently.

- **2026-09-09** — **Batch 27's security review: no findings at its bar, four real defects anyway.**

  The review you asked for ran against `feat/27-gift-links` before the merge. It verified all
  six intended properties with file-and-line evidence and reported **no security findings at
  its confidence bar** — but it surfaced four real defects, all fixed on the branch before it
  merged:

  | Found | Fixed by |
  |---|---|
  | The retailer-link builder ran **inside** the per-film loop — 50 identical `retailers` queries for a 50-film page, on the unauthenticated endpoint | hoisted; a test asserts exactly one `FROM retailers` per page |
  | **The service worker cached `no-store` responses.** It matched any GET under `/api/v1/` by pathname alone, so a gift page a family member opened was stored for 24h in *their* browser — and the route's own comment claiming the API sets no `Cache-Control` had become false | same-origin only, both capability URLs excluded, comment corrected (`DECISIONS.md` #87) |
  | `Decimal("NaN")` **parses**, so the `<= 0` guard raised rather than being caught — a 500 on an admin field in **Batch 18's already-merged code** | `is_finite()`; tests cover NaN, Infinity and sNaN |
  | `view_count += 1` was a read-modify-write in Python | atomic `SET view_count = view_count + 1` |

  Two things it named as conscious trade-offs rather than defects: the slug is stored in
  plaintext (`DECISIONS.md` #84 — a gift link must be re-shareable, unlike Batch 17's hashed
  feed token), and it transits request logs the way any path parameter does.

  **One process failure worth keeping.** The first review attempt failed before doing any work
  (monthly spend limit) — and I had *already* written "Reviewed" into the ledger and the commit
  message. That claim was corrected in `247ee25` and the branch was held unmerged until a
  review genuinely ran. Nothing is a review until it returns findings.



- **2026-09-09** — **Batch 23's Blu-ray.com risk was accepted explicitly, not explained
  away by `robots.txt`.** The site's Legal Notices prohibit automated reuse even for
  private/internal calculations, which supersedes #108's claim that exact release-page
  fetching is allowed. The owner accepts the practical risk, including the one-time
  1,857-item backfill; #110 keeps exact public release URLs, no site search or authentication,
  sequential rate limiting, indefinite caching, provenance for reversible cleanup, and a
  hard stop on `403`, `429`, an objection or a hosting complaint. Written permission is
  preferable but no longer blocks Batch 23.

- **2026-09-09** — **A want can now name an edition, not just a format.** Arrow sells *Deep
  Red* on 4K three times — plain £25, Limited Edition £25, Arte Originale slipcover £35 —
  and page order decided which a `max_price` alert was about. `wanted_list` gained
  `preferred_edition` (migration `019`, free text, nullable; the table was empty).

  **Naming the edition is also what makes it findable.** #96's rule refuses a title with
  meaningful extra words, so the slipcover listing was being *rejected outright* — *arte*
  and *originale* read as another film. The wanted edition's words now join that item's
  allowed vocabulary. Verified live against Arrow: no edition → the plain £25 4K; "Arte
  Originale Slipcover" → the £35 disc; "Limited Edition" → the £25 LE; "Steelbook" (not
  stocked) → falls back to the plain 4K and reports `editionMatched: false`.

  **The edition never narrows the search.** Measured: edition terms promote Arrow's exact
  listing, but on Zavvi `?q=Alien Steelbook 4K` returns seven steelbooks and no Alien at
  all. It is a selection input, not a search input (`DECISIONS.md` #104–#106).

- **2026-09-09** — **A want for a format now means that format.** Asked how a want for a
  specific version of a film would behave. It mostly did — `preferred_format` picks 4K vs
  Blu-ray vs DVD — but three defects were found underneath it (`DECISIONS.md` #101–#103):

  1. **Every 4K disc also says "Blu-ray"**, and format preference matched on mention, so a
     £19.99 4K combo satisfied a want for the £9.99 Blu-ray whenever it ranked first. A
     listing is now the *highest* format it names, because that is what is in the box.
  2. **A fallback was silent.** When the wanted format was not on the shelf, a different one
     was priced with nothing said — and `max_price` compares against whatever was priced, so
     an alert was either missed or wrong with no way to tell which disc it meant. The run
     now reports the format actually priced and the UI says so.
  3. **A digital want priced a disc.** `download` had no search term, so it fell back to
     "Blu-ray". Worse, it counted as a retailer *failure* — and three consecutive failures
     auto-disables a shop, so a digital-only wanted list would have **switched off every
     enabled retailer in the app**. Digital wants are now skipped, reported separately, and
     never counted against a shop that was never asked.

- **2026-09-09** — **The Test button was sending shops an unfilled placeholder.** Reported
  from the app: *Jaws* on Zavvi returned **The Sheriff of Fractured Jaw (Dual Format
  Edition)**. The cause was the previous fix's own doing — `ScraperTester` built its search
  URL in the browser and replaced `{query}` alone, so the new `{format}` placeholder went
  to Zavvi as literal text and matched a dual-**format** western. An unfilled placeholder
  is worse than a broken URL: it is extra search terms a shop happily matches, so the
  failure arrives looking like a result.

  Fixed at the root (`DECISIONS.md` #99, #100): `apply_search_template` is now the only
  function that knows what a placeholder means, the client sends the **template**
  verbatim, and the server fills it with the same call the runner makes. The test endpoint
  also now passes the expected title, the preferred format and the retailer's host into
  `extract`/`check_shape` — it had been doing none of those, so it priced whichever card
  came first and never applied the same-site rule. **A test is now exactly as strict as the
  run it stands for.** The tester gained a format selector to match.

  Re-verified against the live shops through the fixed path: *Jaws* at Zavvi → the 4K disc
  at £19.99, all five supported shops return the right film, *Heat* still correctly refused.

- **2026-09-09** — **The scrapers now filter on films, not on names.** Reported from the
  app: searching Zavvi for *Jaws* returned **a beach towel**. It passed all five of #79's
  shape rules — the film's name in the title, £17.99, GBP, a zavvi.com URL — so the price
  of a towel was being written as the price of the film. Fixed, and two more found while
  fixing it (`DECISIONS.md` #95–#98):

  1. **Merchandise.** A listing must now name a disc format in its title or URL. Zavvi's
     first twelve results for *Jaws* were towels, jumpers, T-shirts and a resin statue.
  2. **The film the shop does not stock.** Zavvi has no Michael Mann *Heat*, so it returns
     *Heat and Dust*, *The Big Heat*, *Red Heat* and *Step Up 4: Miami Heat* — each sharing
     a significant word, each passing the generous title rule, each a different film. A
     title carrying meaningful extra words, once format and edition wording is removed, is
     now refused.
  3. **Page-wide selectors.** Each selector ran over the whole page independently, so a
     card with no price node paired its title with the *next* product's price. Extraction
     now reads product cards, which also makes `preferred_format` work for the first time:
     101 Films lists *Bad Lieutenant* on 4K and Blu-ray, and the want says which.

  **Verified against the live shops, not only fixtures.** *Jaws* at Zavvi now returns the
  4K disc at £19.99; Arrow, 101 Films, Second Sight and Powerhouse all return the right
  film; *Heat* at Zavvi and *Don't Look Now* at Second Sight are both refused with a
  legible reason. **Two built-in search templates changed** (`{format}`) and every verified
  built-in gained an `item` selector — so **"Apply these selectors" must be pressed again**
  before the next run, or the live retailer rows keep the old config.

- **2026-09-09** — **Supported retailer paths.** Live page-shape checks settled which of
  §5.3's shops can actually be scraped: **five pass** — Zavvi, Arrow (on `arrowfilms.com`,
  its UK storefront; the seeded `arrowvideo.com` is the US site and returned USD, which the
  shape guard correctly rejected), plus three UK boutique labels added as supported
  replacements — 101 Films, Second Sight and Powerhouse/Indicator. **Four are permanently
  unverified and stay listed with the reason**: HMV and CEX disallow the search routes,
  Amazon blocks automated access, Blu-ray.com is a catalogue (`DECISIONS.md` #91, #92).

  **Three real defects were found and fixed on the way, none of which a green gate would
  have caught.** (1) `_same_site` compared the last two labels, so **every `.co.uk` host was
  one shop** — a listing link off `secondsightfilms.co.uk` to any other `.co.uk` site passed
  the guard. Latent since Batch 19 because no `.co.uk` retailer had working selectors; the
  two new UK labels are the first to arm it (#93). (2) Retailer pages return **relative**
  product links, which failed `_write_check`'s `http(s)://` test — so it returned without a
  row while `written` was incremented anyway, and the same-site guard was skipped entirely
  because a relative URL has no hostname (#94). (3) A **dry run** claimed to have saved
  prices, because `written` was incremented outside the `if not dry_run` guard.

  The Retailers page now carries the whole owner checkpoint as buttons — *Add missing
  defaults*, *Apply these selectors*, *Preview live run*, *Run and save prices* — and Wanted
  gained an *Add a film* panel, because step 4 of the checkpoint previously had no UI at all.
  **The checkpoint itself is still open**: no live `dryRun=false` run has happened, and
  `price_checks` is still empty.

- **2026-09-09** — **External calendar subscription deprioritised.** The in-app release
  calendar remains primary; its RFC 5545 feed remains available as optional convenience, but
  Apple/Google device verification is no longer a current owner action (Decision #90).

- **2026-09-09** — **eBay production developer application submitted.** The owner received
  eBay's confirmation that account review is pending and takes at least one business day.
  The owner-side application action is complete; Group I remains blocked until eBay approves
  production access.

- **2026-09-09** — **Batch 37 shipped — on-this-day + rewatch** (`50a4828`). Phase 11.6:
  caller-scoped anniversary memories and high-rated, not-recently-watched suggestions are
  parsed through shared schemas and rendered on the dashboard. The acceptance is proved by a
  date-controlled Postgres test: a watch logged exactly one year earlier appears today; CI
  ran it against Postgres 17. `watch_log` remains empty in production, so the dashboard says
  why it has no memories yet rather than rendering a misleading empty card. The optional
  daily push is still Batch 11's VAPID-key-gated work.

  The first full local gate failed only because `test_health.py` deliberately pins every
  public route and needed the two new endpoints named; fixed without weakening it. The final
  local gate: 301 passed, 250 skipped (no local database URL); CI's five jobs passed,
  including Postgres-backed pytest. No hosting, credential or destructive operation. API
  production health reports the merged SHA with `db: ok`. Dashboard browser automation could
  not run: `agent-browser` is unavailable in this environment.

- **2026-09-09** — **Batch 36 shipped — command palette + keyboard shortcuts** (`1425f91`).
  Phases 6.3/6.4. A Cmd/Ctrl+K modal indexing every page, the admin-only write action, and
  films — reusing Batch 5's `/search` endpoint rather than re-implementing it — plus
  recently-viewed films in localStorage. Ten shortcuts (`g`-chords, `/`, `n`, `?`, Esc) and
  a help modal, centralized in one `useKeyboardShortcuts` hook; `SearchBar`'s pre-existing
  `/` handler now defers to it via a `mcu:focus-search` event instead of the two owning
  the same key.

  **§7.5's `.` shortcut and the palette's "recent AI-assistant conversations" index were
  dropped, not built wrong** — both depend on Batch 31's chat, which does not exist yet.
  Same treatment Batches 8/9 gave dead onboarding steps.

  **Verified live in a browser**: Ctrl+K open, the empty-query page index, fuzzy-filtering
  "wanted" to one result, Enter navigating and closing the palette, Escape closing it, and
  a `g s` chord landing on `/stats` — against the dev server with `VITE_SKIP_AUTH`, since
  the local API wasn't running (no Docker/local Postgres — gotcha 15 again, this time for
  the API itself rather than a migration). **`?` and `/` were not independently
  browser-verified** — confirmed via a raw event listener that this environment's browser
  automation tool cannot synthesize a real `key: '?'`/`key: '/'` keydown (both arrive as
  `key: ''`) — nor was "typing 'blade' surfaces Blade Runner films", for lack of a running
  search backend. All three rest on the batch's 27 new unit/integration tests, which
  dispatch real `KeyboardEvent`s and mock the search endpoint directly.

  No backend, hosting or credential changes; no destructive operation. 547 API tests and
  107 web + 65 shared tests, zero skips. Production serves the merged SHA with `db: ok`.

- **2026-09-09** — **Batch 27 closed out (`888dae7`), after its security review ran.** Gift
  links: a 128-bit slug rather than §3.21's UUID PK or §6.26's 32-bit example; four failure
  modes answering identically; a public response model deliberately unrelated to the admin
  one so no ownership, id, slug or count can leak. **The review found no security findings at
  its confidence bar and four real defects** — a per-film N+1 on the unauthenticated
  endpoint, a service worker caching `no-store` gift responses in a family member's browser,
  `Decimal("NaN")` slipping past a `<= 0` guard in Batch 18's *already-merged* code, and a
  non-atomic view counter. All four fixed with tests before the merge (`DECISIONS.md`
  #83–#87). CI green on `main` (all five jobs); production serves the merged SHA with
  `db: ok`.

  Also corrected here: nine rows of `ARCHITECTURE.md`'s §17 table still read "Not yet built"
  for work this session shipped (rows 5, 9, 12, 16, 19, 27, 42, 43, 44). The close-out step
  that would have caught it — "tick the phase line in the roadmap doc" — has been a no-op
  since Batch 10 removed §16, so eight close-outs in a row skipped it without noticing.

- **2026-09-09** — **Batch 27 built but not merged.** The security review the owner asked
  for was launched and **failed before doing any work** (monthly spend limit), so the branch
  was deliberately held — and a first version of the ledger entry claimed it had been
  reviewed, which was corrected in `247ee25`.

- **2026-09-09** — **Batch 19 shipped — scraper framework** (`bf1b4d5`), **and Group F
  stopped at its checkpoint.** Both of 5.3's and 5.4's acceptance criteria need live
  requests to real shops, which `group-start.md` reserves for the owner — so the framework
  is built and fixture-tested (33 tests) and the runs are handed over. The batch is shaped by
  its own risk note: `check_shape` asserts five properties of every result and discards
  anything that fails, because a wrong selector fetches fine and returns a plausible wrong
  number (`DECISIONS.md` #79). Every built-in reported `verified: false` at the time (#80;
  see #91 for what the live checks later settled). The fetcher
  refuses non-public addresses at every redirect hop — the app's first person-supplied URL
  (#81). CI went red because dependencies are locked with `--require-hashes` and
  `pyproject.toml` alone is not enough.

- **2026-09-09** — **Batch 18 shipped — wanted list and retailers** (`f85aa91`). §3.5 and
  §3.16 built, **paying four debts** from Batches 13, 15, 16 and 17. Two of them surfaced as
  tests that had asserted an absence and now assert the presence — which is exactly why they
  were written that way (`DECISIONS.md` #78). A wanted entry can name a film the collection
  has never seen (#75); `is_active` and `deleted_at` stay distinct (#76); the six seeded
  retailers ship with **no selectors** and say so, because a guessed selector persists a
  plausible wrong price rather than erroring (#77).

- **2026-09-09** — **Batch 17 shipped — release calendar and iCal, closing Group E**
  (`a09c172`). Live ingestion put **32 rows** in `release_calendar`; the re-run was
  idempotent. The `.ics` feed is the app's **first unauthenticated surface**, and its token
  is handled as a refresh token — hashed, rotated, one live per person, revoked-answers-like-
  never-existed (`DECISIONS.md` #71–72). **A security review found a real content-injection
  hole**: a URI property is not escaped, so a newline in `release_calendar.url` injected
  iCalendar properties. Not reachable today; **Batch 19's scrapers would have armed it**
  (#73). The first live ingestion also hit a duplicate-page defect a dry run could not reach
  — gotcha 16 again. **Apple Calendar verification is an owner action.**

- **2026-09-09** — **Batch 16 shipped — watch providers and recommendations** (`d2218ab`).
  Live: *North by Northwest* shows HBO Max plus 6 rent and 6 buy options in GB; 20
  recommendations with 7 flagged as already owned. §7.1 assumed a `streaming_region` column
  that did not exist (#70). **A defect found only in the browser, and it was mine**: a 502
  for a TMDB outage made the page say "waiting for the network" — the endpoint now answers
  200 with an `unavailable` flag, because a status code cannot carry "we are fine, they are
  not" (#68). CI went red on gotcha 21's unpinned-mypy trap and was fixed by needing no
  ignore.

- **2026-09-09** — **Batch 15 shipped — trash, audit UI and lending, closing Group D**
  (`20d1eff`). The permanent delete is the app's first irreversible operation; it gets past
  `003`'s soft-delete trigger with a transaction-scoped `SET LOCAL`, **not**
  `DISABLE TRIGGER`, which is global and would make every delete permanent if a process died
  mid-request (`DECISIONS.md` #64). Proved on live data by destroying Batch 12's leftover box
  set: row gone, cascade fired, audit trail outlived it, 1,857 discs untouched. **"Overdue
  triggers a push" is not met** — push is Batch 11 — and no fake toggle was shipped.

- **2026-09-09** — **Batch 14 shipped — stats, activity feed and export** (`20650b3`).
  Stats at 344 ms median (criterion <1s). **Two of five charts have no data** — `watch_log`
  is empty and no disc carries a price — so they say what they are waiting for rather than
  drawing zeros (`DECISIONS.md` #61). CSV/JSON/HTML export all 1,857 discs; **no
  server-side PDF renderer**, because every option needs system libraries in an image
  Railway builds and CI does not (#62). Downloads go through `fetch` into a blob so the
  token stays out of the URL (#63). Also caught and corrected a false claim in my own
  comment: the collection has **zero** non-ASCII titles.

- **2026-09-09** — **Batch 13 shipped — completion sets, closing Group C** (`22680de`).
  40 sets built live from TMDB, zero errors. Hitchcock 12 of 61, where TMDB returns 129
  crew credits and 65 director ones — the filters that get from 65 to 61 are the batch
  (`DECISIONS.md` #58), because "12 of 91" and "12 of 65" are both plausible wrong numbers
  nothing would flag. Sets are seeded from the collection's own `movie_credits`, so there
  is no name-matching step to get wrong (#57). Ownership is never stored (#59). **"Bulk add
  missing to wanted list" was dropped** — the wanted list does not exist and Batch 18 owns
  it. **"Weekly" is not scheduled**: a Railway cron is a hosting change (#60).

- **2026-09-09** — **Batch 12 shipped — box sets + smart collections** (`881f444`). Three
  tables, seven endpoints, 38 tests. The saved-filter blob is closed off twice: validated
  through a model whose fields are `GET /movies`' own parameters, and *evaluated* by the
  same function that serves `GET /movies`, so a saved collection cannot silently drift from
  the filter bar (`DECISIONS.md` #55). `isComplete` is three-valued — an unrecorded box size
  means unmeasured, not incomplete (#56). `sub_category` deliberately untouched. Driven in a
  browser against live Neon: "Unwatched 4Ks from the 2010s" listed 40 real films. CI caught
  one test of mine that assumed the local catalogue was present.

- **2026-09-09** — **`fix/date-guards-read-the-server-timezone` shipped.** A pre-existing
  red on `main` that no change caused: `date.today()` reads the *server's* timezone, so the
  watch-log default (computed in UTC) and its own future-guard (compared in local time)
  disagreed for the hour after midnight BST. Green in CI all day, red at 00:07 locally.
  Fixed at the root rather than in the assertion — `purchaseDate` carried the same guard,
  and comparing a person's calendar date against any single timezone's "today" is wrong in
  both directions. New `apps/api/src/clock.py`; the ceiling is now the latest date that is
  today anywhere on Earth (`DECISIONS.md` #53). `04bfd44`.

- **2026-09-08** — **`fix/pytest-local-live-data-collisions` shipped — the 4 pytest
  failures Batch 10 flagged are fixed, not just flagged.** Not a scheduled ledger batch;
  closed out on its own branch per the guardrail against folding a pre-existing red into a
  batch. All four were testing the wrong thing rather than merely lacking test isolation:
  one asserted current runtime state (`pin_hash IS NULL`) for a claim that's actually about
  a migration's static seed data, and was destined to fail forever the instant a real PIN
  was set — which happened, correctly, before this fix existed. Rewritten to check
  migration `002`'s seed columns directly, with the migration now exposing
  `SEEDED_PROFILE_COLUMNS` and asserting its `sa.table()` declaration matches it, so a
  future edit adding `pin_hash` to the seed fails loudly rather than silently. The other
  three assumed an empty `movies`/`collection_items` table when filtering by `section` or
  `watched`, and collided with real production rows (38 in "Top Big Cabinet", 413 in
  "Digital", ~1,843 counting as unwatched) the moment they ran against live Neon rather
  than CI's disposable Postgres. Fixed by giving each fixture a shared, implausible `year`
  and filtering on it too — the same narrow-filter-combination convention an existing,
  passing test in the same file already used, not a new pattern invented for the fix.

  All 338 `apps/api`, 26 `packages/shared` and 57 `apps/web` tests now pass locally against
  live Neon — the first time that's been true since these four tests were written. No
  schema change; migration `002` gained a runtime assertion and a renamed constant only.
  Production serves the merged SHA `959b1ca85058daee7b5c2bde5283cbe99d227423` with
  `db: ok`.

- **2026-09-08** — **Batch 10 shipped — the architecture doc is split and its decisions
  table is reconciled.** `MCU_Architecture_v2.1_FINAL.md` (2,639 lines) is now
  `ARCHITECTURE.md` plus an 18-line stub at the old path pointing to it; `§16 Build Phases`,
  an 86-phase plan that named a model ("Sonnet 4.6") which no longer exists, is replaced by
  a pointer to `docs/phase-batches.md` as the roadmap of record. `§17 Resolved Decisions`
  now carries a status verdict on all 50 rows rather than only its original April
  resolution — split into shipped, superseded (with the `DECISIONS.md` # that did it), or
  not yet built. `session-log.md.txt` is retired; its content was entirely superseded by
  the re-scaffold and already reconstructed into `DECISIONS.md` #1–8.

  **This batch had no written acceptance criteria anywhere in the repo when the session
  started** — every other batch has a `### Batch N` section in `docs/phase-batches.md`
  with a `**Goal:**`/`**Acceptance:**`; Batch 10 had only its one-line ledger title. Wrote
  the criteria into the ledger first, from `REVIEW_PLAN_2026-09-07.md` Part C's own words,
  with the owner's agreement, before touching any doc.

  **Two rows of the reconciliation were corrected by reading the code rather than trusting
  the batch log.** The working draft called Sentry, structlog and correlation-ID binding
  "not confirmed built" because no `STATUS.md`/`DECISIONS.md` entry claims them. All three
  are actually wired — `sentry_sdk` in `apps/api/src/main.py`, `@sentry/react` in
  `apps/web/src/instrument.ts`, and `structlog.contextvars` bound to `correlation_id` in
  `apps/api/src/middleware.py` — found by grepping the source before finalising those two
  rows. Web Vitals is genuinely absent, and stayed marked as such.

  **Four `apps/api` pytest tests fail locally against live Neon data** — real production
  rows they weren't written to tolerate (a real PIN where one asserts `None`, 1,857 real
  movies swamping a section-filter assertion). Confirmed unrelated to this batch: zero diff
  in `apps/`/`packages/` against `main`, and this batch's own CI run — against CI's
  disposable Postgres, not live Neon — was green. Left unfixed per the guardrail against
  folding a pre-existing red into a batch; flagged in "Next" as worth its own `fix/` batch.

  Production serves the merged SHA `d94a6b828d5e96879b5794d4d11bb308ac01803c` with
  `db: ok`. No migration, no hosting or credential change, nothing destructive.

- **2026-09-08** — **Batch 9 shipped, and Group B is complete.** Batches 7, 8 and 9 all
  landed today, which finishes the "build to first deployment" half of the ledger: the
  collection can be written to, it works with the network off, and a first-time user is
  shown a setup flow whose every step does something.

  **The wizard is rebuilt, not repaired.** Batch 3 had removed it because its completion
  flag was a Supabase column that no longer exists (`DECISIONS.md` #27), so there was
  nothing to repair — migration `010` gives it a real one and `ProtectedRoute` gates on it
  again, closing a TODO it has carried since Batch 3.

  **Half the batch definition's premise was wrong.** It says `StepInstallPWA` and
  `StepNotifications` "now have real infrastructure behind them". The install step does —
  Batch 8's manifest and service worker let `beforeinstallprompt` fire, and the new
  `usePwaInstall` catches it, preventing the default because Chromium gives no second
  chance. **The notifications step does not**: no VAPID key, no subscription, no endpoint,
  no `push_subscription` column, and six toggles for features that do not exist yet.
  Dropped rather than ported (`DECISIONS.md` #50); Batch 11 owns bringing it back with
  infrastructure first.

  **A fourth dead step that gotcha 5 never listed** — the catalogue step read
  `d?.meta?.total`, the envelope `DECISIONS.md` #6 deleted, so it rendered a loading
  skeleton for ever. A dead read can hide behind a plausible loading state indefinitely,
  which is why "no step reads a property nothing sets" was worth checking by grep rather
  than by looking.

  Verified by walking the production bundle in a browser: six steps for an admin, resuming
  at step 3 after a reload, and "Skip setup" landing on a usable `/movies`. 249 API tests
  and 83 web/shared tests, zero skips.

- **2026-09-08** — **Batch 8 shipped — the app works with the network off.** Service
  worker, manifest and icon set, an offline banner, and a durable IndexedDB write queue
  with the two states that make it safe: a write the browser never sent is re-sent
  automatically, and one that left without an answer is *read back*, never re-sent.
  Ported from `the-coupon`'s `usePickEditor` — its reasoning transfers even though its
  storage does not, and `DECISIONS.md` #44 records why this one persists where that one
  deliberately does not.

  **Two spec facts did not survive checking.** Phase 13.9 specifies last-write-wins, which
  is the exact opposite of this batch's own acceptance criterion — a queued edit flushed
  on reconnect *is* written last. Replaced by an optimistic-concurrency check (#42).
  Phase 6.5's acceptance names the wanted list, which is Batch 18 and does not exist.

  **Four defects, none visible to any green check, all found by driving the built app
  against an API that could be switched off.** React Query *pauses* mutations when it
  believes the app is offline, so `mutationFn` never ran and the queue inside it was
  unreachable — the offline write path was dead on arrival, behind a spinner that could
  not stop. The same pause stops a query issuing the fetch a service worker exists to
  answer, which is gotcha 19's empty-state lie seen from the other end. A 5xx on a write
  was treated as a refusal and the write discarded. A 5xx on the profile load signed the
  person out and destroyed the session the queued writes were made under. And
  `updated_at` used `NOW()` — transaction time — so the new concurrency token never
  advanced and the guard passed anything, which this batch's own CI tests caught failing
  *open*.

  **Criterion 3 is proved end to end in a browser**: the edit queued while offline, and on
  reconnect the server received exactly the queued body with its `baseUpdatedAt` attached.
  Criteria 1 and 2 need a phone — see gotcha 25.

  337 API tests and 77 web/shared tests in CI, zero skips. 1,857 items untouched.

- **2026-09-08** — **Batch 7 shipped — the collection stops being read-only.** Add, edit,
  soft-delete and restore, with duplicate detection and condition tracking, and an
  `admin_actions` row written in the same transaction as every change. Migration `008`
  creates the audit table, which **did not exist on the new spine** — gotcha 4's
  speculative-table warning running the other way.

  **The batch's headline criterion is proved by destroying a row.** "The audit log
  survives deletion of the target" cannot be shown by a soft delete, and
  `collection_items_soft_delete` rewrites every `DELETE` into one — so the test disables
  the trigger, genuinely deletes the item, and shows the entry still readable through
  `GET /admin/audit`. `target_id` is TEXT with no foreign key (`DECISIONS.md` #5, #38),
  which is where §3.20's schema table is wrong and the decision is right.

  **Three scope calls, all recorded** (`DECISIONS.md` #37–39): writes are admin-only, as
  §3.1's own acceptance criterion requires; optimistic UI is Batch 8's phase 6.5, not
  this batch's, because building rollback here would mean building what Batch 8 explicitly
  rejects; and the trash ships without permanent delete, leaving the one irreversible
  action with §13.5.

  **`UtcDatetime` was written for real** (#40). `AGENTS.md` has specified it since the
  re-scaffold and nothing implemented it — #14's warning found inside our own conventions
  file. It went unnoticed because Batch 7 is the **first batch to put an instant on the
  wire**: Batch 6's `watchedAt` is a `DATE`, which has no offset to get wrong.

  **Two defects that a green gate could not have caught, and how each surfaced.** A
  `field_validator` that never ran for an absent field turned a malformed body into a 500
  — caught in CI by this batch's own test, which is what those tests are for. And every
  list page claiming to be *empty* when its request had merely been paused — caught only
  by opening the pages in a browser, with the build, the types and 34 web tests all green
  (gotcha 19). The second is fixed app-wide and matters most for Batch 8.

  Also fixed on the way: two test clients sharing one actor, because
  `app.dependency_overrides` is global to the app and the admin and viewer fixtures
  overwrote each other — which would have made §3.1's "viewer immediately sees it" look
  tested without being tested.

  331 tests in CI, zero skips. 1,857 collection items untouched.

- **2026-09-08** — **Batch 6 shipped — the app finally answers "where is this disc?"**
  §6.2's promise has been in the architecture doc since April and unimplementable until
  Batch 4 added the columns; this batch is the first thing to query them. `section`,
  `shelf`, `decadeFrom`, `decadeTo`, `minRating` and `watched` on `GET /movies`, a
  facet endpoint serving the vocabularies from the data, and location on all three
  collection views. **Front 2nd shelf answers in 20 ms** including network — 0.4 ms
  execution on `ix_collection_items_section_shelf_live`, the index Batch 4 created for
  exactly this query and which nothing had used until today.

  **Two premises in the batch definition did not survive checking, and both were settled
  with the owner before any code was written.** "Watched status" was listed as a facet
  beside decade and rating as though the three cost the same. They did not: §3.7 designs
  `watch_log` and §6.5 lists its endpoints, but **no phase in §16 creates it** — checked
  against all 96 phase headings — while Batch 37 sat defined as "inert until `watch_log`
  has ~a year of history", waiting on a table nothing brought into existence. Built here
  (#35), which moved the batch 🟢 → 🟡 and unblocked Batch 37 as a side effect. And the
  124 unsectioned rows, which `STATUS.md` had flagged as this batch's open question,
  turned out to be four named cabinets covering 122 of them — now in the vocabulary and
  backfilled (#34), taking sectioned coverage from 1,733 to **1,855 of 1,857**.

  **Two real defects found on the way, neither of them in this batch's own code.** The
  shelf parser matched any bare digit, so `Top small cabinet (Arrow 4 Film Noir Classics
  Vol 2)` had been stored as shelf "4th" for four live discs — rows this batch's own
  shelf filter would have wrongly returned. `Back 6th Shelf (Arrow 4 Film Noir Classics
  Vol 1)` escaped only because `re.search` returns the leftmost match (#36, gotcha 17).
  And the year filter in `FilterBar` was generated from 1970 forward, so **517 of the
  1,085 dated films — 47.6% — could not be selected at all**; the decade range replaces
  it with bounds taken from the data.

  **The gate was green on the first CI run**, 296 API tests against Postgres 17 with zero
  skips, all five jobs passing. Because migration `007` writes to 126 live rows, close-out
  stopped for owner sign-off rather than deploying itself, per the protocol. Before asking,
  `007`'s own `WHERE` clauses were run as read-only `SELECT`s against live Neon and matched
  the parser exactly; the post-deploy counts then matched that prediction row for row —
  38 + 38 + 26 + 20 sectioned, 4 shelves cleared, 2 correctly left alone, 1,857 items and
  1,843 films unchanged. **CI cannot prove a backfill, because its migration job runs on an
  empty schema** (gotcha 18).

  **One acceptance criterion is proved indirectly, exactly as in Batch 5, and for a
  narrower reason.** The browse UI is covered by CI contract tests, by direct measurement
  against the production database, and by booting the built bundle with zero console
  errors — but **not by driving the production UI**, because that needs a PIN and an agent
  must not type one. Craig's PIN is now set, so this is a one-minute owner check; Mark's is
  still `NULL`.

- **2026-09-08** — **Batch 5 shipped — the collection is browsable, searchable, and every
  unidentified film can be settled from its own page.** List, detail, copies and tsvector
  search ship with camelCase DTOs and shared zod schemas the web app genuinely `.parse()`s
  — zero `as Promise<T>` casts. Migration `005` completes the search document that `003`
  deliberately left half-built, adding credited names and genres and re-firing when credits
  change, so a film identified in the app becomes searchable immediately.

  **The identify flow replaces the review CSV** (#33). `GET /movies/{id}/candidates` runs
  the existing `MatchingEngine` live against the stored spreadsheet title and returns the
  top five with posters, years and overviews; `POST /movies/{id}/identify` fills the §3.2
  columns and the credits. It needed no schema change — the unidentified set is exactly the
  757 movies with `tmdb_id IS NULL`, and all 757 still carry the title to search on. Either
  user can identify a film, and the same picker corrects the four wrong-sibling matches, so
  the matching ranking was left alone.

  **Measured against production, not asserted.** Search median **20 ms** and a 60-item list
  page **23 ms** against live Neon with network included — the <150 ms budget was never
  close. Zero of 1,843 movies are missing a `search_vector`. The metadata-only criterion was
  proved with **"Kubrick": 8 films returned, and the word appears in no title in the
  collection**, so the hit can only come from fetched credits; genres index too. Production
  serves the merged SHA with `db: ok` at migration 005.

  **Two failures on the way.** CI went red on run `34227781888` — the `search_vector`
  trigger could not expand `genres` when SQLAlchemy had serialised Python `None` as the
  JSON scalar `null`, which is not SQL NULL and cannot be treated as an array; `005` now
  guards on `jsonb_typeof(...) = 'array'`. Run `34228015029` was then green with 269 API
  tests and no skips, including the 16 derived-trigger tests. During close-out the local
  verification script also failed twice on its own errors — a `release_date` column that
  does not exist (it is `year`) and psycopg2 reading `%` in an `ILIKE` pattern as a
  parameter placeholder. Neither touched the app.

  **One acceptance criterion is proved indirectly, and it is worth naming.** Both profiles
  still have `pin_hash = NULL`, so nobody can log in and every read route requires
  `CurrentUser`. The deployed app boots and renders its login page with no console errors,
  but the browse grid, detail page and picker were verified by CI integration tests and by
  direct database measurement — **not** by driving the production UI. The 60fps figure in
  particular rests on all three views being virtualised with `@tanstack/react-virtual`,
  not on a frame-rate measurement. Setting the PINs closes it.

- **2026-09-08** — **Batch 4 shipped — 1,857 discs are in the database, with structured
  location, for the first time.** Migration `003` lands the §3.4 domain schema and `004`
  two fixes the live import forced. All four acceptance criteria proved against the live
  database: 1,857 `collection_items` with 1,857 distinct `import_source_row` and zero
  errors; 1,733 sectioned with zero values outside the §3.4 vocabulary; the dry run
  diffed against `matching_eval.csv`; and **14 derived-field trigger tests running in CI
  with zero skips** — the criterion Batches 2 and 3 could only defer. 1,843 movies and
  45,144 credits alongside, with `search_vector` and `best_format_owned` populated by
  trigger over real rows. 764 rows are catalogued but not yet identified and sit in a
  review queue that lists every tied candidate.

  Three decisions were taken with the owner before or during the work: §3.4's schema over
  the April one, which forced the trigger tests to be re-authored rather than resumed
  (#28); the collection is **1,857 items, not 1,866** — nine trailing spreadsheet rows are
  blank, so the number was wrong everywhere it appeared, Phase 1.5's acceptance included
  (#29); and an ambiguous match is catalogued but not enriched, which meant changing the
  matching engine against this batch's own "port `matching/` unchanged" instruction (#31).

  **Four defects, three of them invisible to a green gate.** Criterion 3 stopped the batch
  for a day when a fresh matching run against `matching_eval.csv` showed `Amistad`
  resolving to `Friendship (2023)`; a full scan found 652 rows (35%) whose film was chosen
  by TMDB popularity alone. Then the live write found three more that no test could have
  caught: the importer could not connect to any hosted database, a 300-character
  `character_name` overflowed its column and rolled back a whole item, and an idempotency
  key on item contents collapsed "French Connection" and "French Connection 2" into one
  disc. Gotcha 16 records the general lesson; #32 records the fixes.

- **2026-09-07** — **Batch 3 shipped — Craig and Mark can log in; nobody else can.**
  `main` `e89a9c6`, CI green, production serving that SHA and the deployed web app rendering
  for the first time. bcrypt PINs, HS256 access/refresh on separate secrets, rotated
  SHA-256-hashed refresh rows, durable Postgres lockout proved by 9 CI tests that dispose the
  engine between writes. Migration `002` seeds both profiles with `pin_hash = NULL`; the first
  PIN is set by `src/scripts/set_pin.py` from a hidden prompt (`DECISIONS.md` #25). Removed
  the sign-up page outright and the onboarding wizard with it (#27), and closed a hole where
  `VITE_SKIP_AUTH` was honoured in production builds (#26). Two CI failures on the way, both
  migration defects a green local gate could not see: the `user_role` enum created twice, then
  the seeded role sent as varchar to an enum column.
- **2026-09-07** — **Batch 2 shipped — the app is deployed for the first time.**
  `main` `d4190ac` pushed, CI green. Railway `api` live on the root Dockerfile; migrate-on-boot
  applied `001` to Neon; `/api/v1/health` returns the merged commit SHA and `/ready` reports
  `db: ok`. Public API `api-production-a8fe.up.railway.app`. Two failures on the way: the
  first deploy built `0419cb2` and failed on a missing Dockerfile because `main` had been
  merged locally but never pushed; the generated domain then returned 502 until repointed
  from port 8000 to Railway's injected 8080. Vercel git-connected; web ships without auth
  env vars and white-screens until Batch 3 — verified in a browser, the console throws the
  expected `Missing VITE_SUPABASE_URL` and nothing else. A third failure found during
  verification: `FRONTEND_ORIGIN` pointed at `mcu-app.vercel.app`, an unrelated third
  party's app, because Vercel had actually assigned `mcu-app-fawn.vercel.app`. CORS now
  allows the real origin and returns 400 to the stranger (`DECISIONS.md` #20–#23).
- **2026-09-07** — Batch 2 implementation prepared for review on
  `feat/2-deploy-spine-ci`: dedicated Neon Postgres connection verified; migrate-on-boot
  Dockerfile, Railway IaC, Vercel configuration, reversible `001`, commit/readiness health
  checks, Postgres-backed CI and hashed dependency gates added. Fresh-lock and disposable-
  Postgres verification green. No commit, project creation or deployment yet; those wait
  for explicit `/phase-closeout 2`.
- **2026-09-07** — Batch 1 New spine foundations shipped via PR #1 (`0910428`, `15ed148`). Async SQLAlchemy/asyncpg, fail-closed config, `models/` mixins, health-only API, async pytest harness and the first shared Zod response schema are on `main`. CI green after fixing a test that assumed pytest always started at the repo root.
- **2026-09-07** — Cross-project review complete, Parts A–E. Merged to `main` as `9084ec6`, CI green (API + Web). 38 batches in 11 groups defined; owner reinstated all Part D drops except 9.6 (`DECISIONS.md` #16). Repo confirmed **private**, which lowers the urgency on the PAT still in history.
- **2026-05-05** — Phase 3.1 Add to Collection (manual). Commits `13d5f6b`, `fe7e895`. CI green. Close-out docs were written but never committed until today.
- **2026-04-30** — Phases 2.7, 2.8 (movie detail tabs; onboarding wizard).
- **2026-04-29** — Phases 2.2–2.6 (frontend shell, collection grid, view toggle, search, detail page).
- **2026-04-25 → 04-27** — Stage 1 (Alembic schema, TMDB client, spreadsheet parser, matching engine, bulk import, derived-field triggers). The real collection import landed 2026-04-27.
- **2026-04-20 → 04-24** — Stage 0 (scaffolding, backend, frontend, Supabase auth, CI, error tracking).
