"""Which film a programme title is, and whether a showing is a first run or a rerun — AC3 (#335).

Pure functions over a programme row and TMDB's answers; nothing here makes a request or writes.

**Identity.** A source's own TMDB or IMDb id links directly. Otherwise the cleaned title must
equal a TMDB candidate's title or original title, and at least one independent fact must agree:
the source's year or release date, an anniversary label's year, the source's director or
runtime, or a UK cinema release that matches the programme (in cinemas now). Exactly one
candidate may pass; two, or a candidate with no agreeing fact, go to Craig's review list and stay
unlinked. Live events, double bills and programmes of shorts never link to a film. Craig's
famous-classic rule (#339): a title matching one film with 1,000 or more TMDB votes, when no other
film of that title has 100 or more, agrees too, so an unlabelled Elf in November is the 2003 film.

**A film really called that comes first** (AS9, CT60-02). Two decorations may be part of a film's
own name: a studio's possessive ("Disney's The Kid") and "The IMAX Experience". The title as
listed is kept beside the cleaned one (`Title.whole`), is looked up before it, and wins when a film
has that very name; only then is the cleaned title asked.

**Run.** From the film's first UK cinema release (TMDB, GB, theatrical): a first run when it is
within 16 weeks before the showing, or after it (a preview); a rerun when it is 12 months or
more before, or when the cinema labels the showing a reissue, an anniversary or a restoration;
otherwise Unclassified. Each label keeps its reason in words.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date, timedelta
from typing import Literal

from src.services.title_key import ARTICLES, compact, fold, plain_marks

FIRST_RUN = timedelta(weeks=16)
RERUN = timedelta(days=365)
#: How far a UK release may sit from the showing and still say "in cinemas now".
IN_CINEMAS = timedelta(weeks=16)

Category = Literal["newRelease", "olderFilm", "unclassified"]


def normal(value: str) -> str:
    """A title's comparison key: ``title_key.fold``, spaces gone (AG7, CR49-03). "Part Two" and
    "Part 2", "Rocky II" and "Rocky 2", "&" and "and", "Vol." and "Volume" share a key, as they do
    everywhere else a title is compared (`title_key.py`); "Spider-Man" meets "Spiderman" on top."""
    return compact(fold(value))


def same_title(a: str, b: str) -> bool:
    """One title, by the shared fold, ignoring a leading article a listing may drop. An empty key
    is no title."""

    def bare(value: str) -> str:
        words = fold(value).split()
        return compact(" ".join(words[1:] if len(words) > 1 and words[0] in ARTICLES else words))

    key = normal(a)
    return bool(key) and (key == normal(b) or bare(a) == bare(b))


#: Live and staged events, television and programmes of shorts: never one film (#335).
_EVENT = re.compile(
    r"\bnational theatre live\b|^nt live\b|\brbo\b|\broyal ballet\b|\bopera\b|\blive viewing\b"
    r"|\blive in [a-z]|\bworld tour\b|\bthe [a-z]+ tour\b|\bthe musical\b|\bseason \d+\s*[-–]\s*ep"
    r"|\bcinema experience\b|\bshorts\b|\bsecret screen|\bquiz\b|\bconcert\b|\bweekend pass\b"
    r"|\bfestival pass\b|\bmarathon\b"
    # AE4 (#355, point 7): a children's stage show filmed, never a film.
    r"|\bcbeebies\b|\bpanto\b",
    re.I,
)
#: Two films for one ticket.
_DOUBLE = re.compile(r"\s\+\s(?!(?:discussion|q\s*&\s*a|intro|introduction|panel)\b)", re.I)

_PREFIXES = re.compile(
    # #470: a cinema's "Preview:" is Everyman's "Members' Preview:" for everyone. The colon is what
    # makes it a label: "The Preview Murder Mystery" is a film's name.
    r"^\s*(?:\(imax\)\s*|throwback:\s*|toddler club:\s*|(?:members'? )?preview:\s*|kids'? club:\s*"
    r"|parent (?:and|&) baby:\s*|autism friendly:\s*|silver screen:\s*"
    # AE4: the Omniplex's subtitled, accessible screenings name the film after the club.
    r"|access film club:\s*"
    # AG7 (CT52-05): "RCS Curates: No Country for Old Men + discussion" names the film after the
    # society that chose it.
    r"|(?:[\w.&' -]{1,40}?\s)?curates:\s*)+",
    re.I,
)
#: A studio's possessive before the title: "Disney's Hexed" is Hexed (AS9, CT60-02). Studios only,
#: whose name on a film says who made it. **A person's stays** ("Tyler Perry's …", "Bram Stoker's
#: Dracula", "National Lampoon's …", "Andrew Lloyd Webber's …"): it is part of the film's name on
#: TMDB, and what tells it from another film of the rest.
_STUDIO = re.compile(
    r"^(?:(?:walt )?disney(?: ?(?:/|&|and|-) ?pixar| pixar)?|pixar|marvel(?: studios)?"
    r"|dreamworks(?: animation)?)(?:'s|')\s+(?=\S)",
    re.I,
)
#: "Dune: Part Three - The IMAX Experience" (AS9, CT60-02).
_IMAX_EXPERIENCE = re.compile(r"\b(?:the )?imax experience\b", re.I)
_IMAX = re.compile(r"\bimax\b", re.I)
#: "Dune: Part Three - IMAX 2D (12A) - Open Caption" (#470): captions on the screen for everyone.
_CAPTIONS = re.compile(r"\bopen[ -]caption(?:s|ed)?\b", re.I)
#: Decorations a listing adds to a film's own title: a run label, a format, a language, a
#: membership screening or an after-show discussion. Stripped for the search, read for the run.
#: Each starts a word: "Climax" does not end in IMAX (AS9).
_SUFFIXES = re.compile(
    r"(?:\s*[-–:]?\s*(?:(?<!\w)|(?=[(+]))(?:"
    r"\(?(?:\d+(?:st|nd|rd|th) anniversary(?: \d+k restoration)?|\d+k restoration|4k"
    r"|restored|re-?release|reissue)\)?"
    # A certificate may be a word or an unconfirmed one: "(12A)", "(18 TBC)".
    r"|imax(?: 2d| 3d)?(?: \([\w ]{1,10}\))?"
    # AS9 (CT60-02): the format in brackets, or as Cineworld's name for its screen.
    r"|\(imax(?: 2d| 3d)?\)|(?:the )?imax experience"
    r"|\((?:hindi|tamil|telugu|japanese|korean|mandarin|english dubbed|subtitled|dubbed)\)"
    r"|unlimited screening"
    # #470: only when a dash, a colon or brackets set it off. Bare at the end, as in "The Open
    # Caption", it could be the film's own.
    r"|(?:(?<=[-–:])|(?<=[-–:] ))open[ -]caption(?:s|ed)?|\(open[ -]caption(?:s|ed)?\)"
    r"|\+ (?:discussion|q\s*&\s*a|intro|introduction|panel)"
    r")\s*)+$",
    re.I,
)
_ANNIVERSARY = re.compile(r"(\d+)(?:st|nd|rd|th) anniversary", re.I)
_RERUN_LABEL = re.compile(
    r"anniversary|restoration|reissue|re-?release|throwback|\b4k\b|restored", re.I
)
_PREVIEW = re.compile(r"preview|unlimited screening", re.I)


@dataclass(frozen=True)
class Title:
    """A programme title, cleaned for the search, with what its decoration says."""

    query: str
    event: str | None = None
    double_bill: bool = False
    rerun_label: str | None = None
    anniversary_year: int | None = None
    preview: bool = False
    #: AS9: the title with the words that may be the film's own still on it, when there are any.
    whole: str | None = None
    #: AS9: the listing's own words say IMAX.
    imax: bool = False
    #: #470: they say the showing has open captions.
    captions: bool = False
    #: A cinema's strand came before the title ("Toddler Club:"), not a preview or a format.
    strand: bool = False

    @property
    def names(self) -> tuple[str, ...]:
        """What to look the film up as, in order: its title as listed, then as cleaned."""
        return (self.whole, self.query) if self.whole else (self.query,)


def read_title(title: str, shown: date) -> Title:
    # Typographic apostrophes and dashes read as plain ones before any pattern (AG7, CT52-05).
    raw = " ".join(plain_marks(title).split())
    if _EVENT.search(raw):
        return Title(query=raw, event="a live or staged event, not a film")
    if _DOUBLE.search(raw):
        return Title(query=raw, double_bill=True, event="a double bill, not one film")
    # Labels are read only from what the listing adds around the title, never from the
    # film's own name: "The Restoration" is a film, "(4K Restoration)" is a reissue.
    prefix = _PREFIXES.match(raw)
    rest = raw[prefix.end() :] if prefix else raw
    # AE4: "Arthur Christmas (15th Anniversary)." A full stop after the closing bracket hid
    # the decoration from the suffix rule, so the anniversary was searched as part of the name.
    rest = re.sub(r"\)\.\s*$", ")", rest)
    suffix = _SUFFIXES.search(rest)
    studio = _STUDIO.match(rest)
    end = suffix.start() if suffix else len(rest)
    query = rest[studio.end() if studio else 0 : end].strip(" -–:")
    own = _IMAX_EXPERIENCE.search(suffix.group(0)) if suffix else None
    whole = rest[: end + own.end() if own else end].strip(" -–:") if studio or own else None
    before = prefix.group(0) if prefix else ""
    decoration = f"{before} {suffix.group(0) if suffix else ''}"
    label_match = _RERUN_LABEL.search(decoration)
    anniversary = _ANNIVERSARY.search(decoration)
    return Title(
        query=query or raw,
        rerun_label=label_match.group(0).lower() if label_match else None,
        anniversary_year=shown.year - int(anniversary.group(1)) if anniversary else None,
        preview=bool(_PREVIEW.search(decoration)),
        whole=whole if query else None,
        imax=bool(_IMAX.search(decoration)),
        captions=bool(_CAPTIONS.search(decoration)),
        # What is left of the prefix once "(IMAX)" is out of it.
        strand=bool(re.sub(r"\(imax\)", "", before, flags=re.I).strip())
        and not _PREVIEW.search(before),
    )


def formats_said(given: tuple[str, ...], title: Title) -> list[str]:
    """A showing's formats, with IMAX (AS9) and open captions (#470) when only the listing's
    title said so. Once the listing is its film, that title is at most a "Listed as" line for
    the whole cinema, which does not say which time is which."""
    said = list(given)
    if title.imax and not any(_IMAX.search(value) for value in given):
        said.append("IMAX")
    if title.captions and not any(_CAPTIONS.search(value) for value in given):
        said.append("Open captions")
    return said


@dataclass(frozen=True)
class Candidate:
    tmdb_id: int
    title: str
    original_title: str
    release_date: date | None
    #: TMDB's GB theatrical dates (types 2 and 3), earliest first.
    uk_cinema: tuple[date, ...] = ()
    directors: tuple[str, ...] = ()
    runtime: int | None = None
    imdb_id: str | None = None
    poster_path: str | None = None
    #: TMDB's vote count, for the famous-classic rule (#339).
    vote_count: int = 0

    @property
    def first_uk_release(self) -> date | None:
        return min(self.uk_cinema) if self.uk_cinema else None

    def called(self, name: str) -> bool:
        return same_title(name, self.title) or same_title(name, self.original_title)


@dataclass(frozen=True)
class Facts:
    """What the source itself says about the film, beyond its title."""

    year: int | None = None
    release: date | None = None
    director: str | None = None
    runtime: int | None = None
    tmdb_id: int | None = None
    imdb_id: str | None = None


@dataclass(frozen=True)
class Decision:
    #: "conflict" is the source's own flag that its listing contradicts itself (AB6).
    outcome: Literal["linked", "review", "unlinked", "event", "conflict"]
    candidate: Candidate | None = None
    corroboration: tuple[str, ...] = ()
    reason: str = ""
    others: tuple[int, ...] = field(default_factory=tuple)


#: The lookup was made and TMDB has no film of the title: the one answer a listing can be joined
#: to another cinema's film on (`join.py`).
NO_FILM = "no film with this title"
#: A film with no UK cinema date on TMDB still matches the programme if it is this recent.
RECENT = timedelta(days=365)
#: Craig's famous-classic rule (#339): this many TMDB votes is a famous film, and every other film
#: of the title must have fewer than OBSCURE_VOTES, read or not.
FAMOUS_VOTES = 1000
OBSCURE_VOTES = 100


#: Two running times this many minutes apart, or closer, are one film's.
RUNTIME = 5


def people(names: str) -> set[str]:
    """The people a source's one line names, each as a key."""
    return {normal(n) for n in re.split(r",|\s+and\s+|\s*&\s*", names) if n.strip()}


