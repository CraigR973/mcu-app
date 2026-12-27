"""Building and refreshing completion sets — roadmap §11.1.

Two jobs, kept apart on purpose:

**Choosing which sets exist** is a question about *this* collection, answered from
``movie_credits`` — the people this collection already holds several films by. No names
are typed, no TMDB search is run, and therefore nothing can be matched to the wrong
person: the TMDB id came from the film's own credits when it was identified.

**Filling a set in** is a question for TMDB, answered by one call per set.

The dangerous part is neither of those; it is **what counts as a member**. TMDB's
``/person/{id}/movie_credits`` returns everything a person touched — Hitchcock's producing
credits, his acting cameos, television, and entries with no release date that never came
out. A set that included them would report "12 of 91" where the truth is "12 of 54", and
the number would look entirely plausible. Every filter below exists because of that, and
each one is stated rather than inferred.

**A film dropped by mistake is as invisible as a producing credit is plausible** (AS8, CT60-01).
Until then the filters recorded nothing, and seven sets were each short of a film on the shelf:
TMDB's own list of a person's films of 40 minutes or less named *North by Northwest* and *The
Departed*. So every rule that leaves a film out has a name (:data:`WHY`), an owned film's is kept
with its set, that list only nominates (:func:`really_short`), and :func:`owned_but_missing`
names an owned film whose own credits put it in a set that does not hold it.
"""

from __future__ import annotations

import re
import uuid
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any, Literal, get_args

from sqlalchemy import func, or_, select, tuple_
from sqlalchemy.ext.asyncio import AsyncSession

from src.clock import utcnow
from src.models.collection_item import owned_film
from src.models.completion_set import MIN_OWNED_FOR_SET, CompletionSet
from src.models.movie import Movie, MovieCredit
from src.services.title_key import plain_marks
from src.tmdb import Person, PersonMovieCredit, PersonMovieCredits, TMDBClient

#: Only films this person *directed*. TMDB puts a director's producing and writing credits
#: in the same ``crew`` array, and "the Hitchcock films" means the ones he directed.
DIRECTOR_JOB = "Director"

#: An actor's set counts films they were billed in the top ten of, not every walk-on. TMDB's
#: ``order`` counts from 0, so the ninth is the tenth billed (Batch X12c, CT46-07: 12 of the 20
#: actor sets had been chosen from background players, because the old rule counted any credit
#: and members were kept to 15).
MAX_BILLING_ORDER = 9

#: An actor appearing as themselves (an interview, a tribute, a making-of) or in footage from
#: another film is not a film of theirs to collect (AR2, #450). The dry run on 24 Dec (#448): 233
#: of the actor sets' missing films, across 18 of 20 sets, and none of the 842 owned films.
#:
#: **One whole part of the credit must say so** (AS8, CT60-05). TMDB writes a credit in parts,
#: "Self - Narrator", "Himself / Charlie McCarthy", "Billy Bush (Self)", and AR2 took the word
#: wherever it stood, so "Future Self" and "Self-Made Man" left a set too. A hyphen parts a credit
#: only with a space beside it.
_CREDIT_PARTS = re.compile(r"\s+-|-\s+|[/()\[\],;]")
_AS_SELF = re.compile(
    r"(?:self|himself|herself|themselves|myself|interviewee|presenter)(?:\.\s.*)?", re.IGNORECASE
)
#: "(archive footage)" and TMDB's other spellings of it, "(archival footage)" and "(archival)".
_ARCHIVE = re.compile(r"\barchiv(?:e|al) footage\b|^archival$", re.IGNORECASE)

#: At most this many minutes is a short, not a film in a set (Batch X12c).
SHORT_MINUTES = 40

#: A credit with no release date has not come out. Counting unreleased films as "missing"
#: would make every set permanently incomplete by construction.
#:
#: A credit with a release date but no votes is usually a duplicate or a fragment TMDB has
#: not cleaned up; requiring *some* evidence the film exists keeps a filmography from
#: growing phantom denominators over time.
MIN_VOTE_COUNT = 1

