# Batch 56 — Code and architecture review (wave 3, pass R1)

**Pass R1** · reviewed SHA `dce0a19` (`dce0a197ca631056ee1ce29d7a3b7551294bd38d`) · lens: senior
software engineer · read-only · paid calls: none · 24 Dec 2026.

## 1. Summary

Grade **A−**. The 206 commits since wave 2 bought a lot and broke little: every one of the twelve
riskiest fixes reverted in a throwaway clone made its own tests fail, and the full API suite is
green on a local Postgres. One real defect of a class this project has fixed before: the new daily
Needs you push (AQ1) runs inside the part of the 08:00 job that is not guarded, so one person's
bad row stops everyone's morning.
1. **Correct and safe:** yes, with one Medium (CR56-01). Night and trip state machines hold the
   night's row and pass eight two-phone race tests; the 06:00 London close holds on both clock
   changes, in SQL and Python.
2. **Honest:** the code says what it decided; one new rule key compares titles differently from
   the house fold (CR56-02), which only costs a missed settle, never a wrong one.
3. **Doing its job:** the shared Needs you read feeds page and push from one loan rule; the
   push takes only the reader's own items, and a test fails if that filter goes.
4. **Would a failure be noticed:** CR56-01's failure shows only as "The daily check hasn't run"
   on the admin's Home a day later, after a morning with no pushes and no cinema programme.
5. **Cheap to change:** modules grew where features grew, not into god-modules; London time is
   now worked out in 16 API files with their own helpers (CR56-03).

## 2. Findings (3: 0 High, 0 Med-High, 1 Medium, 2 Low)

