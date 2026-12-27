"""Which Blu-ray.com page is this disc? — Batch T7, `DECISIONS.md` #202.

The search engine proposes pages; this module decides whether one of them is **the** page.
A wrong edition is wrong data that looks right, so the bar is deliberately high:

1. **In bounds.** Only an exact release URL counts: #110's predicate,
   :func:`~src.services.specs.bluray_com.is_release_url`, applied to every candidate.
2. **Same film.** The page's film name, reduced as titles are for identification, equals
   the disc's.
3. **Same format.** "4K Blu-ray" for a 4K disc, plain "Blu-ray" for a Blu-ray; 3D and 4K/3D
   pages never stand in for either.
4. **UK edition.** Blu-ray.com ends a non-US release's title with its country, as in
   "Fight Club Blu-ray (MetalPak) (United Kingdom)". No country means the US.
5. **One of them.** A single page passing 1–4 is accepted. When several UK editions pass,
   the one plain release is accepted if there is exactly one, because no disc here records a
   special edition and a steelbook usually holds the same disc. Since Batch AI1 (#406) the
   rules in :func:`settle_by_rule` settle more: a page released after the copy entered the
   catalogue drops out first; then editions released within a month of each other are one
   disc in different boxes, and one label's pressings are one release. With no page under
   the film's own name, the one UK page under a longer form of it is taken
   (:func:`under_another_name`). Anything else waits for Craig.

**Never accepted automatically:** a film with no year, because the year is how a fetched
page is checked (a remake shares its title). The year itself is checked after the fetch,
against the page's own year link, so every pick here is ``how = auto`` and a wrong film
bounces there. A disc in a box set takes its film's page since AI1, at the owner's word, for
its specs only: its edition is the set's, so it is never filled from the page.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date, datetime
from typing import Literal

from src.services.identify.titles import compare
from src.services.specs.bluray_com import canonical_release_url, is_release_url
from src.services.specs.search import SearchHit
from src.services.title_key import Strictness, normalise_query, same_title, title_key

#: How a Blu-ray.com title names the product, longest first so "4K/3D Blu-ray" is never
#: read as "3D Blu-ray" or "Blu-ray".
FORMAT_LABELS = ("4K/3D Blu-ray", "4K Blu-ray", "3D Blu-ray", "Blu-ray", "DVD")

#: The label that matches each disc format. A 4K box with a Blu-ray inside is a 4K page.
LABEL_FOR_FORMAT = {"4k_uhd": "4K Blu-ray", "blu_ray": "Blu-ray"}

UK = "United Kingdom"

#: Countries Blu-ray.com appends to a release title. Anything else in the last bracket is
#: an edition, not a country.
COUNTRIES = frozenset(
    {
        "United Kingdom",
        "Germany",
        "France",
        "Italy",
        "Spain",
        "Netherlands",
        "Belgium",
        "Sweden",
        "Norway",
        "Denmark",
        "Finland",
        "Poland",
        "Czech Republic",
        "Austria",
        "Switzerland",
        "Ireland",
        "Portugal",
        "Hungary",
        "Greece",
        "Russia",
        "Turkey",
        "Canada",
        "Mexico",
        "Brazil",
        "Argentina",
        "Australia",
        "New Zealand",
        "Japan",
        "South Korea",
        "Korea",
        "China",
        "Hong Kong",
        "Taiwan",
        "Thailand",
        "India",
        "Singapore",
    }
)

#: Words that describe what is in the box rather than which edition it is:
#: "(4K Ultra HD + Blu-ray + Digital)". A bracket of only these is not an edition.
_FORMAT_WORDS = frozenset(
    {
        "4k",
        "ultra",
        "hd",
        "uhd",
        "blu",
        "ray",
        "dvd",
        "digital",
        "copy",
        "uv",
        "ultraviolet",
        "3d",
        "2d",
        "and",
        "code",
    }
)

#: Brackets that name a publisher's line, or say "standard", rather than a special edition:
#: "Up Blu-ray (PIXAR) (United Kingdom)", "(Indicator Series)", "(Standard Edition)". A
#: bracket made only of these, and of format words, leaves a release plain.
NEUTRAL_EDITIONS = frozenset(
    {
        "standard edition",
        "pixar",
        "disney",
        "disney pixar",
        "indicator series",
        "arrow academy",
        "arrow video",
        "masters of cinema",
        "the masters of cinema series",
        "criterion collection",
        "the criterion collection",
        "eureka classics",
        "vintage classics",
        "cult classics",
        "studiocanal collection",
        "bfi",
        "second sight",
        "powerhouse films",
        "101 films",
        "network",
        "sci-fi destination series",
        "dual format",
    }
)

_TRAILING_BRACKET = re.compile(r"\s*\(([^()]*)\)\s*$")

#: The spreadsheet import's last day (17–20 Sep 2026). An imported copy was bought before it,
#: so a page released after it is not that copy — Batch AI1 (#406).
IMPORT_CUTOFF = date(2026, 9, 20)

#: Editions released within this many days of each other are one disc in different boxes.
SAME_WAVE_DAYS = 31

#: One label's pressings of a film within this span are one release, reissued.
LABEL_LINE_DAYS = 3 * 366

#: Publishers whose line names a release, matched in a page's edition brackets: "Heat
#: Blu-ray (Indicator Series) (United Kingdom)" and its limited edition are one pressing.
LABEL_LINES = (
    "indicator",
    "arrow",
    "masters of cinema",
    "eureka",
    "bfi",
    "criterion",
    "vintage classics",
    "second sight",
    "101 films",
    "powerhouse",
    "88 films",
    "radiance",
    "imprint",
    "warner archive",
    "studiocanal",
    "james bond",
    "signal one",
    "network",
)

#: Blu-ray.com's own description of a release: "... Release Date May 2, 2011 ...".
_RELEASE_DATE = re.compile(r"Release Date ([A-Z][a-z]+ \d{1,2}, \d{4})")

#: A page name that holds more than one film: a set's page, never one film's.
_SEVERAL_FILMS = re.compile(
    r"\bcollection\b|trilogy|quadrilogy|anthology|boxset|box set|movie|double feature"
    r"|\d+-film|\d+ film",
    re.IGNORECASE,
)

NO_UK_PAGE = "No UK page matched this film's name and format. Pick one, paste a link, or skip."
_SITE_SUFFIX = re.compile(r"\s*[-|–]\s*blu-ray\.com\s*$", re.IGNORECASE)
_WORD = re.compile(r"[a-z0-9]+")

#: Words in a disc's grouping that mean it came in a set: "The James Bond Collection Box
#: Set", "Universal Noir #2", "Hitchcock Classics Coll Vol 3".
_BOX_SET = re.compile(r"box\s*set|\bcollection\b|\bcoll\b|\bvol\b|#\s*\d", re.IGNORECASE)

Decision = Literal["accepted", "needs_you", "no_match"]


@dataclass(frozen=True)
class ReleaseTitle:
    """A Blu-ray.com page title, taken apart."""

    name: str
    format_label: str | None
    #: ``None`` when the title was cut short and the country cannot be known.
    country: str | None
    #: The edition brackets, such as "SteelBook" or "HMV Exclusive DigiPack". Empty for a
    #: plain release.
    editions: tuple[str, ...]

    @property
    def plain(self) -> bool:
        """No special edition: no brackets beyond a publisher's line or "standard"."""
        return all(is_neutral_edition(edition) for edition in self.editions)