#: Why a credited film is not in the person's set. In the order the rules are asked, so of two
#: credits on one film (a writer-producer, an actor in two parts) the later rule is the one that
#: kept it out: "nobody has rated it" says more than "as its producer".
Rule = Literal["job", "billing", "self", "uncredited", "video", "undated", "unvoted", "short"]
RULES: tuple[Rule, ...] = get_args(Rule)

#: Each rule in words, for whoever reads a refresh.
WHY: Mapping[Rule, str] = {
    "job": "credited, but not as its director",
    "billing": "billed below the top ten",
    "self": "there as themselves, or in archive footage",
    "uncredited": "no longer on TMDB's list of their films",
    "video": "TMDB calls it a video or compilation",
    "undated": "TMDB has no release date for it",
    "unvoted": "nobody has rated it on TMDB",
    "short": f"{SHORT_MINUTES} minutes or less",
}


@dataclass(frozen=True)
class SetCandidate:
    """A person this collection holds enough films by to be worth measuring against."""

    set_type: str
    tmdb_person_id: int
    name: str
    owned_count: int


@dataclass(frozen=True)
class DroppedFilm:
    """An owned film one set's person is credited on, and the rule that kept it out of the set."""

    set_type: str
    set_name: str
    tmdb_id: int
    title: str
    year: int | None
    why: Rule


@dataclass(frozen=True)
class MissingFilm:
    """An owned film its own credits put in a set, or several, that does not hold it."""

    tmdb_id: int
    title: str
    year: int | None
    #: The sets' names, in order.
    sets: tuple[str, ...]


@dataclass
class RefreshResult:
    """What a refresh did, in the shape a report can be read from.

    ``errors`` is a list rather than a count because `STATUS.md` gotcha 16's lesson from
    Batch 4's import was that a summary's success lines are not the interesting part.
    """

    created: int = 0
    updated: int = 0
    unchanged: int = 0
    skipped: int = 0
    #: Sets whose person is no longer one of the collection's candidates (Batch X12c): removed.
    removed: int = 0
    errors: list[str] = field(default_factory=list)
    #: Each owned film a rule left out of a set (AS8), set by set.
    dropped: list[DroppedFilm] = field(default_factory=list)
    #: Owned films still missing from a set with no such reason: a set left as it was, or a
    #: rule that is wrong (AS8).
    missing: list[MissingFilm] = field(default_factory=list)

    @property
    def total(self) -> int:
        return self.created + self.updated + self.unchanged


async def candidate_people(
    db: AsyncSession, *, limit_per_type: int = 20, min_owned: int = MIN_OWNED_FOR_SET
) -> list[SetCandidate]:
    """The directors and actors this collection has the biggest stake in.

    Ordered by how many of their films are owned, which is the only ordering that makes
    the top of the insights page the part someone cares about. Ties break on name so a
    re-run produces the same set rather than an arbitrary slice of a tie.
    """
    candidates: list[SetCandidate] = []
    for set_type, role in (("director", "director"), ("actor", "cast")):
        owned = func.count(func.distinct(MovieCredit.movie_id)).label("owned")
        rows = (
            await db.execute(
                select(MovieCredit.tmdb_person_id, MovieCredit.person_name, owned)
                .join(Movie, Movie.id == MovieCredit.movie_id)
                .where(
                    MovieCredit.role == role,
                    MovieCredit.tmdb_person_id.is_not(None),
                    Movie.deleted_at.is_(None),
                    # An unidentified film has no TMDB id, so it can never be matched
                    # against a filmography — counting it as owned would overstate every
                    # set it appears in.
                    Movie.tmdb_id.is_not(None),
                    # A film only watched or wanted has a row, but is not owned (#269).
                    owned_film(),
                    # An actor counts only for films they are top-ten billed in (Batch X12c).
                    # Directors carry no billing position.
                    or_(MovieCredit.role != "cast", MovieCredit.display_order <= MAX_BILLING_ORDER),
                )
                .group_by(MovieCredit.tmdb_person_id, MovieCredit.person_name)
                .having(owned >= min_owned)
                .order_by(owned.desc(), MovieCredit.person_name.asc())
                .limit(limit_per_type)
            )
        ).all()
        candidates.extend(
            SetCandidate(
                set_type=set_type,
                tmdb_person_id=int(person_id),
                name=name,
                owned_count=int(count),
            )
            for person_id, name, count in rows
        )
    return candidates


