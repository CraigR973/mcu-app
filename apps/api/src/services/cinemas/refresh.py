"""Fenced refresh orchestration and reviewable artifacts; disabled until owner enablement."""

import asyncio
import hashlib
import time
import uuid
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import UTC, date, timedelta
from pathlib import Path
from typing import Any, Literal
from urllib.parse import urlsplit

import httpx
import structlog
from pydantic import BaseModel, ConfigDict, Field, NaiveDatetime, model_validator
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker

from src.clock import utcnow
from src.models.admin_action import AdminAction
from src.models.cinema import (
    CinemaCoverage,
    CinemaFilm,
    CinemaRefreshRun,
    CinemaScreening,
    CinemaVenue,
)
from src.models.profile import Profile, UserRole
from src.services import heartbeat
from src.services.cinema_digest.evaluate import evaluate_run, recover
from src.services.cinemas import identity
from src.services.cinemas.awaiting import awaiting_first_enable
from src.services.cinemas.collect import ADAPTER_VERSION, collect_venue, provable_days
from src.services.cinemas.domain import (
    LONDON,
    Snapshot,
    SourceError,
    days_between,
    release_category,
)
from src.services.cinemas.fetch import Budget
from src.services.cinemas.join import join_listings
from src.services.cinemas.metadata import (
    MappingPick,
    Metadata,
    enrich,
    facts_of,
    fingerprint,
    selected_rows,
    validate_picks,
)
from src.services.cinemas.store import LostLease, fence, promote, retain, unread_early_hours
from src.services.cinemas.venues import BY_SLUG, VENUES, Venue

log = structlog.get_logger(__name__)
LOCK = "SELECT pg_try_advisory_lock(864387, 6)"
UNLOCK = "SELECT pg_advisory_unlock(864387, 6)"
HEARTBEAT = heartbeat.CINEMAS


class PreparedRun(BaseModel):
    model_config = ConfigDict(extra="forbid")
    adapter_version: Literal["ab6-3"] = "ab6-3"
    prepared_utc: NaiveDatetime
    date_from: date
    date_to: date
    snapshots: dict[str, Snapshot]
    #: Every request the run made: the sites' and TMDB's, each under its own 120 (AE4).
    requests: int = Field(ge=0, le=240)
    metadata_requests: int = Field(default=0, ge=0, le=120)
    decoded_bytes: int = Field(ge=0, le=64 * 1024 * 1024)
    metadata: list[Metadata] = Field(default_factory=list, max_length=10000)
    metadata_report: dict[str, Any] = Field(default_factory=dict)

    @model_validator(mode="after")
    def validate_scope(self) -> "PreparedRun":
        if not 0 <= self.requests - self.metadata_requests <= 120:
            raise ValueError("Artifact's site requests are outside the run's 120")
        dates = set(days_between(self.date_from, self.date_to))
        if not self.snapshots or not set(self.snapshots) <= set(BY_SLUG):
            raise ValueError("Artifact contains an unknown or empty venue scope")
        if sum(len(s.rows) for s in self.snapshots.values()) > 10000:
            raise ValueError("Artifact exceeds the run row limit")
        for snapshot in self.snapshots.values():
            snapshot.validate()
            if snapshot.observed_utc is None or snapshot.observed_utc.tzinfo is not None:
                raise ValueError("Artifact must retain each source's naive-UTC observation time")
            if (
                not snapshot.observed_dates <= dates
                or not snapshot.complete_dates <= snapshot.observed_dates
            ):
                raise ValueError("Artifact dates exceed observed/requested coverage")
            if any(row.start.date() not in dates for row in snapshot.rows):
                raise ValueError("Artifact showing is outside its selected civil dates")
        rows = selected_rows(self.snapshots)
        seen = set()
        for record in self.metadata:
            key = (record.source, record.film_key)
            if (
                key in seen
                or key not in rows
                or record.fingerprint != fingerprint(rows[key])
                or record.fetched_utc > self.prepared_utc
            ):
                raise ValueError("Metadata differs from its observed source identity/scope/time")
            seen.add(key)
        return self

    @property
    def row_count(self) -> int:
        return sum(len(s.rows) for s in self.snapshots.values() if not s.failed)

    def require_all_nine(self) -> None:
        if set(self.snapshots) != set(BY_SLUG):
            raise SourceError("Initial acceptance requires all nine venues")
        for slug, snapshot in self.snapshots.items():
            if snapshot.failed or not snapshot.observed_dates:
                raise SourceError(
                    f"{slug}: source acceptance unresolved; no reduced-coverage write"
                )
            if snapshot.observed_utc is None or not (
                utcnow() - timedelta(hours=30) <= snapshot.observed_utc <= utcnow()
            ):
                raise SourceError(f"{slug}: stale/future observation; no partial artifact write")


