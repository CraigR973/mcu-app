"""Movie night — §8.3's sessions and §8.4's realtime swiping.

**Everyone on it, not admin and viewer.** A movie night is people on a sofa deciding what
to watch; there is no version of it where one of them may not vote. Every read here is
`CurrentUser` and every write `SignedInUser`.

**Who is in, and what they agree on** (AL4, #422) is `services/movie_night/agreement.py`; what
changes it is `sessions.py` (picking) and `deciding.py` (opening, finishing, not making it,
settling, and a new time). Each write holds the night first, and delivers what it had to say after
the commit. The morning after is `diary.py` (AL5).

**Realtime is Postgres `LISTEN`/`NOTIFY` with SSE** (`DECISIONS.md` #113), not Supabase
Realtime — §8.4 names a product this app has never had. The listener's connection
discipline is `services/movie_night/realtime.py`'s whole subject.
"""

from __future__ import annotations

import asyncio
import json
import uuid
from collections.abc import AsyncIterator
from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal

import structlog
from fastapi import APIRouter, HTTPException, status
from fastapi.responses import StreamingResponse
from sqlalchemy import select

from src.auth import CurrentUser, SignedInUser
from src.clock import utcnow
from src.models.movie import Movie
from src.models.movie_night import (
    MovieNightParticipant,
    MovieNightSession,
    MovieNightSuggestion,
    MovieNightVote,
    new_invite_token,
)
from src.models.notification import Notification, NotificationCategory
from src.models.profile import Profile
from src.routers.movies import Database, TmdbClient
from src.schemas.movie_night import (
    CandidateListResponse,
    CandidateResponse,
    CantMakeItRequest,
    ClosestFilmResponse,
    CopyPlaceResponse,
    DoneRequest,
    MatchResponse,
    MoveRequest,
    MovieNightSessionListResponse,
    MovieNightSessionResponse,
    OwnViewingResponse,
    ParticipantResponse,
    PersonFilmResponse,
    PersonResponse,
    SendRequest,
    SessionCreateRequest,
    SettledResponse,
    SettleRequest,
    SuggestionRequest,
    VoteRequest,
    VoteResponse,
    WatchedByResponse,
    WatchedRequest,
    WatchedResponse,
)
from src.schemas.told import Told
from src.services.movie_night.agreement import agreed_films, closest_films, lapsed_for
from src.services.movie_night.closing import close_due
from src.services.movie_night.deal import WORTH_A_REWATCH, DealtAs
from src.services.movie_night.deciding import (
    cant_make_it,
    choose_another,
    end,
    finish,
    move,
    moved_key,
    opened,
    pushes_about,
    settle,
    settled_key,
)
from src.services.movie_night.details import (
    best_ratings,
    copy_places,
    fill_suggestion_metadata,
    films_for_suggestions,
    imdb_details,
    people_history,
)
from src.services.movie_night.diary import (
    FilmInTrash,
    afterwards,
    for_themselves,
    london_day,
    say_watched,
    spoke_for_everyone,
    still_to_choose,
    still_to_say,
    take_it_back,
    viewings_that_evening,
)
from src.services.movie_night.home import watch_choices
from src.services.movie_night.inviting import about_the_films, with_the_time
from src.services.movie_night.presence import Progress, progress
from src.services.movie_night.realtime import broadcaster
from src.services.movie_night.sessions import (
    NightRefused,
    SuggestionRefused,
    deliver_now,
    deliver_waiting,
    ensure_seeded,
    everyone_done,
    film_face,
    hold,
    invite_key,
    invite_title,
    participants,
    publish,
    put_forward,
    record_vote,
    refuse_if_over,
    session_suggestions,
    the_evening,
)
from src.services.notifications import queue_notification
from src.services.own_phone import why_not_at_once
from src.services.told import what_became_of

logger = structlog.get_logger(__name__)

router = APIRouter(prefix="/api/v1", tags=["movie-night"])

#: How long the stream waits before sending a keep-alive comment. Proxies and phone
#: radios close an idle connection, and a movie night has long quiet stretches while
#: somebody reads a synopsis — without this the stream dies mid-session and looks like
#: the other person having stopped swiping.
HEARTBEAT_SECONDS = 20.0


async def _session_for(
    db: Database, session_id: uuid.UUID, user: Profile, *, must_be_open: bool = False
) -> MovieNightSession:
    """A session the caller is actually in.

    Before anything that changes a night, one that is due to close by itself is closed first
    (`closing.py`), so it cannot be voted on, added to or sent.
    """
    if must_be_open:
        await close_due(db)
    session = (
        await db.execute(
            select(MovieNightSession)
            .join(
                MovieNightParticipant,
                MovieNightParticipant.session_id == MovieNightSession.id,
            )
            .where(MovieNightSession.id == session_id, MovieNightParticipant.user_id == user.id)
        )
    ).scalar_one_or_none()
    if session is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="That movie night could not be found"
        )
    if must_be_open and session.status != "open":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="That movie night has ended"
        )
    return session


def _refused(exc: Exception) -> HTTPException:
    """What the night cannot take as it now is, in its own words."""
    return HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))


#: Who a movie night can be sent to: an active account that can actually sign in. A
#: profile with no PIN yet — the state migration 002 seeds — would get a night in a list
#: it cannot open.
_CAN_BE_SENT = (
    Profile.is_active.is_(True),
    Profile.deleted_at.is_(None),
    Profile.pin_hash.is_not(None),
)


