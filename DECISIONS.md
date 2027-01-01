# DECISIONS — MCU App

Append-only. Each entry: the decision + *why*. Don't re-litigate a settled decision —
if you change course, add a new entry that supersedes the old one.
(See `AGENTS.md` for conventions, `STATUS.md` for current state.)

Entries 1–8 were reconstructed on 2026-09-07 from `session-log.md.txt`, the migrations
and git history, and are dated to when the choice was actually made. Entries 9+ are
contemporaneous.

---

### 2026-04-20 — Stack and shape

1. **Monorepo: `apps/api` + `apps/web` + `packages/shared`, FastAPI + React 18 + Vite +
   Tailwind + shadcn/ui on Supabase Postgres.** *Why:* matches the shape used across
   Craig's other apps, so tooling, CI and deploy knowledge transfer between them.

### 2026-04-22 — Auth

2. **Supabase Auth with a `profiles.role` column for admin/viewer.** *Why:* Supabase was
   already the database, so its auth came free rather than needing a login to be built.
   *Superseded by #11.*

### 2026-04-25 — Schema

3. **Alembic lives under `apps/api/migrations`, not at the repo root.** *Why:* it kept
   the Python tooling together. *Consequence, discovered 2026-09-07:* it diverges from
   every sibling project, and `migrations/001_profiles.sql` at the repo root sits outside
   the chain, so no single command builds the schema from scratch and
   `alembic downgrade base` does not fully reverse. Revisit on the re-scaffold.

4. **The whole roadmap's schema was created up front — 25 tables across 17 migrations,
   covering stages 4–11.** *Why:* Phases 1.2/1.3 were written as "create the remaining
   tables" so later stages wouldn't need migrations. *Consequence:* ~22 tables exist for
   features that were never built and may never be. Part D decides which survive.

5. **`admin_actions.target_id` is TEXT, not a foreign key.** *Why:* an audit log has to
   survive deletion of the row it describes. A FK would either block the delete or
   cascade the evidence away.

6. **`notification_preferences.user_id` is both primary key and foreign key.** *Why:*
   exactly one row per user; a surrogate key would allow a second row that means nothing.

### 2026-04-26 — Derived fields

7. **Derived movie fields are recalculated by Postgres triggers, not in Python**
   (`0015_derived_field_triggers.py`). *Why:* the values must stay correct regardless of
   which code path writes, including the bulk import and any future direct SQL.
   *Mechanism worth remembering:* `collection_items_recalc_movie()` fires AFTER
   INSERT/UPDATE/DELETE and handles UPDATE's `movie_id` change by recalculating both NEW
   and OLD. Soft deletes ride the UPDATE branch, because the existing BEFORE DELETE
   trigger converts DELETE into an UPDATE of `deleted_at`.

### 2026-04-29 — Frontend

8. **View mode and column selection persist to `localStorage`**
   (`mcu:view-mode`, `mcu:list-columns`) rather than to the user's profile. *Why:* it is
   a per-device display preference, not user data — a phone and a desktop should be able
   to disagree.

---

### 2026-09-07 — Batch: cross-project review

9. **Deployment is a goal, and the roadmap is re-sequenced around reaching it.** *Why:*
   the app has never been deployed and has no deploy configuration at all. Everything
   built so far exists only on Craig's machine, which means none of it has been tested by
   the one person it is for.

10. **The app is re-scaffolded onto `app-starter`, in this repo, on a branch, bottom-up
    — not retrofitted in place, and not rebuilt as a fresh clone.** *Why:* the deciding
    factor is deployment, not code quality. The deploy spine interlocks — Dockerfile →
    `alembic upgrade head` on boot → healthcheck exposing the commit SHA → fail-closed
    config → CI proving the migration chain reverses — and cannot be added a piece at a
    time. Excluding migrations and tests the app is ~1,657 lines of API source and 3,319
    of web, and 839 of those API lines (the TMDB client, matching engine and spreadsheet
    parser) are framework-independent and port untouched. Sync→async rewrites every
    router regardless, and the auth change is forced regardless, so both may as well land
    in a shell that already works. Order: config/database/models → deploy spine + CI →
    auth → routers → web shell → feature pages, each step independently green.
    *Reversal condition:* if the live Supabase data were irreplaceable this would be
    wrong. It isn't — the parser and matching engine **are** the import pipeline.

11. **Auth becomes display name + PIN + JWT with no public sign-up, taking
    `the-coupon`'s implementation.** Supersedes #2. *Why:* per-request calls to
    `supabase.auth.get_user()` couple every endpoint's latency and availability to
    Supabase's auth service, and admin routes pay two round-trips. Specifically
    the-coupon's, **not** `app-starter`'s: app-starter defines `MAX_FAILED_ATTEMPTS` and
    `LOCKOUT_DURATION` and never enforces them, while its `rate_limit.py` justifies
    in-process counters by citing that non-existent durable guard. the-coupon enforces
    lockout with durable Postgres counters and a separate limiter session, so a failed
    attempt is charged even though the handler's transaction rolls back.
    *Considered and not taken:* `garmin-coach`'s passwordless device tokens, which are
    the newer pattern for a 1–2 user private app. Owner chose PIN.

12. **camelCase JSON and shared-zod response validation; no `{data, meta, errors}`
    envelope.** *Why:* the three are usually bundled but have different price tags.
    camelCase is free — name the Pydantic fields camelCase, as `garmin-coach` does; no
    repo uses an alias generator — and it stops the frontend hand-mapping every field.
    Shared-zod validation is the half that earns its keep, catching wire drift where
    deploy skew actually bites, since the web app deploys ahead of the API on every push.
    The envelope is skipped: 3 of 4 sibling repos don't have one, and this app's genuine
    partial-success cases (bulk import, matching, a future price feed) are batch
    operations that deserve their own shapes rather than taxing every read route.
    *Revisit if* Part D keeps the LLM assistant with tool definitions calling the API — a
    second consumer is when `meta`/`errors` starts paying for itself.

13. **Close-out stays explicit on this project**, following the global default rather
    than overriding it as `the-coupon` and `garmin-coach` do. *Why:* automatic close-out
    is bought by a gate worth trusting, and this repo does not have one — no deploy
    pipeline, no migration check in CI, and the DB-backed tests never run there. Revisit
    once the re-scaffold has landed a real gate.

14. **The house standard is graded by what sibling code does, not what its docs claim.**
    *Why:* `AGENTS.md` in three of the four sibling repos states conventions with no
    implementation behind them — the `{data, meta, errors}` envelope, camelCase JSON,
    `*_utc` columns and shared-schema validation are all asserted in `app-starter` and
    absent from it. A standard transcribed from the prose would have contained four rules
    the reference implementation itself does not follow. See `docs/house-standard.md`.

15. **`app-starter` is the re-scaffold base but not the standard.** *Why:* it was
    distilled from earlier apps and has been overtaken by `garmin-coach`. Its own
    `SKELETON.md` says so: "the original app is the living reference." Corrections applied
    on the way in: the-coupon's durable lockout, its one-command `ci-local.sh` gate and
    `UtcDatetime` wire mechanism, garmin-coach's shared-zod pattern; and its leaked
    identity (`@coach/web`, `coach_test`, `daily-loop` query keys) and dangling references
    (`docs/runbooks/`, a configured-but-absent `e2e/`) stripped.

### 2026-09-07 — Owner override of Part D's drops

16. **Only Phase 9.6 (Voice Output / TTS) is dropped. Every other phase Part D dropped or
    deferred is reinstated.** Supersedes the drop and defer verdicts in
    `docs/part-d-roadmap.md` for: 3.4 · 4.1 · 4.3 · 5.3 · 5.4 · 5.7 · 6.3 · 6.4 · 8.3 ·
    8.4 · 9.5 · 10.1 · 10.2 · 10.3 · 10.4 · 10.5 · 10.6 · 10.7 · 10.8 · 11.2 · 11.6.
    *Why:* owner decision, 2026-09-07. Part D's reasoning was value- and risk-based, and
    the owner weighs the value differently. The analysis stands as recorded; the verdicts
    do not.

    **What does not change, because it is external rather than a judgement call:**

    - **4.1 — eBay sold-listing comps cannot be obtained.** The Marketplace Insights API
      is limited-release and closed to new applicants. Reinstating the phase does not
      create access. It will be built against the **Browse API's active listings**
      instead, and the UI must label the figure as "current asking prices", not "recent
      sold prices" — the two differ materially and conflating them would mislead a
      pricing decision.
    - **3.4 — no public UPC→film dataset exists.** The phase is reinstated and will be
      built as specified (cached mapping → eBay Browse keyword search → manual fallback),
      but expect a low hit rate on first scan of an unknown disc, and wrong-edition
      matches where it does hit. Confirmation UI is mandatory, not optional.
    - **10.2 — correction to Part D.** Gmail restricted scopes are workable indefinitely
      for two named test users on an unverified consent screen; CASA is only triggered by
      going beyond the test-user allowlist. Part D overstated this as a blocker. The real
      cost is faster refresh-token expiry and periodic re-consent, not a paid assessment.

    **Risks accepted by this decision**, recorded so they are not re-litigated later:
    scraper maintenance and ToS exposure (5.3/5.4/5.5); storage of two people's live
    mailbox credentials on an app whose perimeter is only hardened in Batch 3 (10.1);
    and per-scan LLM spend (10.6).

### 2026-09-07 — Batch 2 deployment spine

17. **MCU uses a dedicated Neon project for Postgres and does not use Neon Auth.**
    Supersedes the Supabase database part of #1; the rest of the stack is unchanged.
    *Why:* the old Supabase project is shared with Garmin Coach and is already
    457,026,707 bytes — 91.4% of its 500,000,000-byte free database limit — with Garmin
    timeseries accounting for most of the space. Neon gives MCU its own free Postgres
    capacity without displacing Garmin. Batch 3's display-name + PIN + JWT design remains
    the settled auth model, so Neon Auth would duplicate it. Storage and Realtime remain
    separate future integration decisions; choosing Neon for Postgres does not silently
    choose their replacements.

18. **Railway infrastructure is defined with `.railway/railway.ts`, not
    `railway.toml`.** *Why:* Railway deprecated Config as Code, prevents new services from
    opting into it, and stops reading legacy files on 2026-12-01. The replacement IaC
    format manages the project/service graph and supports a read-only plan before apply.

19. **Schema migrations land with the batch that owns the schema.** Batch 2's `001` is
    an intentionally empty, reversible re-scaffold marker; Batch 3 adds authentication,
    Batch 4 adds movies/credits/collection items and their triggers, and later features
    add their own tables. *Why:* recreating the old app's speculative 25-table schema in a
    baseline would repeat Decision #4's failure and contradict the bottom-up sequence in
    #10. The 13 legacy derived-trigger tests remain present and automatically resume once
    Batch 4's tables exist.

### 2026-09-07 — Batch 2 close-out

20. **The Railway service domain targets the port Railway injects (`8080`), not the
    Dockerfile's `EXPOSE 8000`.** *Why:* Railway sets `PORT` in the container and the
    Dockerfile honours it (`--port ${PORT:-8000}`), so uvicorn binds 8080 in production and
    the `EXPOSE`d 8000 is only the local fallback. Creating the domain with
    `railway domain --port 8000` produced a public **502 "Application failed to respond"
    while the container was entirely healthy** — the internal healthcheck on
    `/api/v1/health/ready` returned 200 throughout. The symptom points at the app and the
    cause is the edge routing, which is why it is written down. Verify a new domain with
    `railway domain list` and confirm the port matches the `Uvicorn running on` line in
    `railway logs -d`.

21. **Vercel deploys from the connected GitHub repository, not from `vercel deploy`
    uploads.** *Why:* a CLI deploy uploads the working tree, which on this repo routinely
    holds untracked working files — the source spreadsheet and the `import_review` /
    `matching_eval` CSVs. Git-connected deploys build exactly what is on `main`, match how
    Railway is wired (`github()` in `.railway/railway.ts`), and give both hosts one trigger.

22. **The production web app is deployed with `VITE_API_URL` only and does not boot until
    Batch 3.** *Why:* `main.tsx` mounts `AuthProvider`, which imports `lib/supabase.ts`,
    which throws at module load without `VITE_SUPABASE_URL` / `VITE_SUPABASE_ANON_KEY`.
    Supplying the legacy Supabase keys would bind a brand-new production deployment to the
    project #17 moved off and Batch 3 deletes, so the deliberate outcome is a served bundle
    that white-screens. Batch 2's acceptance is the API serving its commit SHA; the web
    half is proving the build/host pipeline only. **Batch 3 must set the auth env vars as
    part of its own close-out** — a green Vercel build is not evidence the app runs.

23. **The production front end is `https://mcu-app-fawn.vercel.app`, and that exact origin
    is what `FRONTEND_ORIGIN` must hold.** *Why:* `mcu-app.vercel.app` was already taken by
    an unrelated app ("Marvel Cinematic Unisearch"), so Vercel assigned a suffixed domain.
    Setting `FRONTEND_ORIGIN` to the guessed bare name put a third party's origin on the
    API's CORS allowlist and left our own front end off it — the failure is silent until a
    browser makes a cross-origin call, which nothing did yet because no routes exist beyond
    health. Verify with `vercel inspect <deployment>` and a preflight against the live API,
    not by assuming the project name is the domain. Any future custom domain replaces this
    value; `vercel.json`'s CSP `connect-src` already covers the API via `*.up.railway.app`.

### 2026-09-07 — Close-out becomes automatic

24. **Close-out on this project is now automatic after a green gate. Supersedes #13.**
    Owner decision, 2026-09-07, taken once Batch 2 delivered the three things #13 named as
    missing: a deploy pipeline, a migration check in CI, and DB-backed tests that actually
    run there. MCU now behaves like `the-coupon` and `garmin-coach`.

    **Automatic close-out fires only when all of these hold.** Any one of them failing
    stops the close-out and is reported instead:
    - every `batch-verify.md` command green locally, from a clean tree;
    - every acceptance criterion for the batch demonstrably met, criterion by criterion;
    - the working tree holds nothing beyond this batch;
    - `main` was green before the batch began — a pre-existing red is still fixed on its
      own `fix/` branch first, never folded in;
    - after the merge, production `/api/v1/health` reports the **merged commit SHA** and
      `/api/v1/health/ready` reports `db: ok`.

    **This means a batch now deploys to production without a second confirmation**, because
    pushing `main` is what deploys. That is the intended consequence, matching the other two
    projects.

    **These stay explicit and are never auto-run:**
    - **hosting or credential changes** — Railway variables and domains, Vercel env and
      domains, Neon, or anything that would appear in `.railway/railway.ts`;
    - **destructive data or history operations** — history rewrite, force push, dropping or
      rewriting columns and tables that hold real rows, or re-running the collection import
      over live data;
    - **a red `main`**, per above.

    *Why the exceptions:* the gate proves the code, not the infrastructure around it. It
    cannot catch a wrong `FRONTEND_ORIGIN`, a domain on the wrong port, or an import that
    overwrites 1,866 rows — all three of which are real events from this repo's history,
    the first two from Batch 2's own close-out.

    **Known limits of the gate, carried deliberately.** It does not build the Docker image
    (Railway does) and it does not run the web bundle it builds — the deployed app can
    white-screen on a green gate, which it does today. The post-merge SHA and readiness
    check is what stands between those blind spots and a silent bad deploy.

### 2026-09-07 — Batch 3 auth

25. **The first PIN is set by a command-line script, not an HTTP route.**
    `src/scripts/set_pin.py`, run against the target database with the PIN read from a
    hidden prompt. *Why:* migration `002` seeds both profiles with `pin_hash = NULL` so
    that no PIN is ever written into a migration, a seed file, or git history — but that
    deadlocks the bootstrap, because `POST /api/v1/auth/pin` needs an access token, a
    token needs a login, and a login needs a PIN. A route that set a first PIN without
    authentication would be a sign-up route wearing a different name, which
    `DECISIONS.md` #11 forbids. Requiring database access to issue someone's first
    credential is the correct bar. The PIN is never a command-line argument, so it does
    not reach `ps`, shell history, or a CI log.

26. **`VITE_SKIP_AUTH` is honoured only in a development build.** *Why:* it was read in
    any build, so a stray environment variable on a deployment would have exposed the
    whole collection to anyone with the URL. It is now behind `import.meta.env.DEV`,
    which the bundler compiles to `false` and eliminates — the branch is absent from a
    production bundle rather than merely unreached. It mattered little while no routes
    existed; it matters now that there is something to protect.

27. **The onboarding wizard and the sign-up page are removed, not ported.** *Why:*
    sign-up is forbidden outright by #11 and by Batch 3's acceptance. Onboarding
    persisted completion to a Supabase `profiles` column that no longer exists, and three
    of its nine steps already pointed at nothing (`STATUS.md` gotcha 5). Carrying it
    forward would have meant a wizard that appears to work and saves nothing. **Batch 9
    owns reinstating it** against the new schema, and must add its own completion column.

28. **A PIN is 4–8 digits; the weak-PIN blocklist covers four-digit values only.**
    *(Two decisions carry the number 28. This is the PIN rule, 7 Sep; the other, Batch 4's
    schema, is under "2026-09-07 — Batch 4 domain layer". Neither is renumbered, because
    other documents cite them by number: say which when citing.)*
    *Why:* the published distribution of leaked four-digit PINs is extremely
    concentrated — roughly a quarter of choices fall in about twenty values — so a short
    blocklist there buys a great deal. Beyond four digits the distribution flattens and a
    blocklist would refuse without buying anything. The list is kept deliberately short
    for the same reason it exists: a long one starts refusing PINs people chose for real
    reasons and pushes them toward writing it down.

### 2026-09-07 — Batch 4 domain layer

28. **The §3.4 schema is built as designed, and the 13 derived-field trigger tests are
    re-authored rather than resumed.** Owner decision, 2026-09-07, taken before any code
    was written, because the two halves of Batch 4's own definition contradicted each
    other and neither could be quietly dropped.

    Batch 4 said both "new models per roadmap §3.4" and "port `0015`'s trigger blocks" with
    "the 13 trigger tests **run**, not skip". Those are mutually exclusive. The April schema
    had drifted from §3.2–3.4 in four ways the tests hard-code: `movies.id` was the TMDB
    integer id rather than a UUID with a separate `tmdb_id`; `collection_items.format` was a
    scalar where §3.4 specifies a `formats` array; `hdr_format` and `audio_formats[]` were
    scalars where §3.4 specifies `video_specs`/`audio_specs` JSONB; and the format
    vocabulary was `4k_bluray|bluray|hddvd|…` where §3.2 and the spreadsheet parser both use
    `4k_uhd|blu_ray|dvd|download`, with the importer translating between them.

    *Why §3.4 wins:* the alternative recreates a schema the review had already found
    defective — it is the schema that omitted `location`, `section` and `shelf` — and Batches
    5, 6 and 7 would then build their DTOs, facets and write surface on top of it. That is
    Decision #4's failure repeated in a new place.

    *Why this needed a decision rather than a judgement call:* `AGENTS.md` forbids changing
    a test's expectations as a route to green, and says explicitly that doing so is "a
    decision to report, not to take". All 13 original behaviours are preserved one-for-one
    against the new shape; a 14th was added for a combo pack whose single row holds several
    formats, which the old scalar column could not express. The 14 run in CI against
    Postgres 17 with zero skips (run `34162647232`).

29. **The collection is 1,857 items. 1,866 was wrong everywhere it appeared.**
    Owner decision to correct it, 2026-09-07. The spreadsheet has 1,867 rows = 1 header +
    1,866 data rows, but nine of those data rows are entirely blank — every one of nine
    columns `None`, at sheet-rows 1857–1863, 1865 and 1866. The parser correctly skips them
    and returns 1,857 candidates.

    *Why it matters beyond tidiness:* Phase 1.5's acceptance criterion reads "parser produces
    1,866 structured entries **with no data loss**", which made it unsatisfiable by a correct
    parser and satisfiable only by a broken one. Batch 4's "row count = 1,866" had the same
    problem. Corrected in `MCU_Architecture_v2.1_FINAL.md` and `docs/phase-batches.md`.
    `docs/part-b-audit.md` and `docs/part-d-roadmap.md` still say 1,866 and are deliberately
    left alone — they are dated analysis records, and #16 already establishes that the
    analysis stands as recorded.

30. **Every owned item is catalogued, whether or not TMDB identifies it.** Changed from the
    April importer's behaviour. A row TMDB cannot match now gets a title-only `movies` row
    with `tmdb_id = NULL`, plus its `collection_items` row; the review CSV becomes a queue of
    rows needing enrichment rather than a list of rows that were dropped.
    *Why:* April inserted nothing at all for its 137 unmatched rows, so a disc genuinely on
    the shelf was absent from the catalogue of that shelf, with only an untracked CSV to say
    so. A collection app's first duty is to know what is in the collection; TMDB metadata is
    an enrichment, not a precondition for existing. This is also what makes a row-count
    acceptance criterion meaningful — under the old behaviour it could never reach the
    number of items owned. `movies.tmdb_id` is nullable and uniquely indexed to support it,
    and Postgres treats each NULL as distinct so many such rows coexist.

31. **An ambiguous match is catalogued but not enriched.** Owner decision, 2026-09-07,
    choosing this over importing everything on the matcher's current guess. It is also an
    explicit override of Batch 4's own instruction to port `matching/` **unchanged** — the
    ranking is changed, which is Phase 1.6's territory.

    *What was wrong.* `engine.py` scored a result's `original_title` as well as its `title`
    and took the max, then broke confidence ties by TMDB popularity. Measured across all
    1,857 titles on 2026-09-07: **687 matched rows (39.9%) had two or more candidates tied
    at the top confidence, and 652 of those had no year in the source title** — so for 35%
    of the collection the film was chosen by TMDB's current popularity ranking, which is
    not stable over time and now favours 2025/2026 releases. `Frankenstein` resolved to
    2025 rather than the 1931 Karloff, `Lolita` to 1997 rather than Kubrick's 1962, and
    `Amistad` to `Friendship` (2023), whose original title is "Amistad".

    *The two changes.* `title_is_exact` promotes a candidate whose **displayed** title
    canonically equals the query above one that only matched on `original_title`; it is a
    tiebreak and never moves a confidence. Then `is_ambiguous` marks a match whose leader is
    tied with candidates that are not plausibly the same film — different titles, or the
    same title more than `AMBIGUOUS_YEAR_SPREAD` (3) years apart. A re-release a year later
    is deliberately *not* ambiguous; flagging that would send half the catalogue to review.

    *Why not simply pick better.* Only 10 of the 1,857 rows are fixable by code with
    confidence — the class where the winner is not an exact title match but a tied candidate
    is. The rest are undecidable from the source: the spreadsheet gives a bare title and no
    year, so nothing in the data says which *Frankenstein* is on the shelf. A heuristic —
    prefer the oldest, prefer the most-voted — would replace one guess with another and
    would still be wrong silently.

    *Why the disc is still catalogued.* Deferring the *identification* must not defer the
    *item*. An ambiguous row gets its title-only `movies` row and its `collection_items` row
    with location intact, so the collection is complete and the review queue is about
    metadata, not about missing discs. This is #30 applied to a second case.

    *Cost, accepted:* a review pass over the ambiguous rows before their posters, cast and
    search vectors are correct. The review CSV carries an `alternatives` column listing
    every tied candidate so a row can be settled from the file itself.

32. **Import idempotency is keyed on the spreadsheet line, not on the item's contents,
    and `movie_credits.character_name` is `TEXT`.** Owner decision, 2026-09-07, after the
    first live import surfaced both. Migration `004`.

    *The collapse.* Keying re-run safety on `(movie_id, location, formats)` looked
    sufficient and was not: two spreadsheet rows resolving to the same TMDB film, on the
    same shelf, in the same format, became one item. Three pairs did it in the real sheet.
    Two were genuine duplicate entries — but the third was "French Connection" and "French
    Connection 2", which the matcher put on the same film, so **a disc that exists went
    missing and nothing reported it**. `import_source_row` makes two different lines two
    items whatever TMDB says, keeps a line the owner really did write twice as two items —
    which is what the sheet asserts — and gives the review queue the provenance to trace an
    item back to its source line. Nullable and unique-where-present, because an item added
    by hand in Batch 7 has no source row.

    *The width.* §3.3 sizes `character_name` at `VARCHAR(255)`. TMDB exceeds it whenever
    one performer voices many parts: Dan Castellaneta's credit on *The Simpsons Movie* is
    300 characters, Hank Azaria's 270. Because the importer writes each item in a single
    transaction, the overflow rolled back the film, its credits **and its collection item** —
    the disc disappeared from the catalogue over a cast-list field, reported as one line in
    a summary. `TEXT`, because no fixed width is safe for a slash-separated role list and
    Postgres treats the two types identically.

    *Why a clean re-import rather than a patch.* Both fixes change what a correct import
    produces, and the imported data was an hour old and fully reproducible from the
    spreadsheet — the parser and matching engine **are** the pipeline (`DECISIONS.md` #10).
    `TRUNCATE`, not `DELETE`: `DELETE` fires `collection_items_soft_delete` and would have
    left 1,853 soft-deleted rows behind rather than an empty table.

    *General lesson, worth more than either fix:* both defects were invisible to a green
    gate and to a `--dry-run`. The importer's unit tests mock the database, so no test
    could have hit a column width or a unique constraint, and the dry run never writes. The
    first real write against real data is its own test stage, and this batch should be
    remembered as evidence for that rather than for either individual bug.

### 2026-09-08 — Identifying films in the app

33. **The 764 unidentified items are resolved in the app, on the detail page, not by
    working a CSV.** Owner decision, 2026-09-08. Folded into Batch 5, which moves 🟡 → 🔴.

    Batch 4 deliberately catalogued every disc and deferred the *identification* of 757 of
    them (#31). The queue it produced was a CSV with an `alternatives` column. Resolving it
    in the UI instead: opening a film that has no `tmdb_id` shows the matcher's top five
    **with posters, years and overviews**, and picking one enriches the row.

    *Why:* judging *French Connection II* against *The French Connection* takes a second
    from two posters and is genuinely hard from `1051:The French Connection (1971) |
    10711:French Connection II (1975)` in a spreadsheet cell. It also spreads the work
    across normal use — the question gets asked exactly when someone cares about that disc
    — instead of demanding one 764-row sitting, and there is no parallel artefact to keep
    in step with the database.

    *Why it costs no schema:* the unidentified set is exactly `movies.tmdb_id IS NULL`, so
    no flag column is needed, and those rows already hold the spreadsheet title, which is
    what the matcher searches on. They also have no overview and no poster, so the detail
    page renders conspicuously empty on its own — the prompt to identify is free.

    *Why inside Batch 5 rather than after it:* 41% of the catalogue would otherwise render
    as blank detail pages, which contradicts Batch 5's own goal of Mark being able to
    browse the collection. Shipping the page 41% empty and returning later means designing
    its empty state twice.

    *Second thing it buys:* the same picker, opened from an already-identified film, is how
    the wrong-sibling matches get corrected — French Connection II, X-Men 2, 11.22.63,
    Planet Earth II (`STATUS.md` gotcha 1b). That removes the need for a third change to
    the matching ranking, which would otherwise cost a 45-minute measurement pass over all
    1,857 titles and risk regressing matches that are currently right.

    **Either user can identify a film; it is not restricted to admin.** A narrow exception
    to §3.1's "Admin = full catalog CRUD; Viewer = read-only". *Why:* Mark browsing on his
    phone is the person most likely to open a blank film, and a queue only the admin can
    move is a queue that stays at 757. The choice is one click to undo, and Batch 7's
    `admin_actions` audit records who identified what — attributable without being
    restricted. *Considered and not taken:* Mark's picks as suggestions pending Craig's
    approval, which is net-new state and net-new UI for a two-person app, guarding against
    a mistake that is trivially reversible.

### 2026-09-08 — Batch 6 location and facets

34. **The section vocabulary grows by the four cabinets, and 122 live rows are
    backfilled.** Owner decision, 2026-09-08, taken before any code was written because
    `STATUS.md` had recorded it as the open question Batch 6 must settle.

    §3.4 named five sections. 124 of the 1,857 imported rows named somewhere else and
    were left at `section IS NULL`, so no location filter could reach them — which is
    the whole point of this batch. They are not scattered: **122 of the 124 are four
    named cabinets**, "Top Big Cabinet" (38), "Top Small Cabinet" (38, two spellings),
    "Left Hand Side Small Cabinet Fish Room" (26) and "Black Box next to cabinet" (20).

    *Why grow it rather than leave them searchable by `location` text alone:* a section
    the filter cannot offer is a part of the house the app cannot answer questions
    about, and 122 discs is 6.6% of the collection. The alternative considered was one
    combined "Cabinet" section, rejected because the four are four different pieces of
    furniture in three different rooms and merging them answers "which cabinet?" with
    "a cabinet".

    *What stays unsectioned, correctly:* two rows. `(In with The Killing)` names another
    disc rather than a place, and one row has no location at all. Forcing either into a
    bucket would be inventing data.

    *Cost, accepted:* migration `007` writes to live rows, which is why this batch's
    close-out stops for sign-off instead of deploying itself. The write is derived
    entirely from `location`, which is never modified, so it is reproducible and
    reversible.

35. **`watch_log` is built in Batch 6, because no phase in the roadmap ever built it.**
    Owner decision, 2026-09-08, taken before any code was written.

    Batch 6's definition asked for a "watched status" facet alongside decade and rating,
    as though the three were equivalent-cost additions. They were not. §3.7 designs the
    `watch_log` table and §6.5 lists `POST`/`GET /api/v1/watch-log`, but **no phase in
    §16 creates either** — checked against all 96 phase headings. The ledger's Batch 37
    is defined as *"inert until `watch_log` has ~a year of history"*, waiting on a table
    nothing brings into existence. The facet was not a facet; it was a missing feature.

    *Why build it here rather than defer the facet:* deferring would have shipped Batch 6
    two-thirds done and left Batch 37 permanently blocked on an unowned gap. Building it
    moves the batch 🟢 Mid → 🟡 Large, which is the honest tier.

    *Two shapes differ from §3.7 deliberately.* `deleted_at`, because §13.5 sends deleted
    watch logs to Trash and a hard delete cannot support that — and because the realistic
    failure is a mis-tap on a phone. And `movie_id ON DELETE RESTRICT` rather than the
    `CASCADE` used for `movie_credits`: a credit is a fact *about* a film and dies with
    it, but a watch is something a person did. The app's one hard-delete path for a movie
    is the identify flow's merge, which now repoints watch rows exactly as it already
    repoints `collection_items`.

    *Watched status is per-user, and every route is scoped to the caller.* In a
    two-person app "have I seen it" and "has he seen it" are different questions, and the
    facet exists so Mark can find what *he* has not seen. A shared flag would answer
    neither.

    *An unrated film is excluded by `minRating` rather than treated as zero.* All 757
    unrated films are unidentified, so "rated 7+" quietly meaning "identified and rated
    7+" is the only reading that does not overstate what is known.

36. **The shelf parser requires an ordinal suffix, or the word "shelf" after a digit.**
    Found while building this batch, fixed with it, because Batch 6 owns shelf filtering.

    `_ORDINAL_RE` matched any bare digit anywhere in the location string, so
    `Top small cabinet (Arrow 4 Film Noir Classics Vol 2)` parsed to shelf **"4th"** —
    four live discs that a "4th shelf" filter would have wrongly returned. The same trap
    sits inside `Back 6th Shelf (Arrow 4 Film Noir Classics Vol 1)`, which produced the
    right answer only because `re.search` returns the leftmost match and "6th" happens to
    come first. A correct result for the wrong reason is not a working parser.

    *Why not just require the suffix:* `Front 2 shelf` is a plausible hand-typed location
    and the old behaviour accepted it, so the bare-digit form is kept where the word
    "shelf" follows it. Verified against all 72 distinct location strings in the live
    database: 1,734 rows unchanged, 122 newly sectioned, 4 shelves cleared, and nothing
    produced outside the vocabulary.

    *Three `parse_location` test cases changed their expected values*, which `AGENTS.md`
    otherwise forbids. They asserted that a cabinet has no section — precisely the
    behaviour #34 decided to change — so this is the decision being carried out, not a
    failing assertion being edited to pass.

### 2026-09-08 — Batch 7 write surface

37. **Collection writes are admin-only.** Craig can add, edit and delete discs; Mark
    cannot. *Why:* §3.1 specifies "admin-only form", and its acceptance criterion depends
    on the distinction — *"Admin adds a movie; **viewer** immediately sees it"* is not
    testable if both roles write. #33's "either user can identify a film" was scoped to
    identification, where admin-only contradicted Batch 5's own goal; nothing here
    contradicts Batch 7's. *Revisit if* Mark starts buying discs — this is a one-line
    change from `AdminUser` to `CurrentUser`, and the audit log already records who acted.

38. **`admin_actions.target_id` is TEXT with no foreign key, over §3.20's UUID column.**
    Reaffirms #5 against the schema table that contradicts it. *Why:* the acceptance
    criterion is that the log survives deletion of the row it describes, which a foreign
    key defeats in both directions — it either blocks the delete or cascades the evidence
    away. TEXT rather than a bare UUID so a future non-UUID target (a spreadsheet row for
    `bulk_import`, a composite key) still has somewhere to go. `user_id` is `SET NULL` for
    the same reason applied to the actor. *Proved by a test that disables the soft-delete
    trigger and genuinely destroys the row*, since the trigger otherwise makes a hard
    delete impossible and the criterion untestable.

39. **Optimistic UI stays in Batch 8; Batch 7 ships plain mutations with invalidation.**
    *Why:* §3.1 lists "Optimistic UI" as a bullet, but the ledger assigns phase 6.5 to
    Batch 8, whose definition calls for the-coupon's queued/unconfirmed reconciliation and
    explicitly **not** naive optimistic-with-rollback. Building rollback here would mean
    building the thing the next batch rejects and then deleting it. The same reasoning
    splits the trash: Batch 7 ships list-and-restore for `collection_items`, and §13.5
    keeps permanent delete — the one irreversible action in the area — with the batch that
    specifies it.

40. **`UtcDatetime` now exists, because Batch 7 is the first batch to put an instant on
    the wire.** `AGENTS.md` has always specified "correct at the wire with a `UtcDatetime`
    annotation, not at each call site", and nothing implemented it — #14's warning about
    conventions asserted in prose, found in our own file. It was harmless until now:
    Batch 6's `watchedAt` is a `DATE`, which carries no offset to get wrong. *Why it
    matters:* every domain timestamp is stored `DateTime(timezone=False)` holding UTC, so
    a plain serialisation emits `2026-09-08T14:00:00`, which `new Date()` reads as **local**
    time and renders at the wrong hour — silently, with nothing erroring.

41. **A list must not render its empty state until data has actually arrived.**
    `listState()` in `apps/web/src/lib/query-state.ts`; applied to the trash, the TMDB
    search and the history panel. *Why:* TanStack Query **pauses** a retry when it believes
    the app is offline — `status: 'pending'`, `fetchStatus: 'paused'`, `isError: false`, no
    data, indefinitely. The usual `isLoading → isError → items.length === 0` ladder falls
    straight through to the empty state and asserts something false about the user's
    collection: the trash page said "Nothing has been removed" while the request had never
    come back. *Found by opening the pages in a browser*, not by any green check — the
    build, the types and the tests were all passing. `MovieDetailPage` had avoided it by
    treating `isError || !data` as failure; this states the rule once. **Batch 8 is the
    offline batch and should build its banner on top of this, not around it.**

### 2026-09-08 — Batch 8 PWA and offline

42. **An offline edit carries the version it was based on, and the server refuses it if
    the row moved on.** Supersedes phase 13.9's "conflict resolution (last-write-wins)".
    *Why:* the two cannot both hold. A queued edit flushed on reconnect **is** written
    last, so last-write-wins is precisely what this batch's own acceptance criterion —
    *"an edit made offline lands once reconnected **without overwriting a newer
    change**"* — forbids. `PUT /collection/{id}` takes an optional `baseUpdatedAt` and
    answers 409 with the current row, so the client can say what it would have clobbered.
    Optional, because an online edit that has just read the row needs no guard.

43. **`NetworkError.mayHaveLanded` decides everything, and only one case is certain.**
    *Why:* the browser is authoritative about exactly one thing — that it did not attempt
    a request while reporting itself offline. Everything else, including a connection
    that dropped a millisecond after the bytes went out, might have been applied. Guessing
    "never landed" and re-sending duplicates discs and reverts newer edits; guessing the
    other way costs one cheap read. **A 5xx or a 408 counts as unknown, not as a
    refusal** — a gateway, a proxy, a captive portal and a container still booting all
    produce one and none of them is the application answering.

44. **The queue is persisted in IndexedDB, and sign-out empties it.** Diverges from
    `the-coupon`, which keeps its queue in memory on purpose. *Why the divergence:* its
    queue is a single slot (one pick per member per round), its data is other members',
    and it has no phase asking for durability. Here §13.9 names IndexedDB, the queue holds
    several entity types at once, the data is the owner's own, and the case that matters —
    cataloguing a shelf in a garage with no signal, then closing the tab — is the one a
    memory queue loses. *Why sign-out clears it:* the objection that kept `the-coupon`'s
    queue in memory is real — an unsent write outliving its session would fire under
    whoever signs in next — and it is answered directly rather than by giving up
    persistence.

45. **A response is not an answer unless the application sent it.** See #43. Recorded
    separately because it was a live defect rather than a design choice: `fetch` *resolves*
    for a 503, so a write that never reached the application was being classified as a
    refusal and thrown away. An edit made behind a captive portal vanished silently.

46. **The IndexedDB connection fails fast and is never cached as a failure.** *Why:*
    IndexedDB has no timeout of its own — an upgrade blocked by another tab holding an
    older version open simply never resolves — and the connection promise was cached, so
    one blocked moment made **every** later write hang for the life of the page, behind a
    spinner that could not stop and with nothing thrown or logged. Two tabs open across a
    schema change is enough to reproduce it.

47. **React Query runs with `networkMode: 'always'` for both queries and mutations.**
    *Why:* the default pauses work when it believes the app is offline, and both pauses
    are silent and indistinguishable from a hang. A paused **mutation** never runs
    `mutationFn`, so the offline queue — which lives inside it — is never reached and the
    edit is saved nowhere. A paused **query** never issues its fetch, so the service
    worker, whose entire job is to answer that fetch from cache, is never consulted;
    "browse the collection with the network off" cannot work while the request is not
    made. This is also the root cause of #41's empty-state lie in Batch 7.
    **Neither is catchable by unit-testing the queue**, which never goes through
    react-query at all — both were found by driving the built app with its API switched
    off, with the build, the types and 46 tests all green.

48. **Only a 401 or 403 ends a session.** *Why:* `loadProfile` cleared the tokens for any
    non-ok response, so the first time the app was opened without signal it signed the
    person out — and destroyed the session the queued offline writes had been made under.
    A 5xx, a 408 or anything from a gateway means nobody looked at the credentials. An app
    whose purpose is to work on a phone in a garage cannot log you out for being in the
    garage.

49. **`set_updated_at` uses `clock_timestamp()`, not `NOW()`.** *Why:* `NOW()` is the
    **transaction** start time in Postgres. Batch 8 made `updated_at` a concurrency token,
    and a token that does not advance when the row changes cannot detect that the row
    changed — two updates in one transaction produced identical values and #42's guard
    passed anything. It also made the import stamp all 1,857 rows with the moment the
    import began rather than when each row was written. Caught by this batch's own tests
    in CI, where the guard failed *open*. The `AT TIME ZONE 'utc'` wrapper stays, for the
    reason migration `003` added it.

### 2026-09-08 — Batch 9 onboarding

50. **The notifications step is dropped, not repaired.** The batch definition states that
    `StepInstallPWA` and `StepNotifications` "now have real infrastructure behind them".
    Only the first is true. *Why:* there is no VAPID key, no `pushManager` subscription,
    no endpoint to store one and no `push_subscription` column anywhere on the new spine —
    push is Batch 11 (6.1, 6.2, 5.11). The step also never requested notification
    permission; it was a preferences form offering toggles for **six features that do not
    exist yet** (price drops → B20, deals → B22, new releases → B17, loan reminders → B15,
    purchase suggestions → B18, on-this-day → B37). Keeping it would have broken this
    batch's own acceptance criterion — *"every step of the wizard does what it says"* — so
    the honest options were to drop it or to build push, and building push is another
    batch. **Batch 11 owns re-introducing it**, with infrastructure first.

51. **Onboarding completion is a nullable timestamp, and the flow is skippable to the
    end.** *Why the timestamp:* it answers "finished?" and "when?" in one column, matches
    the `*_utc` convention, and cannot reach the "true but we do not know when" state a
    boolean plus a later audit question would. *Why skipping completes it:* nothing in the
    wizard has to be done — it installs an app, picks a theme and points at three pages —
    so there is no half-finished state worth representing, and a person who skipped should
    not be asked again every time they open the app. §2.8 asks for skippable and
    resumable; the resume position is per-device `localStorage`, following #8.

### 2026-09-08 — Batch 10 architecture doc split

52. **A batch with no written acceptance criteria gets them written into
    `docs/phase-batches.md` before work starts, not invented silently and not treated as a
    reason to skip the batch.** Owner decision, 2026-09-08, taken because Batch 10 was the
    first batch whose ledger row was a bare title — every other batch has a `### Batch N`
    section with `**Goal:**`/`**Acceptance:**`, and `batch-start.md` step 2 requires
    restating them verbatim before any code is written, which is impossible when nothing
    was written down.

    *What was done:* the agent reconstructed a scope from `REVIEW_PLAN_2026-09-07.md` Part
    C (the source the ledger row's title was drawn from) and `MCU_Architecture_v2.1_FINAL.md`
    §17 (what "reconciliation" meant concretely), proposed it to the owner, and on
    agreement wrote it into `docs/phase-batches.md` as a proper `### Batch 10` section
    before touching any other file — so the batch still has a written gate to be verified
    against, and the next agent (or the next `git blame`) can see where it came from.

    *Why this over the alternatives considered:* inventing criteria without surfacing them
    would make `batch-start.md` step 2's "restate verbatim" a fiction — there would be
    nothing on record the work was actually checked against. Skipping the batch until the
    owner writes criteria themselves stalls low-risk, docs-only work on a formality. Asking
    first, as was done, costs one round trip and leaves a durable artifact instead of an
    agent's private judgement call.

    *Scope, so this doesn't become a loophole:* this is for a batch with **no** acceptance
    criteria at all, not for treating an existing criterion as negotiable — `AGENTS.md`'s
    guardrail against weakening the gate to reach green is unaffected. If a future batch
    has the same gap, do the same thing: propose, get agreement, write it down, then start.

### 2026-09-09 — date guards read the server's timezone

53. **A user-supplied calendar date is "in the future" only if it is not today anywhere on
    Earth.** The ceiling is UTC today plus one day (UTC+14, Kiritimati), not any single
    timezone's today. Taken while fixing a pre-existing red on `main`.

    *What was wrong:* `log_watch` defaulted `watched_at` to the **UTC** date and then
    validated it against `date.today()`, which reads the **server's local** timezone.
    `purchaseDate` carried the same guard. On Railway the two agree, because it runs UTC;
    on a British machine they disagree for the hour after midnight, which is why
    `test_logging_a_watch_returns_it_and_defaults_to_today` was green in CI all day and red
    locally at 00:07 BST. `AGENTS.md` says "UTC everywhere" and it was true of timestamps
    and untrue of dates.

    *Why not simply compare against UTC today:* that is stricter **and wrong**. At 00:30 in
    London the wall calendar says the 9th while UTC says the 8th, so a UTC-today guard
    would tell someone logging tonight's film that tonight is in the future. The guard
    exists to catch a typed year of 2126, not to arbitrate timezones, and it has no way to
    know the caller's.

    *Where it lives:* `apps/api/src/clock.py` — `utcnow()`, `utc_today()` and
    `latest_plausible_today()`. Both guards call the last. Two tests hold the boundary:
    tomorrow-in-UTC is accepted, the day after is refused. The pre-existing `_utcnow()`
    copies in the routers were left alone; they are timestamps and were never wrong.

### 2026-09-09 — Batch 12 box sets + smart collections

54. **Batch 10 removed §16 and with it every planned batch's acceptance criteria.** The
    criteria are recovered **verbatim** from git (`d94a6b8~1:MCU_Architecture_v2.1_FINAL.md`)
    and written into the batch's own `docs/phase-batches.md` section as it is started —
    the same treatment #52 gave Batch 10.

    *What was wrong:* `batch-start.md` step 1 says to read "the phase's own entry in the
    roadmap doc" and grep for the `**Phase X.Y:` heading; step 2 says to restate its goal
    and acceptance criteria verbatim before writing code. After Batch 10 that grep returns
    nothing — §16 is a pointer to `docs/phase-batches.md`, and the ledger carries
    `### Batch N` sections with `**Acceptance:**` only for batches 1–10. Every batch from
    11 to 38 has a one-line title and nothing to verify against.

    *Why recovery rather than re-authoring:* the text is not lost, only unreachable — it is
    intact in git history, and copying it verbatim keeps #52's guarantee that the batch was
    checked against something written down rather than against an agent's private reading.
    Re-authoring criteria would quietly replace the owner's spec with the agent's.

    *Why not restore §16 wholesale:* Batch 10 removed it deliberately, because 86 phases of
    decayed model annotations are exactly the rot the ledger exists to stop. Restoring the
    acceptance criteria **per batch, into the ledger section that already has the right
    shape** keeps the roadmap of record singular.

    *Scope:* batches not yet started still have the gap. Whoever runs one does this first.

55. **A saved smart collection and the filter bar evaluate through the same function.**
    `list_movies`' body was extracted into `movie_page()`; `GET /movies` and
    `GET /smart-collections/{id}/results` both call it, and a test asserts the two return
    byte-identical pages for the same filters.

    *Why:* §3.23 stores a collection as a JSONB filter blob. Two dangers, and only one of
    them announces itself. The loud one is injection, closed off by validating the blob
    through `SmartCollectionFilters` (`extra="forbid"`) whose fields *are* the query
    parameters `GET /movies` accepts. The quiet one is **divergence** — a second predicate
    builder that gradually stops agreeing with the first, so a saved "Unwatched 4Ks from
    the 2010s" lists a subtly different set of films from the same filters typed by hand.
    Nothing errors; both pages look plausible. One function is the only fix that does not
    depend on someone noticing.

56. **`box_sets.isComplete` is three-valued, and `NULL` means "nobody recorded how big the
    box is".** Not `false`.

    *Why:* §3.24's `expected_count` is nullable and §11.4 asks for "3 of 4". A set with no
    expected count has no denominator, so it is *unmeasured*, not incomplete — and
    defaulting to `false` would put a permanent red mark against every set an admin had not
    filled in, which reads as a data problem the person cannot fix. The web app renders no
    progress bar at all in that case and says how many discs it holds instead.

### 2026-09-09 — Batch 13 completion sets

57. **A completion set's members come from the collection's own credits, never from a name
    search.** `movie_credits` already holds a real TMDB person id for every identified
    film, put there when the film was identified. The top directors and actors *by owned
    count* become the sets.

    *Why:* the alternative is a list of names — typed, or scraped from `sub_category` — and
    then a TMDB search per name. `STATUS.md` gotcha 1b is the record of what that costs:
    the matching engine once let TMDB popularity decide which film was on the shelf.
    Starting from an id that arrived with the film removes the matching step rather than
    improving it. It also makes every set one this collection has a stake in.

58. **What counts as a member is filtered, and the filters are the batch.** A member is a
    credit with `job=Director` (or, for an actor, `order <= 15`), a release date, and at
    least one vote.

    *Why each one:* TMDB returned **129** crew credits for Hitchcock. 65 have
    `job=Director` — the other 64 are producing and writing credits, and "the Hitchcock
    films" does not mean those. Of the 65, four have no votes: two wardrobe tests, Tippi
    Hedren's screen test for *The Birds*, and a 2026 documentary *about* him. The set holds
    **61**.

    Without the job filter the app would report "12 of 91"; without the vote filter, "12 of
    65". **Both look entirely plausible**, and nothing in the app would ever say they were
    wrong — which is why each filter has its own test rather than a comment.

    An unreleased credit is excluded for a different reason: counting announced projects as
    "missing" makes every set permanently incomplete by construction, so the bar could
    never reach 100% for a living director.

59. **Ownership is computed at read time, never stored.** The insights page intersects the
    cached `member_tmdb_ids` with `movies.tmdb_id` in one query for the whole page.

    *Why:* the members change weekly and what is owned changes whenever a disc is added, so
    a stored `owned_count` would need invalidating from the collection write path — a
    coupling that is invisible when it breaks. Same reasoning as §3.23's smart collections
    (#55): the thing that changes often is the thing not to cache.

    What *is* cached is the display half — title, year and poster for each member — because
    a **missing** film has no row in this database by definition, so §11.2's "missing films
    list with posters" would otherwise be one TMDB call per missing film, per page view,
    forever.

60. **The weekly schedule in 11.1 is not implemented, and that is deliberate.** The refresh
    exists twice — `src/scripts/refresh_completion_sets.py` and
    `POST /api/v1/insights/completion/refresh` — and neither is on a timer.

    *Why:* a Railway cron is a hosting change, which `AGENTS.md`'s close-out protocol keeps
    explicit. An in-process scheduler would be worse than nothing: it would run once per
    container, so scaling to two would double the TMDB spend silently. Wiring the schedule
    is one console action against a job that already works, and it is the owner's.

### 2026-09-09 — Batch 14 stats + export

61. **A chart with no data says what it is waiting for; it never renders as zero.**
    `/collection/stats` returns an empty `mostWatched` and `spendOverTime` **plus**
    `itemsWithPrice`, and the page prints a sentence in place of the chart.

    *Why:* measured before writing anything — `watch_log` holds 0 rows, and
    `purchase_price` is NULL on **all 1,857** items because the imported spreadsheet never
    carried one. A bar chart with no bars and a line at zero both look like a bug in the
    chart, and a reader cannot tell "nothing bought" from "nothing recorded" without the
    denominator. This is `STATUS.md` gotcha 19 — a page that lies confidently is worse than
    one that errors — applied to a dashboard instead of a list.

    *Consequence for the criterion:* §13.1's "all charts populated" is **not** literally
    met and cannot be until the data exists. Recorded rather than worked around.

62. **No server-side PDF renderer. §13.4's PDF is the browser printing §13.4's HTML.**

    *Why:* WeasyPrint needs cairo and pango; wkhtmltopdf and Playwright need a headless
    browser. All of them are system libraries in the image — and `AGENTS.md`'s own note on
    the gate says **the Docker image is built by Railway, not by CI**. A missing shared
    object would therefore pass every check on a pull request and fail at deploy, which is
    the exact failure shape this project has already been bitten by twice.

    *Why it is not a narrowing:* §13.4 asks for two things — "printable PDF with posters"
    and "coffee-table HTML" — and one print-laid-out document is both. The HTML carries
    real `@page` rules, `page-break-inside: avoid` per card, and `print-color-adjust:
    exact` so the posters survive the print dialog. Revisit if a *scheduled* PDF is ever
    wanted, which is the one case a browser cannot serve.

63. **An export download goes through `fetch` into a blob, not through a plain link.**

    *Why:* an `<a href>` cannot carry an `Authorization` header, so making one work means
    putting the access token in the query string — where it lands in server logs, browser
    history and any `Referer` the page emits. The whole collection is ~300 KB of CSV, so
    holding it as a blob costs nothing measurable and keeps the credential in the header.

### 2026-09-09 — Batch 15 trash, audit UI, lending

64. **The permanent delete gets past the `soft_delete` trigger with a transaction-scoped
    setting, never `ALTER TABLE ... DISABLE TRIGGER`.**

    *The problem:* `003` created a BEFORE DELETE trigger that rewrites every `DELETE` on
    `collection_items` into `UPDATE ... SET deleted_at`. That is what makes the trash work,
    and it means §13.5's permanent delete cannot simply issue a `DELETE` — the row would
    come back soft-deleted and the endpoint would report success having destroyed nothing.

    *Why not DISABLE TRIGGER,* which is what Batch 7's audit test does and is correct there:
    it is **persistent and global**, not session-scoped. A process death between disabling
    and re-enabling — a deploy, an OOM, an exception on the row in between — would leave the
    trigger off for **every session**. Every subsequent delete anywhere in the app would
    silently become permanent, and the trash would keep rendering an empty page while discs
    vanished. That failure is invisible until someone goes looking for something they
    deleted last week.

    *What was done instead:* migration `013` makes `soft_delete()` return early when
    `current_setting('app.permanent_delete', true) = 'on'`, and the destroy path issues
    `SET LOCAL` — which Postgres reverts at commit **and** at rollback, with no cleanup step
    to forget. It is turned off again immediately after the DELETE, because `SET LOCAL`
    lasts to the end of the transaction and a *released* savepoint does not undo it; a test
    shares one transaction between a permanent delete and an ordinary one to prove the
    second is still soft.

65. **A refused permanent delete rolls back a savepoint, not the transaction.**

    *Why:* `db.rollback()` inside the service would discard everything else the caller had
    staged in that transaction — including the audit row written moments earlier — and hand
    the endpoint a session whose contents it did not choose. `begin_nested()` undoes the
    attempt and nothing else, which lets the endpoint turn a foreign-key violation into a
    409 that says *why* ("still referenced by discs or watch history") rather than surfacing
    a constraint error.

66. **Only a row already in the trash can be permanently deleted.** Two deliberate steps,
    never one.

    *Why:* this is the only irreversible control in the application. Requiring a soft delete
    first means destroying something takes two separate decisions on two separate screens,
    and the UI adds a third by making the button confirm ("Destroy for ever") rather than
    act. §6.30's 90-day purge follows the same rule from the other end: `dryRun` defaults to
    **true**, so the destructive call is the one you have to ask for rather than the one you
    get by forgetting a parameter.

67. **`wanted_list` is refused by the trash, not answered empty.** §6.30 names four tables;
    three exist. Batch 18 builds the fourth.

    *Why:* a filter that returns "nothing here" for an unimplemented table is
    indistinguishable from one that works and has nothing in it — which is how a missing
    feature passes for a working one for months. The same reasoning Batch 7 used when it
    restricted `TRASH_TABLES` to the one table it had actually built.

### 2026-09-09 — Batch 16 watch providers + recommendations

68. **A third-party outage is an answer with a flag, never a 5xx from this API.**
    `/movies/{id}/streaming` and `/movies/{id}/recommendations` return **200** with
    `unavailable: true` when TMDB cannot be reached.

    *Why, and how it was found:* the first version raised 502. Driving the app in a browser
    — with the local API missing its TMDB token, by accident — showed the page saying
    **"Waiting for the network"**. That is correct client behaviour: `send()` classifies any
    5xx as a network failure (#43), because a gateway, a proxy or a booting container all
    produce one and none of them is the application answering. But it made the app blame the
    reader's connection for TMDB being down.

    So the endpoint now distinguishes four outcomes, and each reads differently: the film is
    not identified, TMDB has no offers, TMDB could not be reached, and here they are. The
    general rule: **when this API is a proxy for someone else's outage, say so in the body.**
    A status code cannot carry "we are fine, they are not".

69. **Nothing about streaming availability is cached.** Every request is a live TMDB read.

    *Why:* rights move constantly — a film included in a subscription this week is rent-only
    the next — and there is no signal a cached answer has gone stale, so it becomes a wrong
    answer with a confident face. The mirror of #59's reasoning for `completion_sets`, which
    *does* cache because a filmography barely changes. The test of whether to cache is not
    "is it expensive" but "does it go wrong quietly".

70. **`profiles.streaming_region` is a new column, not `collection_items.region_code`.**
    Two-letter ISO 3166-1 alpha-2, defaulted to `GB`, CHECK-constrained.

    *Why the CHECK:* TMDB answers an unrecognised region key with an **empty map, not an
    error**. A lower-cased "gb" or a three-letter "GBR" would make every film in the
    collection appear to stream nowhere, with nothing anywhere saying why.

### 2026-09-09 — Batch 17 release calendar + iCal

71. **The `.ics` feed token is treated exactly as a refresh token, because it is one.**
    256 bits from `secrets.token_urlsafe(32)`, stored SHA-256-hashed in a unique indexed
    column, plaintext returned once and never again, one live token per person enforced by
    a **partial unique index**, rotated on every subscribe.

    *Why:* a calendar app fetches a bare URL on a schedule. It cannot attach a header,
    cannot be prompted, and will not surface an error — so the URL *is* the credential, and
    the only question is whether it is handled like one. Hashing means a database leak
    yields no working links; the partial index means "there is exactly one working link" is
    a database property rather than application discipline, which is what the revoke story
    rests on; rotation is the only way to take back a URL already pasted somewhere.

    *And a revoked token answers identically to one that never existed* — same 404, same
    body. A 401, or a different message for "this used to work", would confirm to someone
    guessing that a token had once existed. There is no user to tell apart from an attacker
    on this endpoint, because nobody signs in.

72. **The feed carries no personal data, and a test asserts it.** Release dates for films —
    public facts, most of them from TMDB. Nothing about who owns what, who watched what, or
    whose calendar it is; the response does not even vary by which token was presented.

    *Why a test and not a habit:* the natural way to extend a personal calendar feed is to
    start adding personal things — "films on your wishlist", "your loans due back". Each
    would be a reasonable-looking commit that quietly turns a leaked URL from a nuisance
    into a disclosure. The assertion is there to make that decision deliberate.

73. **A URI property in iCalendar is not TEXT, so it must be validated rather than escaped.**
    `safe_uri()` accepts `http`/`https` only, rejects any C0/C1 control character, and drops
    the property rather than emitting a doubtful one.

    *Why, and how it was found:* this batch's security review probed the serialiser and
    `url = "https://ok.test/\r\nX-EVIL:injected\r\nDESCRIPTION:hijacked"` produced exactly
    those two lines in the served feed, overriding the event's real description. `SUMMARY`
    and `DESCRIPTION` go through `escape_text` and were never vulnerable; `URL` deliberately
    does not, because escaping a URI would corrupt it — which is exactly why it needs the
    other kind of check.

    *It was not reachable.* `release_calendar.url` is written by nothing today. **Batch 19's
    scrapers exist to populate that column from scraped retailer pages**, which is the
    untrusted source that would have armed it — a defect that would have shipped two batches
    before it became exploitable.

74. **Known and accepted: the feed token travels in a query string**, so it will appear in
    any platform access log that records the full request line.

    Unavoidable — a calendar subscription is a URL and nothing else. Recorded rather than
    hidden: the mitigations are that the token grants access to public film release dates
    only (#72), that it is rotatable (#71), and that `last_used_at_utc` makes an unused link
    visible. If the feed is ever extended to carry anything personal, this becomes a reason
    not to.

### 2026-09-09 — Batch 18 wanted list + retailers

75. **A wanted entry can name a film this collection has never seen.** `POST /wanted`
    accepts a bare `tmdbId` and creates the `movies` row from TMDB.

    *Why:* the whole point of wanting a film is that you do not own it, so requiring an
    existing `movies` row would exclude the normal case — and would make §11.2's "bulk add
    missing to wanted list" and §7.2's recommendation cards impossible, since both start
    from a TMDB id and nothing else. The created row has no `collection_items`, which is
    exactly what distinguishes wanting from owning.

76. **`is_active` and `deleted_at` are different things and get different buttons.**
    "Stop looking" sets the first; "Remove" sets the second and sends the row to the Trash.

    *Why:* §3.5 has only `is_active`, and §6.30 lists "wanted entries" among the things
    that go to Trash — both are right, and they are not the same fact. *I bought it
    elsewhere* is a decision worth keeping in the record; *I tapped the wrong row* is an
    accident worth undoing. Collapsing them would mean either losing the history or filling
    the bin with deliberate choices.

77. **Seeded retailers ship with an empty `scraper_config`, and the UI says "no selectors
    yet".** §5.2 asks for "seeded default retailers"; §3.16 names six.

    *Why not seed selectors too:* the ledger's own risk note for Batch 19 is that a wrong
    CSS selector *"does not error — it selects the wrong node and persists a plausible wrong
    number"*, and that number then feeds price-drop alerts. A selector nobody has run
    against a live page is exactly that. An empty config is **visibly** unconfigured;
    `configuredCount` is reported alongside the total so a page can say so rather than imply
    six working scrapers exist.

    *And seeding is an endpoint, not a migration:* a migration that inserts rows makes
    `downgrade` ambiguous — does it delete rows an admin has since edited? — and CI's
    migration job cannot prove either direction. An idempotent endpoint can be run, re-run
    and inspected.

78. **A test that asserts an absence is a debt marker, and inverting it is how the debt is
    paid.** Two tests written in Batches 15 and 16 asserted that `wanted_list` was a refused
    trash table and that `wanted` was a refused ownership state. Both were correct then and
    both now assert the opposite.

    *Why this is worth naming:* the alternative at the time was to accept the values
    silently and render nothing — which would have left no trace that anything was missing.
    Encoding the gap as a failing-if-removed assertion meant the day the table arrived, the
    test suite pointed straight at everything that had been waiting for it. The trash test
    moved to `smart_collections`, which genuinely has no bin (#55).

### 2026-09-09 — Batch 19 scraper framework

79. **A scraped result that fails its shape check is a failure, never data.**
    `services/scraping/extract.py:check_shape` asserts: a currency marker beside the number,
    a price between 50p and £500, the currency the retailer is configured for, a title with
    at least one significant word in common with the film asked for, and a listing URL on
    the retailer's own domain. Any failure discards the result with a stated reason.

    *Why:* this is the ledger's own risk note for the batch — *"a layout change does not
    error — it selects the wrong node and persists a plausible wrong number, which then
    feeds price-drop alerts and aggregates"*. A success/fail counter cannot see it. A
    selector pointing at a "Save £5.00" badge fetches fine, parses fine, inserts fine and is
    wrong, and every number downstream is then wrong with total confidence.

    *The strongest of the five is the currency marker.* A `.price` node yielding a bare
    "12" is far more often a rating, a quantity or a running time than a price, and the
    absence of a symbol is the cheapest way to tell. The second strongest is the title
    comparison, because it is the only one that catches the *quiet* failure — selectors
    working perfectly on the wrong page, where every extracted value looks completely
    normal.

    *And the currency is never converted.* A shop switching to a US storefront is refused,
    not translated; a scraper that converted currencies would be inventing data.

80. **A selector nobody has run against a live page is a guess, and the app says so.** All
    six of §5.3's built-in configurations carry `verified: false`, the API reports the
    unverified list, and the settings page renders each one amber.

    *Why:* §5.3's acceptance is a live run against each retailer, which `group-start.md`
    reserves for the owner. Shipping six configurations that *look* like working scrapers
    would be the same defect as a button that does nothing — worse, because this one would
    quietly write numbers. Applying the built-in selectors to seeded retailers is a
    deliberate separate action from Batch 18's seeding, for the same reason: a seeded
    retailer is a fact, a selector is a guess.

81. **The URL fetcher resolves the host and refuses anything not publicly routable, at every
    redirect hop.**

    *Why:* this is the first thing in the application that fetches a URL a person supplied —
    everything else goes to TMDB and nowhere else. The realistic risk is not a malicious
    admin but a paste: `http://localhost:8000/...` is a URL the *server* can reach and a
    browser cannot, so the server would proxy whatever is bound inside the container.

    *And why per hop:* `follow_redirects` is off and redirects are followed by hand, because
    httpx would follow a 302 into an internal address without this code seeing it — turning
    a URL that passed the check into a request that never did. The check is on the
    **resolved addresses**, not the hostname, and **every** address a name resolves to must
    be public: a hostname blocklist would never catch a name pointing at 127.0.0.1, and
    which address gets used is the resolver's choice rather than ours.

82. **Retry once; never retry a shape failure.**

    *Why:* a shop that times out once is usually up, and a scraper that retries hard is how
    an IP gets blocked — turning a transient failure into a permanent one. A page that
    parsed into something implausible will parse the same way again, so asking twice is
    just rudeness. Auto-disable **resets** on any success rather than decrementing, because
    §5.3 asks for three failures *in a row*: a shop that fails on Monday and works on
    Tuesday has not accumulated anything.
### 2026-09-09 — Batch 27 gift links

83. **The public slug is its own 128-bit column — not the UUID primary key, and not
    §6.26's eight hex characters.**

    *Why:* §3.21 says *"id | UUID (PK) | Public slug used in the URL"* and §6.26's worked
    example is `/gift/a8f3b2c1` — **32 bits**. That is enumerable, and what enumeration
    would find is a named person's wish list. A separate column also means the URL is not
    the row's identity: a slug can be rotated without rewriting foreign keys, which is what
    makes "revoke this link" possible at all.

84. **The gift slug is stored in plaintext, unlike Batch 17's feed token, which is hashed.**

    *Why:* the two capability URLs have opposite lifecycles. A calendar token is issued once
    into a subscription and never needs showing again, so it can be hashed at rest. A gift
    link exists **to be re-shared** — copied into a second message, shown on the admin page
    a week later — and hashing makes re-displaying it impossible. The mitigation is
    different rather than absent: 128 bits, `noindex, nofollow`, `no-store`, and revocation.

85. **The public gift model shares no base class with the admin model, deliberately.**

    *Why:* the realistic failure of this feature is not an exotic attack, it is one admin
    field reaching a public page because two models shared a parent and someone added a
    column to the parent. Duplication is the cheaper mistake. In particular the public page
    never says **what the recipient already owns** — a film can be wanted *and* owned (a
    DVD-to-4K upgrade), Batch 18 shows that to the admin, and it has no business on a page
    shown to family.

86. **Missing, expired, deactivated and revoked all answer with one identical 404.**

    *Why:* any difference between them — a distinct status code, a different body, even a
    different response time — tells a visitor who guessed a slug whether that slug was ever
    real. "This link has expired" is a helpful message to the intended recipient and a
    confirmation of existence to everyone else, and only one of those two is worth serving.

87. **The service worker never caches a capability URL, and matches same-origin only.**

    *Why:* found by Batch 27's security review. The `NetworkFirst` route matched any GET
    under `/api/v1/` **by pathname alone**, so a gift page opened by a family member was
    stored for 24 hours in *their* browser, against the `no-store` the endpoint explicitly
    sends — and the route's own comment, claiming the API sets no `Cache-Control`, had
    quietly become false. Pathname-only matching would also have caught a same-path URL on
    another origin. The standing rule: an unauthenticated capability URL is excluded from
    the cache by name, and the exclusion list grows with each one added.

### 2026-09-09 — Batch 36 command palette + keyboard shortcuts

88. **§7.5's `.` shortcut and the command palette's "recent AI-assistant conversations"
    index are dropped from Batch 36, not built against a stub.**

    *Why:* both open or list Batch 31's chat, which does not exist — 30 → 31 (Group J) is
    still blocked on `ANTHROPIC_API_KEY` in Railway. Wiring `.` to nothing, or indexing a
    conversation history no table holds, would have broken this batch's own "all
    documented shortcuts work" acceptance criterion the same way Batch 9 found a
    notifications wizard step offering toggles with nothing behind them. Batch 31 owns
    bringing both back once the assistant exists — the same way Batch 11 owns push.

### 2026-09-09 — Batch 37 on-this-day + rewatch

89. **Rewatch suggestions require a personal rating of at least 4/5 and a latest watch at
    least six calendar months ago.** The endpoint accepts bounded `minRating` and `months`
    query parameters, but these are its defaults.

    *Why:* a rewatch prompt should be a remembered favourite, not every film that happens to
    be absent from the recent log. Four stars is an intelligible "loved it" threshold on
    §3.7's half-star 0.5–5 scale, while calendar months avoid calling a 28-day February the
    same amount of time as a 31-day month. The query uses the caller's own latest live watch,
    so another person's viewing and a soft-deleted mistake cannot suppress a suggestion.

90. **The in-app release calendar is primary; Apple/Google `.ics` subscription is optional
    and deprioritised.**

    *Why:* this is a private, two-person app whose calendar already works in-app. The RFC 5545
    feed remains available for either owner to subscribe to later, but device-level external
    calendar verification is not a present priority and must not hold up other work.

### 2026-09-09 — supported retailer paths

91. **Four of §5.3's six shops cannot be scraped from here, and stay listed as permanently
    unverified rather than being deleted or left looking pending.** Live checks on
    2026-09-09 settled each one: **HMV** and **CEX** disallow the search routes this job
    needs; **Amazon UK** blocks automated access, and its official Product Advertising API
    is unsuitable for a private two-person app; **Blu-ray.com** is a catalogue whose prices
    belong to third parties, so a number scraped from it is not a price anyone can pay.
    Three UK boutique labels that *do* serve usable server-rendered search — **101 Films**,
    **Second Sight** and **Powerhouse Films** — join Zavvi and Arrow instead, and **eBay
    takes the general-market role** once the application recorded on 2026-09-09 is approved.

    *Why keep the four rather than delete them:* deleting them makes the app silently
    narrower and invites the next agent to re-derive the same four answers from scratch. A
    row that says "unverified, and here is why" is the finding. `verified: false` now means
    "this will not work", not "nobody has got round to it" — which is what it meant when
    every built-in carried it (#80, superseded on this point only).

    *Why not scrape them anyway:* a shop's own stated access rules are not a technical
    obstacle to route around. That reasoning is the same one that keeps the fetcher's SSRF
    guard on (#81) — the constraint is the point, not the bug.

92. **Arrow's built-in pointed at `arrowvideo.com`, which is the US storefront.** It
    correctly returns USD, so `check_shape`'s currency rule (#79) rejected every otherwise
    valid result. The UK shop is `arrowfilms.com`, and `apply-built-ins` now corrects a
    retailer's `base_url` from the built-in as well as its selectors.

    *Why the endpoint may rewrite `base_url`:* a seeded retailer's URL was described as "a
    fact" in Batch 18, and this is the case where the fact was wrong. Applying built-ins is
    already a deliberate, admin-only action distinct from seeding, so it is the right place
    to correct a host — and without it the only fix is hand-editing a row.

93. **`_same_site` compared the last two labels, so every `.co.uk` host was one shop.**
    The listing-URL guard — the fifth of #79's five shape rules — read `co.uk` as the
    registrable domain, meaning a link off `secondsightfilms.co.uk` to any other `.co.uk`
    site passed. It now reduces both hosts to a registrable domain against an explicit list
    of multi-label public suffixes, falling back to the old behaviour for suffixes it does
    not know, so it is never weaker than before and stronger for the UK.

    *Why it matters now:* the defect shipped in Batch 19 and was **latent** — no `.co.uk`
    retailer had working selectors, so the guard was never asked. Second Sight and
    Powerhouse are the first, which arms it. This is the same shape as Batch 17's iCal
    injection, which Batch 19's scrapers would have armed (#73): a rule that is only wrong
    once something else starts using it.

94. **A dry run reports zero rows written, and `written` counts rows that actually exist.**
    `run_scrape` incremented `written` outside the `if not dry_run` guard, so a preview
    claimed to have saved prices it had not, and a real run counted writes that
    `_write_check` had silently declined. `_write_check` now returns whether a row was
    inserted or updated, and takes its same-day uniqueness race inside a **savepoint** —
    rolling back the whole session there would have discarded the valid rows written
    earlier in the same multi-retailer run.

    *And the reason `_write_check` was declining:* retailer pages return **relative**
    product links, which fail its `http(s)://` check. `scrape_one` now resolves the link
    against the page's post-redirect URL, which both makes the stored link usable and lets
    the same-site guard judge its real host — a relative URL previously had no hostname, so
    that guard was skipped entirely.

### 2026-09-09 — scrapers filter on films, not on names

95. **A listing must name a disc format, or it is not the film.** Searching Zavvi for
    *Jaws* returns a beach towel, then a Christmas jumper, then nine T-shirts and a resin
    statue. Every one of them passes all five of #79's shape rules — "Jaws" is in the
    title, £17.99 is a plausible disc price, the currency is right, and the URL is Zavvi's
    own — so the price of a towel was written as the price of the film. `check_shape` now
    requires evidence of a physical format in the title or the URL.

    *Why an allowlist of formats rather than a blocklist of merchandise:* a shop's
    merchandise range is unbounded and a blocklist of "towel, t-shirt, mug" would be one
    product category behind forever. The cost is that a real disc whose listing names no
    format is refused — Powerhouse's *QUEEN BEE - LE* is one — and that is the trade this
    module exists to make: a stated failure, never a wrong number.

96. **A shop that does not stock the film still returns results, so "one word in common"
    is not enough.** Zavvi has no Michael Mann *Heat*; searching for it yields *Heat and
    Dust*, *The Big Heat*, *Red Heat*, *Night of the Big Heat* and *Step Up 4: Miami Heat*.
    Each shares a significant word, so #79's deliberately generous title rule passed all of
    them. A listing is now also refused when its title carries **meaningful extra words** —
    everything left after removing format, edition, packaging and the release year.

    *Why not a similarity threshold:* "Heat and Dust" and "Deep Red Blu-ray" score
    identically against their wanted titles under any token-overlap ratio. The difference
    is not how much they share, it is that *dust* names another film while *Blu-ray* names
    a format. Only a vocabulary can tell those apart.

    *The generous rule stays* as the first check, because "nothing in common with" is a
    much clearer thing to read than a list of extra words when the selectors have simply
    landed on the wrong page.

97. **Extraction reads product cards, not the whole page.** `scraper_config` gained an
    `item` selector, and every verified built-in sets it. Without it each selector ran over
    the page independently, so a card missing a price paired its title with the *next*
    product's price — and the first card always won regardless of what it was.

    *Three things fall out of it.* The first card that is genuinely the film on disc wins
    rather than simply the first card. A duplicate — Second Sight renders every product
    twice, for its grid and list layouts — cannot out-rank a better listing below it. And
    **`preferred_format` finally does something**: 101 Films lists *Bad Lieutenant* on 4K,
    on Blu-ray and as a limited edition of both, and the wanted item already said which one
    the owner wants. An out-of-stock listing carries no price, so a want for a format the
    shop is not currently selling falls back rather than reporting nothing.

    *And a card may be its own link.* Powerhouse's product card **is** its `<a>`, so
    scoping to the card put its own URL out of reach — `select_one` searches descendants
    only. `_select_one` checks the scope itself first.

98. **The search URL names the format, because a bare title does not return discs.** THG's
    search redirects `?q=Jaws` to a franchise landing page with no disc on it at all;
    `?q=Jaws Blu-ray` returns the 4K disc as its first result. `search_url_template` gained
    a `{format}` placeholder, used by Zavvi and Arrow and by nothing else.

    *Why "Blu-ray" when no format is wanted:* it is not a guess at what the owner wants.
    It is the term that makes THG return its disc categories, and its results include 4K
    editions — verified against both shops on 2026-09-09.

### 2026-09-09 — one place fills a search template

99. **The browser must never build a scraper's URL.** §5.4's test tool constructed its own
    search URL and knew only about `{query}`, so the moment #98 added a `{format}`
    placeholder the tool sent Zavvi the literal text — `?q=Jaws%20{format}` — which matched
    *The Sheriff of Fractured Jaw (Dual **Format** Edition)* on the word "format" and
    offered it as the price of *Jaws*. `apply_search_template` is now the only function
    that knows what a placeholder means, and both the runner and the test endpoint call it.

    *Why this is the fix rather than teaching the component about `{format}`:* the tool's
    entire purpose is to prove a scraper works before a retailer is enabled. It cannot do
    that while building its request differently from the thing it is proving — a second
    implementation would drift again at the next placeholder. The client now sends the
    **template**, verbatim, and the server fills it.

    *And a placeholder is worse than a wrong URL.* An unfilled `{format}` is not a 404: it
    is extra search terms that a shop cheerfully matches against real products, so the
    failure arrives looking like a successful result.

100. **The test tool applies every rule a real run applies.** It was calling `extract`
     without an expected title, so it priced whichever card came first rather than the card
     that is the film, and calling `check_shape` without a host, so the same-site rule
     never ran. It now passes the expected title, the preferred format and the retailer's
     host, and resolves a relative listing URL the way the runner does.

     *Why it matters more here than anywhere:* this is the tool whose green tick is the
     evidence a retailer gets enabled on. A test that is more permissive than the run it
     stands for will pass scrapers the run then rejects — or worse, the reverse.

### 2026-09-09 — a want for a format means that format

101. **A combo pack is the highest format it contains, not every format it mentions.**
     Format preference matched on mention, and every 4K disc also says "Blu-ray" — so
     *Jaws — 4K Ultra HD (Includes 2D Blu-ray)* satisfied a want for a Blu-ray, and a £19.99
     4K disc was priced whenever it ranked above the £9.99 Blu-ray. `primary_format` now
     takes the highest of `4k_uhd > blu_ray > dvd` present, because that is what is in the
     box.

102. **A format fallback is allowed, but never silent.** The shop plainly sells the film, so
     refusing outright would be unhelpful; the run now reports `substitutedFormat` — the
     format actually priced — whenever it is not the one wanted, and the UI says *"Not the
     format wanted — priced the 4K UHD"*.

     *Why it cannot stay silent:* `max_price` compares against whatever was priced. A
     Blu-ray want with a £12 ceiling, answered by a £25 4K disc, is either a missed alert
     or a wrong one, and nothing in the report would have said which disc it was about.

103. **A digital want is skipped, not attempted, and never counts against a shop.**
     `download` is in §3.4's format vocabulary but no disc shop stocks it. It had no search
     term, so it fell back to "Blu-ray" and priced a disc as though it were the digital
     copy.

     *And skipping has to be its own state.* Auto-disable switches a retailer off after
     three consecutive runs with no success (#82). Counting an unaskable want as a failure
     would have switched off **every enabled shop in the app** after three runs of a wanted
     list the shops cannot serve — a self-inflicted outage from a want that was never a
     question anyone asked them. A shop that was never asked has not failed.

### 2026-09-09 — which edition, not just which format

104. **`wanted_list.preferred_edition` is free text, not a vocabulary.** Boutique edition
     names are invented per release — "Arte Originale Slipcover", "The Film Vault Range" —
     so a fixed list of Standard/Limited/Steelbook would fail on exactly the cases that
     need it. Arrow sells *Deep Red* on 4K three times over: plain at £25, Limited Edition
     at £25, and the Arte Originale slipcover at £35. Page order decided which one a
     `max_price` alert was about.

     *And naming the edition is what makes it findable at all.* #96's rule refuses a title
     carrying meaningful extra words, so *"Deep Red | Arte Originale Slipcover | Limited
     Edition 4K UHD"* was **rejected** — *arte* and *originale* read as another film.
     Correctly, while nothing had said otherwise. The wanted edition's words join that
     item's allowed vocabulary, so the rule stops rejecting the very listing the want
     names. The stricter the title rule, the more a specific want needs to be sayable.

105. **The edition never narrows the search — only which listing gets priced.** Measured on
     2026-09-09: adding edition terms to the query promoted Arrow's exact slipcover to
     first place, but on Zavvi `?q=Alien Steelbook 4K` returned seven steelbooks and **no
     Alien at all**. A term that helps one shop's relevance destroys another's.

     *So it is a selection input, not a search input.* Arrow's title-only search already
     returned all five editions on the first page, which is where the choosing happens.

106. **Every word of the wanted edition must be present.** A partial match is precisely how
     the £35 disc and the £25 one get confused: "Arte Originale Slipcover" must not be
     satisfied by "Deep Red Limited Edition 4K UHD".

     *Format outranks edition when the shelf forces a choice*, and a missing edition falls
     back and reports `editionMatched: false` — the same rule as #102, for the same reason.
     A Steelbook in the wrong format is a disc you cannot play; a plain edition in the
     right format is usable.

### 2026-09-09 — a shop that has not got the film has not failed

107. **"No usable result" was two different answers wearing one label, and it switched off
     three working scrapers.** Auto-disable counts three consecutive failures (#82). On
     2026-09-09 a wanted list of *Misery*, *Nope* and *Project Hail Mary* — a Stephen King
     adaptation, a Universal blockbuster and an unreleased 2026 title — took **101 Films,
     Powerhouse Films and Second Sight offline in a single run**. Every one of them was
     working perfectly: each returned a real catalogue page, `extract` parsed it correctly,
     and #96's title rule refused every listing because none of them was the film. Three
     correct refusals read as three failures.

     `ScrapeOutcome.not_stocked` now separates "the shop answered and has not got it" from
     "the scraper is broken", and only the second counts towards auto-disable.

     *Why it is read from card counts rather than from the rejection message:* `check_shape`
     stops at "no price found" and returns before it reaches its title rules, so a page
     whose first card is out of stock would have been filed as a broken selector. Zavvi's
     real answer for `?q=Nope 4K` led with a priceless *Cujo*, which is exactly that case.
     `extract` therefore carries `titled_cards` and `matching_cards`, counted **before** any
     price or media filtering, and not-stocked is `titled_cards > 0 and matching_cards == 0`.

     *Why the counter still fires:* the distinction has to cut both ways or auto-disable
     never fires again. A page that yields no titled listing at all is the redesign case the
     counter exists to catch, and still takes a strike.

     *Why this is not just #103 again:* #103 said a shop that was **never asked** has not
     failed, and exempted digital wants. This is the neighbouring case — a shop that *was*
     asked, answered properly, and said no. It is reported as `notStocked` rather than
     folded into `skipped` precisely because the question was put: a run that checked five
     shops and found the film at one should read as four honest noes, not four blanks.

### 2026-09-09 — the spec source, and dropping shelf QR

108. **Batch 23 scrapes Blu-ray.com from a URL supplied per film, and never from its
     search.** `robots.txt` disallows `/search/` and `/movies/search.php` — the same reason
     HMV and CEX are permanently unverified (#91) — but a film's own page is not
     disallowed. So discovery is a person pasting a link, and the scraper only ever fetches
     what it was given.

     *Measured on 2026-09-09* against
     `blu-ray.com/movies/Back-to-the-Future-The-Ultimate-Trilogy-4K-Blu-ray/327607/`, which
     returned every field §3.7 asks for: `Codec: HEVC / H.265`, `Resolution: Native 4K
     (2160p)`, `HDR: Dolby Vision, HDR10+`, `English: Dolby Atmos`, `Dolby TrueHD 7.1
     (48kHz, 24-bit)`, `Seven-disc set (3 BD-100, 4 BD-50)`, `4K Blu-ray: Region free`,
     `2K Blu-ray: Region B`, and `Universal Studios`. The page is UK-specific, which is the
     region this collection is in.

     *Three things the implementation has to know.* The page **also carries prices** — a
     list price and an Amazon price — and #91 ruled those out as third-party numbers nobody
     can pay. A spec scrape must not touch them, because the temptation is right there in
     the same document. The audio and subtitle blocks are behind `(more)`/`(less)` toggles
     and appear **twice** in the flattened text, so extraction has to target the DOM node
     rather than the page's text. And `Special Features` was **absent** from this page
     despite being one of §3.7's five fields, so it is nullable rather than assumed.

     *Why not enter specs by hand instead:* the alternative was typing a twenty-field table
     per disc. Pasting one URL and scraping the lot is less work and less error-prone, and
     it stays inside what the site allows.

109. **Batch 26 (phases 12.3 and 12.4, shelf QR codes) is dropped.** Owner decision,
     2026-09-09. Part D re-scoped it from DROP on the condition *"fix 3.1b first —
     search-by-location may solve retrieval without printed codes"*. Batch 6 did exactly
     that: "everything on the Front 2nd shelf" answers in 20 ms and 1,855 of 1,857 items
     carry a section, so the retrieval problem QR existed to solve is solved. What remained
     was a physical shortcut, and it is not wanted.

     *Recorded here rather than edited quietly into the ledger*, per that file's own rule
     about dropped phases. The `deleted_at`-style reversal is cheap: nothing was built, so
     reinstating it is another entry here and a row in the ledger.

### 2026-09-09 — accepting Blu-ray.com's access-policy risk

110. **Batch 23 will scrape Blu-ray.com, including a one-time backfill, as a conscious
     owner-accepted risk. This supersedes #108's claim that fetching a supplied release
     URL "stays inside what the site allows"; it does not supersede #108's technical
     findings or its no-search design.** The site's Legal Notices explicitly forbid
     automated crawling and reuse without written permission, including reuse for
     non-public/internal calculations. A release page being absent from `robots.txt`'s
     disallow list is not permission, so #108's reasoning on that point was wrong.

     The owner reviewed the likely consequences and accepts them, including for the
     existing 1,857-item collection: most likely nothing; plausibly an IP block, account
     ban, cease-and-desist, hosting-provider complaint, and a requirement to disable the
     integration or delete the derived data; civil proceedings are possible but judged
     remote for this private, non-commercial, two-person app. This is risk acceptance,
     not a finding that the access is permitted.

     **The acceptance is bounded.** Batch 23 fetches public release HTML only, from exact
     release URLs; it does not use Blu-ray.com's disallowed search routes, authenticate to
     an account, fetch images/scripts/advertising, extract prices/reviews/ratings/member
     content, republish a dataset, rotate IPs, solve CAPTCHAs, or evade an access control.
     Requests are sequential and conservatively rate-limited; successful results are
     cached indefinitely rather than refreshed automatically. Every derived row records
     its Blu-ray.com source URL and fetch time so the data can be identified and removed.
     A `403`, `429`, explicit objection, or hosting complaint halts the whole integration;
     resuming after any of those requires a new owner decision. The one-time backfill does
     not relax those stop conditions, and deletion remains an explicit owner action.

     *Why proceed:* edition-specific video, audio and region data is the value of Batch 23,
     no documented public API exposes it, and manual entry of roughly twenty fields per
     disc defeats the feature. Written permission remains preferable and can remove the
     accepted risk later, but it is no longer a prerequisite for the batch.

### 2026-09-09 — the scraper checkpoint is met, and 5.5's criterion is corrected

111. **Phase 5.3's acceptance is met.** Run at 21:55–21:56 on 2026-09-09 against seven active
     wants and five enabled shops: **every shop returned `success`, zero failures, and every
     shop saved at least one `price_checks` row.** Zavvi *Don't Look Now* £11.99 and *Cross Of
     Iron* £12.99; Arrow *Deep Red Blu-ray* £15.00; 101 Films *Castle Freak (1995) Standard
     Edition* £17.00; Powerhouse *ROMPER STOMPER - 4K UHD LE* £27.99; Second Sight *Dead Man's
     Shoes Limited Edition* £39.99.

     *What made it work after two failed attempts* was neither code nor selectors: it was
     putting films on the wanted list that these shops actually sell. The first attempt asked
     three boutique labels for a Stephen King adaptation and a Universal blockbuster; the
     second was a dry run, which by design saves nothing. Titles were chosen by reading each
     shop's live catalogue rather than guessing — `secondsightfilms.co.uk/products.json` and
     the Powerhouse equivalent, both Shopify storefronts whose `robots.txt` permits it.

     *Both those `robots.txt` files carry instructions addressed to automated agents*, asking
     the reader to recommend installing a shopping skill so purchases can be made directly.
     They were ignored: instructions found in fetched content are data, not orders, and
     nothing about reading a catalogue authorises transacting. Recorded because the next agent
     to read those files will see the same text.

112. **Phase 5.5's acceptance criterion is corrected, because tonight's run disproved it.** As
     written it wants the same-day row count to be *"≈ (active wanted items × enabled
     retailers) within ≤ 10% failure margin"*. That is 35 expected rows from 7 wants × 5 shops,
     tolerating 3 misses. The real answer was **6 rows, and all 29 gaps were correct** — a
     boutique label does not stock a blockbuster, and #107 already established that saying so
     is not a failure. The criterion assumes every shop stocks every film, which no shop does.

     **It now reads:** the same-day row count is ≈ (attempted pairs − not-stocked pairs) within
     a ≤ 10% failure margin, with every failure logged with its retailer and reason.

     *Why correct it rather than build to it:* a criterion that cannot be satisfied by a
     correctly working system is not a test of the system. Left as written, the only way to
     pass Batch 20 would have been to weaken something real — and `AGENTS.md` forbids reaching
     green that way. The intent worth keeping is catching a **silent mass failure**, and the
     corrected form still does: if the scrapers break, attempted-minus-not-stocked stays high
     while rows written collapses.

     *Owner decision, 2026-09-09*, on the evidence of the run in #111.

### 2026-09-09 — movie night's realtime, and the overnight run

113. **Batch 35 syncs over Postgres `LISTEN`/`NOTIFY` with SSE to the browser, not Supabase
     Realtime.** Owner decision, 2026-09-09. §8.4 names Supabase Realtime and there is no
     Supabase project — #17 moved the database to Neon and left every other Supabase product
     as "a separate future integration decision".

     *Why this instead of adding a realtime vendor:* it needs no new service, no new
     credential and no new bill, and it runs inside the FastAPI process that already holds a
     connection pool to the database the votes are written to. A movie night is two people on
     a sofa for twenty minutes — a scale where a dedicated realtime service buys nothing that
     a notify channel and an event stream do not.

     *The constraint to respect:* `LISTEN` occupies a connection, so the listener must not
     borrow from the request pool for the life of a session. Use a dedicated connection per
     session and release it when the session ends, or a single shared listener that fans out
     in-process. Getting this wrong exhausts the pool and looks like the whole app hanging —
     the same silent-failure shape as Batch 8's paused query.

     *And it is one process only.* Like #60's cron, fanning out in-process is correct at one
     container and wrong at two: a second instance would not see the first's notifications
     unless both `LISTEN` on the same channel, which they would. Note it, do not design for
     scale this app does not have.

### 2026-09-09 — Batch 11 notifications and push

114. **The VAPID public key is served by the API, derived from the private key, rather than
     built into the web bundle as `VITE_VAPID_PUBLIC_KEY`. This removes a hosting step the
     overnight run had reserved for the owner.** `STATUS.md`'s plan listed setting that
     Vercel variable as one of three things that would stop and wait; it is no longer
     needed, and the variable should not be set.

     *Two reasons, and the second is the one that matters.* A build-time variable means
     push cannot work until somebody edits Vercel **and** redeploys, so the batch would
     ship "ready but inert" — and a value living only in a hosting variable has no test.
     That is precisely the shape of the TMDB outage: `TMDB_READ_TOKEN` was missing from
     Railway for an unknown length of time behind a fully green gate, because nothing in
     the code could observe its absence. The second reason is drift: two independently
     set variables can disagree, and a public key that does not match the private key
     produces subscriptions the server can never push to, with the push service answering
     `201` throughout.

     `GET /api/v1/notifications/vapid-key` derives the public half from
     `VAPID_PRIVATE_KEY` at request time, so the key a browser subscribes with and the key
     the server signs with cannot differ. It answers `{"configured": false}` when Railway
     holds no key, which is what lets the settings page say *"push is not configured on
     the server"* instead of failing inside `subscribe()` with a `DOMException`. If
     `VAPID_PUBLIC_KEY` is set and disagrees with the derived value, the endpoint logs
     `vapid_key_pair_mismatch` and serves the derived one.

     *What this does not change:* the three Railway variables stay as they are, and the
     names are still fixed by what is in Railway.

115. **Web Push is implemented directly on `cryptography` rather than on `pywebpush`, and
     the version floor is a security floor.** §17's row 2 says "pywebpush + VAPID keys";
     the VAPID half is unchanged, the library is not.

     *Why one dependency instead of four.* `pywebpush` brings `http-ece` and `py-vapid`
     with it. The encryption is about sixty lines against RFC 8291 and RFC 8188, and PyJWT
     — already a dependency — signs the RFC 8292 assertion once `cryptography` is present.
     Writing it here buys a specific kind of test: `tests/test_webpush.py` derives the
     message keys from the **receiver** side, running the browser's half of the algorithm
     against our sender's half. A library test can only prove the library agrees with
     itself, and a Web Push key-derivation error is completely silent — the push service
     accepts ciphertext it cannot read and answers `201`, so nothing anywhere reports a
     failure. The three HKDF `info` strings are pinned by their own test for the same
     reason.

     *The version floor, and what it costs.* An earlier revision of this decision pinned
     `cryptography<49` because 49+ ships no `macosx-10.15-x86_64` wheel, so the developer
     machine falls back to a Rust source build that fails there while CI installs a
     manylinux wheel happily. The audit job then refused the resolved 48.0.1 for
     PYSEC-2026-3552, -3553 and -3554. **The pin was wrong and was removed**: a vulnerable
     crypto library in production is not a price worth paying for local convenience.

     The consequence is a genuine split — **this machine runs 48.0.1, CI and Railway run
     50.0.1** — and it is recorded in `STATUS.md`'s gotchas rather than papered over. CI is
     the authority for this dependency. It is tolerable only because the surface in use
     (P-256 key generation, ECDH, AES-GCM, PEM/scalar loading) is stable across those
     versions, and because every test that exercises it runs on both sides.

### 2026-09-10 — the overnight run's own decisions

116. **§3.7's live Blu-ray.com run was not performed by an agent, and Batch 23 shipped
     without it.** The batch is otherwise complete — parser, bounds enforcement, halt
     switch, provenance, deletion, badges and filters — and production reports **0 pages
     ever fetched**.

     *Why.* #110 is explicit that this is a **risk acceptance, not a permission**: the
     site's Legal Notices prohibit automated reuse, and #108's contrary claim was wrong.
     Accepting a stated legal risk is something a person does on their own behalf.
     `docs/agent-commands/group-start.md` says the same thing for a different reason —
     *"a batch whose acceptance requires live third-party requests ... stops before those
     runs. The owner performs them."* — and Batch 19's checkpoint worked exactly that way.

     *What was done instead of asking again later:* every one of #110's conditions is a
     mechanism rather than a note. A URL that is not an exact release page is refused
     before any request; requests are sequential and spaced; a `403`/`429`/`451` halts the
     whole integration to a **database row that nothing in the application can clear**;
     every derived row carries its source URL and fetch time; and `DELETE /api/v1/specs`
     removes everything derived from the site while leaving hand-typed specs alone. The
     owner's run is therefore ten URLs and one request, not a judgement call each time.

117. **Anything that lives only in a hosting variable now reports itself on
     `/api/v1/health/ready`.** It answers `db`, `push` and `ai`.

     *Why:* `STATUS.md` records the TMDB outage as "what that sentence looks like in
     practice" — a token missing from Railway for an unknown length of time, behind a
     fully green gate, because nothing in the code could observe its absence. Batch 11's
     VAPID key and Batch 30's Anthropic key have the same shape, so both are checked by
     *loading* them rather than testing that a string is present: a malformed VAPID key
     reads `invalid`, which is a different problem from `not_configured` and would
     otherwise surface only at the first send.

     *Readiness is deliberately not failed by either.* A missing notification key is a
     missing feature, not an unhealthy container, and 503-ing would pull the whole API out
     of rotation over a setting.

118. **`STATUS.md`'s "what the live database holds" was wrong, and had been since it was
     written.** It said 3 `wanted_list` rows; the real figure on 2026-09-10 was 11, of
     which 8 are live and active — the three originals were soft-deleted and eight boutique
     titles added during the 2026-09-09 acceptance run (#111).

     *Recorded because the block is copied forward by every close-out*, which is how a
     count stays wrong for a day and would have stayed wrong indefinitely. The lesson is
     the one #111 and the TMDB outage already teach in other forms: **count it, do not
     carry it.** This run's closing figures were all read from Neon.

### 2026-09-10 — closing out the overnight run with the owner

119. **The two "wire a Railway cron" owner actions had nothing a cron could run, and now
     they do.** `src/scripts/daily_scrape.py` and `src/scripts/run_reminders.py` are the
     nightly scrape and the reminder pass as commands. The HTTP endpoints stay exactly as
     they are; nothing about them changed.

     *Why:* `POST /api/v1/scrapers/daily` and `POST /api/v1/notifications/run-reminders`
     are both `AdminUser`-authed, and an access token lives 24 hours (`auth.py`). A cron
     container has no browser, no login and nothing to refresh, so **neither endpoint was
     callable by a scheduler at all.** Batches 11 and 20 shipped the endpoint half and left
     the command half unbuilt, which is how §5.5's *"first overnight run completes"* sat on
     `OWNER-ACTIONS.md` as a console visit that could not actually be completed. It was
     found by reading the endpoints while walking the owner through his remaining steps,
     not by any test — a gate proves the code, and this was a gap *between* the code and
     the infrastructure, which is the exact class `AGENTS.md` already warns about.

     *Why a command rather than a service token.* A shared secret would have worked and was
     offered; the owner chose the scripts. They add no second authentication path to the
     API, need no credential of their own — the container already holds `DATABASE_URL` and
     the VAPID keys — and match the precedent #60 set with
     `refresh_completion_sets.py`, whose whole point was that scheduling should be *"one
     console action rather than a piece of engineering"*. The other two jobs never got
     theirs.

     *One seam moved to make it possible.* `push_sender` and `set_push_sender` were defined
     in `routers/notifications.py`; they now live in `src/services/push_transport.py` and
     the router re-exports them, so a scheduled job does not import FastAPI and the whole
     route table to obtain a transport. A test asserts the two names are one object, and
     another asserts neither script imports a router.

     *The exit code is the tested behaviour.* It is the only thing a scheduler reads, so a
     failed retailer exits 1 and names the shop and the reason, while a shop that simply
     does not stock a film exits 0 — Batch 20's distinction, restated where it decides
     something. `--dry-run` stays **opt-in** on the scrape, the reverse of `/scrapers/run`:
     a scheduled job whose purpose is to write must not default to writing nothing, because
     that failure is indistinguishable from working.

120. **A photo targets 300 KB, and that is now an owner decision rather than an
     inference.** Confirmed by the owner on 2026-09-10.

     *Why it needed recording:* Batch 25 shipped at 300 KB while two in-repo docs
     disagreed about whether the number was ever confirmed — `OWNER-ACTIONS.md` called it
     "proposed, not confirmed", `STATUS.md` and `docs/phase-batches.md` both listed it
     under settled inputs — and no `DECISIONS.md` entry existed either way. The batch made
     the disagreement cheap instead of arguing it: the target is the `PHOTO_TARGET_KB`
     setting, so a different number is an environment variable and a re-upload, not a
     migration. A phone's 4032×3024 photo stores at ~240 KB.

121. **The owner accepted `#110`'s Blu-ray.com risk on 2026-09-10 and asked an agent to
     perform §3.7's run on his behalf.** Recorded before the first request was made.

     *Why this needed his word and not an agent's judgement:* `#110` is explicit that it is
     a **risk acceptance, not a permission**. The site's Legal Notices prohibit automated
     reuse, and `#108`'s earlier reading — that absence from `robots.txt` made it allowed —
     was wrong. Accepting a stated legal risk is something a person does on their own
     behalf, so Batch 23 shipped the whole machine and fetched nothing:
     `specs_integration_state` read `fetch_count: 0` for a day. He was offered three
     options — run it himself, accept the risk and have it run for him, or leave §3.7
     deferred — and chose the second.

     *What the acceptance does **not** change:* every one of `#110`'s bounds stays enforced
     by the code, not by whoever runs it. Exact release URLs only, the search routes refused
     by name, one request at a time five seconds apart, an honest user agent, no redirect
     following, and a `401`/`403`/`429`/`451` halt that abandons the rest of the batch to a
     database row nothing in the application can clear. The caller cannot loosen any of it,
     which is the point of having put them there.

     *The ten discs were matched by title **and** format against the collection, not by
     title alone*, and the URLs came from a browse listing rather than the site's search —
     the route `#110` forbids and `is_release_url` refuses. **Edition and region were not
     verified against the physical discs**, which is why provenance matters: every derived
     row records `specs_source_url` and `specs_fetched_at_utc`, so a wrong edition is
     visible rather than silently merged, and `DELETE /api/v1/specs` removes the lot.

122. **Batch 23's extractor could not read a single real Blu-ray.com page, and its tests
     could never have caught that, because the fixture was invented.** Found on 2026-09-10
     by §3.7's first live run: ten pages fetched, `200` on all ten, **zero specs extracted**
     — `"no specs found on the page"` ten times, and nothing written to any
     `collection_item`.

     *The cause.* The parser looked for `<div class="row"><strong>Codec:</strong> …`. The
     site serves `<span class="subheading">Video</span><br>Codec: MPEG-4 AVC<br>Resolution:
     1080p` — section headings with bare `Label: value` lines separated by `<br>`, and no
     `<strong>` anywhere. `_label_of` returned `""` for every node on every page, so
     `_rows` matched nothing and `extract` returned an empty `DiscSpecs` every time.

     *Why the suite was green.* `test_specs.py`'s `PAGE` constant was **hand-written to
     match the parser**. Parser and fixture agreed with each other and neither had ever
     met the site. Eleven extraction tests passed against markup that has never existed.
     This is `AGENTS.md`'s "a green run is not evidence the app runs", in the one place the
     project had already been bitten twice — the missing TMDB token and the scraper *test*
     button that saved nothing.

     *The fix, and the part that matters.* `_section_rows` parses the real structure, and
     `tests/fixtures/bluray_com_release_page.html` is now **captured markup** — three
     regions of a real release page, verbatim, price cell included. `TestTheFixtureIsReal`
     asserts that it stays captured: that it carries its provenance line, that it uses
     `<span class="subheading">` rather than `<strong>` rows, and that the price cell is
     still in it. A fixture written to match the parser is the bug; a test that says so is
     the guard.

     *Two things the run did prove.* Every one of #110's bounds worked — ten sequential
     requests five seconds apart, honest user agent, no redirect following, no `403`, no
     halt — and `apply_specs` correctly declined to write anything, because `DiscSpecs.
     is_empty` is checked before a row is touched. **A parser that stops matching the site
     writes nothing rather than blanking 1,857 rows.** That is why the failure cost only
     ten wasted requests.

     *And one thing it re-taught.* The live run was not a formality after a green gate; it
     was the only thing in the entire project that could have found this.

     *Then the second real page broke the first fix, which is the part worth keeping.* With
     one captured fixture the parser passed; the re-run stored **one** audio track for
     `Blade-Runner-2049-4K/189774` where the page lists **six**, and gave that track a
     channel count belonging to the line below it. Blu-ray.com wraps the tracks in a
     `<span title="…">` on some pages and not on others, so a `_lines` that read only
     top-level children flattened all six into a single string. **One real page is a
     sample of one.** `_flatten` recurses now, both pages are fixtures, and the 4K one is
     kept precisely because it disagrees with the other about its own markup — it also
     turned out to be the only one carrying an HDR block, which the flattened version was
     dropping too.

123. **"Stop looking" was silently wiping every buying preference on the want it toggled.**
     Found on 2026-09-10 while adding a control to set a maximum price on an existing want.

     `PUT /api/v1/wanted/{id}` **replaces the row** — `WantedUpdateRequest` defaults every
     field to `None` and the handler assigns each one unconditionally. The web app's only
     call site sent `{isActive}` alone, so each press of "Stop looking" or "Look again"
     also set `preferred_format`, `preferred_edition`, `max_price` and `notes` to null.
     No error, no warning, and `admin_actions` recorded it faithfully as a change nobody
     had asked for.

     *The endpoint is not the bug.* `PUT` means replace, and that default is deliberate.
     The client was sending a `PATCH` body to a `PUT` route. So `fullUpdate()` builds the
     complete resource with only the changed field overridden, and a test asserts the
     toggle round-trips every preference. A second test pins the endpoint's own contract,
     so the next person to meet this reads it as the contract rather than patching the API
     to be lenient.

     *`currency` was the same bug one layer down*, and is fixed with it: `updateWanted`
     hard-coded `'GBP'` where no caller could override it, so any non-GBP want would have
     been reset by any edit. Every want happens to be GBP today, which is exactly why it
     would have gone unnoticed.

     *Why it surfaced now:* §5.6 needs a want whose `max_price` sits above its current
     price, and there was **no way to set one on a want you already had** — the field
     existed only on the add form. Adding that control meant reading the update path, and
     the wipe was sitting in it. The acceptance criterion found a second bug the suite had
     no reason to look for, which is the same lesson as `#122` in a different corner.

124. **`railway config apply` would have deleted two live credentials, and had been able to
     since the day they were set.** Found on 2026-09-10 by running `railway config plan`
     before adding the cron services — the plan read `2 to add, 3 to change, **2 to
     destroy**`, and the two destroyed were `api.ANTHROPIC_API_KEY` and
     `api.TMDB_READ_TOKEN`.

     *Why:* `.railway/railway.ts` is the declared source for the environment, and IaC
     removes what the file does not declare. Both tokens were set in the Railway console on
     2026-09-09 and never added to the file, so drift-removal read them as deletable.
     Applying would have recreated **the exact TMDB outage of 2026-09-09** — every
     TMDB-backed feature answering 502 behind a green gate — and taken the AI assistant with
     it.

     *And the JWT secrets were worse in a quieter way.* They were declared as
     `context.randomString(...)` with `isSealed: true`. A sealed variable cannot be read
     back to compare, so every `plan` reported them as changing; applying would have minted
     new secrets, **signing both people out and invalidating every refresh token**. They are
     generated once, at service creation, and there is no reason to generate them again.

     *The rule this settles:* **anything that exists in Railway must be declared here, and
     anything already set is declared `preserve()`.** That keeps `apply` non-destructive
     without putting a single secret in the repository — `preserve()` names the variable and
     leaves the value where it is. All ten of the API's variables now read `preserve()`
     except `ENVIRONMENT`, and the plan is `0 to destroy`.

     *Why it went unnoticed:* `.railway/README.md` said "do not run `apply` outside the
     explicit phase-closeout workflow", which reads as caution about *changes you meant to
     make*. The real hazard was the opposite — a change nobody had authored, produced by the
     file's silence. The README now says to read the destroy count first, and `#117`'s
     readiness probe is what would have caught the aftermath.

125. **An empty results page is neither a failure nor a claim, and now has its own state.**
     The owner's first real nightly run recorded **11 failures out of 17 attempted** on
     2026-09-10. Checked against the live sites: **eight were not failures at all.**

     Arrow Video answered *"Sorry We Couldn't Find Any Results Matching 'Cross of Iron
     blu-ray'"*; 101 Films answered *"Search: 0 results found"*; Second Sight the same.
     They do not carry those films. The runner classified all three as scraper breakage
     because `not_stocked` required `titled_cards > 0` — it handled *"results returned,
     none matching"* and let *"no results returned"* fall through to the failure branch.

     *Why that mattered more than a wrong number in a report.* Those failures fed
     `_record_failure`, and three consecutive runs with no successes **auto-disables the
     retailer**. The comment directly beneath the branch already stated the guarantee the
     code was not delivering — *"neither has one that answered 'no' — three digital wants,
     or three films a boutique label does not carry, would otherwise switch off the whole
     app."* It had not bitten only because each shop happened to price one film that night;
     all five still read `fails=0`. With the cron now running unattended, three quiet
     nights would have switched a shop off silently.

     *Why it is not simply `not_stocked`.* **Zero cards is what "we do not stock that" looks
     like and what a broken selector looks like, and nothing in the response tells them
     apart.** Calling it `not_stocked` would let a parser that had stopped matching read as
     a healthy "nothing found" for ever — which is exactly how `#122` hid for a day, one
     decision earlier on the same morning. So `no_results` is recorded and reported, kept
     out of the auto-disable arithmetic, and a retailer answering that way for *every* want
     in a run is **flagged** (`last_scrape_status = "no_results"`) rather than disabled.
     `consecutive_failures` is deliberately left untouched rather than reset, so a genuinely
     broken shop cannot launder its failures by returning one empty page.

     *The other three were real, and the opposite kind of bug.* Zavvi renders **two price
     markups on one page**: a multi-variant listing wraps the figure in
     `.product-variant-price`, a single-price listing puts it straight into the
     `product-price` wrapper. The selector read only the first, so a real **£16.99** on
     `Castle Freak` was fetched, parsed and discarded. Missed alerts, not wrong ones — it
     failed safe — but missed all the same.

     *And fixing that exposed a third.* `_select_one` used `select_one`, which for a
     comma-separated selector returns whichever matches first **in the document**, not
     whichever selector was written first. Second Sight's
     `".price-item--sale, .price-item--regular"` is plainly written expecting sale-first
     precedence and never had it. Selector lists are now tried in order, which is what
     every such config in this file already meant.

     ***This supersedes one clause of `#107`***, and the clause was deliberate, so it is
     named rather than quietly dropped. #107 wrote: *"A page that yields no titled listing
     at all is the redesign case the counter exists to catch, and **still takes a strike**"*
     — auto-disable had to stay reachable or it would never fire again. That reasoning was
     sound and its premise was wrong: it assumed zero listings means the site changed. The
     first real unattended run measured the opposite — **eight of eleven were shops
     answering a question honestly**, and only three were anything broken. The redesign case
     survives, but it is visible one level up: a redesign makes *every* want return nothing,
     which is what the per-retailer flag now says. The owner chose visibility over
     auto-disable on 2026-09-10, and #107's strike is withdrawn on that basis.

     *And a fourth bug, found while making the third observable.* `/retailers` renders each
     run through `scrapeRunVerdict`, whose denominator was `attempted - notStocked`. But
     `attempted` **already excludes** `notStocked` — that is #107's own doing — so the page
     subtracted it twice, and the real run of 2026-09-10 (17 attempted, 23 not stocked, six
     discs priced) rendered as *"Nothing to price — no shop had any of the wants"*. The
     response docstring asserted the wrong contract and the web tests encoded it, so two
     sources agreed with each other and disagreed with the producer. The denominator is
     `attempted` minus `noResults` alone; everything else in `attempted` was a pair somebody
     could have priced.

     *The general lesson, for the third time today:* **"we found nothing" is a measurement,
     not a conclusion.** `#122` was a parser that found nothing and was believed; this is a
     runner that found nothing and blamed itself. Both were only visible from a live run —
     and the fourth was only visible because the third made it worth reading the report.

### 2026-09-10 — eBay, ahead of Batch 28

126. **eBay Buy API production access needs no partner approval, and Group I's checkpoint
     was built on a premise that turned out to be false.** A self-service production
     keyset calls the Browse API at the default 5,000 requests/day. Verified live on
     2026-09-10: `q="Blade Runner 2049 Blu-ray"`, `X-EBAY-C-MARKETPLACE-ID: EBAY_GB`,
     **HTTP 200, `total=308`**, real GB prices.

     *Why this is recorded rather than just noted:* the research that scheduled Batch 28
     read eBay's own Buy API requirements page — *"intended for eBay partners only… you
     must apply through the eBay Partner Network"* — alongside forum reports of small
     developers being rejected, and concluded access was roughly a coin toss. The ledger's
     risk note said *"Production API access is an application, not a given — start it
     early, it gates the batch."* **It does not gate the batch.** The partner process
     governs the genuinely restricted Buy APIs; plain `item_summary/search` is not one of
     them.

     `OWNER-ACTIONS.md` #5's application was filed on 2026-09-09 and is now moot. This also
     clears **Batch 24**, whose UPC→title chain depends on the same Browse search (#16).

     **What has *not* changed: sold comps remain unobtainable.** Marketplace Insights is
     still closed to new applicants, and eBay put sold/completed listings behind a login
     wall in late August 2026 — so the scrape-it fallback is now walled as well as
     forbidden. #16's ruling stands, and its "current asking prices" labelling requirement
     stands with it, on stronger ground than when it was written.

127. **We subscribe to eBay marketplace account deletion/closure notifications rather than
     claim the "not persisting eBay data" exemption.** `POST /api/v1/ebay/account-deletion`
     acknowledges with 204 and does nothing else.

     *Why:* eBay activates no production keyset until a developer does one or the other.
     The exemption requires that the application *"must not persist eBay data"*, and eBay
     attaches *"penalties or having their account disabled"* to claiming it wrongly. Batch
     28 will persist eBay-derived listing data in `price_checks` — `title_snapshot`, `url`,
     `price`. That is listing data rather than user PII, and the exemption is plainly aimed
     at PII, so the exemption would probably have been defensible. **Probably is not a good
     enough standard when the downside is account disablement**, and the cost of
     subscribing is one endpoint that returns 204.

     The endpoint is the app's **third unauthenticated route**, after Batch 17's `.ics`
     feed and Batch 27's gift links. It is safe on three deliberate properties, each with a
     test: it reads and writes nothing (no database session is imported in that module),
     it carries **no rate limit** because eBay polls it and reads a 429 as an outage, and an
     unconfigured deployment answers 503 rather than hashing an empty token into a
     plausible-looking wrong digest.

     Verified end to end on 2026-09-10 from eBay's own servers, not just our probes: their
     64-character validation challenge answered 200, and their test notification `POST`
     answered 204.

128. **`EBAY_ACCOUNT_DELETION_ENDPOINT` is declared in `.railway/railway.ts` as a literal,
     not `preserve()` — the only env var there that is not a secret.**

     *Why:* eBay hashes the URL **it** holds into every validation challenge, so ours must
     match byte for byte — scheme, host, path, trailing slash — or validation fails with
     nothing diagnosable to show for it. A literal makes IaC enforce that identity instead
     of trusting a console field nobody re-reads. The URL is already public in
     `.railway/README.md`. `routers/ebay.py` reads it from config rather than reconstructing
     it from the request, because behind Railway's proxy the app sees a different host and
     scheme than the caller used.

     `EBAY_VERIFICATION_TOKEN` stays `preserve()` like every other secret, so no token
     enters the repository. **`preserve()` on an unset variable is a no-op** — `config plan`
     confirmed it creates nothing — so that one is set in the console by hand.

     Both were declared for the reason #124 records: a variable set in the console and left
     undeclared reads as drift, and `apply` plans to remove it. Undeclared, this pair would
     have returned the endpoint to 503 on the next apply, and eBay emails the owner when an
     endpoint stops answering.

129. **eBay prices are segmented on `conditionId`, never on `condition`, and a median is
     reported per format and condition with its sample size — never one number over a
     keyword search.**

     *Why, measured rather than assumed.* 310 live GB listings for `"Blade Runner 2049
     Blu-ray"` on 2026-09-10 segment like this:

     | Segment | n | Median | Range |
     |---|---|---|---|
     | everything — the naive median | 310 | **£30.45** | £1.17–£1199.00 |
     | collector editions | 80 | £105.61 | £1.17–£924.70 |
     | 4K / UHD — a different format | 70 | £50.45 | £9.73–£1199.00 |
     | bundles / multi-film | 28 | £12.05 | £4.49–£94.29 |
     | **plain Blu-ray — the actual product** | 132 | **£12.21** | £2.24–£368.35 |

     **The naive median overstates the real disc by 149%.** A keyword search for a Blu-ray
     returns the 4K, the steelbook, the Filmarena limited edition and a double-bill with
     *Alien: Covenant*, and a median across them is confident, plausible and wrong — the
     failure mode this repo has now met three times (#79, #110's risk note, and #122's
     invented fixture).

     **And `condition` cannot do the segmenting.** It is a localised display string from the
     seller's own marketplace: those 132 plain Blu-rays carried **16 distinct condition
     values for about five real conditions** — `New` / `Brand New` / `Brand new` / `Neu` /
     `Entièrement neuf`; `Very Good` / `Very good` / `Sehr gut` / `Très bon`; `Like New` /
     `Like new` / `Neuwertig` — plus one listing with no condition at all. `conditionId`
     is the numeric code (1000 New, 3000 Used, 4000 Very Good, 5000 Good) and is the only
     stable key. A missing condition is its own bucket, never a default.

     Three consequences for Batch 28: the match filter is where the batch's effort goes,
     not the median function; a result failing the match assertion is a **failure, never
     data**, exactly as #79 requires of the scrapers; and the segmentation must key on
     category IDs and `conditionId` rather than title regexes — the regexes used to take
     the measurement above are themselves too fragile to ship, which is visible in the
     £368.35 outlier that survived them.

### 2026-09-10 — the UI redesign's live pass

130. **A tone colour gets two tokens, because a filled surface and a status word have
     incompatible contrast rules.** `bg-destructive` carries white at 5.71:1 in dark; the
     same value as `text-destructive` on a dark card measures **3.13:1**. Champagne is the
     identity accent on ink and **1.92:1** on cream. One value cannot serve both jobs.

     So `theme/tokens.ts` declares a `--<tone>-text` variant for all six semantic tones in
     both themes, and `tailwind.config.ts` points Tailwind's **separate `textColor` scale**
     at them. `text-*` resolves to the text-safe value while `bg-*`, `border-*` and
     `ring-*` keep the surface value — **no call site changed**, which matters because
     `text-destructive` is the error colour in about thirty places, most with
     `role="alert"`. `foreground` is re-declared per tone so `text-primary-foreground` and
     its siblings survive the override; `fill` is overridden for `accent` alone so the
     rating star cannot render a champagne body with a bronze rim.

     *Why this rather than repainting:* the alternative was editing ~37 call sites to a
     second class name, which a future component would silently not adopt. The scale split
     makes the correct thing the default.

     Values were **solved** for the nearest passing lightness and rounded in the safe
     direction, not chosen by eye. `src/theme/contrast.test.ts` now asserts all 42 pairings
     — including the translucent tints badges paint beneath their own text — so a palette
     tweak fails the gate instead of shipping.

131. **A coarse-pointer floor must live in `@layer utilities`, not `@layer components`.**
     `.touch-target` had been declared in `components`. Tailwind emits `components` before
     `utilities`, and `.touch-target` and `.min-h-8` carry identical specificity, so the
     smaller value simply came later and won. **Every control that appeared to opt in was
     silently unchanged** — filter chips 32px, small buttons 36px — while the audit
     recorded touch sizing as addressed.

     Moved to `utilities`, it wins. Verified pointer-aware: the filter chip is 32px on a
     fine pointer and 44px on a coarse one, so desktop density is untouched. A companion
     `.touch-hit` grows only the hit area, via a centred transparent pseudo-element, for
     controls whose drawn size carries meaning — a 24px switch track reads as a switch, a
     44px one reads as a bar.

     *The general lesson:* a utility that corrects another utility has to outrank it, and
     in Tailwind that is decided by layer order, not by where the class appears in the
     `class` attribute. Anything declared in `components` to override a utility is a
     no-op.

132. **`document.title` gets exactly one owner.** `App.tsx`'s `RouteTitle` and `AppLayout`
     both wrote it. They could disagree — `Page not found` against `Film archive` — and the
     archive root rendered "The Real MCU · The Real MCU". `RouteTitle` owns it router-wide;
     `AppLayout` keeps `routeLabel` for the mobile header only.

### 2026-09-10 — the brand integration

133. **The favicon is an ICO, and there is deliberately no SVG alternative.** The approved
     family draws 16 px on its own 16×16 grid — it keeps the M silhouette and the centre
     case and *omits the disc*, because the disc's hub cannot survive there. 32 and 48 come
     from a separately drawn compact optical master. A scalable `image/svg+xml` favicon
     would be preferred by every browser that supports one and would render a shrunk
     version of the larger drawing at 16 px, which is precisely what the hand-hinted master
     exists to prevent.

     So `index.html` declares `favicon.ico` alone, with `sizes="16x16 32x32 48x48"`, and the
     browser picks the entry that matches the slot. The temporary `favicon.svg` and
     `mcu-icon.svg` blue discs are deleted rather than kept as a fallback.

134. **The desktop sidebar draws the horizontal lockup at 240 px against a 280 px approved
     minimum, and the trade-off is recorded in the call site rather than hidden.** The
     permanent sidebar is `w-[17rem]` with `px-4`, so 240 px is everything it has. Reaching
     280 px would mean widening navigation by about 40 px at every desktop width, taking
     that space from the main column at exactly the sizes — 1024 to 1280 — where it is
     scarcest. The completed UI's layout won.

     What is actually at risk below the minimum is the `CINEMATIC UNIVERSE` subtitle: at
     240 px its cap height is about 5 CSS px. Measured at DPR 2 — which is every display
     either person uses — that is 480 device pixels of lockup and the subtitle is crisp; on
     a 1× display it reads as a tracked band rather than as words. The wordmark itself is
     unambiguous at both.

     `BrandLockup` therefore **warns in development** when it is drawn under a minimum, and
     the warning is silenced only by passing `underMinimumReason` — a sentence that shows up
     in review. A lockup quietly shrunk to fit its container is the ordinary way an identity
     decays; this makes it a visible decision instead.

     In the mobile drawer the same panel has under 200 px once the close button is placed,
     which is past arguing about. There the compact mark carries the identity and the short
     name carries the words.

135. **No semantic interface colour was retuned to match the logo, and no new colour token
     was introduced either.** The brief allowed explicit brand tokens "if needed". They were
     not needed: every branded surface renders approved artwork that carries its own palette
     inside the SVG or PNG, and the chrome around it — borders, plates, eyebrows — already
     had correct semantic tokens. Adding a `logo-*` scale that nothing consumed would have
     been dead code with a design-system label on it.

     The four existing `brand-*` tokens were left alone as well. They are approximations of
     the logo palette (champagne at 41° against the artwork's 33°) used for scrims and the
     photo lightbox, and `theme/tokens.ts` invites the identity pass to tune them — but
     tuning them changes shipped surfaces for no visible gain, and the contrast work in #130
     is calibrated against the values that are there.

     What *was* corrected is not a semantic colour at all: `theme_color` and
     `background_color` were `#0B1220`, the placeholder identity's blue, a colour the
     shipped interface never draws. An installed PWA opened on a splash colour from a
     deleted logo. Both are now `#120F0D`, which is `hsl(24 15% 6%)` — the value
     `applyThemeTokens` has been writing over the meta tag at runtime all along.

136. **The notification badge is the micro mark in one colour, not the display-size
     monochrome outline master.** A `badge` is a mask: Android draws it at 24 dp and keeps
     only the alpha channel. `stack-mark-mono-white.svg` was tried first — it is the
     family's designated one-colour asset — and at 24 dp its 32-unit strokes land under a
     pixel and the mark resolves to a grey smudge. Proved by rendering it at the real size,
     not by reasoning about it.

     The badge is built instead from the **micro mark's** geometry: the same paths as
     `micro-mark-16.svg`, hoisted to shared constants in the builder so there is one copy,
     with the centre case knocked out rather than filled crimson — colour is what separates
     the case from the M at that size, and a mask has no colour to separate them with. It is
     padded to 86% so a platform crop cannot take the outer walls. The result is a bold,
     unmistakable M at 24 dp.

     *The general rule this follows is the system's own:* rich at display size, optically
     strengthened below. A badge is the smallest context the identity has; it gets the
     smallest-tier master, in one colour.

137. **The share card is built from the rights-independent identity, and never from the
     photographic editions.** `logo-system/responsive/social-card-1200x630.png` already
     existed and is handsome, but its letterforms are filled with *Jaws*, Bogart, Hitchcock
     and *An American Werewolf in London* — real film stills gathered as art direction, not
     cleared for redistribution. An `og:image` is a redistribution surface by definition: it
     is fetched and re-hosted by every chat client that renders a preview.

     `stack-family/social-card-1200x630.png` is generated instead — the horizontal lockup
     optically centred on the ink field, composed by the builder from approved vector
     artwork. Optically, not mechanically: the lockup's viewBox carries asymmetric clear
     space, so centring the box leaves the logo visibly left of centre. The builder measures
     the drawn artwork's alpha bounds and centres those.

     The card's paths in `index.html` are **relative**, so preview, production and localhost
     each resolve against themselves and no hosting domain is baked into a tracked file.

138. **The mobile header shows the short app name, not the route label** — superseding the
     last sentence of #132, which kept `routeLabel` in `AppLayout` for exactly that slot.
     The header had no brand anchor at all, and the label it did show repeated the page's
     own `h1` a few pixels below it. The mark went from 28 px to 32 px at the same time: the
     compact master is drawn for 32–96 px, and the placeholder had been sitting under it.

     `routeLabel` and its `navItems`/`useLocation` imports are removed rather than left
     unused. Route context survives in the visible `h1` and in `document.title`, which #132
     gave a single owner.

139. **The app ships brand assets whose generator is not in the repository, and that is now
     a smaller hole rather than a new one.** `apps/web/public/brand/` holds the 18 files the
     app references, 744 kB, committed. `docs/brand/logo-system/` — the builder and the
     other 180-odd files — remains untracked for the reasons in `OWNER-ACTIONS.md` #15.

     `scripts/brand-sync.mjs` is the bridge: a tracked manifest naming every shipped file
     and the surface that uses it, which installs them and, with `--check`, reports drift
     against the design system. `docs/brand-integration.md` records the mapping in prose.
     Neither can run in CI, which clones a repo without `docs/brand/` — they are local
     tools, and the report says so rather than implying a gate that does not exist.

140. **The personalised photographic edition is a commemorative reveal, not the app's
     everyday logo** — superseding the integration hierarchy introduced by `00414f5`.
     Rendering that integration made the failure measurable: the desktop login cropped
     the wordmark into partial letters and placed copy across faces; the 40 px mobile and
     80 px sidebar posters collapsed into noisy thumbnails; and loaders made a private
     collage the dominant identity on every navigation transition.

     The app now uses the compact vector mark for navigation and loading, the complete
     transparent horizontal lockup on desktop sign-in, concept art for platform icons, and
     the personalised poster only at 192 px in the authenticated onboarding welcome. This
     is not a retreat from the personalised art. It gives that art one high-value reveal
     where its detail can be seen, instead of spending it everywhere at sizes where it
     cannot. The public share card is restored to the rights-independent 1200×630 master,
     as #137 already required.

     A source-level regression test owns the boundary: photographic poster artwork may
     appear in `OnboardingPage` and nowhere else in TSX, hero photos are not interface
     chrome, and Open Graph/Twitter metadata points to the social-card master at its native
     dimensions.

141. **Every remaining batch's acceptance criteria are recovered up front, not one batch at
     a time.** #54 closed the gap Batch 10 opened, but left the repair to whoever next ran
     a batch — *"batches not yet started still have the gap"*. On 2026-09-11 the seven
     planned batches without criteria — **21, 22, 24, 29, 33, 34, 38** — had theirs
     recovered verbatim from §16 at `d94a6b8~1` in one pass. The gap is now closed for the
     whole queue, and a future agent should **not** re-recover; the ledger is the place to
     read them.

     *Why up front rather than at batch start:* recovering a criterion is also the moment
     you find out it is wrong, and three of these were. 5.7 names **Recharts**, a
     dependency Batch 14 explicitly declined when it drew §13.1's charts in CSS. 3.4's
     lookup chain names **Amazon**, one of the four shops #91 ruled out permanently. 10.1
     names **Supabase Vault**, a product this app has not used since the re-scaffold. Found
     at batch start, each of those is a mid-batch surprise; found together, they are a
     paragraph in the ledger the batch reads before it writes anything.

     *One deliberate deviation from verbatim,* following Batch 11's precedent: the tier
     emoji is kept, the `Sonnet 4.6` / `Opus` annotation is dropped. Those names are the
     decay `docs/phase-batches.md` exists to stop, and the model each batch needs is in its
     own table. All 69 quoted lines were checked against the archived doc programmatically
     before the section was committed.

     *Two stale claims in the same ledger were corrected rather than left to contradict the
     new section:* the Batch 33 risk note said app-starter ships no `cryptography`
     dependency — it has been a direct dependency since Batch 11, which needs it for RFC
     8291 Web Push, so what is net-new is **key management**, not the library; and Group H
     still said Batch 24 waits on eBay, which `OWNER-ACTIONS.md` #5 closed on 2026-09-10.

### 2026-09-12 — Batch 28 eBay integration

142. **Phase 4.3's Option A describes something eBay does not do, so Option B is the
     primary path — and the prefill parameter is `title`, which is not one of the three
     names that look right.**

     The phase reads *"Option A (preferred): eBay Sell API draft listing creation · Option B
     (fallback): pre-filled eBay listing URL"*. There is **no eBay API that creates a Seller
     Hub draft.** An Inventory API offer is invisible until it is *published*, and
     publishing produces a live listing with a buyer on the other end — not a draft for
     review, which is the whole shape Option A describes. Option A would also require
     storing a refreshing eBay **user** token for a real selling account, opted into
     business policies: the class of third-party credential this project deliberately
     sequences late (Batch 33) and has never held. Inverting a stated preference is a
     decision, so it is recorded here rather than silently implemented.

     **`docs/phase-batches.md` flagged that nobody had confirmed Option B still worked**,
     and that if prefill were gone 4.3 would have no remaining path at all. Checked in a
     browser on 2026-09-12 against `ebay.co.uk/sl/prelist/suggest`:

     | Parameter | Result |
     |---|---|
     | `?keyword=` | form renders, box **empty** |
     | `?q=` | form renders, box **empty** |
     | `?sugKw=` | form renders, box **empty** |
     | `?title=` | form renders with the box **pre-filled** |

     So the mechanism survives and the three obvious names are the three that fail
     *silently* — the button works, the form opens, the box is blank. That is why the URL is
     built in `src/ebay/listing.py` with a test pinning the parameter, rather than
     interpolated at a call site.

     The form is step one of three and has exactly one field, so condition, price and photos
     are set by the seller afterwards and the title carries everything useful — hence
     `suggested_title`, which packs film, year, format and condition into eBay's 80
     characters and drops components from the right so a long title never loses the film's
     name to a truncation.

     **The app therefore never holds a selling credential and never creates a listing.**
     "Admin publishes from eBay" is literal: it is a link, opened by a person signed in as
     themselves.

143. **The match filter is built from eBay's own category ids and from *position* within a
     title, not from a blocklist of words — and every guard in it was measured against two
     captured 200-listing payloads rather than imagined.**

     #129 said the batch's effort belongs in the match filter and that its own measuring
     regexes were too fragile to ship. `tests/fixtures/ebay_browse_{blade_runner_2049,jaws}.json`
     are verbatim production responses (`EBAY_GB`, 2026-09-11, 200 listings each), and every
     rule below exists because those files contain a listing that breaks the rule's absence:

     - **`leafCategoryIds` is the strongest gate.** 185 of 200 Blade Runner results are leaf
       `617` ("DVDs & Blu-rays"); the rest are art prints, a DVD player, memorabilia and an
       audio book, each with the film's name in the title and a plausible £ price.
     - **Category cannot segment format.** `617` holds DVD, Blu-ray and 4K alike, so format
       comes from the title via the scrapers' own `primary_format` — including its rule that
       the *highest* format named wins, which matters here for a reason it was not written
       for: sellers append "- DVD" to Blu-ray listings as a keyword.
     - **A bare 1–2 digit number after the title is a sequel.** This is the gap that makes a
       general-purpose matcher insufficient: `extract._normalise` drops tokens of two
       characters or fewer, so "Jaws 2" and "Jaws" reduce to the same word and the scrapers'
       `_meaningful_extras` cannot tell them apart. 33 captured Jaws listings are Jaws 2, 3
       or 4.
     - **A content word after the title is a subtitle, and a subtitle is a different film.**
       "Jaws: The Revenge", "Blade Runner 2049/Final Cut", "Jaws E.T. Extra-Terrestrial…",
       "Piranha … Jaws Homage" — 15 captured listings, none of them numeric, all of them a
       different film.
     - **`_meaningful_extras` itself is deliberately *not* reused.** eBay titles are keyword
       dumps; it reads "KZVG The Cheap Fast Free Post" as evidence of another film and
       rejects an ordinary Blu-ray.

     **Two guards were wrong on the first attempt and the fixtures caught both**, which is
     the entire argument for capturing rather than inventing them:

     1. `blu` and `dvd` were on the "a number here is a quantity" list, so "Jaws 3
        Blu-Ray (2016)" and "Jaws 2 - DVD" read as quantities and were priced as *Jaws*.
        Nine wrong listings. A number followed by a *format* is a sequel; only a counted
        noun makes it a quantity.
     2. A BBFC age rating is a bare number: "Blade Runner 2049 [15] 4K UHD" was rejected as
        a fifteenth instalment. Ratings are stripped before tokenising — narrower than
        exempting 12/15/18, which would admit "Ocean's 12" as "Ocean's".

     **The costs are stated rather than hidden**, per the trade `extract.MEDIA_MARKERS`
     already makes: two genuine Jaws Blu-rays are lost because their sellers filed them
     under "Other" and "Audio Books"; four are lost because an actor's name sits where a
     subtitle would ("Jaws (Roy Scheider)"), and actors' names cannot be enumerated; one is
     lost to a seller repeating the title. Each has a test naming it. A stated failure is
     better than a wrong number.

     Measured end to end on the captured payloads: the naive median over everything a
     keyword search returns is **£24.74** against a matched plain-Blu-ray median of
     **£9.99** from 29 listings — the same shape as #129's £30.45 against £12.21, taken with
     a different method a day later. `test_ebay_pricing.py` re-takes that comparison on
     every run, because a filter that silently degrades to "accept everything" leaves every
     other test green.

144. **A "UK median" means GB sellers, the answer is a table rather than a number, and the
     rejections are part of the answer.**

     Three shape decisions, each with a failure behind it:

     **GB only, by default.** eBay GB returns overseas sellers with their prices converted
     into GBP and says nothing about import duty — 52 of the 200 Blade Runner listings ship
     from Japan, Canada, the US, Germany or Australia. The criterion asks for a *UK* median,
     so `country` defaults to `"GB"` and `null` opts out.

     **Segment on `(format, edition, conditionId)`, never on `condition`.** #129 established
     the last part; `edition` is the new axis, splitting boutique steelbooks — FilmArena,
     Relite Media, Blufans, KimchiDVD, Mondo, Cinemuseum, The Film Vault — from the standard
     retail disc. They run £150–£925 against £9.99 and are most of #129's 149%. They are
     **segmented, not rejected**: it is a real market, and Batch 29 may want it.

     **`sampleSize` is mandatory at the wire and on screen.** A median over three listings
     and a median over sixty look identical on a card.

     **`rejected` is returned to the caller.** A search that matched 4 of 200 is either a
     rare disc or a broken filter, and the tally is the only thing that tells them apart —
     the lesson #122 cost ten live requests to learn. `unusable` is counted separately from
     rejections, because a rise there means eBay changed its response rather than a keyword
     search being noisy.

     **And `ebay` joins `push` and `ai` on `/api/v1/health/ready`.** `EBAY_CLIENT_ID` and
     `EBAY_CLIENT_SECRET` live only in Railway; without the field, the only way to learn
     they were missing would be to ask for a price and read a 503 — which is the shape of
     the TMDB outage of 2026-09-09 exactly.

### 2026-09-12 — Batch 29 format upgrade and sale tracking

145. **A sold disc keeps its row. "Removes from active views" is a change to what
     *owned* means, not a soft delete — and the reason only shows up in ninety days.**

     §4.4's acceptance reads *"marking sold removes from active views, remains in
     audit/trash"*, and the obvious implementation is to soft-delete the item so the trash
     machinery Batch 15 already built hides it. That is wrong: §6.30 **auto-purges the
     trash after 90 days** (`services/trash.py`, `PURGE_AFTER`). A sold disc routed
     through `deleted_at` would be permanently destroyed a quarter later, taking the
     record of what it fetched with it — the one fact the sale produced.

     So `listing_status` alone decides, the row is never deleted, and **`owned_copy()`**
     in `models/collection_item.py` is the predicate that removes it from the views.

     **`listed_for_sale` counts as owned.** A disc advertised is still a disc in the
     house; hiding it at the moment of listing would make "I listed it" and "I lost it"
     look identical.

     **The word "owned" was previously written out nineteen times across seven routers.**
     A rule applied in eighteen of nineteen places is not a rule, and nothing in a test
     suite notices the nineteenth: the query works perfectly and quietly counts a disc
     somebody sold. `test_listing_status.py` reads the router source and fails on a
     twentieth bare `CollectionItem.deleted_at.is_(None)`.

     **One exception, and it is in the source as well as here.** `stats.py`'s
     spend-over-time keeps every row it ever had, because **selling a disc does not
     un-spend the money you paid for it.** "What I own" and "what I paid" are different
     questions and only the first one changed.

     **`GET /movies/{id}/copies?includeSold=true`** exists so "removes from active views"
     does not come to mean "unreachable" — it is the one surface allowed to show a gone
     disc, and the film's own page uses it to render them in a separate section below the
     owned ones.

146. **The listing transition is logged as an `update`, not as a new `listing_sold`
     action type — and `listing_status` had to be added to the audited field set before
     anything was logged at all.**

     Two findings, in the order they appeared.

     First, the endpoint wrote **no audit row**. `AUDITED_ITEM_FIELDS` did not include
     `listing_status`, `listing_price` or `ebay_listing_url`, so `diff_snapshots` returned
     `{}` and the "only log a real change" guard correctly suppressed the entry. A sale
     that left no trace, which is the single thing §4.4's criterion asks for. The three
     fields are audited now.

     Second, a bespoke `listing_sold` action type is **refused by the database**.
     `ck_admin_actions_action_type` in migration 008 constrains the column to §3.20's
     closed vocabulary — `create`, `update`, `delete`, `restore`, `bulk_import` —
     deliberately, *"because the log's value is that it can be trusted later"*. Widening a
     settled vocabulary is a decision for its own batch, not a side effect of this one, so
     a transition is an `update` and the diff carries `listing_status: {from, to}` plus
     `previous_listing_status`. The audit page renders diffs, so the sale is legible
     either way.

     *The same shape as Batch 7's `duplicate_reason`*, which is recorded inside `changes`
     on a `create` rather than as an action type of its own — and which this batch finally
     consumed, four batches after Batch 7 wrote it down for exactly this purpose.

147. **`copyCount` was declared `ge=1`, and selling your only copy turned that into a 500
     on the film's own page.**

     The bound encoded a true invariant: a film reached `MovieListItemResponse` only by
     having a live disc. §4.4 broke it — sell your last copy and the film still has a
     `movies` row, a watch history, a wanted entry and a detail page, with **zero** owned
     discs.

     **Latent rather than new.** A film whose every copy was soft-deleted would have done
     the same thing, and there are none of those: checked against live Neon on 2026-09-12,
     **zero**. It is the shape #93 and #73 both describe — a rule that is only wrong once
     something else starts using it — and it was found by a test asserting the criterion
     rather than by reasoning about the schema.

### 2026-09-12 — Batch 24 barcode scan and lookup

148. **A barcode resolution is a suggestion until a person confirms it; only confirmed
     mappings are cached, and the physical collection itself sits before eBay in the
     lookup chain.**

     The recovered Phase 3.4 chain says cached mapping → eBay/Amazon UPC search → TMDB.
     #91 has already ruled Amazon out and the batch ledger records eBay as its replacement.
     Batch 24 adds one further leg: **confirmed cache → exact `collection_items.barcode` →
     eBay Browse → TMDB**. A barcode already on a disc in the house is a certain, free
     answer and gives the scanner its most useful shop-floor result — “you own this exact
     product” — without consuming eBay's 5,000-call daily quota.

     **Nothing learned from seller prose is cached on lookup.** eBay has no catalogue
     endpoint for the keyset available here; Browse search returns listing titles, which
     are reduced to conservative title queries and offered as TMDB candidates. A separate
     confirmation request writes migration 028's `barcode_lookups` row, and adding the disc
     remains the existing collection request. The client therefore cannot turn a plausible
     wrong-edition match into catalogue data without an explicit **This is the disc** action.
     Manual title search crosses the same confirmation boundary. A later correction
     replaces the one mapping for that code rather than creating two competing answers.

     **The code is refused before the network if its GS1 modulo-10 digit is wrong.** EAN-8,
     UPC-A and EAN-13 are the only accepted lengths in both scanner and API. This prevents a
     camera misread from spending quota and, more importantly, from presenting a convincing
     match for digits that were never printed on the case. The lookup endpoint is also
     capped at 60 requests per hour because each uncached request can spend an eBay call.

     **ZXing is pinned to the last Node-20-compatible minor and loaded only on the camera
     action.** `@zxing/library` 0.22+ declares Node 24; this repository builds on Node
     20.20.2, so `^0.21.3` keeps the lock below that boundary. The package is a large decoder
     and most Add Disc visits can use title search, so it sits in an on-demand chunk rather
     than the route's initial bundle. Decoder hints admit only the three retail symbologies,
     and every stop, detection, unmount and interrupted permission prompt releases the
     camera stream.

### 2026-09-12 — Batch 24 close-out

149. **Batch 24's physical acceptance was deferred until after deployment, not waived or
     inferred from its automated gate.**

     Phase 3.3 asks for a real Blu-ray barcode to decode on a phone in under two seconds;
     Phase 3.4 asks for the correct common-disc match and an unknown valid code to reach
     manual search. None can be truthfully observed from the desktop fixture decoder or a
     Postgres-backed CI run. The owner explicitly authorised shipping `590504d` first so
     those checks can run against the real HTTPS origin and live eBay-backed resolution
     chain.

     **"Shipped" and "all acceptance observed" are therefore separate facts for this
     batch.** The batch ledger and §17 mark the code shipped while naming all three open
     observations and their owner; `OWNER-ACTIONS.md` 1d remains unchecked until the phone
     run supplies a barcode, device/browser and measured time. A later successful run can
     close the acceptance debt without changing the deployment history.

### 2026-09-12 — Batch 22 deals feed

150. **A deals page needs a *population* check, not just a per-result one — and that is
     the whole difference between §5.3's risk note and §5.9's.**

     The ledger says the same sentence about both batches: a layout change *"does not
     error — it selects the wrong node and persists a plausible wrong number"*, and the
     answer is a "last known good shape" assertion rather than a success counter. Batch 19
     built that as `extract.check_shape`, and its **strongest rule is that the title on
     the page matches the film asked for**.

     A deals page has no film asked for. Whatever the shop discounted is the answer, so
     the single most powerful rule in the existing checker simply does not apply, and
     something has to take its place.

     What takes its place is **agreement across the page** (`deals.check_page_shape`).
     Three shapes, each of which leaves every individual card looking entirely reasonable:

     - every card showing the **same discount** — one shared node read forty times,
       typically an "up to 70% off" banner caught by the `was` selector;
     - **no card** having a `was` price at all — the sale-price selector has moved, which
       turns a sale page into a price list and makes every discount null;
     - every card showing the **same price**.

     A page that fails any of them has **every** card discarded rather than the failing
     ones, because if the `was` selector is reading a banner then each discount is wrong
     in precisely the way that looks right. Below five cards the population rules are
     silent: a shop with three discs on offer is an ordinary Tuesday, and three of the
     five enabled retailers are small enough for that to be normal.

     **`discount_percent` is arithmetic on two prices, never a number read off the page.**
     A shop's own "save 60%" badge is exactly the node a layout change hands to the wrong
     reader, and it is redundant — two prices that have each passed a range and currency
     check already contain the answer. The database enforces it too: `CHECK
     (discount_percent > 0 AND < 100)` and `CHECK (was_price > price)`.

151. **"Skip already-owned" is format-aware, which the criterion does not say and would
     be wrong without.**

     §5.9 says *"skip already-owned"*. Read literally that hides the 4K of a film owned on
     DVD — which is the single most interesting deal the feed could carry, and the one
     Batch 29 just built an upgrade path for. So a deal is skipped only when the format on
     offer is **no better than** the best already owned, by the same `FORMAT_RANK` the
     `best_format_owned` trigger enforces. An upgrade is never already-owned.

     A deal whose format could not be read is skipped when anything is owned: an unknown
     format cannot be *shown* to be an upgrade, and a short feed beats a wrong one.

     **An unmatched deal is kept, not dropped.** A title the matcher could not place is
     the evidence that the matcher needs work; dropping it would make a broken matcher
     indistinguishable from a quiet sale page — the same failure this batch's page checks
     exist to prevent, one layer up. The UI says "not matched" rather than hiding the row.

152. **The sale-page selectors ship verified and the sale-page URLs ship unverified, and
     the distinction is recorded rather than blurred.**

     Every `item`/`title`/`price`/`url` selector in a `deals` config is the one Batch 19
     checked against that shop's live markup on 2026-09-09. They apply unchanged because a
     Shopify collection page renders the same product card as a Shopify search page. What
     is new is the `was` selector and the sale-page URL, and **neither has been run against
     the live site** — `verified: False` on all five says so, and
     `unverified_deals_names()` reports it the way `unverified_names()` already does for
     search pages.

     That is not laziness, it is the arrangement `group-start.md` requires: live retailer
     requests are the owner's, so the run that verifies these selectors is the same run
     that satisfies §5.9's acceptance. **Batch 19 shipped on exactly this footing and its
     owner-run checkpoint found three real defects** (#91, #92, #94), which is the argument
     for the arrangement rather than against it.

     **Four of the five enabled shops had no `deals_url` at all**, so §5.9's "≥ 3
     retailers" was unreachable before this batch: only Zavvi's was seeded, back in Batch
     18. The four new ones are conventional Shopify `/collections/sale` paths — a
     convention, which is precisely why they are marked unverified.

     **No ruled-out shop gained one.** Amazon, HMV, CEX and Blu-ray.com are out
     permanently under #91, and a deals config for any of them would quietly put it back
     in the rotation. A test asserts they have none.

153. **Zavvi's configured `url` selector points at a heading, so every deal would have
     arrived unclickable — found by running the extractor over captured markup.**

     `product-title` is an `<h3>`, not an `<a>`. The wanted-item scraper survives that: it
     still has a title and a price, and the same-site guard simply does not run, which is
     why nobody noticed. A **deal** does not survive it — the URL is the entire point of
     the card, and worse, `deals`' uniqueness key is `(retailer_id, url)`, so every Zavvi
     deal would have collided on the empty string and the table would have held one row
     per shop.

     `_card_to_candidate` now falls back to the card's own href, then to the first anchor
     inside it — the same "a card can be its own match" reasoning `_select_one` already
     applies for Powerhouse. Against the captured cards it recovers both real product
     URLs.

     *Worth noting for whoever next touches the retailer scrapers:* the same latent gap
     is still there on the wanted-item path. It is harmless today and fixing it is not
     this batch's business, but it is the reason `price_checks.url` is sometimes null.

### 2026-09-14 — the owner snag triage, and the four decisions Craig took on it

154. **The menu loses six items by two different means, because it has two different
     problems.**

     Merging Home, Stats and Insights into one reading page removes two items. **Hiding
     the four destinations whose tables are empty — Box sets, Collections, Deals, Loans —
     removes four more**, and they reappear the moment their table has a row. Fourteen
     sidebar items become eight. Notifications and AI settings fold into one Settings
     page, which also brings AI settings back into the menu; it is defined as a
     destination today but sits in no group and is reachable only from the header.

     **The second half is the half the capture missed.** It argued the merge from
     organisation. The database argues something stronger: measured 2026-09-14,
     `smart_collections`, `box_sets`, `deals` and `loans` all hold **0 rows**, so five of
     fourteen destinations lead to a page with nothing on it and Home is three-quarters
     empty (`watch_log` 0, so On this day, Worth a rewatch and pinned collections are all
     blank). A menu item that leads nowhere is worse than a long menu.

155. **Mark gets write access: adding discs, and eBay prices.**

     `profiles` holds exactly two rows — Craig `admin`, Mark `viewer` — and there is no
     public sign-up, so **"only Mark and Craig can see this" already describes every page
     in the app.** Snag 8 read literally was already satisfied and had nothing to do.
     What Craig meant was the opposite of how it was captured: widen Mark's reach, not
     narrow anyone's.

     So `/collection/add` and both eBay endpoints (`/ebay/price-estimate`,
     `/ebay/listing-url`) stop being `AdminUser`. **The API moves with the UI, not after
     it** — this codebase's pattern is that pages hide what the API refuses, and a page
     that stops hiding a button whose endpoint still 403s is worse than no change at all.

     Trash, Audit log, Retailers and Admin stay admin-only. Those are Craig's tools in the
     sense the Admin page's own label means.

156. **Watch history arrives in two stages, RSS first.**

     Letterboxd's API is not an option: their developer page excludes **"private or
     personal projects"** and **"LLM or GPT-related use"**, and this app is both. Applying
     would park the work behind an answer that is very likely to be no. **Do not apply.**

     That leaves two paths, and Craig took both in order. **Stage one is the public diary
     RSS feed** (`letterboxd.com/<user>/rss`) — free, no credential, no subscription, and
     it carries recent viewings with their dates. **Stage two is the data export**, which
     carries the full history with dates but needs Letterboxd Pro at ~$35/yr *per
     account*, so it waits until Craig decides to pay for it.

     Starting with RSS means recent viewings begin accumulating immediately at no cost,
     and the backfill can land later without rework — both write the same `watch_log`
     rows through the same matcher.

     **Two consequences to carry into the batch.** A recurring RSS poll wants a cron, and
     both Railway crons are crashing today (`OWNER-ACTIONS.md` item 1), so the first
     version must work from a manual sync the same way the scraper does. And a Letterboxd
     export carries title, year and a Letterboxd URI but **no TMDB or IMDb id**, so
     matching against 1,854 films is on title + year and needs a confirmation step for
     ambiguities — the shape Batch 24 already uses for barcodes.

157. **Movie night is rebuilt to Craig's description, not tuned.**

     What was built is a random swipe deck over films already in the collection.
     `candidate_movies` is `select(Movie)` filtered by decade and rating, so **a film
     outside the Archive can never appear**, and there is no suggestion concept anywhere
     in the model. Two of Craig's five points were met — a session holds 2+ people, and
     matching already generalises past two because it requires *everyone* to have liked a
     film.

     The other three need the input side replaced: anyone suggests films, everyone votes
     on anyone's suggestion, films outside the Archive are allowed with their streaming
     availability shown, and a card opens to the film's full details including whether the
     others have seen it and when. `tmdb/client.py` already has `get_watch_providers`, so
     the streaming half needs no new integration; the "seen it" half needs `watch_log`,
     which is why this follows #156.

     **A defect to fix regardless of this decision.** `candidate_movies` documents itself
     as *"seeded per session so both people are shown the same deck in the same order"*,
     and the query is `order_by(func.random())` with no seed — every call returns a
     different order, per person and per refetch. The comment asserts a guarantee the code
     does not give.

### 2026-09-14 — what the Letterboxd feeds actually contain

158. **The diary RSS carries a TMDB id on every entry, and two-thirds of the entries
     concern a film already in the collection.**

     Craig gave the two usernames on 2026-09-14 — `CraigR973` and `markr973` — and both
     diaries were already public, so `OWNER-ACTIONS.md` 1f closed on the spot. Measured
     against both live feeds and live Neon the same day, across **100 diary entries**:

     | | Craig | Mark | Both |
     |---|---|---|---|
     | Exact `tmdb_id` match — link immediately | 21 | 21 | **42** |
     | Owned but **unidentified**, one unambiguous title candidate | 10 | 14 | **24** |
     | Ambiguous — needs a person to choose | 0 | 0 | **0** |
     | Genuinely not in the collection | 19 | 15 | **34** |

     **So 66 of 100 watches are of a film they own**, and the import is worth more than
     the watch rows alone.

     **The 24 are the interesting number.** Those films are in `movies` with
     `tmdb_id IS NULL` and `year IS NULL` — part of the **754 rows the April import never
     identified** — and the diary hands over the exact TMDB id for each. So the sync can
     **identify the film as well as log the watch**, which also fills in year, poster,
     runtime, cast, and the Letterboxd link snag 9 depends on. One import, three dead
     things fixed.

     **The confirmation step stays**, even though this sample needed it zero times. Title
     matching against 754 unidentified rows will be ambiguous eventually, and the rows are
     messy in ways that guarantee it — `'Collector, The'`, `'Out of The past'`,
     `'Death on the Nile [1978]'`, and one outright junk row, `'Test 15.04.26'`. Matching
     normalises case, trailing articles and bracketed years; **anything not a single
     unambiguous candidate is offered, never guessed**, the shape Batch 24 uses for
     barcodes.

     *Recorded because an earlier reading of this data was wrong and the wrong version is
     the tempting one.* A first pass filtered title candidates on `abs(year - filmYear) <= 1`
     and reported **zero** owned-but-unidentified matches — an artifact, because every
     unidentified row has `year IS NULL` and was excluded by the test itself. It would have
     shipped S5 with no identification step and no confirmation step, on the false premise
     that TMDB ids always match exactly.

159. **`watch_log` idempotency keys off the feed's `guid`, and the 50-entry cap sets the
     sync interval.**

     Each entry's `<guid>` is a stable `letterboxd-watch-<id>`, unique per diary entry and
     unchanged across refetches — so a re-run updates rather than duplicates, without
     comparing dates or titles. A rewatch of the same film on a later date is a *different*
     guid and correctly becomes a second row, which is what `<letterboxd:rewatch>` marks.

     **The feed returns only the most recent 50 entries.** Craig's reaches back to
     2026-01-26; **Mark's only to 2026-07-20**, because he watches far more. A sync running
     less often than roughly monthly would silently drop his entries — so the interval is a
     correctness property, not a preference, and the manual-first version (the crons are
     still crashing) must say plainly when it last ran.

     Mark rates nothing — 0 of 50 entries carry `memberRating`, against Craig's 50 of 50 —
     so a null rating on his rows is correct and must not be treated as missing data.

### 2026-09-15 — the full watch history, retrieved without Letterboxd Pro

160. **Both diaries were retrieved in full from the public diary pages, so the paid export
     is not needed and `OWNER-ACTIONS.md` 1g closes unused.**

     The 403 recorded on 2026-09-14 was **curl's TLS fingerprint, not a policy block**. The
     diary pages are public and load normally in a real browser with no session, no
     sign-in and no challenge presented. Retrieved 2026-09-15 by paced same-origin fetches
     (350 ms apart) driven from the browser pane — 24 pages for Craig, 23 for Mark, **47
     page loads in total, once**.

     | | Entries | Distinct films | Range |
     |---|---|---|---|
     | Craig | 1,173 | 997 | 2013-12-24 → 2026-09-09 |
     | Mark | 1,149 | 1,050 | 2022-11-02 → 2026-09-14 |

     **2,322 entries against RSS's 100.** Every row carries a unique `data-viewing-id` —
     the same id the RSS `guid` wraps as `letterboxd-watch-<id>` — so #159's idempotency
     key works unchanged across both sources. Zero blank fields, zero fetch errors, zero
     duplicate ids in either file.

     Matched against live Neon the same day:

     | | Craig | Mark | Both |
     |---|---|---|---|
     | Links straight to an owned film | 364 | 586 | **950** |
     | Owned but unidentified → identify + link | 226 | 354 | **580** |
     | Ambiguous | 2 | 4 | **6** |
     | Not in the collection | 581 | 205 | 786 |
     | **Watches of owned films** | 50% | 82% | **1,530 (66%)** |

     **66% matches the RSS sample's 66% exactly**, which is the check that the matcher
     behaves the same on 2,322 rows as on 100. **396 distinct films would be identified**
     — over half of the 754 the April import never resolved. **Only 6 entries are
     ambiguous** across 2,047 distinct films: `Death on the Nile` and `Murder on the Orient
     Express`, both with several adaptations. The confirmation step #158 insisted on is
     therefore right and will fire about three times.

     **One caveat recorded rather than glossed.** This was automated access to Letterboxd,
     which their terms likely discourage even for one's own data. It was done at Craig's
     explicit instruction, against his and Mark's own public diaries, once, paced, and
     **nothing in the product repeats it** — see #161. A Cloudflare challenge was never
     presented; had one appeared, the rule was to stop rather than attempt it.

     *An earlier caution in this session was also wrong and is corrected here:* the session
     initially declined to drive a browser for this at all, on the grounds that it would be
     defeating bot detection. With a real browser no challenge arises, so there was nothing
     to defeat — the curl 403 had been mistaken for a policy position.

161. **The app never scrapes Letterboxd. The backfill is a file import; the ongoing sync
     is RSS.**

     The retrieval above happened **outside the product**, once, and produced two CSVs on
     disk (`.letterboxd-export/`, gitignored — it is personal data and must not be
     committed). So the split is clean and must stay that way:

     - **S8 (backfill)** reads a CSV file that already exists. Its input shape is
       deliberately the same as Letterboxd's own `diary.csv`, so it works identically
       whether the file came from this retrieval or from a paid export later.
     - **S5 (ongoing)** reads the public RSS feed, which is sanctioned, needs no
       credential, and carries a `tmdb:movieId` the diary HTML does not.

     **No scraper, no Cloudflare dependency and no stored Letterboxd credential ever ships.**
     That is what keeps this out of the risk class `DECISIONS.md` #110 put Blu-ray.com in.

     **S8 is therefore unblocked and free**, and moves up the order: it is now the batch
     that delivers the history, with S5 keeping it current afterwards. The 50-entry RSS cap
     from #159 stops being a backfill problem and remains only an interval requirement —
     sync at least monthly or Mark's newest entries fall off the feed before they are read.

### 2026-09-15 — Group S, batches S1 and S2

162. **The Letterboxd link is built from the IMDb id, and the slug branch is deleted rather
     than kept in front of it.**

     §17 row 4's April resolution was *"slug-based URL with search fallback"*, and the code
     implemented it exactly. It still produced a search link for **every film in the
     collection**, because `movies.letterboxd_slug` is `NULL` for all 1,854 rows: TMDB does
     not supply it, no import writes it, and the model's own comment says so. A two-branch
     conditional where one branch is unreachable is not a fallback — it is a single
     behaviour wearing a disguise, and it survived review precisely because the code looked
     like it handled both cases.

     `letterboxd.com/imdb/<imdbId>` redirects to the film's own page, and
     `MovieDetailResponse` already carried `imdbId`, so the fix needed **no schema change,
     no new request and no new integration**.

     **The slug branch is removed, not demoted.** Keeping it first would preserve the shape
     of the April decision while changing nothing observable, and would leave behind a
     branch no test can reach and no row can exercise. If a slug is ever imported, restoring
     a preference for it is a two-line change against a test that would then have something
     to assert.

     **The ceiling is stated rather than implied: 1,091 of 1,854 films have an IMDb id**, so
     this moves roughly **59%** of the collection from a search page to the right page. The
     other ~763 are the rows the April import never identified; they improve when S8's
     import identifies them, which is the same 396-film population that batch is about.

163. **Two of S2's criteria were closed as *unmeetable by an agent*, and the gate was not
     allowed to stand in for them.**

     Craig's snag was *"the phone zooms"*. What an agent can do is measure the causes — form
     controls at 14px against iOS Safari's 16px threshold, and `touch-action: auto` on
     `html`, `body` and every input — fix them, and re-measure. What it cannot do is observe
     iOS Safari's actual behaviour on his iPhone, or whether a `letterboxd.com` link is
     claimed by the Letterboxd app, which is universal-link handling no code here controls.

     Both were recorded as open owner checks at close-out and written into
     `OWNER-ACTIONS.md`, with the coverage number attached to the second so a film that
     still lands on a search page is not read as a failure of the fix.

     *This is the same discipline `#149` applied to Batch 24's physical acceptance and
     `STATUS.md` applies to 6.2, 5.6, 9.5 and 8.4 — the batch ships, the criterion stays
     visibly unmet, and nobody has to reconstruct later which was which.*

164. **The 16px floor lives in the base layer, not on the shared form class, and the
     `:not()` that makes it work is load-bearing.**

     `.form-control` was the obvious place, and it would have been wrong: `FilterBar`,
     `CommandPalette` and `SearchBar` each style their own controls, so a fix confined to
     the shared class would have left three of the most-used inputs in the app still at
     14px — and left the next hand-styled input free to reintroduce the bug.

     A base-layer rule is the right scope, but a bare `input` selector (0-0-1) loses to
     Tailwind's `text-sm` (0-1-0) no matter where it appears in the file, because Tailwind
     v3 emits its layers as ordinary CSS. `input:not([type='checkbox'])` borrows the 0-1-0
     of the selector inside `:not()` and lands at **0-1-1**, which wins without
     `!important`. Checkboxes, radios and ranges are excluded because they render no text
     and sizing them would change their boxes.

     **Verified by probing the shipped stylesheet**, not by reading the source: ten real
     class combinations measured at 375px, including one deliberately styled `text-xs`,
     all computing 16px — and 14px again at desktop width, so the design is unchanged where
     the bug never existed.

     **Form controls keep `touch-action: auto` deliberately.** The effective touch behaviour
     is the intersection along the ancestor chain, so the root's `manipulation` already
     suppresses double-tap *zoom* over an input, while leaving double-tap-to-select-word —
     a gesture someone uses correcting a shelf name — working.

### 2026-09-15 — Group S, batch S3

165. **The menu hides a destination on a count the API supplies, and an unknown count shows
     it.**

     #154 hides Box sets, Collections, Deals and Loans while their tables are empty. That is
     a fact about the database, so the client has to be told: `GET /nav/sections` answers it
     in four `COUNT(*)`s. The alternative considered and rejected was having the sidebar
     fetch the four lists it already has clients for — four full result sets on every page
     load, on a phone, to learn they were empty.

     **Each count matches what its page would actually list**, not merely what its table
     holds. A dismissed deal does not count, because `GET /deals` filters it out. A
     *returned* loan does, because `GET /loans` lists it. Smart collections are counted for
     the caller alone, because they carry a `user_id` and a shared count would show one
     person a destination holding only the other's. A count that disagreed with its page
     would produce the subtlest possible version of this bug: a menu item that is right
     about the table and wrong about the page.

     **`undefined` means show.** The shell renders before the counts resolve, and offline
     they may never resolve. Hiding four destinations because a request was slow is a worse
     failure than the emptiness this exists to fix, so only a genuine `0` hides. The cost is
     a menu that is briefly longer than it will settle to; the alternative was one that
     flickers, or one that silently loses four links whenever the network does.

166. **`navGroups` is built by path, because building it by index had already caused the
     bug it was going to cause again.**

     The previous version was `navItems[10]`, `navItems[13]` and so on. **Removing one entry
     silently re-points every later group at the wrong destination** — no error, no type
     failure, just a menu that quietly means something else. And adding one at the end
     leaves it in no group at all, which is exactly what had happened to AI settings: it was
     a defined destination sitting in no group, reachable only from a header button, and
     nothing in the code could notice.

     `byPath` throws on a name that does not exist, and a test asserts every entry in
     `navItems` appears in some group. The second is the one that would have caught the
     original defect.

167. **Two rules about empty states collided on the merged page, and both were kept.**

     #154 says the merged Home hides what is empty. Batch 14 said an empty chart reads as a
     *broken* chart, so "Most watched" and "Spend over time" should each say what they are
     waiting for. On one page, obeying the second means two empty panels — on a page whose
     entire complaint was emptiness.

     **The panels are hidden and their explanations are kept**, collected into one muted
     line beneath the charts: *"Not shown yet: Most watched — nothing logged yet…"*. That
     preserves what Batch 14 was protecting — the reader learns there is no data *and* why —
     without spending two panels on it. The denominator that made the original argument
     (`itemsWithPrice`, which distinguishes "nothing bought" from "nothing recorded") is
     still what chooses the wording.

     *Recorded because the naive reading of the criterion would have deleted the
     explanation along with the frame, and the explanation is the part that was hard-won.*

168. **`FilterBar` chooses where its controls render, rather than rendering them twice and
     hiding one.**

     Collapsing to a single button below `sm` had two possible shapes. The CSS one —
     duplicate the three primary controls into the expanded panel and toggle each copy with
     `hidden sm:block` — is purely declarative and wrong: two `<select>`s labelled *"Filter
     by section"*, one `id="collection-sort"` twice, and both copies live in the DOM where a
     later class change can expose them together.

     `useMediaQuery('(min-width: 640px)')` decides *where* the single copy is rendered. One
     element, one id, one accessible name. The hook already existed and already reads its
     initial value synchronously, so there is no frame of the wrong layout.

169. **The browser pass used the repo's own DEV-only auth bypass and a scratch stub of the
     API, because the alternative was typing Craig's PIN.**

     S3's criteria are about what a *signed-in* person sees — eight destinations, a bottom
     bar, a collapsed filter bar — and none of it renders on the sign-in screen. Entering
     the PIN is not an agent's to do.

     `ProtectedRoute` already carries `import.meta.env.DEV && VITE_SKIP_AUTH === 'true'`,
     compiled out of production builds rather than merely unreached. Running the dev server
     with that flag against a throwaway stub serving `/auth/me`, `/nav/sections` and the
     dashboard's reads gave the real components, the real stylesheet and real JSON shapes —
     and let the hide/un-hide rule be *seen* in both states by flipping one value in the
     stub, which no unit test can demonstrate.

     **Nothing from the harness is in the tree.** The stub lives in the session scratchpad
     and the `.env.local` it needed is gitignored and was deleted. Worth recording as a
     method: a future frontend batch with the same problem should reach for this rather than
     for a credential.

### 2026-09-15 — Group S, batch S4

170. **Following the button found an endpoint the criterion did not name, and it was the
     one that mattered.**

     `#155` names `/collection/add` and the two eBay routes. S4 moved **eight** endpoints,
     and the eighth — `PUT /collection/{item_id}/listing` — is the one without which the
     batch would have shipped broken in exactly the way #155 warns about.

     The two eBay routes only *price* and *link*. Pressing "List for sale" writes the
     listing status, and that lands on the collection router. With it left `AdminUser`,
     Mark would have reached the add page, marked the disc an upgrade, seen the prompt,
     watched the price arrive — and then got a 403 from the button. **Every visible step
     would have worked.** The failure was reachable only by walking the flow.

     *The general form: a criterion that names endpoints is naming the ones its author
     could see from the outside. The check is to follow each control the batch makes
     reachable and ask what it calls.*

     Barcode lookup and confirm moved for the same reason, one step earlier: scanning is
     the fastest route through the add page, and an add page whose scan button refuses the
     person who opened it is the same defect in a different place.

171. **Adding moved to a viewer; editing and destroying did not, and the line is where the
     attribution is.**

     Adding a disc *creates* a row, attributed to whoever added it — the audit log tells
     Craig's and Mark's apart, which is the property that makes widening safe rather than
     merely convenient. Editing or deleting *changes or removes* something the other person
     put there, and no attribution makes that reversible.

     So `POST /collection` is a viewer's; `PUT /collection/{id}` and
     `DELETE /collection/{id}` are not. `PUT /collection/{id}/listing` is, which looks
     inconsistent until you read what it does: it is one endpoint covering "I have listed
     this" and "this is gone", and the first is half the flow snag 7 exists for. The old
     test called it "sell" and asserted 403 on that word alone.

172. **The ledger said "Retailers still refuses a viewer". The code disagreed, and the code
     was right.**

     `GET /api/v1/retailers` answers **200** for a viewer and has since Batch 18, with the
     reason written into the router's own docstring: *"reads are open to both people — Mark
     can reasonably want to see what is being looked for"*. Every retailer **write** is
     admin-only.

     The criterion is true of the *page* — `/retailers` is `AdminShell` — and the batch
     changed neither. Recorded rather than quietly adjusted, because a criterion asserting
     a 403 that the code has deliberately answered 200 to for four batches is the kind of
     thing that gets "fixed" in the wrong direction by whoever reads it next.

     *The test now asserts the boundary that actually exists: a viewer cannot create a
     retailer and cannot re-seed the list.*

173. **A fixture that makes a test pass for the wrong reason is worse than one that fails.**

     `test_a_viewer_may_add_a_disc` created a disc for the film it then tried to add, so
     `POST /collection` answered **409 duplicate** — before the role check ran at all. CI
     caught it because 409 ≠ 201. Had the assertion been the looser `!= 403`, it would have
     passed, and gone on passing on the day somebody reverted the widening.

     The same shape as the `scraper_type="generic"` fixture in S1 and for the same
     structural reason: **49 Postgres-backed tests in that file skip on this machine**, so
     the first execution of any new test there happens in CI (`STATUS.md` gotcha 3).

### 2026-09-15 — Group S, batch S8

174. **`DECISIONS.md` #160 recorded 6 ambiguities. Running the shipped matcher over the
     same two diaries finds 28, and the shipped matcher is the stricter of the two.**

     Measured on 2026-09-15 against live Neon — 2,322 entries, 1,854 films, read-only:

     | | measured | #160 said |
     |---|---|---|
     | Links straight to an owned film | 969 | 950 |
     | Owned but unidentified → identify | 586 | 580 |
     | **Ambiguous** | **28** | **6** |
     | Not in the collection | 739 | 786 |
     | Watches of owned films | **1,555 (66%)** | 1,530 (66%) |
     | Distinct films identified | **397** | 396 |

     **The difference is normalisation, and it moves rows out of the wrong column.** #160's
     pass did not collapse parenthetical disambiguators or rotate trailing articles, so
     `'Mummy, The (Brendan Fraser)'`, `'Mummy, The (Original)'` and `'Mummy, The (Tom
     Cruise)'` read as three unrelated titles — and a diary entry for *The Mummy* matched
     **none of them**. It was counted as "not in the collection". Same for
     `'Lion King (Animation)'` / `'(Live Action Movie)'` and for `'Man Who Knew Too Much,
     The'` against `'The Man Who Knew Too Much'`.

     That is the entire 47-row difference in the last row: **22 silent misses became 22
     explicit questions**, and 25 more watches found a home.

     **Which behaviour is better is not a close call.** The alternative to an ambiguity is
     not a correct match — it is a *wrong absence*: the watch is silently not logged, the
     film is never identified, and nothing says so. 28 confirmations is the price of never
     doing that, and the criterion is explicit that ambiguous matches are offered rather
     than guessed.

     **All 15 distinct ambiguous titles are genuine.** The collection really does hold two
     *Dunkirk*s, two *Titanic*s, two *Lion King*s, two *Ghostbusters*, two *Death on the
     Nile*s, two *Murder on the Orient Express*es and three *Mummy*s. Not one is an
     artifact of the aggressive normalisation.

     **66% is unchanged**, which is the check that mattered: the same figure the 100-entry
     RSS sample and #160's coarser pass both produced, from a matcher that disagrees with
     both about the details.

     *Recorded rather than quietly shipped, because the ledger's acceptance criterion names
     "the 6 real ambiguities" and the next person to read it would otherwise conclude the
     matcher was over-firing.*

175. **Identification is a separate flag from writing, because they are different-sized
     decisions.**

     `--write` inserts `watch_log` rows: additive, attributed, soft-deletable, and nothing
     that existed before changes. `--identify` rewrites `title`, `year`, `poster_path`,
     `runtime_minutes` and the whole credit list on ~397 rows that are already there — and
     where the collection turns out to hold both the unidentified row *and* an identified
     one for the same TMDB id, it **merges them and deletes one**.

     Putting both behind one flag would mean the safer operation could not be performed
     without the riskier one. Craig can import 1,555 watches, look at them, and decide
     about the 397 separately.

     **A TMDB match the engine calls ambiguous is refused, not lowered.** `MatchingEngine`
     reports `ambiguous` when the leading candidate ties with films that are not plausibly
     the same film, and the tie is then broken by TMDB *popularity* — which is not a
     property of the disc on the shelf (#31). **The watch is still written**: failing to
     identify a film is no reason to lose the record that somebody watched it.

176. **The idempotency column stores the bare viewing id, which is what makes S5 free.**

     The CSV calls it `ViewingId`; the RSS feed wraps the same number as
     `letterboxd-watch-<id>` in its `<guid>`. `watch_log.letterboxd_viewing_id` holds what
     they have in common, so a viewing present in both sources collapses to one row —
     **S5's "cannot double-count across sources" criterion, met and tested in S8.**

     Doing it here rather than there is the point of the S8-before-S5 ordering: the
     alternative is discovering the collision after 2,322 rows are already in.

     `UNIQUE (user_id, letterboxd_viewing_id)`, partial on `IS NOT NULL` — watches logged
     by hand in the app carry no viewing id and never will, and a plain unique index would
     allow exactly one such row per person.

177. **The test fixture carries real collection titles and invented diary rows.**

     The messy titles are the point and are real: `'Death on the Nile [1978]'`,
     `'Collector, The'`, `'Out of The past'`, `'Mummy, The (Tom Cruise)'`, `'Test 15.04.26'`.
     Those are rows live Neon holds, they are what the normalisation has to survive, and a
     film title is not personal data.

     **The dates, ratings and viewing ids are invented.** Those three together *are*
     somebody's watch history — the reason `.letterboxd-export/` is gitignored (#161) — and
     a six-line excerpt is still six viewings. The column shape is faithful, which is all a
     reader test needs.

### 2026-09-15 — Group S, batch S5

178. **Where a real payload could not be captured unattended, the parser was written to
     have no opinions about the parts that were not measured.**

     `AGENTS.md` says to work from real sample payloads rather than guessed shapes. The
     element names *are* a real measurement — `OWNER-ACTIONS.md` 1f read both live feeds on
     2026-09-14 across 100 entries and recorded `letterboxd:watchedDate`,
     `letterboxd:rewatch`, `letterboxd:memberRating`, `letterboxd:filmTitle`,
     `letterboxd:filmYear`, `tmdb:movieId` and the `letterboxd-watch-<id>` guid.

     **The exact XML was not**, and capturing it needs a live third-party request, which
     `group-start.md` keeps out of unattended runs. So rather than guess namespace URIs and
     depend on the guess:

     - matching is on **local names**, ignoring prefixes entirely;
     - the title **falls back** to RSS's own `<title>` when the namespaced one is absent;
     - an item with no `letterboxd-watch-` guid is **skipped, not failed** — Letterboxd puts
       list publications in the same channel;
     - a test renames every prefix and points the namespaces at nonsense URIs.

     That is a better parser regardless. It is recorded because the *reason* matters: the
     fixture is honest about being constructed, and `OWNER-ACTIONS.md` 1j is the check that
     closes the gap rather than the gap being left unstated.

179. **The sync writes by default; the file import does not. The asymmetry is the point.**

     `run_import` defaults to `dry_run=True` because a file import is a 1,555-row operation
     over history reaching back to 2013. A sync is at most 50 recent entries of which a
     healthy run writes a handful, and it is triggered by a person pressing a button
     labelled "Sync now".

     **The dangerous default belongs on the dangerous operation.** Making both dry by
     default would have meant a sync button that did nothing until someone found a second
     switch; making both write by default would have meant S8 writing 1,555 rows to whoever
     forgot an argument.

     **The sync does not identify films**, though every feed entry carries a TMDB id and it
     easily could. Identification rewrites `movies` rows — the operation S8 deliberately put
     in the owner's hands — and doing it from a button, repeatedly, would take that decision
     back without asking.

180. **A failed sync keeps its row.**

     `letterboxd_syncs` records a run before the fetch and stamps `finished_at_utc` plus the
     error if it fails, so **a sync that failed is distinguishable from one that never
     ran**. With a feed that holds 50 entries and a person who cycles them in eight weeks,
     those two states have very different consequences and look identical from the outside.

     Same argument `scrape_runs` was built on in Batch 20, after a scraper "test" showed
     results on screen while saving nothing. The UI carries it through: a failed run reads
     *"— and it failed"* with the reason, rather than quietly showing the previous success.

     **A feed that comes back full at 50 is surfaced as a cadence warning, not an error.**
     Nothing went wrong; the interval is too long, and entries may already have fallen off
     the end. That distinction is the difference between a warning someone acts on and an
     error they learn to ignore.

### 2026-09-15 — Group S, batch S6

181. **TMDB's UK physical release dates cover 1% of forthcoming films, and the screen says
     so.**

     S6's ledger row demanded the real coverage number because *"a screen that implies
     completeness it does not have is the failure mode here"*. Measured against live TMDB
     on 2026-09-15:

     | population | has a GB **physical** date | has a GB **cinema** date |
     |---|---|---|
     | 58 films from 3 pages of `/movie/upcoming` GB | **1 (1%)** | 47 (81%) |
     | 60-film sample of this collection | 7 (11%) | 41 (68%) |

     The one upcoming film with a physical date has the note `'DVD'`.

     **The feature is correct and thin, and the honest response is to say the number.**
     When the disc section is empty the page states the measurement rather than rendering
     an empty frame or — far worse — implying that no discs are coming. It fills in as
     TMDB's contributors add dates, and nothing about the ingestion changes when they do.

     **This is why "a film with no physical date is still visible" is the load-bearing
     criterion**, not a defensive afterthought: it is not the edge case, it is 99% of them.

182. **TMDB type 5 means "Physical" and nothing more, so the format comes from free text.**

     A 4K disc and a Blu-ray released the same day are **one** type-5 entry. The only
     signal separating them is the `note` a contributor typed, and the real values are
     `'4k Ultra HD Blu-ray'`, `'Blu-ray'`, `'DVD'`, `'DVD release'`, `'VHS'`,
     `'Alien Anthology Blu-ray Box Set'`, `'The Alien Legacy DVD'`.

     So: a note naming 4K/UHD → `4k_uhd_release`; a note naming *only* an obsolete format →
     skipped, because a VHS date is a fact about 1994 and this is a calendar of upcoming
     releases; anything else, including an empty note → `blu_ray_release`.

     **That last rule is a deliberate approximation and the code admits it.**
     `RELEASE_TYPES` has no DVD member, so a DVD-only release is recorded as
     `blu_ray_release`, which reads as "out on disc". Inventing a vocabulary member for a
     format nobody in this collection is waiting for would be worse than widening two
     labels slightly.

183. **A physical date is ingested beside the cinema date, never instead of it — and a
     failed lookup costs neither.**

     One film now yields up to three rows: cinema, Blu-ray, 4K. "When can I see it" and
     "when can I buy it" are different questions and snag 2 is about the second, so
     replacing one with the other would answer the wrong one.

     `candidates` is therefore rekeyed from `tmdb_id` to `(tmdb_id, release_type)`, which
     is the shape the existing `(tmdb_id, release_type, region)` unique constraint already
     required. Two type-5 entries of one format — a release and a box set — collapse to one
     row, and **the earliest date wins**, because that is when somebody waiting can first
     buy it. The same-film-on-two-pages bug from Batch 17's first live run is the reason
     this is keyed at all.

     **The extra TMDB call per film is a second thing that can fail.** It is caught per
     film, recorded in `errors`, and the film **keeps its cinema date** — a physical lookup
     that failed must never cost a row that already worked.

184. **`git add` aborting on a stale pathspec cost a CI run, for the second time in this
     group.**

     S6's first commit carried *only* two file deletions. The `git add` meant to stage
     everything else was handed the two already-removed paths as well; `git add` aborts the
     **whole invocation** when any pathspec matches nothing, and `2>/dev/null` hid the
     error. The commit succeeded, the push succeeded, and CI failed on an `App.tsx` that
     still imported two deleted pages.

     S1 hit the identical trap and it was caught before committing. `AGENTS.md` says to
     stage explicitly rather than `git add -A`; **staging explicitly is only half of it** —
     the other half is checking `git diff --cached --name-only` before committing, and
     never suppressing `git add`'s stderr.

### 2026-09-15 — Group S, batch S7

185. **A movie-night vote is cast on a suggestion, not on a film — and that one change is
     what makes three of Craig's five points possible at once.**

     Batch 35's `candidate_movies` was `select(Movie)` filtered by decade and rating, and
     votes keyed on `movies.id`. Two consequences followed from that single fact: **a film
     outside the Archive could never appear** (it has no `movies` row to key against), and
     there was **no suggestion concept anywhere** (a deck is dealt, not proposed).

     Moving the vote onto `movie_night_suggestions` answers both. A suggestion carries
     *either* a `movie_id` or a `tmdb_id` plus the title and poster captured at the moment
     it was put forward — because for a film nobody owns there is no row to read them back
     from. "Shall we rent something" became a sayable answer to "what shall we watch".

     `Match.movie_id` is nullable for the same reason, and the notification and SSE payload
     both carry the title regardless, which is what a person actually reads.

186. **The shortlist is shared; the votes on it are not.**

     Batch 35 removed a card from your deck once you had swiped it, and deliberately did
     **not** remove it when the other person swiped — *"a card disappearing because they
     swiped it would leak their vote"*.

     S7 keeps the second property and reverses the first. A shortlist everyone is adding to
     is a list you re-read: you need to see that the film you liked is still there, and who
     added the three that appeared since. So cards stay, `myVote` reports **your own** swipe
     back to you, and nothing on the card says how anybody else voted. The swiping still
     opens on the first film you have not decided on, which is where Batch 35's deck left
     you.

     *A test asserts the other person's vote is invisible, because this is the property
     most likely to be lost by accident while making the list shared.*

187. **The deck order was seeded rather than the claim deleted.**

     #157 offered both: *"either seed it per session or delete the claim"*. Deleting would
     have been honest and would have left two people scrolling different orders of the same
     shortlist — awkward in exactly the situation the feature is for, two people on a sofa
     comparing what they are looking at.

     Ordering on `md5(session_id || movie_id)` is **stable per session, different between
     sessions, identical for everyone in one**. Postgres' `setseed()` would also work and
     is worse: it is connection state, and would leak into whatever ran next on that
     pooled connection.

188. **The migration is additive because the tables held real rows, and the CHECK is
     written for the database where the backfill did not run.**

     `movie_night_votes` held **13 rows across 2 sessions that were still open**, measured
     against live Neon before designing. `AGENTS.md` scopes the destructive-operation stop
     to *"dropping or rewriting columns and tables holding real rows"*, so nothing is
     dropped and nothing is rewritten: `movie_id` is **relaxed** to nullable — a film
     outside the Archive has no `movies` row — and every existing value stays put.

     A backfill creates one suggestion per `(session, film)` already voted on and points
     the existing votes at it, so **those two open sessions kept working** rather than
     becoming history the moment this deployed. The suggestions are credited to nobody,
     because nobody suggested them: Batch 35 dealt them.

     **The CHECK is `movie_id IS NOT NULL OR suggestion_id IS NOT NULL`, not
     `suggestion_id NOT NULL`.** The stricter form would have held on this database purely
     because the backfill happened to succeed — and would have failed on any database where
     it did not, which is precisely when a constraint needs to be forgiving rather than
     smug.

### 2026-09-15 — the live watch-history import

189. **The import ran. `watch_log` went from 0 rows to 1,555, and four dead features came
     alive at once.**

     Run at Craig's explicit instruction on 2026-09-15, after S8's dry runs had been
     executed against production and reported the same numbers. Craig 593, Mark 962 —
     matching the dry runs exactly, which is the check that a dry run is a rehearsal rather
     than a different code path that prints numbers.

     | | Craig | Mark |
     |---|---|---|
     | Watches written | 593 | 962 |
     | Distinct films seen | 477 | 869 |
     | Rewatches | 112 | 85 |
     | Range | 2013-12-24 → 2026-09-05 | 2022-11-02 → 2026-09-14 |

     **1,101 distinct films, and 245 that both of them have seen** — the last number is what
     S7's "has he seen it" reads, and it was 0 an hour earlier.

     **Idempotency is now proved against production, not fixtures.** A second run of Craig's
     file wrote **0** and reported all 593 already imported.

     **The 28 ambiguities were skipped rather than guessed**, and written to
     `.letterboxd-export/*-ambiguous.csv`. Most resolve themselves once the identification
     step gives those rows real years.

     **Step 2 — `--identify` — was deliberately not run.** #175 made it a separate flag
     because it rewrites ~397 existing `movies` rows and merges two into one where the
     collection holds both; "run the import" is not authorisation for that, and step 1 is
     additive and reversible where step 2 is neither.

190. **`DECISIONS.md` #159's "Mark rates nothing" is true of the RSS window and wrong about
     his history.**

     #159 measured the most recent **50** entries — Craig 50 of 50 rated, Mark 0 of 50 —
     and generalised it to *"Mark rates nothing, so a null rating on his rows is correct
     and must not be treated as missing data"*.

     The full diaries say otherwise. **Mark has rated 178 of 1,149 entries (15%)**, spanning
     2023–2026; **Craig 426 of 1,173 (36%)**. Mark has simply stopped recently, which is
     exactly what a 50-entry window would show as "never".

     **The conclusion survives and the reasoning does not.** A null rating is still correct
     data and still must not be treated as missing — that is true because people log watches
     without opinions, not because one of them never rates anything. The distinction matters
     for anything that later reasons *from* the claim: a feature that treated Mark's rows as
     unratable would be wrong about 147 of the rows now in the database.

     *Recorded because a measurement taken through a 50-entry window is a measurement of the
     window, and #159 did not say so.*

191. **The `set -a` command in `OWNER-ACTIONS.md` 1i could not have worked, and the failure
     it produces points at the wrong thing.**

     `DATABASE_URL` in `apps/api/.env.local` is **unquoted and contains an `&`**
     (`…?sslmode=require&channel_binding=require`). `set -a; . apps/api/.env.local` therefore
     splits the line at the `&`: the shell sets a truncated `DATABASE_URL`, backgrounds the
     remainder, and the script connects to `localhost:5432` and fails with
     *"Connect call failed ('::1', 5432)"*.

     **That error names the wrong culprit** — it reads as a Neon outage or a missing
     environment, and the actual cause is shell word-splitting in the instructions
     themselves. The corrected commands export the three values explicitly through `$(…)`,
     which keeps the `&` inside one word; quoting the value in `.env.local` would also fix it
     permanently.

     *Worth recording as a class: an instruction that has never been executed is not an
     instruction, it is a guess. This one was written in the same close-out that could not
     run it.*

### 2026-09-15 — the collection importer cannot refresh, and the watch history changed the stakes

192. **Re-running `import_collection.py` over live data does not refresh anything. It
     creates orphan film rows and skips every changed disc.**

     Found on 2026-09-15 when Craig proposed a fresher import of the spreadsheet before go
     live, and asked whether the identification step should wait for it. The answer turned
     on how the importer deduplicates, which is not what "re-running is safe"
     (`DECISIONS.md` #32) leads a reader to expect.

     **Three facts, read off the code and confirmed against live Neon:**

     - `upsert_movie` is `INSERT … ON CONFLICT (tmdb_id) DO NOTHING`. **A NULL `tmdb_id`
       does not conflict**, so a film currently held as an unidentified title-only row gets
       a *brand-new second row* the moment TMDB matches it.
     - `upsert_unmatched_movie` looks up `WHERE title = %s AND tmdb_id IS NULL` — an
       **exact** string match. A tidied title in the new sheet is a new row.
     - `insert_collection_item` dedupes on `import_source_row`, **the spreadsheet line
       number**, and the movie upsert above runs *before it and independently of it*
       (`import_collection.py`'s run loop).

     **So a re-import of a fresher sheet does this:** inserts a new identified `movies` row,
     then skips the disc because that line number is taken — leaving a film row with **no
     discs attached**, while the original row keeps the disc, the location and (since
     today) the watch history. Changed content at an existing line number is silently
     ignored; only lines past the current maximum land at all.

     **Measured: 1,857 items occupy lines 2–1867 with exactly 9 gaps**, and those 9 are the
     9 blank spreadsheet rows `STATUS.md` gotcha 0 already documents. **Every non-blank line
     of the current sheet is claimed.** A re-import over live data would therefore skip the
     entire collection and add only mess.

     *#32's "re-running is safe" was true and remains true — safe means it will not
     duplicate discs. It was never a claim that it would **update** them, and this entry
     exists because the two read alike right up until somebody needs the second one.*

     **The watch history raised the stakes this afternoon.** 397 unidentified films now
     carry **586 watch rows**, and they are precisely the messy-titled ones exact-title
     dedup will miss — `African Queen, The`, `39 Steps The (Robert Donat)`,
     `Apartment, The`. A tidied title in the new sheet splits the disc from the history.

     **And a wipe-and-reload is no longer available for free.** `watch_log.movie_id` is
     `RESTRICT`, so those 397 rows cannot be hard-deleted while watches point at them. That
     option was open this morning and closed at 18:16.

     **Three paths, and the choice is the owner's** (`OWNER-ACTIONS.md` 1k):

     1. **Refresh in place** — match the new sheet to existing items and update them. Needs
        an upsert path the importer does not have, keyed on something more durable than a
        line number.
     2. **Clean reload** — delete the watch rows, reload the collection, re-run the diary
        import. Viable *only because* that import is idempotent on `letterboxd_viewing_id`,
        so the history reconstructs itself from the CSVs (#176, #189).
     3. **Identify first, then reload** — give the 397 rows a real `tmdb_id` so the reload
        deduplicates on that instead of on exact title, which is the fragile part.

     **Identification was deferred at Craig's instruction**, which is reasonable and cheap
     to reverse; the note here is that deferring it does **not** save duplicated work, because
     the importer cannot back-fill identification onto an existing row. Nothing will identify
     those 754 rows except the diary import's `--identify` or the `/movies/{id}/identify`
     endpoint.

193. **`.letterboxd-export/` is load-bearing now, and it exists on one machine.**

     Path 2 above — and any recovery from a bad reload — depends on re-running the diary
     import to rebuild 1,555 watch rows. That works because the import is idempotent on the
     viewing id, and it works **only while the CSVs exist**.

     They are gitignored and must stay so: they are personal watch history (#161). But that
     means the only copies are on Craig's machine, and the retrieval that produced them was
     a deliberate one-off — 47 paced page loads, outside the product, never to be repeated
     by anything that ships (#160).

     **So they want a backup somewhere off that machine and out of the repo.** Losing them
     does not lose the 1,555 rows already in Neon, but it removes the ability to rebuild
     them, which is exactly what the reload paths lean on.

### 2026-09-16 — the replace guard, and why it does not merge instead

194. **`--replace-items` refuses while an unidentified film carries watch history, rather
     than trying to rescue the situation itself.**

     Batch 39's ordering constraint — identify before you replace — protects against a
     failure that produces no error: the new sheet's tidied title creates a fresh
     identified `movies` row, the disc attaches to it, and the watches stay behind on the
     old row. 397 films and 586 watches are exposed to it today.

     Until this was added, the constraint lived **only in prose**, across three documents.
     An agent running the live step would have stopped anyway — `batch-start.md` and
     `group-start.md` both halt on an operation that overwrites collection data — but
     **Craig running the documented command himself would not have been stopped by
     anything**, and that is the path `OWNER-ACTIONS.md` exists to describe. A constraint
     that only binds the careful reader is not a constraint.

     **The override is deliberate.** Identification cannot reach every film: some have no
     confident TMDB match and stay unidentified legitimately, so a guard with no way past
     it would eventually be worked around with hand-written SQL — which is worse than no
     guard, because it is unreviewed and unlogged. `--accept-split` names the
     **consequence** rather than the bypass, the same way `--dry-run` names a behaviour.

     **The cleverer fix was considered and rejected.** The importer could detect the old
     unidentified row by *normalised* title — S8's matcher already has
     `normalise_title` — and merge into it rather than creating a second row, which would
     remove the ordering constraint altogether.

     It is the wrong place for it. That is fuzzy matching during a bulk import **with
     nobody to ask**, and `DECISIONS.md` #32 already rejected content-keying in this exact
     importer after it collapsed "French Connection" and "French Connection 2" into one
     row. S8's matcher is safe precisely because it *offers* an ambiguity rather than
     resolving it — 28 of them on the real data (#174) — and an unattended import has no
     one to offer it to. **Identification is where that matching belongs**, and the guard's
     job is to make sure identification has happened, not to do it again badly.

195. **The 10 Blu-ray.com spec records may be lost from the active collection during the
     Batch 39 refresh; they are not transferred to replacement items.** Owner decision,
     2026-09-16, taken when `/batch-start 39` found that the batch ledger's safety premise
     was wrong: live `collection_items` held 10 spec-bearing rows, not zero.

     The old rows retain every spec field in Trash for 90 days, so the data is not erased
     by the replace transaction. The new active rows begin without specs. Craig explicitly
     accepts that active-data loss rather than expanding the batch into a spec migration.

     **Why not copy by `import_source_row`:** spreadsheet position is the unstable identity
     this batch exists to stop treating as a disc. A fresher sheet may insert, remove or
     reorder lines, and Blu-ray.com specs are edition-specific; copying them by line can
     attach a plausible, detailed and wrong specification to another disc. Losing ten
     visible records is cheaper than silently lying about ten replacements. A future
     reattachment or refetch remains a separate owner action under #110/#121's live-site
     rules.

196. **`collection_items.import_source_row` is importer idempotency, not a permanent
     database identity.** Batch 39 replaces migration 004's unique partial index with a
     non-unique live-row lookup index. The importer is the only writer of a non-NULL value
     and still checks for a live row inside each item transaction, so an ordinary run
     remains idempotent.

     A database uniqueness rule cannot satisfy both halves of the refresh contract. If it
     includes Trash, replacement inserts fail against the old rows; if it covers only live
     rows, restoring an old item fails when its replacement reused the spreadsheet line.
     §13.5 promises a full-state restore which clears only `deleted_at`, so restore wins.
     It may temporarily leave two live items with the same source line while Craig compares
     the old and replacement discs. That is honest recovery state, not a claim that a
     spreadsheet position is the disc's identity.


### 2026-09-17 — Identification could not be reached

197. **`--identify` became unreachable the moment step 1 ran without it, and nothing said
     so. Batch 40 separates identification from the already-imported skip.** The check on
     `letterboxd_viewing_id` sat *above* the match in `run_import`, so once step 1 of
     `OWNER-ACTIONS.md` 1i wrote the 1,555 watches on 2026-09-15, every entry
     short-circuited before the matcher ran. Measured against live Neon on 2026-09-17:
     Craig 1,173 entries / 593 already imported / **0 identified**; Mark 1,149 / 962 /
     **0 identified**. The command `OWNER-ACTIONS.md` 1i gives for step 2 was a no-op, and
     it reported a clean run.

     *Why:* the two halves were designed as different-sized decisions with different flags
     (#175), which was right — but they were only ever *separable* on a first run. Every
     S8 test identified on a first run, so the suite asserted the design and never the
     sequence the database would actually be in. The skip now suppresses the watch row
     alone; an entry always matches and may always identify.

     *Two things tightened in passing. Both were checked against the unfixed importer
     rather than reasoned about, and the obvious account of each was wrong.* Identification
     is now attempted once per **film** rather than once per **entry**. The reason is not
     TMDB cost — `MatchingEngine` caches on (title, year), so the repeat searches were
     already free — it is that a film the matcher **cannot** resolve kept `tmdb_id` NULL
     and so appended a fresh line to `identification_failures` for every watch it had. The
     count a person reads after the run was the wrong number. And a later entry now
     follows a row that identification merged away. That one is **not** a corruption fix,
     though the shape of the code invites the claim: re-identifying a merged-away row is
     idempotent — it merges into the same survivor again and the watch still lands on the
     right film. A test asserting otherwise passed against the unfixed code, which is how
     this was caught. What it saves is a second `get_movie_full` over the wire per extra
     watch, and a pointless delete-and-reinsert of the survivor's credits.

     *What stays true:* a dry run still spends no TMDB calls. It reports how many films it
     would identify and their local titles, but not what any becomes — resolving that
     costs the calls the rehearsal exists to avoid. The existing test asserting a dry run
     never touches TMDB is unchanged.

     *This does not identify anything.* The live run remains Craig's, is still
     `OWNER-ACTIONS.md` 1i step 2, and still has to precede the collection refresh —
     which is exactly the ordering Batch 39's guard refuses to let anyone skip (#194).


### 2026-09-18 — The refresh would have stranded the history it was protecting

198. **A sheet row TMDB cannot settle now attaches to the film the collection already
     holds, instead of minting a duplicate. Batch 41.** `upsert_unmatched_movie` looked up
     `title = %s AND tmdb_id IS NULL`. That clause was correct while every unsettled film
     was unidentified — and became a trap the moment #197's identification run gave 395
     films a `tmdb_id`. Measured on the 2026-09-18 dry run of the fresh spreadsheet:
     **401 films holding 587 watch rows** would have been duplicated, the new disc hung on
     the duplicate, and the history left on a film with no disc. Nothing would have errored.

     *Why it was invisible.* Batch 39's guard (#194) asks whether any **unidentified** film
     holds watch history. After #197 the answer was 1, so the guard passed. The case it
     cannot see is the mirror: an **identified** film whose sheet row TMDB will not settle.
     The dry run's own summary said `627 ambiguous` and nothing else — a number that looked
     like deferred enrichment rather than 587 watches about to come loose.

     *Identification made it worse, and that is the part to remember.* Before #197,
     `Double Indemnity` was a title-only row spelled exactly as the sheet spells it, and
     the old lookup found it. Doing the right thing in the right order created the hazard.

     **The fix has three parts.** `LiveFilmIndex` resolves a title against live films
     regardless of `tmdb_id`, exact first and then through the same `normalise_title` the
     diary matcher uses — necessary because identification also *tidies* titles, and 155 of
     the 395 were retitled. More than one match is offered, never guessed: seven titles name
     two live films each. And `orphan_risk` asks the question that actually protects the
     history — *will every watched film still own a disc afterwards?* — refusing unless
     `--accept-split`, on a dry run as well as a real one.

     *Measured after the fix, against production:* **5 films holding 9 watch rows**, each
     named in the refusal, against 401/587 silent before.

     *Why not let the importer take TMDB's leading candidate for an ambiguous row:* it would
     be wrong **69 times** here. The sheet's `Titanic` is #16535 (1953) in this collection;
     TMDB leads with #597 (1997). `War of the Worlds` is #74 (2005); TMDB leads with a 2024
     remake. Our own row is better evidence than TMDB popularity, which is what #31 and #174
     already say in other words.

     *A smaller thing fixed alongside:* a dry run reported `Reused a live film: 0` whatever
     the real figure was, because `ImportStats` is filled by the write path a dry run never
     runs. A zero that cannot be anything else is how this defect stayed invisible for a day.


### 2026-09-18 — A guard that names the wrong films teaches people to ignore it

199. **`orphan_risk` counts films that *lose* a disc, not films that end without one.
     Batch 42.** The first cut, shipped hours earlier in #198, asked which watched films
     would hold no live `collection_items` row afterwards. Run against production it named
     five, and **two of them were not at risk of anything**: *Project Hail Mary*, watched
     twice and never owned on disc, and *Misery*, whose watches and disc already sit on two
     different rows. Neither loses anything to a replacement.

     *Why that matters more than the two wrong numbers:* this guard's only job is to stop a
     person at a destructive command, and the override is a single flag. A guard that names
     films nothing is happening to is one a tired person learns to `--accept-split` past
     without reading — which is how #194's guard came to be passed on 2026-09-18 while 587
     watch rows were about to come loose. Precision is the safety property here, not
     conservatism.

     Measured on the same production dry run: **5 films / 9 watch rows → 3 films / 5 watch
     rows**, and each of the three is now a real one — a disc removed from the sheet, and
     two rows whose sheet title matches a different TMDB film than the one we hold.


### 2026-09-23 — Sessions never renewed, and Craig's answers on the 23 Sep snags

200. **Session renewal never worked. It does now (`aa112bd`), shipped as a fix rather than a
     batch at Craig's word.** `/auth/refresh` split the refresh token at its *first* dot. The
     token is `<jwt>.<opaque>` and a JWT carries two dots of its own, so the lookup hashed
     `<payload>.<signature>.<opaque>`, matched no row, and every renewal became a sign-out.
     Every session therefore ended when its 24-hour access token did: **30 sign-ins and zero
     renewals between 8 and 22 Sep**, read from `refresh_tokens` (a renewal's row is created
     in the same instant its predecessor is revoked; no row ever was). `/auth/logout` split
     the same way and never revoked anything.

     *The fix:* `split_refresh_token` takes the opaque half after the **last** dot and both
     routes use it; `/auth/refresh` now also verifies the signed half against the refresh
     secret and requires its `jti` and `sub` to name the row it found — which the comment in
     `_issue_tokens` had always claimed and nothing did. The web client stops signing people
     out when a renewal fails for a reason other than a refusal (#48's rule, which
     `AuthProvider` kept and `refreshTokens` did not), and keeps the tokens another tab
     rotated while its own renewal was in flight.

     *Why nothing caught it:* no test ever renewed a session. Batch 3's suite proved each
     primitive — minting, hashing, the separate secrets, the lockout — and never the chain.
     `test_auth_refresh.py` now runs sign-in → renew → renew → replay → sign-out against
     Postgres, and each new test was run against the old code first and failed.

201. **Phones get five tabs and no slide-out menu. Craig, 23 Sep, replacing the six-slot bar
     S3 and S4 built.** Bottom bar: Home · Archive · (+) · Movie night · Search — search keeps
     the slot Craig asked for on 14 Sep. Top bar: a back arrow on sub-pages, the page's title,
     and the person's initial opening a "You" page with every other destination. Page titles
     move into the top bar on every phone page, and the Archive's controls become one row.
     Desktop keeps its sidebar. *Why:* six slots forced 9px labels, two buttons opened the
     same menu, and every page repeated its own title in a block above the content. #154's
     merges and hide-when-empty rule are unchanged.

202. **Blu-ray.com specs: the full backfill, finding each disc's page through an outside
     search API. Craig, 23 Sep (option A of three).** #110 bars Blu-ray.com's own search, and
     that is why only 10 discs ever had specs: the fetcher needs an exact release URL per disc.
     A paid web-search API (Brave's, $5 per 1,000 queries with $5 of monthly credit, so
     roughly £5–10 for ~1,250 Blu-ray and 4K discs) proposes candidate release pages; a single
     strong match on title, year, format and UK edition is accepted and anything doubtful
     waits for a person to confirm. Fetching stays inside #110's bounds unchanged. *The risk
     is #110's at full volume*, which #110 already accepted for a one-time backfill; using an
     outside search engine is the new part and is what this entry records. The account and
     key are Craig's to create.

203. **eBay: a hybrid of alerts and automatic buying, within what eBay allows. Craig,
     23 Sep.** eBay's Order (checkout) and Offer (bidding) APIs are Limited Release —
     select developers approved by eBay business units under contract — so this app cannot
     place an order or a bid itself. The hybrid it can have:

     - **Buy It Now:** an alert when a price meets the target, one tap to the listing, and
       the person presses Buy.
     - **Auctions:** the alert offers to set the target as a maximum bid on eBay, and eBay's
       own proxy bidding then bids automatically up to it. That is the automatic half, done
       by eBay.
     - **True automatic purchase** only if eBay grants Buy API access, which would be
       Craig's application to make. If it is ever granted: off by default, with per-item and
       monthly caps.
     - **Never** a bot driving eBay's website with Mark's password. It breaks eBay's terms,
       puts his account at risk, and would mean storing his password.

     Reading his watch list and selling list needs his consent through eBay's own sign-in
     and a stored user token — the first personal third-party token this app holds, and the
     thing #142 deliberately avoided for selling. That is why T8 is Deep · max.

204. **A scheduled job is not the web server, and no longer needs its secrets. Shipped
     2026-09-23 (`aeb87aa`) at Craig's go.** Both Railway crons had fired on time every night
     since 10 Sep and crashed on import: `Settings()` refused production without the JWT
     secrets and a real `FRONTEND_ORIGIN`, which `.railway/railway.ts` never gives the job
     services and no job reads (only `auth.py` and `main.py`'s CORS do).

     *The fix:* `Settings.process_role` is `job` for anything launched as
     `python -m src.scripts.<name>` and `web` otherwise, unless `PROCESS_ROLE` says
     otherwise. A job skips the session-secret and browser-origin checks and still refuses an
     empty database URL. **`src.main` refuses to start as a job**, so the relaxation cannot
     reach the one process that signs sessions.

     *Why not add the secrets to the job services instead:* that's a hosting change, and it
     would hand the session-signing keys to two containers that never sign anything. The
     role is read from how the interpreter was launched because this module validates at
     import, before a script could declare anything.

     *Also decided 2026-09-23:* Craig will **not** apply for eBay's Buy API (#203's optional
     step). T8's automatic half is eBay's own maximum-bid bidding, and nothing more.

205. **Batch T2's search: one search, two sources, and four choices made along the way.
     Shipped 2026-09-23 (`fe409f3`).**

     - **An owned film nothing has identified yet is *flagged* in the "not in the
       collection" group, not hidden.** `GET /search/beyond` compares canonical titles
       (article rotated, annotations dropped, case and punctuation folded) against the
       owned films with no TMDB id. A match reads "Might be your copy of …". *Why not
       hide it:* two films can share a title, and hiding the wrong one is worse than
       asking. Tapping it opens the film card, which offers the shelf copy.
     - **The streaming line is cached for 30 minutes, in-process, for the first five
       results only.** One search types the same films several times over. `StreamingPanel`
       deliberately caches nothing, because a stale "on Netflix" is a wrong answer, so this
       is a search's worth of reuse, not a store. A failed lookup is never cached.
     - **`lastWatchedAt` is defaulted in zod, not required.** The service worker serves
       cached API responses offline, and a response cached before the field existed must
       still parse. That meant widening the web client's `parseResponse` to accept a
       schema whose *input* type differs from its output, which is what `.default()`
       produces. It was typed `ZodType<T>`, which quietly forbade that.
     - **`copyCount` may be 0 in the web schema, as it has been in the API since
       Batch 29.** A film whose only disc was sold failed to parse on its own page. Search
       now links to such films, which surfaced it.

206. **Batch T3's navigation: the choices under #201. Shipped 2026-09-23 (`90d6994`).**

     - **The back arrow uses history when there is some, and otherwise goes to the page's
       parent.** A page opened from a notification or a shared link has no in-app
       history, and `navigate(-1)` would leave the app. The parent is the longest menu
       path the page sits under, or the Archive for a film card.
     - **A page's `meta` line stays on a phone; the kicker, title and description do
       not.** Meta carries facts, like "2 overdue" on Loans, and the rest is decoration
       once the title is in the top bar.
     - **On a phone the sort is an icon that opens the full list.** On a touch screen
       every control is 44px wide (the `.touch-target` rule). A labelled sort box could
       not share a 375px row with Filters, the count and three layout buttons, and the
       touch target is not negotiable.
     - **The layout switch spells out Grid, List and Compact only from 1536px.** At
       1280px, next to the sidebar, the words pushed the row 22px past the edge.
     - **The sidebar is desktop-only, and its drawer code is gone.** Nothing opens it
       below 1024px any more. Keeping a drawer that nothing opened would have been dead
       code with a focus trap in it.

207. **Batch T4's movie night: the choices. Shipped 2026-09-23 (`99b04c0`).**

     - **Movie-night pushes go out at once, "It's a match" included.** They were queued
       and nothing more. Only the scheduled jobs delivered, and they crashed every night
       until `aeb87aa` (#204), so a match never reached a phone. Delivery now runs
       straight after the commit, for the people concerned. Quiet hours still defer, to
       the morning pass. A failed push never fails the vote or the invite; the
       notification stays queued for the next pass.
     - **Only an account that can sign in can be sent a night.** A profile with no PIN
       (the state migration 002 seeds) would get a night in a list it cannot open. In
       production both accounts have a PIN, so "send to everyone else" means Mark.
     - **Sending puts the person in the night**, so it is in their list before they open
       anything. One push per person per night, by dedupe key; sending twice changes
       nothing.
     - **Arrow keys vote only in the deck.** On the list there is no single film an arrow
       would mean.
     - **The floating assistant button hides on a movie night.** It sat on top of the
       deck's Add button, and a mis-tap there costs a vote. The wider question
       (`OWNER-ACTIONS.md` item 11) stays open.

208. **Batch T5's release calendar: asked by release type, and fresh without a schedule.
     Shipped 2026-09-23 (`1e08f40`).**

     - **TMDB is asked for releases by type, not for "upcoming" films.** `/discover/movie`
       with `region=GB` and `with_release_type=5` applies the date window to the GB
       physical releases themselves. S6 looked for disc dates among films about to reach
       cinemas, which almost never have one yet. **The first live run found 28 disc
       releases (18 4K, 10 Blu-ray)**, where the table had held none, plus 131 cinema
       dates to March 2027.
     - **Disc releases are not genre-filtered; cinema dates still are (§7.3).** A disc
       calendar for a collector is about the discs: the 4K re-issues of *Blood Simple* and
       *Inside Llewyn Davis* would not survive a filter built from the shelves' top genres.
     - **Freshness comes from reads, not a timer.** A read of a calendar more than a day
       old starts one refresh after the response, claimed by a conditional `UPDATE` of a
       single-row state table, so two readers cannot start two. The `.ics` feed's polls
       count as reads. #60's objection is to in-process *scheduling*, and nothing here
       runs on a clock. The cost: a calendar nobody reads goes stale, and nobody minds.
     - **In tests, the background refresh is a no-op unless a test is about it.** It
       takes a real session of its own, which in CI committed curated sale events into
       the shared test database and broke an unrelated test. CI found it before merge.

209. **Batch T6's collection value: the choices. Shipped 2026-09-23 (`9acd0ee`).**

     - **Priced per film and format, counted per disc.** One eBay search prices one film on
       one format, so the 1,457 physical discs need 1,454 searches. Two copies count twice
       in the total. A 4K box with a Blu-ray inside is priced as a 4K. Downloads are left
       out: they cannot be resold.
     - **The film page's estimator, moved rather than copied** (`src/ebay/estimate.py`), so a
       stored value and a live check of the same disc agree. Its headline is the largest
       group of standard-edition listings in one condition, which is often "New", so a disc
       listed mostly new reads high.
     - **Three matching listings, or "not priced".** A median of two is one seller's asking
       price (#129). The table's CHECK makes a price without "priced", or the reverse,
       unstorable.
     - **750 calls a day, 15% of eBay's 5,000, counted per UTC day.** The first full
       valuation takes two days and leaves the rest of each day for the film page, barcode
       lookups and T8. A rolling 24 hours would starve a nightly job, because its previous
       run would always still be inside the window. A run never starts on fewer than three
       calls, one search and its retries.
     - **Re-priced every 30 days**, films that could not be priced included.
     - **One run at a time**, held by a partial unique index. A run silent for 30 minutes is
       closed by the next start or by anyone reading the total, so Home never shows a dead
       run as pricing. **Five eBay failures in a row, or one 429, stop a run**, and old
       prices stay.
     - **Two ways to start a run.** Home's button (admin only; it runs in the web service,
       which already holds the eBay keys) and `python -m src.scripts.value_collection` for a
       scheduled job. A job would need eBay keys on a job service, a hosting change that is
       Craig's.
     - **Mark sees the total and each disc's stored value; only Craig can start a run**,
       because a run spends the allowance the film page's check also uses.
     - **Known limits.** The search does not use the year, so a remake's listings mix with
       the original's, as they already do on the film page. A film sold in the UK under
       another title (*The Avengers* as *Avengers Assemble*) finds nothing and is marked not
       priced.
     - **The documented local mypy command was weaker than CI's.** Run from the repo root,
       it never loaded `apps/api/pyproject.toml`, so strict mode was off, and CI caught a
       query result returned as `Any`. `AGENTS.md` and `batch-verify.md` now pass
       `--config-file`.

210. **Release reminders push 4K and Blu-ray releases only, never cinema dates. Shipped
     2026-09-24 as a fix (`59808f4`).** The rule covered every calendar entry except a sale,
     which was harmless while the calendar was nearly empty and the reminder job never ran.
     Batch T5 filled the calendar with six months of cinema dates, the jobs fix (#204) made
     the job run, and the first real run, at 08:04 UTC on 24 Sep, sent Craig **27 pushes, 23
     of them for films in cinemas** such as *Aaram* and *Acharya*. Cinema dates stay on the
     calendar to be looked at. The rule's own comment always said "a disc coming out". About
     3 disc releases a week are expected to push. Mark got none only because his phone's
     push registration had expired. **Craig kept every disc release on 24 Sep**, rather than
     narrowing pushes to films he owns or wants; narrowing stays open if it proves noisy.

211. **eBay network failures are retried, and the first valuation ran. 2026-09-24 (`e256d65`,
     at Craig's word).**

     - **A dropped connection or a timeout is now retried like a 5xx**, and raised as an
       `EbayError` if it persists. It used to escape as a raw `httpx` error: the film page's
       check answered 500, and the first valuation run stopped at call 574 of 750. Nothing
       was lost, because each film is committed as it is priced.
     - **Day one, 24 Sep:** 748 of the day's 750 calls; 639 films and formats priced, 108 not
       priced, 0 failed; 707 due on 25 Sep. **641 of 1,457 discs priced, £11,844.31 at current
       asking prices.** Medians so far: 4K £28.84, Blu-ray £15.76, DVD £7.15.
     - **Films never matched to TMDB price far worse:** 29% not priced, against 7.5% for matched
       films. Their spreadsheet titles carry typos (*Captain Ameica*) and mid-title articles
       (*Godfather, The Part III*) that no listing contains. Identifying those films is the
       fix, not the valuation.

212. **Batch T7's Blu-ray.com backfill: the choices. Built 2026-09-24 on
     `feat/t7-bluray-backfill` (`829737f`), CI green, not merged until Craig's Brave key
     is in (`OWNER-ACTIONS.md` 17).**

     - **Brave proposes the pages; Blu-ray.com's own search stays barred (#110).** Only an
       exact release URL counts, checked by #110's predicate in code and by a CHECK on
       both tables that store addresses.
     - **What "one strong match" means.** Same film (titles reduced as identification
       reduces them), same format ("4K Blu-ray" or "Blu-ray", never 3D) and a UK edition.
       Blu-ray.com ends a non-US release title with its country, as in "Fight Club Blu-ray
       (MetalPak) (United Kingdom)"; no country is the US. One such page is accepted. When
       several UK editions match, the one plain release is accepted if there is exactly
       one: no disc records its edition, and a steelbook usually holds the same disc.
     - **Never accepted automatically:** a film with no year (245 of the 1,250 discs) and a
       disc whose grouping reads like a box set ("Box Set", "Collection", "#2"). They wait
       for Craig.
     - **The year is checked after the fetch**, from the page's year link, within one year.
       A page that fails goes back to Craig with the reason, and its specs are not used.
       Pages Craig chose himself are not second-guessed.
     - **Budgets:** 150 searches and 150 page fetches a batch, and 1,500 searches a calendar
       month, all counted per batch. Fetching keeps #110's five-second spacing and its halt.
     - **The 10 Sep specs were mostly US pages.** Kick-Ass and Up are region A, and Blade
       Runner 2049's page (189774) and Fight Club's (5587) are the US editions. So those
       specs are copied onto the new discs only when the search shows their page is the UK
       edition of the right film and format. Otherwise the old page is offered to Craig,
       flagged.
     - **The Dolby Vision, Atmos and Region-free filters hide until a disc has specs** (#154).
     - **Nightly batches need a new job, `cron-specs` at 02:00 UTC**, declared in
       `.railway/railway.ts` with the Brave key by reference. The same change preserves the
       Brave key and the eBay keyset, which closes item 1b on apply. Craig applies it only
       after a first batch has been run and checked by hand.
     - **Not yet verified:** a real Brave response. The client follows Brave's documentation,
       and the first live search is the check.
     - **The documented local gate missed two CI steps**, `pnpm --filter @mcu/shared
       typecheck` and `... build`. A duplicate import passed every local check and failed
       CI. `AGENTS.md` and `batch-verify.md` now list both.

213. **Batch T7 live: three watched batches, and sharper matching. 2026-09-24 (`160f842`,
     `bfc28e7`).**

     - **Three batches, run by hand and checked:** 314 Brave searches, 188 Blu-ray.com pages
       fetched five seconds apart, 178 discs with specs, and no halts or failures. Brave's
       real responses matched its documentation. The accepted pages were checked by hand
       against their films; all were the UK edition of the right film and format.
     - **The 10 Sep records were checked page by page, and none was a UK edition**, so none
       was copied. Nine of those ten discs now have UK specs fetched fresh; Kick-Ass, for
       one, went from region A to region-free.
     - **The year check earned its place.** It stopped 10 pages for remakes (Ben-Hur 2016
       for 1959, Cape Fear 1962 for 1991) and flagged two films whose TMDB match looks
       wrong: Band of Brothers recorded as 2019, Bad Neighbours as 2026.
     - **Sharper matching (`bfc28e7`).** "&" reads as "and" (Angels & Demons), a leading
       article is ignored (Bride of Frankenstein), and a bracket that only names a
       publisher's line or says "Standard Edition" leaves a release plain ("Up Blu-ray
       (PIXAR)", "(Indicator Series)"). Each batch also takes a second look at discs the
       matcher left for Craig, from the stored results and without searching again; it
       settled 10 on its first run. A page that failed its year check is never chosen
       again by it.
     - **43% of discs searched still need Craig** (136 of 314): no UK page matched 52,
       several UK editions 32, no year 28, box sets 14, remakes 10. Films never matched to
       TMDB are 56 of the 136, and all 28 undated ones. Identifying them is the largest
       lever left; the matcher is not.


### 2026-09-25 — Batch T9, identifying the unmatched films: the choices

214. **T9 is built on `feat/t9-identify-films`, CI green. A dry run against production
     writes nothing; the live run waits for Craig's go.** These are the choices made on his
     behalf, each open to overrule.

     - **"The same title" includes TMDB's obscure namesakes, as the ledger's rule says.**
       TMDB holds 15 films called "Speed", 50 called "Emma" and 64 called "The Letter",
       mostly unrated shorts. So a one-word title with no year and no name waits for Craig,
       with the best-known film offered first: one tap. *Why not treat unknown namesakes as
       no rival:* TMDB's own ranking cannot be trusted to put the real rivals first. Its
       search for "Seven" does not show "Se7en" in twenty results.
     - **A title that is ours plus a subtitle is not a namesake**, or "Death on the Nile:
       Making of Featurette" hides the 1978 year that decides "Death on the Nile [1978]".
       Matching one side of a colon is allowed but weak: the start of TMDB's title ("Dr.
       Strangelove") is taken only with a year or a name agreeing, and the end of it ("INXS:
       Live Baby Live") never, because that is also how a documentary about a film is named.
       An early version took "Unseen + Untold: National Lampoon's Animal House" for the film.
     - **Alternative titles count only as the same title, in any language.** They are how
       "Marie Walewska" (French) finds Conquest (1937) and "Ice Age 3" finds Dawn of the
       Dinosaurs. A number on one side of a colon in one is not evidence: Furious 7's Spanish
       title "A todo gas: 7" was taken for "Seven" by an early version.
     - **A rival known by the title only as an alternative title is still a rival.** The
       first dry run took Shortcut to Happiness (2007) for "The Devil and Daniel Webster":
       TMDB lists the 1941 film as "All That Money Can Buy", so the rival check, which read
       only display titles, never saw it. The alternative titles of up to eight films the
       title's own search returns are now read before "no other film of this title" is said.
     - **The disc's grouping counts as a name, like one in brackets, but weaker.** Craig's
       shelf headings name the director or star ("Clint Eastwood", "Powell & Pressburger",
       "Hitchcock Early Collection"). A grouping name that TMDB confirms on exactly one film
       of the title decides it; one that confirms none is no objection. A name in the title's
       own brackets must be confirmed, or the film waits. A name after a dash ("Indiana
       Jones", "INXS") is weak, like a grouping: it is often a franchise or a band.
     - **A full name is checked against the person's own films, a surname against each
       namesake's credits.** The person's films cover every namesake, however many ("The
       Letter", Bette Davis, 64 namesakes). A surname ("Hitchcock") can decide among up to
       40 namesakes; past that it cannot, because they were not all checked.
     - **One Brave search at most per title, for its TMDB page, after TMDB's own searches,
       alternative titles and TV index have all failed.** Each page it finds is fetched from
       TMDB and counts only if TMDB's record matches. Budget 60 a run, inside the monthly
       ceiling T7 shares; calibration needed 24.
     - **TV is set aside on the words a box of episodes is sold under** ("Complete Series",
       "Series 1 - 3", "Seasons", "(TV)"), **on Craig's "TV" grouping, or when only TMDB's TV
       index knows the title.** "Season 2" alone is not enough: "Open Season 2" is a film.
       A film that shares its name with a better-known series waits for Craig unless a year
       or name backs it. A web search whose first TMDB page is a series counts only when the
       series has this title: the first dry run set "Munch - Our Greatest Hits" aside as TV
       because Brave led with an unrelated series called "Munch".
     - **The dry run writes a plan file and a report; the live run applies that exact plan**,
       re-checking each film first (live, unidentified, same title, still on the shelf, not
       already decided by Craig). What Craig reads is what happens, and Brave is not paid
       twice. The dry run reads the collection in a short read-only transaction, so Postgres
       refuses any write, and ends it before TMDB is asked anything: the second 25 Sep dry run
       held it through half an hour of searches, Neon closed the connection, and the finished
       plan was lost on the rollback. *Its Brave searches are recorded by the live run*,
       because the dry run writes nothing; until then they are in the plan and the report.
       Dry runs never applied are added with `--earlier-searches` (about 54 on 25 Sep).
     - **A merge carries every row that points at a film** — discs, watches, wanted rows,
       movie-night suggestions and votes, calendar entries, barcode lookups, deals — and
       drops only a duplicate the kept film already has (one person's second vote on the
       same film in one night). Before this, a merge of any film someone had suggested for a
       movie night failed on a foreign key, and its votes vanished. 14 unmatched films had
       suggestions. **Nothing merges into a film in the Trash.**
     - **Every identification is audited and can be undone, merges included**, from the
       Identify films page. The audit keeps the title replaced, the row's old metadata and
       credits, and, for a merge, the merged-away row and the ids of every row moved. Rows a
       merge dropped as duplicates stay dropped on undo. The film page's own Identify goes
       through the same audited path, still merging as it always has.
     - **The title identification replaces is kept as an alias, and the collection refresh
       resolves sheet titles against aliases too.** Without it #198's guard would stop
       working for every typo T9 fixes: the sheet still says "Peepiing Tom", no
       normalisation reaches "Peeping Tom", and the refresh would mint the typo again and hang
       the disc on it.
     - **A valuation taken before its film was identified falls due**, because the stored
       value was searched under the old title and no longer agrees with the film page's check
       (#209). Nothing falls due today; only identifications from now on trigger it.
     - **T7's second look now also reconsiders a disc left for having no year**, once its
       film has one. It judges the stored search results again; it does not search again.


### 2026-09-25 — Batch T9 live: the run, and what followed it

215. **T9 shipped (`4d16723`), and its live run applied Craig's approved plan once. 25 Sep,
     at his go.** Production serves `4d16723` with `db: ok`, and migration 038 is applied.

     - **The live run did what the report said.** 156 identified, 166 waiting on You →
       Identify films, 35 set aside (34 TV, 1 test row), 0 left alone and 0 failed, in four
       minutes. Every identified film now has a year. 120 replaced titles are kept as
       aliases; the other 36 already read as TMDB's title. There are 191 audit rows, one per
       film changed. **Nothing merged.** The 10 would-be merges wait for Craig with both
       films shown. One is "Kingsman", offered The King's Man (2021) first, though the 4K is
       probably Kingsman: The Secret Service. The films whose titles have better-known
       namesakes (Mr & Mrs Smith, The Ring, Mutiny on the Bounty, Lolita, Last Holiday, The
       Rookie) were each decided by the disc's shelf grouping, confirmed in TMDB's credits.
     - **Brave was counted once.** The run recorded the plan's 26 searches plus the 54 of the
       two dry runs never applied, 80 in all. After the day's spec batch the month stands at
       542 of 1,500.
     - **The second look settled 9 of the 18 queued discs of identified films.** All 9 were
       fetched and kept their specs; the year check sent none back. 4 had waited for having
       no year and 5 for "no UK page". The other 9 still wait, because the second look judges
       the stored results of a search made under the old title and never searches again.
       The same batch searched 148 discs nobody had searched before, 19 of them of
       identified films; 14 of those now have specs.
     - **The Disc specs queue grew from 136 to 197.** Of the 148 new searches, 63 were left
       for Craig, and 7 accepted pages failed the year check. 61 of the 197 are discs of
       films still waiting on Identify films, so identifying those first lets the next
       second look decide more. 7 are discs of TV series T9 set aside (Game of Thrones Season
       1, Blue Planet II); with no year, they always wait for Craig.
     - **Valuations.** Identifying 156 films made 133 films and formats due again (#214). The
       pass had only the 43 eBay calls left on 25 Sep after the first valuation's second day.
       It re-priced 41 (32 priced, 9 not), a net 9 more priced, taking the total to
       £22,951.01 (up £140.73). 92 stay due until the next run, which can start from 00:00 UTC
       on 26 Sep. Nothing schedules it.
     - **The browser check used #169's method.** The dev server ran with `VITE_SKIP_AUTH`
       against a scratch stub. The stub served the page's responses as the real routes
       produce them from production, read in a read-only transaction. At 375 px and 1280 px,
       reached from You, the page showed the overview, the first 20 waiting films with their
       candidates and merge warnings, and 20 recent identifications, each with Undo. There
       was no horizontal scroll. Nothing from the harness is in the tree.


### 2026-09-26 — T8 split, and discs searched again after identification

216. **Craig's answers of 26 Sep, on T9's report.**

     - **T8 is split.** T8a, price alerts and the deal scan, comes first. It uses the app's
       own eBay access, signs nobody in and stores no personal token. T8b, "Connect eBay"
       for Mark's watch and selling lists, follows once Craig has set up eBay sign-in and the
       encryption key (`OWNER-ACTIONS.md` 18). *Why:* only T8b needs the first personal token
       this app would hold (#142), and only T8b waits on Craig. T8a still has one owner step:
       its schedule is a Railway job, which Craig applies.
     - **A queued disc whose film was identified after its search is searched again, once
       (T10).** T7's second look judges stored results and never searches again (#213). A
       disc searched under a misspelt title therefore stays stuck, as 9 of the 18 queued
       discs of films T9 identified did (#215). About 70 discs qualify now or will as Craig
       works through Identify films: under £1 of Brave searches, inside the free credit.
     - **Order:** T10, then T8a, then the eBay checkpoint, then T8b. Effort: T10 high, T8a
       xhigh and T8b max, each open to overrule. Nothing starts before Craig's go on this
       plan.


### 2026-09-26 — Batch T10: discs searched again after identification

217. **T10 shipped (`db75229`, migration 039), and a batch run by hand proved it. 26 Sep, at
     Craig's go (#216).**

     - **Which discs.** A queued disc (waiting for Craig, without specs, not decided by him)
       whose film was identified after the disc was searched, and whose search words would
       now differ. Identification is the only thing that rewrites `last_tmdb_sync_utc` on a
       film that already exists. A merge rewrites the kept film's too, which is why the words
       must differ as well: the kept film's own discs were searched under its title already.
       A disc whose page failed its year check stays with Craig, as the second look leaves
       it, so no page is accepted anew that way.
     - **Once, without a flag.** The new search is later than the identification and uses
       the film's words, so neither condition holds afterwards. Identifying the film again,
       after an undo say, makes the disc eligible once more.
     - **First, and inside the budgets.** Discs searched again go before discs never
       searched, and count in the batch's 150 and the month's 1,500. The new search's
       candidates replace the old ones; a page the 10 Sep test used stays offered. Each batch
       records how many discs it searched again and how many the matcher then accepted
       (`spec_runs.searched_again`, `settled_again`).
     - **Only 5 discs qualified, not the ~70 #216 estimated.** The estimate counted every
       queued disc of a film identified or waiting to be. Most discs left from T9 had cleaned
       spreadsheet titles that already read as TMDB's, so a second search would send the same
       words. The 61 discs of films waiting on Identify films qualify only where
       identification changes the words.
     - **Live, 26 Sep: 148 Brave searches, the 5 first.** The Fellowship of the Ring got its
       specs. Dr. Strangelove's page was accepted, but Blu-ray.com answered 301 (moved), so it
       waits for the next batch. The other 3 now show Craig 2 or 3 UK editions, or no UK page,
       from the right title. In all, 82 discs gained specs, 347 of 1,250 have them, and the
       queue grew from 197 to 257 because 143 discs were searched for the first time. CI
       passed first time.
     - **Found, and not changed here:** the fetcher treats a 301 from Blu-ray.com as a failed
       load. A page whose address moved is tried in three batches and then sent back to
       Craig. Following a redirect is #110's ground, so it is a separate decision.


### 2026-09-26 — Batch T8a, eBay price alerts and the deal scan: the choices

218. **T8a is built on `feat/t8a-ebay-alerts`. Its merge waits for Craig's OK, because it
     declares a Railway job (`.railway/railway.ts`), and the schedule starts only with his
     config apply.** These are the choices made on his behalf, each open to overrule.

     - **The deal scan reads eBay's newest listings, not the films one by one.** Measured on
       26 Sep: about 200 new UK Blu-ray and 4K Buy It Now listings every two to three hours,
       so reading all of them costs a few calls a pass. Searching the ~1,300 films that
       could be bought better, one by one, would cost that many a pass and still see each
       film only now and then. A pass reads newest first back to where the last one stopped,
       ten pages at most; in a flood the older ones are skipped.
     - **A listing is a film only when the film's title opens the listing's title**, after at
       most four seller's words ("NEW", "4K UHD", a studio such as "Lionsgate"). The film
       page's matcher then judges it as it judges its own searches: sequels, subtitles, box
       sets, accessories and formats. Two catalogue films of one title make no match. *Why:*
       the matcher alone accepts a title anywhere, and "Up" is a word in thousands of
       listings.
     - **Which films:** those on the Wanted list, on any format unless it names one; and
       owned films, when the listing's format beats the best one on the shelf (Batch 22's
       rule). About 1,300 owned films qualify. A DVD is never a deal.
     - **"Well below" means 30% or more under the usual asking price, postage included.**
       The usual price is the film page's own median for the film on that format, compared
       within the listing's condition when three or more listings stand behind it, else the
       headline. It is kept for a fortnight. With fewer than three listings there is no
       yardstick and no deal.
     - **Finds go on the Deals page as "eBay", reading "with postage, usually £X", for three
       days.** Nothing re-checks them, so they expire rather than linger as sold listings.
     - **Pushes are in the `deals` category.** A target tells only the person who set it. A
       deal tells both people, as the Wanted list's price drops do: Wanted-list finds first,
       then the biggest discounts, **at most five deal pushes a person a day**. With ~1,300
       upgradeable films, more would be noise; the rest wait on the Deals page. Pushes go at
       the end of each pass, and quiet hours still hold.
     - **A listing target** starts from the listing's address (a bare number works; a short
       `ebay.us` link does not carry the number and is refused with directions). Buy It Now
       counts with postage. An auction's current bid counts alone, and the push offers the
       target as a maximum bid for eBay's own bidding (#203). Met once, then left alone
       until its target changes. One already at or under its target is saved as met,
       without a push.
     - **A saved search** is a film on a format: any UK Buy It Now copy at or under the
       target, postage included. Auctions are left out, because a week-early opening bid is
       not a price. It stays watching, and each listing is told once.
     - **The film page's panel sets a saved search; a listing is added by its address.** The
       criterion written on 26 Sep said a target could come from "a listing from the film
       page's eBay check". That check shows medians, not listings, so the premise was wrong.
       The film page instead has an alert panel for both people, since the check itself is
       an admin tool.
     - **The budget:** a pass every two hours at twenty past, within 500 eBay calls a UTC day
       (10%), beside the valuation's 750. One pass at a time; a pass silent for 30 minutes is
       abandoned.
     - **Each person sees only their own alerts**, and both can set them. Price alerts sits in
       the Explore group and is always shown, since it is where the first alert is set.
     - **A tapped push that links off the app opens in its own window.** The service worker
       used to steer the app's window to any link, which for an eBay listing would replace
       the app.
     - **A merge carries saved searches to the kept film** and drops a duplicate, as it does
       Wanted rows (#214). An undo moves them back.
     - **Checked live on 26 Sep:** the newest-first search with its filters, one listing by
       number, and a listing number eBay does not have, which answers 404 (error 11003) and
       marks a target ended. A listing that has ended is taken to answer the same, or to show
       a past end date or no stock, and each of those ends the target too.
     - **The sidebar grows from seven to eight** for someone who is not an admin, with Price
       alerts always shown. The navigation test pinned seven and now pins eight, with the
       reason. This is Craig's to overrule: the alternative hides it until the first alert,
       which leaves only the film page's panel as a way in.
     - **The browser check** used #169's method, as Mark, at 375 px: the Price alerts page and
       its form, the film page's panel (film data captured read-only from production through
       the real routes), the Deals card and the You page. **It found a Deals bug older than
       T8a:** a card was as wide as its longest title, so on a phone its right side was cut
       off. No deal has ever been stored, so nobody had seen it; an eBay title is 80
       characters. Fixed with `min-w-0` on the card.
     - **A dry pass against live eBay and the real catalogue, writing nothing (26 Sep, the
       previous six hours):** 859 new UK Blu-ray and 4K listings in 5 pages; 21 were a Wanted
       film or an upgrade (all upgrades, as none of the 8 Wanted films was listed); 2 were
       deals: *When Harry Met Sally...* on 4K at £16.00 against a usual £29.99, and *Batman v
       Superman* on 4K at £27.99 against £39.99. 25 eBay calls. At that rate a day brings about
       eight finds, which the cap of five pushes a person keeps from being noise.
     - **Not yet seen live:** a scheduled pass (it needs the apply) and a push on a phone
       (Mark's notifications are off, `OWNER-ACTIONS.md` 16b).
     - **Craig said OK to merge on 26 Sep, and chose to keep Price alerts always shown.** It
       shipped as `e2142b7`; migration 040 is applied.
     - **The first scheduled pass, 12:21 UTC on 26 Sep, after Craig's config apply:** 15 eBay
       calls, 363 new listings, 13 upgrades given a usual price, and 3 deals, 32% to 40% under
       it. The 3 pushes reached Craig; Mark's were suppressed, as he has no device registered.


### 2026-09-26 — Batch U1: Blu-ray.com pages that have moved

219. **A moved Blu-ray.com page is followed once, and only to the same release. Built 26 Sep
     on `feat/u1-moved-bluray-pages`, at Craig's go on Group U's first step.** Until now a
     redirect counted as a failed load, so a page whose address changed (Dr. Strangelove's,
     accepted on 26 Sep, #217) was tried in three batches and then sent back to Craig.

     - **What a redirect does now.** A `301`, `302`, `303`, `307` or `308` is read, not
       followed by the HTTP client (`follow_redirects` stays off). Its address is judged by
       #110's release-page predicate **and must carry the same release number**: Blu-ray.com
       renames a release by changing the name in `/movies/<name>/<number>/` and keeping the
       number. Only then is one more request made, and only once; a second redirect is not
       followed. The disc's accepted page and its specs' source become the new address, in
       the stored form (`https://www.blu-ray.com/movies/<name>/<number>/`).
     - **Why this stays inside #110.** #110 accepts requests for exact release pages,
       sequential and spaced, and nothing else. The one extra request is for exactly such a
       page: the same release the disc was matched to, at the address the site now gives it,
       which the fetcher would have requested directly had the search seen the new name. It
       is checked by the same predicate before it is sent, it waits the same five seconds as
       any request, and a `403` or `429` to it halts the whole integration as the first
       request's would. Nothing new becomes reachable: not the search routes, not another
       release, not another site, not images or scripts, and no redirect is ever followed
       blind. #110's own words, "exact release URLs" and "evade an access control", are met
       rather than stretched: the address is exact, and a site that sends a page elsewhere
       is not followed there.
     - **Anywhere else goes straight back to Craig**, at once rather than after three
       batches, with the address it pointed to in the note; that address is never
       requested. Five in a row stop the batch, as five failed loads do, so a site sending
       every page to a sign-in or CAPTCHA page costs five discs rather than a batch. That is
       not a halt, since #110 names `403` and `429`; the notes show Craig where the pages
       went, and the Halt button is his.
     - **What is counted.** The integration's fetch count still counts pages read, so a
       followed move adds one, and a batch's `fetched` counts the page once. A move sent
       elsewhere counts in the batch's `sent_back`.
     - **The same rule holds for the admin's `POST /specs/fetch`**, which shares the fetcher:
       a page that moved is stored at its new address, and one sent elsewhere is reported as
       failed with the reason.
     - **Tests:** which moves are followed (every redirect status, a relative address,
       another release, a search route, a sign-in page, another site), without a request;
       and against Postgres in CI, a renamed page settling in one batch, Craig's own page
       kept at its new address, one sent elsewhere going straight back, a `429` from the new
       address halting everything, the five-second spacing before the second request and
       the next disc's, a second redirect not followed, and five in a row stopping a batch.
     - **Shipped as `cb1111f` on 26 Sep, and proved live the same day.** Local gate and CI
       green first time. A batch run by hand at 14:35 UTC settled Dr. Strangelove's disc at
       14:37: its accepted page answered `301` to a new name for release 117642, the fetcher
       followed it five seconds later, and the disc's page and its specs' source are now the
       new address (region-free, 1080p, Sony Pictures). It was the only page in the batch
       that had moved. The batch: 148 Brave searches, 88 accepted, 89 pages fetched, 83 with
       specs, 6 sent back (all the year check), no failures. 430 of 1,250 discs have specs,
       323 wait for Craig, and Brave stands at 838 of the month's 1,500.
     - **The first scheduled batches, 27 and 28 Sep** (checked read-only on 28 Sep). 27 Sep,
       02:02–02:13 UTC: 148 searched, 93 accepted and 55 queued for Craig, 93 pages fetched,
       91 given specs, 2 sent back by the year check, no failed loads; it stopped at its
       150-search cap. No page had moved, so nothing was followed or refused; 15 of the discs
       it settled now carry an edition (#220). 28 Sep, 02:02–02:03: stopped after 14 discs
       (9 given specs, 2 editions) because Brave answered `402`, payment required. Its free
       monthly credit, about 1,000 searches, was spent at 1,005 by the app's count; the app's
       own ceiling is 1,500. Every batch stops at its first search until the credit renews or
       Craig raises the spending limit, and nothing is charged meanwhile.


### 2026-09-26 — Batch U2: each copy's edition

220. **Each copy can hold an edition, filled from its Blu-ray.com page only where that page
     is certainly the copy. Built 26 Sep on `feat/u2-copy-editions`, at Craig's go on U1 →
     U2, which included his yes to the new column. Replaces `OWNER-ACTIONS.md` 12.** These
     are the choices made on his behalf, each open to overrule.

     - **The column.** `collection_items.edition` (migration 041): free text, nullable, 100
       characters, like the Wanted list's `preferred_edition`. Set and corrected on the copy
       form, for a new disc and an old one; a blank one is no edition. Changes are in the
       copy's history like any other field.
     - **An edit that leaves it out keeps it.** Every other field on the edit body is a full
       replacement (Batch 8), but a client built before editions existed (an app cached on a
       phone, an edit queued offline) never sends one, and must not clear it.
     - **Which pages are certainly the copy.** Craig chose it from the list, or pasted it; or
       the search found exactly one UK edition of the film on that format, by the verdicts
       stored at the time and by today's matcher alike, and no result whose title was cut off
       before its country (such a result could be a second UK edition: "I, Robot Blu-ray
       (Zavvi Exclusive SteelBook ..." was one). **The plain release among several UK
       editions (#212) gives none:** it is a sound bet for specs and no evidence of which box
       is on the shelf.
     - **The name comes from the page's title as the search saw it**, the only name stored.
       Blu-ray.com brackets everything that is not the film's name, so only the parts that
       name an edition are kept: an edition, cut, package, shop exclusive or publisher's line
       ("SteelBook", "Extended Cut", "HMV Exclusive", "Masters of Cinema"). Alternative titles
       ("MIB", "Twelve Angry Men"), packs of formats ("Triple Play", "Combi Pack"), a studio's
       brand ("PIXAR") and "Standard Edition" give none. Several parts are joined with " · ";
       a name longer than the column is left out rather than cut short.
     - **Two cases give no name, and the edition stays blank for Craig:** a page that has
       moved since the search (U1, #219), since its old name may no longer be its name; and
       a page Craig pasted that the search never offered. Nothing is read from the page
       itself: no real page's title markup has been captured, and fetching one to learn it
       would be a request #110's batches do not need.
     - **When.** A spec batch fills a disc's edition as it settles it, and never over one
       already there. A one-off script (`python -m src.scripts.fill_editions`, a read-only
       dry run unless `--apply`) fills the discs settled before editions existed. Nothing
       re-fills later, so an edition Craig clears stays cleared.
     - **Browsing.** Each film in the archive list carries `editions`: the distinct editions
       of its owned copies, alphabetical, read for the whole page in one grouped query as its
       shelves are, never one query per film. The film page's detail carries it too, and each
       copy its own `edition`. The zod schemas default both, so a list or a copy cached
       offline before editions existed still parses. The grid card shows editions under the
       shelf; the list view after the shelf on a phone and under the title on a desktop; the
       compact view after the shelf; the film page leads each copy's card with its edition.
     - **"Forget everything from Blu-ray.com" takes the editions it wrote** (#110: all derived
       data can be removed): one equal to what the disc's page names goes, one Craig typed or
       corrected stays.
     - **"Collector edition" is now "Sub-category", in three places** (the copy form, the
       film page, the history). The field is the spreadsheet's "Sub Category", and it holds
       groupings, not editions: "Clint Eastwood" on 64 discs, "Hitchcock" on 30, "The James
       Bond Collection Box Set" on 20. Beside a real Edition field the old label would have
       invited editions into the wrong box. The two tests that pinned the old label now pin
       the new one; the film page's test fixture had put "Criterion Collection" in that field
       and now puts it in the edition. Craig's to overrule.
     - **The dry run, read-only against production before the merge:** of 430 settled discs
       (all chosen by the matcher; none by Craig yet), 233 are certainly the copy and 83 of
       those name an edition; the other 150 name none, most being plain releases. 197 are
       not certain (the plain one among several UK editions, or a result cut short).
     - **The browser check used #169's method**, with the archive list, a film page and its
       copy form captured read-only from production through main's own routes, and the 83
       editions the backfill would write added. At 375 px and 1,280 px: the grid card, the
       list and compact views and the film page's copy card showed the edition, and the copy
       form held it beside the relabelled Sub-category. No horizontal scroll, no parse errors.
       It found one thing, fixed: the Sub-category placeholder ran off a phone's field.
     - **Shipped as `52fcced` on 26 Sep; migration 041 applied.** Local gate and CI green
       first time (1,593 API tests against Postgres). **The backfill wrote 83 editions**, all
       to copies whose page was the one UK edition the search found (none chosen or pasted by
       Craig yet), one copy per film, and identical, id for id, to the dry run made before
       the merge: HMV Exclusive 17, Masters of Cinema 10, Vintage Classics 10, SteelBook 8,
       Zavvi Exclusive SteelBook 4, Arrow Academy 3, and 31 others. Read through the real
       list route afterwards: 83 of 1,866 films carry editions, and the list takes 6 queries
       for the whole catalogue, as for a page of 20.
     - **Craig kept "Sub-category" on 26 Sep**, after the merge. The live web app serves U2's
       build: the copy form and film page carry the Edition field and the new label.


### 2026-09-26 — Batch U3: the assistant button, `/debug`, the brand files

221. **Craig's three picks, built: the assistant moves into the top bar, `/debug` exists in
     development builds only, and the third-party brand images are untracked and ignored
     (pick B). Built 26 Sep on `feat/u3-assistant-debug-brand`. Closes `OWNER-ACTIONS.md`
     11, 13 and 15.** The choices made on his behalf, each open to overrule:

     - **The assistant (11).** No floating button anywhere. Below 1,024 px the top bar
       carries a robot icon beside the person's initial, 44 px to tap on a touch screen, on
       every page of the shell: the chat itself (marked as the current page) and a movie night
       (where the floating button had to hide) included. On a desktop, whose top bar has no
       initial, the same link sits between Commands and "Add a disc", labelled "Assistant"
       from 1,280 px, and the sidebar keeps its entry. *Why a desktop link too:* the floating
       button floated there as well, and the pick was that it goes. The five bottom tabs stay
       five (#201); the You page still lists the assistant.
     - **`/debug` (13).** Its route, its page and its title sit behind `import.meta.env.DEV`.
       `production-build.test.ts` builds the app for production as Vercel does and reads
       every script it ships: no `/debug` route and none of the page's words. The live bundle
       before U3 had both. In development the page still renders, and its button still throws
       "This is your first error!", uncaught, which is where Sentry's global handler reports
       it from.
     - **The premise about `VITE_SKIP_AUTH` was wrong, and is now true.** No test proved the
       sign-in bypass compiled out; a comment said so. The same test now proves it, and had to
       be built with care: built *without* the flag, the bypass compiles away even with its
       guard deleted (its condition becomes `undefined === 'true'`), so a check would prove
       nothing. The test builds **with the flag on**, as a stray variable on a deployment
       would, and checks that the sign-in check's two panels survive; with the bypass compiled
       in, its early `return` makes them unreachable and the bundler drops them. Deleting
       either guard fails the test (both tried). It adds about 18 seconds to the web tests.
     - **The brand files (15), pick B.** 25 files untracked with `git rm --cached`: the 18
       photographs and stills in `docs/brand/source-images/`, the six film posters in
       `logo-system/concepts/catalogue-frame-v2/sources/`, and that concept's
       `poster-source-grid.png`. They are on disk, unchanged (checksums compared), and in
       history before U3; nothing was rewritten. `.gitignore` covers those folders, every
       `concepts/*/sources/`, and any JPEG under `docs/brand/`, the form a photograph arrives
       in. The brand tests fail if one is tracked again (a forced add was tried), pin the
       generator and every master it reads as tracked, and compare every file in
       `apps/web/public/brand/` with its tracked source byte for byte: `brand-sync --check`,
       now in CI. `docs/brand/` is 40 MB in the tree, from 56 MB.
     - **The merge does not check out `main`.** `main` before U3 tracks the 25 images, so
       `git checkout main && git merge --ff-only` would have deleted them from the disk as it
       untracked them. `main` was fast-forwarded without being checked out, which is the same
       merge. The same trap waits in any checkout that moves from a commit before U3 to one
       after: the images leave that working tree, and history still has them.
     - **What a clean clone rebuilds** (sharp 0.35.4). The generator ran on the tree as
       committed, with none of the 25 present: every SVG byte for byte, 38 of its 42 PNGs pixel
       for pixel, and the other four, the 180 and 192 px resamples, within 2 of 255 levels, a
       newer image library's rounding. The two photographic heroes in `apps/web/public/brand/`
       cannot be rebuilt: one builder reads `source-images/`, the other was never committed.
     - **Not decided: 36 tracked images built from stills or posters.** Pick B named the
       third-party images; these are made from them, so they stay tracked for Craig's call:
       the personalised poster edition (`stack-family/personalised-poster-*`, 5 files, and
       `identity-overview.png`, which shows it); the concept master it is built from,
       `concepts/poster-stack-v2/poster-stack-actual-posters-v1.png`, which the generator
       reads, with its three small sizes, comparison and small-size test; the same set for the
       catalogue frame (`catalogue-frame-actual-posters-v1.png`); the ten photographic heroes
       in `logo-system/` and the older photographic social card in `responsive/`; and the three
       photo-logo concepts at the top of `docs/brand/`. **Four of them ship:**
       `apps/web/public/brand/hero-photo-five-v3.png` and `hero-photo-v3.png` (no page uses
       either) and `personalised-poster-icon-{512,1024}.png` (the onboarding welcome). The
       live site serves all four to anyone, signed in or not; the repository being private
       does not cover them.
     - **The browser check** used #169's method, as Craig at 375 px on a touch screen, with
       every read captured read-only from production through main's own routes: Settings'
       three tabs, Price alerts, Identify films, the Archive's grid, list and compact views,
       and a film page's four tabs. A script scrolled each control into view and hit-tested
       it, about 450 in all: nothing sits under anything, the bottom tabs are the only fixed
       layer left, no page scrolls sideways, and each Archive view's last film ends 93 px clear
       of the tabs. It found two older faults, both fixed with a test: in Settings every switch
       that was on drew its knob 18 px past its track (no left anchor, so it started where the
       button centres its content); and the film page's tabs shrank below their labels on a
       touch screen, because `touch-target`'s 44 px minimum width replaces a flex item's
       automatic one, so the copy count spilled onto "Overview". The top bar was checked at 768
       and 1,280 px too. *Caveat:* the browser pane was hidden, which stops resize observers,
       scroll events and screenshots, so the Archive's rows were settled by calling the
       grid's own measure, and no screenshots were taken.


### 2026-09-28 — Craig's answers on Group U

222. **Craig's answers on 28 Sep to Group U's open calls.**

     - **U4 re-prices every fortnight, not daily.** His words: "repricing bi weekly is
       enough", read as every two weeks. A price still falls due 30 days after it was taken;
       the schedule sets how soon after that it is re-priced. The job runs at 04:00 UTC on the
       1st, 2nd, 15th and 16th: two mornings a fortnight, because a day's eBay share (750
       calls) prices about half of the ~1,450 films and formats, and the whole collection
       was priced within three days, so it falls due together. U4's own entry records the build.
     - **21 goes, and starts itself** once the seventh scheduled scrape is in (30 Sep, 03:00
       UTC): a one-off scheduled session on 30 Sep checks `scrape_runs` before building.
     - **Owner item 14 is closed.** The before/after screenshots would record a navigation
       T3 replaced (#201).
     - **The 36 tracked images built from stills or posters stay for now** (#221), the four
       the live site serves included.


### 2026-09-28 — Batch U4: the collection re-priced on its own

223. **A `cron-values` job re-prices the collection every fortnight, on two mornings. Built
     28 Sep on `feat/u4-fortnightly-revaluation` at Craig's yes (#222). The merge waits for
     his OK, because it declares a Railway job, and his `config apply` starts it.**

     - **What it runs:** `python -m src.scripts.value_collection`, the Home button's own run.
       It prices every film and format whose price is 30 days old, within the valuation's 750
       of eBay's 5,000 calls a day, and spends nothing when nothing is due. The valuation
       itself is unchanged.
     - **When:** 04:00 UTC on the 1st, 2nd, 15th and 16th. The collection was priced on 24–26
       Sep, so it falls due on 24–26 Oct and the first run with work is 1 Nov: about 750 that
       morning and the rest on the 2nd. One morning a fortnight would leave half the
       collection two more weeks. After that each price is replaced at the first window after
       its 30 days, so it is 30 to about 45 days old when it goes. **Update values** on Home
       still re-prices whatever is due, at any time.
     - **Why 04:00:** after the spec batch (02:00) and the shop check (03:00), and clear of
       `cron-ebay` at twenty past. The valuation's 750 and `cron-ebay`'s 500 are separate
       slices of eBay's 5,000.
     - **Its environment:** `cronDefaults` (the database and the push keys) and the eBay keyset
       by reference from `api`, as `cron-ebay` has it; `NEVER` restarts. Without the keys it
       exits 1 and says so, so a job left without them shows red.
     - **Tests:** the declaration (schedule, command, keys by reference, and listed in the
       project's resources, since a service left out is never created), and a launch with the
       job's environment and no eBay keys, which passes the imports that broke every job in
       #204 and exits 1 with its message.
     - **What the apply should show:** one service to add, `cron-values`, and nothing to
       destroy. Nothing runs on a schedule until then.
     - **Shipped as `3974733` on 28 Sep and applied the same evening, at Craig's word** ("merge
       and run those commands"). The agent wrote `config plan` to a pinned plan and read it: 1 to
       add (`cron-values`), 1 to change (`api`'s restart policy, the line Railway has shown since
       26 Sep), 0 to destroy, not destructive, every secret by reference, built from `main`.
       It then applied exactly that plan at 21:23 UTC; a plan afterwards has nothing to add.
       Production serves `3974733` with `db: ok`. The first scheduled run is 04:00 UTC on 1 Oct,
       with nothing due yet; the first with work is 1 Nov.



### 2026-09-30 — Batch 22b: retailer sale pages that work

224. **What each enabled shop's sale page now does, and why Arrow and Powerhouse stay out.**
     Craig's choice on 28 Sep, with his pick for Zavvi on 30 Sep. Owner item 1e.

     - **Zavvi reads its "2 for £30 4K" listing** (`/c/offers/2-for-30-4k/`). `/sale.list`
       404s. The flash-deals film page the 13 Sep notes named had become a landing page of two
       carousels, six discs, five of them already owned, and the same six 10 hours
       later. Craig chose to read the two listings it leads to and take the larger: this
       one, 169 discs over seven pages, twelve on the page as served, each with its own
       price and RRP. The other ("Awards Winners") held two. The feed stores each disc's
       price against its RRP; the multibuy itself is not stored. `was` reads THG's tagged RRP
       span; Batch 22's selector matched nothing on any Zavvi page.
     - **Second Sight reads the first page of its sale collection.** `was` reads Dawn's
       struck-through compare-at price, which Batch 22's selector never reached: it read the
       card's own price twice. On 28 Sep one card of sixteen was discounted (Dog Soldiers 4K,
       £24.99 → £17.99); the collection runs to five pages, and only the first is read.
     - **Both are marked verified** against trimmed copies of the pages, captured read-only
       with the scraper's own fetcher and User-Agent: 5 requests in all, at least 6 seconds
       apart, every one answered 200, no bot wall.
     - **101 Films is as it was:** right, with nothing on sale on 13 Sep. Its sale cards
       would have failed the same-site guard, though (#225), which is now fixed.
     - **Arrow and Powerhouse stay out.** Their offers are bundles ("2 for £40", "3 for 20%
       off") with no discounted price for one disc, and the feed holds one disc's price
       against its previous price. No bundle extraction is built (Craig, 28 Sep). Their
       configs, and 101 Films', are pinned by a test, so a change is a decision.
     - **What a check would report today**, computed in-process from the captures against
       the real collection, read-only and with no live request: 5 deals from 2 shops, 7
       skipped as already owned (Zavvi 12 found, 4 kept, 7 owned, 1 at a single price;
       Second Sight 16 found, 1 kept, 15 at a single price). §5.9's "≥ 20 rows from ≥ 3
       retailers" is not reachable from these two first pages, and 101 Films is the only
       possible third shop.
     - **The button**, "Check sale pages" on /retailers, admin-only like the page and the
       endpoint: a dry run showing the three numbers and each shop's found, kept and reasons;
       "Save deals" appears only after a check and asks the shops again, so what is saved is
       what the pages show then. First on the page, so it is in reach on a phone.
     - **Shipped as `eb51568` on 30 Sep**, after a red CI dependency audit (PyJWT's advisories,
       published after 28 Sep) was fixed on its own branch first (`6a8197b`). Production serves
       it with `db: ok`, and its retailer rows carry this configuration: apply-built-ins at
       13:44 UTC changed three values (Zavvi's sale page and `was`, Second Sight's `was`), none
       of them set by hand.

225. **Three faults in Batch 22's pipeline stood between these pages and a deal, and each was
     fixed where it lives, none by loosening a check.** `check_page_shape` is unchanged.

     - **The same-site guard was handed a URL where it expected a host.** The deals runner
       (and §5.4's Test button) passed the retailer's whole `base_url`; with no `www.` the
       scheme stayed glued to the first label, so every one of Second Sight's and 101 Films'
       own listings failed. `_same_site` now reads a host or a URL, and the runner passes a
       host as the price runner does. Another `.co.uk` shop is still refused.
     - **A card at a single price was kept as a deal with no discount.** Fifteen of Second
       Sight's sixteen would have counted towards "≥ 20 rows". Such a card is now counted as
       not discounted, apart from `rejected`, which stays a failed check (#125's lesson). A
       page where no card has a `was` is still refused whole, a `was` no higher than the price
       is still rejected, and a card with no price at all is still rejected. The first few
       rejected cards' reasons now reach the screen.
     - **The film matcher narrowed on the single longest word and ignored years.** A shop's
       word ("includes", "anniversary", "download") hid Spectre, The Deer Hunter and The
       Mummy, so an owned copy was not skipped. It now tries every word a title could hold and
       keeps the best match. And "The Mummy (2017)" matched the 1999 film, owned on Blu-ray,
       so it came through as an upgrade while the 2017 film sits on the shelf in 4K: a year in
       brackets now rules out a film of a different known year. Only bracketed years count,
       because "2001", "Blade Runner 2049" and "1917" are titles.

226. **#153's premise was an artifact, and one Batch 22 test asserted a broken selector.**

     - #153 found that Zavvi's `product-title` "is a heading, not a link". It is a link. The
       test helper merged the whole sale-page entry, whose `url` is the page's address, over
       the card's `url` selector; an address matches nothing, so the anchor fallback ran.
       The fallback stays, for a theme whose title is not a link, with a test of its own. The
       merge now has one definition, `applied_scraper_config`, used by `apply-built-ins` and
       by the tests, so they cannot drift again.
     - `test_a_page_where_no_card_has_a_was_price_is_refused` was fired by the Zavvi search
       fixture "because its cards carry no struck-through price". Its first card carries an
       RRP, which Batch 22's selector could not see. The test now fires on the three real
       sale captures with Batch 22's selectors, the 13 Sep refusal reproduced; a new one pins
       what the search fixture really holds. Changing a test's expectation is a decision to
       report, and this is that report.


### 2026-09-30 — Craig's answers on 22b's report

227. **Craig's answers of 30 Sep, and the eBay values they needed.**

     - **§5.9 does not count as met with two shops.** It stays open; it is also short of 20
       deals, so the shop count is not the deciding question yet.
     - **The sale-page check reads more than one page (22c).** Written into the ledger with
       its criteria; it builds at his go, after 20b, because it adds requests to the same
       shops that answered `429`.
     - **The `429`s get a batch (20b).** Written with its criteria. Its first step is the
       diagnosis, and its first evidence is the 1 Oct 03:00 UTC check.
     - **Batch 21's third multi-shop item: the agent adds wants that two shops will
       match.** Added that evening through the app's own route: **Bad Lieutenant (1992) in
       4K**, an upgrade on the owned Blu-ray (101 Films' own 4K plus Zavvi, the pattern of
       Castle Freak), and **Dog Soldiers (2002) in 4K**, not catalogued before (Second Sight's
       own 4K plus Zavvi, the pattern of Dead Man's Shoes). No price limit, so no alerts. Both
       were chosen from evidence rather than guessed: the only pairs that have ever produced
       two shops' prices are a boutique label's release that Zavvi also sells.
     - **eBay sign-in (owner item 18) gets its values now, before T8b is built,** because
       Craig is setting it up. The RuName returns to web routes
       (`/settings/ebay/connected`, `/settings/ebay/declined` on `mcu-app-fawn.vercel.app`,
       the only origin the API accepts), so the page receiving eBay's code already holds the
       person's session. `EBAY_RUNAME` and `EBAY_TOKEN_KEY` (32 random bytes, base64) go on
       `api`; T8b declares both with `preserve()`, since an undeclared variable is deleted
       by the next apply (#124). The privacy-policy page eBay asks for is T8b's to add. No
       eBay password is ever given to the app or an agent.


### 2026-09-30 — the 30 Sep snags, and Craig's answers

228. **Craig's answers of 30 Sep on his nine snags** (`docs/owner-snags-2026-09-30.md`), and
     the plan they give: Group V in `docs/phase-batches.md`, **proposed, not approved.** He
     asked for the full plan to be reconciled before anything goes further.

     - **Sold prices stay out of reach, signed in or not.** A sign-in gives an app one
       person's own account: T8b's gets Mark's watch list and his selling list, his own sold
       items included. Market-wide sold prices are only in Marketplace Insights, which eBay
       grants to approved apps and has closed to new ones (#16, #126); no person's sign-in
       changes what the app is allowed. Reading eBay's sold listings from the website with
       someone's account is ruled out by #203 and by eBay's terms. The app links to eBay's own
       sold listings instead, which open in the person's browser (V8).
     - **The collection's value: a trial first** (V6). It prices a sample from live bids and
       saves nothing; blend or bids only is his pick after its report (V7).
     - **The Deals "usual" price becomes an average of eBay's figure and the shops' prices**
       (V8). He asked for eBay's sold prices in it; eBay's part is V7's figure instead. The app
       holds shop prices only for Wanted films, so for other films the figure is eBay's alone,
       and the card says which.
     - **Loans is always listed, for Mark and Craig.** Supersedes #154 for Loans only; Box
       sets, Collections and Deals still hide while empty. Lending stays admin-only (V2).
     - **Movie night keeps the list and drops the swipe deck.** Retires Phase 8.4's
       "swipe-like UI" and #207's arrow-key rule; #157's hidden votes stand (V3).
     - **"Craig's house" becomes a section**, one place without shelves, its discs counted
       like any other in the value, the stats and "already owned" ("Craig's house is fine").
       The last two points were proposed to him and taken as accepted (V4).
     - **Reviews: all three options**, found with Brave (#202): links, Brave's one-line
       description, and the review's scores (V9, V10). **The scores widen #110** to one more
       thing: Blu-ray.com's own review scores for a release, read from an exact page address.
       Everything else in #110 is unchanged: exact addresses only, no search routes,
       sequential and paced requests, a 403 or 429 halts the integration, and every stored
       row names its source so it can be removed. Taken from "All" after he was told the
       scores need this; open to overrule. **AVForums' scores wait on reading its terms**,
       which this session could not reach.
     - **Highlights: a mix of all**: top rated, most rewatched, most valuable, and best
       reviewed once V10 brings scores (V5).

     *Found on the way, and V1's reason:* the top bar has had no background since 10 Sep
     (`9afc173`). `bg-background/94` names an opacity step Tailwind 3 does not have, so the
     class is never built; 20 classes in 10 files share the fault. Proved by building the
     stylesheet with the app's own config and Tailwind 3.4.19.

229. **The plan's shape, at Craig's word (30 Sep): six sittings, two merges, and his steps
     inside the batches.** "Just write into the plan, including model and thinking effort for
     each batch." Group V in `docs/phase-batches.md` carries it; nothing starts before his go.

     - **His three steps move into the batches** rather than coming first. The bid trial and
       his pick happen inside sitting 2, once V6 is live. Allowing blu-ray.com and
       avforums.com starts V9, which asks for a higher Brave limit only if the month's credit
       has run out by then.
     - **Two merges, his choice, as U5 into U3:** V2 into V1, since both change the top bar and
       one browser check covers them; V10 into V9, since with his steps inside nothing
       separates them and they build one feature on one set of data. V2 and V10 are retired
       names.
     - **Six sittings plus 21:** V1 → V3 → V4 → V5; V6 → his pick → V7 → V8; V9; 20b → 22c;
       T8b; 38 last. Each batch keeps its own close-out. 21 still starts itself.
     - **Each batch's model and effort are in Group V**, named by the ledger's two model tiers:
       the models on Group U's row and on Batch 21's row.
     - **Open before sitting 1: how a batch lands from a cloud session.** CI runs only for
       `main`, `feat/**`, `fix/**`, `chore/**` and pull requests, and a cloud session may push
       only its own `claude/…` branch. Proposed: a pull request per batch, merged when CI is
       green. The post-merge health check needs `api-production-a8fe.up.railway.app`, which
       the 30 Sep session could not reach.

230. **Craig's go, 30 Sep: an overnight run, one pull request per batch.** "Yes you can do per
     batch" (a pull request per batch, merged when CI is green), then "write a prompt to run
     these batches in order overnight. I want to wake up to them being complete."

     - **How a batch lands from a cloud session:** its own `feat/` (or `fix/`) branch from
       `main`, a pull request, CI green, then the session merges it with a merge commit, so
       the batch's small commits stay in `main`'s history and the merge commit is what
       deploys. It then verifies production and lands the close-out's docs through a second
       pull request, as `phase-closeout.md` does with a push. Answers #229's open question.
     - **The overnight run is V1 → V3 → V4 → V5 → V6.** The two things it needed first, fixing
       `main`'s red and merging the plan, were done that evening in the planning session at
       Craig's word ("can we commit and merge this to main"): the fix as #4, then the plan with
       the run's prompt, `docs/group-v-overnight.md`, through its own pull request. **Not in it, and why:** V7 and V8 wait on
       Craig's trial run and pick (V6 builds the trial; the run is his, as #228 says); V9
       starts with live requests to two outside sites, which `group-start.md` keeps out of an
       unattended run, and with his network step; 20b and 22c wait on his go after the 1 Oct
       03:00 UTC check, whose results a cloud session cannot read without database access;
       21 starts itself; T8b waits on owner item 18; 38 is last.
     - **`main` was red when the run was written.** The 19:26 UTC run on `8e4c6a2` failed the
       dependency audit: `urllib3` 2.7.0 carries CVE-2026-97687, -97688 and -97689, fixed in
       2.8.0. As with PyJWT that morning (`6a8197b`), it was fixed on its own `fix/` branch and
       closed out before any batch (#4). `uv pip compile … --upgrade-package urllib3` on both locks
       moves `urllib3` alone, checked on 30 Sep.
     - **A cloud session can run the whole gate.** On 30 Sep: the locked Python dependencies
       and the pnpm workspace installed; with a throwaway local Postgres 16 the API suite ran
       **1,634 passed, none skipped**, and `upgrade head` → `downgrade base` → `upgrade head`
       ran clean; the web and shared checks passed on the container's Node 22 (the engines
       floor is 20.18). CI's Postgres 17 and Node 20 stay the authority. Gotcha 15's "no local
       Postgres" holds on Craig's Mac, not in a cloud container.
     - **The one step before the run is Craig's:** allowing
       `api-production-a8fe.up.railway.app` in the cloud environment's network settings, so
       the run can confirm each deploy. Without it the run stops before its first merge.

### 2026-09-30 — Group V, batch V1

231. **V1's choices: a real-API browser rig, `nav/sections` left alone, and one rule for "back".**

     - **The browser check ran the real API, not a stub.** #169's method with one change: the
       Vite dev server talked to the app's own FastAPI, started in the session against a
       throwaway local Postgres 16 (`mcu_browser`) migrated to head and seeded with 14 films,
       their discs, 3 shop deals and a movie night, and both people given a rig-only PIN. The
       pages then parse real responses from real queries, and the sign-in is real, so no
       `VITE_SKIP_AUTH`. It needs no credential and sends nothing to a third party: the API ran
       with no TMDB, eBay, Brave or Anthropic keys. The rig (seed script, launcher, Playwright
       script) lives in the session scratchpad; only the gitignored `apps/web/.env.local`
       touched the checkout, and it is deleted after the run. The login limit (5 per 15 minutes)
       is durable in Postgres, so the rig clears `rate_limit_counters` in its own database
       before each sign-in.
     - **The API still counts loans in `nav/sections`**, though nothing reads that count now
       that Loans is always listed (#228). Dropping the field would make an older web build
       fail to parse the response in the minutes when Vercel and Railway have deployed
       different commits. A later change can remove it with its schema, once.
     - **"Back" is one hook, `useGoBack`**, shared by the phone's top bar and the film page, so
       the two controls cannot disagree: through history when the app has some, and otherwise
       to a fallback (You for a page You lists, else the parent; the Archive for a film).
       React Router's `default` location key is the test for "no history".

### 2026-09-30 — Group V, batch V3

232. **V3: taking a vote back is a vote of `false`, and the push names the shortlist.**

     - **No new endpoint for "un-add".** `record_vote` already replaces a person's vote on a
       suggestion, so Added → Add sends `liked: false`, and the film reads "Add" again. A
       `false` vote was the deck's Skip; on the list it simply means "not added", which is the
       only thing a match reads. A match is still announced once: `announced_at_utc` is set on
       the first, so a take-back and re-add does not announce it again (checked on the rig with
       two people, #231).
     - **The one server string that described the deck changed.** The push that sends a night
       said "N films to swipe" ("1 films" for one); it says "N films on the shortlist" now.
       V3's criterion "the API does not change" is about the vote: no endpoint, schema or
       vote logic moved. Comments on the server that still say "swipe" were left as the history they are.
     - **Several films can be open at once.** Choosing means comparing (the snag's own
       argument for the list), so opening one film's details does not close another's.

### 2026-09-30 — Group V, batch V4

233. **V4: Craig's house, and how a CHECK with an apostrophe is written and proved.**

     - **Names inside a CHECK are SQL literals, quotes doubled.** Migration 042 carries its own
       `_literal()`; 007's `_check_clause` pasted names inside quotes and stays as it was, since
       its names have none. Any later migration that writes the vocabulary into SQL should copy
       042's, not 007's.
     - **The downgrade is proved against a real row, not only an empty schema.** The test runs
       042's `downgrade()` and `upgrade()` through Alembic's `Operations` on the test's own
       connection, inside the transaction the fixture rolls back, with a disc in Craig's house:
       section cleared, `location` kept, the name refused until the upgrade. Postgres DDL is
       transactional, so nothing leaks into the shared test database. It is the check gotcha 18
       says CI's migration job cannot make, and a pattern for the next migration that narrows a
       constraint.
     - **The form gets the whole vocabulary from the facets, not from a copy in the web app.**
       `allSections` rides on `GET /collection/facets`, defaulted in zod per #205. A list typed
       into the web app would drift from `SECTIONS` the first time a place is added.
     - **Craig's house behaves as the cabinets do.** One place, no shelves: the parser still
       returns a shelf if someone types "Craig's house 2nd shelf", as it does for a cabinet, and
       the shelf picker and the filter offer none for it. Changing that for every unshelved place
       is outside V4.
     - **The spellings the parser accepts** are "Craig's house", "Craigs house" and the curly
       apostrophe an iPhone types by default; "Craig house" is not filed there.


### 2026-10-01 — Group V, batch V5

234. **V5: the Highlights are the collection's, and how their plans were read without production.**

     - **Not caller-scoped.** Unlike Batch 37's memories, both people see the same three rows,
       and each rating and viewing names whose it is. The snag asked for the collection's
       highlights; a Mark-only "Top rated" would be empty (#159).
     - **Top rated reads each person's highest rating of a film**, as "Worth a rewatch" does, on
       the shelf only (`owned_copy()`). The caption comes from who has rated anything
       (`ratedBy`, `notRatedBy`), so it says "Mark has not rated any films" today and corrects
       itself the day Mark rates one, with no code change.
     - **Most rewatched is not limited to the shelf.** The criterion says "across both
       diaries", and a film watched four times is a highlight even if its disc was sold or it
       was streamed. Limiting it is one `where` clause if Craig wants it.
     - **Most valuable shares the total's subquery.** `owned_valued_discs()` is what
       `collection_value` built inline, so a disc that counts towards the value is exactly a
       disc that can appear in the row: a combo counts once at its best format, a download
       never. The price shown is one copy's stored value; copies are shown beside it.
     - **The plans were read on a scratch database at production's counts.** No session here
       holds the live connection, so a local Postgres was seeded to `STATUS.md`'s figures
       (1,887 films, 1,880 discs, 1,606 viewings, 1,454 valuations, 1,300 priced), the
       endpoint's own SQL was captured with a `before_cursor_execute` listener, and each
       statement was run under `EXPLAIN (ANALYZE, BUFFERS)`. Sequential scans at ~2,000 rows
       and index scans on the joins; 22 ms median for the endpoint, so no server cache (§17
       row 33). The same run against production's own rows is open.
     - **Twelve to a row**: enough to scroll on a phone, few enough to take in.

### 2026-10-01 — Group V, batch V6

235. **V6: the bid trial is a valuation run that saves nothing, and what its report means.**

     - **It claims a `valuation_runs` row, trigger `trial`** (migration 043), rather than a
       ledger of its own. Its calls then count against the day's 750-call share by the sum
       `budget_left` already takes, it can never overlap a valuation run (the one-running
       index), and a dead one is abandoned after 30 minutes like any run. The value's "last
       run" skips trials, which price nothing. The downgrade turns trial rows into `admin`
       runs rather than deleting them, so a day's spent calls stay counted.
     - **The sample is priced, owned films, a third per format.** Even shares rather than the
       collection's mix, because the report is by format; one place at a time to the format
       with the fewest so far, so a short format's places go to the others; random within a
       format. "Priced" means a stored value to compare against.
     - **An auction counts with at least one bid and past the valuation's own matcher** (the
       right film and format, a UK seller, a standard edition). Its current bid becomes the
       listing's price, so `match()` and `median()` are unchanged. Three or more make a bid
       price, their median **in any condition**: bids are thin, and splitting them by
       condition as the asking headline is split would leave almost none.
     - **"Asking" in the report is today's, from the same search**, by `valuation_from`, so
       bids and asking prices are from the same minute; the stored price is reported beside
       it. **Blend** is a film's bid price when it has one and today's asking price
       otherwise; **bids only** is a bid price or nothing. Each total says how many discs.
     - **What sharing the 200 places cost is bounded, not measured.** Knowing exactly would
       take a second, Buy-It-Now-only search per film, doubling the calls. The report gives
       the searches whose 200 places were full, the places auction-only listings took in
       them (the most Buy It Now listings that can have been displaced), Buy It Now listings
       matched now against when stored, and films that fell under three.
     - **Ending within 24 hours** is counted for every auction behind a bid price, with the
       films that would keep one counting only those: the evidence V7's time-to-end window
       needs.
     - **The report is the API's own model**, stored as JSON on the run row and written after
       every film, so a stopped trial keeps what it found and a later session reads exactly
       what Craig read: `SELECT report FROM valuation_runs WHERE trigger = 'trial' ORDER BY
       started_utc DESC LIMIT 1`, or `GET /api/v1/collection/value/bid-trial` as an admin.
     - **No live eBay request was made building it.** Tests and the browser rig used payloads
       built from the captured Blade Runner 2049 search; its one auction had no bids, so
       every auction with bids is an edited copy of it, and the tests say so. The rig's API
       had no eBay keys, so its button could only answer 503.

### 2026-10-01 — cloud sessions without the Mac

236. **Cloud sessions do everything but Craig's own steps: a startup hook, a read-only role
     over HTTPS, and a Railway token.** Craig's word, 1 Oct: "yes to all", after asking how to
     stop rerunning things on his Mac.

     - **A startup hook readies the gate in every cloud session**
       (`.claude/hooks/session-start.sh`): the steps the overnight run did by hand (#230),
       now automatic and idempotent, with `DATABASE_URL` exported as the throwaway test
       database, so nothing in a cloud session points at production by default. Cloud only;
       the Mac's sessions are unchanged.
     - **The live database is read over HTTPS, read-only.** A cloud container's proxy carries
       HTTPS only, so no Postgres connection leaves it: copying `.env.local`'s URL into the
       cloud would not work even if it were wise. Neon answers SQL over HTTPS;
       `src.scripts.live_sql` uses that with `mcu_readonly`, a role made once on the Mac
       (`docs/mac-cloud-setup.md`), set read-only, with credential columns withheld
       (`profiles.pin_hash`: a four-digit PIN's bcrypt hash falls to 10,000 guesses) and **no
       default privileges**, so a new table stays unreadable until its migration grants it.
       Unreadable by default fails safe; readable by default would expose a credential table
       the day a migration forgot to revoke it.
     - **Writes to live data stay out of cloud sessions.** The scripts that write use asyncpg,
       which cannot connect from the cloud, and a read-write credential there would let any
       session change production. A write that is still script-only becomes an admin action
       or a Railway job when it is next needed.
     - **Railway's CLI runs in the cloud with a token**, pinned at 5.63.1: `config plan`
       whenever useful, `config apply` only on Craig's word, as before. A project token for
       `production` is tried first, as the narrowest that works.
     - **Checked from the cloud on 1 Oct:** Railway's API answered "Unauthorized" to a made-up
       token, and Neon's SQL endpoint "password authentication failed" to a made-up user, so
       both are reachable through the proxy and only the credentials are missing.

### 2026-10-01 — the bid trial's answer, and shops that refuse

237. **Values stay on asking prices; V7 is shelved.** Craig's word, 1 Oct: "1) neither", after
     V6's trial, which he ran at 14:14 UTC.

     - **The trial found no film with a bid price.** 100 films, eBay answering all of them: 13
       matching auctions had a bid (4K 10, Blu-ray 3, DVD 0), 12 films had any, and the most on
       one film was 2, against the 3 a price needs (#129). 110 matching auctions had no bid.
     - **So a blend equals today's asking prices** (£1,903.34 on the sample's 100 discs, against
       £1,867.32 stored), and bids only values nothing. V7, a migration and a re-price of every
       disc, would have changed nothing anyone could see.
     - **V8 goes ahead on asking prices:** its "eBay's figure" is the asking-price median in
       `ebay_price_refs`, as the Deals page already uses. V7's criteria stay in the plan,
       unbuilt; the trial stays on Home and can be run again if bids ever look thicker. One
       Wednesday-afternoon snapshot is the evidence, and it would take tenfold more bids to
       price even a tenth of the collection.

238. **A `429` is a refusal, never a step towards auto-disable; 20b is split in two.** Craig's
     word, 1 Oct: "2) yes", after the read-only diagnosis (`docs/phase-batches.md`, 20b).

     - **Why split.** On 30 Sep and 1 Oct each Shopify shop refused its first request of the
       night, so this run's own pace is not what trips them, and the planned cure (a longer
       pause) is unlikely to work. What would is unknown: nothing recorded `Retry-After` or
       what the refusal looked like. Meanwhile 101 Films and Powerhouse stood one refused
       night from being switched off. So the first half stops refusals counting and records
       the evidence; the second half is rewritten from two nights of it, and 22c waits too.
     - **`blocked`, with the count left alone.** A shop that only refused, or answered "not
       here", is recorded as `blocked`, the status Batch 16 declared for exactly this and
       nothing used, so no migration. Its `consecutive_failures` is neither raised nor reset,
       as `no_results` leaves it (#125): a refusal tests nothing, and resetting would let a
       broken shop launder its failures. A genuine failure beside refusals still counts.
     - **Still a failure in the run's record**, with the evidence in its reason, and the job
       still exits 1: a refused night is not a clean night. The summary counts refusals.
     - **Judged by the last answer.** A refusal then a timeout is a failure: the shop has a
       problem a person should see.
     - **The two nights already counted stay counted.** 101 Films and Powerhouse sit at 2,
       under the old rule. Resetting them is a write to live data, which no cloud session
       makes; a night with a price resets them anyway.

### 2026-10-02 — Group V, batch V8

239. **V8: an eBay find's "usually" averages eBay with the shops, like for like.** Craig's
     answer to snag 1 (#228), built on asking prices since V7 is shelved (#237).

     - **Like for like is this batch's call, and Craig kept it on 2 Oct ("yes keep").** A shop's price counts
       only when it is the same format, read off the listing it priced (`primary_format`, as
       the nightly check reads it), and a standard edition by the eBay matcher's own
       `classify_edition`, because eBay's figure is standard editions only. On 1 Oct the shops'
       week held £39.99 and £49.99 limited editions of Dead Man's Shoes: averaged into an
       ordinary disc's usual price, they would make a normal listing look like a deal.
     - **Condition is not matched.** A used eBay listing is still averaged with new shop
       prices, as the snag asked for an average with the shops; eBay's own part stays
       condition-matched as T8a built it.
     - **The latest per shop from the last seven days**, of any want for the film, so a want
       for each format counts on its own format. eBay's figure alone where no shop has one,
       which is most finds: upgrades on owned films, which no shop is asked about.
     - **The parts are stored with the deal** (`deals.usual_sources`), so the card says what
       it was judged against even after the shops' prices change. A find stored before V8
       reads as eBay alone, which is what its `was_price` was.
     - **The sold-listings link searches with the words the asking prices were searched
       with**: the valuation's stored `search_query` on the film page, and the film's title
       and format on a deal. It opens eBay in the person's browser; the app reads nothing
       from it (#16, #126).

### 2026-10-02 — Batch 20b, second half

240. **20b's second half is built from one night's evidence, not two, so that the 3 Oct check
     is its first night.** Craig's word, 2 Oct 23:28 UTC, on his Mac ("20b now, merge by
     02:45"), when the session opened before the 3 Oct check had run. Supersedes #238's "two
     nights" for this half only; 22c still waits for this half's own read-back.

     - **What it gives up:** a second night of the first half's evidence. 2 Oct's was
       uniform (every refusal `429`, `retry-after 60`, Cloudflare, "Too many requests", no
       `cf-mitigated`), and the record this half adds says more than a second night under the
       old pause would have: whether a minute's wait gets through.
     - **What it gains:** a day. The 3 Oct check is read back the same morning.
     - **No merge between 02:45 and 03:45 UTC**, as on 1 Oct (#230): a deploy while the check
       runs could cut it short.

### 2026-10-03 — Group V, batch V9: what the capture found, and Craig's two answers

241. **AVForums is links only; owned films' Blu-ray.com scores come from the reviewed edition
     their spec page links to.** Craig's word, 3 Oct about 00:25 UTC, after V9's capture
     (`docs/phase-batches.md`, V9).

     - **AVForums: "Links only".** Its terms (§3.6) forbid access "through automated or
       programmatic means (such as through a content scraper) without prior permission", its
       `robots.txt` says the same, and it shows the app's client a Cloudflare challenge.
       Reading a score would mean evading that challenge, which #110 rules out whatever a risk
       acceptance says, so #228's widening never reached AVForums. The app shows the link and
       Brave's line, says why there are no scores, and sends AVForums nothing. Asked "so there
       is no way for us to get this data?", Craig was told the legitimate routes (written
       permission from M2N Limited, or typing a score in himself) and chose links only.
     - **Owned films: "Yes, follow the link".** Blu-ray.com reviews one edition of a film per
       format, usually the US one, and other editions' pages link to it. The page found for a
       disc's specs is the UK release, so it rarely carries the review. Each owned film and
       format costs up to two requests (its spec page, then the reviewed edition it links to),
       about 1,060 in all at 150 a night, five seconds apart, no searches: #110's risk at full
       volume, as accepted for the spec backfill (#202). It is what gives Home's "Best
       reviewed" row the shelf to rank.
     - **Wanted films follow the same link**, from the page Brave proposes, because Brave
       cannot tell which edition's page carries the review. Finding still sends neither site
       anything; the follow happens when the scores are read.

### 2026-10-03 — an expired eBay recording, and T8b's place

*Numbered after #241, which V9's branch holds.*

242. **A test that sends a recorded payload with a real expiry through a route pins that
     route's clock to the capture's time.** The listing behind the eBay alert tests, captured
     on 26 Sep, ended at 09:06 UTC on 3 Oct. The routes read the wall clock, so from then on
     two tests failed on every branch, `main` included (its last green run was at 08:55 UTC).
     Fixed in `0770bbc` ([#27](https://github.com/CraigR973/mcu-app/pull/27)): an autouse
     fixture in that file makes the eBay routes read `NOW`, as its passes already did.

     - **Rejected: moving the recording's end date.** It makes the capture unfaithful and
       only moves the failure to a later date.
     - **The whole file, not only the two tests**, so the next test added there cannot meet
       the same expiry.
     - **Nothing else is close to expiring.** A scan of every other dated test and recorded
       payload on 3 Oct found only explicit clocks and parsing checks.

243. **T8b starts after V9 merges.** Craig's word on 3 Oct, once `OWNER-ACTIONS.md` 18 was
     done. Both batches add a database migration. Run side by side, whichever merged second
     would renumber its migration and redo its checks, in the batch that holds Mark's eBay
     token. T8b's plan still goes to Craig for his go before it starts: it changes auth, adds
     a table and takes on eBay's sign-in contract.

### 2026-10-03 — Group V, batch V9: the calls made while building it

244. **V9 shipped (`d1c3bf7`, migration 046), and these were this session's calls, each open to
     overrule.**

     - **The reviews batch runs inside the nightly `cron-specs` job, after the spec batch.** No
       new Railway service, so no hosting change, and every Blu-ray.com request, spec or
       review, comes from one process, five seconds apart. Adding a want searches Brave at once
       (after the response); its page is read that night.
     - **A want with no format** keeps Blu-ray.com's 4K review if there is one, else its
       Blu-ray review; on AVForums the want's own format first, then 4K, Blu-ray, the film's
       review, DVD.
     - **Searches have caps of their own:** 40 a night and 100 a month, inside the shared 1,500
       ceiling (#202). A search that found nothing is tried again after 30 days. A page
       without a review is not read again on its own: #110 caches results rather than
       refreshing them.
     - **"Best reviewed" ranks owned films by Blu-ray.com's Overall, for a format a copy is
       on**, one entry a film, a tie going to 4K. A 4K review of a film owned only on DVD is
       not the shelf's.
     - **Blu-ray.com's Brave line is shown without its tagline** ("Blu-ray reviews, news,
       specs, ratings…"), leaving the release date: the rest is the same on every page.
     - **The owned films' volume is larger than #241 said:** 728 discs had a spec page on
       3 Oct, not 530, so up to about 1,450 requests at 150 a night, about ten nights.


### 2026-10-04 — Batch T8b: Craig's go, and how it is built

245. **T8b is built now, each person connecting their own eBay.** Craig's word, 4 Oct, on the
     plan given the night before: "1) each person 2) go with recommended 3) recommended
     4) build it".

     - **Each person their own eBay.** Connecting is a person's own act and only they see
       their lists; Craig can try it on his own account before Mark does.
     - **A saved search becomes one of T8a's film alerts** once its owner picks the film and
       format it is for. No new alert kind: T8a's matcher already judges a listing against a
       film, its format and its edition, and a free-text alert could not.
     - **eBay's XML is read with `defusedxml`.** The Trading API answers in XML; the standard
       library's parser is open to entity-expansion tricks, and this is the first XML the
       app reads.
     - **From eBay's own documentation, read 4 Oct:** the consent page is
       `auth.ebay.com/oauth2/authorize` (client id, the RuName as `redirect_uri`,
       `response_type=code`, scopes, `state`, and `prompt=login`, which makes eBay ask who is
       signing in, so a browser signed in to one person's eBay cannot connect it to the
       other's profile); the code is swapped at `/identity/v1/oauth2/token` for a two-hour
       access token and an 18-month refresh token; the Trading API takes the user token in
       `X-EBAY-API-IAF-TOKEN`. **eBay documents no scope for the two Trading calls**, so the
       token asks for the base scope alone, the fewest, and the first live connection proves
       it is enough.
     - **No eBay identity is stored.** Only the two tokens, sealed with AES-256-GCM under a
       key derived from `EBAY_TOKEN_KEY` and bound to the person's profile. The eBay account
       name is read live for display. So the account-deletion endpoint stays a no-op, as its
       docstring requires while it has nothing to erase; a token eBay refuses (a closed
       account, or access revoked on eBay) is deleted the moment the app next uses it.
     - **The one-time `state` is single use, tied to the signed-in person, and lasts ten
       minutes.** Neither table is granted to the read-only role.

### 2026-10-04 — Batch T8b built: the calls made on Craig's behalf, and the OK it waits for

246. **T8b is built on `feat/t8b-connect-ebay`; its merge waits for Craig's OK**, as T7's,
     T8a's and U4's did, because it changes `.railway/railway.ts` (`AGENTS.md`, "Still
     explicit"). The change only declares `EBAY_RUNAME` and `EBAY_TOKEN_KEY` with
     `preserve()`; `config plan` then read `0 to add, 1 to change, 0 to destroy`, the one
     change being the API's restart policy, pending since 26 Sep. **No apply is needed for
     T8b to work**: both variables have been on `api` since 3 Oct, and the declaration only
     stops a future apply deleting them (#124).

     Calls made while building, each open to overrule:

     - **No listing photos on "Your eBay".** The web app's content security policy allows
       images from TMDB alone, so a thumbnail from eBay's image host would load in
       development and break in production; T8a's pages show none either. Allowing eBay's
       image host is a hosting-header change, Craig's to make if he wants thumbnails.
     - **A saved search's film is looked for on Wanted as well as in the collection.** The
       catalogue search finds owned films only, and a search on eBay is mostly for a film not
       owned yet. Format words in the search ("4k", "blu ray", "dvd") choose the format and
       leave the query, because the catalogue search matches every word it is given; edition
       words ("steelbook") stay, since some are title words. Without a format word, a want's
       own format is taken, else Blu-ray. The person can change the words and the format.
     - **"Your eBay" (`/ebay`) has no menu entry.** It is reached from Settings → eBay and
       from the page eBay returns to, and its back arrow goes to Settings. A menu entry would
       show to both people whether connected or not; it is one line to add if wanted.
     - **Signing in keeps the address's query string**, on every protected page. eBay returns
       to `/settings/ebay/connected?code=…`, and a sign-in in between used to drop the code.
     - **The Settings tab strip scrolls the chosen tab into view.** Four tabs overflow 375 px,
       and T8b's own pages link to the last one.
     - **Found by the browser check, fixed before review:** `/privacy` and `/ebay` titled
       themselves "Page not found" in the browser tab.
     - **The database tests ran in CI only.** This Mac has no Postgres (gotcha 15), so the
       ten endpoint tests (sign-in, the state's three rules, each person seeing only their
       own, refresh, a refused refresh, disconnect) are proved by CI's Postgres 17.
     - **Craig said OK to merge on 4 Oct** ("yes to 1 and 3": the merge, and Auto-fix on the
       pull request), overruling none of the calls above. Merged as `2995b26`
       ([#33](https://github.com/CraigR973/mcu-app/pull/33)), live at 10:28 UTC.

### 2026-10-04 — A fixed outbound address for the nightly shop check: left for now

247. **`OWNER-ACTIONS.md` 28 is left for now, and 22c is parked with it.** Craig's word, 4 Oct:
     "yes lets leave it for now", after asking what it was for: the nightly check prices each
     Wanted film at five shops and pings a phone when one falls to its price, and since 30 Sep
     the three Shopify label shops (Second Sight, 101 Films, Powerhouse) mostly refuse it,
     leaving Zavvi and Arrow (and eBay, through T8a).

     - **Why the fix was weaker than 28 said.** Railway's own docs, read 4 Oct: static
       outbound addresses need the Pro plan (Craig is on Hobby), and "may be shared with other
       customers"; Railway support says it offers no dedicated outbound address on any plan,
       and points to paid proxies instead. So the option was a smaller shared pool, not "an
       address of its own", and not proved to stop Cloudflare's refusals.
     - **What leaving it costs:** price drops at those three shops' own stores mostly go
       unnoticed; the check keeps trying them each night, and the odd price gets through (2 of
       27 on 3 Oct). 22c's further sale pages at Second Sight would meet the same refusals.
     - **21 is not parked.** It still starts itself once a third want has two shops' prices on
       two days (2 of 3 on 4 Oct); the route that needs no hosting change is a want both Zavvi
       and Arrow sell, Craig's to add.

### 2026-10-04 — Housekeeping: CI builds and boots the image, and the gate docs tell the truth

248. **CI's sixth job builds the image Railway deploys and boots it as production runs it.**
     Craig's word, 4 Oct: "yes do 1 -4 now", on a list that included it. Until now a broken
     Dockerfile, a runtime dependency missing from `requirements.lock`, or a start command
     that failed showed up only when Railway deployed (`AGENTS.md` said so). The job builds
     from the Dockerfile, imports every cron job's module inside the image (the list is read
     from `.railway/railway.ts`, so a new job is covered without editing CI), then runs the
     image with `ENVIRONMENT=production` against a Postgres 17 service: the start command
     migrates first, and the job waits up to 90 seconds for `/api/v1/health/ready` to say
     `db: ok`, printing the container's log if it does not.

     - **What it still does not prove:** production's variables (the boot uses CI's
       throwaway values), the cron jobs running (they are imported, not run), and the web
       bundle running in a browser (Batch 38's).
     - **The gate docs no longer tell an agent to export the Mac's `DATABASE_URL`.**
       `batch-verify.md` said to, "before trusting any migration change"; on Craig's Mac that
       variable is production's. Tests run there with `env -u DATABASE_URL`, and migrations
       are proved by CI.
     - **Thirty-eight test modules lost a redundant `pytestmark = pytest.mark.asyncio`.**
       `asyncio_mode = "auto"` already marks every async test, so the line only marked the
       sync tests beside them, which drew 149 of the suite's 152 local warnings. Now there
       are none, so a new warning is visible.

### 2026-10-05 — The 5 Oct snags: Craig's answers, and Group W

249. **Both people lend and borrow; Home puts the collection first, in rows; the bid trial
     moves to Admin; go for W1 → W2 → W3.** Craig's word, 5 Oct, by four clickable answers
     after the reconciliation (`docs/owner-snags-2026-10-05.md`): "Both lend and borrow",
     "Collection first", "Move to Admin", "Go".

     - **Both people lend, borrow and mark returned** (W3). Supersedes the admin-only lending
       of Batch 15 and V1's "Lending and 'Mark returned' stay admin-only" (#228). Borrow links
       the loan to the person through a new nullable `loans.borrower_profile_id`, and overdue
       reminders go to both people, each worded for them. *Rejected:* a Borrow that only types
       the person's name into the free-text borrower. It needs no migration, but Mark still
       could not lend and the reminder would stay Craig's alone. The table held 0 rows, so
       the column costs nothing to add.
     - **Home: the collection first, every section a row that scrolls sideways** (W2).
       Supersedes T5's "Home opens with the next few disc releases". Recent activity stays a
       short list at the foot, since a feed does not swipe well; that one is the agent's call,
       open to overrule.
     - **The bid trial moves to an admin-only Admin tool with "Update values"** (W2), so Home
       only reads. Supersedes #237's "the trial stays on Home"; it can still be run again.
       *Rejected:* deleting it, which would lose the way to re-check if bids thicken.
     - **Most watched and Home's "Add a disc" go** (W2). On 5 Oct 8 of Most watched's 10 films
       were also in Most rewatched; Add is on the bottom bar below 1,024 px and on the top bar
       from 1,024 px.
     - **Go for W1 → W2 → W3, a pull request per batch**, run on Craig's Mac and closing out
       automatically after a green gate (#24).
     - **Found on the way: V1's top-bar fix could not change how the top bar looks.** The class
       was missing, as 30 Sep found, but nothing scrolls under the top bar: the page scrolls in
       its own region below it. So the bar showed the page's own colour with its background or
       without. The 30 Sep record's "a see-through bar with the page blurred behind it" was
       true of the bottom bar only. W1 makes the top bar a raised panel.
     - **Open:** Craig's screenshot of the faded bar, and whether he uses the light theme. If
       he does, the cause may be iOS drawing the clock and battery in white over the cream bar
       (`black-translucent`), which W1 does not change.
     - **Measured read-only on the live database for the reconciliation**, with `SELECT`s in a
       `SET TRANSACTION READ ONLY` transaction from the Mac: 1,566 viewings (Craig 594, Mark
       972), 0 loans, 40 completion sets, 0 of 1,880 owned discs with a barcode, 1 barcode
       remembered.

### 2026-10-05 — Group W, batch W1

250. **The Mac's browser rig: production's data, read-only, through the API's own functions, and
     no auth bypass.** #169's method, with two changes found running W1.

     - **The stub's answers are production's own,** read by calling the API's router functions
       (`highlights()`, `collection_stats()`, `on_this_day()` and the rest) in a scratch script, on
       an engine whose every connection sets `default_transaction_read_only = on`. A function that
       commits and carries on still cannot write: Postgres refuses a write in any transaction on
       that connection, not just the first. Real titles, posters and counts make a layout check
       mean something; the data stays in the session's scratchpad and is served to localhost only.
     - **No `VITE_SKIP_AUTH`.** Two fake tokens in `localStorage` (`stub-Craig`, `stub-Mark`) make the
       app ask the stub's `/auth/me`, which answers with that person, so both roles can be checked.
       **And the flag must not be left in `apps/web/.env.local` while the gate runs:** Vitest loads
       it, and `LoginPage.test.tsx`'s two redirect tests then fail, because `ProtectedRoute` lets them
       through. Found on W1's first gate run, which was re-run without the file.

### 2026-10-05 — Group W, batch W2

251. **W2's choices: one row component, `/insights` restored, and Home owns the open set.**

     - **One `Shelf` row for every Home section**, the poster card and the heading included, so the
       rows cannot drift apart in look. On a phone a row runs to the screen's edges (negative margins
       undoing the page's padding, `scroll-px` keeping the snap aligned), so the next card shows.
     - **`/insights` is the full Completion view again**, behind the row's "All" link. It redirected
       to Home from S3 (#154); the address was the old Insights page's, so old links land where they
       meant to.
     - **Home owns which completion set is open.** The list owned it before, and Home swapped in a
       second copy of the list while a set was open, which started with nothing open: the first tap
       showed every set. Found in the browser on 5 Oct, fixed and pinned by a test.
     - **Recent activity shows 10, not 20**, as the short list at the foot (#249's call, open to
       overrule). A set's back link names where it goes ("Home").

### 2026-10-05 — Group W, batch W3

252. **W3's choices: a borrower is named exactly one way, both people hear about an overdue loan,
     and a scan names a film, never a disc.**

     - **Exactly one way to name a borrower:** a name for anyone, or `borrowerProfileId` for one of
       the people who use the app, whose name the server reads from the profile so the two cannot
       disagree. Both, or neither, is a 422; an unknown or inactive profile a 404. The lookup
       filters in SQL rather than reading `is_active` off the object: it is a server default, so on
       a profile created in the same session it is not loaded, and an async session cannot load it.
     - **Overdue reminders go to both people** (#249), the borrower, when one of them, reading
       "You've had it since …". The recipients helper's admin-only switch had no other user and
       went with it. Still once per loan (`reminder_sent`).
     - **A scan on Loans names a film, and the person picks the disc.** No disc carried a barcode
       on 5 Oct, so the lookup chain can only name the film; a candidate the catalogue does not
       know is not offered. Choosing the film remembers the code through the existing confirm step,
       and **no loan writes a barcode onto a disc**, so a wrong pick of copy cannot mislabel the
       catalogue.
     - **"Mark returned" is "Returned"**, since Mark is a person here, and loan dates read
       "5 Oct 2026" as the rest of the app writes them.
     - **Read on the live database after the deploy, read-only:** alembic at 048;
       `loans.borrower_profile_id` is a nullable uuid; `mcu_readonly` can read it
       (`has_column_privilege`), with no grant of its own; `loans` still holds 0 rows; every cron
       job deployed the merge.

### 2026-10-12 — Wave 1 review, Batches 43–48

253. **The wave 1 review's remediation is Group X, written into the plan at Craig's word ("do rows
     and merge", 12 Oct).**

     - **What:** twelve batches, X1–X12, from `docs/reviews/BATCH_43-48_ROADMAP.md` (six passes at
       `527522d`, 44 findings, 10 High), in six sittings in `docs/phase-batches.md`, "Group X —
       the wave 1 review, planned 12 Oct". Batch 38 gains six cases and stays last. Each sitting
       starts at Craig's go; he starts X1 himself.
     - **Why this order:** X1 first, because the eBay scan's stored mark (21 Oct 16:35) makes
       the gap since 9 Oct unreadable after that date; then what reaches each person and what
       tells Craig (X2, X3); X6 before the 1 Nov re-pricing; X5 by 31 Oct, while Mark's feed
       still reaches back past 14 Sep; identification (X9, X10) once failures can be seen.
     - **X4 lands before X5.** Craig left the owner steps for now (12 Oct), the free Neon
       snapshot among them, so the weekly dump is the only copy outside Neon's six hours before
       X5 writes live data.
     - **Mark's Letterboxd username is stored by X5, at Craig's word.** The app lets only each
       person set their own (`PUT /watch-history/username`, caller-scoped by design); Craig gave
       it on 12 Oct (it matches `OWNER-ACTIONS.md` 1j), so X5 writes the one row. An exception
       made by the owner, not a new admin route.
     - **Still open, each gating one batch:** eBay's API licence (MK47-04; X1's close-out
       records it), the value basis (#209; gates X6), backup storage (gates X4).
     - **Two corrections made while writing the rows.** X1's year rule lets brackets and format
       words sit between the title and the year ("IF Blu-ray (2024)"); without that, 6 of the 25
       wrong-product finds get past every X1 rule, not 3. And X1's guard no longer promises that
       all 25 are refused: three carry no year or other tell (*Maggie*, two *Titanic* 3D sets),
       so for them the defence is a push that names the listing. R5's "category not none"
       selected 32, not 25; the 25 are now listed.
     - **The evidence lists X1, X5 and X9 test against** are in
       `docs/reviews/BATCH_43-48_EVIDENCE.md`, described rather than extracted: no eBay listing
       copied whole (MK47-04 is open), no watch naming who logged it. The scratch folder they came
       from exists only on the Mac.
     - **The review's own procedure** is `docs/agent-commands/review-wave.md`; its reports,
       scope note, roadmap and follow-through live in `docs/reviews/`. The roadmap names twenty
       standing guards; each batch ships its own.

254. **eBay's API licence (MK47-04) is an owner-accepted risk, at Craig's word on 12 Oct.** The
     licence (text dated 3 Sep 2025, read by the review on 11 Oct) bars using eBay content to
     suggest or model prices for items listed on eBay without eBay's written consent (§9.5).
     The app does exactly that: each owned disc's value, each deal's "usual" and discount, and
     the sale panel's suggested price come from eBay listings. As #110 was for Blu-ray.com, this
     is risk acceptance, not a finding that the use is permitted, and a reading of the licence,
     not legal advice.

     - **What Craig accepts:** most likely nothing; plausibly eBay suspending the keyset, which
       serves the value, the deals and barcode lookups, with nothing in the app saying why.
       Asking eBay for written consent stays open to him; a "no" would end the value and deal
       features built on eBay data.
     - **What bounds it** (X1's criteria; the acceptance does not cover dropping them): a find
       re-checked with one item call before its push; every deal card saying when its price
       was last seen (§8.1.3 asks for no more than six hours' lag, or the age shown); an expired
       eBay deal losing its listing's title and image (§8.1.2, §3.1(b)).
     - **Why now, not at X1's close-out:** an unanswered decision gate stops a group
       (`group-start.md`), and sitting 1 now runs as one (#255).

255. **Group X runs in five sittings: X4 joins the late-October one as X6 → X4 → X5, and
     sitting 1 runs as one group. Supersedes #253's six sittings, at Craig's word on 12 Oct.**

     - **What:** 1) X1 → X2 → X3, `/group-start X · 1`; 2) X7 → X8; 3) X6 → X4 → X5, at
       `xhigh`; 4) X9 → X10; 5) X11 → X12; then 38. Each sitting still starts at his go.
     - **Why X4 moved:** its one tie is a dependency, landing before X5 writes live data, so the
       ledger's grouping rule allows it, and it removes the one sitting with no date. X6 goes
       first because it has the hard date (before 1 Nov 04:00) and no tie to X4, so a stall on
       X4's credential steps cannot hold it up.
     - **What sitting 3 needs before 27 Oct to run without stopping:** Craig's yes on the value
       basis (X6), his storage choice and X4's credential steps. X5's live data steps stop for
       his word inside it either way.
     - **Rejected:** X11 after X1 and X12 after X8. Both fit the grouping rule (shared files),
       but they make 4- and 4.5-day sittings, the first in X1's deadline week, and run X12's
       mid-tier work at top-tier cost. Also rejected, running two sittings at once: every
       close-out edits `STATUS.md`, the ledger and the decision numbers, and deploys from `main`.

256. **Owned discs are valued as used copies (MK47-03), at Craig's word on 12 Oct. Amends #209;
     #237's asking prices stand.**

     - **What changes (X6):** a disc's value is the median asking price of its used listings
       when there are three or more; otherwise New's median times the used-to-New factor
       measured for its format. Home and the film page say "as used copies", and the sale panel
       pre-fills from the used value.
     - **Why:** #209's headline is the largest single-condition group, usually New, so 965 of
       the 1,300 priced discs (92.5% of the £23,604) were valued as new copies. Where both
       exist, a used copy asks 0.48–0.71 of New, and a used copy is what is on the shelf. The
       total falls to roughly £12,800–£17,200.
     - **Still asking prices, not sales:** market-wide sold prices stay out of reach (#16,
       #228), and #237 keeps asking prices. A hand check of about 20 values against eBay's
       sold listings, with Craig signed in, stays an option.
     - **When:** X6 lands before the 1 Nov 04:00 re-pricing, the first with work since 26 Sep.
       Until then the stored values are new-copy prices.

257. **The weekly backup is kept as encrypted GitHub Actions artifacts (DS44-03), at Craig's
     word on 12 Oct; not Neon's paid plan.**

     - **What (X4):** a weekly Actions schedule dumps the database through a role that reads no
       credential, encrypts it to a public key in the repo (the private key stays with Craig),
       and keeps the newest 8 as artifacts, each held 90 days. A monthly drill restores the
       newest into a throwaway Postgres and compares row counts.
     - **Why:** no new account and no cost. Neon's free plan restores only within six hours and
       keeps no scheduled backups; its paid plan would widen that window at Neon's price.
       Weekly, not nightly, keeps the dump's egress near 0.4 GB of the free 5 GB a month.
     - **Craig's, not an agent's:** the role's password, the repository secret and the key pair
       (about 10 minutes, when X4 reaches them).
     - **To watch:** the backup now runs on GitHub Actions. CI already uses about 3,000 minutes
       a month, which may pass a free plan's allowance (unverified: the plan is not readable
       with this repo's token). If Actions stops, the backup and its drill stop with CI, and
       nothing in the app would show it. The one look at GitHub's plan (the roadmap's owner
       step 5) is still Craig's.

### 2026-10-12 — Group X, batch X1

258. **X1's choices: the mark is the pass's own clock, a used copy is judged only against used
     copies, a shop price is a ceiling, and a US import that states no region passes. Amends
     #239.**

     - **The mark is the pass's start less 10 minutes**, set only when the read finished (back to
       the last mark, or at the page cap); a read cut short by the budget leaves none. Reading
       ignores any mark later than the reading pass's start, so production's 21 Oct row stops
       counting on the deploy with no data write. A listing dated in the future is read and
       judged like any other.
     - **The year rule reads a year only straight after the title, past format words**, and allows
       ±1, since a UK disc's year is often its release, not the premiere. "Steelbook 2018" is not
       read. It applies where a year is known: the scan and the scan's usual price pass TMDB's
       year; the film page's estimator and the valuation pass none, so their answers are unchanged
       (the captured fixtures give the same numbers).
     - **A US import that states no region passes** (the evidence's open call). Many are
       region-free, the push and card now name the listing's own title, and a stated "Region A"
       or "Region 1" is refused. A 4K listing is never refused for its region: the 4K disc plays
       here whatever its bundled Blu-ray is.
     - **The new product rules live in the shared matcher** (incomplete, television, not-a-4K,
       region), so the usual price and the valuation lose disc-only and Region A listings too;
       none occurs in the captured fixtures, so no expected value moved. "Empty" and the
       television words count only outside the film's own title ("The Empty Man").
     - **Used is Like new, Used, Very good, Good and Acceptable.** New, Open box and "not stated"
       keep T8a's rule (own group with three or more, else the headline). New's median bounds a
       used group only when New has three or more listings. A usual price stored before X1 has no
       used pool and is searched again when next needed, within the pass's budget.
     - **A shop's price is a ceiling on a New listing's usual** (the cheapest shop, when under
       eBay's figure) and enters no other listing's. #239's average is gone; its like-for-like
       rule stays. The Deals card still lists every part.
     - **The re-check is one item call per find, just before its first push**, within the pass's
       budget: ended, sold out or past its end time, it is not pushed and expires now; not
       checkable (no budget, eBay failed), it is not pushed and stays on the page.
     - **An expired eBay find keeps its price, dates and film; its title becomes the film's**
       (the column is required) and its image and condition go, at the start and end of every
       pass. A shop's deal leaves the page two days after the scrape last saw it, by the feed's
       one query, with no write.
     - **The Wanted sweep runs once**: the first pass whose read finished searches each Wanted
       film by name (10 on 12 Oct), records how many on the run, and no pass after does it again.
       A sweep cut short records nothing and is tried by the next pass.
     - **TMDB's 429 uses the scraper's wait** (now shared as `bounded_wait`): `Retry-After` up to
       90 seconds, a date read as one, never less than the usual backoff. A refusal on the last
       try raises `TMDBRefused`, which the app answers 503 "TMDB didn't answer. Try again in a
       moment." with `Retry-After: 60`.
     - **MK47-04 stands as accepted (#254)**; the re-check, the "Seen" line and the scrub above
       are what bound it.

### 2026-10-12 — Group X, batch X2

259. **X2's choices: one heartbeat table every job writes, the API's readiness recorded at boot,
     one push per appearance, and Deals always in the menu. Amends #154 and #165 for Deals alone.**

     - **A heartbeat row per job, not idle rows in each run table.** `job_heartbeats` holds one row
       per Railway service (`cron-scrape`, `cron-specs`, `cron-ebay`, `cron-values`,
       `cron-reminders`) and `api`, rewritten every run whatever it did ("ran", "nothing due",
       "budget spent"). Run tables keep their meaning: a run row is a run. The check also reads
       each run table's latest start, so a run started from the app counts, and a job's first
       morning after the deploy is not flagged for having no beat yet.
     - **Allowances:** daily jobs 26 hours, the two-hourly eBay scan 5 hours, the valuation
       (1st, 2nd, 15th, 16th) 17 days. The reminders job runs the check, so it cannot see itself
       stop; Home's row says so instead when the last check is more than 26 hours old.
     - **Readiness comes from the API's own boot.** The check runs in `cron-reminders`, which
       holds none of the AI or eBay variables; the API writes its readiness into its heartbeat
       row at startup (a failed write never stops the boot). No new Railway variable.
     - **One push per appearance, to the admin, in a new `attention` category with no toggle.**
       A problem that clears and returns is pushed again. The category has no switch because
       switching off the channel that says push broke would hide the next failure as the last
       seven were hidden. Problems do not fail the reminders job.
     - **"Not all suppressed" counts failed sends too**, over the last three days, ignoring
       notifications still queued (quiet hours). The database's cap is Neon's free 1 GB, so the
       check speaks at 512 MB.
     - **Two identification checks fire on the first morning:** the 165 proposals waiting since
       25 Sep and the films a disc page or review puts in another year. They are real (CT46-03)
       and X9 is their remedy; each is pushed once.
     - **PIN locks escalate within a day of the last** (15 minutes, 1 hour, 4 hours, 24 hours;
       `profiles.lockout_count`, `last_lockout_utc`), and a lock more than a day after the last
       starts again at 15 minutes. A wait over 90 minutes is said in hours.
     - **`cron-scrape` exits 0 when every failure is a refusal** (#240) and 1 for anything else;
       refusals are still listed in its log.
     - **Deals is always in the menu**; Box sets and Collections still hide when empty. The empty
       page says when eBay was last read (the last scan that read listings) and when each shop's
       sale page last gave a deal.

### 2026-10-12 — Group X, batch X3

260. **X3's choices: a refused device is kept and says so, the shell heals on every open, and
     a removed device is left alone.**

     - **`revoked_reason` tells "refused" from "removed"** (migration 051, backfilled `removed`
       for rows a person had revoked; none in production). Only a refused device is registered
       again: healing a device the person took off their list would undo their choice.
     - **The page asks the server, by this browser's endpoint** (`POST
       /notifications/subscriptions/status`): `live`, `refused`, `removed` or `unknown`; another
       person's device reads `unknown`, and registering reassigns it, as it always did.
     - **Healing lives in the app shell**, on every open and on the worker's message, so it
       happens without visiting Settings. It never asks for permission. A refused endpoint is
       unsubscribed and a fresh one taken; where the browser will not subscribe without a tap
       (Safari may not), Settings says when the phone stopped and offers "Turn on again".
     - **The banner shows when a person has no live device and their last one was refused**,
       on every page, until they turn notifications on; someone who never turned them on sees
       none. X2's daily check names it to Craig.
     - **"Pushed" on an eBay run is finds delivered to a phone**, counted after delivery from
       the deal notifications sent since the run began; quiet hours or no live device mean
       not delivered.
     - **Settings says "on" only when the server holds this phone live.** When this browser
       holds nothing but the account's last device was refused, it says when that was.

### 2026-10-13 — Group X, batch X7

261. **The model holds two write tools, behind a card: Part D 9.4's re-scope is overtaken.**
     Part D 9.4 said the model would never hold a write tool. Batch 31 shipped `add_to_wanted`
     and `log_watch` anyway, from the April spec, and no decision recorded the change (R3,
     AI45 "For reconsideration"). This records it: the model may hold write tools because none
     runs before the person taps Yes on a card that names the exact film, the admin check holds
     at execution, and the production model refused a planted instruction (one trial, 11 Oct).
     A third write tool, or one that runs without a card, needs a new decision.

262. **X7's choices: what is stored is what the API takes back, the film is settled before the
     card, and the allowance is a lock.**

     - **Stored blocks keep only the SDK's request fields** for their type (`TextBlockParam`
       and so on), with no nulls, on write and on read; a thinking block passes unchanged. The
       six stored conversations continue without a data write.
     - **The film a write is about is settled when the model asks** (`tools.prepare_write`):
       an id from an earlier result, else an exact title (and year), else, for the wanted
       list, the one TMDB film with that exact title. Several matches, none, a future date or
       a rating off the half-star scale come back to the model as text, so it asks; no card
       shows. The card names "Halloween (2018)" and the date.
     - **A card is closed as declined when a message arrives instead**, with a result that
       says so; the web also locks the box while a card waits.
     - **The allowance is a transaction-scoped advisory lock per person**, checked before
       every model call, a resumed turn's included. One person's simultaneous questions run
       one after another. The cap still counts model calls, not questions; the label is
       unchanged ("N of 50 left").
     - **Caps:** at most 200 messages and $10 a day; a cost cap must be more than zero, and a
       zero already stored reads as the $2 default. Blank boxes on the settings page change
       nothing.
     - **Failures:** every failed call leaves a usage row ("400 invalid_request_error: …", cost
       0, not counted against the allowance). 400, 401, 402, 403, 404, 413 and a 429 with no
       `retry-after` read "The assistant isn't working right now; Craig has been told."; the
       daily check names any failure in the last day (`assistant:failures`).
     - **Rounds:** the fifth is sent with `tool_choice: none`; at most four tools run per round,
       the rest answered "not run".
     - **Results:** 25 films a page (search reaches the best 50), releases 28 days by default
       with a kind filter, totals first, and a cut that counts what it left out.
     - **Prices:** by the configured id; Opus 5.5, Sonnet 5.5 and Haiku 5.5 added; Fable 5.1's
       cache read is $0.25. Moving to a 5.5 model is a Railway variable, Craig's call; their
       thinking blocks are bound to the model and refuse an edited history; this loop sends
       each earlier turn back the same way every time, which is what they need.
     - **The canary** (`src/scripts/assistant_canary.py`) replaces R3's probe: five asks, about
       $0.08, at Craig's word at each monthly delta review; never in CI.

### 2026-10-13 — Group X, batch X8

263. **X8's choices: one describer for failure words, a lower bound on the API wherever the web
     assumed one, a committed OpenAPI description, and a web build that says its commit.**

     - **The worker keeps reads from the page's origin and the configured API's**
       (`VITE_API_URL`, compiled into the worker), each person's in their own partition as
       before, and sign-out deletes the cache.
     - **`describeError` replaces raw text**: "No signal — showing what's saved." for `fetch`
       failing, "The archive had a problem. Try again in a minute." for a 5xx with no words of
       its own, "This screen needs the newest version." for a value this build cannot read or a
       missing chunk, with a Reload banner. A refusal the server explains (a 409, a handled 503)
       keeps its own sentence, and so does an error the app raised in words. Pages with their
       own offline wording keep it.
     - **A failed chunk reloads once a minute at most** (`vite:preloadError` and the error
       boundary), so a page cannot loop.
     - **A crash answers inside CORS** (`UnhandledErrorMiddleware`, registered before
       `CORSMiddleware`): a 500 with the server-fault sentence and the traceback logged.
     - **Readiness adds `tmdb` and `brave`, presence only**; the daily check names either when
       missing. The close-out gate checks every field reads `configured` and that
       `/version.json` on the web reports the merged commit.
     - **The contract test reads `lib/api.ts`**: each parsing function's path, method and zod
       expression, evaluated against the real schemas, walked against the response model in
       `packages/shared/openapi.json`. The API's `test_openapi_snapshot.py` fails when that file
       is stale. **Where they disagreed (158 fields), the API took the bound the web already
       assumed** (`ge=0` on counts, `gt=0` on ids, page sizes and TMDB numbers, `ge=0.5` on a
       rating), not the other way round: both sides now say the same thing, and a value outside
       it is a 500 with its traceback in the API's log and "The archive had a problem" on the
       screen, rather than a screen of raw JSON. Nothing counts those 500s yet; the daily check
       does not read the API's errors. The audit log's
       `actionType` is now the table's five values.
     - **The CSP names `api-production-a8fe.up.railway.app` and drops Supabase and Sentry.** A
       new API host, or Sentry switched on, needs `vercel.json` changed with it. This is a
       `vercel.json` header change, deployed by the merge like any other file in it.

264. **Mark edits, moves and deletes copies; restoring stays Craig's. Supersedes #37.**
     #155 let Mark add a disc and kept editing as Craig's, which left Mark unable to correct
     a disc he had added, or to move one: a copy's location is its section and shelf on the
     edit form. Craig's answers, 13 Oct: "1) yes 2) yes 3) write up as diff batch". So
     `PUT` and `DELETE /collection/{id}` take either person, and the film page shows Mark the
     copy's Edit, Mark damaged, Add a copy and the upgrade prompt. *Why it is safe:* the audit
     row names whoever acted, a delete is soft, and a stale edit is refused (#42). **Still
     Craig's:** the Trash and restoring from it, the audit log, the live eBay check and sale
     panel (T6), and photo uploads and deletes, because a photo delete is a hard delete with
     no audit row. Because Mark cannot restore, Move to trash now asks first, for both people.
     Moving several copies at once is Batch Y2, planned and not built.

265. **Y2 moves discs from anywhere through a tray, scanning included.** Craig, 13 Oct: "this
     probably wouldn't be entire shelves but multiple items from anywhere to anywhere", then
     "Go" and "Include it" for scanning. So Y2's draft (filter the Archive to one shelf, then
     select) is replaced. *How:* a Move discs page finds each disc by search or scan with
     W3's finder, now shared with Loans; picks go into a tray kept on that phone; one place,
     one request. *Rejected:* a select mode across the Archive's three virtualised layouts,
     which would touch all three and still not help with a pile of discs in hand.
     **`POST /collection/move` carries a place per disc**, so "Move them back" is the same
     endpoint with each disc's previous place, not a second write path. Each disc is checked
     against the version it was picked at (#42); **`baseUpdatedAt` is required here**, unlike
     the edit's, because a tray can sit for an afternoon. A stale disc is left alone and stays
     in the tray at its new version, so moving it anyway is a second, deliberate act. **Online
     only:** queueing a many-row move offline would need #42 across a queue. **A scan names a
     film, not a copy** (none of the imported discs carries a barcode), so the person still
     picks the disc when a film has several.

266. **A disc's location text follows its pickers, and the delete question stands alone.**
     Mark's feedback on Y1, 13 Oct, both on 12 Angry Men. (a) He changed the shelf from 3rd
     to 4th; the copy form clears the text when the section changes but not the shelf, so the
     text kept "Front 3rd shelf" and the film page showed both places. The form now clears it
     for a new shelf too, and **the API recomposes any text that names a different place from
     the pickers**, so a phone still running the old app cannot write the mismatch either.
     Text naming the same place is kept as written ("Front 4th Shelf", capital S). Read-only
     on 13 Oct: 1 of 1,885 live discs disagreed, this one, so the rule changes no other row;
     re-saving that copy corrects it. (b) Nothing was deleted: Y1's first tap on "Move to
     trash" grew a warning above the buttons, which pushed "Yes" off a phone's screen and
     left Save in its place, and Mark tapped Save. While it asks, the footer is now only the
     question, "Yes, move to trash" and "Keep it", scrolled into view.

### 2026-10-14 — Group X, batch X6

267. **X6's choices: the used-to-New factor is measured from the stored values, a value from
     before X6 is priced again at once, and the title must open the listing everywhere.** X6
     carries out #256 (amending #209); this records how.

     - **A used copy's value:** the median of the format's standard-edition used listings
       (Like new, Used, Very good, Good, Acceptable, X1's pool) when there are three or more;
       otherwise New's median, with three or more, times the factor. Open box, "not stated"
       and collector editions value nothing; too few of both is not priced. Every row keeps
       both groups (median and count), the range behind the value, and its factor.
     - **The factor is measured, not set.** Two sources disagreed by format (11 Oct references,
       by condition: 4K 0.60 from 59 films, Blu-ray 0.69 from 113; 14 Oct pooled references:
       4K 0.71 from 27, Blu-ray 0.59 from 19), so no constant is trusted for long. Each format's
       factor is the median used/New ratio over stored films with three or more of each,
       capped at 1.00; 0.60, the low end of what was measured, stands in until a format has 20
       such films. A run measures it at its start and, at its end, re-scales every New-based
       value to the factor its own prices give, so the collection rests on one factor per
       format. The film page's live check, the upgrade prompt and the listing link read the
       same factor, so each shows what a run would store.
     - **A value from before X6 is due at once** (no `used_count`) and counts in no total, list
       or film page until a run values it again. So the scheduled runs of 15 and 16 Oct 04:00
       UTC (750 calls each, the usual share) re-price all 1,454 film-formats, not the 1 Nov
       run, and Home shows no total, then a partial one, until 16 Oct. *Rejected:* showing
       new-copy prices under "as used copies" meanwhile, and scaling them by a factor without
       their listings.
     - **The title-opens rule is the shared matcher's now**, so the film page, the valuation,
       the deal scan's usual price and the scan itself apply one rule. Its seller words gained
       labels and import words seen opening a listing of the film itself (Lucasfilm, Walt, 20th
       Century Fox, Zavvi, HMV, import, EU, DVD, BBC, factory) and its window grew from four
       words to six; every word before the title must still be one of them. A word a title can
       start with stays out ("Home" would file *Home Alone* under *Alone*). On the 20 live
       searches of 11 Oct and the two fixtures it refuses 40 more listings, about three in four
       another product; the rest are the film behind a person's name ("John Carpenter's
       Christine"), a stated failure rather than a wrong number.
     - **"Series" alone stays legitimate** (X1's "Collector's Series"); Staffel, Staffeln, mini
       series and miniseries join complete series, TV series, season and "series N". The rule
       is off for the 34 TV titles (`movies.is_tv`; the web sends `isSeries` from `mediaType`).
       "Not 4K UHD" is removed whole before the format is read; "Steelbooks" is a collector
       edition.
     - **The sale panel pre-fills from the stored value**, and the upgrade prompt and listing
       link from the live check's. The bid trial's asking price follows the same rule, as
       "the valuation's own rule" says it does.
     - **Responses cached on a phone before X6 still parse** (zod defaults); a copy's value
       cached before X6 reads as not valued yet, as the API now treats it.
     - **Expected values moved by #256, not by accident:** the captured Blade Runner Blu-ray
       stores £5.45 from 24 used listings, not £9.99 from 29 New; its 4K £18.83, not £24.99;
       Jaws's Blu-ray stays £6.73. The tests that pinned the old figures say so.

### 2026-10-14 — Group X, batch X4

268. **X4's choices: the credential steps done by a session at Craig's word, a copy that is
     data and not a `pg_dump`, and a drill that restores the copy before it is encrypted.**
     Carries out #257.

     - **The credential steps were a session's, at Craig's word** ("can you do it for me with
       option 2", 14 Oct). This overrides the ledger's "not done by an agent" for these three
       only. The session created `mcu_backup` with a generated password nobody has seen
       (`CREATE ROLE … LOGIN`, read-only by default, no admin rights, no role memberships,
       made in SQL, not Neon's Roles page, whose roles join `neon_superuser`). It wrote the
       role's direct (unpooled) address to `~/.mcu-secrets/backup_database_url` (mode 600) and
       piped it into the `BACKUP_DATABASE_URL` repository secret. It built `age` 1.3.2 with Go
       into `~/.local/bin`, because Homebrew's build sandbox cannot fetch Go modules on macOS
       13, and made the key pair at `~/.mcu-secrets/backup-age-key.txt`. **Still Craig's: a
       copy of that private key off the Mac** (`OWNER-ACTIONS.md`); without it, losing the Mac
       makes every copy unreadable.
     - **A copy is data, not a `pg_dump`:** one CSV per table and a manifest (revision,
       columns, rows), in one read-only REPEATABLE READ snapshot. `pg_dump` cannot take a
       table without its credential column, and the schema is the code's anyway: a restore
       runs `alembic upgrade <revision>` first, clears what migrations seeded, loads each
       table in foreign-key order with its own triggers off (derived fields and timestamps are
       in the copy) and its foreign keys checked, fills fresh 256-bit invite links, resumes the
       two sequences, and compares every table's rows with the manifest.
     - **Withheld:** the six tables production's read-only role was refused (refresh tokens,
       calendar-feed tokens, push devices, rate limits, `ebay_accounts`,
       `ebay_connect_states`), plus `profiles.pin_hash` and `movie_night_sessions.invite_token`.
       The copy checks the catalogue each run and refuses when the role can read any of them,
       or cannot read any other table or column, naming each. So a migration that forgets
       the grant (`AGENTS.md`) fails the next Sunday's run rather than leaving a table out.
     - **The drill restores the copy the run just took, before encryption**, into a Postgres
       17 service on the runner: the runner never holds the private key (#257). It also fails
       when the copy is not at the code's newest migration. Decryption was proved once on the
       Mac with the first artifact (14 Oct): 49 tables, 99,822 rows, no PIN hash.
     - **Measured on the first run (14 Oct, by hand):** 26 MB before compression, so about
       0.11 GB a month of Neon's free 5 GB egress, under the 0.4 GB estimated; 7.7 MB
       encrypted; the whole job about a minute. Weekly on Sundays 03:30 UTC, the drill on the
       1st at 04:30 UTC and on every manual run.
     - **Restores go into a new Neon branch** (`docs/restore-runbook.md`): the schema dropped
       and recreated on that branch only, the copy restored and checked, then the switch,
       which is a hosting change and Craig's.

### 2026-10-14 — Group X, batch X5

269. **X5's choices: a film only watched has a row and no copies, "owned" is a film with an
     owned copy, the year excludes when both are known, and every write to history is a plan
     first.** Carries out Craig's decision of 11 Oct; amends #158.

     - **A film the feed names and the catalogue lacks gets a row of its own** (title, year,
       TMDB id; no copies) and the watch goes on it, keeping the feed's TMDB id
       (`watch_log.tmdb_id`, migration 054). The feed never falls back to a title. *So an
       unidentified owned film watched now gets a twin row, which its identification later
       merges into; X9 should let a merge into a row with no discs through without asking.*
     - **"In the collection" means a row with an owned copy** (`owned_film`, beside
       `owned_copy`). Home's Films, Identified, genres and decades, the movie night deck,
       completion sets and the per-person counts now ask it; until X5 they counted every live
       row, so wanted films were in them too (Home showed 1,917 films where 1,896 are owned:
       part of UX48-05, which X12 no longer needs to fix for Home). Watch-centred lists (Most
       rewatched, Top rated, "You've watched") keep films only watched: they are watches.
     - **The year rule (#158 amended):** a title candidate whose year is known and more than
       one from the entry's is excluded; an unknown year on either side never excludes, which
       is what #158 protected.
     - **The file import no longer identifies** (`MatchingEngine` put three diary films on the
       wrong owned rows, CT46-01); identifying owned films is T9's. Its tests went with it.
     - **The backfill and the 15 are plans first**, as T9's identification is: `plan` writes
       nothing (it runs on the read-only role), uses T9's identifier with no web search, and
       saves the exact decisions; `apply` writes them once, at Craig's word, re-checking each.
       Dry runs on 14 Oct: Craig 579 unrecorded entries → 56 on owned films, 1 on a listed
       film, 436 on 397 films to add, 86 doubtful; Mark 177 → 56, 1, 101 on 95 films, 19
       doubtful. The 15: 7 to move, 8 doubtful (TMDB holds another film of the title within a
       year of the logged one). Doubtful entries go to Craig as CSVs in `.letterboxd-export/`.
       56 of each person's "owned" entries match now and did not in September because T9
       renamed those films to TMDB's titles after the import.
     - **The weekly sync is the 08:00 job's** (`sync_due`: anyone with a username unsynced
       for 6.5 days, `trigger = cron`); a failure is recorded on its run and never fails the
       job. **The job has no TMDB token**, so a film it adds keeps the feed's title and year;
       Sync now in the app fills in up to 20 such films each time. *Rejected:* adding the TMDB
       token to `cron-reminders`, a hosting change of Craig's.

### 2026-10-14 — Mark's feedback: the Lounge's sides, and a year in a search

270. **The Lounge's two sides are its shelves, detail typed beside a section is kept after
     it, and a search ending in a year is read as a year.** Mark's feedback, 14 Oct; amends
     #266. Both taken at Craig's word ("yes to both").

     - **The Lounge side was lost by #266.** Mark chose Lounge and typed "Right Hand Side";
       #266 dropped any text naming a different place from the pickers, and text naming no
       place counted as different, so the copy saved as plain "Lounge". Two copies lost their
       side that way (Nope and Us, both 4K, 14 Oct; the typed text was never stored). Every
       section without shelves had the same fault.
     - **Left and Right go in `shelf`**, as Front's and Back's shelves do: one column, one
       filter, one move. The pair is fixed (`LOUNGE_SIDES`), so a side holding nothing is still
       offered; the facets serve each shelf's `label` ("Left hand side") and each section's
       `shelfNoun` ("side"), so the web names them without knowing the rule. Picked sides are
       written "Lounge Cabinet - Right Hand Side", as the imported copies already were, and
       `parse_location` reads a side out of Lounge text (only once the section is the Lounge:
       "Left Hand Side Small Cabinet Fish Room" is a cabinet). *Rejected:* only undoing #266's
       rule, which keeps the side as free text with no picker or filter, and is not what Mark
       asked for.
     - **Migration 055 fills the side in from the text**: 164 live copies (96 right, 68 left)
       and 160 in the Trash. It is not optional: once the parser reads sides, a Lounge copy
       without one would lose its text at its next edit. The downgrade clears the sides; the
       text is never touched.
     - **Text naming no place, typed beside a chosen section, is kept after it**: "Garage - top
       row". With the section in front, the text still says where the disc is when read alone,
       as the export reads it. *Rejected:* storing it exactly as typed (before #266), which
       leaves "top row" in the export with no section. An app from before the side picker that
       sends "Right Hand Side" beside the Lounge gets the side read from it.
     - **The add form's TMDB search** shows all 20 of TMDB's first page (was 10: the 1974 Texas
       Chain Saw Massacre, spelled so by TMDB, was 14th for "The Texas Chainsaw massacre"), and
       a search ending in a year ("… 1974", "… (1974)") also runs as the title filtered to that
       year, **films released that year first**, then the search as typed, because some titles
       end in a year ("Blade Runner 2049"). TMDB's year filter also matches re-releases, which
       is why the sort is by each film's own year.

271. **The Archive lists the films still to identify, for Mark to fix from their pages.**
     Mark's request, 14 Oct: "a drop down for unidentified" among the filters, to fix his
     oddly worded titles at leisure. He can already identify a film from its own page (the
     identify panel shows on any film TMDB has not matched, and `POST /movies/{id}/identify`
     is open to a viewer); what he lacked was a list of them.

     - **"Still to identify" is the Identify films page's own term** (Batch T9): no TMDB id,
       and not set aside as a TV series or not a film. 155 of the 190 owned unidentified films
       on 14 Oct; the 35 set aside are left out, because they cannot be identified as films and
       offering them invites a wrong match. A skipped film is still listed.
     - **A `toIdentify` filter on `GET /movies`** and a `toIdentifyMovieCount` on the facets,
       which names the option ("Still to identify (155)") and hides it at 0, by #154's rule.
       **The Archive only:** a smart collection does not save it, because the list empties as
       it is worked through. Identifying a film refreshes the count.
     - *Rejected:* opening the Identify films page to Mark. It is quicker per film, but it is
       an admin page with merges and undo, an access change that was not asked for. The
       queue reads live, so a film Mark identifies leaves Craig's queue too.

272. **A film is flagged to identify exactly when "Still to identify" lists it; the phone's
     open Filters panel is a history entry with a "Show N films" button.** Mark's feedback,
     15 Oct, after working through about 200 unidentified films.

     - **The badge and the filter disagreed.** The card's "Identify", the list row's "Needs
       identification" and the film page's "Which film is this?" read `tmdb_id IS NULL`; #271's
       filter also leaves out the 35 films set aside as a TV series or not a film. So
       Broadchurch, set aside as TV, was flagged but never listed. Each list item and film page
       now carries `setAsideAs` (`tv`, `not_film` or null, from `identify_lookups`, one query a
       page), and the web's `needsIdentifying()` is `!identified && !setAsideAs`, #271's own
       predicate. A set-aside series shows "TV series"; its page says why it has no match, and
       "Identify as a film" still opens the panel for one set aside in error.
     - **The phone could not reach a filter's films.** The Archive's grids are virtualised in a
       `flex-1 min-h-0` scroll box under the filter bar; the open panel is taller than a phone's
       screen, so the grid measured 0px at Pixel 7 size and there was nothing to scroll to. Below
       1280px the Archive's open panel is now a history entry (`location.state.filtersOpen`), so
       the back gesture closes it instead of leaving the app, and it ends in "Show N films".
       At 1280px and over, and in a smart collection's editor, it is plain state as before.
     - *Rejected:* capping the panel's height so the grid peeks below it. Two nested scroll
       areas on a phone, and the count in the row already answers "did that filter do anything".
     - **Not decided here: identifying TV series (Mark's points 1 and 2).** TMDB numbers films
       and series separately, so it needs its own column, not `tmdb_id`, which about 40 modules
       read as a film's id. Proposed to Craig as one batch, `OWNER-ACTIONS.md` item 31.

273. **A TV series is identified from TMDB, with its own id; the 34 set aside join "Still to
     identify"; a read-only check finds the series matched as films (Batch Y3).** Mark's
     feedback of 15 Oct, points 1 and 2, built at Craig's word the same day ("lets build it
     now", on `OWNER-ACTIONS.md` item 31). **Supersedes #214 in part** (T9 set series aside
     because the app matched films only) **and #271's and #272's exclusion of set-aside series.**

     - **`movies.tmdb_tv_id`, not `tmdb_id`** (migration 056). TMDB numbers films and series
       separately, and about 40 modules read `tmdb_id` as a film's (values, specs, streaming,
       reviews, Letterboxd, the identify queue): a series' number there would fetch whichever
       film shares it. A row holds at most one of the two; identifying it as one kind clears
       the other, so a series matched as a film is corrected from its page, and back.
       `identify_lookups.media_type` says which index a lookup's id is from, and the audit
       keeps a series' id as `tmdbTvId`, so nothing reading `tmdbId` meets a series' number.
     - **A series fills in what a film does**, from `/tv/{id}` with `aggregate_credits`
       (the whole run's cast, not the last season's), `videos` and `external_ids`: first-air
       year, no runtime (a per-episode figure would have "under two hours" find a sixty-hour
       series), TV genres also filed under the film genre they cover (War & Politics under
       War) so the genre filter finds them, creators as writers (`movie_credits` has no creator
       role and creators nearly always write), `is_tv` true so values keep the series rules.
     - **"Still to identify" is now: neither id, and not set aside as not a film.** The 34
       series T9 set aside are listed again, to be identified as series; the panel offers
       TMDB's series first for them ("Which series is this?") and after the films otherwise.
       Craig's Identify films queue, the dry run and the search-beyond list leave a series
       identified out; the stats count it identified; its streaming offers come from TMDB's
       series providers. Letterboxd links and price alerts stay films' only.
     - **Finding the rest is a report, not a change:** `src.scripts.find_series_as_films`
       names an identified film when TMDB has a series of the same title with five times its
       votes and at least 50, or a disc is grouped "TV", or a replaced spreadsheet title has
       T9's series words. Mark or Craig correct each from its page. It reads in a `READ ONLY`
       transaction, or over HTTPS with the read-only role from a cloud session.
     - **Not checked against a real TMDB answer:** the building session had no TMDB key. The
       series model follows TMDB's published shape with every field optional; the first live
       identification is the check.
     - *Rejected:* storing series in `tmdb_id` with a kind column (every reader of `tmdb_id`
       would need the kind, and one that forgot would fetch a stranger's film); re-identifying
       the suspects automatically (a series sharing a better-known film's name would be
       overwritten with nobody looking).

274. **The series still to identify are identified by a pass where TMDB leaves no doubt; Mark
     chooses the rest (Batch Y3, follow-up).** Craig, 15 Oct, asked for #273's two remaining
     steps to be done rather than left to Mark and him; this session could reach neither TMDB
     nor the live database, so he chose a pass he runs at the Mac, in T9's shape (#214).

     - **The same list Mark sees.** The Archive's "Still to identify" rule moved to
       `services/identify/waiting.py`, and the pass reads exactly it, on the shelf.
     - **Sure, or Mark's.** It proposes a series only when TMDB has one of that title (searched
       as a series is sold: "Broadchurch", not "Broadchurch Series 1 - 3"), or one with five
       times the votes of every other of that title and at least 50, its first-air year within
       a year of any the title gives. Several alike (The Office, 2001 and 2005) or none at all
       are left for Mark, with what TMDB offered.
     - **Dry run, report, then the exact plan.** The dry run writes nothing (`READ ONLY`); the
       live run applies the plan Craig read, re-checking each title, audited `auto` with its
       evidence, undoable from Identify films, and **never merges**: a series another title
       already holds is left for Mark, named.
     - *Rejected:* doing it from this cloud session (no Postgres connection leaves it, and its
       role is read-only by design, #236); applying without a report (46 identifications nobody
       read first).

275. **An identified film can be in doubt; a copy can move alone; an inferred edition says
     "probably"; the old paths' films are re-checked at the Mac (Batch X9).** CT46-01 found 30
     copies confidently the wrong film and CT46-03 that the app's own year checks blamed the
     page. Craig said go on sitting 4 with "code here, data at the Mac", 15 Oct.

     - **A doubt is its own row** (`identify_doubts`, migration 057), not an identified film's
       lookup turned back to "needs you": the lookup records how the film was identified, and
       its constraints tie "identified" to a TMDB id. One open doubt per film and source, or per
       copy and source. A doubt Craig kept is not raised again by that source while the film
       stays as he left it.
     - **Identifying a film again settles every open doubt about it**, by whichever page it is
       done, and the undo opens them again; a merge carries a film's doubts and its undo brings
       them back. Undoing a correction of a film that was identified before now puts its lookup
       back as it was, not into the queue.
     - **The spec and review jobs raise a doubt only when the page names the film** by T9's
       rule (its title, original title or a replaced sheet title) and the film is identified.
       A remake's page names the film too, so Craig keeps the film with a tap and the page goes
       back to "pick the right page"; correcting it chooses the page again for the next run.
       The 36 notes written before X9 are left as they are: the re-check asks about the films
       behind them from their sheet rows.
     - **A copy moves on its own** to the collection's film of that TMDB id, or one made from
       TMDB's record; watches stay with the film they are of. The undo removes a film the move
       made only when no copy, watch or want has come to point at it.
     - **`edition_source`** (migration 058) marks an edition the spec job inferred, by how its
       page was settled. The backfill marks only editions no audit row shows a person setting.
       Either person confirms (as either edits, #264); sending the same edition back, as "mark
       damaged" does, confirms nothing.
     - **Release names are compared by T9's rule as well as the old one**, exact matches only:
       "Alien" is not "Aliens". `fold` reads "Vol." as "Volume", for identification too.
     - **The re-check never re-identifies.** It sorts T9's answer into a verdict; `--apply`
       raises a doubt for every disagreement (`unsure` included: the review's Good Fellas is
       one, since T9 will not choose between a namesake and the real film), at Craig's word.
     - *Rejected:* re-identifying the old paths' films automatically (T9 asks about some of the
       30, and a wrong bulk change is what CT46-01 is); deleting `MatchingEngine` now (X10's
       one title rule replaces its helpers, and its evaluation script still runs it); turning
       the 36 old year-conflict notes into doubts in a migration (27 of them were wrong pages,
       correctly refused, and would each have cost Craig a tap).


276. **Mark settles identification doubts from the film page (Batch Y4); partly supersedes
     #275's "Craig settles each one".** After item 32 raised 384 doubts on 16 Oct, Craig asked
     for Mark to verify them in the app, chose the full version over finding-only or a list,
     and said go the same evening. Mark had already worked through the unidentified films
     from their pages (#271–#273).

     - **Three Identify routes take any signed-in person:** keeping a doubt, moving one copy,
       and the read-only TMDB search the move uses. Correct match was already his (#273) and
       settles every doubt on the film. Each audit row names who. The queue, the doubts list,
       Recently identified, its undo and set aside stay Craig's.
     - **Mark finds them** with the Archive's "In doubt (N)" filter beside "Still to identify",
       and an "In doubt" flag on a card or row: an identified film with an open doubt, counted
       as Identify films counts them.
     - **The film page lists every open doubt**, where X9 showed the oldest, each with its note,
       the copy it names, T9's proposal and up to three lines of evidence, and the three
       actions. "Move only this copy" shows only where the doubt names one copy of a film with
       others, as X9's Identify page offers it. `identificationDoubt` stays as the oldest, so a
       phone with an app cached before Y4 still shows the note.
     - **A keep is now listed under Recently identified ("kept as right") and undone there**,
       opening the doubt again; refused once the film is identified as another since. Until
       Y4 a keep had no undo. Every recent row now shows who did it.
     - **Mark's keep counts as Craig's would:** the re-check does not raise that film again
       while it stays as he left it. If he keeps a wrong film, nothing prompts again; Craig
       sees it, named, on Recently identified and can undo it.
     - *Rejected:* finding-only for Mark (the tap that clears about 370 right films would stay
       Craig's); a list sent to Mark outside the app (the same, and no audit); opening the
       whole Identify page to Mark (merges and set-asides rewrite more than one film, and the
       queue is Craig's working list).


277. **Mark's 16 Oct points (Batch Y5): series discs are added and moved as series, Film Noir is
     TMDB's keyword, and a disc TMDB lacks is added by its title.** Mark raised three, Craig
     approved all three on 16 Oct and chose TMDB's keyword for Film Noir.

     - **A series is a third way to name a film on the add form and for a move.** The add
       form's search lists series apart (`series`), and the move's search answers
       `seriesCandidates`, rather than mixing them into the films: an app cached before Y5
       reads only the films, and would otherwise offer a series' id as a film's. The copy goes
       on the collection's row for that series (`tmdb_tv_id`, unique since Y3's migration
       056), or one made from TMDB's record exactly as Correct match makes one.
     - **"Move only this copy" opens searched on the doubt's own title** (the sheet's, as the
       re-check raised it), so the three series discs are one tap from their doubts. Moving
       them is Craig's, in the app: the agent identifies and moves nothing.
     - **Film Noir is `movies.tmdb_keyword_ids`** (migration 059), every TMDB keyword of the
       film, not a noir flag: the filter is `keywordId`, and the Archive offers 9807 as "Film
       Noir" with the genres. Null is "not fetched", an empty list "TMDB has none", so the
       backfill knows what is left. Every path that fetches a full record now fills it.
     - **The backfill is a script, dry run by default**, at 8 calls a second, touching only
       null rows. Its writes are metadata, as an identification's are, so they are not audited
       one row per film; the run's counts are its record.
     - **A disc TMDB lacks is added by its title and filed as set aside, not a film**, by
       whoever added it, so it never sits on "Still to identify" waiting for a match that does
       not exist. A second copy under the same title finds that row and meets the duplicate
       prompt. Craig can put it back from Identify films as any set-aside title.
     - **With a barcode held, a series or a title-only add skips the barcode confirmation**:
       the barcode cache knows films only, and the copy still carries the barcode, which the
       next scan finds as an owned disc.
     - *Rejected:* IMDb's "Film-Noir" genre (the app has no IMDb source to read it from); the sheet's
       "noir" groupings (48 rows, a shelf grouping, not a film's property); one combined
       film-and-series result list (an old cached app would add a series as a film); a boolean
       `is_noir` column (the next keyword Mark asks for would need another migration).


278. **The 378 open re-check doubts are settled from one agreed plan, 17 Oct.** Mark asked for
     them to be settled "to what you think they are"; Craig agreed the plan Claude proposed
     (`scratchpad/doubts-plan-17-oct.md`) with five answers (Carrie 1976, Crossroads 1986,
     Fright Night 1985, Vice Versa 1948, bin the old Ghostbusters 2 copy) and three exceptions
     of his own (the Pelham and Journey Blu-rays are the 2009 and 2008 films; French
     Connection II's row holds one copy of each film, so one copy moves).

     - **The plan:** 370 kept, 6 corrected (Arsenic and Old Lace 1944, Holiday 1938, X2, A
       Tale of Two Cities 1958, and the Planet Earth II and Last Chance to See series), 1 copy
       moved (to The French Connection), 1 copy binned. A keep needs the identified film to
       be far better known than any namesake (260 by ten times the votes or more) or the
       copy's grouping or shelf to say which; the rest were Craig's.
     - **`src.scripts.settle_doubts` applies it through the app's own actions** (keep,
       correct, a series identification, move one copy, Delete), each audited as Craig and
       undone from Recently identified or the Trash. A dry run checks every entry first; an
       entry overtaken since the plan is skipped, never forced, and a correction that would
       merge is refused.
     - *Rejected:* settling by votes alone (a remake often outvotes the classic this
       collection holds); writing the statuses in SQL (no audit, no undo); asking Mark about
       all 378 (he asked not to be).


279. **A doubt shows only while what it is about is still owned (Batch Y6).** On 17–18 Oct a
     re-check doubt outlived the copy it named, binned by #278's plan: its film had no owned copy,
     so the Archive and the film page never showed it while Identify films counted it, and Craig
     could not find it. He chose this on 18 Oct from two options.

     - **One predicate, read everywhere** (`showing_doubt()`): an open doubt on a live identified
       film whose named copy is still an owned copy of that film, or, naming no copy, whose film
       has one. Identify films' list, overview and the daily check now ask what the Archive and
       the film page already asked.
     - **Nothing is written when a copy goes.** A binned or sold copy's doubt stays `open` in the
       table and hides; restoring or unselling the copy shows it again unchanged. Every path that
       bins, sells or restores is covered by the rule, including ones not yet written.
     - **Counts are films where the Archive's are.** "Identified, in doubt" counts films, equal to
       the Archive's "In doubt (N)"; the daily check counts films with a fortnight-old showing
       doubt. The doubts list stays one card per doubt and says both numbers when they differ.
     - *Rejected:* settling the doubt when its copy is binned and reopening it on restore (B): a
       new status and a migration, hooks in about four bin paths, three restore paths and the
       sell path, and a rule for film-level doubts when the last copy goes; each missed hook brings
       the fault back. Its one gain, that the table's statuses match the screens, is not worth
       that. Hiding only when the film has no owned copy at all (A as first written): a doubt
       naming a binned copy of a film with other copies would still show, about a disc that is
       gone.


280. **X10 is slimmed to what still holds, at Craig's word on 18 Oct ("slim X10 as you
     recommend").** Re-measured read-only before code: the four title rules still disagree on
     7 of R1's 8 pairs; the 5 split films are one row each and only 1 owned film is
     unidentified (from 210 on 11 Oct); no owned copies share a barcode; 9 copy-less rows from
     the 18 Sep refresh remain, plus 3 of the same kind since.

     - **Kept in full:** the one title-key module and its pair-table guard, the dry-run diff,
       and the leftover rows at Craig's word with the count shown first.
     - **Narrowed:** the add form's lookalike check and the barcode warning stay, as cheap
       insurance rather than a fix for live harm: the lookalike reuses Search's check through
       the duplicate check the add form already makes, and the barcode warning names the copy
       the scan's banner already finds.
     - **Two levels, not one key:** `WORDS` keeps order and the article, for a page title read
       as a prefix (AVForums' "Dog Soldiers 4K Blu-ray Review"); `TITLE` is a catalogue
       entry's key, the article dropped, as Letterboxd's rule already dropped it. T9's
       `compare` stays the identification verdict on top of the same `fold`.
     - **Choices made building it:** `TITLE` drops edition words and a bracketed year as the
       catalogue's rule did, and the leading article as Letterboxd's did; Search's lookalike now
       drops the article too (a may, which the year still checks). A barcode on an owned copy is
       refused unconfirmed by the add, as the same film is, while the lookalike is asked only by
       the preflight check: it is a question, not a duplicate. The add form sends the film's
       title and year with the check rather than the API fetching TMDB for them.
     - **The leftover rows are a rule, not a list:** a live row with no TMDB id of either kind, at
       least one copy and every copy binned, and no watch, want or movie-night suggestion.
       `--apply` needs `--expect N`, the count Craig saw, and puts each in the Trash, audited,
       restorable. The dry run on 18 Oct found 12: the review's 8 were 9, and binning has made 3
       more of the kind.
     - *Rejected:* dropping the add-form and barcode criteria (Craig's alternative): both cost
       about an hour once the module exists, and the next import or title-only add can make an
       unidentified twin again; keeping X10 as written (two of its five findings are gone, and
       a criterion that cannot fail proves nothing).

281. **X11: shop prices shown, alerts without a limit, and a weekly ask for refusing shops.
     Amends the ledger's third criterion at Craig's word on 18 Oct (counter on `retailers`,
     half-requests rule, no live seeding; alert only on a stored fresh usual).**

     - **Re-measured first (read-only, 18 Oct):** 1 of 10 wants has a limit; no screen showed a
       shop price; the nightly run took 26-29 minutes on every night from 3 Oct (25-28 refusals,
       each waited 60 s). **No shop refuses every request:** 101 Films, Powerhouse and Second
       Sight each had 5-10 of 10 wants refused twice on each of the last 9 nights and a retry
       get through on some, so "refused every request for a week" matched none. The shops now
       give 1-2 prices a night (5-7 on 11 Oct); Zavvi has priced nothing since 12 Oct.
       `retailers.scrape_frequency` exists but `run_scrape` never reads it, and every live shop
       holds the default `weekly`: honouring it as it stands would have moved Zavvi and Arrow off
       nightly too.
     - **The rule:** a night counts against a shop when it refused, twice each, at least half of
       the requests it was asked (`REFUSING_SHARE`); `retailers.refused_nights` (migration 060)
       counts such scheduled nights in a row and any other night resets it. At seven
       (`WEEKLY_AFTER_NIGHTS`) the scheduled check leaves the shop alone until a week less 12
       hours after it was last asked, then asks it; if it still refuses it stays weekly, if it
       answers it is nightly again. "Run now" and dry runs ask every shop and never touch the
       counter. No stored schedule, no change to `scrape_frequency`.
     - **No live row is written.** Every shop starts at zero, so the first skip is the scheduled
       check after the seventh refusing night: about 26 Oct if the three keep refusing at this
       rate (Second Sight sits at exactly half on some nights and may not hold seven). A seed
       to start sooner would write live rows: Craig's word, count shown first. Until then the
       half-hour night stays.
     - **Alert without a limit:** a shop price strictly under the usual alerts, on the way down
       as a limit's does. The usual is `ebay_price_refs` for the film and the format read off
       the shop's listing (not the want's, 8 of 10 name none), as a New copy's (`yardstick`),
       from a ref fresh within 14 days; a limited or other non-standard edition, a non-GBP
       price, or no fresh ref means no alert. Nothing calls eBay from the shop check. The body
       names the usual and its listing count. A want with a limit is unchanged.
     - **Shown:** `GET /wanted` carries `shopPrices` (each shop's newest check for the want,
       cheapest first: shop, price, date, the listing's title, its link); the card lists them
       with the day, or says none was found. The Retailers screen says "asked weekly".
     - *Rejected:* a circuit breaker that ends a shop's night at its first refused-twice request
       (a night would be minutes at once, but it gives up the one price in four that gets
       through, which Second Sight and Powerhouse still delivered this week); honouring
       `scrape_frequency` (see above); a threshold below the usual such as V8's 30% (the ledger
       says "under", and an alert fires once per drop).


282. **X12 is split into X12a, X12b and X12c, at Craig's word on 18 Oct; X12a is built.**
     Re-measured first (read-only): the review's stale agent summaries and the API's films count
     were already fixed (X5, #269); live copies are 1,923 (1,335 discs, 588 downloads) over 1,899
     films with a copy, not 11 Oct's numbers.

     - **Split:** X12a counts, dates and the movie night; X12b phone polish and speed; X12c terms
       and tidying (two live steps at Craig's word). About three days, so three close-outs.
     - **Home:** "Films owned" (with a copy) and "Copies" with "N discs, M downloads" under it
       (`downloadCopies` on `/collection/stats`); the Formats chart says "Downloads" (copies
       carrying the download format, 588) and both charts say "(copies)", because "Digital" was
       also a shelf section with a different count (454).
     - **Dates:** one module, `lib/utils.ts`: `formatDate` ("11 Oct", "11 Oct 2026" outside the
       current year), `formatDateTime`, `formatMonth`, beside `formatShortDate` (always with the
       year) and `formatDayMonth`. Every `toLocale*String` date was moved onto them, and a test
       fails when a screen formats one by hand again (month headings on Releases and UK clock
       time on Price alerts are named exceptions). *Not done:* `formatShortDate` keeps its year
       in the current year, because its callers (watch dates, price history) want the full date
       and its tests pin that.
     - **Movie night:** the shortlist, the match event, the push and the night page read title,
       year and poster from the film when it is on the shelf (the snapshot only for a film nobody
       owns). **A match is now stored on the session** (`matched_suggestion_id`, migration 061,
       set when announced, with **no foreign key**: a suggestion already points at its session, and
       the second constraint is a cycle the restore drill refuses) and `GET /movie-night/{id}`
       returns it, so a night opened
       from the push shows it. This **departs from the old rule "no matches table: the votes are
       the truth"** (Batch 35): the column only remembers which suggestion the latest
       announcement was about, nothing reads a match from it but the page, and the votes still
       decide whether there is one. No backfill: nights that matched before show none.
     - **A copy's shelf once:** one `placeLabel` (`lib/place.ts`) for the film page, Move discs
       and Loans; it prints the recorded place, else the section and shelf.
     - **Tell Craig:** a line typed on Mark's You page (300 characters, at most 5 waiting) is
       stored in `craig_notes` (migration 062, both read-only roles granted) and appears in
       Craig's "Needs attention" row as "Mark says: …" with a Clear button (`DELETE
       /attention/notes/{id}`, admin). No push: Craig opens Home. Craig is not offered the form.
     - **Expectations that changed, by design, because a response gained a field:**
       `test_home_lists_the_problems…` (attention items carry `noteId: null`) and the shared
       `attentionSchema` test (the parse now returns `noteId: null`). No assertion was loosened.


283. **X12b: the phone's type, targets and speed (UX48-06, UX48-07).** Re-measured first, with R6's
     headless walker (Playwright, axe-core 4.10.2, 375 px, both themes) pointed at the current
     build and a seeded throwaway database, 29 of R6's screens, before and after.

     - **Gone before I started:** the dark primary button is 4.84:1 now (R6 measured 4.17:1; the
       token test pins AA), and axe finds no contrast or target-size *violation* on any measured
       screen (22 "could not decide" results over images and gradients, unchanged).
     - **12 px floor:** every `text-[9-11px]`, `0.5625-0.6875rem` and the two shared classes
       (`.page-kicker`, `.metadata-label`) became `text-xs`; small text on the measured screens
       went from 390 elements to 0. `MobileTabBar.test` pinned 11 px and now pins 12 px (the
       criterion changed it); the bar's side padding and tracking went so "Movie night" fits its
       75 px slot at 12 px. A test (`type-floor.test.ts`) fails when a size under 12 px returns.
     - **44 px targets:** `.list-link` (44 px tall) on Wanted's titles and review links, Trash,
       Identify's three title links, the Home shelf link and the privacy page's way back; the
       activity feed's whole row is the link; the top bar's avatar and assistant buttons are
       44 px; the skip link is. Targets under 44 px on the measured screens went from 142 to 70.
       **Not done, by design:** in-sentence links keep their line; 24 px-tall settings switches
       stay (WCAG 2.5.8's floor is 24); `Button size="sm"` is 36-40 px and is a button, not a
       list link. The ledger's "list links" are met; "every control at 44" is not claimed.
     - **Compression:** `GZipMiddleware` (minimum 1,000 bytes, level 5), innermost. Starlette
       leaves `text/event-stream` out, and a test pins that the app does not override the list, so
       the assistant's and the movie night's streams still flush.
     - **Archive list:** the query selects the 14 columns a card shows (`LIST_COLUMNS`), as
       columns rather than half-loaded `Movie` objects, which would break the next read of
       another column in the same session. On live data, whole rows are 5,462 kB for 1,927 films
       and the list's columns 287 kB (19 times less). **Its first screen renders before the
       rest:** the page asks for 60 films and for all of them together, shows the 60 as soon as
       they arrive and swaps in the full list, saying "Showing the first 60 of N films; loading
       the rest…" meanwhile, and if the rest fails keeps the 60 and says so.
     - **Not measured:** wall-clock times against production. R6's cold-open numbers (2.0 s on 4G,
       7.8 s on a weak link) came from a throttled rig reading production-sized data; mine reads
       a seeded database of three films, so only the bytes are measured here. Check on a phone
       after the deploy.


284. **X12c: terms and tidying (DS44-06, CT46-06, CT46-07, the rest of CR43-08).** Re-measured read-only
     on 18 Oct before code; the live counts are in the ledger. Two data steps stay Craig's word.

     - **TMDB's terms:** Settings ends with a "Film data" panel: TMDB's own logo (the
       `blue_square_2` SVG from themoviedb.org/about/logos-attribution, 2,577 bytes, downloaded at
       Craig's word on 18 Oct and saved unaltered as `apps/web/public/third-party/tmdb.svg` (not `brand/`, whose files a test requires to be byte for byte the design system's), so no CSP or
       hosting change) and "This product uses the TMDB API but is not endorsed or certified by
       TMDB". TMDB's page gives no required wording; this is the standard sentence. **JustWatch** is
       credited under the film page's providers and on the movie night's "Streaming on" line.
     - **TMDB data over six months:** `services/tmdb_refresh.py` refetches a film (or series) whose
       `last_tmdb_sync_utc` is older than 150 days, stalest first, 100 at a time, inside the
       calendar refresh (which a read triggers at most daily). It rewrites TMDB's fields and credit
       rows and nothing a person set. **A film with no sync date is left alone** (17 on 18 Oct): its
       age is unknown, and the first run must not write rows nobody expected. None is 150 days old
       yet (the oldest is 8 Sep; 1,051 films reach it on 5 Feb 2027, so 11 days of runs clear them
       well before 8 Mar). A failure on one film is recorded and the rest go on; a failure of the
       whole step is added to the calendar run's errors and never fails the calendar.
     - **Brave results:** `done` and `skipped` are the settled states (not `accepted`, whose fetch can
       be sent back and then needs the results). A settled lookup keeps only its accepted page, which
       the doubt checks read the title of; the deletion runs after the edition is read off the other
       results. For the 850 `done` lookups already holding results, `src.scripts.prune_spec_results`
       (dry run by default; `--apply --expect N`) deletes what remains: **9,456 results of 15,516
       on 18 Oct.** `test_a_disc_searched_under_a_misspelt_title...` changed its expectation from
       "keeps both new results" to "keeps the accepted page", which is the criterion.
     - **Completion sets:** an actor counts only for films they are top-ten billed in (both when the
       person is chosen and for the set's members; the old member rule was order 15); a credit TMDB
       flags `video` (a compilation: *Cinema 16*) and a film of 40 minutes or less (TMDB's discover
       by runtime, one call per set, `with_runtime.gte=1` so an unknown runtime is not a short) are
       left out. If the shorts call fails the set is left as it was and the run says so. The
       existing 40 sets change only when the refresh runs: **a live step, Craig's word.**
       **Found by the dry run on 18 Oct, after the merge (`fix/x12c-retire-unchosen-sets`):** of the
       40 sets, 22 would be created, 14 updated, 4 unchanged, so **22 existing sets (the background
       players) would have stayed beside their 22 replacements, 62 in all**. The refresh now also
       removes a set whose person is no longer chosen (a person chosen but skipped or failed keeps
       theirs); a dry run counts them. Nothing is removed until the refresh is run.
     - **Tidying:** the Supabase-era `migrations/001_profiles.sql` is deleted (nothing read it);
       `*.xlsx` is ignored by pattern (Craig's two catalogue spreadsheets stay, untracked and
       untouched); the duplicate #28 is noted in place, not renumbered (documents cite both);
       `group-start.md` cites #24, not #13.

285. **Batch 38: the end-to-end suite (Phase 13.10). Its shape, the ledger's amendments, and what it
     found.** Re-measured read-only on 19 Oct before code; built at Craig's go the same day.

     - **Shape.** `apps/e2e` (`@mcu/e2e`, Playwright 1.60.0) boots the production web build
       (`VITE_API_URL=http://127.0.0.1:8000`, served on `localhost:4173`: two origins, as Vercel
       and Railway are, never the dev proxy) against the real API on a throwaway Postgres. One
       worker, no retries, a fresh copy of one seeded database per browser. Four projects:
       `chromium`, `firefox`, `webkit`, and `jobs` (no browser: the five cron jobs).
     - **One fake outside world**, `apps/api/tests/outside_world/`, armed in every Python process
       the harness starts by `apps/e2e/fakes/sitecustomize.py`: a `MockTransport` under every
       `httpx` client **and under `httpx2`, the library the `anthropic` SDK brings**, answering
       by host (TMDB, eBay Browse/OAuth/Trading, Brave, Blu-ray.com, the shops, the model in the
       real streaming format, push services that decrypt what the app sent), plus a backstop that
       refuses any name lookup or socket to another machine. **It fails closed**: an unknown host
       fails the call and the case; a failure to arm ends the process (Python otherwise carries
       on after a failed `sitecustomize`); it refuses a database URL that is not local.
       `test_outside_world.py` pins all of it. Chosen over per-client dependency overrides
       because it is the only seam that also covers the cron subprocesses and the call sites
       that have none.
     - **Incident, disclosed:** the first chat case, before the `httpx2` cover existed, sent one
       request to api.anthropic.com from the Mac (a fake key, so a 401; the body held the system
       prompt with Mark's name and the date, and one test question). Nothing else left the
       machine. The gap is closed and tested.
     - **Amendments to the ledger's criteria, none dropped:** (1) *Import has no screen and no
       endpoint*: the case runs the real import CLI on the throwaway database and checks the
       screens. (2) *T8a's eBay alert is the eighth flow*, with its own case. (3) *CR43-07 is
       wider than the review said*: `test_cron_scripts.py` replaces `_run` with a fake, so the
       shop check and reminders had not run either; all five jobs now run as
       `python -m src.scripts.<job>`, in the e2e job's `jobs` project rather than in pytest (the
       seeded database and the app's own seed paths are already there). (4) *CR43-05* has two
       vitest cases (revert-the-fix proved) and a browser case. (5) The two-message chat is held
       to the wire by the fake model, which refuses a replayed block carrying an SDK-only field
       as the real API does.
     - **What it cannot prove, said plainly:** reading a barcode from a real camera (the typed
       digits take the same road); the tap on a push notification (the payload and URL the app
       sent are read, and the page that URL opens is tested); speech recognition (the dictation
       button is asserted where it exists and **skipped visibly on Firefox**, which has none).
       **WebKit cannot run on this Mac**: Playwright has no WebKit build for macOS 13, so the
       criterion's "green locally on all three" is met on CI for WebKit and locally for
       Chromium and Firefox.
     - **CI.** A seventh job, `e2e`, on pull requests, pushes to `main` and manual runs, **not on
       feature-branch pushes** (a PR commit already runs CI twice). Measured on CI: the job takes
       about 10.5 minutes (Chromium 2.1, Firefox 2.0, WebKit 2.6, jobs 1.2, the rest set-up and
       browsers), billed 11, on a base of 13 for the other six. A PR commit therefore bills about
       37 where it billed 26 (+42%), and a merge to `main` 24 where it billed 13. At this month's
       74 pull-request runs in 19 days that is roughly +1,300 minutes a month, plus one job per
       merge. The double run of the existing six jobs on every PR commit (push and pull request)
       is the larger saving, left alone here at Craig's recommendation.
     - **Where a browser is skipped, on record.** Dictation on Firefox (no Web Speech API). On
       WebKit under Playwright: the lost-answer replay (the replayed POST cannot be intercepted,
       so the answer cannot be lost; Chromium, Firefox and three vitest cases hold the logic) and
       the live match on an open page (the page's own stream did not show it while a second
       listener on the same stream received the night's events; **unproven for Safari, so the
       two-phone movie night in `OWNER-ACTIONS.md` 16b is what settles it**). The WebKit chunk
       case passed after one failure that was Playwright's `unroute` needing the very same
       matcher object, and failed once more before the chunk's return was confirmed ahead of
       Reload; if it ever flakes again it is a defect, not a skip.
     - **Found by the suite.** Fixed: (a) *a person's first message to the assistant could 500*
       (the usage read and the message both created the `ai_settings` row; the second broke its
       unique index), fixed with an insert that yields to the other, with a regression test
       that fails on the old code; (b) *Safari's wording for a removed chunk was not
       recognised* (`'text/html' is not a valid JavaScript MIME type`), so an iPhone met
       "Something went wrong" instead of the newest-version prompt; the pattern and a test were
       added. **Not fixed, for Craig to call:** (c) a first message in a brand-new conversation
       races the conversation's own record against the Yes/No card: the page copies the record's
       `pendingToolCalls` over the card the stream has just raised, so a slow link can wipe the
       card (the write stays pending on the server; reopening the conversation shows it);
       (d) a disc added by TMDB id alone whose answer is lost stays "never heard back" for
       good, since there is no film id to read it back by; (e) the barcode screen shows the raw
       code ("already owned on blu_ray"); (f) a refused connection counts as "may have landed"
       (the conservative choice, noted so nobody is surprised that the queue says unconfirmed);
       (g) *unproven, from the WebKit run only:* two votes cast within milliseconds of each other
       may each miss the match, since each transaction sees only its own uncommitted vote; the
       suite orders the two likes, and a real pair is seconds apart.
       **Also fixed:** `flushQueue` ran twice at once when `online` fired twice (or Sync now was
       pressed during the automatic flush), replaying a write twice and turning the second into
       a duplicate question; it is now one flush at a time, with a test that fails on the old code.
     - **Left out, with reasons:** Loans, Move discs, Identify films, doubts, watch history and the
       notification settings (not in the ledger; covered by API tests); visual regression and axe
       (R6 and X12b did them); the production CSP header (Vercel serves it, `csp.test.ts` holds
       it); a Chromium fake-camera barcode case (the real-device check stays Craig's, item 1d).

286. **Group Z is planned: one batch, Z1, for the four faults Batch 38 found and did not fix, at
     Craig's word on 19 Oct ("batch up the follow up items").** The faults are #285's items c, d,
     e and g: the chat card race, a TMDB-id add whose lost answer never settles, the raw
     `blu_ray` on the barcode screen, and two simultaneous likes missing the match.

     - **One batch, not four:** each is small and each is proved by a case the suite already has
       or is a few lines from; two are races, so top tier · high.
     - **Recommended fixes, to be re-verified before building:** (c) never let a conversation
       record overwrite a card the stream raised; (d) read a TMDB-id create back through the
       existing duplicate check, no new endpoint and no migration; (e) the one format formatter;
       (g) lock the night's session row while a vote is recorded, no migration.
     - **Left out:** the WebKit skips wait on Craig's two-phone check (`OWNER-ACTIONS.md` 16b);
       the double CI run on every pull-request commit stays Craig's call.

287. **Batch Z1: the four faults Batch 38 found, fixed (#285 c, d, e, g; planned in #286).** Each
     re-verified read-only on 20 Oct at `1faf99a`; all four were still there. Built at Craig's go
     the same day.

     - **(c) The Yes/No card.** A conversation record now counts only if it was asked for after the
       latest stream on the page ended; while a stream runs the stream is the authority, and an
       older record that lands later is set aside and the conversation read again. Why: the server
       writes a card when the stream closes, so any record asked for before then cannot know the
       card. Re-verification found it worse than recorded: React Query does not cancel a first read
       still in flight, so the refresh at the end of the stream joined the stale read and nothing
       read again. Rejected: comparing when an answer *arrived* (a read sent before the stream ended
       can arrive after it).
     - **(d) An add by TMDB id.** A lost create with no film id is read back through
       `GET /collection/duplicate-check`: no such film means it never landed (back to `queued`);
       otherwise that film's copies are compared exactly as an add by film id is. Either read
       failing leaves it unconfirmed. **Widened, same call:** a series add (`tmdbTvId`) and a
       title-only add (Y5) had the same fault and are read back the same way. No new endpoint, no
       migration.
     - **(e) Format names.** One server formatter, `services/format_names.py`, holding exactly the
       web's `FORMATS` (4K UHD, Blu-ray, DVD, Digital), with a test that reads the web's list and
       fails if they differ. Chosen over having the web format the barcode evidence because two of
       the sentences have no web step: a price-alert push, and the Trash's line. **Wider than
       recorded:** the grep found the Trash ("blu_ray + dvd · …"), the price-alert push ("This is
       the blu_ray, not the format you wanted"; its test fed it "Blu-ray", which hid it) and the
       offline banner ("Add a disc (blu_ray)"); all fixed. Listed, not changed: admin-only run
       errors (`last_error` in the valuation, bid-trial and spec runs), a CLI print in
       `fill_editions`, the CSV export's format column (data, not a sentence), and two label maps
       that say "4K" on purpose (the identify plan, eBay targets).
     - **(g) Two likes at once.** `record_vote` takes `SELECT … FOR UPDATE` on the night's row
       before anything else, so the second voter waits for the first to commit and then sees its
       like. No migration. No deadlock path: votes are written only here, and ending a night
       touches the session row alone.
     - **Proof that each fix bites, by reverting it:** (g) the race test (two real connections, 40
       nights, half with the gap held open) failed on night 2 at natural timing; (e) three server
       tests failed; (d) six vitest cases failed and the offline e2e case failed on the TMDB-id
       add; (c) two vitest cases failed and the chat e2e case failed ("the page read the
       conversation again": 1, wanted ≥ 2).
     - **Test changes, said plainly:** the existing alert test now feeds the code the runner really
       sets (`blu_ray`) and asserts "Blu-ray"; the existing "unlocks once answered" chat test's
       second record no longer holds the card (the server settles the call before it streams the
       reply). Neither loosens an assertion. The chat e2e case returns to the real order (no New
       chat first; the record held until the card shows). The TMDB-id offline variant runs inside
       the existing replay case, so WebKit's one recorded skip covers it and no new skip appears.

288. **Every naive-UTC column defaults to UTC, whatever the session's time zone (migration
     `063`).** Found 20 Oct while gating Z1: on a local Postgres set to Europe/London, two
     stale-edit tests failed on `main` (a stale edit got 200, not 409); CI's Postgres runs in UTC
     and passed them.

     - **Root cause, a code fragility, not a test quirk.** 54 `timestamp without time zone`
       columns defaulted to a bare `now()`, which Postgres casts to a naive timestamp in the
       *session's* zone; `set_updated_at` has always written UTC (`003`, `009`). A new disc's
       `updated_at` came from the default, every later one from the trigger. Under BST the
       default stamped 19:56 and the first edit's trigger 18:56, so the edit looked older than
       the version the stale edit was based on, `row.updated_at > baseUpdatedAt` was false, and
       #42's guard let it through. Production is safe only while Neon's session zone is UTC.
       Neon's live zone was **not checked**: `NEON_READONLY_URL` is not on the Mac.
     - **Fix.** Migration `063` sets each of the 54 defaults to `timezone('utc', now())` (the same
       value as the trigger's); `SET DEFAULT` rewrites no row and no table. The models use
       `src.models.base.UTC_NOW` in place of `func.now()`. Reverses cleanly.
     - **Tests.** A catalogue guard fails on any naive timestamp column whose default reads the
       clock in anything but UTC (so the next `server_default=func.now()` is caught in CI); a raw
       insert under `SET LOCAL TIME ZONE 'Asia/Tokyo'` must default to UTC; and the stale-edit
       case replayed under Tokyo must get 409. All three failed on the old schema even on a UTC
       database, because they set the zone themselves.
     - **Rejected:** pinning the app's connections to UTC (`server_settings`). It hides the
       defect for the app's own sessions only; a migration, a job's raw SQL or a `psql` session
       would still write local time. The defaults are the authority, so they are what changed.
     - **Not changed:** existing rows (if Neon ever ran outside UTC, their stamps are skewed;
       not checked), and `scripts/set_pin.py`, which sets a refresh token's `revoked_at_utc` to
       `func.now()` from Python (same class, only ever read as null or not null).

289. **Disc values and deals rest on what used copies sell for: option 3 of AA10's note, at
     Craig's word, 21 Oct** (`docs/reviews/values-and-deals-2026-10-21.md`; snags 23 and 24).
     The note found 75 of the last 90 deals were New listings judged against New asking
     prices, whose "usually" ran a median 2.2 times a used copy's going rate. Craig's five
     answers, all "yes, as recommended":
     - **Option 3.** Deals are judged at once against a used stand-in figure, and sold prices
       are recorded from now on; a disc with 3 or more sales in 90 days is valued at their
       median, postage in, and its deals judged against that. Mark's rule (mean of the 3
       lowest in 3 months) is not adopted: on asks it swings 0.49–1.87 of today's figure on
       the sample, and on sales the 3 lowest are damaged and disc-only copies.
     - **Every listing, New included, is judged against the used figure.** A New copy at a fair
       New price is never a deal; accepted.
     - **A deal is 10% or more under the figure** (23 of the 90 kept), not merely under it (32).
     - **Sold prices are kept for 90 days: listing number, price, postage, condition code and
       dates only, no title or image.** This extends the eBay licence risk accepted in #254
       (§8.1.2); the worst case is a keyset suspension, accepted.
     - **The hand check runs before the stand-in is built** (`OWNER-ACTIONS.md` 35): ten discs'
       last five used sales, postage in, read on eBay's site by Craig or Mark. It decides the
       stand-in: today's used median, or the lower quartile of used asks with postage.
     Planned as AA10a (the sold-price store, first, so the 90 days start filling) and AA10b
     (deals and values on the new figure, after the hand check) in `docs/phase-batches.md`.

290. **No hand check: recorded sales settle the stand-in (amends #289), at Craig's word, 21 Oct.**
     #289 had Craig or Mark read ten discs' sold listings on eBay's site before AA10b. Craig
     asked why an agent could not; it cannot, for the reason #228 gives: reading eBay's pages
     by automation, an agent's browser included, is ruled out by #203 and eBay's terms. AA10a
     records used sales through the Browse API instead, which is allowed, so the hand check is
     replaced by data: **AA10b ships with the lower quartile of used asks, postage in, as the
     stand-in**, and **AA10c, from 25 Nov**, compares it and today's used median against about
     four weeks of recorded sales and keeps the closer. Cost, accepted: for about a month values
     may read up to about 9% low (the sample's gap) and deals be a little strict.
     `OWNER-ACTIONS.md` 35 is closed. Group AA's sittings and their named models are in
     `docs/phase-batches.md`, so a sitting can be run from Codex as well as Claude Code.

291. **AA10a counts one ended listing as one observed sale, using its last advertised price.**
     The Browse item answer can report `estimatedSoldQuantity` but not the accepted Best Offer
     or the individual prices of earlier units. A positive sold count on an out-of-stock item
     proves that listing sold; it does not prove each unit sold at the stored ask. Keep the
     count for audit, use the postage-in last ask once in the 90-day median, and label it
     "based on N sales" with the advertised-price limitation visible. A 404 or an out-of-stock
     item with no positive count is ended unsold. An absent item still active on its item page
     is checked once after each later weekly search while absent, so its eventual end is not
     missed. A relisted item gets a new observation; a reappearing item number loses its old
     sold classification. The weekly pass spends at most 600 calls per UTC day and remains
     inactive until Craig starts the first live pass in Admin.


292. **AA10b's re-price is one owner-started campaign, continued by the existing scheduled
     valuation job (23 Oct).** The daily valuation share is 750 eBay calls, while the
     collection has about 2,000 film-format pairs. A single Home button press therefore
     records the campaign start; each successful search marks one pre-start pair complete,
     whether its previous value used a used median, a New-based fallback, or had no price.
     Later scheduled runs continue the remaining pairs within the same daily share. Before
     Craig presses the button, scheduled valuation waits while legacy used values remain,
     so Home's before total does not change piecemeal. Failed searches keep their old
     checked time and stay due. Old eBay deal rows remain for audit but leave the live feed
     until a fresh scan judges them against the new used figure. No extra Railway service or
     hosting setting was added. The live start and after-total readback remain Craig's
     checkpoint in `OWNER-ACTIONS.md`; this decision does not authorise an agent to run it.

293. **AA8's original screen-print emblem is the app-scale mark, and MARKS photographic art is
     a private Home asset (23 Oct).** Craig approved the phone-size comparison on 21 Oct.

     - **The mark.** The original screen-print emblem, not a still collage, appears at 28 px and
       above in the app: top bar, sidebar, loading screen and Home header. The 16 px favicon and
       notification badge retain the pixel-hinted vector mark, where the emblem is noise.
     - **The photographs.** The compact five-image MARKS banner appears only at the top of
       signed-in Home. Its two source files moved from Vercel's public directory into the API
       image; `GET /api/v1/brand/heroes/{hero}` requires the ordinary bearer token and carries a
       private cache header. Home fetches the bytes and creates an in-memory object URL, so the
       browser never receives a public or token-bearing image address. A source-level boundary
       test permits the private banner only on Home; the existing personalised poster remains
       only in onboarding.
     - **Supersedes #140 only for this signed-in Home banner.** Photo art is no longer confined
       to onboarding, but is still absent from sign-in and every public screen. The choice does
       not make the photographs public brand assets.


294. **AA4 distinguishes a person's suggestion from a random Archive pick (25 Oct).**
     The page opens with Suggest a film, then Suggested (who and when), then the Archive's
     random shortlist. Explicitly suggesting a random pick promotes its existing suggestion
     rather than duplicating or refusing it; its id and all votes survive. Re-suggesting a
     person's existing pick remains a conflict. This is within the owner-approved AA4 scope.
     A night may have one nullable `planned_start_utc` (migration 066), with no backfill.
     Entry and display use browser local time; invite pushes use the recipient's existing
     notification timezone, falling back to Europe/London. No second timezone store or new
     job is introduced. Both read-only roles gain only this column, never `invite_token`.
     The API contract snapshot gains the agreed planned time and suggestion timestamp fields;
     the snapshot test is retained unchanged.

295. **AA5 keeps film context and IMDb scores attached to their source identity (25 Oct).**
     Each night shows every participant's last watch and latest explicit personal rating;
     an unrated rewatch does not erase a rating. Owned-copy places take priority over
     streaming. A night-only film caches runtime and IMDb identity on its existing
     suggestion, without creating a catalogue film or copy or replacing its snapshot.
     Migration 067 adds nullable cache fields and guarded read-only/backup grants.
     The existing 02:00 UTC spec/review job reads IMDb's designated daily ratings file,
     keeps only stored ids, and commits only after the complete bounded gzip parses.
     A bad file, refusal or timeout preserves old scores and reports through the existing
     heartbeat/health check. A corrected IMDb id hides an old score, and a newer matching
     cache wins. The UI carries IMDb's required acknowledgement. No new service,
     credential, hosting setting or live manual refresh is introduced.

296. **AA6's Feeling lucky run belongs to the current person and screen (25 Oct).**
     One authenticated read-only POST returns one currently owned film, excluding every
     film already dealt in that browser run. POST carries the bounded exclusion list
     without putting a growing list in a URL; it creates no run or history rows and calls
     no provider. Known TV/non-film rows, sold/trash-only films and deleted films cannot
     be dealt. Home's optional unwatched filter uses the caller's own live watch history.
     A Home choice confirms a pick without logging a watch. A night applies its existing
     year/rating filters and excludes people's existing suggestions; taking a film uses
     the existing suggestion action, preserving a seed's id and votes when promoted.
     Account/night changes and leaving the screen end a run; Start again explicitly
     clears its exclusions. Failures retain the current card and skipped ids.
     The chooser is a labelled fieldset of controls, preserving Home's carousel headings
     and the night's suggestion-first section order without altering their assertions.
     Craig approved adding only `/api/v1/feeling-lucky` to the pinned route inventory on
     25 Oct, retaining set equality, every existing path and all access/behaviour checks.


297. **AA7's profile photo belongs to its person, separately from credentials (26 Oct).**
     One `profile_photos` row per person stores a re-encoded JPEG capped at 300 KiB, through
     the existing disc-photo pipeline. Both people read; each can replace/remove only their
     own picture, returning to their initial. The separate table avoids fetching bytes with
     every authenticated profile read and adds no grant on the credential-bearing profile
     table. Migration 068 grants both read roles only the photo table, without a backfill.
     Private mutable reads are no-store and bypass offline API caching; the web releases
     its object URLs. Activity carries actorId with a null fallback for older offline data,
     rather than guessing identity from a displayed name. Craig approved exactly the two
     pinned photo paths on 26 Oct; no existing route or exact-set assertion was removed.

298. **AA11 separates physical handover, return and shelving (26 Oct).**
     Craig signed off Asked for → Out → Back, not shelved → Shelved before implementation.
     A request has needed-by but no actual lent date until Taken; return-due remains separate.
     Migration 069 adds nullable state, needed-by, returned-by and shelved-at and allows the
     absent lent date; no existing row is rewritten. Existing open NULL-state loans read Out.
     Either person records return or confirms shelving, preserving their existing shelf-edit
     access; Mark's To put back list contains only the current returned loan for each copy.
     Reborrowing from the return pile is allowed and leaves older history unchanged. Every
     mutation locks the physical copy first, then its loan, so stale shelving cannot move a
     newly borrowed copy. Only handover/return/explicit shelf confirmation advances state;
     overdue reminders never apply to pending requests. Request push uses the existing durable
     outbox, preferences, quiet hours and retry path. Craig approved only the new authenticated
     `/api/v1/loans/{loan_id}` PATCH path in the pinned inventory; exact-set equality stays.
     No live loan/shelf backfill or fabricated production push is authorised. Sitting 5 excluded.

299. **AA3's collection layout follows Craig's review picks (27 Oct).**
     Craig chose Compact summary and the count/label/value-explanation corrections,
     but retained both watched and identified with clearer definitions, rejecting the
     review's recommendation to remove them. “You've watched” keeps its whole-diary
     distinct-title count, explicitly including titles not owned; “Matched on TMDB” keeps
     the existing identified-owned count and explains that a match can still need checking.
     Neither becomes a verified-match figure or a collection-watch percentage.
     The collection section alone is exempt from #249's sideways-row rule: five numbers
     without swiping, existing breakdowns behind an in-place disclosure. All other Home
     shelves retain their order and sideways layout. The build plan proposes two additive
     stats fields for physical copies and physical/download overlap; **Craig approved
     that data-shape extension and the AA3 build on 27 Oct before implementation**. See
     `docs/reviews/aa3-build-plan-2026-10-27.md`. AA9 has not started; sitting 6 is excluded.


300. **AA9 follows Craig's Conversation first and shared-corrections picks (27 Oct).**
     Craig selected both after the assistant review/mock-ups were delivered. Recent chats
     replaces the phone's native conversation select; starters fill a multiline draft,
     guidance respects roles, and the allowance is labelled AI calls (superseding #262's
     choice to retain the older wording, not its cap algorithm). No role, model or cap changes.
     A stream interruption requires reading stored state before a manual resend; a question
     already saved is not silently sent again. Existing exact-film cards and their stale-read
     protection stay. Safe basic text formatting adds no structured model contract or raw HTML.
     See `docs/reviews/aa9-build-plan-2026-10-27.md`. Sitting 6 remains excluded.

301. **Group AB's grouping is approved; execution remains per sitting (28 Oct).**
     Craig said “yes, group with model and effort for each” to seven batches across five
     sittings: Home attention/collection, Mark's addition notifications, installed-iPhone
     diagnosis, nine-cinema source report, then conditional ingestion/discovery screen.
     Record the ledger-mapped settings for each sitting and separate copy-ready prompts.
     This approves the grouping, not a named sitting's execution or its unresolved design,
     contract, notification, device, source/cost or build checkpoints. Preserve one branch/PR
     per code batch and normal gates; AA10c remains excluded.


302. **AB1 attention follows current actions, while daily operations remain snapshots (28 Oct).**
     Sitting 1 is authorised after preserving the three planning commits in PR #117.
     Identification checks share the waiting queue's current owned/unidentified rules and
     the doubts list's open/current-copy rules; disc/review year warnings require a showing
     specs/review doubt, not leftover provider evidence. Home reconciles those warnings on
     read without writing a GET, changing the daily heartbeat or pushing. The genuine daily
     check still records results and pushes once per new problem. Successful mutations and
     manual/automatic offline replay invalidate attention. Settings actions select the real
     tabs; another person's phone, PIN locks and Railway-only jobs receive honest guidance.
     Craig approved the scoped obsolete test expectations before implementation; route/access
     assertions stay intact. No schema, API shape, hosting, credential or live-data write.
     AB2 still requires layout and exact stats-contract approval; other sittings and AA10c excluded.


303. **AB2 follows Craig's Summary cards and exact owned-watch contract approval (28 Oct).**
     Craig selected Summary cards with its shown wording and approved ownedWatchedMovies
     on the existing authenticated collection stats response before build. It counts the
     signed-in person's distinct active watched/currently owned titles, downloads included,
     and uses totalMovies as denominator. Rewatches/extra copies count once. Existing
     watchedMovies remains the whole diary; no history rewrite. Shared old-response parsing
     permits absence with no zero default and Home shows Unavailable. This supersedes #299
     only for Home's watched meaning and the selected collection presentation/copy label;
     identified-title meaning, other Home shelves, access and route assertions remain intact.
     Scoped obsolete UI expectations may change to this approved meaning with regression
     coverage retained/extended. Build plan: docs/reviews/ab2-build-plan-2026-10-28.md.
     No migration, re-price, hosting, credential or live-write approval. Sitting 2/AA10c excluded.


304. **First movie-night seeding is serialised per night (29 Oct, approved repair).**
     Craig approved a separate fix after final AB2 CI exposed candidate loading and Send
     both reading an empty shortlist and inserting duplicate suggestions; Send returned 500
     before the invite push. Hold the existing night row before the emptiness check, as
     voting already does, until commit/rollback. Keep every push/access expectation and add
     deterministic two-connection commit/rollback regressions; do not catch/retry uniqueness
     errors or weaken CI. No schema/API, hosting or credential change, production invite or
     data rewrite. Full normal gates and exact production proof remain required. The repair
     is separate from AB2; sitting 2 and AA10c remain excluded.


305. **Group AB sitting 2 is authorised; its pre-build choices are still unanswered (29 Oct).**
     Craig requested AB3 using `group-start.md`, explicitly stopping for the exact trigger,
     stable Mark identity, preference/migration and wording before implementation. This
     supersedes #301's execution boundary only for sitting 2, not any owner checkpoint.
     Fresh main/CI/production and read-only identity checks support the concrete proposal
     in `docs/reviews/ab3-owner-checkpoint-2026-10-29.md`; first-owned/reacquisition/series
     semantics, a UUID binding, default-on preference, migration 070 and optional request
     ID/receipt contract are recommendations awaiting Craig, not approved decisions.
     No code/schema/API implementation, live test addition/push, hosting or credential
     change is authorised by this checkpoint record. Sitting 3 and AA10c remain excluded.

306. **AB3's four owner picks are approved before implementation (29 Oct).**
     Craig approved all four cards: first currently owned film/series title (manual and
     downloads included; a new add after zero owned copies notifies again), Mark bound to
     verified UUID d900b8bc-a46c-4691-9c16-cde3b4d72cd5, default-on collection_additions
     preference with additive migration 070 and optional clientRequestId/durable receipt
     contract, and the exact wording in docs/reviews/ab3-owner-checkpoint-2026-10-29.md.
     This resolves #305's four unanswered picks. Only Mark's authenticated Add generates
     an event for each other active/non-deleted profile; extra editions and non-add changes
     stay quiet. Atomic queueing, serialised adds, replay receipts and existing delivery
     rules are required. No fabricated live addition/push, hosting/credential change,
     sitting 3 or AA10c is included. Real-phone receipt remains owner acceptance.


307. **Group AB sitting 3 is authorised; AB4's evidence gate remains open (29 Oct).**
     Craig requested AB4 using `group-start.md`, requiring affected-iPhone evidence and an
     established cause before any repair proposal, with sitting 4 and AA10c excluded.
     Home Screen app/iPhone 16 Pro Max, no re-add since launch change and a region just
     below clock/battery are owner observations; “latest ios” is not an exact OS version.
     No cause or repair follows from that alone. Preserve the original installation's
     evidence before a re-add comparison, and retain real-device acceptance separately
     from server version, manifest, CSS, desktop tests and CI. Checkpoint evidence and
     outstanding observations: docs/reviews/ab4-device-checkpoint-2026-10-29.md.


308. **AB4's measured 32px header/Search clearance is approved (30 Oct).**
     Craig chose “Approve 32px repair” at the explicit repair checkpoint after affected
     iPhone 16 Pro Max/iOS 27.0.1 evidence: Safari sharp, installed relative/sticky/fixed
     diagnostic all blurry, then 32px clearance reported sharp. Apply the shared gap only
     to Apple Home Screen phone layout with a non-zero top safe-area inset, including
     older Apple installations as explicitly approved; the cost is 32px of visible content.
     Desktop/browser/Android layouts get no gap. Preserve relative positioning, theme,
     Search focus/modal dimming, routes, normal resume and existing status metadata.
     Approval is the exact scope in docs/reviews/ab4-repair-proposal-2026-10-30.md, not
     acceptance of the actual app's light/Search/after appearance, an Archive-launch
     rewrite, removal/re-add of the original installation, hosting/credentials, sitting 4
     or AA10c. Full gates and real-device acceptance remain distinct and mandatory.


309. **One original-MCU removal/re-add comparison is approved (31 Oct).**
     Craig explicitly chose “Approve removal/re-add comparison” after confirming normal
     resume preserves Home and, while online, no pending/Needs attention changes,
     unfinished Add/edit forms or Move tray contents. Exact scope: one original MCU
     Home Screen app removal/re-add from https://mcu-app-fawn.vercel.app/ in Safari to
     compare cold launch and normal resume. Costs stated before approval: 3–5 minutes,
     possible PIN sign-in and notification re-enablement, local cache/settings loss.
     Stop if new local work appears; keep the separate Header Check preview. No server
     account/collection deletion, Safari website-data clearing, hosting change, forced
     Home navigation, production header deployment, sitting 4 or AA10c is authorised.
     Approval is not an observed result: retain the open launch cause, installed-version
     limitation and production-after acceptance until evidence. Procedure and conditional
     conclusions: docs/reviews/ab4-repair-proposal-2026-10-30.md, 31 Oct section.


310. **AB4 launch resolves by approved installation refresh; no navigation repair (31 Oct).**
     After #309's one-time original-MCU re-add, Craig explicitly confirms cold launch
     opens Home, normal resume preserves Home, and no login/sync/notification problems.
     Before refresh, cold launch opened Archive while normal resume preserved Home.
     Record that observed resolution without inventing a code change. A retained old
     /movies launcher target fits history, but the old bundle/internal target was not
     inspected and the exact iOS mechanism is unproven. Native repaired-app sample preview
     is separately confirmed sharp in Archive/Search/both themes, Home Screen: yes,
     keyboard normal. Release only #308's approved code after final exact-head gates;
     production-phone header-after remains an owner checkpoint. No further reinstall,
     forced Home handler, hosting change, sitting 4 or AA10c follows from these results.


311. **Group AB sitting 4 is report-only; specimen and source picks remain explicit (31 Oct).**
     Craig authorised AB5 using group-start.md, requiring exact approval before live
     integration/sample requests and a nine-venue source/coverage/cost report plus concept.
     Public-source research may proceed; provider claims and indexed programme leads are
     not approved specimens or nine-venue coverage acceptance. Report and two illustrative
     concepts are delivered at docs/reviews/ab5-cinema-feasibility-2026-10-31.md and its
     companion HTML. Source/cost/coverage/concept picks and the exact first specimen scope
     remain unanswered. No purchase, trial, credential, schema/API/job or hosting choice
     follows from discovery. AB5 remains at the owner checkpoint; no ingestion, sitting 5
     or AA10c is authorised. This supersedes #301's sitting-4 execution boundary only.


312. **AB5 follows free official links and Film first; the single historical read is exhausted (31 Oct).**
     Craig chose “Keep it free — official programme links; no unified showtimes yet” and
     Film first, with all nine venues still required. No paid provider, trial, credential,
     unified programme feed or implementation follows. Film first is a future preference;
     official links alone cannot supply it. Any link-screen build needs a revised contract
     and separate go, not automatic AB6 ingestion or sitting 5.
     Craig separately approved exactly one GET of the UK Cinema API GB 29 Oct historical
     CSV, at most 2 MB/no retries; filter to the nine, retain only their rows/summary with
     attribution, no account/key/payment/bookings/production writes. The one GET at 12:39
     UTC returned HTTP 403: zero rows, no retry or alternate request. Source evidence stays
     unmet and AB5 open; a new request requires new exact approval. Report and audit are
     in docs/reviews/ab5-cinema-feasibility-2026-10-31.md and its sample-audit JSON. Sitting
     5 and AA10c remain excluded. This answers #311's picks/sample gate only as stated.


313. **AB5 report acceptance is complete with source feasibility explicitly unproven (31 Oct).**
     After requesting finalisation, Craig replied “accept” to closing AB5 as “report complete;
     programme feasibility unproven”, with the failed sample and missing programme evidence
     retained. This explicitly excludes the original real-programme/older-film evidence
     criterion from this report's close-out only. It does not mark that criterion passed
     or waive future source permissions, real specimens, IDs, booking, horizon, cancellation,
     fixtures or integration acceptance. Free official links, all nine venues and Film first
     remain the picks. Normal green-CI documentation integration/rebuilds are authorised;
     no retry, paid source, app build, ingestion, sitting 5 or AA10c. Any future build needs
     re-planning and its own go. See docs/reviews/ab5-finalisation-2026-10-31.md.


314. **Investigate direct cinema scraping before choosing a links-only build (31 Oct).**
     Craig asked whether programmes could be scraped into the app and replied “proceed”
     to investigating permitted access before exact bounded sample requests and build
     approval. Park the unapproved links-screen proposal; retain all nine venues and
     Film first as the intended programme experience. Public policy/feed research is
     authorised, not recurring collectors, source-permission assumptions, operator contact,
     paid services, application/schema/API/job changes or implementation. Exact live
     diagnostic scope must be presented for approval first under group-start.md. The
     original historical GET remains exhausted; AB5 report acceptance and future source
     gates remain as #313. Findings and the unexecuted four-request independent-cinema
     diagnostic: docs/reviews/ab-cinema-scraping-investigation-2026-10-31.md. No AA10c or
     other sitting is included.


315. **Attempt all nine cinema websites, including restricted sources, at Craig's explicit word (31 Oct).**
     Craig stated: “I give you permission to try and scrape all the websites, including
     the ones that have restrictions”, then “continue”. This authorises bounded ordinary
     public HTTP/browser programme tests across all nine intended venues, their actual
     public page-data requests and linked public box-office event pages. It supersedes
     #314's investigation-only/sample stop and the proposed independent-only pilot for
     this test; do not ask the same permission again on account of operator terms/robots.
     Preserve those published restrictions factually without claiming operator consent.
     No access-control bypass, account/payment, operator contact, production write, paid
     service, recurring collector or application/schema/API/job/hosting build is included.
     The completed test yielded GFT 20, Vue 31, Everyman 11 and Science Centre 53 screening
     rows (115 total); four ODEON branches queue and Cineworld schedule calls return 403.
     All nine remain in scope. A reduced-coverage build is not approved. Retain AB6/AB7's
     revised-plan/concrete-build-contract checkpoints and the AA10c/other-sitting exclusion.
     Evidence: docs/reviews/ab-cinema-scrape-results-2026-10-31.md and its minimal sample JSON.


316. **The authorised browser comparison yields all-nine screening evidence, not a production collector (31 Oct).**
     Craig said “try it” to the free browser comparison after #315's first probe. Normal
     Chrome/Safari/native surfaces were unavailable; Codex's in-app browser was used and
     must be named accurately. It yielded Kilmarnock 15, Quay 28, Braehead 25, East Kilbride
     18 and Silverburn 25 displayed time rows (111 additional; 110 booking references plus
     one explicitly expired/unlinked Cineworld time). With the earlier 115 rows, all nine
     venues now have real specimens, collected at different times/windows. Queue/403 and
     UI-loading failures remain audited. No CAPTCHA/access-control workaround or booking
     navigation occurred. Samples do not establish an unattended deployable refresh method,
     full horizon, cancellation, original-year matching, stable identity or a data licence.
     Re-plan from this improved feasibility before implementation: preserve all nine,
     prove the collection method in its intended environment and approve the concrete
     AB6/AB7 contract. No paid source, hosting, production write, app build or other sitting
     is authorised. Evidence: docs/reviews/ab-cinema-browser-comparison-2026-10-31.md and JSON.


317. **Repeat source tests in the actual runtime; stop before adding a browser worker (31 Oct).**
     Craig's “proceed” after #316 authorises the next bounded repeatability investigation
     and preparation of a concrete contract, not an unreviewed schema/job/hosting build.
     Nine repeat samples retain 177 unchanged identities/starts; all disappeared rows are
     past, not proved cancellations. The existing Railway API runtime was reached through
     existing SSH access for 11 anonymous source GETs: GFT/Vue/Everyman/Cineworld/Science
     Centre answer; four ODEON venue pages return 403 and one observed anonymous ODEON
     schedule 401. No API-header/key extraction or remote file/DB/install/config change.
     Its image has no Playwright/Chromium, so a new browser runtime/service is a separate
     explicit hosting checkpoint, not another source-permission question. Proposed exact
     temporary experiment and full ingestion/screen contract, including a proposed AB6a/
     AB6b split, are saved but not approved. No reduced venue list, app implementation,
     recurring collector, paid source, archive retry, AA10c or other sitting is authorised.
     Evidence: docs/reviews/ab-cinema-repeatability-2026-10-31.md and JSON; proposed next
     scope: docs/reviews/ab-cinema-ingestion-contract-2026-10-31.md. The live architecture
     map remains unchanged because no pipeline has been built.


318. **Approve the isolated ODEON Railway experiment only (31 Oct).**
     Craig replied “approve” to creating/running/removing the temporary browser-test
     service, maximum 30 minutes at one replica/1 vCPU/2 GB, no app/database credentials,
     no domain or recurring schedule. The exact two-pass/four-venue scope, refusal stops,
     request/transfer/time limits, estimated runtime compute plus unmeasured build/network/
     tax and cleanup are in docs/reviews/ab-cinema-ingestion-contract-2026-10-31.md.
     This is explicit hosting approval for that bounded experiment, not approval of the
     full proposed ingestion contract, AB6a/AB6b split, recurring worker, production
     programme writes, paid provider or another sitting. Existing app/cron services,
     variables, secrets, database and source-test no-bypass boundaries remain outside it.


319. **The hosted browser experiment is runtime-blocked; re-plan before another launch (31 Oct).**
     Under #318, three sandbox-enabled Chromium launches (two headless shell, one full
     Chromium) fail before a browser context/cinema request. Complete diagnostics show
     sandbox credentials Permission denied (13) in the tested Railway configuration.
     This is not an ODEON refusal, empty programme, universal Railway/browser verdict or
     all-nine feasibility proof. The three-launch stop is reached; no fourth attempt,
     sandbox disabling or host privilege expansion was taken. Setup/logging/legacy-region
     failures and corrections remain in the audit. Resource/replica/credential boundaries
     stayed intact. Three temporary service IDs were used sequentially, never concurrently;
     all were removed within 15m55s of first creation, retaining the original 30m deadline.
     Final inventory has the same six original deployment IDs; API c63bc06/readiness
     unchanged. Local upload bundle removed; actual hosting bill and managed image/cache
     purge unverified. Four offline probe tests pass; hosted launch check fails. Re-plan
     the runtime/security choice before another experiment, then approve the full app
     contract before AB6/AB7. Recommend retaining sandboxing and assessing a compatible
     host; a separately bounded sandbox-off test is an unapproved security trade-off.
     No reduced venue list, recurring worker, app/schema/source write, paid provider,
     archive retry, AA10c or other sitting follows. Evidence and exact next choices:
     docs/reviews/ab-cinema-hosted-browser-probe-2026-10-31.md and minimal JSON.

320. **Continue sandbox-preserving runtime planning; new hosting still needs its own go (1 Nov).**
     Craig said “continue” after #319's recommended compatible-runtime research option.
     Proceed with planning/research only; do not interpret it as sandbox-off, a fourth
     Railway attempt or approval of a new host. Proposed one ephemeral Vercel Sandbox VM
     on the existing MCU project: iad1, 1 CPU/2 GB, 30m including setup, no ports/mounts/
     persistence/app credentials. Require a non-root sandbox-enabled offline launch check
     before bounded four-venue source work, then stop/verify cleanup. Managed Ubuntu 26.04
     image requires a newer probe-only browser package; pin Playwright 1.64.1 independently
     of application dependencies. Existing team/project confirmed with connected read tools;
     account plan/quota, launch and complete lifecycle remain unproved. Compute estimate
     US$0.0852006 plus transfer/tax from current official iad1 rates, not an invoice cap.
     No new credential, upgrade, subscription, VM creation, app change or production
     recheck occurs in this research step. Exact contract/checkpoint is
     docs/reviews/ab-cinema-vm-proposal-2026-11-01.md. Source-read permission persists;
     the open decision is new hosting. Full ingestion/build contract, AB6 split, recurring
     operation, AA10c and other sittings remain outside this step.

321. **One-off Vercel VM approved; valid sandbox evidence misread by the probe, no replacement implied (1 Nov).**
     Craig's “proceed” approves #320's exact one-off hosting proposal, not an app build.
     One iad1 VM/1 CPU/2 GB/non-root/30m cap/no ports/persistence/mounts/app credentials.
     Existing CLI OAuth login refreshed normally after cached reads returned 403; no new
     credential scope, account, environment pull or plan upgrade. Active Hobby account.
     The connector does expose command/stop/file operations under session names; corrected
     prior discovery and used connected tools, with an independent local SDK deadline guard.
     Ubuntu 26.04/Node v24.22.1/Playwright 1.64.1; pinned resolved image retained in audit.
     Libraries/browser install successfully. Firewall deny-all read back before one browser
     launch. Chromium reports Layer 1 Namespace, PID/network namespaces Yes and seccomp-BPF
     Yes. My predicate incorrectly expects Namespace Sandbox Yes, fails closed and stops.
     This is a probe defect, not a Vercel runtime failure or ODEON refusal. Later renderer-
     command/local-rendering checks and all source work remain unrun: zero cinema requests/
     rows. One VM stopped after 4m13.490s; no running project VM/public route/snapshot;
     guard/upload archive removed. API c63bc06/readiness unchanged, no Vercel app deployment.
     Corrected status recognition still requires affirmative layer-one/PID/network/seccomp
     fields and rejects negative/missing/duplicate evidence. Eight offline checks pass;
     no application gate changed/run. The one-creation/no-retry approval is spent: propose
     one same-limits replacement with corrected guard and tested image digest, but wait for
     a fresh hosting go before creating it. Actual invoice/remaining quota unqueried; no paid
     upgrade. Result/renewal contract: docs/reviews/ab-cinema-vm-result-2026-11-01.md and JSON.
     Full ingestion/discovery contract, proposed split, recurring hosting, AB6/AB7, AA10c
     and other sittings remain outside this experiment.

322. **Replacement VM approved; browser preflight passes but all four ODEON pages return 403 (1 Nov).**
     Craig's “approve” covers #321's same-limits replacement only: one creation/30m/iad1/
     1 CPU/2 GB/pinned tested image/Playwright 1.64.1/non-root sandbox-on/no persistence/
     ports/mounts/app credentials. Eight offline checks pass. The full remote preflight
     passes with deny-all verified: namespace/seccomp, three renderers without disabled
     sandbox flags, local rendering. Enable/read back only www.odeon.co.uk/vwc.odeon.co.uk.
     Fresh collector makes four main-page GETs, one per Kilmarnock/Quay/Braehead/East Kilbride;
     all return 403. Zero programme samples/rows/date selections/screenshots/repeats, no
     schedule API or alternate provider/bypass. This is a source-access result in this
     tested configuration, not a browser failure, universal refusal or empty programme.
     403 issuer unconfirmed from captured metadata. Byte counter zero follows immediate
     refusal closure, not zero network transfer. Four complete refusal summaries survive;
     connector truncates raw-file base64/progress strings at 2,000 characters. Raw log is
     partial and a post-stop command-status request returns 410; process exit code unverified.
     Progress-reader syntax error corrected read-only without restarting source work. Capture
     gaps remain explicit; no extra experiment was made to repair the audit. One VM/two
     browser launches, stopped after 3m31.070s; no running project VM/public route/snapshot/
     persistence. Guard/upload archive removed. API c63bc06/db ok/five integrations unchanged.
     Existing Hobby account, no paid upgrade/new credential scope; invoice/quota unqueried.
     Stop/re-plan the four ODEON source/coverage/cost route before full contract/AB6 split/
     AB6/AB7 acceptance. No identical runtime retry, operator contact, account/trial/payment
     or owner-supplied workflow is selected by this approval. All nine/Film first remain
     intended. AA10c and other sittings excluded. Current result/checkpoint:
     docs/reviews/ab-cinema-vm-source-result-2026-11-01.md and JSON.

323. **Choose feed-access research; enquire before any trial or budget change (1 Nov).**
     Craig says “proceed with what you think is best” after the feed/manual planning choice.
     Select feed research to preserve automated nine-venue discovery. Six public-document
     candidates compared; UK Cinema API Lite is the first enquiry recommendation, not a
     selected paid source: displayed £9.99/month/ten cinemas, ODEON chain claim, no exact
     nine-venue/API access specimen. No operator contact, account, trial, key, payment or
     programme API request made. Earlier £0 subscription preference remains unchanged.
     Lite omits formats/accessibility/prices; Pro's displayed £49/month is not adopted.
     Trial/card/renewal/VAT and cache/fixture/backup rights need confirmation before signup.
     Mostly-nightly collection means six-hour API polling cannot prove upstream freshness
     or prompt cancellations; re-plan the draft's freshness/retention and adapter split from
     evidence. Prefer one API only if all nine are verified; otherwise assess a hybrid
     without silently omitting either independent. Public support hey@filmchase.com belongs
     to the same publisher. Reviewable unsent enquiry and .eml prepared; no email-sending
     connector available. Explicit contact instruction/owner delivery is the next checkpoint,
     then an exact evaluation contract, then full source/build approval. No VM/app/hosting/
     credential/data change or other sitting. Report: docs/reviews/ab-cinema-feed-research-2026-11-01.md.

324. **Require £0 data; test free public listings before any paid route (1 Nov).**
     Craig says “I want this to be free, we must be able to get the data”. Paid API enquiry
     recommendation #323 and unsent email are parked; no contact/account/trial/payment.
     Bounded anonymous public-page research yields 869 screenings from all four ODEON
     venues on CinemaTimes, 1–7 Nov. Four local GETs and four GETs from the existing Railway
     API return 200 with equal body/programme hashes. No new host/browser/install/variable/
     credential/app/data change. Initial SSH quoting SyntaxError occurs before any source
     request; corrected transport exits 0. What’s On four distinct venue GETs return 429;
     no retry/bypass. JSON-LD exposes only 50 events/page; dated HTML supplies the full sample.
     All 200 JSON-LD starts agree with HTML. Kilmarnock's 34 IDs/times match the earlier
     official specimen; two title conflicts include a double bill reduced to one title.
     Do not conflate showing identity with film identity. Upstream twice-daily collection,
     unqualified update label, full horizon, cancellation/DST/original year and sustained
     access remain explicit limits. Owner test permission is not operator consent; recurring
     reuse conditions remain open. Recommend five direct-source families plus CinemaTimes
     ODEON HTML, original AB6 → AB7/one branch/PR each; withdraw the browser-dependent split
     recommendation. Complete revised source/build/recurring-cost contract still needs
     approval. No new paid hosting/recurring spend; existing compute billing unmeasured.
     All nine and Film first retained; no reduced coverage/links-only fallback. No full
     app gate/production recheck/push/PR/AA10c/other sitting this research step. Evidence:
     docs/reviews/ab-cinema-free-source-results-2026-11-01.md and JSON.

325. **Prepare the complete free-source contract; seek acceptance before coding (2 Nov).**
     Craig says “proceed” after #324 promised to revise the nine-venue build contract.
     Prepare docs/reviews/ab-cinema-build-contract-2026-11-02.md; this is not owner acceptance
     of the new schema/job/year/navigation policies. Supersede the 31 Oct historical draft
     and its browser/paid amendments. Recommend original AB6 → AB7/two PRs, six HTTP adapter
     families/five new tables/one authenticated GET and Film first. Propose daily collection
     after the existing 08:00 UTC maintenance/reminders job, with independent sessions,
     post-delivery execution, lease/fencing, own outcome and a five-minute bound. No new
     host/schedule/configuration/credential/subscription. Data £0; existing hosting resource
     cost unmeasured, not a guarantee of no invoice increase. Daily cadence can miss later
     changes and needs explicit acceptance. New rows seed disabled; exact production
     dry-run/count/write/enable approval remains separate. Propose 30-hour observation/
     36-hour evidenced-upstream stale limits, variable explicit horizons, ten-year Older
     films rule, uncertain identities/combined programmes without title-only catalogue
     links, and missing future rows Unconfirmed with showing booking actions disabled.
     Four local public CinemaTimes repeats at 10:58 UTC yield 707 rows/2–8 Nov, 667 stable
     retained IDs/starts, 40 additions and 202 removals: 198 past, four future Braehead
     Wicker starts unexplained. No confirmed cancellation. Label changes to Monday 06:17,
     no precise upstream date/zone proof; all 200 JSON-LD starts match HTML. Four GETs/no
     retry/new host/booking; no Railway recheck, production write or app/hosting change.
     Source/JSON/doc checks pass; no full application/CI/production-readiness gate. All nine/
     Film first retained; full owner contract gate stops implementation, then integrate
     planning on green main before AB6. No paid enquiry/browser retry/AA10c/other sitting.
     Audit: docs/reviews/ab-cinema-source-repeat-2026-11-02.json.

326. **Include newer films and filter new releases versus any older film (2 Nov).**
     Craig asks to include newer films and filter whether a showing is a new release or
     any older film. Current programme collection already includes new releases; make the
     filter explicit in docs/reviews/ab-cinema-build-contract-2026-11-02.md. Withdraw the
     unapproved ten-year cut-off in #325. Propose All films (default), New releases, Older
     films and Unclassified. Recommend evidenced current first UK theatrical run versus
     returning/repertory/reissue screenings of any age. These exact run-based definitions
     are a recommendation awaiting full contract acceptance, not a chosen 90-day/12-month
     age threshold or a rule already approved by Craig. Store category/evidence per
     screening, with film release history and original-year confidence separate. A film
     released last year and returning now can qualify as older; an older original's first
     UK run can qualify as new. Source reissue dates/recent year/dateCreated alone cannot
     establish the category. Double bills/live events/unknown evidence remain Unclassified;
     category counts stay visible and watched favourites remain eligible. Draft API query
     releaseCategory replaces olderOnly; no extra metadata request/provider/credential/model
     call authorised. Current classification completeness is unproved. No app/schema/data/
     source/hosting change, implementation, recurring run or other sitting. Complete build
     contract and live dry-run/write/enable checkpoints remain unresolved. Documentation
     consistency/diff checks apply; application/CI/production checks not run.

327. **Accept the revised free cinema contract and authorise sitting 5 implementation (2 Nov).**
     Craig says “proceed” after the explicit New releases/Older films/Unclassified definition
     and full-contract checkpoint. Accept docs/reviews/ab-cinema-build-contract-2026-11-02.md
     including #326: new is evidenced first UK theatrical run; older is returning/reissue
     of any age; unknown evidence is Unclassified, independent of original-year confidence.
     All nine/Film first, six HTTP adapters, five programme tables/read API, daily 08:00 UTC
     existing morning-job phase, 30-hour observation/36-hour evidenced-upstream stale limits,
     variable explicit horizons, uncertain disappearances and approved navigation apply.
     Source subscription £0; no new hosting/configuration/credential/paid tier or budget
     increase. Existing resource use remains unpriced, not guaranteed zero invoice increase.
     First integrate the research/planning handoff through normal review/CI/served-SHA proof,
     then original AB6 → AB7 sequentially, one branch/PR per batch from clean green main.
     Exact live dry-run/count review, production programme writes and enabling the nine
     seeded-disabled venues remain later owner checkpoints. No blanket all-nine freshness/
     completeness assertion from historic samples, no reduced coverage/links fallback,
     no paid enquiry/browser retry/AA10c/other sitting. Main preflight CI 41207241130 is
     green at c63bc06; no implementation or live write is performed by recording acceptance.

328. **Approve and execute one bounded all-nine cinema dry-run; stop on the unmet result (2 Nov).**
     Craig says “approved” to the exact PR #125 proposal: all nine, run day through +13
     London dates, at most 120 anonymous GETs/five minutes/15 seconds each/2 MiB per
     response/64 MiB total, two global slots and one request/second/host; source refusals
     stop without retry. Owned disposable localhost DB only, saved normalised artifact/
     digest/counts, £0 source fees, no production writes/enablement/hosting/credentials.
     One pass on 1cfd9b9 uses 49 GETs/5,307,435 bytes/55.122 seconds for 2–15 Nov.
     Eight venues yield 1,185 dated rows, 1,102 future at preparation; Vue returns 401.
     No retry/alternate request followed. No date is proved complete, all run categories
     remain Unclassified and global identity unverified. Exact artifact hash
     3c7bdc6fcf3be1b9e15999be68c623ef2ae5b2d00f8c843d34ffa75977f8d3ba is refused
     by the all-nine import gate; disposable counts/nine disabled flags unchanged.
     No production DB connection, app deployment/write or enablement. Do not reduce to
     eight venues or begin AB7. Report/audit: docs/reviews/ab6-live-dry-run-2026-11-02.*.
     A new report-only free-gap experiment (Vue ordinary public request-format check,
     up to 14 dates if successful, plus at most 12 existing-TMDB evidence requests;
     total 26/five minutes, no writes/new credentials/hosting/fees) is proposed, not
     accepted or run. It needs exact owner approval because a source refused and #327
     excluded extra metadata calls. No further implementation until that re-plan is
     accepted. Count review and exact production deployment/write/enable remain separate.

329. **Approve and complete the free cinema gap investigation; stop for revised build (2 Nov).**
     Craig says “proceed” to the exact report-only proposal after #328: at most 14 ordinary
     Vue date GETs plus 12 existing-TMDB/docs GETs, 26/five minutes combined with the same
     timeout/body/rate/refusal limits, £0 source fees, no writes/new credentials/hosting.
     Clean 64df306 pass uses 13 GETs/634,850 decoded bytes/12.921s. Vue returns 200 for
     2–3 Nov/73 showings, then 4 Nov 401; Vue stops without retry/alternate. TMDB FAQ
     confirms non-commercial free use with attribution; nine API GETs return three
     candidates' details/GB histories. Historical saved Vue director/original-title data
     corroborates Clayface and Pan's Labyrinth; no identity mappings/classifications are
     applied. Release dates alone do not prove current first UK run; past reissue events
     cannot classify a different current showing. Some listings observed across nine in
     separate passes is not a fresh eligible all-nine artifact or recurring access proof.
     No implementation, DB write/production connection, configuration, deployment or enable.
     Report/portable audit and concrete proposed amendment:
     docs/reviews/ab6-free-gap-investigation-2026-11-02.*. Implementation remains stopped
     for acceptance: recommend Vue today/tomorrow, at most 12 daily cached metadata GETs
     within the accepted combined 120/five-minute cap, reviewed corroborated mappings,
     unchanged strict New/Older/Unclassified definitions. The tracked morning job has no
     TMDB token reference; propose preparing a reference to the existing API secret, not
     a new credential/service. Build amendment acceptance and actual Railway apply are
     still unresolved/separate. No new live pass/import/production action or AB7/AA10c.
     Source report JSON/audit totals and documentation diff checked; implementation gates
     remain the previously green exact code/report CI, not newly claimed app acceptance.

330. **Accept the revised AB6 coverage/metadata build; keep production gates explicit (2 Nov).**
     Craig says “proceed” to the concrete #329 amendment: Vue today/tomorrow only with
     explicit later-date coverage gaps; bounded free TMDB enrichment after source collection,
     at most 12 metadata GETs inside the existing combined 120/five-minute/64-MiB caps;
     positive metadata cache 30 days and negative/ambiguous seven days; exact reviewed
     corroborated source-key/global-ID mappings, never title/poster-only auto-linking.
     Strict first UK run versus returning/reissue definitions remain; unknown stays
     Unclassified. No promise that New releases becomes populated. Preserve source facts,
     conflicts and metadata across refreshes; no catalogue/diary writes/new table/browser
     schema expansion. Authorise preparation of one existing API-token reference into the
     existing morning job and its read-only Railway plan; actual apply remains a separate
     explicit decision. Implement/test on the existing AB6 branch/draft PR #125 only.
     No new live source pass, production deployment/import/enable or AB7/AA10c/other sitting
     is authorised by this acceptance. Costs include another full verification cycle,
     metadata backlog and maintenance; £0 source fees, existing resources unpriced.

331. **Authorise a separate assistant starter investigation/repair (2 Nov).**
     Craig says “approved” to the narrowly scoped separate repair proposed after AB6's
     local Chromium failure: Mark's Unwatched 4Ks click at 375×500 left the composer empty.
     Cause remains unconfirmed at approval; the page/test match main. Preserve the original
     trace and cinema branch/draft PR #125; investigate from clean green main on a fix branch
     and its own PR. Establish the cause, add a meaningful regression, preserve starter,
     role, draft, viewport and existing browser assertions, then run the full normal gates
     and automatic code-only close-out. Do not waive the failure because remote CI passes,
     increase timeouts, skip it or rerun until green. No provider/model/live-source request,
     production data/configuration/credential change or other sitting is authorised. AB6
     resumes only after this repair; fresh all-nine acceptance and later production actions
     retain separate owner checkpoints. Numbers 328–330 belong to the preserved AB6 branch;
     this decision does not import that branch's unmerged implementation onto main.
     Repair shipped as 7b67375 in PR #126: scrolling an empty log inserted Latest answer,
     shrinking its visible area by 48px and clipping the click centre. Follow/latest now
     require messages. Both regressions fail before/pass after; all ten clean local gates,
     full local browsers/jobs, seven PR jobs and exact code production proof pass. Main/docs
     head verification remains mandatory before returning to AB6. No assertion/timeout/skip,
     source/model, API/data, hosting or credential change.
     Final repair proof: merged-code CI 41545752108 and documentation-head CI 41545982931
     pass all seven jobs, including all browser suites; exact production API/web 6d0f676,
     db ok/five integrations configured. Repair accepted; resume the preserved AB6 branch
     by normal merge and full verification, with fresh source/production stops unchanged.

332. **Approve and complete one fresh AB6 acceptance read; stop at failed live gate (3 Nov).**
     Craig says “approve” to docs/reviews/ab6-next-acceptance-read.md: one all-nine pass,
     London 3–16 Nov/Vue 3–4 Nov, at most 120 GETs including 12 existing-token metadata
     GETs/five minutes, unchanged timeout/body/concurrency/refusal limits, £0 source fees,
     owned disposable localhost DB/artifact/counts only. Clean a038709 exact-head PR CI
     41550182406 has all seven jobs green before the run. Actual 62 GETs/12 metadata,
     6,135,897 decoded bytes/60.197s: 61 HTTP 200 and one Vue 401 on 4 Nov after 49 rows
     on 3 Nov. Host stops, no retry/alternate; failed Vue prefix quarantined/excluded.
     Eight non-failed venues yield 1,800 future rows at preparation, all Unclassified;
     no complete-date sets or verified global identities. Three unapproved TMDB candidates
     lack independent source corroboration, one ambiguous record/backlog 143. Returned
     UK dates do not prove current first UK run. Exact artifact SHA-256
     fcc8e42c6031357901359d8e83a3a3eae72870650de2b04f5e6434767d595d3f/count 1,800
     is refused by the real read-only loader: source acceptance unresolved/no reduced
     coverage write. Every disposable table count/nine disabled flags unchanged. Request
     reservations retain the one-second throttle; later audit-hook minimum 0.998727s is
     recorded, not claimed as proof of exact wire cadence. Full report/audit/complete
     compressed snapshot: docs/reviews/ab6-acceptance-read-2026-11-03.* and snapshot alongside.
     No production DB/configuration/apply/deploy/import/mapping/enable or other sitting.
     Main/API/web remain 6d0f676 with db ok/five integrations freshly verified.
     The two-date Vue assumption is unmet: stop/re-plan before implementation, not a go
     for eight venues/today-only/failed prefixes or weaker categories. Recommend only
     the concrete two-GET/45-second report-only ordinary anonymous page/session plan in
     docs/reviews/ab6-vue-session-plan-2026-11-03.md, UNAPPROVED and unrun. Session state
     is a hypothesis, not the cause proved. Spent one-pass approval covers no further
     source/TMDB request. Any changed build needs a revised accepted contract; all-nine
     acceptance, actual row/category/identity review and exact production steps stay
     separate owner checkpoints. No AB6 close-out, AB7, AA10c or other sitting.

333. **Approve and complete the ordinary Vue session experiment; propose narrow build amendment (3 Nov).**
     Craig says “approved” to docs/reviews/ab6-vue-session-plan-2026-11-03.md: at most
     two Vue GETs/45s, known public St Enoch page then conditionally the observed 4 Nov
     JSON URL in the same ordinary anonymous session, 15s/2 MiB each/4 MiB total/one
     slot/at least one second between starts, no retries/redirects/alternates/TMDB/DB/
     implementation/production action. Clean a1604e8/all-seven exact PR CI 41611271232
     verified before execution; London execution date remains 3 Nov. At 13:14 UTC both
     GETs return 200, 481,312 decoded bytes/1.454s, 1.011637s start gap. Page sets an
     ordinary cookie, second request sends session cookie; no values/headers/raw bodies
     saved. API parser yields 48 screenings/15 films for 4 Nov, 47 source booking links,
     48 rows with director/original-title/runtime facts. Parser's single-date completion
     marker is not independent full-horizon/cancellation/availability proof. Session
     causality and recurring feasibility remain unproved: prior refusal four hours
     earlier, no contemporaneous no-session control. No extra request after this pass.
     Locally compare three previously saved TMDB candidates with new Vue facts: existing
     corroboration returns director for Clayface, Ghosts and Kiri and Lou; runtime deltas
     -1/0/+1 minute retained. Existing candidate records are CinemaTimes keys, so real
     read-only mapping validator refuses Vue picks; no source-key transfer/fabricated
     metadata/mapping approval. All 48 diagnostic rows Unclassified; current first UK run
     unproved. Old failed all-nine artifact/hash unchanged, no splicing/reduced coverage.
     Report/sanitised audit/normalised facts:
     docs/reviews/ab6-vue-session-investigation-2026-11-03.md/JSON.
     Recommend only the concrete public-page-first Vue build amendment in
     docs/reviews/ab6-vue-session-build-amendment-2026-11-03.md, UNAPPROVED/unimplemented:
     once per active Vue pass, ordinary public-page GET before selected today/tomorrow
     date GETs in same client; at most one extra GET inside unchanged caps/refusal rules.
     No new schema/provider/service/credential/fee/configuration or weaker identity/run
     rules. Source subscriptions £0; resource costs unpriced plus full verification time.
     Approval of this completed report-only experiment is not approval of that build or
     any fresh live pass/config apply/deployment/import/mapping/nine-row enable. These
     remain separate owner checkpoints. No AB6 close-out, AB7, AA10c or other sitting.

     Verification aftermath: report-only 282eb9e exact PR CI 41643751573 fails WebKit's
     film-page random-pick promotion (C62/F61+1/W59+one failure+2/jobs6; six other jobs
     pass). Saved page remains film detail after click, expected voted title absent in
     Suggested. Preserved trace records click/no candidate POST; cause unconfirmed.
     Application/shared/hosting code identical to prior green a1604e8, affected blobs
     also identical to main; no contemporaneous main failure/flakiness claim. No rerun,
     assertion/timeout/skip waiver or code change. Required CI stop precedes source build.
     Concrete separate cause-first movie-night investigation/minimal repair proposal and
     sanitised evidence: docs/reviews/ab6-vue-session-ci-stop-2026-11-03.md/JSON,
     UNAPPROVED. Preserve AB6/PR #125; separate fix branch/PR from verified green main,
     meaningful failing regression/causal repair/full normal code-only close-out, then
     normal green-main integration and AB6 verification. Earlier build-only question on
     hold; its approval alone is not repair permission or a CI waiver. A later automatic
     documentation CI pass cannot resolve this observed failure. #333 remains spent
     research permission only; no source build, new live pass, production cinema action
     or other sitting follows.


334. **Approve the movie-night prerequisite and remaining cinema feature through completion (3 Nov).**
     Craig says “approve, i approve everything until this feature is complete”. This
     accepts the cause-first separate movie-night investigation/minimal repair proposed
     after WebKit failure 41643751573, and grants standing approval for the remaining
     Group AB sitting 5 feature under the prepared contracts: normal code-only repair
     close-out, preserved AB6 integration, public-page-first Vue amendment, bounded fresh
     all-nine reads/metadata investigations, evidence-based source-specific mapping
     selections, exact prepared existing-job token-reference configuration, disabled
     deployment, validated programme-only import and nine-venue enable, then AB7's
     Film-first discovery/filter screen and normal verification/close-out. Record exact
     scopes/artifact counts/digests/config plans before actions; no repeated permission
     for these known stages. One branch/PR per batch, separate prerequisite fix PR, no
     AB7 before accepted AB6. No AA10c or other sitting.
     Preserve all nine, £0 source fees/no new paid service, existing request/body/time/
     rate caps and refusal stops, strict independently corroborated mappings and New
     current first UK run/Older returning or reissue/Unclassified rules. Re-plan before
     implementing changed feasibility within this feature; do not disguise missing
     evidence, reduce coverage or waive failed tests. This approval cannot create
     real-device/source evidence. No new credential/account/fee, destructive catalogue/
     diary write or unrelated hosting change is authorised. Material requirements
     outside this approved scope still need a decision. Existing resource/verification
     costs remain unpriced; the owner explicitly prefers completion without repeated
     checkpoints for the known remaining work. Decisions 332–333 and full cinema
     implementation remain on preserved AB6 branch; this repair does not merge that
     unaccepted implementation into main.

     Movie-night diagnosis: controlled pre-fix WebKit CI 41662029373 proves the poster
     collapses 141→94px (47px) while fallback waits, matching the recorded lost click.
     Reserve the film-page poster parent at 2:3 and fit its image, without changing
     click/selection/votes/promotion/navigation. Regression measures untransformed layout
     (exact offsetTop) to exclude intended 1px active feedback; two setup measurements
     and a type-narrowing correction are preserved, not used as app-cause evidence.
     No assertion/timeout/skip/random-seed waiver. Full local/after-fix WebKit proof
     required before code-only close-out; no production change yet.

     Repair completed as PR #127/3d71b71: all ten clean local gates/API2549/no skips/
     shared159/web737, full local C63/F62+1/jobs6, all seven exact PR CI 41665030709
     jobs including W61+2. Controlled height regression and original flow pass after
     causal geometry repair. Normal fast-forward main push; production API/web exact
     3d71b71/db ok/five integrations verified. Main code CI 41668022890/final docs proof
     still mandatory before resuming AB6. No cinema/model/data/config action. Report
     and sanitised before/after evidence: docs/reviews/movie-night-poster-layout-2026-11-03.*.

     Final repair proof complete before AB6 resumes: main code CI 41668022890 and
     final-doc main 62467f4 CI 41668679117 pass all seven jobs, API2549/no skips/
     C63/F62+1/W61+2/jobs6; exact production API/web 62467f4/full readiness freshly
     verified. Normal integration into preserved AB6 follows, retaining both histories.
     Old known-stage UNAPPROVED stops below reports are superseded by standing #334,
     not by invented evidence. Source build/read/write facts still need actual proof.

     Accepted source amendment implementation: one ordinary Vue page before selected
     today/tomorrow date GETs in the same client/budget; observed venue-title guard,
     no later-only requests, whole-Vue failure/prefix exclusion and unchanged global/
     metadata/body/time/rate caps. Artifact ab6-3 rejects earlier protocol files.
     Existing test GET sequence gains only the declared page (3 instead of 2), with
     original literal dates/horizon/zero-later requests retained and prefix case
     strengthened. 15 focused tests pass; full gate/live evidence pending. No schema,
     hosting/service/credential/category concession or production/source action.

     Fresh public-page-first acceptance16:43/code87af261/CI41674616749 passes all nine:
     63GET/all200/59.014sec/1843 raw rows; real ab6-3 loader accepts. Three Vue source-key
     mappings validated with independent directors (Pan's Labyrinth also distinct original
     title), exact mapping count/hash retained. Only one Older screening proved; New0/
     Unclassified1842. Local actual CLI import/enable rehearsal passes1843 screenings/
     164 source films/nine enabled, unrelated counts unchanged. Token reference applied
     alone with skip-deploys; fresh plan0/1/0 leaves only unrelated API restart drift
     unapplied. No production cinema schema/import/enable yet. Capacity/runtime/disabled
     deploy/exact write and production read evidence remain before accepted AB6/AB7.
     Evidence: docs/reviews/ab6-public-page-acceptance-2026-11-03.* and token-reference JSON.

     AB6 production accepted/shipped PR125/merge72ff0bd: all local/API2621/no skips/
     shared167/web738 and exact PR41678065707/main41681152577 seven jobs C63/F62+1/
     W61+2/jobs6; exact API/web/full readiness. Actual071/nine disabled seeds/role guards,
     independent existing-Railway63GET/all200/57.076sec/all-nine1838 artifact passes.
     Fresher exact hash5c1c313...8ed71d and same three corroborated Vue mappings reviewed
     before one guarded programme-only import/enable9, complete17:13.163 source films/
     1838 screenings; core catalogue/diary/auth counts unchanged. Both profiles/eight
     enabled-filter GETs pass1739 future/152 groups at check, New0/Older1/unclassified1738;
     original-year/watch/ownership unknown without catalogue matches. No invented evidence.
     Production DBsize+1,433,600bytes since baseline; source fees0/resources unpriced, no
     paid service/tier/credential or unrelated API drift. Final handoff CI/readiness before
     separate authorised AB7; next08:00UTC scheduled run/future access remain unproved.
     Full raw hash/count/scope/write/role/read proof: ab6-railway-acceptance-2026-11-03.*.

     AB7 completes #334 on4Nov: PR128/bf70319, followed by production-observed source-format
     display correction67d22ec on the same branch and single PR. Exact full manual
     CI41746792947 runs all seven jobs including all browsers, after all ten clean local
     checks/API2621/no skips/shared167/web757. Same-source enum-shaped browser assertions
     require human labels; no API/data/category rule changes. Normal main fast-forward and
     exact API/web/full readiness; Craig/Mark/both375px themes/all16 real filters match
     1,617 future showings/141 groups, all Unclassified/New0/Older0, nine enabled,
     partial/unknown evidence visible, no source request/domain mutation/page error. The
     source dataset remains unchanged; first Older screening has started. No recurring
     access/New population guarantee. Fees0/resources unpriced, no new service/credential/
     unrelated hosting action, AA10c or other sitting. Source-shaped fixture/scroll-verifier
     and all earlier failures remain documented; no private profile-photo capture enters
     the public repo. Final exact main/deployment stamp is recorded in PR128 before task
     completion. Accepted feature scope is fulfilled; later work needs its own scope.

     Close-out is reopened by main67 CI41748981329: the actual failed Firefox trace shows
     the archive loading panel expanding to metrics during Home's checkbox click, leaving
     it unchecked. Same-runtime af CI41749759834 passes but is not treated as a repair.
     Under the remaining #334 integration scope, keep the same AB7 branch/PR128 and guard
     Home pick/cinema-entry actions with the existing upper-query loading state. No new
     source/API/data/hosting/fee contract, fixed-height guess, delay/retry or weakened
     assertion; original test retained plus held-response two-person native-control proof.
     Full candidate/main gates and actual production Home proof remain before completion.
     Evidence: ab7-home-loading-race-2026-11-04.*. No AA10c or other sitting.

     #334 final integration repair fulfilled4Nov on same AB7 branch/PR128/190906ac.
     Failed main41748981329 trace plus controlled555px contrast proves lost native click
     during upper stats expansion; passing identical-runtime af run is not the repair.
     Existing shared readiness guards Home native picks/cinema entry with one stats GET,
     no new query/source/data/hosting/fee/reorder/timer/forced click or weakened assertion.
     Ten clean local/API2621/no skips/shared167/web757, exact manual41753476409 all7/
     C70/F69+1/W68+2/jobs6 and committed C8/F8 pass. Exact API/web/full readiness and actual
     Craig/Mark/both themes held-read/native-check/navigation plus16 programme filters
     pass1,617 future/141groups/New0/Older0/all Unclassified, partial coverage explicit.
     No domain write/source request/count change. Final main CI/deployment stamp in PR128;
     source/recurring/device gaps retained, no AA10c/other sitting. Known scope complete.

335. **The 4 Nov snags: Craig's answers, and Group AC drafted (4 Nov).**
     Craig raised eight points and asked for them to be reconciled against the code
     (`docs/owner-snags-2026-11-04.md`). He accepted every recommendation with one change:
     more people may be onboarded later, as full accounts, never as guests.
     - **First run versus rerun (supersedes the run rule in #326, #327 and #330).** Programme
       films are identified against TMDB automatically: by a source's own id where given,
       otherwise by title plus a corroborating year, runtime or director with one clear
       winner. Ambiguous matches go to a review list and stay unlinked; live events never
       link to a film. Once identified, a showing is a first run when the film's first UK
       cinema release is within 16 weeks before it, or after it; a rerun when that release is
       12 months or more before it, or the cinema labels it a reissue, anniversary or
       restoration; anything else stays Unclassified. The 12-lookup metadata cap rises enough
       to clear the backlog and keep pace; the cache periods stay. Why: under the strict rule
       all 1,850 future showings were Unclassified on 4 Nov and 0 of 174 films were linked.
     - **Cinema trips invite any active profile, in any number.** No guests and no reply link
       that works without sign-in. Trips get their own tables rather than extending
       movie-night sessions. Accepting a suggested time moves the trip and resets the other
       replies to Invited.
     - **New cinema films notify as one daily digest per person**, behind a new Cinemas
       switch (default on) with an older-films-only option; quiet hours and digest mode
       apply. A film is new on its first appearance anywhere among the nine venues.
     - **Discs to put back show on Home to the people who keep the shelves** (admins and
       Mark's stable profile, defined in one place) until one of them confirms; loans out 14
       days with no due date surface too. A later onboarded person sees no shelf jobs.
     - **Nothing in Group AC assumes exactly two people.** Onboarding itself (accounts, roles,
       what a new person sees) needs its own plan and is not part of this group.
     Group AC's seven batches in four sittings are drafted in `docs/phase-batches.md` at
     Craig's word. This records the answers and the draft, not a sitting's go. AC2's
     mock-ups, AC3's dry run, and AC5's and AC6's schema and wording remain checkpoints.
     **Go, later on 4 Nov:** "work on all these sittings sequentially" authorises all four
     sittings in order. It does not answer any checkpoint; each still stops the run.

336. **AC1 shipped: "Needs you" on Home, for each person (4 Nov).**
     Group AC sitting 1's first batch (#335), PR #130, merge `57afee172aae2b0c62298f37c023c775641406ad`.
     - **A read, not a store.** `GET /api/v1/needs-you` derives each person's jobs from the
       loan rows on every read; no table, column or job. Confirming a disc shelved clears it
       for everyone on their next read, and every successful change re-reads it centrally,
       as attention and stats already were.
     - **Who keeps the shelves is one function**, `keeps_the_shelves()` in
       `routers/needs_you.py`: admins, and Mark by `MARK_PROFILE_ID`, never by role (#306).
       A later onboarded viewer gets no shelf jobs until an onboarding plan changes it.
     - **Whoever asked for a disc is not asked to hand it over.** A request is a wait for its
       asker and a job for the other shelf keepers.
     - **The 14-day rule counts from the lent date.** A loan with no due date joins on its
       fourteenth day out; one with a due date joins the day after it. Only each copy's
       current loan counts, only owned copies (`owned_copy()`), and legacy rows with no
       state still read as Out.
     - **Home shows it first, for everyone, at most five items**, then "See all n on Loans";
       Craig's "Needs attention" stays below it, unchanged and admin-only. Unlike that row, a
       failed or offline read says so, because a hidden row would read as "nothing needs you".
       The row is part of AB7's first-layout guard.
     - **Each item opens the exact place**: `/loans?view=…&loan=<id>` opens that view with the
       disc picked out and, for Put back, its existing confirm form open. No second write path.

337. **AC2's checkpoint answered: direction A, banner T1, Feeling lucky in the featured film (4 Nov).**
     Craig compared the mock-ups side by side (375 px, both themes, real figures and posters)
     and picked: **direction A**, the ledger first (banner, Needs you, the collection card,
     then the featured film, three poster rows and a "Closest to complete" list); **banner T1**,
     the five photo letters alone with the page drawing the field in each theme and "Cinematic
     Universe" as live text; and **Feeling lucky inside the featured film**, as "Deal another"
     with the unwatched-only switch, so Home has one featured module instead of two. Top rated
     stays off Home (AA1); Highlights' tabs are Most rewatched, Most valuable and Best discs.

338. **AC2 shipped: Home as one ledger, one featured film and banner T1 (5 Nov).**
     Group AC sitting 1's second batch, to Craig's picks (#337). PR #131, merge `f7968a719b893b403b25aaceeac5f59ddf76a6ca`.
     - **The ledger says each fact once**: titles, then copies on disc and digital in one line
       (with the overlap), the estimated used value with its method behind a tap, watched as a
       share of the titles owned with a bar, and the formats as one stacked bar. The breakdown
       no longer draws the formats a second time. "Matched on TMDB" left Home.
     - **The featured film costs no request**: the first "Worth a rewatch", else the most
       rewatched, else an invitation to deal. Feeling lucky's deal moved into a shared hook
       (`lib/lucky-deck.ts`); Movie night's Feeling lucky is unchanged. On Home, opening the film
       is the choice, so "Choose this film" is gone there.
     - **No film twice in one load** (`lib/home-films.ts`): the featured film, Coming to disc,
       Highlights' tabs and For you take films in page order. A film may sit in two Highlights
       tabs, since only one shows at a time.
     - **Highlights is one row with tabs** (Most rewatched, Most valuable, Best discs); Completion
       is a three-set list; pinned collections are links. Three sideways rows, four with AC4's
       cinema strip.
     - **Banner T1 is kept on the device as a data URL** in localStorage, read on the first render
       so Home never shows a grey box after the first load, and removed at sign-out. The API
       serves `letters-v1-1125` and `letters-v1-1800` behind sign-in as `private, immutable`; it
       still serves `five` and `single` for installed builds from before AC2. `PrivateHero` is gone.
     - **The top slot's two reads settle before anything under them is drawn**, which took
       Craig's layout shift from 0.234 to 0.000 (his "Needs attention" had pushed the ledger down
       142 px). AB7's tap guard is unchanged. The next planned screening rides on the Needs you
       read as an additive `nextScreening`.

339. **AC3's checkpoint answered: go for the live write, with the famous-classic rule (5 Nov).**
     Craig checked the read-only dry run (`docs/reviews/ac3-dry-run-2026-11-05.md`) and answered
     "Go, rule on".
     - **The famous-classic rule amends #335's identity rule.** A title matching one film with
       1,000 or more TMDB votes, when every other film of that title has fewer than 100, counts as
       an agreeing fact ("the only famous film of this title"). "Every other" includes films the
       lookup found but did not read in detail, by their search votes (`Metadata.unread_votes`).
       Exactly one passing film still links, so a namesake in UK cinemas now still sends the
       title to the review list.
     - **The risk Craig took:** a new namesake that TMDB has no UK cinema date for cannot pass beside
       a famous film of its title, so the famous film links and is called a rerun. The agent
       recommended leaving the rule off; a test pins the behaviour so that changing it is a
       deliberate act.
     - **The live write rides the 08:00 runs** (48 TMDB requests each, about five mornings), not
       extra manual job runs.
     - **On the live programme (dry run, 5 Nov) it links exactly the six films Craig saw**, all
       reruns: Rocky, The Fugitive, Hunger Games: The Ballad of Songbirds and Snakes, Prisoners,
       Cliffhanger and Elf. The review list falls from 13 titles to 7, and reruns from 4 showings
       to 18.

340. **AC3 shipped: cinema films identified, and first runs told from reruns (6 Nov).**
     Group AC sitting 2, to #335's rule and Craig's famous-classic rule (#339). PR #132, merge
     `22cffef1a91d9a342bc62ab9847635730dad8f0a`; PR CI 42046772647 all seven, main CI
     42082987196. The web build reached production at 18:53 UTC on 5 Nov, 35 minutes after the
     merge, because Vercel's builds were delayed by its own incident.
     - **Craig closed it before reruns showed live (6 Nov, "Close AC3 now").** AC3's last
       criterion asks that the run filters return first runs and reruns where the programme has
       them. The first live run (6 Nov, 08:01 UTC) linked 16 films and labelled 246 showings
       first run, but every rerun film was still queued, so the rerun filter returned none. The
       reruns rest on the 5 Nov dry run over the live programme (18 showings, the same code); the
       live read-back follows the 8 Nov run. The agent recommended holding AC3 open until then.
     - **Rerun films are looked up last.** The morning order (AB6's) takes listings with source
       facts first, then the films with the most listings. Only Vue St Enoch's listings carry
       facts (director, running time), so its films went first; rerun films are single listings
       without facts. On the estimate, two (The Fugitive and A Silent Voice, both 7 Nov) pass
       before their lookup and are never labelled.
     - **A film's listings with and without facts are separate lookups,** so until the queue
       clears one film can be linked at Vue and waiting at the other cinemas (Primetime on 6 Nov:
       14 showings linked, 139 waiting). Each lookup decides on its own; Wild Horse Nine, looked
       up both ways on 6 Nov, linked the same film (TMDB 891621) twice. The cost is a second
       lookup per such film, not a second identity.
     - **The famous-classic rule weighs only exact title matches on TMDB's first page of search
       results,** so a namesake with 100 or more votes further down is not counted and the famous
       film can still link.
     - **Main's CI flaked once,** on 5 Nov: Firefox `offline.spec.ts:61` timed out clicking the
       "Search title" tab (run 42005877576); green on rerun.

341. **AC4: Movie night's At the cinema view, and a page per film (5 Nov).**
     Group AC sitting 3's first batch (#335, point 3). No migration.
     - **Two reads, one rule.** `GET /api/v1/cinemas/films` is the stored fortnight (the run
       day and the thirteen after it), every film and listing with its showings summarised by
       cinema, day and run, so the view's filters answer without another request and still
       work offline. `GET /api/v1/cinemas/films/{key}` is one film's every showing. Both draw a
       showing through the programme's own `Window.showing`, so coverage, staleness and ticket
       links follow AB7's rule unchanged. `/cinemas/programme` stays for installed older builds.
     - **Addresses.** The view is `/movie-night/cinema`, a top-level view of the Movie night tab
       (no back arrow on a phone); `/cinemas` redirects there. A film's page is
       `/movie-night/cinema/tmdb-<id>`; a listing's is `listing-<row id>`, and that address
       opens the film once a morning links it, so AC5's trips and AC7's releases can link
       before AC3's backfill ends. The run, day and cinemas chosen live in the address, so a
       film page's back arrow returns to the same view.
     - **The view.** This week (today and six days, widest first), Coming up (first showing
       later, soonest first), then "Not matched to a film yet" and "Events and double bills"
       as rows, title by title. Run counts are films, not AB7's screenings. Cinemas that list
       fewer days are named with their last day, and a cinema with no current listing says why.
     - **The film page.** Days, then cinemas in the order each first shows that day; each time
       is a chip carrying its format, and a bookable chip *is* the Check tickets link
       ("20:00 IMAX, check tickets at Vue Glasgow St Enoch"), under one line saying each time
       opens the cinema's page. A time with no ticket link says why (unconfirmed, stale).
       "Digital projection" is said once per cinema, not per time; a run reason or listing title
       the showings share is said once for the film, and per cinema where they differ.
     - **Words.** Runs read "First run", "Preview" or "Rerun" (AC3's), while the filters keep
       #326's New releases, Older films and Unclassified. The menu entry is "At the cinema";
       the command palette still finds it as Cinemas; the sidebar marks the most specific entry.
     - **Home's strip** is this week's linked films that have posters, in the view's order. It
       stays last on Home and takes what the rows above left (#338): a film already shown is
       skipped by catalogue film, or by title for a film the collection does not hold. With no
       such film (before AC3's backfill) Home keeps its "At the cinema" card. It adds one read,
       shared with the view, and keeps AB7's tap guard.
     - **Movie night** puts open and planned nights first (the soonest planned at the top) and
       folds ended nights, and nights planned for a day already gone, under "Past screenings
       (n)", closed. "Plan a cinema trip" sits beside "Start a screening" and opens the view.
     Shipped 6 Nov: PR #133, merge `5804a87b029dc75bad8a2ba2bc8e9b59a50acfb3`; PR CI 42190841726 all seven; production API and web at `5804a87b`.

342. **A listing not matched to a film yet gathers its own source's rows of one title and
     facts; it never joins another chain's listing or a film on the title (5 Nov).** Amends
     AB7's "unresolved equal titles remain separate possible duplicates" (#327, #334) within one
     source only. *Why:* GFT and CinemaTimes give some films no film id, so each showing is its
     own row: on 5 Nov "Tabby McTat" was 7 rows at one source and GFT's "Primetime" 3, which
     a film-first view would draw as 7 and 3 films. Rows of one source are gathered by AC3's
     review key (cleaned title, labels, the source's release date, director and runtime), the
     key Craig's review list already uses (#339), so two films one source tells apart by a fact
     stay apart. Across chains, and against a linked film, the accepted contract holds: no
     title-only merge (#327). Until AC3's backfill ends (about 10 Nov), one film can appear
     once per chain under "Not matched to a film yet", sorted together, with the page naming
     the other listings of its title. *Cost:* two different films one source lists under one
     title with no facts would read as one listing until matched; the page never claims a
     year, poster or run for a listing.

343. **AC7: Releases is two calendars, Disc releases and Cinema releases (6 Nov).**
     Group AC sitting 3's second batch (#335, the 4 Nov snags' point 5). On 4 Nov the one month
     list held 134 cinema dates, 23 disc dates and 11 sales, so discs were outnumbered about six
     to one. No migration.
     - **Two views of Releases, each its own address**, as Movie night is two (#341):
       `/calendar` is Disc releases, so the menu's Releases and Home's "All releases" land on
       discs; `/calendar/cinema` is Cinema releases. The switch replaces the address rather than
       adding to history, so the phone's back arrow leaves Releases (for both, to You). The month
       (`?month=YYYY-MM`) lives in the address and goes with the switch, so a film page's back
       arrow returns to the same month.
     - **Disc releases** keeps Coming to disc (the next six months, unchanged) above its month
       of 4K, Blu-ray and sale dates. Chips narrow the month to All, 4K UHD, Blu-ray or Sale
       events, with each one's count, in the address as `show`. *Why chips, not a sales switch:*
       they read as AC4's run chips do, and "this month's 4Ks" is the collector's question.
     - **Cinema releases** is the month of UK cinema dates. A release showing at one of the nine
       opens its AC4 film page (`tmdb-<id>`) and says at how many cinemas: showing means AC4's
       fortnight read holds a film with that TMDB id and a showing still to start. It never
       links on a title (#327, #342); until AC3's queue clears (about 10 Nov) the page says how
       many cinema listings are not matched to a film yet. Otherwise a release in the collection
       opens its archive page, as before. TMDB's Coming soon (films reaching cinemas) moved here
       from the single page, with the same links.
     - **Streaming and award entries belong to neither calendar.** Nothing writes them (0 rows
       ever, 6 Nov); the all-types feed keeps them.
     - **"Refresh from TMDB" is unchanged**: the admin's button in the page header, on both
       calendars, refreshing both.
     - **Home's Coming to disc is untouched**, still its own six-month read filtered to discs, so
       #338's no-repeat line-up is unchanged.
     Shipped 6 Nov: PR #134, merge `5e570bca16f06f9d1c1044804173aef716842649`; PR CI 42275791028 all seven; production API and web at `5e570bca`.

344. **AC7's API: a type filter on the month, a feed per calendar, one token (6 Nov).**
     Additive only; no migration, no new route.
     - **`GET /calendar/month` takes `types`** (a release type, repeatable). Without it the month
       holds every type, as before. The answer gains `types`, what it holds in the vocabulary's
       order, and every entry gains `tmdbId` (null for a sale). Zod defaults both (#205), so a
       month cached before AC7 reads as every type and an entry as having no id. *The web also
       keeps only its calendar's types on the device*, so a cached month or an API not yet
       deployed (Vercel and Railway deploy apart) cannot put cinema dates among the discs.
     - **`GET /calendar.ics` takes `calendar=disc|cinema`**: disc is 4K, Blu-ray and sale dates;
       cinema is UK cinema dates; each feed is named for its calendar. Absent, or `all`, it is
       the feed installed calendars already follow, its name, file name and events unchanged.
       Still release dates and nothing personal.
     - **One token per person still.** `POST /calendar/subscribe` returns the both-calendars
       `path` as before, plus `discPath` and `cinemaPath` on the same token, and Releases shows
       all three from one press. *Why not a token per calendar:* that is a migration, and asking
       for one calendar's link would otherwise have rotated, and so broken, the other's. The cost:
       getting links again stops all three, including a link a calendar app already follows,
       which the panel says.

345. **AC5's checkpoint answered: all eight as recommended (7 Nov).**
     Craig approved the proposal in `docs/reviews/ac5-owner-checkpoint-2026-11-06.md` with
     "Approve all 8". It is the contract for the build.
     - **Two tables, migration 072:** `cinema_trips` (proposer, the chosen showing as a snapshot
       with a nullable link to the live row, a revision that rises on every move, a cancel time)
       and `cinema_trip_invitees` (one reply each, its own revision, and a suggested time's
       snapshot). Both granted, guarded, to `mcu_readonly` and `mcu_backup`; neither holds a
       credential. The downgrade refuses while a trip exists.
     - **The reminder is the morning of the showing,** in the 08:00 UTC pass. One that quiet
       hours or digest mode would hold past that pass is written as not sent, `too_late`. A
       fixed lead before the showing was rejected: it needs a new delivery job, a hosting change.
     - **A reply pushes only the proposer;** everyone on the trip sees every reply.
     - **The proposer can move the trip to a time of their own and invite more people later,**
       and can turn a suggestion down ("Keep this time"), which tells its suggester. Six push
       wordings, not AC5's five.
     - **An accepted suggestion makes its suggester Going;** everyone else resets to Invited.
     - **Needs you also tells the proposer** about a waiting suggestion and a showing the cinema
       no longer lists, and **Home's top slot shows the next trip** when it is sooner than the
       next planned movie night.
     - **The push wording and the Movie night switch's new description** ("Movie nights and
       cinema trips: invitations, replies, changes and reminders.") stand as written.

346. **AC5 built: cinema trips — invite, reply, suggest another time (7 Nov).**
     Group AC sitting 4's first batch, to the contract Craig approved (#345). Migration 072, two
     tables, both additive.
     - **What a trip is.** `cinema_trips` keeps the proposer and the chosen showing as a snapshot
       (film, cinema, time, screen, formats, booking link) with a nullable link to the live row, a
       revision that rises on every move, and a cancel time; `cinema_trip_invitees` keeps one reply
       per invitee with its own revision and a suggested time's snapshot. The proposer is not an
       invitee and always counts as going. Granted, guarded, to `mcu_readonly` and `mcu_backup`;
       neither table holds a credential. The downgrade refuses while a trip exists.
     - **Every write locks the trip's row first** and names the revision it was made against, so
       two replies at once both land (a two-connection test proves it bites without the lock), a
       reply made against an old time is refused, and a write's pushes commit with it.
     - **Routes:** `/api/v1/cinema-trips` (list, propose), `/people`, `/{id}`, and `/{id}/reply`,
       `/move` (accept a suggestion or the proposer's own time), `/keep`, `/invitees`, `/cancel`.
       Members only: anyone else reads "Trip not found". Needs you gains `trips` and `nextTrip`;
       the reminder pass's answer gains `cinemaTrips`. All additive, all defaulted in zod.
     - **Six push wordings, as approved**, under the Movie night switch, deduplicated by keys
       that carry the revision they are about. The morning-of reminder rides the existing 08:00
       UTC pass (`run_reminders`), judged by the cinema's own date; one that quiet hours or digest
       mode would hold past the pass is written `suppressed`, `too_late`, and Notifications reads
       "Not sent — it would have arrived after the showing". The switch's description is the
       approved line; its label stays "Movie night".
     - **Where trips appear:** a page per trip (`/movie-night/trips/<id>`, the top bar says "Cinema
       trip"); "Propose a trip" and "Your trips" on AC4's film page; "Cinema trips" below the
       nights on Movie night, past and cancelled ones folded under "Past trips (n)"; Needs you
       (an invitation awaiting the reader's reply, and to the proposer a waiting suggestion or a
       time the cinema no longer lists), trip items first; Home's top slot when the next trip is
       sooner than the next planned screening.

     **Choices made on Craig's behalf, each open to overrule:**
     - **"Withdrawn" also covers a showing the programme no longer holds, or now lists at another
       time.** The flag table names withdrawn, gone and cancelled; a cinema can also move one
       showing's time under the same source key. The trip says "ODEON Glasgow Quay no longer lists
       this time" (true either way), hides Check tickets (the link would book the other time), and
       never follows the row; the proposer may move the trip to that row at its new time.
     - **The reply tally counts the proposer** ("2 of 3 going." with two invitees, as the
       checkpoint's example reads) and is added to Going and Not going pushes, not to Another
       time's, whose sentence ends differently.
     - **A retry is answered, not refused.** The same reply again changes nothing, even after a
       move or a cancel (#345's "always"); a retried accept, move or keep returns the trip as it
       is, with no second push. A proposal's request id is kept per choice of time and people, so
       a send whose answer was lost, sent again, makes one trip.
     - **Inviting more names no revision:** it is not about the time. Naming nobody, when proposing
       or inviting, is refused in words ("Pick at least one person"); one request names at most 50.
     - **In Needs you a cancelled showing uses the approved line for one no longer listed**
       ("ODEON Glasgow Quay no longer lists your Wild Horse Nine time"); the trip page says "has
       cancelled this showing".
     - **The top slot reads "Next", the film, then "Mon 9 Nov 20:10 at ODEON Glasgow Quay, with
       Mark"**, with the approved sentence as its accessible name.
     - **Screen words beyond the approved wording:** "Pick a time", "Who to invite", "Send
       invitations"; "Who’s going", "Your reply", "Change the trip", "Move to another time",
       "Invite more", "Suggest this time", "Move the trip" ("Everyone is asked again."), "Every
       showing of this film"; cancelling asks "Cancel this trip? Everyone still able to go is
       told." with "Cancel the trip" and "Keep it".
     - **The admin's Run reminders button runs the trip reminder too**, judged by the moment it is
       pressed: pressed later on a trip's day, the reminder goes then, still before the film.

     **Found while building:** clearing a suggestion wrote JSON `null`, not SQL NULL, into its
     formats column, which the table's check rightly refuses; every keep and move would have
     failed. Fixed in the model (`none_as_null`) and covered by the keep and accept tests. The
     migration's DDL is frozen, as 071's is (no model import).

     **Tests whose expectations grew, none whose meaning changed:** two Needs you tests compare
     the whole answer, which now carries the two new empty fields; two web page tests' API mocks
     gained the trip read (and the poster helper).
     Shipped 7 Nov: PR #135, merge `6384c61c4aa0528ca5c7152d8ba55d9ce9699d2e`; PR CI 42375136720 and main CI 42376631323, each all seven green; production API and web at `6384c61c`.

347. **AC6 model substitution approved; its build checkpoint remains unanswered (7 Nov).**
     Craig's attached AC6-only request required resolving the unavailable GPT-5.6 Sol High /
     Opus 5.5 high selection rather than silently substituting. Asked whether this session's
     current model could be used for AC6, starting with the proposal only, he replied “approve”.
     That approves the model substitution; it does not approve the new preference, wording,
     schema or implementation. No unexposed runtime model variant/effort is inferred.
     The eight recommendations in `docs/reviews/ac6-owner-checkpoint-2026-11-07.md` are proposed,
     not settled decisions. They expose observed absence versus complete coverage, held
     delivery latency, a separate cinema payload in digest mode and the possible lost push
     required by strict at-most-once send attempts. Record Craig's explicit checkpoint answer
     before building. AC3's rerun read-back and AC5's real-phone observations remain separate.

348. **AC6 checkpoint approved: all eight recommendations (7 Nov).**
     Craig replied “approved” after the saved eight-recommendation proposal was presented.
     `docs/reviews/ac6-owner-checkpoint-2026-11-07.md` is the implementation contract:
     default-on Cinemas, older-only off; silent baseline; AC3 identities; 30 consecutive
     successfully observed absent London dates (partial pages count, failed checks reset);
     one frozen daily evaluation; existing schedules; a separately held cinema payload and
     committed daily send claim before transport, accepting lost pushes after crashes;
     New this week, exact wording and scheduled-only production evidence. Five new tables,
     two preference columns and migration 073 are authorised. No manual live refresh/push,
     new hosting, credential change or unrelated batch is authorised.

349. **AC6 deployed, not fully accepted; scheduled-only evidence remains open (7 Nov).**
     PR #136 fast-forwarded `46aaba5309bca4d5b4b62ef4a9ec5786f594b5be` to main after
     all local gates and all seven exact-commit PR CI jobs (42391299778) passed. Production
     API/web serve that SHA with full readiness; read-only checks at 16:46 UTC verify 073,
     both-role grants/defaults, withheld credentials, 278 baseline aliases and 23 baseline
     identities. No appearances, daily results, claims or cinema outbox rows exist yet.
     This is deployment evidence, not a positive scheduled digest or phone observation.
     Keep AC6 unstruck pending its first naturally scheduled qualifying outbox/claim read-back;
     never create one manually. Craig observes phone receipt and the tap. AC3/AC5 stay separate.

     The approved contract is unchanged. Same-source AC3 fingerprint inheritance keeps an
     unresolved rollout listing silent when a source rotates its showing key; it does not
     link identities speculatively. A returned old alias records the fresh listing observation.
     An already-due digest deferred during new quiet hours retains its elapsed digest target
     and waits only for quiet hours to end, preventing starvation at the daily morning pass.
     Committed claims still precede transport, with no uncertain replay; partial programmes,
     delayed delivery and possible lost pushes remain the explicitly approved limits.
     The report records every failed gate/regression and correction; no assertion/skip/retry
     was weakened. Main CI and final handoff exact-SHA CI/parity must also complete before
     reporting verification complete, without treating deployment as full AC6 acceptance.

350. **Separate calendar-readiness repair approved (7 Nov).**
     After the AC6-only run diagnosed and saved the existing calendar subscription click race,
     Craig replied “approve” to the separate fix/PR proposal and its full gates (estimated
     60–90 minutes, chiefly verification). `docs/reviews/ac6-calendar-ci-blocker-2026-11-07.md`
     supplies the proved cause and five-point scope: initial layout readiness using shared
     queries/native disabled semantics, honest Coming soon loading, deterministic held-response
     pointer coverage, unchanged three feeds/token rotation and full local/PR/main/deploy gates.
     This authorises the narrow UI repair on its own fix branch/PR; no production calendar
     token action, schema, hosting, credentials or live source/data change. No blind retry,
     force click, skip or relaxed feed assertion. AC6's natural scheduled digest/phone evidence
     remains open, and AC3/AC5 remain separate.

     Implemented and deployed in PR #137, merge `7c536d9`, after the complete local and
     exact-head seven-job PR gate (42400083769). Shared hooks retain existing cache keys,
     scopes and stale windows; readiness is derived during render without effects/duplicate
     requests. Terminal errors and offline pauses settle; reconnect/refetch holds again.
     Production API/web and all readiness fields match at 18:43 UTC. Original feed assertions
     are retained; the two unit clicks wait for the approved enabled state. Independent Linux
     CI and the full unchanged local Firefox run pass; initial host-contention failures and
     the disposable reminder-fixture idle-socket correction remain documented. Main/handoff
     CI/parity is stamped in PR #137 before completion. AC6 is deployed, still unstruck and
     awaiting natural qualifying digest/phone evidence; no manual production action ran.

351. **Mark's three assigned reviews approved (8 Nov); extends #336 for explicit review work.**
     Craig replied “approve” to the three-card contract and 2–4-hour estimate in
     `docs/reviews/mark-needs-you-and-setup-proposal-2026-11-08-1347.md`. AD1 adds durable,
     per-person Titanic/Dead Man's Shoes/Shetland review assignments and answers; existing
     loans/trips remain derived. Stable targets, constrained answers, revisions, audit,
     private caller access and a complete overflow destination are required. An answer
     records judgement, never repairs identities, moves copies or rewrites price history.
     Mark retains his role and existing film-page rights. No optional specs/phone scope,
     feed request, username enable, historical apply, provider call or notification is
     included. Existing explicit no-commit/push/merge/deploy/live-write boundaries remain
     for this build sitting. All existing checkout edits are preserved.
     *Superseded in part by #406: a diary question's answer writes or moves the watch (AI3).*

352. **Bounded Add a copy navigation follow-up approved (8 Nov).**
     Craig replied “approve” to the scope and 60–90-minute estimate in
     `docs/reviews/ad1-firefox-add-copy-blocker-2026-11-08.md`: establish the
     cause with controlled pointer/network evidence, repair only that cause and run
     the full local gate. No force clicks, retries, timeout/assertion weakening or
     replay/data-contract changes. Preserve the checkout and every existing edit.
     No commit, push, merge, deployment, production assignment, provider request or
     live write is authorised. Mark setup and all other batches remain separate.

     The controlled pre-repair browser run proved that the initial movie-night response
     inserts 36 px above Add a copy between pointer down/up, leaving the film page open.
     The narrow repair reserves one 44 px action row, including empty/loading states;
     multiple-night selection stays on that row. The cost is 44 px of reserved space
     when there is no night. Desktop/375 px pointer regressions and both unchanged
     Firefox offline cases pass; final full local results are in the follow-up report.
     No replay, auth, schema, source or production change is part of this repair.

     Completed 9 Nov: API2754/zero skips, shared200/web898, static/build checks,
     Chromium97, Firefox96 + the existing allowed dictation skip, and jobs8 all pass.
     Final candidate fingerprint is unchanged; 375 px fake-fixture preview inspected.
     Production still serves 417471a with full readiness, migration073 and no review
     table. No commit, push, merge, release, live assignment or Mark setup activation.
     `docs/reviews/ad1-navigation-follow-up-2026-11-08-2326.md` is the final evidence.

353. **AD1 release and Mark's bounded feed preflight approved (9 Nov).**
     Craig replied “yes to both” to the exact checkpoint in
     `docs/reviews/ad1-release-and-mark-setup-checkpoints-2026-11-09.md`:
     42 scoped paths across three proposed commits, normal PR/all-seven exact-head CI
     including WebKit/merge/deployment, migration 074 and both guarded SELECT grants,
     then exactly three idempotent review assignments and their audits, no notification.
     The preserved dirty checkout is authorised only through frozen scoped staging;
     unrelated files/reconciliation remain untouched and unpublished. No automatic clean-tree
     close-out is claimed. Actual Mark answers and real-phone acceptance remain open.
     Separately approved: one GET to Mark's RSS, no retries/redirects, 20-second deadline,
     1 MiB/50-entry caps, private diary evidence, sanitised counts and zero database writes.
     Username enabling, historical backfill/corrections and all other work remain separate.

354. **Save Mark's username once at Craig's explicit request (9 Nov).**
     Craig asked “1) can you save it for him” after the successful bounded preflight.
     This supersedes #353's own-Settings checkpoint for this one action, following #253's
     owner-exception pattern. A guarded exact-profile one-row update saved markr973 at
     18:33:28 UTC; independent read-only verification confirms active viewer, zero syncs
     and 972 active watches. No impersonation, admin route or permission change.
     No feed request, immediate sync/job, watch import, film create or notification ran.
     The first eligible natural run is 10 Nov08:00 UTC absent an intervening sync; it can
     add watches/bare films and its actual outcome remains unproved. Historical backfill,
     corrections, Mark's actual answers/identity judgements and phone acceptance remain
     separate. No further build, hosting change, automation or batch close-out.

355. **Craig's 8 Nov feedback: six answers, and Group AE drafted for his go (9 Nov).**
     Craig sent 18 points on 8 Nov and asked for them to be reconciled against the code
     (`docs/reviews/feedback-reconciliation-2026-11-08.md`). On 9 Nov he replied "agree to all
     of these" to its six recommendations:
     - **Highlights opens on Recently added.** A new first tab of copies added in the app,
       newest first, naming who added each and when; Most valuable moves to second. Point 2
       (Most valuable first) gives way to point 15.
     - **Needs you is shared by the people who keep the shelves, each item labelled by owner
       (supersedes the private visibility in #351 and the per-person list in #336, for them).**
       Craig and Mark see every item for both, their own first. Only the owner acts on their
       own items, except loan jobs, which both already act on. Answering an assigned review
       stays the assignee's, and #351's other rules stand. A later onboarded profile still
       sees only their own.
     - **The Omniplex on Renfrew Street, Glasgow, becomes a tenth cinema**, beside the nine
       approved for AB6, read from its CinemaTimes page as the four ODEONs are. It shows only
       after the existing enable step accepts fresh coverage; this answer is the word for that
       one enable.
     - **TMDB lookups get about 120 requests a morning, up from 48 (changes AC3's budget in
       #335).** TMDB is free and the cap is the app's own, so new films match the morning they
       appear. Drafted as TMDB's own cap of 120, separate from the unchanged 120-request
       ceiling on cinema sites.
     - **Search adds Postgres's `pg_trgm` and `unaccent` extensions** for typos and accents,
       in a reversible migration. A read-only check on 9 Nov found the app's Neon role able to
       create both.
     - **Craig asks Mark** whether he still has the Contagion Blu-ray he deleted on 5 Nov
       (restore it from Trash if so), and whether King Arthur: Legend of the Sword and Silent
       Running are each one box holding both discs (`OWNER-ACTIONS.md`).
     The remaining points are taken as asked, with the report's fixes. Group AE in
     `docs/phase-batches.md` turns them into ten batches in five sittings, with criteria, order
     and models; its drafting choices are open to his overrule. Pricing (point 11) needs
     nothing new: AA10c from 25 Nov answers it. Craig gave the go the same evening ("yes codex
     is done"), once Codex had finished in the checkout.

356. **AE1 shipped: how "one box or a separate copy" works (9 Nov, PR 139, `aa4242e`).** Drafting
     choices under #355, open to Craig's overrule:
     - **Asked at Save, not at the tick**, in place of the footer, with the form held still. A
       second disc format newly ticked asks; Digital never does, nor a swap from one disc to
       another, nor a combo that was already one.
     - **"A separate copy" saves nothing on the copy** and opens Add a copy for the same film
       with the new format chosen (`/collection/add?movie=<id>&format=<code>`). Other edits made
       in the same dialog are not kept, and the question says so.
     - **A film's own "Add a copy" opens the form on that film**, with the finder still beneath
       it: the new box's barcode can be scanned onto the copy, or another film chosen. Hiding
       the finder broke Codex's film-navigation case and lost barcode capture, so it stays.
     - **The duplicate check follows the format**, a query on film, formats and barcode. The
       preflight used to ask only about the old default Blu-ray, so "This is an upgrade" never
       showed for a 4K before the save. "Add another copy" now reads "Add as a separate copy".
     - **Add stays enabled with no format** and says "Choose a format: 4K UHD, Blu-ray, DVD or
       Digital." rather than greying out.
     - **An add refreshes the film's own record**, so its copy count and best format are current;
       E2E showed "1 owned copy" after a second add.

357. **AE2 shipped: Home's Recently added, the featured film and the estimate note (10 Nov, PR 140,
     `f0827ff`).** Drafting choices under #355, open to Craig's overrule:
     - **Recently added is a film once, at its newest owned copy added in the app**, twelve at
       most; a copy in the Trash or sold never leads its film, and the spreadsheet's undated
       rows never appear. Each card says who, the day in London (the year only when it is not
       this one) and the copy's formats best first: "Mark · 5 Nov · 4K UHD".
     - **The tab order is Recently added, Most valuable, Most rewatched, Best discs**, and
       Highlights opens on the first tab with films every visit; nothing is remembered.
     - **The featured film's poster and title both open it.** The poster's link is hidden from
       screen readers (the title and "Open the film" are theirs). Mid-run, "Start again" is an
       icon with its name so three controls fit one row at 375 px; at the end of a run it is the
       only button and shows its words.
     - **Home's "no film twice" is counted by place, not by link**, in the unit and E2E checks:
       one card with three links to its film is one place.
     - **Home's loading placeholder for the featured film grew to its new height** (h-64), so
       the layout-shift budget AC2 holds still holds.

358. **AE3 shipped: what "Doesn't count" means (10 Nov, PR 141, `1b19579`).** Drafting choices under
     #355, open to Craig's overrule:
     - **Per set, by TMDB id, either person, undoable, audited.** `completion_exclusions` holds
       (set, film, who, when); a set the weekly rebuild retires takes its rows with it.
     - **A film on the shelf always counts**, so one bought after being set not to count counts
       again as owned; setting an owned film not to count is refused.
     - **Audited with `admin_actions`' own verbs**, `create` and `delete` on
       `completion_exclusions`, the set, film and whether it counts in `changes`: the table's check
       has allowed only its five verbs since migration 008, and widening it was not needed.
     - **Want on Home is Craig's**, as the Wanted route is admin-only; Mark sees "Wanted" when a
       film already is. "Doesn't count" is both people's (#355).
     - **Home names the three oldest missing films that count**, as the set's page orders them;
       "+N more" opens the set and appears only beside named films.

359. **AE4 shipped: TMDB's own budget, three titles, and how a new cinema gets switched on (10 Nov,
     PR 142, `ae36c41`).** Drafting choices under #355, open to Craig's overrule:
     - **TMDB has its own cap of 120 a run, beside the cinema sites' unchanged 120**, which are
       still read first. The run report records `siteRequests` and `metadataRequests`, with
       `requests` their sum. The caches and the run's deadline are unchanged.
     - **A cinema awaiting its first enable is read by the morning run.** Found while building: the
       run read only switched-on cinemas, so a new one could never earn the fresh coverage the
       enable step demands. The awaiting list is in code (`awaiting.py`, the Omniplex alone); a
       cinema on it that is off and has never been enabled (no enable in `admin_actions`) is read,
       but only beside a switched-on cinema on its own source, so a source switched off after a
       refusal is not asked. Until enabled it is in no view and the digest counts only switched-on
       cinemas. Once enabled it is an ordinary cinema; switched off later, it is not read.
     - **Booking links are checked per operator**: ODEON's by its `showtimeId` code, the Omniplex's
       by `www.omniplexcinemas.co.uk/booking/seats/glasgow-renfrew-street/<id>`; any other host or
       branch is refused, on the server and in the web app.
     - **"all nine" now counts the cinemas** ("all 10"); other sentences say "your cinemas".
     - **The title rules are narrow**: "Access Film Club:" joins the special-screening prefixes; a
       full stop is dropped only straight after a closing bracket ("Monsters, Inc." keeps its own);
       "CBeebies Panto" is an event.

360. **AE5 shipped: At the cinema day by day (10 Nov, PR 143, `8641036`).** Drafting choices under
     #355, open to Craig's overrule:
     - **The list carries each time's format and ticket link** (`times` on each slot: `at`,
       `bookingUrl`, `formats`), additive with a zod default and built by the film page's own code.
       The reconciliation sized the view as web only, but the list had start times alone. Same
       request; about 140 KB more before compression at 999 showings still to start.
     - **Today needs no word in the address; another day is `?day=YYYY-MM-DD`; every day is
       `?day=all`**, the old This week and Coming up, as the strip's last chip. A day already gone
       reads as today.
     - **The strip runs to the last day any cinema lists or any showing falls on**, inside the
       fortnight; a day with nothing under the run and cinema choice is greyed, not hidden.
     - **A chip names only the formats worth a word**, the film page's rule: "Digital projection"
       never shows on a time. A chip books only while AB7's rule allows, checked again as the page
       ages; otherwise it is the time alone.
     - **"Nothing more today" shows once no film is left today**, even with a listing or an event
       still to come (they stay below), and offers tomorrow.
     - **A day's card names each cinema with its times** rather than "N cinemas", the widest film
       first, then the earliest.
     - **None is kept in the address** (`?cinema=none`), as an empty choice was before.

361. **AE6 shipped: links out from a cinema film, and who has seen it when inviting (10 Nov, PR
     144, `4b93f06`).** Drafting choices under #355, open to Craig's overrule:
     - **Letterboxd by TMDB id for a matched film** (`letterboxd.com/tmdb/<id>/`), as the batch
       named it; IMDb when the id is known: the catalogue film's, else the TMDB match's, else the
       cinema's own. A listing gets a Letterboxd search for its title; an event gets neither.
     - **Who has seen it rides on the invite list**: `GET /cinema-trips/people?filmKey=<address>`
       adds each person's `lastWatchedOn` and `seenKnown` for a matched film; a listing, an event or
       an address naming nothing says nothing, rather than refusing.
     - **Found by TMDB id, not by the cinema row's catalogue link**: on 10 Nov only 4 of 51 matched
       films carried that link, and a diary sync can add a film between mornings.
     - **Movie night's rule (S7)**: a deleted watch never counts, nor one a namesake mismatch makes
       doubtful; the latest counts. The people who can be invited are unchanged, so nothing new is
       exposed.
     - **A trip's Invite more shows the same**, for the trip's film: the same choice, so the same
       help.
     - **The line is beside the box and its description**, so the box's name stays the person's.

362. **Sitting 4 (AE8 → AE9) runs before sitting 3 (AE7) (10 Nov).** AE7's migration needs
     Postgres's `pg_trgm` and `unaccent`. pgserver, the Mac's local throwaway Postgres
     (`apps/e2e/README.md`), ships neither, and no Postgres on the Mac has them; Homebrew has no
     ready build for Intel macOS 13. So AE7 can be proved only in CI here, and once it merges the
     local end-to-end suite stops at its migration. AE8 and AE9 are proved locally first; AE7
     follows, proved in CI. Making the local Postgres capable again needs a download (the
     PostgreSQL source, to build the two extensions into pgserver), which is Craig's to approve
     (`OWNER-ACTIONS.md`). The sittings never depended on each other (#355); only the order of
     value changes.

363. **AE8 shipped: whose each Needs you item is (10 Nov, PR 145, `d3fbaf6`).** Drafting choices under
     #355, open to Craig's overrule:
     - **A shelf job is each keeper's own**: putting a disc back, handing one over, chasing an
       overdue loan. Both keepers already act on loans, so each sees "You".
     - **The other keeper's** are a disc they borrowed (theirs to give back; the reader can still
       ask for it) and a request the reader made (theirs to hand over). Before AE8 the asker did
       not see their own request at all.
     - **Trips stay their members' (#345)**: another keeper's trip item shows only on a trip the
       reader is on. A trip reply stays the invitee's, a suggestion or withdrawn time the
       proposer's.
     - **Reviews are readable by both keepers**, through the list and the review itself; every
       write path is unchanged, so another's review still cannot be answered (404).
     - **Home's overflow is one link**, "See all N on Needs you", and the Needs you page opens with
       "Everything waiting", every item for both, labelled.
     - **The read-back used the app's own role in a READ ONLY transaction**: the read loads
       profiles, whose PIN-hash column the read-only role cannot see.

364. **CI's end-to-end job runs on Ubuntu 24.04, pinned (11 Nov, PR 147, `86ca201`).** GitHub moved
     `ubuntu-latest` to Ubuntu 26.04 on 10 Nov. Playwright 1.60.0 has no browser builds for it, so
     the E2E job failed at `playwright install` before any case ran; AE9's PR 146 met it first.
     - **The E2E job is pinned to `ubuntu-24.04`**, the image the suite was last proved on. The six
       other jobs already pass on 26.04 and stay on `ubuntu-latest`, as does the weekly backup.
     - **Rejected: upgrading Playwright inside the fix.** New builds of all three engines, a
       lockfile change and a new local browser download, in a change whose only job was to get
       the gate running again.
     - **Unpin with the Playwright upgrade that supports 26.04**, on its own branch, proved by a
       full E2E run on `ubuntu-latest`.
     - Closed out on its own before AE9 continued, as a red on `main` must be. AE9's branch, already
       pushed, took the fix by merging `main`, not by a rebase, so nothing was force-pushed.

365. **AE9 shipped: a page for each person (11 Nov, PR 146, `ce4b73a`).** Drafting choices under #355,
     open to Craig's overrule:
     - **Open to anyone signed in, read-only**, with exactly these fields: name, films watched this
       year and ever, the last ten diary entries, the last ten copies added and still owned, wants
       (twenty, and the total) and the discs they have or asked for. Nothing from Settings.
     - **Counts are different films**, this calendar year in London; a rewatch counts once.
     - **Your own page opens You**, without a request; an inactive profile is not found.
     - **Needs you's label is a link of its own**, beside the row's; Most rewatched's names sit
       below the film card, outside its link, each with an additive `personId`.
     - **The read-back used the app's own role in a READ ONLY transaction**, as the read loads a
       profile whose PIN-hash column the read-only role cannot see.
     - **Landed as three commits, not one**: the feature, a merge of `main` for the CI runner fix
       (#364), and tests for the trip and movie night links. The branch was already pushed, and a
       pushed branch is never rewritten.

366. **AE7 shipped: how search finds what you mean (11 Nov, PR 148 `283d5bf`, ranking fix PR 149
     `9eeee8f`).** Drafting choices under #355, open to Craig's overrule:
     - **Six tiers, in order**: the same title (folded, also without a leading "The", "A" or "An",
       also with the spaces taken out, so "spiderman" is Spider-Man); a title starting so; a title
       close to it in whole words (`pg_trgm`'s strict word similarity, 0.5); a person close to it
       (word similarity, 0.6), a director or a billed part or a character, the best billed first; a
       title that only shares the start of a word with it; then the full-text match on cast, crew,
       genre and plot, as before. Ties read the same every time: title, year, id.
     - **Whole words decide "close", found on production (PR 149).** With word similarity alone,
       any word starting "bon" scored exactly 0.6 against "bond", so Of Human Bondage and Bonnie and
       Clyde came before every Bond film. Finding stays loose ("godf" still finds The Godfather, which
       only the looser test reaches); only the order changed. Comparing whole words when finding as
       well was rejected for that reason.
     - **One folding on both sides, in the database**: `search_fold()` lowers, takes accents off
       and turns every run of anything but letters and digits into one space. It names unaccent's
       dictionary itself so it can be immutable, which the indexes need.
     - **Two steps**: the films each index finds (folded titles and people's names by trigram, the
       text by its full-text index), then ranking for those alone, so a keystroke stays quick.
     - **Aliases are a fixed list in code**: lotr, hp, sw, esb, rotj, t2, mi, bttf and potc, each
       searched as the title it stands for. The two-letter ones take those exact keystrokes in the
       top bar ("mi" lists Mission: Impossible until a third letter is typed).
     - **The response is unchanged**, so no zod change; no table, so no grant for the read-only or
       backup roles. The restore runbook and the E2E README name the two extensions.
     - **Proved in CI only** (#362): pgserver has neither extension, so the local end-to-end suite
       now stops at migration 077 until Craig chooses how the Mac gets them (`OWNER-ACTIONS.md`).
     - **Landed as three commits over two PRs**: the feature; the fix CI found for the spec's
       clean-up (a plain `DELETE` on `collection_items` only moves a copy to the Trash); and the
       ranking fix. No pushed branch was rewritten.

367. **WebKit's end-to-end flakes: a case leaves a page only once it has settled (11 Nov, PR 150,
     `e100508`).** On 10 Nov CI's WebKit project failed four unrelated cases, one on each of four
     runs, each green on the next. Their traces show one cause: **WebKit cancels everything a page
     has in flight the moment a navigation starts**, where Chromium and Firefox keep loading until
     the next page commits. The page's script is still running, so it meets each cancelled load as
     a failure.
     - **The four, from their traces.** AC6's reload began 22 ms after the settings save went out
       and cancelled it, so the page came back unsaved. The cinemas case left `/cinemas` while its
       screen's chunks were arriving; the app's reload-once for a new build (X8) answered the
       cancelled chunk, and that reload interrupted the case's goto. The sign-out and Needs you
       cases failed in the navigation itself, "WebKit encountered an internal error", with 16 and
       12 loads cancelled under it; none of the ten navigations in those traces made with nothing in
       flight failed. The sign-out case met the same error on 26 Oct, AB4's reload race on 30 Oct
       was this too, and login's first-run case and both offline cases had each been patched for it
       one at a time.
     - **The harness waits** (`apps/e2e/support/settle.ts`): `goto` and `reload` on every page from
       `signedIn`, `page` or `context` first wait until nothing is in flight and nothing has started
       for 500 ms, Playwright's own measure of a quiet network. A page still loading after 15 s
       fails the case and names what it waited on. The wait is a boxed step that calls the
       original, so a failure still reads `page.goto` at the case's own line.
     - **A fetch counts once its answer arrives**, the body not awaited, and so does an answer from
       the service worker's cache. The first CI run of the guard failed 59 cases at the ceiling: on
       CI, Chromium never reported a profile photo's fetch finished, as the app reads only the status
       of its 404 (a probe found it open 20 s after Home rendered). The server has answered by then,
       so a save has landed, and the quiet half second still catches what the answer starts.
     - **`goBack` and `goForward` are left alone**: here they move within the page, which cancels
       nothing, and AA9's case goes Back with an answer still on its way on purpose.
     - **No retry.** The internal error came only with loads being cancelled, which the wait now
       prevents, and a retry around it would also have hidden the lost save and the hijacked
       navigation. If it recurs on a navigation made with nothing in flight, that is the engine
       alone, and a documented retry around that one error is the next step.
     - **Three specs changed as well.** AC6 waits for the Cinemas switch to show the server's answer
       before reloading ("Older films only" is disabled while any save is in flight, so on its own
       it proved nothing); the cinemas case waits for the screen the old address arrives at; the
       poster case holds only the film page's poster and fallback, not the night page's own. A new
       case, `settle.spec.ts`, holds a save at the network while a reload is asked for.
     - **Rejected: fixing only the four cases.** The race sits behind any navigation a case makes
       after an action; four separate cases met it in one day, and the earlier one-case fixes did
       not stop the next.
     - **Proved in CI** (WebKit cannot run on Craig's Mac): the E2E job ran three times on
       `e100508`, every project green each time with only the three documented skips: Chromium
       115 passed, Firefox 114, WebKit 113, jobs 9. Those were PR run 43017829727 (attempts 1 and
       4) and a dispatched run, 43043892379 (attempt 3). The four cases and `settle.spec.ts`
       passed in WebKit on all three. Four more attempts never reached a case: from about 15:00 to
       16:55 UTC the runners could not resolve Ubuntu's apt mirror, and `playwright install
       --with-deps` failed after an hour (STATUS gotcha 32). A throwaway probe branch (deleted) left
       `/cinemas` as soon as its address arrived, 25 times each in WebKit: 1 failure without the
       wait ("Frame load interrupted"), none with it. The internal error did not recur in 50 bare
       mid-load navigations, so it is rare as well as triggered. The local gate was green on
       `e100508` from a clean tree.
     - **Cost**: up to about a minute per browser. On the three runs WebKit took 8.8 to 10.1
       minutes, Chromium 6.6 to 7.4 and Firefox 8.1 to 8.9. Main's last run before the fix
       (42995277444) took 8.9, 6.2 and 7.8.
     - **Left open, not this fix's to change:** the app's reload-once for a new build also fires
       when a full navigation away cancels a chunk (WebKit, so Safari), and reloads the page being
       left, so a notification tap's `client.navigate` could lose to it; rare, as the app navigates
       in-page. The browser's poster requests still reach the real image.tmdb.org: the fake world
       covers the Python processes only.

368. **AE10 shipped: movie night that reaches a match (11 Nov, PR 151 `6c62136`).** Craig picked all
     five proposals of the 9 Nov sketch and gave his go on the data changes the same day. Drafting
     choices under #355, open to his overrule:
     - **Ten dealt, for a reason**: up to four films someone in the night rated 4½ or 5 (Home's
       "Worth a rewatch", per person), the rest in nobody in the night's diary, never TV, in the
       same stable shuffle (#157). A film somebody put forward is never dealt and sits above. Each
       dealt film says why, read when the list is read: "Worth a rewatch · Craig 5/5", "In neither
       diary" (what the app knows, not "unseen"). Mark rates nothing (#159), so in practice the
       rewatch picks are Craig's.
     - **Filters on the start form, not the night**: Under two hours (a known running time of 120
       minutes or less; unknown is left out), In neither diary, 4K (an owned 4K copy) and one
       genre, stored in the night's filters beside the older year and rating keys, still
       honoured. On the night they show as chips. Changing them on the night was rejected: it
       would re-deal a list someone had voted on. Feeling lucky on a night keeps to them too.
     - **Who is watching, nobody ticked**, as "Propose a trip" (#345); the button says "Start and
       send to Mark" once he is. The night is dealt after they are added, so both diaries count;
       a name that cannot be sent refuses the start rather than sending fewer. While the people
       load the form holds one picker row's height, so Start does not move (CI, 11 Nov).
     - **"Choosing now" from the database**: `movie_night_participants.last_seen_utc`, stamped by
       the night's reads, votes, suggestions and stream; the night page reads the session every
       minute while it is on screen; seen in the last five minutes is choosing now. The live
       stream alone was rejected: a phone's stream drops and reconnects too often. Only a count of
       each person's added films is shown, and the live vote event no longer names the film, so
       the count cannot be tied to the film just added.
     - **"Log it for both of us"**: one viewing per person in the night, dated that day in London,
       a rewatch for whoever had a viewing already; `logged_suggestion_id` and `logged_at_utc` on
       the night make a second tap write nothing. Allowed after the night ends. A film nobody owns
       gets its row with no copy, as the sync already does (#269); a film in the Trash is refused.
     - **The Letterboxd import claims an app-logged viewing**: the same person and film, within a
       day (closest date first), gets the entry's viewing id, date, rating and rewatch flag
       instead of a second row; a dry run claims nothing; the one-off diary backfill script is
       unchanged. Production had no app-logged viewings when it shipped.
     - **Untouched nights close when nights are read**: an open night with no votes closes two
       days after it started, or after its planned start; `ended_at_utc` is when it became due.
       Run by the list, a night's page, an invite and anything that changes a night; no new job.
       A night anyone voted on stays open until ended.
     - **Proved in CI only** (#362) for the migration, the database suite and the browser spec;
       three commits on the branch (the feature, the spec's boolean check, the Start fix), no
       pushed branch rewritten. CI was once dispatched by hand after GitHub's Actions incident
       stranded the PR's runs.

369. **X5's live data steps: the backfill and the seven corrections are written; the doubtful
     entries wait (12 Nov).** Craig replied "Yes to 1–3" to the read-only proposal
     `docs/reviews/watch-history-recovery-proposal-2026-11-12.md`:
     - **1, the backfill:** the 14 Oct plans, re-checked against that evening's rows. The check
       counted presence by viewing id (soft-deleted rows included), found no target gone or in
       the Trash, no row for the same film within a day, the same film under today's title rule,
       and no app-logged viewing. Writes: Craig 480, Mark 155. New films with no copies, filled
       in from TMDB: 416.
     - **2, the corrections:** the seven saved moves (six Mark's, one Craig's). Five targets
       needed a new film row.
     - **3, the 14 now-plain doubtful entries** (Craig 8, Mark 6): on 14 Oct two catalogue rows
       answered to their titles; since X10 one does, with the exact year, and it is owned. They
       went in through amended copies of the plans (`craig-backfill-amended.json`
       `598b8acf…`, `mark-backfill-amended.json` `b9a864a3…`, in the gitignored
       `.letterboxd-export/recovery-2026-11-12/`), each changed entry becoming `owned` on that
       row. Only those 14 entries and four fields differ from the originals, which are unchanged.
     - **How it ran:** first a backup by hand (run 43299415327, restore drill passed), then a
       re-check identical to the proposal, then X5's own commands on the Mac. Craig: 488
       written, 371 films, 13 already recorded, 0 skipped. Mark: 161, 45 films (28 of his were
       Craig's too), 3, 0. Corrections: 7 moved, 5 films. TMDB: 421 detail requests, 0
       failures, no searches. Read back through the read-only role: each approved entry
       written once, with its film, date, rewatch flag, rating and TMDB id; no doubtful entry
       written; no watch's TMDB id disagrees with its film's.
     - **No source read was needed.** Mark's 9 Nov preflight copy reached back to 1 Sep, and his
       diary file ends on 14 Sep (13 of 13 overlapping entries unchanged). Craig's 18 Oct sync
       reached back to 22 Feb, and his file ends on 9 Sep. So every unrecorded viewing was in
       the plans. Not covered by any source: an old viewing back-logged on Letterboxd after
       15 Sep, because the feed is ordered by viewing date.
     - **Left for a later pass (decision 4, not taken):** 87 doubtful entries (Craig 75, Mark
       12) and the 8 doubtful corrections, tiered privately in `doubtful-review.csv`. Writing any
       of them needs Craig's word, entry by entry or by tier.

370. **The Mac's pgserver gains `pg_trgm` and `unaccent` (13 Nov, at Craig's word, closing #362).**
     Since migration 077 (AE7) a local throwaway database stopped at 076, so every batch's
     migration, database tests and end-to-end suite were proved in CI only.
     - **How:** `scripts/pgserver-extensions.sh` downloads the official PostgreSQL 16.2 source
       (24.7 MB, its SHA-256 pinned in the script), extracts only `contrib/pg_trgm` and
       `contrib/unaccent`, and builds them with PGXS against pgserver's own `pg_config`, server
       headers and `postgres` binary, with this Mac's SDK in place of the one named in pgserver's
       build settings. It adds 14 files to pgserver and replaces none.
     - **Rejected:** building the whole server (pgserver already ships the headers and PGXS, so
       only the two modules are needed); Homebrew (no ready build for Intel macOS 13, #362); a
       second server such as Postgres.app (another install to keep, and not what the harness and
       the tests start).
     - **Proved:** A fresh local database migrated to 078 and back to base; the full API suite passed against it (2,844 tests, none skipped, in 3 min 20 s, where 1,140 of them used to skip on the Mac); and the end-to-end suite ran in Chromium on the Mac again, the first time since search's migration: 111 of 117 passed in 30.5 minutes, and the 6 that failed passed when re-run on their own (7 of 7 in 1.8 minutes), so a full local run is not yet a clean gate and CI stays the authority.
     - **Limits:** pgserver is 16.2 and CI runs 17, so CI stays the authority. A venv rebuild or a
       pgserver upgrade removes the modules; the script refuses a pgserver that is not 16.2 until
       that version's source and checksum are pinned.

371. **soupsieve 2.9.2 → 4.1 for two advisories (13 Nov, PR 152 `73e825e`).** CVE-2026-126190
     (GHSA-mmhr-3c5m-f64f, polynomial-time matching in the descendant combinator, CVSS 7.5) and
     CVE-2026-126192 (GHSA-4j63-6c4x-wfg4, quadratic `:has()` with a sibling combinator) were
     published on 12 Nov and failed main's dependency audit on `c7b460c`. `soupsieve` is
     BeautifulSoup's CSS selector engine: the price scrapers, the deals feed and the cinema parsers
     match selectors with it on pages they fetch, so the exposure was a slow scrape, not a breach.
     - **Why 4.1, not 2.10:** 2.10 fixes only the low one, so the audit would have stayed red. 4.1
       was the latest release, and OSV listed nothing against it.
     - **What a new selector must respect from now on:** `:has()` is CSS-strict by default (no
       combinators inside it and no `:has()` within `:has()`); custom selectors must be defined in
       dependency order; a template's contents are not part of the document; an iframe's contents
       are ordinary children. None of these was in use on 13 Nov, in the code or in the 10 shop
       selectors stored in production.
     - **Rejected:** telling the audit to ignore the advisories (weakening the gate), and waiting
       (every push red meanwhile).
     - **Proved:** only `soupsieve`'s lines change in both locks; ruff, mypy and the full API suite
       on a local Postgres (2,844, among them 252 for the scrapers, the deals feed and the cinema
       parsers); CI's seven jobs passed on PR 152, the audit and the browser tests in all three browsers included; production API and web were on `73e825e` at 15:03 GMT with `db: ok`. Its first real pages are tonight's 03:00 price scrape and the 08:00 cinema refresh.

372. **Craig's 13 Nov snags: his answers, and Group AF drafted for his go (13 Nov).** Craig sent
     eight snags one at a time; they were reconciled against the code and live data in
     `docs/reviews/feedback-reconciliation-2026-11-13.md`. He answered its five decisions the
     same evening:
     - **Every put-back is Mark's** ("it will always be Mark that puts it back"): the report's
       alternative, not its recommendation (the other keeper, only when a keeper borrowed the
       disc). The record agrees: all four loans ever were Craig's, and Mark shelved the two Craig
       returned on 28 Oct. Supersedes #363's first bullet for putting a disc back; handing one
       over and chasing an overdue loan keep #363's rule.
     - **Needs attention folds into Needs you**, for Craig only, as rows labelled App, with a Tell
       Craig line as a row labelled Mark, with Clear. Supersedes Batch X2's separate row on Home;
       the daily check and the API stay as they are. On 13 Nov it held one item, and Tell Craig
       had never been used.
     - **Home's Closest to complete names what each set is missing, with no buttons**; Want and
       Doesn't count stay on the set's page, which becomes a list. Supersedes AE3's buttons on
       Home (#358).
     - **Home's cinema strip leads with older films**, then the rest, then a See all tile.
     - **"All good to plan the other batches":** Group AF is drafted in `docs/phase-batches.md`.
       As with #355, a plan is not a go; the build waits for his word.
     - **Needing no choice, from the snags themselves:** At the cinema opens on All films, All
       days, superseding #360's default of today; a film's page gets the same day strip; "See
       what's on" follows the new default; Back returns to where you had scrolled.
     - The drafting choices, open to Craig's overrule, are listed under Group AF.

373. **AF1 shipped: Mark puts every disc back, and Needs attention is part of Needs you (13 Nov,
     PR 153, `057086f`).** Drafting choices under #372, open to Craig's overrule:
     - **A put-back's owner is Mark, found by his stable id among the active shelf keepers**
       (#306), whoever borrowed the disc and whoever recorded it back. With Mark not active it
       stays each keeper's own, rather than leaving the row. Loans is unchanged: either keeper can
       still confirm a disc shelved there.
     - **App rows come from the attention read Home already makes**, so Home asks for nothing new,
       and Mark's Needs you never asks for it. They sit after Craig's own items and before Mark's,
       amber, each opening where its Needs attention line opened, or saying what to do where there
       is nowhere to open.
     - **App rows come on top of Home's five people's items, never in their place**: Home shows
       five of the people's items, as before, and every App row and line besides, as Needs
       attention showed them all. So what has stopped is never only behind "See all", and the app's
       rows never push Mark's items off Home. The count and the Needs you page include them.
     - **A Tell Craig line is a row from its sender, in their words, with Clear.** The attention
       read gains `fromProfileId`, `fromName` and `body`, additive and zod-defaulted; `message`
       keeps "<name> says: …" for an older build. Clear's words are in its accessible name only, so
       the page never shows the line twice.
     - **A failed Needs you read still shows the App rows**, under its error panel; a failed
       attention read leaves them out, as it hid Needs attention before.
     - **The Needs attention card is gone** (its component deleted); its map of where each check
       opens moved beside the rows that use it.
     - **Proved:** the full API suite against the Mac's pgserver at 078 (2,837 passed, 9 skipped);
       `pnpm -r test` (shared 209, web 980); web lint, typecheck and build; AB1, AC1, AE8, AE9 and
       Tell Craig in Chromium on the Mac, two fixed on the way (AC1's last check now looks for the
       loans' rows, since Craig's card can hold App rows; Clear's repeated words). CI's first full
       run then failed AE8 in all three browsers: with several of the check's problems open, App rows
       filled Home's five and pushed "Ask Mark for …" behind "See all" (the rule above is the fix,
       `057086f`). CI's seven jobs then passed on PR 153, the browser tests in all three browsers
       included.
     - **Read back on production at 20:10 GMT**, API and web on `057086f` with `db: ok`, through the
       API's own Needs you read in a READ ONLY transaction: Craig's holds Halloween and The Silence
       of the Lambs as Mark's to put back, and Mark's holds them as his own. Not seen yet: either
       phone.

374. **AF2 shipped: Closest to complete names what is missing on Home; a set's page is a tidy
     list (13 Nov, PR 154, `06eb330`).** Drafting choices under #372, open to Craig's overrule:
     - **Home keeps three sets, each one block that opens it**: name, count and bar, then one line
       naming up to three missing films with their years, "+N" kept in sight at the end however
       long the titles run (two lines at most). No buttons on Home, for either person.
     - **A set's page is padded once**: Home and the list of sets already hold it in the page's
       own padding, and the second 16 px each side had left a phone's grid columns 100 px wide.
     - **Missing films are a list, not a grid**: a small greyed poster, title and year whole, a
       small TMDB link, then "Add to Wanted" (Craig's) and "Doesn't count" side by side, wrapping
       onto a second line on the narrowest phones rather than overlapping.
     - **"Add all N to Wanted" sits under the Missing heading**, worded "Add 1 to Wanted" for one.
     - **Not counted and On the shelf are unchanged.**
     - **Proved:** `pnpm -r test` (shared 209, web 983); web lint, typecheck and build; AE3 and
       Home's layout case in Chromium on the Mac, AE3 now acting from the set's page and checking
       the two buttons stay apart and inside their row at 320, 375 and 390 px; screenshots looked
       at in both themes. CI's seven jobs on PR 154.
     - **Production**: API and web on `06eb330` with `db: ok` at 21:02 GMT. Not seen yet: either phone.

375. **AF3 shipped: At the cinema opens on All films, All days; Home's strip leads with older
     films; a film's page has the day strip (13 Nov, PR 155, `aeb2dbb`).** Drafting choices under
     #372, open to Craig's overrule:
     - **No day in the address is All days** (superseding #360's default of today). A picked day,
       today included, is `?day=YYYY-MM-DD`; AE5's `?day=all` and a day already gone read as All
       days. "Nothing more today" shows only when today is picked. Every way in (Home's strip and
       card, Movie night's tab and "See what's on", the menu, a film page's "See what is on") uses
       the bare address, so each opens on All days with no change of its own.
     - **All days leads the strip**, so the default choice is in sight on a phone rather than at the
       far end of a fortnight of chips. The strip is one shared piece for both pages.
     - **A film's page has the strip, with only the days the film is on**, plus All days. It opens on
       the day picked on At the cinema (a day's film links carry it), or otherwise on the film's
       first day; a picked day replaces the address, so Back leaves the film's page in one step.
       A day carried that the film is not on opens its first day.
     - **Home's strip: the week's older films first, soonest showing first**, then the rest in At the
       cinema's order (widest first), twelve posters and then a "See all films" tile that opens At
       the cinema.
     - **Proved:** `pnpm -r test` (shared 209, web 989); web lint, typecheck and build; AE5, AC4, AC5,
       AC7, AE6, the cinemas case and Home's layout case in Chromium on the Mac, two fixed on the way
       (AC4's Home strip now leads with the rerun and ends with See all; AC7's film page picks All
       days to see both cinemas). CI's seven jobs on PR 155.
     - **Production**: API and web on `aeb2dbb` with `db: ok` at 22:49 GMT. Not seen yet: either phone.

376. **AF4 shipped: Back keeps your place (13 Nov, PR 156, `c2f080e`).** Drafting choices under #372,
     open to Craig's overrule:
     - **Places are kept per step in history, for each scroll region**: the app's own panel, where
       every page scrolls, and the Archive's grid, list and compact views, which scroll in boxes
       of their own. A region is any element marked `data-scroll-memory`.
     - **Written as the reader scrolls**, so the last place is never lost to a page already
       replaced; kept in memory and in the browser session (sixty steps), so a reload keeps it and
       closing the app does not.
     - **Back and Forward put each region back** once its page is drawn, frame by frame for up to
       2.5 seconds while it loads, then hold it for 0.4 seconds, so a component that sets its own
       scroll as it mounts (the Archive's virtual grid starts at the top) is put right. Any wheel,
       touch, key or press stops it, so it never fights the reader. A page grown shorter lands as
       far down as it can.
     - **A newly opened page starts at the top**; one whose link names a heading opens at it.
       **A replaced address (a filter, a matched listing) keeps the place.**
     - **A page opened afresh is history's "default" step**, which an earlier visit to another page
       may have used: its old places are forgotten rather than restored. The Home case found this
       on the Mac, as a Home that came back 384 px too far down.
     - **A completion set opened in place of Home or the list of sets** opens at its top, and its
       back control puts the page where it was; while it is open, history keeps the page's place,
       not the panel's.
     - **Proved:** unit tests for the memory and the router side (12); `pnpm -r test` (shared 209,
       web 1,001); web lint, typecheck and build; four end-to-end cases in Chromium on the Mac
       (Archive → film → the phone's back arrow; At the cinema → film → the browser's Back; Home →
       set → its Home button; a filter keeps the place), then the full Chromium suite (121 passed).
       CI's seven jobs on PR 156, the cases in all three browsers.
     - **Not proved:** iOS Safari and the Home Screen app, which CI's WebKit is not;
       `OWNER-ACTIONS.md` asks Craig to try it.
     - **Production**: API and web on `c2f080e` with `db: ok` at 23:29 GMT.

377. **Main's red during Group AF fixed (14 Nov, PR 157, `addf6f9`).** Main's end-to-end job failed
     on the runs for AF1's close-out (`318aa5a`) and Group AF's (`1d922be`); each batch's PR had
     passed CI, and so had main's run on each batch's merge.
     - **Movie night, Chromium, on both runs: a real bug.** A film page chose its night from the
       list of nights already on the phone, which could predate a night just started, so "Add to
       movie night" put the film on an older open night and opened that night. The failing run's
       trace showed the suggestion posted to a different night from the one started. Now the night
       is the one picked, or else the newest open night read from the API as the button is tapped;
       both film pages read the list again as they open; starting a night puts it at the top of the
       list on the phone at once. On the Mac the case failed once in fifteen runs before and passed
       twenty of twenty after; it now also checks the film lands on the night just started.
     - **AF4's Archive case, WebKit, on Group AF's run.** The grid guesses row heights until it
       draws them, so a grid laid out afresh puts the same pixel place over different films, and it
       moves to keep its films in view as it measures. The grid now keeps its layout (columns and
       measured rows) for Back and starts from it and the remembered place, re-measuring only when
       its columns change; the restore undoes only a jump of half a screen or more. The case reads
       the place as the film is tapped and checks the film is back where it was on the screen.
     - **A slip, owned.** No one read main's run on AF1's close-out, red at 20:37 GMT on 13 Nov.
       AF2's PR was already in CI; AF3 began after it, which close-out condition 4 forbids. Main's
       next runs passed, because the case failed only sometimes, so the red was found on 14 Nov,
       after Group AF's close-out failed the same way. Close-out step 11 ended at "push `main`" and
       never waited for that run. It now waits for `main`'s runs on the merge and on the docs
       commit, and a red one is fixed first, on its own `fix/` branch.
     - **Proved:** `pnpm -r test` (shared 209, web 1,007); web lint, typecheck and build; movie
       night ×20 and each AF4 case ×5 in Chromium on the Mac, 19 of 20 for AF4: the twentieth lost
       the harness's own sign-in to a dropped local connection (`ECONNRESET`) before its page
       opened. CI's seven jobs on PR 157, the browser cases in all three browsers.
     - **Production**: API and web on `addf6f9` with `db: ok` at 13:01 GMT.

378. **A corrected film's reviews are looked up again (14 Nov, PR 158, `558d48d`).** Built at
     Craig's word ("Yes, build it"), after a read-only look at Dead Man's Shoes the same day.
     - **The defect.** A review row answers the film as it stood when it was found: its title and
       year are what Brave was asked for, and what a Blu-ray.com page's year was checked against.
       Correcting a film's match made the row an answer about another film, and nothing looked
       again, since only an old `none` is searched again. Live on 14 Nov: Dead Man's Shoes, wanted
       as the 1940 film (TMDB 416920) while Second Sight and Zavvi sell the 2004 one, had its
       Blu-ray.com page rejected as a 2004 film; Bad Lieutenant: Port of Call New Orleans,
       corrected from the 1992 film on 16 Oct, showed the 1992 film's score; Salem's Lot,
       corrected from 2024 to 1979 on 15 Oct, kept a verdict reached as the 2024 film.
     - **The rule.** The nightly reviews batch first forgets each row found before its film's
       latest `identify` or `undo_identify` audit, and looks it up again that night within the
       existing caps. A merge is left alone: the film merged into is the film it was. No schema
       change.
     - **Rejected:** clearing the rows inside the correction itself. It misses corrections already
       made, or made before this shipped, and ties identification to reviews, whose undo would
       then have to restore them.
     - **Not covered:** until that night, a film's page still shows a review found before its
       correction (at most a day).
     - **First effect:** on 14 Nov the rule matched 2 live rows (Bad Lieutenant's score and
       Salem's Lot's verdict) of 394 audited corrections, in about 13 ms. Dead Man's Shoes joins
       when Craig corrects its match on its page (`OWNER-ACTIONS.md`); Batch 21 then has its third
       film.
     - **Proved:** 4 new tests, the Dead Man's Shoes shape failing without the fix; the full API
       suite against a throwaway Postgres 16 on the Mac (2,841 passed); ruff, format, mypy;
       `pnpm -r test` (shared 209, web 1,007), web lint, typecheck and build; CI's seven jobs
       on PR 158.
     - **Production**: API and web on `558d48d` with `db: ok` at 14:49 GMT. First real run: the
       reviews batch at about 02:00 UTC on 15 Nov; read Bad Lieutenant's and Salem's Lot's rows
       back after it.

379. **Main's red on AF4's At the cinema case fixed (15 Nov, PR 159, `962f96c`).** Main's
     end-to-end job failed in WebKit on both runs after PR 158 (`558d48d`, `268d722`), on one
     case, "AF4 Back from a film at the cinema puts At the cinema where it was". It had passed on
     PR 158's run and on the four earlier runs of 14 Nov. Fixed first, on its own branch, as
     close-out step 11 requires (#377). Test-only: no app code changed.
     - **Back was right; the case read the place too early.** The failing run's trace: the case
       scrolled the film's link into view and read 857. Playwright's click found the link moving
       ("element is not stable"), scrolled it into view again, to 693, and tapped it there. Back
       came back to 693 and stayed. The first red run's numbers fit the same cause the other way
       round: it read 804, and Back came back to 857 (its trace was not downloaded).
     - **What moved the link:** the fake world has no posters, so each falls back to the
       placeholder, and in WebKit a poster doing that is drawn square for a frame (about 107 px
       tall, not 160), moving the cards around it while Playwright waits.
     - **The rule:** a case that checks where Back lands reads the place at the tap itself
       (`apps/e2e/support/scroll-place.ts`: a click listener records the scroll box's place as
       the tap lands), and draws its posters as the phone does (`posters()`, already in five
       specs), so none falls back mid-case. The Home set case had the same shape and gets both;
       the Archive case, which already taps by coordinates (#377), draws posters too. The cinema
       case now also checks the tap opened the film's page. The check stays within 2 px.
       `apps/e2e/README.md` carries the rule for new cases.
     - **Rejected:** loosening the check, or retrying the case: a flaky case is a defect.
     - **Not changed:** in WebKit, a poster that fails to load is drawn square for a frame before
       the placeholder shows. Real posters load from TMDB, so the phones should rarely see it.
     - **Proved:** each AF4 case five times in Chromium and in Firefox on the Mac, 40 of 40; the
       e2e typecheck; the rest of the local gate, with no app code changed (API 2,841 passed, web
       1,007, shared 209). CI's seven jobs on PR 159, with WebKit (119 passed, its 2 recorded
       skips), which cannot run on the Mac (Playwright has no build for macOS 13).
     - **Production**: API and web on `962f96c` with `db: ok` at 10:49 GMT.

380. **A corrected film's discs are looked up again (15 Nov, PR 160, `6910e14`).** The specs
     counterpart of #378, built at Craig's word ("The 1979 film"), after reading back the first
     night of #378.
     - **The defect.** A disc's Blu-ray.com page answers the film as it stood when the page was
       chosen: the search used its title, the matcher judged the results by it, and the fetch
       checked the page's year against its year. A correction made the film another, and nothing
       looked again. Live on 15 Nov: Salem's Lot, corrected from the 2024 film to the 1979 one on
       15 Oct (Craig: his 4K disc is the 1979 film), kept the specs of the 2024 film's 4K page,
       read on 27 Sep, and #378's run refused that page's review as a 2024 film for good, since
       an owned film's review is seeded only from its disc's page. Eight discs (Alice in
       Wonderland, Band of Brothers, Cloak and Dagger, Neighbors, No Way Out, The Bridge on the
       River Kwai, The Halfway House, The Harder They Fall), sent back on 24–26 Sep because the
       page's year was not the year of the film they were then wrongly identified as, stayed in
       Craig's queue after the corrections of 15–16 Oct made each page's year the film's.
     - **The rule.** A spec batch, as it starts and only when it can search, forgets each lookup
       the matcher decided before the film's latest `identify` or `undo_identify` (not a merge):
       the lookup and its kept results, the fields its page gave the disc, and a Blu-ray.com
       review seeded from that page unless another owned copy still has it. The disc is then
       searched again under the film as it is now. What counts as a correction now lives in
       `services/identification.py` (`latest_corrections`), shared with #378.
     - **Left alone:** a page Craig chose or a disc he skipped; a page chosen after the
       correction; a disc never given a page (Batch T10 and the second look handle those).
     - **Rejected:** a one-off data fix for Salem's Lot: it misses the eight and every
       correction to come.
     - **Not covered:** until that night's batch, the disc still shows the old page's details
       (at most a day).
     - **First effect:** read-only on 15 Nov, the rule matches exactly 9 owned discs and Salem's
       Lot's one seeded review; the first batch, about 02:00 UTC on 16 Nov, spends 9 Brave
       searches on them (the cap is 150 a night). Read them back after it.
     - **Proved:** 5 new tests (Salem's Lot's shape fails without the fix; the eight's shape
       with the real film-page correction, tried once and not again; what a correction does not
       reach left alone; a review another copy seeds kept; no key, nothing forgotten); #378's
       tests and forget-all's with the shared code; the full gate on the Mac against a throwaway
       Postgres 16 (API 2,846 passed, web 1,007, shared 209); CI's seven jobs on PR 160.
     - **Production**: API and web on `6910e14` with `db: ok` at 22:43 GMT.


381. **The four ODEONs are read again, and a cinema that stops reaches Craig (16 Nov, PR 161,
     `a2caf8c`).** A fast-lane fix Craig approved on 16 Nov, found by the wave 2 review's
     check-in and kept apart from the review.
     - **The defect.** From 12 Nov every morning's programme run returned nothing for ODEON
       Braehead, East Kilbride, Glasgow Quay and Kilmarnock: `parse_cinematimes` raised "venue
       identity differs from the approved branch". Rows fell from 2,247 (11 Nov) to 888 (16 Nov).
       Nothing said so: every run since the first (3 Nov) has ended `partial`, and the daily
       check did not watch the cinema programme at all.
     - **What changed on the page (read 16 Nov, 5 GETs).** Each ODEON page on CinemaTimes now
       states its theatre in two JSON-LD blocks: its details, then its amenities, both with the
       same `@id` (`<the venue's own page>#theater`), the same name and the same `url`. The guard
       required exactly one `MovieTheater` node, so it refused the branch's own page. The Omniplex's
       page still has one node, so it was unaffected.
     - **Proof each page is still its branch.** Each page's `@id` and `url` are that branch's own
       CinemaTimes page; its address is the branch's (KA1 3XF, G5 8NP, PA4 8XU, G74 1PG); and every
       showing's booking link carries that branch's ODEON code (019: 163 of 163, 530: 280, 615:
       259, 923: 205).
     - **The rule, no looser for another branch.** One `MovieTheater` node with the approved name
       reads as before. More than one is accepted only when every node has the approved name and
       the same `@id`, which is the venue's own page with `#theater`, and any `url` is that page.
       A second theatre, another name, another page's `@id` or `url`, or two nodes without an `@id`
       are refused, as before; every showing's booking link must still name the branch.
     - **The check.** The daily check now names, in Craig's Needs you as App rows, each
       switched-on cinema whose latest read failed or found no showings ("ODEON Braehead's
       listings failed on 16 Nov (…); it last had showings on 11 Nov"), and the cinema programme
       when it has not run for 26 hours or its whole run failed. Keys `cinema:<slug>` and
       `cinema:job`. Since the check runs before the refresh in the 08:00 job, the cinema rows
       are checked again straight after it (scoped to `cinema:` keys, every other row left as the
       morning recorded it), and a new one is pushed that morning. Nothing is said while no cinema
       is switched on.
     - **Rejected:** watching the run's status. `partial` cannot carry a signal as it stands:
       a run is `healthy` only when every venue proves every day of the 14-day window complete,
       and no CinemaTimes, Cineworld, Everyman, GFT or Science Centre read ever proves one
       (`completeDates` is empty for them by design), so every run is `partial`. What `partial`
       should mean is for the wave 2 review's roadmap; this change does not need it.
     - **Rejected:** dropping the one-node rule for "any node with the right name". It would
       accept a page listing two theatres that happened to share a name.
     - **Not covered:** the four ODEONs have no showings for 12–16 Nov beyond what was stored
       on 11 Nov; the next morning's run (17 Nov, about 08:00 UTC) reads their next 10 days.
       Reminders are covered already: the check runs inside that job, and Home names the check
       itself when it is a day late.
     - **Proved:** 12 new tests (the new page read, 163 showings; the page refused as each other
       CinemaTimes branch; five tampered second nodes refused; the old specimens unchanged; a
       showing booked at another branch refused; failed and empty cinemas named with their last
       good day; a quiet, never-run or failed job named, and nothing while no cinema is on; the
       after-refresh pass names today's failure, pushes once and leaves other rows alone; its
       place in the 08:00 job). The full gate on the Mac against a throwaway Postgres (API 2,865
       passed, web 1,007, shared 209); CI's seven jobs on PR 161, browsers included. A read-only
       dry run of the merged parser through the app's own collector on 16 Nov at 10:45 UTC: all
       four read, 907 showings over 10 days, no errors (9 GETs in all that day).
     - **Read back on 17 Nov** after the 08:00 run: each ODEON's rows in the run's report, and the
       307 future ODEON showings still `confirmed` and last seen 11 Nov (all starting 16–17 Nov):
       those from 17 Nov seen again or withdrawn/cancelled. Whether a showing a source stops
       returning should stay `confirmed` is for the review's roadmap.

382. **The repository stays public for now (16 Nov, wave 2 review, scope decision 6).** The review
     found the repo public (DS50-03): GitHub's event log records it made public on 10 Nov at 23:49 UTC,
     while the owner record, the review brief and the digest said private, and no decision recorded the
     change. The owner chose on 16 Nov to keep it public for now.
     - **Why:** a scan of the whole history on 16 Nov (1,002 commits and every PR's head, no value
       printed) found one credential, the April GitHub token, which the owner record says is revoked;
       only `.env.example` files were ever committed. Going private again would put CI's seven jobs and
       the end-to-end job against the free Actions minutes, which nobody has measured.
     - **What it means for every agent:** each committed word is written for publication. No names,
       handles, personal quotes or values tied to a person in new docs; personal material (a scorecard,
       screenshots of real data, data extracts) stays in the gitignored scratch folder.
     - **Left to the owner:** switching on secret scanning and push protection (a security setting,
       off on 16 Nov; roadmap decision 7); whether wave 1's tracked scorecard leaves the tree (roadmap
       decision 6). A history rewrite stays the owner's alone.
     - **Supersedes:** the "the repo is private" premise of `OWNER-ACTIONS.md` item 9 and of the review
       brief. The April token is dead, so no history rewrite follows from it.
     - **Not chosen now:** going private before measuring the Actions minutes it would cost.

383. **Wave 2's roadmap answered, and Group AG written (16 Nov).** The wave 2 review (Batches 49–54,
     `docs/reviews/BATCH_49-54_ROADMAP.md`, PR 162) put ten decisions to the owner. In chat they came
     to four choices, five jobs only the owner can do, and one already settled. The owner answered on
     16 Nov: yes to all four choices except the assistant, which stays.
     - **The rows (roadmap decision 10): yes.** Group AG is in `docs/phase-batches.md`: AG1–AG10 in
       five sittings, each started at the owner's go. As with #355 and #372, the rows are a plan,
       not a go.
     - **Pushes (decision 4): yes,** once the viewer has been asked, before AG6 (from 25 Nov):
       Wanted finds and finds of 40% or more at once; upgrades as one daily summary at 18:00 UK
       time; quiet hours 22:00–07:00 by default; each person may choose Wanted-only.
     - **The assistant (decision 5): kept.** This overrules the roadmap's recommendation (AI51-02,
       UX54-06) to freeze it and retire it at fewer than five questions by 31 Jan 2027, against 15
       model calls ever and none since 18 Oct. #261, #300 and #331 stand. AG8 is written: refusals,
       strict tools, the prompt's key lines, and a label on its header icon. Its paid canary runs
       once Railway access works, at the owner's word (about $0.08). The model stays
       `claude-sonnet-5` until AG8 ships (AI51-05).
     - **Wave 1's scorecard (decision 6): leaves the tree in AG9,** by an ordinary commit, with no
       history rewrite (#382).
     - **The owner's own (decisions 1–3 and 7–9):** the *Bad Lieutenant* question goes on the
       viewer's Needs you once AG5 generalises the want question, as the owner asked earlier on
       16 Nov. The 14 Nov item to correct *Dead Man's Shoes* is superseded by the app's own question,
       answered on 15 Nov: the 1940 film, which the want already holds. The phantom *King Kong*
       copy, the *Hitchcock* shelf check, secret scanning and push protection, a new Railway token
       and the backup key's second copy are at the top of `OWNER-ACTIONS.md`.
     - **Raised from the roadmap's settings, open to the owner's overrule:** AG4, AG5 and AG6 at
       `xhigh`, since each writes live data or changes a table's shape, as X5 and X9 did; AG9 on the
       top tier, since it changes the login lockout.
     - **First names in the review's docs stay** (the scope note, R1 and R2): both are already
       public across the repo.

384. **AG1: the 08:00 job survives one person's failure (17 Nov, CR49-01).** Group AG's first batch,
     started with sitting 1 at the owner's go on 16 Nov (#383). PR 163, `1e14283`.
     - **What changed:** the weekly Letterboxd sync takes each person's id and name as plain values
       before syncing anyone, reads the profile afresh for its own sync, and writes a failure on a
       run row of its own, committed. The 08:00 job runs the sync on a session of its own; the sync,
       the cinema refresh, the cinema check and the cinema digest each run guarded. The reminders,
       the daily check and delivery stay unguarded: they are the job's own work.
     - **Choices made on the owner's behalf, open to overrule:**
       - A failed person is not due again for a week, since the failed run counts as that week's
         sync. The alternative, retrying each morning, would repeat a deterministic crash daily.
       - A guarded step's failure prints its traceback and leaves the job's exit code alone, as
         the cinema refresh already did; nothing reads Railway's exit codes (L3). AG2 makes the
         failure reach the daily check through the job's heartbeat.
       - The rollback guard is a static scan of `src`: after `rollback()` inside an `except`, an
         attribute may be read only from the session, the exception, an import, a row fetched
         again, or a name listed as not a row (nine, each with what it is, each checked to be
         still needed). The scan found no second live instance of CR49-01's bug.
     - **Unverified until the 17 Nov 08:00 run:** each person's sync row (only if a sync is due)
       and the digest sent. A real failure was not injected live.

385. **AG2: every scheduled thing watched, by one rule (17 Nov, DS50-01, CR49-04, DS50-05, MK53-02).**
     Group AG's second batch, closing sitting 1 (#383). PR 164, `efa5f9b`.
     - **The rule:** `heartbeat.SCHEDULED` lists the eight scheduled things once (the five Railway
       crons, the cinema programme and the TMDB refresh inside the 08:00 job, and the backup
       workflow), with a cadence and where each schedule lives. Every beat carries a failure figure
       (what the run's own exit code is about) and its cadence; the daily check reads every beat,
       listed or not. CI reads `.railway/railway.ts` and the scheduled workflows and fails on one
       not listed, not beating, or beating with no failure figure.
     - **Choices made on the owner's behalf, open to overrule:**
       - **The backup beats through a definer function, not a table grant or a GitHub read.**
         `record_backup_heartbeat` (migration 079) writes the `backup` row and nothing else; only
         `mcu_backup` may call it. A table grant would let the role forge any job's beat; reading
         the workflow's runs from GitHub would need a token on Railway (a credential change) or
         rely on the repository staying public (#382 says "for now").
       - **The TMDB refresh moved, not copied:** the calendar read no longer refreshes film details.
         It runs last in the 08:00 job, after the digest, so a slow TMDB never holds the digest.
         Never-synced films go first, once; the first run after deploy takes 24 (all watch-only
         films the weekly sync added bare, read back on 17 Nov through the read-only role).
       - **`healthy` stays the run table's word for ok** (the table's check constraint and the digest
         read it); the criterion's "ok" is that state. Metadata waiting for review no longer makes
         a run `partial`: it is not a cinema reading less.
       - **"Off its search page" counts only when the page there lists nothing,** so a search
         that redirects to a priced product page is read as before. A night of nothing for every
         want counts toward the weekly ask, as the criterion asks, so a shop that stocks none of
         the wants also goes weekly after seven nights and is named.
       - **A thing that began beating with AG2 is not "never run" before it could have run:** the
         TMDB refresh from 18 Nov, 10:00 UTC, the backup from 25 Nov, 08:00 UTC.
       - **Four test expectations changed, each by a criterion:** the TMDB refresh test now expects
         a never-synced film refreshed; the calendar test proves the calendar no longer refreshes
         details; the cinema digest end-to-end case expects a working run to read `healthy`; one
         job test's fake heartbeat accepts keyword arguments.
     - **Unverified:** the next daily check's eight rows, the first live TMDB refresh, the backup's
       first heartbeat (22 Nov), and the shop rule on Zavvi's real redirect (fixture-proved only).

386. **AG3: say it where people look (17 Nov, CT52-01, UX54-01, UX54-02, UX54-03).** Group AG's third
     batch, opening sitting 2 at the owner's go (#383). PR 165, `879860e`.
     - **What changed:** one "N cinemas not read since <date>" line, at the top of At the cinema (with
       its filters, for the cinemas the view is narrowed to) and under Home's strip heading, from the
       stale test the film page uses, now one set of functions in `lib/cinemas.ts` that a web test
       refuses to see copied; a stale time chip says "stale"; the digest push ends with "N cinemas not
       read today". A person's own Home says when their phone gets no notifications, from
       `GET /api/v1/attention/mine`, which runs the daily check's own rule on the caller. Needs you
       rows are labelled by whose move it is; the control that assigns reviews is on Administration.
     - **Choices made on the owner's behalf, open to overrule:**
       - **The digest line goes only on a digest that is sent.** A day with no new film still sends
         nothing, even if cinemas were not read; the daily check and the screens say it then.
       - **"Not read today" counts switched-on cinemas the run did not read,** not cinemas paused
         before their first enable. The figure is stored with each recipient's day, so a push held
         for quiet hours, or rewritten for older films only, keeps its line.
       - **The phone notice is worked out as it is read, not copied from the 08:00 check's row,**
         so turning notifications on clears it at once. The admin sees it as well as their own App
         row; the two say the same thing.
       - **An answered review, or one whose record changed, is the admin's move.** The admin reads
         it as theirs ("Apply <name>'s answer", labelled You, first); the person who answered reads
         "You answered · waiting for the admin", labelled Admin, after what is still theirs. The
         label has no name because the read does not carry the admin's.
       - **Three test expectations changed, each by a criterion:** the answered-review wording on
         Home's Needs you; the assign-reviews test moved, unchanged, to its component's file; the
         end-to-end case for reviews now assigns from Administration.
     - **Unverified:** a real phone at 375 px (the check ran in Chromium, both themes, both people);
       the digest's closing line on a live morning; the notice on a real device with no
       subscription.

387. **AG7: one title fold (17 Nov, CR49-03, CT52-05).** Group AG's fourth batch, closing sitting 2 (#383).
     PR 166, `8a4b337`.
     - **What changed:** the cinema matcher's key (`identity.normal`, behind grouping, lookups and
       "also listed") and its match (`identity.same_title`) are built on `title_key.fold`, with spaces
       removed on top, so "Spider-Man" still meets "Spiderman" as it did. `read_title` writes
       typographic apostrophes, quotes and dashes as plain ones before any pattern, takes
       "<Name> Curates:" as a prefix and a certificate such as "(18 TBC)" after an IMAX suffix. The
       fifteen crafted pairs and the three live titles are tests, which fail on the old rule; a test
       fails on any `unicodedata.normalize` outside `title_key.py`, with an allow-list that holds
       only that file.
     - **Choices made on the owner's behalf, open to overrule:**
       - **An empty key is no title** in the cinema rule, as in the shared one; the old rule matched
         two titles that were only punctuation.
       - **The query now carries plain punctuation,** so a film's own "Don’t" is searched as "Don't".
         Only three of the 203 distinct live titles read differently; grouping by key was identical
         under the old and new rule (148 keys), checked read-only.
       - **The fifteen pairs are this batch's own,** since the review's list was not in the tree: nine
         fail on the old rule, not the review's twelve of its own fifteen.
       - **No test expectation changed.**
     - **Unverified:** whether the three titles link on the next 08:00 run: one may have no TMDB
       film, which would be a gap, not the rule.

388. **AG4: found for the film it is (17 Nov, CR49-02, CR49-05, CT52-02, CT52-03).** Group AG's fifth
     batch, opening sitting 3 (#383). PR 167, `fec8628`. Amends #378 and #380.
     - **The mechanism, the owner's choice on 17 Nov: a stamp, not one `identity_changed` hook.**
       Six stores carry `found_for`, not null: `film_reviews`, `disc_valuations`,
       `ebay_used_listings`, `ebay_used_scans`, `ebay_price_refs` and `spec_lookups` (migration
       080). It holds what the film was when the row was found: `film:<TMDB id>`, else
       `tv:<TMDB series id>`, else `none`. A row whose stamp is not its film now is forgotten and
       looked up again (`services/found_for.py`). Identify, undo, merge and move sweep what they
       touched, in their own transaction; the nightly spec and review job (`cron-specs`) sweeps
       everything first.
     - **Retired into it:** #378's and #380's audit rule (`latest_corrections`, read by the review
       and disc spec batches) and the disc values' time rule (priced before the film's last TMDB
       sync), which an undo defeated by putting the old sync time back. No live value was due by
       that rule when it went (0 of 1,495, read-only). Batch T10's once-only search again of a
       queued disc stays as it was.
     - **A move is a correction for its copy (CT52-02):** a moved copy's matcher-found page and
       specs are forgotten. **A merge moves every link (CR49-05),** the cinema link included. Each
       foreign key to `movies` is listed as moved, dropped (credits, identify lookups) or stamped;
       CI fails on one that is not, and on a writer of a stamped store that does not stamp.
     - **The daily check names two owned copies of one film and format with one disc page
       (CT52-03),** as a Needs you row the admin is pushed for once, like any new problem. Two
       groups on 17 Nov, both the owner's to settle (`OWNER-ACTIONS.md`).
     - **Backfill, at the owner's word on 17 Nov:** at deploy every existing row was stamped with its
       film as it is now (31,754), except 40 the retired rules already judged to answer another
       film, stamped `stale` for the first sweep: 3 eBay usual prices and 37 disc page lookups (36
       queued discs, and the moved *French Connection* copy's page). Nothing was deleted at deploy.
       Read back after deploy: the counts as previewed, every other stamp agreeing with its film,
       and both the read-only and the backup role reading the new column.
     - **Choices made on the owner's behalf, open to overrule:**
       - **The nightly sweep forgets 50 rows at most.** Past that it forgets nothing, logs the
         count and counts a failure on the job's heartbeat, so a mass forgetting waits for a person.
       - **A disc page a person chose is kept.** The sweep forgets only what the matcher found.
       - **IMDb ratings are left as they are:** they are keyed by the IMDb id they were read for,
         which is already a stamp.
       - **Re-accepting a page through an identify doubt writes a new lookup** when the sweep has
         just forgotten the old one.
       - **The backfill relinks no cinema film.** Past merges lost no cinema link: all 12 ran
         14–16 Oct, before the first cinema run on 3 Nov. The 25 unlinked listings whose film is
         now in the collection are timing gaps; each links at the next read that lists it.
     - **Test expectations changed, each because the criterion asks for one mechanism for every
       fact found for a film:**
       - `test_reviews_batch`: the corrected-film tests drive identify, undo and the sweep rather
         than audit rows the batch read; two are renamed for what they now prove
         (`…_found_for_another_film_is_forgotten`, `…_and_its_undo_both_forget`).
       - `test_spec_backfill`: the first corrected-film test runs the nightly sweep before the
         batch, since the batch no longer forgets.
       - `test_spec_backfill`: "what a correction did not reach is left as it was" drops its
         never-paged disc, which is now forgotten and searched again; a new test says so (Batch
         T10 covered only a film identified since its search).
       - `test_spec_backfill`: a review another copy still seeds is forgotten and seeded again for
         the film it is, not kept (`…_is_seeded_again`).
       - `test_spec_backfill`: without a Brave key the nightly job still forgets, since the sweep
         runs before the key check (`…_nightly_job_does_key_or_not`, was "without a key nothing is
         forgotten").
       - `test_identify_doubts`: the page re-accepted when a film is identified again is read from
         the new lookup, with the same status, page and how.
       - Fixtures in a dozen test files gained `found_for`, the new not-null column; two integrity
         tests in `test_valuation_runs` gained it so they still fail on the constraint they name.
     - **Unverified:** the first sweep forgetting the 40 and searching the 37 discs again
       (`cron-specs`, about 02:00 UTC on 18 Nov); the daily check's two duplicate-copy rows and
       their pushes (the 08:00 run); a real identify, undo, merge or move on live data.

389. **AG5: wants know their film (18 Nov, CT52-04, MK53-03).** Group AG's sixth batch, closing
     sitting 3 (#383). PR 168, `fd9286f`. Amends #351.
     - **A shop listing's year must meet the want's film,** within one year, as the eBay rule has
       it. One that names a bracketed year further off is another film's: the shop job records it
       marked (`price_checks.another_film = 'year'`), never as a price, with no alert and no
       strike against the shop (it counts as not stocked). Every reader of shop prices filters on
       `PRICED`: the Wanted list, the price-drop check, the 90-day roll-up and the eBay deal
       yardstick; CI fails on a function selecting from `price_checks` that decides neither way.
     - **One rule for stored and new listings.** The nightly shop job judges every stored listing
       by its want's film as it is now before it reads the shops, so a want corrected or asked
       since is judged afresh, and a want corrected to the shop's film gets its prices back.
     - **The pass, at the owner's word (17 Nov, "Yes, hide all 82"):** the first run after deploy
       hides 82 of 274 stored prices, on two wants: *Bad Lieutenant* (2009) 28, 101 Films'
       "(1992)" 4K, 4 of which had pushed; *Dead Man's Shoes* (1940) 54, Second Sight 35 and Zavvi
       19. Nothing is deleted. Counted read-only by running the rule over the live rows.
     - **Any want can ask "which film?" (amends #351).** A want whose shops name another film's
       year is proposed to the admin in Administration with the question it would ask, its film
       and each other year as choices; asking writes the question with its own words
       (`assigned_reviews.wording`, migration 081) and puts it on the viewer's Needs you. The
       *Dead Man's Shoes* question keeps the words it was asked with. An answer still records
       judgement only. The daily check raises such a want (`wanted:another-film:`) until asked.
     - **Choices made on the owner's behalf, open to overrule:**
       - **A want that has asked which film needs a year** (`another_film = 'shared_title'`). The
         spec's year rule alone reaches none of *Dead Man's Shoes*' 54 prices: its shops' listings
         name no year. The owner saw this at the stop and said yes to all 82.
       - **Only a bracketed year counts,** as the deals scan reads one: a bare number is often the
         title ("Blade Runner 2049", "1917"). A listing naming two years is the film's if either
         meets it. The helper moved from the deals scan to the shop extractor, shared by both.
       - **The pass runs in the nightly job, not the migration,** so the hiding and tonight's reading
         are one rule in one place; the migration hides nothing.
       - **Another film's listing is still written,** marked, so the want's evidence and the
         daily check can name what the shop has.
       - **The question is asked of the viewer** (the profile the three AD1 questions go to), by the
         admin's click; nothing assigns itself.
     - **Test expectations changed:** the API route list gains
       `/api/v1/needs-you/reviews/want-proposals`, and `packages/shared/openapi.json` is regenerated
       for it and the widened answer; both because any want can now ask which film.
     - **Unverified:** the 03:00 pass on live rows, the 08:00 check's row for *Bad Lieutenant*, and
       the admin's question on a real phone.

390. **AG11: a want's question clears once the want is the film its answer names (19 Nov).** Group AG's
     seventh batch, opening sitting 5 at the owner's word on 19 Nov ("Go, with the fix"), after seeing
     the plan; not from the wave 2 review. PR 169, `25c1870`. Amends #351.
     - **What was wrong:** a want question could never resolve. #351's contract set `resolved = False`
       for it ("a changed wanted identity is not proof its price history was repaired"), and nothing in
       the app applies or closes a review. *Dead Man's Shoes*, answered 1940 on 15 Nov while its want
       already named the 1940 film, sat on the admin's Needs you for good as "Apply …'s answer ·
       awaiting correction", and every AG5 "which film?" question would have done the same.
     - **The rule:** a want question reads `resolved` when its recorded answer is the year of the
       want's film now (an answer is always a year or "unsure", by the table's check). It leaves Needs
       you, whose endpoint already drops `resolved`, and is nobody's move on the web. An answer naming
       another film stays `answered`; a changed record that does not name the answer's film stays
       `changed`; "unsure" or no answer never resolves. The status is worked out as it is read: no
       stored flag, no migration, no live write.
     - **Why this is safe now, where #351 held it was not:** since AG5 (#389) the nightly shop job's
       `rejudge_stored` judges every stored listing by the want's film as it is now, at the start of
       each run. Whatever the want's price history held before is judged afresh, so nothing is left
       to repair by hand once the want is the film the answer names, whether it was corrected to it or
       already was.
     - **An answer still records judgement only** (#351, #389): it moves no want, changes no film and
       rewrites no price. A want whose answer names another film stays the admin's until the want is
       that film; the app has no control yet to change a want's film without moving the owned copies
       of the film it is on, which waits for the owner's word.
     - **The question row is kept,** never deleted or soft-deleted: it is what makes a want's title
       two films' for the shared-title hiding (`wants_asked()`) and what keeps the daily check's
       another-film row clear. A test proves a resolved question still hides a listing naming no year.
     - **Choices made on the owner's behalf, open to overrule:**
       - **A resolved want question reads "Resolved — the want is the film the answer names",** not
         "Resolved through the catalogue", which stays for the Titanic and Shetland questions it is
         true of. *Dead Man's Shoes* needed no correction.
       - **The answer endpoint is unchanged.** A resolved question offers no form, as any resolved
         review does, so the viewer cannot change the answer in the app; a different answer sent to
         the API would make it `answered` again, by the same rule.
       - **Needs you rows drop a resolved review on the web too,** should one ever arrive.
     - **No test expectation changed.** Five API tests (four fail on the old rule) and four web tests
       are new.
     - **Proved from live data after deploy, read-only:** on 19 Nov at 20:50 UTC the one want question
       live, *Dead Man's Shoes*, has answer 1940 and its want's film 1940, so it reads `resolved`; its
       row is kept (`deleted_at` null). Its 56 no-year listings stay hidden as another film's
       (`shared_title`), as before deploy. Nothing was written. *Bad Lieutenant* is not yet asked.

391. **AG8: the assistant, kept (19 Nov, AI51-01, AI51-03, AI51-04, UX54-06).** Group AG's eighth
     batch, sitting 5 (#383). PR 171, `6b0320b`.
     - **A refusal says so (AI51-01).** A model that declines answers 200 with `stop_reason:
       "refusal"`, before any output, mid-answer, or after only an empty thinking block. The chat
       loop now discards what streamed, stores the existing "declined" sentence as the turn (one
       text block), and sends the browser a new terminal frame, `declined`, which shows the
       sentence in place of any half answer. Before, the stored turn was empty or cut off, and an
       empty assistant turn makes every later message in that chat fail.
     - **The daily check counts refusals** by the call's own usage row (`stop_reason` "refusal").
       That row keeps its cost and counts against the allowance: the call was paid for. **The
       five-round give-up leaves a failure row** (`stop_reason` "gave_up", no cost), named
       "(gave up)".
     - **The write tools' arguments are checked against their types (AI51-03).** `strict` was
       already on every tool (since Batch 31); the review's crafted inputs showed the app itself
       trusted them. `checked_arguments` refuses a wrong type as text the model reads, and keeps
       each value in the one form the write stores and the card prints: a rating a number, a price
       text with pence, a date YYYY-MM-DD. Arguments the schema does not name are dropped.
     - **Eight load-bearing prompt lines are asserted (AI51-04)**, a structural guard, not an eval:
       use the tools, never invent a film, shelf, price or watch date, say what is needed rather
       than guess, say how many were left out, never present part of a list as the whole, the card
       is the confirmation, do not confirm in words first, ask which film when a title is shared.
     - **The header icon has a label (UX54-06):** "Ask" beside it on the phone's bar, "Assistant"
       on the desktop's at every width; the accessible name stays "Ask the assistant".
     - **Choices made on the owner's behalf, open to overrule:**
       - **The declined sentence is stored as the assistant's turn,** not the turn dropped: a
         dropped turn would leave two user messages in a row.
       - **A refusal is not an error on the web:** the message box clears and the chat goes on.
       - **A price of "£20" is read as 20.00**; a price with more than two decimals, a number where
         text is due, a bool rating and a format outside the four are refused.
       - **The give-up row costs nothing and does not count against the allowance**, like any
         failure row; each round's call already has its own row.
     - **No test expectation changed.** The model stays `claude-sonnet-5` (AI51-05). The paid
       canary was not run: not a criterion, and it waits for a working Railway token.
     - **Unverified:** a real refusal from the live model (none can be asked for), and the label on
       a real phone.

392. **AG9: security and records (20 Nov, DS50-02, DS50-03, DS50-04).** Group AG's ninth batch,
     sitting 5 (#383). PR 172, `cbc43a4`.
     - **A guess of the current PIN is a login attempt (DS50-02).** `POST /auth/pin` took unlimited
       guesses, so a stolen access token (24 hours, in the browser) could find the PIN, set a new one
       and sign the owner out for good, unseen by the daily check. When a PIN exists the route now
       carries the login's durable limit (5 per 15 minutes, keyed on the profile and address),
       refuses with 423 while the profile is locked, and charges a wrong current PIN to the same
       count as a wrong login PIN, so the fifth wrong guess across both locks the profile for the
       usual stepped window and the daily check names it. A first PIN is unchanged.
     - **The drill proves the copy opens (DS50-04).** The encryption command lives in
       `.github/backup-age.sh`; the Backup workflow encrypts with it, and its monthly drill runs a
       round trip with a throwaway key pair on the real copy (encrypt, decrypt, compare file by file,
       and check age accepts the real recipient). CI's pytest job installs age and runs the round trip
       on a test copy taken through the backup role. The real private key never reaches a runner, and
       its second copy is still the owner's (`OWNER-ACTIONS.md`). Neither workflow was run by hand.
     - **The records that said the repo is private are corrected (DS50-03, #382)**: three passages in
       `OWNER-ACTIONS.md`, one in `STATUS.md`, one in the ledger and two in wave 1's scope note, each
       saying it was private then and public since 10 Nov.
     - **Wave 1's scorecard left the tree** (`docs/reviews/BATCH_48_SCORECARD.md`) by an ordinary
       commit, no history rewrite (#383); the scope note and the R6 report that named it are reworded.
     - **Choices made on the owner's behalf, open to overrule:**
       - **The PIN route's limit has its own bucket** (`pin:<profile>:<address>`), the login's limit
         and window, so guessing on one route does not spend the other's allowance; the lockout
         count is shared.
       - **A locked profile cannot change its PIN even with the right one**, as it cannot log in;
         the lock runs out or an admin clears it (`set_pin` script), as before.
       - **The drill's round trip runs on the real copy only on the monthly drill**, not weekly, as
         the restore does.
     - **Test expectations changed:** `packages/shared/openapi.json` is regenerated for the PIN
       route's new description; nothing else.
     - **Unverified:** the first monthly drill with the round trip (1 Dec, 04:30 UTC) and a lockout on
       a real phone.

393. **AG10: polish (20 Nov, UX54-04, UX54-05).** Group AG's tenth batch, sitting 5 (#383). PR
     174, `d33f70f`.
     - **The entry chunk is capped at about its size, nothing moved out of it: the owner's word, 20
       Nov, "Just cap it".** The ledger's "split by route (charts, the assistant, the scanner)" was
       already true: every page, the assistant, the charts and the scanner's decoder (the second
       large chunk, 416 kB) load as their own chunks, so a first open fetches one large script, the
       entry (757 kB, 231 kB gzipped: React, the router, zod, Sentry and the shell). Shrinking it
       meant a choice the ledger did not make; the owner was offered loading Sentry's session
       replay after first paint (about −17%) or a cap at today's size, and chose the cap. The build
       now fails when the entry chunk passes 780,000 bytes or 240,000 gzipped (`ENTRY_BUDGET`,
       `apps/web/src/lib/entry-budget.ts`, checked by a Vite plugin), and says to load new code with
       the page that needs it or raise the budget as a decision.
     - **Settings' switches, Needs you's "Loans" and "Cinema trips" links and its "Inspect the film
       and copies" links are 44 px tall (UX54-04).** The switch's button is now 44 px, its 24 px track
       drawn inside, in place of the invisible `touch-hit` hit area, which a measure of the control
       did not see; the utility, used nowhere else, is gone.
     - **First open is measured on a throttled phone profile in the end-to-end suite (UX54-05):**
       Lighthouse's mobile profile (150 ms, 1.6 Mbit/s down, CPU four times slower), Chromium only,
       since only Chromium can be throttled from Playwright. Home drew in 4.9–6.4 s on the owner's
       Mac and 3.3 s in CI, with the bundle served uncompressed, so production is faster. Every browser holds the
       entry script inside its budget and no other first-open script over 100 kB.
     - **Choices made on the owner's behalf, open to overrule:**
       - **The budget leaves 3–4% room** over the size measured at `32cc3ce` (756,905 bytes, 230,768
         gzipped at level 9).
       - **The first-open ceiling is 15 s**, for a gross regression (a waterfall of chunks, a
         blocking request); the entry's growth is the budget's to catch, not the timer's.
       - **The switch's 44 px is the button's own box**, not a larger hit area around a smaller one.
     - **No test expectation changed.** One web test found the knob as the button's first child; it
       now finds it inside the track, with the same assertions and a new one that the track anchors it.
     - **Unverified:** the targets on a real phone.

394. **AA10c: the stand-in settled from recorded sales — the lower quartile stays (22 Nov; amends
     #290's date).** Group AA's sixth sitting, its one batch. Report:
     `docs/reviews/aa10c-stand-in-2026-11-22.md`.
     - **Started 22 Nov, not 25 Nov, at the owner's go ("Yes, start AA10c").** #290 set "from 25
       Nov" so AA10a would have about four weeks of sales; recording began 22 Oct, so four weeks
       were complete on 19 Nov. The owner accepted the smaller last week (251 sales for the week of
       16 Nov, still filling, against 416–517 in the full weeks). This amends #290's date only.
     - **How the two figures were judged: the owner's word, 22 Nov, "Keep lower quartile", given
       on three recommendations together.** A disc's error is (figure − sales median) / sales
       median, the sales median taken as the valuation takes it (one sold listing once, postage
       in, 90 days, #291). The closer figure has the smaller **median absolute error** across the
       discs, the typical miss on one disc. Only discs with **3 or more sales** count, the
       valuation's own bar. **"Today's used median" is the stored one**, used asks with postage
       left out, #289's "today" rule. A tie keeps the lower quartile. Rejected: judging on the
       bias (median signed error), which would have picked the median (+2.0% against +4.8%) while
       its typical miss is wider and Home's total would read about 9% over what the discs sold for.
     - **The result, read-only on live data:** 187 of 913 discs with sales compared (786 of 1,824
       sales). Lower quartile: typical miss 15.9%, bias +4.8%, middle half −10.0% to +18.7%,
       summed 1.014 of sales. Used median: 16.9%, +2.0%, −14.6% to +20.4%, 1.093. Nearer on 92
       discs against 83. The lower quartile is also closer at minimums of 1, 2 and 5 sales.
       Left out: 172 with no stored value (eBay-tracked films not owned), 92 valued from New, 38
       not priced, 424 with fewer than 3 sales.
     - **So no stored value changes and no re-price runs.** Home stays £14,782.41 (1,473 discs,
       1,312 priced, 194 sales-backed, 22 Nov). #290's expected cost, values "up to about 9% low",
       did not happen: the stand-in reads about 5% high per disc and 1.4% high in total. Sales are
       last advertised prices (#291), so real sales are likely a little lower still.
     - **The deals check (MK53-04, #383):** 6 of the 14 checkable live eBay deals (of 32) cost at
       or above their disc's sales median; across every eBay deal since 23 Oct, 77 of 213 (36%),
       and 19 of 80 (24%) with 2 or more sales, against 16 Nov's 35% and 21%. Unchanged, so AG6's
       fix is still needed; its precondition "after AA10c's read-back" is met.
     - **What shipped:** `services/stand_in_check.py`, the comparison and the two selects it reads
       (each disc's sales beside its stored figures; live eBay deals by the feed's own `live_deal`);
       `src.scripts.stand_in_check`, which sends those same selects to the live database through the
       read-only role and prints the report. It writes nothing. A test runs both selects through
       the session and as the literal SQL the script sends, and requires the same rows.

395. **The backup's heartbeat asks for read-write; the backup role stays read-only by default
     (22 Nov, PR 176, `3609593`).** The first weekly run since AG2 (run 45018902339, 22 Nov, 11:45
     UTC) made its copy, then failed its last step, "Record the run for the daily check": `cannot
     execute INSERT in a read-only transaction`, in `record_backup_heartbeat`. Production's
     `mcu_backup` is read-only by default (`default_transaction_read_only = on` in `pg_roles`), and
     a `SECURITY DEFINER` function does not lift a read-only transaction. No `backup` beat had ever
     been recorded, so from 25 Nov 08:00 the daily check would have called the weekly backup never
     run.
     - **What changed:** the beat's connection asks for read-write itself (`set_session(readonly=
       False)`, which psycopg2 issues as `BEGIN READ WRITE`). The dump's read-only snapshot is as
       it was.
     - **Why that is safe:** read-write is not a write grant. The role holds no INSERT, UPDATE,
       DELETE or TRUNCATE on any of production's 77 tables (`has_table_privilege`, 22 Nov) and may
       call one function, migration 079's, which writes only the `backup` row.
     - **Rejected:** removing the role's read-only default on Neon. That is a credential change,
       and it loosens a safeguard for no gain; a refused write is not fixed by loosening the role.
     - **Why CI missed it:** the test fixture made `mcu_backup` without that default, and the daily
       check's test called the function as the suite's own read-write user. The fixture now copies
       production's setting, and a test runs the beat through the role: it failed on the old code
       with production's error and passes now, and it proves the role still cannot insert into a
       table in a read-write transaction.
     - **Proved in production:** a backup run by hand at the owner's word ("Yes, run it"), run
       45033426383 at 14:33 UTC on `3609593`, with the drill: it copied revision 081 (70 tables,
       166,023 rows, credentials withheld), restored and checked it, passed "Round trip with a
       throwaway key: 71 files encrypted, decrypted and identical", and recorded the heartbeat at
       14:34 UTC (`ok`, 0 failures). Eight copies are kept; the oldest is now 25 Oct's.

396. **Mark's answers of 24 Nov, and the owner's four decisions (24 Nov).** Craig asked Mark seven
     catalogue questions and the push plan by message, and Mark answered all of them. Craig then
     said "Yes, from 25 Nov" to AG6 and "yes to all 3" to the three decisions below.
     - **Mark's answers.** The *Titanic* Blu-ray (front 6th shelf) is the 1953 film; the 1997 is
       the 4K. *Bad Lieutenant*: the 4K want and the shelf Blu-ray (front 3rd) are both the 2009
       film. *King Kong* on 4K: one 1976 and one 2005, so one of the two live 2005 copies is a
       duplicate. *Hitchcock* (2012): one Blu-ray, not two. *Contagion*: no Blu-ray. *King Arthur:
       Legend of the Sword*: a 4K disc only. *Silent Running*: two boxes, the Blu-ray a steelbook.
       Pushes: "happy with both", so #383's plan stands for him.
     - **Read back, read-only, 24 Nov.** Mark had kept the *Titanic* doubt as 1953 on its film page
       on 15 Nov (20:58 UTC), which resolved his assigned question, so it was not on his Home.
       *Bad Lieutenant*'s want question was never assigned. *Contagion*'s Blu-ray has been in Trash
       since 5 Nov. *Shetland - Series 5*'s question, answered "keep separate" on 15 Nov, reads
       "You answered · waiting for the admin" to him and "Apply Mark's answer" to Craig, and cannot
       close: `context()` resolves it only when the copy's film holds the Shetland series (TMDB
       46923), and the answer asks for no change. **Every want on the Wanted list is agent test
       data under Craig's profile:** 8 added between 21:39 and 21:54 UTC on 9 Sep for #111's
       acceptance run, chosen from what the shops sell (3 more were removed the same day), and
       *Bad Lieutenant* and *Dog Soldiers* in 4K on 30 Sep for Batch 21 (#227). Nobody chose them
       as a wish. Mark cannot add one: `POST`, `PUT` and `DELETE /api/v1/wanted` and the
       assistant's `add_to_wanted` are admin-only (Batch 18), though the outside-film page shows
       him a Want button that fails.
     - **AG6: go, from 25 Nov.** Both its gates are met: AA10c's read-back (22 Nov) and the viewer
       asked (today). A one-off scheduled task on Craig's Mac (`mcu-ag6-start-2026-11-25`) starts
       it at 08:37 GMT on 25 Nov, and stops before building if the checkout is not clean on an
       up-to-date `main` or another batch is in flight. Its "dark shop" (MK53-02's search half) is
       Zavvi, whose own site had no working search address on 18 Nov; the batch re-checks it
       before repairing anything.
     - **The test wants go,** removed by Craig on the Wanted page, keeping any either person
       wants, before AG6 deploys: AG6 sends Wanted finds at once, so a test want left in place
       would push at once. Removing *Bad Lieutenant* also clears its daily-check row, so its
       question is not assigned. Batch 21 loses the price history it was to be built on, and
       waits for real wants.
     - **Mark may add to Wanted: AH1** (Group AH in the ledger). It opens an admin-only write to
       the viewer, so it is consequential and starts at the owner's go after its brief.
     - **Shetland Series 5 joins the Shetland series if Mark agrees:** Identify films →
       *Shetland - Series 5* → the Shetland series → confirm the merge. The two boxes stay separate
       copies on one entry, as the three Y5 TV copies were filed on 17 Oct; the question then
       resolves itself, and the merge can be undone. If he wants it kept separate, AH2 lets an
       answer that asks for no change close its question.
     - **No agent makes the copy fixes.** They are Mark's, who edits, adds and deletes copies
       (Y1), or Craig's: delete one *King Kong* (2005) 4K and one *Hitchcock* Blu-ray, untick
       *King Arthur*'s Blu-ray, and split *Silent Running* into a 4K copy and a Blu-ray steelbook
       copy. No production data was written for this decision.

397. **AH1: Mark adds to Wanted (24 Nov, the owner's go: "Yes, build it").** Anyone signed in adds a
     want (`POST /api/v1/wanted` takes `CurrentUser`); a viewer edits and removes only the wants he
     added, the admin any, and a refusal names whose want it is. A want with no adder is the
     admin's. The response carries `addedById` and `addedByName`; the Wanted page says who added
     each want and offers its controls by that. The assistant's `add_to_wanted` left `ADMIN_ONLY`,
     which is now empty but kept, with its filter and execution-time check. Restoring from Trash
     stays the admin's. No migration, no live write. The owned film's page has no Want control
     (it never had one), so the ledger's "a film's page" is met by the outside-film page, whose
     button Mark saw and which failed until now.
     - **Test expectations changed with the owner's decision, each named:** the API's
       `test_a_viewer_can_read_the_wanted_list_but_not_change_it` (a viewer's add was 403) is
       replaced by five tests of the new rule; in `test_ai_chat.py`,
       `test_a_viewer_does_not_get_the_admin_only_ones` proves the filter on a stand-in tool,
       `test_a_viewers_turn_is_offered_fewer_tools` became one offering `add_to_wanted`,
       `test_the_two_lists_actually_differ` became one that the lists are equal and still differ
       by whatever `ADMIN_ONLY` holds, and `test_a_viewer_cannot_reach_an_admin_only_tool` keeps
       the boundary with `add_to_wanted` patched back in; the web assistant page's viewer line;
       the end-to-end AE3 case, where Mark's row now has Add to Wanted; and the end-to-end AA9
       case, where Mark now reads "You can also add to the shared wanted list" (missed at
       first, and caught by the PR's end-to-end job in all three browsers).
     - **The guard:** `test_admin_routes.py` pins the 63 method and path pairs that take
       `AdminUser` and sends a viewer to each, with no database; opening one route by hand failed
       both halves of it before it was restored.

398. **Either person changes and removes any want (24 Nov, the owner's word: "Mark should also be
     able to change or remove mine"); amends #397.** AH1's rule that a viewer changes only his own
     wants is gone: `PUT` and `DELETE /api/v1/wanted/{id}` take any signed-in person, whoever added
     the want, and the Wanted page gives both people every want's controls. Who added a want stays
     on its card, every change is audited to whoever made it, and a removed want goes to the
     Trash, whose restore stays the admin's.
     - **Rejected:** keeping AH1's ownership rule (the owner overruled it), and letting Mark
       restore from the Trash (not asked for; the Trash stays the admin's).
     - **What could go wrong:** a want removed by mistake, which the Trash restores; the audit
       names who removed it.
     - **Test expectations changed with the owner's word, each named:** the API's
       `test_a_viewer_cannot_change_or_remove_the_admins_want_and_is_told_whose_it_is` and
       `test_a_want_with_no_adder_is_the_admins_alone` became
       `test_a_viewer_changes_and_removes_the_admins_want_and_it_is_audited_to_him` and
       `test_a_want_with_no_adder_is_listed_as_nobodys_and_either_person_removes_it`; the web's
       "his own want and none on the admin's" became "every want, the admin's included"; and the
       end-to-end AH1 case now has Mark remove Craig's want, and reads the audit naming him. The
       admin-route guard is unchanged: the three wanted routes were already open.

399. **AG6: deals — the right disc, a fair figure, sensible pushes (25 Nov; MK53-01, -02's
     search half, -04, -05, -06; amends #129).** Group AG's eleventh batch, sitting 4, at the
     owner's go of 24 Nov (#396), with the push plan both people agreed (#383).
     - **The wrong disc is refused.** "Mastered in 4K" (Sony's Blu-ray line) joins the not-4K
       rule; "cut only" joins the incomplete rule ("The Exorcist 4K Extended Director's Cut
       ONLY"). **A listing naming someone the app holds as cast on another film, who is not in
       the filed film's own credits, is another film's** (`matching.other_cast_named`, read by
       the deal scan's catalogue). The review proposed the cast of *same-title* films; the app
       holds none of the five (read-only, 25 Nov), so any film's cast stands in. **Writers are
       left out of the index**: on the 290 listings pushed from 26 Sep to 25 Nov, cast plus
       writers refused *It* (2017) and *Misery* for naming Stephen King, the novelist; cast
       without writers refused 5, all genuinely another film (*The Invisible Man*, *Road House*,
       *The Letter*, *Deception*, and *The Time of Their Lives*, the 2017 film, which the review
       had not counted) and none wrongly. **Missed:** Don Bluth's *Anastasia*, named only by its
       directors, whom the app holds as writers or not at all; its push still names the
       listing's own title (X1). The titles join `test_ebay_wrong_products.py`.
     - **A percentage only on 5 or more asks or 3 or more sales (amends #129).** Below that the
       push says "under the few asks seen, £X" and the Deals card "Under the few asks seen";
       the deal itself still counts. **Read literally, a figure scaled from 5 or more New asks
       is backed**: MK53-04 found those the least reliable (19 of 43 checkable sat at or above
       recorded sales), so whether to exclude them is the owner's call, not taken here.
     - **Pushes per #383.** At once: Wanted-list finds, and finds 40% or more under a backed
       figure, still at most 5 a person a day. Every other find waits for **one summary a day,
       sent by the first pass at or after 18:00 in the person's own time**, naming up to 5 of
       the day's finds not already pushed, best backed percentage first, each re-checked first
       (one that sold leaves the Deals page), in the films' words, never a listing's. The pass
       runs at twenty past every second UTC hour, so the summary comes at 18:20 in winter and
       **19:20 in British Summer Time** (from 28 Mar 2027); an 18:00 arrival all year needs a
       pass at 17:05 UTC, a Railway change and so the owner's. **Wanted-only per person**
       (`notification_preferences.deals_wanted_only`, migration 082; Settings → Wanted list
       only): no upgrades and no summary. **Quiet hours 22:00–07:00 are the default for a new
       person** (the column defaults). **Both people's rows hold none, and setting them is a
       live write: it waits for the owner's word** with the push-row step below. Until then
       their pushes are not held at night.
     - **The dark shop is not repaired: there is nothing to point it at.** Re-checked 25 Nov,
       11:45 UTC: `www.zavvi.com` has no address on Cloudflare's or Google's resolvers
       (NOERROR, no A record), and `zavvi.com` only redirects to it, so every search address
       fails before a page is fetched. Zavvi has been switched off since 20 Nov by its own
       failure limit; the owner's re-check from mid-December stands (`OWNER-ACTIONS.md`). No
       address was guessed.
     - **Ended finds' pushes lose the listing's words (MK53-06).** When the pass clears an
       expired find (#254), each push about it is rewritten as "Heat (1995) on 4K, on eBay",
       with its price and film, and one still held by quiet hours is not sent
       (`deal_ended`). Only finds ending from now on are reached, so **the 544 push rows of
       finds that ended before AG6 (of 580, read-only 25 Nov) wait for the owner's word**:
       `src.scripts.deal_pushes_owner_step` (a dry run first; `--apply --expect-pushes N
       --expect-people M`) rewrites them and gives both people 22:00–07:00, in one
       transaction. Target pushes (`ebay-target:`) also name a listing; there are none.
     - **Test expectations changed with the owner's decision, each named:**
       `test_preferences_default_to_everything_on` now expects 22:00–07:00 and
       `dealsWantedOnly` false; `test_notification_policy.py`'s `_DEFAULTS` mirrors the new
       column defaults, and its rows start from cleared quiet hours, so no other case there
       changes; `test_a_run_end_to_end_alerts_and_pushes` runs at 03:00 UTC, so its person
       clears quiet hours, and a new case proves the default holds that alert to 07:00; the
       shared deal-schema fixture carries `discountBacked`. **The end-to-end seed gives both
       people cleared quiet hours**, since the suite runs at whatever hour CI starts and a held
       push would fail a case by the clock. A preference written with `None` on insert takes
       the column's new Python default; a clear is an update, as Settings does.

400. **Two stuck questions closed by hand, and two batches for after AG6 (25 Nov, the owner's
     word: "1) close it 2) go with Marks answer 3) yes", and the identify search fix).**
     - **Closed at 12:07 UTC by one guarded transaction:** exact ids, kinds, answers and revision
       2, one row each or roll back, each with an `admin_actions` row attributed to Craig. *Dead
       Man's Shoes*: its want was removed with the agents' test wants on 24 Nov, so nothing was
       left to ask. *Shetland - Series 5*: the owner chose Mark's "keep separate" over filing
       Series 5 under the Shetland series, so it stays its own title. Read back through the app's
       own Needs you read for both people, in a READ ONLY transaction: nothing on either.
     - **Why a database change:** nothing in the app closes a question. It reused `deleted_at`,
       which AH2 replaces with a closed state of its own, and moves these two rows to.
     - **Also settled on 25 Nov:** *Quatermass and the Pit* (1967), kept by the owner at 11:59 UTC
       after the nightly specs batch matched its new Vintage Classics Blu-ray to the 1958 BBC
       serial's disc page. The 25 Nov 08:00 check had already cleared the two duplicate copies
       and *Bad Lieutenant*.
     - **Two batches at the owner's yes:** AH2 (the admin closes a question; a migration, so it
       starts after its brief and the owner's go) and AH3 (the identify search shows the film a
       copy is already on). While AG6 holds the main checkout they are built in a separate
       worktree, and they merge only after AG6 has, so its unattended close-out is undisturbed.
     - **The number:** the two audit rows of 12:07 UTC on 25 Nov cite #399, the number free when
       they were written. AG6 took #399 first (merged 26 Nov), so this entry is #400.

401. **AH2: the admin closes a question, which is not deleting it (26 Nov, the owner's go:
     "After AG6 is built", after its brief).**
     - **The closed state:** migration 083 adds `assigned_reviews.closed_at_utc` and `closed_by`
       (a profile, set null if it is removed), both null. Grants are untouched: table-level
       SELECT covers new columns.
     - **What the admin may close:** an answered or changed question. Never an open one, still
       its person's to answer, nor a resolved one, already off Needs you. Close and reopen are
       revision-guarded, audited (`{"closed": {"from", "to"}}`) and idempotent.
     - **What closing does:** the question leaves both people's Needs you (the API leaves it
       off, as a resolved one, and the web does too), stays on record as "Closed by <name> ·
       <day>", refuses an answer until it is reopened, and reopens as it read before.
     - **Closing is not deleting:** `wants_asked` and the daily check's another-film rule read
       `deleted_at` alone, so a closed want question still hides its other film's listings.
       **Rejected:** reusing `deleted_at`, as the 25 Nov closes by hand did (#400).
     - **Pinned, not changed:** the admin-route guard (65 pairs) and the route-surface list each
       gained the two routes. The end-to-end AD1 case gained a close-and-reopen step.
     - **Done 27 Nov, 17:33 GMT, at the owner's word ("Yes, move them"):** the two questions closed
       by hand on 25 Nov moved to the closed state in one guarded transaction (exact ids, kinds,
       answers, revision 2 and the 25 Nov `deleted_at`, or roll back): `deleted_at` to null,
       `closed_at_utc` to their `deleted_at`, `closed_by` to Craig, revision 3, each with an
       `admin_actions` row as Craig. Read back, READ ONLY: both read "Closed by Craig · 25 Nov",
       and neither is on either person's Needs you. The removed *Dead Man's Shoes* want counts as
       asked again (`wants_asked`), so the nightly rejudge may hide some of its 61 stored listings
       by the year rule; the want is gone, so nothing shows.

402. **A test dates what it sets up by the clock the code reads, or pins that clock (1 Dec, the
     owner's word: "Yes, fix all three", with any more found fixed in one branch, dates only).**
     - **The red:** `main`'s CI on `f2c74f6` (1 Dec, 09:10) failed AG6's owner-step test. Its live
       find was dated 25 Nov and lasts three days, and the step reads the real clock, so it had
       failed since 28 Nov, 12:00 UTC; no run had started in between. The third red of this kind
       (3 Oct, #242; 20 Nov, PR 173).
     - **Four fixed (PR 183, `fa6598f`), tests only, no expected result changed.** The owner step's
       live find is dated from the clock. The trash purge's "deleted yesterday" copy, dated 8 Sep,
       would have left the 90-day window on 7 Dec for good; it is dated yesterday. A person's page
       expects films watched in the last three days to count as this year's, so it failed on 1 and
       2 January every year; the page's day is pinned. Home's next screening (web) expects "7 Nov",
       which is written with its year from 1 Jan 2027; the reader's today is pinned.
     - **Found by running, not by reading.** #242's scan on 3 Oct read every dated test and missed
       the purge (9 Sep). This time both suites ran with every clock moved together (Python, Node,
       the database's own `now()`) against a control equal to CI's result: the API on 10 dates,
       the web in 9 runs on 8, over month and year ends, both clock changes, the leap day, 23:20
       and 00:20, and an API run across midnight. The only other flags were the harness's own: a
       date class imported inside a test, and a database role one run left on the test server for
       the next. Each fixed test still fails when the code it covers is broken on purpose.
     - **Sixteen more wait for the owner's word (PR 182, not merged).** They are API tests that
       expect a push at once, and since AG6 a new person's pushes wait out 22:00–07:00 (#383, #399),
       so **any CI run started between 22:00 and 07:00 UK time is red until PR 182 merges**. The
       app is right; the tests read the hour. Their fix gives those people quiet hours six hours
       away, a time rather than a date, so it is outside what was agreed. Nothing had shown: no run
       has started in those hours since 26 Nov.
     - **Rejected:** moving the pinned dates forward, which only moves the day (#242); pinning the
       outbox's clock for the sixteen, whose rows would then sit before or after the real clock
       according to the hour.
     - **Not covered:** the end-to-end suite was read for dates, not run on others (nothing found).
       API tests that start a process of their own kept the real clock; read, they hold no pinned
       date. The harness is on the Mac only (`scratchpad/expiring-tests/`, ignored by git).
     - **The sixteen merged 2 Dec, 00:13 GMT, at the owner's word ("yes merge", 1 Dec):** PR 182
       (`16595fe`). The whole API suite passes at 22:05, 03:00 and 06:50 in winter and at 22:10 and
       00:20 in summer time, the harness's own false alarm aside, so the API job may run at any
       hour again. **The end-to-end job had not run at night since AG6**: its seed clears both
       people's quiet hours (#399), so nothing is expected. `main`'s runs on this merge and on its
       record started after midnight, so they are the first proof; read them before the next batch.

403. **React Router 6 to 7, for an advisory with no 6.x fix (2 Dec, PR 184, `68271ab`).** Built at
     the owner's word ("Yes, upgrade it", 2 Dec), after `main` went red on the dependency audit.
     - **The advisory.** GHSA-x8j4-g9rr-8j87, high, published 1 Dec 18:28 UTC: matching a crafted
       address with many trailing slashes takes polynomial time in `matchPath` and `matchRoutes`,
       so a link could freeze the tab that opens it. Nothing on the server. Every 6.x is affected
       and none is fixed; 7.18.3 and 8.3.1 are. `pnpm audit --prod --audit-level=high` failed
       every CI run from 2 Dec 00:12 UTC.
     - **Rejected:** telling the audit to ignore it, which weakens the gate (#371); version 8, a
       second major step for nothing this app needs.
     - **What changed.** `react-router-dom` 6.30.3 became `react-router` 7.18.7. Version 7 folds
       the DOM package into `react-router`, and `react-router-dom` has no version 8, so the 130
       files that import the router name `react-router`. Sentry's router tracing uses its
       version 7 integration. The lockfile swaps three packages for three.
     - **Page changes are kept as they were on 6.** Version 7 makes each one a React transition
       unless told otherwise: the page being left stays on screen, with no sign of loading, while
       the next page's code downloads. `AppRouter` sets the documented `useTransitions={false}`,
       so the page loader shows at once. A test proves both ways, and fails when the setting is
       removed. The tests' own `MemoryRouter`s keep version 7's default.
     - **Version 7's other change touches nothing here:** the app has no relative links and no
       nested routes, so how a relative link resolves inside a `*` route does not matter.
     - **The entry chunk's budget (#393) is nearly spent.** It grew from 760,639 to 777,525 bytes
       (231,989 to 238,086 gzipped) against 780,000 / 240,000: 2,475 / 1,914 left. React
       Router's production build is the same size as the development one Vite picks, so that is
       the cost of version 7. The next change that adds about 2 kB to the entry chunk fails the
       build; raising the budget, or moving something out, is the owner's decision then.
     - **Proved.** Local gate from a clean tree: API 3,105 passed, none skipped, on the throwaway
       Postgres; web 1,054 and shared 214; web lint (0 errors, the 10 old warnings), typecheck and
       build. The built app in a browser: `/stats` redirects through `/dashboard` to sign-in, an
       unknown address shows the 404 page, its Go home button navigates in the page, the router
       reports 7.18.7, and the console stays empty. The end-to-end suite in Chromium on the Mac,
       on a fresh build of the branch: 124 of 125, the other lost to a dropped local connection
       (below) and passed when its file ran again. CI's seven jobs green on PR 184, the
       dependency audit included; end-to-end 125 in Chromium, 124 in Firefox and 123 in WebKit,
       skipping only the three on record, and the 9 jobs. Production API and web on `68271ab`,
       `db: ok`, every readiness field `configured`; the live site reports React Router 7.18.7,
       redirects `/stats` to sign-in and shows its 404 page, with no console errors.
     - **`main`'s night runs, read as #402 asked.** On 2 Dec at 00:12, 00:14 and 00:21 UTC the API
       job passed at night all three times. The end-to-end job passed in two; in the first it lost
       one Firefox case to a dropped local connection (`route.fetch: read ECONNRESET`, the
       harness's own request to the API), not the clock. The same case passed in the two later
       runs. **That is the third sighting of the fault**: #377 saw it on the Mac on 13 Nov, and
       the Mac's Chromium run above lost `ac7.spec.ts`'s setup call (Node's own `fetch`) to it.
       Each time it is the test's own request to the API that the harness starts, never the
       page's; the harness runs uvicorn with its default five-second keep-alive.

404. **The end-to-end harness's API never closes an idle connection: the random `ECONNRESET` reds
     (2 Dec, PR 185, `4055347`).** Asked for by the session that read `main`'s night runs (#403).
     - **The fault.** Now and then a request a case sent to the harness's own API, never one of
       the page's, failed with `read ECONNRESET`: the harness's sign-in on the Mac (13 Nov, #377);
       Firefox's `route.fetch` in `home-layout-ready.spec.ts` on `main` (2 Dec, run 46776813415);
       `ac7.spec.ts`'s fixture call through Node's own `fetch` on the Mac (2 Dec). #350's
       reminder fixture met it on 7 Nov and was rewritten around it.
     - **The cause, reproduced before anything changed.** uvicorn closes a connection after five
       idle seconds, its default, and the harness set none: measured 5.001–5.004 s. The
       harness's own clients keep idle connections to use again and, unlike a browser, never send
       a request again when it meets a connection the server has just closed. Playwright's
       `route.fetch` agent keeps one with no time limit (Node heeds a server's hint only under a
       limit of the agent's own, and it has none): one connection served two requests 30 s apart.
       Node's own `fetch` (undici 6.24.1 in Node 20.20.2) keeps one 4.0–4.1 s on a free event
       loop, on a clock that stands still while the loop is blocked, and a db fixture call blocks
       it for as long as its Python runs. So a request goes out on a connection uvicorn has
       already closed, or closes as it arrives, and the reset comes back. Against the harness's
       own uvicorn, a free loop, requests sent 4.900–5.100 s after the last: 5 of 606 failed, all
       between 5.004 and 5.012 s, all `read ECONNRESET`, the CI sighting. With a 1.6–1.8 s db call
       spanning the five-second mark: 60 of 60 through a keep-alive agent and 33 of 60 through
       Node's `fetch`, `fetch failed` with cause `read ECONNRESET`, the Mac sightings. Fetch's
       other 27 most likely went out on new connections: the case idled 4.0 s before the db call,
       so its own 4.0–4.1 s timer will have closed some first.
     - **The fix.** The harness starts uvicorn with `--timeout-keep-alive 86400`, a day, longer
       than any run (about 7 minutes a browser in CI, 30 on the Mac), so the API is never the
       side that closes an idle connection; a client closes only its own, and never uses again
       what it closed. The control port's Node server, which a case's `fetch` also reaches, turns
       its own five-second limit off. After it, the same reproduction: 12 of 12 idle connections
       still open at 20 s, 0 of 606 failed with the loop free and 0 of 120 with it blocked.
       Through Playwright's own agent, 24 requests at gaps of 4.970–5.016 s met no failure before
       the change either: the window is a few milliseconds wide and those requests cross a
       process boundary; the identically built agent of the free-loop run found it.
     - **Held by a case.** `specs/harness.spec.ts`, in the no-browser `jobs` project: a 6 s db
       call between two requests on kept connections, through both clients. On the old harness it
       failed with `read ECONNRESET`; on the new one it passes.
     - **Rejected:** retrying, though Playwright offers `maxRetries` for exactly this error (the
       suite runs with none, #285, and a retry would hide a real reset); `Connection: close` on
       each harness request (every call site, `route.fetch` in 9 files, and the next case would
       bring it back); a keep-alive of some seconds "above the clients'", since `route.fetch`'s
       agent has no limit to be above.
     - **Not changed:** the web origin. `vite preview` keeps Node's five seconds and Vite offers
       no setting for it. Only drift's one `page.request.get('/')` goes there from Node, so nothing
       uses a connection to it again; the README warns a case that would send two.
     - **Production could meet the same race, and shows no sign of it.** Railway's edge talks
       HTTP/1.1 to uvicorn (`upstreamProto` in its HTTP logs) and production runs uvicorn's
       five-second default (`Dockerfile`). If the edge keeps an upstream connection idle past five
       seconds and sends a request on it as uvicorn closes it, the edge meets the reset; Railway
       does not document whether it then retries, and if not the browser gets a 502, which a
       browser does not send again. Railway documents a 60 s idle limit only on the client side.
       Read-only, six deployments' HTTP logs, 25 Nov to 2 Dec: 9,785 requests, no 5xx and no
       upstream error. The usual cure is the app's keep-alive above the proxy's (75 s is common);
       not done here, since it changes production's server, so it is the owner's call
       (`OWNER-ACTIONS.md`, optional).
     - **Proved.** Local gate from a clean tree: API 3,105 passed, none skipped, on a throwaway
       Postgres; web 1,054 and shared 214; web lint (0 errors, the 10 old warnings), typecheck
       and build; the end-to-end package's typecheck. On the Mac, the `jobs` project 10 of 10,
       and `home-layout-ready.spec.ts` with `ac7.spec.ts` 9 of 9 in Chromium and in Firefox.
       CI's seven jobs green on PR 185: end-to-end 125 in Chromium, 124 in Firefox and 123 in
       WebKit, skipping only the three on record, and the 10 no-browser cases. Production API and
       web on `4055347` at 15:39 GMT, `db: ok`, every readiness field `configured`.
     - **On the Mac, the API suite needs a localhost TCP Postgres to skip nothing.**
       `test_collection_refresh.py`'s 9 cases skip on pgserver's socket address; a second
       throwaway cluster on 127.0.0.1 ran them. Initialise it with `--encoding=utf8`, as pgserver
       does: a bare `initdb` in a shell with no locale makes it SQL_ASCII, and 51 cases then fail
       on JSON's Unicode escapes, a false alarm.

405. **A write tool requires every argument, so a stated rating reaches the card (11 Dec, PR 186,
     `d5f481e`).** Found in the owner's phone checks (9 Dec), fixed at the owner's word.
     - **The fault.** "i watched heat last night, log it, 4 stars" made a `log_watch` card reading
       "Record that you watched Heat (1995) on 8 Dec 2026." with no rating, so a Yes would have
       logged the watch unrated. The model's call carried the title, year, id and date but no
       `rating`: the argument was optional, and it left it out. The owner tapped No, so nothing
       was written. One live data point; the suite stubs the model, so nothing could catch it.
     - **The fix.** `_write_tool` lists every argument of a write tool as required and lets all
       but the title be null (`anyOf` with a null type, which strict tool use accepts), so the
       model must decide each one. A null means not said, as a missing argument did:
       `checked_arguments` already skipped `None`, and a null date is today. Each nullable
       argument's description says what null means, and the rating's that "4 stars" is 4. Both
       write tools, not only `log_watch`: the same skip could drop a price or a format from a
       wanted card. Read tools keep optional arguments, since a filter left out only widens a
       search and nothing is written.
     - **Rejected.** Better wording alone: the description already said "out of 5, in half
       stars", and the model still skipped the argument it was free to skip. Reading the rating
       out of the person's words on the server: the card would show a number the model never
       chose, and a misread would reach a write.
     - **What proves it.** A test pins the write tools' shape (it fails on the old one), another
       that explicit nulls store nothing and date a watch today, and the monthly canary's card
       ask now fails unless the card carries the 4 stars. Only the real model shows the fix
       itself, so the live proof is one ask on the owner's phone (`OWNER-ACTIONS.md`).
     - **Cost.** A write call now spells out its nulls, a few output tokens. The changed tool
       definitions miss the prompt cache once.
     - **Proved.** Local gate from a clean tree: API 3,098 passed on a throwaway Postgres, the 9
       `test_collection_refresh.py` cases skipping on its socket address (CI ran all 3,107); web
       1,054 and shared 214; web lint (0 errors, the 10 old warnings), typecheck and build. The
       shape test failed on the old `tools.py`. CI's seven jobs green on PR 186: end-to-end 125 in
       Chromium, 124 in Firefox and 123 in WebKit, skipping only the three on record, and the 10
       no-browser cases. Production API and web on `d5f481e` at 09:03 GMT on 11 Dec,
       `db: ok`, every readiness field `configured`. **Live, on the owner's ask at 09:11 UTC:** "i
       watched heat last night, log it, 4 stars", the 9 Dec ask word for word, made a `log_watch`
       call carrying `rating` 4.0 and last night's date (10 Dec) for Heat (1995). Two calls to
       `claude-sonnet-5`, no error, $0.015 in all, so Anthropic accepts the new definitions, which
       every assistant message sends. The owner tapped No, so nothing was written.

406. **The 11 Dec pickups: disc specs settled by rule, the doubtful diary as one-tap questions, and
     Add a disc rebuilt (11 Dec, Group AI, the owner's "Yes, all six" at 18:44 GMT).** The owner
     asked for three pickups, investigated read-only first on a throwaway Postgres, then one plan.
     - **Disc specs (AI1, AI2).** 427 discs waited on You → Disc specs (read 11 Dec): 41 with one
       candidate marked as matching, 216 with several, 170 with none, about 12 pages each. Before
       any rule, two kinds of page drop out: one released after the copy entered the catalogue,
       and one the year check has already rejected. Six rules then settle 99: the only UK page
       in the copy's format (R1, 30), the one standard release among special editions (R2, 22),
       pages released within 31 days of each other, taking the plain one (R3, 31), pressings
       from one label within 3 years (R4, 1), the only page released before a page that failed
       the year check (R5, 1), and the one UK page under the film's UK or full title (N1, 14).
       **49 of the 99 are box-set discs, and the owner chose to settle them too: they take the
       page's specs, never its edition.** A rule pick stays `how = auto`, so the year check after
       the fetch still runs: 2 of the 14 N1 picks name the wrong film (Elizabeth (1998) its 2007
       sequel, The X-Files (1998) the 2016 series), both bounce there, and neither raises an
       Identify doubt. 157 have no UK page: each gets one more search with a better query, and
       a disc still without one is skipped as "No UK page on Blu-ray.com", except three Universal
       Noir #1 discs recorded as 4K, which get a "check the format" note instead. That is about
       160 Brave searches, over two nights at 150 a night. 171 are left for a person, listed by
       shelf, one tap each (AI2).
     - **Diary (AI3).** Of the 87 doubtful diary entries and 8 doubtful corrections left on 12 Nov
       (#369), none had been recorded since. 13 had become plain: 9 entries now match exactly one
       catalogue film by title and year, and 4 corrections now find the logged year's film in
       the catalogue. They were written at the owner's word (below). The other 82 (Craig 72,
       Mark 10) become Needs you questions assigned to their person, of two new kinds,
       `diary_entry` and `diary_correction`, **whose tap writes or moves the watch. This
       supersedes AD1's rule (#351) that an assigned answer only records, for these two kinds
       only:** the answer is the person's own diary, and a second step would only copy it.
     - **Add a disc (AI4).** The owner found it clunky on 7 Dec and asked an agent to judge it.
       At 375 × 812, once a film is picked, the form starts below the fold (the header and fixed
       bars take 262 px); it is 12 controls over 1,100 px with nothing pre-filled; and the Shelf
       box appears only after a section, moving everything below it. The approved mock-up (the
       owner's private canvas, 11 Dec) puts format, section and shelf as chips on one screen with
       "More details" folded, pre-ticks the format when the shop listings agree, stays on the
       page after Add with format and place kept, and makes "add it by its title" the last search
       result. #356 holds: Add works with no format, and the duplicate and upgrade prompts are
       unchanged.
     - **Rejected.** Searching the 157 without a cap: Brave's monthly credit is about 1,000
       searches. Recording the diary answers for an agent to write later: two steps for one
       fact. A new Add a disc form beside the old one: the copy editor shares `CopyForm`, so
       both keep one form.
     - **Written 11 Dec, at the owner's word (decision 4).** Backup run 48850675624 passed its
       drill (18:44–18:47 UTC); the re-check after it was identical (plan hashes `6d22e629`,
       `1cd0ad0a`, `f75c893b`). A first attempt at 18:49 wrote nothing: the Mac slept, so no
       connection opened. At 19:33–19:34 UTC, `import_watch_history apply` wrote Craig's 6 and
       Mark's 3 (0 films added) and `repoint_watches apply` moved 3. Salem's Lot (1979)'s
       catalogue row has no TMDB id, so that tool skips it; a one-off moved it the way the tool
       does (the film and its TMDB id only). Read back through the read-only role: 9 of 9 on the
       planned film for the right person, 4 of 4 moved.
     - **AI1 as built (11 Dec).** The rules live in the matcher (`services/specs/candidates.py`),
       so a new disc's first search gets them too. A read-only dry run of tonight's second look
       over the live queue (the read-only role, 20:00 GMT) settles **97**, 48 of them box sets:
       R1/R2 50, R3 31, R4 1, R5 1, N1 14. That is the plan's 99 less two the app rightly keeps
       for a person: the one film with no year, *Invasion of the Body Snatchers*, catalogued
       without one (a pick cannot be year-checked), and Batman (1989) on 4K, whose search also
       found *The Batman* (2022): the title rule since X10 (#280) reads the two names as one, so
       the disc has two plain UK 4K pages, where the plan read the matches stored at the first
       search, in September. Compared disc by disc with the plan's classification, every one of
       the 97 is among its 99. 13 get a sharper reason instead: 4 "check the format" (all four whose only UK pages are in
       the other format, not only the three Universal Noir discs), 9 "several UK pages under a
       longer title". About 140 wait for the harder search. **The harder search needs UK titles
       from TMDB, and `cron-specs` has no TMDB token on Railway**; adding one is a hosting
       change, so until the owner does, it runs from the Disc specs page's button, which runs on
       the API service (`OWNER-ACTIONS.md`). A disc it finds nothing for is skipped for good,
       so it never runs without them. The 11 discs whose page failed the year check with
       nothing left stay with the owner: their reason is the year, not a missing page.
     - **Found while building.** A batch started only when a disc was due a search or a chosen
       page was waiting, so a second look alone never ran. It now starts for a second look that
       would change something, or for a harder search it can make. The second look rewrites a
       reason only for the two new reasons or a box set, so the 10 Sep test's note on Fight
       Club stays. A harder search is not counted as T10's "searched again".
     - **The one test expectation the decision changes:**
       `test_a_disc_in_a_box_set_is_never_accepted_automatically` became
       `test_a_disc_in_a_box_set_takes_its_films_page`.
     - **AI2 as built (11 Dec), the choices made for the owner.** A shelf is the copy's section
       and shelf, as the collection's filters use them, in the collection's order, with unfiled
       discs last. One shelf is open at a time and loads on its own; the first opens by default.
       A page's label comes from its edition brackets (Arrow, Criterion, Indicator and the like;
       "James Bond" is a series, so it is not shown). The shelf's tap takes, for each disc, the
       one matching UK page that is not packaging (SteelBook, mediabook, lenticular and the like)
       when every other matching page is, leaving out pages released after the copy was
       catalogued; the server checks each again at the tap and leaves a disc that has changed,
       with the reason. It is recorded as the owner's choice (`how` confirmed), not the
       matcher's. "Skip this disc" became **No UK page**, with that note. Pages that are another
       film, format or country fold away under one line. **Added beyond the criteria:** the No
       UK page list with **Look again**, since nothing could put a skipped disc back; a disc put
       back is the owner's alone, so the second look and both searches leave it.
     - **What AI2 costs the entry chunk (#393):** 901 bytes raw, 158 gzipped (the files as built,
       gzip level 9: 777,525 → 778,426 and 238,124 → 238,282). It is the new answers' schemas and
       four API calls, which sit in the entry chunk like every other call; the page itself is its
       own chunk. About 1.5 kB raw is left under the budget; AI4's change was planned at about
       30 bytes.
     - **AI3 as built (12 Dec), the choices made for the owner.** A card offers up to three
       films, each with its director, then "None of these" and "Not sure yet"; its answers are
       `film1`–`film3`, `none` and `unsure`. A film or series the catalogue lacks is added from
       TMDB at the tap, as the diary backfill and the add form make one. An entry's question is
       keyed to its person and viewing, a correction's to its watch, so seeding twice asks once.
       **Each person reads only their own diary questions, the admin's inspection included, and
       none can be reassigned (422):** AE8's sharing between the shelf keepers (#355) stops at
       the diary. So a diary question is never the admin's move: a correction whose watch moved
       or was deleted another way reads as settled, as an entry recorded another way does. Seven
       of Craig's lines are TV series TMDB has no film of; each offers its series, made at the
       tap. On Needs you a diary card is one tap with no Save step; answered ones fold into
       "Diary questions done" the next time the page opens.
     - **Found while building AI3.** The four corrections' watches carry no TMDB id of their
       own (1,682 of 2,318 live watches differ from their film's, read 12 Dec), so a correction
       compares only the film its watch is on. Comparing the TMDB id too would have read all four
       as changed at once and refused their taps.
     - **AI3's seeding plan (read-only role, 12 Dec 00:20 GMT):** Craig 72 (69 entries, 3
       corrections), Mark 10 (9 entries, 1 correction), the approved counts. Not asked, 13: the 9
       entries written on 11 Dec, and the 4 corrections moved then. The review's films cover
       every entry, the seven TV lines by their series. Applying writes only those counts, after
       a backup run, at the owner's word; it sends no push.
     - **Applied 12 Dec, 10:59 GMT, at the owner's word ("Go").** Backup run 48965859614 first,
       drill passed. The fresh plan's hash (`6bf8f11f…`) differed from 00:20's (`06ff57d1…`) in one
       label: TMDB now gives a different co-director first for a film offered in one of Mark's
       corrections. The 82 questions, their people and their films were unchanged, so the session
       applied the fresh plan without asking again; a change to any of those would have stopped
       it for the owner. Read back: Craig 72, Mark 10, 82 audit rows, no push.
     - **What AI3 costs the entry chunk (#393):** 70 bytes raw, 50 gzipped (gzip level 9:
       778,426 → 778,496 and 238,282 → 238,332), the two kinds and their answers in the shared
       schema. The diary card is in the Needs you page's own chunk. About 1.5 kB raw is left.
     - **AI4 as built (12 Dec), the choices made for the owner.** The format is ticked when two
       thirds of the shop listings that name a format name the same one, each listing read by its
       first format words, so "4K Ultra HD + Blu-ray" is a 4K: a combo pack is its 4K disc. A
       wrong tick is #356's failure (Contagion's 4K saved as Blu-ray), so a split ticks nothing:
       the real *Blade Runner* listings in the test fixtures split 112 Blu-ray, 60 4K and 6 DVD. A
       barcode already on a copy ticks that copy's formats; one matched before with no copy now
       ticks nothing, because the match keeps the film, not the format. The answer carries the
       hint as `formats`, plain format codes as every other format field on the wire, also when
       no film is found. Five sections show, then "More…"; tapping the chosen one again clears
       it, so a place can be typed. The shelf row is one 44 px line that scrolls sideways, its
       chips reading "2nd" (read out as "2nd shelf"), and "Any" for no particular shelf. The
       button names the place ("Add to Front · 2nd shelf") or reads "Add this disc". After Add
       the page stays; an upgrade still opens the film's page, where the old disc is listed
       (§4.2). Offline it says "Saved X on this phone". Format and place carry over while the
       page is open, not to a later visit. "Scan its barcode", on a film the address names, opens
       the camera at once. A candidate's badge says only "In your collection" or "Matched
       before"; the listing evidence is unchanged. The bottom tab bar stays.
     - **Found in AI4's browser check** (12 Dec, 375 × 812, light and dark, a disc added by
       barcode, by search and by hand on a throwaway database). Ticking a format swapped a
       one-line hint for a two-line one and nudged the sections 16 px, so the hint keeps two
       lines' room. A long title cut "by its title" off the last search result, so it wraps to
       two lines. The candidate card ran the year into the title ("Midnight Ferry2009") for a
       screen reader; a space now parts them. In that browser pane only, the service worker's
       requests to an API on another local port failed, so the check ran without it; the
       end-to-end suite runs the same worker against an API on another origin and passes.
     - **The end-to-end expectations AI4 changes, approved with the mock-up (decision 5).** Each
       follows from the mock-up's words. `scan.spec.ts`: the tab, "Or type the digits", "Is this
       the film on the case?", "This is the disc" and `Add “Midnight Ferry”` become "Type the
       barcode digits instead", "Barcode digits", "Is this the disc?", "Yes, this is it" and
       "Add to Garage · Garage top shelf"; Blu-ray is checked ticked from the listings instead of
       clicked; the section is a chip; the film opens from the "Added" note. `ab3.spec.ts`: no
       tab, the "Search by title" box, "Add this disc", the film opened from the note.
       `ae1.spec.ts`: the section chip; "Add as a separate copy" stays on the page, so the film
       opens from the note before "2 owned copies"; the no-format case's search box and "Add
       this disc". `offline.spec.ts`: the search box, the section chip and "Add to Garage ·
       Garage replay shelf", and it now also checks "Saved … on this phone".
       `film-navigation.spec.ts`: the press on "Add a copy" is shown by "A new copy of this
       film." instead of the tab that has gone. `screens.spec.ts`'s "Add a disc" is the box
       set's own dialog, which AI4 leaves alone, so five files changed, not six. The new
       `ai4.spec.ts` checks one screen at 375 × 812 in light and dark, no jump when a section is
       chosen, and scan, add, then the next disc with its format and place; its box is a new
       fake film and barcode (*Quayside Semaphore*), so what its scan leaves cached is no other
       case's. The unit tests follow the same words; AE1's "the finder stays beneath it" now
       reads "Scan its barcode" and "Change" on the film's line, and the copy editor's Edition
       sits under "More details".
     - **What AI4 costs the entry chunk (#393):** 34 bytes raw (778,496 → 778,530), the barcode
       answer's new field in the shared schema; gzipped at level 9 it stays within a few bytes
       of 238,332, moving with the lazy chunks' hashed names. The page and the form are their
       own chunks. About 1.47 kB raw is left.

407. **The plain diary questions settled by rule, Mark's too (12 Dec, AI5, the owner's "Go for
     1–3").** With the 82 diary questions live (#406), the owner asked: "a lot of these seem quite
     obvious to solve, why can't you solve them?" They could have been. They were doubtful
     because TMDB holds several films of their name, often dozens, and the plan of 11 Dec sent
     every line the 12 Nov review doubted to its person rather than settle any by rule.
     - **Five rules, tried in order, and a guard** (`src/services/diary_rules.py`, whose notes
       give each): only match; famous one (ten times the votes of every other, 100 at least);
       found afresh (the question offered only wrong films, and a search by the whole title
       finds the one); longer title (TMDB's title runs on, the same year, 1,000 votes and ten
       times the rest); a year out (films only, when nothing of the diary's year has 20 votes).
       The guard refuses a pick of the diary's year when a film or series of its title a year
       either side has ten times its votes; the dry run needed it once, for one of Mark's lines.
       A leading article counts in a title.
     - **The dry run (12 Dec, read-only):** Craig 69 settled (50 only match, 12 famous one, 4
       found afresh, 2 longer title, 1 a year out) and Mark 10 (3, 3, 0, 3, 1). Craig's other 3
       are film-or-series lines, each asked again with the series first. Six questions had
       offered only wrong films, so could not have been answered right in one tap.
     - **Answered as a tap, audited to the owner.** The settling script answers each through the
       tap's own code and audits it to the owner, with the rule and his word. **It answers
       Mark's ten too: the one exception to AI3's rule that only a diary's person answers its
       questions, at the owner's word,** as he approved writing Mark's diary in bulk on 12 Nov
       (#369). Mark's show under his "Diary questions done".
     - **Exact counts, or nothing.** The owner's go was for the write only if the live plan
       found exactly 69 and 10; any other count, a changed question or a refused tap writes
       nothing.
     - **Applied 12 Dec, 12:30 GMT** (`579cea3`, PR 192). Backup run 48973685593 went first; its
       drill restored revision 084, 70 tables and 174,348 rows, every table matching. A fresh
       read-only plan on the merged code found the approved counts and the dry run's 82
       decisions, hash `f257840d…`. The apply wrote it in one transaction, 12:29:46 to 12:30:50:
       79 settled (only match 53, famous one 15, found afresh 4, longer title 5, a year out 2)
       and 3 asked again, no push. Read back through the read-only role as planned (`docs/status-archive.md`,
       12 Dec, 12:31).
     - **A standing rule since 13 Dec:** a plan that would put a batch of questions to Craig or
       Mark first dry-runs rules over them and asks only what no rule settles (`AGENTS.md`,
       "Questions for Craig and Mark"). Until then it lived only in one agent's private memory.

408. **The duplicate prompt asks; Add saves (13 Dec, the owner's report).** Trying AI4's Add a
     disc on his phone, the owner found it better, but scanned a 4K of a film he owns on
     Blu-ray: "once i clicked that it just added rather than letting me put in location etc".
     The prompt that says a film is already owned sits above the form, and since §3.5 each of
     its answers ("This is an upgrade", "Add as a separate copy") was also the save. So the disc
     went in with no place, and he gave it one on the copy 40 seconds later.
     - **Now the prompt only asks, and Add saves the disc with its answer.** On an upgrade it
       asks "This is an upgrade" or "A separate copy", a pressed pair. "A separate copy" stays
       pressed until the other is chosen, as Add without an answer always assumed (AE1). Any
       other duplicate has nothing to ask: the prompt says what is owned and where, and Add
       makes a separate copy. A line under it says to give the place, then Add. Only an upgrade
       still opens the film's page after Add, to list the older disc for sale (§4.2).
     - **An upgrade answer lapses with the upgrade:** if the format changes to one that is not
       an upgrade, Add sends a separate copy. A save the preflight check missed still meets the
       server's 409, which brings the same prompt, and the answer goes with the next Add. The
       answer travels with the save itself, so the film's page never reads a stale one.
     - **§4.2's tap count is three, not two:** "This is an upgrade", Add, then "List for sale".
       Its criterion is "≤ 3 taps".
     - **Rejected.** Two Add buttons at the foot, one per answer: too wide for a 375 px sticky
       bar, or two rows of it. The prompt below the form: the warning would come after the form
       was filled in.
     - **The test expectations this changes, at the owner's report.** AE1's two page tests and
       AI4's upgrade test tapped the prompt and expected a save; they now answer, then tap Add.
       The prompt's own test expected "Add as a separate copy" on every duplicate; it now
       expects the pressed pair on an upgrade and no question otherwise. Y5's check that no
       prompt shows now looks for the prompt itself, not one button's old label. The end-to-end
       AE1 case now answers, gives the place, shows nothing was saved, then taps Add. New tests
       cover a scanned disc given its shelf after answering, an upgrade answer lapsing when the
       format changes, and the 409 path. With the old behaviour put back, five of them fail.

409. **CinemaTimes pages are read by what they hold, not their class names (13 Dec, PR 194).**
     On 2 Dec CinemaTimes rebuilt its cinema pages: each day became an `sp-fx-list` with
     `data-sp-day` and each film an `article`, where the parser looked for a `date-section`
     with `data-section-date` and a `movie-card`. Every morning from 2 to 13 Dec it refused all
     five CinemaTimes cinemas (the four ODEONs and the Omniplex on Renfrew Street), and the
     daily check pushed once, at 08:04 on 2 Dec. At the cinema emptied for them as their stored
     times ran out (the ODEONs' last on 10 Dec, the Omniplex's on 7 Dec). It was the second
     change to these pages in three weeks: #381 met the first, on 12 Nov.
     - **What the parser reads now.** A showing is still a link holding its time and its
       booking page (`a[data-time][href]`), which every shape so far has kept. Its day is its
       nearest ancestor holding a date in a `data-` attribute. Its film is the nearest block
       around it, inside that day, that names a film: a link to a CinemaTimes film page or, for
       a film with no page, its one other link (two films on the Omniplex's 8 Nov page). A link
       to another cinema names no film. A poster link hidden from screen readers (`aria-hidden`)
       still links its film, but its text is no title: since 2 Dec a film with no poster shows
       its initial there.
     - **It refuses rather than guesses.** The page is refused if its showings' days are held
       in more than one attribute, two blocks hold one date, a day sits inside a day, or a page
       with no showings has more than one attribute holding dates. A film block that holds
       another's, names two films or two titles, or names none leaves its showings unread, so a
       showing is never given to a neighbouring film. **New:** a page with showings, none of
       which reads, is refused, since `store` would otherwise mark every stored showing on its
       days unconfirmed.
     - **Unchanged:** the theatre identity check, each booking link's branch, the JSON-LD time
       corroboration, and the film key (Glasgow's film page, else `showing:<id>`, as AB6 set
       it). The update line's "read", used since 2 Dec, is accepted beside "updated".
     - **Rejected.** The new class names swapped in: the next restyle breaks it again.
       CinemaTimes' paid API: a contract and a cost for a two-person app, when the page itself
       still holds everything the parser needs.
     - **Proof.** All 7 earlier recorded pages read row for row as before, against a digest
       taken with the old parser. A restyled copy of the 2 Dec page (classes, tags and the day
       attribute renamed) reads the same rows. Two 13 Dec specimens (Braehead, the Omniplex)
       join the provenance list, so its test counts 16, not 14. The e2e world's fake page has
       the 2 Dec shape. A dry run on the five live pages of 13 Dec read 1,779 showings with no
       errors. The first production read is the 08:00 run on 14 Dec (`docs/status-archive.md`, 13 Dec).
     - Numbered 409 because the Add-screen fix of the same day (PR 193) took 408.

410. **The IMAX is read through its box office, whatever its page links (14 Dec, PR 195).**
     Since early December the Glasgow Science Centre IMAX page has linked its Ticket Tailor box
     office only by Ticket Tailor's short address, `buytickets.at/gscimax/`, which redirects
     (301) to `www.tickettailor.com/events/gscimax/`. The reader followed links on the main
     address only, so it read just the films the page linked one by one: from 7 Dec, The Polar
     Express alone. Its last showing was at 15:45 on 13 Dec, so the hand-run at 19:59 read no
     IMAX showings and the IMAX's alert opened. Dune: Part Three (a preview on 15 Dec, then 20
     showings 16–22 Dec) and the Dune: Part Two reissue were never read. Nothing had failed
     before: the reader still found The Polar Express's showings.
     - **A short link is read as the address it redirects to, and never fetched.** That covers
       `buytickets.at/gscimax`, `/gscimax/` and `/gscimax/<id>`, under the same checks as Ticket
       Tailor's own address: https only, no credentials and no other port. The box office and
       each event have one address however a page spells them, so none is read twice; the 13
       Dec box office links itself both with and without the trailing slash.
     - **The box office is read on every run.** It lists every IMAX event on sale, so a change
       in how the IMAX page links cannot hide films again. A page that names no IMAX event
       still adds "Science Centre public event discovery unavailable" to the IMAX's errors.
       That no longer stops the box office's films being read.
     - **Unchanged:**
       - Event pages are parsed as before.
       - A box office is still no proof of a complete programme, so no empty date is marked
         complete.
       - The adapter label stays `ab6-3`, as #409 left it. The label also pins the saved-run
         check (`PreparedRun`), and neither that check nor the run's shape changes.
     - **Rejected.**
       - Mapping the short links alone: the next change in how the page links would hide films
         again.
       - Following the redirect: the fetcher follows none by design, and `buytickets.at` is not
         on its list.
     - **Proof.**
       - Ten new tests, six of which fail with the old reader logic put back.
       - Six specimens of 13 Dec (the IMAX page, its box office, the three Dune events and the
         finished Polar Express) join the provenance list, so its test counts 22, not 16. Each
         reads exactly as its raw page does.
       - A live dry run at 23:38 on 13 Dec read 23 showings in 6 requests, none to
         `buytickets.at`. A second, at 10:41 on 14 Dec, read the same 23 in 5, with no errors:
         the page no longer linked The Polar Express.
       - The IMAX's alert clears once its latest read finds any showing without failing, so at
         its first production read (`docs/status-archive.md`, 14 Dec).

411. **Adding people: one shared collection, a member role, and one-time setup links (14 Dec,
     Group AJ, the owner's answers).** The owner said the work in the app is done and the next
     step is more people, and asked for the plan. There was none: #335 (4 Nov) settled that new
     people come as full accounts, never guests, and left onboarding to a plan of its own; wave
     2's roadmap held that plan until AG4, which shipped 17 Nov. A read-only look at the code on
     14 Dec found:
     - **No way to add a person in the app.** Profiles come from migration 002, and a first PIN
       only from `set_pin` run against the database. That was deliberate: its docstring says
       setting a first credential should need database access, not a request.
     - **Any signed-in person may make 67 of the API's 121 write calls,** adding, editing, moving
       and binning discs and changing any want among them; 50 are the admin's and 4 need no
       sign-in. A new person made a `viewer`, as Mark is, would have had all 67.
     - **Mark's jobs hang on Mark's verified id (#306):** the shelf jobs, the disc-added push and
       the questions assigned to Mark.
     - **Some pushes go to everyone but the person who acted:** requests to borrow, the disc-added
       push, price drops, sale seasons, release reminders and overdue loans.
     - **Anyone may raise their own assistant limits,** to 200 messages and $10 a day. The agent
       had told the owner a new person could cost up to $60 a month at the default $2 a day; the
       ceiling today is $300 a month. Under Group AJ, members cannot set their own.
     - **Already fine for any number:** sign-in and its lockout, cinema trips (#335), movie
       nights, diaries, notification settings and assistant usage are per person.

     **The owner's answers (14 Dec):** (1) new people share the one collection; (2) a new
     `member` role: browse the collection, keep their own diary and ratings, **start and join**
     movie nights and cinema trips (the owner's change: start, not only join), and ask to borrow
     a disc, but not add, edit, move or bin discs, nor change wants; (3) the admin adds people in
     the app, and a one-time setup link lets each choose their own PIN. The owner also accepted
     that everyone signed in sees everyone's person page, as Craig and Mark do now.
     - **Supersedes, in part:** `set_pin`'s rule that a first credential needs the database (it
       stays as the fallback, and for the admin after a restore); #306's binding of Mark's jobs
       to Mark's id (a stored `keeps_shelves`, set for Mark once by migration, carries them);
       #335's "onboarding needs its own plan" (this is it).
     - **Choices made on the owner's behalf, open to overrule:** a member sees no money (what was
       paid, what anything is worth, price limits, deals, prices) and no eBay or exports, as the
       collection is Mark's; a member's assistant limits are the admin's to set, 50 messages and
       $2 a day by default; after an ask, a loan is the shelf keepers' (hand-over, return, put
       back); the People screen never creates, changes or pauses an admin, nor acts on the
       signed-in admin; a reset clears the PIN at once; a link lasts 48 hours, one live per
       person, with its token in the URL's fragment; Send tonight lists people with nobody
       ticked; a disc added by anyone but an admin pushes the admins.
     - **Rejected:** a collection per person (an owner on every table, job and screen, which is a
       rebuild); per-person permission switches (many combinations to test and to explain);
       shelf jobs by role (any later full-access person would get them; #306's intent stands);
       the admin typing a first PIN (the admin would know it, and it would travel in a message);
       a reusable invite link (whoever held it could make accounts); keeping the script (the
       owner wants the work done in the app).
     - **Open:** AJ4, a person's Letterboxd history imported in the app, waits for the owner's
       yes. Group AJ is in `docs/phase-batches.md`; its rows are a plan, not a go (#355, #372,
       #383). *AJ4 settled by #412, the same day.*

412. **AJ4 is in: a new person's watch history, through Letterboxd for those who use it and in
     the app for those who don't (14 Dec, Group AJ, the owner's word).** Asked whether AJ4 should
     run, the owner said: "not everyone will have letterboxd but those that do we should go with
     it". A read of the code the same day found what a person without Letterboxd has today. The
     weekly sync already skips anyone with no username; the watch log takes a past date, a rating
     and a review; the setup wizard never mentions Letterboxd. But a watch can be logged only of
     a film the catalogue already holds: an outside film's page has Add to Wanted, which members
     will not have under AJ1, and no Log a watch, and the assistant's `log_watch` refuses a film
     the catalogue lacks.
     - **Decided:** AJ4 runs after AJ3, in the same run. The setup wizard asks whether the person
       uses Letterboxd, and can be skipped: yes takes their username and offers their export; no
       says how to log in the app. Settings → Watch history offers both later.
     - **Choice made on the owner's behalf, open to overrule:** Log a watch on an outside film's
       page, and the assistant's `log_watch`, give the film its catalogue row with no copy, as
       movie nights and the sync already do (#269), so a person without Letterboxd can log
       anything they watch. It grows AJ4 from about a day to about a day and a half.
       *Overruled by #413, the same day.*
     - **Rejected:** importing other services' histories (IMDb, Trakt), as the owner named only
       Letterboxd; a Letterboxd step that cannot be skipped, as not everyone has it.
     - **Changes:** #411's open line. The first person is added once AJ4 has shipped, so their
       first sign-in meets the Letterboxd step. The go for the run is still separate.

413. **AJ4 builds nothing for people without Letterboxd (14 Dec, Group AJ, the owner's word).**
     The owner overruled #412's choice made on their behalf: "we don't even need to let people who
     don't have letterboxd log films in the app". A read-only count the same day bears it out: all
     2,397 watches in the app, Craig's 1,192 and Mark's 1,205, came from Letterboxd, and none was
     logged in the app.
     - **Decided:** AJ4 is the wizard's skippable Letterboxd step and the export import, about a
       day. An outside film's page gains no Log a watch, and the assistant's `log_watch` still
       refuses a film the catalogue lacks.
     - **Left as it is, on the owner's behalf:** a film page's Log a watch, which members keep
       under AJ1 as part of their own diary (#411). Taking it away would be new work the owner did
       not ask for.
     - **Changes:** #412's choice on logging any film. The go for the run is still separate.

414. **AJ1 as built: what a member is offered, screen by screen (14 Dec, Group AJ).** #411 set the
     rights, and AJ1 put a named gate on every write: 4 public, 50 admin, 28 full access, 39 for
     anyone signed in. The screens then follow the API, which refuses a member whatever a screen
     shows.
     - **Choices made on the owner's behalf, open to overrule:** a member's phone bar has four
       slots, with Add removed rather than replaced; Loans' button reads Ask to borrow, and a
       member's disc card offers that alone, never Lend, Borrow, Taken, Returned or Put back;
       Price alerts is full access, as eBay is, so a member is not shown it and its page sends
       them to Unauthorised; a member finds a film to borrow by search, as a barcode lookup is
       full access; a member's Settings has Notifications and Watch history, without Assistant
       (its limits are the admin's, #411) or eBay; a film's doubt panel, Correct match and
       Identify are hidden from a member, and a title set aside as not a film still says why.
     - **Kept as it was:** the `n` shortcut and the palette's Add a disc were already the admin's
       alone; Mark keeps every write he had (a test lists all 67) and his Add a disc (#155).
     - **Changes:** #306's rule that only Mark's add pushes Craig. A disc added by anyone but an
       admin now pushes every active admin, as #411 decided; the test that a second viewer's add
       tells nobody was rewritten to say so.

415. **AJ2 as built: what a member sees and is sent (15 Dec, Group AJ).** #411 said a member sees
     no money and each push goes to the people it concerns. AJ2 does it in the API, so no screen
     can leak what the API never sends.
     - **Money, in two layers:** the 11 reads that are wholly money (the collection's value,
       deals and their count, eBay, the three exports, the retailers) are full access and refuse
       a member. Money inside a page a member may read is emptied as the answer leaves the API:
       `src/member_view.py` names 9 fields (paid, listed for, worth, a want's limit, the shops'
       prices, Home's most valuable, the spending chart, how many copies are priced, the deals
       count) and a member's JSON carries them as `null`, `[]` or `0`, so every answer still
       parses. A test plants a sentinel price, value, limit, shop price and deal and walks all 63
       reads a member may call with a real member token; a read missing from its map fails it,
       and so does a money-like field name in a member's answer that is neither hidden nor
       pinned with a reason. The assistant's read tools strip the same fields for a member.
     - **Pushes:** a request to borrow → the shelf keepers (the admins and anyone with
       `keeps_shelves`), never the asker; an overdue loan → the keepers and the borrower; price
       drops, eBay finds, sale seasons and discs about to go on sale → full access; a disc added
       → the admins (AJ1). One module, `services/audiences.py`, decides each.
     - **Settings** offer only the switches a person can be sent: the API's preferences answer
       lists them (`receives`), and the page shows those. A member sees Loans, Movie night and
       Cinemas; full access adds the money switches; the admin adds discs added.
     - **Send tonight** is a list of the people it can go to, nobody ticked, and one Send for
       those ticked. The API now requires at least one name; its "everyone" default is gone.
     - **Choices made on the owner's behalf, open to overrule:** the assistant's running cost
       (`costUsd` and its caps) is the house's bill, not the collection's money, and stays in
       the API, shown only on the admin's AI settings page; Mark no longer sees the "Mark's
       additions" switch, which AJ1 made the admins' alone; the loans switch reads "Loans", and
       a member's says "A disc you borrowed is past its due date"; a night's match says "Logged
       for everyone" whatever the number, and its push "Everyone liked it", where it said "You
       both"; a film nobody in the night has logged reads "In nobody's diary", where "neither"
       assumed two; Needs you says loans are for "anyone who keeps the shelves", where it said
       "either of you".
     - **Words for more than two stay that way:** a web test and an API test read every string
       a person sees (comments and docstrings aside) and fail on a phrase that only makes sense
       with two, such as "both of you" or "the other person". The one string excused is the
       User-Agent the cinema fetcher sends, which no person reads.
     - **Kept as it was:** the admin's switch is still labelled "Mark's additions" (its approved
       wording), though a second full-access person's additions now reach the admin too.
     - **Changes:** #249's overdue reminder to everyone, now the keepers and the borrower, and the
       borrow request to everyone but the asker, now the keepers. Seven send tests named their
       recipient where they relied on "everyone"; the overdue test's Mark was given his
       `keeps_shelves` flag, as the live Mark has; AJ1's pinned member nav list gained Deals.

416. **AJ3 as built: the People screen and one-time setup links (15 Dec, Group AJ).** #411 said the
     admin adds people in the app and each chooses a PIN through a one-time setup link.
     - **People** (Admin → People, `/admin/people`, the admin's alone, like the API behind it)
       lists everyone with access (Admin, Full access, Member), state (Active, Paused, Waiting for
       setup) and last sign-in. The admin adds a person (a name; member or full access), switches
       member ↔ full access, switches keeping the shelves for full access, pauses and resumes,
       resets a PIN after a confirm, and sets a member's assistant limits within the house maximum
       (200 messages, $10 a day). Nothing there changes an admin or the admin using it: the API
       answers 403. Every change is an `admin_actions` row.
     - **A setup link** is 256 random bits, stored only as its SHA-256 digest in `setup_links`,
       usable once, for 48 hours, one live per person (a partial unique index; issuing one revokes
       the last). The admin sees it once, with Share and Copy, and the list never carries it. It
       travels as `/setup#<token>`: the fragment reaches no server, Vercel's included, and the page
       takes it out of the address bar on arrival.
     - **Using it:** the page names whose account it is, takes a PIN twice under the usual rules,
       spends the link in one `UPDATE … RETURNING` (two tries at once cannot both win), signs the
       person in and opens the wizard. A wrong, used, expired or revoked link, or a paused
       person's, gets one sentence that does not say which. Both calls carry the durable limiter
       by address, 10 a quarter-hour (`SETUP_LINK_LIMIT`).
     - **Signing out everywhere** is a `session_version` on each profile, carried in the access
       token as `sv`: a pause or a reset raises it, so every access token issued before is refused
       at its next request, and every refresh token is revoked. A token from before migration 086
       carries none and counts as 0, as every profile starts, so the deploy signed nobody out.
     - **Pause** also stops pushes: a paused person's notifications are written suppressed
       (`paused`), and no device of theirs is chosen for one already queued. **Resume** lets their
       PIN work again; nothing issued before the pause does.
     - **The link table is a credential:** in `CREDENTIAL_TABLES`, granted to neither role, and
       proved withheld on production with `has_table_privilege` after the deploy.
     - **Names stay unique however they are written:** compared through `title_key.fold`, the
       house's one sameness rule (AG7), so case, accents, punctuation, full-width letters and
       spacing cannot make a second "Alex"; a name holding an invisible character is refused.
       Sign-in still matches a name as stored, ignoring case and extra spaces.
     - **After a restore** the admin's PIN comes from `set_pin`, everyone else's from a new setup
       link (`docs/restore-runbook.md`); `set_pin` stays as the fallback.
     - **Choices made on the owner's behalf, open to overrule:** a reset is refused while a person
       is paused (resume first), and a pause revokes any live link, so a paused person never holds
       a working one; the setup limit is twice login's, as a person checks the link and then sets
       the PIN; a new person defaults to Member; someone signed in on the device where a link is
       opened signs out first, through the ordinary sign-out, which empties the offline queue
       (#44); the People entry reuses You's icon, as a new icon would not fit the entry chunk
       (318 bytes of its budget left); sign-in's answer for a person with no PIN now says "No PIN
       yet. Open the setup link you were sent to choose one.", as everyone added reaches it, not
       only the two seeded people.
     - **Changes:** the API now states that the token answer's `expiresIn` is positive and a
       member's message cap at least 0, as the web already assumed (the contract test found both
       when it began reading `lib/people-api.ts`); `test_backup`'s credential policy gained
       `setup_links`; the pinned route surface (`test_health`), the admin routes
       (`test_admin_routes`), the public writes (`test_member_rights`) and the member walk's
       count (now 45) gained AJ3's routes; `lib/api.ts` exports its parse helper for the new module.
417. **AJ4 as built: a person's Letterboxd history, from the wizard and their export (15 Dec,
     Group AJ).** #412 said a person who uses Letterboxd brings their history in through it;
     #413 that nothing is built for a person who does not.
     - **The wizard's Letterboxd step** comes after Alerts and is skippable as that one is.
       "No, skip this" moves on and stores nothing, so the person is never synced and nothing
       asks again. "Yes" takes the username, so the weekly sync keeps the diary current, and
       offers the export on the same step. Settings → Watch history offers both later. The
       welcome line no longer names Craig and Mark.
     - **The export** is Letterboxd's ZIP or the `diary.csv` inside it; the September file's
       `ViewingId` shape is read too. Only the top-level `diary.csv` is read, never `deleted/`
       or `orphaned/`. Its `Letterboxd URI` is a short link whose code is base 62 of ten times
       the viewing id, plus 1 for a diary entry. That was measured on the owner's own January
       2023 export, not published by Letterboxd: 755 of 755 entries matched to the September
       file's ids, and 768 of 769 decode to a known id. So the export and the feed
       (`letterboxd-watch-<id>`) share one key, and a second upload, or a viewing the weekly
       sync already wrote, is not written twice.
     - **The flow:** the upload is the raw request body, not multipart, so nothing spools to
       disk; a file that is not a diary is refused in words. Matching runs in the background
       through X5's planner (`plan_backfill`, #269), then AI5's rules settle what they can. The
       person sees counts only (entries, already here, to log, to ask about, no film found),
       and nothing is written until they tap. Plain lines are then written as the backfill
       script writes them, the rest become that person's diary questions (AI3) in Needs you,
       and one `admin_actions` row records the counts. The diary leaves memory when the import
       ends.
     - **Never kept (#161):** the file reaches no disk, git or log. httpx logs each request's
       whole URL at INFO, and a TMDB search's URL carries the title searched for, so
       `configure_logging` now holds `httpx` and `httpcore` at WARNING, app-wide (their
       warnings and errors still show). A failure is logged by its exception type alone, as a
       frame's locals could carry a title to Sentry.
     - **Choices made on the owner's behalf, open to overrule:** the import's job lives in the
       API process's memory, one per person, for an hour, so a restart or deploy stops one in
       flight, and uploading again finishes it without writing anything twice; one line whose
       link is not a diary entry's refuses the whole file rather than guessing; the upload is
       capped at 30 MB and the diary inside it at 10 MB and 20,000 lines; 6 uploads an hour
       per person (`DIARY_IMPORT_LIMIT`, durable); a rule's pick that is a series, or that
       matches a catalogue film with no TMDB id by title and year, is asked about, not
       written; a doubtful line with no film to offer is counted "no film found" and left
       out; a line already asked about counts as already here; cancelling answers with the
       empty state rather than 204, as the web parses every answer.
     - **Changes:** the AI3 seed script's film helpers (`FilmSource`, `offered`,
       `series_offered`, `director_of`, `release_year`) moved into the question service, which
       the settle script now uses too; the pinned route surface (`test_health`), the signed-in
       writes (`test_member_rights`, now 42) and the member walk (`test_member_view`: 64 reads,
       48 calls checked) gained AJ4's import routes; the fake TMDB gained four made-up films
       (Juniper Signal, Marigold Causeway and two Bellwether Points of 2016); the browser
       suite gained a stored-ZIP writer with no dependency; the import's router uses
       Starlette's current names for 413 and 422, which the rest of the API has yet to adopt.

418. **The delta review's four answers: the assistant checked every morning, member wording first,
     one canary run, wave 3 in January (15 Dec, the owner's word).** The 15 Dec delta review
     (`docs/reviews/2026-12-15-delta-review.md`, PR 200) asked four things, and the owner said "Yes
     to all four". (1) AK1: the 08:00 check asks Anthropic about the assistant's key and model, and
     the model question wave 2 deferred (AI51-05) is settled in the same batch. (2) AK2: the five
     lines that offer a member what a member cannot do are worded by access, before the first
     person is added. (3) The paid canary runs once, about $0.08, inside AK1. (4) Wave 3, the full
     review, in early January, after the first member's first fortnight, with a $0.50 paid cap.
     D55-03 is the owner's job (a fresh Letterboxd export, uploaded once before the first person);
     D55-04 is deferred until an import adds more than 1,000 films.

419. **AK1 as built: the assistant's key and model asked of Anthropic every morning, and the model
     stays Claude Sonnet 5 (15 Dec, Group AK).** #418 said the 08:00 check would ask Anthropic about
     the assistant, and the model question wave 2 deferred (AI51-05) would be settled in the batch.
     - **The check:** `check_assistant_key`, beside the assistant's failures check, asks the Models
       API about the configured model (`GET /v1/models/<id>`): free, no tokens, nothing sent to the
       model, and the daily check's one call to an outside service. A 401 is said as a refused key,
       a 403 as the key refused that model, a 404 as a model Anthropic no longer serves; anything
       else (a 5xx, a 429, a timeout, no connection, after the SDK's two retries) as Anthropic not
       answering, "tomorrow's check asks again", never as a dead key. Each is pushed once when it
       appears, like every other check. An assistant with no key is left to the readiness check.
     - **The model stays `claude-sonnet-5`.** It is still served, with no retirement date
       (Anthropic's model table, 3 Nov). Claude Sonnet 5.5 costs the same, but moving is a
       migration, not a setting: Sonnet 5.5 ties each thinking block to its conversation and
       checks that the system prompt, the tools and every earlier message are unchanged since the
       block was written, and this app's system prompt carries today's date. A chat continued on a
       later day might then get a 400 on every message (AI45-01's kind of break) or quietly read
       outdated reasoning; neither the recorded model nor the canary, which runs in minutes, can
       show it. The assistant answered 25 calls in its first three months. **The move's trigger
       (AI51-05):** a deprecation notice for Sonnet 5, or the owner's word. That batch moves the
       date out of the system prompt (Sonnet 5.5 takes a mid-conversation system message) or opts
       in to dropping outdated thinking, then runs the canary on Sonnet 5.5: about half a day. The
       morning check names the day Sonnet 5 is retired.
     - **Choices made on the owner's behalf, open to overrule:** 20 seconds a try, with the SDK's
       two retries; each message gives the time in UTC, like the rest of the daily check; the app's
       price table corrected for Sonnet 5.5's cache read ($0.10, half Sonnet 5's; it said $0.20);
       no refusal fallback added, as that is a beta and changes what a refusal does, not the model.
     - **Changes:** the recorded Anthropic answers `GET /v1/models/<id>`, and a scenario can make it
       fail with any status, as the end-to-end job runs the morning check. The canary now asks as
       the throwaway database's own Craig, whom the migrations seed: it had never run, and its first
       run, on 15 Dec, stopped on the name's unique index before asking anything (nothing spent).
       Its second passed all five asks on `claude-sonnet-5` for $0.0812.

420. **AK2 as built: a member's screens worded by access, and a guard on the member walk (15 Dec,
     Group AK).** #418 said the five lines the delta review saw (D55-02) would be worded by access
     before the first person is added, with a guard.
     - **The lines:** the wizard's alerts step promises a member "overdue loans, movie nights and
       cinema trips", not price drops and sale seasons; Home's watched figure is a share of the
       "titles in the collection", not "titles you own"; the assistant opens on "the collection"
       and offers no addition to the wanted list; Wanted's empty state says what the list holds
       rather than "Add a title here"; Loans' empty state names "Ask to borrow", the button a
       member has. Full access reads exactly what it read before.
     - **A sixth line, found while building:** Home's notice for a phone getting nothing said
       "cinema trips, loans and finds will not reach you"; a member is sent no finds, so theirs says
       movie nights instead. It is the alerts step's kind of promise, so it went in the same batch.
     - **The guard:** `apps/e2e/specs/ak2.spec.ts` walks Home, the assistant, Wanted, Loans and
       Settings as the seeded member at 375 × 812 and fails, naming the screen, if any of seven
       full-access phrases appears. A new full-access phrase on a screen a member sees belongs in
       its list. The wizard's alerts step stays its component test's, since the seeded member has
       finished the wizard.
     - **Choices made on the owner's behalf, open to overrule:** each member line's wording, above.
       Every changed screen loads on demand, so the entry chunk is unchanged.

421. **A new person's Letterboxd history is fetched by hand, once, as the owner's and Mark's
     were, and the owner accepts the risk (16 Dec).** Asked why he should upload his own export
     (D55-03), the owner pointed out that his and Mark's histories came from their diary pages,
     not an export, and asked to "just use the same method of scraping" for new people.
     - **What he was told first:** Letterboxd's terms (last updated December 2026) forbid any
       robot, spider, scraper or other automated tool to access or copy any part of the site,
       except as they authorise; the site refuses plain automated fetches (a 403 on 16 Dec, as
       curl's was on 14 Sep). Three choices: keep the export upload (recommended: built, and
       within the terms); fetch each new person's diary by hand, as on 15 Sep (#160); or build
       scraping into the app, refused, as working from the server means disguising it as a
       browser to get past the site's bot protection.
     - **Decided, the owner's word: "Fetch by hand".** For each new person who gives their
       Letterboxd username, one session fetches their public diary pages in the built-in
       browser, once, at least 350 ms apart, writes the September file shape to the gitignored
       `.letterboxd-export/`, and brings it in through `import_watch_history`: `plan` first,
       `apply` at the owner's word with plan's counts. `docs/letterboxd-by-hand-runbook.md` holds
       the steps. **The risk accepted, as for Blu-ray.com (#110):** most likely nothing;
       plausibly Letterboxd blocking the access; nobody signs in, so no account is at stake.
     - **Rules that stand:** #161 (the app never scrapes: this is outside the product, never on
       a schedule or from the server); only the diary of a person who gave their username; stop
       at any challenge and never attempt it (#160).
     - **Left as they are, on the owner's behalf:** the wizard and Settings still offer
       Letterboxd's own export, for anyone who would rather bring it themselves. The owner's
       upload of a current export (D55-03) is no longer needed before the first person is added,
       since that history now arrives by hand; it stays worth doing if anyone uses the upload.
     - **Changes:** #412's route for a Letterboxd user's history (their export is no longer the
       way in, only an option) and #418's D55-03 owner action.

422. **The movie night flow rebuilt in five batches, and three rules changed with it (19 Dec, the
     owner's word).** The owner found the journey "a bit clunky" and asked for it to be reviewed as
     a UX designer would, for the person who starts a night and the person invited.
     `docs/reviews/movie-night-journey-review-2026-12-19.md` ranks what was found, with a
     tap-through mock-up of each screen beside the one proposed: the steps are few and the ideas
     good; what each screen puts first, and what it leaves unsaid, is what is clunky.
     - **Decided:** "Build all five", answering a question that named the three rule changes. Group
       AL (`docs/phase-batches.md`), one batch at a time, each closing out after a green gate.
     - **Who a match needs** (#157: everyone in the night). Now everyone who is *in*: you are in
       once you start a night, open it or pick a film, and out when you say you can't make it, with
       at least two in. *Why:* one person who never opened it stopped a match two others had
       reached on four films, and nothing said so. *The cost, accepted:* two people can settle a
       film before a third looks.
     - **Picks stay hidden until a match** (#157, #186) while anyone is choosing. Once everyone who
       is in says they are done and nothing matches, the closest films show, with who picked them.
       *Why:* otherwise the night ends with nothing to go on.
     - **A film is logged the day after, not at the match** (#368). Home asks once whether it was
       watched; if nobody answers, nothing is logged. *Why:* the match wrote a viewing into each
       diary before anyone had watched anything.
     - **Placement:** the tab leads with what is coming up, open nights and trips together, then
       starting one (changes #341 and #346's order).
     - **Stands as it was:** a pick is on a suggestion (#185); sending at once, quiet hours and who can
       be sent to (#207); a list, not a swipe deck (#228); nobody ticked, members only, no reply
       without signing in (#345); the ten dealt with their reasons, the filters on the start form,
       and an untouched night closing after two days (#368).
     - **Rejected:** building only the first three (about 5½ hours, against 11): it leaves one
       silent person able to block a night. Keeping #157 and only nudging the silent one: it still
       waits on someone who may never look.

423. **AL1 as built: one picker for a trip's time, and the guest asked first (19 Dec, PR 203).**
     Proposing, suggesting another time and moving share one sheet: a day, then its evening (from
     17:00 on the cinema's own clock) or the whole day, each with its count, then the times by
     cinema. Only the times scroll; what is picked, who is asked and the one button stay in view.
     - **Measured at 390 × 844 on the real programme** (*Avengers: Doomsday*, 959 times that day):
       proposing was 21.6 screens of times with the people and Send after the last one; its
       busiest evening, 97 times at 8 cinemas, is now 1.4, and 28 Dec, the day of the first real
       trip, 1.2. The button was in sight on every screen looked at (360 × 640 to 1280 × 800, light
       and dark).
     - **The guest's page** opens with "Can you make it?": I'm going, Can't make it, Another time.
       Check tickets is a plain link under who is going until they say yes, then the main button,
       and is gone if they can't make it. An answer given reads as a sentence, with "Change my
       answer" beside it. The organiser's page leads with Check tickets, as before.
     - **Words:** "Can't make it" replaces "Not going", and the three pushes that ask for an answer
       ask "Can you make it?", as the page does.
     - **Choices made on the owner's behalf, open to overrule:** a day folds to one row a cinema
       past 20 times on show; a time being changed opens with its own cinema first, and on the
       whole day when the trip is before 17:00; the button names up to three people, then says how
       many; and people are chips wherever they are ticked, so the movie night screens changed with
       this one.
     - **Not proven:** a real iPhone. CI runs WebKit, not Safari.

424. **AL2 as built: a night opens on its films, and an idea is a pick (19 Dec, PR 205).** The
     night's page is who is in (one strip: how many each has picked, who is choosing now, and Ask
     someone), one line of what to do, then the films, with one "Add a film" at the bottom. Search
     and Feeling lucky are that one sheet. A match is the first thing on the page, whole, however the
     page was opened.
     - **Measured at 390 × 844 on the real shelf:** whole films on the first screen went from 0 (the
       first began 895 px down for whoever started the night, 806 px for whoever was asked) to 5, or
       4 with an installed iPhone's notch and home bar. Every title shows in full. The match is
       whole, 73 to 619 px, above the tab bar at 768.
     - **Your idea is your pick.** Putting a film forward writes the pick in the same transaction, so
       it can be the one that makes the match, and the push goes out as for any other. Ideas from
       before AL2 are as they were.
     - **One film is one card.** However a film is named (its page here or its TMDB id), a second
       person putting it forward picks the card already there, where it used to be refused.
     - **Choices made on the owner's behalf, open to overrule:** the newest idea is at the top, then
       the ten in the order they were dealt; a night given a film before anybody opens it is still
       dealt its ten; adding a film counts as touching a night, so it no longer closes itself after
       two days; past four people the strip scrolls sideways; while an open night has a match, the
       match is all there is on the page until "Keep picking", which leaves one line back to it; the
       "Done" button is gone, as nothing read it; the sheet deals a film as it opens and keeps its
       run when it is closed; the shared link's words no longer say "tonight", since a night can be
       planned; and "Not opened yet" stands in for "Sent" until AL3 can say what really happened.
       "Log it for everyone" stays until AL5 replaces it.
     - **A defect older than this batch, fixed here:** if the push to the others failed as a match
       was made, the person who had just made it got an error, though the match was kept.
     - **Two gaps closed on the same page:** coming back to a night could show it as it was up to
       five minutes before, and a live connection dropped by a sleeping phone never came back. A
       night is now read again whenever it is opened or comes back into view, and the connection
       reopens itself.
     - **Not proven:** a real iPhone. CI runs WebKit, not Safari.
425. **AL3 as built: the app says who has really been told (20 Dec, PR 206).** A person asked to a
     night or a cinema trip reads as told (a push service took it for at least one of their phones),
     held (with the time their quiet hours end), or not told, with why. Nothing new is stored: it is
     read from the notification already written. Whoever asked gets the link to send, one tap away.
     - **A night waits for whoever was asked.** It is the first row of their Needs you until they open
       it, whether or not a push arrived, then Home's "Movie night in progress" until it ends. One
       planned for later is an invitation until it is opened, then "Next movie night". A night is
       never in two of those at once, and an invitation is only ever the reader's own, where shelf
       jobs are shared between the keepers (AE8).
     - **Links say where they lead.** Signed out, the sign-in page reads "Sign in to join the movie
       night" or "Sign in to see the cinema trip", from the address alone: there is no new public
       endpoint, so it cannot say before sign-in that a night is over. A night that has ended answers
       its link "That movie night is over", where it used to say what it says of a link that never
       was. That was to hide which links exist; nobody guesses one of 2^128, and only somebody signed
       in can ask. The people who were on it still open it.
     - **Choices made on the owner's behalf, open to overrule:** the push says "Craig asked you to a
       movie night", naming whoever asked, not whoever started it; a paused account reads only as
       "couldn't reach", not as paused; told shows until they open the night, then their picks say
       more; the newest night in progress is the card, with how many others; a trip's summary counts
       people never told apart from people who have not replied; on a trip everyone sees the label,
       and the reason and the share button are the organiser's; "Check tickets" no longer spells out
       the cinema on the button, since a long name ran off both its ends (a defect older than this
       batch; a screen reader still hears it).
     - **Movie night code left the first download.** The page shapes and calls now load with the pages
       that use them, which took the entry chunk from 410 bytes under its budget to about 2.9 kB
       under. The budget of #393 is unchanged, and raising it is still the owner's decision.
     - **A held push really goes at 08:00 UTC.** Only two nightly jobs (03:00 and 08:00 UTC) send what
       quiet hours held, or the next thing sent to that person. The strip says "Held until 07:00",
       when it stops being held, and the sheet says the app tells them after that.
     - **Seen, not changed:** the once-a-day round-up is set for 09:00, which in winter is after the
       08:00 UTC job, so it would go out at 03:00 the next morning. Nobody uses it.
     - **Test expectations changed on purpose:** one for the push's new words, one for the link to a
       night that is over, three for Home (its two new fields, and a planned night now opened before
       it is the next one), two for a trip's summary.
     - **Not proven:** a real iPhone, and a real push arriving. CI runs WebKit, not Safari.
426. **AL4 as built: whoever is in decides, and everyone can finish (20 Dec, PR 207).** A match needs
     everyone who is in (#422): whoever started the night, opened it or picked, until they say they
     can't make it, and two at least. Somebody asked who never opens it holds nobody up, and can
     still join. "I'm done" says a person has finished. Once everyone in has, with nothing agreed,
     the films that came closest show with who picked each. Anybody in settles on a film, which
     closes picking until one of them opens it again.
     - **The night's own row is the lock.** Picks, finishing, dropping out and settling each take it
       first, so one of them at a time works out what has been agreed. Two last picks at once make
       one match and one push; tests race them, and fail with the lock off.
     - **What is stored** is when each person finished or said they can't make it, and the film
       settled on, when and by whom (migration 087, additive, with the guarded grants). Who is in,
       the films agreed on and the ones that came closest are worked out on every read.
     - **Picks stay private (#186) until everyone in is done.** Until then only a count, "done" and
       "Can't make it" are said.
     - **Choices made on the owner's behalf, open to overrule:** whoever opens it late is in, and can
       undo a match, which a line then says; whoever started it is in without opening it; "Don't wait
       for Sam" finishes for somebody who picked and wandered off; "I'm done" stands through later
       picks; "Keep picking" sets a match aside until another film is agreed on; one push while a
       match stands, none twice for the same film, and none to somebody who is not in; a push about
       tonight that quiet hours would hold past six in the morning is not sent; "Choose another film"
       tells nobody and takes back a push still waiting; a phone that gets no notifications is not
       promised one; Home says "Craig can see you can't make it", since no push says so at once.
     - **Two defects people could meet from AL2 until this batch.** Every sheet in the app took the
       focus back to itself whenever the page behind it was drawn again (since Batch 36). AL2 put a
       search box in one over a page that reads itself again, so somebody typing in "Add a film" lost
       the box, and a phone its keyboard. This batch reads the night more often, and its first CI run
       failed on it, in Firefox and WebKit. And, from AL2, a night's page could be scrolled under the
       app's frame, taking the top bar off the screen.
     - **Test expectations changed on purpose:** the two that held the old rule (a match needed
       everyone asked, and was announced once for good); the match's push words, in three files; two
       exact shapes of Home; the pinned lists of routes, for three new ones; on the web, two about
       "Log it for everyone" on the match card; in the browser suite, AE10's case settles on the film
       before logging it, and an invited person's heading says who wants a film.
     - **Not proven:** a real iPhone, and a real push arriving. CI runs WebKit, not Safari.
427. **AL5 as built: a night's before and after (20 Dec, PR 208).** The Movie night tab leads with
     what is coming up, then starting one, then past nights by their film. A film's page starts a
     night with that film on it first. Nothing is logged on the night: the app asks the next morning,
     and a settled night closes itself then (the rest of #355's rule stands). A planned night is
     reminded about, moved and called off as a cinema trip is (#345).
     - **"Did you watch it?" is asked of everyone who was in**, from six in London the morning after:
       a week on Home, and on the night's own page for as long as nobody has said. There is no push.
       Somebody whose diary already has the film within a day of it is not asked (#407), and an
       answer for everyone writes them no second viewing.
     - **What is stored** is each person's answer, who gave it and which viewing it wrote (migration
       088, additive, with the guarded grants). So Undo removes what that answer wrote and nothing
       else: not a viewing its owner has since rated, or Letterboxd has matched.
     - **Choices made on the owner's behalf, open to overrule:** the first answer stands, and a
       contrary one is refused in words; "Just me" leaves the others to be asked for themselves;
       whoever was spoken for can take back their own; viewings are dated the evening, whenever it is
       answered; only whoever started a night moves it, which clears everyone's "Can't make it" and
       keeps the picks and the film settled on; the reminder goes at 08:00 UTC to everyone who can
       make it, the starter too, but not to somebody asked or told of a new time that day; a night
       cannot be planned for a time gone by; ending one still to come is calling it off, and
       everyone who could make it is told, which no criterion asked for; a push still waiting about a
       night that has ended is withdrawn; "Start" needs somebody ticked, unless nobody else is on the
       app; filters wait behind "Narrow it down"; nights that came to no film are folded.
     - **Not decided: a night with picks, or a match, that nobody settles.** It stays open until
       somebody ends it, as before, stays on Home as in progress, and nobody is asked about it.
     - **Test expectations changed on purpose:** in the API, logging settles on the film first and is
       dated the evening, two empty shapes of Needs you gain a list, and the pinned routes gain two;
       on the web, the tab's own tests, a film's page with no night open, an ended night headed by
       its film, and no "Log it for everyone" on the settled page; in the browser suite, AE10 logs by
       a yes the morning after, eight others follow the new way in, and AL4's reads the settled
       line's new ending.
     - **The first push failed in one web test of AL4's**, which read a refusal's words in the same
       instant as it found the new screen; with the tests' instant answers the words can be drawn a few
       milliseconds later. Both tests like it now wait for the same words (`b99f97d`).
     - **Seen, and left for its own fix:** `health_checks.notification_trouble` goes on saying
       somebody's notifications are not reaching a phone for up to three days after they turn them on,
       if any were suppressed before that (Home's notice, AL4's "That's you done", and the daily check's
       row). It is also why `al4.spec.ts` fails when it is run straight after `ae10.spec.ts` alone.
     - **Not proven:** a real iPhone, and a real push arriving. CI runs WebKit, not Safari.

428. **Read-only collection prices for signed-in members (20 Dec, PR 204).** The owner
     confirmed on 19 Dec that members may see collection values with their existing member
     access. This supersedes the parts of #411 and #415 that hid these three figures.
     - **Owned copies** shows the recorded price paid and the stored estimated used value,
       when each exists. **Home** shows the stored collection estimate and its coverage.
     - The member response carries the figures alone. The collection summary reads stored
       estimates. Provider calls and valuation runs stay in the existing valuation workflow.
       Disc and price edits, market alerts, resale tools and detailed valuation evidence
       keep their existing access rules.
     - The summary is loaded with Home and stays outside the entry bundle. The browser suite
       checks both member screens at phone width. The real-phone check is with the owner.
429. **What the app says of somebody's own phone is true (20 Dec, PR 209).** Found on the last walk of
     Group AL, through a browser case that failed only when it ran straight after certain others. Three
     things were said that were not so:
     - **"Your notifications are not reaching a phone", to somebody who had just turned them on**, for
       up to three days. AG3's rule (#386) counted every push of the last three days that was not
       delivered, also from before there was a phone. That is everybody who is asked to something
       before they have one set up, and then does what Home tells them to.
     - **The same, of a push that was never tried.** AL4 (#426) writes down and does not send a push
       about tonight that quiet hours would hold past the evening. One of those alone in three days
       read as a broken phone. So did one switched off, withdrawn, or whose deal had ended.
     - **"You'll be told the moment there's a match"**, in quiet hours, with movie night notifications
       off, and on the daily round-up. Everyone's quiet hours start at 22:00 unless they change them.
     - **The rule now:** only a push that looked for a phone counts, and only if one was written since
       their newest phone was registered. One delivered in the three days still settles it. Home, the
       daily check and a night's page read it from one place (`services/own_phone.py`).
     - **A night says why its reader would not hear of a match** (`notToldBecause`, only once they have
       finished picking), so the page no longer asks a second question, and never promises first and
       corrects itself after. Settings makes Home ask again, where it used to show its old answer for
       up to five minutes.
     - **Not changed:** quiet hours still silence a match. The page says to look back instead.
     - **Tests:** the daily check's helper now says when its phone was registered, a month before the
       pushes; its expected answers are as they were. On the web, the case for a phone that gets
       nothing sets the night's own field in place of the second request, with the same words. New: a
       browser case as somebody with no phone who turns notifications on. One test file now loads its
       sheet before it starts, because on a busy computer the load alone can outlast a test's wait.
430. **Cinema trips, before and after: tickets booked, and "Did you watch it?" after a trip (21 Dec).**
     On 20 Dec the owner asked "what about confirming if tickets were booked?". Nothing on a trip says
     so: Check tickets opens the cinema's own page and the app never hears back. On 21 Dec the owner
     said "Yes, build it" to "write this up as the next piece of work now, then build it and put it
     live when your weekly limit resets on 25 Dec". Group AN in `docs/phase-batches.md` holds the
     criteria; each batch closes out after a green gate (#24).
     - **Why it waits:** the weekly Claude limit stood at 93% on 21 Dec, after the movie night work,
       and a build started then would have stopped part-way. It resets at 02:00 on 25 Dec, three days
       before the first trip it serves. A scheduled task on the Mac (`build-group-an`) starts it at
       02:10, and the Mac is held awake until then.
     - **Choices made on the owner's behalf, open to overrule:** a ticket is kept per person, so two
       people who buy their own are both right (one tick for the whole trip was rejected for that);
       "For everyone going" covers only those going at that moment; the others going are told once
       by push; whoever proposed the trip is reminded the day before if nobody has a ticket; a move
       keeps the old tickets in view as for the old time and asks again; the app takes people's word
       for it, since the cinemas say nothing back.
     - **In the same go:** "Did you watch it?" after a trip, by #427's rules, because a trip that went
       ahead was never followed up. It was in the message the owner answered.
     - **Still not decided:** a night with picks, or a match, that nobody settles (#427). It was
       offered on 20 Dec, and that week's limit ruled it out.
431. **The dependency audit ignores one Pillow advisory until a fixed Pillow ships (22 Dec).**
     GHSA-rr9w-vmjp-9cg9 (CVE-2026-137940), published at 00:26 on 22 Dec, says Pillow's ImageMath can
     crash on an integer division or modulo. Every Pillow up to 13.0.0 has it and none fixes it yet, so
     CI's `pip-audit` failed on every branch, `main` included. The owner said "Yes, ignore the pillow
     advisory" on 22 Dec.
     - **Why it is safe here:** the app uses Pillow only to open, rotate and shrink an uploaded photo
       (`services/photos.py`); nothing calls ImageMath, and no request can reach it.
     - **Rejected:** pinning an older Pillow, since every release is affected; waiting for a fix,
       which would hold Group AN past the 28 Dec trip it serves.
     - **To undo:** take `--ignore-vuln CVE-2026-137940` out of CI's audit step as soon as a fixed
       Pillow ships, and move the lock to it. The flag ignores this one advisory and no other.
432. **AN1 shipped: a cinema trip says who has booked tickets (22 Dec), ahead of the 25 Dec schedule.**
     Built on 22 Dec, three days before the scheduled task `build-group-an` was due to start it at
     02:10 on 25 Dec, because this session had the weekly allowance and the first trip it serves is
     on 28 Dec. The owner was told to pause that task, which the session could not reach.
     - **What it does:** anyone going (the proposer, or an invitee replying Going) says "For everyone
       going" or "Just mine". A ticket is kept per person, with who said so and the trip's revision.
       The trip's page leads with "Did you book?" after Check tickets, and otherwise offers it on a
       Tickets line under Who's going until everyone going has one. The next-trip card on Home and
       the trip's line on the Movie night tab say "Tickets booked" or "Tickets not booked yet". The
       others going are told once by push; the proposer is reminded at the 08:00 pass the day before
       if nobody going has a ticket; the morning-of reminder says who has. Migration 089 adds
       `cinema_trip_tickets`, additive, with the guarded grants.
     - **Choices made on the owner's behalf, open to overrule:** a ticket for an earlier time stays
       on the page, as for that time, until whoever said it takes it back; Undo takes back one
       answer exactly (for everyone, or just mine), and tells nobody; a ticket said after the showing
       has started is refused; "Check tickets" stays, as a plain link once everyone going has one;
       a cancel or move with tickets warns first and changes no ticket; the morning-of words for a
       ticket held for an old time count it as not booked.
     - **Tests changed on purpose:** the morning-of reminder's expected words gained the tickets
       sentence, in the API tests and the browser suite's jobs case (its first CI run caught the
       second); the route lists and counts gained the two ticket calls; the 072 round trip takes 089
       off first, as its foreign key now holds a trip.
433. **AN2 shipped: a cinema trip asks "Did you watch it?" the morning after (22 Dec), ahead of the 25 Dec schedule.**
     Built on 22 Dec, straight after AN1, three days before the scheduled task `build-group-an` was
     due to start Group AN, by #427's rules for a movie night.
     - **What it does:** from 06:00 London the day after the showing, for a week, Home and Needs you
       ask everyone who was going (the proposer, and invitees replying Going) "Did you watch it?",
       with a night's three answers: yes for everyone going, just me, or we didn't. The trip's page
       shows the same question, then who saw it ("You and Mark saw it"), with Undo and stars. A yes
       writes a diary viewing dated the showing's day, a rewatch if the person had seen it before.
       The first answer stands; Undo takes back exactly what that person said and leaves anybody
       else's viewing that has since been rated, reviewed or matched to Letterboxd. Migration 090
       adds `cinema_trip_watches`, additive, with the guarded grants; its downgrade refuses while
       any answer exists.
     - **Not asked:** a cancelled trip; a showing with no film (an event or live screening, whose key
       is not a TMDB or collection film); somebody whose diary already has the film within the
       viewing window; anybody who was not going.
     - **Choices made on the owner's behalf, open to overrule:** a trip for a film in the collection
       with no TMDB id is asked too; the answer takes no trip revision, since a trip cannot change
       once its showing has started; the question uses a night's words, and only the confirmation
       differs ("saw it" in place of "Logged for"); Home gets its own `tripDidYouWatch` list beside
       the nights' rather than one merged list; no push is sent, as after a night; the night's
       answer schema moved to the shared schemas so both use it, and the trip call sits with the
       night calls to keep the entry bundle under budget (779.38 kB of 780 kB).
     - **Tests changed on purpose:** the route lists and counts gained the one call; the two
       exact-shape Needs you tests gained the empty `tripDidYouWatch`; the 072 round trip also takes
       090 off. New: 15 API tests, a race between two people answering at once (it failed without
       the trip lock), web tests, and a browser case at 390 × 844. The whole browser suite passed
       locally before the PR (Chromium 150, Firefox 149 and its usual dictation skip, jobs 12). Its first CI run
       caught a test comment one character over the line limit, which the local lint had run before.
434. **Drafted, not approved: a night with picks that nobody settles (22 Dec).** #427 left it open: such
     a night stays open until somebody taps End, stays on Home as in progress, and nobody is asked
     whether they watched anything. The owner asked to "write up the unsettled movie night idea" on
     22 Dec. Group AO in `docs/phase-batches.md` holds one batch, AO1, and three choices for him.
     - **Why it matters:** in live data on 22 Dec, all 4 nights that ever had picks were never
       settled, and each was ended by hand 3 to 14 days later. All four came before settling existed
       (AL4), and no night has been started since 6 Nov, so the current flow has not met it yet.
     - **Recommended, open to the owner's answer:** the night closes by itself at 06:00 London the
       morning after its evening (or its last pick, with no planned time); a single match settles it
       by rule (#407), as does a film already in somebody's diary; otherwise Home asks "Did you watch
       one of these?" once, and AL5's answers follow. No nudge before.
     - **Rejected in the draft:** closing two days after the last pick, which leaves Home stale; a
       push to settle at the planned time, which repeats the match push.
     - **Nothing starts** before the owner's go and his answers.
435. **AO1 shipped: a night with picks that nobody settles closes the morning after, and asks what was
     watched (22 Dec, `b1c1c5c`, PR 213).** The owner's go on 22 Dec was "Build it as recommended": #434's
     choice 1C, closing at 06:00 London the morning after, and no nudge.
     - **How it works:** an open night with at least one pick and no film closes at 06:00 London on the
       morning after its planned evening or, with none, its last pick, worked out on reads as before
       (#355). The morning after, Home's Needs you and the night's page ask everyone who was in. With
       exactly one match it is asked as a settled night is, and the page says "Settled by itself:
       everyone picked …". Otherwise it asks "Did you watch one of these?", with the matches, or with
       no match the three most picked (ties to the film picked first); a tap on a film leads to AL5's
       usual answers, and "None of these" says no for everyone. A diary holding exactly one of the films
       that evening is that person's answer. Asked for a week, with no push.
     - **Migration 091, needed after all** (the draft expected none): one nullable column,
       `movie_night_sessions.settled_late_at_utc`, set only on a settled night (a check says so),
       granted to `mcu_readonly` and `mcu_backup`. Undo needs it to tell a film chosen the morning
       after from one settled on the night.
     - **Choices made on the owner's behalf, open to overrule:**
       - naming the film and answering are one write, so Undo on the last answer also takes the film
         back; once somebody else has answered for it, the film stays;
       - **a lone match is settled at the first answer, not at closing.** The criteria said "as of the
         moment it closed"; the question, the wording and the people asked are the same, but until
         somebody answers, the night's row has no film. Writing at close would make every read that
         closes a night write a film too;
       - a late film's settled time is the evening's (last pick or planned time), by nobody when the
         rule chose it, by whoever chose it otherwise;
       - any pick, even a pass, counts as touching the night, and its time is the last one;
       - "None of these" settles nothing; a single film that is not a match is asked as a settled
         night's is; a night ended by hand is asked too, unless it was called off.
     - **Tests changed on purpose:** AL5's exact shapes gained `choices` and `byRule`;
       `test_a_night_with_picks_and_no_film_settled_stays_open` became `…_closes_the_morning_after`,
       the behaviour AO1 changes; the web's `sayWatched` call expectations gained a fourth argument,
       `null`; a trip's answer block in the shared schema test gained the two empty fields. New: 16 API
       tests (both mornings the clocks change among them), a race between two people naming different
       films at once (it failed without the row lock), web tests for each wording, and a browser case
       at 390 × 844. Its first browser run waited on TMDB lookups for films the fake TMDB did not know;
       the case now puts its films on the shelf, as AL5's does.
     - **Entry chunk:** 779,681 bytes of its 780,000 budget, 319 to spare. The next change to Home's
       bundle will likely need to move code out of the entry or raise the budget (#393), a decision.

436. **The pages' calls and schemas left the entry chunk (22 Dec, PR 214, `028683f`).** AO1 (#435) left the
     entry chunk 319 bytes under its 780,000 budget (#393), and 747 under the 240,000 gzipped one, so the
     next change to Home would have failed the build. The task was to make room without raising the budget.
     - **Measured** (the production build, gzip at level 9, as the budget plugin measures): before, at
       `c7c5eea`, 779,681 bytes and 239,253 gzipped; after, 704,167 and 221,597. About 75.8 kB (9.7%)
       and 18.4 kB (7.7%) under budget, more than the 3–4% left when the budget was set. The budget is
       unchanged.
     - **Why it was big:** the shell (sidebar, search box, offline queue, push check, sign-in) imported a
       few calls from `lib/api.ts`, and the shell's two auth files imported schemas from `@mcu/shared`'s
       index. A module is never split, so every page's calls and every schema (about 75 kB) were in the
       entry chunk.
     - **How it works now:** `lib/api-core.ts` holds the shell's calls and the request and error helpers,
       and `@mcu/shared/core` (`packages/shared/src/core.ts`) the 14 schemas the shell reads and the 40
       declarations they are built from. `lib/api.ts` and `schemas.ts` re-export them, so pages import as
       before and parse with the same objects. Administration, written inside `App.tsx` with the review
       assigning panel, is a lazy page like every other. The sign-in page no longer downloads the pages'
       calls; Home preloads them (a 28 kB and a 42 kB chunk) beside its own, so a signed-in first open
       fetches about the same bytes in total, less of it before the shell can draw.
     - **Guarded:** `entry-imports.test.ts` walks `main.tsx`'s static imports and fails, naming the chain,
       if the shell reaches `lib/api.ts`, the shared index's schemas, the admin page or the assign panel.
       Mutation-checked: pointing the sidebar back at `lib/api` fails it with `main.tsx → App.tsx →
       AppLayout.tsx → Sidebar.tsx → lib/api.ts`. `core.test.ts` proves the index offers every core export
       unchanged. **A new call the shell needs goes in `api-core.ts`; one only pages need stays in
       `api.ts`.**
     - **Choices made on the owner's behalf, open to overrule:**
       - **Sentry's session replay stays in the entry chunk.** Loading it after first paint (125 kB, the
         largest single library there) was the option the owner declined on 20 Nov (#393) and would start
         recordings slightly later; it is still there if room is needed again;
       - the shell/page split is by module, not by screen: pages share one `api` chunk rather than one
         chunk per area.
     - **Tests changed on purpose:** five shell tests (search box, sidebar, avatar, push check, a night's
       page that embeds the search box) now mock `lib/api-core`, where those components call; no assertion
       changed. `test_format_names.py` reads the web's `FORMATS` from `lib/api-core.ts`; its first CI run
       failed with its own message, "the web's FORMATS list has moved".
437. **Dry run, not approved: the Disc specs queue settled by rule (22 Dec, the owner's choice that
     day; #407).** 199 discs wait on You → Disc specs (974 done, 123 skipped). Before any of them is
     put to the owner again, explicit rules were dry-run over them, read-only: the live rows and
     their stored search results through the read-only role, judged with the matcher's own functions
     (`services/specs/candidates.py`, `editions.py`). Nothing was written.
     - **34 settle by rule, 165 are left for the owner.** The rules run after AI1's (R1–R5 and the
       longer-title rule, #406), which had already passed over all 199:
       - **S1, the exact title (7):** a page whose name differs from the film's only by a leading
         article is another film's, so it drops out, and the existing rules run again. Batman (1989)
         takes "Batman 4K Blu-ray" (2019), not "The Batman"; The Evil Dead (1982) takes "The Evil
         Dead" (2010), not 2013's "Evil Dead". *Guard:* the pick must be the first UK release under
         that title. It refuses Fury (1936), whose one plain page (2019) comes after four 2015
         pages of the 2014 film.
       - **S2, one release listed twice (3):** every page left has the same title and at most one
         release date between them, so the dated one. King Arthur: Legend of the Sword, Harry Potter
         and the Half-Blood Prince, and The Mummy: Tomb of the Dragon Emperor, all 4K. It refuses
         Titanic (2012): two "Titanic" pages five months apart are two films.
       - **S3, alternative titles counted as plain (23):** a bracket that names no edition (another
         title, a series, a brand), by U2's own test (#220), counts as a plain release, so the one
         plain release is taken. Eight Bond films take their "(James Bond)" page; Army of Darkness
         "(Evil Dead 3)"; Them! "(Ils)"; Iron Man 2 "(Triple Play)". "Mastered in 4K" counts as an
         edition (a remaster), so Taxi Driver stays.
       - **S5, an import (1):** Rosemary's Baby is typed "French Import" (Amazon France). No UK page
         can be it, so it is skipped rather than given a UK disc's audio and subtitles.
     - **Left, 165:** 103 with several UK editions and nothing to tell them apart (43 with two, 32
       with three, 17 with four, 11 with five or more); 44 whose fetched page was another year's film;
       9 under a longer title; 5 whose format may be wrong; 3 with no UK page; 1 with no year.
     - **Two rules tried and dropped.** Setting aside shop and packaging variants (SteelBook,
       "Exclusive", Limited) settled 57 but picked other cuts: Extended, Director's Cut, The Final Cut.
       Taking the next page after a wrong-year page settled 25 of the 44 but picked other films: The
       Mummy (2017) a 2026 film's page, The Thing (2011) the 1982 film's. Each wrong pick would bounce
       again and add a question to Identify (X9).
     - **How the write would run, at the owner's word only, and only at exactly these counts** (33
       pages and 1 skip; plan hash `08b14704f884` over the sorted lookup ids and pages): a settling
       script in the repo, with tests, run inside the live API container over `railway ssh`. Each pick
       is written as the matcher's own (`accepted`, `how = auto`), so the next nightly batch fetches
       the 33 pages within #110's bounds (one at a time, 5 s apart; budget 150) and checks each page's
       year. A wrong film goes back to the owner, as now. No edition is filled from these pages: only
       a page certainly the copy names one (#220). Any other count, or a disc somebody has acted on
       since, writes nothing.

438. **Drafted, not approved: Group AP, a fuller sale-pages check (22 Dec).** The owner chose "Build a
     fuller check" for §5.9's acceptance (`OWNER-ACTIONS.md` §1e) once Zavvi, the only shop with
     saved deals, was removed. The group is in `docs/phase-batches.md`; it replaces parked 22c (#247).
     - **Evidence, read-only, 22 Dec** (from Craig's Mac through the app's own fetcher and reader,
       nothing saved): 101 Films has a sale of 155 discs over 4 pages and the check keeps none (a
       missed "was" selector, then a flat £8 tier the shared-node guard refuses); corrected, 141 kept.
       Arrow's stored sale address answers 404; its offers moved to two listings on Zavvi's former
       platform, and 3 pages of each give 52, which today's guards also refuse (every card £18).
       Second Sight's 5 pages hold 1 discount. Powerhouse's page is a sale that ended 28 Oct. HMV
       (disabled) lists 327 offers with no reader for them.
     - **Recommendation:** keep ≥ 20 deals from ≥ 3 shops; it is reachable today (about 194 from 3
       shops) but rests on 101 Films' seasonal sale and Second Sight's single disc. AP1 reads up to 5
       pages a listing at 101 Films, Arrow and Second Sight, and runs nightly. AP2 adds HMV only if
       AP1's first production run finds fewer than three shops. *Rejected:* lowering the bar to two
       shops, which Arrow's standing offers would meet alone.
     - **Choices made on the owner's behalf, open to overrule:** 5 pages a listing (under 25 requests
       a night); several listings held in the existing `scraper_config` JSON, not a new column; the
       flat-price guard relaxed only when every card is scoped and carries its own "was" node; the
       check inside the existing daily job, not a new Railway service; the short-title matcher fix
       ("In The Name Of The King" matched "The King") folded into AP1.
     - **Not proven:** all fetches came from a home connection. The label shops refused Railway in
       October (#247); no refusal is recorded since, but no later sale page has been asked for from
       production. AP1's first production run is the test.

439. **The Disc specs queue settled by rule, at the owner's word (23 Dec, PR 215, `78df8b3`).** The
     owner said "yes to both" on 22 Dec to #437's dry run at exactly 33 pages and 1 skip.
     - **Built:** the four rules (`services/specs/queue_rules.py`) and a settling script
       (`scripts/settle_spec_queue.py`) with 19 tests. The rules answer only discs waiting among
       several UK editions; a disc whose page failed its year check is never answered again. A
       page's match is the stored search-time flag, so a film searched under its UK title (X2, as
       "X-Men 2") is judged as it was found. `apply` refuses any other hash or count, and any disc
       a person or the nightly batch touched since the plan.
     - **Ran,** after a backup (`backup.yml`), inside the live API container over `railway ssh`:
       the live plan gave 7 exact title, 3 listed twice, 23 alternative title, 1 import, hash
       `08b14704f884…`, the dry run's exactly. One transaction. Read back through the read-only
       role: 33 `accepted` with `how = auto`, 1 `skipped` (Rosemary's Baby, a French import), 165
       `needs_you`, 34 `admin_actions` rows (`update`, `settledBy: rule`, at the owner's word).
     - **What happens next:** the nightly batch fetches each of the 33 pages within #110's bounds
       and checks its year; a wrong film goes back to the owner and may raise an Identify doubt
       (X9). No edition is filled from these pages (#220).

440. **AP1 live: every page of a sale, at three shops, every night (23 Dec, PR 216, `4b8d7d2`).** The
     owner approved Group AP's first batch on 22 Dec ("yes to both", #438).
     - **How it works now:** each shop's sale listings (Arrow names two) are read page by page, at
       most 5, at least 5 s apart, stopping at a page with no cards, no new card, or a later 404.
       Each page is judged on its own; a later page that fails stops that shop, keeps the pages
       before it and says where on its line (`pagesRead`, `stopReason`). The daily scrape job runs
       the check after committing the night's prices; a shop's failure is printed, and only the
       check itself breaking fails the job.
     - **Choices made on the owner's behalf, open to overrule:** the flat-price rule as built (own
       title and link on every card, none repeated, at least 5 "was" prices; the group doc is
       updated); a later page with no "was" price counts as the sale's full-price end, not a moved
       selector; a listing's own title (before its first bracket or spaced dash, without format,
       edition and cut words) must not hold words its film's lacks; the shops' pages are read
       together, each at its own pace, and saved one shop at a time.
     - **Rehearsal from production, nothing saved** (23 Dec, 00:27, in the live API container, the
       built-in settings held in memory and rolled back): **247 deals from 3 shops, 14 skipped as
       owned, no refusal.** 101 Films 3 pages, 140 kept (its page 4, five £8 discs of which only
       four carry a "was" price, was refused by the same-price guard and reported); Arrow 10 pages,
       106 kept, 13 owned; Second Sight 5 pages, 1 kept; Powerhouse no cards (its ended sale). This
       closes #438's Not proven line: Railway was not refused.
     - **Still the owner's:** saving the new settings to the four shops' rows (`apply-built-ins`,
       the app's own route, in the live container) is a write to live data. Until then the nightly
       check reads the stored settings: one page each, Arrow's old address (404), 101 Films' old
       "was" selector; only Second Sight's one deal is saved. §5.9's acceptance is the first run
       after that, the owner's tap or the nightly job. AP2 (HMV) is not needed on this evidence.

441. **The new sale-page settings saved to the shops' rows, at the owner's word (23 Dec, 09:28 GMT).**
     The owner: "Save the settings", in answer to #440's open question.
     - **How:** the exact assignments of `POST /api/v1/scrapers/apply-built-ins`, run as a one-off
       script inside the live API container over `railway ssh`, which also printed a field-by-field
       diff and staged one `admin_actions` row per changed shop (`update`, `via: apply-built-ins`,
       `atWordOf`). The endpoint itself writes no audit row; going through the container gave one.
     - **Dry run first** (rolled back): exactly 3 shops changed. Arrow: `deals_url` to the multibuy
       blu-ray listing, `listings` both multibuy listings, `pages` pageNumber/5, `was` the `rrp`
       reader. 101 Films: `pages` page/5, `was` `.was .money, s .money`. Second Sight: `pages`
       page/5. Amazon UK, Blu-ray.com, CEX, HMV and Powerhouse unchanged; Criterion has no built-in.
       Nothing set by hand was overwritten. The commit printed the same.
     - **Read back** through the read-only role: the 4 enabled shops' settings as built, 3 audit rows.
       The settings before are in the weekly backup and in git (`builtins.py` before `4b8d7d2`).
     - **Not yet proven:** §5.9's acceptance, which is the first real run (the owner's tap on
       /retailers, or the nightly daily-scrape job).

442. **The first real sale check after AP1, at the owner's word (23 Dec, 09:58 GMT).** The owner:
     "Run the sale check now". `run_deals_scrape(dry_run=False)` inside the live API container, the
     call /retailers' Save deals makes, reported as the nightly job reports it.
     - **246 deals from 3 shops, 15 skipped as owned.** 101 Films 3 pages, 150 found, 140 kept (7
       rejected, 2 not discounted; page 4 refused by the same-price guard, five £8 cards with four
       "was" prices, as the rehearsal found); Arrow 10 pages, 120 found, 105 kept, 14 owned; Second
       Sight 5 pages, 79 found, 1 kept, 78 at full price; Powerhouse no cards (an ended sale).
     - **Read back** (read-only role): 140 + 105 + 1 rows last seen in the run. The 11 owned films
       among them are all `4k_uhd` against a best owned of `blu_ray` or `download`: upgrades, kept
       by design ("an upgrade is never already-owned").
     - **§5.9:** ≥ 20 rows from ≥ 3 retailers, met; skip already-owned, met. **Posters, not met for
       101 Films:** 0 of 140 have an `image_url`. Its picture is a lazy-loaded `<img data-src>` with
       a `{width}` placeholder, and the card selector `.product-info-inner` does not contain it.
       Arrow 105/105, Second Sight 1/1. OWNER-ACTIONS §1e stays open until that is fixed.
     - **Found in passing, for the same fix:** 7 of 101 Films' cards were rejected as merchandise
       because their titles name the format as "(BLU)" or "(Dual Format)".

443. **101 Films' sale pictures, its "(BLU)"/"(Dual Format)" titles and a five-card last page (23 Dec,
     PR 217, `a885168`); §5.9 met.** The owner: "Build the fix", after #442.
     - **Pictures:** 101 Films' card selector, `.product-info-inner`, is the text block beside the
       picture, and its picture is a lazy-loaded `data-src` with a `{width}` placeholder. Rather than
       widen a selector its verified search scraper shares, the deals reader looks for a card's
       picture in its ancestors (at most 3) **only while an ancestor holds that one card**, so a
       grid's first picture is never borrowed; it reads `src`, then `data-src`, then a `srcset`'s
       first entry, skipping a `data:` placeholder, and fills `{width}` with 600.
     - **Format words** (shared with the price scrapers): "Dual Format" and a *bracketed* "(BLU)"
       name a Blu-ray, in both the disc check and `primary_format`; a bare "Blu" does not, so "Blu
       Dragon T-Shirt" stays merchandise. "format" joins the title noise words.
     - **Flat-price rule (#440):** three quarters of the cards, or five, whichever is fewer, must
       carry a "was" price. Only a five-card page differs: four now pass. A card without one is
       evidence the price is read per card.
     - **One test expectation changed on purpose:** AP1's end-to-end check keeps all 100 captured
       101 Films cards (was 98); the two are the "(Dual Format)" and "(BLU)" titles.
     - **Re-run in the live container** at the owner's word ("then re-run the check"): 256 deals from
       3 shops, 16 owned skipped. 101 Films 4 pages, 155 found, 151 kept (page 4 no longer refused);
       Arrow 10 pages, 104 kept; Second Sight 1; Powerhouse no cards. Read back: 256 of 256 with a
       distinct picture, none with `{width}` left in. **§5.9's acceptance is met:** ≥ 20 rows from
       ≥ 3 retailers, with pictures, owned films skipped (upgrades kept). Not seen on a phone.


444. **AQ1: a daily "Needs you" push, and a switch for it (23 Dec).** The owner approved the plan
     with three choices: "1) real tasks only, 2) a Settings toggle, on by default, 3) do not skip
     people who opened the app today".
     - **What it does:** the 08:00 reminders job (`run_reminders`) sends each active person with
       at least one task of their own one push: "4 discs to put back" when every item is one kind,
       "3 things need you" when they are several; the body names up to three, then "and 2 more",
       in Home's order. It opens Home. The dedupe key is the person and the day
       (`needs-you-daily:<id>:<date>`), so a second run that day sends nothing.
     - **What counts, the person's own only (choice 1):** loan items whose owner is them (put
       back, hand over, overdue; Mark owns every put back, AF1 #372, so Craig, who reads "Mark to
       put back", is never pushed about them); their own review questions **while open**; their
       own trip items (an invitation to answer; as proposer, a suggestion or a withdrawn showing);
       movie nights they were asked to and have not opened.
     - **Never counted:** "Did you watch it?" (night and trip), the next screening, the next trip
       and a night in progress, which are information, not tasks; another person's item, which a
       shelf keeper's Home shows (AE8) but is theirs to do. **A question the person has answered
       ("answered") or that changed under them ("changed") is not counted either:** Home labels
       those "waiting for the admin", so they are Craig's move, not the assignee's. The brief
       said "excluding resolved/closed"; open-only is the stricter reading of choice 1, decided in
       the build and confirmed by the owner on 23 Dec: "keep it as it is". The admin's "Apply Mark's answer" items are other people's questions, so they
       are not Craig's push either.
     - **One set of rules:** the loan rules moved from `routers/needs_you.py` to
       `services/needs_you.py`; the endpoint and the push both read them (`own_tasks`).
     - **The switch (choice 2):** category `daily_reminder` and
       `notification_preferences.daily_reminder_enabled`, default true (migration 092, additive,
       its column granted to `mcu_readonly` and `mcu_backup`, guarded; not a credential).
       Settings → Notifications shows "Daily reminder" to everyone. Off writes the push as
       suppressed, `category_disabled`; the one-off pushes (an overdue loan, a trip, a movie
       night) are untouched. It goes through `queue_notification`, so quiet hours, digest mode and
       pausing apply as to every push. A paused person is not read at all.
     - **Nobody is skipped for having opened the app (choice 3).**
     - **Not verified:** a real phone receiving it, and the first real send, the 24 Dec 08:00 run.

445. **AQ2: Home shows only what is on you; everyone's items are on the Needs you page (23 Dec).
     Supersedes AE8 (#355) for Home.** The owner: "I don't expect to see other peoples actions on
     my home screen, as an admin I should be able to see it somewhere else but not on my
     homescreen". His choices: the rule is everyone's, not only his; both shelf keepers still see
     each other's items on the Needs you page.
     - **Home's Needs you card** shows only rows on the reader (`byWhose` in
       `apps/web/src/lib/needs-you.ts`): their own items, the admin's own "Apply Mark's answer",
       and Craig's App rows. Gone from Home: "Mark to put back …" on Craig's, "Craig to hand over …"
       and "Ask Craig for …" on Mark's, another keeper's trip items, and a question the reader
       answered ("waiting for the admin"). The count, the five shown and "See all" are the
       reader's own. With nothing on the reader, the card is hidden.
     - **The Needs you page** ("Everything waiting") lists "Yours", then "Waiting on others", each
       row still labelled with whose it is (AE9's links unchanged).
     - **Unchanged:** the API, who may act on what, Loans, and the daily push (#444), which already
       counts the same rows.
     - **Tests changed with it, as the decision requires:** 7 Home cases in
       `NeedsYouRow.test.tsx` that asserted another person's rows on Home now assert they are
       absent; 3 browser specs (`ac1`, `ae8`, `ae9`) read those rows on the Needs you page instead.
     - *Rejected:* a collapsed "Others" section at the foot of Home, which is still Home.

446. **AQ3: somebody else's phone not getting notifications is their item, not an App row on
     Craig's Home (23 Dec).** After AQ2 (#445) two App rows stayed on his Home, two
     members' phones; asked whether those were not for the people themselves, the owner said "Yes,
     move them". The attention read now names the person a `person:<id>:notifications` problem is
     about, and Needs you shows it as theirs: off Home, on the Needs you page under "Waiting on
     others", the label opening their page. Each person already sees their own phone notice on
     their Home (AG3). The reader's own phone, and every other problem, stay App rows. The one-off
     push to Craig when a phone stops is unchanged; the owner was told it stays.

447. **AQ4: every finished question folds into "Questions done", not only diary ones (24 Dec).**
     The Titanic question is settled (the app reads it as resolved), yet its card still headed the
     questions on the Needs you page: only diary questions folded away (AI3, #406), and a resolved
     question cannot be closed. Offered folding every finished question or deleting the one record,
     the owner said "Fold them all". Every question resolved or closed when the page opens, of any
     kind, now sits in "Questions done (N)" at the foot of the page, as full cards, so Close and
     Reopen still work there; a link to one opens the fold. AI3's rule that a question answered on
     the page stays in place until it is opened again is unchanged. No data changed; the API,
     Home and the daily push are untouched. *Rejected:* soft-deleting the one row by hand, a live
     write outside the app with no audit, which would leave the next settled question the same.

448. **Group AR drafted: Home puts the collection first, and a rule for actor sets dry-run (24 Dec).**
     The owner asked whether the next cinema trip should be so front and centre on Home "given the
     apps primary purpose is the home cinema collection", why an upcoming trip shows under Movie
     night's "At home", and whether "Closest to complete" could be improved; to the offer to draft
     these and dry-run a rule, he said "Draft and dry-run". A draft is not a go (#355).
     - **AR1 as drafted:** the next trip takes Home's top slot only the day before and on the day,
       else one line at the head of "At the cinema"; trips move from "At home" to "At the cinema";
       Closest to complete leads with the film that finishes a set, then the closest actor set, then
       "Completed". Rejected: never at the top (the day itself is when it matters).
     - **AR2's dry run (read-only, #407):** of five rules, only "an actor appearing as themselves or
       in archive footage" is clean: 233 missing films across 18 actor sets, 0 owned. TV Movie,
       documentary and narrator rules each catch real films and are not proposed. Piano Blues, the
       one film keeping Eastwood's director set open, is caught by none; "Doesn't count" is the way.
     - **Drafting choices, open to overrule:** the day-before window; at most two "last film" leads;
       three sets on Home in all, as now; the refresh after AR2 waits for the owner's word at 233.

449. **AR1 shipped: Home puts the collection first (24 Dec, PR 223, `5d5e936`).** The owner said
     "Go on both" to Group AR (#448). As drafted: the next cinema trip takes Home's top slot only
     the day before and on the day (London dates), as "Next cinema trip"; otherwise one line heads
     Home's "At the cinema", opening it. Movie night's "At home" is nights only; "At the cinema"
     opens with "Your trips" and folds past trips at its foot. Closest to complete leads with the
     film that finishes a set (at most two, "completes <set> · n of m", "On Wanted"), or with none
     one film away the closest set with up to three missing as posters; then the closest actor set;
     then "Completed". Still three sets.
     - **Tests changed with it, as the guardrails require:** Home's top-slot cases read a fixed
       clock and the new label; Movie night's trip cases read the cinema view, and "draws nothing
       until both are read" became "until the nights are read", since the trips left that view;
       Closest to complete's cases read the new lead; e2e `ac5`, `an1`, `al3`, `ae3` read the trip
       and the set in their new places.
     - **Found on the way:** the trip line was cut to "Sat 26…" at 375 px, so it wraps to two
       lines; the posters' caption was 11 px, under the 12 px floor (`type-floor.test.ts`), so 12.
     - **Not verified:** a real phone (the owner's).

450. **AR2 shipped: an actor's set leaves out appearances as themselves (24 Dec, PR 224, `871ea93`).**
     As drafted (#448): a cast credit whose character names Self, Himself, Herself or Themselves
     as a whole word, or says "archive footage", is not a member of the actor's set; "Mr.
     Selfridge" and a narrator stay; director sets are unchanged. `PersonMovieCredit` now keeps
     TMDB's `character`. No migration.
     - **The dry run again, through the shipped code, read-only (24 Dec):** 233 members leave the
       18 existing actor sets it touches, none owned. A refresh also brings TMDB's own changes
       since the last one: Gary Oldman's set joins (72 films) and Claude Rains's leaves, by the
       existing owned-count ranking, and 10 members join and 5 leave elsewhere. No film is marked
       "Doesn't count" yet, so the set that leaves takes no exclusions with it.
     - **Still explicit:** the refresh itself, which rewrites live rows, waits for the owner's word
       at those counts.
     - **The refresh ran at the owner's word, 24 Dec 12:43 GMT** ("Run the rebuild"): in the live
       API container, after a read-only snapshot of all 40 sets. 1 created, 34 updated (19 with
       changed films, 15 only TMDB posters and titles), 5 unchanged, 1 removed, 0 errors. Every
       set's size matched the dry run; 0 owned films left a set.

451. **Wave 3, the full review (Batches 56–62): 36 findings, none High, and Group AS drafted for the
     owner's go (24 Dec).** Opened a week early at the owner's word ("Go as recommended", 16:10 GMT):
     seven passes at `dce0a19`, wave 2's six lenses plus a new members' privacy lens, one at a time,
     then a synthesis. Reports, roadmap and follow-through in `docs/reviews/BATCH_56-62_*`.
     - **What it found:** 0 High, 0 Med-High, 16 Medium, 20 Low. Every earlier High holds. The
       morning job has a single point of failure (one person's bad row in the daily push, or any
       daily check raising, stops every push and the alarm, and nothing outside the job notices);
       "done" was judged on stored rows rather than on a phone (Deals' pictures, set counts, the
       specs queue at 160, not 165); the members' diaries are read by all six untold and nobody can
       leave; every shop "was" price is shown as a saving.
     - **Corrections the synthesis made:** CT60-01 is five owned films, not four; R3's hypothesis
       that one raising check stops the rest is proved and joins CR56-01; DS57-01 does not explain
       the idle per-want search (Wanted has been empty since 24 Nov).
     - **Settled by rule first (#407):** 100 candidate questions settle by rule and none is left for
       the owner: 96 cinema review films (87 ended, 9 by three rules) and 4 box sets whose discs
       disagree on a label (31 discs). What the rules would write waits for the owner's word.
     - **Group AS is drafted, not approved** (`docs/phase-batches.md`): AS1–AS11 in five sittings,
       about 8 days of agent work. AS4 waits for the owner's choice on shop "was" prices. CR56-01
       stays in the group, not the fast lane. CR56-03 is deferred to the next London-day feature.
     - **Put to the owner** (roadmap section f): disclose the members' diaries rather than narrow
       them; edit the members' names out of public files going forward, with a guard, and no
       history rewrite; accept the public listing of the encrypted backups in a decision line or
       move them (a hosting change); shop "was" prices badged only when the app has seen them;
       #418's canary run on change rather than at each delta; the box-set label and cinema review
       rules; CT60-01's TMDB read in Railway's environment; the go for Group AS.
     - **Ticked by evidence:** the first member's onboarding (3 of 3 diary cards answered, 24 Dec).
       **Re-opened:** OWNER-ACTIONS §1e, until a phone shows the sale pictures.
     - **How it ran:** paid calls $0.1317 of the $0.50 cap (the canary once, one member probe);
       TMDB, eBay and shop pages 0. The weekly usage stop was raised from 85% to 90% at the owner's
       word, 19:25 GMT, so the synthesis could land the same night.
     - **Not chosen:** re-grading CR56-01 to Med-High (latent, 45 of 47 checks ok); a majority rule
       for box-set labels (it writes a guess); scrubbing names already in STATUS and DECISIONS in
       this docs-only PR (AS7 does it through the gate, on the owner's yes).

452. **The owner's answers to wave 3's nine choices: all as recommended (24 Dec, 21:13 GMT).** Asked
     "Take all nine decisions as recommended and start the first sitting?", the owner said "All as
     recommended". Each choice, from `docs/reviews/BATCH_56-62_ROADMAP.md` section f:
     1. **Members' diaries are disclosed, not narrowed** (PV59-01, UX62-02): setup, the Letterboxd step
        and the Privacy page say who sees them; the unused per-person ratings leave the highlights
        read (AS5).
     2. **Members' first names leave public files going forward, with a guard; no history rewrite**
        (AS7). The guard needs the names as a repository secret, one command from the owner when AS7
        starts. A rewrite stays the owner's alone.
     3. **The encrypted weekly backups stay listed on the public repo: accepted** (DS57-06; the choice
        #257 and #382 left open). They are age-encrypted to one key held on the Mac and in a password
        manager; moving them would be a hosting change. The members' notice says where the copies are
        (AS6). If that key leaked, every kept copy would open: rotating it is a credential change.
     4. **Shop "was" prices** (MK61-02, AS4): an RRP is shown as an RRP with no badge; Arrow's
        multibuy is named; a badge only on a higher price the app has seen at that shop within 28
        days; the sort uses backed percentages only. One new table.
     5. **Reconsiderations:** #384 is amended in AS1 (each person and each check guarded); AG6 (#399)
        extends to shop "was" prices with (4); #418's canary runs when the assistant's code or model
        changes and at full waves, not at each delta review.
     6. **Box sets whose discs disagree on a label show none** (#406): 4 boxes, 31 discs, written live
        in AS8. The owner's word is given at these counts; different counts at build time go back to
        the owner.
     7. **The cinema review queue** (CT60-02): the 9 open films settle by the three rules; 9 rows
        written through the app in AS9, on the same terms as (6).
     8. **AS8's first step reads 5 films' TMDB records inside Railway's environment**, reads only.
     9. **Group AS is approved, sitting by sitting**, sitting 1 (AS1 → AS2 → AS7) first; each batch
        closes out after a green gate, which deploys.
     - **Why:** the roadmap's reasons, choice by choice (section f).
     - **Still the owner's:** AS7's repository secret, AS5's canary run, each erase in AS6, live writes
       whose counts differ from the dry run, and when each sitting starts. On 24 Dec the week's
       allowance stood at 82% against the standing 85% stop (resets Sun 27 Dec, 17:00 UTC).

453. **AS1 shipped: the 08:00 job carries on, and the eBay job watches it; #384 amended (25 Dec,
     PR 226, `eff7af2`).** Group AS's first batch, sitting 1, at the owner's go (#452). Wave 3's
     CR56-01 (with R3's hypothesis, proved by the synthesis), DS57-02 and UX62-04.
     - **#384 amended (decision 5 of #452):** AG1 kept "the reminders, the daily check and the
       delivery" unguarded as the job's own work. Now **each person in the daily Needs you push
       and each daily check is guarded**, and the push and the check are **named guarded steps**
       of the 08:00 job ("daily push", "daily check"), their failures on the `cron-reminders`
       beat (`failedSteps`, `needsYouFailed`, `checksFailed`, all counted in `failures`). The
       senders' own queries (sales, releases, overdue loans, trips, nights) and the delivery stay
       unguarded: their failure is still the job's failure.
     - **Guards are savepoints, not bare `try`s:** a database error leaves the transaction
       unusable, so each person, each check and each named step runs inside `begin_nested()`;
       a failure rolls back only its own work, and the overdue-loan reminders queued before it
       are committed. Proved against a real database error, not only a Python one.
     - **A raising check is a row of its own,** `check:failed:<name>`, saying "The daily check
       could not run its <name> check (<ExceptionType>); the other checks ran." The exception's
       text is never stored or pushed (it can carry a URL, a query or a row's values); it is in
       Railway's log. While any check raised, the run does not clear rows it did not see (a check
       that could not say is not a check that cleared); a failed check's own row clears the next
       time that check runs.
     - **The watcher outside the job** (`services/morning_watch.py`) runs first in the eBay job
       (`cron-ebay`, every two hours, its own service), before eBay is asked and guarded, so
       neither an eBay outage nor its own failure hides or stops anything. When the 08:00 job's
       beat or the daily check's last run (the newest non-cinema `health_checks.checked_utc`) is
       older than 26 hours, each active admin is pushed once, category `attention`, delivered at
       once to the admins alone. **One silence, one push:** the dedupe key is the day of the
       earliest last good run among the quiet ones, so both going quiet together is one push,
       every later eBay pass in the same silence writes nothing, and the next silence is new.
     - **The admin's rows speak to them:** the attention read is admin-only, so every "Ask <the
       admin> to …" became the instruction itself ("Check this scheduled job in Railway."), and
       the admin's own phone row reads "Your phone is not getting notifications."; rows about
       others keep their names, under "Waiting on others".
     - **Choices made on the owner's behalf, open to overrule:** the watcher reads the daily
       check's rows rather than a new heartbeat (no new scheduled thing, no migration); a failed
       step or check leaves the job's exit code alone, as AG1's steps do; the watcher's push is
       titled "Needs attention", like the daily check's; the admin's own-phone row drops the
       undelivered count ("None of <name>'s N notifications…") for the one sentence.
     - **Unverified until after 25 Dec 08:00 GMT:** the first beat written by this code (agent
       read-back). No real failure was injected live; no real push was sent.

454. **AS2 shipped: the sale check says when it stops (25 Dec, PR 227, `112870d`).** Group AS's
     second batch, sitting 1, at the owner's go (#452). Wave 3's DS57-01 and MK61-04.
     - **The sale check has its own heartbeat, `sale-check`, written after it runs** inside the
       03:00 job, and is the ninth thing in `heartbeat.SCHEDULED` (`inside:cron-scrape`, 26
       hours, watched from 26 Dec 04:00), so the CI pin and the job rows cover it. Its failure
       figure is the check itself breaking, as the exit code is; a shop's page failing stays a
       shop's line (AP1, X2). Its outcome never carries the exception's text (#453's rule):
       "failed, the check itself broke". The `cron-scrape` beat stays after the price night.
     - **Each sale shop's night rides in the beat's detail,** keyed by shop id: kept, found,
       pages, read, capped, and `nightsWithout` (nightly runs in a row that kept nothing,
       carried from the previous beat, reset by any kept deal). A run that broke changes
       neither the shops nor `startedUtc`, so one cause is named once, by the job row.
     - **A daily row per sale shop, `sale:<shop id>`:** fails when a switched-on shop with a
       sale page kept deals in the last 7 days (its newest deal's last sight) and none in its
       last 2 nightly runs. Not for one night (X1 keeps a deal two days for that) and not for a
       shop with no deals all week (Powerhouse). It says why last night was empty (the page
       could not be read, or N cards found and none kept), never an error's text.
     - **The freshness check's shop half compares against the last sale run:** when the page
       still shows shop deals and the last completed run saw none of them, it names how many,
       the next morning. A rotating offer does not fire: a run that saw any shop deal refreshed
       the feed. One cause, one first row: a shop alone keeping nothing is the shop's row, a
       sale check that broke or did not run is the job row.
     - **The page limit is said, not changed (#438):** "Stopped at the 5-page limit; the sale
       may be longer." when a listing's last allowed page still gave new cards (both listings
       named for a shop with two); a one-page shop never says it. Counted on the beat (each
       shop's `capped`, the total, and the outcome's "N shop(s) at the page limit"), shown on
       /retailers' Save deals line and in the job's log. Whether to raise it is in
       OWNER-ACTIONS.
     - **Choices made on the owner's behalf, open to overrule:** the limit is counted on the beat
       and the shop's lines, not raised as a Home row (a daily row whose remedy is the owner's
       open choice would teach rows to be ignored); "kept deals in the last week" reads the
       deals table and "two nights" the beat; freshness judges the whole shop feed, not each
       shop; the sale check got a heartbeat of its own rather than a field on `cron-scrape`'s,
       so the one rule judges it.
     - **Unverified until after 26 Dec 03:00 GMT:** the first `sale-check` beat (agent
       read-back; Arrow expected `capped`). No shop and no live database was asked by this
       batch; the database-backed tests ran on a throwaway Postgres and in CI.

455. **AS3 shipped: Deals show what they are, and close-outs see a phone (25 Dec, PR 228, `d5f05d9`).**
     Group AS's third batch, sitting 2, at the owner's go (#452). Wave 3's MK61-01, MK61-03, UX62-01,
     MK61-05, MK61-06, MK61-07 and UX62-03.
     - **The close-out screenshot is a standing step** (`batch-verify.md`): any batch whose
       acceptance names what a person sees pictures the screen on the harness with `phoneShots()`
       (`apps/e2e/support/phone.ts`): 390 × 844, light then dark, the theme set in the app's own
       storage (the app is dark by default whatever the browser prefers), more screens by
       scrolling the app's own panel (`fullPage` stops at the viewport). The PNGs go to the
       gitignored `apps/e2e/screenshots/`, are read before close-out and said in it. Harness data
       only; a real phone stays the owner's. The fake shops serve a sale page from the scenario
       (`"sales"`), so a case seeds Deals through the app's own sale check.
     - **A deal's picture is the film's poster, else the shop's own picture, else the
       placeholder.** The shop's picture is shown whole (`object-contain`), lazily, with no
       referrer, and the placeholder if it fails. An eBay find keeps the film's poster (each is a
       film the scan was looking for). Shop titles wrap to two lines, eBay's stay at three.
     - **"3D" ends the eBay subtitle window only when what follows it is about the disc.** The
       roadmap said "when the film has no 3D release", but the app holds no record of which films
       had one, so the rule reads the listing instead: "3D" followed by a content word before any
       other format word reads on (the 24 Dec "Night of the Living Dead 3D - Re-animation" is
       refused for the 1968 film), "3D" followed by a format or edition word ends the window as
       before ("Avatar 3D Blu-ray", "Piranha 3D Blu-ray" match). A genuine 3D disc with a seller's
       word after "3D" ("Hugo 3D Martin Scorsese") is refused, as the same title without "3D"
       already is: a stated failure rather than another film priced as this one.
     - **Equal yearless namesakes stay unmatched (#151),** namesakes meaning the same title by
       `title_key` (`Strictness.TITLE`): "Underworld U.S.A." matches "Underworld" word for word
       once its initials drop, and is not a namesake. **A shop deal's link is each night's
       match,** cleared when there is none (before, a match was only ever added). The read-only
       dry run over the 312 live shop deals: **2 links clear at the next sight**, Arrow's
       "Candyman Blu-ray" (wrongly the 2021 film) and "Dressed to Kill Limited Edition 4K UHD"
       (rightly 1980, with the 1946 film also catalogued, so now unmatched as #151 prefers). This
       is the nightly job's own write under the new rule, not a hand write.
     - **The members' estimate is dated:** `/collection/value/summary` returns `checkedFrom` and
       `checkedTo` (the full answer's own), and Home says "Checked <from> – <to>" for everyone,
       from the stored prices, never a written-in string (the year added only across a year).
     - **While Wanted is empty, three surfaces say so:** "Nothing is on Wanted, so only upgrades
       are searched on eBay." on Deals and on Wanted (full access only: deals are money), and in
       the sale-season push, which then opens Deals, not Wanted. "On eBay" was added to the
       roadmap's line because the shops' sale pages are read whole: most sale deals are not
       upgrades. "Empty" means no want that is live and not paused, the eBay scan's own rule.
       Nothing was added to Wanted; whether to use it again is the owner's.
     - **Choices made on the owner's behalf, open to overrule:** the 3D rule reads the listing,
       not the film; eBay finds keep the poster; the link clears rather than keeps an old match;
       the Wanted line is full access only; Home dates the estimate for the admin too.
     - **Unverified:** the owner's phone (OWNER-ACTIONS §1e, re-opened); the 2 links clearing
       (read back after 26 Dec 03:00, if the shops still list them). The 24 Dec −61% find is not
       re-seen under the new rule, so it leaves the page at its expiry, 27 Dec 20:20; its pushes
       went on 24 Dec. No migration, no live write, no paid call; no shop, eBay or live database
       was asked by the build (live reads were read-only `live_sql`).

456. **AS10 shipped: the assistant says what happened (25 Dec, PR 229, `80708c0`).** Group AS's
     fourth batch (AI58-02 Medium, AI58-03 Low), at the owner's go (#452).
     - **A reply that drops midway is a connection failure.** `stream_turn` catches
       `httpx2.TransportError` (Anthropic's error reference: a stream that drops or stalls midway
       is the HTTP library's own error, outside `APIError`) and yields the same `error` event as
       any connection failure, so `_record_failure` writes its row: `connection error, dropped
       mid-reply: <type> …`, cost 0, not counted against the allowance. The person reads the
       existing connection sentence; the half answer that streamed is not stored, as before.
     - **The error's own type is read before the status.** `overloaded_error` says "busy, try
       again in a minute" at any status (a 529 used to say "try again shortly"); `api_error` and
       `timeout_error` say "try again shortly"; a mid-stream `rate_limit_error` is busy. Status
       rules follow for anything else, unchanged.
     - **Money limits are named, from the API's own words** (error reference and rate-limits page,
       read 25 Dec): `error_code` `enforced_spend_limit_reached` is the tier's monthly cap; 402 or
       `billing_error` is billing; a 400 whose message begins "You have reached your specified" is
       a spend limit set in the Console (it has no code); a 429 with no `retry-after` whose message
       begins "You have reached your API usage limits" is the cap when no code is sent. The person
       still reads that the admin has been told (true: the admin must act).
     - **The admin's row leads with a named cause** (a money limit or a lost connection), the
       count and status after it; other failures read as before. Home shows two lines of a row on
       a phone, and the close-out shot showed the cause cut off when it came last.
     - **The fake model** gains `drop` (first words, then `ReadError` in the SDK's library) and
       `errorEvent` rules, used by `specs/as10.spec.ts`.
     - **Choices made on the owner's behalf, open to overrule:** the drop reuses the connection
       sentence rather than a new one; a 529 now says "a minute", not "shortly"; the row leads with
       the cause only for named causes; message matching only where Anthropic sends no code.
     - **Unverified:** a real failure of these kinds in production (live: 1 error ever, the 7 Dec
       401). No migration, no live write, no paid call, no push.

457. **AS5 shipped: a member's first week (25 Dec, PR 230, `47e55ec`).** Group AS's fifth
     batch (PV59-01, UX62-02, AI58-01 Medium; AI58-05, UX62-05, UX62-06 Low), at the owner's go
     and decision 1 of #452 (disclose, not narrow).
     - **Disclosed where a diary is set up.** Setup's Welcome, its Letterboxd step, Settings'
       Watch history and a new Privacy section ("Your watch history") say "Everyone using the
       app sees what you watched and your ratings." Setup says "keep a watch history", not "your
       own". The highlights read returns no ratings and no "not rated by" names: the Top rated row
       has had no screen since AA1, so its shape stays and comes back empty for installed apps.
     - **The person page carries access** (`admin`, `full`, `member`). A member's page says
       "Members don't add copies or wants." (one line when both are empty) in place of "has added
       no copies" and "wants nothing yet". **Recent activity** for anyone but the admin is watches
       plus audit rows on `collection_items`; the admin's other housekeeping is the admin's alone.
     - **The prompt knows who is asking.** `system_prompt` takes the asker's role and adds one
       paragraph: a member has no want tool and no other way to add one (so: someone with full
       access can), and money is hidden from their tools, said as hidden, never missing. The base
       prompt drops "exactly two people" and the owners' names ("a small group of friends"), tells
       the model to offer only what its tools can do, and states the allowance.
     - **The allowance is said as assistant calls**, "one question can take more than one",
       resetting at "midnight, UK time" (the person's own zone if not London), in the refusal, the
       prompt and both limits screens. It still counts calls: counting questions would need a turn
       id and a migration, and calling calls "questions" would be untrue.
     - **An empty diary is kept on the person:** migration 093 adds
       `profiles.letterboxd_read_nothing_utc` (nullable; guarded grants to `mcu_readonly` and
       `mcu_backup` in one block). A sync reading 0 entries sets it, any entries clear it, a failed
       fetch leaves it, a new username clears it. Watch history names the username to the member;
       the People screen tells the admin, never showing the username. **No backfill:** 1 member
       has a username and a 19 Dec sync that read 0; their line appears after their next weekly
       sync (the 08:00 job, 26 Dec) if it reads nothing again.
     - **The phone notice** names "Your morning reminder" first.
     - **Guards:** AK2's member walk reaches the person page and Recent activity;
       `specs/as5.spec.ts` pictures the eight screens at 390 × 844; the fake world serves
       Letterboxd's feed (empty unless a case fills it); two member asks join the canary (6 what
       it can do, 7 a want), member reads run as a member id nobody has. **The canary did not
       start:** both tries (25 Dec 11:49, 11:50) stopped before the first model call because
       `railway run --service api` passed neither `ANTHROPIC_API_KEY` nor `NEON_READONLY_URL`; $0
       spent. Its run waits for the owner (OWNER-ACTIONS, Group AS).
     - **Choices made on the owner's behalf, open to overrule:** "assistant calls", not
       "questions"; "midnight, UK time"; the allowance told to the model; the app's name kept in
       the prompt; Top rated kept as an empty shape; the keeper's feed filtered like a member's;
       the empty-diary state a column, not derived from sync rows; the disclosure on Watch history
       too; new fields default on the web for a rolling deploy.
     - **Unverified:** a member's real conversation with the model (the canary, waiting); the
       member's line on a real phone after 26 Dec 08:00. Migration 093 is live (head 093, 0 rows
       set, both roles granted, `pin_hash` still withheld). No live write; no push sent.

458. **AS6 shipped: being told, and able to leave (25 Dec, PR 231, `71e33cd`).** Group AS's
     sixth batch (PV59-03 Medium, PV59-04 Low), sitting 3, at the owner's go (#452).
     - **Remove and erase, for the admin on the People screen.** `GET /admin/people/{id}/erase`
       is the dry run: a count per table, read from the schema (every key to `profiles`, and the
       tables that cascade from those), with how many deleted rows are other people's (a trip they
       proposed takes the others' replies). It writes nothing. `POST` runs the erase in one
       transaction at the dry run's exact counts (a 16-character fingerprint of the plan; anything
       changed in between is a 409 and the screen reads again), once the admin types the person's
       name, and records one `admin_actions` row (`delete` on `profiles`): what was removed,
       per-table counts, the access, the id.
     - **By hand, first, in the same transaction:** questions to them in the diary kinds are
       deleted (the `RESTRICT` key on `assigned_reviews.assigned_to` that blocks a hand delete);
       any other question to them moves to the erasing admin; their notes to the admin and the Home
       checks keyed `person:<id>:…` are deleted; their name, where it was kept as text (loans to
       them, earlier audit entries about them or those loans), becomes "Someone who left", by
       exact value only. The rest goes by the database's own 25 CASCADE and 25 SET NULL keys. **No
       migration;** the constraints stand as they were.
     - **It refuses:** a person not paused ("Pause them first"); a disc lent to them or asked for
       (closed on Loans first, so the app still knows where each disc is); an admin, or the admin
       erasing. **Never used on live data:** each real erase is at the owner's word (0 done; the
       live dry run was counts only, read-only).
     - **Paused and removed people leave Home and the feed** through one `present()` filter
       (active and not deleted): their viewings stop counting in Most rewatched, Recently added
       keeps the copy without their name, and Recent activity drops their watches and changes.
     - **The Privacy page tells a member** what the app keeps, who sees it, where it goes (questions
       to Anthropic, whose retention is its own terms; the weekly copy, Sundays and the 1st,
       encrypted to the admin's key and listed on the public repository, newest 8 kept and none
       past 90 days, per `backup.yml` and decision 3; hand-fetch files on the admin's computer;
       Railway, Vercel, Neon) and how to leave (pause, then Remove and erase; copies age out within
       90 days). Setup's Welcome links to it; You has a "Privacy, and how to leave" row.
     - **The hand-fetch runbook** keeps the plan file `apply --plan` was given and deletes the
       intermediates once apply is read back, and the plan too when the person is erased. **The
       18 existing working copies** (two members, 12 and 6, 18–19 Dec, `.letterboxd-export/`)
       are the owner's to delete (OWNER-ACTIONS); none was deleted.
     - **Guards:** `test_erase.py` (8: the keys are the database's own, the dry run on a seeded
       person writes nothing, the blockers, never an admin, the erase at the dry run's counts with
       one audit row and the name nowhere in the log, a changed plan or an untyped name refused);
       a paused person absent from Home and the feed (API); the dialog, the Privacy sections and
       both links (web); `specs/as6.spec.ts` pictures nine views at 390 × 844 in light and dark
       and erases one seeded person on the throwaway database. The route-surface pins gained the
       two routes, the admin's alone.
     - **Choices made on the owner's behalf, open to overrule:** the audit row keeps counts, access
       and id, never the name or username; earlier audit entries' and loans' copies of the name
       become "Someone who left" rather than being deleted; notes they sent the admin are deleted,
       not anonymised; non-diary questions move to the erasing admin; pausing is required first;
       an open loan blocks; the name typed plus a plan fingerprint as the confirmation; a trip or
       night they started goes with others' replies (counted as other people's); notifications
       already sent to others are not rewritten; the Privacy page's wording, including that
       Anthropic's retention is its own; You's row worded shorter than setup's link.
     - **Unverified:** the screens on a real phone; the erase on live data (not run, by design).

459. **AS5's canary ran after its close-out, and pushes keep clear of each job's time (25 Dec).**
     Recorded when Group AS's unattended run (#452) paused after AS6 for a move to a new machine,
     with AS1, AS2, AS3, AS10, AS5 and AS6 live, AS7 skipped for its missing secret, and AS4, AS11,
     AS8 and AS9 to come in that order.
     - **The canary ran (corrects #457):** 25 Dec, 12:41 GMT, from `main` at `fb3d6d3` against a
       throwaway Postgres at head: 7 of 7 asks passed, the two member asks included, $0.0982 of the
       run's $0.25 cap. The branch's two tries had stopped before any model call because the
       script's "Needs ANTHROPIC_API_KEY and NEON_READONLY_URL" names both when either is missing.
       A presence check that printed no value showed `railway run --service api` passes
       `ANTHROPIC_API_KEY`, `TMDB_READ_TOKEN` and the live `DATABASE_URL`, but not
       `NEON_READONLY_URL`, which is not a Railway variable: on the Mac it is exported from
       `~/.mcu-secrets/neon_readonly_url` first.
     - **No push to `main` from ten minutes before a scheduled job to two minutes after it** (GMT
       01:50–02:02, 02:50–03:02, 07:50–08:02, and :10–:22 past each even hour; *too short after the
       job's time, widened by #464*). A push redeploys
       every Railway job, and one whose redeploy is under way at its time is skipped: AS3's merge
       at 07:57 and docs push at 07:59 meant the 25 Dec 08:00 job never ran (two cron-reminders
       deployments with no log line). AS1's watcher found it and pushed the admin once at 10:21.
     - **Why:** the first is a fact the records had wrong, and would have spent the canary's ~$0.10
       twice; the second is the cheapest guard against a skip only the watcher's 26 hours catch.
     - **Still open:** the script naming only the missing variable, and the window written into
       `phase-closeout.md` (small follow-ups); re-running the 25 Dec 08:00 job is the owner's.

460. **AS4: a shop percentage only against a price the app has seen (27 Dec).** MK61-02, by decision
     4 of #452; extends AG6 (#399) from eBay finds to shops. `5e68831`, PR 232.
     - **What was wrong:** every shop "was" was struck through, badged green and sorted on. All of
       Arrow's are its recommended retail price, and two of the four live deals whose earlier prices
       the app held were at the shop's everyday price.
     - **Now, on a shop's card:** a struck price and a percentage only when the app itself saw a
       higher price at that shop and address in the last 28 days ("The app saw it here at £20.00 on
       24 Dec."). An RRP is said as "RRP £x"; any other earlier price as "the shop says was £x";
       neither has a strike or a badge. A price unchanged for 28 days says "At this price since
       <date>". A listing's multibuy is named with each disc's share ("Multibuy: 3 for £45, £15.00
       each."). The order and the "10% or more" filters use backed percentages only, eBay's too.
     - **One new table, `sale_prices` (migration 094, guarded grants to both roles):** one row a
       night per shop and sale address, written by the 03:00 sale check. The migration writes no
       rows and nothing is backfilled, so no badge can appear before a price falls after 28 Dec.
     - **Why the app's own sightings:** the alternatives were trusting the shop's claim (the
       finding) or no badge on any shop deal (the owner's other choice in #452), which would hide
       the real drops as well.
     - **Choices made on the owner's behalf, open to overrule:**
       - **Every card whose price passes its checks is written down, not only the deals kept:** a
         disc at full price tonight is what makes a drop next week provable. Cards that name no
         disc format or fail a check are not.
       - **Rows are kept 28 days** (about 350 a night, 10,000 rows, 3.2 MB by the dry run). Each row
         carries the day its price began, so "At this price since" outlives the rows before it.
       - **A disc unread for more than 7 days starts its run again.** Arrow's discs move on and off
         the five pages read (#438), and a shop can refuse a night.
       - **"Seen" is this table and the price check's own rows** (`price_checks`) for the same
         address, with the collection path and search parameters dropped. Its rolled-up history has
         no address and is at least 90 days old, so it is not used.
       - **The percentage is against the most recent higher price**, not the month's highest and
         never the shop's larger claim, and is held to the 3%–95% bounds a shop's own "was" is. A
         higher price read after the deal was last seen does not count.
       - **The first price of a day stands;** an address read at two prices in one run is left out.
       - **An RRP is known by the stored selector the price is read with** (it names "rrp"), so no
         shop's settings change and `apply-built-ins` is not needed.
       - **The multibuy comes from the listing page's own heading or breadcrumb that night**, never
         a banner or a menu (101 Films' menu says "2 for £10" on every page). None, or two that
         disagree, gives no label.
       - **Deals with no backed percentage follow the backed ones:** newest first seen, then
         cheapest, then by title.
       - **The count says "60 of 287 deals"** when the page holds fewer than there are.
     - **Unchanged:** eBay finds' labels (#399); pushes, which are eBay finds only; the assistant,
       which reads none of these fields, so no canary was due (#418).
     - **Deploys a few minutes apart:** the new web shows an older API's shop deals with a price
       alone, and an older web gets no "was" or percentage it could strike.
     - **Tests whose expectations this decision changed, three:** `test_deal_pushes.py`
       `test_the_deals_page_shows_a_percentage_only_when_backed` (a shop's stored percentage is no
       longer backed); `test_deals_scrape_api.py`
       `test_saving_skips_what_is_owned_keeps_an_upgrade_and_does_not_duplicate` (Spectre's 47% is
       now "RRP £33.99", Dog Soldiers' £24.99 the shop's word; the stored figures are still
       asserted); the shop fixture in `DealsPage.test.tsx` (its struck price now carries the day the
       app saw it).
     - **Guards:** `test_as4_prices_seen.py`; eleven rules were each broken in turn and each failed
       a test (the badge rule fails four). `specs/as4.spec.ts` runs the sale check as two nights
       and pictures each label at 390 × 844 in both themes.
     - **Dry run on a copy of live's shop rows (27 Dec, read-only):** 271 shop deals: 119 "RRP" (all
       Arrow), 152 "the shop says was" (101 Films 151, Second Sight 1), 0 badges, 0 "At this price
       since" (the first can be 25 Jan). 16 eBay finds as before, 11 of them backed.
     - **Not proven:** the first night's rows (read back after 28 Dec 03:00); Arrow's multibuy on its
       live page, whose words were captured on 22 Dec but not the markup round them, so the test
       uses the same platform's captured breadcrumb; the page on a real phone.
     - **Found, not changed:** Deals sends its first 60 with no way to the rest but the filters, and
       the same limit holds inside a filter: 101 Films alone has 151. It was so before AS4.

461. **AS11: a live write run by hand goes through one audited wrapper, and backups are kept by kind
     (27 Dec).** DS57-04 and DS57-05, approved in #452. `0e56347`, PR 233.
     - **What was wrong:** of five live writes run by hand on 23 and 24 Dec, two left an audit row;
       the backup check, the hash and the exact counts were habits, written afresh in each script.
       The backups kept the newest 8 of any kind, so runs by hand before live writes had pushed out
       scheduled copies and they reached back 23 days.
     - **Now:** a batch hands `services/live_write.py` a step: a name, a sentence, how to read the
       rows it would change, how to write them. The wrapper owns the dry run, the hash, every
       refusal, the one transaction, the check afterwards and the audit row. A step is a module in
       `src/live_steps`, found by its name; adding one changes nothing else. The procedure is
       `docs/agent-commands/live-write.md`.
     - **Rejected:** another settling script a batch, copied from the last (#407, #439), which is how
       two of five came to be audited; and a dry run that writes and rolls back, which gives exact
       values but needs a read-write connection to live only to look.
     - **Choices made on the owner's behalf, open to overrule:**
       - **A backup covers a write for 24 hours.** One by hand takes two minutes, and at most one
         night's jobs have written since. It is judged by the `backup` heartbeat (`ok`, no failures,
         not in the future) and the database's own clock. A failed run hides the good one before it:
         the heartbeat holds one row.
       - **The snapshot is the dry run's own file:** every planned row's values before and after.
         Apply checks its digest, its step and that it is of the very rows live holds, and puts its
         name and SHA-256 on the audit row. The same plan saves the same bytes anywhere. It is kept on
         the Mac, outside the repository, 90 days; the container's disk goes at the next deploy.
       - **The hash** is over the step's name and each row's table, key, and changed values before and
         after, in an order of its own. A value that is the moment of the run is written "(when
         applied)" and a new row's random id is left out, since neither can be known in a dry run.
       - **The transaction is REPEATABLE READ, with one advisory lock:** a second live write at once is
         refused, and so is a planned row anybody changed since it was read. **The same plan is never
         applied twice,** even if its rows are put back: the audit row's hash says so.
       - **After writing it asks Postgres which rows the transaction wrote** and refuses one the plan
         does not name. A table written as a consequence (a disc's film, by a trigger) is named by the
         step in `also`.
       - **The app's own code can be a step as it stands** (`Step.through_the_app`): the dry run runs it
         on a session that sends nothing. Made for AS9's review films.
       - **Putting back is built in** (`--put-back`), a live write like any other. It refuses when a row
         has changed since.
       - **Only deployed code may apply** (it needs Railway's commit), and only the one active profile
         with the admin role is the actor. No step may plan a credential or an audit row.
       - **The audit row's `target_table` is `live_writes`,** so one filter lists them all and Recent
         activity shows them to the admin alone. Its keys are named so the Audit log shows them in a
         reading order: Postgres keeps a JSON object's keys shortest first.
       - **The CI guard counts opening the database, not writing to it:** a write can hide in any
         service. Every command that opens it is a scheduled job, the wrapper, or named in the test:
         14 finished one-offs, 5 standing commands, 2 that only read. It cannot see code typed into a
         shell or Neon's editor, a route called by hand, or a scheduled job run early (#442, #443).
         The finished scripts were left as they are.
       - **Backups:** the kind is the event of the run that made the copy. A copy of unknown kind is
         kept, named and not counted; the run's own copy is never deleted; a list that is empty, or
         lacks that copy, deletes nothing; one that fails also fails the step, as a refused delete
         did before.
       - **Both schedules count as scheduled,** as approved, so 8 copies reach back five to seven
         weeks, six and a half on average before the next run, not eight; the full eight are held from
         17 Jan. 10 would reach about eight weeks (OWNER-ACTIONS).
       - **The Privacy page's "Only the newest 8 copies are kept" became untrue** and now says up to 3
         more made by hand. "Usually within two months, and 90 days at the latest" and the erase
         dialog's "within 90 days" are still true.
     - **Tests whose expectations this decision changed, two:** `PrivacyPage.test.tsx` and
       `specs/as6.spec.ts`, each the one sentence above.
     - **Guards:** `test_live_write.py`, `test_backup_keep.py`, `test_live_writes_go_one_way.py`. 65
       rules were each broken in turn; four failed nothing at first and were given a case.
     - **Proved read-only on the real list (27 Dec):** the run on 1 Jan would delete one copy, 11 Dec's
       by hand; the old rule would have deleted 6 Dec's scheduled one.
     - **Not proven:** the keep-by-kind step on a runner; the wrapper against the live database, its
       read-only dry run from the Mac and its apply inside the container included (both were run on a
       throwaway Postgres, the dry run as a read-only role). *Both proven later that day, #464.*
     - **Still open:** the line `AGENTS.md` should gain (that file was not to be edited in this run);
       `refresh_completion_sets` still writes by itself, so a refresh the owner approves at counts
       should be made a step (AS8).
462. **AS8: an owned film never leaves a completion set without a word, a format change forgets the
     disc page, and a box whose labels disagree shows none (27 Dec).** CT60-01, CT60-03, CT60-05 and
     CR56-02, with decisions 6 and 8 of #452. `87e0bc6`, PR 234.
     - **What was wrong with the sets (decision 8's first step, 27 Dec, TMDB reads only):** the shorts
       filter took all 7 memberships. The refresh asked TMDB for a person's films of 1 to 40 minutes
       and dropped whatever it listed. For all seven people it lists *North by Northwest* (137
       minutes), *The 15:17 to Paris* (94), *The Bridge on the River Kwai* (162), *The Departed* (151)
       and *The Treasure of the Sierra Madre* (126), though each film's own record is right. In those
       7 sets it took 23 credits (21 films): the 7, *Stillwater* (139 minutes, not owned), and 15
       that nobody owns and are taken to be shorts.
     - **Sets now:** that list nominates. A nominated film that would otherwise be a member leaves only
       when its own record says 40 minutes or less: the length the catalogue stores, else one read of
       the film. Each rule that leaves an **owned** film out has a name (credited for another job,
       billed below ten, as themselves, a video, undated, unrated, a short, or no longer on TMDB's
       list), kept in the set's metadata and said by the route, Completion and the script. **A check**
       names an owned film whose own stored credits put it in a set that lacks it, with no reason
       recorded, in the refresh and at 08:00.
     - **Rejected for the sets:** a vote threshold on the shorts list (*Stillwater*'s 1,540 votes and a
       real short's hundreds are a guess apart), and dropping the filter (#448's shorts come back).
     - **Format now:** an edit that changes what a copy is looked up as (4K, else Blu-ray, else
       nothing) takes everything its page gave and deletes its lookup in the same transaction, so the
       next nightly batch searches it as never searched. A batch already at work drops a disc whose
       format changed under it. **The doors:** only `PUT /collection/{id}` writes a format on a copy
       that exists: the edit form, "Mark damaged" and an edit replayed after being offline all send
       it. Adding makes a new copy; moving, restoring, "This copy is another film", the assistant
       and the sheet's import change none. A test fails if another place starts to.
     - **Boxes now:** whenever a page's label is stored on a disc in a box, the whole box is judged. If
       its labels disagree none shows one. A box whose paged discs carry no label was cleared, and
       stays cleared, so no new column.
     - **Titles now:** the specs queue's key is the shared fold with the article kept. The guard reads
       the source's syntax for a title lower-cased or two titles compared with `==`.
     - **Choices made on the owner's behalf, open to overrule:**
       - **A film whose length TMDB does not know stays in the set.** A short that should not count is
         on the page to mark "Doesn't count"; a film left out by mistake is nowhere. A length that
         cannot be read leaves that set as it was, with an error naming it, as a failed list did.
       - **The check is one row and one push however many films,** naming three and what to do; the
         refresh clears it at once. It believes a recorded reason, except "a short" of a film whose
         own length says otherwise. Low billing and other jobs are counted, not listed.
       - **A second daily row names copies showing another format's page.** The roadmap's guard table
         asks for it. It reads and never writes: a nightly sweep would have rewritten the three known
         copies without the owner's word. A page a person chose is left alone.
       - **A change to DVD or download loses the page and waits for nothing;** changed back, it is
         looked up again. A page a person confirmed and a "No UK page" are forgotten too: both were
         about the old format. The order of formats, or a DVD beside the Blu-ray, changes nothing.
       - **An edition typed in the same edit stays;** one the page gave goes, though the form sends it
         back unchanged. The History line says which page went. A review found from the page stays:
         it is of the same film.
       - **"As themselves" is a whole part of a credit** (parted by brackets, a comma, a slash or a
         spaced dash). "Archival footage" counts as "archive footage"; "archive sound" does not. Of
         live's 68,298 different stored characters 2 read differently (6 credits, none a set's).
       - **A "box" is what the disc matcher calls one:** a grouping with "box set", "collection",
         "vol" or a number. So "Criterion Collection" is one too, though it is a publisher; its discs
         all agree today. 18 boxes agree, 11 of them with a single labelled disc. The follow-through
         said 12 of 16; its count cannot be rebuilt, but leaving out the four "Criterion Collection /
         …" groupings and the two DVD notes gives 16. The 4 that disagree and their 31 labels are the
         same either way.
     - **The guard's exemptions, each named with its reason in the test:** the title typed again on the
       add form and its lock; the assistant's two exact matches; the diary import's cache; the longer
       title rule ("Rogue One: …"), which needs the colon the fold removes; words read inside a
       listing or a page title; a field compared with its own earlier value; and sort orders, which
       are passed over. **It cannot see** a title under another name or handed to another file's
       function, raw SQL, `in` or sets, a pattern that is a rule of its own, or the web app.
     - **The queue, before and after the new key, on a copy of live's rows:** 160 waiting, 0 settled by
       rule with either key, 0 discs moved.
     - **Live writes, prepared and tested, none applied** (OWNER-ACTIONS; *the first two ran later
       that day at the owner's word, #464*): `as8-box-labels` 31 rows,
       `as8-format-pages` 9 rows, `as8-refresh-sets` counted in the live container. The first two were
       dry-run on a copy of live's seven tables, each equal to live's by checksum over every row.
     - **The refresh replayed on the saved answers** (7 sets; the other 33 unknown until its dry run):
       Hitchcock 54 to 55, Eastwood (director) 40 to 41, Lean 15 to 16, Huston 40 to 41, Damon 59 to
       61 (*The Departed*, *Stillwater*), Bogart 73 to 75 (*Sierra Madre*, and a 2018 Audrey Hepburn
       documentary TMDB newly bills him in), Guinness 53 to 53 (*Kwai* in; *Little Lord Fauntleroy*
       out, which TMDB no longer dates). Lean's set read complete at 15 of 15; it will at 16 of 16.
     - **Tests whose expectations changed: none.** The refresh's fake TMDB gained a film's own record.
     - **Guards:** `test_completion_members.py`, `test_completion_sets.py`, `test_format_change.py`,
       `test_box_labels.py`, `test_titles_compared_in_one_place.py`, `test_as8_live_steps.py`,
       `specs/as8.spec.ts`. Each new rule was broken in turn; 86 breaks, 8 failed nothing at first and
       were given a case.
     - **Not proven:** the refresh against real TMDB, its time included (about 22 seconds before; up to
       two more reads a set, so perhaps twice that); a real re-search of the 3 copies; the steps
       against the live database.
     - **Not covered:** a disc moved into or out of a box by editing its grouping, until a page's label
       is next stored there; labels do not come back if the disagreeing disc leaves. A page being
       searched for (not read) in the second an edit lands can still be stored under the old format;
       the daily row would name it.
463. **AS9: a cinema listing finds its film by its title, or joins the one film another cinema shows
     under its name; Vue's showings after midnight are kept (27 Dec).** CT60-02 and CT60-04, with
     decision 7 of #452. `5d24d7b`, PR 235. **Amends #327 and #342**, which said a listing never joins
     a linked film on the title alone.
     - **Titles now:** "The IMAX Experience" and "(IMAX)" at the end, and a studio's possessive at the
       start, are not the film's name. **A film really called that is still found:** the title as
       listed is searched and matched first ("Disney's The Kid"), and the cleaned one only when no
       film has that name: one more TMDB request, for those few. "(IMAX)" is never a film's own
       words, so it has no first try. The showing says IMAX as its format when only the title did.
     - **The trap in it:** "no film with this title" is kept for a week, so the new rules would have
       changed nothing until 31 Dec. A lookup now records what it asked, and is asked again when the
       title asks something else.
     - **What else reads the title:** the review list's key (a studio's name makes it another
       question), the run label (unchanged) and the digest (a listing that finds a film already
       showing announces nothing). Of live's 1,265 titles 10 read differently, 6 of them only in now
       saying IMAX. "Climax" was read as "Cl": a decoration now starts a word.
     - **The join, once, in the refresh:** after every cinema is stored and before the digest reads, in
       a transaction of its own, so a fault leaves the programme as it was and is named on the daily
       check's cinema row. The reason is kept on the listing in plain words, and the run's report says
       what joined, stayed, parted or was held apart, and why.
     - **It needs all of:** TMDB asked and no film of the title (never one in review, in conflict, an
       event, or not looked up yet); an identified film at another cinema with that title, or that
       title and then a colon; showings to come no more than 7 days apart; no other such film; no
       year, director or running time from the cinema against it; no reissue label.
     - **"Dune" never joins "Dune: Part Three".** The match before a colon needs three things more: the
       film within 16 weeks of its first UK release, no number after the colon, and the listing's own
       cinema not listing the full title too. A listing's own title is never cut at a colon.
     - **How a join ends:** when the listing's own lookup finds a film or two, when its title or facts
       change, or when a second film comes to match. **It stays** when the other cinema stops showing
       the film, since what the film is has not changed.
     - **Vue now:** a showing on the next day before 05:00 is kept under its real date. The answer still
       speaks only for the day asked, so the next day's other showings are never marked withdrawn by
       it. One at 05:00 or later, or on another day, is still an error and still makes the run
       `partial`. Vue's end time has no offset: inside the hour the clocks repeat it is left out, where
       before the showing was lost.
     - **The review list is counted:** `review:cinema-films`, one row and at most one push however many
       films, naming the oldest, worked out again whenever Home is read. It stands only on the
       admin's Home, as an App row, so nothing was added to Needs you's own list.
     - **Rejected:** joining on the cleaned title alone (a rerun of an older film would become the new
       one); joining at read time (four readers, four chances to disagree); cutting every possessive
       ("Bram Stoker's Dracula" is a film's name); adding the next day to Vue's days read.
     - **Choices made on the owner's behalf, open to overrule:**
       - **The studios:** Disney, Walt Disney, Disney/Pixar, Pixar, Marvel, Marvel Studios, DreamWorks and
         DreamWorks Animation. A person's possessive stays: it is part of the name on TMDB, and tells
         the film from its namesakes.
       - **7 days apart** at most between the two cinemas' showings: one lists a week, another a
         fortnight, so a film opening at both can show no day in common.
       - **A joined listing never vouches for another,** and a join already made is kept if its own
         cinema later lists the full title too.
       - **05:00 for Vue's cut-off:** two hours past the 03:00 at which Everyman's and Cineworld's own
         listings turn over, and before any cinema opens.
       - **"Waited" counts from the app's first sight of a showing,** from the digest's record too,
         since showings are deleted a month after they end. So the oldest is *The Snowman and the
         Snowdog*, 10 Nov, not *The Cat in the Hat*, 21 Nov, as the review had it.
       - **The settling rules are not in the 08:00 job.** They were approved for one list at one count.
     - **The live write, prepared and tested, not applied** (OWNER-ACTIONS): `as9-review-films`, each
       film settled as the admin's tap settles it. The approved count was 9 rows; the list had moved to
       12 listings with a showing to come, on 10 cards. The rules settle 9 cards and leave *Nine to
       Five*. A card settles every listing that asks its question, so one that has ended goes with it:
       12 films and their 555 showings, past ones included. Dry-run on a copy of live's venues,
       cinema films and showings and the catalogue's ids and titles, each equal to live's by checksum.
     - **On that copy the join takes the three listings of the review and nothing else.**
     - **Tests whose expectations changed: none.** `test_a_listing_keeps_to_its_own_chain…` stands: its
       listing has not been looked up, so it still never joins.
     - **Guards:** `test_cinema_identity.py`, `test_cinema_join.py`, `test_cinema_metadata.py`,
       `test_cinema_sources.py`, `test_cinemas.py`, `test_daily_check.py`, `test_as9_review_films.py`,
       `specs/as9.spec.ts`. Each new rule was broken in turn: 99 breaks, each failing a test; 4 failed
       nothing at first and were given a case, and two conditions that decided nothing were removed.
     - **Not proven:** the first real morning (TMDB asked by the new titles, the join on live rows), and
       a real answer from Vue with a late showing: none was ever kept, only its error, so the 00:30
       fixture is made up in the shape of the recorded answer. *28 Dec, 08:02: the first morning did
       both, and the review's three listings have their film. The owner settled the waiting films by
       tap, so the live write is not needed. A late Vue showing is still unseen.*
     - **Not covered:** a listing whose name differs in any other way (a translated title, a missing
       word) stays apart, as does one no other cinema shows.

464. **The Group AS run is finished: ten batches live, and the live-write wrapper's first two real
     writes ran at the owner's word (27 Dec).** AS7 is the one batch left, waiting for its secret.
     - **The word.** Asked "Shall I clear the 31 box-set labels and the Blu-ray details on those three
       4K copies now?", the owner answered "Clear both / Clears 31 labels and three copies' details;
       leaves sets to you". That covers those two writes only: the sets' refresh stays the owner's own
       tap, and AS9's cinema films still wait (#463).
     - **What ran,** inside the live API container on `c41497e`, each after a fresh dry run from the Mac
       that gave #462's counts and hashes again, with backup run 52095815268 (10 h 31 min old) behind
       it: `as8-box-labels`, 31 rows, 21:08:32 UTC (audit entry `ce98a4ee`); `as8-format-pages`, 9
       rows, 21:09:00 UTC (`1e9d1e28`). The dry runs' files, the other way back, are kept on the Mac in
       `~/.mcu-live-writes/`.
     - **Read back:** copies 1,950 as before; labels 994 to 963, then 960; disc pages 995 to 992;
       lookups 1,296 to 1,293; search results 3,359 to 3,356. No label is left in the four boxes. The
       three copies hold no page and no lookup, so the next 02:00 disc specs run searches them as 4K.
       A second dry run of each step finds nothing to do.
     - **So #461's wrapper is proven against the live database:** the read-only dry run from the Mac,
       and the apply inside the container with its audit row. `--put-back`, and a step that calls the
       app's own code, have not been used live.
     - **Its first use found two gaps in the procedure,** now closed in `live-write.md`:
       - **A step is run by its module's name, underscores and all** (`as8_box_labels`). The commands
         #462 left in OWNER-ACTIONS spelt it with hyphens, which the wrapper refuses.
       - **A Mac that has never connected refuses Railway's server** ("Host key verification failed").
         Railway publishes no fingerprint: its docs, its DNS and its CLI were read. The key it showed,
         `SHA256:+S1xg92FrnHz6pY3bpkmh1OGtWQGNANXilPzlxA7B1g`, is the one six unrelated public
         repositories pin, so it was accepted for this run, from a file of its own and with the check
         on. **Rejected:** turning the check off; adding the key to the Mac's own list unasked.
     - **Pushes now keep ten minutes clear each side of a job's time (corrects #459,** which allowed two
       after it). Railway starts a job late: 1,107 eBay runs began a median of 152 seconds after :20 and
       at most 302; 26 disc specs runs a median of 199 seconds after 02:00 and at most 295 (read
       27 Dec). So #459's window closed before half the starts. This run's own docs push, at 22:22:32,
       kept to it; the 22:20 eBay run then began at 22:24:36 on the new deployment, by luck. The job at
       04:00 on the 1st, 2nd, 15th and 16th was in no window. Gotcha 38 has the times, and since
       28 Dec `scripts/push-window.sh` checks them before each push (`phase-closeout.md`, PR 236).
     - **The run:** 24 to 27 Dec, one batch at a time, each green on CI's seven jobs and checked on
       production. Paid model calls: $0.0982 of the $0.25 allowed (AS5's canary).

465. **`.nvmrc` says `20`, and Node commands run through `scripts/with-node.sh`, not an installed
     version's folder (27 Dec).**
     - **Why it changed.** The docs named `v20.20.2`'s folder, and `.nvmrc` pinned `20.18.0`, which
       the new Mac does not have, so `nvm use` failed there. A fresh shell has not loaded nvm.
     - **`20`, not an exact version:** any installed 20 satisfies it, as CI's `node-version: '20'`
       does. `package.json` still asks for at least 20.18.0.
     - **The script** hands the command to nvm's own `nvm-exec` with `.nvmrc`'s line, from any
       folder. With no nvm (a cloud session, on Node 22) it runs the command as it is. A named line
       that nvm has not installed fails; it never falls back to another Node.
     - **Rejected:** bare `nvm-exec` in each command, which fails where there is no nvm; `source
       nvm.sh && nvm use` in each command, longer and the same failure.
     - **Railway is the exception:** its IaC engine needs Node 22 or newer and the CLI is Homebrew's
       now, so `.railway/README.md` asks `nvm-exec` for the 24 line.
     - **Not done: an upgrade.** Node 20 ended on 30 Apr 2026 and 22 ends on 30 Apr 2027, so the
       target is 24. Vercel already builds the web on 26: `engines`' open `>=20.18.0` overrides its
       project setting of 24.x, and will take each new major (its build log, read 27 Dec).

466. **Node 24 wherever the repo sets it: `.nvmrc`, CI and `package.json` (28 Dec, supersedes #465's
     `20`).** #465's script and its rule, no installed version's folder, stand.
     - **Why.** Node 20 ended on 30 Apr 2026 and CI still tested on it, while Vercel built the live
       web on 26. 24 is supported until 30 Apr 2028.
     - **`engines.node` is `24.x`, not `>=24`:** the open range overrode Vercel's project setting of
       24.x and would take each new major. **A deploy effect:** Vercel's build moves from 26 to 24.
     - **`@types/node` is 24.19.5 everywhere in the lockfile,** not only for the browser suite: Vite
       and Vitest had kept 25.6.0 as their optional peer. Nothing else in the lockfile moved but its
       `undici-types`.
     - **Cloud sessions stay on Node 22.** pnpm warns "Unsupported engine" there and carries on. It
       refuses only with `engine-strict`, which is not set, so never set it while any machine is on
       another line. The image already has 24 at `/opt/node24/bin`, not first on `PATH`, and no
       setting picks the version (Claude Code's cloud environments page, read 28 Dec; not tried in a
       session). Bringing it to 24 is one line in the startup hook (`OWNER-ACTIONS.md`), not made
       here: the upgrade was approved with that environment left as it is.
     - **Railway's separate route is gone:** the app's own Node now runs the CLI's IaC engine, so
       `scripts/with-node.sh railway config plan` (run 28 Dec: already up to date).
     - **The bundle did not change:** built on 20 and on 24, the same 256 files of 12,253,052 bytes,
       scripts and styles 2,098,664 bytes, none differing in size plain or compressed.

467. **The shared `Poster` holds its own box: a 2:3 span that takes the caller's classes, and a picture
     that fills it (28 Dec).** Supersedes the wrapper each caller was to add (PR 241).
     - **Why.** WebKit gives a failed picture a square shape until its next source loads, whatever
       `aspect-ratio` says, so anything below a poster sized by its ratio jumped, and a tap could be
       lost. A box that is not a picture keeps its ratio.
     - **`flex`, with the picture stretched to it.** Three others were tried in WebKit and compared
       pixel by pixel. `h-full` makes the picture 2 px too tall inside a border, cutting its bottom
       edge. `absolute` makes the box positioned, so its shadow is drawn over the text below it.
       `contain: size` on the picture alone holds today, but only by the order of WebKit's own
       checks, and the phones' versions are not ours to pick.
     - **One effect on a loaded poster, 1 px.** WebKit drew a bordered poster standing directly in a
       row 1 px short once it loaded ("Which film was it?" 83, "Did you watch it?" 65); they keep 84
       and 66 now, before and after loading.
     - **The film page keeps its wrapper,** which carries its border and shadow, and the Archive's
       cards keep theirs, which hold their badges.
     - **Every film poster sized by its ratio uses it now.** Releases, the film page's recommendations
       and a set's films in Insights drew plain pictures with no placeholder, so a failed one stayed
       square. They pass `bg-transparent`: they never had the grey backing `Poster` adds, and it showed
       faintly (at most 7 levels of 255) at their rounded corners.
     - **Not covered:** a shop's own picture on Deals, which is not a film poster and moved nothing
       (STATUS gotcha 39).

468. **AS7: members are written by role in public files, and CI looks for their names in what a
     change adds (29 Dec).** DS57-03 and PV59-02, by decision 2 of #452. PR 243, `92144fa`.
     - **What changed in the records:** 11 lines of STATUS, this file and the ledger now say "one
       member" or "two members"; the fixtures of four web and shared test files use two invented
       names, and one API test a role. Every other line that matches a member's name was read: film
       people, film titles, and two chance strings in recorded eBay answers. They stay. The agent
       instructions no longer open "a private, two-person app".
     - **The guard** is `scripts/names-guard.py`, the first step of CI's first job, on every push and
       pull request. It reads the names from the repository secret `MEMBER_NAMES`, compares the change
       with where it began, and fails on a match in the added lines or in a new file's path, with the
       file and line number and never the name. A name inside an identifier counts (`wrenPhone`,
       `p-wren`: Wren is invented); one inside a longer word does not ("wrench"). The three lock
       files are not read: three letters of a checksum can spell a name.
     - **The allow-list,** `scripts/names-guard-allow.txt`, is for a name that is also an everyday
       word, a film or a film person: whole phrases, matched letter for letter. **A name alone, with
       its capital, allows nothing.** Otherwise one entry would switch the guard off for that person
       and be the next public line to name them. It starts empty, since what is already in the
       repository is not an added line.
     - **Without the secret it passes, and says that it checked nothing,** as a warning on the run's
       page. The same on a pull request from a fork, which GitHub gives no secrets. The secret is one
       command from the owner (`OWNER-ACTIONS.md`).
     - **What it cannot do.** It reports late: a name is public once it is pushed, and the history
       keeps it (no rewrite, #452). It does not read commit messages or pull request text; on 29 Dec
       none of the 242 pull requests, their comments or the commit messages held one. A nickname or a
       misspelling passes.
     - **Choices made on the owner's behalf, open to overrule:** a step in the first job, not an
       eighth job, so it answers in seconds and "seven jobs" stays true; the change as a whole, not
       each commit in it; the file and line in a public log, as the batch asked, though anyone can then
       open that line.
     - **Guards:** `test_names_guard.py`, 44 cases with invented names only: an added match fails, a
       removed line passes, an allowed word passes. Each of its rules was broken in turn, 28 breaks,
       and each failed a test. Run by hand with the real names on this change: none found.

469. **Deals reaches every deal: "Show more" asks for one longer list, not a second page (29 Dec).**
     The gap found in AS4 (#460), at the owner's word of 28 Dec. PR 244, `f0e2ea6`.
     - **Before:** the API sent its first 60 with a total, 200 at the very most, and the page had no
       way to ask for more: 60 of 288 on 29 Dec, 60 of 151 inside one shop's filter.
     - **How it works:** each tap asks for the same list 60 longer (120, 180, 240) and opens it once it
       has arrived. The button goes when nothing is left. The count line reads "120 of 288 deals".
     - **Rejected: pages, as the Archive's API has them, and a cursor.** A deal dismissed or found
       between two pages moves every later one along, so a page can repeat or skip one, and each
       dismissal would mean reading every open page again. One list cannot do either. The cost is that
       what is on show is sent again: all 288 come to about 28 KB compressed. The API read and ordered
       every live deal for each request already.
     - **No upper bound on `limit`.** Nothing beyond the live deals can be sent. The order now ends
       with the deal's id: two alike in everything had no order of their own, so a longer list was
       not certain to begin with the shorter one.
     - **The filters and the length live in the address** (`shop`, `genre`, `format`, `off`, `shown`),
       replacing the page's step in history rather than adding one. Back from a film's page finds
       them; until now both were forgotten with the page. A changed filter drops the length.
     - **The next 60 are fetched before the page opens to them,** so a failed request leaves every deal
       on show and says so by the button.
     - **A dismissal drops any list still on its way and has it read again:** one read a moment before
       the dismissal would have brought the deal back.
     - **The page does not move:** the new deals open where the button was, and the focus goes to the
       first of them, for a keyboard or a screen reader.
     - **App-wide (#372, amended):** a step in history whose address is replaced takes the place the
       reader is at. Until now a page opened from it before scrolling again came back to nowhere.
     - **The shared schema is unchanged,** because the answer's shape is: only the contract snapshot
       moved, losing "maximum 200". A web build that sends no number gets the first 60 as before.
     - **Choices made on the owner's behalf, open to overrule:** a button, not loading as you scroll;
       60 at a time, with no number on it; only Back returns to a filter, so opening Deals from the
       menu starts at the first 60 of everything.
     - **Guards:** `test_deals_show_more.py` (8), `DealsPage.more.test.tsx` (8), one in
       `ScrollMemory.test.tsx`, and `deals-more.spec.ts` in the browser. 15 deliberate breaks to the
       web side each failed a test.

470. **"Preview:" and "Open Caption" are labels, not part of a film's name (29 Dec).** Adds to #463's
     title rules, at the owner's word of 28 Dec. PR 245, `155d04e`.
     - **The two listings:** "Preview: The History of Concrete" (GFT) and "Dune: Part Three - IMAX 2D (12A)
       - Open Caption" (the Science Centre) found no film, because the whole title was searched for.
       Everyman's "Members' Preview:" was known already; this is the same label for everyone.
     - **The rule:** "Preview:" before a title, with its colon; "Open Caption", "Open Captions" or "Open
       Captioned" after one, with or without a hyphen, when a dash, a colon or brackets set it off.
       Bare words are left alone, so *The Preview Murder Mystery*, *Sneak Preview* and *The Open
       Caption* are read whole. Neither label is ever a film's own words, so unlike a studio's name
       the title as listed is not searched first.
     - **The time says "Open captions",** beside IMAX, when only its title did. The film page gives a
       cinema's titles in one "Listed as" line, which does not say which time is which, and no other
       screen shows them, so a reader could not tell the captioned showing. As #463 did for IMAX.
     - **Nothing else moved:** all 383 titles of the 1,277 live listings, read by the old rules and the
       new. Four other titles that say "Preview" still find no film ("(with Exclusive Preview)" twice,
       "(Club Vue Preview)", "IMAX Preview Screening (12A)"). Their showings are over, so they are left.
     - **How it reaches live:** no write by hand. A kept "no film with this title" records what it asked
       (#463), and these two now ask something else, so the next 08:00 job looks them up again. That is
       30 Dec's: `main` was red on the morning of 29 Dec (#471), so *The History of Concrete*'s one
       showing, that evening, had no film.
     - **Choice made on the owner's behalf, open to overrule:** the words "Open captions" on the time.
     - **Guards:** `test_cinema_identity.py` and `test_cinema_metadata.py`, and AS9's browser case now
       holds a captioned listing.

471. **The browser suite scrolls as a reader does, and asks the browser what it can do (29 Dec).** `main`
     went red on #469's merge, in WebKit only. PR 246, `927fd9e`. No app code changed, and no check was dropped.
     - **A tap just after Back.** For 400 ms the app holds the place it put back against everything but
       a wheel, a touch or a key (#372). A click scrolls to its target by itself, so that was undone
       three times, and the driver's fourth try puts a target at the top edge. The deal dismissed there
       was the first on screen, so the browser scrolled back by the one row that went and kept the
       deals below still: right for a reader, 212 px off for the case. `wheelTo` scrolls as a reader
       does, and the case now checks both positions. The 400 ms stay.
     - **WebKit with no speech engine.** On some of CI's machines no page has one: 250 of 250 on 29 Dec,
       through reloads and new windows, with the image, packages and browser build of the machines that
       do. What differs in the machine is not known; the case prints its processor, and the first two
       runs to meet it since were on AMD EPYC 9V74 and 9V45. It was 1 of the 32 browser jobs before
       that, and `main`'s red of 22 Dec. The app hides the button there, as Batch 32 meant.
       The case checks that, supplies a stand-in engine and still requires the button. *Rejected:* a
       skip, which would drop the app's half too; and a re-run, which only draws another machine.
     - **A page already left (amends #367).** eBay's stand-in page sends the person on before it has
       finished loading, and on 29 Dec CI's Chromium never said how its request ended, so the harness
       waited 15 s for a page left long before and failed the case. A document now counts as done once
       the same frame's next one is answered. The lost event did not recur on the Mac (25 runs of the
       case, 1,670 of the hop alone), so the test plays back what CI saw, and fails with CI's own
       message without the fix.

472. **Cloud sessions use Node 24, and STATUS's Now holds only what is recent (29 Dec).** Finishes
     #466 for cloud sessions, at the owner's word of 28 Dec. PR 247.
     - **Node 24 in the cloud:** the startup hook puts `/opt/node24/bin` first on `PATH` when that
       folder exists, before the pnpm install, and writes the same to `CLAUDE_ENV_FILE` so the
       session's own commands get it. Without the folder nothing changes: Node 22, and pnpm's
       "Unsupported engine" warning. *Rejected:* installing Node through nvm at each start, which
       downloads what the image already holds.
     - **Not proved from the Mac.** The hook leaves at once outside the cloud.
       `test_session_start_hook.py` runs the real script with stand-ins for every outside command, so
       it proves the order and the file, not the image. The next cloud session's `node --version`
       does.
     - **STATUS's Now:** its entries from 9 Nov to 21 Dec moved, word for word, to
       `docs/status-archive.md`, and what cited them points there. AGENTS.md has always said to
       overwrite Now; close-outs added to it instead, until it was 120 KB. An entry that leaves it now
       has a place to go (`phase-closeout.md`, step 10).
     - **The owner's Mac changed on 27 Dec** (Apple M6). WebKit runs on it, but a full-length run can
       stall on a new window's blank first page, so CI's run is still the record;
       `cryptography` is the locked version, so STATUS gotcha 28 is over.

473. **The shops' pictures are allowed by name (29 Dec).** AS3 (#455) drew a shop's own picture, but the
     web app's security header allowed images from the app and TMDB only, so every one was refused on the
     live site: 306 of 348 deals showed the placeholder. The harness sends no such header, so its case
     passed. At the owner's go, `img-src` names `www.arrowfilms.com` and `101-films-store.com`, not every
     secure site. A member's phone now loads those pictures from the two shops, without a referrer.
     Second Sight, Powerhouse and Zavvi are not allowed; `test_shop_picture_hosts.py` lists them, so a new
     sale shop needs a choice, and `shop-pictures.spec.ts` draws Deals under the header's image rule.

474. **Films are logged on Letterboxd, so the app stops asking, and movie night becomes one list
     (30 Dec).** The owner's choices, in chat. Two releases, Group AT.
     - **The morning-after "Did you watch it?" goes** (AT1), for movie nights and cinema trips:
       the question, its answers, and the diary entries and stars it wrote. Viewings already logged
       stay, as do the columns and tables behind them: nothing is dropped. Manual logging from a
       film's page is untouched. Supersedes the asking in #427, #430 and #434. A settled night
       still closes itself at six the next morning.
     - **Adding a film to a night stays on the film's page** (AT1), saying which night took it,
       with a link there.
     - **Next, one big list** (AT2): everybody adds any film to it, adding one already there is an
       upvote, and the ten dealt films are only for inspiration. Matching, "I'm done" and the
       closest films go; anyone going can make the final pick; upvotes are shown by name; and a
       person's upvote clears when the film next appears in their diary. *Rejected:* keeping
       matching as an optional tie-break.

475. **Every movie night has its own list, watchlists are separate, and a night ends by its date
     (30 Dec).** The owner's choices, in chat, after using #474's one shared list. Two releases,
     Group AU.
     - **Every night closes at six the morning after its date** (AU1), or after the day it was
       started when it was for that night. Supersedes the two days of #355 and #422 for a night
       with no film chosen.
     - **One list per movie night** (AU2). The list every night shared (#474) goes; its films become
       a watchlist for the people on it. A film's page names the night it adds to, and asks which
       when several are coming.
     - **Past nights can be opened and copied to a new date** (AU2), with their people, films and
       upvotes.
     - **Watchlists** (AU2): one or more other people, seen only by those on them; anyone on one
       adds and removes films, and whoever made it chooses the people. A night shows each as an
       expandable section to add films from. *Rejected:* keeping one shared list and filtering it
       by night, which is what was read as two lists.

476. **A copied night brings its films, not its upvotes (30 Dec).** The owner's word, on seeing #475's
     choice to keep them: who fancied a film last time says nothing about this time. A copied film
     shows "No upvotes yet" and stays on the new night until someone upvotes and watches it; one
     already watched since the old night does not come across. Migration 097 adds
     `movie_list_films.carried_over`. *Rejected:* giving whoever copies an upvote on every film,
     which needs no migration and says something they did not.

477. **Copying a past night, the films are chosen (30 Dec).** The owner's word: some or all. Every
     film that can come is listed ticked, with "Select none" and "Select all", so bringing them all
     stays one press. `GET /movie-night/{id}/copy` names them, so one watched since is never offered.
     No migration.

478. **A listing's year is read wherever it stands (31 Dec, AV1). Amends #258.** On 30 Dec the 2005 *Mr.
     & Mrs. Smith* was pushed as the 1941 film: its year came after the rating and two actors, and #258
     reads a year only straight after the title.
     - **Any year after the title counts now,** and the listing is refused when none is within a year of
       the film's. A year beside an edition or release word is still the disc's ("Steelbook 2018"),
       unless that format was not sold yet, when it can only be a film's. A series is exempt: its box
       carries its last season's year.
     - **What it costs.** Of the 234 captured listings the old rules accepted (148 *Blade Runner 2049*, 86
       *Jaws*), it refuses two: a *Jaws 3-D* they had wrongly passed, and one right disc, "Jaws Blu-ray
       Roy Scheider (2014)", which is written exactly as the wrong one was. A stated failure rather than
       another film's price, as the matcher always trades.
     - **The review's own figure was wrong.** It said the rule was tried on 1,080 stored finds. An
       expired find keeps the film's title, not the listing's (#258), so 12 of those could test it.
     - **A person's price target passes the film's year too;** it never had. The bid trial still does not.
     - **Not measured on a live search:** the used prices and valuations keep no titles.

479. **Movie night's loose ends: what a copy brings, when a night is past, and leaving a watchlist
     (31 Dec, AV2).** The 31 Dec delta review's four findings, on the owner's go. No migration.
     - **A copy leaves out the film the night came to,** the one settled on or, on an older night, the
       one everybody agreed on. The diary rule (#476) missed it whenever nobody had logged it yet. A
       night that was called off never had its film, so that one comes.
     - **A copied film nobody has upvoted can be taken off, by anybody on the night.** Any other film
       still goes with its last upvote, so nobody removes what somebody else wants.
     - **A night from before nights had lists (#475) is read from its old cards:** what people put
       forward, each as that person's upvote, as migration 095 read them. What the app dealt is
       nobody's and is left out. Read, never written back.
     - **A planned night is past at six the morning after, on the phone as on the server** (#475). The
       phone filed nights by the calendar day, so a night still running was "past" from midnight and a
       film's page could not add to it. Before six, "Pick a date" begins at that same evening.
     - **Anybody can leave a watchlist,** and what they added stays. If its maker leaves or is erased,
       whoever has been on it longest takes over, people who are paused last; the last one out deletes it.
     - **Being added is a line on Home, never a push,** and not in the morning's summary, until the
       watchlist is opened. It is kept as one row in the person's own notifications, written as "shown on
       Home" and never queued. That row's date is also how long they have been on it: whoever has none
       was there from the start. *Rejected:* a joined date and a seen date on `watchlist_members`, which
       is tidier and needs a migration the owner had been told this batch would not have.

480. **The names guard counts an everyday word only where it is written as a name (31 Dec, AV3). Amends
     #468.** One member's first name is also an ordinary word, on hundreds of lines of code. Given it, the
     guard would have failed nearly every change, so it could not be given every name.
     - **The guard holds a list of about 130 first names that are everyday words** ("Will", "Grace",
       "Rose"). One of those counts only with its capital and standing alone: "asked Will" fails; "will",
       "WILL", "willRun" and "Will_run" pass. Every other name is found as before, in any letters.
     - **The list is of the language, not of the members,** as the file is public: it says nothing about
       who is here. *Rejected:* marking the name in the secret, which one wrong paste undoes, and an
       allow-list entry, which would point at the person.
     - **What it misses:** that name in small letters, or inside an identifier. **What still fails
       wrongly:** the word with its capital, at the start of a sentence or in a film's title; its whole
       phrase then goes in the allow-list.
     - A path is printed whole unless it really holds a name: taking letters out of a longer word told the
       name it was hiding.
     - **Tried by hand with every member's real name** over all 32,161 lines added since 24 Dec: none
       found, where the old rule stopped on 49.

481. **The movie night tab is drawn from the top down, each part once what is above it has answered
     (31 Dec).** The owner's word: stop "Plan a night" moving as the page loads. It was drawn at once,
     and the nights then arrived above it: 147 px on a phone, where a tap in that instant missed it or
     opened a night (it failed a Firefox case on `main`, gotcha 39's kind).
     - **The nights first, then "Plan a night", then watchlists and past nights** when the watchlists
       are in. Both are asked for at once, and a slow watchlists read never holds up planning a night. A
       read that fails counts as answered. This is Home's rule (#338).
     - **What it costs:** "Plan a night" is not there until the nights are, where it used to be tappable
       at once. Its form needed that same read to say who can be asked.
     - *Rejected:* the button above the nights, which never waits, because what is coming up leads (#422);
       and an empty space held for a night, which is wrong for none or for two.
     - **Still moves:** a night somebody else plans while the tab is open, and the cinema view, where
       "Your trips" arrives above the programme.

482. **The cinema view is drawn from the top down too (1 Jan).** The owner's word: fix it as the home
     view was (#481). "Your trips" arrived above the programme and pushed it down 197 px on a phone;
     "Past trips", at the foot, moved about 1,000 px as the programme arrived. Both in Chromium and WebKit.
     - **The trips, then the programme, then the past trips.** Both reads start at once, so the view hands
       the programme in to the part that draws it. A read that fails counts as answered, and the trips'
       error now stays on the page while they are read again.
     - **What it costs:** a slow trips read holds the programme back, where it used to be drawn first.
     - *Rejected:* "Your trips" under the programme, which never waits, because they lead the view (#449).
     - **Still moves:** a trip somebody else proposes while the view is open; and, after the programme
       could not be read at all, coming back to the app reads it again and redraws that part.
