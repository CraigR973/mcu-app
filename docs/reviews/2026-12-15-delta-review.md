# Delta review — 15 Dec 2026 (since wave 2, 16 Nov)

**Reviewed SHA `6d0d712`** (production API and web served it at 16:25 GMT) · since wave 2's `1668071` ·
read-only · paid calls: none ($0 of a $0 cap) · procedure: `docs/agent-commands/review-wave.md`,
the monthly delta review. Roles, not names: the repo is public.

## Verdict

The 129 merges since 16 Nov hold up under the three lenses with the most change. Adding people did
not open a gap: every write a member may make checks whose record it is, no money reaches a
member, and setup links follow the house standard. The rules that now decide on their own (disc
pages, diary lines) were right or consistent every time they could be checked. **Four findings, one
Medium and three Low; nothing for the fast lane.** The Medium is old: nothing checks the assistant
between uses.

## a. What changed (129 first-parent commits, 432 files, +30,229 −2,583, migrations 079–086)

| Work | What it changed | Lens |
|---|---|---|
| AG1–AG11 | Wave 2's fixes: jobs watched, title fold, found-for, wants, deals, security | follow-through |
| AH1–AH3, AA10c | Wants by either full-access person; questions closed; stand-in from sales | — |
| AI1–AI5 | Disc pages and diary questions settled by rule; Add a disc rebuilt | catalogue |
| AJ1–AJ4 | Members, rights, setup links, the People screen, a person's Letterboxd export | security, UX |
| #402–#405, #408, #410 | Date-proof tests, React Router 7, idle connections, the assistant's write tools, the duplicate prompt, the IMAX | — |

Lenses run: **data, security and ops** (rights, setup links, the upload); **catalogue integrity**
(the rules that decide alone, the import's matching); **product and UX** (a member's first day).
Not run: code and architecture, AI engineering, prices and deals.

## b. Findings

### D55-01 — Medium — Nothing checks the assistant between uses
- **Evidence:** observed — wave 1's guard 19, the monthly canary, has never run: not at wave 2 (no
  Railway token), and not since the token was fixed on 22 Nov. The daily check counts assistant
  failures only when someone asks. On 7 Dec a rejected key was found by a person asking.
  implemented — wave 2 deferred AI51-05 (the model) until "a deprecation notice, or keeping the
  assistant"; the assistant was kept on 16 Nov and no row followed. The code's default model is
  `claude-sonnet-5`; newer models are on the app's own priced list. Production's variable was not
  read (it lives in Railway).
- **What the owner experiences:** a dead key or a retired model shows only when someone asks, as
  on 7 Dec.
- **Fix and cost:** the daily key check proposed on 7 Dec (the 08:00 check asks Anthropic about the
  configured model: free, no tokens; about an hour, one batch). The model question (AI51-05) as one
  line in the same batch's brief. The canary once at the owner's word (about $0.08).
- **Where:** a new row, first.

### D55-02 — Low — Five lines offer a member what a member cannot do
- **Evidence:** observed, at 375 × 812 on a throwaway copy of the app, as a new member:
  1. the setup wizard's alerts step promises price drops and sale seasons (a member is sent no
     money pushes);
  2. Home says "0 of 70 titles you own";
  3. the assistant's opening offers to "add to the shared wanted list" (withheld from a member);
  4. Wanted's empty state says "Add a title here";
  5. Loans' empty state says "Use Lend or borrow above", where a member's button reads "Ask to
     borrow".
- **What a member experiences:** small promises the app then does not keep, on their first day.
  Nothing breaks: no member screen calls a route the member is refused (30 page loads, no 403).
- **Fix and cost:** each line worded by access, with tests; about two hours, one batch. A guard:
  the end-to-end member walk fails on a screen offering an action outside the member's gates.
- **Where:** a new row, before the first person is added if possible.