async def _response(
    db: Database, session: MovieNightSession, reader: Profile, *, whole: bool = True
) -> MovieNightSessionResponse:
    """One night, as ``reader`` may see it. ``whole`` is the night's own page: a list of nights
    does without every film agreed on and the closest ones (AL4, #422)."""
    people = (
        await db.execute(
            select(Profile.id, Profile.display_name)
            .join(MovieNightParticipant, MovieNightParticipant.user_id == Profile.id)
            .where(MovieNightParticipant.session_id == session.id)
            .order_by(MovieNightParticipant.joined_at_utc, Profile.display_name, Profile.id)
        )
    ).all()
    present = [person_id for person_id, _ in people]
    asks = {
        ask.user_id: ask
        for ask in (
            await db.execute(
                select(Notification).where(
                    Notification.dedupe_key.in_(
                        [invite_key(session.id, person_id) for person_id in present]
                    )
                )
            )
        ).scalars()
    }
    others = (
        (
            await db.execute(
                select(Profile.id, Profile.display_name)
                .where(
                    *_CAN_BE_SENT,
                    Profile.id.not_in(present),
                )
                .order_by(Profile.display_name)
            )
        ).all()
        if session.status == "open"
        else []
    )
    found = await progress(db, session)
    # In the order everyone on it is named, which is the order who picked a film is named in too.
    how_far = {person_id: found.get(person_id, Progress()) for person_id, _ in people}
    now = utcnow()
    decided = await _decided(db, session, reader, how_far, whole=whole)
    news = (
        {
            push.user_id: push
            for push in await pushes_about(
                db, session.id, settled_key(session.id, session.settled_suggestion_id)
            )
        }
        if session.settled_suggestion_id is not None
        else {}
    )
    moves = {
        push.user_id: push for push in await pushes_about(db, session.id, moved_key(session.id))
    }

    def told(person_id: uuid.UUID, part: Progress) -> Told | None:
        """Of the night, until they have opened it: after that, what they have picked says more
        (AL3). Of the film, once it is settled, for everyone who is in but whoever settled it
        (AL4). Of a new time, for everyone but whoever moved it (AL5). Somebody who has had the
        night open since has seen the last two there; of what they have not, the latest counts."""
        if session.status != "open":
            return None
        unseen: list[Notification] = []
        moved = moves.get(person_id)
        if moved is not None and (part.last_seen is None or part.last_seen < moved.created_at_utc):
            unseen.append(moved)
        of_the_film = (
            session.settled_at_utc is not None and part.is_in and person_id != session.settled_by
        )
        seen_it = (
            session.settled_at_utc is not None
            and part.last_seen is not None
            and part.last_seen >= session.settled_at_utc
        )
        if of_the_film and not seen_it and person_id in news:
            unseen.append(news[person_id])
        if unseen:
            return what_became_of(max(unseen, key=lambda push: push.created_at_utc), now)
        if of_the_film and seen_it:
            return Told(state="told", at=part.last_seen)
        if session.settled_at_utc is not None and part.is_in:
            return None
        if person_id not in asks or part.last_seen is not None:
            return None
        return what_became_of(asks[person_id], now)

    return MovieNightSessionResponse(
        id=session.id,
        status="open" if session.status == "open" else "ended",
        filters=session.filters or {},
        inviteToken=session.invite_token,
        # The path a person shares. Composed here rather than as an absolute URL for the
        # reason Batch 17 and 27 both settled on: the API cannot know its own public
        # origin without trusting the `Host` header.
        invitePath=f"/movie-night/join/{session.invite_token}",
        participantCount=len(people),
        plannedStart=session.planned_start_utc,
        createdAt=session.created_at,
        endedAt=session.ended_at_utc,
        people=[
            ParticipantResponse(
                id=person_id,
                displayName=name,
                invited=person_id in asks,
                told=told(person_id, how_far[person_id]),
                added=how_far[person_id].added,
                lastSeen=how_far[person_id].last_seen,
                choosingNow=how_far[person_id].choosing_now(now),
                isIn=how_far[person_id].is_in,
                doneAt=how_far[person_id].done_at if how_far[person_id].is_done else None,
                cantMakeIt=how_far[person_id].cant_make_it_at is not None,
            )
            for person_id, name in people
        ],
        invitable=[PersonResponse(id=person_id, displayName=name) for person_id, name in others],
        startedById=session.created_by,
        match=decided.match,
        matches=decided.matches,
        closest=decided.closest,
        settled=decided.settled,
        lapsed=decided.lapsed,
        notToldBecause=(
            await why_not_at_once(db, reader, NotificationCategory.movie_night, now)
            if whole
            and session.status == "open"
            and session.settled_at_utc is None
            and how_far.get(reader.id, Progress()).is_done
            else None
        ),
        watched=await _watched(
            db,
            session,
            reader,
            how_far,
            {person_id: name for person_id, name in people},
            now,
            whole=whole,
        ),
    )


