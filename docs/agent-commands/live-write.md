# live-write

Change live data by hand, through the one audited way (AS11, DS57-04, `DECISIONS.md` #461). Use it
for every write to the live database that is not the app or a scheduled job doing its own work. A
write still needs the owner's word (`AGENTS.md`, "Still explicit"): this makes the word, the way
back and the record certain, not optional.

```
 the step (src/live_steps/<name>.py)
    │  plan   read-only: rows, counts, hash, and the snapshot file
    ▼
 the owner's word on those counts and that hash
    │  a backup under 24 hours old, or the snapshot
    ▼
 apply    one transaction: read the plan again ─ refuse any difference ─ write
          ─ check it wrote the plan and nothing else ─ one audit row ─ commit
    ▼
 read back
```

## 1. Write the step

One module, `apps/api/src/live_steps/<name>.py`, that defines `STEP`. It ships in the batch's
pull request with its tests, because the write runs the deployed code. Nothing else changes: no
list to join, no edit to the wrapper (`src/services/live_write.py`, whose docstrings are the
reference). Two forms:

- **Rows and values.** `read` returns a `Change(table, key, {column: value}, label)` for each row
  (`None` in place of the values deletes it). The wrapper writes them.

  ```python
  async def read(db, run):
      discs = await discs_whose_box_disagrees(db)
      return [Change("collection_items", d.id, {"release_label": None}, d.title) for d in discs]

  STEP = Step("as8-box-labels", "Clear the label of discs whose box disagrees", read,
              also={"movies": "its derived fields, by a trigger"})
  ```

- **The app's own code.** `Step.through_the_app(name, what, act, also)`, where `act(db, run)` calls
  the service the screen calls. The dry run calls it on a session that sends nothing and reports
  what it would have sent. Code that sends its own UPDATE or DELETE is refused in the dry run: give
  that step a `read` beside its `write`.

Rules for a step:

- Stamp rows with `run.now` and name `run.admin` as the person; both are the wrapper's.
- `also` names each table written as a consequence. Any `collection_items` row rewrites its film,
  so it needs `movies`. An unnamed table refuses the write.
- Leave out rows that are already right. Give a new row a fixed id (`uuid5`) if it must be
  possible to put it back.
- No connection of its own, no push, no request outside that changes anything: a refused write
  must leave no trace.
- A test runs `plan` and `apply` on it (`tests/test_live_write.py` shows how).

## 2. Dry run

On the Mac, as the read-only role. Keep the file outside the repository, which is public: it holds
the rows as they stand.

```bash
DATABASE_URL="$(<"$HOME/.mcu-secrets/neon_readonly_url")" PYTHONPATH=apps/api apps/api/.venv/bin/python3.12 -m src.scripts.live_write plan <name> --out ~/.mcu-live-writes/<date>-<name>.json
```

`<name>` is the step's file name without `.py`, underscores and all (`as8_box_labels`); the step's
own name, with hyphens, is refused. It prints the counts, up to 40 rows, the last backup's age, the
hash and the file's SHA-256.

## 3. The owner's word

Give the owner the counts, a sample of the rows and the hash, and ask. A word given at other counts
does not cover these: ask again. Keep the words as they were said, for the audit row.

## 4. A way back

- **A backup under 24 hours old.** If there is none, run the Backup workflow by hand, with its
  drill (about two minutes; ask for it in the same word). Use it for a write that touches many
  tables.
- **Or the snapshot**, the file step 2 saved. Enough when the rows in it are all that changes. The
  container's disk goes at the next deploy, so **the copy to keep is the Mac's**, for 90 days, like
  a backup. The same plan saves the same bytes anywhere, so step 5 makes its own copy inside the
  container, and the SHA-256 on the audit row is the Mac's file's too: compare them.
  **A snapshot of a person's own rows** (their diary, their profile) is a copy of their data the
  Privacy page does not list: say so there before such a step ships, and delete it if they leave.

## 5. Apply

Inside the live API container (`railway ssh --service api`), where the code is the deployed one:

```bash
python -m src.scripts.live_write apply <name> --rows <N> --hash <hash> --words "<what the owner said>"
```

Sent as one command (`railway ssh --service api "…"`), it passes through the container's shell:
quote the owner's words for it (Python's `shlex.join`), and try the quoting on a harmless command.

**A machine that has never connected refuses the server** ("Host key verification failed"). Railway
publishes no fingerprint. On 27 Dec 2026 `ssh.railway.com` showed the ED25519 key
`SHA256:+S1xg92FrnHz6pY3bpkmh1OGtWQGNANXilPzlxA7B1g`, the one six unrelated public repositories pin
(#464): compare before accepting it, and never turn the check off.

With the snapshot in place of a backup, save it there first and add `--snapshot`:

```bash
python -m src.scripts.live_write plan <name> --out /tmp/<date>-<name>.json
```

**It refuses, writing nothing and exiting 3, when:** the count or the hash is not the approved one;
there are no words; the last backup failed, is 24 hours old or more, or is dated in the future, and
no snapshot is given; the snapshot is not of these very rows; the plan was applied before; another
live write is running; somebody changed a row meanwhile; the code is not a deployed copy; or what
was written is not the plan. A new dry run and a new word follow a changed plan; never work round a
refusal. Exit 4 means the connection failed at the commit: look for the hash on the Audit log.

## 6. Read back

Through the read-only role (`src.scripts.live_sql`): the rows, and the audit row
(`target_table = 'live_writes'`). The owner sees it on the Audit log screen. Record both in the
batch's decision.

## Putting a write back

From its snapshot. It is a live write like any other: a dry run, the owner's word, an apply.

```bash
python -m src.scripts.live_write plan --put-back <file> --out <another file>
python -m src.scripts.live_write apply --put-back <file> --rows <N> --hash <hash> --words "<…>"
```

It refuses when a row was changed after the write, so a later change is never lost. To redo a write
that was put back, put the putting-back back. A row added under a random id is not in a snapshot by
name, and derived tables (`also`) are rebuilt by their own triggers. For anything wider, the backup
and `docs/restore-runbook.md`.