def _year(release_date: str | None) -> int | None:
    if not release_date or len(release_date) < 4:
        return None
    try:
        return int(release_date[:4])
    except ValueError:
        return None


def as_self_or_archive(character: str | None) -> bool:
    """The credit is the actor as themselves, or only footage of them (AR2, #450; AS8)."""
    parts = [part.strip() for part in _CREDIT_PARTS.split(plain_marks(character or ""))]
    return any(_AS_SELF.fullmatch(part) or _ARCHIVE.search(part) for part in parts)


def rule_against(
    credit: PersonMovieCredit, set_type: str, *, short_ids: frozenset[int] = frozenset()
) -> Rule | None:
    """The rule that keeps this credit out of the person's set, or ``None`` for a member."""
    if set_type == "director" and credit.job != DIRECTOR_JOB:
        return "job"
    if set_type == "actor" and (credit.order is None or credit.order > MAX_BILLING_ORDER):
        return "billing"
    if set_type == "actor" and as_self_or_archive(credit.character):
        return "self"
    # A compilation (TMDB's `video` flag) or a short is not a film in the set (CT46-07: 6 of
    # Nolan's 19 were shorts or compilations).
    if credit.video:
        return "video"
    if _year(credit.release_date) is None:
        return "undated"
    if (credit.vote_count or 0) < MIN_VOTE_COUNT:
        return "unvoted"
    if credit.id in short_ids:
        return "short"
    return None


@dataclass(frozen=True)
class Selection:
    """A person's films, sorted into the set's members and what each other one fell to."""

    members: list[PersonMovieCredit]
    dropped: dict[int, tuple[PersonMovieCredit, Rule]]


def select_films(
    credits: PersonMovieCredits, set_type: str, *, short_ids: frozenset[int] = frozenset()
) -> Selection:
    """The films that belong in this person's set, deduplicated by TMDB id, and the rest.

    Deduplication matters more than it looks: TMDB lists a person once per job, so someone
    credited as both director and writer appears twice in ``crew`` and would otherwise be
    counted twice in the denominator of their own set. One credit that passes makes the film a
    member; a film none of whose credits passes falls to the last rule any of them reached.

    ``short_ids`` are the person's films known to be :data:`SHORT_MINUTES` or less.
    """
    chosen: dict[int, PersonMovieCredit] = {}
    dropped: dict[int, tuple[PersonMovieCredit, Rule]] = {}
    for credit in credits.crew if set_type == "director" else credits.cast:
        why = rule_against(credit, set_type, short_ids=short_ids)
        if why is None:
            chosen.setdefault(credit.id, credit)
            continue
        held = dropped.get(credit.id)
        if held is None or RULES.index(why) > RULES.index(held[1]):
            dropped[credit.id] = (credit, why)
    members = sorted(chosen.values(), key=lambda c: (_year(c.release_date) or 0, c.title))
    return Selection(members, {i: drop for i, drop in dropped.items() if i not in chosen})


def select_members(
    credits: PersonMovieCredits, set_type: str, *, short_ids: frozenset[int] = frozenset()
) -> list[PersonMovieCredit]:
    """The films that belong in this person's set (:func:`select_films`), oldest first."""
    return select_films(credits, set_type, short_ids=short_ids).members


async def film_lengths(db: AsyncSession) -> dict[int, int]:
    """How long each catalogued film is, by TMDB id, from its own TMDB record. One read."""
    rows = await db.execute(
        select(Movie.tmdb_id, Movie.runtime_minutes).where(
            Movie.tmdb_id.is_not(None), Movie.deleted_at.is_(None), Movie.runtime_minutes > 0
        )
    )
    return {int(tmdb_id): int(minutes) for tmdb_id, minutes in rows if tmdb_id is not None}