async def _watched(
    db: Database,
    session: MovieNightSession,
    reader: Profile,
    how_far: dict[uuid.UUID, Progress],
    names: dict[uuid.UUID, str],
    now: datetime,
    *,
    whole: bool,
) -> WatchedResponse | None:
    """AL5 (#422): from the morning after a settled night, whether they watched it. Also of a night
    logged before then, by the button that spoke for everyone who was in. Since AO1 (#434), from
    the morning after a night nobody settled, which film it was, if any."""
    if session.settled_suggestion_id is None and session.logged_at_utc is None:
        return await _which_was_it(db, session, reader, how_far, now)
    evening = the_evening(session)
    gone = evening is not None and evening[1] <= now
    film_id = session.settled_suggestion_id or session.logged_suggestion_id
    film = await db.get(MovieNightSuggestion, film_id) if film_id is not None else None
    if film is None or not (gone or session.logged_at_utc is not None):
        return None
    day = evening[0] if evening is not None else london_day(session.logged_at_utc or now)
    seen = await viewings_that_evening(db, film, how_far, day)
    for_everyone = spoke_for_everyone(session, how_far)
    watched = [
        person
        for person, part in how_far.items()
        if part.watched or (part.is_in and (for_everyone or person in seen))
    ]
    mine = how_far.get(reader.id, Progress())
    own = seen.get(reader.id)
    return WatchedResponse(
        day=day,
        asked=still_to_say(session, how_far, reader.id, seen, now),
        justYou=for_themselves(how_far, reader.id, seen),
        you=True if reader.id in watched else mine.watched,
        canUndo=mine.watched is not None,
        by=[PersonResponse(id=person, displayName=names[person]) for person in watched],
        viewing=(
            OwnViewingResponse(
                id=own.id,
                rating=float(own.personal_rating) if own.personal_rating is not None else None,
            )
            if whole and own is not None
            else None
        ),
        byRule=session.settled_late_at_utc is not None and session.settled_by is None,
    )


async def _which_was_it(
    db: Database,
    session: MovieNightSession,
    reader: Profile,
    how_far: dict[uuid.UUID, Progress],
    now: datetime,
) -> WatchedResponse | None:
    """AO1 (#434): the morning after a night nobody settled, which of its films it was, if any:
    asked of whoever was in until somebody says a film, and then the night is settled on it. "None
    of these" stays said here, with its Undo."""
    after = await afterwards(db, session, how_far)
    if after is None or after.gone > now:
        return None
    mine = how_far.get(reader.id, Progress())
    return WatchedResponse(
        day=after.day,
        asked=still_to_choose(after, how_far, reader.id, now),
        justYou=for_themselves(how_far, reader.id, after.diary),
        you=mine.watched,
        canUndo=mine.watched is not None,
        choices=await watch_choices(db, after.films),
        byRule=after.by_rule,
    )


@dataclass
class _Decided:
    """What a night has come to, as one reader may see it."""

    match: MatchResponse | None = None
    matches: list[MatchResponse] = field(default_factory=list)
    closest: list[ClosestFilmResponse] | None = None
    settled: SettledResponse | None = None
    lapsed: list[str] = field(default_factory=list)


async def _decided(
    db: Database,
    session: MovieNightSession,
    reader: Profile,
    how_far: dict[uuid.UUID, Progress],
    *,
    whole: bool,
) -> _Decided:
    """The film settled on, or else what everyone who is in agrees on, or what came closest.

    **A film settled on is no secret, and neither is a night that is over.** Until then what the
    others picked is told only to somebody who is in: to anybody else it would give away a list
    they may still pick from (#186).
    """
    found = _Decided()
    headline = (
        await db.get(MovieNightSuggestion, session.matched_suggestion_id)
        if session.matched_suggestion_id is not None
        else None
    )
    has_a_say = how_far.get(reader.id, Progress()).is_in
    if headline is not None and (
        has_a_say or session.status != "open" or session.settled_suggestion_id is not None
    ):
        found.match = (await _film_cards(db, session, [headline]))[0]
    if session.settled_at_utc is not None and found.match is not None:
        by = await db.get(Profile, session.settled_by) if session.settled_by else None
        found.settled = SettledResponse(
            film=found.match,
            at=session.settled_at_utc,
            by=PersonResponse(id=by.id, displayName=by.display_name) if by is not None else None,
        )
    if not whole or not has_a_say or found.settled is not None:
        return found

    who = [person for person, part in how_far.items() if part.is_in]
    agreed = [film.film for film in await agreed_films(db, session_id=session.id, who=who)]
    found.matches = await _film_cards(db, session, agreed)
    if session.status != "open":
        return found
    found.lapsed = [
        (await film_face(db, film))[0]
        for film in await lapsed_for(
            db, session_id=session.id, person=reader.id, agreed=[film.id for film in agreed]
        )
    ]
    if not agreed and everyone_done(how_far):
        near = await closest_films(db, session_id=session.id, who=who)
        names = {
            person.id: PersonResponse(id=person.id, displayName=person.display_name)
            for person in await db.scalars(select(Profile).where(Profile.id.in_(who)))
        }
        cards = await _film_cards(db, session, [film for film, _ in near])
        found.closest = [
            ClosestFilmResponse(
                film=card, pickedBy=[names[person] for person in who if person in picked]
            )
            for card, (_, picked) in zip(cards, near, strict=True)
        ]
    return found


