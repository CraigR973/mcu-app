"""Parsers for the recorded public specimens; source dates are not original years."""

import json
import re
from datetime import date, datetime, timedelta
from typing import Any
from urllib.parse import parse_qs, urljoin, urlsplit

from bs4 import BeautifulSoup, Tag

from src.services.cinemas.domain import (
    Showing,
    Snapshot,
    SourceError,
    booking_url,
    early_hours,
    local_start,
)
from src.services.cinemas.venues import Venue

ODEON_CODES = {
    "odeon-kilmarnock": "019",
    "odeon-glasgow-quay": "530",
    "odeon-braehead": "615",
    "odeon-east-kilbride": "923",
}
#: AE4 (#355): the Omniplex books on its own site, the showing's id in the path, not a query.
OMNIPLEX_BRANCHES = {"omniplex-glasgow-renfrew-street": "glasgow-renfrew-street"}
_OPERATOR_HOSTS = {
    "cinematimes": {"www.odeon.co.uk", "www.omniplexcinemas.co.uk"},
    "vue": {"www.myvue.com"},
    "everyman": {"purchase.everymancinema.com", "www.everymancinema.com"},
    "cineworld": {"web.cineworld.co.uk", "www.cineworld.co.uk"},
    "gft": {"www.glasgowfilm.org"},
    "science": {"www.tickettailor.com", "buytickets.at"},
}


def _booking(value: str | None, source: str) -> str | None:
    valid = booking_url(value)
    return valid if valid and urlsplit(valid).hostname in _OPERATOR_HOSTS[source] else None


def _jsonld(soup: BeautifulSoup) -> list[dict[str, Any]]:
    blocks: list[dict[str, Any]] = []
    for script in soup.select('script[type="application/ld+json"]'):
        value = json.loads(script.get_text())
        nodes = value if isinstance(value, list) else [value]
        for node in nodes:
            if isinstance(node, dict):
                blocks.append(node)
                blocks.extend(n for n in node.get("@graph", []) if isinstance(n, dict))
    return blocks


def cinematimes_key(url: str, venue: Venue) -> str:
    """A showing's own key, read from its booking link, which must book this very venue.

    ODEON keys a showing by a ``showtimeId`` query naming the branch's code; the Omniplex
    (AE4) by the number after its branch in the path. Any other host is refused.
    """
    parts = urlsplit(url)
    if venue.slug in ODEON_CODES:
        if parts.hostname != "www.odeon.co.uk":
            raise SourceError("Unexpected ODEON booking destination")
        keys = parse_qs(parts.query).get("showtimeId", [])
        if len(keys) != 1 or not re.fullmatch(ODEON_CODES[venue.slug] + r"-\d+", keys[0]):
            raise SourceError("ODEON showing belongs to another venue")
        return keys[0]
    branch = OMNIPLEX_BRANCHES.get(venue.slug)
    if branch is not None:
        if parts.hostname != "www.omniplexcinemas.co.uk":
            raise SourceError("Unexpected Omniplex booking destination")
        found = re.fullmatch(rf"/booking/seats/{re.escape(branch)}/(\d+)", parts.path)
        if found is None or parts.query:
            raise SourceError("Omniplex showing belongs to another venue")
        return f"omniplex-{branch}-{found.group(1)}"
    raise SourceError("No booking rule for this CinemaTimes venue")


def _cinematimes_theater(structured: list[dict[str, Any]], venue: Venue) -> None:
    """The page describes exactly one theatre, and it is this venue.

    One ``MovieTheater`` node with the approved name, as the AB6 specimens had. Since 12 Nov
    CinemaTimes splits the same theatre across two blocks (its details, then its amenities);
    JSON-LD makes nodes sharing an ``@id`` one entity. So more than one node is accepted only
    when every node names the venue, carries the same ``@id``, and that ``@id`` (and any
    ``url``) is this venue's own programme page. A second theatre, or a node for any other
    page, is refused. Every showing's booking link must still name the branch
    (``cinematimes_key``).
    """
    theaters = [x for x in structured if x.get("@type") == "MovieTheater"]
    if not theaters or any(t.get("name") != venue.name for t in theaters):
        raise SourceError("CinemaTimes venue identity differs from the approved branch")
    if len(theaters) == 1:
        return
    own_page = venue.programme_url
    if any(
        t.get("@id") != own_page + "#theater" or t.get("url", own_page) != own_page
        for t in theaters
    ):
        raise SourceError("CinemaTimes venue identity differs from the approved branch")


