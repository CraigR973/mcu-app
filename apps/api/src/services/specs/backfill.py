"""The Blu-ray.com backfill — Batch T7, `DECISIONS.md` #202 within #110.

**One batch does two things, in this order:**

1. **Search, on Brave.** Up to :data:`SEARCHES_PER_RUN` Blu-ray and 4K discs without specs
   are searched for, one search each. The matcher (``candidates.py``) either accepts one
   page or leaves the disc for Craig with the candidates and a reason. A disc left for
   Craig whose film has been identified since its search is searched once more, first,
   under the film's own title (Batch T10). A disc the first search found no UK page for is
   searched once more, harder: its title in quotes with its year, under its UK title where
   TMDB's differs; still with none, it is skipped as having no UK page (Batch AI1, #406).
2. **Fetch, from Blu-ray.com.** Up to :data:`FETCHES_PER_RUN` accepted pages are fetched by
   the existing runner's rules: exact release URLs only, five seconds apart, and a 403 or
   429 halts the whole integration until an owner decision. A page the matcher chose must
   show the film's year before its specs are written; a page Craig chose is his call. A
   page that moved to a new address for the same release is followed once and kept at its
   new address; one sent anywhere else goes straight back to Craig (Batch U1).

**Nothing is fetched until a page is accepted**, and nothing here searches Blu-ray.com.

**A disc's lookup is stamped with the film the copy was on when the matcher decided** (AG4,
`services/found_for.py`). A correction of the film, or a move of the copy, makes the page answer
another film: the nightly job forgets it, page and fields, before this batch runs, and the disc
is searched again, unless a person chose the page (#380, retired into AG4).

**Spend is capped twice:** per batch, and per calendar month at
:data:`MONTHLY_SEARCH_CEILING`, which covers the whole backfill with room for retries: about
£2 beyond Brave's $5 of monthly credit at most.

**The 10 discs specced on 10 Sep.** Those specs sit on rows the 18 Sep refresh put in the
Trash, and at least two came from US pages (region A). So the old page is added to the
disc's candidates, and its specs are copied across only when the search shows that page is
a UK edition of the right film and format. Otherwise the disc goes the ordinary way.
"""

from __future__ import annotations

import asyncio
import re
import uuid
from collections.abc import Awaitable, Callable, Sequence
from dataclasses import dataclass, replace
from datetime import date, datetime, time, timedelta
from typing import Literal, Protocol
from urllib.parse import urlsplit

import httpx
import structlog
from sqlalchemy import and_, case, delete, exists, func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.sql.elements import ColumnElement

from src.clock import utcnow
from src.config import settings
from src.matching.engine import searchable_title
from src.models.collection_item import CollectionItem, owned_copy
from src.models.identify import IdentifyRun
from src.models.movie import Movie
from src.models.reviews import ReviewRun
from src.models.specs_backfill import SpecCandidate, SpecLookup, SpecRun
from src.services.found_for import stamp, stamp_of, stamp_of_copy
from src.services.identify.doubts import (
    SPECS_IN_DOUBT,
    SPECS_KEPT,
    doubt_from_page,
    spec_page_name,
)
from src.services.specs.bluray_com import (
    OutOfBounds,
    canonical_release_url,
    extract_year,
    is_release_url,
    page_format,
)
from src.services.specs.box_labels import settle_box_label
from src.services.specs.candidates import (
    IMPORT_CUTOFF,
    NO_UK_PAGE,
    Candidate,
    Disc,
    Verdict,
    decide,
    harder_query,
    judge,
    older_than_the_other_film,
    search_query,
    searched_harder,
    sharper_reason,
)
from src.services.specs.editions import (
    EditionKind,
    SettledEdition,
    page_edition,
    settled_edition,
)
from src.services.specs.runner import (
    MIN_INTERVAL_SECONDS,
    IntegrationHalted,
    PageMoved,
    apply_specs,
    fetch_page,
    get_state,
)
from src.services.specs.search import BraveError, BraveNotConfigured, SearchHit
from src.services.specs.shelves import Place, standard_pick
from src.services.title_key import Strictness, same_title
from src.tmdb import TMDBClient

logger = structlog.get_logger(__name__)

#: Brave searches one batch may send: about nine nights for the ~1,250 discs.
SEARCHES_PER_RUN = 150
#: Blu-ray.com pages one batch may fetch. Five seconds apart, 150 take about 13 minutes.
FETCHES_PER_RUN = 150
#: Brave searches in a calendar month, all batches together. The backfill is ~1,250.
MONTHLY_SEARCH_CEILING = 1_500
RUN_STALE_AFTER = timedelta(minutes=30)
MAX_FAILURES_IN_A_ROW = 5
#: A page that will not load after this many batches goes back to Craig.
MAX_FETCH_ATTEMPTS = 3
#: A film's year and its disc page's year may differ by one: a festival or UK date.
YEAR_TOLERANCE = 1

#: The discs in scope, as their best physical format. DVDs are out: their pages live
#: under `/dvd/`, which #110's predicate does not allow.
BACKFILL_FORMATS = ("4k_uhd", "blu_ray")

NOT_CONFIGURED = "Searching is not set up: BRAVE_SEARCH_API_KEY is missing."

StartReason = Literal["started", "running", "halted", "nothing_due"]
PhaseOutcome = Literal["done", "budget", "failed", "not_configured", "halted"]


class Searcher(Protocol):
    """What a batch needs from Brave. :class:`~src.services.specs.search.BraveSearch` is one."""

    search_calls: int

    @property
    def configured(self) -> bool: ...

    @property
    def attempts_per_search(self) -> int: ...

    async def search(
        self, query: str, *, count: int = ..., country: str = ...
    ) -> list[SearchHit]: ...


@dataclass(frozen=True)
class PhaseEnd:
    outcome: PhaseOutcome
    message: str | None = None


# ---------------------------------------------------------------------------
# Which discs
# ---------------------------------------------------------------------------


def _format_sql() -> ColumnElement[str | None]:
    return case(
        *((CollectionItem.formats.contains([code]), code) for code in BACKFILL_FORMATS),
        else_=None,
    )


def _in_scope() -> tuple[ColumnElement[str | None], list[ColumnElement[bool]]]:
    """Owned Blu-ray and 4K discs of live films, and the format each is looked up as."""
    fmt = _format_sql()
    return fmt, [owned_copy(), Movie.deleted_at.is_(None), fmt.is_not(None)]


@dataclass(frozen=True)
class DiscRow:
    item_id: uuid.UUID
    movie_id: uuid.UUID
    title: str
    identified: bool
    year: int | None
    format_code: str
    grouping: str | None
    catalogued_on: date | None = None
    aliases: tuple[str, ...] = ()
    tmdb_id: int | None = None

    @property
    def disc(self) -> Disc:
        return Disc(
            title=searchable_title(self.title, identified=self.identified),
            year=self.year,
            format_code=self.format_code,
            grouping=self.grouping,
            catalogued_on=self.catalogued_on,
            aliases=self.aliases,
        )


def catalogued_on(import_source_row: int | None, added_at_utc: datetime | None) -> date | None:
    """When a copy entered the catalogue, for the matcher's first rule (AI1): an imported copy
    by the import's last day, any other by the day it was added."""
    if import_source_row is not None:
        return IMPORT_CUTOFF
    return added_at_utc.date() if added_at_utc is not None else None


async def discs_to_search(
    db: AsyncSession, *, limit: int, first: set[uuid.UUID] | None = None
) -> list[DiscRow]:
    """Discs without specs that have never been searched for; films in ``first`` first."""
    fmt, conditions = _in_scope()
    searched = select(SpecLookup.id).where(SpecLookup.collection_item_id == CollectionItem.id)
    query = (
        select(
            CollectionItem.id,
            CollectionItem.movie_id,
            Movie.title,
            Movie.tmdb_id,
            Movie.year,
            fmt,
            CollectionItem.sub_category,
            CollectionItem.import_source_row,
            CollectionItem.added_at_utc,
        )
        .join(Movie, Movie.id == CollectionItem.movie_id)
        .where(*conditions, CollectionItem.specs_source_url.is_(None), ~searched.exists())
    )
    if first:
        query = query.order_by(case((CollectionItem.movie_id.in_(first), 0), else_=1))
    rows = await db.execute(query.order_by(Movie.title, CollectionItem.id).limit(limit))
    return [
        DiscRow(
            item_id=item_id,
            movie_id=movie_id,
            title=title,
            identified=tmdb_id is not None,
            year=year,
            format_code=code,
            grouping=grouping,
            catalogued_on=catalogued_on(source_row, added_at),
            tmdb_id=tmdb_id,
        )
        for item_id, movie_id, title, tmdb_id, year, code, grouping, source_row, added_at in rows
    ]