async def really_short(
    tmdb: TMDBClient, nominated: Iterable[int], lengths: dict[int, int]
) -> frozenset[int]:
    """Which of these films are shorts by **their own record** (AS8, CT60-01).

    TMDB's discover, asked for a person's films of 1 to 40 minutes, is the only list of shorts
    there is, and on 27 Dec it held five owned classics of 94 to 162 minutes. So it nominates,
    and a film leaves the set only when its own record says so. ``lengths`` is what is known
    already; a film not in it is read once and added, 0 when TMDB does not know. **A film of
    unknown length stays:** a short that should not count is on the page for a person to mark
    "Doesn't count", and a film left out by mistake is nowhere at all.
    """
    short: set[int] = set()
    for tmdb_id in sorted(nominated):
        if tmdb_id not in lengths:
            lengths[tmdb_id] = (await tmdb.get_movie(tmdb_id)).runtime or 0
        if 0 < lengths[tmdb_id] <= SHORT_MINUTES:
            short.add(tmdb_id)
    return frozenset(short)


# ---------------------------------------------------------------------------
# An owned film its credits put in a set that does not hold it — AS8 (CT60-01)
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class OwnedCredit:
    """An owned film's own credit that would make it a member: its director, or top-ten billed."""

    set_type: str
    person_id: int
    tmdb_id: int
    title: str
    year: int | None
    character: str | None
    minutes: int | None


@dataclass(frozen=True)
class SetView:
    """What the check reads of a set: whose it is, what it holds, and what it left out and why."""

    set_type: str
    person_id: int
    name: str
    members: frozenset[int]
    dropped: Mapping[int, str]

    @classmethod
    def of(cls, row: CompletionSet) -> SetView | None:
        """The view of a stored set, or ``None`` for one that is no person's."""
        if row.set_type not in ROLE_FOR or not row.set_key.isdigit():
            return None
        kept = (row.set_metadata or {}).get("dropped")
        return cls(
            row.set_type,
            int(row.set_key),
            row.set_name,
            frozenset(row.member_tmdb_ids or []),
            {
                film["tmdbId"]: str(film.get("why"))
                for film in (kept if isinstance(kept, list) else [])
                if isinstance(film, dict) and isinstance(film.get("tmdbId"), int)
            },
        )


#: The stored credit that makes a film one of the person's, for each kind of set.
ROLE_FOR = {"director": "director", "actor": "cast"}


async def owned_credits(
    db: AsyncSession, people: Iterable[tuple[str, int]]
) -> dict[tuple[str, int], list[OwnedCredit]]:
    """Each set's person's owned films by the films' own stored credits. One read."""
    wanted = {(ROLE_FOR[kind], person): kind for kind, person in people}
    if not wanted:
        return {}
    rows = await db.execute(
        select(
            MovieCredit.role,
            MovieCredit.tmdb_person_id,
            Movie.tmdb_id,
            Movie.title,
            Movie.year,
            MovieCredit.character_name,
            Movie.runtime_minutes,
        )
        .join(Movie, Movie.id == MovieCredit.movie_id)
        .where(
            tuple_(MovieCredit.role, MovieCredit.tmdb_person_id).in_(list(wanted)),
            Movie.deleted_at.is_(None),
            Movie.tmdb_id.is_not(None),
            owned_film(),
            or_(MovieCredit.role != "cast", MovieCredit.display_order <= MAX_BILLING_ORDER),
        )
        .order_by(Movie.year, Movie.title, Movie.tmdb_id, MovieCredit.display_order)
    )
    found: dict[tuple[str, int], list[OwnedCredit]] = {}
    for role, person_id, tmdb_id, title, year, character, minutes in rows:
        kind = wanted[(role, person_id)]
        found.setdefault((kind, person_id), []).append(
            OwnedCredit(kind, person_id, tmdb_id, title, year, character, minutes)
        )
    return found


def _left_out_on_purpose(credit: OwnedCredit, why: str | None) -> bool:
    """Whether a film is missing for a reason: one the refresh recorded, or one its own record
    gives before any refresh has seen it. A recorded "short" is not believed of a film whose
    own record is longer, which is how CT60-01 went unseen."""
    if as_self_or_archive(credit.character):
        return True
    if credit.minutes:
        if credit.minutes <= SHORT_MINUTES:
            return True
        if why == "short":
            return False
    return why is not None