#: A showing on a CinemaTimes page: a link holding its start time and its booking page. Every
#: page shape so far (1 Nov, 12 Nov, 2 Dec) kept it, while the styling around it changed (#409).
_SHOWING_LINK = "a[data-time][href]"
#: A calendar date held in a data attribute: how each shape marks a day's block of showings.
_DATE_VALUE = re.compile(r"\d{4}-\d{2}-\d{2}")
#: A CinemaTimes film page, Glasgow's or the UK-wide one: what names a showing's film.
_FILM_PAGE = re.compile(r"/uk/[^/]+/movies/[^/]+/")
#: Only Glasgow's film page becomes the film's key; any other film is keyed by its showing.
_GLASGOW_FILM_PAGE = re.compile(r"/uk/glasgow/movies/[^/]+/")
#: A CinemaTimes cinema page: a link to another cinema never names a film.
_CINEMA_PAGE = re.compile(r"/uk/[^/]+/cinemas/[^/]+/")


def _dated(element: Tag) -> tuple[str, date] | None:
    """The data attribute of ``element`` that holds a calendar date, with the date."""
    found = [
        (name, value)
        for name, value in element.attrs.items()
        if name.startswith("data-") and isinstance(value, str) and _DATE_VALUE.fullmatch(value)
    ]
    if not found:
        return None
    if len(found) > 1:
        raise SourceError("CinemaTimes day blocks are ambiguous")
    name, value = found[0]
    try:
        return name, date.fromisoformat(value)
    except ValueError as exc:
        raise SourceError("CinemaTimes day block holds no real date") from exc


def _cinematimes_days(soup: BeautifulSoup) -> list[tuple[Tag, date]]:
    """Each day's block of showings, in page order, found by what it holds, not its styling.

    On 2 Dec CinemaTimes renamed its day blocks (``date-section`` with ``data-section-date``
    became ``sp-fx-list`` with ``data-sp-day``), and every ODEON and the Omniplex went unread
    until #409. What each shape kept: a day is one element whose data attribute holds the
    date, around that day's showings. So a showing's day is its nearest ancestor holding a
    date, and the page is refused unless that is the same attribute for every showing, no two
    blocks hold one date and no block sits inside another. A page with no showings names its
    days only when one attribute alone holds dates. An unclear page fails loudly; nothing
    here guesses.
    """
    links = soup.select(_SHOWING_LINK)
    names: set[str] = set()
    for link in links:
        for parent in link.parents:
            found = _dated(parent)
            if found is not None:
                names.add(found[0])
                break
    if not links:
        for element in soup.find_all(True):
            found = _dated(element)
            if found is not None:
                names.add(found[0])
    if not names:
        raise SourceError("No dated CinemaTimes programme sections")
    if len(names) > 1:
        raise SourceError("CinemaTimes day blocks are ambiguous")
    (name,) = names
    days: list[tuple[Tag, date]] = []
    for element in soup.find_all(True):
        found = _dated(element)
        if found is not None and found[0] == name:
            days.append((element, found[1]))
    blocks = {id(element) for element, _ in days}
    if len({day for _, day in days}) != len(days) or any(
        id(parent) in blocks for element, _ in days for parent in element.parents
    ):
        raise SourceError("CinemaTimes day blocks are ambiguous")
    return days


