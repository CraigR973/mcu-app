"""Which film a doubtful diary line is, by rule — AI5 (#407).

On 12 Dec the owner found most of the 82 diary questions AI3 asked plain to see ("a lot of these
seem quite obvious to solve"). They were doubtful because TMDB holds several films of their
name, often dozens. The diary's year and TMDB's vote counts settle nearly all of them. Five
rules, tried in order; a question none settles stays its person's:

1. **only match**: one film or series on TMDB has the diary's title and year.
2. **famous one**: several have it, and one has ten times the votes of every other, and 100 at
   least.
3. **found afresh**: rule 1 or 2, by a film the question did not offer. The search that wrote six
   of the questions dropped part of their titles, so offered only other films.
4. **longer title**: nothing has the exact title, but one film or series of that year whose title
   runs on from it (a "Part One") has 1,000 votes and ten times the rest.
5. **a year out**: nothing of the diary's year is plausible (under 20 votes), and a film of the
   same title a year either side has 1,000 votes and ten times every other of that title.
   Letterboxd dates a film by its first showing, TMDB by its main release, so the two can be a
   year apart. Films only: a series a year out is a different thing, its person's to say.

**The guard.** A pick by rules 1 to 3 stands only if no film or series of the same title a year
either side has ten times its votes (and 100 at least). On 12 Dec it stopped one line matching an
11-vote film of its year, where the famous film of that title, a year later on TMDB, has 6,747.

Titles compare by the house rule's words level (``title_key``, #280): case, accents and
punctuation aside, "&" read as "and" and numbers as digits; a leading article counts, so "Rooks"
is not "The Rooks". The made-up titles here and in the tests stand in for the
diaries, which never enter git (#161). Nothing here writes; ``settle_diary_questions`` does.
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from typing import Any, Protocol

from src.services.title_key import Strictness, title_key
from src.tmdb.models import Movie as TmdbMovie
from src.tmdb.models import SearchResults, TvSearchResults, TvShow

ONLY = "only match"
FAMOUS = "famous one"
AFRESH = "found afresh"
LONGER = "longer title"
YEAR_OUT = "a year out"
RULES = (ONLY, FAMOUS, AFRESH, LONGER, YEAR_OUT)

#: Rule 2's floor, and the guard's.
MIN_FAMOUS = 100
#: How far ahead the famous one must be: ten times the next.
FAR = 10
#: Rules 4 and 5 reach past the diary's own title or year, so they ask for more.
MIN_BIG = 1000
#: Under this many votes, a film of the diary's year is not a plausible answer (rule 5).
FAINT = 20
#: How many search results each rule reads: the first page's top, as TMDB ranks them.
_TOP = 20


class Lookup(Protocol):
    """What the rules ask of TMDB. :class:`~src.tmdb.TMDBClient` is one."""

    async def get_movie(
        self, movie_id: int, append_to_response: list[str] | None = ..., language: str = ...
    ) -> TmdbMovie: ...

    async def get_tv_full(self, tv_id: int, language: str = ...) -> TvShow: ...

    async def search_movie(
        self,
        query: str,
        year: int | None = ...,
        page: int = ...,
        language: str = ...,
        include_adult: bool = ...,
    ) -> SearchResults: ...

    async def search_tv(
        self, query: str, page: int = ..., language: str = ...
    ) -> TvSearchResults: ...


def words_of(text: str | None) -> str:
    """A title as the rules compare it: the house rule's words level (#280), so case, accents and
    punctuation aside, "&" read as "and" and numbers as digits, with a leading article kept."""
    return title_key(text or "", Strictness.WORDS)


@dataclass(frozen=True)
class Pick:
    """A film or series TMDB holds, with its votes."""

    title: str
    year: int | None
    votes: int
    tmdb_id: int | None = None
    tmdb_tv_id: int | None = None

    @property
    def key(self) -> tuple[str, int | None]:
        return ("tv", self.tmdb_tv_id) if self.tmdb_tv_id is not None else ("film", self.tmdb_id)

    @property
    def is_series(self) -> bool:
        return self.tmdb_tv_id is not None

    @property
    def name(self) -> str:
        kind = "TV series" if self.is_series else "film"
        return f"{self.title} ({self.year}), {kind}" if self.year else f"{self.title}, {kind}"


@dataclass(frozen=True)
class Decision:
    """What the rules make of one line: a pick and the rule that made it, or neither."""

    rule: str | None
    pick: Pick | None
    why: str

    @property
    def settled(self) -> bool:
        return self.pick is not None


def _votes(picks: Iterable[Pick]) -> str:
    return ", ".join(f"{pick.votes:,}" for pick in picks)


def far_ahead(picks: Sequence[Pick], floor: int) -> Pick | None:
    """The one with ten times the votes of every other and ``floor`` at least, or None."""
    if not picks:
        return None
    ranked = sorted(picks, key=lambda pick: -pick.votes)
    top = ranked[0]
    second = ranked[1].votes if len(ranked) > 1 else 0
    if top.votes >= floor and top.votes >= FAR * max(second, 1):
        return top
    return None


async def _films(look: Lookup, title: str, year: int | None = None) -> list[Pick]:
    found = await look.search_movie(title, year=year)
    return [
        Pick(hit.title, hit.year, hit.vote_count, tmdb_id=hit.id) for hit in found.results[:_TOP]
    ]


async def _series(look: Lookup, title: str) -> list[Pick]:
    found = await look.search_tv(title)
    return [
        Pick(hit.name, hit.year, hit.vote_count, tmdb_tv_id=hit.id) for hit in found.results[:_TOP]
    ]


async def offered_pick(look: Lookup, choice: dict[str, Any]) -> Pick | None:
    """A question's choice as a pick, with its votes from TMDB; None for "None of these"."""
    if choice.get("tmdbTvId") is not None:
        show = await look.get_tv_full(int(choice["tmdbTvId"]))
        return Pick(choice["title"], choice.get("year"), show.vote_count or 0, None, show.id)
    if choice.get("tmdbId") is not None:
        movie = await look.get_movie(int(choice["tmdbId"]))
        return Pick(choice["title"], choice.get("year"), movie.vote_count, tmdb_id=movie.id)
    return None


