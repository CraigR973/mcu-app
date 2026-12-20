"""Running a movie night — §8.3's sessions and §8.4's matches.

**A match is a film picked by everyone who is in, computed from the votes** (AL4, #422: who is in
is `presence.Progress.is_in`, what they agree on is `agreement.agreed_films`). There is no
matches table: a stored copy is a second source of truth that a deleted vote can leave
stale, and gotcha 1b is this project's record of what that costs. The only derived state
kept is `announced_at_utc`, on each vote as that person is told of the match, so each is told
once however many times anybody reloads; and the film at the head of the night, worked out
again at every change (`take_stock`).

**Every write to a night goes one at a time** (`hold`), so two people picking, settling, leaving or
finishing at the same moment leave one answer.
"""

from __future__ import annotations

import uuid
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from zoneinfo import ZoneInfo

import structlog
from sqlalchemy import ColumnElement, func, or_, select, text, update
from sqlalchemy.ext.asyncio import AsyncSession

from src.clock import utcnow
from src.models.movie import Movie
from src.models.movie_night import (
    MovieNightParticipant,
    MovieNightSession,
    MovieNightSuggestion,
    MovieNightVote,
)
from src.models.notification import Notification, NotificationCategory, NotificationStatus
from src.models.profile import Profile
from src.models.watch_log import WatchLog
from src.services.movie_night.agreement import agreed_films, closest_films, list_order
from src.services.movie_night.deal import DEAL_SIZE, dealt_films
from src.services.movie_night.presence import Progress, progress
from src.services.movie_night.realtime import CHANNEL, encode
from src.services.notifications import deliver_pending, queue_notification
from src.services.push_transport import push_sender

logger = structlog.get_logger(__name__)

LONDON = ZoneInfo("Europe/London")

#: The outbox's title column.
TITLE_LIMIT = 200


@dataclass(frozen=True)
class Match:
    """A film everybody who is in has picked.

    ``movie_id`` is ``None`` for a film outside the Archive — Batch S7 allows those to be
    suggested, and a match on one is still a match. The notification and the SSE payload
    both carry the title regardless, which is what a person actually reads.
    """

    movie_id: uuid.UUID | None
    title: str
    poster_path: str | None
    year: int | None = None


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


def refuse_if_settled(session: MovieNightSession) -> None:
    """Picking is closed while a film is settled on. "Choose another film" opens it again."""
    refuse_if_over(session)
    if session.settled_suggestion_id is not None:
        raise NightRefused("The film is settled, so picking is closed")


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


def everyone_done(people: dict[uuid.UUID, Progress]) -> bool:
    """At least two are in, and every one of them has finished picking."""
    who = [part for part in people.values() if part.is_in]
    return len(who) >= 2 and all(part.is_done for part in who)


@dataclass(frozen=True)
class Stock:
    """What a change to a night came to: the films newly agreed on, and who was just told."""

    news: list[MovieNightSuggestion]
    told: set[uuid.UUID]


async def take_stock(
    db: AsyncSession,
    *,
    session: MovieNightSession,
    now: datetime,
    actor: uuid.UUID | None = None,
    left: str | None = None,
) -> Stock:
    """After a change to the picks or to who is in: what everyone who is in agrees on now, and
    telling them of it. The night is held, and open.

    **Once per match, and once while there is one.** A film is news until everyone who is in has
    been told of it. The phones buzz for the first; while a match stands, another film agreed on
    joins it on the page without a second push (AL4, #422).

    **Everyone finished, and nothing agreed,** is told too, once a night: whoever finished first
    has put their phone down, and was told they would hear. ``actor`` is whoever has just finished,
    and is looking at the answer.

    ``left``: the name of somebody who has just said they can't make it, when that is the change,
    so that one push says both.
    """
    if session.settled_suggestion_id is not None:
        return Stock(news=[], told=set())
    people = await progress(db, session)
    who = [person for person, part in people.items() if part.is_in]
    agreed = await agreed_films(db, session_id=session.id, who=who)
    session.matched_suggestion_id = agreed[0].film.id if agreed else None
    news = [found.film for found in agreed if found.news]
    if news:
        await db.execute(
            update(MovieNightVote)
            .where(
                MovieNightVote.session_id == session.id,
                MovieNightVote.suggestion_id.in_([film.id for film in news]),
                MovieNightVote.user_id.in_(who),
                MovieNightVote.liked.is_(True),
            )
            .values(announced_at_utc=now)
            .execution_options(synchronize_session="fetch")
        )
    await db.flush()
    told: set[uuid.UUID] = set()
    if news:
        # It names no film: somebody who has said they can't make it may still be listening, and
        # each phone reads the night again (AL4, #422).
        await publish(db, session.id, "match", {})
        if len(news) == len(agreed):
            told = await _tell_of_match(
                db, session=session, films=news, who=who, left=left, now=now
            )
    elif not agreed and everyone_done(people):
        told = await _tell_nothing_matched(
            db, session=session, who=who, actor=actor, left=left, now=now
        )
    return Stock(news=news, told=told)