#: The matcher's note on a box-set disc before AI1, which a second look now settles (#406).
BOX_SET_NOTE = "This disc is grouped under "

#: A fetched page that was a later film's: "The page is for a 2011 film and this one is from
#: 1982". Only then can a page released before that film be told apart from it (AI1's R5).
_LATER_FILM = re.compile(r"The page is for a (\d{4}) film and this one is from (\d{4})")

#: How the fetch words a page that failed its year check. A disc sent back with one stays
#: with Craig, as the second look leaves it, so searching again cannot accept that page anew.
_YEAR_CHECK_FAILED = (
    "The page is for a ",
    "The page shows no year",
    "The film has no year to check",
)


async def discs_to_search_again(
    db: AsyncSession, *, limit: int
) -> list[tuple[SpecLookup, DiscRow]]:
    """Queued discs whose film was identified after the disc was searched — Batch T10.

    A disc searched under the spreadsheet's title ("Captain Ameica - Civil War") stays stuck:
    the second look judges those results again and never searches. Once the film is
    identified, the words a search would use differ, so the disc is searched once more.

    **Once needs no flag.** Identifying a film writes ``last_tmdb_sync_utc`` and nothing else
    does to a film that already exists, and the new search is later than that. A merge
    rewrites the kept film's too, which is why the words must differ as well: the kept
    film's own discs were searched under its title already. A disc Craig has decided on,
    one with specs, and one whose page failed its year check are left as they are.
    """
    fmt, conditions = _in_scope()
    rows = await db.execute(
        select(
            SpecLookup,
            CollectionItem.id,
            CollectionItem.movie_id,
            Movie.title,
            Movie.year,
            fmt,
            CollectionItem.sub_category,
            CollectionItem.import_source_row,
            CollectionItem.added_at_utc,
        )
        .join(CollectionItem, CollectionItem.id == SpecLookup.collection_item_id)
        .join(Movie, Movie.id == CollectionItem.movie_id)
        .where(
            *conditions,
            SpecLookup.status.in_(("needs_you", "no_match")),
            SpecLookup.decided_by.is_(None),
            SpecLookup.searched_utc.is_not(None),
            CollectionItem.specs_source_url.is_(None),
            Movie.tmdb_id.is_not(None),
            Movie.last_tmdb_sync_utc > SpecLookup.searched_utc,
        )
        .order_by(Movie.title, CollectionItem.id)
    )
    found: list[tuple[SpecLookup, DiscRow]] = []
    for lookup, item_id, movie_id, title, year, code, grouping, source_row, added_at in rows:
        if (lookup.note or "").startswith(_YEAR_CHECK_FAILED):
            continue
        row = DiscRow(
            item_id=item_id,
            movie_id=movie_id,
            title=title,
            identified=True,
            year=year,
            format_code=code,
            grouping=grouping,
            catalogued_on=catalogued_on(source_row, added_at),
        )
        if search_query(row.disc.title, row.format_code) == lookup.search_query:
            continue
        found.append((lookup, row))
        if len(found) >= limit:
            break
    return found


async def trashed_specs(db: AsyncSession) -> dict[tuple[uuid.UUID, str], CollectionItem]:
    """The 10 Sep test's spec rows, now in the Trash, by film and format."""
    fmt = _format_sql()
    rows = await db.execute(
        select(CollectionItem, fmt)
        .where(CollectionItem.deleted_at.is_not(None), CollectionItem.specs_source_url.is_not(None))
        .order_by(CollectionItem.specs_fetched_at_utc.desc())
    )
    found: dict[tuple[uuid.UUID, str], CollectionItem] = {}
    for item, code in rows:
        if code is not None:
            found.setdefault((item.movie_id, code), item)
    return found


def same_page(first: str, second: str) -> bool:
    """One release page, however the address was written: `www.` and the slash vary."""

    def key(url: str) -> tuple[str, str]:
        parts = urlsplit(url)
        return (parts.hostname or "").lower().removeprefix("www."), parts.path.rstrip("/")

    return key(first) == key(second)


# ---------------------------------------------------------------------------
# A corrected film's discs — #380
# ---------------------------------------------------------------------------


async def forget_page_fields(
    db: AsyncSession, item: CollectionItem, lookup: SpecLookup | None
) -> None:
    """Take from a disc every field its Blu-ray.com page gave it (#110's forget; #380).

    Only a disc whose fields came from a page is passed here (``specs_source_url`` set): a
    spec typed in by hand has no source. **An edition goes only when it is the one the page
    names** (Batch U2): one typed or corrected by hand stays. That reads the lookup's results,
    so this runs before they go. Does not commit.
    """
    if (
        item.edition is not None
        and lookup is not None
        and item.edition == await page_edition(db, lookup)
    ):
        item.edition = None
        item.edition_source = None
    item.video_specs = None
    item.audio_specs = None
    item.special_features = None
    item.region_code = None
    item.release_label = None
    item.specs_source_url = None
    item.specs_fetched_at_utc = None


def looked_up_as(formats: Sequence[str] | None) -> str | None:
    """The format a disc is looked up as, as :func:`_format_sql` says: 4K before Blu-ray.
    ``None`` for one that never is: a DVD, a download."""
    return next((code for code in BACKFILL_FORMATS if code in (formats or [])), None)


async def forget_page_of_another_format(
    db: AsyncSession, item: CollectionItem, *, typed_edition: str | None = None
) -> str | None:
    """A copy's format changed, so its disc page answers a disc it is not — AS8 (CT60-03).

    Everything the page gave goes, and the lookup with its results, **whoever settled it**: a
    page a person chose and a "No UK page" were both answers about the old format. A 4K or
    Blu-ray copy is then searched again as never searched; any other format is not looked up.
    ``typed_edition`` is an edition typed in the same edit, the copy's own word, which stays;
    one the page gave goes, though the form sent it back unchanged.

    Returns what was forgotten in words for the audit row (the page's address, or why there was
    none), or ``None`` when there was nothing. Does not commit.
    """
    lookup = await db.scalar(select(SpecLookup).where(SpecLookup.collection_item_id == item.id))
    page = item.specs_source_url
    if page:
        await forget_page_fields(db, item, lookup)
    if typed_edition is not None:
        item.edition, item.edition_source = typed_edition, None
    elif item.edition_source is not None:
        item.edition = item.edition_source = None
    if lookup is None:
        return page
    # Its search results go with it (`ON DELETE CASCADE`).
    await db.execute(delete(SpecLookup).where(SpecLookup.id == lookup.id))
    return page or lookup.accepted_url or lookup.note


@dataclass(frozen=True)
class WrongPage:
    """An owned copy whose disc page is for another format."""

    item: CollectionItem
    movie: Movie
    lookup: SpecLookup | None


async def pages_of_another_format(db: AsyncSession) -> list[WrongPage]:
    """Owned 4K and Blu-ray copies showing the other's page — AS8 (CT60-03). Reads only. A page
    a person chose for the copy is left out: it is their call about the disc in hand."""
    fmt, conditions = _in_scope()
    rows = await db.execute(
        select(CollectionItem, Movie, SpecLookup, fmt)
        .join(Movie, Movie.id == CollectionItem.movie_id)
        .outerjoin(SpecLookup, SpecLookup.collection_item_id == CollectionItem.id)
        .where(
            *conditions,
            CollectionItem.specs_source_url.is_not(None),
            SpecLookup.decided_by.is_(None),
        )
        .order_by(Movie.title, CollectionItem.id)
    )
    return [
        WrongPage(item, movie, lookup)
        for item, movie, lookup, code in rows
        if (page_format(item.specs_source_url or "") or code) != code
    ]