async def _film_cards(
    db: Database, session: MovieNightSession, films: list[MovieNightSuggestion]
) -> list[MatchResponse]:
    """Films on a night's list, each with where its disc is, how long it runs and whether it was
    logged (Batch X12a, AE10's proposal D)."""
    on_the_shelf = [film.movie_id for film in films if film.movie_id is not None]
    movies = (
        {
            movie.id: movie
            for movie in await db.scalars(select(Movie).where(Movie.id.in_(on_the_shelf)))
        }
        if on_the_shelf
        else {}
    )
    places = await copy_places(db, list(movies))
    cards = []
    for film in films:
        title, year, poster = await film_face(db, film)
        movie = movies.get(film.movie_id) if film.movie_id is not None else None
        cards.append(
            MatchResponse(
                suggestionId=film.id,
                movieId=film.movie_id,
                title=title,
                year=year,
                posterPath=poster,
                runtimeMinutes=(movie.runtime_minutes if movie is not None else None)
                or film.runtime_minutes,
                places=[
                    CopyPlaceResponse(
                        location=copy.location, section=copy.section, shelf=copy.shelf
                    )
                    for copy in (places.get(movie.id, []) if movie is not None else [])
                ],
                loggedAt=(
                    session.logged_at_utc if session.logged_suggestion_id == film.id else None
                ),
            )
        )
    return cards


# ---------------------------------------------------------------------------
# Batch S7 — what a card has to say before somebody swipes on it
# ---------------------------------------------------------------------------


def _genre_names(movie: Movie | None) -> list[str]:
    if movie is None or not movie.genres:
        return []
    # TMDB's genres arrive as `[{"id": 28, "name": "Action"}, …]`.
    return [str(genre.get("name", "")) for genre in movie.genres[:4] if genre.get("name")]


def _top_cast(movie: Movie | None) -> list[str]:
    """Top billing, from the summary Batch 5 already denormalises onto the row.

    Reading `movie_credits` per card would be one query per film on a list of thirty.
    """
    if movie is None or not movie.top_cast_summary:
        return []
    return [
        str(person.get("name", "")) for person in movie.top_cast_summary[:4] if person.get("name")
    ]


async def _streaming_names(
    tmdb: TmdbClient, tmdb_id: int, user: Profile
) -> tuple[list[str], str | None]:
    """Where a film nobody owns can be watched — `DECISIONS.md` #157's second point.

    **Fails quietly to an empty list.** TMDB being slow or down should cost the card its
    streaming line, never the movie night.
    """
    try:
        providers = await tmdb.get_watch_providers(tmdb_id)
    except Exception:  # noqa: BLE001 - a missing streaming line must not fail the list
        return [], None
    country = providers.results.get(user.streaming_region or "GB")
    if country is None:
        return [], None
    return [provider.provider_name for provider in (country.flatrate or [])][:4], country.link


@router.get("/movie-night", response_model=MovieNightSessionListResponse)
async def list_sessions(user: CurrentUser, db: Database) -> MovieNightSessionListResponse:
    """The caller's sessions, newest first, and who a new one can be sent to.

    Nights that are due to close by themselves are closed first (`closing.py`): the list is where
    a forgotten night is noticed, so it is where it closes.
    """
    await close_due(db)
    await db.commit()
    sessions = list(
        (
            await db.execute(
                select(MovieNightSession)
                .join(
                    MovieNightParticipant,
                    MovieNightParticipant.session_id == MovieNightSession.id,
                )
                .where(MovieNightParticipant.user_id == user.id)
                .order_by(MovieNightSession.created_at.desc())
                .limit(20)
            )
        )
        .scalars()
        .all()
    )
    people = (
        await db.execute(
            select(Profile.id, Profile.display_name)
            .where(*_CAN_BE_SENT, Profile.id != user.id)
            .order_by(Profile.display_name)
        )
    ).all()
    return MovieNightSessionListResponse(
        items=[await _response(db, session, user, whole=False) for session in sessions],
        total=len(sessions),
        people=[PersonResponse(id=person_id, displayName=name) for person_id, name in people],
    )


async def _recipients(db: Database, user: Profile, user_ids: list[uuid.UUID]) -> list[Profile]:
    """Who a night is sent to: exactly the people named who can sign in, never the sender.

    AJ2 (#411): only those named, never "everyone". A name that cannot be sent is refused
    rather than skipped, so a night never quietly goes to fewer people than asked.
    """
    wanted = set(user_ids) - {user.id}
    query = select(Profile).where(*_CAN_BE_SENT, Profile.id != user.id, Profile.id.in_(wanted))
    recipients = list((await db.execute(query.order_by(Profile.display_name))).scalars().all())
    if len(recipients) != len(wanted):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Not everyone named can be asked to a movie night",
        )
    return recipients


