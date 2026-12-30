"""Running a movie night — §8.3's sessions: who is on one, telling them things, and its words.

**Every write to a night goes one at a time** (`hold`), so two people choosing or leaving at the
same moment leave one answer.
"""

from __future__ import annotations

import uuid
from collections.abc import Iterable
from datetime import UTC, date, datetime, timedelta
from zoneinfo import ZoneInfo

import structlog
from sqlalchemy import or_, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from src.clock import utcnow
from src.models.movie import Movie
from src.models.movie_night import (
    MovieNightParticipant,
    MovieNightSession,
    MovieNightSuggestion,
)
from src.models.notification import Notification, NotificationCategory, NotificationStatus
from src.services.movie_night.realtime import CHANNEL, encode
from src.services.notifications import deliver_pending, queue_notification
from src.services.push_transport import push_sender

logger = structlog.get_logger(__name__)

LONDON = ZoneInfo("Europe/London")

#: The outbox's title column.
TITLE_LIMIT = 200


async def film_face(
    db: AsyncSession, suggestion: MovieNightSuggestion
) -> tuple[str, int | None, str | None]:
    """The title, year and poster to show for a suggestion: **the film's own** when it is on
    the shelf, the snapshot taken when it was suggested otherwise (Batch X12a, UX48-05).

    The snapshot is what the film was called that evening. After Craig identified *The
    Exorcist* (1973) the shortlist and the push still read "Exorcist, the", with no year and
    no poster, because they read the copy and not the film.
    """
    if suggestion.movie_id is not None:
        movie = await db.get(Movie, suggestion.movie_id)
        if movie is not None:
            return movie.title, movie.year, movie.poster_path or suggestion.poster_path
    return suggestion.title, suggestion.year, suggestion.poster_path


async def publish(
    db: AsyncSession, session_id: uuid.UUID, kind: str, data: dict[str, object]
) -> None:
    """Fire a notification on the shared channel.

    Uses the request's own session — `NOTIFY` is a statement, not a subscription, so it
    borrows a connection for microseconds. It is `LISTEN` that must never do that (#113).

    **Bound parameters, not string interpolation.** `NOTIFY` takes no parameters at all,
    which is exactly why this uses `pg_notify()` — the function form does, and building the
    payload into SQL by hand is an injection waiting for a film title with a quote in it.
    """
    await db.execute(
        text("SELECT pg_notify(:channel, :payload)"),
        {"channel": CHANNEL, "payload": encode(str(session_id), kind, dict(data))},
    )


async def participants(db: AsyncSession, session_id: uuid.UUID) -> list[uuid.UUID]:
    return list(
        (
            await db.execute(
                select(MovieNightParticipant.user_id).where(
                    MovieNightParticipant.session_id == session_id
                )
            )
        )
        .scalars()
        .all()
    )


async def hold(db: AsyncSession, session: MovieNightSession) -> None:
    """Take the night's row until the caller commits, and read it as it is now.

    **One write at a time per night** (Batch Z1, `DECISIONS.md` #287). Without this, two
    likes committed within milliseconds each looked for a match seeing only their own
    uncommitted vote, and neither announced. Holding the night's row until commit makes the
    second writer wait, and its read then sees the first. Taken first, before any other row
    of the night, so the order of locks is always the same.

    **Read again, since what the caller read may have changed while it waited** (AL4, #422):
    another phone may have settled on a film, or ended the night.
    """
    await db.execute(
        select(MovieNightSession)
        .where(MovieNightSession.id == session.id)
        .with_for_update()
        .execution_options(populate_existing=True)
    )


class NightRefused(Exception):
    """A change the night cannot take as it now is, in words for whoever asked for it."""


def refuse_if_over(session: MovieNightSession) -> None:
    if session.status != "open":
        raise NightRefused("That movie night has ended")


def _in_london(instant: datetime) -> datetime:
    return instant.replace(tzinfo=UTC).astimezone(LONDON)


def clock(instant: datetime) -> str:
    """ "20:00", in London."""
    return f"{_in_london(instant):%H:%M}"


def day_words(session: MovieNightSession, now: datetime) -> str:
    """ "tonight", or the day a night is planned for: "Sat 26 Dec"."""
    if session.planned_start_utc is None or session.planned_start_utc <= now:
        return "tonight"
    day = _in_london(session.planned_start_utc)
    return "tonight" if day.date() == _in_london(now).date() else f"{day:%a} {day.day} {day:%b}"


def morning_after(instant: datetime) -> datetime:
    """The first six in the morning, in London, after ``instant``: a night runs past midnight, so
    that is when the evening it was for has gone. `closing.py` works the same out in SQL."""
    evening = _in_london(instant)
    morning = evening.replace(hour=6, minute=0, second=0, microsecond=0)
    if evening.hour >= 6:
        morning += timedelta(days=1)
    return morning.astimezone(UTC).replace(tzinfo=None)