def _agreeing(
    candidate: Candidate,
    title: Title,
    facts: Facts,
    shown: date,
    *,
    sole: bool = False,
    famous: bool = False,
) -> list[str]:
    proof: list[str] = []
    if famous:
        proof.append(f"the only famous film of this title ({candidate.vote_count:,} TMDB votes)")
    years = {d.year for d in (candidate.release_date, candidate.first_uk_release) if d}
    source_year = facts.year or (facts.release.year if facts.release else None)
    if source_year is not None and source_year in years:
        proof.append(f"the cinema's year {source_year}")
    if (
        facts.release
        and candidate.uk_cinema
        and any(abs((d - facts.release).days) <= 7 for d in candidate.uk_cinema)
    ):
        proof.append(f"the cinema's release date {facts.release.isoformat()}")
    if (
        title.anniversary_year
        and candidate.release_date
        and abs(candidate.release_date.year - title.anniversary_year) <= 1
    ):
        proof.append(f"the anniversary's year {title.anniversary_year}")
    if facts.director and people(facts.director) & {normal(d) for d in candidate.directors}:
        proof.append("the director")
    if facts.runtime and candidate.runtime and abs(facts.runtime - candidate.runtime) <= RUNTIME:
        proof.append("the running time")
    first = candidate.first_uk_release
    if first and abs(first - shown) <= IN_CINEMAS and not title.rerun_label:
        proof.append(f"a UK cinema release on {first.isoformat()}, matching the programme")
    released = candidate.release_date
    if (
        sole
        and not first
        and released
        and shown - RECENT <= released <= shown + IN_CINEMAS
        and not title.rerun_label
    ):
        proof.append(
            f"a release on {released.isoformat()} with no UK cinema date, matching the programme"
        )
    return proof