def _film_names(element: Tag, venue: Venue) -> tuple[dict[str, set[str]], set[str]]:
    """What in ``element`` names a film: the film pages it links to, each with its links'
    texts, and the texts of its other links, for a film with no page of its own.

    Showing links and links to other cinemas name no film. A link hidden from screen readers
    (``aria-hidden``, the poster's) still links its film, but its text is no title: since
    2 Dec a film with no poster shows its initial there.
    """
    pages: dict[str, set[str]] = {}
    others: set[str] = set()
    own_page = urlsplit(venue.programme_url).path
    for anchor in element.find_all("a", href=True):
        if anchor.has_attr("data-time"):
            continue
        hidden = str(anchor.get("aria-hidden", "")).lower() == "true"
        text = "" if hidden else anchor.get_text(" ", strip=True)
        resource = urlsplit(urljoin(venue.programme_url, str(anchor["href"])))
        on_site = resource.hostname == "cinematimes.com"
        if on_site and _FILM_PAGE.fullmatch(resource.path):
            pages.setdefault(resource.path, set()).add(text)
        elif text and not (
            on_site and _CINEMA_PAGE.fullmatch(resource.path) and resource.path != own_page
        ):
            others.add(text)
    return pages, others


def _film(element: Tag, venue: Venue) -> tuple[str | None, str] | str:
    """The film ``element`` names, as its page (``None`` if it has none) and title, or why not.

    A film page's link names the film; only with no film page does the one other link do so,
    as an older film's title did with an empty link (8 Nov, the Omniplex). Anything else is
    unclear and named as such.
    """
    pages, others = _film_names(element, venue)
    if len(pages) > 1:
        return "More than one film beside a showing"
    titles = {text for texts in pages.values() for text in texts if text} if pages else others
    if len(titles) > 1:
        return "Unclear programme title"
    if not titles:
        return "Missing programme title"
    return next(iter(pages), None), next(iter(titles))


def _cinematimes_films(day: Tag, venue: Venue) -> list[tuple[Tag, tuple[str | None, str] | str]]:
    """Each showing link of one day, with its film's page and title, or why it has none.

    A showing's film block is the nearest element around it, inside its day, that names a
    film: a ``movie-card`` to 1 Dec, an ``article`` since. That block must name one film,
    and hold no other showing's film block. Otherwise the showing is not read, so it is never
    given to a neighbouring film.
    """
    links = day.select(_SHOWING_LINK)
    owners: list[Tag | None] = []
    for link in links:
        owner = None
        for parent in link.parents:
            if parent is day:
                break
            if any(_film_names(parent, venue)):
                owner = parent
                break
        owners.append(owner)
    blocks = {id(owner): owner for owner in owners if owner is not None}
    films: dict[int, tuple[str | None, str] | str] = {}
    for key, block in blocks.items():
        if any(
            other is not block and any(parent is block for parent in other.parents)
            for other in blocks.values()
        ):
            films[key] = "More than one film beside a showing"
        else:
            films[key] = _film(block, venue)
    return [
        (link, films[id(owner)] if owner is not None else "Missing programme title")
        for link, owner in zip(links, owners, strict=True)
    ]


def parse_cinematimes(body: str, venue: Venue) -> Snapshot:
    soup = BeautifulSoup(body, "html.parser")
    structured = _jsonld(soup)
    _cinematimes_theater(structured, venue)
    times: dict[str, str] = {}
    for node in structured:
        if node.get("@type") == "ScreeningEvent":
            url = node.get("offers", {}).get("url", "")
            try:
                times[cinematimes_key(url, venue)] = node["startDate"]
            except (SourceError, KeyError):
                continue
    result = Snapshot()
    showings = 0
    for section, day in _cinematimes_days(soup):
        result.observed_dates.add(day)
        for link, film in _cinematimes_films(section, venue):
            showings += 1
            try:
                if isinstance(film, str):
                    raise SourceError(film)
                page, title = film
                url = _booking(str(link["href"]), venue.source)
                if url is None:
                    raise SourceError("Unexpected booking destination")
                key = cinematimes_key(url, venue)
                local = day.isoformat() + "T" + str(link["data-time"])
                start = local_start(local, explicit_utc=times.get(key))
                fmt = str(link.get("data-format", "standard"))
                # Glasgow's film page is the provider's film resource, not a key derived from
                # a title. It remains source-only/unverified until explicit identity evidence.
                film_key = (
                    page
                    if page is not None and _GLASGOW_FILM_PAGE.fullmatch(page)
                    else "showing:" + key
                )
                result.rows.append(
                    Showing(
                        key,
                        film_key,
                        title,
                        start,
                        url,
                        local,
                        formats=() if fmt == "standard" else (fmt,),
                    )
                )
            except (ValueError, KeyError) as exc:
                result.errors.append(str(exc))
    # Days read with every showing refused would leave each stored showing on them
    # unconfirmed (``store``). A page none of whose showings reads is refused instead (#409).
    if showings and not result.rows:
        raise SourceError("No CinemaTimes showing could be read")
    # "updated" to 1 Dec, "read" since 2 Dec.
    label = re.search(
        r"Times from (?:ODEON|Omniplex), (?:updated|read) [A-Za-z]+ \d{2}:\d{2}",
        soup.get_text(" ", strip=True),
    )
    result.source_update_label = label.group(0) if label else None
    # A complete HTML parse is not proof of the operator's full schedule. In particular,
    # the seven-date specimen is narrower than the target and JSON-LD stops at 50 rows.
    result.validate()
    return result