def worth_having_by(session: MovieNightSession, now: datetime) -> datetime:
    """Six the morning after the night. Word of a match, or of the film settled on, is worth
    nothing once the evening it was for has gone, so one that quiet hours would hold past then is
    written down and not sent (AL4, #422)."""
    return morning_after(max(now, session.planned_start_utc or now))


def called_off(session: MovieNightSession) -> bool:
    """Ended before the time it was planned for, so it never happened."""
    return (
        session.ended_at_utc is not None
        and session.planned_start_utc is not None
        and session.ended_at_utc < session.planned_start_utc
    )


def the_evening(session: MovieNightSession) -> tuple[date, datetime] | None:
    """The day the film settled on was for, in London, and when that evening had gone: the time
    planned, or when it was settled if that came later. None while no film is settled on, and for
    a night that was called off."""
    if session.settled_at_utc is None or called_off(session):
        return None
    gone = morning_after(max(session.settled_at_utc, session.planned_start_utc or datetime.min))
    return _in_london(gone).date() - timedelta(days=1), gone


async def tell(
    db: AsyncSession,
    *,
    session: MovieNightSession,
    user_id: uuid.UUID,
    title: str,
    body: str,
    key: str,
    now: datetime,
) -> bool:
    """One push about a night to one person, through Batch 11's outbox. Whether it was written:
    the same thing is not said to the same person twice."""
    written = await queue_notification(
        db,
        user_id=user_id,
        category=NotificationCategory.movie_night,
        title=title if len(title) <= TITLE_LIMIT else title[: TITLE_LIMIT - 1] + "…",
        body=body,
        url=f"/movie-night/{session.id}",
        dedupe_key=key,
        now=now,
        deliver_by_utc=worth_having_by(session, now),
    )
    return written is not None


def invite_key(session_id: uuid.UUID, user_id: uuid.UUID | None = None) -> str:
    """The dedupe key for tonight's invite to one person — one push per person per night — or,
    with nobody named, the start of everybody's."""
    return f"movie-night-invite:{session_id}:{user_id or ''}"


#: What the push that asks somebody to a night is headed, after the name of whoever asked. Since
#: AL3 (#422) it says what they did: it used to say they had started the night, whoever had.
_ASKED_YOU = " asked you to a movie night"
_STARTED = " started a movie night"


def invite_title(name: str) -> str:
    return f"{name}{_ASKED_YOU}"


def asked_by(title: str) -> str | None:
    """Who asked, read back from the notification that asked, so Home can name them without
    anything more being kept. Null for words that are neither."""
    for words in (_ASKED_YOU, _STARTED):
        if title.endswith(words):
            return title.removesuffix(words)
    return None


async def deliver_now(db: AsyncSession, user_ids: Iterable[uuid.UUID]) -> None:
    """Send what was just queued for these people now, not at the next scheduled pass.

    **Batch T4.** Until 2026-09-23 a movie-night notification was queued and nothing else:
    only the reminder and scrape jobs deliver, and both crashed on import every night
    (`DECISIONS.md` #204), so "It's a match" never reached a phone. Quiet hours still
    hold: a notification deferred by them is not due yet and waits for the morning pass.

    **A failed push never fails the request.** The vote, the invite and the rows are
    already committed; the notification stays queued for the next pass to retry. The caller
    still has its answer to write from rows it has read, and a rollback expires every one of
    them, so they are read again here: an async session cannot do it by itself (AL2, where a
    push that fell over answered the person who had just made the match with an error).
    """
    try:
        async with push_sender() as sender:
            for user_id in user_ids:
                await deliver_pending(db, sender=sender, user_id=user_id)
        await db.commit()
    except Exception:  # noqa: BLE001 - see the docstring
        logger.warning("movie_night_push_failed", exc_info=True)
        held = list(db.identity_map.values())
        await db.rollback()
        for row in held:
            if row in db:
                await db.refresh(row)


async def deliver_waiting(
    db: AsyncSession, session_id: uuid.UUID, *, now: datetime | None = None
) -> None:
    """Send what has just been written about a night, to whoever it was written for. After the
    caller has committed, as ``deliver_now``, and nothing at all when nothing was."""
    due = await db.scalars(
        select(Notification.user_id)
        .where(
            Notification.url == f"/movie-night/{session_id}",
            Notification.status == NotificationStatus.queued.value,
            or_(
                Notification.deliver_after_utc.is_(None),
                Notification.deliver_after_utc <= (now or utcnow()),
            ),
        )
        .distinct()
    )
    people = list(due)
    if people:
        await deliver_now(db, people)
