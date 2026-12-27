# Restoring the database from the weekly copy

Batch X4 (DS44-03, #257, #268). Neon's free plan can undo a mistake only within six hours.
Past that, this is the way back: the weekly encrypted copy GitHub Actions keeps, restored into
a **new Neon branch**, checked, and only then switched to.

**Copies are kept by kind (AS11, #461): the newest 8 scheduled ones, which reach back about six
weeks (five to seven, since the monthly drill's copy is one of the eight), and the newest 3 run
by hand; none past 90 days.**

**Never restore over the live database.** A restore that goes wrong on a branch costs
nothing; the live database stays as it was until the switch.

## What a copy holds, and what a restore therefore costs

Every table, as of the copy's moment (Sundays 03:30 UTC; the 1st of the month too), except
credentials, which the backup role cannot read:

| Not in the copy | So after a restore |
|---|---|
| PIN hashes | Everyone is signed out. Craig sets his own PIN with `set_pin`, then sends everyone else a setup link from People (step 6) |
| Setup links (`setup_links`, AJ3) | A link not yet used stops working: People makes a new one |
| Refresh tokens | Both phones ask to sign in again |
| Push devices | Each phone asks for notifications again: Settings → turn them on |
| Calendar-feed tokens | The calendar subscription link changes: Settings gives the new one |
| eBay sign-in (`ebay_accounts`) | Connect eBay again (`OWNER-ACTIONS.md` 29) |
| Movie-night invite links | New ones are issued; old links stop working |
| Rate-limit counters | Reset, which is harmless |

Anything written after the copy's moment is lost; the manifest says when that was.

## Steps

You need: the Mac, `age` (`~/.local/bin/age`), the private key
(`~/.mcu-secrets/backup-age-key.txt`, and its copy in Apple Passwords, below), and the Neon
console. Each command is one line; never `cd` into `apps/api` (autoenv prints its secrets).

**No key file?** On a new or wiped Mac, rebuild it from Apple Passwords first. Its copy is the
password of the `mcu-backup.local` entry: the key line alone, since a password field keeps one
line exactly (the file's two `#` lines were only labels). Copy that password, then, from the repo
folder:

```bash
(umask 077; set -C; mkdir -p ~/.mcu-secrets && { pbpaste; echo; } > ~/.mcu-secrets/backup-age-key.txt); pbcopy < /dev/null; [ "$(~/.local/bin/age-keygen -y ~/.mcu-secrets/backup-age-key.txt)" = "$(grep '^age1' .github/backup-age-recipient.txt)" ] && echo "key matches the backups" || echo "key does NOT match the backups"
```

It never overwrites a key file that exists, and it clears the clipboard. "key matches the backups"
means the file is the private half of `.github/backup-age-recipient.txt`, which every weekly copy
is encrypted to. On "does NOT match", delete the file it just made and copy the password again.
On a new Mac, install `age` and `age-keygen` at `~/.local/bin` first
(github.com/FiloSottile/age/releases). Tested 5 Dec against throwaway folders: the rebuilt key
decrypts data sent to the backups' key, a second run leaves the file untouched, and a wrong or
empty clipboard says "does NOT match".

1. **Pick the copy.** GitHub → Actions → Backup: the newest green run from before the
   mistake that still has its artifact. Download its artifact (`db-backup-<date>-<run>`):

   ```bash
   gh run download <run-id> -R CraigR973/mcu-app -D ~/restore
   ```

2. **Decrypt it** (the artifact holds one `.age` file):

   ```bash
   mkdir -p ~/restore/copy && ~/.local/bin/age -d -i ~/.mcu-secrets/backup-age-key.txt ~/restore/db-backup-*/*.tar.gz.age | tar -xz -C ~/restore/copy
   ```

   `~/restore/copy/manifest.json` names the migration it was taken at and each table's
   rows.

3. **Make a branch to restore into.** Neon console → Branches → New branch from `main`
   (current data), named `restore-<date>`. Copy its **direct** connection string (connection
   pooling off) as the owner. Then, on that branch only, in the SQL Editor:
   `DROP SCHEMA public CASCADE; CREATE SCHEMA public;`. Check the editor says the branch,
   not `main`, before running it.

4. **Restore and check.** The address goes in an environment variable, never on the command
   line:

   ```bash
   read -rs RESTORE_DATABASE_URL && export RESTORE_DATABASE_URL
   ```

   ```bash
   PYTHONPATH=/Users/craigrobinson/mcu_app/apps/api /Users/craigrobinson/mcu_app/apps/api/.venv/bin/python3.12 -m src.scripts.backup restore --from ~/restore/copy
   ```

   It migrates the branch to the copy's migration, loads every table, and ends with
   "every table's rows match the copy", or names the tables that differ and changes nothing.

   **Two Postgres extensions come with the migrations** (AE7, #355): from migration 077 on, the
   migration creates `pg_trgm` and `unaccent`, which search depends on. A Neon branch offers
   both, and the app's role may create them; a Postgres without them stops at migration 077.

5. **Switch to it.** Either point every Railway service's `DATABASE_URL` at the branch's
   pooled address (`api` and each `cron-*`), or use Neon's restore of `main` from the branch
   if the console offers it, which keeps the address. Both are hosting changes, so Craig's.
   The next deploy runs any newer migrations against it.

6. **Sign-in, then the rest.** Set the admin's PIN against the restored database, with
   `DATABASE_URL` exported the same way as in step 4:

   ```bash
   PYTHONPATH=/Users/craigrobinson/mcu_app/apps/api /Users/craigrobinson/mcu_app/apps/api/.venv/bin/python3.12 -m src.scripts.set_pin Craig
   ```

   Then Craig signs in, opens Admin → People, where everyone else shows as Waiting for setup
   (no PIN came back), and presses New setup link on each: each person gets a one-time link
   to choose their own PIN, as when they were added (AJ3, #411). `set_pin` still works for
   anyone, as the fallback: for someone with no phone to send a link to, say. Then on each
   phone: sign in, turn notifications on, and, for Craig, Connect eBay.

7. **Tidy up.** Delete the decrypted copy, and the branch once it is no longer needed:

   ```bash
   rm -rf ~/restore
   ```

## The monthly drill

The backup run on the 1st of each month restores the copy it has just taken into a throwaway
Postgres on the runner and compares every table's rows with the manifest, and fails if the
copy is not at the code's newest migration. A failure fails the run, which GitHub emails.
It restores the copy before encryption, because the runner never holds the private key; the
key itself was checked once on 14 Oct by decrypting the first artifact on the Mac.