async def _send_to(
    db: Database, session: MovieNightSession, user: Profile, recipients: list[Profile]
) -> None:
    """Put each recipient in the night and push it to them, once per person per night.

    Batch T4's send, shared since AE10 with starting a night (proposal A). The night is dealt
    first, with everyone in it, so "in neither diary" reads all their diaries and the push can
    say how many films are on it, or which one, once it is settled (AL4). Commits, then delivers.
    """
    await hold(db, session)
    try:
        refuse_if_over(session)
    except NightRefused as exc:
        raise _refused(exc) from exc
    present = set(await participants(db, session.id))
    now = utcnow()
    for person in recipients:
        if person.id not in present:
            db.add(
                MovieNightParticipant(
                    id=uuid.uuid4(), session_id=session.id, user_id=person.id, joined_at_utc=now
                )
            )
            await db.flush()
            await publish(db, session.id, "joined", {"userId": str(person.id)})
    await ensure_seeded(db, session=session)
    films = await about_the_films(db, session)
    for person in recipients:
        await queue_notification(
            db,
            user_id=person.id,
            category=NotificationCategory.movie_night,
            title=invite_title(user.display_name),
            body=await with_the_time(db, person.id, films, session.planned_start_utc),
            url=f"/movie-night/{session.id}",
            dedupe_key=invite_key(session.id, person.id),
            now=now,
        )
    await db.commit()
    await deliver_now(db, [person.id for person in recipients])


@router.post(
    "/movie-night", response_model=MovieNightSessionResponse, status_code=status.HTTP_201_CREATED
)
async def create_session(
    payload: SessionCreateRequest, user: SignedInUser, db: Database
) -> MovieNightSessionResponse:
    """§8.3 — start a movie night. The creator is its first participant.

    **AE10 (#355), proposal A: who is watching is picked as it starts, and the push goes at
    once**, as "Propose a trip" does. Of the 11 nights since 10 Sep only two ever had a
    second person: the night stalled at getting the other person in.
    """
    if payload.plannedStart is not None and payload.plannedStart <= utcnow():
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Pick a time that is still to come",
        )
    recipients = await _recipients(db, user, payload.userIds) if payload.userIds else []
    session = MovieNightSession(
        id=uuid.uuid4(),
        created_by=user.id,
        invite_token=new_invite_token(),
        filters=payload.filters,
        planned_start_utc=payload.plannedStart,
    )
    db.add(session)
    await db.flush()
    db.add(
        MovieNightParticipant(
            id=uuid.uuid4(), session_id=session.id, user_id=user.id, joined_at_utc=utcnow()
        )
    )
    await db.flush()
    if payload.film is not None:
        # Dealt before it goes on: a night that has a film on its list is never dealt any. Nobody
        # else is on the night yet, so "in nobody's diary" is worked out with everyone in mind.
        await ensure_seeded(db, session=session, also=[person.id for person in recipients])
        await _put_forward(db, session, user, payload.film)
    if recipients:
        await _send_to(db, session, user, recipients)
    else:
        await db.commit()
    await db.refresh(session)
    return await _response(db, session, user)


@router.post("/movie-night/join/{invite_token}", response_model=MovieNightSessionResponse)
async def join_session(
    invite_token: str, user: SignedInUser, db: Database
) -> MovieNightSessionResponse:
    """§8.3's acceptance — *"second user joins via URL"*.

    **Authenticated, unlike Batch 17's feed and Batch 27's gift page.** Those are read-only
    surfaces for people with no account; this one votes, and a vote has to belong to
    somebody. The token says *which session*, not *who*.

    The link to a night that is over still opens it for the people who were on it (AL3, #422).
    Joining is being on the night; the page opening it is what puts somebody in (AL4).
    """
    # A night that is due to close by itself is closed first, so its link stops working
    # on time (AE10's proposal E).
    await close_due(db)
    session = (
        await db.execute(
            select(MovieNightSession).where(MovieNightSession.invite_token == invite_token)
        )
    ).scalar_one_or_none()
    if session is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="That invite is not valid"
        )

    already = (
        await db.execute(
            select(MovieNightParticipant).where(
                MovieNightParticipant.session_id == session.id,
                MovieNightParticipant.user_id == user.id,
            )
        )
    ).scalar_one_or_none()
    if already is None and session.status != "open":
        # AL3 (#422): a link to a night that is over says so, where it used to say what it says
        # of a link that never was. That was to keep a wrong link from finding out which links
        # exist: nobody finds one of 2^128 by asking, and only people who are signed in can ask.
        # The night closed above, if it was due to, is closed for good.
        await db.commit()
        raise HTTPException(status_code=status.HTTP_410_GONE, detail="That movie night is over")
    if already is None:
        db.add(
            MovieNightParticipant(
                id=uuid.uuid4(), session_id=session.id, user_id=user.id, joined_at_utc=utcnow()
            )
        )
        await db.flush()
        await publish(db, session.id, "joined", {"userId": str(user.id)})
    await db.commit()
    return await _response(db, session, user)


@router.get("/movie-night/{session_id}", response_model=MovieNightSessionResponse)
async def read_session(
    session_id: uuid.UUID, user: CurrentUser, db: Database
) -> MovieNightSessionResponse:
    """One night. Reading it closes it if nobody touched it and it is due (AE10's proposal
    E), and says the caller has it open (proposal C): the night page reads it again every
    minute while it is on screen. The first time, it puts them in (AL4, #422)."""
    await close_due(db)
    session = await _session_for(db, session_id, user)
    await opened(db, session=session, user=user)
    await db.commit()
    return await _response(db, session, user)


@router.post("/movie-night/{session_id}/end", response_model=MovieNightSessionResponse)
async def end_session(
    session_id: uuid.UUID, user: SignedInUser, db: Database
) -> MovieNightSessionResponse:
    """Close it. Nobody new can join, and the votes stay. One still to come is called off, and
    everyone who could make it is told (AL5, #422)."""
    session = await _session_for(db, session_id, user)
    await end(db, session=session, user=user)
    await db.commit()
    await deliver_waiting(db, session.id)
    return await _response(db, session, user)