def save_artifact(prepared: PreparedRun, path: Path) -> str:
    data = prepared.model_dump_json(indent=2).encode() + b"\n"
    if len(data) > 16 * 1024 * 1024:
        raise SourceError("Review artifact exceeds 16 MiB")
    # Never overwrite an existing reviewed artifact or follow a caller's symlink.
    with path.open("xb") as stream:
        stream.write(data)
    return hashlib.sha256(data).hexdigest()


def load_artifact(path: Path, digest: str, count: int) -> PreparedRun:
    if path.stat().st_size > 16 * 1024 * 1024:
        raise SourceError("Review artifact exceeds 16 MiB")
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != digest:
        raise SourceError("Reviewed artifact digest differs; no write")
    prepared = PreparedRun.model_validate_json(data)
    prepared.require_all_nine()
    if prepared.row_count != count:
        raise SourceError("Reviewed row count differs; no write")
    if utcnow() - prepared.prepared_utc > timedelta(hours=30) or prepared.prepared_utc > utcnow():
        raise SourceError("Review artifact is stale or future-dated; do not reset observation age")
    return prepared


async def _admin(db: AsyncSession, actor: uuid.UUID) -> None:
    role = await db.scalar(select(Profile.role).where(Profile.id == actor))
    if role != UserRole.admin:
        raise SourceError("An existing admin profile must own this audited action")


@asynccontextmanager
async def exclusive(
    engine: AsyncEngine, trigger: str | None, scope: dict[str, Any]
) -> AsyncIterator[uuid.UUID | None]:
    """Hold a dedicated session lock; dry-run takes no persistent lease/run/heartbeat."""
    factory = async_sessionmaker(engine, expire_on_commit=False)
    async with engine.connect() as connection:
        if not await connection.scalar(text(LOCK)):
            raise SourceError("Another cinema pass holds the global lock")
        await connection.commit()
        run_id: uuid.UUID | None = None
        try:
            async with factory() as db, db.begin():
                previous = await db.scalar(
                    select(CinemaRefreshRun)
                    .where(CinemaRefreshRun.status == "running")
                    .with_for_update()
                )
                if previous and previous.lease_expires_utc > utcnow():
                    raise SourceError("A live cinema refresh lease already exists")
                if trigger is not None:
                    if previous:
                        previous.status = "abandoned"
                        previous.finished_utc = utcnow()
                        await db.flush()
                    run_id = uuid.uuid4()
                    db.add(
                        CinemaRefreshRun(
                            id=run_id,
                            trigger=trigger,
                            adapter_version=ADAPTER_VERSION,
                            status="running",
                            started_utc=utcnow(),
                            heartbeat_utc=utcnow(),
                            lease_expires_utc=utcnow() + timedelta(minutes=10),
                            request_count=0,
                            bytes_received=0,
                            report=scope,
                        )
                    )
            yield run_id
        finally:
            try:
                async with asyncio.timeout(4):
                    if run_id is not None:
                        async with factory() as db, db.begin():
                            run = await db.get(CinemaRefreshRun, run_id)
                            if run and run.status == "running":
                                run.status = "failed"
                                run.finished_utc = utcnow()
                                run.report = {
                                    **run.report,
                                    "error": (
                                        "Refresh did not finish; last observations are not "
                                        "a successful refresh"
                                    ),
                                }
            finally:
                try:
                    async with asyncio.timeout(1):
                        await connection.execute(text(UNLOCK))
                        await connection.commit()
                except Exception:  # noqa: BLE001 - discard a session whose advisory lock is uncertain
                    await connection.invalidate()
                    log.warning("cinema_lock_connection_discarded")