### CR56-01 — Medium — One person's failing read in the daily push stops the whole 08:00 job
- **Evidence:** proved — a scratch test in a throwaway clone makes `own_tasks` raise for one of
  three people and calls `run_reminders`: the exception escapes the pass (test passes on
  `pytest.raises`). implemented — `notify_needs_you` (AQ1, #444) loops over every active person
  inside `run_reminders`, with no guard per person, reading four services each (loans,
  questions, trips, movie nights). `scripts/run_reminders.py` calls `run_reminders` first and
  unguarded (AG1's own design, #384: "the reminders … stay unguarded"), before the daily check,
  its commit, the Letterboxd sync, delivery, the heartbeat, the cinema programme, the cinema
  check, the digest and the TMDB refresh. An exception there skips all of them and rolls back
  the overdue-loan reminders already queued in the same session.
- **What the user or operator experiences:** for as long as the bad row lasts, every morning:
  nobody gets any push (loans, trips, nights, the daily summary), the cinema programme is not
  read, the daily check does not run, so it cannot say why. The one signal is on read: after 26
  hours the admin's Needs you says "The daily check hasn't run" (`routers/attention.py`,
  `CHECK_STALE_AFTER`), with no push, since pushing is what failed; the cause is only in
  Railway's log. This is CR49-01's shape (one person's failure stops the others), moved from
  the Letterboxd sync to the push.
- **Why now:** when #384 left the reminders unguarded they were four senders, each one query
  over sales, releases, overdue loans or today's trips. AQ1 added a per-person loop that reads trips and nights, the two newest and most
  changed services (AL1–AL5, AN1–AN2, AO1); with six people, there are six chances a morning.
  No test breaks a reminders step: `test_cinema_jobs.py` breaks each guarded step only.
- **Fix and cost:** small. Guard each person in `notify_needs_you` (log, count a failure on the
  reminders heartbeat, carry on) and add the push to the job's named guarded steps; one test
  that breaks one person's read and proves the others are pushed and the job carries on. About
  an hour, within the normal gate.
- **Where it goes:** new row in the remediation group, first; not fast lane (no harm today:
  45 of 47 daily checks ok, the 08:00 beat healthy on 24 Dec per the pack).

### CR56-02 — Low — A sixth title key in the Disc specs rules; AG7's guard pins a call, not the class
- **Evidence:** proved — `specs/queue_rules._key` (S1's "exact title", #437/#439) lower-cases and
  deletes every character outside `a–z0–9`; driven against the house fold (`title_key.fold`) on
  six pairs, it disagrees on four: "Léon"/"Leon" (`lon` against `leon`), "Amélie"/"Amelie",
  "Godzilla Minus One"/"…1", "Rocky II"/"Rocky 2"; the fold matches all four. implemented — AG7's
  guard is "no `unicodedata.normalize` outside `title_key.py`" (grep and `test_title_key.py`):
  it catches a copy of the fold, not a new rule that never calls `normalize`. Also outside the
  fold: `letterboxd/backfill.py` (a `casefold` key, from X5, before AG7) and
  `identify/recheck.py` (a whitespace-and-case compare).
- **What the user or operator experiences:** nothing wrong is written. S1 needs every page to
  agree with the disc's title by this key, so a disagreement switches S1 off and the disc falls
  to S2/S3 or stays in the admin's queue: an accented or numbered title waits for a tap it did
  not need. The rule ran once (23 Dec); it is re-run by hand.
- **Fix and cost:** build `_key` on `title_key.fold` (keep the article, as S1 needs), and widen
  the guard from "no `normalize`" to "no title compared outside `title_key`" (a grep for
  `.lower()`/`casefold()` on a title in comparisons, with named exemptions, as the rollback
  guard does). Half an hour; dry-run the queue before and after (#407) to show the count moved.
- **Where it goes:** new Low row in the group, with the next Disc specs work.

### CR56-03 — Low — London time is worked out in 16 API files, each with its own helper
- **Evidence:** implemented — `"Europe/London"` appears in 16 files under `apps/api/src` (and 3
  under `apps/web/src`), each with its own `ZoneInfo` or SQL `timezone()` call: the night's 06:00
  close in SQL (`closing._morning_after`) and Python (`sessions.morning_after`), the trip's
  separate 06:00 (`cinema_trips/diary.asked_from`, from the showing's date, not its instant),
  quiet hours, the assistant's daily cap, cinema days, invitation wording. Only the night's SQL
  and Python pair is held together by a test (`test_sql_and_python_agree_on_every_hour…`,
  proved: reverting the SQL to UTC fails 7 tests).
- **What the user or operator experiences:** nothing today; the clocks next change on 28 Mar
  2027. The two "morning after" rules differ on purpose (a night by its last vote, a trip by its
  showing's date), but nothing says so in one place, and the next feature with a London day
  (AR1's "day before" is computed again in the web) will write a seventh.
- **Fix and cost:** one `src/london.py` (today, a day's 06:00, morning after an instant, a
  showing's day) with the clock-change tests moved onto it; callers keep their own rules. Two
  hours; no behaviour change.
- **Where it goes:** defer; trigger: the next feature that needs a London day, or any clock-change
  defect.

### What 206 commits bought and cost (headline question 1)
`git diff --stat 1668071..dce0a19 -- apps packages`: 595 files, +62,029 −6,979. Line counts
(`wc -l`, wave 2's SHA against this one) of the modules the lens named:

| Module | 16 Nov → 24 Dec |
|---|---|
| web `lib/api.ts` | 2,993 → 2,541 (#436 moved pages' calls out) |
| `cinema_trips/trips.py` | 1,090 → 1,325 |
| `routers/movie_night.py` · `movie_night/sessions.py` | 799 → 1,196 · 483 → 805 |
| `health_checks.py` | 509 → 911 |
| `scraping/deals_runner.py` · `scraping/runner.py` | 421 → 607 · 689 → 766 |
| `needs_you.py` · `own_phone.py` · `told.py` · `queue_rules.py` | new: 242 · 102 · 47 · 156 |
| web `pages/HomePage.tsx` | 23 → 23 (Home is composed from `components/dashboard`) |

The night was split into twelve small modules (agreement, closing, deciding, diary, presence …),
each with one rule; the largest risk of a god-module is `routers/movie_night.py` (1,196 lines,
business rules in handlers) and `trips.py`. No dead module found in the named set. The biggest
file is still `specs/backfill.py` (1,723), unchanged in kind since wave 2.

## 3. Follow-through corrections (rows of the pack's table in this lens)

| Row | Pack says | Corrected to | Evidence |
|---|---|---|---|
| DIGEST §2, AJ1 gates | public 4, admin 50, full 28, signed-in 39 | full 28, **signed-in 50** (AJ4, AL4, AN1, AN2 opened 11); admin not pinned by count, only as a subset | implemented: `test_member_rights.py` asserts `(28, 50)` and pins each route |
| §6 "Every run loop survives an injected failure" | yes (claimed) | Letterboxd's: **proved** (revert fails 2 tests). The reminders pass's new per-person loop: **no** (CR56-01) | proved |
| §6 "No ORM read after rollback" | yes | **proved**: the AG1 revert fails both the behaviour test and the static guard | proved |
| CR49-03 / §6 "No `normalize` outside `title_key`" | fixed | fixed for the cinema matcher (**proved**, 4 tests fail on revert); the class is not sealed (CR56-02) | proved |
| §6 "A wrong current PIN counts toward lockout" | yes, test not opened | **proved** (revert fails 2 tests) | proved |
| §6 "Every film-id table registered" | yes | holds: no table added since wave 2 has a film id; tables keyed by TMDB id or a snapshot (`cinema_trips.film_key`, `completion_sets`) are outside the registry by design | implemented (metadata scan) |
| CI | green on `dce0a19` | green, all seven jobs including e2e (run 51587666243); 7 red of 171 main runs since 16 Nov (1 cancelled), causes not re-read | gh |

## 4. Queued and parked items in this lens, re-verified

Nothing is queued in this lens (DIGEST §5). The guards R1 owns, against the code:

| Item | Verdict |
|---|---|
| AG1 (CR49-01) one person's failed sync | accurate; extends to the Letterboxd step only (CR56-01) |
| AG4 film-link registry | accurate (set equality against every FK to `movies.id`) |
| AG7 one title fold | accurate for cinemas; decayed as a class guard (CR56-02) |
| AJ1 named gate per write | accurate; per-route sets pinned, not only counts |
| Z1/#287 one write at a time per night | accurate; removing the row lock fails 8 race tests |
| #402 clock-dependent tests | accurate for the suite run at 16:5x GMT; no hour-dependent failure seen |

## 5. For reconsideration · Hypotheses · Limitations · Probe log

**For reconsideration.** #384 (AG1) kept "the reminders, the daily check and the delivery"
unguarded as the job's own work. New evidence: AQ1 (#444) put a six-person loop over four
services inside that unguarded part (CR56-01). The decision's reason still holds for the job's
own queries; the per-person loop is the part it did not foresee.

**Hypotheses (not verified).**
- The daily push's title counts tasks while its body names distinct films, so two copies of one
  film read "2 discs to put back · Heat". Honest, possibly odd; R7's call.
- A trip asks "Did you watch it?" from 06:00 on the day after the showing's date, so a 00:30
  showing is asked about some 29 hours later; a night asks at the first 06:00 after its evening.
  Documented as different; whether that is right is R7's.
- A stale installed client against a newer API: zod's default object parse drops unknown keys, so
  added fields are safe and removed or renamed ones fail as a parse error; the worker activates
  at once (`skipWaiting`, `clientsClaim`) and a failed chunk import is worded
  (`describe-error.ts`). Not driven with an old bundle.

**Limitations.** No web build, so the entry chunk against #436's budget was not measured
(CI's web job is green). No e2e run locally; CI ran it green on `dce0a19`. Trips' revision lock
read only in outline. No production read was needed or made. One local failure in the full suite
(`test_photo_roles_never_gain_profile_credentials`) is an artefact of the throwaway database (a
cluster role created after migrating); it passes on a freshly migrated database.

**Probe log** (all in a throwaway clone at `dce0a19` with its own local Postgres, `DATABASE_URL`
unset from the environment, nothing written anywhere real; each revert undone before the next):

| Probe | Reverted | Result |
|---|---|---|
| Full API suite | — | 3,633 passed, 9 skipped (backup tools absent locally), 1 local artefact |
| AG1 / CR49-01 | read `person.id` after rollback | fails 2 behaviour tests + static guard |
| AL4 | everyone invited counts as in | fails 8 of `test_movie_night_al4.py` |
| Z1 / AL4 lock | night row lock removed | fails 8 of `test_movie_night_concurrency.py` |
| AO1 | 06:00 close in UTC, not London | fails 7 (both clock changes, SQL = Python) |
| AQ1 own items | other people's items pushed | fails 2 |
| AQ1 once a day | dedupe key by instant | fails 2 |
| AQ3 whose phone | no row is anyone's phone | fails 1 |
| #443 picture | grid's picture allowed | fails 1 |
| #443 flat price | five cards need five | fails 1 |
| AG7 | cinema title by `lower()` | fails 4 |
| AG9 / DS50-02 | PIN-change guess not counted | fails 2 |
| #405 | write arguments optional again | fails 1 |
| AJ1 | read, not reverted | per-route pins |
| CR56-01 | one person's `own_tasks` raises | exception escapes the reminders pass |
| CR56-02 | `queue_rules._key` against `title_key.fold`, 6 pairs | disagree on 4 |

Outside calls: none to TMDB, eBay, shops, Brave or Letterboxd. Read-only `gh` (LAUNCH rule 5):
5 calls (one 404 on a mistyped repo name; run list ×3; run view ×1). Paid calls: none. Production
database and Railway: not read.