def _is_format_description(text: str) -> bool:
    words = _WORD.findall(text.lower())
    return bool(words) and all(word in _FORMAT_WORDS for word in words)


def is_neutral_edition(bracket: str) -> bool:
    """A bracket that names no special edition: a publisher's line, "standard", formats."""
    parts = [part.strip().lower() for part in re.split(r"[|/]", bracket) if part.strip()]
    return bool(parts) and all(
        part in NEUTRAL_EDITIONS or _is_format_description(part) for part in parts
    )


def parse_release_title(raw: str) -> ReleaseTitle:
    """ "Fight Club 4K Blu-ray (SteelBook) (United Kingdom)" → name, format, country, editions."""
    title = _SITE_SUFFIX.sub("", raw.strip())
    truncated = title.endswith(("...", "…"))
    title = title.rstrip(".… ")

    brackets: list[str] = []
    while True:
        match = _TRAILING_BRACKET.search(title)
        if not match:
            break
        brackets.insert(0, match.group(1).strip())
        title = title[: match.start()].rstrip()

    country: str | None = None
    if brackets and brackets[-1] in COUNTRIES:
        country = brackets.pop()
    elif not truncated:
        # Blu-ray.com's home market carries no country at all.
        country = "United States"

    format_label: str | None = None
    name = title
    lowered = title.lower()
    for label in FORMAT_LABELS:
        if lowered.endswith(" " + label.lower()) or lowered == label.lower():
            format_label = label
            name = title[: len(title) - len(label)].strip()
            break

    editions = tuple(bracket for bracket in brackets if not _is_format_description(bracket))
    return ReleaseTitle(name=name, format_label=format_label, country=country, editions=editions)