def _named(picks: Iterable[Pick], title: str, years: Iterable[int]) -> list[Pick]:
    wanted, within = words_of(title), set(years)
    return [pick for pick in picks if words_of(pick.title) == wanted and pick.year in within]


def _unique(picks: Iterable[Pick]) -> list[Pick]:
    kept: dict[tuple[str, int | None], Pick] = {}
    for pick in picks:
        kept.setdefault(pick.key, pick)
    return list(kept.values())


async def decide(
    look: Lookup, title: str, year: int | None, offered: Sequence[dict[str, Any]]
) -> Decision:
    """Which film or series a diary line of ``title`` and ``year`` is, by the five rules, from
    the films its question ``offered`` (the card's choices) and a fresh search."""
    if year is None:
        return Decision(None, None, "the diary gives no year")
    given = [pick for pick in [await offered_pick(look, c) for c in offered] if pick]
    films_then = await _films(look, title, year)
    films_any = await _films(look, title)
    series = await _series(look, title)
    near = _unique(_named([*given, *films_then, *films_any, *series], title, (year - 1, year + 1)))
    exact = _unique(_named(given, title, (year,)) + _named([*films_then, *series], title, (year,)))
    keys_offered = {pick.key for pick in given}

    if exact:
        chosen = exact[0] if len(exact) == 1 else far_ahead(exact, MIN_FAMOUS)
        if chosen is not None:
            rivals = [
                pick
                for pick in near
                if pick.votes >= max(FAR * chosen.votes, MIN_FAMOUS) and pick.key != chosen.key
            ]
            if not rivals:
                if chosen.key not in keys_offered:
                    rule = AFRESH
                else:
                    rule = ONLY if len(exact) == 1 else FAMOUS
                others = _votes(pick for pick in exact if pick is not chosen)
                why = f"{chosen.votes:,} votes" + (f" against {others}" if others else "")
                return Decision(rule, chosen, why)

    if all(pick.votes < FAINT for pick in exact):
        around = _unique([*near, *exact])
        out = [p for p in around if not p.is_series and p.year in (year - 1, year + 1)]
        famous = far_ahead(out, MIN_BIG)
        if famous is not None and all(
            famous.votes >= FAR * max(other.votes, 1) for other in around if other is not famous
        ):
            others = _votes(p for p in around if p is not famous) or "none"
            return Decision(YEAR_OUT, famous, f"{famous.votes:,} votes against {others}")

    if not exact:
        stem = words_of(title)
        runs_on = _unique(
            pick
            for pick in [*films_any, *series]
            if pick.year == year and words_of(pick.title).startswith(stem + " ")
        )
        famous = far_ahead(runs_on, MIN_BIG)
        if famous is not None:
            others = _votes(p for p in runs_on if p is not famous) or "none"
            return Decision(LONGER, famous, f"{famous.votes:,} votes against {others}")

    return Decision(None, None, "no film or series is plainly the one")


async def series_first(look: Lookup, title: str) -> Pick | None:
    """For a question left to its person: the most voted series whose name is the diary's title
    or begins it ("Odd Hours 5: The Finale" begins with "Odd Hours"), so the card can
    offer it first. Letterboxd lists few series, so a series watched is often logged as a film
    of its name."""
    stem = words_of(title)
    cut = re.split(r"\s+\d|:", title, maxsplit=1)[0].strip()
    found = await _series(look, title)
    if cut and cut != title:
        found += await _series(look, cut)
    named = [
        pick
        for pick in _unique(found)
        if stem == words_of(pick.title) or stem.startswith(words_of(pick.title) + " ")
    ]
    return max(named, key=lambda pick: pick.votes, default=None)
