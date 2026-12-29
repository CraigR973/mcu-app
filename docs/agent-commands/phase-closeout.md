# phase-closeout

Close out a batch. **This runs automatically once the gate is green** — see `DECISIONS.md`
#24, which superseded #13 on 2026-09-07. `/phase-closeout <ids>` runs the same procedure on
demand. **Pushing `main` deploys to production**, so this ships without a second prompt.

**Do not close out** — stop and report instead — if the batch touched **hosting or
credentials** (Railway variables/domains, Vercel env/domains, Neon, `.railway/railway.ts`)
or performed a **destructive data or history operation**. Those stay explicit.

## Before every push to `main`: the job windows

Every push to `main` redeploys all five Railway jobs, and a job whose redeploy is under way at
its time is skipped with no log line (`STATUS.md` gotcha 38). So **each push to `main` is run
joined to the check, in one command**: the merge, the docs push, and any other. `gh pr merge`
is a push.

```
scripts/push-window.sh && git push origin main
scripts/push-window.sh && gh pr merge <number> --merge
```

- **Exit 1:** a job is due, and nothing was pushed. It names the next clear minute (UTC): wait
  for it, then run the same command again. Windows run into one another, so wait for the minute
  it names, not for the job's time plus ten.
- **Exit 2:** it could not tell. Fix the script; never push around it.
- **Run it at the moment of the push.** A check made before a wait for CI says nothing about now.
- **A new or changed `cronSchedule`** in `.railway/railway.ts` needs its line in the script, or
  `apps/api/tests/test_push_window.py` fails.

1. Confirm the gate is green (`batch-verify.md`) from a clean tree, every acceptance
   criterion is met criterion-by-criterion, and the working tree holds nothing beyond this
   batch. A red or unrun gate stops the close-out.
2. Confirm `main` was green before the batch began. A pre-existing red is fixed on its own
   `fix/` branch and closed out first, never folded into the batch.
3. Stage the batch's files **explicitly** — never `git add .` or `git add -A`.
4. Commit with a Conventional Commit message.
5. Push the branch. Poll CI with `gh run list --limit 1` / `gh run view <id> --log-failed`
   until it completes. Do not foreground-poll in a tight loop.
6. Fix any CI failure, then re-push and re-poll. Never reach green by weakening the gate.
7. Merge to `main` (`git checkout main && git merge --ff-only <branch>`) and **push `main`**,
   or merge the pull request with `gh pr merge`: either way behind
   `scripts/push-window.sh &&` ("Before every push to `main`", above).
   Merging locally without pushing deploys nothing — that mistake cost Batch 2 a failed
   deploy against the previous commit.
8. **Verify the deploy.** Wait for Railway, then confirm production `/api/v1/health` reports
   the **merged commit SHA** and `/api/v1/health/ready` reports `db: ok`. Not merely HTTP
   200. If the SHA does not match, that is a failure to report, not to retry silently.
   **Two more checks since Batch X8 (DS44-04):** every other field of `/api/v1/health/ready`
   (`push`, `ai`, `ebay`, `tmdb`, `brave`) reads `configured`, and the web's
   `https://mcu-app-fawn.vercel.app/version.json` reports the same merged commit as the API,
   so a Vercel build that failed after the merge, leaving the web a commit behind, is seen
   here. (Vercel builds every merge to `main`, docs ones included: on 13 Oct the bundle
   carried the close-out merge `ce8e437`.)

   ```
   curl -s https://api-production-a8fe.up.railway.app/api/v1/health/ready
   curl -s https://mcu-app-fawn.vercel.app/version.json
   ```
9. Strike the batch's row in `docs/phase-batches.md` — strike the cells through, set status
   to **shipped**, and fill the Result column **including the merge SHA**. Then update the
   batch's rows in `ARCHITECTURE.md`'s **§17 reconciliation table**: grep for
   `^| <n> | <decision name>` and rewrite the Status cell, naming what shipped and, just as
   importantly, **which acceptance criteria are still unmet and who owns them**. Bump the
   table's `Status, YYYY-MM-DD` header. **Do not read `ARCHITECTURE.md` whole.**

   *This step used to say "tick the `**Phase X.Y: ...**` heading in the roadmap doc". Those
   headings stopped existing when Batch 10 removed §16, so the step became a silent no-op
   and eight consecutive close-outs skipped it — leaving nine §17 rows reading "Not yet
   built" for work that had shipped. §17 is now the thing to update.*
10. Update `STATUS.md` — overwrite the "Now" block, prepend a dated line to the "Log". An entry
    that leaves Now goes, word for word, to the top of `docs/status-archive.md` (#472).
    Append to `DECISIONS.md` only if a durable decision was made.

    *"The Now block" means `## Now` up to the next heading — **not** everything before
    `## Log`.* `## Next` and `## Gotchas` sit between them, and the gotchas are cited by
    number from code comments across the repo (`gotcha 15`, `gotcha 21`, `gotcha 24`,
    `gotcha 26`). Batch 28's close-out spliced from `## Now` to `## Log` and deleted both
    sections — 451 lines — leaving those references pointing at nothing; restored in
    `cdb7def`. Check `grep -n '^## ' STATUS.md` after editing: it must still list
    **Now, Next, Gotchas, Log**.
11. Commit the docs, push `main` (`scripts/push-window.sh && git push origin main`), and **wait for `main`'s runs on the merge and on that
    commit**: they are the next batch's condition 4. A red one is fixed first, on its own
    `fix/` branch (#377: on 13 Nov a red close-out run went unread and AF3 began on it).
12. Report what shipped, and **every failure encountered on the way** — including ones fixed
    on the first attempt.