# ---------------------------------------------------------------------------
# Runs
# ---------------------------------------------------------------------------


def month_start(now: datetime) -> datetime:
    return datetime.combine(now.date().replace(day=1), time.min)


async def searches_this_month(db: AsyncSession, *, now: datetime) -> int:
    """Brave searches billed this calendar month, by these batches, by Batch T9's
    identification runs and by V9's review searches, which all share the ceiling."""
    spent = await db.scalar(
        select(func.coalesce(func.sum(SpecRun.searches), 0)).where(
            SpecRun.started_utc >= month_start(now)
        )
    )
    identifying = await db.scalar(
        select(func.coalesce(func.sum(IdentifyRun.searches), 0)).where(
            IdentifyRun.started_utc >= month_start(now)
        )
    )
    reviewing = await db.scalar(
        select(func.coalesce(func.sum(ReviewRun.searches), 0)).where(
            ReviewRun.started_utc >= month_start(now)
        )
    )
    return int(spent or 0) + int(identifying or 0) + int(reviewing or 0)


async def accepted_waiting(db: AsyncSession) -> int:
    count = await db.scalar(
        select(func.count()).select_from(SpecLookup).where(SpecLookup.status == "accepted")
    )
    return int(count or 0)


async def abandon_stale_runs(db: AsyncSession, *, now: datetime) -> None:
    await db.execute(
        update(SpecRun)
        .where(SpecRun.status == "running", SpecRun.heartbeat_utc < now - RUN_STALE_AFTER)
        .values(
            status="abandoned",
            finished_utc=now,
            last_error="Nothing heard from it for 30 minutes; its process probably restarted.",
        )
    )
    await db.commit()


async def running_run(db: AsyncSession) -> SpecRun | None:
    result = await db.execute(select(SpecRun).where(SpecRun.status == "running"))
    return result.scalar_one_or_none()


async def latest_run(db: AsyncSession) -> SpecRun | None:
    result = await db.execute(select(SpecRun).order_by(SpecRun.started_utc.desc()).limit(1))
    return result.scalar_one_or_none()


@dataclass(frozen=True)
class StartOutcome:
    reason: StartReason
    run: SpecRun | None


async def start_run(
    db: AsyncSession,
    *,
    trigger: Literal["job", "admin"],
    search_configured: bool,
    uk_titles: bool = False,
    started_by: uuid.UUID | None = None,
    now: datetime | None = None,
) -> StartOutcome:
    """Claim the right to run a batch, if there is work and the integration is not halted.

    The claim is the insert of a ``running`` row, and the partial unique index lets only
    one exist, as for valuation runs. Without a Brave key there is still work when Craig
    has chosen pages that are waiting to be fetched.

    A disc whose page answered another film was forgotten before this, by the nightly job's
    sweep or by the correction or move itself (AG4), so it is searched as never searched.

    ``uk_titles``: whether the batch can ask TMDB for UK titles. The harder search (AI1) waits
    for one that can, since a disc it finds nothing for is skipped for good.
    """
    now = now or utcnow()
    await abandon_stale_runs(db, now=now)
    if (await get_state(db)).halted:
        return StartOutcome("halted", None)
    if await running_run(db) is not None:
        return StartOutcome("running", None)
    to_search = search_configured and (
        bool(await discs_to_search(db, limit=1))
        or bool(await discs_to_search_again(db, limit=1))
        or (uk_titles and bool(await discs_to_search_harder(db, limit=1)))
    )
    # AI1: a second look that would settle or re-note a disc is work too, Brave or not.
    if not to_search and await accepted_waiting(db) == 0 and not await second_look(db):
        return StartOutcome("nothing_due", None)

    monthly_left = MONTHLY_SEARCH_CEILING - await searches_this_month(db, now=now)
    run = SpecRun(
        id=uuid.uuid4(),
        trigger=trigger,
        status="running",
        started_by=started_by,
        started_utc=now,
        heartbeat_utc=now,
        search_budget=max(min(SEARCHES_PER_RUN, monthly_left), 0),
        searches=0,
        searched=0,
        accepted=0,
        queued=0,
        no_match=0,
        restored=0,
        searched_again=0,
        settled_again=0,
        fetch_budget=FETCHES_PER_RUN,
        fetched=0,
        applied=0,
        sent_back=0,
        fetch_failed=0,
    )
    db.add(run)
    try:
        await db.commit()
    except IntegrityError:
        await db.rollback()
        return StartOutcome("running", None)
    return StartOutcome("started", run)


# ---------------------------------------------------------------------------
# Searching
# ---------------------------------------------------------------------------


def _restore_from(old: CollectionItem, item: CollectionItem) -> None:
    """Copy the 10 Sep test's specs and their provenance onto the live disc."""
    item.video_specs = old.video_specs
    item.audio_specs = old.audio_specs
    item.special_features = old.special_features
    item.region_code = old.region_code
    item.release_label = old.release_label
    item.specs_source_url = old.specs_source_url
    item.specs_fetched_at_utc = old.specs_fetched_at_utc


#: Statuses after which a lookup's search results are no longer needed: the page was fetched
#: and its specs read (``done``), or Craig said no specs (``skipped``). ``accepted`` is not
#: one: the fetch may still be sent back, and the person then picks again from these results.
SETTLED = ("done", "skipped")


def settled_candidates_condition() -> ColumnElement[bool]:
    """The search results that can go: those of a settled lookup other than its accepted page.

    Batch X12c (DS44-06). Brave's API terms bar storing a database of search results beyond
    transient storage, and 8,868 of the 15,283 stored on 11 Oct belonged to discs already
    decided. The accepted page stays: the doubt checks read its title (`services/identify/
    doubts.py`), and it is the record of what was chosen.
    """
    settled = select(SpecLookup.id).where(
        SpecLookup.id == SpecCandidate.lookup_id, SpecLookup.status.in_(SETTLED)
    )
    accepted = (
        select(SpecLookup.accepted_url)
        .where(SpecLookup.id == SpecCandidate.lookup_id)
        .scalar_subquery()
    )
    return and_(exists(settled), SpecCandidate.url.is_distinct_from(accepted))


async def prune_candidates(db: AsyncSession, lookup: SpecLookup) -> int:
    """Delete a settled lookup's search results, keeping the accepted page. Returns how many."""
    if lookup.status not in SETTLED:
        return 0
    result = await db.execute(
        delete(SpecCandidate).where(
            SpecCandidate.lookup_id == lookup.id,
            SpecCandidate.url.is_distinct_from(lookup.accepted_url),
        )
    )
    return int(result.rowcount or 0)  # type: ignore[attr-defined]


def _candidate_row(lookup_id: uuid.UUID, candidate: Candidate) -> SpecCandidate:
    release = candidate.release
    return SpecCandidate(
        id=uuid.uuid4(),
        lookup_id=lookup_id,
        url=candidate.url,
        title=candidate.title,
        snippet=candidate.snippet or None,
        rank=candidate.rank,
        country=release.country,
        format_label=release.format_label,
        edition=" · ".join(release.editions) or None,
        matches=candidate.matches,
        origin="search",
    )