async def prepare(
    venues: list[Venue],
    start: date,
    end: date,
    client: httpx.AsyncClient,
    *,
    token: str = "",
    cache: dict[tuple[str, str], Metadata] | None = None,
    metadata_paused: bool = False,
) -> PreparedRun:
    fetch = Budget(client)
    snapshots: dict[str, Snapshot] = {}
    metadata: list[Metadata] = []
    metadata_report: dict[str, Any] = {"status": "deadline", "requests": 0}
    try:
        # Reserve time inside the five-minute pass for atomic promotion/reporting.
        async with asyncio.timeout(240):
            for venue in venues:
                snapshot = await collect_venue(venue, start, end, fetch)
                if sum(len(s.rows) for s in snapshots.values()) + len(snapshot.rows) > 10000:
                    raise SourceError("Programme run normalised-row ceiling reached")
                snapshots[venue.slug] = snapshot
            metadata, metadata_report = await enrich(
                snapshots, fetch, "" if metadata_paused else token, cache or {}
            )
            if metadata_paused:
                metadata_report.update(status="paused", refused=True)
    except (TimeoutError, SourceError) as exc:
        for venue in venues:
            if venue.slug not in snapshots:
                snapshots[venue.slug] = Snapshot(
                    failed=True,
                    errors=[str(exc) or "Programme source deadline reached"],
                    observed_utc=utcnow(),
                )
    metadata_report["requests"] = fetch.metadata_requests
    metadata_report["successfulRequests"] = fetch.metadata_successes
    if "api.themoviedb.org" in fetch.refused:
        metadata_report["refused"] = True
    if metadata_report["status"] == "deadline":
        metadata_report["pending"] = len(selected_rows(snapshots))
    return PreparedRun(
        prepared_utc=utcnow(),
        date_from=start,
        date_to=end,
        snapshots=snapshots,
        requests=fetch.requests,
        metadata_requests=fetch.metadata_requests,
        decoded_bytes=fetch.bytes_read,
        metadata=metadata,
        metadata_report=metadata_report,
    )


def _decision(row: Any, record: Metadata) -> dict[str, Any]:
    decision = identity.identify(
        identity.read_title(row.title, row.start.date()),
        facts_of(row),
        record.identities(),
        row.start.date(),
        unread_votes=record.unread_votes,
    )
    return {
        "outcome": decision.outcome,
        "tmdbId": decision.candidate.tmdb_id if decision.candidate else None,
        "corroboration": list(decision.corroboration),
        "reason": decision.reason,
    }


def summary(prepared: PreparedRun) -> dict[str, Any]:
    categories = {"newRelease": 0, "olderFilm": 0, "unclassified": 0}
    for snapshot in prepared.snapshots.values():
        if not snapshot.failed:
            for row in snapshot.rows:
                categories[
                    release_category(
                        row.evidence, identity_verified=bool(row.tmdb_id or row.imdb_id)
                    )
                ] += 1
    source_rows = selected_rows(prepared.snapshots)
    return {
        "rows": prepared.row_count,
        "requests": prepared.requests,
        # AE4: the two caps' counts apart, so a read-back can see each within its own 120.
        "siteRequests": prepared.requests - prepared.metadata_requests,
        "metadataRequests": prepared.metadata_requests,
        "decodedBodyBytes": prepared.decoded_bytes,
        "categoryCountsFromSourceEvidence": categories,
        "dateFrom": prepared.date_from.isoformat(),
        "dateTo": prepared.date_to.isoformat(),
        "metadata": {
            **prepared.metadata_report,
            # What #335's rule would decide for each looked-up film, for the owner's review.
            "candidates": [
                {
                    "source": m.source,
                    "filmKey": m.film_key,
                    "sourceTitle": (row := source_rows[(m.source, m.film_key)]).title,
                    "sourceFacts": row.identity_facts,
                    "candidates": [c.model_dump(mode="json") for c in m.candidates],
                    "decision": _decision(row, m),
                }
                for m in prepared.metadata
                if m.candidates
            ],
        },
        "venues": {
            slug: {
                "rows": len(s.rows),
                "failed": s.failed,
                "observedDates": sorted(d.isoformat() for d in s.observed_dates),
                "completeDates": sorted(d.isoformat() for d in s.complete_dates),
                "errors": s.errors[:10],
            }
            for slug, s in prepared.snapshots.items()
        },
    }


