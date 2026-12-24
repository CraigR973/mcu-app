# Batch 59 — Members' privacy and data protection review (wave 3, pass R4)

**Pass R4** · reviewed SHA `dce0a19` · lens: a privacy and data-protection specialist (new to this
app) · read-only · paid calls: none. People are named by role only: the admin, the keeper (full
access) and the members (four, since 18–19 Dec).

## 1. Summary
Grade **B**. The app keeps little and leaks little: members' money is stripped, the assistant reads
only the asker's own watches, the calendar feed is impersonal, logs carry film titles not names, and
the hand-fetched diaries hold seven plain fields and no review text. What it lacks is what a
two-person app never needed: **nobody tells a member who can see their diary, and nobody can
leave.** Every signed-in person reads every other's last ten diary entries with star ratings,
their watch counts, wants and loans (PV59-01); the only Privacy page is about eBay; there is no way
to remove or erase a person, and pausing keeps everything (PV59-03). Members' first names, with what
the app said about them, have been in the public repo since 23 Dec (PV59-02, the judgement behind
DS57-03).
1. **Correct and safe:** no route lets a member read another's chats, phone status, notifications,
   eBay lists or money; all of a person's data is open to every other person by design (§2 table).
2. **Honest with its user:** setup says "keep your own watch history"; nothing says the other five
   see it, rated (PV59-01). The Privacy page says nothing about watch histories, the assistant or
   backups (PV59-03).
3. **Doing its job for each person:** sharing what you watched is part of the job (nights, trips,
   "who has seen it"); the gap is choice and notice, not the sharing.
4. **Would a failure be noticed:** a name landing in a public file is noticed by nobody (DS57-03); a
   request to leave has no path in the app, so it would land on the admin as hand-run SQL.
5. **Run and changed cheaply:** every fix here is small (wording, one admin action, a file sweep),
   except a history rewrite, which this review does not recommend (PV59-02).

**Household exemption (UK GDPR Art. 2(2)(a), Recital 18): plausible, not settled.** One person
running a non-commercial app for a partner and four friends sits closer to "purely personal or
household activity" than to any organisation; Recital 18 names "social networking and online
activity" within such activities. But the sources read do not address a closed group of friends
outside one household, and the exemption covers the individual, not a public repo or published
artefacts. **Operating standard proposed (not legal advice):** act as a careful small controller in
proportion: a short notice, a way to leave that erases, a retention rule for working copies, and no
member's name in public files. Each costs hours, and each is right even if the exemption holds.

## 2. Findings (at most ten, Highs first)

Who sees what, from the code at `dce0a19` (every cell implemented; "all" = any signed-in person):

