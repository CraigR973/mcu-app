"""The Disc specs queue settled by rule, at the owner's word — `DECISIONS.md` #437.

AI1's rules (#406) run on every disc the matcher looks at. These four run once more over the
discs that still wait for Craig, through ``scripts/settle_spec_queue``. Each was dry-run over
the 199 live questions on 22 Dec before the owner said yes, and each is written so a wrong
guess costs a fetch, never wrong data: a page picked here is the matcher's own pick (``how =
auto``), so the fetch checks the page's year against the film's, and sends a wrong film back.
No edition is filled from it (#220), because none of these pages is certainly the copy.

- **S1, the exact title.** A page whose name differs from the film's only by a leading article
  is another film's: "The Batman" is not Batman (1989), "Evil Dead" is not The Evil Dead. Those
  drop out and AI1's rules run again. *Guard:* the pick must be the first UK release under the
  exact title, so a remake's wave of editions in between is not taken for the film: Fury
  (1936) keeps waiting, because four 2015 pages of the 2014 film come before its plain one.
- **S2, one release listed twice.** Every page left has the same title, with at most one
  release date between them: one page, listed twice. The dated one is taken. Two pages of one
  title released months apart are two films (Titanic, 2012), and keep waiting.
- **S3, alternative titles counted as plain.** A bracket that names no edition, by U2's own
  test (:func:`~src.services.specs.editions.edition_from_title`), is another title, a series
  or a brand: "(James Bond)", "(Evil Dead 3)", "(Ils)", "(Triple Play)". Such a page counts as
  a plain release, so the one plain release is taken, as AI1's R2 takes it. "Mastered in 4K"
  names a remaster, so it counts as an edition.
- **S5, an import.** A copy typed as an import ("French Import") is not any UK page, so it is
  skipped rather than given a UK disc's audio and subtitles.

**Rules tried and dropped** (#437): setting aside shop and packaging variants picked other
cuts (Extended, Director's Cut, The Final Cut), and taking the next page after a wrong-year
page picked other films. Neither is here.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Literal

from src.services.specs.candidates import Candidate, Disc, settle_by_rule
from src.services.specs.editions import edition_from_title

RuleName = Literal["exact title", "listed twice", "alternative title", "import"]

_ARTICLE = re.compile(r"^(?:the|a|an)\s+")
_NOT_WORDS = re.compile(r"[^a-z0-9 ]")
_SPACES = re.compile(r"\s+")


@dataclass(frozen=True)
class Settlement:
    """What a rule decides for one disc: a page to fetch, or no page at all (a skip)."""

    rule: RuleName
    #: The page the nightly batch fetches; ``None`` for a skip.
    url: str | None
    #: Why, in the words the Disc specs page shows on the disc.
    why: str


def _key(name: str) -> str:
    """A title as S1 compares it: lower case, punctuation gone, the article kept."""
    return _NOT_WORDS.sub("", _SPACES.sub(" ", name.lower())).strip()


def _unarticled(name: str) -> str:
    return _ARTICLE.sub("", _key(name))


def plain_or_another_title(page: Candidate) -> bool:
    """S3's plain: AI1's plain release, or a page whose brackets name no edition."""
    if "mastered in 4k" in page.title.lower():
        return False
    return page.plain or edition_from_title(page.title) is None


def _one_listing(pages: list[Candidate]) -> Candidate | None:
    """The dated page, when every page is one title with at most one release date (S2)."""
    if not pages or len({page.title for page in pages}) != 1:
        return None
    if len({page.released for page in pages if page.released is not None}) > 1:
        return None
    dated = [page for page in pages if page.released is not None]
    return (dated or pages)[0]


def is_import(typed_edition: str | None) -> bool:
    return typed_edition is not None and "import" in typed_edition.lower()


#: The one reason S1–S3 answer: several UK editions of the film's own name. A disc whose page
#: failed its year check is never one of them, so a rejected page is never chosen again.
SEVERAL_EDITIONS = "UK editions match"


def settle(
    judged: list[Candidate], disc: Disc, *, note: str | None, typed_edition: str | None = None
) -> Settlement | None:
    """Which page a waiting disc is, by S1, S2, S3 or S5; ``None`` leaves it with Craig.

    ``judged`` is the disc's stored search results as :func:`~.candidates.judge` reads them
    now, ``note`` why it waits, and ``typed_edition`` the edition typed on the copy, if any.
    S5 answers any disc; S1–S3 only one waiting among several UK editions.
    """
    if is_import(typed_edition):
        return Settlement(
            "import",
            None,
            f'Skipped by rule: this copy is typed "{typed_edition}", and no UK page can be it.',
        )
    if disc.year is None or SEVERAL_EDITIONS not in (note or ""):
        return None
    left = [
        page
        for page in judged
        if page.matches
        and (
            disc.catalogued_on is None
            or page.released is None
            or page.released <= disc.catalogued_on
        )
    ]
    if not left:
        return None

    exact = [page for page in left if _key(page.release.name) == _key(disc.title)]
    articled = all(_unarticled(page.release.name) == _unarticled(disc.title) for page in left)
    if exact and len(exact) < len(left) and articled:
        found = settle_by_rule(exact, disc)
        if found is not None:
            first = min((page.released for page in exact if page.released), default=None)
            chosen = found[0]
            if chosen.released is not None and first is not None and chosen.released != first:
                return None
            return Settlement(
                "exact title",
                chosen.url,
                "Matched by rule: the one page under this film's exact title; the others "
                "are another film's.",
            )

    twice = _one_listing(left)
    if twice is not None:
        return Settlement(
            "listed twice",
            twice.url,
            "Matched by rule: Blu-ray.com lists this one UK release twice.",
        )

    plain = [page for page in left if plain_or_another_title(page)]
    pick = plain[0] if len(plain) == 1 else _one_listing(plain)
    if pick is not None:
        return Settlement(
            "alternative title",
            pick.url,
            "Matched by rule: the one plain UK release; its brackets give another title, "
            "not an edition.",
        )
    return None