def validate_vue_page(body: str, venue: Venue) -> None:
    page = BeautifulSoup(body, "html.parser")
    title = " ".join(page.title.get_text(" ", strip=True).split()) if page.title else ""
    if venue.name.casefold() not in title.casefold():
        raise SourceError("Vue public programme page identity unavailable; no date requests")


def _vue_end(value: str | None) -> datetime | None:
    """When a showing ends, or None where the clocks' change leaves its local time unknown: the
    start carries its offset and the end does not, and a showing is not lost for that (AS9)."""
    try:
        return local_start(value) if value else None
    except SourceError:
        return None


def parse_vue(data: dict[str, Any], day: date, venue: Venue) -> Snapshot:
    """One day of Vue's listings.

    **Vue lists a showing after midnight under the evening before** (AS9, CT60-04), and the next
    day's answer does not carry it. It is kept, under its real date. That date is not one this
    answer covers: ``observed_dates`` and ``complete_dates`` hold ``day`` alone, or the next day's
    other showings would read as withdrawn. A showing past the early hours, or on any other day,
    is still an error.
    """
    if (
        data.get("responseCode") != 0
        or data.get("errorMessage")
        or not isinstance(data.get("result"), list)
    ):
        raise SourceError("Vue did not report a successful cinema-day response")
    result = Snapshot(observed_dates={day}, complete_dates={day})
    for film in data["result"]:
        for group in film["showingGroups"]:
            if group.get("date") and _release_date(group["date"]) != day:
                result.errors.append("Vue group date differs from the requested civil date")
                continue
            for showing in group["sessions"]:
                try:
                    stamp = showing["showTimeWithTimeZone"]
                    if datetime.fromisoformat(stamp).tzinfo is None:
                        raise SourceError("Vue showing offset is missing")
                    start = local_start(stamp)
                    late = start.date() == day + timedelta(days=1) and early_hours(start)
                    if start.date() != day and not late:
                        raise SourceError("Vue showing differs from the requested civil date")
                    url = _booking(urljoin("https://www.myvue.com", showing["bookingUrl"]), "vue")
                    expected = (
                        f"/book-tickets/summary/{venue.source_id}/"
                        f"{film['filmId']}/{showing['sessionId']}"
                    )
                    if url is None or urlsplit(url).path.rstrip("/") != expected:
                        raise SourceError("Vue booking/session/venue identities disagree")
                    available = showing.get("isBookingAvailable") is True and not showing.get(
                        "isSoldOut", False
                    )
                    result.rows.append(
                        Showing(
                            str(showing["sessionId"]),
                            str(film["filmId"]),
                            film["filmTitle"],
                            start,
                            url if available else None,
                            stamp,
                            # The end field is local; never silently pick its DST fold.
                            end=_vue_end(showing.get("endTime")),
                            screen=showing.get("screenName"),
                            source_release=_release_date(film.get("releaseDate")),
                            identity_facts={
                                **({"director": film["director"]} if film.get("director") else {}),
                                **(
                                    {"originalTitle": film["originalTitle"]}
                                    if film.get("originalTitle")
                                    else {}
                                ),
                                **(
                                    {"runtimeMinutes": film["runningTime"]}
                                    if film.get("runningTime")
                                    else {}
                                ),
                            },
                            evidence=_returning_label(film["filmTitle"], venue.programme_url),
                        )
                    )
                except (ValueError, KeyError) as exc:
                    result.errors.append(str(exc))
    result.validate()
    return result