| A person's… | Seen by |
|---|---|
| last 10 diary entries with ratings, rewatch flag; watch counts; wants (20); open loans | all (their person page) |
| films they rewatched, by name and count | all (Home's Most rewatched) |
| latest watches, by name, rewatch flag | all (You → Recent activity) |
| top ratings, by name; who has rated nothing | all, from the highlights read (no screen renders it) |
| watches of a night's or trip's people | the night's or trip's people |
| assistant chats, notifications, phone status | themselves; phone status also the admin |
| eBay lists; money (members) | themselves; members see no money (#415, #428) |

### PV59-01 — Medium — Each member's diary and ratings are shown to all six people, and nothing tells them
- **Evidence:** implemented — the person page read (`people.py`, AE9, #355, written when the app
  had two people) returns any active person's last ten diary entries with their star rating and
  rewatch flag, watch counts, up to twenty wants and open loans, to any signed-in caller of any
  role. Home's Most rewatched names each person and their count; You → Recent activity lists the
  latest watches across everyone, by name. The highlights read also returns each person's top
  ratings and a "not rated by" list of names that no screen shows. observed — one member's 732
  imported watches carry 729 ratings (`LIVE.md` §1); the setup wizard tells a member they can "keep
  your own watch history", and its Letterboxd step speaks only of reading their public diary.
- **What the user or operator experiences:** a member who joined to borrow discs finds, or never
  learns, that the other five can read what they watched and how they rated it. The harm is small
  (the same diary is public on Letterboxd, which the weekly sync requires), but the choice was not
  theirs and "your own" reads as private.
- **Fix and cost:** small. Say it where they decide: one line in the setup wizard and the Letterboxd
  step ("everyone using the app sees what you watched and your ratings") and on the Privacy page
  (PV59-03). Stop returning the unused per-person ratings and names from the highlights read. Whether
  to narrow further (ratings visible only to their owner, or an opt-out) is the owner's choice; this
  review does not recommend it. Two to three hours with tests.
- **Where it goes:** new row in the remediation group, beside AK2's member wording (#420).

### PV59-02 — Medium — Members' first names, with what the app said of them, are in the public repo and its history
- **Evidence:** computed (names matched from the live table, never printed; film titles that share a
  name excluded) — at `dce0a19` members' first names sit in `STATUS.md` (7 lines), `DECISIONS.md`
  (2), the ledger (2) and four web and shared test files (about 13 lines, including ids built from a
  name), saying who got the first daily push, who had questions to answer and whose phone gets
  nothing. They entered the history on 23 Dec, in 3–6 commits per name, all on public `main`; no
  commit message carries one. Members' Letterboxd usernames: none at HEAD, none in history. The
  owners' own handles are in 10 and 40 files, their own choice. DS57-03 found that nothing stops this;
  this finding is the privacy judgement and the clean-up.
- **What the user or operator experiences:** anyone can read four friends' first names beside small
  facts about their use. Low harm (first names, no surnames, handles or contact detail), but none of
  them chose a public repo.
- **Fix and cost:** small, editing forward. Replace the names with roles in `STATUS.md`,
  `DECISIONS.md` and the ledger, and with invented names in the test fixtures; correct `CLAUDE.md`'s
  "two-person … for" opening; add DS57-03's guard so it cannot recur. About an hour with DS57-03.
  **A history rewrite is not recommended:** it is a destructive operation on public `main` (every
  clone, PR link and commit SHA in six weeks of reports breaks), the copies already fetched persist
  anyway, and the harm is low. If the owner wants the history clean, it is the owner's explicit call.
- **Where it goes:** one row with DS57-03 (the guard and the sweep together).

### PV59-03 — Medium — No member is told what is held, and nobody can leave
- **Evidence:** implemented — the only Privacy page (`PrivacyPage.tsx`, T8b, #227) covers connecting
  eBay and ends "ask the person who invited you"; nothing describes watch histories, diary
  questions, the assistant (whose questions go to Anthropic), push, or the weekly encrypted copy to
  GitHub. The People screen offers add, change access, pause, resume, reset and assistant limits;
  **there is no remove**. Pause signs the person out and revokes links but keeps every row, and their
  name and counts stay in Home's Most rewatched and in Recent activity (neither read filters paused
  people). A hand delete of the profile would cascade most tables but is refused by diary questions'
  `RESTRICT` key. No retention rule covers chats, notifications or questions (the only purge is the
  Trash, on demand). A member cannot export their own history (the exports are the collection, full
  access only).
- **What the user or operator experiences:** a member who asks "what do you hold on me?" or "take me
  off" gets the admin reading tables or writing SQL against live data, with backups holding them for
  weeks after (DS57-05).
- **Fix and cost:** medium-small. (1) A members' section on the Privacy page, linked from setup and
  You: what is held, who sees it, where it goes (Anthropic, GitHub's encrypted copy; the code logs
  no names), how to leave, and that leaving reaches backups as they age out. (2) An admin
  "Remove and erase" on the People screen: a dry-run count per table, then delete or anonymise in one
  audited transaction (questions reassigned or deleted first). (3) Paused and removed people
  filtered from Home's rows and the activity feed. About a day with tests; the erase is a live
  delete, so each use is at the owner's word.
- **Where it goes:** new row; the erase action's first real use waits for a request.

### PV59-04 — Low — The hand-fetched diaries are minimal, but their working copies stay on the Mac indefinitely
- **Evidence:** observed (names, sizes and column headers only; no row read) — the gitignored
  `.letterboxd-export/` holds 18 files about two members (12 and 6), all readable only by the
  owner's account: the fetched diary, normalised and settled copies, backfill and doubtful lists, a
  plan, and a target file holding a name and username. implemented — the fetched shape is seven
  fields (date, slug, title, year, rating, rewatch, viewing id), no review text, matching the
  runbook; the database holds the same (`review` null on all 3,186 watches). The runbook keeps only
  the plan file, as the undo; it says nothing of the rest. #421 itself is settled and not re-argued.
- **What the user or operator experiences:** nothing today. A laptop backup or a future agent's
  sweep finds full copies of two friends' diaries that the app no longer needs.
- **Fix and cost:** tiny. After `apply`, keep the plan file and delete the intermediates; add that
  step to the runbook. Ten minutes, on the owner's word for the existing files.
- **Where it goes:** a runbook line in the same row as PV59-03.

## 3. Follow-through corrections (rows of the pack's table in this lens)
| Row | Pack says | Corrected to | Evidence |
|---|---|---|---|
| §7 lead 3 | public `CLAUDE.md` stale, names people | holds: it names the two owners and says "two-person"; part of PV59-02's sweep | implemented |
| §7 lead 5 | a stored check message carries a member's first name | holds, and it is intended: only the admin's Needs you reads it (the attention read is admin-only); 2 of 12 `person:` rows hold text | observed |
| Lens brief | household exemption in "Art. 2(2)(c)" | UK GDPR Art. 2(2)(a); (b) and (c) are law enforcement and intelligence | legislation.gov.uk |
| P1 counts | STATUS 7, DECISIONS 2, ledger 2, 3 web tests | same, plus one shared schema test (4 test files) | computed |

## 4. Queued and parked items in this lens, re-verified
| Item | Verdict |
|---|---|
| #415 / #428 money stripped for members | accurate: no member read returns money beyond the three collection figures |
| #421 hand fetch, data minimisation | accurate for fields; working copies kept (PV59-04) |
| AQ3 (#446) phone rows to their owner | accurate: a member sees only their own; the admin sees all, named |
| AI58-01 (assistant still "two people") | stands; privacy view: its tools give no other person's data (agrees with R3's probe) |
| Push on a lock screen | not a finding: titles carry counts, film titles and friends' first names ("X is going"); the phone's own preview setting governs |

## 5. For reconsideration · Hypotheses · Limitations · Probe log

**For reconsideration.**
- **#257 under #382 (DS57-06), privacy view:** the public artifacts now hold four non-owners' watch
  histories, questions and one chat. Age encryption to one key is strong; the exposure is that key.
  This lens can live with either choice, but the members' notice (PV59-03) should say where the
  copies are. Recommend the owner records the choice in a decision line.
- **#355 (a page for each person, two people):** written before members; PV59-01 asks only that it
  be disclosed, not reversed.

**Hypotheses (not verified).**
- Railway logs: the code logs film titles and ids, not names; the logs themselves were not read.
- A member's assistant question reaches Anthropic with their display name only if the prompt carries
  it; R3 read the prompt, this pass did not re-check.

**Limitations.**
- Every "can see" claim is implemented (read), not proved by a crafted member session; no IDOR probe
  was run on a throwaway database (the 5-hour window was at 94% at the start). The table's reads all
  take `CurrentUser`, so the probe would confirm, not discover; it is the first check for the row.
- The ICO's own page on the domestic-purposes exemption was not found (one URL 404, no search);
  Lindqvist and Ryneš were not read. The exemption question rests on Art. 2, Recital 18 and the ICO's
  social-networking page, so it is stated as unsettled.
- Questions for people: none put to members (#407: 0 settle by rule, 0 left for them); three choices
  left for the owner (narrowing visibility, a history rewrite, the backups).

**Probe log.**
- Live reads (`mcu_readonly`, nothing written): profiles' display names and roles (6 rows, to a
  scratch file, matched locally, never printed); profiles' Letterboxd usernames (5 rows, same);
  `health_checks` counts of `person:` rows (1 row); one failed count on `notifications` (wrong column).
- Repo reads: `git grep` and `git log -S` per name and handle, counts only; `gh api` repo visibility
  (public).
- Local files: `.letterboxd-export/` names, sizes, modes, first lines (headers) only.
- Documentation reads (not service calls): legislation.gov.uk Art. 2 and the introduction (Recital
  18), 200; ICO social networking, data minimisation, right to erasure (both pages), what is personal
  data, small organisations, domestic CCTV, UK GDPR hub, 200; ICO basics FAQ, 404.
- Outside service calls: 0. Paid calls: 0.
