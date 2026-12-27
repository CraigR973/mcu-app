"""AS8's third live write: the completion sets rebuilt from TMDB, at the owner's word on counts.

The same refresh as "Refresh from TMDB" on Completion, which any admin may tap. What this way
adds is the dry run first, a refusal if TMDB's answer has moved since, all sets or none, and
an entry on the Audit log. It reads TMDB (about 200 requests, under a minute) and changes
nothing there.

**The hash holds only while TMDB says the same.** A new vote, poster or credit between the dry
run and the write changes the plan, and the write refuses: dry-run it again and ask again.
"""

from __future__ import annotations

from collections.abc import Sequence

from sqlalchemy.ext.asyncio import AsyncSession

from src.services.completion import refresh_sets
from src.services.live_write import Change, Refused, Run, Step, pending_changes
from src.tmdb import TMDBClient


async def read(db: AsyncSession, run: Run) -> Sequence[Change]:
    """What the refresh would leave on the wrapper's session, which sends nothing."""
    del run
    async with TMDBClient() as tmdb:
        result = await refresh_sets(db, tmdb)
    if result.errors:
        raise Refused(
            f"{len(result.errors)} sets could not be read from TMDB, so this would not be the "
            f"whole refresh: {'; '.join(result.errors)[:500]}"
        )
    return pending_changes(db)


STEP = Step(
    "as8-refresh-sets",
    "Rebuild the actor and director sets from TMDB",
    read,
    also={
        "completion_exclusions": 'a set that goes takes its "Doesn\'t count" marks with it',
    },
)
