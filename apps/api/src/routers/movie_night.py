"""Movie night — §8.3's sessions: who is coming, when, and which film from the list (AT2, #474).

**Everyone on it, not admin and viewer.** A movie night is people on a sofa deciding what to
watch. Every read here is `CurrentUser` and every write `SignedInUser`.

The films are the one list everybody shares (`services/movie_list`); a night ranks it by who is
coming and chooses one (`services/movie_night/deciding.py`).

**Realtime is Postgres `LISTEN`/`NOTIFY` with SSE** (`DECISIONS.md` #113), not Supabase
Realtime — §8.4 names a product this app has never had. The listener's connection
discipline is `services/movie_night/realtime.py`'s whole subject.
"""

from __future__ import annotations

import asyncio
import json
import uuid
from collections.abc import AsyncIterator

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
    new_invite_token,
)
from src.models.notification import Notification, NotificationCategory
from src.models.profile import Profile
from src.routers.movies import Database
from src.schemas.movie_night import (
    CantMakeItRequest,
    CopyFilm,
    CopyFilmList,
    CopyPlaceResponse,
    MatchResponse,
    MoveRequest,
    MovieNightSessionListResponse,
    MovieNightSessionResponse,
    ParticipantResponse,
    PersonResponse,
    SendRequest,
    SessionCopyRequest,
    SessionCreateRequest,
    SettledResponse,
    SettleRequest,
)
from src.schemas.told import Told
from src.services.movie_list import copy_list, films_to_bring
from src.services.movie_night.closing import close_due
from src.services.movie_night.deciding import (
    cant_make_it,
    choose_another,
    end,
    move,
    moved_key,
    opened,
    pushes_about,
    settle,
    settled_key,
)
from src.services.movie_night.details import copy_places
from src.services.movie_night.inviting import about_the_films, with_the_time
from src.services.movie_night.presence import Progress, progress
from src.services.movie_night.realtime import broadcaster
from src.services.movie_night.sessions import (
    NightRefused,
    deliver_now,
    deliver_waiting,
    film_face,
    hold,
    invite_key,
    invite_title,
    participants,
    publish,
    refuse_if_over,
)
from src.services.notifications import queue_notification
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
    db: Database, session: MovieNightSession, reader: Profile
) -> MovieNightSessionResponse:
    """One night, as ``reader`` may see it."""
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
    head = (
        await db.get(MovieNightSuggestion, session.matched_suggestion_id)
        if session.matched_suggestion_id is not None
        else None
    )
    film = (await _film_cards(db, session, [head]))[0] if head is not None else None
    settled = None
    if session.settled_at_utc is not None and film is not None:
        by = await db.get(Profile, session.settled_by) if session.settled_by else None
        settled = SettledResponse(
            film=film,
            at=session.settled_at_utc,
            by=PersonResponse(id=by.id, displayName=by.display_name) if by is not None else None,
        )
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
                lastSeen=how_far[person_id].last_seen,
                cantMakeIt=how_far[person_id].cant_make_it_at is not None,
            )
            for person_id, name in people
        ],
        invitable=[PersonResponse(id=person_id, displayName=name) for person_id, name in others],
        startedById=session.created_by,
        match=film,
        settled=settled,
    )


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
        items=[await _response(db, session, user) for session in sessions],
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
    if recipients:
        await _send_to(db, session, user, recipients)
    else:
        await db.commit()
    await db.refresh(session)
    return await _response(db, session, user)


@router.get("/movie-night/{session_id}/copy", response_model=CopyFilmList)
async def films_to_copy(session_id: uuid.UUID, user: SignedInUser, db: Database) -> CopyFilmList:
    """The films a copy of this night can bring, by title (#477): not the one it came to (#479)."""
    old = await _session_for(db, session_id, user)
    films = await films_to_bring(db, old)
    return CopyFilmList(
        items=[
            CopyFilm(id=film.id, title=film.title, year=film.year, posterPath=film.poster_path)
            for film in sorted(films, key=lambda film: (film.title.casefold(), str(film.id)))
        ]
    )


@router.post(
    "/movie-night/{session_id}/copy",
    response_model=MovieNightSessionResponse,
    status_code=status.HTTP_201_CREATED,
)
async def copy_session(
    session_id: uuid.UUID, payload: SessionCopyRequest, user: SignedInUser, db: Database
) -> MovieNightSessionResponse:
    """A new night with another's people and films, and no upvotes (#476). The people are asked
    again, as for any new night; whoever can no longer sign in is left out."""
    await close_due(db)
    old = await _session_for(db, session_id, user)
    if payload.plannedStart is not None and payload.plannedStart <= utcnow():
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Pick a time that is still to come",
        )
    recipients = list(
        await db.scalars(
            select(Profile)
            .join(MovieNightParticipant, MovieNightParticipant.user_id == Profile.id)
            .where(*_CAN_BE_SENT, MovieNightParticipant.session_id == old.id, Profile.id != user.id)
            .order_by(Profile.display_name)
        )
    )
    session = MovieNightSession(
        id=uuid.uuid4(),
        created_by=user.id,
        invite_token=new_invite_token(),
        filters=old.filters or {},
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
    only = None if payload.films is None else set(payload.films)
    await copy_list(db, from_night=old, to_night=session.id, only=only)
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
    """ "Watch this" on a film from the list (AT2, #474): everyone else who is coming is told,
    once. With a null ``filmId``, "Choose another film"."""
    session = await _session_for(db, session_id, user, must_be_open=True)
    await hold(db, session)
    await opened(db, session=session, user=user)
    try:
        if payload.filmId is None:
            await choose_another(db, session=session, user=user)
        else:
            await settle(db, session=session, user=user, film_id=payload.filmId)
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
