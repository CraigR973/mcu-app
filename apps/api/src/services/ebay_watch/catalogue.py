"""Which of the collection's films a new eBay listing is — Batch T8a's deal scan.

The film page's estimator asks "is this listing that film?" of 200 listings it searched for
by name. The deal scan asks the reverse of listings nobody searched for: "is this listing
any film we care about?", for about a hundred new ones an hour. The films are few: those on
the Wanted list, and those owned on a format a Blu-ray or 4K would improve on.

**The film's title must open the listing's title**, after at most a few words sellers put
first ("NEW", "4K UHD", "Blu-ray"). Here it also picks the film: "Up" is a word in
thousands of listings, so a film is looked for only where a title can start. The rule and
its words live in the matcher (``matching.LEADING_NOISE``), which since Batch X6 applies it
to the film page's estimator too. The matcher then still has its say, rejecting sequels,
subtitles, bundles, accessories and other formats as it does on the film page.

**A year straight after the title must be the film's** (Batch X1): "Halloween (2018)" is
not the 1978 film, though every word of the 1978 film's title opens it. Eight of the 25 wrong
products the scan found between 26 Sep and 9 Oct were another film of the same name.

**Two films named alike make no match.** If a listing opens with a title two catalogue films
share, it is skipped rather than filed under either.

**A listing naming someone else's cast is another film's** (AG6, MK53-01): "The Invisible Man
(4K UHD Blu-ray) Nash Edgerton Michael Dorman" is the 2020 film, not the 1933 one filed. The
people are the app's own credits (`matching.other_cast_named`).
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field

from sqlalchemy import ColumnElement, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.ebay.matching import (
    MAX_LEADING_WORDS,
    Listing,
    PeopleIndex,
    match,
    name_key,
    opening_run,
    other_cast_named,
    tokens,
)
from src.models.collection_item import FORMAT_RANK, CollectionItem, owned_copy
from src.models.movie import Movie, MovieCredit
from src.models.wanted import WantedItem

#: The formats a deal can be for. A DVD is never an upgrade worth a push.
SCAN_FORMATS = ("4k_uhd", "blu_ray")

_ARTICLES = ("the ", "a ", "an ")


@dataclass(frozen=True)
class CatalogueFilm:
    """A film the scan looks for, and why."""

    movie_id: uuid.UUID
    tmdb_id: int | None
    title: str
    #: TMDB's release year, for the matcher's year rule; ``None`` refuses no year.
    year: int | None
    #: On the Wanted list and still looked for.
    wanted: bool
    #: The Wanted list's format, when one was asked for.
    preferred_format: str | None
    #: The best format owned, as an index into ``FORMAT_RANK``; ``None`` when nothing is
    #: owned. Owned with no readable format is ``len(FORMAT_RANK)``, which nothing improves.
    best_owned: int | None
    #: Everyone the film's credits name, as :func:`~src.ebay.matching.name_key` keys (AG6).
    people: frozenset[tuple[str, ...]] = frozenset()

    @property
    def owned(self) -> bool:
        return self.best_owned is not None

    def wants(self, format_code: str) -> bool:
        return self.wanted and self.preferred_format in (None, format_code)

    def upgraded_by(self, format_code: str) -> bool:
        """A listing on this format is better than anything owned."""
        if self.best_owned is None or format_code not in FORMAT_RANK:
            return False
        return FORMAT_RANK.index(format_code) < self.best_owned


@dataclass
class Catalogue:
    """The films, indexed by the first word of each way their title is written."""

    films: list[CatalogueFilm] = field(default_factory=list)
    #: AG6: the people a listing may name that make it another film's. ``None`` reads no cast.
    people: PeopleIndex | None = None
    _by_first: dict[str, list[tuple[CatalogueFilm, list[str]]]] = field(default_factory=dict)

    def add(self, film: CatalogueFilm) -> None:
        self.films.append(film)
        for variant in title_variants(film.title):
            words = tokens(variant)
            if words:
                self._by_first.setdefault(words[0], []).append((film, words))

    def named_in(self, listing: Listing) -> tuple[CatalogueFilm, str] | None:
        """The one film this listing is, and its format; ``None`` if none or several."""
        words = tokens(listing.title)
        leading = words[: MAX_LEADING_WORDS + 1]
        found: dict[uuid.UUID, tuple[CatalogueFilm, int, str]] = {}
        for word in dict.fromkeys(leading):
            for film, title_words in self._by_first.get(word, []):
                start = opening_run(words, title_words)
                if start is None:
                    continue
                verdict = match(
                    listing, film_title=" ".join(title_words), country="GB", film_year=film.year
                )
                if not verdict.ok or verdict.format_code not in SCAN_FORMATS:
                    continue
                if self.people is not None and other_cast_named(
                    listing.title,
                    film_title=" ".join(title_words),
                    film_people=film.people,
                    people=self.people,
                ):
                    continue
                best = found.get(film.movie_id)
                if best is None or len(title_words) > best[1]:
                    found[film.movie_id] = (film, len(title_words), verdict.format_code)
        if not found:
            return None
        longest = max(length for _, length, _ in found.values())
        winners = [(film, code) for film, length, code in found.values() if length == longest]
        if len(winners) != 1:
            return None
        return winners[0]


def title_variants(title: str) -> list[str]:
    """A title, and without its leading article: sellers often drop "The"."""
    variants = [title]
    lowered = title.lower()
    for article in _ARTICLES:
        if lowered.startswith(article) and len(title) > len(article):
            variants.append(title[len(article) :])
    return variants


#: AS3: what Deals, Wanted and the sale-season push say while :func:`nothing_wanted` holds.
#: The web says the same words (`DealsPage`, `WantedListPage`).
NOTHING_WANTED = "Nothing is on Wanted, so only upgrades are searched on eBay."


def _active_want() -> list[ColumnElement[bool]]:
    """A want the scan searches for: not removed, and not paused."""
    return [WantedItem.deleted_at.is_(None), WantedItem.is_active.is_(True)]


async def nothing_wanted(db: AsyncSession) -> bool:
    """Whether Wanted holds nothing the scan searches for — AS3 (MK61-06, UX62-03).

    While it does not, the scan's films are only those owned on a format a Blu-ray or 4K would
    improve on: eBay is searched for upgrades alone. Deals, Wanted and the sale-season push say
    so, rather than speaking as if Wanted were in use (it has been empty since 24 Nov).
    """
    return (await db.scalar(select(WantedItem.id).where(*_active_want()).limit(1))) is None


async def load_catalogue(db: AsyncSession) -> Catalogue:
    """The identified live films on the Wanted list or on the shelf."""
    wanted_rows = await db.execute(
        select(WantedItem.movie_id, WantedItem.preferred_format).where(*_active_want())
    )
    wanted: dict[uuid.UUID, str | None] = {}
    for movie_id, preferred in wanted_rows:
        code = preferred if preferred in SCAN_FORMATS else None
        wanted[movie_id] = code if movie_id not in wanted else None

    owned_rows = await db.execute(
        select(CollectionItem.movie_id, CollectionItem.formats).where(owned_copy())
    )
    best: dict[uuid.UUID, int] = {}
    for movie_id, formats in owned_rows:
        ranks = [FORMAT_RANK.index(code) for code in formats or [] if code in FORMAT_RANK]
        rank = min(ranks) if ranks else len(FORMAT_RANK)
        best[movie_id] = min(rank, best.get(movie_id, len(FORMAT_RANK)))

    ids = set(wanted) | set(best)
    catalogue = Catalogue()
    if not ids:
        return catalogue
    catalogue.people = await load_people(db)
    credits: dict[uuid.UUID, set[tuple[str, ...]]] = {}
    for movie_id, person in await db.execute(
        select(MovieCredit.movie_id, MovieCredit.person_name).where(MovieCredit.movie_id.in_(ids))
    ):
        credits.setdefault(movie_id, set()).add(name_key(person))
    films = await db.execute(
        select(Movie.id, Movie.tmdb_id, Movie.title, Movie.year).where(
            Movie.id.in_(ids), Movie.deleted_at.is_(None), Movie.tmdb_id.is_not(None)
        )
    )
    for movie_id, tmdb_id, title, year in films:
        catalogue.add(
            CatalogueFilm(
                movie_id=movie_id,
                tmdb_id=tmdb_id,
                title=title,
                year=year,
                wanted=movie_id in wanted,
                preferred_format=wanted.get(movie_id),
                best_owned=best.get(movie_id),
                people=frozenset(credits.get(movie_id, ())),
            )
        )
    return catalogue


async def load_people(db: AsyncSession) -> PeopleIndex:
    """Everyone the app holds as cast on some film, leaving out anyone credited as a writer.

    A writer is named for the book as often as for the film: "IT 2017 4K … Stephen King" is
    the 2017 film, and Stephen King, who has two cameo cast credits here, is not in its
    credits. Leaving writers out cost none of the five MK53-01 films and refused none of the
    290 listings pushed from 26 Sep to 25 Nov wrongly (DECISIONS.md, AG6).
    """
    writers = select(MovieCredit.person_name).where(MovieCredit.role == "writer")
    rows = await db.scalars(
        select(MovieCredit.person_name)
        .where(MovieCredit.role == "cast", MovieCredit.person_name.not_in(writers))
        .distinct()
    )
    return PeopleIndex.of(rows.all())
