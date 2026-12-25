"""The watch-history sync — Batch S5, snag 10a.

**Caller-scoped throughout, and not admin-gated.** Each person has their own diary, their
own username and their own watch rows; there is no version of this where one of them
administers the other's viewing history. Same reasoning as Batch 11's notification
endpoints.

**A manual sync, and since Batch X5 a weekly one.** `DECISIONS.md` #156 required the first
version to work from a button; X5 adds the 08:00 job's weekly sync (``trigger = cron``,
``letterboxd.sync_due``). Sync now also fills in, from TMDB, films the weekly sync could
only add by the feed's title and year: the job holds no TMDB token.
"""

from __future__ import annotations

from typing import Annotated, Literal, cast

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.auth import CurrentUser, SignedInUser
from src.config import settings
from src.database import get_limiter_db
from src.models.letterboxd_sync import LetterboxdSync
from src.models.watch_log import WatchLog
from src.rate_limit import DIARY_IMPORT_LIMIT, enforce_durable_limit
from src.routers.movies import Database, TmdbClient
from src.schemas.watch_history import (
    DiaryImportResponse,
    SyncResponse,
    SyncRunResponse,
    UsernameRequest,
    WatchHistoryStatusResponse,
)
from src.services.letterboxd import upload
from src.services.letterboxd.diary import DiaryParseError, read_diary
from src.services.letterboxd.importer import fill_bare_films
from src.services.letterboxd.sync import SyncNotConfigured, last_sync, sync_watch_history

router = APIRouter(prefix="/api/v1", tags=["watch-history"])

#: AJ4 (#417): the most of an upload read. The export's ZIP holds reviews, lists and likes
#: besides the diary; only ``diary.csv`` is read from it, 10 MB at most.
DIARY_UPLOAD_BYTES = 30 * 1024 * 1024
NOT_A_DIARY = "That file isn't a Letterboxd diary this app can read"
NO_ENTRIES = "That diary has no entries to bring in."
TOO_BIG = "That file is larger than 30 MB. Upload the diary.csv from inside the ZIP instead."
STILL_READING = "Your diary is still being read or written. Wait for it, or cancel it first."
NO_PLAN = "There's no plan waiting to import. Upload your diary first."
NO_MATCHING = "Film matching isn't set up, so a diary can't be brought in yet."
CANNOT_STOP = "Your watches are being written, which can't be stopped part-way."
LimiterDatabase = Annotated[AsyncSession, Depends(get_limiter_db)]
ImportState = Literal["none", "planning", "ready", "importing", "done", "failed"]


def _run_response(run: LetterboxdSync) -> SyncRunResponse:
    return SyncRunResponse(
        id=str(run.id),
        startedAt=run.started_at_utc,
        finishedAt=run.finished_at_utc,
        trigger=run.trigger,
        entries=run.entries,
        written=run.written,
        alreadyImported=run.already_imported,
        ambiguous=run.ambiguous,
        notInCollection=run.not_in_collection,
        error=run.error,
    )


@router.get("/watch-history/status", response_model=WatchHistoryStatusResponse)
async def watch_history_status(user: CurrentUser, db: Database) -> WatchHistoryStatusResponse:
    """What the panel shows before anybody presses anything.

    **The last run is the point.** The feed carries 50 entries and no more, and Mark
    cycles his in about eight weeks, so a sync that silently stopped running would lose
    history without ever failing (`DECISIONS.md` #159).
    """
    run = await last_sync(db, user.id)
    watches = await db.scalar(
        select(func.count(WatchLog.id)).where(
            WatchLog.user_id == user.id, WatchLog.deleted_at.is_(None)
        )
    )
    return WatchHistoryStatusResponse(
        letterboxdUsername=user.letterboxd_username,
        lastSync=_run_response(run) if run is not None else None,
        watchCount=int(watches or 0),
        readNothingUtc=user.letterboxd_read_nothing_utc if user.letterboxd_username else None,
    )


@router.put("/watch-history/username", response_model=WatchHistoryStatusResponse)
async def set_username(
    payload: UsernameRequest, user: SignedInUser, db: Database
) -> WatchHistoryStatusResponse:
    """Set or clear **your own** Letterboxd username.

    Caller-scoped with no admin override: there is no reason for one person to set the
    other's, and every reason not to have the endpoint that would allow it.
    """
    if payload.letterboxdUsername != user.letterboxd_username:
        # AS5: an empty read was of the old name; the new one has not been read yet.
        user.letterboxd_read_nothing_utc = None
    user.letterboxd_username = payload.letterboxdUsername
    await db.commit()
    await db.refresh(user)
    return await watch_history_status(user, db)


