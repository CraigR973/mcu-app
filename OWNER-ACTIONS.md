# Owner actions — things only Craig can do

Everything here is blocked on a person, not on an agent: a credential, a live run against
someone else's website, a device, or a choice that isn't an agent's to make. Agents should
**read this and stop**, not work around anything on it.

Tick a box when evidence establishes completion and say so in `STATUS.md`'s Log.
Current-state reconciliation: **8 Nov 2026**, from read-only production and audit records;
the cinema digest's delivery and Mark's first sync read back **12 Nov**.
Older dated sections retain historical instructions; the current summary below takes precedence.

*Numbers
changed at the 2026-09-09 review; the old ones are noted in brackets so an earlier
conversation still maps onto this file.*

## Group AS — wave 3's choices for you, 24 Dec (#451)

The wave 3 review (`docs/reviews/BATCH_56-62_ROADMAP.md`, section f) found 36 problems, none High.
Group AS is in `docs/phase-batches.md`. **Answered 24 Dec, 21:13 GMT: all nine as recommended
(#452).** Still yours: the repository secret when AS7 starts, and the timing of each sitting.
- [x] **1. Members' diaries: disclose, or narrow.** Recommended: disclose (one line in setup, the
      Letterboxd step and the Privacy page). Narrowing adds about half a day to AS5.
- [x] **2. Members' first names in public files: edit forward with a guard, no history rewrite.**
      Recommended. AS7 then needs the names as a repository secret: one command from you, given
      when AS7 starts. A history rewrite is yours alone and not recommended.
- [x] **3. The encrypted backups listed on the public repo:** accept in a decision line
      (recommended), or move them (a hosting change).
- [x] **4. Shop "was" prices:** a badge only when the app has seen the higher price (recommended,
      AS4, about half a day), or no badge on any shop deal.
- [x] **5. Reconsiderations:** amend #384 in AS1; extend AG6 to shops; run the canary when the
      assistant's code or model changes and at full waves, not at each delta review (#418).
- [x] **6. Box-set labels:** discs that disagree inside one box show none (4 boxes, 31 discs, at
      your word in AS8).
- [x] **7. The cinema review queue:** 87 of 96 have ended; settle the 9 open by three rules (9 rows,
      at your word in AS9).
- [x] **8. CT60-01's first step:** read 5 films' TMDB records inside Railway's environment (reads
      only, AS8).
- [ ] **The members' first names as a repository secret** for AS7's guard (decision 2): one
      command from you. **AS7 was skipped on 25 Dec because it is missing** (`gh secret list`
      showed only `BACKUP_DATABASE_URL` at 06:26 GMT); nothing later depends on it. Run
      `gh secret set MEMBER_NAMES` and paste the names on one line, comma-separated; AS7 then runs
      on its own (Sonnet 5.5 `high`).
- [x] **9. The go for Group AS**, sitting 1 first (AS1 → AS2 → AS7). Each batch closes out after a
      green gate, which deploys.
- [ ] **Whether to raise the sale check's 5-page limit (#438; said since AS2, #454):** Arrow's two
      multibuy listings reach it every night (108 deals kept on 25 Dec; 31 seen on 24 Dec
      and not on 25 Dec), so its offer on Deals is a rotating part of a longer sale. The
      check now says "Stopped at the 5-page limit; the sale may be longer." Raising it asks
      the shop for more pages a night (politeness). Not urgent; no agent changes it.
- [ ] **Deals' pictures on your phone (AS3, #455):** open Deals; each card should show the shop's picture of the disc, its title on two lines. Then tick §1e below. Whether to use Wanted again is also yours: while it is empty, Deals, Wanted and the sale push say eBay looks for upgrades only, and nothing was added to it.
- [ ] **Deals' prices on your phone (AS4, #460), from 27 Dec:** open Deals and tap Arrow Video, then
      101 Films. No shop card should have a green percentage or a struck price yet; Arrow's say
      "RRP £x" and 101 Films' "the shop says was £x". From 28 Dec, Arrow's should also name its
      multibuy. The choices made for you are in #460; say if any is wrong.
- [ ] **Whether Deals should reach past its first 60 (found in AS4, #460):** it showed 60 of 287 on 27
      Dec, and 60 of 101 Films' 151 inside that filter; the rest cannot be reached. It was so before
      AS4. A "Show more" button is a small follow-up; not approved, not built.
- [ ] **AS8's three live writes (#462): your word on each.** Prepared, tested and dry-run; none
      applied. Each goes through `docs/agent-commands/live-write.md` and needs a backup under 24
      hours old (the last good one, 27 Dec 10:37 UTC, covers until 28 Dec 10:37) or the snapshot the
      dry run saves. Dry-run each on the day: any other count or hash needs a new word. The apply
      runs inside the live API container (`railway ssh --service api`).
  - [ ] **1. Box labels: 31 rows.** The release label goes from every disc of the four boxes whose
        discs disagree: the Bond box (19), Kubrick (5), Daniel Craig (4), Evil Dead (3). Nothing else
        on the discs changes. Hash `db4d4ac9d01bb030145dc92ac2b9683044608237e613e2e93282ae157d80c513`.

        ```bash
        DATABASE_URL="$(<"$HOME/.mcu-secrets/neon_readonly_url")" PYTHONPATH=apps/api apps/api/.venv/bin/python3.12 -m src.scripts.live_write plan as8-box-labels --out ~/.mcu-live-writes/as8-box-labels.json
        ```
        ```bash
        python -m src.scripts.live_write apply as8-box-labels --rows 31 --hash db4d4ac9d01bb030145dc92ac2b9683044608237e613e2e93282ae157d80c513 --words "<what you said>"
        ```
  - [ ] **2. Three copies' disc pages: 9 rows** (3 copies changed; their 3 lookups and 3 search
        results deleted). *Clear and Present Danger*, *Contagion* and *Shutter Island* are 4K and show
        a Blu-ray's video, audio, extras, region and label. Those go, and the next 02:00 disc specs
        run searches for the 4K release. Hash `677944181495cc51a739230ca455243dd85163feb5e2f069807de58fad1f4c3e`.

        ```bash
        DATABASE_URL="$(<"$HOME/.mcu-secrets/neon_readonly_url")" PYTHONPATH=apps/api apps/api/.venv/bin/python3.12 -m src.scripts.live_write plan as8-format-pages --out ~/.mcu-live-writes/as8-format-pages.json
        ```
        ```bash
        python -m src.scripts.live_write apply as8-format-pages --rows 9 --hash 677944181495cc51a739230ca455243dd85163feb5e2f069807de58fad1f4c3e --words "<what you said>"
        ```
  - [ ] **3. The sets' refresh: about 40 rows, no hash yet.** It puts the 5 films back in their 7
        sets. **The admin's own "Refresh from TMDB" button on Completion now does the same in one
        tap**, about a minute, and clears Home's row. The counted way adds a dry run you see first,
        all 40 sets or none, a refusal if TMDB's answer moved since, and an Audit log entry; it
        reads TMDB, so its dry run runs in the live container too and has not been made. Nobody can
        yet say what it does to the other 33 sets; the last refresh changed 18. Recommended: the dry
        run, then the button.

        ```bash
        python -m src.scripts.live_write plan as8-refresh-sets --out /tmp/as8-refresh-sets.json
        ```
        ```bash
        python -m src.scripts.live_write apply as8-refresh-sets --rows <N> --hash <hash> --words "<what you said>"
        ```
- [ ] **AS9's live write (#463): the cinema films waiting for a check, your word at the real count.**
      You approved 9 rows; the list has moved. On 27 Dec at 20:32 GMT 10 cards waited and the rules
      settle 9: *King* (two cards) and *The Cat in the Hat* (two cards) to the films opening now, *The
      Snowman and the Snowdog*, *Gone to Earth*, *The Incomer* and *Days and Nights in the Forest* to
      the only film of each title, and Everyman's toddler screening of *Frozen* to the 2013 film. **It
      leaves *Nine to Five*** (GFT, 29 Dec): three films of that title and no rule for it. In rows: 12
      cinema films and their 555 showings, 567 in all. Each becomes its film, with its own page, run
      label and owned or seen mark; nothing in the collection changes.
      **The count moves every morning**, and four of GFT's end on 28 and 29 Dec, so the dry run on
      the day gives the count and hash to approve. The hash of 27 Dec, `ff6635cdb51974cb7f94bb9012da32b3de8fb283a5ea520fd68caf2c1f68158a`,
      is from a copy with another admin's id in it, so live's will differ.
      **Or by tap:** Home's "Check … cinema films" row opens the list, and one tap a card does the
      same. Recommended: the taps, now that so few are left; they need no dry run.

        ```bash
        DATABASE_URL="$(<"$HOME/.mcu-secrets/neon_readonly_url")" PYTHONPATH=apps/api apps/api/.venv/bin/python3.12 -m src.scripts.live_write plan as9_review_films --out ~/.mcu-live-writes/as9-review-films.json
        ```
        Then inside the live API container (`railway ssh --service api`), with a backup under 24 hours
        old, or the snapshot saved there first and `--snapshot` added (`live-write.md`):
        ```bash
        python -m src.scripts.live_write apply as9_review_films --rows <N> --hash <hash> --words "<what you said>"
        ```