def missing_from_sets(
    sets: Iterable[SetView], credits: Mapping[tuple[str, int], Sequence[OwnedCredit]]
) -> list[MissingFilm]:
    """Owned films their own credits put in a set that does not hold them, with no reason."""
    films: dict[int, OwnedCredit] = {}
    absent: dict[int, set[str]] = {}
    for one in sets:
        for credit in credits.get((one.set_type, one.person_id), ()):
            if credit.tmdb_id in one.members:
                continue
            if _left_out_on_purpose(credit, one.dropped.get(credit.tmdb_id)):
                continue
            films[credit.tmdb_id] = credit
            absent.setdefault(credit.tmdb_id, set()).add(one.name)
    return [
        MissingFilm(tmdb_id, credit.title, credit.year, tuple(sorted(absent[tmdb_id])))
        for tmdb_id, credit in sorted(
            films.items(), key=lambda film: (film[1].year or 0, film[1].title, film[0])
        )
    ]


async def owned_but_missing(db: AsyncSession) -> list[MissingFilm]:
    """The check itself, over the sets as they stand, for the daily check. Asks TMDB nothing."""
    rows = (await db.scalars(select(CompletionSet))).all()
    sets = [view for row in rows if (view := SetView.of(row)) is not None]
    return missing_from_sets(
        sets, await owned_credits(db, [(one.set_type, one.person_id) for one in sets])
    )


def build_metadata(
    candidate: SetCandidate,
    members: Sequence[PersonMovieCredit],
    person: Person | None,
    dropped: Sequence[DroppedFilm] = (),
) -> dict[str, Any]:
    """The cached display rows §11.2's missing-films list reads, plus provenance, and why each
    owned film the person is credited on is not in the set (AS8), for the daily check."""
    return {
        "members": [
            {
                "tmdbId": member.id,
                "title": member.title,
                "year": _year(member.release_date),
                "posterPath": member.poster_path,
            }
            for member in members
        ],
        "tmdbPersonId": candidate.tmdb_person_id,
        "personProfilePath": person.profile_path if person is not None else None,
        "sourceRole": candidate.set_type,
        "dropped": [
            {"tmdbId": film.tmdb_id, "title": film.title, "year": film.year, "why": film.why}
            for film in dropped
        ],
    }


def _owned_drops(
    candidate: SetCandidate,
    selection: Selection,
    owned: Mapping[int, tuple[str, int | None]],
    credited: Sequence[OwnedCredit],
) -> list[DroppedFilm]:
    """Each owned film this set leaves out, and the rule, by year and title. A film whose own
    credits name the person and whom TMDB no longer lists on it is one too: no refresh can put
    it back."""
    why = {tmdb_id: rule for tmdb_id, (_, rule) in selection.dropped.items() if tmdb_id in owned}
    known = {member.id for member in selection.members} | why.keys()
    why |= {c.tmdb_id: "uncredited" for c in credited if c.tmdb_id not in known}
    return sorted(
        (
            DroppedFilm(candidate.set_type, candidate.name, tmdb_id, *owned[tmdb_id], rule)
            for tmdb_id, rule in why.items()
            if tmdb_id in owned
        ),
        key=lambda film: (film.year or 0, film.title, film.tmdb_id),
    )


async def _owned_films(db: AsyncSession) -> dict[int, tuple[str, int | None]]:
    """Every owned film's title and year, by TMDB id."""
    rows = await db.execute(
        select(Movie.tmdb_id, Movie.title, Movie.year).where(
            Movie.tmdb_id.is_not(None), Movie.deleted_at.is_(None), owned_film()
        )
    )
    return {int(tmdb_id): (title, year) for tmdb_id, title, year in rows if tmdb_id is not None}


