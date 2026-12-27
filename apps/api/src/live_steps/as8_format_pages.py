"""AS8's second live write: copies whose format was changed forget the old format's disc page.

An edit does this by itself since AS8 (CT60-03); these were edited before. Each copy loses what
its page gave it and its lookup, and the next nightly disc spec run searches for the disc it now
is. On 27 Dec: 3 copies, all changed from Blu-ray to 4K.
"""

from __future__ import annotations

from collections.abc import Sequence

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.specs_backfill import SpecCandidate
from src.services.live_write import Change, Run, Step, pending_changes
from src.services.specs.backfill import forget_page_fields, pages_of_another_format


async def read(db: AsyncSession, run: Run) -> Sequence[Change]:
    """The copies as the app's own code would leave them (on the wrapper's session, which sends
    nothing), and the lookups and search results it would delete, named so that the snapshot
    holds them."""
    del run
    wrong = await pages_of_another_format(db)
    titles = {page.item.id: page.movie.title for page in wrong}
    gone: list[Change] = []
    for page in wrong:
        await forget_page_fields(db, page.item, page.lookup)
        if page.lookup is None:
            continue
        gone.append(Change("spec_lookups", page.lookup.id, None, page.movie.title))
        results = await db.scalars(
            select(SpecCandidate).where(SpecCandidate.lookup_id == page.lookup.id)
        )
        gone.extend(
            Change("spec_candidates", result.id, None, page.movie.title) for result in results
        )
    copies = [
        Change(change.table, change.key, change.to, titles[change.key["id"]])
        for change in pending_changes(db)
    ]
    return [*copies, *gone]


STEP = Step(
    "as8-format-pages",
    "Forget the disc page of every copy whose format was changed after it was read, so the "
    "copy is looked up again",
    read,
    also={"movies": "each copy's film, rewritten by the derived-fields trigger"},
)