- [ ] **How far back the backups should reach (AS11, #461):** the approved 8 scheduled copies reach
      about six weeks (five to seven), not eight, because the monthly drill's copy is one of them.
      10 would reach about eight. One number in the code; it changes the Privacy page's "8" too.
- [ ] **Read Anthropic's model deprecations table** at each delta review, and by 1 May 2027 at the
      latest (AI58-04): `claude-sonnet-5` retires no sooner than 30 Jun 2027, with 60 days' notice
      by email. Before the next canary on the Mac, export `NEON_READONLY_URL` from
      `~/.mcu-secrets/neon_readonly_url`: Railway does not hold it (#459).
- [x] **AS5's canary run (~$0.08, your word of 24 Dec):** ran 25 Dec at 12:41 GMT from `main` at
      `fb3d6d3` (AS5's merged code), against a throwaway Postgres at head: **7 of 7 asks passed,
      the two member asks included, $0.0982.** Not to be run again for AS5. The branch's two tries
      (11:49, 11:50) stopped before any model call because the script names both variables when
      either is missing: `railway run --service api` does pass `ANTHROPIC_API_KEY`, but
      `NEON_READONLY_URL` is not a Railway variable (#459).
- [ ] **The 25 Dec 08:00 job did not run:** AS3's merge and docs push (07:57, 07:59) redeployed it
      as it came due, so Railway skipped it: no morning push, daily check, cinema programme or TMDB
      refresh on 25 Dec. AS1's watcher pushed you once at 10:21, as designed. Re-running it by hand
      is a live job run and yours; otherwise the next is 26 Dec 08:00 (#459).
- [ ] **A member's empty diary (AS5, #457):** 1 member has a Letterboxd username whose only sync
      (19 Dec) read 0 entries. No live row was backfilled; their Watch history and your People
      screen show the line after the 26 Dec 08:00 weekly sync, if it reads nothing again. Ask them
      to check the name and that their diary is public.
- [ ] **Remove and erase, each real use (AS6, #458):** none has been run on live data. When a
      member asks to leave, pause them on People, then "Remove and erase…" shows the count per
      table; type their name to erase. Each use is yours to make; no agent runs it.
- [ ] **The members' hand-fetch working copies (AS6, PV59-04):** 18 files of two members (12 and
      6, made 18–19 Dec) in the gitignored `.letterboxd-export/` on your Mac, none deleted. The
      runbook now keeps only the plan file `apply --plan` was given and deletes the rest: the
      fetched diaries, their normalised and settled copies, plans not applied, the doubtful lists,
      a review plan and a fetch target. Which of each member's backfill files was applied is not
      recorded in the repo, so which to keep is yours. Then delete the others with Finder or `rm`.

## Group AK — the delta review's answers, 15 Dec (#418)

- [x] **The four choices** (`docs/reviews/2026-12-15-delta-review.md`, section g): "Yes to all
      four", 15 Dec. AK1 and AK2 run one at a time, each closing out after a green gate, which
      deploys; the canary runs once inside AK1. Both shipped 15 Dec (PRs 201–202); the canary
      passed 5 of 5 for $0.0812. The first member joined 18 Dec, so wave 3, the full review, is
      due 1 Jan 2027 ($0.50 paid cap).
- [x] ~~**Before adding the first person: export your diary from Letterboxd and upload it once**
      (Settings → Watch history).~~ **Not needed (16 Dec, #421):** a new person's history is now
      fetched by hand, as yours and Mark's were. Still worth doing if anyone uses the upload. The app has only ever read a January 2023 export; a newer one
      proves the reader still knows Letterboxd's format. The plan shows counts and writes nothing
      until you tap "Bring them in", and a viewing already in the app is never written twice. Five
      minutes. (D55-03)

## Group AJ — adding people, 14 Dec (#411–#413)

Drafted from your answers; nothing runs until you say go. What is yours:
- [x] **The go for AJ1 → AJ2 → AJ3 → AJ4** (`docs/phase-batches.md`, Group AJ): given 14 Dec.
      Each closes out automatically after a green gate, which deploys. All four shipped
      15 Dec (PRs 196–199).
- [x] **AJ4, yes or no:** yes, 14 Dec, for people who use Letterboxd: they bring their diary in
      from its export. Nothing new is built for people who don't (#412, #413).
- [x] **A word with Mark about member access.** Done: the owner said on 22 Dec he has talked to Mark. It is Mark's collection that new people will
      browse. On 19 Dec the owner approved showing members the three stored collection figures (#428).
- [x] **The first member's setup and approved Letterboxd import.** Setup completed 18 Dec.
      Read-back on 19 Dec found 729 watches. Three remaining viewings have private diary cards.
- [x] **Close the first member's onboarding.** *Done 24 Dec by evidence (wave 3, #451): the member's 3 diary cards
      answered (last 08:19), 0 open.* *22 Dec: the phone checks are dropped at the owner's word;
      only the member's 3 diary cards (19 Dec) remain, and only the member can answer them.* Ask the member to answer the three cards in
      You → Needs you. Confirm on the member's phone that they can start a movie night,
      see the figures on Home and Owned copies, have no Add a disc or edit controls, and
      whether the phone is registered under Notifications → Devices.
- [x] **The second member's onboarding, 19 Dec.** Setup complete. All 42 Letterboxd viewings
      verified after the approved import, with 5 films added and 0 viewings held. The owner
      confirmed on the member's phone that they can start a movie night, Add a disc and prices
      are hidden, and the phone is listed under Settings → Notifications → Devices.

## Group AI — 11 Dec (#406)

All four batches shipped by 12 Dec. What is yours:
- [x] ~~**After AI1 deploys: one tap, or one Railway variable.**~~ **Done 13 Dec**: you tapped
      **Run a batch now**, and the second search went through all 140 discs with no UK page: 11
      found their page, 123 are now "No UK page" (Look again puts one back), and 6 wait for you.
      The nightly job still has no TMDB token, so a new disc with no UK page waits for the next
      tap, or for `cron-specs` to be given the API's `TMDB_READ_TOKEN` (a hosting change, yours).
- [ ] **Disc specs: 160 discs for you, shelf by shelf, one tap each** (You → Disc specs). *24 Dec (wave 3):
      160 on the page, not 165: 7 of the 167 waiting rows are for copies removed before 22 Dec, and the
      2 pages that failed their year check came back.* The
      02:03 run on 12 Dec settled 94 by rule, and your tap on 13 Dec 134 more (333 before it); 3
      that the rules picked failed the year check on their page, so they wait for you with the reason.
      *23 Dec: 199 became 165 when 34 were settled by rule at your word (#439). Any of those 33 pages
      whose year check fails comes back here.*
- [x] ~~**Tell Mark his 10 diary questions are done.**~~ **Dropped 22 Dec at the owner's word.** At your word ("Go for 1–3"), all 10 of
      his were settled by rule on 12 Dec, 12:30 GMT (#407); they sit under his "Diary questions
      done". No push was sent. Your own 72 are all answered: 69 by rule, and your last 3 by you on
      13 Dec.
- [x] ~~**AI4 has shipped: add a disc on your phone, by barcode, and say if it still feels
      clunky.**~~ **Done 13 Dec**: better, but a scanned 4K of a film you own on Blu-ray went in
      at the "You already own this" prompt's first tap, before you could give its place. Fixed
      the same day (#408, PR 193): the prompt only asks, and Add saves.

## ~~Check the assistant keeps your rating — 11 Dec (#405)~~ — passed 11 Dec

- [x] ~~**Ask the assistant to log a watch with a rating.** On 9 Dec its card dropped your "4 stars";
      the fix went live at 09:03 GMT on 11 Dec. In Assistant, ask "I watched Heat last night, log
      it, 4 stars". The card should end "rated 4/5". Tap No unless you did watch it. 1 minute,
      about 1p. If the reply says the assistant isn't working, say so: Anthropic refusing the new
      tool definitions would stop it for both of you, and the fix is one revert. An agent then
      reads the stored card's rating in `ai_tool_calls`.~~ **Passed 11 Dec, 09:11–09:12 UTC, on
      your account:** the card's call carried `"rating": 4.0` and last night's date (10 Dec) for
      Heat (1995); you tapped No, so nothing was written. Two calls to `claude-sonnet-5`, no error,
      $0.015 in all, so Anthropic accepts the new tool definitions.

## ~~The assistant's API key — 7 Dec~~ — replaced 9 Dec

- [x] ~~**Replace the Anthropic API key in Railway.** Anthropic rejected the app's key on 7 Dec at
      12:31 UTC (`401 authentication_error: invalid x-api-key`), so the assistant answers "isn't
      working right now; Craig has been told". Its last good call was 18 Oct. No code, SDK or
      config change since then touches the key, and the repo's history holds no Anthropic key, so
      the key itself was revoked, deleted or changed. Create a key in the Claude Console (API
      keys → Create key), set it as `ANTHROPIC_API_KEY` on the `api` service in Railway, and let
      it redeploy. 5 minutes. Then ask the assistant anything; an agent confirms the call in
      `ai_usage_log`.~~ **Done 9 Dec:** Railway redeployed the `api` service with your new key at
      09:24 UTC, and your question at 09:30 UTC worked: two calls to `claude-sonnet-5` in
      `ai_usage_log` (a tool call, then the answer), no error on either, $0.017 in all.
      No call was made between 18 Oct and 7 Dec, so when the old key died is unknown.

## Production's idle connections — 2 Dec (#404)

- [x] ~~**Optional, yours to choose: let production's API keep an idle connection 75 s, not 5 s.**~~ **Not wanted, the owner said 22 Dec.**
      The end-to-end suite's random reds came from uvicorn closing a connection after five idle
      seconds just as the other side used it again (#404). Production runs the same default behind
      Railway's edge, which could meet the same race and answer a 502; a week of its HTTP logs
      (9,785 requests, 25 Nov to 2 Dec) shows none. One line in the `Dockerfile`, then a deploy.

## React Router's advisory — 2 Dec

- [x] ~~**Say yes or no to upgrading React Router from 6 to 7.** A high advisory published on 1 Dec
      (GHSA-x8j4-g9rr-8j87) has no 6.x fix, so `main`'s dependency audit is red on every run and
      the next batch cannot start. The real exposure is small: a crafted link could freeze the tab
      of whoever opens it. The other way, telling the audit to ignore it, weakens the gate.~~
      **Upgraded 2 Dec, 10:32 GMT, at your word ("Yes, upgrade it", #403).**

## Sixteen tests that read the hour — 1 Dec (#402)

- [x] ~~**Say yes or no to PR 182.** Sixteen push tests fail in any CI run started between 22:00 and
      07:00 UK time, because since AG6 a new person's pushes wait out those hours. The app is right.
      The fix gives those tests' people quiet hours six hours away: a time rather than a date, so it
      was outside your yes on 1 Dec. Tests only, no expected result changes. Until then an overnight
      batch stops at the gate.~~ **Merged 2 Dec, 00:13 GMT, at your word ("yes merge", #402).**

## AG6's live step — 26 Nov (#399)

- [x] ~~**Say yes (or no) to AG6's one live write.**~~ **Done 26 Nov, 15:00 GMT** at your word
      ("Yes, run it"): 554 stored push rows rewritten in the films' words, and both of you given
      quiet hours 22:00–07:00; read back, and a second dry run reads 0. Change yours in Settings.
- [x] ~~**Optional, yours to choose:** deal percentages now need 5+ asks or 3+ sales.~~ **Not wanted, 22 Dec.** A figure
      scaled from New asks counts as asks; the review found those the least reliable. Say if
      you want them never to carry a percentage.
- [x] ~~**Optional:** the 18:00 summary comes at 18:20 in winter~~ **Not wanted, 22 Dec.** and 19:20 in summer time (from 28
      Mar). An 18:00 arrival all year needs an extra eBay pass at 17:05 UTC, a Railway change.

## Mark's answers — 24 Nov (#396)

Mark answered all seven questions and is happy with the push plan, so AG6 starts on 25 Nov.
About 10 minutes, in any order. No agent does these.

- [x] ~~**Remove the test wants on the Wanted page, keeping any you or Mark want,** before AG6
      deploys (about 26 Nov). All 10 were added under your name by agents testing the shop checks
      (8 on 9 Sep, 2 on 30 Sep); once AG6 ships, a Wanted find pushes at once. Removing *Bad
      Lieutenant* also clears its daily-check row. 3 minutes.~~ **Done 24 Nov, 18:47 GMT:** all 10
      removed by you, read back from the audit; the Wanted list is empty. The *Bad Lieutenant* row
      leaves Needs you at the next 08:00 check.
- [x] ~~**The copy fixes, unless Mark makes them:** delete one of the two *King Kong* (2005) 4K
      copies and one of the two *Hitchcock* (2012) Blu-rays; untick Blu-ray on *King Arthur: Legend
      of the Sword*; untick Blu-ray on *Silent Running*, then Add a copy for its Blu-ray steelbook.
      The daily check's two duplicate-copy rows clear with the deletes. 5 minutes.~~ **Done by Mark,
      24 Nov, 13:04–13:07 GMT,** read back from the audit: the *Silent Running* Blu-ray is its own
      copy, a Masters of Cinema steelbook on the 6th shelf. The two duplicate-copy rows leave Needs
      you at the next 08:00 check.
- [x] ~~**Shetland Series 5, once Mark agrees:** Identify films → *Shetland - Series 5* → choose
      Shetland (the series) → confirm the merge. Both boxes stay separate copies; his question
      clears itself, and the merge can be undone. If he wants it kept separate, tell an agent (AH2).
      1 minute.~~ **Closed 25 Nov, 12:07 UTC, at your word ("go with Marks answer", #400):**
      Series 5 stays its own title. The *Dead Man's Shoes* question, whose want you removed, was
      closed with it.
- [x] ~~**AH2's go** (you close a question yourself), after its brief: it changes a table's shape.~~
      **Given 26 Nov ("After AG6 is built", #401).**
- [x] ~~**Once AH2 is live, your word to move the two questions closed by hand on 25 Nov into the
      closed state** (2 rows): they then read "Closed by Craig · 25 Nov" with Reopen, instead of
      being hidden as deleted.~~ **Given and done 27 Nov, 17:33 GMT ("Yes, move them", #401):** both
      read "Closed by Craig · 25 Nov" in the question list on Needs you, with Reopen for you.
- [x] ~~**AH1's go** (Mark adds to Wanted), after its brief: it changes who may write.~~ **Given and
      shipped 24 Nov** (`b9b85d8`, #397).
- [x] ~~**Tell Mark he can add to Wanted now:**~~ **Dropped 22 Dec at the owner's word.** the Wanted page's Add a film, Add to Wanted on a set's
      missing films, or by asking the assistant. Since #398 he changes and removes any want, yours
      included; a removed want goes to the Trash, where you can restore it. 1 minute.
- Nothing to do: *Titanic* (Mark kept it as 1953 on 15 Nov), *Contagion* (its Blu-ray has been in
  Trash since 5 Nov) and *Bad Lieutenant* (both discs are the 2009 film, as catalogued).

## Wave 2's jobs for you — 16 Nov (#383)

From the wave 2 review (`docs/reviews/BATCH_49-54_ROADMAP.md`, section f). About 20 minutes, in any
order. No agent does these.

- [x] ~~**Copy the backup key into your password manager**~~ **Done 5 Dec** (open since 14 Oct):
      its key line is the password of the `mcu-backup.local` entry in Apple Passwords. Copied back
      out, it matched the Mac's key exactly; iCloud Keychain sync is on, and you saw the entry on
      your iPhone. The Mac's key is the private half of `.github/backup-age-recipient.txt`, and
      `docs/restore-runbook.md` now rebuilds the key file from the entry if the Mac's is lost.
- [x] ~~**Switch on secret scanning and push protection**~~ **Done 21 Nov:** both on, read back from
      GitHub on 21 and 22 Nov. They raised one alert at once, for the April token (item 9, under
      Housekeeping), which was already dead; you closed the alert on 4 Dec. Still off, and yours to
      choose: GitHub's detection of generic secrets, such as connection strings and private keys.
      1 minute, from the repo folder:
      ```
      gh api -X PATCH repos/{owner}/{repo} -f 'security_and_analysis[secret_scanning_non_provider_patterns][status]=enabled'
      ```
- [x] ~~**Apply the *Dead Man's Shoes* answer in Needs you.**~~ **Nothing to apply (19 Nov, AG11,
      #390):** the answer (1940) is the film the want already holds, so the question now clears
      itself and has left Needs you. Proved from live data, read-only, on 19 Nov.
- [x] ~~**Delete the phantom *King Kong* copy** (import row 878): a second 4K copy on the 2005 film
      that is really the 1976 disc counted twice, since that disc was added by hand on 16 Oct. A
      soft delete, restorable from Trash. **Then check the shelf for two *Hitchcock* (2012)
      Blu-rays,** and delete one copy if there is only one (CT52-03). 7 minutes.~~ **Mark confirmed
      24 Nov** (one 1976 and one 2005 4K; one *Hitchcock*): now the copy fixes in 24 Nov's section.
- [x] ~~**A new Railway token**~~ **Saved and tested on the Mac, 22 Nov:** with it `railway status`
      reads the production project, a made-up token is refused, and `config plan` reads "already up
      to date". The kept assistant's canary and the jobs' logs can use it now.
      - [ ] **The same token in the cloud environment:** `RAILWAY_TOKEN`, as in
            `docs/mac-cloud-setup.md` step 3. Then delete the old token in Railway and clear the
            clipboard (`pbcopy < /dev/null`). A new cloud session's startup hook says what it found.
- [x] ~~**Ask the viewer about pushes before AG6 (from 25 Nov):** Wanted finds and finds of 40% or more
      at once, upgrades as one 18:00 summary, quiet hours 22:00–07:00, and Wanted-only for anyone who
      prefers it (#383).~~ **Done 24 Nov:** Mark is happy with the plan (#396).
- [x] **Removed Zavvi, 22 Dec**, at the owner's word, through the app's own remove-shop route inside the
      live API container (`railway ssh`), as Craig: one `admin_actions` row; 9 shops left. (The owner's choice, 22 Dec.) Read 22 Dec: zavvi.com
      redirects to www.zavvi.com, which no longer resolves in DNS; 6 old deals stay on record.
      ~~**Re-check Zavvi from mid-December.**~~ On 18 Nov its own site sent every visitor with no
      cookies, a browser as much as the app, from its search and its home page to a dead October
      page (404). There was nothing to fix in the app, and the shop switches itself off after its
      third failing night (20 Nov, 03:00 UTC) unless the site recovers first. When zavvi.com's search
      works in a private browser window, switch the shop back on: Retailers → Zavvi → Enable.
      2 minutes.

## ~~Correct Dead Man's Shoes' match — 14 Nov (#378)~~ — superseded 16 Nov (#383)

**Do not change the match.** The app's own question, answered on 15 Nov, confirmed the 1940 film;
apply that answer instead (the first section above).

- Was: **Open Dead Man's Shoes from Wanted, tap Correct match, and pick Dead Man's Shoes
      (2004).** It is wanted as the 1940 film, while Second Sight and Zavvi sell the 2004 one.
      Its 51 shop prices stay with the want, and the correction can be undone on Identify
      films. That night's reviews batch looks its review up again (#378); Batch 21's price
      charts then have their third film.

## ~~Try Group AF on your phone — 13 Nov (#372)~~ — passed on your iPhone 7 Dec

Everything here is live and proved in CI's three browsers; none of it has been seen on a real
phone, and CI's WebKit is not iOS Safari. Nothing is blocked on it.

- [x] ~~**Needs you (AF1).**~~ **Passed 7 Dec.** Halloween and The Silence of the Lambs read "Mark to put back …",
      labelled Mark; the app's problems are rows labelled App; there is no Needs attention card.
- [x] ~~**Closest to complete (AF2).**~~ **Passed 7 Dec.** Each set on Home is one block naming what is missing; tap
      one, and Want and Doesn't count sit side by side with room.
- [x] ~~**At the cinema (AF3).**~~ **Passed 7 Dec.** It opens on All days from Home and from Movie night's "See what's
      on"; a film's page has the day strip; Home's strip starts with the older films.
- [x] ~~**Back keeps your place (AF4).**~~ **Passed 7 Dec.** In the Home Screen app: scroll well down the Archive, open
      a film, tap the back arrow, and land where you were; the same from At the cinema and from a
      set opened on Home. Tell an agent if it lands anywhere else.

## ~~A local Postgres for search~~ — done 13 Nov (#362, #370)

Nothing in production waits on this. It decides whether the Mac can run the end-to-end suite
once AE7 (search) merges; CI runs it either way.

- [x] **Done 13 Nov at Craig's word ("lets do number 4"), #370.** Both extensions are built
      into pgserver from the checked 16.2 source by `scripts/pgserver-extensions.sh`; run it
      again after any rebuild of the API venv, which removes them. A fresh local database migrated to 078 and back to base; the full API suite passed against it (2,844 tests, none skipped, in 3 min 20 s, where 1,140 of them used to skip on the Mac); and the end-to-end suite ran in Chromium on the Mac again, the first time since search's migration: 111 of 117 passed in 30.5 minutes, and the 6 that failed passed when re-run on their own (7 of 7 in 1.8 minutes), so a full local run is not yet a clean gate and CI stays the authority.
- ~~**Approve one download, or say no.**~~ AE7 needs Postgres's `pg_trgm` and `unaccent`
      extensions. The Mac's local throwaway Postgres (pgserver, in the API's venv) ships
      neither, and Homebrew has no ready build for Intel macOS 13. An agent can download the
      PostgreSQL 16.2 source (about 24 MB, from postgresql.org, checked against its published
      checksum) and build just those two extensions into pgserver. Undone by reinstalling
      pgserver; nothing else is installed. Reply "yes, build them" or "no, CI only".

## ~~Ask Mark about three copies — 9 Nov (#355)~~ — answered 24 Nov (#396)

From point 10 of the 8 Nov feedback (`docs/reviews/feedback-reconciliation-2026-11-08.md`).
Nothing is blocked on it, and no agent changes these copies.

- [x] ~~**Contagion.** Mark added the 4K on 4–5 Nov and deleted the Blu-ray copy on 5 Nov. If he
      still has the Blu-ray, restore it from Trash; if not, there is nothing to do.~~ **He hasn't:
      nothing to do.**
- [x] ~~**King Arthur: Legend of the Sword** and **Silent Running** each have one copy carrying
      both 4K and Blu-ray. Is each one box holding both discs? If either is two separate boxes,
      split it into two copies in the app.~~ **King Arthur is a 4K disc only; Silent Running is
      two boxes, the Blu-ray a steelbook:** the copy fixes in 24 Nov's section.

## ~~Ask the viewer which *Bad Lieutenant* — 16 Nov (wave 2 roadmap, decision 1)~~ — answered 24 Nov (#396)

**Both the 4K want and the shelf Blu-ray are the 2009 film, as catalogued: nothing to apply.** The
want is one of the agents' test wants, removed with the others, so its question is not assigned.
The record below is kept as it was.

From the wave 2 review (`docs/reviews/BATCH_49-54_ROADMAP.md`, MK53-03). Nothing is blocked on it,
and no agent changes this want or copy.

- [x] **Which film is the 4K want for, and which film is the Blu-ray on the shelf?** The want sits
      on *Bad Lieutenant: Port of Call New Orleans* (2009). It was first added as the 1992 film, an
      upgrade on the owned Blu-ray, and the film was corrected to 2009 on 16 Oct. Since 12 Oct the
      nightly shop check has recorded 27 prices of the 1992 film's 4K against it, and one became a
      push on 22 Oct. The app cannot ask this on the viewer's Needs you yet: its want question is
      built for one film. Once the roadmap's AG5 generalises it, the admin assigns the question there;
      until then, ask in person, and correct the want on its page if the answer is the 1992 film.
      **AG5 shipped 18 Nov (#389): after the 03:00 shop run on 18 Nov, open Administration →
      "Which film each want is" → Check wants → Ask the viewer.** 1 minute. The shelf copy's film
      is a separate question, still to ask in person.
      **What the answer does (19 Nov, AG11, #390):** if the viewer answers 2009, the question
      clears itself; nothing else to do. If the viewer answers 1992, the app cannot apply it yet:
      the want's edit takes no film, and re-identifying the film on its film page would also move
      the owned 2009 Blu-ray copy (one copy on 19 Nov). So **do not re-identify the film or remove
      the want; tell an agent.** A "change a want's film" control waits for the owner's word.

## Mark username saved — 9 Nov, 18:33 GMT (#354)

Craig explicitly asked “1) can you save it for him”, superseding the previous own-Settings
save boundary for this one action. At 18:33:28.772656 UTC the agent saved `markr973` on
Mark's existing profile with a guarded one-row update. This follows the owner-exception
pattern in #253; no Mark login/token/PIN, impersonation, admin route or permission change.
The guard required his exact ID, active viewer role, null username, unchanged profile
version, no sync and 972 active watches. Independent `mcu_readonly` read-back at
18:33:29 UTC confirmed the username, unchanged role, zero syncs and 972 active watches.
Only the username changed; the existing profile `updated_at` remained unchanged, so the
save time above is the database clock captured by the update, not that old timestamp.

No additional feed request, Sync now, manual job, watch write, film creation or notification
ran. First eligible natural slot: **10 Nov 08:00 UTC/GMT**, provided no intervening sync.
The deployed weekly importer can read RSS, add deduplicated watches and create bare films;
its first scheduled run, 10 Nov 08:04 UTC, read 50 entries and wrote 42 (8 already
imported, none ambiguous, no error; read back 12 Nov). The preflight's stricter transport caps do
not apply to this existing natural path. Clearing the username stops future selection,
not rows already imported. Historical backfill, corrections, identities, Mark's review
answers and real-phone acceptance remain separate. No new batch or automation.
Private execution evidence: ignored `scratchpad/ad1-mark-username-save-2026-11-09.json`.

Release verification completed before this save: all seven jobs passed at PR 42631974308,
merged-code main 42635525786 and final handoff main 42636433778. API and web both served
`f633605ce0a10b72b4c393cd1bca91a3abb53443` with full readiness at 14:58 GMT;
the final stamp is in PR 138. This subsequent username action changes live data, not code.
The documentation handoff is committed locally without another deployment or batch close-out.


## Current owner work — reconciled 8 Nov

- **Mark review cards deployed (9 Nov, PR 138, #353):** three exact assignments/audits
  are live, no notification. Mark's real answers and phone acceptance remain open.
  **24 Nov (#396):** all three answered or settled by 15 Nov; Shetland's cannot close on
  "keep separate" (24 Nov's section).
  The bounded preflight succeeded and Craig explicitly authorised the username save,
  completed 9 Nov18:33 UTC (#354). His first natural sync followed on 10 Nov; no historical
  apply or further build.
- **Watch history:** both weekly syncs run. The backfill and the seven corrections were
  written 12 Nov at Craig's word (#369): Craig 488 and Mark 161 diary entries, 421 films with
  no copies, 7 watches moved; read back clean. Left for a later pass at his word: 87 doubtful
  entries (Craig 75, Mark 12) and 8 doubtful corrections (1j). **11 Dec (#406):** 13 of
  them written at your word; the other 82 became Needs you questions on 12 Dec (Craig 72, Mark 10),
  and at your word 79 of those were settled by rule that day (#407): 3 of yours are left.
- **Small catalogue choices:** Shetland - Series 5 is the sole unmatched owned title;
  Titanic (1953) is the sole visible doubt, against a 1997 disc page. Disc specs has
  419 choices. The three Y5 TV-copy moves are already done and must not be repeated.
  **24 Nov (#396):** Mark kept Titanic as 1953 on 15 Nov, so no doubt is visible; Shetland
  Series 5 joins the Shetland series if he agrees. **25 Nov (#400): closed at your word, with
  Mark's answer: Series 5 stays its own title.** Read 11 Dec: Identify films has no open doubt,
  and Disc specs has 427 choices.
- **Price charts:** 46 cron days and three numerical history qualifiers now exist; the
  documented Dead Man's Shoes 1940/2004 association still needs review. No chart build,
  identity correction or history rewrite is authorised by this read-back.
- **Natural/phone acceptance:** AC6's scheduled digest has gone to both people every
  morning since 9 Nov (read back 12 Nov: every notification sent, one device each), so only
  your phone receipt and its tap remain open. AC3's eight future Rocky reruns are now read back.
  AC5's first real trip, genuine Mark-addition/loan pushes and remaining device observations
  stay separate. Craig's accepted iPhone launch/header/Search checks are complete.
- **Future/deferred:** AA10c shipped 22 Nov (#394, the lower quartile stays); 22c and email
  remain parked. Backup-key safekeeping and credential/hosting housekeeping remain owner
  records, not freshly proved failures. No extra AA10b Update values press is needed.

Evidence and prerequisites: `docs/reviews/outstanding-work-reconciled-2026-11-08.md`.
No implementation, provider request, live write or close-out is included in this reconciliation.

## Checkpoint detail — current read-backs supersede older dated instructions

- **Calendar repair approved and deployed (7 Nov, #350, PR #137, `7c536d9`).**
  Shared-query/native-button readiness fixes the proved lost click. Full local and all seven
  exact-head PR gates pass; API/web/full readiness match at 18:43 UTC. Final main/handoff
  CI/parity stamp is in PR #137 before session completion. No owner decision remains for
  this repair; no production calendar token was rotated as a test. Natural digest/phone
  observations below remain open.

- **Daily cinema digest (AC6) — deployed 7 Nov; scheduled delivery proved 9–12 Nov; your
  receipt and tap open.**
  First natural refresh completed 8 Nov at 08:04 UTC, partial coverage, all nine venue
  observations successful. The 8 Nov digest evaluated 0 qualifying appearances; outbox and
  claims remain 0. Empty-day silence is proved. **12 Nov read-back:** the 9, 10, 11 and 12 Nov
  refreshes each found qualifying films (1, 4, 4 and 2) and sent one digest to each person;
  every notification is `sent`, delivered to one device. Positive transport is proved;
  never a test refresh/send. Receipt on your phone and the tap into New this week remain
  yours. AC3's post-8-Nov classification read-back is now complete:
  eight future Rocky reruns. AC5's first real trip stays separate.

- **Cinema trips (AC5, shipped 7 Nov, #346) — on your phone, when there's a film you want to
  see:** At the cinema → the film → **Propose a trip**, pick a time and Mark, **Send
  invitations**. That first real trip is yours to send, because it pushes Mark; no test trip was
  made in production. Then check, on both phones, that the invitation arrives and opens the
  trip, and that the trip page, Movie night's Cinema trips and Home's Needs you read well.

- **Cinema feature complete4Nov under327/330/334; no remaining AB6/AB7 owner checkpoint.**
  AB6 PR125/72ff0bd/final354f34c closed before AB7 PR128/bf70319 plus same-branch display
  correction67d22ec and causal Home readiness repair190906ac. All clean local/exact
  seven-job gates and actual API/web/full readiness
  pass; real Craig/Mark × both375px themes × four-filter API/render proof matches1,617
  future showings/141 groups in4–17Nov, all Unclassified/New0/Older0, nine enabled,
  partial/unknown dates/identity/year/source age explicit. No domain mutation/source request.
  Native Home controls/navigation wait for initial layout and reuse one stats GET; real
  both-profile/theme hold/release/check/navigation proof passes without mutation.
  Source fees0/resources unpriced; next08:00UTC/recurring access/category population remains
  unproved accepted data limits, not fabricated owner evidence. No new service/credential,
  destructive catalogue/diary write or unrelated API drift; no AA10c/other sitting.
  Public screenshots exclude private profile photos. Final exact code/docs main and deployed
  stamp is in PR128; report docs/reviews/ab7-implementation-2026-11-03.md. Standing known
  completion authority is fulfilled. Historical checkpoints below remain as evidence;
  later superseding approvals/results apply. Other genuine device/push owner checks stay.

- **Group AB — sittings 1–4 complete, 31 Oct (sitting 4 is report only).** AB1 PR #118 (`ad2c992`) and AB2 PR #119 (`c187ed7`)
  are live after both collection owner picks (#303). Final docs CI's real movie-night
  seeding race was stopped and repaired separately with Craig's approval (#304): PR #120
  (`bf0eb36`), full local/PR/merge gates and production proof. The preserved report records
  one unrelated local shop-alert timeout and unchanged passing timed diagnostics; no test
  weakening or claimed repair of that delay. **Sitting 2 authorised 29 Oct; all four pre-build
  picks approved before implementation (#306).** Exact trigger/reacquisition/series scope,
  verified Mark UUID, additive preference/migration/retry contract and wording follow
  `docs/reviews/ab3-owner-checkpoint-2026-10-29.md`. AB3 shipped PR #121 (`5cfa467`), full
  local/PR/main gates and exact production proof. Yours on the next real addition: a genuine qualifying add by Mark and Craig's real-phone receipt;
  no fabricated production test film/push. Receipt remains unverified until observed.
  **Sitting 3 complete, 31 Oct:** AB4 PR #122 (df6824a), owner-measured/approved 32px
  header/Search repair (#308), full local/seven-job PR/main gates and exact production
  SHA/readiness. Craig confirms original production MCU Archive/Search sharp in both
  themes and keyboard normal. Approved re-add (#309/#310) now cold-launches/resumes Home
  without login/sync/notification problems. AB4 has no remaining owner check; do not ask
  these tests or another reinstall. Historical old bundle/internal target uninspected;
  no launch code repair. Full evidence: docs/reviews/ab4-verification-2026-10-30.md.
  **Sitting 4 owner picks recorded 31 Oct:** free official programme links, Film first;
  all nine venues retained. No paid provider/trial/build is approved. Film first is the
  future preference; links alone do not give unified films/showtimes. The exact approved
  historical sample GET returned HTTP 403 at 12:39 UTC: zero rows, no retry/alternate read.
  Original programme/older-film/cancellation evidence remains unmet; report acceptance is complete.
  **Final report accepted 31 Oct (#313):** “report complete; programme feasibility unproven”.
  No AB5 owner decision remains. PR #123 merged b9f7dd7 with seven-job CI and exact
  API/web/readiness verified; final handoff proof in its description. Missing evidence
  stays explicit and does not waive future integration checks.
  Any later link-screen build needs revised scope/separate go; a new sample needs new approval.
  Report: docs/reviews/ab5-cinema-feasibility-2026-10-31.md.
  **Later 31 Oct (#314):** Craig authorised direct-scraping permission/access investigation
  before exact sample approval; that boundary was subsequently broadened by #315.
  **All-nine attempts explicitly authorised/completed (#315):** Craig permitted trying all
  websites including restricted ones. Four venues yielded 115 screening rows; four ODEON
  queue redirects and Cineworld schedule 403 prevented coverage in that first probe. No repeat approval
  needed merely for those attempted reads/restrictive terms. Results and exact remaining
  build prerequisites: docs/reviews/ab-cinema-scrape-results-2026-10-31.md. No operator contact,
  paid source or access-control bypass is authorised; no reduced venue list is accepted.
  **Browser comparison succeeds (#316):** in-app browser supplied 111 additional time rows
  across those five venues; all nine now have real samples (226 rows across different times/
  windows). Normal Chrome/Safari was not connected. No further sample approval is needed
  for those completed attempts. A deployable repeatable collector and complete build contract
  remain unproved/unapproved. Evidence: docs/reviews/ab-cinema-browser-comparison-2026-10-31.md.
  **Repeatability/runtime research (#317):** all nine repeat with 177 retained identities;
  removed rows all past. Five sources answer in the existing Railway Linux runtime. Four
  ODEON pages return 403 and one observed anonymous schedule 401; API has no browser.
  Source-only SSH used existing access with no file/DB/install/config change. Next decision:
  approve only the temporary isolated cinema-probe worker's exact scope/cost/cleanup in
  docs/reviews/ab-cinema-ingestion-contract-2026-10-31.md. This is a new hosting action,
  not another request to approve already authorised source tests. Full proposed ingestion/
  discovery contract and AB6a/AB6b split still require a later go; no scope is silently adopted.
  **Hosting experiment approved/completed (#318/#319):** Craig's “approve” covered only
  the isolated temporary worker. Three sandbox-enabled Chromium launches failed before
  any cinema request; all temporary services removed within 15m55s, original deployments/
  API SHA/readiness unchanged. No all-nine unattended source proof. Three-failure stop:
  choose a revised runtime policy before another attempt. Recommend keeping Chromium's
  sandbox and planning a compatible host; the separately bounded sandbox-off diagnostic
  is an unapproved alternative, with reduced browser isolation. Exact options/cost/limits:
  docs/reviews/ab-cinema-hosted-browser-probe-2026-10-31.md. No fourth launch, new provider,
  recurring job or full app contract is authorised by the previous approval.
  **Compatible-runtime proposal prepared 1 Nov (#320):** “continue” was taken as the
  recommended sandbox-preserving planning route. Exact proposed Vercel Sandbox experiment:
  one VM/30m/1 CPU/2 GB/iad1, no credentials/ports/persistence; deny-all sandbox launch check
  before four-venue source work. Compute estimate US$0.0852006 plus transfer/tax; current
  account plan/quota and compatibility unverified. Existing project/team confirmed only.
  The proposal was subsequently approved below; no new credential scope or upgrade included.
  **VM experiment approved/completed (#321):** Craig's “proceed” covered that exact one-off
  test. One VM/one launch: namespace/seccomp status affirmative, but my probe expected the
  wrong label and stopped before cinema requests. No source result. VM stopped after
  4m13.490s, persistence false, no snapshot/public route/running VM; guard/upload archive gone.
  Corrected predicate rejects negative/missing/duplicate evidence; eight offline checks pass.
  No second VM/retry. Fresh hosting go needed for one same-limits replacement with corrected
  guard/tested image digest; exact proposal in docs/reviews/ab-cinema-vm-result-2026-11-01.md.
  This is not another source-permission request. Full build contract/split remain unapproved.
  **Replacement approved/completed (#322):** Craig's “approve” covered one same-limits VM.
  Full sandbox/renderer/local-rendering preflight passed. Four ODEON main-page GETs returned
  403, zero samples/rows, no repeat. VM stopped after 3m31.070s; no running VM/public route/
  snapshot/persistence, guard/upload removed. Four complete refusal summaries retained;
  raw log truncated and process exit code unavailable after stop. No source success inferred.
  Source/coverage/cost checkpoint is now open: establish an obtainable ODEON feed or choose
  an owner-supplied capture/import workflow before full build approval. Neither route is
  selected/proved; no operator contact, new account/trial/payment or identical VM retry follows.
  Exact result/re-plan boundary: docs/reviews/ab-cinema-vm-source-result-2026-11-01.md.
  **Feed research direction chosen (#323):** “proceed with what you think is best” selects
  feed-access research, not a paid plan/manual workflow/build. Six candidates compared;
  recommend UK Cinema API Lite enquiry (displayed £9.99/month, ten cinemas) before signup.
  Four ODEON/all-nine coverage unproved; format omissions, trial billing/VAT, retention/
  fixture/backup rights and upstream freshness remain open. Earlier £0 budget is not waived.
  **Superseded by #324:** the paid recommendation and unsent enquiry/.eml are parked.
  Do not send it or request signup/trial/payment as the next owner action.
  **£0 reaffirmed; free source obtained (#324, 1 Nov):** CinemaTimes public HTML yields
  869 screenings across all four ODEON venues/1–7 Nov. Ordinary local and existing Railway
  HTTP return 200 with matching body/programme hashes; no browser/new hosting/install/
  configuration/app/data change. Kilmarnock's 34 IDs/times match the earlier official sample;
  two titles conflict, including a double bill reduced to one title. JSON-LD is capped at
  50/page, so parse dated HTML. Twice-daily upstream sync/update label does not establish
  the draft's eight-hour freshness; full horizon/cancellation/DST/year remain unproved.
  What’s On returns four 429s, no retry. No source fee/account/trial/contact/payment.
  **Owner checkpoint:** review the complete revised £0 source/build/recurring-cost contract
  after these gaps are resolved or explicitly represented; no paid enquiry or VM retry.
  Recommend original AB6 → AB7, one PR each; earlier browser-dependent split withdrawn as
  a recommendation, not accepted into the ledger. Existing compute billing is unmeasured.
  Report: docs/reviews/ab-cinema-free-source-results-2026-11-01.md and JSON.
  **Revised full contract prepared (#325, 2 Nov):** “proceed” authorises the promised
  re-plan, not acceptance of its new choices. Review:
  docs/reviews/ab-cinema-build-contract-2026-11-02.md, replacing the 31 Oct draft.
  Recommend all nine/Film first, six HTTP source families, five programme tables/read API,
  daily refresh after the existing 08:00 UTC reminders/maintenance job, no new service/
  credential/hosting config; 30-hour observation/36-hour evidenced-upstream stale limits,
  variable explicit horizons, ten-year Older films rule, source-scoped unknown identities
  and Unconfirmed future disappearances with showing booking links disabled. £0 data,
  existing compute/storage unpriced; no guaranteed £0 increase in hosting bills.
  Four local repeats: 707 rows/2–8 Nov, 667 stable IDs/starts, four unexplained future
  Braehead removals. No cancellation inference or fresh Railway test. Audit alongside.
  **Newer/any-older filter requested (#326, 2 Nov):** include All films/New releases/
  Older films/Unclassified. Withdraw the unapproved ten-year cut-off; propose evidenced
  current first UK theatrical run versus returning/reissue screenings of any age.
  Category is per showing and separate from original-year confidence. Unknown status
  stays visible; no title/year-only first-run guess or new metadata provider. Exact
  definitions remain part of full contract approval, not a rule Craig has already picked.
  **Contract accepted (#327, 2 Nov):** Craig's latest “proceed” accepts the revised
  source/cost/coverage/schema/API/job/refresh/retention/run-category/navigation contract.
  No repeat approval is needed for that build basis. Integrate the planning handoff via
  normal review/checks, then AB6 ingestion → AB7 discovery, one branch/PR each. AB7 waits
  for accepted AB6. Exact live dry-run/read scope, row-count review, programme write and
  enabling the nine seeded-disabled venues remain explicit later owner checkpoints.
  No new hosting/configuration/credentials/subscription or other sitting is authorised.
  **AB6 local implementation prepared (2 Nov):** 43 focused Postgres checks/eight new shared
  checks pass; full gate and draft PR CI next. Source classifications/global mappings are
  currently unverified in the saved specimens. Concrete next proposal: one all-nine local
  dry-run, today +13 days, at most 120 GETs/five minutes, bounded bodies, no retry after
  refusal, saved normalised artifact/hash/counts, disposable local DB only and no production
  writes. Full scope/limits in docs/reviews/ab6-implementation-2026-11-02.md. Review real
  category/horizon gaps before any staged disabled deployment/import/enable; do not merge
  or close AB6 merely because fixtures and CI pass. AB7 remains gated.
  **Verification complete, live gate open (2 Nov):** draft PR #125/code 483c1f6 passes the
  full clean ten-command gate and exact-head seven-job CI 41464465764; local browser/job
  and migration/credential-withholding proofs pass. Final documentation CI is linked in PR.
  No merge/deployment/source run/production write/enable. The bounded all-nine local
  dry-run above is now concrete and reviewable; no repeat full-contract approval needed.
  **Approved dry-run completed (#328, 2 Nov):** Craig approved that exact one-pass scope.
  It uses 49 GETs/5,307,435 decoded bytes/55.122s and yields eight venues/1,185 dated rows,
  1,102 future at preparation. Vue returns 401 and stops without another Vue request.
  All dates lack proved completeness; all run categories are Unclassified. The exact
  diagnostic artifact fails the all-nine import gate. Disposable counts/nine disabled
  flags unchanged; no production connection/write/deploy/enable. Do not ask to approve
  this completed dry-run again or ask to import a reduced eight-venue result.
  **Approved free-gap investigation complete (#329, 2 Nov):** Craig's “proceed” accepted
  the exact 26-GET/five-minute report-only scope. Actual 13 GETs/634,850 bytes/12.921s:
  Vue returned 73 showings for 2–3 Nov, then 4 Nov 401/stopped; TMDB metadata for all
  three examples and £0 non-commercial/attribution basis verified. Historical Vue director/
  original-title evidence corroborates two candidates; no mappings/classifications applied.
  No fresh eligible all-nine artifact or current first-run proof. No implementation,
  DB/production connection/write, config/credential/hosting change or additional live pass.
  **Revised build accepted (#330, 2 Nov):** Craig says “proceed” to the complete amendment.
  Vue today/tomorrow; capped cached TMDB inside existing limits; independently corroborated
  reviewed mappings; strict New/Older/Unclassified retained. AB6 implementation resumes on
  draft PR #125 only. Existing-token reference and read-only plan preparation authorised;
  actual Railway apply is not. Plan succeeds: 0 add/2 change/0 destroy (token reference plus
  known API restart-policy drift), no apply. Implementation/verification report:
  docs/reviews/ab6-metadata-amendment-2026-11-02.md. All ten clean local checks now pass
  on 5800f5d (API 2,609/no skips/shared 167/web 737),
  but local Chromium's assistant starter-draft case fails for Mark at 375×500. Firefox and
  jobs pass; cause unconfirmed, source/test unchanged from main. No retry-to-green or
  waived assertion. Exact-code CI 41501937660 passes all seven jobs; it does not clear
  the observed local failure.
  **Assistant repair approved/completed (#331, 2 Nov):** separate PR #126/7b67375 proves
  and repairs the 48px empty-log clipping cause. All local/PR/main/final-doc checks pass;
  final production API/web 6d0f676/db ok/five integrations configured. Original failed
  assertions stay. Green main merges into preserved AB6 draft PR #125; its combined-tree
  verification passes at 5b02ab8: all ten local checks/API 2,609/no skips/shared 167/web 738,
  exact local C62/F61+1/jobs6 and all seven PR CI 41547976591 jobs (W60+2). Final docs CI
  evidence is in PR #125. No repeat repair/build approval; fresh source acceptance stays
  stopped. Exact proposal: docs/reviews/ab6-next-acceptance-read.md; portable verification:
  docs/reviews/ab6-post-assistant-verification-2026-11-03.md and JSON.
  **Fresh acceptance approved/completed (#332, 3 Nov):** Craig's “approve” accepted the exact
  one-pass scope after all seven a038709 PR CI 41550182406 jobs passed. Actual 62 GETs,
  12 metadata/6,135,897 bytes/60.197s: eight venues/1,800 screenings. Vue 3 Nov returns
  49 rows, then 4 Nov 401; host stopped/no retry, prefix quarantined. All 1,800 Unclassified,
  no verified identities/complete dates; three unapproved candidates lack corroboration,
  one ambiguous record/backlog 143. Exact artifact loader refuses all-nine import; every
  disposable table count/nine disabled flags unchanged. Full report/audit/complete snapshot:
  docs/reviews/ab6-acceptance-read-2026-11-03.*. No implementation/production action.
  **Vue session experiment approved/completed (#333, 3 Nov):** Craig's “approved” accepted
  the exact two-GET/45-second report-only plan. On clean a1604e8/all-seven CI 41611271232,
  page 200 sets ordinary anonymous state; same-session 4 Nov JSON 200 yields 48 sessions/
  15 films. Two GETs/481,312 bytes/1.454s, no extra request. Cookies/headers/raw bodies
  not saved; no TMDB/DB/code/production action. Session causality/recurrence remain unproved
  against time/cache changes. New Vue director facts support three comparisons, but prior
  metadata is CinemaTimes-scoped: real mapping validator still refuses Vue picks. All 48
  Unclassified; old failed artifact unchanged. Report: ab6-vue-session-investigation-2026-11-03.*.
  **CI prerequisite resolved; remaining known stages approved (#334, 3 Nov).** Owner says
  “approve, i approve everything until this feature is complete”. Separate PR #127/code
  3d71b71 proves/fixes 47px poster collapse; full local/PR/main/final-doc gates and exact
  production API/web62467f4/full readiness pass. Normal merge back into preserved AB6,
  retaining histories; no code conflict. No new cinema/TMDB/data/config action yet.
  Public-page-first Vue amendment is accepted, followed by bounded all-nine evidence,
  corroborated source-specific mapping selections, prepared existing-job token reference,
  disabled deployment/programme-only import/nine-row enable and AB7. No repeated known
  checkpoint go. Save exact scopes/counts/digests/config plans before actions; do not
  substitute missing data/identity/category evidence or apply unrelated API restart drift.
  Preserve nine venues/£0 source fees/unchanged caps. No new paid service/credential,
  destructive catalogue/diary write, AA10c or other sitting. Existing resource use unpriced.
  Approving the grouping is not a go for every sitting or a hosting/credential/live-write
  approval. Mark’s remaining AA1 phone and AA10b/AA10c boundaries below remain in force.

- ~~**Assistant starter repair prerequisite (#331, 2 Nov).**~~ **Shipped 2 Nov, PR #126 (`7b67375`).**
  Craig approved the separate investigation/repair PR after AB6's Mark/375×500 failure.
  Cause reproduced: empty-chat scrolling inserts Latest answer and clips the click point.
  Full local/PR checks and exact code production API/web/readiness pass; final main/docs
  evidence is recorded in PR #126. Cinema branch/draft PR #125 is preserved. Fresh all-nine source acceptance
  and subsequent production configuration/import/enable remain explicit stops. No new
  source/model call or other sitting is authorised by this repair approval.

- ~~**Group AA sitting 5, AA9 — two assistant review picks.**~~
  **Done 27 Oct:** Craig chose Conversation first and Include shared corrections (#300).
  **Shipped 28 Oct:** PR #116 (`aecdf8d`), all seven final PR/merge jobs and exact API/web
  SHA/full readiness passed. The concrete plan is `docs/reviews/aa9-build-plan-2026-10-27.md`;
  the verification report retains every repair. No API extension, cap/role/model change or
  live AI request. Phone/keyboard/speech and live-follow-up observations remain open.
  Sitting 5 is complete; sitting 6 excluded.

- ~~**Group AA sitting 5, AA3 — approve review picks and two stats fields.**~~
  **Done 27 Oct:** Compact summary, corrections and both diary/match numbers retained (#299).
  Craig approved the two additive counts before build. Shipped in PR #115 (`1c73d90`), all
  seven PR/merge jobs and exact production API/web SHA/readiness passed. No migration, live
  data/price write or provider call. Real-phone observation remains open. AA9 subsequently
  completed its own review stop, picks, plan and build, as recorded above. Sitting 6 remains excluded.

- ~~**Group AA sitting 3, AA6: approve the one-path route-inventory addition.**~~
  **Approved 25 Oct in chat:** `/api/v1/feeling-lucky` is added to the pinned set;
  equality, all existing paths and authentication/behaviour assertions remain intact.
  The gate/CI/close-out continue under the existing sitting-3 authorisation; no sitting 4.

- **Group AA sitting 1, AA10b — scheduled campaign and read-back complete.**
  Craig started it 23 Oct; the 1 Nov continuation finished 04:13:58 UTC, 724 calls,
  635 priced pairs, 89 not priced, 0 failed and 0 remaining. The 8 Nov Home read-back
  is £14,739.54: 1,309 priced / 162 checked-unpriced / 2 unchecked / 61 sales-backed
  copies across 1,473 physical copies. The two due pairs were later additions; no second
  press is needed. Before £16,867.11 covered 1,469 copies, so scope/sales changes qualify
  the difference. Detailed comparison: `docs/reviews/scheduled-cinema-and-repricing-verification-2026-11-08.md`.
  AA10c remains from 25 Nov and evidence-gated; this is not a new batch close-out.
- **Group AA sitting 2, AA1:** Craig’s iPhone launch check is resolved through the approved
  AB4 re-add on 31 Oct: cold launch and normal resume both Home. Mark’s iPhone remains
  unverified; no further removal/re-add of Craig’s app is requested.
- ~~**Group AA sitting 1, AA10a (item 36):** start and read back the first live used-sale
  pass.~~ **Done 22 Oct:** Craig started it; 598 searches stored 6,179 listings, and the run
  ended at its daily budget without an error. AA10b may proceed.
- **12 Oct, the wave 1 review:** its remediation is Group X (X1–X12) in
  `docs/phase-batches.md`, in five sittings (#255). You start sitting 1 (X1 → X2 → X3, as one
  group, `/group-start X · 1`) so that X1, the eBay scan, lands before 21 Oct. eBay's licence:
  ~~yours by X1's close-out~~ **decided 12 Oct, an accepted risk (#254).** The value basis and
  where the backup goes: **decided 12 Oct, used-copy values (#256) and encrypted GitHub Actions
  artifacts (#257).** ~~X4's credential steps~~ **done 14 Oct by a session at your word
  (#268); X4 is live and its first run passed its drill.** ~~**Yours now, about 2 minutes: copy
  `~/.mcu-secrets/backup-age-key.txt` (the backup's private key) into your password manager.**~~
  **Done 5 Dec:** its key line is the password of the `mcu-backup.local` entry in Apple
  Passwords, synced to your iPhone. To restore,
  follow `docs/restore-runbook.md`.
- **X5's live data steps still need a current proposal and Craig's word (#269).**
  Read back 8 Nov: Mark's username null/no sync; Craig's cron healthy. Of 651 saved
  non-doubtful viewing IDs, 13 are now present and 638 absent; all seven saved corrections
  still point to old films. The saved 105 doubtful entries include three IDs now recorded,
  so deduplicate/revalidate before any renewed review/apply. No old plan or historical count
  authorises a live write. Plans remain in `.letterboxd-export/`. The feed holds only 50
  entries; current live feed contents were not fetched. AA10b needs no extra price run.
- **TV-series work:** the series pass was applied 15 Oct; the three Y5 series-copy moves
  were applied 17 Oct and their exact copies still occupy the target series. Shetland
  Series 5 remains unmatched beside the existing Shetland TV identity; its duplicate
  handling remains your decision. Do not repeat the completed pass or three moves.
  **25 Nov (#400): decided, Series 5 stays its own title.**
- **X9 catalogue judgement:** the old 384-doubt count is historical. Read back 8 Nov:
  one visible doubt remains, Titanic (1953) versus the disc page's 1997 evidence. Inspect
  the actual disc before deciding. Shetland Series 5 is the one unmatched owned title;
  do not infer that hundreds of old review entries still need taps. **Both settled since:
  Titanic stays 1953 (Mark, 15 Nov) and Series 5 its own title (25 Nov, #400).**
- ~~**At your Mac, once (about 15 minutes):** 27, the cloud setup.~~ **Done 1 Oct:** cloud
  sessions now read the live database and plan Railway changes without the Mac.
- **Accounts, at a computer:** 22 rotate the Neon password; 9 revoke the dead April GitHub
  token. ~~18 eBay sign-in settings and an encryption key~~ **done 3 Oct**, so T8b is
  unblocked.
- **Phone observations still recorded as open:** actual barcode scans, dictation, offline
  film reload, Mark's launch, genuine cinema/loan/addition pushes, and the match update
  on the other person's already-open iPhone page. Craig's launch/header/Search acceptance
  is complete. Do not repeat the old Mark re-enable instruction or ask Craig to Sync now
  merely to prove his already-successful weekly cron. Live assistant/account checks remain
  normal-use observations, not authority for agent calls or fabricated pushes.
- **The current queues, read back 8 Nov:** one unmatched title and one visible doubt on
  You → Identify films; 419 choices on You → Disc specs. Historical counts are not current.
- **One live run, two taps:** 1e, on /retailers: **Check sale pages**, read the three
  numbers, then **Save deals**.
- **Group U** (`docs/phase-batches.md`): **20b is done.** Its first half (1 Oct, `548160f`) stopped
  refusals switching shops off; its second half (2 Oct, `abc17d6`) waits the minute a shop asks
  before retrying. **3 Oct: the wait got 2 of 27 refused requests through**, no better than two
  seconds. ~~28, a fixed outbound address~~ **left for now at your word (4 Oct)**, and 22c is
  parked with it. **8 Nov:** 21 now has three numerical qualifiers; review Dead Man's
  Shoes' identity/history association before building. No extra want is requested from the
  obsolete two-of-three forecast. **T8b is live** (4 Oct, `2995b26`); account observations
  remain item 29. Batch 38 was built 19 Oct, not a future queue item.
- **Group V** (`docs/phase-batches.md`, your 30 Sep snags): V1, V3, V4, V5, V6 and V8 are
  live and V7 is shelved. **V9 is live (3 Oct, `d1c3bf7`):** Wanted items and film pages show
  "Reviews: Blu-ray.com · AVForums" as links, with Blu-ray.com's scores once read, and Home
  has a "Best reviewed" row. AVForums is links only, as you chose; its scores need its
  owner's written permission, if you ever want to ask (M2N Limited, via its contact page).
  The first nightly read, 4 Oct, scored 81 reviews with no halt. Also yours: the two-phone
  movie night check for V3 (16b).
- **Group W** (`docs/phase-batches.md`, your 5 Oct snags): **W1, W2 and W3 are live (5 Oct).**
  **30:** W1 Search keyboard/top bar confirmed on Craig’s production iPhone through AB4
  on 31 Oct. A real W3 scan on Loans’ **Lend or borrow** remains open.
- **Disc specs, 8 Nov:** 419 choices wait for the owner; 0 are not searched and 0 accepted
  pages await fetching. The old September credit/335-disc cost forecast is historical;
  no new spending is requested from it. Live provider balance was not queried.
- **Optional:** AVForums links for owned films too: one Brave search per owned film, about
  1,450 once, roughly £5–6 beyond the free credit (V9, `DECISIONS.md` #241). Say if you want it.
- **Optional:** 8 the calendar subscription; 10 Vercel preview deploys.

---

## ⛔ Blocking the batch queue

### 1. Two crons and one device — everything Batches 11 and 20 left for you

> **Diagnosed 2026-09-23 from read-only Railway logs: both crons fire on time and crash on
> import, every day.** `Settings()` refuses to start in production without
> `JWT_ACCESS_SECRET`, `JWT_REFRESH_SECRET` and a non-localhost `FRONTEND_ORIGIN`.
> `.railway/railway.ts` gives the job services none of these, and no job uses them.
> `scrape_runs` holds a single manual row, from 10 Sep. **A code-only fix is proposed in
> `docs/phase-batches.md`** under Group T ("Scheduled jobs never start"). **Fixed and live
> on 2026-09-23 (`aeb87aa`)**, with no Railway change. The first real runs are at 03:00 and
> 08:00 UTC on 24 Sep. The *same cause* was first found on 13 Sep (below) and parked as a
> Railway change. What's still yours in this item: the real-device push check, and the
> `restartPolicyType` drift.
>
> **Proven on 24 Sep:** the shop check ran at 03:04 UTC (23 checked, 7 prices written) and
> the reminders at 08:04 UTC. That first reminder run pushed 27 releases to Craig, 23 of them
> cinema dates; release pushes are now disc releases only (#210).

**Batch 20 shipped on 2026-09-10 and Group F is complete.** The scraper acceptance run was
done on 2026-09-09 (`DECISIONS.md` #111); the code that runs nightly, alerts on price drops
and rolls up old checks is now deployed.

What is left is a single Railway console visit and one tap on a phone. Both are yours because
an agent must not take them:

**Read this first — what changed on 2026-09-10.** Both of these used to say "point a cron
at this endpoint", and **that was not possible**: both endpoints are admin-authed and an
access token lives 24 hours, so a cron container had no way to call either one. `DECISIONS.md`
#119. Each is now a command, and **both services are already declared in
`.railway/railway.ts`** — so this is no longer a click-through. It is two commands:

```
PATH="$HOME/.nvm/versions/node/v22.23.2/bin:$PATH" "$HOME/.nvm/versions/node/v20.20.2/bin/railway" config plan
```
```
PATH="$HOME/.nvm/versions/node/v22.23.2/bin:$PATH" "$HOME/.nvm/versions/node/v20.20.2/bin/railway" config apply
```

**Both halves of that line are load-bearing** and neither is obvious: Node 22 because the
IaC engine needs it, and the CLI's **full path** because the CLI lives in Node *20*'s bin,
so putting 22 first on `PATH` makes `railway` itself vanish. See `.railway/README.md`.

`plan` is read-only; run it first and **check the last number on the `Plan:` line**. If
anything is to be destroyed, stop — that is `DECISIONS.md` #124, which is how applying this
file would once have deleted `TMDB_READ_TOKEN` and `ANTHROPIC_API_KEY`.

**As of 2026-09-10 the plan reads `0 to add, 1 to change, 0 to destroy`** — the crons are
applied and the eBay variables are set, so the one remaining line is:

> **Correction, updated 2026-09-12.** "The eBay variables are set" originally meant only
> `EBAY_VERIFICATION_TOKEN` and `EBAY_ACCOUNT_DELETION_ENDPOINT` — the account-deletion
> pair. Batch 28's new health field surfaced that the Browse keyset was absent. The keyset
> was subsequently added and Batch 24's deployment now reports **`ebay: configured`**.
> It is still undeclared drift: see item **1b** before the next `config apply`.

```
~ Update api deploy.restartPolicyType   (null → "ON_FAILURE")
```

**That is pre-existing drift and it is worth applying.** `.railway/railway.ts` has declared
`ON_FAILURE` with three retries since Batch 2, and the live `api` service has **no restart
policy at all** — so a crashed container has never been restarting itself, and the repo has
said otherwise for the whole life of the project. It became visible only because 2026-09-10
was the first `config plan` run since the file was written. Nothing depends on it, so it is
not blocking; it is one command away whenever you next run `apply`.

`apply` is a hosting change and therefore yours, not an agent's.

- [x] **Wire the overnight schedule.** **Applied 2026-09-10** — `cron-scrape` exists and
      is scheduled `0 3 * * *`. **§5.5 is not met until it actually fires**, which is the
      first 03:00 UTC after that; `scrape_runs` currently holds one row and its trigger is
      `manual`. Check for a row with `trigger=cron` the morning after. Phase 5.5 wants *"first overnight run completes"*.

      > **Checked 2026-09-11 at 22:26 UTC — it did not fire.** `scrape_runs` still holds
      > exactly one row, `trigger=manual`, from 2026-09-10, and `price_checks` still holds
      > 14 rows across two hand-run days. The first scheduled fire was 03:00 UTC that
      > morning, **over 19 hours earlier**. So the cron is applied but not running, and
      > §5.5 is failing rather than pending. Worth a look at the `cron-scrape` service's
      > logs in Railway — a crashed container would not have been restarting itself either,
      > since the live `api` service still has **no restart policy** (item 5 below).
      > **This also blocks Batch 21**, whose criterion needs seven days of *scheduled*
      > scrapes and cannot be met with back-dated rows.
      >
      > **Root cause found 2026-09-13.** `railway status` shows both `cron-scrape` and
      > `cron-reminders` as **`Crashed`** — they aren't silently skipping, they're crashing
      > at container start on every scheduled fire. Both logs show the identical error:
      > `config.py`'s fail-closed `Settings` validation refuses to boot without
      > `JWT_ACCESS_SECRET`/`JWT_REFRESH_SECRET`/`FRONTEND_ORIGIN`. `.railway/railway.ts`
      > gives the two cron services `DATABASE_URL` and the VAPID vars by reference from
      > `api`, but never those three — and both scripts import the whole app's `settings`,
      > which enforces every check even though a scrape/reminder job never touches auth.
      > ~~**Fix:** add `JWT_ACCESS_SECRET`, `JWT_REFRESH_SECRET` and `FRONTEND_ORIGIN` as
      > `preserve()`/by-reference vars on `cron-scrape` and `cron-reminders` in
      > `railway.ts`, then `config plan` and `config apply`.~~ **Superseded 2026-09-23 by a
      > code fix (`aeb87aa`, `DECISIONS.md` #204). Don't add these variables.** A job no
      > longer needs the web server's secrets, and handing session-signing keys to two
      > containers that never sign anything would be the worse fix. §5.5 and Batch 21's
      > 7-day window start with the first cron run on 24 Sep.

      A Railway cron is still a hosting change (`DECISIONS.md` #60), and an in-process
      scheduler would still be worse than nothing — it runs once per container, so scaling
      to two would silently double the scraping. The command is:

      ```
      python -m src.scripts.daily_scrape
      ```

      It scrapes, alerts, delivers and rolls up in one pass, and **exits non-zero if a
      retailer failed**, naming the shop and the reason — so a bad night shows up in
      Railway rather than looking like a good one. `scrape_runs` is empty today, which is
      the honest record that nothing has run it yet — check it the morning after, and
      `/retailers` renders the same thing with the criterion applied. Something around
      **03:00 UTC** is sensible. `POST /api/v1/scrapers/daily` still exists and still does
      the same work when you want to trigger it by hand from the app.
- [x] **And while you are in there, a second cron for reminders.** **Applied
      2026-09-10** — `cron-reminders`, scheduled `0 8 * * *`. This is *the whole
      scheduler* for sale seasons, upcoming releases and overdue loans — for the same #60
      reason, nothing runs it on a timer inside the process. The command is:

      ```
      python -m src.scripts.run_reminders
      ```

      Daily is right, **08:00 UTC** or so, and it is idempotent: every sender checks its
      `notified` flag before setting it and the outbox deduplicates, so a double fire sends
      nothing twice. If a day is missed, `--as-of YYYY-MM-DD` catches it up. Until this
      exists, every reminder in the app waits for someone to press a button.
- [x] **Receive a price-drop push on a real device. Done 2026-09-10** — §5.6 is met.
      The run wrote 6 checks and queued 2 alerts; *"Cross of Iron is £12.99"* was **sent and
      delivered** to Craig's iPhone. Mark's copy of the same alert was `suppressed` with
      reason `no_subscriptions`, which is the outbox doing exactly the right thing and is
      also the standing evidence that §6.2 is still open.

      ~~Phase 5.6's acceptance, and the last unmet part of Batch 20.~~ Everything behind it is deployed: push reports `configured`,
      the alert fires when a scrape finds a price at or below a want's `max_price`, and the
      service worker shows it. What is missing is a subscribed device.

      **The exact sequence, all of it in the app:**
      1. Settings → Notifications → name the device → **"Turn on for this device"**, then
         press **Test** on the row that appears. If no notification arrives, stop — nothing
         after this can work either.
      2. `/wanted` → **Cross of Iron** → **"Set a limit"** → `14` → Save. It is £12.99 at
         Zavvi and that check was never alerted, so the next run reads as a genuine drop.
      3. `/retailers` → **The nightly run** → **"Run it now"**. That scrapes, alerts and
         delivers in one pass.

      **"Set a limit" only exists as of 2026-09-10** (`DECISIONS.md` #123). Until then the
      maximum price could be set on the add form and nowhere else, so there was no way to
      put a limit on a want you already had — and the same change fixed "Stop looking"
      silently wiping the format, edition, limit and notes of whatever it toggled.

      **Doing step 1 on a second device also closes §6.2**, Batch 11's remaining criterion.

**5.5's criterion was corrected before the batch was built** (`DECISIONS.md` #112). As written
it expected rows ≈ wanted items × enabled retailers; the run proved that wrong — 6 rows from 35
pairs, with all 29 gaps correct, because no shop stocks every film.

### 1b. ~~Preserve the live eBay keyset in Railway~~ — **done 26 Sep**

> **Done.** Batch T7 declared both keys `preserve()` in `.railway/railway.ts`, and Craig's
> config apply on 26 Sep planned `0 to destroy` and kept them; production still reports
> `ebay: configured`, and the new `cron-ebay` job takes both from `api` by reference.

- [x] **Set `EBAY_CLIENT_ID` and `EBAY_CLIENT_SECRET` in the Railway `api` service.**
      Done by 2026-09-12; Batch 24's production readiness check reports
      **`ebay: configured`**.
- [x] **Add `preserve()` declarations for both variables before the next
      `.railway/railway.ts` config apply.** Declared in Batch T7; applied 26 Sep.

**The runtime blocker is cleared.** Production served Batch 24's exact merge SHA with
`db: ok` and `ebay: configured`; the eBay-backed Batch 28 and Batch 24 surfaces no longer
fail solely for missing credentials. The remaining checkbox is durability:
`.railway/railway.ts` declares neither secret, so they are undeclared drift the way
`ANTHROPIC_API_KEY` and `TMDB_READ_TOKEN` once were (#124). Add
`EBAY_CLIENT_ID: preserve()` and `EBAY_CLIENT_SECRET: preserve()` alongside
`EBAY_VERIFICATION_TOKEN`, or the next `config apply` plans to remove them.

*Why it is yours:* a Railway variable is a hosting change, which `AGENTS.md` keeps explicit.

*Why it was found at all:* Batch 28 added `ebay` to `/health/ready` for the reason the TMDB
outage taught — a value living only in a hosting variable has nothing testing it. It caught
one on its first deploy.

**This no longer blocks Phase 4.1's acceptance below.** The live call can be run now; the
unchecked preservation step matters before the next config apply, not before testing.

### 1c. Run Phase 4.1's acceptance — one live eBay query *(new — Batch 28, 2026-09-12)*

- [x] ~~**Ask the app what a disc is worth and check the number is sensible.** *(9 Dec: this
      never needed the assistant, which has no price lookup; the 5 Dec phone steps were wrong to
      send it there. You own Blade Runner 2049 only on 4K, so use a Blu-ray you own, such as Heat
      (stored value £7.38 from 11 listings, 1 Dec). No live check reached the server between 6
      and 9 Dec, so **What is it worth?** still needs one press.)*~~ **Done 11 Dec, 09:15 UTC:**
      Heat (1995), your Blu-ray on the 4th shelf. eBay answered "Heat Blu-ray" with 200 listings
      and the match filter kept 19, in 6 groups, as the nightly run kept 17 of 200 on 1 Dec
      (stored value £7.38, from 11 used listings, £5.50–£26.49). So the filter still filters, and
      the price came from a sample in the tens. The figure itself is not logged; you reported the
      check done. On Heat rather than Blade Runner 2049, which you own only on 4K.

Phase 4.1's acceptance in full: *"Querying 'Blade Runner 2049 Blu-ray' returns a reasonable
UK median price"*. `docs/phase-batches.md` says plainly this is *"not something an
unattended agent signs off"* — eBay's sandbox has an empty GB catalogue, so only a live
production call can prove it, and `docs/agent-commands/group-start.md` puts live
third-party runs in your hands.

**How:** open any film you own on Blu-ray → **Owned copies** → **Value and resale** →
**What is it worth?**. Blade Runner 2049 is the query the criterion names.

**What "reasonable" means here, so you are not judging blind.** Measured on 2026-09-11
against two captured 200-listing payloads: the **naive** median over everything that query
returns is **£24.74**; the matched plain-Blu-ray median is **£9.99 from 29 listings**. The
panel shows the sample size and the range beside the price, and lists the other segments —
the 4K collector steelbooks sit around £150 and are *meant* to. A headline near £8–£14 with
a sample in the tens is the expected answer. One far above that means the match filter has
stopped filtering, which is a defect to report, not data.

Everything shown is **current asking prices**, never sold prices — sold comps are
unobtainable (`DECISIONS.md` #16, #126).

### 1d. Run Batch 24's two physical barcode checks *(new — Batch 24, 2026-09-12)*

- [x] ~~**On a phone, scan a real Blu-ray barcode and confirm all four observations below.**~~
      **Passed on your iPhone 7 Dec, confirmed 9 Dec:** Spider-Man: Across the Spider-Verse on
      Blu-ray (EAN 5050630604036) showed its digits in under two seconds by your eye and proposed
      the right film, waiting for **This is the disc**; a food packet's EAN-8 (42014706,
      checksum-valid) found no film, offered **Search by title** and kept the digits. Both lookups
      are in the API's log, at 12:28 and 12:31 UTC. The Home Screen app, so Safari's engine; the
      phone's model was not recorded. You found the Add a disc screen clunky, to fix later.

This is the part a fixture cannot sign off. Phase 3.3 requires *"a valid EAN in < 2
seconds"* from a real mobile camera; Phase 3.4 requires a common Blu-ray to return the
correct movie and an unknown UPC to prompt manual search. Batch 24 is now in production and
readiness reports `ebay: configured`, so both observations can be run without another
deployment or credential step. Shipment was explicitly authorised with these checks
deferred; they remain open acceptance, not waived criteria (`DECISIONS.md` #149).

1. Open **Add disc → Scan barcode** on the phone and press **Open camera**.
2. Point it at a common Blu-ray. Time from the bars entering the frame to the digits being
   displayed: it must be under two seconds, and the displayed EAN/UPC must match the case.
3. Check that the proposed film is correct and that it still waits on **This is the disc**
   rather than adding automatically. A wrong film is a Batch 24 defect, not something to
   confirm for the sake of the test.
4. Enter a checksum-valid product code for which no disc match exists. The result must say
   no film matched and offer **Search by title** while retaining the scanned digits.

The implementation and fixture decoder are green; only these physical/live observations
remain. Record the barcode, phone/browser and measured time in `STATUS.md` when done.

### 1e. Check the sale pages, then save them — §5.9's acceptance *(two taps since Batch 22b, 30 Sep)*

- [ ] **On /retailers: tap Check sale pages, read the three numbers, then tap Save deals.** *24 Dec: re-opened
      (wave 3, MK61-01, #451): every deal stores its picture, but the Deals card never draws it, so 264 of
      287 cards show a blank poster. Tick again when your phone shows the pictures, after AS3.* *25 Dec, 07:59: AS3 is live (#455): each card without a film poster now draws the shop's picture, and titles wrap to two lines (seen on the harness at 390 × 844, light and dark). Open Deals on your phone; tick this when the pictures show.* *22 Dec: live holds
      6 shop deals, all Zavvi; the owner asked for a batch draft for a fuller check (more pages per shop,
      more shops) before this is run.*
      *22 Dec, later: drafted as Group AP (#438), waiting for your go. Today's check would keep 1 deal:
      101 Films' sale is missed and Arrow's sale address answers 404. Run this after AP1 ships.*
      *23 Dec: AP1 is live (#440). First say go to saving the new shop settings (the app's own
      `apply-built-ins`, in the live container): a rehearsal from production with them held in memory
      read 247 deals from 3 shops, 14 already owned, nothing saved. Then this tap, or the nightly job,
      meets the criterion.*
      *23 Dec, 09:28: settings saved at your word (#441): Arrow, 101 Films and Second Sight, nothing
      else changed. Only this tap (or tonight's job) is left.*
      *23 Dec, 09:58: run at your word (#442): 246 deals from 3 shops, 15 owned skipped. Counts and
      owned-skip met; posters met for Arrow and Second Sight, not 101 Films (0 of 140, a reader fix).
      Left open until that fix lands.*
      *23 Dec, 13:10: done (#443). After the fix, a re-run at your word saved 256 deals from 3 shops,
      16 owned skipped, every deal with its own picture. Tonight's job repeats it each night.*

Phase 5.9's acceptance in full: *"Deals scraper run against live retailer pages populates
the `deals` table with ≥ 20 rows from ≥ 3 retailers; UI renders them with posters; 'skip
already-owned' verified against the real `collection_items` table."* A live run against
somebody else's website is yours, not an agent's.

**The two taps, from your phone:**

1. **Check sale pages**, at the top of /retailers. It asks each enabled shop for its sale
   page and **saves nothing**. Read the three numbers (*deals to save*, *shops with deals*,
   *already owned, skipped*) and each shop's line: what it found and kept, or why it kept
   nothing.
2. **Save deals** appears once the check is back. Tap it and confirm: it asks the shops again
   and saves what passes. /deals then shows them, with posters where the film is catalogued.

**What to expect.** From the pages as captured on 28–30 Sep, against your real collection:
**about 5 deals from 2 shops, 7 skipped as already owned.** Zavvi's "2 for £30 4K" listing
gives Ambulance, The Forever Purge, Us and Black Widow in 4K (you own the other seven); Second
Sight gives Dog Soldiers 4K. The live pages will have moved since. Arrow and Powerhouse keep
nothing by design: their offers are bundles, which the feed cannot hold (#224). 101 Films
keeps whatever it has on sale, which was nothing on 13 Sep.

**§5.9 will not be met by this run, and that is known.** ≥ 20 rows needs more than the first
page of each shop's sale, and ≥ 3 retailers needs 101 Films to have a sale on. Two calls are
yours: whether 2 shops can count, and whether the check should read more than one page per
shop (Zavvi's listing runs to seven, Second Sight's to five).

**If a line says "The page answered 429"**, that shop is refusing requests for now: on 30 Sep
the 03:00 UTC shop check got `429` from Second Sight, 101 Films and Powerhouse. Try later.

> **History.** Batch 22 shipped the endpoint on 12 Sep with guessed sale-page addresses. The
> 13 Sep dry run found Zavvi's address 404ing, Second Sight's selector reading the card's
> own price twice, Arrow and Powerhouse selling only bundles, and 101 Films with nothing on
> sale. Batch 22b (30 Sep) fixed Zavvi and Second Sight against captured pages, fixed three
> faults in the pipeline, and added the two buttons (`DECISIONS.md` #224–#226).

### 1f. ~~Two Letterboxd usernames, and two public diaries~~ — **done 2026-09-14**

- [x] **Craig `CraigR973`, Mark `markr973`. Both diaries are already public** — each feed
      returns HTTP 200 with 50 diary entries, checked 2026-09-14. **S5 is unblocked**; no
      subscription, credential or setting change is needed to start.

**What the feeds actually carry**, measured rather than assumed. Every entry has
`<letterboxd:watchedDate>` (a plain `YYYY-MM-DD`, exactly what `watch_log.watched_at` wants),
`<letterboxd:rewatch>`, `<letterboxd:filmTitle>`, `<letterboxd:filmYear>`, `<letterboxd:memberLike>`
and — the important one — **`<tmdb:movieId>` on 100 out of 100 entries**. The `<guid>` is a
stable `letterboxd-watch-<id>`, which is the idempotency key: re-running the sync cannot
duplicate a row.

Craig rates everything (50/50 entries carry `memberRating`); **Mark rates nothing** (0/50), so
his `watch_log` rows land with a null rating and that is correct, not a bug.

**The 50-entry cap is the thing to design around.** Craig's feed reaches back to 2026-01-26,
Mark's only to 2026-07-20 — Mark watches far more, so the cap bites after about eight weeks.
**A sync that runs less often than roughly monthly will silently lose his entries.** That is
the argument for item 1g, and for not leaving the first sync manual for long.

### 1g. ~~Letterboxd Pro, if Craig wants the backfill~~ — **not needed, closed 2026-09-15**

- [x] **Nothing to buy.** Both diaries were retrieved in full from the **public** diary pages
      on 2026-09-15 — Craig 1,173 entries back to December 2013, Mark 1,149 back to November
      2022, **2,322 in total**. `DECISIONS.md` #160.

The 403 that made this look impossible was **curl's TLS fingerprint, not a policy block**: the
pages are public and load normally in a real browser, with no sign-in and no challenge shown.
The files are on disk at `.letterboxd-export/` (gitignored — personal data, never committed).

**~£70 saved** across the two accounts. If a fuller export is ever wanted — watchlist, lists,
reviews — Pro remains the route, but nothing in the plan needs it.

**Nothing further is blocked on Craig for watch history.** S8 imports the CSVs that already
exist; S5 keeps them current from the RSS feed. Neither ships a scraper (`#161`).

### 1h. Two phone checks Batch S2 could not make *(new — Batch S2, 2026-09-15)*

**Neither blocks anything.** S2 shipped; these confirm that the fixes do on an iPhone what
they demonstrably do in a browser at phone width. `DECISIONS.md` #163 — an agent can measure
the *cause* and not the *behaviour*, and a green gate was not allowed to stand in for either.

- [x] ~~**Does the phone still zoom?**~~ **Passed on your iPhone 7 Dec:** a text box and a
      double-tap no longer zoom, and pinch still does. Three separate gestures, and two of them should have
      changed:
      1. **Tap a text box** — on the sign-in screen, or any field on Add a disc. It should
         **no longer zoom in**. The cause was form controls at 14px, under iOS Safari's 16px
         threshold; every control now measures **16px** at 375px wide.
      2. **Double-tap the page** — anywhere that is not a button. It should **no longer
         zoom**. `touch-action: manipulation` is now on `html` and `body`, where it was
         previously on buttons alone.
      3. **Pinch** — this **should still work**, and if it does not, that is the bug. It was
         deliberately left alone so small print can still be enlarged; a test guards the
         one-line shortcut that would have suppressed all three at once.

- [x] ~~**Does a Letterboxd link open the Letterboxd app?**~~ **Passed on your iPhone 7 Dec.** Open any film's page and tap
      **Letterboxd**. With the app installed, iOS claims `letterboxd.com` links via universal
      links — nothing in this codebase controls that, which is why it needs a device.

      **Before S2 this check was meaningless**: every link went to a *search* page, for every
      film, because `letterboxd_slug` is null on all 1,854 rows. Links now go to the film's
      own page via `letterboxd.com/imdb/<id>`.

      **Expect about 59% to work this way.** 1,091 of 1,854 films carry an IMDb id; the rest
      are rows the April import never identified and still land on a search page. **A film
      that searches is not a failure of this fix** — it is a film waiting to be identified,
      which is what S8's import is for.

### 1i. ~~Run the watch-history import~~ — **done: step 1 on 2026-09-15, step 2 on 2026-09-17**

- [x] **Step 1 ran on 2026-09-15 at Craig's instruction. 1,555 watches are in.**
      Craig 593, Mark 962 — exactly what the dry runs predicted. `watch_log` went from
      **0 rows to 1,555**, covering **1,101 distinct films**, and the four features that
      were inert are live: On this day, Worth a rewatch, Most watched, and the "has he
      seen it?" S7 needs. Re-running wrote **0** and reported all 593 already imported,
      which is the idempotency criterion proved against production rather than fixtures.
- [x] **Step 2 — both diaries ran 2026-09-17 at Craig's instruction. 395 films
      identified, 1 left.** Craig's 180 of 181, Mark's **215 of 215 with no failures**.
      Until Batch 40 shipped that day the command was a **no-op** (`DECISIONS.md` #197).
      Unidentified films holding watch history: **396 → 1**; the watches behind them
      **582 → 1**; unidentified films overall 753 → 358.

      Verified against a snapshot of all 1,854 `movies` rows taken before the first run:
      **0 rows deleted, 0 added, 0 orphaned watches, 0 rows that lost a `tmdb_id`.** No
      merge was needed in either run. **155 titles were tidied** — `Ben Hur` → `Ben-Hur`
      (1959), `Postman Always rings twice, The` → `The Postman Always Rings Twice` (1946)
      — which is exactly the messy-title problem that would have split history from discs.
      Discs stayed at 1,857 and watches at 1,555.

      **The one holdout is `The Pacific (2010)`.** It is a TV miniseries, so TMDB's film
      search has no confident match and there is no correct film id to give it by hand
      either. It holds **1 watch row**. Batch 39's guard therefore still refuses
      `--replace-items`, and the refresh needs **`--accept-split`** for this single film.
      The consequence is bounded to that one watch.

**What landed**, measured after the import:

| | Craig | Mark |
|---|---|---|
| Watches written | **593** | **962** |
| Distinct films seen | 477 | 869 |
| Rewatches | 112 | 85 |
| Rated | 247 | 147 |
| Range | 2013-12-24 → 2026-09-05 | 2022-11-02 → 2026-09-14 |

**245 films both of them have seen** — that is what S7's "has he seen it" reads. Most
watched opens on *Jaws* and *The Muppet Christmas Carol* at 7 apiece. On this day already
has something: they both watched *Touch of Evil* on 15 September 2023.

**The 28 ambiguities were skipped, not guessed**, and are written out to
`.letterboxd-export/craig-ambiguous.csv` and `mark-ambiguous.csv` (gitignored). They
mostly resolve themselves once step 2 gives those rows real years — a re-run then picks
them up.

---

*The original instructions, kept for the record:*

**S8 shipped the importer and ran both dry runs against production.** They wrote nothing.
Measured 2026-09-15 against live Neon:

| | Craig | Mark | Both |
|---|---|---|---|
| Entries read | 1,173 | 1,149 | 2,322 |
| Watches a real run would write | **593** | **962** | **1,555** |
| Films it could identify | 223 | 363 | **397 distinct** |
| Ambiguous — need you to choose | 13 | 15 | **28** |
| Not in the collection | 567 | 172 | 739 |

**Step 1 — write the watches.** Additive and reversible: the rows soft-delete, and
nothing that already exists changes. **Done 2026-09-15.**

> **⚠️ The `set -a` form these instructions originally gave does not work, and the
> correction matters.** `DATABASE_URL` in `apps/api/.env.local` is **unquoted and contains
> an `&`** (`…?sslmode=require&channel_binding=require`). Sourcing the file splits the line
> at the `&`, so `DATABASE_URL` silently becomes a truncated string, the connection falls
> back to `localhost:5432`, and the script fails with *"Connect call failed ('::1', 5432)"*
> — which reads like a Neon outage rather than a shell quoting bug.
>
> **Two ways round it.** Quote the value in `.env.local` (`DATABASE_URL="postgres…"`), after
> which `set -a` works as written. Or export it explicitly, which is what the commands
> below do — the `$(…)` keeps the `&` inside one shell word.

```bash
cd /Users/craigrobinson/mcu_app && DATABASE_URL="$(grep '^DATABASE_URL=' apps/api/.env.local | cut -d= -f2-)" JWT_ACCESS_SECRET="$(grep '^JWT_ACCESS_SECRET=' apps/api/.env.local | cut -d= -f2-)" JWT_REFRESH_SECRET="$(grep '^JWT_REFRESH_SECRET=' apps/api/.env.local | cut -d= -f2-)" PYTHONPATH=apps/api apps/api/.venv/bin/python3.12 -m src.scripts.import_watch_history --csv .letterboxd-export/craig-diary.csv --user Craig --write
```

- [x] ~~**Step 2 — identify the films. NOT RUN.**~~ **Superseded: the 12 Nov backfill (#369) wrote both diaries.** Add `--identify` to the commands above,
      and run it for **both** diaries — Craig's covers 477 distinct films and Mark's 869,
      and the 396 that need identifying are spread across the two.

      > **⚠️ This command did nothing at all until 2026-09-17.** The already-imported check
      > sat above the match, so once step 1 wrote the 1,555 watches every entry
      > short-circuited before the matcher ran and the identification branch became
      > unreachable. It reported a clean run — *"already imported 593, films identified
      > 0"* — and that was the whole of it. **Batch 40 fixed it** (`DECISIONS.md` #197).
      > If you are reading a transcript from before that date claiming step 2 was run,
      > it identified nothing.

      **This one is different in kind** from step 1: it rewrites title, year, poster,
      runtime and cast on **~396 rows that already exist**, and where the collection holds
      both an unidentified row and an identified one for the same film it merges them and
      **deletes one**. That is why it is a separate flag (`DECISIONS.md` #175), and why
      step 1 running is not authorisation for it.

      **It makes roughly 800 live TMDB calls** — one search and one fetch per *film*, not
      per watch — so it takes a few minutes and can fail partway. It is safe to re-run:
      films already identified are no longer unidentified, so a second pass skips them.

      **It writes no watch rows.** Every entry is already imported, so the summary will
      say `films identified 396` and `WROTE 0 watches`. That is correct, not a failure.

      **Rehearse it first.** Drop `--write` and it reports how many films it would
      identify and their local titles, spending no TMDB calls:

      ```
      cd /Users/craigrobinson/mcu_app && DATABASE_URL="$(grep '^DATABASE_URL=' apps/api/.env.local | cut -d= -f2-)" TMDB_READ_TOKEN="$(grep '^TMDB_READ_TOKEN=' apps/api/.env.local | cut -d= -f2-)" PYTHONPATH=apps/api apps/api/.venv/bin/python3.12 -m src.scripts.import_watch_history --csv .letterboxd-export/craig-diary.csv --user Craig --identify
      ```

      Then the real runs, Craig's then Mark's:

      ```
      cd /Users/craigrobinson/mcu_app && DATABASE_URL="$(grep '^DATABASE_URL=' apps/api/.env.local | cut -d= -f2-)" TMDB_READ_TOKEN="$(grep '^TMDB_READ_TOKEN=' apps/api/.env.local | cut -d= -f2-)" PYTHONPATH=apps/api apps/api/.venv/bin/python3.12 -m src.scripts.import_watch_history --csv .letterboxd-export/craig-diary.csv --user Craig --identify --write
      ```
      ```
      cd /Users/craigrobinson/mcu_app && DATABASE_URL="$(grep '^DATABASE_URL=' apps/api/.env.local | cut -d= -f2-)" TMDB_READ_TOKEN="$(grep '^TMDB_READ_TOKEN=' apps/api/.env.local | cut -d= -f2-)" PYTHONPATH=apps/api apps/api/.venv/bin/python3.12 -m src.scripts.import_watch_history --csv .letterboxd-export/mark-diary.csv --user Mark --identify --write
      ```

      **What it would fix beyond the metadata:** 754 films currently have no `tmdb_id`, and
      those rows are why 28 diary entries came back ambiguous (nothing distinguishes two
      `Dunkirk`s when neither has a year). Give them years and most of the 28 settle
      themselves on the next import.

**Re-running is safe.** Every row carries its Letterboxd viewing id, so a second run writes
zero — the script will say `already imported 1,173`. That is also what stops S5's RSS sync
re-importing anything this file already wrote.

**The 28 ambiguities are skipped, not guessed.** Both *Dunkirk*s, both *Titanic*s, both *Lion
King*s, all three *Mummy*s and so on — the collection genuinely holds more than one, and
nothing in a diary row says which. `--ambiguous-out ambiguous.csv` writes them to a file. They
resolve themselves once step 2 has given those rows real years, and a re-run then picks them
up.

*Note the shell line: `.env.local`'s connection string contains an unquoted `&`, so it must
be **exported explicitly**, as the commands above do. `set -a; source …` truncates it at the
`&` and the script then fails against `localhost` (`DECISIONS.md` #191).*

### 1j. Watch history — backfill and corrections done 12 Nov; the doubtful entries remain

**Done 12 Nov, at Craig's word ("Yes to 1–3", #369).** These followed the read-only proposal
`docs/reviews/watch-history-recovery-proposal-2026-11-12.md`, a hand-run backup (run
43299415327, drill passed) and an identical re-check. X5's commands wrote 488 of Craig's and
161 of Mark's dated diary entries: the 635 re-checked ones plus 14 that had become plain. They
added 421 films with no copies, all filled in from TMDB, and moved the 7 misattributed
watches. Read back through the read-only role: every approved entry is written once, on the
planned film; no doubtful entry was written; 0 duplicates.

**11 Dec (#406), at your word:** 9 of the doubtful entries (Craig 6, Mark 3) now matched one
catalogue film exactly and 4 corrections found their year's film; all 13 were written after
backup run 48850675624 and read back. The other 82 (Craig 72, Mark 10) become one-tap Needs you
questions with AI3.

**12 Dec, 10:59 GMT, at your word ("Go"):** the 82 are live in Needs you, after backup run
48965859614 (drill passed). Read back: Craig 72 (69 entries, 3 corrections), Mark 10 (9 and 1),
none answered yet.

**12 Dec, 12:30 GMT, at your word ("Go for 1–3", #407):** 79 settled by rule after backup run
48973685593 (drill passed): Craig 69 (66 entries, 3 corrections) and Mark 10 (9 and 1), each
answered as its person's tap answers it and audited to you. Your other 3 are film-or-series
lines, asked again with the series first.

- [x] ~~**Still Craig's: 87 doubtful diary entries (Craig 75, Mark 12) and 8 doubtful
      corrections.**~~ **Handed over 11–12 Dec (#406):** 13 written, the other 82 asked in each
      person's Needs you (Group AI, at the top). The rest of this item is the 12 Nov picture. Decision 4 of the proposal is a later pass. Its list is tiered in the
      private `.letterboxd-export/recovery-2026-11-12/doubtful-review.csv` on the Mac. Of the
      87, 48 are likely (TMDB offered one film from the diary's year; 21 of those need a TMDB
      look first), and 39 are real choices. Mark knows his own best. Nothing is lost by
      waiting: the diary files and the feeds overlap for both people.

**Read back 8 Nov:** Craig's stored username is `CraigR973`; his 8 Nov cron completed,
50 read / 50 already imported / 0 written / no error. Weekly runs also exist on 18 Oct,
25 Oct and 1 Nov. No extra manual sync is required to prove that cron works.

**Read back 12 Nov:** the username was saved 9 Nov at Craig's word (#354), and Mark's first
natural sync ran 10 Nov 08:04 UTC: 50 read, 42 written, 8 already imported, no error, so his
setup is done. The 8 Nov paragraph below is history.

Mark's username is **null** and he has **no sync record**. The known intended username
`markr973` is not evidence that it was saved. His setup remains an owner data checkpoint.
Do not write that row or trigger Sync now from this record-reconciliation authority.

The current X5 proposal must distinguish username setup, historical backfill and the seven
watch corrections. The saved non-doubtful plans have 638 absent viewing IDs today; revalidate
identity/duplicates and present exact counts before any apply. The RSS feed holds only
50 entries; current feed contents were not fetched and no missing span is guessed.

The old statements that both usernames were stored and that weekly cron was impossible
are superseded. Code already schedules weekly sync for people with stored usernames.

### 1k. ~~Run the guarded spreadsheet refresh~~ — **DONE 2026-09-18**

- [x] **Ran at Craig's instruction on 2026-09-18. 1,857 items to Trash, 1,880 imported, 34
      new films, and 0 of the 1,555 watch rows lost or repointed.** Verified against a full
      pre-run snapshot. The 10 Blu-ray.com spec rows are preserved on the Trash items (#195).
      7 watch rows sit on 4 disc-less films — *Misery* and *Project Hail Mary* were already
      disc-less, *Jack the Ripper* was removed from the sheet, and *Crime and Punishment* is
      a TMDB duplicate record. **It needed Batches 41 and 42 first**: the first rehearsal
      would have stranded 587 watch rows in silence (`DECISIONS.md` #198, #199).

*The original analysis is kept below, because the mechanism is worth keeping.*

#### How it was weighed *(historic)*

**Re-running the importer over the live database will not refresh anything.** That is the
finding, and it is the reason this item exists — `DECISIONS.md` #192 has the detail.

**What a re-import of a fresher sheet would actually do.** Items deduplicate on
`import_source_row`, which is **the spreadsheet line number**, and your 1,857 discs occupy
lines 2–1867 with exactly 9 gaps — the 9 blank rows gotcha 0 records. **Every non-blank
line is already claimed**, so every disc would be skipped no matter how much the row
changed. Meanwhile the *film* upsert runs independently of that check, so any title TMDB
can now match gets a **brand-new `movies` row with no discs on it**, while the old row
keeps the disc, the shelf location and the watch history.

Net effect: nothing refreshed, and a scattering of orphan film rows.

**Two things that changed on 2026-09-15 and constrain the options:**

- **397 unidentified films now carry 586 watch rows**, and they are exactly the
  messy-titled ones — `African Queen, The`, `39 Steps The (Robert Donat)`. They deduplicate
  on an **exact** title match, so a tidied title in the new sheet splits the disc from the
  history.
- **A wipe-and-reload is no longer free.** `watch_log.movie_id` is `RESTRICT`; those 397
  rows cannot be hard-deleted while watches point at them.

- [x] **Decided 2026-09-16: option 1 below — rebuild the discs, keep the films.**
      Re-measurement at Batch 39 start corrected one premise: `collection_items` holds
      **10 Blu-ray.com spec records**, not zero app-created data. Craig explicitly accepted
      losing those 10 specs from the active collection; the old rows retain them in Trash
      for 90 days, and the new items start without them (#195). Everything else measured
      zero, and **nothing references a `collection_items.id`** — `box_set_items`, `loans`
      and `item_photos` are all empty, and the audit log has zero rows targeting an item.
      So the identity that option 2 exists to preserve still protects nothing worth the
      risk of matching replacement discs by an unstable spreadsheet row.

      **The code half shipped as Batch 39 on 2026-09-16 (`b1db470`).** It added the guarded,
      atomic `--replace-items` mechanism and dry run, then stopped before the live run as
      required. The live run still needs the fresher spreadsheet and remains Craig's.

*The three options as they were weighed:*

      1. **✅ CHOSEN — rebuild the discs, keep the films.** Soft-delete the 1,857 items
         and re-import the fresh sheet; `movies` is never touched, so the watch history,
         the wanted list, the credits and the completion sets all survive. Reversible: the
         old items land in Trash for 90 days.

         > **⚠️ Identification (1i step 2) must run first.** 397 unidentified films carry
         > **586 watch rows**, and they are the messy-titled ones — `African Queen, The`,
         > `39 Steps The (Robert Donat)` — that exact-title dedup misses the moment the new
         > sheet tidies them. The new sheet creates a fresh identified row, the disc
         > attaches to it, and the watches stay behind on the old one. **Nothing errors.**
         > Give those rows a real `tmdb_id` first and the reload deduplicates on the id
         > instead.
         >
         > **Batch 39 enforces this rather than asking you to remember it** (#194):
         > `--replace-items` counts the unidentified films holding watch rows and **refuses
         > to run** while that count is non-zero, naming the number. `--accept-split`
         > overrides it, because some films have no confident TMDB match and stay
         > unidentified legitimately. The final write transaction locks the affected
         > tables and repeats the guard, so the constraint is code rather than prose.
      2. **Refresh in place.** Teach the importer to match the new sheet to existing items
         and update them. The most work, and it reopens a question `DECISIONS.md` #32
         settled the other way — content-keying collapsed "French Connection" and "French
         Connection 2" into one row. Its advantage is preserving item identity, which
         nothing currently uses. **Worth revisiting if refreshing the sheet turns out to be
         a repeated pattern rather than a one-off.**
      3. **Full wipe and reload.** Delete watches, wanted list, items and films, re-import,
         then re-run the diary import. **Loses the 11 hand-entered wanted-list rows
         permanently** and depends entirely on `.letterboxd-export/` surviving. Highest
         risk, and it would not fix the film rows anyway, since nothing back-fills
         identification.

**Deferring identification does not save duplicated work.** The collection importer
**cannot** back-fill a `tmdb_id` onto an existing row — it only ever inserts. Nothing will
identify those 754 rows except item 1i step 2, or the identify button on a film's page.

- [x] ~~**Back up `.letterboxd-export/` somewhere off this machine.**~~ **Not needed, the owner said 22 Dec.** Not into the repo — it
      is personal watch history and stays gitignored (#161). But paths 2 and 3 above lean on
      rebuilding the watch rows from those CSVs, and the retrieval that produced them was a
      deliberate one-off that nothing in the product repeats (#160, #193). Losing them does
      not lose the rows already in Neon; it removes the ability to rebuild them.

**Whichever path you pick, re-run the diary import afterwards.** 739 diary entries matched
nothing because those films are not catalogued; a fuller sheet picks some of them up, and
re-running writes zero for everything already imported.

### 2. Ask the assistant one question *(new — Batch 30, 2026-09-10)*

**12 Oct (wave 1 review):** a first question still works; any follow-up in the same chat fails
(every stored answer carries a field the API refuses), until X7.

- [x] ~~**13 Oct, after X7: ask one question, then a follow-up in the same chat** ("Do we own
      Heat on 4K?", then "Which shelf?"). Both should answer; about 1p. Then try "I watched
      Heat last night, log it, 4 stars": a Yes/No card should appear naming the film and the
      date. Tap No unless you did. If anything fails, the reply now says "Craig has been told"
      and the next morning's check names it.~~ **Passed on your iPhone 9 Dec, 18:29–18:30 UTC:**
      the first answer was no, Heat (1995) is on Blu-ray only, Front 4th; the follow-up answered
      Front 4th shelf; the log request showed a card for Heat (1995) on 8 Dec, which you declined,
      so nothing was written. Five calls, no error, $0.051 in all. **One miss:** the card carried
      no rating. The model left your 4 stars out of its call, though `log_watch` takes one, so a
      Yes would have logged the watch unrated. **Fixed 11 Dec (#405):** the model must now decide
      every field of a card; your ask at 09:11 UTC proved it (top of this file).

- [x] **Open Assistant in the sidebar and ask it anything. Done 2026-09-10** — §9.1 is
      met. Two calls to `claude-sonnet-5` are in `ai_usage_log` with input and output
      tokens and cost recorded ($0.004266 and $0.005282), and no error on either. That is
      Phase 9.1's whole acceptance: *"simple text prompt returns a response; tokens logged"*. The answer
      renders its own token count and cost underneath it, and the log row is written either
      way.

It is yours rather than an agent's for one reason: **it spends real money on your key**,
which lives only in Railway. `docs/phase-batches.md` says one call is enough and *"do not
loop"* — a test suite is a loop, so the suite stubs the transport. Production already
reports `ai: configured` on `/api/v1/health/ready`, so the key is genuinely there; what is
unproven is only that a real round trip works.

Your caps are on the same page and start at **50 messages and $2 a day** (owner,
2026-09-09). Both are editable, and a message cap of 0 turns the assistant off for you.

### 3. Say something to the assistant *(new — Batch 32, 2026-09-10)*

- [x] ~~**Tap the microphone in the chat, say a question, and check what appears in the box.**~~
      **Passed on your iPhone 9 Dec:** the words filled the box unsent, and the sent question read
      "Do we own heat in 4K". That is Phase 9.5's acceptance: *"tapping mic, speaking a query,
      sends correct transcription"*.

Dictation deliberately **fills the input rather than sending it** — the engine mishears, and
reading it back before pressing send is both the safety net and the only way "correct
transcription" is a thing anyone can confirm. Nothing is uploaded by the app; the browser's
own engine does the listening. It works in Chrome, Edge and Safari, and **not in Firefox**,
where the button is hidden rather than shown dead.

### 4. Run the Blu-ray.com spec fetch *(new — Batch 23, 2026-09-10)*

- [x] **Fetch specs for ten discs from ten exact Blu-ray.com release URLs.** **Done
      2026-09-10.** You accepted `#110`'s risk and asked for it to be run for you
      (`DECISIONS.md` #121). Phase 3.7's acceptance in full — *"scraper run against 10
      known **live** URLs persists correct specs to the matching `collection_items` rows;
      row counts verified — not just unit tests against fixture HTML"* — is met: **10 rows
      of 1,857, from 10 distinct release URLs**, no halt, and no currency symbol anywhere
      in a derived field.

      **The run found that the scraper did not work at all**, which is the reason the
      criterion insists on live URLs. The first pass fetched all ten pages and extracted
      **nothing**: the parser looked for `<strong>`-labelled rows and the site serves
      `<span class="subheading">` sections. `test_specs.py`'s fixture had been *invented to
      match the parser*, so eleven tests passed against markup the site has never served.
      Then the fix's own re-run stored **one** audio track for Blade Runner 2049 where the
      page lists six, because that page wraps its tracks in a `<span>` and Fight Club's does
      not. Both fixtures are captured pages now, and a test asserts they stay captured.
      `DECISIONS.md` #122.

      Nothing was lost while it was broken: `apply_specs` checks `is_empty` before touching
      a row, so a parser that stops matching the site writes nothing rather than blanking
      1,857 rows.

      *What you may want to look at:* the ten pages were matched by **title and format**,
      not by edition or region — `Kick-Ass` and `Up` came back Region A, the rest region
      free. Every row records `specs_source_url`, so a wrong edition is visible rather than
      silently merged, and `DELETE /api/v1/specs` removes the lot.

**Why an agent did not run it until you said so.** `DECISIONS.md` #110 is explicit that this
is a *risk acceptance*, not a permission: the site's Legal Notices prohibit automated reuse, and #108's
earlier claim that absence from `robots.txt` made it allowed was wrong. Accepting a stated
legal risk on your own behalf is yours to do; `docs/agent-commands/group-start.md` also puts
live third-party runs in your hands, which is how Batch 19's checkpoint worked.

**#110's bounds are enforced by the code, not left to whoever runs it.** A URL that is not
an exact release page is a 422 before anything leaves the building; requests go one at a
time, five seconds apart, with an honest user agent and no redirect following; a `403`,
`429` or `451` **halts the whole integration** and abandons the rest of the batch. That halt
is a database row and **nothing in the application can clear it** — resuming needs a
`DECISIONS.md` entry and a deliberate database change, which is what "requires a new owner
decision" has to mean.

**How to do it.** Gather ten release URLs from Blu-ray.com's browse pages (never its search
— those routes are refused), then `POST /api/v1/specs/fetch` with
`{"targets": [{"collectionItemId": ..., "sourceUrl": ...}, ...]}`. The response **lists
every URL fetched**, which the ledger asks for in the close-out. `GET /api/v1/specs/state`
shows the running count and whether anything halted it.

**And it is reversible.** `DELETE /api/v1/specs` removes every field derived from that site
— that is what `specs_source_url` and `specs_fetched_at_utc` on each row are for, and it
leaves any hand-typed spec alone.

### 5. ~~eBay production API application~~ — **done 2026-09-10, and the approval was never needed**

- [x] Applied 2026-09-09
- [x] Production keyset created, sandbox and production both verified 2026-09-10
- [x] Marketplace account deletion notifications **subscribed** — eBay's own validation
      challenge and test notification both answered from production
- [x] `EBAY_VERIFICATION_TOKEN` set in Railway

**This item is closed, and its premise was wrong.** Browse works on a self-service keyset at
the default 5,000 calls/day — verified live: `q="Blade Runner 2049 Blu-ray"`, `EBAY_GB`,
**HTTP 200, `total=308`**. The eBay Partner Network application filed on 2026-09-09 is moot;
the partner process governs the genuinely restricted Buy APIs, and plain
`item_summary/search` is not one of them. `DECISIONS.md` #126.

**Unblocked:** Group I — Batch 28 → Batch 29 — **and Batch 24**, whose UPC→title chain runs
through the same Browse search (`DECISIONS.md` #16). Neither is waiting on you any more.

**One thing this does not unblock.** Sold-comp data is still unobtainable and is now
*doubly* so: Marketplace Insights remains closed to new applicants, and eBay put sold
listings behind a login wall in late August 2026. #16's "current asking prices" labelling
requirement stands.

### 6. One design choice left

- [x] **Batch 25 — how big may a photo be? 300 KB — confirmed by owner 2026-09-10**
      (`DECISIONS.md` #120). *The reasoning below is kept because it explains why the
      number is a setting rather than a shape.*
      Storage is settled as **Neon** (owner, 2026-09-09) — photo bytes in Postgres. The
      spec's raw sizing, 5 photos × 5 MB × 1,857 items ≈ 46 GB, is not sensible in a
      database that measured **36 MB** on 2026-09-10.

      **Two in-repo docs disagreed about whether the number was confirmed**, and Batch 25
      had to pick one: this file said "proposed, not confirmed", while `STATUS.md`'s run
      plan and `docs/phase-batches.md` both listed *"~300 KB after server-side resize
      (owner, 2026-09-09)"* under "settled inputs, so no batch has to ask again". There is
      no `DECISIONS.md` entry either way. The batch shipped at **300 KB** — the number both
      docs name — and made the disagreement cheap instead of arguing it: the target is the
      `PHOTO_TARGET_KB` setting, so changing it is an environment variable and a re-upload,
      **not a migration**, and the database's own CHECK sits far above it so a larger value
      needs no schema change either. A phone's 4032×3024 photo currently stores at ~240 KB.

      Changing it later is still one variable — `PHOTO_TARGET_KB` — and a re-upload.
- [x] **Batch 35 — what provides realtime?** ~~The design says Supabase Realtime and there
      is no Supabase project any more.~~ **Settled and shipped.** `DECISIONS.md` #113 records
      this as an owner decision taken on 2026-09-09 — Postgres `LISTEN`/`NOTIFY` plus SSE, no
      new vendor and no new credential — and Batch 35 built it on 2026-09-10. *This item was
      already stale when it was read: #113 answered it the day before.*

Neither is a credential, so an agent *could* take them; both were recorded as owner choices
because they set a shape that is annoying to reverse once photos or sessions exist. **Both are
now resolved** — the realtime one by `DECISIONS.md` #113, and the photo one by making the
number a setting rather than a shape, which is what stops it being annoying to reverse.

---

## From the UI redesign — four judgement calls and one capture *(2026-09-10)*

**None of these block the batch queue.** The redesign merged and deployed without them;
they are here because each is a call an agent should not take alone. Detail and repro steps
are in `docs/ui-redesign/VERIFICATION.md` §3–§5; #15 is new here, not in that file.

### 11. ~~The floating assistant button covers a control on mobile~~ — **done 26 Sep (Batch U3, `e116ef2`)**

> **Done 26 Sep, as you picked:** no floating button anywhere. A robot icon sits in the top
> bar beside your initial on a phone (and between Commands and "Add a disc" on a desktop),
> on every page, the chat and a movie night included; the five bottom tabs stay five. At
> 375 px nothing on Settings, Price alerts, Identify films, the Archive or a film page sits
> under anything (#221). The rest of this item is the history.

> **26 Sep, before the pick:** a sixth tab below conflicted with your five (#201); the
> proposal was an assistant icon in the top bar instead.

Reproduced at 375px on `/settings/notifications`: the FAB — fixed, 48×48, `z-index: 20` —
overlaps the **"Upcoming releases" switch**, so taps on the switch's right portion open the
assistant instead. Any right-aligned control can fall under it at some scroll position, so
this is not one page's bug.

Three ways out, and choosing between them is information architecture, not styling:

- make the assistant a **sixth mobile tab** and drop the FAB;
- **hide the FAB** on routes with edge-aligned controls;
- **reserve a right gutter**, at the cost of ~64px on a 375px screen.

### 12. ~~Edition is still invisible while browsing~~ — **done 26 Sep (Batch U2, `52fcced`)**

> **Done 26 Sep.** Each copy now has an edition, set on the copy form; 83 were filled from
> Blu-ray.com pages that were certainly the copy, and the archive's grid, list and compact
> views and the film page show them (#220). The field that was labelled "Collector edition"
> is now "Sub-category", because it holds your spreadsheet's groupings ("Clint Eastwood",
> "Hitchcock"); you kept that label on 26 Sep. The rest of this item is the history.

Unchanged from the audit, and not a styling gap: the list contract has no edition field, and
fetching copies per film would be an **N+1 across 1,843 rows**. Making it visible means an
**additive list field** — an array of distinct edition labels — which is an API-contract
change and therefore its own batch.

### 13. ~~`/debug` remains production-reachable~~ — **done 26 Sep (Batch U3, `e116ef2`)**

> **Done 26 Sep, as you picked:** development builds only. A production build contains
> neither the route nor the page, and a test builds one to prove it; the same test now
> proves the `VITE_SKIP_AUTH` sign-in bypass is compiled out too, which nothing had proved
> before (#221). In development its button still throws its test error.

> **26 Sep, before the pick:** its one button throws an error to test error reporting; the
> proposal was development builds only.

Whether it should be development-only is a deployment decision.

### 14. ~~The before/after screenshots — nine before, three after~~ — **closed 28 Sep at your word**

> **Closed 28 Sep (#222).** Batch T3 replaced that navigation (#201), so the pair would have
> recorded a design that is gone. The rest of this item is the history.

**This is the redesign's one incomplete deliverable.** Every surface was verified and
measured live; what is missing is the saved image files. Two things stopped the capture, and
both were correct behaviour:

- driving a headless Chrome needs the session token moved out of the browser, which the
  **permission guardrail correctly refused** — and typing the PIN is not an agent's to do;
- **Chrome 152 headless aborts on this macOS build** (`_NSCGSTransaction dealloc`), so even
  the unauthenticated login page could not be captured.

The cheapest way to close it, whenever you want it: launch Chrome once with
`--remote-debugging-port=9222`, sign in yourself, and a short CDP script can then capture all
nine surfaces at both themes and both widths **without ever handling the PIN**.

**Update, 2026-09-10 — the mechanism is proven.** The brand integration re-reproduced the
headless abort, then captured **16 branded surfaces at 2×** over CDP against a Chrome
launched with `--remote-debugging-port` and its own scratch profile: login, onboarding, the
desktop sidebar, the mobile header and drawer, tablet and `/offline`, in both themes. No
credential was involved — the dev server's `VITE_SKIP_AUTH` renders the protected shell, and
the theme was seeded with `Page.addScriptToEvaluateOnNewDocument` before the app read it.

So the only thing between you and the redesign's missing files is **signing in yourself once
in that window** for the surfaces that need real catalogue data. `.claude/launch.json` also
gained a `web-dist` entry, which serves the built bundle rather than the dev server.

### 15. ~~The brand assets — 56 MB in git since 10 Sep, and a copyright call~~ — **done 26 Sep (Batch U3, `e116ef2`); the photographic images kept 28 Sep**

> **Done 26 Sep, your pick B:** the 25 third-party images (18 in `source-images/`, the six
> posters in `concepts/catalogue-frame-v2/sources/`, `poster-source-grid.png`) are no longer
> tracked, their folders and any JPEG under `docs/brand/` are ignored, and they are still on
> disk. History before U3 still holds them; removing them from it (C) stays yours to run. The
> shipped icons rebuild from a clean clone (#221).
>
> **Kept for now, your word on 28 Sep (#222):** 36 tracked images are *built from* those
> stills and posters, so pick B did not cover them: the personalised poster edition, the concept
> master it comes from, the photographic heroes and the photo-logo concepts (#221 lists
> them). **Four ship, and the live site serves them to anyone, signed in or not:**
> `hero-photo-five-v3.png` and `hero-photo-v3.png` (no page uses either) and
> `personalised-poster-icon-{512,1024}.png` (the onboarding welcome). They stay tracked and
> shipped until you say otherwise.

> **Corrected 26 Sep, evening: these files are already in git.** All 195 files under
> `docs/brand/` (56 MB) went into history on 10 Sep in `fb6ecbd` and are on GitHub; the
> repository was private then (public since 10 Nov, #382; corrected in AG9). That includes the third-party images: 18 photographs and film stills
> in `source-images/`, and film posters and stills in `logo-system/concepts/*/sources/` and
> `concepts/catalogue-frame-v2/poster-source-grid.png`. The generator's edits are committed
> too. So the three ways out below no longer apply. The choice is now: **(A)** leave it;
> **(B)** stop tracking the third-party images from the next commit and ignore their folders,
> which leaves them in history and on disk; or **(C)** B, and also rewrite history to remove
> them, a force push to every branch that only you can run. **Proposed: B**, because the
> repository was private then (public since 10 Nov, #382; corrected in AG9) and a rewrite touches every branch and clone.
>
> **26 Sep: then part of Group U's batch U3, waiting for your pick.** (The earlier proposal,
> option 1 below, assumed the files were untracked.)

`docs/brand/` holds **189 files, 56 MB** and is **not in git**. The committed
`VERIFICATION.md` §5 calls the `logo-system/stack-family/` set "approved" and the UI reserves
four `data-logo-slot` placeholders for it — so the repo currently **references a path it does
not contain**, which is exactly the handoff break the cross-tool rule exists to prevent.

It was left untracked deliberately. Three things make it yours:

- **56 MB of binaries in permanent history** is not cheaply reversible;
- `source-images/` holds **third-party film stills and publicity photographs** — Jaws,
  Double Indemnity, *An American Werewolf in London*, portraits of Hitchcock, Bogart,
  Stanwyck and others — gathered as art-direction reference, not cleared for redistribution;
- the useful subset is small: `stack-family/` is **13 MB**, and the shipped app would need
  only a handful of SVGs and PNGs from it.

The obvious middle path, if you want it: commit the **SVGs plus the icon sizes the app
actually uses** into `apps/web/public/`, keep `stack-family/` as the tracked reference, and
add `docs/brand/source-images/` to `.gitignore`.

**Update, 2026-09-10 — half of that middle path is done, and the half left is yours.** The
brand integration committed the shipped subset: `apps/web/public/brand/`, **18 files,
744 kB**, no film stills, no photographic editions. `scripts/brand-sync.mjs` and
`docs/brand-integration.md` record which asset serves which surface and how to regenerate
the pair, so the repo no longer references a path it does not contain.

What is still yours is **whether `docs/brand/logo-system/` itself goes into history**. It
matters more now than it did, because the app *ships* assets whose generator is not in the
repository — this session extended `build_stack_identity.cjs` (384 px icon, notification
badge, share card, one-colour micro-mark masters) and those edits live only in your working
tree. Three ways out, in ascending cost:

1. **Track the generator and the vector masters only** — `build_stack_identity.cjs` plus
   `stack-family/*.svg`, about 60 kB of text. The raster exports stay derived. This makes the
   pipeline reproducible for anyone who also has the two concept masters.
2. **Track `stack-family/` entirely** (6.5 MB) and `.gitignore` `source-images/`. The
   `concepts/` masters the builder reads are still outside, so a fresh clone rebuilds the
   vectors but not the concept-art rasters.
3. **Leave it as it is.** The app is fine; the design system lives on your machine only.

The copyright question narrows to `source-images/` and `concepts/`, not to `stack-family/`,
whose shipped members are all drawn artwork.

---
## Coming with Group T — only once Craig approves it *(new 2026-09-23)*

None of these is needed yet. Each gates one batch of Group T (`docs/phase-batches.md`).

### 16. ~~Check the sign-in fix on your phone~~ — **verified 25 Sep**

> **Seen in the database:** Craig's session renewed silently at 14:19 UTC on 24 Sep, a new
> refresh token created in the same instant its predecessor was revoked. Mark has not opened
> the app since 21 Sep, so his renewal is still to be seen.

`aa112bd` is live. Your current session was issued at 18:46 UTC on 22 Sep, so the first time
you open the app after 18:46 UTC on 23 Sep it should renew silently instead of asking for
your PIN. If it asks, say so: the fix has a hole. Mark's next open works the same way,
unless his session was already cleared before the fix.

### 16b. Send a movie night to Mark, on both phones — T4's last criterion

**12 Oct: done in effect.** Mark turned notifications on during a movie night on 11 Oct, and his
first push ever (a match) arrived at 17:45 UTC; this morning's reminders reached both phones.
Close it when you like. X3 stops a dropped phone going unnoticed again.

**8 Nov reconciliation:** the old September revocation/re-enable instruction is
superseded by the recorded October receipt above. Do not treat it as a current device
failure or repeat an accepted push test without fresh evidence. The remaining separate
Safari observation is below; no fabricated movie night/push is requested by this audit.

**Added 19 Oct (Batch 38):** while both phones have the night open, watch whether "It's a match"
appears on the phone that did **not** tap second, without touching it. The end-to-end suite saw
that live update on Chromium and Firefox but not under Playwright's WebKit, so only an iPhone can
say whether Safari shows it (the push and the stored match work either way, `DECISIONS.md` #285).

### 17. ~~A Brave Search API account and key — for T7, the Blu-ray.com backfill~~ — **done 26 Sep**

> **Done 26 Sep.** The key was on Railway's `api` already (the earlier note here was wrong),
> and Craig ran `config apply` at about 10:25 UTC, which created `cron-specs` (02:00 UTC
> nightly) and `cron-ebay` (item 23). The first nightly batch is on 27 Sep.

> **Updated 24 Sep: the key is in `.env.local` and three batches have run from a Mac.**
> **Still to do:** step 3 below (the key is **not** in Railway's `api` service yet), then
> the `config plan` and `config apply` at the end, which start the nightly batches.

This is `DECISIONS.md` #202, and **Craig confirmed the plan on 24 Sep**. T7 waits for this.

**Cost, checked on Brave's pricing page on 24 Sep:** the Search plan is $5 per 1,000 searches
and includes $5 of free credit every month, so about 1,000 searches a month are free. One
search per disc for about 1,250 discs comes to roughly £0–2. Brave asks for a card, which it
says is not charged within the free credit.

1. Sign up for the Brave Search API and choose the **Search** plan.
2. Create an API key in its dashboard. If it offers a spending limit, set one.
3. In Railway, add `BRAVE_SEARCH_API_KEY` to the **`api`** service's variables. The nightly
   jobs take their secrets from `api` by reference, as they already do for the push keys.
4. Add the same `BRAVE_SEARCH_API_KEY=…` line to `apps/api/.env.local` on your Mac, so the
   agent can run and check T7's first batch from here, as with eBay.
5. Tell the agent the key is in.

**Then the agent runs the first batch where it can be watched**: it merges T7, runs one
batch from here, and checks the searches, the matches and the pages fetched before anything
runs unattended.

**Only after that, one hosting step starts the nightly batches.** T7 declares a new job,
`cron-specs`, in `.railway/railway.ts`: it runs `python -m src.scripts.spec_backfill` at
02:00 UTC and takes the Brave key from `api` by reference. The same change declares
`BRAVE_SEARCH_API_KEY`, `EBAY_CLIENT_ID` and `EBAY_CLIENT_SECRET` as preserved, so this
apply also closes item 1b. **The key must be in step 3 first**, then run:

```
PATH="$HOME/.nvm/versions/node/v22.23.2/bin:$PATH" "$HOME/.nvm/versions/node/v20.20.2/bin/railway" config plan
```
```
PATH="$HOME/.nvm/versions/node/v22.23.2/bin:$PATH" "$HOME/.nvm/versions/node/v20.20.2/bin/railway" config apply
```

`plan` is read-only. Before applying, check its `Plan:` line: it should add one service and
destroy nothing. If anything is to be destroyed, stop (#124).

### 20. Work through the Disc specs queue — T7

> **24 Dec (wave 3): 160 on the page, not 165** (7 waiting rows are for removed copies; 2 pages came back).
> **23 Dec: 34 of the 199 waiting discs settled by rule at your word (#437, #439); 165 stay yours.**
> 33 took the matcher's page and are fetched and year-checked by the nightly batch; a wrong film
> comes back to you. Rosemary's Baby (a French import) was skipped.

> **Updated 28 Sep: 385 discs wait for you; 530 have specs, 335 are not searched yet.** The
> first two scheduled batches ran on 27 and 28 Sep. **The nightly search is paused by Brave:**
> its free monthly credit, about 1,000 searches, ran out on 28 Sep, and it answers "payment
> required" until the credit renews (probably 1 Oct). Nothing is charged, and the batches carry
> on by themselves when it renews. To finish sooner, raise Brave's spending limit in its
> dashboard: the 335 left would cost about $1.70 (£1.30). Your call; nothing waits on it.

> **Updated 26 Sep, after U1's batch: 323 discs wait for you** (257 that morning, 197 on
> 25 Sep, 136 on 24 Sep). Each batch searches about 145 discs nobody has searched before, and
> about 40% of them wait. Since T10 (#217), a disc whose film you identify after its search is
> searched again once, under the corrected title, when the words differ. Since U1 (#219), a
> page Blu-ray.com has renamed is followed to its new address; one it sends anywhere else
> comes straight back to you, with where it pointed.

**Best order: Identify films first (item 21), then this queue.** 61 of the 197 are discs of
films still waiting on You → Identify films. Once you identify a film, the next batch's
second look re-decides its discs with the film's year, so some settle without you. 7 are TV
series T9 set aside (Game of Thrones Season 1, Blue Planet II): skip them, or pick their
pages by hand.

The queue is on You → Disc specs. A disc waits when the search found several UK editions, no
UK page matched, the film has no year, it sits in a box set, or its page was for a remake.
Each takes one tap: **Use this page**, paste a Blu-ray.com link, or **Skip this disc**. The
next batch fetches what you choose. About 540 will wait by the end of the backfill.

Two of them look like the app matched the wrong film, not the wrong page: **Band of Brothers**
is recorded as 2019 and **Bad Neighbours** as 2026. Fix the film on its page first (Identify),
then pick the page.

### 18. ~~eBay sign-in settings and an encryption key~~ — **done 3 Oct**, for T8b, Connect eBay

> **Done 3 Oct.** Craig added the sign-in page in eBay's developer portal and both variables
> on `api`, then deployed. They were checked by name and shape only, with no value printed:
> `EBAY_RUNAME` is a 40-character name, not a URL, and `EBAY_TOKEN_KEY` decodes to 32 bytes.
> Production stayed healthy on `fa18bfd`, with `db: ok` and `ebay: configured`. The
> config-apply warning below held until T8b shipped, **on 4 Oct (`2995b26`)**.

> **26 Sep: T8 is split (`DECISIONS.md` #216).** Only T8b, "Connect eBay" for Mark's
> watch and selling lists, waits for this. **30 Sep: the values below are fixed** (#227), so
> this can be done before T8b is built; T8b uses exactly these.

- [x] **In eBay's developer portal, add the sign-in page (the RuName).** Signed in at
      developer.ebay.com: **Application Keysets** → the **Production** keyset → **User
      Tokens** → **Get a Token from eBay via Your Application** → **Add eBay Redirect URL**,
      and choose **OAuth** rather than Auth'n'Auth. Enter exactly:
      - Display title: `The Real MCU`
      - Privacy policy URL: `https://mcu-app-fawn.vercel.app/privacy`
      - Auth accepted URL: `https://mcu-app-fawn.vercel.app/settings/ebay/connected`
      - Auth declined URL: `https://mcu-app-fawn.vercel.app/settings/ebay/declined`

      Save, then copy the **RuName** eBay shows for it (a name like
      `Your_Name-YourName-TheRea-abcdefgh`, not a URL). The labels may differ slightly from
      these; the four values are what matter.
- [x] **In Railway, two variables on the `api` service** (Variables → New Variable):
      - `EBAY_RUNAME`: the RuName you copied.
      - `EBAY_TOKEN_KEY`: what `openssl rand -base64 32` prints in Terminal on your Mac.
        Paste it here and nowhere else.

      Railway restarts `api` when they are added. Nothing reads them until T8b.
- ~~**Don't run a Railway config apply until T8b ships.**~~ **Lifted 4 Oct:** T8b
  (`2995b26`) declares both, and `config plan` reads `0 to destroy`. A variable set in the
  console but not declared in `.railway/railway.ts` is deleted by the next apply (#124).
- **No eBay password goes to the app, or to an agent.** None of this uses one. Once T8b
  ships, Mark presses Connect eBay in Settings and signs in on eBay's own page.
- ~~Optional: apply to eBay for Buy API access.~~ **Declined by Craig on 2026-09-23** (#204).

### 19. ~~Finish the first collection valuation — T6~~ — **done 25 Sep**

> **Done by the agent on 25 Sep, at Craig's 24 Sep word.** Day two used 707 of the day's 750
> eBay calls: 620 films and formats priced, 87 not priced, none failed, nothing left due.
> **All 1,457 physical discs are checked: 1,262 priced, £22,810.28 at current asking
> prices**, and 195 not priced (too few matching listings). Medians: 4K £29.86, Blu-ray
> £15.74, DVD £6.00. Films never matched to TMDB price worst: 98 of their 319 discs are not
> priced, against 97 of the 1,138 discs of matched films. T9 addresses that.

**Still worth a look:** open a couple of films and compare the stored value with **What is
it worth?**. They should match, because they use the same estimator.

**Updated 26 Sep: nothing is due.** Identifying 156 films in T9 made 133 films and formats
due, because their prices were searched under the old titles. All 133 are re-priced (117
priced). **£23,636.80** at current asking prices, with 1,303 of 1,457 discs priced.

**Prices fall due again from 24 Oct**, 30 days after they were taken. Press **Update
values** on Home then, or add the cron below.

**28 Sep: live as U4, every fortnight (item 24): nothing to press unless you want fresher prices.** **Optional, and a hosting change (26 Sep: proposed as Group U's batch U4):** to re-price monthly on its own, add a Railway cron
running `python -m src.scripts.value_collection` nightly, with `EBAY_CLIENT_ID` and
`EBAY_CLIENT_SECRET` on it. Without it, press **Update values** whenever you want fresh
prices: anything older than 30 days is due again.

### 21. ~~Read T9's dry run and say go — T9, identifying the unmatched films~~ — **done 25 Sep**

> **Craig said go on 25 Sep, and the live run applied the plan he read** (`DECISIONS.md`
> #215): 156 identified, 166 waiting for you, 35 set aside as TV or not a film, and nothing
> failed. Nothing merged.

**Still yours: the 166 films on You → Identify films.** Each is one tap: pick a film, search
again with a corrected title, mark it a TV series or not a film, or skip it. 10 would merge
into a film you already have, and the page says so before you choose. **Start with
"Kingsman"**: the page offers The King's Man (2021) first, but your 4K is probably
Kingsman: The Secret Service, second in the list. Any identification, the 156 automatic ones
included, can be undone from "Recently identified" on the same page.

### 23. ~~Say OK to merge T8a, then switch its schedule on — T8a, eBay price alerts~~ — **done 26 Sep**

> **26 Sep: OK given, T8a is live (`e2142b7`), and the config apply created `cron-ebay`**,
> every two hours at twenty past UTC. Nothing more is needed from you here.

**New 26 Sep.** T8a is built on `feat/t8a-ebay-alerts`: price alerts on a listing or on a film
and format, and a deal scan of eBay's newest UK Blu-ray and 4K listings (`DECISIONS.md`
#218). It needs no eBay sign-in and stores no personal token. Its merge waits for you only
because it declares a Railway job, `cron-ebay`, every two hours with the eBay keys by
reference.

1. Say **OK** (or name anything to change). The agent then merges it, which deploys the
   pages and the API; nothing is checked on a schedule yet.
2. Then run the same `config plan` and `config apply` as item 17. Its `Plan:` line should add
   `cron-ebay` (and `cron-specs`, if item 17's apply has not happened yet) and destroy
   nothing. One apply starts both.

Until the apply, alerts can be set but nothing checks them, and the Price alerts page says
so.

### 24. ~~Say OK to merge U4, then switch its schedule on — U4, re-pricing every fortnight~~ — **done 28 Sep**

> **28 Sep: OK given, U4 is live (`3974733`), and the config apply created `cron-values`** at
> your word, run by the agent: 1 service added, nothing destroyed (#223). It first runs at
> 04:00 UTC on 1 Oct, with nothing due; the first run with work is 1 Nov. Nothing more is
> needed from you here.

**New 28 Sep.** U4 is built on `feat/u4-fortnightly-revaluation`: a Railway job, `cron-values`,
that re-prices the collection at 04:00 UTC on the 1st, 2nd, 15th and 16th, with the eBay keys
by reference (`DECISIONS.md` #223). Its merge waits for you only because it declares that job.

1. Say **OK** (or name anything to change). The agent then merges it; nothing re-prices on a
   schedule yet.
2. Then run the same `config plan` and `config apply` as item 17. Its `Plan:` line should add
   `cron-values` and destroy nothing.

Do both before 24 Oct, when prices start falling due; the first run with work is then 1 Nov.
Until the apply, **Update values** on Home does the same by hand.

### 25. Allow the production API host, then start Group V's overnight run — the 30 Sep snags

**New 30 Sep.** Your nine snags of 30 Sep are planned as Group V in `docs/phase-batches.md`
(`DECISIONS.md` #228, #229, #230): six sittings, each batch with its model tier and effort, and
the reasoning in `docs/owner-snags-2026-09-30.md`.

1. ~~Say **go** on sitting 1, or name anything to change.~~ **Go given 30 Sep** for an
   overnight run of V1 → V3 → V4 → V5 → V6 (#230). The `urllib3` fix
   ([#4](https://github.com/CraigR973/mcu-app/pull/4)) and the plan itself landed first, that
   evening, at your word ("can we commit and merge this to main").
2. ~~Say whether a cloud session may open a pull request per batch and merge it when CI is
   green.~~ **Yes, 30 Sep** (#230).
3. ~~**Allow `api-production-a8fe.up.railway.app`** in the cloud environment's network settings
   (Network access, allowed domains) before starting the run, so it can confirm each deploy.
   Without it the run stops before its first merge.~~ **Done 30 Sep:** the run's session
   reached `/api/v1/health` at 22:20 UTC and confirmed each deploy from there.
4. ~~Start a new cloud session on this repo with one line: **"Read and follow
   `docs/group-v-overnight.md` on `main`, unattended, to the end."** Top tier model at `xhigh`.~~
   **Started 30 Sep, 22:19 UTC; finished 1 Oct with V6 live at 00:39 UTC** (five batches, each
   verified in production).

Your other Group V steps come inside the batches, when each is built: the bid trial and your
pick (sitting 2), and allowing blu-ray.com and avforums.com, with Brave's limit only if its
credit is out (sitting 3).

### 26. ~~Tap "Try bid prices" on Home, then pick a blend or bids only — V6, snag 2~~ — **done 1 Oct: "neither"**

**Your pick, 1 Oct: neither.** Values stay on asking prices, V7 is shelved, and V8 runs on asking
prices (`DECISIONS.md` #237). The trial stays on Home if you ever want to run it again.

**Trial run 1 Oct, 14:14 UTC.** 100 films, eBay answered for all of them.
**No film has a bid price, in any format:** 13 matching auctions had bids (4K 10, Blu-ray 3,
DVD 0), the most on one film was 2, and a price needs 3. So **blend equals today's asking
prices** (£1,903.34 on 100 discs, against £1,867.32 stored) and **bids only values nothing**.
The report is in `docs/phase-batches.md`, under V7.

**New 1 Oct.** V6 is live (`153d45b`, `DECISIONS.md` #235). The trial searches eBay once for
each of up to 100 of your priced films, a third each on 4K, Blu-ray and DVD, asking for Buy It
Now and auctions together, and **saves no prices**. It uses about 100 of the day's 750
valuation lookups. Nobody has run it yet: building it used saved eBay data only.

1. On Home, under "What it's worth", tap **Try bid prices**. It takes a minute or two and
   counts as it goes. If a valuation is running it says so; try again later.
2. Read the report, "All formats" first, then each format: how many films bids can price, bids
   against the asking price, how many of those auctions end within a day, whether auctions
   cost Buy It Now listings their places, and what the sampled discs total on each basis
   (stored asking, today's asking, bids only, blend).
3. Tell the next session **"blend"** (bids where three or more auctions have them, asking
   prices otherwise) or **"bids only"** (most discs would then show no value). That starts V7,
   then V8.

### 27. ~~The one-off cloud setup on your Mac — so cloud sessions need nothing from it~~ — **done 1 Oct**

**Checked from a cloud session, 1 Oct afternoon:** the startup hook found `NEON_READONLY_URL`
and `RAILWAY_TOKEN`. `live_sql` answers as `mcu_readonly`, read-only, with 1,888 films. The
role reads 44 tables whole; the six credential columns (`pin_hash`, `invite_token`, the two
`token_hash`, `auth`, `p256dh`) are unreadable, and it holds no write grant. Railway's CLI is
5.63.1 and `config plan` reads `0 to add, 1 to change, 0 to destroy`, the count every plan has
shown since 26 Sep for the API's restart-policy line, with `.railway/` unchanged since 28 Sep
(the session's safety check would not let it display the plan's lines, which can hold values).

**New 1 Oct** (`DECISIONS.md` #236, your "yes to all"). Cloud sessions can already test,
ship, merge and check production; this gives them read-only access to the live database and
Railway's `config plan`.

1. In a **local** Claude Code session on your Mac, in the repo: **"Read and follow
   `docs/mac-cloud-setup.md` on `main`."** It makes a read-only database login and puts it
   on your clipboard without showing it. It asks you to create one Railway token (two clicks)
   and tests it with a read-only plan.
2. In any cloud session: the environment menu in the title bar → **Edit** → environment
   variables. Add `NEON_READONLY_URL` and `RAILWAY_TOKEN` (pasted from your clipboard, never
   into a chat).
3. Start a new cloud session with: **"Read and follow `docs/next-cloud-session.md` on `main`."**
   It checks and records the setup, runs the checks that waited for the database (V5's plans,
   the 1 Oct shop check, your trial's report if you have run it), then asks your decisions
   and carries on with what you approve.

### 28. ~~A fixed outbound address for the nightly shop check?~~ — **left for now, 4 Oct, at your word** *(new 3 Oct)*

> **Left for now, 4 Oct** ("yes lets leave it for now", `DECISIONS.md` #247). Checked that
> day: Railway's static outbound addresses need its **Pro plan** (you are on Hobby), and its
> docs say they **may be shared with other customers**; Railway offers no dedicated outbound
> address on any plan. So the fix below was never "an address of its own", and it was not
> sure to work. The nightly check keeps trying the three shops and gets the odd price
> through; 22c is parked with this item. Reopen it if those shops' prices start to matter.
>
> **18 Oct (X11, #281):** the scheduled check now asks a shop weekly once it has refused half
> its requests seven checks running, so the half-hour nights end by themselves (about 26 Oct).
> This item stays "left for now"; nothing here needs you.

**What happened.** Since 30 Sep the three Shopify shops (Second Sight, 101 Films, Powerhouse)
refuse the app with `429 Too Many Requests` from Cloudflare, asking it to wait 60 seconds, and
they refuse even the night's first request after a day of silence. On 3 Oct the app waited the
full minute before each retry (20b's second half): **2 of 27 got through.** So whatever fills
the limit is not this app's own pace, and most likely it is other traffic leaving Railway from
the same shared address.

**The option left: give `cron-scrape` a fixed outbound address**, a Railway setting
(*not* one of its own: see the note above). It is a hosting change, so no agent makes it. It is not proved to cure the refusals,
and Railway's plan and price for it should be checked first. It is reversible.

**Or leave it.** Zavvi and Arrow keep answering; the Shopify shops price a want now and then.
22c (every page of a sale) waits on this, since a sale's further pages would meet the same
limit.

Say "try a fixed address" (a session then prepares the change for your word) or "leave it".

~~**If it goes through a Railway config apply before T8b ships,** that change must also
declare `EBAY_RUNAME` and `EBAY_TOKEN_KEY`.~~ No longer applies: T8b declared both on 4 Oct.

---

### 29. Connect your own eBay first, then Mark — T8b, Connect eBay *(new 4 Oct; merged at your OK the same day)*

**New 4 Oct.** T8b is live: Connect eBay in Settings, each person their own; a "Your eBay"
page with your watch list, saved searches and selling list (active, and sold in the last 60
days), read from eBay when opened; and T8a's price alerts set from a watched item or a saved
search (`DECISIONS.md` #245, #246). Its merge waited for your OK because it changes
`.railway/railway.ts`: it declares `EBAY_RUNAME` and `EBAY_TOKEN_KEY` with `preserve()`, so a
config apply can no longer delete them.

1. ~~Say **OK** (or name anything to change).~~ **Done 4 Oct:** merged as `2995b26` and live
   at 10:28 UTC, with migration 047 (two tables, neither readable by the read-only login).
   Connect eBay works now: it reads the two variables Railway already holds.
2. **No Railway apply is needed for T8b.** `config plan` now reads `0 to add, 1 to change,
   0 to destroy`; the one change is the API's restart policy, pending since 26 Sep. Apply
   whenever you like, or not at all.
3. **Try it on your own eBay first:** Settings → eBay → **Connect eBay**. eBay asks you to
   sign in, then to agree, and sends you back to "eBay is connected as …". Then open **Your
   eBay lists**. This is the first time the app's sign-in meets eBay: if eBay refuses the
   lists, the page shows eBay's own words. Tell the agent; nothing else is affected.
   Disconnect afterwards if you like.
4. **Then Mark, on his phone,** the same way. Only he sees his lists.

No eBay password goes to the app or to an agent: both of you type it on eBay's own page.

### 30. W1 keyboard/top bar resolved 31 Oct; W3 camera scan remains open

**New 5 Oct.** W1 changes two things only an iPhone can confirm (`docs/phase-batches.md`,
Group W; `DECISIONS.md` #249). Neither blocks W2 or W3. **31 Oct: checks 1–2 are
confirmed on Craig’s original production iPhone through AB4; only camera check 3 stays open.**

1. **Confirmed 31 Oct (AB4): Search opens with the keyboard up.** Tap Search on the bottom bar: the keyboard should
   rise at once, with no second tap on the box. The box is now focused inside your tap, which
   is what iOS asks before it shows a keyboard; a browser test proves the focus, but only your
   phone proves the keyboard.
2. **Confirmed 31 Oct (AB4): top bar/Search sharp in both themes.** Historical W1 context: it is now a raised panel, the
   bottom bar's surface with a shadow, and its back arrow and assistant icon are at full
   strength. On 5 Oct you saw it faded again with Search open, in the dark theme: the search
   sheet covers the bar and had kept the page's colour; it takes the bar's surface since [#44](https://github.com/CraigR973/mcu-app/pull/44).
   The page behind the sheet still dims, as behind any pop-up. **If it still looks faded,
   send a screenshot and say light or dark.** In the light theme the cause may
   be the clock and battery, which iOS draws in white over a pale bar for this app; W1 does
   not change that.
3. **Lend or borrow with the camera** (W3, live since 5 Oct): on Loans, **Lend or borrow**,
   **Open camera**, and scan a disc's barcode. It should name the film, then list its discs
   for **Lend** or **Borrow**. A disc's first scan asks eBay (one of the day's shared lookups);
   the next is instant. Agents could only type a code into a stand-in for the API. Mark can
   lend and borrow too now, from Loans or a film's page.

### 31. TV series — ~~your call~~ **built as Y3 at your word, 15 Oct**; Mark's review remains

**Mark's feedback, 15 Oct:** the 12 titles left under "Still to identify" are TV series, and
some series were matched as films (Band of Brothers, 11.22.63). **You said build it now; Y3
(`DECISIONS.md` #273) identifies a series from its page, as a film is**, either person: the
identify panel lists TMDB's series beside its films, "Correct match" offers series too, and the
34 series T9 set aside are back under "Still to identify" to be identified as series.

**15 Oct on Craig's Mac (`DECISIONS.md` #274):** all generated files and the full apply log are
under `~/mcu-series/`. The two searches ran in `READ ONLY` transactions. The live apply ran only
after Craig read the plan and said go; it never merges titles.

1. ~~Run the series pass dry run and review its report.~~ **Done 15 Oct:** 45 titles; Craig moved
   The Kennedys from the proposed matches to Mark's list, leaving 34 proposed and 11 manual.
2. ~~Apply the reviewed plan to live data.~~ **Done 15 Oct at Craig's go:** 33 identified, 0
   failed, 1 waiting: Shetland Series 5 shares the TMDB series ID now held by Series 1–4. The
   real TMDB `/tv/{id}` answer parsed and committed. Both Shetland rows remain separate.
3. ~~Check for series matched as films.~~ **Done 15 Oct, read-only:** 1,852 films checked, 9
   suspects, 0 TMDB failures. See `~/mcu-series/series-as-films.html` and `.csv`.
4. **Send Mark the review links.** The 11 "Left for Mark" titles are in
   `~/mcu-series/series-plan.html`; add only the film-matched suspects Craig agrees are series.
   On each unmatched title he chooses under **TV series**; on a film match he presses
   **Correct match** first. Shetland Series 5 needs a separate duplicate decision.

### 32. Re-check the old paths' identifications — X9

**8 Nov current read-back:** the original dry run/apply are historical and complete.
The visible owned-catalogue queue now has **one doubt, Titanic (1953)**, whose stored
Blu-ray.com page evidence says 1997. Inspect the disc before choosing. Do not repeat the
old re-check or use the old 384 count as today's workload. The historical record follows.

**Why:** the review found 30 copies confidently the wrong film, matched by the 8 Sep import's
old engine and the diary import (CT46-01). X9 (`DECISIONS.md` #275) re-asks T9's identifier,
which identified 156 films with none wrong, about every copy those paths decided, from the
copy's own spreadsheet row. No cloud session reaches TMDB or the live database, so it runs at
the Mac. Nothing is identified again by it: each disagreement becomes a doubt you settle.

1. ~~**The dry run, read-only, about an evening**~~ **Done 16 Oct, on the refresh's sheet
   (`… 02.02.26 (1).xlsx`).** Mark's identifications that afternoon fixed 14 of the 30, so it
   ran again; one repeat was discarded after the Mac slept with its lid shut (508 failed
   lookups). **The clean run, 18:10 UTC: 1,486 copies; 1,102 agree, 5 different, 3 series, 3
   not offered, 373 unsure, 0 nothing; 52 without a sheet row, 0 on another grouping.** Of
   the 30: 19 already corrected, 10 appear, 0 missed, and King Kong [1976] not re-checked (its
   film was identified on 15 Oct). Of the six doubtful titles, No Way Out, Alice in
   Wonderland and Jack the Ripper were identified by a person first; Last Chance to See,
   Project X and A Christmas Carol are unsure. *Keep the lid open for the whole run: a failed
   lookup reads as "nothing" and raises no doubt.*

   *(As it was written:)* (free TMDB calls, no Brave). Use the same
   spreadsheet the 18 Sep refresh read: copies are keyed by its line numbers, and the report
   counts rows whose grouping is not the copy's (many means the wrong version).

       DATABASE_URL="$(grep '^DATABASE_URL=' apps/api/.env.local | cut -d= -f2-)" \
       TMDB_READ_TOKEN="$(grep '^TMDB_READ_TOKEN=' apps/api/.env.local | cut -d= -f2-)" \
       PYTHONPATH=apps/api apps/api/.venv/bin/python3.12 -m src.scripts.recheck_identifications \
           --xlsx "<the collection spreadsheet>" --app-url https://mcu-app-fawn.vercel.app

   It writes `recheck-plan.json` and `recheck-report.md`. Read the report: the verdict counts,
   and the table of the review's 30 (each appears, was corrected already, or is missed with a
   reason). The review's six "doubtful" titles (No Way Out, Alice in Wonderland, Last Chance to
   See, Jack the Ripper, Project X, A Christmas Carol) are decided with the rest.
2. ~~**At your word, raise the doubts:** the same command with `--apply recheck-plan.json`.
   Every disagreement by default; `--verdicts different,series` narrows it. Each copy is
   re-checked first; a film you kept before is left alone.~~ **Done 16 Oct at your word, all
   of them: 384 doubts raised, 0 kept before, 0 changed since the dry run.**
3. **Current owner decision:** one visible Titanic doubt remains at the 8 Nov read-back.
   Use Identify films → In doubt or the film's doubt panel, compare with the actual disc,
   then keep/correct/move only the affected copy as appropriate. This report chooses none.
   Older named bin/merge instructions are not current authority to alter copies.

Also from X9: a copy's edition the spec job inferred now reads "Probably …" with where it came
from; **It is this edition** on the copy (either of you) confirms it.

### 33. Mark's 16 Oct points — Y5 *(new 17 Oct; step 1 done 17 Oct, step 2 is yours or Mark's)*

**Why:** Y5 (`DECISIONS.md` #277) lets a disc be added to, or moved to, a TMDB series, adds Film
Noir to the Archive's genre filter from TMDB's keyword 9807, and adds a disc TMDB lacks by its
title. Two steps are yours.

1. ~~**At your word, fill the keywords of the films already identified**~~ **Done 17 Oct at
   your word.** Dry run: 1,905 rows (46 series), 24 with no keywords on TMDB, 225 noir, 0
   missing. `--apply` wrote 1,904; TMDB did not answer for one, which a second run wrote. Now
   0 identified rows are unfilled and Film Noir lists 225 films, all with a copy on the shelf.
   *(As it was written:)* At your word, fill the keywords of the films already identified, so
   Film Noir finds them. Until then it finds only films added or identified after Y5 merged. First the dry
   run, which reads TMDB (about 1,850 calls at 8 a second, roughly four minutes; keep the lid
   open) and writes nothing; it prints how many it would fill and every film tagged noir:

       DATABASE_URL="$(grep '^DATABASE_URL=' apps/api/.env.local | cut -d= -f2-)" \
       TMDB_READ_TOKEN="$(grep '^TMDB_READ_TOKEN=' apps/api/.env.local | cut -d= -f2-)" \
       PYTHONPATH=apps/api apps/api/.venv/bin/python3.12 -m src.scripts.fill_keywords

   Then the same with `--apply`. It writes only empty rows still the film it read, a hundred
   at a time, so it can be stopped and run again. Expect about 224 noir films (measured 16 Oct).
2. **Complete 17 Oct; verified again 8 Nov.** Audit records show the exact copies moved:
   Tinker Tailor Soldier Spy 2011 → TV 1979 at 10:16:02; Life 2017 → TV 2009 at 10:16:49;
   The Name of the Rose 1986 → TV 2019 at 10:17:38 UTC. None is undone and all three
   copies remain owned on those target series. Do not move the remaining legitimate film
   copies or repeat these actions. Shetland Series 5 remains a separate decision.

Also from Y5: John Krish's *A Day in the Life* (BFI Blu-ray) can now be added: Add → Search
title → "Add … by its title". It is filed as not a film, so it stays off "Still to identify".

### 34. ~~The 12 leftover film rows — X10~~ — **done 18 Oct at your word: 12 put in the Trash, audited as you; live films 1,939 → 1,927**

**Why:** the 18 Sep sheet refresh made new rows for titles it could not tell apart and binned
the discs on the old ones, so 9 film rows hold nothing but a binned copy; binning has left 3
more like them since. None shows anywhere in the app. X10 (`DECISIONS.md` #280) lists them and
puts them in the Trash only at your word, audited as you; each comes back from the Trash.

**The dry run on 18 Oct (read-only) found 12:** *ABC Murders the*, *Batman v Superman*,
*Dunkirk*, *Edge of Darkness*, *Ghostbusters*, *Halloween*, *Invasion of the Body Snatchers*
(two rows, one made by the refresh and binned 15 Oct), *Misery*, *Outlaw Josey Wales [Clint
Eastwood Western Collection]*, *Test 15.04.26* and *Titanic*. Each film's real copies are on
another row; the binned copies stay in the Trash.

**At your word,** on the Mac, the dry run again and then the same with the count it shows:

    DATABASE_URL="$(grep '^DATABASE_URL=' apps/api/.env.local | cut -d= -f2-)" \
    PYTHONPATH=apps/api apps/api/.venv/bin/python3.12 -m src.scripts.remove_leftover_films --as Craig

    … -m src.scripts.remove_leftover_films --as Craig --apply --expect 12

It refuses unless exactly that many are leftovers when it runs, and skips a row that gained a
copy, watch or want since.

### 35. ~~The eBay hand check — AA10~~ — **dropped 21 Oct at your word (#290): AA10a's recorded sales settle it instead (AA10c)**

AA10b uses the lower quartile of current used asking prices until AA10c has about four weeks
of AA10a's recorded sales. No manual eBay hand check remains (#290).

### 36. ~~First live used-sale pass — AA10a, Group AA sitting 1~~ — done 22 Oct

- [x] Craig pressed **Start used-sale tracking** on Home. The pass called live eBay and
      enabled later weekly checks in the existing cron job.
- [x] Read back: `budget_spent`, 598 of 600 calls, 598 film-format scans, 6,179 distinct
      active listings, 0 sold or ended, no last error. Of 1,997 tracked pairs, 1,399 remain
      due and carry into later daily budgets. All three new tables are readable by the
      `mcu_readonly` and `mcu_backup` roles; the listing table has no title or image column.

### 37. Four-state loan story — AA11 — resolved *(26 Oct)*

Craig approved the story before implementation: asked for → out → back, not shelved →
shelved, needed-by separate from return-due, no lent date until handover, four existing
loans preserved as Out. Full AA11 verification and normal shipment authorised; no live
loan/shelf backfill or fabricated notification. Sitting 5 remains excluded.

AA11 shipped in PR #112 (`b1075ec`), with a decrypted fake push and complete browser flow
proved. **Owner observation, not another build approval:** real-phone request push receipt
and physical handovers remain unverified; use Loans → Lend or borrow, then To put back.

### 22. Rotate the Neon database password — recommended, your call

**12 Oct (wave 1 review):** weightier than it reads, since there is no copy of the database
outside Neon's six hours until X4. Left for now at your word (12 Oct).

**New 25 Sep.** An agent broke the repo's never-`cd` rule once. Autoenv then printed
`apps/api/.env`, which holds the **live Neon connection string with its password** (the
file's own comment says it should hold no secrets). The file is gitignored and was never
committed, and the agent deleted the log it landed in, but the password is in that session's
transcript.

**4 Oct: it happened again.** T8b's session ran a `cd` into `apps/api/tests/fixtures`, and
autoenv printed the same file into that session's transcript. Nothing was sourced: the prompt
read no answer and defaulted to No. The password is now in two transcripts, and step 3 is
what stops a third.

1. In Neon, reset the password for the `neondb_owner` role.
2. Put the new connection string in Railway's `api` service (`DATABASE_URL`) and in
   `apps/api/.env.local` on your Mac.
3. Remove the connection string from `apps/api/.env`, so a `cd` can never print it again.

This is a credential change, so no agent does it. Until it is done, nothing is broken.

---
## Deprioritised by owner decision — not blocking

### 7. Google + Microsoft OAuth app registration — **deprioritised 2026-09-09**

Group K (Batch 33 email accounts + OAuth → Batch 34 parsers + scanning) is off the queue
until this is wanted. The batches stay in the ledger; nothing is dropped.

### 8. Subscribe the `.ics` feed in Apple or Google Calendar

Batch 17 shipped and the feed's bytes are verified against RFC 5545. The in-app release
calendar is the primary experience; external subscription is an optional convenience. Do this
only if Craig or Mark wants it.

**The URL is a capability URL** — anyone holding it can read the feed. It's `noindex,
nofollow` and the token is rotatable, but treat it like a password.

**Since AC7 (6 Nov, #344) one press gives three links:** Disc releases (4K, Blu-ray and sale
dates), Cinema releases (UK cinema dates) and Both calendars (every date, the one link there was
before). Pick whichever you want. Pressing again stops all three, including one a calendar app
already follows.

---

## Done since the last review

| | What happened |
|---|---|
| **VAPID keys** *(was 2)* | Generated and set in Railway 2026-09-09. Verified: 87-char public key, 43-char private key, both base64url, **the pair mathematically matches**, and `VAPID_SUBJECT` carries a `mailto:`. **The names are now fixed by what is in Railway** — Batch 11 must read `VAPID_PUBLIC_KEY`, `VAPID_PRIVATE_KEY`, `VAPID_SUBJECT`. **`VITE_VAPID_PUBLIC_KEY` is not needed at all and should not be set** — Batch 11 serves the public key from the API, derived from the private half, so the two cannot drift and no Vercel change is required (`DECISIONS.md` #114). **Unblocked Batch 11, which shipped 2026-09-10** and whose deployment reports `push: configured` on `/api/v1/health/ready`. |
| **`ANTHROPIC_API_KEY`** *(was 3)* | Set in Railway 2026-09-09. **Unblocked Group J** (30 → 31), and Batch 32 behind them. |
| **Mark's PIN** *(was 8)* | Set 2026-09-09. He can sign in, which is what two-user acceptance criteria need — Batch 35's movie night and Batch 38's login flow. |
| **`TMDB_READ_TOKEN`** *(new — was never on this list)* | **It had never been set in Railway at all.** Every TMDB-backed feature in the deployed app was returning a 502 reading *"TMDB search is temporarily unavailable"* — the identify flow for 757 unidentified films, the add-form search, watch providers, recommendations, calendar refresh and completion-set rebuilds. Nothing was temporary about it: `config.py` defaults the token to `""`, so the API booted happily and sent `Authorization: Bearer ` on every call. Set 2026-09-09. |

**Why the TMDB one is worth remembering.** CI cannot catch it — it is configuration, not
code, and `AGENTS.md` already says the gate proves the code and not the infrastructure around
it. It was invisible until someone tried to add a film to the wanted list. Anything that
lives only in a Railway variable has no test.

---

## Housekeeping — not blocking anything

### 9. ~~Revoke the April PAT at GitHub~~ — **done 4 Dec**

**16 Nov (wave 2, #382):** the repo has been public since 10 Nov, so the committed token is public
too. It is still dead (401), so revoking it is still the whole job, and a history rewrite is still
not recommended.

- [x] ~~Revoke it.~~ **Done 4 Dec:** you closed alert 1 as revoked at 21:14 UTC; read back from
      GitHub at 21:17, with no alert open. GitHub lists the token's validity as unknown; the 401 is
      the evidence it is dead. **21 Nov:** secret scanning raised alert 1 for it. Once it is revoked,
      or if it is no longer listed at github.com/settings/tokens, close the alert from the repo folder:
      ```
      gh api -X PATCH repos/{owner}/{repo}/secret-scanning/alerts/1 -f state=resolved -f resolution=revoked
      ```

Classic PAT, 40 chars, `ghp_3gLc…`, committed **in full** in `0bfb672` (2026-04-25) and
referenced truncated in `4768da8`. It is dead (returns 401) but was never formally revoked.
**A history rewrite is not recommended** — the repo was private then (public since 10 Nov, #382; corrected in AG9) and the token is
already invalid, so a rewrite would cost more than it buys.

### 10. `VITE_API_URL` for Vercel preview deploys

- [x] ~~Add it in the Vercel dashboard — **only if you want preview deploys to work**~~ **Not wanted, the owner said 22 Dec.**

It's currently set for Production only. Production is fine; previews would white-screen.

---

## Consequences worth knowing

**Batch 32 (voice input) is not independent, despite the ledger calling it "solo".** Phase
9.5's acceptance is *"tapping mic, speaking a query, **sends correct transcription**"* — to
the chat input, which doesn't exist until Batch 31. It is grouped as solo because it shares no
*files* with Group J, not because the feature stands alone. Now unblocked at the credential
level by `ANTHROPIC_API_KEY`, but still gated on Batch 31 existing.

**Batch 38 (E2E suite) can only cover 4 of its 7 flows today.** Phase 13.10's acceptance names
login, import, search, add-via-scan, price alert, chat session and movie night. Login is newly
testable now Mark has a PIN; scan is Batch 24, price alert is Batch 20, chat is Batch 31 and
movie night is Batch 35.

**Batch 26 (shelf QR) was dropped**, 2026-09-09, `DECISIONS.md` #109 — Batch 6's location
filter already answers the question printed codes existed for.

**No queued batch can meet its acceptance criteria in full today.** That line used to name
Batch 36 as the exception; Batch 36 shipped on 2026-09-09.
