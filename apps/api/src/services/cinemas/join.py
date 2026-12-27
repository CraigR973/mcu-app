"""A cinema's listing that TMDB cannot name joins the film another cinema shows — AS9 (CT60-02).

One cinema lists "ZERO A.D.", another "Zero A.D.: The Birth of Christ". TMDB has a film of the
second name only, so the first stood apart: no film page, no owned or seen mark, and a trip
planned from it named a listing. Since AS9 it joins, by the rule the owner approved (#452 choice
7, #463), which amends "a listing never joins a linked film on the title alone" (#327, #342).

**It is decided once, here,** after every cinema of a run is stored and before the digest reads
them, and kept on the film's row, so the programme, the film page, trips and the digest agree.

**A listing may join only when its own lookup found no film of its title** (`identity.NO_FILM`).
One waiting for review, one in conflict, an event, and one not looked up yet are other answers,
and none of them joins. That is the first thing between a rerun of "Dune" and "Dune: Part
Three": TMDB has a film called Dune, so that listing has an answer of its own.

**It joins a film when all of this holds:**

- the film is identified, by its own lookup or by the admin, on a listing at another cinema;
- its title is the listing's cleaned title, or is that title and then a colon and more;
- the two show in the same days: from the first showing to come to the last, no more than
  :data:`APART` between them;
- it is the only such film;
- nothing the cinema says of the film (its year, director or running time) is against it, and the
  cinema does not call the showing a reissue.

**A title before a colon is a weaker claim, so it needs three things more:** the film is in its
first run; what follows the colon is not a number ("Dune: Part Three" is not Dune); and the
listing's own cinema does not list the film under its full title too, which would say that they
are two films. The listing's own title is never cut: "Dune: Part Three" cannot join "Dune".

**Afterwards.** The join holds while the listing's title and facts do (`store._film`), also when
the other cinema stops showing the film: what the film is has not changed. It ends when the
listing's own lookup finds a film or sends it to review, when its title or facts change, and
when a second film comes to match, since then nothing says which it is.
"""

from __future__ import annotations

import re
import uuid
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.cinema import CinemaFilm, CinemaScreening
from src.services.cinemas import identity
from src.services.cinemas.metadata import Candidate, Metadata
from src.services.cinemas.review import relabel, review_key
from src.services.cinemas.store import catalogue_film
from src.services.title_key import fold, plain_marks

#: How far apart one film's days at two cinemas may be. CinemaTimes lists a week and Cineworld a
#: fortnight, so two cinemas opening one film on one Friday can show no day in common.
APART = timedelta(days=7)
#: What follows the colon in a series' numbered film, folded: "Part Three" is "3".
_INSTALMENT = re.compile(r"(?:(?:chapter|episode|volume|book|act) )?\d+\b")

Days = tuple[date, date]


# ---------------------------------------------------------------------------
# The rule, on facts alone
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Listed:
    """A listing TMDB has no film for: what its cinema calls it, says of it, and when it shows."""

    title: identity.Title
    facts: identity.Facts
    source: str
    days: Days


@dataclass
class Shown:
    """An identified film: which sources list it, and its days at each cinema."""

    film: Candidate
    sources: set[str] = field(default_factory=set)
    days: dict[uuid.UUID, Days] = field(default_factory=dict)


@dataclass(frozen=True)
class Answer:
    """The one film a listing goes by, or how many do, or why the one there is does not."""

    film: Candidate | None = None
    matches: tuple[int, ...] = ()
    against: str | None = None


def _before_colon(name: str) -> tuple[str, str] | None:
    head, _, rest = plain_marks(name).partition(":")
    return (head.strip(), rest.strip()) if head.strip() and rest.strip() else None


def _goes_by(title: identity.Title, film: identity.Candidate) -> tuple[bool, str | None]:
    """Whether ``film`` goes by the listing's title; and, when only by what comes before its
    colon, what comes after."""
    if any(film.called(name) for name in title.names):
        return True, None
    for name in (film.title, film.original_title):
        parts = _before_colon(name)
        if parts and identity.same_title(title.query, parts[0]):
            return True, parts[1]
    return False, None


