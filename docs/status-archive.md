# STATUS archive

Entries that have left `STATUS.md`'s Now section, word for word, newest first: true on their dates, not
today's state. "Above", "below" and "Now" in them mean this page. First moved 29 Dec 2026: everything
from 9 Nov to 21 Dec (`DECISIONS.md` #472).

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
