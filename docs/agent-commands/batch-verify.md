# batch-verify

Turn the batch's acceptance criteria into a checklist, then prove each one.

Run all of these, from the repo root, with absolute paths:

```
apps/api/.venv/bin/ruff check apps/api
apps/api/.venv/bin/ruff format --check apps/api
PYTHONPATH=apps/api apps/api/.venv/bin/mypy --config-file apps/api/pyproject.toml apps/api/src
apps/api/.venv/bin/python3.12 -m pytest apps/api/tests
PATH="$HOME/.nvm/versions/node/v20.20.2/bin:$PATH" pnpm -r test
PATH="$HOME/.nvm/versions/node/v20.20.2/bin:$PATH" pnpm --filter @mcu/shared typecheck
PATH="$HOME/.nvm/versions/node/v20.20.2/bin:$PATH" pnpm --filter @mcu/shared build
PATH="$HOME/.nvm/versions/node/v20.20.2/bin:$PATH" pnpm --filter @mcu/web lint
PATH="$HOME/.nvm/versions/node/v20.20.2/bin:$PATH" pnpm --filter @mcu/web typecheck
PATH="$HOME/.nvm/versions/node/v20.20.2/bin:$PATH" pnpm --filter @mcu/web build
```

**For a batch that changes what a screen does, also run the end-to-end suite** (Batch 38,
`apps/e2e/README.md`): `E2E_DATABASE_URL=<a throwaway Postgres> pnpm --filter @mcu/e2e e2e`. Run
`pnpm --filter @mcu/e2e typecheck` first whenever a spec changes: CI's browser job begins with it,
and stops there if it fails (AL2's first run did, after a minute, with no browser opened). It
needs a local throwaway server (pgserver; never Neon) and Playwright's browsers. CI runs it on
pull requests and `main`; it is not part of the quick loop above, and a case that is skipped must
say why.

**Know what this proves.** CI runs pytest against a real Postgres 17 service, proves
`upgrade head` → `downgrade base`, and builds and boots the image Railway deploys (#248), so a
missing database or a broken image can no longer pass silently. `test_derived_field_triggers.py`
runs there with no skips. **On Craig's Mac, run pytest with `env -u DATABASE_URL`:** there is
no local Postgres (STATUS gotcha 15), and the only database URL on the Mac, in
`apps/api/.env.local`, is production's. Never point tests or migrations at it; the
database-backed tests and migration changes are proved by CI, and the report says so. A cloud
session has its own throwaway Postgres (`AGENTS.md`, "Cloud sessions"). The commands above do **not**
run the web bundle they build in a browser: a green web job is not evidence the app runs. The
end-to-end job does.

`pnpm -r test`, not `--filter @mcu/web test` — the filtered form never runs
`packages/shared`.

For frontend-visible batches, open the app and record what you actually looked at.

**Any batch whose acceptance names what a person sees reads a phone-width screenshot before
close-out** (AS3, UX62-01: twice a fix to Deals was closed out on stored rows while the phone
showed grey tiles). Picture the screen on the harness with `phoneShots()` (`apps/e2e/support/phone.ts`):
390 × 844, light and dark, saved to the gitignored `apps/e2e/screenshots/`. Open each PNG
(the Read tool shows it) and say in the close-out what it shows. Harness data only, never live
data; a real phone is still the owner's (`OWNER-ACTIONS.md`).

Report pass/fail **by acceptance criterion**, with the exact remaining gaps. If everything
is green, `phase-closeout` follows automatically (`DECISIONS.md` #24) — including the push
that deploys. If anything is red, or the batch touched hosting/credentials or performed a
destructive operation, stop here and report instead.