def _near(a: Days, b: Days) -> bool:
    return a[0] - b[1] <= APART and b[0] - a[1] <= APART


def _said_against(facts: identity.Facts, film: identity.Candidate) -> str | None:
    """What the cinema says that this film is not: by the measures `identity` agrees by."""
    dates = [d for d in (film.release_date, *film.uk_cinema) if d]
    year = facts.year or (facts.release.year if facts.release else None)
    close = facts.release and any(abs(d - facts.release) <= timedelta(days=7) for d in dates)
    if year and dates and not close and year not in {d.year for d in dates}:
        return f"the cinema's year {year}"
    directors = {identity.normal(name) for name in film.directors}
    if facts.director and directors and not identity.people(facts.director) & directors:
        return "the director"
    if facts.runtime and film.runtime and abs(facts.runtime - film.runtime) > identity.RUNTIME:
        return "the running time"
    return None


def the_film(listing: Listed, shown: list[Shown], at: set[uuid.UUID]) -> Answer:
    """The one film shown at a cinema other than ``at`` that the listing is, or why none."""
    found: list[tuple[Shown, str | None]] = []
    for each in shown:
        named, after = _goes_by(listing.title, each.film.as_identity())
        if named and any(
            _near(listing.days, days) for venue, days in each.days.items() if venue not in at
        ):
            found.append((each, after))
    ids = tuple(sorted(each.film.tmdb_id for each, _ in found))
    if len(found) != 1:
        return Answer(matches=ids)
    [(only, after)] = found
    film = only.film.as_identity()
    against = (
        "the cinema calls it a reissue"
        if listing.title.rerun_label
        else _said_against(listing.facts, film)
    )
    if against is None and after is not None:
        first = film.first_uk_release
        if first is None or abs(first - listing.days[0]) > identity.FIRST_RUN:
            against = (
                "only the title before the colon matches, and the film is not in its first run"
            )
        elif _INSTALMENT.match(fold(after)):
            against = "only the title before the colon matches, and what follows is a number"
        elif listing.source in only.sources:
            against = "the same cinema lists the film under its full title"
    if against is not None:
        return Answer(matches=ids, against=against)
    return Answer(film=only.film, matches=ids)


# ---------------------------------------------------------------------------
# On the stored programme
# ---------------------------------------------------------------------------


def _record(film: CinemaFilm) -> Candidate | None:
    """The TMDB record an identified film's own lookup kept. A joined listing has none, so it
    never vouches for another."""
    evidence = film.evidence or {}
    if film.identity_status != "verified" or evidence.get("joined"):
        return None
    try:
        kept = Metadata.model_validate(evidence.get("metadata")).candidates
    except ValueError:
        return None
    return next((c for c in kept if c.tmdb_id == evidence.get("tmdbId")), None)


def _may_join(film: CinemaFilm) -> bool:
    evidence = film.evidence or {}
    if film.identity_status == "verified":
        return bool(evidence.get("joined"))
    reason = (evidence.get("identity") or {}).get("reason")
    return film.identity_status == "unverified" and reason == identity.NO_FILM


def _facts(film: CinemaFilm) -> identity.Facts:
    said = (film.evidence or {}).get("sourceIdentity") or {}
    return identity.Facts(
        release=film.source_release_date,
        director=said.get("director"),
        runtime=said.get("runtimeMinutes"),
    )