async def _tell_of_match(
    db: AsyncSession,
    *,
    session: MovieNightSession,
    films: list[MovieNightSuggestion],
    who: list[uuid.UUID],
    left: str | None,
    now: datetime,
) -> set[uuid.UUID]:
    """§8.4's "notification to both": everyone who is in, whoever completed it among them.

    Since AJ2 (#411) the words say "everyone" whatever the number, and since AL4 (#422) everyone
    "who's in". The person who completed the match sees it on screen immediately, so a push to
    them looks redundant — but they may have picked and put the phone down, and the notification
    is what makes the match survive that. It says what to do next: a match settles nothing by
    itself any more.
    """
    title, _, _ = await film_face(db, films[0])
    more = len(films) - 1
    picked = f"{left} can't make it, and everyone still in" if left else "Everyone who's in"
    body = (
        f"{picked} picked it, and {more} more. Tap to settle on one."
        if more
        else f"{picked} picked it. Tap to settle on it."
    )
    told = set()
    for user_id in who:
        if await tell(
            db,
            session=session,
            user_id=user_id,
            title=f"It's a match — {title}",
            body=body,
            # By the card, not the film: two films nobody owns have no film id between them.
            key=f"movie-night-match:{session.id}:{films[0].id}:{user_id}",
            now=now,
        ):
            told.add(user_id)
    logger.info("movie_night_match", session_id=str(session.id), title=title, films=len(films))
    return told


async def _tell_nothing_matched(
    db: AsyncSession,
    *,
    session: MovieNightSession,
    who: list[uuid.UUID],
    actor: uuid.UUID | None,
    left: str | None,
    now: datetime,
) -> set[uuid.UUID]:
    finished = f"{left} can't make it, and everyone still in" if left else "Everyone who's in"
    body = (
        f"{finished} has finished picking. Tap to see what came closest."
        if await closest_films(db, session_id=session.id, who=who)
        else f"{finished} has finished, and nobody picked a film."
    )
    told = set()
    for user_id in who:
        if user_id != actor and await tell(
            db,
            session=session,
            user_id=user_id,
            title="No match yet",
            body=body,
            key=f"movie-night-closest:{session.id}:{user_id}",
            now=now,
        ):
            told.add(user_id)
    return told


async def take_part_again(db: AsyncSession, *, session_id: uuid.UUID, user_id: uuid.UUID) -> None:
    """Picking, or adding a film, is taking part: "Can't make it" no longer holds. "I'm done" does,
    until they say "Pick more": somebody who has finished can still pick a film put forward since,
    without everyone waiting for them again."""
    await db.execute(
        update(MovieNightParticipant)
        .where(
            MovieNightParticipant.session_id == session_id,
            MovieNightParticipant.user_id == user_id,
            MovieNightParticipant.cant_make_it_at_utc.is_not(None),
        )
        .values(cant_make_it_at_utc=None)
        .execution_options(synchronize_session="fetch")
    )


