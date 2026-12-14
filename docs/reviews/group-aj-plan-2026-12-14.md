# Group AJ — adding people — 14 Dec 2026

**Drafted 14 Dec; waiting for Craig's go.** A copy of Group AJ for reading on a phone. The live
record is Group AJ in `docs/phase-batches.md`; the decisions are `DECISIONS.md` #411 and #412;
Craig's steps are in `OWNER-ACTIONS.md`.

## In one minute

- New people share Mark's collection, as full accounts, never guests (#335).
- A new **member** role: browse the collection, keep their own diary and ratings, start and join
  movie nights and cinema trips, and ask to borrow a disc. Members change no discs or wants and
  see no prices or values.
- Craig adds a person in the app; a one-time link lets them choose their own PIN. Those who
  use Letterboxd bring their diary in from its export; others log any film in the app.
- Four batches, rights first, then the way in, then watch history: AJ1 → AJ2 → AJ3 → AJ4.
- About 11–17 hours of running time over three or four sittings, each batch deploying on a
  green gate.

How a person gets in, once AJ3 has shipped:

```
Craig: admin tools → People → Add
   │  a name, "member"
   ▼
One-time link (48 h, used once)
   │  sent by message
   ▼
Their phone: choose a PIN
   │
   ▼
Signed in as a member → setup wizard
   │  uses Letterboxd? name + export
   │  (skippable)
   ▼
Their diary: imported, or logged in the app
```

## The plan

**The rooms before the door.** AJ1 settles what a member may do, AJ2 what a member sees and is
sent, and AJ3 builds the way in, so a person can be added only once everything behind it is
ready. AJ4 then lets a new person bring their watch history. No member exists until the owner
adds one, after AJ4.

| Batch | Covers | Size | Claude Code | Codex |
|---|---|---|---|---|
| AJ1 | Roles and rights: the member role, a named gate on every write, Mark's jobs by a stored setting | 🔴 ~2 days | Opus 5.5 `xhigh` | GPT-5.6 Sol Extra High |
| AJ2 | What a member sees and is sent: no money, pushes to the right people, words for more than two | 🟡 ~1.5 days | Opus 5.5 `high` | GPT-5.6 Sol High |
| AJ3 | People in the app: the People screen and one-time setup links | 🔴 ~2 days | Opus 5.5 `xhigh` | GPT-5.6 Sol Extra High |
| AJ4 | A new person's watch history: their Letterboxd export if they use it, any film logged in the app if not | 🟡 ~1.5 days | Opus 5.5 `high` | GPT-5.6 Sol High |

*Why those settings.* AJ1 changes who may make every write call, and adds a value to a Postgres
enum, which cannot be taken out again while a row uses it. AJ3 adds a credential and an
unauthenticated route: the app's new way in. AJ2 decides who sees money and who is sent what,
where a wrong answer is quiet. AJ4 writes a person's own diary through AI3's and AI5's code, and
lets a member give a film its catalogue row.

**Time:** about 11–17 hours of running time over three or four sittings, about 2½ of them waiting
for CI and the deploy check. Batches of this size took 1–4½ hours each in Group AI, CI included.

**The owner's steps** (`OWNER-ACTIONS.md`, Group AJ): the go; a word with Mark before anyone is
added, as it is Mark's collection; after AJ4, the first person added from the owner's phone and
their PIN set on theirs.

### AJ1 — roles and rights 🔴