def identify(
    title: Title,
    facts: Facts,
    candidates: list[Candidate],
    shown: date,
    *,
    unread_votes: int = 0,
) -> Decision:
    """One clear, corroborated winner, or the review list, or nothing to link.

    ``unread_votes`` is the most TMDB votes any exact-title film the lookup found but did not
    read has: the famous-classic rule needs every other film of the title to be obscure.
    """
    if title.event:
        return Decision("event", reason=title.event)
    if facts.tmdb_id or facts.imdb_id:
        named = [
            c
            for c in candidates
            if (facts.tmdb_id and c.tmdb_id == facts.tmdb_id)
            or (facts.imdb_id and c.imdb_id == facts.imdb_id)
        ]
        if len(named) == 1:
            if not any(named[0].called(name) for name in title.names):
                return Decision(
                    "review", named[0], reason="the cinema's own id names a film with another title"
                )
            return Decision("linked", named[0], ("the cinema's own id",))
        return Decision("review", reason="the cinema's own id was not found")
    # AS9: the films with the title as listed, if there is one, are the only ones asked.
    exact = next(
        (found for name in title.names if (found := [c for c in candidates if c.called(name)])), []
    )
    if not exact:
        return Decision(
            "unlinked",
            reason=NO_FILM,
            others=tuple(c.tmdb_id for c in candidates),
        )
    famous = [c for c in exact if c.vote_count >= FAMOUS_VOTES]
    classic = (
        famous[0]
        if len(famous) == 1
        and unread_votes < OBSCURE_VOTES
        and all(c.vote_count < OBSCURE_VOTES for c in exact if c is not famous[0])
        else None
    )
    passing = [
        (c, _agreeing(c, title, facts, shown, sole=len(exact) == 1, famous=c is classic))
        for c in exact
    ]
    passing = [(c, proof) for c, proof in passing if proof]
    if len(passing) == 1:
        candidate, proof = passing[0]
        return Decision(
            "linked",
            candidate,
            tuple(proof),
            others=tuple(c.tmdb_id for c in exact if c is not candidate),
        )
    if not passing:
        return Decision(
            "review",
            reason="the title matches, but nothing else agrees",
            others=tuple(c.tmdb_id for c in exact),
        )
    return Decision(
        "review", reason="more than one film matches", others=tuple(c.tmdb_id for c, _ in passing)
    )