async def record_vote(
    db: AsyncSession,
    *,
    session: MovieNightSession,
    user: Profile,
    suggestion: MovieNightSuggestion,
    liked: bool,
    now: datetime | None = None,
) -> Match | None:
    """Store one pick, or take one back, tell the room, and announce a match if this completed
    one. Returns that match. Refused once a film is settled on (``NightRefused``).

    **Votes are cast on a suggestion, not on a film** (Batch S7). That is what lets
    everyone vote on anyone's suggestion, and what lets a film outside the Archive be
    voted on at all — it has no `movies` row to key against.
    """
    now = now or utcnow()
    await hold(db, session)
    refuse_if_settled(session)

    existing = (
        await db.execute(
            select(MovieNightVote).where(
                MovieNightVote.session_id == session.id,
                MovieNightVote.user_id == user.id,
                MovieNightVote.suggestion_id == suggestion.id,
            )
        )
    ).scalar_one_or_none()

    if existing is not None:
        # Changing your mind is allowed; swiping twice is not two votes. The unique
        # constraint says the same thing, and hitting it would be a 500 rather than this.
        existing.liked = liked
        if not liked:
            # Picked again, it is a match worth telling of again.
            existing.announced_at_utc = None
    else:
        db.add(
            MovieNightVote(
                id=uuid.uuid4(),
                session_id=session.id,
                user_id=user.id,
                # Kept in step where there is one, so the pre-S7 unique constraint still
                # does its job for owned films and the legacy rows stay comparable.
                movie_id=suggestion.movie_id,
                suggestion_id=suggestion.id,
                liked=liked,
                created_at_utc=now,
            )
        )
    await take_part_again(db, session_id=session.id, user_id=user.id)
    await db.flush()

    # Told to the room without saying who voted, which way, or on which film. A movie night
    # where each person can see the other's swipes before deciding is not the same game, and
    # since AE10 the night shows how many films each person has added: an event naming the
    # film would tell the other phone which one that count just went up for (#355).
    await publish(db, session.id, "vote", {})

    stock = await take_stock(db, session=session, now=now)
    if all(film.id != suggestion.id for film in stock.news):
        return None
    title, year, poster = await film_face(db, suggestion)
    return Match(movie_id=suggestion.movie_id, title=title, poster_path=poster, year=year)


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


async def seeded_candidates(
    db: AsyncSession,
    *,
    session: MovieNightSession,
    limit: int = DEAL_SIZE,
    also: Iterable[uuid.UUID] = (),
) -> list[Movie]:
    """The films a night is dealt, without why each is there — `deal.dealt_films`.

    **The deck is the same for everyone, and Batch S7 is where that became true.** The
    docstring on Batch 35's `candidate_movies` claimed it was *"seeded per session so both
    people are shown the same deck in the same order"* and the query was
    ``order_by(func.random())`` with no seed — every call returned a different order, per
    person and per refetch (`DECISIONS.md` #157 names this as a defect to fix regardless).
    The shuffle on ``md5(session_id || movie_id)`` that fixed it is unchanged by AE10, which
    deals ten films for a reason instead of thirty at random (#355).

    These become suggestions credited to nobody: the night dealt them, no one put them
    forward. ``also`` are people about to be asked who are not on the night yet.
    """
    people = [*await participants(db, session.id), *also]
    return [
        movie for movie, _ in await dealt_films(db, session=session, people=people, limit=limit)
    ]


