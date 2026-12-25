from unittest.mock import AsyncMock, patch

import pytest
from httpx import ASGITransport, AsyncClient

from src.main import app


def _without_outside_keys(monkeypatch: pytest.MonkeyPatch) -> None:
    """TMDB and Brave as a fresh deployment has them: unset, whatever this machine holds."""
    import src.routers.health as health_router

    for name in ("tmdb_read_token", "tmdb_api_key", "brave_search_api_key"):
        monkeypatch.setattr(health_router.settings, name, "")


@pytest.mark.asyncio
async def test_health_returns_running_commit(monkeypatch: pytest.MonkeyPatch) -> None:
    import src.routers.health as health_router

    monkeypatch.setattr(health_router.settings, "railway_git_commit_sha", "abc1234")
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "commitSha": "abc1234"}


@pytest.mark.asyncio
async def test_health_reports_unknown_commit_when_not_in_railway(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import src.routers.health as health_router

    monkeypatch.setattr(health_router.settings, "railway_git_commit_sha", None)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "commitSha": "unknown"}


@pytest.mark.asyncio
async def test_readiness_returns_ok_when_database_responds(monkeypatch: pytest.MonkeyPatch) -> None:
    _without_outside_keys(monkeypatch)
    session = AsyncMock()
    session.__aenter__ = AsyncMock(return_value=session)
    session.__aexit__ = AsyncMock(return_value=False)

    with patch("src.routers.health.AsyncSessionLocal", return_value=session):
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.get("/api/v1/health/ready")

    assert response.status_code == 200
    # `push` is "not_configured" here because the test environment holds no VAPID key,
    # which is the honest answer for it — see the dedicated tests below.
    assert response.json() == {
        "status": "ready",
        "db": "ok",
        "push": "not_configured",
        "ai": "not_configured",
        "ebay": "not_configured",
        "tmdb": "not_configured",
        "brave": "not_configured",
    }
    session.execute.assert_awaited_once()