def same_film(page_name: str, film_title: str) -> bool:
    """Whether a release page names this film: one catalogue title by the title-key module.

    TMDB's "Angels & Demons" is Blu-ray.com's "Angels and Demons", "Bride of Frankenstein" is
    "The Bride of Frankenstein", "Kill Bill: Volume 1" is "Vol. 1" and "Mission: Impossible
    2" is "II" (Batch X9, CT46-05). Since Batch X10 (#280) the key is the shared
    ``Strictness.TITLE``, so the "&" patch this check carried is gone. T9's ``compare`` adds
    its exact match on top, which reads a first "Part 1" as the film itself. Only an exact
    match counts: a typo-close title is another film here ("Alien", "Aliens"). The year check
    after the fetch is what stops "The Thing" standing in for "Thing".
    """
    if not same_title(page_name, film_title, Strictness.TITLE):
        ours, _ = normalise_query(film_title)
        theirs, _ = normalise_query(page_name)
        return bool(title_key(page_name, Strictness.TITLE)) and compare(ours, theirs).how == "exact"
    return True


def release_date(snippet: str) -> date | None:
    """The release date in Blu-ray.com's own description of a page, if it gives one."""
    match = _RELEASE_DATE.search(snippet or "")
    if match is None:
        return None
    try:
        return datetime.strptime(match.group(1), "%B %d, %Y").date()
    except ValueError:
        return None


def names_a_box_set(grouping: str | None) -> bool:
    """Whether a copy's grouping says it came in a set."""
    return bool(grouping and _BOX_SET.search(grouping))


@dataclass(frozen=True)
class Disc:
    """What the matcher knows about one disc."""

    title: str
    year: int | None
    format_code: str
    grouping: str | None = None
    #: The day the copy entered the catalogue (AI1): a page released later is not the copy.
    catalogued_on: date | None = None
    #: Other names that count as the film's own: its UK title, where TMDB's differs (AI1).
    aliases: tuple[str, ...] = ()

    @property
    def in_box_set(self) -> bool:
        return names_a_box_set(self.grouping)


@dataclass(frozen=True)
class Candidate:
    """One proposed page, judged."""

    url: str
    title: str
    snippet: str
    rank: int
    release: ReleaseTitle
    #: Same film, same format and a UK edition. Every candidate is in bounds already.
    matches: bool

    @property
    def plain(self) -> bool:
        return self.release.plain

    @property
    def released(self) -> date | None:
        return release_date(self.snippet)


def judge(hits: list[SearchHit], disc: Disc) -> list[Candidate]:
    """Every hit that is a release page, with whether it matches the disc.

    A hit that fails #110's predicate is dropped here, before it can become anything: a
    search route, a forum thread or another site is never a candidate.
    """
    wanted_label = LABEL_FOR_FORMAT.get(disc.format_code)
    candidates: list[Candidate] = []
    seen: set[str] = set()
    for rank, hit in enumerate(hits):
        if not is_release_url(hit.url):
            continue
        url = canonical_release_url(hit.url)
        if url in seen:
            continue
        seen.add(url)
        release = parse_release_title(hit.title)
        matches = (
            release.format_label == wanted_label
            and release.country == UK
            and any(same_film(release.name, name) for name in (disc.title, *disc.aliases))
        )
        candidates.append(
            Candidate(
                url=url,
                title=hit.title,
                snippet=hit.description,
                rank=rank,
                release=release,
                matches=matches,
            )
        )
    return candidates