async def _write(db: AsyncSession, film: CinemaFilm, record: Candidate | None, reason: str) -> None:
    """Make the listing the film ``record`` is, or a listing again, and relabel its showings."""
    linked = record.as_identity() if record else None
    movie = await catalogue_film(db, linked) if linked else None
    film.identity_status = "verified" if linked else "unverified"
    film.movie_id = movie.id if movie else None
    film.original_year = linked.release_date.year if linked and linked.release_date else None
    film.first_uk_release_date = linked.first_uk_release if linked else None
    kept = {k: v for k, v in (film.evidence or {}).items() if k != "joined"}
    film.evidence = {
        **kept,
        **(
            {"joined": {"candidate": record.model_dump(mode="json"), "reason": reason}}
            if record
            else {}
        ),
        "tmdbId": linked.tmdb_id if linked else None,
        "imdbId": linked.imdb_id if linked else None,
        "posterPath": linked.poster_path if linked else None,
        "identity": {
            "outcome": "linked" if linked else "unlinked",
            "reason": "" if linked else reason,
            "corroboration": [reason] if linked else [],
            "others": [],
        },
    }
    for showing in (
        await db.scalars(
            select(CinemaScreening).where(
                CinemaScreening.film_id == film.id, CinemaScreening.deleted_at.is_(None)
            )
        )
    ).all():
        relabel(film, showing, linked)


async def join_listings(db: AsyncSession, now: datetime) -> dict[str, Any]:
    """Join, keep or part every listing with a showing to come. The caller commits.

    Returns what it did, by title, for the run's report."""
    rows = (
        await db.execute(
            select(
                CinemaFilm,
                CinemaScreening.venue_id,
                func.min(CinemaScreening.local_date),
                func.max(CinemaScreening.local_date),
            )
            .join(CinemaScreening, CinemaScreening.film_id == CinemaFilm.id)
            .where(
                CinemaScreening.starts_utc > now,
                CinemaScreening.deleted_at.is_(None),
                CinemaScreening.source_expired.is_(False),
                CinemaScreening.confirmation.in_(("confirmed", "unconfirmed")),
                CinemaFilm.deleted_at.is_(None),
            )
            .group_by(CinemaFilm.id, CinemaScreening.venue_id)
            .order_by(CinemaFilm.title, CinemaFilm.id)
        )
    ).all()
    shown: dict[int, Shown] = {}
    listings: dict[tuple[str, str], list[tuple[CinemaFilm, uuid.UUID, date, date]]]
    listings = defaultdict(list)
    for film, venue, first, last in rows:
        if (record := _record(film)) is not None:
            each = shown.setdefault(record.tmdb_id, Shown(record))
            each.sources.add(film.source)
            was = each.days.get(venue, (first, last))
            each.days[venue] = (min(was[0], first), max(was[1], last))
        elif _may_join(film):
            # A source that lists a film once per showing is asked once, as the film page does.
            listings[(film.source, review_key(film))].append((film, venue, first, last))
    did: dict[str, list[dict[str, Any]]] = {"joined": [], "kept": [], "parted": [], "apart": []}
    for (source, _), members in listings.items():
        films = {film.id: film for film, *_ in members}
        name = members[0][0].title
        days = (min(first for *_, first, _ in members), max(last for *_, last in members))
        listing = Listed(identity.read_title(name, days[0]), _facts(members[0][0]), source, days)
        answer = the_film(listing, list(shown.values()), {venue for _, venue, _, _ in members})
        for film in films.values():
            held = (film.evidence or {}).get("tmdbId") if film.evidence.get("joined") else None
            entry: dict[str, Any] = {"title": film.title, "source": film.source}
            if held is not None and answer.matches in ((), (held,)):
                did["kept"].append({**entry, "tmdbId": held})
            elif answer.film is not None:
                reason = (
                    f"another cinema shows {answer.film.title} in the same days, the only film "
                    f"that goes by this title, and TMDB has no film called {listing.title.query}"
                )
                await _write(db, film, answer.film, reason)
                did["joined"].append({**entry, "tmdbId": answer.film.tmdb_id})
            elif held is not None:
                await _write(db, film, None, identity.NO_FILM)
                did["parted"].append({**entry, "tmdbId": held, "matches": list(answer.matches)})
            elif answer.matches:
                did["apart"].append(
                    {
                        **entry,
                        "matches": list(answer.matches),
                        "why": answer.against or "more than one film goes by this title",
                    }
                )
    await db.flush()
    return {what: entries for what, entries in did.items() if entries}