async def record_search(
    db: AsyncSession,
    run: SpecRun,
    row: DiscRow,
    query: str,
    hits: list[SearchHit],
    old: CollectionItem | None,
    now: datetime,
) -> SpecLookup:
    """Judge the hits, store the candidates, and settle where the disc stands."""
    disc = row.disc
    candidates = judge(hits, disc)
    verdict = decide(candidates, disc)
    lookup = SpecLookup(
        id=uuid.uuid4(),
        collection_item_id=row.item_id,
        found_for=await stamp_of(db, row.movie_id),
        status=verdict.decision,
        search_query=query,
        searched_utc=now,
        run_id=run.id,
        note=verdict.note,
        attempts=0,
    )
    if verdict.decision == "accepted":
        lookup.accepted_url = verdict.url
        lookup.how = "auto"
        lookup.decided_utc = now
    db.add(lookup)
    await db.flush()
    for candidate in candidates:
        db.add(_candidate_row(lookup.id, candidate))
    run.searched += 1

    old_url = old.specs_source_url if old is not None else None
    if old is not None and old_url:
        confirmed = any(c.matches and same_page(c.url, old_url) for c in candidates)
        item = await db.get(CollectionItem, row.item_id)
        if confirmed and item is not None and not item.specs_source_url:
            _restore_from(old, item)
            await db.flush()
            await settle_box_label(db, item)
            lookup.status = "done"
            lookup.accepted_url = canonical_release_url(old_url)
            lookup.how = "restored"
            lookup.decided_utc = now
            lookup.fetched_utc = now
            lookup.note = "Specs from the 10 Sep test, whose page is this film's UK edition."
            run.restored += 1
            await prune_candidates(db, lookup)
            return lookup
        if is_release_url(old_url) and not any(same_page(c.url, old_url) for c in candidates):
            db.add(
                SpecCandidate(
                    id=uuid.uuid4(),
                    lookup_id=lookup.id,
                    url=canonical_release_url(old_url),
                    title="The page the 10 Sep test used; its edition was not confirmed",
                    rank=len(candidates),
                    matches=False,
                    origin="restored",
                )
            )
        lookup.note = (
            f"{verdict.note} The 10 Sep test used a page the search did not confirm as this "
            "film's UK edition, so its specs were not copied."
        )

    _count_outcome(run, lookup)
    return lookup


def _count_outcome(run: SpecRun, lookup: SpecLookup) -> None:
    if lookup.status == "accepted":
        run.accepted += 1
    elif lookup.status == "no_match":
        run.no_match += 1
    else:
        run.queued += 1


async def record_search_again(
    db: AsyncSession,
    run: SpecRun,
    lookup: SpecLookup,
    row: DiscRow,
    query: str,
    hits: list[SearchHit],
    now: datetime,
) -> SpecLookup:
    """Judge a queued disc's second search and settle it as a first search would — T10.

    The first search's candidates came from the old title, so they are replaced. A page the
    10 Sep test used stays offered, and is not offered twice.
    """
    candidates = judge(hits, row.disc)
    verdict = decide(candidates, row.disc)
    found_for = await stamp_of(db, row.movie_id)
    await _replace_candidates(db, lookup, candidates)

    lookup.status = verdict.decision
    lookup.found_for = found_for
    lookup.search_query = query
    lookup.searched_utc = now
    lookup.run_id = run.id
    lookup.note = verdict.note
    if verdict.decision == "accepted":
        lookup.accepted_url = verdict.url
        lookup.how = "auto"
        lookup.decided_utc = now
        run.settled_again += 1
    else:
        lookup.accepted_url = None
        lookup.how = None
    run.searched += 1
    run.searched_again += 1
    _count_outcome(run, lookup)
    return lookup


async def _replace_candidates(
    db: AsyncSession, lookup: SpecLookup, candidates: list[Candidate]
) -> None:
    """A new search's results in place of the old ones. A page the 10 Sep test used stays
    offered, and is not offered twice."""
    await db.execute(
        delete(SpecCandidate).where(
            SpecCandidate.lookup_id == lookup.id, SpecCandidate.origin == "search"
        )
    )
    kept = (
        await db.scalars(select(SpecCandidate.url).where(SpecCandidate.lookup_id == lookup.id))
    ).all()
    for candidate in candidates:
        if not any(same_page(candidate.url, url) for url in kept):
            db.add(_candidate_row(lookup.id, candidate))


#: The note on a disc the harder search found no UK page for either (AI1, #406).
NO_UK_PAGE_SKIPPED = "No UK page on Blu-ray.com: a second, closer search found none either."


async def discs_to_search_harder(
    db: AsyncSession, *, limit: int, besides: frozenset[uuid.UUID] = frozenset()
) -> list[tuple[SpecLookup, DiscRow]]:
    """Queued discs the first search found no UK page for, not yet searched harder — AI1.

    The second look (:func:`redecide_queue`) runs first, so a disc still noted "No UK page"
    has none under the film's own name or a longer one, in either format. A disc a person
    has decided on, or one with specs, is left alone.
    """
    fmt, conditions = _in_scope()
    rows = await db.execute(
        select(
            SpecLookup,
            CollectionItem.id,
            CollectionItem.movie_id,
            Movie.title,
            Movie.tmdb_id,
            Movie.year,
            fmt,
            CollectionItem.sub_category,
            CollectionItem.import_source_row,
            CollectionItem.added_at_utc,
        )
        .join(CollectionItem, CollectionItem.id == SpecLookup.collection_item_id)
        .join(Movie, Movie.id == CollectionItem.movie_id)
        .where(
            *conditions,
            SpecLookup.status == "needs_you",
            SpecLookup.note.startswith("No UK page"),
            SpecLookup.decided_by.is_(None),
            CollectionItem.specs_source_url.is_(None),
        )
        .order_by(Movie.title, CollectionItem.id)
    )
    found: list[tuple[SpecLookup, DiscRow]] = []
    for lookup, item_id, movie_id, title, tmdb_id, year, code, grouping, source_row, added in rows:
        if lookup.id in besides or searched_harder(lookup.search_query):
            continue
        row = DiscRow(
            item_id=item_id,
            movie_id=movie_id,
            title=title,
            identified=tmdb_id is not None,
            year=year,
            format_code=code,
            grouping=grouping,
            catalogued_on=catalogued_on(source_row, added),
            tmdb_id=tmdb_id,
        )
        found.append((lookup, row))
        if len(found) >= limit:
            break
    return found


async def record_search_harder(
    db: AsyncSession,
    run: SpecRun,
    lookup: SpecLookup,
    row: DiscRow,
    query: str,
    hits: list[SearchHit],
    now: datetime,
) -> SpecLookup:
    """Judge a disc's harder search (AI1): settle it as a first search would, or skip it when
    there is still no UK page. Skipped by the matcher, it has no ``decided_by``."""
    candidates = judge(hits, row.disc)
    verdict = decide(candidates, row.disc)
    found_for = await stamp_of(db, row.movie_id)
    await _replace_candidates(db, lookup, candidates)
    lookup.found_for = found_for
    lookup.search_query = query
    lookup.searched_utc = now
    lookup.run_id = run.id
    lookup.accepted_url = None
    lookup.how = None
    # T10's counters say how many discs were searched again under a new title; this is not that.
    run.searched += 1
    if verdict.decision == "no_match" or verdict.note == NO_UK_PAGE:
        lookup.status = "skipped"
        lookup.note = NO_UK_PAGE_SKIPPED
        lookup.decided_utc = now
        await db.flush()
        await prune_candidates(db, lookup)
        run.no_match += 1
        return lookup
    lookup.status = verdict.decision
    lookup.note = verdict.note
    if verdict.decision == "accepted":
        lookup.accepted_url = verdict.url
        lookup.how = "auto"
        lookup.decided_utc = now
    _count_outcome(run, lookup)
    return lookup


#: The film's UK title, where TMDB's differs, by TMDB id: what the harder search asks for.
UkTitle = Callable[[int], Awaitable[str | None]]


def uk_titles_from(tmdb: TMDBClient) -> UkTitle | None:
    """The UK-title lookup for a batch, or ``None`` where TMDB is not set up (``cron-specs``
    has no TMDB token on Railway, so its batches leave the harder search to the button)."""
    if not settings.tmdb_read_token:
        return None
    return lambda tmdb_id: uk_title_from_tmdb(tmdb, tmdb_id)


async def uk_title_from_tmdb(tmdb: TMDBClient, tmdb_id: int) -> str | None:
    """TMDB's GB title for a film, when it has one with no qualifier ("Avengers Assemble")."""
    movie = await tmdb.get_movie(tmdb_id, append_to_response=["alternative_titles"])
    titles = movie.alternative_titles.titles if movie.alternative_titles is not None else []
    return next((t.title for t in titles if t.iso_3166_1 == "GB" and not t.type and t.title), None)


