"""The Disc specs queue, shelf by shelf — Batch AI2 (`DECISIONS.md` #406).

A person settles the discs the matcher left by walking along the shelves, so the queue is
grouped by where each copy is kept, in the order the collection lists its places, then by
title. Each offered page says what it is: its edition or "Standard", its label, when it came
out and its format. A shelf's discs whose only other pages are packaging (SteelBooks and the
like) can take their standard release in one tap, once the person has seen the list.

This module only reads and describes. What a choice writes is in :mod:`backfill`.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date

from src.models.collection_item import LOUNGE, LOUNGE_SIDES, SECTIONS, shelf_label
from src.models.specs_backfill import SpecCandidate
from src.services.specs.candidates import (
    LABEL_LINES,
    is_neutral_edition,
    parse_release_title,
    release_date,
)

#: An edition that is the same disc in another box: what a shelf's tap may look past.
PACKAGING = re.compile(
    r"steelbook|digibook|digipack|exclusive|artwork|o-ring|figurine|comic|metalpak|mediabook"
    r"|lenticular|slipcover|gift set",
    re.IGNORECASE,
)

#: How each label line of :data:`LABEL_LINES` is written. "james bond" groups Bond releases
#: for the rules but names no label, so it is not shown.
LABEL_NAMES = {
    "indicator": "Indicator",
    "arrow": "Arrow",
    "masters of cinema": "Masters of Cinema",
    "eureka": "Eureka",
    "bfi": "BFI",
    "criterion": "Criterion",
    "vintage classics": "Vintage Classics",
    "second sight": "Second Sight",
    "101 films": "101 Films",
    "powerhouse": "Powerhouse",
    "88 films": "88 Films",
    "radiance": "Radiance",
    "imprint": "Imprint",
    "warner archive": "Warner Archive",
    "studiocanal": "StudioCanal",
    "signal one": "Signal One",
    "network": "Network",
}

#: The heading for copies with no place recorded.
UNFILED = "Unfiled"

_EDITION_PARTS = re.compile(r"\s*[|/]\s*")
_DIGITS = re.compile(r"\d+")


@dataclass(frozen=True)
class Place:
    """Where a copy is kept: a section and, where it has them, a shelf or side."""

    section: str | None
    shelf: str | None

    @property
    def key(self) -> str:
        """The place as one query value: "Front|1st", "Garage|", "|" for unfiled."""
        return f"{self.section or ''}|{self.shelf or ''}"

    @classmethod
    def from_key(cls, key: str) -> Place:
        section, _, shelf = key.partition("|")
        return cls(section or None, shelf or None)

    @property
    def label(self) -> str:
        """The heading: "Front, 1st shelf", "Lounge, Left hand side", "Garage"."""
        if self.section is None:
            return f"{UNFILED}, {self.shelf} shelf" if self.shelf else UNFILED
        if self.shelf is None:
            return self.section
        return f"{self.section}, {shelf_label(self.section, self.shelf)}"

    @property
    def order(self) -> tuple[int, int, str]:
        """The collection's order of places: its sections in turn, then shelves by number,
        the Lounge's left side before its right, and unfiled copies last."""
        section = SECTIONS.index(self.section) if self.section in SECTIONS else len(SECTIONS)
        if self.shelf is None:
            shelf = -1
        elif self.section == LOUNGE and self.shelf in LOUNGE_SIDES:
            shelf = LOUNGE_SIDES.index(self.shelf)
        else:
            digits = _DIGITS.match(self.shelf)
            shelf = int(digits.group()) if digits else 1_000
        return (section, shelf, self.shelf or "")


@dataclass(frozen=True)
class PageFacts:
    """What a person needs to tell one offered page from another."""

    #: No special edition: the page is the standard release.
    standard: bool
    #: The special edition's own words, without its label's line or its formats.
    edition: str | None
    label: str | None
    released: date | None
    #: A SteelBook or another box for the same disc.
    packaging: bool


def page_facts(page: SpecCandidate) -> PageFacts:
    release = parse_release_title(page.title)
    parts = [
        part
        for edition in release.editions
        for part in _EDITION_PARTS.split(edition.strip())
        if part and not is_neutral_edition(part)
    ]
    brackets = " ".join(release.editions).lower()
    label = next(
        (LABEL_NAMES[line] for line in LABEL_LINES if line in LABEL_NAMES and line in brackets),
        None,
    )
    return PageFacts(
        standard=release.plain,
        edition=" · ".join(parts) or None,
        label=label,
        released=release_date(page.snippet or ""),
        packaging=bool(PACKAGING.search(" ".join(release.editions))),
    )


def standard_pick(pages: list[SpecCandidate], catalogued_on: date | None) -> SpecCandidate | None:
    """The page a shelf's tap may take for this disc, or ``None``.

    Among the pages that match the disc (its film, its format, the UK) and were out by the
    day the copy was catalogued: exactly one that is not packaging, and at least one that
    is. Its only alternatives are SteelBooks and the like, which the person rules out by
    looking at the shelf before the tap.
    """
    matching = [
        page
        for page in pages
        if page.matches
        and not (
            catalogued_on is not None
            and (released := release_date(page.snippet or "")) is not None
            and released > catalogued_on
        )
    ]
    boxes = [page for page in matching if page_facts(page).packaging]
    others = [page for page in matching if not page_facts(page).packaging]
    return others[0] if len(others) == 1 and boxes else None