async def ensure_seeded(
    db: AsyncSession,
    *,
    session: MovieNightSession,
    limit: int = DEAL_SIZE,
    also: Iterable[uuid.UUID] = (),
) -> None:
    """Fill a session's shortlist the first time somebody looks at it, or when it is sent.

    Seeding on demand rather than at creation keeps a session that nobody opened from
    writing rows, and means a session created before Batch S7 gets its shortlist the
    moment it is next opened. Since AE10 a night started for somebody is dealt as it is
    sent, so "in neither diary" reads both people's diaries. One started from a film (AL5)
    is dealt before anybody is asked, so ``also`` says who is about to be.
    """
    # Candidate loading and Send can arrive together, on different workers. Hold the
    # night's row before checking emptiness, as voting does, until the caller commits or
    # rolls back. The waiting caller then sees the committed list (or seeds after rollback).
    await hold(db, session)
    already = await db.scalar(
        select(func.count(MovieNightSuggestion.id)).where(
            MovieNightSuggestion.session_id == session.id
        )
    )
    if already:
        return
    dealt_at = utcnow()
    dealt = await seeded_candidates(db, session=session, limit=limit, also=also)
    for place, movie in enumerate(dealt):
        db.add(
            MovieNightSuggestion(
                id=uuid.uuid4(),
                session_id=session.id,
                suggested_by=None,
                movie_id=movie.id,
                title=movie.title,
                year=movie.year,
                poster_path=movie.poster_path,
                overview=movie.overview,
                # A microsecond apart, so the list keeps the order they were dealt in, best
                # reasons first (AL2). The column's own default is the transaction's start,
                # which is one time for all ten.
                created_at_utc=dealt_at + timedelta(microseconds=place),
            )
        )
    await db.flush()


class SuggestionRefused(Exception):
    """The film cannot be suggested — already on the list, or not identifiable."""


class AlreadyPutForward(SuggestionRefused):
    """Somebody has already put this film forward tonight. Carries their suggestion."""

    def __init__(self, suggestion: MovieNightSuggestion) -> None:
        super().__init__("That film is already on tonight's list")
        self.suggestion = suggestion


async def add_suggestion(
    db: AsyncSession,
    *,
    session: MovieNightSession,
    user: Profile,
    movie_id: uuid.UUID | None = None,
    tmdb_id: int | None = None,
    title: str | None = None,
    year: int | None = None,
    poster_path: str | None = None,
    overview: str | None = None,
) -> MovieNightSuggestion:
    """Put a film forward — `DECISIONS.md` #157's first point.

    **Anyone in the session, and any film.** A film on the shelf is named by `movie_id`;
    one outside the Archive by `tmdb_id` plus the metadata captured now, because there is
    no row to read it back from later.

    A film already on the list is refused rather than duplicated — two people wanting the
    same film is agreement, not two cards.
    """
    if (movie_id is None) == (tmdb_id is None):
        raise SuggestionRefused("Name exactly one of a collection film or a TMDB film")

    # One film is one card, however it was named (AL2): a film put forward by its TMDB id may
    # have been given a page here since, and two cards for it could never match.
    same_film: ColumnElement[bool]
    if movie_id is not None:
        movie = await db.get(Movie, movie_id)
        if movie is None or movie.deleted_at is not None:
            raise SuggestionRefused("That film is not in the collection")
        title, year, poster_path, overview = (
            movie.title,
            movie.year,
            movie.poster_path,
            movie.overview,
        )
        same_film = MovieNightSuggestion.movie_id == movie_id
        if movie.tmdb_id is not None:
            same_film = or_(same_film, MovieNightSuggestion.tmdb_id == movie.tmdb_id)
    elif not title:
        raise SuggestionRefused("A film outside the collection needs a title")
    else:
        same_film = or_(
            MovieNightSuggestion.tmdb_id == tmdb_id,
            MovieNightSuggestion.movie_id.in_(select(Movie.id).where(Movie.tmdb_id == tmdb_id)),
        )

    clash = await db.scalar(
        select(MovieNightSuggestion)
        .where(MovieNightSuggestion.session_id == session.id, same_film)
        .order_by(MovieNightSuggestion.created_at_utc, MovieNightSuggestion.id)
        .with_for_update()
    )
    if clash is not None and clash.suggested_by is None:
        # A person's pick takes precedence over a random seed, with the same id and votes.
        clash.suggested_by = user.id
        clash.created_at_utc = utcnow()
        await db.flush()
        await publish(db, session.id, "suggestion", {"suggestionId": str(clash.id)})
        return clash
    if clash is not None:
        raise AlreadyPutForward(clash)

    suggestion = MovieNightSuggestion(
        id=uuid.uuid4(),
        session_id=session.id,
        suggested_by=user.id,
        movie_id=movie_id,
        tmdb_id=tmdb_id,
        title=title or "Untitled",
        year=year,
        poster_path=poster_path,
        overview=overview,
        created_at_utc=utcnow(),
    )
    db.add(suggestion)
    await db.flush()

    await publish(db, session.id, "suggestion", {"suggestionId": str(suggestion.id)})
    return suggestion


