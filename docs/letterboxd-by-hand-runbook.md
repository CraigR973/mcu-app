# A new person's Letterboxd history, fetched by hand (#421)

**The app never scrapes Letterboxd (#161).** A new person's full history is fetched once, by a
session in Claude's built-in browser, as the owner's and Mark's were on 15 Sep (#160), then
brought in through the app's own file import. Letterboxd's terms (last updated December 2026)
forbid automated collection from the site; the owner chose this knowing that, and accepts the
risk (#421). About 30 minutes a person. Afterwards the weekly sync keeps them current from their
public feed.

## Before you start

- The person has been added (admin tools → People), finished setup, and gave their Letterboxd
  username in the setup wizard. **That username is their consent: fetch nobody else's diary.**
- The owner has said go for this person, in the chat.
- Read the username through the read-only role (`CLAUDE.md`, Cloud sessions):

  ```
  NEON_READONLY_URL="$(cat ~/.mcu-secrets/neon_readonly_url)" PYTHONPATH=apps/api \
    apps/api/.venv/bin/python3.12 -m src.scripts.live_sql \
    "SELECT display_name, letterboxd_username FROM profiles WHERE letterboxd_username IS NOT NULL"
  ```

## Fetch, once

1. Open `https://letterboxd.com/<username>/films/diary/` in the built-in browser. **If any
   challenge appears (a CAPTCHA, a "checking your browser" page), stop and tell the owner.
   Never attempt one.** On 15 Sep none appeared.
2. From that page, fetch each diary page (`/<username>/films/diary/page/<n>/`) in turn,
   same-origin, **at least 350 ms apart**, until a page has no entries. One pass: never fetch a
   whole diary again to check it.
3. Read each entry row: the day watched, the film's slug, title and year, the rating (stars as
   a number from 0.5 to 5, blank if none), whether it is a rewatch, and the row's viewing id
   (`data-viewing-id` on 15 Sep). Confirm each field on page 1 before fetching the rest: the
   page's layout may have moved since September.
4. Check before writing: every page from the first to the last was read, every viewing id is
   distinct, and no field is blank except Rating.

## Write the file

5. Save `.letterboxd-export/<name>-diary.csv` (gitignored) with the header
   `WatchedDate,Slug,Name,Year,Rating,Rewatch,ViewingId`: `WatchedDate` as `YYYY-MM-DD`,
   `Rewatch` as `Yes` or blank. It is personal data: never commit it, paste it into a chat or
   print its rows into a log (#161).

## Plan, then apply at the owner's word

6. Run `plan`, exactly as `src/scripts/import_watch_history.py`'s docstring shows, with
   `--user <display name>`. It writes nothing to the database.
7. Settle the doubtful entries by rule first (#407), then show the owner the counts (watches to
   write, films to add, doubtful left) and ask only about what no rule settles.
8. Run `apply` at the owner's word, at the plan's exact counts. Re-running is safe: every watch
   carries its viewing id, so none is written twice, and the weekly sync shares that key.
9. Keep the plan file in `.letterboxd-export/`: it lists every viewing written, which is the
   undo.
10. **Then delete the intermediates (AS6, PV59-04).** Once `apply` has run and its counts are read
    back, keep only the plan file `apply --plan` was given (`<name>-backfill.json` in the
    script's example) and delete every other file this fetch made for the person: the fetched
    diary and its normalised or settled copies, earlier plans that were not applied, the doubtful
    lists, any review plan, and the fetch target (which holds their name and username). They are
    full copies of a friend's diary that the app no longer needs, and the Privacy page says only
    the plan is kept.
11. **If the person later leaves** (People → Remove and erase, at the owner's word), delete their
    plan file too: it is the undo of a history that no longer exists.

## Not part of this

- The setup wizard and Settings → Watch history still offer Letterboxd's own export, for anyone
  who would rather bring it themselves. That route has only ever read a January 2023 export
  (D55-03).
- Nothing here runs inside the product, on a schedule, or from the server.