@router.post("/movie-night/{session_id}/move", response_model=MovieNightSessionResponse)
async def move_session(
    session_id: uuid.UUID, payload: MoveRequest, user: SignedInUser, db: Database
) -> MovieNightSessionResponse:
    """AL5 (#422) — a new time for a night, or a first one for a night that had none.

    Only whoever started it can move it, as only its proposer moves a cinema trip (#345).
    Everyone else on it is told, and asked again whether they can make it; the film settled on,
    and what everyone picked, stay.
    """
    session = await _session_for(db, session_id, user, must_be_open=True)
    if session.created_by != user.id:
        starter = await db.get(Profile, session.created_by)
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Only {starter.display_name if starter else 'whoever started it'} can move it",
        )
    await hold(db, session)
    await opened(db, session=session, user=user)
    try:
        await move(db, session=session, user=user, planned_start=payload.plannedStart)
    except NightRefused as exc:
        raise _refused(exc) from exc
    await db.commit()
    await deliver_waiting(db, session.id)
    return await _response(db, session, user)


@router.post("/movie-night/{session_id}/done", response_model=MovieNightSessionResponse)
async def say_done(
    session_id: uuid.UUID, payload: DoneRequest, user: SignedInUser, db: Database
) -> MovieNightSessionResponse:
    """AL4 (#422) — "I'm done", and "Pick more", which takes it back.

    Once everyone who is in has finished with nothing agreed, the films that came closest are
    told, with who picked them, and whoever finished earlier is sent a push. With ``userId``, a
    person who has finished stops waiting for somebody who opened the night and went quiet.
    """
    session = await _session_for(db, session_id, user, must_be_open=True)
    await hold(db, session)
    await opened(db, session=session, user=user)
    try:
        await finish(db, session=session, user=user, done=payload.done, waiting_for=payload.userId)
    except NightRefused as exc:
        raise _refused(exc) from exc
    await db.commit()
    await deliver_waiting(db, session.id)
    return await _response(db, session, user)


@router.post("/movie-night/{session_id}/cant-make-it", response_model=MovieNightSessionResponse)
async def say_cant_make_it(
    session_id: uuid.UUID, payload: CantMakeItRequest, user: SignedInUser, db: Database
) -> MovieNightSessionResponse:
    """AL4 (#422) — "Can't make it", and taking it back. A match no longer needs this person, and
    whoever started the night is told. Said from Home it does not count as opening the night."""
    session = await _session_for(db, session_id, user, must_be_open=True)
    try:
        await cant_make_it(db, session=session, user=user, can=not payload.cantMakeIt)
    except NightRefused as exc:
        raise _refused(exc) from exc
    await db.commit()
    await deliver_waiting(db, session.id)
    return await _response(db, session, user)


@router.post("/movie-night/{session_id}/settle", response_model=MovieNightSessionResponse)
async def settle_on(
    session_id: uuid.UUID, payload: SettleRequest, user: SignedInUser, db: Database
) -> MovieNightSessionResponse:
    """AL4 (#422) — "Watch this tonight": picking closes and everyone else who is in is told,
    once. With a null ``suggestionId``, "Choose another film", which opens picking again."""
    session = await _session_for(db, session_id, user, must_be_open=True)
    await hold(db, session)
    await opened(db, session=session, user=user)
    try:
        if payload.suggestionId is None:
            await choose_another(db, session=session, user=user)
        else:
            await settle(db, session=session, user=user, suggestion_id=payload.suggestionId)
    except NightRefused as exc:
        raise _refused(exc) from exc
    await db.commit()
    await deliver_waiting(db, session.id)
    return await _response(db, session, user)


@router.post("/movie-night/{session_id}/send", response_model=MovieNightSessionResponse)
async def send_session(
    session_id: uuid.UUID, payload: SendRequest, user: SignedInUser, db: Database
) -> MovieNightSessionResponse:
    """Batch T4, snag 11 — send tonight to the people ticked (AJ2, #411: only them).

    It puts them in the night, so it is already in their list before they open anything,
    and it pushes a notification that opens this night rather than the app's front page.
    One push per person per night: sending twice does not buzz a phone twice. Their
    notification settings and quiet hours apply, as to every other push.
    """
    session = await _session_for(db, session_id, user, must_be_open=True)
    recipients = await _recipients(db, user, payload.userIds)
    await _send_to(db, session, user, recipients)
    return await _response(db, session, user)