async def preview(db: AsyncSession, prepared: PreparedRun) -> dict[str, Any]:
    """Exact source-key changes against the selected database, without writing it."""
    report = summary(prepared)
    changes = {}
    for slug, snapshot in prepared.snapshots.items():
        venue = BY_SLUG[slug]
        existing = {
            s.source_key: s
            for s in (
                await db.scalars(
                    select(CinemaScreening).where(CinemaScreening.venue_id == venue.id)
                )
            ).all()
        }
        incoming = {r.key for r in snapshot.rows} if not snapshot.failed else set()
        missing = [
            r
            for key, r in existing.items()
            if key not in incoming
            and r.deleted_at is None
            and r.starts_utc > utcnow()
            and r.local_date in snapshot.observed_dates
            and not unread_early_hours(venue, r, snapshot)
            and (
                r.confirmation == "confirmed"
                or (r.confirmation == "unconfirmed" and r.local_date in snapshot.complete_dates)
            )
            and not snapshot.failed
        ]
        changes[slug] = {
            "added": len(incoming - existing.keys()),
            "updated": len(incoming & existing.keys()),
            "unconfirmed": sum(r.local_date not in snapshot.complete_dates for r in missing),
            "withdrawn": sum(r.local_date in snapshot.complete_dates for r in missing),
            "deleted": 0,
        }
    report["changes"] = changes
    return report


async def apply_prepared(
    engine: AsyncEngine,
    prepared: PreparedRun,
    actor: uuid.UUID,
    picks: list[MappingPick] | None = None,
) -> dict[str, Any]:
    prepared.require_all_nine()
    approved = validate_picks(prepared.snapshots, prepared.metadata, picks or [])
    factory = async_sessionmaker(engine, expire_on_commit=False)
    async with asyncio.timeout(295):
        async with factory() as db:
            await _admin(db, actor)
        async with exclusive(engine, "manual", _scope(prepared)) as run_id:
            assert run_id is not None
            return await _promote_all(engine, prepared, run_id, actor, approved)


def _scope(prepared: PreparedRun) -> dict[str, Any]:
    return {
        "venueIds": [str(BY_SLUG[s].id) for s in prepared.snapshots],
        "dateFrom": prepared.date_from.isoformat(),
        "dateTo": prepared.date_to.isoformat(),
    }


def _depends_on(venue: Venue, host: str) -> bool:
    return (
        urlsplit(venue.programme_url).hostname == host
        or (venue.source in ("everyman", "cineworld") and host == "cms-assets.webediamovies.pro")
        or (venue.source == "science" and host == "www.tickettailor.com")
    )


async def _promote_all(
    engine: AsyncEngine,
    prepared: PreparedRun,
    run_id: uuid.UUID,
    actor: uuid.UUID | None = None,
    picks: dict[tuple[str, str], int] | None = None,
) -> dict[str, Any]:
    factory = async_sessionmaker(engine, expire_on_commit=False)
    report: dict[str, Any] = {
        **_scope(prepared),
        "venues": {},
        "metadata": prepared.metadata_report,
    }
    metadata = {(m.source, m.film_key): m for m in prepared.metadata}
    for slug, snapshot in prepared.snapshots.items():
        async with factory() as db, db.begin():
            counts = await promote(
                db,
                BY_SLUG[slug],
                snapshot,
                prepared.date_from,
                prepared.date_to,
                run_id,
                metadata,
                picks,
            )
            report["venues"][slug] = counts
            if snapshot.refused_host:
                affected = [v.id for v in VENUES if _depends_on(v, snapshot.refused_host)]
                for venue in (
                    await db.scalars(select(CinemaVenue).where(CinemaVenue.id.in_(affected)))
                ).all():
                    if venue.collection_enabled:
                        venue.collection_enabled = False
                        db.add(
                            AdminAction(
                                user_id=None,
                                action_type="update",
                                target_table="cinema_venues",
                                target_id=str(venue.id),
                                changes={
                                    "collectionEnabled": {"from": True, "to": False},
                                    "reason": (
                                        "Source host refusal; owner must review before re-enabling"
                                    ),
                                },
                            )
                        )
            run = await fence(db, run_id)
            run.report = report
    # AS9: every cinema's films are in, and the digest has not read them yet.
    report["joins"] = await _join(factory, run_id)
    short = read_short(prepared)
    status = run_status(prepared)
    async with factory() as db, db.begin():
        run = await fence(db, run_id)
        await retain(db)
        run.status = status
        run.finished_utc = utcnow()
        run.request_count = prepared.requests
        run.bytes_received = prepared.decoded_bytes
        run.report = report
        if actor is not None:
            db.add(
                AdminAction(
                    user_id=actor,
                    action_type="bulk_import",
                    target_table="cinema_screenings",
                    target_id=str(run_id),
                    changes={
                        "rows": prepared.row_count,
                        "venues": len(prepared.snapshots),
                        "reviewedMappings": [
                            {"source": source, "filmKey": key, "tmdbId": tmdb_id}
                            for (source, key), tmdb_id in sorted((picks or {}).items())
                        ],
                    },
                )
            )
    # AC6 runs after the final outcome commits, still under refresh exclusivity.
    await evaluate_run(engine, run_id)
    # Heartbeat's helper commits/rolls back its session. Keep that boundary separate
    # so a heartbeat failure cannot undo the already published outcome and retention.
    async with factory() as db:
        await heartbeat.beat(
            db,
            HEARTBEAT,
            status,
            # AG2: the failure figure is the cinemas whose read failed; those that read less
            # than their source can are counted beside it.
            failures=sum(s.failed for s in prepared.snapshots.values()),
            detail={
                "rows": prepared.row_count,
                "failedVenues": sum(s.failed for s in prepared.snapshots.values()),
                "shortVenues": short,
            },
        )
    return {"status": status, **summary(prepared), "changes": report["venues"]}