async def put_forward(
    db: AsyncSession,
    *,
    session: MovieNightSession,
    user: Profile,
    movie_id: uuid.UUID | None = None,
    tmdb_id: int | None = None,
    title: str | None = None,
    year: int | None = None,
    poster_path: str | None = None,
    overview: str | None = None,
) -> tuple[MovieNightSuggestion, Match | None]:
    """Somebody adds a film: it goes on the list, and **it is their pick** (AL2, #422).

    Until AL2 the two were separate taps, so a film its own owner had not picked could never
    match, and nothing said so. Written together, adding a film everyone else has already
    picked completes the match there and then. Returns the film's card, and that match if it
    made one, as ``record_vote`` does.

    A film somebody has already put forward stays their idea, and adding it again is agreeing
    with them: it becomes this person's pick too, where they used to be told it was on the list
    and left to find it.

    ``ensure_seeded`` comes first. It takes the night's row before any other, as ``record_vote``
    does, so adding and picking always lock in the same order; and a night given a film before
    anyone opens it is still dealt its ten. Refused once a film is settled on (``NightRefused``).
    """
    await ensure_seeded(db, session=session)
    refuse_if_settled(session)
    try:
        suggestion = await add_suggestion(
            db,
            session=session,
            user=user,
            movie_id=movie_id,
            tmdb_id=tmdb_id,
            title=title,
            year=year,
            poster_path=poster_path,
            overview=overview,
        )
    except AlreadyPutForward as already:
        suggestion = already.suggestion
    match = await record_vote(db, session=session, user=user, suggestion=suggestion, liked=True)
    return suggestion, match


async def session_suggestions(
    db: AsyncSession, *, session: MovieNightSession
) -> list[MovieNightSuggestion]:
    """Tonight's list, in the order everyone sees it (`agreement.list_order`)."""
    return list(
        (
            await db.execute(
                select(MovieNightSuggestion)
                .where(MovieNightSuggestion.session_id == session.id)
                .order_by(*list_order())
            )
        )
        .scalars()
        .all()
    )


async def watched_by_others(
    db: AsyncSession, *, session: MovieNightSession, user: Profile, movie_ids: list[uuid.UUID]
) -> dict[uuid.UUID, list[tuple[str, date]]]:
    """Who else in the session has seen each film, and when — #157's fourth point.

    **Everyone except the person asking.** "Have *I* seen it" is on the film's own page;
    what a card needs to say is whether the people you are choosing with have.

    Empty for every film until the S8 import runs — `watch_log` holds 0 rows today, which
    is why #157 put S7 after it.
    """
    if not movie_ids:
        return {}
    others = [person for person in await participants(db, session.id) if person != user.id]
    if not others:
        return {}

    rows = (
        await db.execute(
            select(WatchLog.movie_id, Profile.display_name, WatchLog.watched_at)
            .join(Profile, Profile.id == WatchLog.user_id)
            .where(
                WatchLog.movie_id.in_(movie_ids),
                WatchLog.user_id.in_(others),
                WatchLog.deleted_at.is_(None),
            )
            .order_by(WatchLog.watched_at.desc())
        )
    ).all()

    seen: dict[uuid.UUID, list[tuple[str, date]]] = {}
    for movie_id, name, watched_at in rows:
        # Most recent per person: "Mark saw it in March" is the useful sentence, not a
        # list of every time he has ever seen it.
        entries = seen.setdefault(movie_id, [])
        if any(existing[0] == name for existing in entries):
            continue
        entries.append((name, watched_at))
    return seen