async def _harder_row(row: DiscRow, uk_title: UkTitle | None) -> DiscRow:
    """The disc, knowing its UK title where TMDB has one that differs. A failed lookup only
    means the search goes under the film's own title."""
    if uk_title is None or row.tmdb_id is None:
        return row
    try:
        title = await uk_title(row.tmdb_id)
    except Exception:  # noqa: BLE001 - a missing UK title only narrows one search
        logger.warning("spec_uk_title_failed", tmdb_id=row.tmdb_id, exc_info=True)
        return row
    if not title or same_title(title, row.disc.title, Strictness.TITLE):
        return row
    return replace(row, aliases=(title,))


async def _format_now(db: AsyncSession, item_id: uuid.UUID) -> str | None:
    code: str | None = await db.scalar(select(_format_sql()).where(CollectionItem.id == item_id))
    return code


async def search_phase(
    db: AsyncSession,
    run: SpecRun,
    searcher: Searcher,
    *,
    clock: Callable[[], datetime],
    uk_title: UkTitle | None = None,
) -> PhaseEnd:
    """Search for discs until the budget or the list runs out.

    Discs whose film was identified since their search go first (Batch T10): there are few,
    and each is a disc Craig would otherwise have to settle by hand. Discs never searched
    come next, then discs whose first search found no UK page, searched harder (AI1).
    """
    if not searcher.configured:
        return PhaseEnd("not_configured", NOT_CONFIGURED)
    trashed = await trashed_specs(db)
    # One more than the budget could reach, to know whether the budget cut the list.
    reach = run.search_budget + 1
    again = await discs_to_search_again(db, limit=reach)
    fresh = await discs_to_search(
        db, limit=max(reach - len(again), 0), first={movie_id for movie_id, _ in trashed}
    )
    # A disc searched again under its new title tonight waits for tomorrow's harder search.
    # Only with UK titles to hand: a disc this finds nothing for is skipped for good.
    harder = (
        await discs_to_search_harder(
            db,
            limit=max(reach - len(again) - len(fresh), 0),
            besides=frozenset(lookup.id for lookup, _ in again),
        )
        if uk_title is not None
        else []
    )
    work: list[tuple[Literal["again", "fresh", "harder"], SpecLookup | None, DiscRow]] = [
        *(("again", lookup, row) for lookup, row in again),
        *(("fresh", None, row) for row in fresh),
        *(("harder", lookup, row) for lookup, row in harder),
    ]
    cut_short = len(work) > run.search_budget
    work = work[: run.search_budget]
    failures_in_a_row = 0
    for kind, lookup, row in work:
        if searcher.search_calls + searcher.attempts_per_search > run.search_budget:
            return PhaseEnd("budget")
        if await _format_now(db, row.item_id) != row.format_code:
            # AS8: its format was changed since this batch listed it. The edit forgot the lookup,
            # and the next batch searches it as the disc it now is.
            continue
        if kind == "harder":
            row = await _harder_row(row, uk_title)
            name = row.aliases[0] if row.aliases else row.disc.title
            query = harder_query(name, row.year, row.format_code)
        else:
            query = search_query(row.disc.title, row.format_code)
        try:
            hits = await searcher.search(query)
        except BraveNotConfigured:
            return PhaseEnd("not_configured", NOT_CONFIGURED)
        except BraveError as exc:
            failures_in_a_row += 1
            run.searches = searcher.search_calls
            run.last_error = f"{row.disc.title} ({row.format_code}): {exc}"
            await db.commit()
            if exc.status_code in (401, 403, 429) or failures_in_a_row >= MAX_FAILURES_IN_A_ROW:
                return PhaseEnd("failed", run.last_error)
            continue
        failures_in_a_row = 0
        if lookup is None:
            await record_search(
                db, run, row, query, hits, trashed.get((row.movie_id, row.format_code)), clock()
            )
        elif kind == "harder":
            await record_search_harder(db, run, lookup, row, query, hits, clock())
        else:
            await record_search_again(db, run, lookup, row, query, hits, clock())
        run.searches = searcher.search_calls
        run.heartbeat_utc = clock()
        await db.commit()
    return PhaseEnd("budget" if cut_short else "done")


@dataclass
class SecondLook:
    """What a second look decides for one waiting disc, before anything is written."""

    lookup: SpecLookup
    movie: Movie
    verdict: Verdict
    #: The stored results, and whether each matches as the matcher judges it now.
    stored: list[SpecCandidate]
    matches: dict[str, bool]


async def second_look(db: AsyncSession) -> list[SecondLook]:
    """Look again at discs the matcher left for Craig, with the matcher as it is now. Reads only.

    No new searches: the stored results are judged again. Only the matcher's own reasons are
    reconsidered (several UK editions, no UK page matched, a box set since AI1, and, once
    identification has given the film one, no year). A disc Craig has acted on stays where it
    is, as does one searched harder, whose search knew a UK title this look does not. A disc
    whose page failed its year check for being a later film's takes only the one page released
    before that film (AI1's R5), so a rejected page is never chosen again by this.

    Returns only the discs it would change: one it settles, or one it gives a sharper reason
    ("pages under a longer title", "check the format"), which also keeps it out of the
    harder search.
    """
    fmt, conditions = _in_scope()
    rows = (
        await db.execute(
            select(SpecLookup, CollectionItem, Movie, fmt)
            .join(CollectionItem, CollectionItem.id == SpecLookup.collection_item_id)
            .join(Movie, Movie.id == CollectionItem.movie_id)
            .where(
                SpecLookup.status == "needs_you",
                SpecLookup.decided_by.is_(None),
                CollectionItem.specs_source_url.is_(None),
                *conditions,
            )
            .order_by(Movie.title, CollectionItem.id)
        )
    ).all()
    looks: list[SecondLook] = []
    for lookup, item, movie, code in rows:
        if searched_harder(lookup.search_query):
            continue
        note = lookup.note or ""
        # Batch T9: a film identified since its disc was searched has a year now, and often
        # a corrected title, so the matcher's "no year" reason is worth another look too.
        undated_then = note.startswith("This film has no year") and movie.year is not None
        later_film = _LATER_FILM.match(note)
        if not (
            note.startswith("No UK page")
            or "UK editions match" in note
            or undated_then
            or note.startswith(BOX_SET_NOTE)
            or later_film
        ):
            continue
        stored = list(
            (
                await db.scalars(
                    select(SpecCandidate)
                    .where(SpecCandidate.lookup_id == lookup.id, SpecCandidate.origin == "search")
                    .order_by(SpecCandidate.rank)
                )
            ).all()
        )
        row = DiscRow(
            item_id=item.id,
            movie_id=movie.id,
            title=movie.title,
            identified=movie.tmdb_id is not None,
            year=movie.year,
            format_code=code,
            grouping=item.sub_category,
            catalogued_on=catalogued_on(item.import_source_row, item.added_at_utc),
        )
        judged = judge([SearchHit(c.url, c.title, c.snippet or "") for c in stored], row.disc)
        matches = {candidate.url: candidate.matches for candidate in judged}
        verdict: Verdict | None
        if later_film is not None:
            older = older_than_the_other_film(judged, row.disc, int(later_film.group(1)))
            verdict = Verdict("accepted", older[0].url, older[1]) if older else None
        else:
            verdict = decide(judged, row.disc)
        if verdict is None:
            continue
        # A new note only for a reason AI1 added, or for a box set, whose reason no longer
        # holds: any other note already says why, sometimes with more (the 10 Sep test's).
        renoted = (
            verdict.decision == "needs_you"
            and verdict.note != note
            and (sharper_reason(verdict.note) or note.startswith(BOX_SET_NOTE))
        )
        changes = verdict.decision == "accepted" or renoted
        if changes:
            looks.append(SecondLook(lookup, movie, verdict, stored, matches))
    return looks