async def _join(factory: async_sessionmaker[AsyncSession], run_id: uuid.UUID) -> dict[str, Any]:
    """Join the listings to other cinemas' films (AS9), alone in its transaction: a fault here
    leaves them as they were, and never loses the programme just read. The daily check says so."""
    try:
        async with factory() as db, db.begin():
            await fence(db, run_id)
            return await join_listings(db, utcnow())
    except LostLease:
        raise
    except Exception as exc:  # noqa: BLE001 - see above
        log.warning("cinema_join_failed", error_type=type(exc).__name__, exc_info=True)
        return {"error": type(exc).__name__}


def read_short(prepared: PreparedRun) -> list[str]:
    """The cinemas that read less than their source can (AG2, CR49-04), failed ones included."""
    # A run's window starts on its own day in London (`refresh_due`), the day Vue reads from.
    start, end = prepared.date_from, prepared.date_to
    return sorted(
        slug
        for slug, snapshot in prepared.snapshots.items()
        if snapshot.failed
        or not provable_days(BY_SLUG[slug].source, start, end, start) <= snapshot.complete_dates
    )


def run_status(prepared: PreparedRun) -> str:
    """``failed`` when every cinema failed; ``partial`` only when one read less than its source
    can; otherwise ``healthy``, the run table's word for ok (AG2, CR49-04).

    Before AG2 a run was ``partial`` whenever a cinema's proven days differed from the 14-day
    window, which only Vue's two days could ever meet: 14 of 14 runs from 3 Nov were
    ``partial``, nine of them with nothing wrong, so the word carried no signal. Metadata
    waiting for review is not a cinema reading less, and no longer counts.
    """
    snapshots = prepared.snapshots.values()
    if snapshots and all(s.failed for s in snapshots):
        return "failed"
    return "partial" if read_short(prepared) else "healthy"


async def due_venues(db: AsyncSession) -> set[str]:
    """The cinemas a morning run reads: those switched on, and since AE4 (#355) any awaiting
    its first enable, but only beside a switched-on cinema on its own source."""
    selected = set(
        (
            await db.scalars(
                select(CinemaVenue.slug).where(
                    CinemaVenue.collection_enabled.is_(True),
                    CinemaVenue.deleted_at.is_(None),
                )
            )
        ).all()
    )
    sources = {BY_SLUG[slug].source for slug in selected if slug in BY_SLUG}
    awaiting = await awaiting_first_enable(db)
    return selected | {venue.slug for venue in awaiting.values() if venue.source in sources}


