"""Reading a Letterboxd diary file into entries — Batch S8.

**The shape here is the one that exists, measured rather than assumed.** Both files were
retrieved on 2026-09-15 (`DECISIONS.md` #160) and their header is::

    WatchedDate,Slug,Name,Year,Rating,Rewatch,ViewingId

2,322 rows across the two, every ``ViewingId`` distinct, and **``Rating`` is the only
column ever blank** — Mark rates nothing, which is correct data and not missing data
(#159).

**A note where this diverges from `DECISIONS.md` #161.** That entry says the input shape
is *"deliberately the same as Letterboxd's own `diary.csv`"*. It is not: Letterboxd's own
export has different column names and **no ViewingId column**, and the acceptance
criterion this module is built against names ``ViewingId`` specifically — it is the
idempotency key, so it is not an optional nicety.

**Letterboxd's own export, read since AJ4 (#417).** Measured on 15 Dec on a real one (Craig's
of 21 Jan 2023, which stays out of git, #161): its ``diary.csv`` header is::

    Date,Name,Year,Letterboxd URI,Rating,Rewatch,Tags,Watched Date

``Date`` is the day the entry was logged and ``Watched Date`` the day watched; ``Rewatch`` is
``Yes`` or blank. Every row's ``Letterboxd URI`` is that entry's own short link, distinct per
row, and **the link carries the viewing id**: ``https://boxd.it/<code>``, the code a base-62
number, ten times the viewing id plus 1. All 755 of the export's entries that also appear in
the September file decode to its ViewingId, and so to the feed's guid. A person's export and
their weekly sync therefore share one key, and neither writes a viewing twice. The ZIP also
holds ``deleted/diary.csv`` and ``orphaned/diary.csv``, entries the person removed: never
read.
"""

from __future__ import annotations

import csv
import io
import re
import string
import zipfile
import zlib
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import IO

#: The columns a diary file must carry. ``Slug`` is read but not required by the matcher —
#: it is kept because it is the only stable link back to the Letterboxd page for a row
#: that fails to match, which is what a person needs in order to resolve one by hand.
REQUIRED_COLUMNS = ("WatchedDate", "Name", "Year", "Rating", "Rewatch", "ViewingId")

#: §3.7's scale. A Letterboxd rating is already half-stars out of five, so it transfers
#: without conversion — and ``watch_log.personal_rating`` has a CHECK that enforces it.
_RATING_STEP = Decimal("0.5")


class DiaryParseError(Exception):
    """The file is not a diary this importer can read.

    Raised for structural problems only — a missing column, an unparseable date. A single
    odd *row* is reported rather than raised, because one bad line in 1,173 should not
    cost the other 1,172.
    """


@dataclass(frozen=True)
class DiaryEntry:
    """One viewing, from whichever source read it.

    ``tmdb_id`` is always ``None`` from a CSV — the retrieved diary carries no TMDB id.
    It exists because **the RSS feed does** carry ``tmdb:movieId`` on every entry (#158),
    and S5 builds the same record so both take the same path through the matcher.
    """

    viewing_id: str
    watched_at: date
    title: str
    year: int | None
    rating: Decimal | None
    is_rewatch: bool
    slug: str | None = None
    tmdb_id: int | None = None
    #: Which line of the file this came from, for a report a person has to act on.
    line: int = 0


def _parse_date(raw: str, line: int) -> date:
    try:
        return date.fromisoformat(raw.strip())
    except ValueError as exc:
        raise DiaryParseError(f"line {line}: {raw!r} is not an ISO date") from exc


def _parse_year(raw: str) -> int | None:
    value = raw.strip()
    if not value:
        return None
    try:
        return int(value)
    except ValueError:
        return None


def _parse_rating(raw: str, line: int) -> Decimal | None:
    """A blank rating is a fact, not a gap.

    **0 of Mark's 1,149 entries carry one** (#159), so treating blank as missing data and
    warning about it would produce 1,149 warnings describing normal behaviour.
    """
    value = raw.strip()
    if not value:
        return None
    try:
        rating = Decimal(value)
    except InvalidOperation as exc:
        raise DiaryParseError(f"line {line}: {value!r} is not a rating") from exc
    if not (Decimal("0.5") <= rating <= Decimal("5.0")) or rating % _RATING_STEP != 0:
        raise DiaryParseError(f"line {line}: rating {value} is not a half-star 0.5-5.0")
    return rating


def _parse_rewatch(raw: str) -> bool:
    return raw.strip().lower() in {"yes", "true", "1"}


def parse_diary(handle: IO[str]) -> Iterator[DiaryEntry]:
    """Yield one :class:`DiaryEntry` per row, in file order."""
    reader = csv.DictReader(handle)
    missing = [column for column in REQUIRED_COLUMNS if column not in (reader.fieldnames or [])]
    if missing:
        raise DiaryParseError(
            "not a Letterboxd diary export — missing column(s): " + ", ".join(missing)
        )

    for offset, row in enumerate(reader, start=2):  # 1 is the header
        viewing_id = (row.get("ViewingId") or "").strip()
        if not viewing_id:
            raise DiaryParseError(f"line {offset}: no ViewingId, so the row cannot be idempotent")
        title = (row.get("Name") or "").strip()
        if not title:
            raise DiaryParseError(f"line {offset}: no Name")

        yield DiaryEntry(
            viewing_id=viewing_id,
            watched_at=_parse_date(row.get("WatchedDate") or "", offset),
            title=title,
            year=_parse_year(row.get("Year") or ""),
            rating=_parse_rating(row.get("Rating") or "", offset),
            is_rewatch=_parse_rewatch(row.get("Rewatch") or ""),
            slug=(row.get("Slug") or "").strip() or None,
            line=offset,
        )


