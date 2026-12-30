"""The morning of a planned night — AL5 (#422).

A cinema trip has reminded everyone on its day since AC5 (#345). A night planned a week ahead
never did: nobody was told of it again after they were asked.

Queued by the reminder pass (`services/reminders.py`, 08:00 UTC), beside the trips, for each night
planned for today in London and still to start. It goes to everyone on it who has not said they
can't make it, whoever started it among them, and says the one thing left to do. Not to somebody
who was asked, or told of a new time, today: they have just heard.
"""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.movie_night import MovieNightSession, MovieNightSuggestion
from src.models.profile import Profile
from src.services.movie_night.deciding import moved_key, pushes_about, reminder_key
from src.services.movie_night.presence import Progress, progress
from src.services.movie_night.sessions import clock, film_face, invite_key, tell

LONDON = ZoneInfo("Europe/London")


def london_day(now: datetime) -> date:
    """The day it is in London at ``now`` (naive UTC)."""
    return now.replace(tzinfo=UTC).astimezone(LONDON).date()


#: From five a night is "tonight"; a matinee is "today".
EVENING_HOUR = 17


def _names(people: list[str]) -> str:
    return people[0] if len(people) == 1 else f"{', '.join(people[:-1])} and {people[-1]}"


def _to_do(film: str | None, part: Progress, started_it: bool) -> str:
    if film is not None:
        return f"The film is {film}."
    if part.last_seen is None and not started_it:
        return "Tap to see the list, or to say you can't make it."
    return "No film chosen yet. Tap to choose."


async def remind_planned(db: AsyncSession, now: datetime) -> tuple[int, int]:
    """Queue the reminder for every night planned for later today. Returns (nights, notifications
    written). The same night is not reminded of twice, unless it has moved since."""
    today = london_day(now)
    nights = [
        night
        for night in await db.scalars(
            select(MovieNightSession)
            .where(
                MovieNightSession.status == "open",
                MovieNightSession.planned_start_utc > now,
                MovieNightSession.planned_start_utc < now + timedelta(days=1),
            )
            .order_by(MovieNightSession.planned_start_utc, MovieNightSession.id)
        )
        if night.planned_start_utc is not None
        and london_day(night.planned_start_utc) == today
        and london_day(night.created_at) < today
    ]
    reminded = written = 0
    for night in nights:
        assert night.planned_start_utc is not None  # the query's own condition
        people = {
            who: part
            for who, part in (await progress(db, night)).items()
            if part.cant_make_it_at is None
        }
        heard_today = {
            push.user_id
            for about in (invite_key(night.id), moved_key(night.id))
            for push in await pushes_about(db, night.id, about)
            if london_day(push.created_at_utc) == today
        }
        names = {
            who: name
            for who, name in (
                await db.execute(
                    select(Profile.id, Profile.display_name).where(Profile.id.in_(people))
                )
            ).tuples()
        }
        settled = (
            await db.get(MovieNightSuggestion, night.settled_suggestion_id)
            if night.settled_suggestion_id is not None
            else None
        )
        film = (await film_face(db, settled))[0] if settled is not None else None
        local = night.planned_start_utc.replace(tzinfo=UTC).astimezone(LONDON)
        day = "tonight" if local.hour >= EVENING_HOUR else "today"
        sent = 0
        for person, part in people.items():
            if person in heard_today:
                continue
            others = [names[who] for who in people if who != person]
            company = f", with {_names(others)}" if others else ""
            sent += await tell(
                db,
                session=night,
                user_id=person,
                title=f"Movie night {day}",
                body=f"{clock(night.planned_start_utc)}{company}. "
                f"{_to_do(film, part, person == night.created_by)}",
                key=f"{reminder_key(night.id)}{night.planned_start_utc:%Y%m%dT%H%M}:{person}",
                now=now,
            )
        reminded += sent > 0
        written += sent
    return reminded, written