async def refresh_due(engine: AsyncEngine) -> dict[str, Any]:
    """Morning child phase: its exception cannot undo the committed reminder pass."""
    started = time.monotonic()
    try:
        factory = async_sessionmaker(engine, expire_on_commit=False)
        async with factory() as db:
            selected = await due_venues(db)
            cache = await metadata_cache(db) if selected else {}
            paused = await metadata_is_paused(db) if selected else False
        if not selected:
            return {"status": "disabled", "requests": 0}
        venues = [v for v in VENUES if v.slug in selected]
        start = utcnow().replace(tzinfo=UTC).astimezone(LONDON).date()
        end = start + timedelta(days=13)
        scope = {
            "venueIds": [str(v.id) for v in venues],
            "dateFrom": start.isoformat(),
            "dateTo": end.isoformat(),
        }
        async with asyncio.timeout(max(0.01, 295 - (time.monotonic() - started))):
            async with exclusive(engine, "cron", scope) as run_id:
                assert run_id is not None
                await recover(engine)
                async with httpx.AsyncClient(
                    timeout=15, headers={"User-Agent": "MCU-private-cinema-programme/1.0"}
                ) as client:
                    from src.config import settings

                    prepared = await prepare(
                        venues,
                        start,
                        end,
                        client,
                        token=settings.tmdb_read_token,
                        cache=cache,
                        metadata_paused=paused,
                    )
                report = await _promote_all(engine, prepared, run_id)
        log.info("cinema_programme_finished", **report)
        return report
    except Exception as exc:  # noqa: BLE001 - separate child phase, never roll back reminders
        log.warning("cinema_programme_failed", error_type=type(exc).__name__)
        return {"status": "failed", "error": type(exc).__name__}


async def metadata_is_paused(db: AsyncSession) -> bool:
    reports = await db.scalars(
        select(CinemaRefreshRun.report)
        .where(
            CinemaRefreshRun.finished_utc.is_not(None), CinemaRefreshRun.report.has_key("metadata")
        )
        .order_by(CinemaRefreshRun.finished_utc.desc())
        .limit(10000)
    )
    for report in reports:
        outcome = report.get("metadata", {})
        if outcome.get("refused"):
            return True
        # A tokenless, cached-only or failed experiment cannot clear an older pause.
        if outcome.get("successfulRequests", 0) > 0:
            return False
    return False


async def metadata_cache(db: AsyncSession) -> dict[tuple[str, str], Metadata]:
    cache = {}
    for film in (
        await db.scalars(select(CinemaFilm).where(CinemaFilm.deleted_at.is_(None)).limit(10000))
    ).all():
        value = (film.evidence or {}).get("metadata")
        if value:
            try:
                record = Metadata.model_validate(value)
                if (record.source, record.film_key) == (film.source, film.source_key):
                    cache[(film.source, film.source_key)] = record
            except ValueError:
                log.warning("cinema_metadata_cache_invalid")
    return cache


async def set_enabled(engine: AsyncEngine, actor: uuid.UUID, enabled: bool, expected: int) -> int:
    factory = async_sessionmaker(engine, expire_on_commit=False)
    async with factory() as db, db.begin():
        await _admin(db, actor)
        venues = list(
            (
                await db.scalars(
                    select(CinemaVenue)
                    .where(
                        CinemaVenue.id.in_([v.id for v in VENUES]),
                        CinemaVenue.deleted_at.is_(None),
                        CinemaVenue.collection_enabled != enabled,
                    )
                    .with_for_update()
                )
            ).all()
        )
        if len(venues) != expected:
            raise SourceError("Enable/disable row count differs; no write")
        if enabled:
            checked = set(
                (
                    await db.scalars(
                        select(CinemaCoverage.venue_id).where(
                            CinemaCoverage.last_success_utc >= utcnow() - timedelta(hours=30),
                            CinemaCoverage.observed.is_(True),
                            CinemaCoverage.status != "failed",
                            CinemaCoverage.local_date
                            >= utcnow().replace(tzinfo=UTC).astimezone(LONDON).date(),
                        )
                    )
                ).all()
            )
            if not {v.id for v in venues} <= checked:
                raise SourceError("Fresh accepted coverage is required before enabling")
        for venue in venues:
            venue.collection_enabled = enabled
            db.add(
                AdminAction(
                    user_id=actor,
                    action_type="update",
                    target_table="cinema_venues",
                    target_id=str(venue.id),
                    changes={"collectionEnabled": {"from": not enabled, "to": enabled}},
                )
            )
    return len(venues)