### D55-03 — Low — The upload has read only a January 2023 export
- **Evidence:** proved — the app's own reader over the owner's real export (Jan 2023), ZIP and
  CSV: 769 of 769 lines read, each with its viewing id. No newer export has been read, and one line
  the reader does not accept refuses the whole file. The 2023 file also holds no ratings, so a real
  rated line has never been read (the tests' made-up lines carry ratings).
- **What a new person experiences, if Letterboxd's format has moved:** "not a diary" for every
  upload. Nothing is written wrongly.
- **Fix and cost:** an owner job, five minutes: export from Letterboxd today and upload it in
  Settings → Watch history. The plan shows counts and writes nothing until "Bring them in".
- **Where:** owner action, before the first person is added.

### D55-04 — Low — A very large diary's films fall due for TMDB together
- **Evidence:** implemented — the TMDB refresh renews 100 films a morning and covers every film,
  diary-only ones included (514 of 2,441 today, from two diaries). A diary adding more than about
  1,500 new films in one upload falls due on one morning 150 days later and passes the 165-day
  limit before the queue clears.
- **What the owner experiences:** the daily check names the late films (it is self-reporting).
- **Fix and cost:** spread a large import's first sync dates, or take more when the queue is long;
  under an hour.
- **Where:** defer, with a trigger: an import whose audit row shows more than 1,000 films added.

## c. Checked and holding

- **Rights:** every write route names one gate (a CI test pins 28 full-access and 42 member
  writes). Each member write that names a record checks it is theirs: watches, smart collections,
  devices, chats, Needs you answers, trips (only people on a trip find it; only its proposer moves,
  invites or cancels) and movie nights (participants only).
- **Setup links:** 256 bits, stored as SHA-256, in the URL's fragment, 48 hours, one live per
  person, spent by a single conditional update, refused for a paused person, rate-limited by
  address, audited. Pausing or a PIN reset ends every session at the next request.
- **Credentials:** checked in the permission catalogue, never by selecting: the read-only and
  backup roles cannot read `setup_links`, `refresh_tokens` or `profiles.pin_hash`; both read the
  two new profile columns.
- **Money:** a member's answers lose nine money fields at any depth; every other money field sits
  behind full-access routes; the assistant passes its read tools through the same filter.
- **The upload:** streamed with a 30 MB stop; the ZIP's member read capped at 10 MB whatever its
  header says; 20,000 lines; six an hour; no title in any log on its path (TMDB's client logs the
  path, never the query).
- **Rules that decide alone:** 106 disc pages chosen by rule since 12 Dec: 106 the right film (13
  under a UK or full title, each checked) and 106 the copy's format. 79 diary questions settled by
  rule on 12 Dec: every pick fits its rule; none changed since.

## d. Follow-through of wave 2 (32 findings)

- **Shipped:** AG1–AG11, 16–26 Nov. Owner jobs done: the duplicate copies (25 Nov), the Railway
  token (22 Nov), secret scanning (4 Dec), the backup key's second copy (5 Dec).
- **Open:** AI51-04 and AI51-05, the assistant's guard and model (→ D55-01). Wave 1's guard 19 is
  the same canary.
- **Corrected in this PR:** two STATUS lines still read Add a disc (rebuilt in AI4, 12 Dec) and the
  doubtful diary (settled in AI3 and AI5, 12–13 Dec) as open.

## e. Standing checks

- Wave 2's fifteen are all in place. Live on 15 Dec: 39 of 39 daily checks ok (08:02–08:04 GMT);
  nine scheduled things beat with 0 failures; the backup last ran 13 Dec.
- **Missing:** the canary (D55-01).
- **Watch:** the next weekly backup (about 20 Dec) is the first over migrations 085–086.
- **New guards proposed:** the daily model check (D55-01); the member walk's word list (D55-02);
  optionally, the daily check naming a TMDB refresh queue that cannot clear in time (D55-04).

## f. Escalation

The change touched the core decision's rules: AI1 and AI5 decide matches alone, and AJ4 applies
AI5's rules to a new person's diary at their own tap. The catalogue lens ran on exactly these and
found them sound, and no High turned up in any lens, so no early full panel. By the 6–8 week
cadence it falls between 28 Dec and 11 Jan.

## g. Decisions

**Choices**
1. **The daily key check, with the model question folded in (D55-01).** Recommend yes: about an
   hour, one deploy.
2. **Member wording (D55-02), before the first person is added.** Recommend yes: about two hours,
   one deploy.
3. **Run the canary once.** Recommend yes: about $0.08, its first run in two months.
4. **The full panel in early January**, after the first member's first fortnight, so the UX lens
   sees real use. Recommend yes.

**Owner job:** upload a fresh Letterboxd export once (D55-03), before adding the first person.

## h. Limitations and probe log

- **Not covered:** the three lenses not run; each screen below its first 812 px (the app scrolls
  an inner panel); Firefox and WebKit by hand; a real phone; the planner over a real export (it
  reads the live database and calls TMDB); production's model variable.
- **Production reads** (read-only role, all small): `health_checks` (39 rows); `job_heartbeats` (9);
  role privileges (2); film counts (1); spec decisions since 11 Dec (3 groups, then 106 rows of
  title, year and page, kept in gitignored scratch); copy formats against pages (2); diary rule
  answers (8, then 5 groups); answers changed since (1). Nothing written.
- **Local:** the diary reader over the owner's 2023 export (counts only); the end-to-end harness's
  throwaway Postgres for the member walk (screens in gitignored scratch).
