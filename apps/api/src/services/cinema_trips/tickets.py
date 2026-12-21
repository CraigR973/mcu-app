"""Tickets booked on a cinema trip — AN1 (#430).

Check tickets opens the cinema's own page, and the app never hears back, so a ticket here is
somebody's word for it. Anyone going (the proposer, or an invitee whose reply is Going) can say
they have booked: **"For everyone going"** writes a ticket for each person going at that moment
who has none for the trip's time; **"Just mine"** writes theirs alone. Somebody who says Going
afterwards is not covered.

Every write is a trip write (#346): the trip's row is locked first, the write names the revision it
was made against, and one against an old time is refused in words. A retry whose answer was lost
is answered with the trip as it is, and writes and pushes nothing twice.

**The others going are told once**, under the Movie night switch and its quiet hours, never
whoever said it; the push's key carries the trip's revision. Undo, by whoever said it, removes
exactly what that answer wrote, and tells nobody.
"""

from __future__ import annotations

import uuid
from datetime import datetime

from fastapi import status
from sqlalchemy import delete, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.cinema_trip import CinemaTrip, CinemaTripTicket
from src.models.profile import Profile
from src.schemas.cinema_trips import BookTickets, UndoTickets
from src.services.cinema_trips.trips import (
    _guard_open,
    _guard_revision,
    _invitees,
    _line,
    _push,
    _refuse,
    _told,
    _trip_for,
    current_tickets,
    going_people,
    tickets_of,
)


async def book(
    db: AsyncSession, user: Profile, trip_id: uuid.UUID, payload: BookTickets, now: datetime
) -> tuple[CinemaTrip, list[uuid.UUID]]:
    """ "For everyone going" or "Just mine". Returns the trip and the people to deliver to."""
    trip = await _trip_for(db, trip_id, user, lock=True)
    proposer = await db.get(Profile, trip.proposer_id)
    assert proposer is not None
    tickets = (await tickets_of(db, [trip.id])).get(trip.id, [])
    # This answer, already given: the retry of a send whose answer was lost, whatever has
    # happened to the trip since, is answered rather than refused (#346).
    if any(
        t.said_by == user.id
        and t.trip_revision == payload.revision
        and t.for_everyone == payload.forEveryone
        for t in tickets
    ):
        return trip, []
    _guard_open(trip, proposer, now)
    _guard_revision(trip, payload.revision)
    going = going_people(proposer, (await _invitees(db, [trip.id])).get(trip.id, []))
    if user.id not in {p.id for p in going}:
        raise _refuse(status.HTTP_409_CONFLICT, "Only somebody going can say they have booked")
    booked = current_tickets(trip, tickets)
    whom = [p for p in going if p.id not in booked] if payload.forEveryone else [user]
    whom = [p for p in whom if p.id not in booked]
    if not whom:
        # Everyone it would cover already has one: nothing to write, nobody to tell.
        return trip, []
    answer = uuid.uuid4()
    for person in whom:
        await db.execute(
            pg_insert(CinemaTripTicket)
            .values(
                id=uuid.uuid4(),
                trip_id=trip.id,
                profile_id=person.id,
                said_by=user.id,
                answer_id=answer,
                for_everyone=payload.forEveryone,
                trip_revision=trip.revision,
                starts_utc=trip.starts_utc,
                venue_name=trip.venue_name,
                created_at=now,
                updated_at=now,
            )
            .on_conflict_do_nothing(constraint="uq_cinema_trip_ticket")
        )
    await db.flush()

    others = [p for p in going if p.id != user.id]
    told = await _told(db, {p.id for p in others})
    which = "everyone" if payload.forEveryone else "mine"
    heading = (
        f"{user.display_name} booked the tickets for {trip.film_title}"
        if payload.forEveryone
        else f"{user.display_name} booked a ticket for {trip.film_title}"
    )
    for person in others:
        if person.id in told:
            await _push(
                db,
                trip,
                person.id,
                heading,
                _line(trip),
                f"cinema-trip-tickets:{trip.id}:{trip.revision}:{user.id}:{which}:{person.id}",
                now,
            )
    return trip, [p.id for p in others if p.id in told]


async def undo(
    db: AsyncSession, user: Profile, trip_id: uuid.UUID, payload: UndoTickets, now: datetime
) -> tuple[CinemaTrip, list[uuid.UUID]]:
    """Take back one answer: the tickets it wrote, and nothing else. Only whoever said it can."""
    trip = await _trip_for(db, trip_id, user, lock=True)
    proposer = await db.get(Profile, trip.proposer_id)
    assert proposer is not None
    written = list(
        (
            await db.scalars(
                select(CinemaTripTicket).where(
                    CinemaTripTicket.trip_id == trip.id,
                    CinemaTripTicket.answer_id == payload.answerId,
                )
            )
        ).all()
    )
    if not written:
        # Already taken back: a retry.
        return trip, []
    sayer = written[0].said_by
    if sayer != user.id:
        who = await db.get(Profile, sayer) if sayer is not None else None
        name = who.display_name if who is not None else "whoever said it"
        raise _refuse(status.HTTP_403_FORBIDDEN, f"Only {name} can take that back")
    _guard_open(trip, proposer, now)
    _guard_revision(trip, payload.revision)
    await db.execute(
        delete(CinemaTripTicket).where(
            CinemaTripTicket.trip_id == trip.id,
            CinemaTripTicket.answer_id == payload.answerId,
        )
    )
    await db.flush()
    return trip, []