async def redecide_queue(db: AsyncSession, run: SpecRun, *, clock: Callable[[], datetime]) -> int:
    """Write what :func:`second_look` decides. Returns how many discs it settled."""
    settled = 0
    for look in await second_look(db):
        for candidate in look.stored:
            candidate.matches = look.matches.get(candidate.url, candidate.matches)
        lookup = look.lookup
        if look.verdict.decision == "accepted":
            lookup.status = "accepted"
            lookup.found_for = stamp(look.movie)
            lookup.accepted_url = look.verdict.url
            lookup.how = "auto"
            lookup.decided_utc = clock()
            lookup.note = (
                f"Matched on a second look at the same search results. {look.verdict.note}"
            )
            settled += 1
        else:
            lookup.note = look.verdict.note
    run.accepted += settled
    await db.commit()
    return settled


# ---------------------------------------------------------------------------
# Fetching
# ---------------------------------------------------------------------------


def _send_back(lookup: SpecLookup, note: str) -> None:
    """Return a disc to Craig's queue, with the reason. Its page is no longer chosen."""
    lookup.status = "needs_you"
    lookup.accepted_url = None
    lookup.how = None
    lookup.note = note


async def _forgotten(db: AsyncSession, lookup: SpecLookup) -> bool:
    """AS8: an edit of the copy's format took this lookup since the batch listed it, or while its
    page was being read. The batch drops it; the copy is searched again as the disc it now is."""
    if await db.scalar(select(SpecLookup.id).where(SpecLookup.id == lookup.id)) is not None:
        return False
    db.expunge(lookup)
    return True


async def fetch_phase(
    db: AsyncSession,
    run: SpecRun,
    client: httpx.AsyncClient,
    *,
    clock: Callable[[], datetime],
    pause: float = MIN_INTERVAL_SECONDS,
) -> PhaseEnd:
    """Fetch accepted pages under #110's rules."""
    lookups = list(
        (
            await db.execute(
                select(SpecLookup)
                .where(SpecLookup.status == "accepted")
                .order_by(SpecLookup.decided_utc.asc().nulls_last(), SpecLookup.id)
                .limit(run.fetch_budget + 1)
            )
        ).scalars()
    )
    over_budget = len(lookups) > run.fetch_budget
    lookups = lookups[: run.fetch_budget]
    failures_in_a_row = 0
    requested = False
    for lookup in lookups:
        if await _forgotten(db, lookup):
            continue
        item = await db.get(CollectionItem, lookup.collection_item_id)
        url = lookup.accepted_url
        chosen_url = url
        if item is None or item.deleted_at is not None or url is None:
            _send_back(lookup, "The disc is no longer in the collection.")
            lookup.status = "skipped"
            await prune_candidates(db, lookup)
            await db.commit()
            continue
        if item.specs_source_url:
            lookup.status = "done"
            lookup.note = "This disc already had specs."
            await prune_candidates(db, lookup)
            await db.commit()
            continue
        if not is_release_url(url):
            _send_back(lookup, "That address is not a Blu-ray.com release page.")
            await db.commit()
            continue
        if requested and pause:
            await asyncio.sleep(pause)
        requested = True

        try:
            page = await fetch_page(client, url, db, pause=pause)
        except IntegrationHalted as exc:
            run.last_error = f"The Blu-ray.com integration is halted: {exc}"
            await db.commit()
            return PhaseEnd("halted", run.last_error)
        except OutOfBounds:
            _send_back(lookup, "That address is not a Blu-ray.com release page.")
            await db.commit()
            continue
        except PageMoved as exc:
            # Batch U1: a page sent anywhere but its own new address goes straight back to
            # Craig, rather than after three batches. It still counts towards stopping the
            # batch, so a site sending every page elsewhere costs five discs, not 150.
            _send_back(lookup, f"{exc.reason} Pick the right page, or skip.")
            lookup.last_error = exc.reason[:500]
            run.sent_back += 1
            failures_in_a_row += 1
            run.heartbeat_utc = clock()
            await db.commit()
            if failures_in_a_row >= MAX_FAILURES_IN_A_ROW:
                message = f"Blu-ray.com failed {failures_in_a_row} times in a row."
                return PhaseEnd("failed", message)
            continue
        except httpx.HTTPError as exc:
            lookup.attempts += 1
            lookup.last_error = str(exc)[:500] or type(exc).__name__
            run.fetch_failed += 1
            failures_in_a_row += 1
            if lookup.attempts >= MAX_FETCH_ATTEMPTS:
                _send_back(lookup, f"The page would not load after {lookup.attempts} tries.")
            await db.commit()
            if failures_in_a_row >= MAX_FAILURES_IN_A_ROW:
                message = f"Blu-ray.com failed {failures_in_a_row} times in a row."
                return PhaseEnd("failed", message)
            continue

        failures_in_a_row = 0
        run.fetched += 1
        if await _forgotten(db, lookup):
            await db.commit()
            continue
        now = clock()
        if page.url != url:
            # Batch U1: the page moved to a new address for the same release. That address
            # is the disc's page from now on, and its specs' source.
            url = canonical_release_url(page.url)
            lookup.accepted_url = url
        if lookup.how == "auto":
            movie = await db.get(Movie, item.movie_id)
            film_year = movie.year if movie is not None else None
            page_year = extract_year(page.html)
            reason: str | None = None
            if film_year is None:
                reason = "The film has no year to check the page against"
            elif page_year is None:
                reason = "The page shows no year to check"
            elif abs(page_year - film_year) > YEAR_TOLERANCE:
                reason = f"The page is for a {page_year} film and this one is from {film_year}"
            if reason is not None:
                # Batch X9 (CT46-03): a page for the film's own title in another year may be
                # the right page on the wrong film. That goes to Identify as a doubt.
                in_doubt = None
                if movie is not None and page_year is not None and film_year is not None:
                    in_doubt = await doubt_from_page(
                        db,
                        movie,
                        source="specs",
                        page_name=await spec_page_name(db, lookup.id, chosen_url or url),
                        page_year=page_year,
                        page_url=url,
                        collection_item_id=item.id,
                    )
                then = SPECS_IN_DOUBT if in_doubt is not None else SPECS_KEPT
                _send_back(lookup, f"{reason}, so its specs were not used. {then}")
                run.sent_back += 1
                run.heartbeat_utc = now
                await db.commit()
                continue

        if await apply_specs(db, item, page.html, url=url, now=now):
            lookup.status = "done"
            lookup.fetched_utc = now
            lookup.last_error = None
            run.applied += 1
            # Batch U2: the page names the disc's edition only when it is certainly the copy.
            await fill_edition(db, lookup, item)
            # Last: the edition above is read off the other candidates, which then go (X12c).
            await prune_candidates(db, lookup)
        else:
            _send_back(lookup, "That page had no specs to read. Pick another, or skip.")
            run.sent_back += 1
        run.heartbeat_utc = now
        await db.commit()
    return PhaseEnd("budget" if over_budget else "done")


# ---------------------------------------------------------------------------
# Editions — Batch U2, `DECISIONS.md` #220
# ---------------------------------------------------------------------------


async def fill_edition(
    db: AsyncSession, lookup: SpecLookup, item: CollectionItem
) -> SettledEdition | None:
    """Write a disc's edition from its settled page, when that page is certainly the copy and
    names one. Never over an edition already there, typed or filled."""
    code = looked_up_as(item.formats)
    movie = await db.get(Movie, item.movie_id)
    if item.edition is not None or code is None or movie is None:
        return None
    row = DiscRow(
        item_id=item.id,
        movie_id=movie.id,
        title=movie.title,
        identified=movie.tmdb_id is not None,
        year=movie.year,
        format_code=code,
        grouping=item.sub_category,
    )
    found = await settled_edition(db, lookup, row.disc)
    if found is None or found.edition is None:
        return None
    item.edition = found.edition
    # Batch X9 (CT46-05): inferred, so the copy page says "probably" until a person confirms.
    item.edition_source = found.kind
    logger.info("edition_filled", item_id=str(item.id), kind=found.kind, edition=found.edition)
    return found


@dataclass(frozen=True)
class EditionFound:
    """A settled disc with no edition whose page is certainly the copy."""

    item_id: uuid.UUID
    title: str
    format_code: str
    kind: EditionKind
    #: ``None`` when the page is a plain release, or its name is not known.
    edition: str | None