@pytest.mark.asyncio
async def test_readiness_returns_503_when_database_is_unreachable(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _without_outside_keys(monkeypatch)
    session = AsyncMock()
    session.__aenter__ = AsyncMock(side_effect=ConnectionError("database unavailable"))
    session.__aexit__ = AsyncMock(return_value=False)

    with patch("src.routers.health.AsyncSessionLocal", return_value=session):
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.get("/api/v1/health/ready")

    assert response.status_code == 503
    assert response.json() == {
        "status": "not_ready",
        "db": "unreachable",
        "push": "not_configured",
        "ai": "not_configured",
        "ebay": "not_configured",
        "tmdb": "not_configured",
        "brave": "not_configured",
    }


def test_application_route_surface_is_exactly_as_intended() -> None:
    """Every reachable route, enumerated.

    Batch 2 asserted health was the *only* route, because nothing was meant to be
    reachable yet. Batch 3 adds authentication, so that assertion could not survive
    unchanged — it is replaced here by the stronger one rather than deleted: the full
    surface is pinned, so a route added by accident still fails this test.
    """
    assert set(app.openapi()["paths"]) == {
        "/api/v1/health",
        # AB6's single read route, explicitly approved in the #327 contract.
        "/api/v1/cinemas/programme",
        # AC3 (#335): Craig's review list for programme films the rule could not settle.
        "/api/v1/cinemas/review",
        "/api/v1/cinemas/review/{key}",
        # AC4 (#341): At the cinema, film first, and one film's every showing.
        "/api/v1/cinemas/films",
        "/api/v1/cinemas/films/{key}",
        # AC5 (#345): cinema trips, all `CurrentUser` and members only: anyone not on a trip
        # reads "Trip not found". No guests, and no reply link that works without sign-in.
        "/api/v1/cinema-trips",
        "/api/v1/cinema-trips/people",
        "/api/v1/cinema-trips/{trip_id}",
        "/api/v1/cinema-trips/{trip_id}/reply",
        "/api/v1/cinema-trips/{trip_id}/move",
        "/api/v1/cinema-trips/{trip_id}/keep",
        "/api/v1/cinema-trips/{trip_id}/invitees",
        "/api/v1/cinema-trips/{trip_id}/cancel",
        # AN1 (#430): tickets booked, the same members only.
        "/api/v1/cinema-trips/{trip_id}/tickets",
        "/api/v1/cinema-trips/{trip_id}/tickets/undo",
        # AN2 (#430): "Did you watch it?" after a trip.
        "/api/v1/cinema-trips/{trip_id}/watched",
        "/api/v1/health/ready",
        "/api/v1/auth/login",
        "/api/v1/auth/refresh",
        "/api/v1/auth/logout",
        "/api/v1/auth/me",
        "/api/v1/auth/pin",
        "/api/v1/auth/onboarding/complete",
        # AJ3 (#411): a one-time setup link, the way in for everyone the admin adds.
        "/api/v1/auth/setup/check",
        "/api/v1/auth/setup/complete",
        # AA8. The personal MARKS collage is bearer-token protected rather than a public
        # web asset; the Home page turns its bytes into an in-memory object URL.
        "/api/v1/brand/heroes/{hero}",
        # AA7: Craig approved these two private photo paths on 26 Oct.
        "/api/v1/profile-photos/me",
        "/api/v1/profile-photos/{profile_id}",
        "/api/v1/movies",
        # AA6: authenticated, read-only draw; exclusions travel in the POST body.
        "/api/v1/feeling-lucky",
        "/api/v1/movies/{movie_id}",
        "/api/v1/movies/{movie_id}/copies",
        "/api/v1/collection/facets",
        "/api/v1/watch-log",
        "/api/v1/watch-log/{entry_id}",
        # Batch 37. Both are private, caller-scoped views over watch history.
        "/api/v1/memories/on-this-day",
        "/api/v1/memories/rewatch-suggestions",
        # Batch V5. Home's Highlights, read by both people: top rated, most rewatched and most
        # valuable, in one request.
        "/api/v1/highlights",
        "/api/v1/movies/{movie_id}/candidates",
        "/api/v1/movies/{movie_id}/identify",
        "/api/v1/search",
        # Batch 7's write surface. Admin-only then; adding opened to both people with #155,
        # editing and deleting with #264.
        "/api/v1/collection",
        "/api/v1/collection/duplicate-check",
        "/api/v1/collection/{item_id}",
        # Batch Y2 (#265). Many discs moved, or put back, in one request; either person.
        "/api/v1/collection/move",
        # Batch 29 §4.2/§4.4. One endpoint for every listing transition rather than a
        # verb each — see `collection.update_listing_status` for why sold is not deleted.
        "/api/v1/collection/{item_id}/listing",
        "/api/v1/trash",
        "/api/v1/trash/{table}/{item_id}/restore",
        "/api/v1/admin/audit",
        # AJ3 (#411): the People screen, the admin's alone.
        "/api/v1/admin/people",
        "/api/v1/admin/people/{person_id}",
        "/api/v1/admin/people/{person_id}/pause",
        "/api/v1/admin/people/{person_id}/resume",
        "/api/v1/admin/people/{person_id}/reset",
        "/api/v1/admin/people/{person_id}/assistant-limits",
        # AS6 (PV59-03): Remove and erase, the admin's alone.
        "/api/v1/admin/people/{person_id}/erase",
        "/api/v1/tmdb/search",
        # Batch 12. Box sets read by either person and written by an admin; smart
        # collections read and written by their owner and nobody else.
        "/api/v1/box-sets",
        "/api/v1/box-sets/{box_set_id}",
        "/api/v1/box-sets/{box_set_id}/items",
        "/api/v1/box-sets/{box_set_id}/items/{collection_item_id}",
        "/api/v1/smart-collections",
        "/api/v1/smart-collections/{collection_id}",
        "/api/v1/smart-collections/{collection_id}/results",
        # Batch 13. Insights are readable by both; the refresh is admin-only because it
        # spends a shared TMDB budget and rewrites a table everyone reads.
        "/api/v1/insights/completion",
        "/api/v1/insights/completion/{set_id}",
        # AE3 (#355): a missing film set not to count in one set, and "Count it again".
        "/api/v1/insights/completion/{set_id}/exclusions",
        "/api/v1/insights/completion/{set_id}/exclusions/{tmdb_id}",
        "/api/v1/insights/completion/refresh",
        # Batch 14. Stats and the activity feed are readable by both people; the exports
        # are too — they carry nothing the app does not already show on screen.
        "/api/v1/collection/stats",
        "/api/v1/activity",
        # Batch X2: the daily check's problems, for Home's "Needs attention" row.
        "/api/v1/attention",
        # AG3 (UX54-02): the person's own phone, told to the person.
        "/api/v1/attention/mine",
        "/api/v1/attention/notes",
        "/api/v1/attention/notes/{note_id}",
        # AC1 (#335): Home's "Needs you", a read scoped to whoever is signed in.
        "/api/v1/needs-you",
        # AD1 (#351): explicit assigned reviews, separate from derived loan/trip jobs.
        "/api/v1/needs-you/reviews",
        "/api/v1/needs-you/reviews/proposals",
        # AG5 (MK53-03): wants whose shop listings name another film, to ask which film.
        "/api/v1/needs-you/reviews/want-proposals",
        "/api/v1/needs-you/reviews/{review_id}",
        "/api/v1/needs-you/reviews/{review_id}/answer",
        "/api/v1/needs-you/reviews/{review_id}/assignee",
        # AH2 (#401): the admin closes an answered or changed question, and reopens it.
        "/api/v1/needs-you/reviews/{review_id}/close",
        "/api/v1/needs-you/reviews/{review_id}/reopen",
        # AE9 (#355): a page for each person, read-only.
        "/api/v1/people/{profile_id}",
        "/api/v1/export/collection.csv",
        "/api/v1/export/collection.json",
        "/api/v1/export/collection.html",
        # Batch 15. `/trash/all` sits beside Batch 7's `/trash` rather than replacing it —
        # the offline queue and the existing page both call the older shape.
        "/api/v1/trash/all",
        "/api/v1/trash/{table}/{row_id}/restore-row",
        "/api/v1/trash/{table}/{row_id}/permanent",
        "/api/v1/trash/purge",
        "/api/v1/loans",
        "/api/v1/loans/{loan_id}",
        "/api/v1/loans/{loan_id}/return",
        # Batch 16. Live TMDB reads, nothing stored — streaming rights move too fast for
        # a cache to be anything but a confidently wrong answer.
        "/api/v1/movies/{movie_id}/streaming",
        "/api/v1/movies/{movie_id}/recommendations",
        "/api/v1/discover/new-releases",
        # Batch T2. Films beyond the shelf for the one search, and the card for one of
        # them. Both read TMDB live; the search keeps a streaming line for half an hour.
        "/api/v1/search/beyond",
        "/api/v1/films/tmdb/{tmdb_id}",
        # Batch 17. `/calendar.ics` is the **only** route in this application that answers
        # without a bearer token — the URL is its own credential, hashed at rest.
        "/api/v1/calendar",
        "/api/v1/calendar/month",
        "/api/v1/calendar/subscribe",
        "/api/v1/calendar.ics",
        "/api/v1/calendar/ingest",
        # Batch 18. The table four earlier batches were waiting on.
        "/api/v1/wanted",
        "/api/v1/wanted/{item_id}",
        "/api/v1/retailers",
        "/api/v1/retailers/{retailer_id}",
        "/api/v1/retailers/seed",
        # Batch 19. None of these runs on a schedule: §5.5 is Batch 20, and §5.3's
        # acceptance is a live run against real shops, which the owner performs.
        "/api/v1/scrapers/built-in",
        "/api/v1/scrapers/test",
        "/api/v1/scrapers/run",
        "/api/v1/scrapers/apply-built-ins",
        # Batch 20. `/daily` is the whole schedule — a Railway cron calls it, because #60
        # rules out an in-process timer that would double every scrape at two containers.
        # It is the one scrape endpoint whose `dryRun` defaults to **false**: a scheduled
        # job that quietly wrote nothing every night would be indistinguishable from one
        # that worked.
        "/api/v1/scrapers/daily",
        "/api/v1/scrapers/runs",
        "/api/v1/scrapers/aggregate",
        # Batch 11. Devices, preferences and the outbox are caller-scoped: there is no
        # admin view of somebody else's phone. The three jobs are admin-only because they
        # act on the whole app, and `run-reminders` is the entire scheduler — `#60` ruled
        # out an in-process timer, so a Railway cron calls this.
        "/api/v1/notifications",
        "/api/v1/notifications/vapid-key",
        "/api/v1/notifications/preferences",
        "/api/v1/notifications/subscriptions",
        # Batch X3: what the server holds for this browser, so the page can heal it.
        "/api/v1/notifications/subscriptions/status",
        "/api/v1/notifications/subscriptions/{subscription_id}",
        "/api/v1/notifications/subscriptions/{subscription_id}/test",
        "/api/v1/notifications/run-reminders",
        "/api/v1/notifications/seed-sale-seasons",
        "/api/v1/notifications/deliver",
        # Batch 30. Caller-scoped: a person's questions, usage and caps are theirs.
        # There is no admin view of the other person's — with two profiles that would
        # be a surveillance feature rather than an administrative one.
        "/api/v1/ai/ask",
        "/api/v1/ai/usage",
        "/api/v1/ai/settings",
        "/api/v1/ai/status",
        "/api/v1/ai/history",
        # Batch 31. `/tools` exists because §9.2's acceptance is a statement about what
        # a given person can do, and the honest way to check it is to ask as them.
        # `/tool-calls/{id}/resolve` is §9.4's boundary: nothing has run when it is
        # called, and the write happens there or not at all.
        "/api/v1/ai/tools",
        "/api/v1/ai/conversations",
        "/api/v1/ai/conversations/{conversation_id}",
        "/api/v1/ai/conversations/{conversation_id}/messages",
        "/api/v1/ai/tool-calls/{call_id}/resolve",
        # Batch 35. Every route is `CurrentUser`, not admin-gated: a movie night is two
        # people on a sofa, and there is no version of it where one of them may not vote.
        # `/join/{token}` is authenticated, unlike Batch 17's feed — that is a read-only
        # surface for a person with no account, and this one casts votes, which have to
        # belong to somebody.
        "/api/v1/movie-night",
        "/api/v1/movie-night/join/{invite_token}",
        "/api/v1/movie-night/{session_id}",
        "/api/v1/movie-night/{session_id}/end",
        # Batch T4. One tap sends tonight to the other person, as a push that opens it.
        "/api/v1/movie-night/{session_id}/send",
        "/api/v1/movie-night/{session_id}/candidates",
        # Batch S7. Anyone in the session, not just the creator or an admin: a movie night
        # where one person may not name a film is not one (`DECISIONS.md` #157).
        "/api/v1/movie-night/{session_id}/suggestions",
        "/api/v1/movie-night/{session_id}/votes",
        # AE10 (#355). "Log it for both of us": the match, one viewing for each person in the
        # night. Anyone in it, as with votes; logged once.
        "/api/v1/movie-night/{session_id}/log",
        # AL4 (#422). "I'm done", "Can't make it" and "Watch this tonight", each undone the same
        # way. Anyone on the night.
        "/api/v1/movie-night/{session_id}/done",
        "/api/v1/movie-night/{session_id}/cant-make-it",
        "/api/v1/movie-night/{session_id}/settle",
        # AL5 (#422). A new time for a night, from whoever started it.
        "/api/v1/movie-night/{session_id}/move",
        "/api/v1/movie-night/{session_id}/events",
        # Batch 25. Admin writes, both read — a photo of a shelf is catalogue data.
        # The bytes have their own route so a gallery is cacheable images rather than
        # a megabyte of base64 re-sent on every render.
        "/api/v1/collection/{item_id}/photos",
        "/api/v1/photos/{photo_id}",
        # Batch 23. Admin-only, and `/specs/fetch` makes live requests to a site whose
        # terms prohibit them — `DECISIONS.md` #110 is a risk acceptance the owner made,
        # so a person invokes it. **There is no un-halt route on purpose**: #110 says
        # resuming needs a new owner decision, and `DELETE /specs` is what makes the
        # acceptance reversible.
        "/api/v1/specs",
        "/api/v1/specs/state",
        "/api/v1/specs/halt",
        "/api/v1/specs/fetch",
        # Batch T7. Admin-only, all five. The queue takes Craig's choices; only the next
        # batch fetches anything, and `/backfill/run` starts one within the same budgets.
        "/api/v1/specs/backfill",
        "/api/v1/specs/backfill/run",
        "/api/v1/specs/queue",
        "/api/v1/specs/queue/{lookup_id}/accept",
        "/api/v1/specs/queue/{lookup_id}/skip",
        # Batch AI2 (#406). Admin-only: a shelf's tap, and the discs marked No UK page, with
        # the route that puts one back in the queue.
        "/api/v1/specs/queue/standard",
        "/api/v1/specs/skipped",
        "/api/v1/specs/skipped/{lookup_id}/reopen",
        # Batch T9. Admin-only, all nine. The Identify films page: what waits, a search for
        # a corrected title, Craig's five choices, and the recent list with its undo. The
        # live run itself is a command, not a route.
        "/api/v1/identify/overview",
        "/api/v1/identify/queue",
        "/api/v1/identify/films/{movie_id}/search",
        "/api/v1/identify/films/{movie_id}/identify",
        "/api/v1/identify/films/{movie_id}/set-aside",
        "/api/v1/identify/films/{movie_id}/skip",
        "/api/v1/identify/films/{movie_id}/put-back",
        "/api/v1/identify/recent",
        "/api/v1/identify/recent/{action_id}/undo",
        # Batch X9: identified films in doubt.
        "/api/v1/identify/doubts",
        "/api/v1/identify/doubts/{doubt_id}/keep",
        "/api/v1/identify/doubts/{doubt_id}/identify",
        "/api/v1/identify/copies/{item_id}/move",
        "/api/v1/collection/{item_id}/edition/confirm",
        "/api/v1/ebay/targets",
        "/api/v1/ebay/targets/listing",
        "/api/v1/ebay/targets/search",
        "/api/v1/ebay/targets/{target_id}",
        # Batch T8b. Each person's own eBay connection and lists, all `CurrentUser`.
        "/api/v1/ebay/account",
        "/api/v1/ebay/account/connect",
        "/api/v1/ebay/account/complete",
        "/api/v1/ebay/account/watching",
        "/api/v1/ebay/account/selling",
        # Batch 28's prerequisite, and the **second** unauthenticated route in this app
        # after Batch 17's `.ics` feed. *It was the third* until Batch S1 removed
        # Batch 27's `/gift/{slug}`, which sat between them. eBay holds no
        # credential of ours, so it cannot authenticate; it is safe anyway because the
        # GET hashes three values it was handed and the POST is a no-op — no database
        # session is imported in that module at all. It is also the only public route
        # with **no rate limit**, deliberately: eBay polls it and reads a 429 as an
        # outage. See `routers/ebay.py`.
        "/api/v1/ebay/account-deletion",
        # Batch 28's two, and the contrast with the line above is the point: both are
        # admin-authed and rate limited, because each spends a unit of a finite daily
        # production quota on eBay's keyset.
        # Batch 22's deals feed. `/deals/scrape` is admin-only and dry by default — it
        # hits real shops, and §5.9's acceptance run is the owner's.
        "/api/v1/deals",
        "/api/v1/deals/count",
        "/api/v1/deals/{deal_id}/dismiss",
        "/api/v1/deals/scrape",
        "/api/v1/ebay/price-estimate",
        "/api/v1/ebay/listing-url",
        # Batch T6. The total is for both people and spends nothing. `/refresh` is
        # admin-only: it spends a share of the same eBay allowance, capped per day.
        "/api/v1/collection/value",
        "/api/v1/collection/value/summary",
        "/api/v1/collection/value/refresh",
        "/api/v1/collection/value/sales/refresh",
        # Batch V6. Admin-only, both: starting a bid trial spends the same eBay share as
        # `/refresh` and saves no prices; reading its report is for Craig's pick.
        "/api/v1/collection/value/bid-trial",
        # Batch 24. Both are admin-only and structurally separate so a lookup can never
        # add or cache a guessed film. Only lookup is rate-limited: it can spend an eBay
        # quota call, while confirm is a local write after a person checks the candidate.
        "/api/v1/barcode/lookup",
        "/api/v1/barcode/confirm",
        # Batch S3. One question — which self-hiding destinations have rows behind them —
        # answered in four COUNT(*)s rather than by the sidebar fetching four full lists
        # on every page load to learn they were empty. `CurrentUser`, because every one
        # of those destinations is visible to a viewer.
        "/api/v1/nav/sections",
        # Batch S5. Caller-scoped, all three: each person has their own diary, their own
        # username and their own watch rows, so there is no admin view of somebody else's
        # viewing history. `/sync` is the manual button #156 requires because both Railway
        # crons are crashing; `letterboxd_syncs.trigger` already accepts `cron` so adding
        # one later needs no migration.
        "/api/v1/watch-history/status",
        "/api/v1/watch-history/username",
        "/api/v1/watch-history/sync",
        # AJ4 (#417). Caller-scoped too: a person's own Letterboxd export, read into memory,
        # planned in the background, and written at their tap (`/confirm`). GET shows it as
        # counts, POST uploads it, DELETE forgets it.
        "/api/v1/watch-history/import",
        "/api/v1/watch-history/import/confirm",
    }


@pytest.mark.asyncio
async def test_readiness_reports_push_as_configured_when_a_key_loads() -> None:
    """**The check the TMDB outage should have had.**

    `TMDB_READ_TOKEN` was absent from Railway for an unknown length of time behind a fully
    green gate, because nothing in the code could observe a hosting variable's absence.
    Push has the same shape, so readiness reports it.
    """
    from cryptography.hazmat.primitives.asymmetric import ec

    from src.config import settings as live_settings
    from src.services.webpush import b64url_encode

    key = ec.generate_private_key(ec.SECP256R1())
    raw = key.private_numbers().private_value.to_bytes(32, "big")

    session = AsyncMock()
    session.__aenter__ = AsyncMock(return_value=session)
    session.__aexit__ = AsyncMock(return_value=False)

    with (
        patch.object(live_settings, "vapid_private_key", b64url_encode(raw)),
        patch.object(live_settings, "vapid_subject", "mailto:owner@example.com"),
        patch("src.routers.health.AsyncSessionLocal", return_value=session),
    ):
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.get("/api/v1/health/ready")

    assert response.json()["push"] == "configured"


@pytest.mark.asyncio
async def test_readiness_distinguishes_an_unreadable_key_from_a_missing_one() -> None:
    """A malformed key passes "is the variable set?" and then fails at the first send.

    Reporting it as `invalid` rather than `configured` is the whole point: the two have
    different fixes, and only one of them is "go and set the variable".
    """
    from src.config import settings as live_settings

    session = AsyncMock()
    session.__aenter__ = AsyncMock(return_value=session)
    session.__aexit__ = AsyncMock(return_value=False)

    with (
        patch.object(live_settings, "vapid_private_key", "this-is-not-a-p256-scalar"),
        patch.object(live_settings, "vapid_subject", "mailto:owner@example.com"),
        patch("src.routers.health.AsyncSessionLocal", return_value=session),
    ):
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.get("/api/v1/health/ready")

    assert response.json()["push"] == "invalid"
    assert response.status_code == 200, "a missing notification key is not an unhealthy API"


@pytest.mark.asyncio
async def test_readiness_reports_ebay_as_configured_when_a_keyset_is_present(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Batch 28, and the third field added here for the same reason as the first two.

    `EBAY_CLIENT_ID` and `EBAY_CLIENT_SECRET` live only in Railway. Without this field the
    only way to learn they are missing is to ask for a price and read a 503 — which is
    precisely how the TMDB outage of 2026-09-09 stayed invisible for days.
    """
    import src.routers.health as health_router

    monkeypatch.setattr(health_router.settings, "ebay_client_id", "an-id")
    monkeypatch.setattr(health_router.settings, "ebay_client_secret", "a-secret")

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get("/api/v1/health/ready")

    assert response.json()["ebay"] == "configured"


@pytest.mark.asyncio
async def test_a_half_set_ebay_keyset_is_not_configured(monkeypatch: pytest.MonkeyPatch) -> None:
    """An id with no secret mints nothing. Reporting it as configured would be worse than
    reporting nothing at all."""
    import src.routers.health as health_router

    monkeypatch.setattr(health_router.settings, "ebay_client_id", "an-id")
    monkeypatch.setattr(health_router.settings, "ebay_client_secret", "")

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get("/api/v1/health/ready")

    assert response.json()["ebay"] == "not_configured"


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("setting", "field"),
    [("tmdb_read_token", "tmdb"), ("tmdb_api_key", "tmdb"), ("brave_search_api_key", "brave")],
)
async def test_readiness_reports_tmdb_and_brave(
    setting: str, field: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Batch X8 (DS44-04): the 9 Sep TMDB outage this endpoint names as its reason was
    never reported by it. Presence only; neither service is called."""
    import src.routers.health as health_router

    _without_outside_keys(monkeypatch)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        assert (await client.get("/api/v1/health/ready")).json()[field] == "not_configured"
        monkeypatch.setattr(health_router.settings, setting, "a-value")
        assert (await client.get("/api/v1/health/ready")).json()[field] == "configured"


@pytest.mark.asyncio
async def test_a_crash_answers_a_500_the_browser_can_read() -> None:
    """Batch X8 (UX48-03): a 500 without CORS headers read as "Failed to fetch", the words
    for no signal. The real middleware stack, in the real order, around a route that raises."""
    from fastapi import FastAPI
    from fastapi.middleware.cors import CORSMiddleware

    from src.middleware import SERVER_FAULT, UnhandledErrorMiddleware

    crashing = FastAPI()

    @crashing.get("/boom")
    async def boom() -> None:
        raise RuntimeError("a bug")

    crashing.add_middleware(UnhandledErrorMiddleware)
    crashing.add_middleware(CORSMiddleware, allow_origins=["https://web.example"])
    async with AsyncClient(
        transport=ASGITransport(app=crashing, raise_app_exceptions=False), base_url="http://test"
    ) as client:
        response = await client.get("/boom", headers={"Origin": "https://web.example"})

    assert response.status_code == 500
    assert response.json() == {"detail": SERVER_FAULT}
    assert response.headers["access-control-allow-origin"] == "https://web.example"


def test_the_error_middleware_sits_inside_cors() -> None:
    """Starlette lists middleware outermost first; inside CORS is what makes it work."""
    from fastapi.middleware.cors import CORSMiddleware

    from src.middleware import UnhandledErrorMiddleware

    order = [entry.cls for entry in app.user_middleware]
    assert order.index(CORSMiddleware) < order.index(UnhandledErrorMiddleware)


@pytest.mark.asyncio
async def test_loan_state_transition_requires_authentication() -> None:
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.patch(
            "/api/v1/loans/00000000-0000-0000-0000-000000000001", json={"state": "shelved"}
        )
    assert response.status_code == 401