_LABEL_WORDS = {
    "anniversary": "an anniversary showing",
    "restoration": "a restoration",
    "restored": "a restoration",
    "4k": "a 4K restoration",
    "reissue": "a reissue",
    "re-release": "a reissue",
    "rerelease": "a reissue",
    "throwback": "a throwback screening",
}


def classify(first_uk_release: date | None, shown: date, title: Title) -> tuple[Category, str]:
    """The run, with its reason in words, for a linked film's showing."""
    if title.rerun_label:
        label = (
            "an anniversary showing"
            if title.anniversary_year
            else _LABEL_WORDS.get(title.rerun_label, "a reissue")
        )
        year = f"UK release {first_uk_release.year} · " if first_uk_release else ""
        return "olderFilm", f"{year}the cinema calls it {label} · rerun"
    if first_uk_release is None:
        return "unclassified", "no UK cinema release on record"
    day = first_uk_release
    when = f"UK release {day.day} {day.strftime('%b')} {day.year}"
    if first_uk_release >= shown - FIRST_RUN:
        return "newRelease", f"{when} · {'preview' if first_uk_release > shown else 'first run'}"
    if first_uk_release <= shown - RERUN:
        return "olderFilm", f"UK release {first_uk_release.year} · rerun"
    return "unclassified", f"{when} · between first run and rerun"
