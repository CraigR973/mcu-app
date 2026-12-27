"""AS8's first live write: box sets whose discs disagree on a label show none (decision 6, #452).

The rule itself is ``services/specs/box_labels.py``; this writes it once over what was stored
before it. On 27 Dec: 31 labels in 4 boxes.
"""

from __future__ import annotations

from collections.abc import Sequence

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.movie import Movie
from src.services.live_write import Change, Run, Step
from src.services.specs.box_labels import boxes_that_disagree


async def read(db: AsyncSession, run: Run) -> Sequence[Change]:
    del run
    found = await boxes_that_disagree(db)
    films = {disc.movie_id for discs in found.values() for disc in discs}
    titles = {
        movie_id: title
        for movie_id, title in await db.execute(
            select(Movie.id, Movie.title).where(Movie.id.in_(films))
        )
    }
    return [
        Change(
            "collection_items",
            disc.id,
            {"release_label": None},
            f"{titles.get(disc.movie_id, '?')} · {box}",
        )
        for box, discs in found.items()
        for disc in discs
    ]


STEP = Step(
    "as8-box-labels",
    "Clear the release label of every disc in a box set whose discs disagree on it",
    read,
    also={"movies": "each disc's film, rewritten by the derived-fields trigger"},
)