async def editions_to_fill(db: AsyncSession) -> list[EditionFound]:
    """Every settled disc without an edition whose page is certainly the copy. Reads only.

    Batch U2's one-off backfill, for the discs settled before editions existed; each batch
    since fills its own as it settles them.
    """
    fmt, conditions = _in_scope()
    rows = (
        await db.execute(
            select(SpecLookup, CollectionItem, Movie, fmt)
            .join(CollectionItem, CollectionItem.id == SpecLookup.collection_item_id)
            .join(Movie, Movie.id == CollectionItem.movie_id)
            .where(SpecLookup.status == "done", CollectionItem.edition.is_(None), *conditions)
            .order_by(Movie.title, CollectionItem.id)
        )
    ).all()
    found: list[EditionFound] = []
    for lookup, item, movie, code in rows:
        row = DiscRow(
            item_id=item.id,
            movie_id=movie.id,
            title=movie.title,
            identified=movie.tmdb_id is not None,
            year=movie.year,
            format_code=code,
            grouping=item.sub_category,
        )
        settled = await settled_edition(db, lookup, row.disc)
        if settled is not None:
            found.append(EditionFound(item.id, movie.title, code, settled.kind, settled.edition))
    return found


async def fill_editions(db: AsyncSession, found: list[EditionFound]) -> int:
    """Write the editions :func:`editions_to_fill` found, into blanks only."""
    written = 0
    for entry in found:
        if entry.edition is None:
            continue
        item = await db.get(CollectionItem, entry.item_id)
        if item is not None and item.edition is None:
            item.edition = entry.edition
            item.edition_source = entry.kind
            written += 1
    await db.commit()
    return written


async def work_run(
    db: AsyncSession,
    run_id: uuid.UUID,
    *,
    searcher: Searcher,
    client: httpx.AsyncClient,
    clock: Callable[[], datetime] = utcnow,
    pause: float = MIN_INTERVAL_SECONDS,
    uk_title: UkTitle | None = None,
) -> SpecRun:
    """Search, then fetch, then record how the batch ended."""
    run = await db.get(SpecRun, run_id)
    if run is None or run.status != "running":
        raise ValueError(f"spec run {run_id} is not running")
    try:
        await redecide_queue(db, run, clock=clock)
        searching = await search_phase(db, run, searcher, clock=clock, uk_title=uk_title)
        fetching = await fetch_phase(db, run, client, clock=clock, pause=pause)

        run.searches = searcher.search_calls
        if fetching.outcome == "halted":
            run.status = "halted"
        elif "failed" in (searching.outcome, fetching.outcome):
            run.status = "stopped"
            run.last_error = fetching.message or searching.message
        elif "budget" in (searching.outcome, fetching.outcome):
            run.status = "budget_spent"
        else:
            run.status = "finished"
        if searching.outcome == "not_configured":
            run.last_error = NOT_CONFIGURED
        run.finished_utc = clock()
        run.heartbeat_utc = run.finished_utc
        await db.commit()
    except Exception as exc:
        await db.rollback()
        stopped = await db.get(SpecRun, run_id)
        if stopped is not None and stopped.status == "running":
            stopped.status = "stopped"
            stopped.finished_utc = clock()
            stopped.searches = searcher.search_calls
            stopped.last_error = f"{type(exc).__name__}: {exc}"
            await db.commit()
        raise

    logger.info(
        "spec_run_finished",
        status=run.status,
        searches=run.searches,
        accepted=run.accepted,
        queued=run.queued,
        restored=run.restored,
        fetched=run.fetched,
        applied=run.applied,
    )
    return run


async def continue_run_in_background(run_id: uuid.UUID) -> None:
    """The Disc specs page's batch, after the response has gone. Its own session and clients."""
    from src.database import AsyncSessionLocal
    from src.services.specs.search import BraveSearch

    try:
        async with (
            AsyncSessionLocal() as db,
            BraveSearch() as brave,
            httpx.AsyncClient() as client,
            TMDBClient() as tmdb,
        ):
            await work_run(
                db,
                run_id,
                searcher=brave,
                client=client,
                uk_title=uk_titles_from(tmdb),
            )
    except Exception:  # noqa: BLE001 - the run records its own failure; nothing is waiting
        logger.warning("spec_run_failed", run_id=str(run_id), exc_info=True)


# ---------------------------------------------------------------------------
# Coverage and the queue
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Coverage:
    discs: int
    with_specs: int
    accepted: int
    needs_you: int
    no_match: int
    skipped: int
    not_searched: int


async def coverage(db: AsyncSession) -> Coverage:
    """Where the ~1,250 Blu-ray and 4K discs stand."""
    _fmt, conditions = _in_scope()
    has_specs = CollectionItem.specs_source_url.is_not(None)
    without = ~has_specs

    def waiting(status: str) -> ColumnElement[int]:
        return func.count(CollectionItem.id).filter(without, SpecLookup.status == status)

    row = (
        await db.execute(
            select(
                func.count(CollectionItem.id),
                func.count(CollectionItem.id).filter(has_specs),
                waiting("accepted"),
                waiting("needs_you"),
                waiting("no_match"),
                waiting("skipped"),
                func.count(CollectionItem.id).filter(without, SpecLookup.id.is_(None)),
            )
            .select_from(CollectionItem)
            .join(Movie, Movie.id == CollectionItem.movie_id)
            .outerjoin(SpecLookup, SpecLookup.collection_item_id == CollectionItem.id)
            .where(*conditions)
        )
    ).one()
    discs, with_specs, accepted, needs_you, no_match, skipped, not_searched = (int(v) for v in row)
    return Coverage(discs, with_specs, accepted, needs_you, no_match, skipped, not_searched)


@dataclass(frozen=True)
class QueueEntry:
    lookup: SpecLookup
    item: CollectionItem
    movie: Movie
    format_code: str
    candidates: list[SpecCandidate]

    @property
    def place(self) -> Place:
        return Place(self.item.section, self.item.shelf)

    @property
    def standard(self) -> SpecCandidate | None:
        """The page its shelf's tap would take (AI2), or ``None``."""
        return standard_pick(
            self.candidates, catalogued_on(self.item.import_source_row, self.item.added_at_utc)
        )


@dataclass(frozen=True)
class ShelfCount:
    place: Place
    discs: int


@dataclass(frozen=True)
class Queue:
    """One shelf's waiting discs, and how many wait on every shelf, in the collection's order."""

    entries: list[QueueEntry]
    total: int
    shelves: list[ShelfCount]
    place: Place | None


def _waiting_in_scope() -> tuple[ColumnElement[str | None], list[ColumnElement[bool]]]:
    fmt, conditions = _in_scope()
    return fmt, [
        SpecLookup.status.in_(("needs_you", "no_match")),
        *conditions,
        CollectionItem.specs_source_url.is_(None),
    ]


def _at(place: Place) -> list[ColumnElement[bool]]:
    return [
        CollectionItem.section.is_(None)
        if place.section is None
        else CollectionItem.section == place.section,
        CollectionItem.shelf.is_(None)
        if place.shelf is None
        else CollectionItem.shelf == place.shelf,
    ]


