# @mcu/e2e — the end-to-end suite (Batch 38, Phase 13.10)

The built web bundle, in Chromium, Firefox and WebKit, against the real API on a real Postgres,
with **every outside service faked**; plus the five cron jobs run the way Railway runs them.
`DECISIONS.md` #285 records why it is shaped like this.

```
 Playwright (chromium · firefox · webkit · jobs; one worker, no retries)
    │ browser ─► vite preview  http://localhost:4173   the production build, VITE_API_URL=http://127.0.0.1:8000
    │                          (two origins, as Vercel and Railway are; never the dev proxy)
    ▼
 API  http://127.0.0.1:8000    uvicorn, cwd = apps/e2e/.run (no .env there to read); never closes an idle connection (#404)
    │ every outbound call ─►  sitecustomize ─► apps/api/tests/outside_world (the fake world)
    ▼
 a throwaway Postgres          CI: the service container · Mac: pgserver (below)
```

## Run it

You need a **throwaway** Postgres server and nothing else outside the repo. Never Neon, Railway
or production: the harness refuses a URL that looks hosted, and the fake world refuses to arm
against one.

**Since migration 077 (AE7, #355) the server needs Postgres's `pg_trgm` and `unaccent`
extensions**, which search depends on. CI's service container has both. pgserver, below, ships
neither; `scripts/pgserver-extensions.sh` builds both into it (#370). Run it once, and again
after any rebuild of the API venv, which removes them.

**On Craig's Mac (Apple M6, 12 cores, since 27 Dec 2026)** a full Chromium run took 6.4 minutes on
29 Dec, and all 170 of its cases passed. WebKit runs there too, but a full-length run can stall: a
new window's first page stays blank and sends no request, so 2 to 4 of about 169 cases time out
(seen five times over on 28 Dec, with and without the change under test). The same cases pass on
their own, and CI has not shown it. Firefox did not start from an agent's shell on 29 Dec: macOS refused it a
sandbox step, which nobody has looked into. **So run the cases you touch locally; CI's run is the
record.**

```bash
# once per sitting: a local server (pgserver is in the API venv); keep the path short
mkdir -p scratchpad   # a fresh checkout or worktree has none
apps/api/.venv/bin/python3.12 -c "import pgserver,pathlib; s=pgserver.get_server(pathlib.Path('scratchpad/e2e-pgdata'), cleanup_mode=None); print(s.get_uri('postgres'))"

export E2E_DATABASE_URL='<that URL>'          # CI: postgresql://postgres:postgres@localhost:5432/postgres
scripts/with-node.sh pnpm --filter @mcu/e2e e2e                    # all four projects, one after the other
scripts/with-node.sh pnpm --filter @mcu/e2e e2e chromium           # one browser
scripts/with-node.sh pnpm --filter @mcu/e2e e2e jobs               # the cron jobs, and the harness's own check
scripts/with-node.sh pnpm --filter @mcu/e2e exec playwright test --project=chromium specs/scan.spec.ts   # one file
```

Browsers come from Playwright 1.60.0 (`scripts/with-node.sh pnpm --filter @mcu/e2e exec playwright
install chromium firefox webkit`, once). `E2E_SKIP_BUILD=1` reuses the last bundle;
`E2E_RESEED=1` rebuilds the seeded database; `E2E_VERBOSE=1` prints every Python job's output;
`E2E_PROBE_DIR=<dir>` makes a `probe(page, name)` call in a case save what the page says (a no-op
otherwise).

Each project starts from a fresh copy of one seeded database, so the order of cases is free.
The seed is rebuilt whenever the migrations, the seed scripts or the fake world change.

## What runs where

| Project | Cases |
|---|---|
| `chromium`, `firefox`, `webkit` | login · import (the CLI, then the screens) · search · add via barcode · shop price alert and eBay alert · chat · movie night · offline replay and cross-origin worker · version drift and a missing chunk · box sets, smart collections, photos, eBay accounts · Tell Craig and the Archive's first screen |
| `jobs` | `daily_scrape`, `run_reminders`, `spec_backfill`, `ebay_watch`, `value_collection`, each as `python -m src.scripts.<job>`; and `harness.spec.ts`, which holds the harness's API to keeping an idle connection open (#404) |

## The fake outside world

`apps/api/tests/outside_world/` answers TMDB, eBay (Browse, OAuth, Trading), Brave, Blu-ray.com,
the shops, the model (the real streaming format, through the real SDK) and the push services
(it decrypts what the app sent, with the subscription's private key). It is armed by
`apps/e2e/fakes/sitecustomize.py` in every Python process the harness starts, and it **fails
closed**: a host it does not know fails the call and is logged; a name lookup or a socket to
another machine is refused; a failure to arm ends the process. Both HTTP libraries in the
process are covered (`httpx`, and the `httpx2` the `anthropic` SDK brings: patching only the
first once let one request reach api.anthropic.com).
`apps/api/tests/test_outside_world.py` pins all of this.

A case tells the fake what to say with `world.setScenario({...})` (cleared before every case)
and reads what the app asked with `world.calls(host)` and `pushesTo(device)`. Any call to an
unfaked host, or to a path on a faked host nobody wrote, fails the case that caused it.

## Rules for adding a case

- Roles and labels, not test ids. Seed through the app's own paths (the import CLI, its
  endpoints), never a shared live fixture and never a direct insert except what a case must
  reset.
- **No retries, no loosened assertions to reach green.** A flaky case is a defect.
- A skip must say why, in the report: `test.skip(condition, 'reason')`. Firefox has no Web
  Speech API, so dictation is skipped there on purpose and visibly. Under Playwright's WebKit two
  cases are skipped for reasons recorded in `DECISIONS.md` #285 (the replayed write's lost answer,
  and the live match on an open page). Any other skip is a defect.
- Wait for the state you need (`expect.poll`, a visible element), never for a time. Let a screen
  finish loading before leaving it.
- **Scroll with the wheel after Back** (`wheelTo`, `support/scroll-place.ts`, #471). A click scrolls to
  its target by itself, and for 400 ms after Back the app undoes that: only a wheel, a touch or a key
  ends its hold on the place it put back.
- **A machine's WebKit can lack a speech engine** (#471): 1 browser job in 32, on every page. The
  dictation case then prints a line and supplies a stand-in; that is not a skip.
- **A page is never left mid-load** (`support/settle.ts`, `DECISIONS.md` #367, #471). WebKit cancels
  everything a page has in flight the moment a navigation starts, and the page meets each
  cancelled load as a failure: a save that never lands, a lazy chunk the app answers by reloading
  over the case's own navigation, or WebKit failing the navigation itself ("WebKit encountered an
  internal error"). So `goto` and `reload`, on any page from `signedIn`, `page` or `context`,
  first wait until nothing is in flight and nothing has started for 500 ms. A fetch counts once
  its answer arrives (Chromium reports a fetch's end only when the page reads its body), and so
  does an answer from the service worker's cache. `goBack` and `goForward` are left alone: here
  they move within the page, which cancels nothing. A context a case makes itself calls
  `settleEveryPage(context)`. A page still loading after 15 s fails the case, naming what it was
  waiting on, so a case that holds a request at its route holds only the screen it is about. This
  is not a reason to stop waiting for what a case needs: a save has landed when the screen shows
  the server's answer.
- Cases that are not about the service worker run without one (`signedIn(person)`); ask for it
  with `signedIn(person, { worker: true })` and wait for it to take control.
- **A case that checks where Back lands reads the place at the tap** (`support/scroll-place.ts`,
  `DECISIONS.md` #379), not before the click: Playwright scrolls a target that moved while it
  waited into view again before tapping, so a place read first can be one the page has already
  left. Such a case draws its posters (`posters()` in `support/cinema-view.ts`): the fake world
  has none, and in WebKit a picture that is not the shared `Poster` (which holds its box, #467)
  moves what is around it as it fails.
- **The harness's own requests reuse idle connections** (Node's `fetch` in a case or fixture,
  `route.fetch`, `page.request`), and unlike a browser they never send a request again when it
  meets a connection the server has just closed: it fails with `ECONNRESET`. So the harness's API
  never closes an idle connection during a run (`DECISIONS.md` #404); keep it that way. The web
  origin (`vite preview`) still closes one after five idle seconds, so a case that sends more than
  one Node-side request there can meet the same failure.

## The close-out screenshot (AS3)

`phoneShots()` in `support/phone.ts` opens a screen as one of the harness's people at 390 × 844,
in the light theme and then the dark one (set in the app's own storage, as the app sets it: the
app is dark by default whatever the browser prefers), and saves
`screenshots/<screen>-<theme>-390x844.png` (gitignored; also attached to the report). `more: n`
takes n more, each a screen further down the app's own scrolling panel, because `fullPage`
stops at the viewport here. `batch-verify.md` asks for one before any close-out whose acceptance
names what a person sees. `specs/as3.spec.ts` is the first: Deals, seeded by the app's own sale
check reading the fake shop's sale page (`"sales"` in the scenario, `outside_world/shops.py`).

## What this suite cannot prove

Reading a barcode from a real camera, the tap on a real push notification, speech recognition
(no microphone), and a real phone's behaviour. Those stay on `OWNER-ACTIONS.md`.