def _release_date(value: str | None) -> date | None:
    if not value:
        return None
    try:
        return date.fromisoformat(value[:10])
    except ValueError:
        return None


def _returning_label(title: str, url: str) -> dict[str, Any]:
    label = re.search(
        r"\b(?:\d+(?:st|nd|rd|th) anniversary(?:\)?\s+[248]K restoration)?"
        r"|[248]K restoration|re-release|reissue)\)?\s*$",
        title,
        re.I,
    )
    if len(title) <= 300 and label and title[: label.start()].strip(" ()-–:"):
        # A label is evidence about this programme, not yet a verified film/run.
        return {"returningLabel": True, "sourceUrl": url, "quote": title}
    return {}


def movie_metadata(data: dict[str, Any]) -> dict[str, dict[str, Any]]:
    nodes = data.get("data", {}).get("allMovie", {}).get("nodes")
    if not isinstance(nodes, list):
        raise SourceError("Public movie metadata has changed shape")
    return {str(m["id"]): m for m in nodes}


def parse_boxoffice(
    data: dict[str, Any], metadata: dict[str, dict[str, Any]], venue: Venue
) -> Snapshot:
    node = data.get(venue.source_id)
    if not isinstance(node, dict) or not isinstance(node.get("schedule"), dict):
        raise SourceError("Schedule is missing the approved venue identity")
    result = Snapshot()
    for film_id, dates in node["schedule"].items():
        film = metadata.get(str(film_id))
        if film is None or not film.get("title"):
            result.errors.append("Movie metadata is missing for a scheduled identity")
            continue
        for showings in dates.values():
            for showing in showings:
                try:
                    urls = [
                        u
                        for t in showing.get("data", {}).get("ticketing", [])
                        if t.get("provider") == "default"
                        for u in t.get("urls", [])
                    ]
                    url = next(
                        (_booking(u, venue.source) for u in urls if _booking(u, venue.source)), None
                    )
                    key = str(showing["id"])
                    strength = "weak"
                    if url and venue.source == "cineworld":
                        match = re.fullmatch(
                            r"/order/showtimes/(088-\d+)/seats/?", urlsplit(url).path
                        )
                        if not match:
                            raise SourceError("Cineworld booking belongs to another branch")
                        key, strength = match.group(1), "opaque"
                    # Everyman's purchase UUID is opaque but its reschedule stability is
                    # unproved; retain that uncertainty instead of merging moved times.
                    start = local_start(showing["startsAt"])
                    result.rows.append(
                        Showing(
                            key,
                            str(film_id),
                            film["title"],
                            start,
                            url,
                            showing["startsAt"],
                            strength=strength,
                            screen=showing.get("screen", {}).get("name"),
                            formats=tuple(
                                str(x)
                                for x in showing.get("tags", [])
                                if str(x).startswith("Format.")
                            ),
                            expired=showing.get("isExpired") is True,
                            source_release=_release_date(film.get("release")),
                            evidence=_returning_label(film["title"], venue.programme_url),
                        )
                    )
                    result.observed_dates.add(start.date())
                except (ValueError, KeyError) as exc:
                    result.errors.append(str(exc))
    result.validate()
    return result