@router.get("/movie-night/{session_id}/candidates", response_model=CandidateListResponse)
async def list_candidates(
    session_id: uuid.UUID,
    user: CurrentUser,
    db: Database,
    tmdb: TmdbClient,
) -> CandidateListResponse:
    """Tonight's list — **Batch S7 rebuilt this from a deck into a shortlist.**

    Batch 35 dealt each person a random hand of films from the collection and hid what
    they had swiped. `DECISIONS.md` #157 replaced the input side: anyone suggests, everyone
    sees the same list, and a film outside the Archive can be on it.

    **The card answers "what is this and have they seen it"** before a swipe — cast,
    runtime, genres, where it streams if nobody owns it, and which of the *other*
    participants have watched it and when. Since AE10 a film the night dealt also says why
    it is there (``dealtAs``), and reading the list says the caller has the night open.
    """
    session = await _session_for(db, session_id, user)
    await ensure_seeded(db, session=session)
    await opened(db, session=session, user=user)
    suggestions = await session_suggestions(db, session=session)
    await db.commit()

    movies, by_tmdb = await films_for_suggestions(db, suggestions)
    await fill_suggestion_metadata(db, suggestions, by_tmdb, tmdb)
    people, history = await people_history(db, session.id, list(movies))
    best = await best_ratings(db, [person_id for person_id, _ in people], list(movies))
    places = await copy_places(db, list(movies))

    names = {
        person_id: name
        for person_id, name in (await db.execute(select(Profile.id, Profile.display_name))).all()
    }
    my_votes = {
        vote.suggestion_id: vote.liked
        for vote in (
            await db.execute(
                select(MovieNightVote).where(
                    MovieNightVote.session_id == session.id,
                    MovieNightVote.user_id == user.id,
                )
            )
        ).scalars()
        if vote.suggestion_id is not None
    }

    # No request-pool connection is held while fetching streaming availability.
    await db.commit()
    items: list[CandidateResponse] = []
    for suggestion in suggestions:
        face = movies.get(suggestion.movie_id) if suggestion.movie_id else None
        movie = face or (by_tmdb.get(suggestion.tmdb_id) if suggestion.tmdb_id else None)
        copies = places.get(movie.id, []) if movie else []
        streaming: list[str] = []
        streaming_link = None
        provider_id = movie.tmdb_id if movie else suggestion.tmdb_id
        has_place = any(copy.location or copy.section or copy.shelf for copy in copies)
        if not has_place and provider_id is not None:
            streaming, streaming_link = await _streaming_names(tmdb, provider_id, user)
        imdb_id, imdb_rating, imdb_votes, imdb_checked = imdb_details(movie, suggestion)
        viewers = []
        for person_id, name in people:
            watched, rating = (
                history.get((movie.id, person_id), (None, None)) if movie else (None, None)
            )
            viewers.append(
                PersonFilmResponse(
                    personId=person_id,
                    personName=name,
                    lastWatchedAt=watched,
                    personalRating=float(rating) if rating is not None else None,
                )
            )
        items.append(
            CandidateResponse(
                suggestionId=suggestion.id,
                movieId=suggestion.movie_id,
                tmdbId=suggestion.tmdb_id,
                # The film's own title, year and poster when it is on the shelf (X12a).
                title=face.title if face else suggestion.title,
                year=face.year if face else suggestion.year,
                posterPath=(face.poster_path or suggestion.poster_path)
                if face
                else suggestion.poster_path,
                overview=suggestion.overview,
                runtimeMinutes=(movie.runtime_minutes if movie else None)
                or suggestion.runtime_minutes,
                genres=_genre_names(movie),
                cast=_top_cast(movie),
                suggestedBy=names.get(suggestion.suggested_by) if suggestion.suggested_by else None,
                suggestedById=suggestion.suggested_by,
                suggestedAt=suggestion.created_at_utc,
                streamingOn=streaming,
                watchedBy=[
                    WatchedByResponse(
                        personName=p.personName, watchedAt=p.lastWatchedAt.isoformat()
                    )
                    for p in viewers
                    if p.personId != user.id and p.lastWatchedAt is not None
                ],
                people=viewers,
                locations=[
                    CopyPlaceResponse(location=c.location, section=c.section, shelf=c.shelf)
                    for c in copies
                ],
                imdbId=imdb_id,
                imdbRating=float(imdb_rating) if imdb_rating is not None else None,
                imdbVotes=imdb_votes,
                imdbCheckedAt=imdb_checked,
                streamingLink=streaming_link,
                myVote=my_votes.get(suggestion.id),
                dealtAs=_dealt_as(suggestion, face, viewers, best),
            )
        )

    return CandidateListResponse(items=items, total=len(items))


def _dealt_as(
    suggestion: MovieNightSuggestion,
    movie: Movie | None,
    viewers: list[PersonFilmResponse],
    best: dict[uuid.UUID, Decimal],
) -> DealtAs | None:
    """Why a film the night dealt is on it, read now (AE10's proposal B).

    Someone in the night rated it 4½ or 5: worth a rewatch. Nobody in the night has a viewing
    of it: in neither diary. A film somebody put forward is there because they did.
    """
    if suggestion.suggested_by is not None or movie is None:
        return None
    if best.get(movie.id, Decimal(0)) >= WORTH_A_REWATCH:
        return "worthARewatch"
    if all(viewer.lastWatchedAt is None for viewer in viewers):
        return "inNeitherDiary"
    return None