@dataclass(frozen=True)
class Verdict:
    decision: Decision
    url: str | None
    #: Why, in words Craig will read on the confirm screen.
    note: str


def _span_days(pages: list[Candidate]) -> int | None:
    """Days between the first and last release, when every page gives its date."""
    dates = [page.released for page in pages]
    if not dates or any(day is None for day in dates):
        return None
    known = [day for day in dates if day is not None]
    return (max(known) - min(known)).days


def _label_lines(page: Candidate) -> set[str]:
    brackets = " ".join(page.release.editions).lower()
    return {line for line in LABEL_LINES if line in brackets}


def settle_by_rule(matching: list[Candidate], disc: Disc) -> tuple[Candidate, str] | None:
    """Which of the pages matching the disc is the copy, by rule — Batch AI1 (#406).

    ``matching`` are the pages of the film on the disc's format in the UK, in search order.
    A page released after the copy entered the catalogue drops out first. Then, in turn:
    the one page left (R1), the one plain release (R2), editions released within a month
    of each other, taking the plain one (R3), and one label's pressings within three years,
    taking the standard one (R4). ``None`` leaves the choice to a person.
    """
    left = [
        page
        for page in matching
        if disc.catalogued_on is None
        or page.released is None
        or page.released <= disc.catalogued_on
    ]
    if not left:
        return None
    plain = [page for page in left if page.plain]
    if len(left) == 1:
        return left[0], "One UK page matched the film and format."
    if len(plain) == 1:
        return plain[0], "One UK page matched the film and format."
    span = _span_days(left)
    if span is not None and span <= SAME_WAVE_DAYS:
        return (plain or left)[0], (
            "Its UK editions came out within a month of each other: one disc in different "
            "boxes, so the standard one."
        )
    lines = [_label_lines(page) for page in left]
    if all(lines) and set.intersection(*lines) and (span is None or span <= LABEL_LINE_DAYS):
        standard = [page for page in left if "standard" in page.title.lower()]
        return (standard or plain or left)[0], (
            "Its UK editions are one label's pressings, so the standard one."
        )
    return None


def _another_name_for(release: ReleaseTitle, film: str) -> bool:
    """Whether a page names the film under a longer title: "Rogue One: A Star Wars Story"
    for "Rogue One", "Bram Stoker's Dracula" for "Dracula", or the film's own title in a
    bracket. A page naming two films, or a set, never counts."""
    if "/" in release.name or _SEVERAL_FILMS.search(release.name):
        return False
    if any(" / " in edition for edition in release.editions):
        return False
    if any(same_film(edition, film) for edition in release.editions):
        return True
    name = release.name.lower()
    title = film.lower()
    if name.startswith(title) and name[len(title) :].lstrip().startswith(":"):
        return True
    return name.endswith((f": {title}", f"- {title}", f"'s {title}"))


def pages_under_another_name(candidates: list[Candidate], disc: Disc) -> list[Candidate]:
    """UK pages on the disc's format that name the film under a longer title (AI1)."""
    wanted_label = LABEL_FOR_FORMAT.get(disc.format_code)
    return [
        page
        for page in candidates
        if page.release.format_label == wanted_label
        and page.release.country == UK
        and _another_name_for(page.release, disc.title)
    ]


def under_another_name(named: list[Candidate]) -> tuple[Candidate, str] | None:
    """With no page under the film's own name, the one UK page under a longer form of it
    (N1, AI1). The year check after the fetch catches a sequel that shares the start:
    "Elizabeth: The Golden Age" for Elizabeth (1998) bounces there."""
    if not named:
        return None
    plain = [page for page in named if page.plain]
    note = "One UK page names this film under a longer title."
    if len(named) == 1:
        return named[0], note
    if len(plain) == 1:
        return plain[0], note
    span = _span_days(named)
    if span is not None and span <= SAME_WAVE_DAYS:
        return (plain or named)[0], note
    return None