@router.post("/watch-history/sync", response_model=SyncResponse)
async def sync_now(user: SignedInUser, db: Database, tmdb: TmdbClient) -> SyncResponse:
    """Fetch this person's diary feed and write whatever is new.

    **Reuses S8's matcher and writer whole** — the feed reader's only job is to produce the
    same `DiaryEntry` the file import produces, so a viewing present in both sources
    becomes exactly one row (`DECISIONS.md` #176).

    **Does not identify films**, even though every feed entry carries a TMDB id. That
    rewrites `movies` rows, which is the operation S8 put in the owner's hands; doing it
    from a button on a schedule would make it happen quietly and repeatedly instead.
    """
    try:
        result = await sync_watch_history(db, user, tmdb=tmdb)
    except SyncNotConfigured as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Set your Letterboxd username before syncing.",
        ) from exc
    # Films the weekly job added with the feed's title and year alone (X5).
    await fill_bare_films(db, tmdb)
    await db.commit()

    return SyncResponse(
        run=_run_response(result.run),
        ambiguities=result.ambiguities,
        feedWasFull=result.feed_was_full,
    )


def _import_response(job: upload.Job | None) -> DiaryImportResponse:
    if job is None:
        return DiaryImportResponse(
            state="none",
            lines=0,
            filmsMatched=0,
            alreadyHere=0,
            toLog=0,
            toAsk=0,
            notFound=0,
            logged=0,
            asked=0,
            problem=None,
        )
    return DiaryImportResponse(
        state=cast(ImportState, job.state),
        lines=job.lines,
        filmsMatched=job.films,
        alreadyHere=job.already,
        toLog=job.to_log,
        toAsk=job.to_ask,
        notFound=job.not_found,
        logged=job.logged,
        asked=job.asked,
        problem=job.problem,
    )


@router.get("/watch-history/import", response_model=DiaryImportResponse)
async def diary_import(user: CurrentUser) -> DiaryImportResponse:
    """AJ4 (#417): **your own** Letterboxd export's import, as counts; ``none`` before one."""
    return _import_response(upload.current(user.id))


@router.post(
    "/watch-history/import",
    response_model=DiaryImportResponse,
    status_code=status.HTTP_202_ACCEPTED,
    openapi_extra={
        "requestBody": {
            "required": True,
            "content": {
                "application/octet-stream": {"schema": {"type": "string", "format": "binary"}}
            },
        }
    },
)
async def start_diary_import(
    request: Request, user: SignedInUser, limiter_db: LimiterDatabase
) -> DiaryImportResponse:
    """AJ4 (#417): read **your own** Letterboxd export, its ZIP or ``diary.csv``, sent as the
    body, and plan it in the background. Writes nothing; ``confirm`` does.

    The body is read into memory, never a temporary file, and goes once the import is
    written (#161).
    """
    if not settings.tmdb_read_token:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, NO_MATCHING)
    await enforce_durable_limit(request, limiter_db, f"diary-import:{user.id}", DIARY_IMPORT_LIMIT)
    body = bytearray()
    async for chunk in request.stream():
        body += chunk
        if len(body) > DIARY_UPLOAD_BYTES:
            raise HTTPException(status.HTTP_413_CONTENT_TOO_LARGE, TOO_BIG)
    try:
        entries = read_diary(bytes(body))
    except DiaryParseError as exc:
        # Its words name a column or a line number, never a title.
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT, f"{NOT_A_DIARY}: {exc}."
        ) from exc
    finally:
        body.clear()
    if not entries:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, NO_ENTRIES)
    try:
        job = upload.start(user, entries)
    except upload.Busy as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, STILL_READING) from exc
    return _import_response(job)


@router.post(
    "/watch-history/import/confirm",
    response_model=DiaryImportResponse,
    status_code=status.HTTP_202_ACCEPTED,
)
async def confirm_diary_import(user: SignedInUser) -> DiaryImportResponse:
    """AJ4 (#417): write the plan waiting for **your** tap, in the background."""
    try:
        job = upload.confirm(user.id)
    except upload.NotReady as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, NO_PLAN) from exc
    return _import_response(job)


@router.delete("/watch-history/import", response_model=DiaryImportResponse)
async def discard_diary_import(user: SignedInUser) -> DiaryImportResponse:
    """AJ4 (#417): forget **your** import, and answer with what is left: ``none``. A plan
    being made stops; writing does not."""
    try:
        upload.discard(user.id)
    except upload.Busy as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, CANNOT_STOP) from exc
    return _import_response(None)