@router.post(
    "/movie-night/{session_id}/suggestions",
    response_model=CandidateListResponse,
    status_code=status.HTTP_201_CREATED,
)
async def suggest_film(
    session_id: uuid.UUID,
    payload: SuggestionRequest,
    user: SignedInUser,
    db: Database,
    tmdb: TmdbClient,
) -> CandidateListResponse:
    """Put a film forward — `DECISIONS.md` #157's first and second points.

    **Anyone in the session, and any film.** Not admin-gated and not restricted to the
    Archive: a movie night where one person may not name a film is not one, and the point
    of allowing films nobody owns is that "shall we rent something" is a real answer.

    **It is their pick as well** (AL2, #422), so it can complete a match, which is then told
    to everyone as any other is. Not once a film is settled on (AL4).
    """
    session = await _session_for(db, session_id, user, must_be_open=True)
    await hold(db, session)
    await opened(db, session=session, user=user)
    added = await _put_forward(db, session, user, payload)
    await db.commit()
    await deliver_waiting(db, session.id)
    answer = await list_candidates(session_id, user, db, tmdb)
    answer.addedId = added.id
    return answer


async def _put_forward(
    db: Database, session: MovieNightSession, user: Profile, film: SuggestionRequest
) -> MovieNightSuggestion:
    """One film onto a night's list as this person's idea, and their pick. The caller commits."""
    try:
        added, _ = await put_forward(
            db,
            session=session,
            user=user,
            movie_id=film.movieId,
            tmdb_id=film.tmdbId,
            title=film.title,
            year=film.year,
            poster_path=film.posterPath,
            overview=film.overview,
        )
    except (SuggestionRefused, NightRefused) as exc:
        raise _refused(exc) from exc
    return added


@router.post("/movie-night/{session_id}/votes", response_model=VoteResponse)
async def cast_vote(
    session_id: uuid.UUID, payload: VoteRequest, user: SignedInUser, db: Database
) -> VoteResponse:
    """§8.4 — one swipe, and the match if it completed one.

    **Cast on a suggestion since Batch S7**, not on a film: that is what lets everyone vote
    on anyone's suggestion and what lets a film with no `movies` row be voted on at all.
    """
    session = await _session_for(db, session_id, user, must_be_open=True)
    suggestion = await db.get(MovieNightSuggestion, payload.suggestionId)
    if suggestion is None or suggestion.session_id != session.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="That film is not on tonight's list"
        )

    await hold(db, session)
    await opened(db, session=session, user=user)
    try:
        match = await record_vote(
            db, session=session, user=user, suggestion=suggestion, liked=payload.liked
        )
    except NightRefused as exc:
        raise _refused(exc) from exc
    await db.commit()
    # Batch T4: "It's a match" goes out now. It used to wait for a job that never ran.
    await deliver_waiting(db, session.id)
    # AE10's card says where the disc is (proposal D).
    cards = await _film_cards(db, session, [suggestion]) if match is not None else []
    return VoteResponse(recorded=True, match=cards[0] if cards else None)


@router.post("/movie-night/{session_id}/log", response_model=MovieNightSessionResponse)
async def say_whether_watched(
    session_id: uuid.UUID,
    user: SignedInUser,
    db: Database,
    payload: WatchedRequest | None = None,
) -> MovieNightSessionResponse:
    """AL5 (#422) — "Did you watch it?", asked the morning after a settled night: for everyone who
    was in, for the caller alone, or neither. With a null ``watched``, the caller takes it back.

    AE10 (#355) logged the match, for everyone, as soon as there was one. Now only a film settled
    on can be, and each viewing is dated the evening it was for. With no body it is "yes, for
    everyone", as a build from before AL5 asks it. A film nobody owns gets its row from the
    suggestion's snapshot, with no copy.
    """
    await close_due(db)
    session = await _session_for(db, session_id, user)
    said = payload or WatchedRequest()
    try:
        if said.watched is None:
            await take_it_back(db, session=session, user=user)
        else:
            await say_watched(
                db,
                session=session,
                user=user,
                watched=said.watched,
                everyone=said.everyone,
                suggestion_id=said.suggestionId,
            )
    except (NightRefused, FilmInTrash) as exc:
        raise _refused(exc) from exc
    await db.commit()
    await db.refresh(session)
    return await _response(db, session, user)


async def _events(session_id: uuid.UUID) -> AsyncIterator[str]:
    """Server-Sent Events for one session, fed by the `LISTEN` connection.

    The heartbeat is a comment line, which SSE defines as ignorable — it keeps proxies and
    phone radios from closing a connection that is merely quiet, without the browser having
    to know about it.
    """
    queue = await broadcaster.subscribe(str(session_id))
    try:
        yield ": connected\n\n"
        while True:
            try:
                event = await asyncio.wait_for(queue.get(), timeout=HEARTBEAT_SECONDS)
            except TimeoutError:
                yield ": keep-alive\n\n"
                continue
            yield f"data: {json.dumps(event)}\n\n"
    finally:
        # Runs when the browser goes away, which is how the listening connection is
        # eventually released — see #113 on why that matters.
        await broadcaster.unsubscribe(str(session_id), queue)


@router.get("/movie-night/{session_id}/events")
async def session_events(
    session_id: uuid.UUID, user: CurrentUser, db: Database
) -> StreamingResponse:
    """§8.4's realtime sync. `LISTEN`/`NOTIFY` over SSE, per `DECISIONS.md` #113.

    Opening the stream says the caller has the night open (AE10's proposal C); the write is
    committed before streaming starts, so no request connection is held by the stream.
    """
    session = await _session_for(db, session_id, user)
    await opened(db, session=session, user=user)
    await db.commit()
    return StreamingResponse(
        _events(session_id),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-store", "X-Accel-Buffering": "no"},
    )
