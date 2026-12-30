from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Any

import sentry_sdk
import structlog
from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import JSONResponse
from sentry_sdk.integrations.fastapi import FastApiIntegration
from sentry_sdk.integrations.sqlalchemy import SqlalchemyIntegration
from sentry_sdk.types import Event, Hint
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

from src.config import Environment, ProcessRole, docs_urls, settings
from src.database import AsyncSessionLocal
from src.logging_config import configure_logging
from src.member_view import MemberMoneyFilter
from src.middleware import (
    CorrelationIdMiddleware,
    SecurityHeadersMiddleware,
    UnhandledErrorMiddleware,
)
from src.rate_limit import limiter
from src.routers import (
    ai,
    assigned_reviews,
    attention,
    auth,
    barcode,
    box_sets,
    brand,
    calendar,
    cinema_trips,
    cinemas,
    collection,
    deals,
    discovery,
    ebay,
    ebay_account,
    ebay_watch,
    export,
    health,
    highlights,
    identify,
    insights,
    lucky,
    memories,
    movie_list,
    movie_night,
    movies,
    navigation,
    needs_you,
    notifications,
    people,
    people_admin,
    photos,
    profile_photos,
    scraping,
    smart_collections,
    specs,
    stats,
    trash,
    valuation,
    wanted,
    watch_history,
    watch_log,
    watchlists,
)
from src.services import heartbeat
from src.tmdb.client import TMDB_DID_NOT_ANSWER, TMDBRefused

log: structlog.stdlib.BoundLogger = structlog.get_logger(__name__)

# **The web server never starts as a job** (`DECISIONS.md` #204). A job may run without the
# session secrets, because it signs nothing; this process signs every session, and would
# sign them with an empty key.
if settings.process_role != ProcessRole.web:
    raise RuntimeError(
        "src.main is the web server and must run with PROCESS_ROLE=web, "
        f"not {settings.process_role.value}."
    )

configure_logging(settings.log_level)


def _scrub_pii(event: Event, _hint: Hint) -> Event | None:
    """Remove account display identifiers before an event leaves the process."""
    user: Any = event.get("user")
    if isinstance(user, dict):
        user.pop("display_name", None)
        user.pop("username", None)
        user.pop("email", None)
    return event


if settings.sentry_dsn_backend:
    sentry_sdk.init(
        dsn=settings.sentry_dsn_backend,
        environment=settings.environment,
        integrations=[FastApiIntegration(), SqlalchemyIntegration()],
        send_default_pii=False,
        before_send=_scrub_pii,
        traces_sample_rate=0.05 if settings.environment == Environment.production else 0.0,
    )

_docs = docs_urls(settings.environment)


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    """At boot, record the API's readiness for the daily check (Batch X2).

    Push, the assistant and eBay depend on variables only this process holds, and the check
    runs in the reminders job, which holds none of them. A boot that cannot reach the
    database still starts: readiness says so, and the beat is skipped.
    """
    try:
        async with AsyncSessionLocal() as db:
            await heartbeat.beat(db, heartbeat.API, "booted", detail=health.readiness_fields())
    except Exception:  # noqa: BLE001 - see the docstring
        log.warning("boot_heartbeat_failed", exc_info=True)
    yield


app = FastAPI(
    lifespan=lifespan,
    title="MCU API",
    description="Mark's Cinematic Universe API",
    version="0.1.0",
    docs_url=_docs["docs_url"],
    redoc_url=_docs["redoc_url"],
    openapi_url=_docs["openapi_url"],
)

# slowapi reads the limiter off app.state, and its handler reads
# request.state.view_rate_limit — which src.rate_limit.enforce_durable_limit sets by
# hand so a durably-refused login answers with the same body a decorated route would.
app.state.limiter = limiter


def _rate_limit_handler(request: Request, exc: Exception) -> Response:
    """Adapter around slowapi's handler.

    slowapi types its handler as taking ``RateLimitExceeded``; Starlette's registry is
    typed as taking ``Exception``. Narrowing here rather than silencing the mismatch with
    an ignore keeps the check real — and the ``raise`` is not dead defensiveness, it is
    what makes the narrowing sound if the handler is ever registered for another type.
    """
    if not isinstance(exc, RateLimitExceeded):  # pragma: no cover - registered for one type
        raise exc
    return _rate_limit_exceeded_handler(request, exc)


app.add_exception_handler(RateLimitExceeded, _rate_limit_handler)


def _tmdb_refused_handler(_request: Request, exc: Exception) -> Response:
    """TMDB refused every try (Batch X1): a 503 in the discovery routes' words, not a 500."""
    if not isinstance(exc, TMDBRefused):  # pragma: no cover - registered for one type
        raise exc
    return JSONResponse(
        status_code=503, content={"detail": TMDB_DID_NOT_ANSWER}, headers={"Retry-After": "60"}
    )


app.add_exception_handler(TMDBRefused, _tmdb_refused_handler)

# Innermost (AJ2, #411): a member's JSON loses its money fields before GZip compresses it
# (`src/member_view.py`). Anyone else's answer passes through untouched.
app.add_middleware(MemberMoneyFilter)
# Next in (Batch X12b, UX48-07): JSON answers are compressed, the Archive's 875 kB list
# among them. Starlette leaves `text/event-stream` alone, so the assistant's and the movie
# night's streams still flush as they are written. Level 5: most of the saving, a fraction
# of level 9's time on the Archive's list.
app.add_middleware(GZipMiddleware, minimum_size=1000, compresslevel=5)
# Before CORS, so inside it: a crash answers a 500 the browser can read (Batch X8).
app.add_middleware(UnhandledErrorMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_origin],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(CorrelationIdMiddleware)
app.add_middleware(SecurityHeadersMiddleware)

app.include_router(health.router)
app.include_router(auth.router)
app.include_router(brand.router)
app.include_router(movies.router)
app.include_router(watch_log.router)
app.include_router(memories.router)
app.include_router(highlights.router)
app.include_router(collection.router)
app.include_router(box_sets.router)
app.include_router(smart_collections.router)
app.include_router(insights.router)
app.include_router(stats.router)
app.include_router(export.router)
app.include_router(trash.router)
app.include_router(navigation.router)
app.include_router(attention.router)
app.include_router(needs_you.router)
app.include_router(people.router)
app.include_router(people_admin.router)
app.include_router(assigned_reviews.router)
app.include_router(watch_history.router)
app.include_router(discovery.router)
app.include_router(calendar.router)
app.include_router(cinemas.router)
app.include_router(cinema_trips.router)
app.include_router(wanted.router)
app.include_router(scraping.router)
app.include_router(notifications.router)
app.include_router(ai.router)
app.include_router(movie_list.router)
app.include_router(watchlists.router)
app.include_router(movie_night.router)
app.include_router(lucky.router)
app.include_router(photos.router)
app.include_router(profile_photos.router)
app.include_router(specs.router)
app.include_router(ebay.router)
app.include_router(ebay_watch.router)
app.include_router(ebay_account.router)
app.include_router(barcode.router)
app.include_router(deals.router)
app.include_router(valuation.router)
app.include_router(identify.router)