def read_diary_csv(path: Path) -> list[DiaryEntry]:
    """Read a whole diary file.

    Returns a list rather than an iterator on purpose: the importer needs the count before
    it starts, both for its report and so a dry-run can say how many rows it *would* have
    written. 2,322 rows is nothing to hold in memory.
    """
    with path.open(encoding="utf-8-sig", newline="") as handle:
        entries = list(parse_diary(handle))
    _no_repeats(entries)
    return entries


def _no_repeats(entries: list[DiaryEntry]) -> None:
    seen: dict[str, int] = {}
    for entry in entries:
        first = seen.get(entry.viewing_id)
        if first is not None:
            raise DiaryParseError(
                f"line {entry.line}: ViewingId {entry.viewing_id} already appeared on line {first}"
            )
        seen[entry.viewing_id] = entry.line


#: The columns AJ4 reads from Letterboxd's own export (#417); ``Date`` and ``Tags`` are not read.
EXPORT_COLUMNS = ("Watched Date", "Name", "Year", "Letterboxd URI", "Rating", "Rewatch")
_SHORT_LINK = re.compile(r"https?://boxd\.it/(?P<code>[0-9A-Za-z]{1,12})/?")
_BASE62 = string.digits + string.ascii_lowercase + string.ascii_uppercase
#: A short link's number is ten times what it links to, plus its kind: 1 is a diary entry.
_DIARY_ENTRY = 1
#: The most of a diary read: 10 MB, and 20,000 lines, a film a night for 55 years.
MAX_DIARY_BYTES = 10 * 1024 * 1024
MAX_LINES = 20_000


def viewing_id_of(link: str, line: int) -> str:
    """The viewing id in a diary entry's short link, ``https://boxd.it/<code>``.

    Measured, not published (see the module's note): refused unless the link is a diary
    entry's, because the id is what stops a viewing being written twice.
    """
    found = _SHORT_LINK.fullmatch(link.strip())
    if found is None:
        raise DiaryParseError(f"line {line}: no Letterboxd link to the diary entry")
    number = 0
    for char in found["code"]:
        number = number * 62 + _BASE62.index(char)
    if number % 10 != _DIARY_ENTRY:
        raise DiaryParseError(f"line {line}: its Letterboxd link is not a diary entry's")
    return str(number // 10)


def parse_export(handle: IO[str]) -> Iterator[DiaryEntry]:
    """Yield one :class:`DiaryEntry` per row of an export's ``diary.csv``, in file order."""
    reader = csv.DictReader(handle)
    missing = [column for column in EXPORT_COLUMNS if column not in (reader.fieldnames or [])]
    if missing:
        raise DiaryParseError(
            "not a Letterboxd diary export — missing column(s): " + ", ".join(missing)
        )

    for offset, row in enumerate(reader, start=2):  # 1 is the header
        title = (row.get("Name") or "").strip()
        if not title:
            raise DiaryParseError(f"line {offset}: no Name")
        yield DiaryEntry(
            viewing_id=viewing_id_of(row.get("Letterboxd URI") or "", offset),
            watched_at=_parse_date(row.get("Watched Date") or "", offset),
            title=title,
            year=_parse_year(row.get("Year") or ""),
            rating=_parse_rating(row.get("Rating") or "", offset),
            is_rewatch=_parse_rewatch(row.get("Rewatch") or ""),
            line=offset,
        )


def _diary_in_zip(data: bytes) -> bytes:
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            found = [info for info in archive.infolist() if info.filename == "diary.csv"]
            if not found:
                raise DiaryParseError("the ZIP holds no diary.csv")
            if found[0].file_size > MAX_DIARY_BYTES:
                raise DiaryParseError("the diary is larger than 10 MB")
            with archive.open(found[0]) as member:
                return member.read(MAX_DIARY_BYTES + 1)
    except (zipfile.BadZipFile, RuntimeError, NotImplementedError, EOFError, zlib.error) as exc:
        # An encrypted member raises RuntimeError, an unknown compression NotImplementedError.
        raise DiaryParseError("the ZIP could not be opened") from exc


def read_diary(data: bytes) -> list[DiaryEntry]:
    """A diary from what a person uploads — AJ4: Letterboxd's export ZIP, its ``diary.csv``, or
    a file in S8's shape (with ``ViewingId``). Only the export's top-level ``diary.csv`` is
    read. Raises :class:`DiaryParseError` on anything else, naming no title."""
    if data[:4] == b"PK\x03\x04":
        data = _diary_in_zip(data)
    if len(data) > MAX_DIARY_BYTES:
        raise DiaryParseError("the diary is larger than 10 MB")
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise DiaryParseError("not a Letterboxd diary: it is not text") from exc
    header = next(csv.reader(io.StringIO(text, newline="")), [])
    parse = parse_diary if "ViewingId" in header else parse_export
    entries: list[DiaryEntry] = []
    for entry in parse(io.StringIO(text, newline="")):
        entries.append(entry)
        if len(entries) > MAX_LINES:
            raise DiaryParseError(f"the diary has more than {MAX_LINES:,} lines")
    _no_repeats(entries)
    return entries