async def refresh_sets(
    db: AsyncSession,
    tmdb: TMDBClient,
    *,
    limit_per_type: int = 20,
    dry_run: bool = False,
) -> RefreshResult:
    """Rebuild every candidate set from TMDB. Idempotent, keyed on ``(set_type, set_key)``.

    An error on one person is recorded and the rest continue. A refresh that abandoned 24
    good sets because TMDB 500'd on the 25th would leave the table in a state nobody could
    reason about, and the next run would hit the same wall.

    ``dry_run`` reads TMDB and writes nothing — gotcha 16 is the record of what the first
    real write against real data cost when it was not rehearsed.
    """
    result = RefreshResult()
    candidates = await candidate_people(db, limit_per_type=limit_per_type)

    existing = {
        (row.set_type, row.set_key): row
        for row in (await db.execute(select(CompletionSet))).scalars().all()
    }
    views = {key: view for key, row in existing.items() if (view := SetView.of(row)) is not None}
    owned = await _owned_films(db)
    credited = await owned_credits(db, [(c.set_type, c.tmdb_person_id) for c in candidates])
    lengths = await film_lengths(db)

    for candidate in candidates:
        try:
            credits = await tmdb.get_person_movie_credits(candidate.tmdb_person_id)
        except Exception as exc:  # noqa: BLE001 - one bad person must not end the run
            result.errors.append(f"{candidate.name} ({candidate.tmdb_person_id}): {exc}")
            continue

        # A portrait improves the card but cannot be allowed to hide a set: TMDB may have a
        # complete filmography while a person record is temporarily unavailable.
        try:
            person = await tmdb.get_person(candidate.tmdb_person_id)
        except Exception:  # noqa: BLE001 - initials are the deliberate fallback
            person = None

        try:
            listed = await tmdb.get_short_film_ids(
                candidate.tmdb_person_id, role=candidate.set_type
            )
            would_be = {film.id for film in select_members(credits, candidate.set_type)}
            shorts = await really_short(tmdb, would_be & set(listed), lengths)
        except Exception as exc:  # noqa: BLE001 - one bad person must not end the run
            # Left as it was: writing the set with its shorts back in would undo the filter
            # for it, and the next run tries again.
            result.errors.append(f"{candidate.name}: shorts not checked, set left as it was: {exc}")
            continue
        selection = select_films(credits, candidate.set_type, short_ids=shorts)
        members = selection.members
        if not members:
            # A person TMDB has no releasable films for. Writing an empty set would show
            # "you own 3 of 0", which is worse than not showing the set.
            result.skipped += 1
            continue

        key = (candidate.set_type, str(candidate.tmdb_person_id))
        dropped = _owned_drops(
            candidate,
            selection,
            owned,
            credited.get((candidate.set_type, candidate.tmdb_person_id), ()),
        )
        result.dropped.extend(dropped)
        member_ids = [member.id for member in members]
        metadata = build_metadata(candidate, members, person, dropped)
        views[key] = SetView(
            candidate.set_type,
            candidate.tmdb_person_id,
            candidate.name,
            frozenset(member_ids),
            {film.tmdb_id: film.why for film in dropped},
        )
        row = existing.get(key)

        if row is None:
            result.created += 1
            if not dry_run:
                db.add(
                    CompletionSet(
                        id=uuid.uuid4(),
                        set_type=candidate.set_type,
                        set_key=str(candidate.tmdb_person_id),
                        set_name=candidate.name,
                        member_tmdb_ids=member_ids,
                        set_metadata=metadata,
                        last_refreshed=utcnow(),
                    )
                )
            continue

        if (
            row.member_tmdb_ids == member_ids
            and row.set_name == candidate.name
            and row.set_metadata == metadata
        ):
            result.unchanged += 1
            # `last_refreshed` still moves: "we checked and nothing changed" is a
            # different fact from "we have not looked since Tuesday", and the weekly job
            # needs the second one to decide what is stale.
            if not dry_run:
                row.last_refreshed = utcnow()
            continue

        result.updated += 1
        if not dry_run:
            row.set_name = candidate.name
            row.member_tmdb_ids = member_ids
            row.set_metadata = metadata
            row.last_refreshed = utcnow()

    # A set whose person is no longer chosen (Batch X12c: the top-ten rule dropped 22 of the 40,
    # background players among them) is removed, or it would sit beside its replacements. A
    # person still chosen but skipped or failed this run keeps the set they have.
    chosen = {(c.set_type, str(c.tmdb_person_id)) for c in candidates}
    retired = [row for key, row in existing.items() if key not in chosen]
    result.removed = len(retired)
    result.missing = missing_from_sets(
        [view for key, view in views.items() if key in chosen], credited
    )
    if not dry_run:
        for row in retired:
            await db.delete(row)
        await db.commit()
    return result
