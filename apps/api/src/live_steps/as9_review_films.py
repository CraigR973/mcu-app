"""AS9's live write: the cinema films waiting for a check that a rule settles, at the owner's word.

Each is settled as a tap on "Cinema films to check" settles it (`review.decide`), by the rules of
#452's choice 7. **This is run by hand and is not part of the 08:00 job**: the rules were approved
for the films that had waited since November, and the job's own rule (`identity.identify`) stays as
it is. A film no rule settles is left for a person, and so is one with no showing to come.

**The list moves every morning**, as cinemas add and drop films, so the count and the hash are of
the day they were read: dry-run it again before asking.
"""

from __future__ import annotations

import uuid
from collections import defaultdict
from collections.abc import Sequence
from datetime import date, timedelta

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.cinema import CinemaFilm, CinemaScreening
from src.schemas.cinemas import ReviewDecision
from src.services.cinemas import identity
from src.services.cinemas.metadata import Candidate, Metadata
from src.services.cinemas.review import decide, review_key, review_list
from src.services.live_write import Run, Step

#: Rule 2: a film's first UK cinema date this close to the listing's first showing is its opening.
OPENING = timedelta(days=30)
#: Rule 3: how many times the next film's TMDB votes the best known must have.
CLEAR_LEAD = 5


def settles(
    title: identity.Title, candidates: Sequence[Candidate], unread_votes: int, opens: date
) -> tuple[int, str] | None:
    """The film a rule picks for a listing, and that rule in words; None leaves it to a person.

    ``unread_votes`` is the most votes any film of the title has that the lookup named and did not
    read: one there counts as a second film.
    """
    named = [c for c in candidates if any(c.as_identity().called(n) for n in title.names)]
    if len(named) == 1 and unread_votes == 0:
        return named[0].tmdb_id, "the only film of its title"
    if title.rerun_label is None:
        opening = [
            c.tmdb_id
            for c in named
            if (first := c.as_identity().first_uk_release) and abs(first - opens) <= OPENING
        ]
        if len(opening) == 1:
            return opening[0], "the only one opening in UK cinemas then"
    if title.strand and named:
        best, *rest = sorted(named, key=lambda c: -c.vote_count)
        following = max([unread_votes, *(c.vote_count for c in rest)])
        if best.vote_count >= CLEAR_LEAD * following:
            return best.tmdb_id, "a cinema's strand, and by far the best known of its title"
    return None


def _record(film: CinemaFilm) -> Metadata | None:
    try:
        return Metadata.model_validate((film.evidence or {}).get("metadata"))
    except ValueError:
        return None


async def settled(db: AsyncSession, run: Run) -> list[tuple[str, str, int, str]]:
    """Each review item a rule settles: its key, its title, the film and the rule."""
    waiting = [item.key for item in (await review_list(db, run.now)).items]
    groups: dict[str, list[CinemaFilm]] = defaultdict(list)
    for film in (
        await db.scalars(
            select(CinemaFilm)
            .where(CinemaFilm.identity_status == "review", CinemaFilm.deleted_at.is_(None))
            .order_by(CinemaFilm.source, CinemaFilm.source_key)
        )
    ).all():
        groups[review_key(film)].append(film)
    opens: dict[uuid.UUID, date] = {
        film: first
        for film, first in (
            await db.execute(
                select(CinemaScreening.film_id, func.min(CinemaScreening.local_date))
                .where(CinemaScreening.deleted_at.is_(None))
                .group_by(CinemaScreening.film_id)
            )
        ).all()
    }
    found = []
    for key in sorted(waiting):
        films = groups[key]
        records = [record for film in films if (record := _record(film))]
        candidates = {c.tmdb_id: c for record in records for c in record.candidates}
        first = min(opens[film.id] for film in films if film.id in opens)
        picks = {
            settles(
                identity.read_title(film.title, first),
                list(candidates.values()),
                max((record.unread_votes for record in records), default=0),
                first,
            )
            for film in films
        }
        # Two of its listings read two ways is not a rule's answer.
        if len(picks) == 1 and (pick := picks.pop()):
            found.append((key, films[0].title, *pick))
    return found


async def act(db: AsyncSession, run: Run) -> None:
    for key, _, tmdb_id, _ in await settled(db, run):
        await decide(db, key, ReviewDecision(tmdbId=tmdb_id), run.admin, run.now)


STEP = Step.through_the_app(
    "as9-review-films",
    "Settle the cinema films waiting for a check that a rule can settle",
    act,
)