- **A migration adds `member` to `user_role` and `profiles.keeps_shelves`** (false by default,
  set true once for Mark's verified id), with a check that no member keeps the shelves. The new
  enum value is committed before anything names it. The downgrade refuses while any member
  exists, rather than promote one. The new column is granted to `mcu_readonly` and `mcu_backup`,
  guarded, as `profiles` is granted column by column.
- **Three named gates:** admin only; full access (the admin, and Mark's role, `viewer`); anyone
  signed in. **Every write route names one.** A test walks the app's routes and fails on a write
  route that names none; the four that need no sign-in (login, refresh, logout, eBay's deletion
  notice) are listed with their reasons.
- **Members keep 39 of the 67 write calls open to anyone today:** their own PIN and setup
  wizard, the assistant's chats, their own diary questions, Tell Craig, their calendar feed,
  every cinema trip and movie night call (start, join, reply, move, keep, invite, cancel, end,
  send, suggest, vote, log), Feeling lucky, their devices and notification settings, their
  photo, their own smart collections, their Letterboxd name and sync, their watch log, and
  asking to borrow a disc for themselves. **The other 28 become full access:** adding, editing,
  moving and binning discs, barcode lookups, wants, identity changes, completion exclusions,
  lending, returns and hand-overs, eBay, and the assistant's limits. A refusal is a 403 with a
  plain sentence.
- **The assistant keeps to the same rights:** a member's tool list has no `add_to_wanted`, and
  running it as a member is refused (test), since a tool list is a hint, not a boundary.
- **Mark's hard-coded id goes.** The people who keep the shelves are the admins and anyone with
  `keeps_shelves`. A disc added by someone who is not an admin pushes the admins (as now: Mark
  adds, Craig is told). Want questions go to a non-admin who keeps the shelves (Mark), else the
  admin; assigning or reassigning a question to a member is refused, except their own diary
  questions. A test fails if the id appears outside that migration and the test fixtures.
- **The web shows a member only what they can do:** no Add a disc (navigation, shortcuts,
  command palette), copy editor, Move discs, binning, want edits, lending, completion
  exclusions or identity actions; a page a member cannot use goes to Unauthorised. The setup
  wizard's words fit a member. `userRoleSchema` gains `member` in this batch, before any member
  exists.
- **Mark's rights do not change,** route by route (a test lists them), and Mark's browser flows
  pass as before.
- **End-to-end:** the suite seeds a third person, a member, with a PIN. In all three browsers the
  member starts a movie night and proposes a cinema trip, sees no Add a disc, and a direct call
  to edit a disc is refused.
- **Live:** after the merge, read back through the read-only role: `user_role` has `member`,
  Mark alone has `keeps_shelves`, and no profile is a member.

### AJ2 — what a member sees and is sent 🟡

- **A member sees no money:** what was paid, what anything is worth, a want's price limit, deals,
  prices and price history, "What is it worth?", and no eBay or exports. A test plants a
  sentinel price, value, limit and deal, walks every read route a member may call, and fails if
  any appears; a read route missing from its map fails it too, so a new route is considered.
  The assistant's read tools leave money out for a member (test).
- **Pushes go to the people they concern:** a request to borrow → the people who keep the
  shelves, never the asker; an overdue loan → those people and the borrower; price drops, sale
  seasons and release reminders (discs about to go on sale) → full access only; a disc added →
  the admins (AJ1). A member's notification settings show only what they can be sent. Each rule
  has a three-person test.
- **Movie night's Send tonight asks whom to send it to:** a list of people, nobody ticked, sent
  only to those ticked. It sent to everyone, which with two people was the other one.
- **Words for more than two:** "the other person", "both of you", "a two-person movie night",
  the lend button's "The other person gets a notification" and the privacy page's "The other
  person using it" are reworded; nothing on screen assumes exactly two people.
- **End-to-end, three people:** the member asks to borrow a disc; Craig and Mark are told, and
  the member hears nothing of others' requests; the member's settings have no deals or sales
  switches; a night sent to one ticked person reaches only them.

### AJ3 — people in the app 🔴

- **A People screen in the admin tools** lists everyone with role, state (active, paused,
  waiting for setup) and last sign-in. The admin can add a person (a display name; member or
  full access), change member ↔ full access, switch "keeps the shelves" for full access, pause
  and resume, reset a PIN, and set a member's assistant limits within the house maximum. It
  never creates, changes or pauses an admin, and never acts on the signed-in admin. Display
  names stay unique however they are written. Every change is audited.
- **A one-time setup link,** the house standard's single-use activation link: 256 random bits,
  stored only as a SHA-256 digest, used once, expiring after 48 hours, one live link per person
  (a new one revokes the last). It is shown once, with the phone's share sheet and Copy, and
  never again. The token travels in the URL's fragment (`/setup#…`), so it reaches no server
  log, Vercel's included.
- **Using it:** the page names whose account it is, takes a PIN under the existing rules (4–8
  digits, the weak list), signs the person in and opens the setup wizard. A wrong, used,
  expired or revoked link gets one refusal that does not say which. Attempts carry the durable
  limiter by address.
- **Pause** signs the person out at their next request and sends them nothing; **resume** lets
  their PIN work again; **reset** clears the PIN and signs them out everywhere, after a confirm,
  and issues a link.
- **The link table is a credential:** granted to neither role, listed in `CREDENTIAL_TABLES`, and
  proved withheld from the catalogue (`has_table_privilege`). The backup stops if a role can
  read it.
- **Restore runbook:** after a restore, the admin's PIN by `set_pin`, everyone else's by a setup
  link. `set_pin` stays as the fallback.
- **End-to-end, in all three browsers:** Craig adds "Alex" as a member; a second browser opens
  the link, sets a PIN and lands in the setup wizard; Alex starts a movie night and sees no Add a
  disc; the link's second use is refused; Craig pauses Alex, and Alex's next request signs them
  out.

### AJ4 — a new person's watch history, with or without Letterboxd 🟡

Not everyone uses Letterboxd; those who do bring their history in through it (the owner, 14 Dec,
#412). Letterboxd's feed holds a person's last 50 diary entries, so the weekly sync never reaches
a new person's earlier history; today that needs an agent to run `import_watch_history`. A person
without Letterboxd can log a watch only of a film the catalogue already holds: an outside film's
page has Add to Wanted, which members will not have, and no Log a watch, and the assistant's
`log_watch` refuses a film the catalogue lacks.

- **The setup wizard asks whether the person uses Letterboxd, skippable like the alerts step.**
  Yes takes their username, so the weekly sync keeps them current, and offers the export upload
  below; no says how to log watches in the app. Settings → Watch history offers both later. A
  person who says no is never synced, and nothing asks again.
- **Settings → Watch history takes the person's Letterboxd export** (the ZIP, or its
  `diary.csv`), shows the plan (entries, plain, doubtful), and imports at the person's tap: their
  own diary only.
- **Plain lines are written by the importer as the script writes them; doubtful ones become
  that person's diary questions (AI3), after AI5's rules settle what they can.** A second upload,
  or a viewing the weekly sync already wrote, is not written twice.
- **The export reaches neither git nor a log (#161),** and is not kept after the import.
- **Any film can be logged.** An outside film's page gets Log a watch, as a catalogued film's
  page has; the film gets its catalogue row with no copy, as movie nights and the Letterboxd sync
  already give one (#269). The assistant's `log_watch` finds such a film by TMDB search, as
  `add_to_wanted` does (AI45-07), instead of refusing. It adds no copy and changes no count of
  discs.
- **End-to-end:** a member who uses Letterboxd gives their username in the wizard, imports a
  small made-up export, sees the plan, imports, and finds one doubtful line in Needs you; a
  member who does not skips the step, logs a film the catalogue did not hold from its page, and
  finds it in their diary.