async def queue(db: AsyncSession, *, limit: int, place: Place | None = None) -> Queue:
    """Discs waiting for Craig, one shelf at a time (AI2): ``place``, or the first shelf in
    the collection's order. Within a shelf, by title."""
    fmt, conditions = _waiting_in_scope()
    counted = (
        await db.execute(
            select(CollectionItem.section, CollectionItem.shelf, func.count(SpecLookup.id))
            .select_from(SpecLookup)
            .join(CollectionItem, CollectionItem.id == SpecLookup.collection_item_id)
            .join(Movie, Movie.id == CollectionItem.movie_id)
            .where(*conditions)
            .group_by(CollectionItem.section, CollectionItem.shelf)
        )
    ).all()
    shelves = sorted(
        (ShelfCount(Place(section, shelf), int(discs)) for section, shelf, discs in counted),
        key=lambda count: count.place.order,
    )
    total = sum(count.discs for count in shelves)
    if place is None:
        place = shelves[0].place if shelves else None
    if place is None:
        return Queue([], total, shelves, None)
    rows = (
        await db.execute(
            select(SpecLookup, CollectionItem, Movie, fmt)
            .join(CollectionItem, CollectionItem.id == SpecLookup.collection_item_id)
            .join(Movie, Movie.id == CollectionItem.movie_id)
            .where(*conditions, *_at(place))
            .order_by(
                case((SpecLookup.status == "needs_you", 0), else_=1),
                func.lower(Movie.title),
                Movie.year,
                SpecLookup.id,
            )
            .limit(limit)
        )
    ).all()
    ids = [row[0].id for row in rows]
    by_lookup: dict[uuid.UUID, list[SpecCandidate]] = {lookup_id: [] for lookup_id in ids}
    if ids:
        found = await db.scalars(
            select(SpecCandidate)
            .where(SpecCandidate.lookup_id.in_(ids))
            .order_by(SpecCandidate.matches.desc(), SpecCandidate.rank)
        )
        for candidate in found:
            by_lookup[candidate.lookup_id].append(candidate)
    entries = [
        QueueEntry(lookup, item, movie, code, by_lookup[lookup.id])
        for lookup, item, movie, code in rows
    ]
    return Queue(entries, total, shelves, place)


class QueueError(ValueError):
    """The disc cannot take that decision."""


async def _waiting_lookup(db: AsyncSession, lookup_id: uuid.UUID) -> SpecLookup:
    lookup = await db.get(SpecLookup, lookup_id)
    if lookup is None:
        raise LookupError("No such disc in the queue.")
    if lookup.status not in ("needs_you", "no_match"):
        raise QueueError("This disc is no longer waiting for a decision.")
    return lookup


async def accept_page(
    db: AsyncSession, lookup_id: uuid.UUID, url: str, *, by: uuid.UUID, now: datetime | None = None
) -> SpecLookup:
    """Craig's choice: one of the candidates, or a link he pasted. The next batch fetches it."""
    if not is_release_url(url):
        raise QueueError(
            "That is not a Blu-ray.com release page. Paste an address like "
            "https://www.blu-ray.com/movies/Heat-Blu-ray/12345/."
        )
    lookup = await _waiting_lookup(db, lookup_id)
    page = canonical_release_url(url)
    offered = await db.scalar(
        select(func.count())
        .select_from(SpecCandidate)
        .where(SpecCandidate.lookup_id == lookup.id, SpecCandidate.url == page)
    )
    found_for = await stamp_of_copy(db, lookup.collection_item_id)
    lookup.status = "accepted"
    lookup.found_for = found_for
    lookup.accepted_url = page
    lookup.how = "confirmed" if offered else "pasted"
    lookup.decided_by = by
    lookup.decided_utc = now or utcnow()
    lookup.attempts = 0
    lookup.last_error = None
    lookup.note = "Chosen by hand. The next batch fetches it."
    await db.commit()
    return lookup


async def skip_disc(
    db: AsyncSession, lookup_id: uuid.UUID, *, by: uuid.UUID, now: datetime | None = None
) -> SpecLookup:
    """Craig's other choice: no specs for this disc."""
    lookup = await _waiting_lookup(db, lookup_id)
    found_for = await stamp_of_copy(db, lookup.collection_item_id)
    lookup.status = "skipped"
    lookup.found_for = found_for
    lookup.decided_by = by
    lookup.decided_utc = now or utcnow()
    lookup.note = NO_UK_PAGE_BY_HAND
    await prune_candidates(db, lookup)
    await db.commit()
    return lookup


#: A person's "No UK page" (AI2): the disc is skipped, and the list of skipped discs can
#: put it back.
NO_UK_PAGE_BY_HAND = "No UK page on Blu-ray.com: marked by hand."
#: A skipped disc put back in the queue (AI2). No rule or search touches it again: only a
#: person's pick, pasted link or "No UK page" settles it.
LOOKED_AT_AGAIN = "Back for another look. Paste its Blu-ray.com link, or mark it No UK page again."
#: What a shelf's tap writes on each disc it settles (AI2).
TAKEN_WITH_ITS_SHELF = (
    "Chosen by hand with its shelf: the one release that is not a SteelBook or other "
    "packaging. The next batch fetches it."
)


async def accept_standard(
    db: AsyncSession,
    picks: list[tuple[uuid.UUID, str]],
    *,
    by: uuid.UUID,
    now: datetime | None = None,
) -> tuple[list[uuid.UUID], list[tuple[uuid.UUID, str]]]:
    """A shelf's tap (AI2): each disc listed takes the page it was shown with, if that page
    is still the disc's standard release and the disc still waits. One commit for the lot.

    Returns the discs settled, and the rest with the reason each was left.
    """
    when = now or utcnow()
    settled: list[uuid.UUID] = []
    left: list[tuple[uuid.UUID, str]] = []
    for lookup_id, url in picks:
        lookup = await db.get(SpecLookup, lookup_id)
        if lookup is None or lookup.status not in ("needs_you", "no_match"):
            left.append((lookup_id, "It is no longer waiting for a decision."))
            continue
        item = await db.get(CollectionItem, lookup.collection_item_id)
        pages = list(
            await db.scalars(select(SpecCandidate).where(SpecCandidate.lookup_id == lookup.id))
        )
        standard = (
            standard_pick(pages, catalogued_on(item.import_source_row, item.added_at_utc))
            if item is not None and item.specs_source_url is None
            else None
        )
        if standard is None or standard.url != canonical_release_url(url):
            left.append((lookup_id, "That page is no longer its one standard release."))
            continue
        found_for = await stamp_of_copy(db, lookup.collection_item_id)
        lookup.status = "accepted"
        lookup.found_for = found_for
        lookup.accepted_url = standard.url
        lookup.how = "confirmed"
        lookup.decided_by = by
        lookup.decided_utc = when
        lookup.attempts = 0
        lookup.last_error = None
        lookup.note = TAKEN_WITH_ITS_SHELF
        settled.append(lookup_id)
    await db.commit()
    return settled, left


@dataclass(frozen=True)
class SkippedEntry:
    lookup: SpecLookup
    item: CollectionItem
    movie: Movie
    format_code: str

    @property
    def place(self) -> Place:
        return Place(self.item.section, self.item.shelf)


async def skipped_discs(db: AsyncSession, *, limit: int) -> tuple[list[SkippedEntry], int]:
    """Discs marked as having no UK page, by a person or by the harder search (AI1), shelf
    by shelf, so one can be put back (AI2)."""
    fmt, conditions = _in_scope()
    rows = (
        await db.execute(
            select(SpecLookup, CollectionItem, Movie, fmt)
            .join(CollectionItem, CollectionItem.id == SpecLookup.collection_item_id)
            .join(Movie, Movie.id == CollectionItem.movie_id)
            .where(
                SpecLookup.status == "skipped",
                *conditions,
                CollectionItem.specs_source_url.is_(None),
            )
        )
    ).all()
    entries = sorted(
        (SkippedEntry(lookup, item, movie, code) for lookup, item, movie, code in rows),
        key=lambda entry: (
            entry.place.order,
            entry.movie.title.lower(),
            entry.movie.year or 0,
            str(entry.lookup.id),
        ),
    )
    return entries[:limit], len(entries)


async def reopen_disc(
    db: AsyncSession, lookup_id: uuid.UUID, *, by: uuid.UUID, now: datetime | None = None
) -> SpecLookup:
    """Put a skipped disc back in the queue (AI2), for a person to settle by hand."""
    lookup = await db.get(SpecLookup, lookup_id)
    if lookup is None:
        raise LookupError("No such disc.")
    if lookup.status != "skipped":
        raise QueueError("Only a disc marked No UK page can be looked at again.")
    found_for = await stamp_of_copy(db, lookup.collection_item_id)
    lookup.status = "needs_you"
    lookup.found_for = found_for
    lookup.decided_by = by
    lookup.decided_utc = now or utcnow()
    lookup.note = LOOKED_AT_AGAIN
    await db.commit()
    return lookup
