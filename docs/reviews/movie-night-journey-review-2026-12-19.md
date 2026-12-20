# Movie night, end to end: a UX review (19 Dec 2026)

**Status: built. Approved 19 Dec, "Build all five" (#422); the five parts are Group AL in
`docs/phase-batches.md`, shipped 19 and 20 Dec (#423 to #427), and measured again at the end of this
page.** He asked for the flow to be reviewed for
both the person who starts it and the person invited. The tap-through mock-up, each screen as it is
beside the one proposed, is `movie-night-journey-2026-12-19/index.html`, which he also has as a private page:
<https://claude.ai/artifact/6g3EfiEHuj14aqiSipZG2X>.

**Verdict.** There are not many steps, and the ideas are good. What is clunky is what each screen
puts first, and what it leaves unsaid: a night opens without a film on screen, an invitation that
never arrived reads as sent, and one person who never looks stops everyone else's match.

## How it was checked

- Walked on 19 Dec at 390 × 844 in a throwaway copy of the app (the E2E stack, with the real
  catalogue and the real fortnight's cinema programme, and four made-up people), as the person who
  starts and as the person invited, for a night at home, a planned night and a cinema trip.
- Use was read from production through the read-only role.
- Not done: a real iPhone, iOS Safari, a screen reader.

**What production says.** 11 nights, all started by Craig, 10 Sep to 6 Nov. Mark was in two; seven
never had a vote; one found a film (11 Oct, *The Exorcist*, in 19 minutes). No night since 6 Nov, so
**nobody has used the version rebuilt on 11 Nov** (#368). The one invitation to a night ever pushed
(11 Oct) was never delivered. The first cinema trip was made on 19 Dec: two people asked, one told
and going, the other never told (`suppressed`, `no_subscriptions`).

## What is clunky, worst first

| | Finding | Who | Measured or seen |
|---|---|---|---|
| 1 | A night opens with no film on screen | Both | First film 895 px down for the starter, 806 px for the guest, on an 844 px screen whose last 76 px is the tab bar |
| 2 | One person who never opens it blocks the match | Both | Three people, two agreeing on four films: no match, and nothing says so |
| 3 | "Sent" is shown when nothing was delivered | Starter | "Sent to X" means a notification row exists; on a trip, "No reply yet" covers never told |
| 4 | Choosing a cinema time means passing every showing | Both | *Avengers: Doomsday*: 949 times, 21.6 screens, people and Send after the last. Another time: 947, 22.6 screens. Move: 947, 22.7 |
| 5 | The invited person is barely asked | Guest | Nothing on Home for an open night; the tab opens on a form to start their own; no way to say no |
| 6 | A match is easy to miss and hard to settle | Both | From the push the card starts 741 px down; only the latest agreed film is kept; a pick taken back leaves the match; Keep going is forgotten on reload; Done leaves the night open |
| 7 | Your own idea is not your pick | Both | Three films put forward, and the guest reads "Craig hasn't added any yet" |
| 8 | The tab opens on a form | Both | Start is 717 px down; open nights start about 1,000 px down; a trip 1,222 px |

**Smaller.**
- On a trip, Check tickets is the only filled button before the guest has answered, and the reply is
  last (673 px).
- "Log it for everyone" is the match's main button, before anyone has watched the film, and writes
  that day into each diary.
- Anyone on a night can end it for everyone with one tap and no question. An ended night still offers
  Keep going.
- A planned night cannot be moved and nobody is reminded. A trip has both.
- A film's page offers movie night only when a night is open, and leaves a gap when none is.
- Past nights show a date and names, never the film.
- Movie night, screening, session and tonight name one thing. Add means pick on the list and put
  forward on a film's page; "Choose this film" only suggests it.
- Six of ten titles are cut short. "Add the ones you would watch tonight" is printed twice, once over
  an empty "Suggested · 0 films".
- The sentence that explains the idea is in a page header phones do not show.
- A link opened signed out lands on sign-in with no word of the invitation. A link to an ended night
  says "That invite is not valid".

**What stays.** The reason under each film; picks hidden until a match (#157, #186); a list, not a
swipe deck (#228); "choosing now"; nobody ticked for you (#345); the shelf on the match; the trip
card on Home, which is the pattern the night should copy.

## The journey proposed

**Starting a night.** The tab leads with what is on (an open night, an invitation, the next trip),
then who and when, then Start, with the filters behind "Narrow it down", then past nights by film.
The night opens on its films. A strip of people carries presence, delivery and inviting: "Told just
now", "Not told yet", "3 picked, choosing now", and a plus. One "Add a film" sheet holds search and
Surprise me; an idea goes to the top and counts as your pick. A match takes the whole screen, lists
every film agreed on, and "Watch this tonight" settles it and closes the picking. The next day Home
asks "Did you watch it?".

**Being invited.** Home's Needs you shows the invitation until it is answered: Pick films, or Can't
make it. The night opens on who is asking and what to do, then the films, the starter's ideas first.
"I'm done" ends your part and says what happens next.

**Planning a trip.** Pick a day, see the evening's times by cinema (Mon 28 Dec has 10, not 949), pick
people, send, with the choice and the button always in view. All day is one tap away, and shows by
itself when a day has no evening showing. The same picker serves Another time and Move.

**Being asked to one.** "Can you make it?" comes first. Tickets become the main button once you are
going.

## What it would take

Five batches, each shipping on its own, in this order. Times are running time, going by the last
five batches (about two hours each, an hour of it waiting for checks); about 11 hours in all.

| | Batch | Holds | Size |
|---|---|---|---|
| 1 | Trip times | One day, evening and cinema picker for proposing, another time and moving; the reply first; tickets after Going. Web only | 🟢 1½ h |
| 2 | Films first | The night's and the match's layout; the Add a film sheet; an idea counts as a pick; one set of words; titles in full | 🟡 2 h |
| 3 | Honest asking | Told, held until quiet hours end, or not told, read from the notifications already kept; Share the link beside "not told"; nights and invitations on Home; the sign-in and ended-link pages say what they are | 🟡 2 h |
| 4 | Who's in | Can't make it, I'm done, carry on without someone; a match among those who are in; every agreed film; the closest films once everyone is done; a film settled on. **Migration, additive** | 🔴 3 h |
| 5 | Before and after | The tab's order; starting from a film's page; past nights by film; "Did you watch it?"; a planned night's reminder, new time and a question before ending | 🟡 2½ h |

Batch 4 is the one that changes what is stored: a reply and a "done" time per person, and the film
settled on per night. Existing nights keep reading as they do. The first three are the smaller
option (5½ h): findings 1, 3, 4 and 7, and most of 5 (saying no waits for batch 4).

**For the build to know.**
- The web entry chunk has under 400 bytes left of its 780,000, so new sheets load lazily.
- The wording is pinned by `movie-night.spec.ts`, `ae10.spec.ts`, `ac5.spec.ts`, the two page tests,
  `NeedsYouRow.test.tsx` and `test_movie_night*.py`. They change with the words, not to reach green.
- "In" means: started it, opened it, or picked something. At least two people must be in to match.
- Every new column is granted, guarded, to `mcu_readonly` and `mcu_backup` (#268).

## Settled decisions it would change

Each needs the owner's yes, and a new `DECISIONS.md` entry when built.

1. **Who a match needs** (#157: everyone in the night). Becomes everyone who is in. Two people could
   settle a film before a third looks.
2. **Picks stay hidden until a match** (#157, #186). Still true while anyone is choosing. Once
   everyone in says they are done and nothing matches, the closest films show with who picked them.
3. **Logging at the match** (#368). Moves to the next day's question. If nobody answers it, nothing
   is logged.

Placement only, no rule: the tab's order (#341) and "Cinema trips" below the nights (#346).
Filters stay on the start form (#368): changing them later would re-deal a list people have voted on.

## Measured again, once built (20 Dec)

The same walk, on the same throwaway copy with the real catalogue and programme, at 390 × 844, as the
person who starts and as the person asked.

| | 19 Dec | 20 Dec |
|---|---|---|
| First film on a night, for whoever started it | 895 px down | 257 px |
| First film, for whoever was asked | 806 px down | 293 px |
| The match, opened from its notification | 741 px down | 73 px |
| What is coming up, on the tab | about 1,000 px down | 181 px |
| "Start", with nothing coming up | 717 px down | 593 px |
| Choosing a cinema time for *Avengers: Doomsday* | 21.6 screens | 1.5 |
| The reply, on a trip's page | 673 px down | 344 px |
| Three asked, one never opens it, two agree | No match, and nothing says so | A match |

Not done here either: a real iPhone, iOS Safari, a screen reader.