def only_in_other_format(candidates: list[Candidate], disc: Disc) -> str | None:
    """The other format's label, when the film's only pages under its own name are UK ones in
    that format: the copy's format may be wrong (AI1). ``None`` otherwise, and when any
    country has a page in the copy's format, which leaves it a disc with no UK page."""
    wanted_label = LABEL_FOR_FORMAT.get(disc.format_code)
    names = (disc.title, *disc.aliases)
    if any(
        page.release.format_label == wanted_label
        and any(same_film(page.release.name, name) for name in names)
        for page in candidates
    ):
        return None
    labels: set[str] = {
        page.release.format_label
        for page in candidates
        if page.release.format_label is not None
        and page.release.country == UK
        and page.release.format_label in LABEL_FOR_FORMAT.values()
        and any(same_film(page.release.name, name) for name in names)
    }
    if not labels or wanted_label in labels:
        return None
    return sorted(labels)[0]


#: How the two reasons AI1 adds begin, for :func:`sharper_reason`.
_FORMAT_CHECK = "Blu-ray.com has this film's UK release only as "
_LONGER_TITLE = "name this film under a longer title"


def sharper_reason(note: str) -> bool:
    """Whether a note is one of the reasons AI1 added for a disc that still waits (#406)."""
    return note.startswith(_FORMAT_CHECK) or _LONGER_TITLE in note


def check_the_format(label: str) -> str:
    """The note for a disc whose film has UK pages only in the other format (AI1)."""
    return (
        f"{_FORMAT_CHECK}{label}, so this copy's format may be wrong. Check it, then pick a "
        "page or skip."
    )


def decide(candidates: list[Candidate], disc: Disc) -> Verdict:
    """Accept one page, or say why a person has to choose."""
    if not candidates:
        return Verdict("no_match", None, "The search found no Blu-ray.com release page.")

    matching = [candidate for candidate in candidates if candidate.matches]
    if matching:
        settled = settle_by_rule(matching, disc)
        if settled is None:
            return Verdict(
                "needs_you",
                None,
                f"{len(matching)} UK editions match. Pick the one on the shelf.",
            )
    else:
        named = pages_under_another_name(candidates, disc)
        settled = under_another_name(named)
        if settled is None:
            if named:
                return Verdict(
                    "needs_you",
                    None,
                    f"{len(named)} UK pages {_LONGER_TITLE}. Pick the one on the shelf.",
                )
            other = only_in_other_format(candidates, disc)
            if other is not None:
                return Verdict("needs_you", None, check_the_format(other))
            return Verdict("needs_you", None, NO_UK_PAGE)

    if disc.year is None:
        return Verdict(
            "needs_you",
            None,
            "This film has no year, so the page cannot be checked. Confirm it's the right one.",
        )
    chosen, note = settled
    return Verdict("accepted", chosen.url, note)


def older_than_the_other_film(
    candidates: list[Candidate], disc: Disc, page_year: int
) -> tuple[Candidate, str] | None:
    """After a page failed its year check for being a later film's (a remake's), the one
    matching page released before that film existed (R5, AI1). A page of the later film
    cannot be released before it, so the rejected page is never chosen again."""
    if disc.year is None or page_year <= disc.year:
        return None
    older = [
        page
        for page in candidates
        if page.matches
        and page.released is not None
        and page.released.year < page_year
        and (disc.catalogued_on is None or page.released <= disc.catalogued_on)
    ]
    if len(older) != 1:
        return None
    return older[0], f"The one UK page released before the {page_year} film of this name."


def search_query(film_title: str, format_code: str) -> str:
    """What Brave is asked. The site filter and the country keep it to UK release pages."""
    label = LABEL_FOR_FORMAT.get(format_code, "Blu-ray")
    return f"site:blu-ray.com {film_title} {label} {UK}"


_HARDER_QUERY = re.compile(
    r'^site:blu-ray\.com "[^"]+"( \d{4})? (4K Blu-ray|Blu-ray) United Kingdom$'
)


def harder_query(film_title: str, year: int | None, format_code: str) -> str:
    """The second search for a disc the first found no UK page for (AI1, #406): the title
    in quotes, then the year, so the film's own pages come first."""
    label = LABEL_FOR_FORMAT.get(format_code, "Blu-ray")
    name = film_title.replace('"', "").strip()
    return f'site:blu-ray.com "{name}"{f" {year}" if year else ""} {label} {UK}'


def searched_harder(query: str | None) -> bool:
    """Whether a disc's last search was :func:`harder_query`'s, so it is not searched again."""
    return bool(query) and _HARDER_QUERY.match(query or "") is not None