def parse_gft(body: str) -> Snapshot:
    soup = BeautifulSoup(body, "html.parser")
    result = Snapshot()
    day: date | None = None
    title: str | None = None
    for tag in soup.find_all(["h4", "h5", "a"]):
        if tag.name == "h4":
            try:
                day = datetime.strptime(tag.get_text(strip=True), "%A, %B %d, %Y").date()
            except ValueError:
                day = None
        elif tag.name == "h5":
            title = tag.get_text(" ", strip=True)
        elif "/checkout/showing/" in str(tag.get("href", "")) and day and title:
            try:
                local = (
                    day.isoformat()
                    + "T"
                    + datetime.strptime(tag.get_text(strip=True), "%I:%M %p").time().isoformat()
                )
                url = _booking(urljoin("https://www.glasgowfilm.org", str(tag["href"])), "gft")
                if not url:
                    raise SourceError("Unexpected GFT booking destination")
                # No verified film ID in the SEO HTML: identical titles/slugs can
                # represent remakes. Keep showing-scoped identities until verified.
                key = urlsplit(url).path.rstrip("/").split("/")[-1]
                result.rows.append(
                    Showing(
                        key,
                        "showing:" + key,
                        title,
                        local_start(local),
                        url,
                        local,
                        strength="weak",
                    )
                )
                result.observed_dates.add(day)
            except (ValueError, KeyError) as exc:
                result.errors.append(str(exc))
    if not result.observed_dates:
        raise SourceError("GFT listing has no dated showing references; coverage unknown")
    result.validate()
    return result


#: The IMAX's own Ticket Tailor box office, listing every IMAX event on sale (#410).
SCIENCE_BOX_OFFICE = "https://www.tickettailor.com/events/gscimax/"
#: A box office or event page at Ticket Tailor's own address, and at its short address,
#: ``buytickets.at``, which redirects there (each checked on 13 Dec, #410).
_SCIENCE_PAGES = {
    "www.tickettailor.com": re.compile(r"/events/gscimax(?:/(\d+))?/?"),
    "buytickets.at": re.compile(r"/gscimax(?:/(\d+))?/?"),
}


def science_links(body: str, base: str) -> list[str]:
    """The IMAX box office and event pages ``body`` links to, each at its Ticket Tailor address.

    Since December the IMAX page links its box office only by the short address,
    ``buytickets.at/gscimax/``, so the reader saw just the one film it linked directly (#410). A
    short link is read as the address it redirects to and is never fetched itself. The box
    office and each event have one address however a page spells them, so none is read twice.
    """
    soup = BeautifulSoup(body, "html.parser")
    result = set()
    for link in soup.select("a[href]"):
        url = urljoin(base, str(link["href"]))
        parsed = urlsplit(url)
        page = _SCIENCE_PAGES.get(parsed.hostname or "")
        if (
            parsed.scheme == "https"
            and page is not None
            and not parsed.username
            and not parsed.password
            and parsed.port in (None, 443)
            and (match := page.fullmatch(parsed.path))
        ):
            result.add(SCIENCE_BOX_OFFICE + (match.group(1) or ""))
    return sorted(result)


def parse_science(body: str, url: str) -> Snapshot:
    result = Snapshot()
    events = [x for x in _jsonld(BeautifulSoup(body, "html.parser")) if x.get("@type") == "Event"]
    event_id = urlsplit(url).path.rstrip("/").split("/")[-1]
    if not event_id.isdigit():
        raise SourceError("Unrecognised Science Centre event identity")
    for event in events:
        try:
            location = event.get("location", {}).get("name", "")
            if "imax" not in location.lower():
                raise SourceError("Event location does not identify Science Centre IMAX")
            stamp = event["startDate"]
            if datetime.fromisoformat(stamp).tzinfo is None:
                raise SourceError("Event offset missing")
            start = local_start(stamp)
            end = local_start(event["endDate"]) if event.get("endDate") else None
            result.rows.append(
                Showing(
                    event_id + ":" + start.isoformat(),
                    event_id,
                    event["name"],
                    start,
                    _booking(url, "science"),
                    stamp,
                    strength="weak",
                    end=end,
                    formats=("IMAX",),
                    cancelled=event.get("eventStatus") == "https://schema.org/EventCancelled",
                )
            )
            result.observed_dates.add(start.date())
        except (ValueError, KeyError) as exc:
            result.errors.append(str(exc))
    if not events:
        result.errors.append("Event structured dates unavailable; not a complete empty programme")
    result.validate()
    return result
