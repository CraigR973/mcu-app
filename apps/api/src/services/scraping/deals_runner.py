"""Running a deals scrape and writing what survives it — Batch 22, Phase 5.9.

Three things happen per retailer, in this order, and the order is the point:

1. **Fetch and extract**, through Batch 19's `fetcher` — so the SSRF guard, the rate
   limiting and the honest user agent all apply unchanged. A deals page is still somebody
   else's website.
2. **Judge**, per page and then per card (`deals.check_page_shape`, `judge_cards`).
   A page that fails its population check has **every** card discarded, not just the bad
   ones: if the `was` selector is reading a banner, each individual discount is wrong in
   exactly the way that looks right. On a page that passes, a card at a single price is
   counted as not discounted and a card that fails a check as rejected (Batch 22b).
3. **Match and write**, skipping anything already owned.

**"Skip already-owned" is format-aware, and the criterion does not say so.** §5.9 says
*"skip already-owned"*, which read literally would hide the 4K of a film you own on DVD —
and that is the single most useful deal there is. So a deal is skipped when the format on
offer is **not better than** what is already owned, using the same `FORMAT_RANK` the
`best_format_owned` trigger enforces. An upgrade is never already-owned.
"""

from __future__ import annotations

import asyncio
import re
import uuid
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any
from urllib.parse import parse_qsl, urlencode, urlparse, urlsplit, urlunsplit

import structlog
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.clock import utcnow
from src.models.collection_item import FORMAT_RANK, CollectionItem, owned_copy
from src.models.deal import Deal
from src.models.movie import Movie
from src.models.wanted import Retailer
from src.services.scraping.deals import (
    NO_WAS_PRICE,
    REJECTED_REASON_EXAMPLES,
    DealCandidate,
    PageVerdict,
    check_page_shape,
    deal_format,
    extract_deals,
    judge_cards,
    listing_offer,
)
from src.services.scraping.extract import (
    TITLE_NOISE,
    YEAR_PATTERN,
    _normalise,
    title_year,
)
from src.services.scraping.fetcher import (
    FetchedPage,
    FetchError,
    RefusedError,
    UnsafeUrlError,
    fetch_page,
    retry_wait,
)
from src.services.scraping.sale_prices import forget_old_sale_prices, record_sale_prices
from src.services.title_key import Strictness, same_title

logger = structlog.get_logger()

#: What a switched-on shop with no sale page says: not a sale shop, so no row of its own (AS2).
NO_DEALS_URL = "no deals URL configured"

#: The pause before retrying a refused sale page when the shop named no wait the check can
#: give: the price check's, so both follow one rule (Batch 20b, second half).
RETRY_PAUSE_SECONDS = 2.0


async def _pause(seconds: float) -> None:
    """The check's one wait, in one place, so a test can stand in for the clock."""
    await asyncio.sleep(seconds)


@dataclass
class RetailerDealsOutcome:
    """What one retailer's sale page produced."""

    retailer: str
    ok: bool
    found: int = 0
    kept: int = 0
    skipped_owned: int = 0
    rejected: int = 0
    matched: int = 0
    #: Batch 22b. Cards on the sale page at a single price: listed, not discounted, and
    #: not a failure (`deals.judge_cards`).
    not_discounted: int = 0
    #: Why the page as a whole was refused, when it was. A page-level failure discards
    #: every card, so this is the difference between "a quiet sale" and "broken".
    page_reasons: list[str] = field(default_factory=list)
    #: Why the first few rejected cards were rejected, so a page that passed but kept
    #: little says why.
    rejected_reasons: list[str] = field(default_factory=list)
    error: str | None = None
    #: AP1 (#438). How many sale pages were read and passed, across the shop's listings.
    pages_read: int = 0
    #: AP1. Why reading stopped before the last page, when pages before it were kept.
    stop_reason: str | None = None
    #: AS2 (MK61-04): the last page the limit allows still gave new cards, so the sale may
    #: run on past what was read. Counted on the sale check's heartbeat, per shop.
    capped: bool = False
    #: AS2: which shop this is, for the sale check's heartbeat and the daily row per shop.
    retailer_id: uuid.UUID | None = None


@dataclass
class DealsRunSummary:
    """The whole run, per `batch-verify`'s "report by acceptance criterion"."""

    started_at_utc: datetime
    outcomes: list[RetailerDealsOutcome] = field(default_factory=list)

    @property
    def written(self) -> int:
        return sum(outcome.kept for outcome in self.outcomes)

    @property
    def retailers_with_deals(self) -> int:
        """§5.9's "≥ 3 retailers", computed rather than asserted."""
        return sum(1 for outcome in self.outcomes if outcome.kept > 0)

    @property
    def skipped_owned(self) -> int:
        """§5.9's "skip already-owned", as a number somebody can check."""
        return sum(outcome.skipped_owned for outcome in self.outcomes)


def _rank(codes: list[str]) -> int | None:
    ranks = [FORMAT_RANK.index(code) for code in codes if code in FORMAT_RANK]
    return min(ranks) if ranks else None


async def already_owned(db: AsyncSession, movie_id: uuid.UUID, format_code: str | None) -> bool:
    """Whether this deal is for something already on the shelf.

    **An upgrade is not already-owned.** Reading §5.9's "skip already-owned" literally
    would hide the 4K of a film owned on DVD, which is the most interesting deal the feed
    could carry. So the comparison is on `FORMAT_RANK`: a deal is skipped only when the
    format on offer is no better than the best already owned.

    A deal whose format could not be read is skipped when *anything* is owned — an
    unknown format cannot be shown to be an upgrade, and the feed is better short than
    wrong.
    """
    owned_formats = (
        (
            await db.execute(
                select(CollectionItem.formats).where(
                    CollectionItem.movie_id == movie_id, owned_copy()
                )
            )
        )
        .scalars()
        .all()
    )
    if not owned_formats:
        return False

    best_owned = _rank([code for formats in owned_formats for code in formats])
    if best_owned is None:
        return True
    if format_code is None or format_code not in FORMAT_RANK:
        return True
    return FORMAT_RANK.index(format_code) >= best_owned


def narrowing_words(title: str) -> list[str]:
    """The words :func:`match_to_film` narrows its SQL on, longest first.

    **Every word that could be in a film's title, not the single longest** (Batch 22b).
    Batch 22 narrowed on the longest word alone, and a shop's own words are often the
    longest in a listing: on Zavvi's captured pages "Spectre - 4K Ultra HD (Includes 2D
    Blu-ray)" narrowed on *includes*, "The Deer Hunter - 40th Anniversary Edition" on
    *anniversary* and "The Mummy (2017) - 4K Ultra HD (Includes Digital Download)" on
    *download*. None found its film, so an owned copy was not skipped and the deal had no
    poster. The words the price scraper already treats as a shop's (`TITLE_NOISE`) and bare
    years are left out; what remains is tried in full, because no fixed list of a shop's
    words is ever complete. Ties go alphabetically, so the order never depends on set order.
    """
    words = _normalise(title)
    telling = [word for word in words if word not in TITLE_NOISE and not YEAR_PATTERN.match(word)]
    return sorted(telling or words, key=lambda word: (-len(word), word))


#: AP1 (#438): words a shop adds to a disc's own title that name a cut, not another film.
#: Left out of :func:`own_title_words`, and nowhere else.
CUT_WORDS = frozenset(
    {"cut", "director", "directors", "final", "theatrical", "extended", "uncut", "unrated"}
)

#: Where a listing's own title ends and the shop's description begins: the first bracket,
#: or a spaced dash ("Spectre - 4K Ultra HD").
_OWN_TITLE_END = re.compile(r"\s[-\u2013\u2014]\s|[(\[]")


def own_title_words(title: str) -> set[str]:
    """The telling words of a listing's title before the shop's description — AP1.

    "In The Name Of The King (2007) (Blu-ray)" gives *name* and *king*; "Spaceballs Limited
    Edition 4K UHD" gives *spaceballs*, because format, edition and packaging words
    (`TITLE_NOISE`), years and :data:`CUT_WORDS` are left out wherever they stand.
    """
    head = _OWN_TITLE_END.split(title, maxsplit=1)[0]
    return {
        word
        for word in _normalise(head)
        if word not in TITLE_NOISE and word not in CUT_WORDS and not YEAR_PATTERN.match(word)
    }


async def match_to_film(db: AsyncSession, title: str) -> Movie | None:
    """The catalogued film a deal's title names, or ``None``.

    Deliberately conservative: it matches against films **already in the catalogue** by
    significant-word overlap, and requires every significant word of the film's title to
    appear in the deal's. That direction matters — "Jaws" is contained in "Jaws 2", so
    matching the other way round would file a Jaws 2 deal under Jaws. Two films that match
    equally, with no year in the title to choose between them, make no match (AS3).

    A deal that matches nothing is **kept with a null `movie_id`**, not dropped. An
    unmatched deal is the evidence that the matcher needs work; dropping it would make a
    broken matcher look like a quiet sale page, which is the failure this whole batch is
    written against.
    """
    words = _normalise(title)
    if not words:
        return None
    # AP1 (#438): and the other direction, for the listing's own title. On 101 Films' sale
    # page of 22 Dec "In The Name Of The King" matched "The King", whose words it holds; it
    # names another film because its own title has words the film's has not. A listing whose
    # title is all description (it starts with a bracket) is matched as before.
    own = own_title_words(title)
    # A film of a different known year is not this listing's film, whatever its words: on
    # Zavvi's captured page "The Mummy (2017)" otherwise matched the 1999 film, owned on
    # Blu-ray, and came through as an upgrade of it while the 2017 film sat on the shelf in
    # 4K (Batch 22b). With no match left the deal is kept unmatched, as #151 prefers.
    year = title_year(title)

    # Candidate films share at least one significant word. Narrowing in SQL first keeps
    # this from loading 1,843 rows per card; one narrow query per telling word (a handful)
    # keeps a shop's word from hiding the film, and the best match across all of them wins,
    # so a one-word film named like a shop's word cannot beat the film the title names.
    best: Movie | None = None
    best_size = 0
    # AS3 (MK61-05): another film matching as well as the best. Arrow's "Candyman Blu-ray"
    # matched the 2021 film, the first the database returned, while Arrow's disc is the
    # 1992 one; with no year in the title nothing can choose between namesakes.
    tied = False
    for word in narrowing_words(title):
        candidates = (
            (
                await db.execute(
                    select(Movie)
                    .where(Movie.deleted_at.is_(None), Movie.title.ilike(f"%{word}%"))
                    .limit(50)
                )
            )
            .scalars()
            .all()
        )
        for movie in candidates:
            if year is not None and movie.year is not None and movie.year != year:
                continue
            film_words = _normalise(movie.title)
            if own and not own <= film_words:
                continue
            if not film_words or not film_words <= words:
                continue
            if len(film_words) > best_size:
                best, best_size, tied = movie, len(film_words), False
            elif (
                len(film_words) == best_size
                and best is not None
                and movie.id != best.id
                and same_title(movie.title, best.title, Strictness.TITLE)
            ):
                # Namesakes only: "Underworld U.S.A." has the words "Underworld" has, once
                # its initials are dropped, and is not the same title.
                tied = True
    # Equal yearless matches stay unmatched, as #151 prefers to a guess: the card is shown,
    # says it is not matched, and no owned-format decision rests on the wrong film.
    if tied and year is None:
        return None
    return best


#: AP1 (#438): the most pages one sale listing is read to, whatever its config asks.
MAX_SALE_PAGES = 5

#: AP1: what the fetcher says of a page that is not there. Past a listing's last page some
#: shops answer this, where others answer a page with no cards.
PAST_THE_LAST_PAGE = "The page answered 404"

#: AP1: the wait between two requests to one shop, 20b's pacing for the price check.
SALE_PAGE_PAUSE_SECONDS = 5.0


@dataclass
class SalePage:
    """One sale page that passed :func:`check_page_shape`, with the cards new on it."""

    number: int
    listing: str
    cards: list[DealCandidate]
    #: AS4: the multibuy the page says it is for ("3 for £45"), when it names one.
    offer: str | None = None


@dataclass
class SaleRead:
    """What reading one shop's sale pages produced, before any database work (AP1)."""

    pages: list[SalePage] = field(default_factory=list)
    found: int = 0
    #: Why the first page was refused, when it was: nothing at all was read.
    page_reasons: list[str] = field(default_factory=list)
    #: Why reading stopped early after some pages were read; those pages are kept.
    stop_reason: str | None = None
    error: str | None = None
    #: AS2 (MK61-04): each listing whose last allowed page still gave new cards.
    capped_listings: list[str] = field(default_factory=list)

    @property
    def capped(self) -> bool:
        return bool(self.capped_listings)


def sale_listings(retailer: Retailer) -> list[str]:
    """The shop's sale addresses: its config's ``listings``, else its ``deals_url`` (AP1)."""
    config = retailer.scraper_config or {}
    listed = config.get("listings") if isinstance(config, dict) else None
    if isinstance(listed, list):
        urls = [str(url) for url in listed if isinstance(url, str) and url]
        if urls:
            return urls
    return [retailer.deals_url] if retailer.deals_url else []


def page_plan(config: dict[str, object]) -> tuple[str | None, int]:
    """The page parameter and how many pages to read: one page with no ``pages`` key."""
    pages = config.get("pages")
    if not isinstance(pages, dict):
        return None, 1
    param = pages.get("param")
    count = pages.get("max")
    if not isinstance(param, str) or not param:
        return None, 1
    wanted = count if isinstance(count, int) and count > 0 else MAX_SALE_PAGES
    return param, min(wanted, MAX_SALE_PAGES)


def page_address(listing: str, param: str | None, number: int) -> str:
    """Page ``number`` of a listing: the listing itself for the first."""
    if number == 1 or param is None:
        return listing
    parts = urlsplit(listing)
    query = [(key, value) for key, value in parse_qsl(parts.query) if key != param]
    query.append((param, str(number)))
    return urlunsplit(parts._replace(query=urlencode(query)))


def _card_key(candidate: DealCandidate) -> str:
    return candidate.url or candidate.title or ""


def _where(listing: str, number: int, listings: list[str]) -> str:
    if len(listings) == 1:
        return f"Page {number}"
    return f"Page {number} of {urlparse(listing).path or listing}"


def cap_reason(limit: int, capped: list[str], listings: list[str]) -> str:
    """What a read that reached its page limit with new cards still coming says — AS2.

    MK61-04: Arrow's two multibuy listings were read to five pages every night (120 deals),
    and the read looked complete. Raising the limit is the owner's (#438); this says it.
    """
    where = ""
    if len(listings) > 1:
        where = " on " + " and ".join(urlparse(url).path or url for url in capped)
    return f"Stopped at the {limit}-page limit{where}; the sale may be longer."


def _stopped(read: SaleRead, reason: str, limit: int, listings: list[str]) -> str:
    """An early stop's reason, keeping an earlier listing's limit in view."""
    if not read.capped:
        return reason
    return f"{reason} {cap_reason(limit, read.capped_listings, listings)}"


async def read_sale_pages(
    name: str,
    listings: list[str],
    config: dict[str, object],
    *,
    pause: float = SALE_PAGE_PAUSE_SECONDS,
) -> SaleRead:
    """Every page of a shop's sale, up to its page limit — AP1 (#438). Network only.

    Each listing is read from page 1 until a page with no cards, a page with no card not
    already seen (a shop that answers every later page with its last), or the limit.
    Requests to the shop are at least ``pause`` seconds apart. **Each page is judged on its
    own:** a first page refused means nothing was read, as before; a later page refused, or
    a request that fails or is refused, stops the shop there, keeps the pages before it and
    says why. **A listing whose last allowed page still gave new cards says so too** (AS2,
    MK61-04): "Stopped at the 5-page limit; the sale may be longer." A shop with no page
    parameter has one page, not a limit, and never says it.
    """
    read = SaleRead()
    param, limit = page_plan(config)
    seen: set[str] = set()
    asked = False
    for listing in listings:
        for number in range(1, limit + 1):
            url = page_address(listing, param, number)
            where = _where(listing, number, listings)
            if asked:
                await _pause(pause)
            asked = True
            try:
                page = await _fetch_sale_page(name, url)
            except (FetchError, UnsafeUrlError) as exc:
                if number > 1 and str(exc) == PAST_THE_LAST_PAGE:
                    # A later page that is not there: the listing ended, as a page with no
                    # cards says on the shops that answer 200.
                    break
                if not read.pages:
                    read.error = str(exc)
                    return read
                read.stop_reason = _stopped(
                    read,
                    f"{where} could not be read ({exc}); the pages before it were kept.",
                    limit,
                    listings,
                )
                return read
            cards = extract_deals(page.html, config, page_url=page.final_url)
            if read.pages and not cards:
                break
            new = [card for card in cards if _card_key(card) not in seen]
            if read.pages and not new:
                break
            verdict = check_page_shape(cards)
            # A later page with no "was" price is the full-price end of a sale collection, as
            # Second Sight's pages 2-5 were on 22 Dec, not a moved selector: page 1 proved the
            # selector with the same config. Its cards count as not discounted.
            if not verdict.ok and read.pages and verdict.reasons == [NO_WAS_PRICE]:
                verdict = PageVerdict(ok=True)
            if not verdict.ok:
                if not read.pages:
                    read.page_reasons = verdict.reasons
                    read.error = "; ".join(verdict.reasons)
                    logger.warning(
                        "deals_page_shape_failed", retailer=name, reasons=verdict.reasons
                    )
                    return read
                read.stop_reason = _stopped(
                    read,
                    f"{where} was refused ({verdict.reasons[0]}); the pages before it were kept.",
                    limit,
                    listings,
                )
                return read
            seen.update(_card_key(card) for card in new)
            read.found += len(new)
            read.pages.append(
                SalePage(number=number, listing=listing, cards=new, offer=listing_offer(page.html))
            )
        else:
            # Every allowed page was read and the last still gave new cards (a page with none
            # new breaks out above): the listing may run on past the limit.
            if param is not None:
                read.capped_listings.append(listing)
    if read.capped and read.stop_reason is None:
        read.stop_reason = cap_reason(limit, read.capped_listings, listings)
    return read


async def scrape_retailer_deals(
    db: AsyncSession,
    retailer: Retailer,
    *,
    dry_run: bool = False,
    read: SaleRead | None = None,
) -> RetailerDealsOutcome:
    """One retailer's sale pages, end to end. ``read`` is its pages, when already read."""
    outcome = RetailerDealsOutcome(retailer=retailer.name, ok=False, retailer_id=retailer.id)
    if not retailer.deals_url:
        outcome.error = NO_DEALS_URL
        return outcome
    config = dict(retailer.scraper_config or {})
    if read is None:
        read = await read_sale_pages(retailer.name, sale_listings(retailer), config)
    outcome.found = read.found
    outcome.pages_read = len(read.pages)
    outcome.stop_reason = read.stop_reason
    outcome.capped = read.capped
    if not read.pages:
        outcome.page_reasons = read.page_reasons
        outcome.error = read.error or "no sale page could be read"
        return outcome
    now = utcnow()
    priced: list[tuple[DealCandidate, str | None]] = []
    for page in read.pages:
        # A hostname, as the price runner passes it. Batch 22 passed the whole base URL,
        # which failed every one of Second Sight's and 101 Films' own listings.
        judged = judge_cards(
            page.cards,
            expected_currency=retailer.currency,
            retailer_host=urlparse(retailer.base_url).hostname,
        )
        outcome.not_discounted += judged.not_discounted
        outcome.rejected += judged.rejected
        room = REJECTED_REASON_EXAMPLES - len(outcome.rejected_reasons)
        outcome.rejected_reasons.extend(judged.rejected_reasons[: max(room, 0)])
        priced.extend((card, page.offer) for card in judged.priced)
        for candidate in judged.deals:
            format_code = deal_format(candidate)
            movie = await match_to_film(db, candidate.title or "")
            if movie is not None:
                outcome.matched += 1
                if await already_owned(db, movie.id, format_code):
                    outcome.skipped_owned += 1
                    continue
            if not dry_run:
                await _upsert(db, retailer, candidate, movie, format_code, now)
            outcome.kept += 1
    if not dry_run:
        # AS4 (MK61-02): every card's price tonight, deal or not, owned or not, so that a later
        # drop is against a price the app saw rather than one the shop claims.
        await record_sale_prices(db, retailer.id, priced, today=now.date())
    outcome.ok = True
    logger.info(
        "deals_scraped",
        retailer=retailer.name,
        pages=outcome.pages_read,
        found=outcome.found,
        kept=outcome.kept,
        skipped_owned=outcome.skipped_owned,
        not_discounted=outcome.not_discounted,
        rejected=outcome.rejected,
        priced=len(priced),
        stopped=outcome.stop_reason,
        capped=outcome.capped,
    )
    return outcome


async def _fetch_sale_page(retailer: str, url: str) -> FetchedPage:
    """A shop's sale page, asked once more after the wait a refusal asks for.

    **Batch 20b, second half: the price check's rule.** A refused request waits for the
    shop's ``Retry-After``, up to 90 seconds (or the usual pause), then is retried once. Any
    other failure is not retried, as before. A refusal on the retry says how long it waited,
    so the line on /retailers reads as a shop that would not answer, not as a broken page.
    """
    try:
        return await fetch_page(url)
    except RefusedError as refusal:
        wait = retry_wait(refusal, usual_pause=RETRY_PAUSE_SECONDS)
        logger.warning(
            "deals_refused",
            retailer=retailer,
            retry_after=refusal.retry_after,
            evidence=refusal.evidence,
            wait=wait.note,
        )
    await _pause(wait.seconds)
    try:
        page = await fetch_page(url)
    except RefusedError as again:
        logger.warning("deals_retried", retailer=retailer, result="refused again")
        raise RefusedError(
            again.status,
            retry_after=again.retry_after,
            evidence=f"{again.evidence}; refused again, {wait.note}"
            if again.evidence
            else f"refused again, {wait.note}",
        ) from again
    except (FetchError, UnsafeUrlError):
        logger.warning("deals_retried", retailer=retailer, result="failed")
        raise
    logger.info("deals_retried", retailer=retailer, result="got through")
    return page


async def _upsert(
    db: AsyncSession,
    retailer: Retailer,
    candidate: DealCandidate,
    movie: Movie | None,
    format_code: str | None,
    now: datetime,
) -> None:
    """Insert a deal, or refresh the one already recorded for this URL.

    **Refreshing rather than replacing keeps two things a delete-and-reinsert loses**:
    `first_seen_at_utc`, which is how long something has been on offer, and
    `dismissed_at_utc`, which is §5.10's *"dismissed items don't reappear"* surviving
    tonight's scrape re-finding the same deal.
    """
    existing = await db.scalar(
        select(Deal).where(Deal.retailer_id == retailer.id, Deal.url == candidate.url)
    )
    if existing is not None:
        existing.price = candidate.price  # type: ignore[assignment]
        existing.was_price = candidate.was_price
        existing.discount_percent = candidate.discount_percent
        existing.title_snapshot = candidate.title or existing.title_snapshot
        existing.image_url = candidate.image_url or existing.image_url
        existing.format_code = format_code
        existing.last_seen_at_utc = now
        # AS3 (MK61-05): the link is tonight's match, cleared when there is none, so a deal
        # filed under the wrong film by an earlier rule is unfiled the next night it is seen.
        # Before, a match was only ever added, and Arrow's Candyman stayed on the 2021 film.
        existing.movie_id = movie.id if movie is not None else None
        existing.tmdb_id = movie.tmdb_id if movie is not None else None
        return

    db.add(
        Deal(
            id=uuid.uuid4(),
            retailer_id=retailer.id,
            retailer_name_snapshot=retailer.name,
            movie_id=movie.id if movie else None,
            tmdb_id=movie.tmdb_id if movie else None,
            title_snapshot=candidate.title or "(untitled)",
            url=candidate.url or "",
            image_url=candidate.image_url,
            format_code=format_code,
            price=candidate.price,
            was_price=candidate.was_price,
            currency=candidate.currency or retailer.currency,
            discount_percent=candidate.discount_percent,
            first_seen_at_utc=now,
            last_seen_at_utc=now,
        )
    )


async def run_deals_scrape(
    db: AsyncSession, *, dry_run: bool = False, commit: bool = True
) -> DealsRunSummary:
    """Every enabled retailer that has a sale page.

    **A retailer with no `deals_url` is reported, not skipped silently.** Four of the five
    enabled shops had none when this batch was written, and §5.9's acceptance needs three
    retailers producing rows — so "nothing configured" has to read differently from
    "nothing on sale".
    """
    summary = DealsRunSummary(started_at_utc=utcnow())
    retailers = (
        (
            await db.execute(
                select(Retailer)
                .where(Retailer.deleted_at.is_(None), Retailer.enabled.is_(True))
                .order_by(Retailer.name)
            )
        )
        .scalars()
        .all()
    )

    # AP1: each shop's pages are read at once, each at its own pace, so the check takes as
    # long as the slowest shop rather than all of them in turn. The database work after it
    # stays one shop at a time, on the one session.
    readable = [retailer for retailer in retailers if retailer.deals_url]
    reads = await asyncio.gather(
        *(
            read_sale_pages(
                retailer.name, sale_listings(retailer), dict(retailer.scraper_config or {})
            )
            for retailer in readable
        )
    )
    by_id = {retailer.id: read for retailer, read in zip(readable, reads, strict=True)}
    for retailer in retailers:
        summary.outcomes.append(
            await scrape_retailer_deals(db, retailer, dry_run=dry_run, read=by_id.get(retailer.id))
        )

    if not dry_run:
        await forget_old_sale_prices(db, today=summary.started_at_utc.date())
        if commit:
            await db.commit()
    return summary


# ---------------------------------------------------------------------------
# AS2 (DS57-01): what the nightly sale check's own heartbeat carries
# ---------------------------------------------------------------------------


def nightly_outcome(summary: DealsRunSummary | None, error: str | None) -> str:
    """The night's sale check in a few words, for its heartbeat.

    Never the exception's text (AS1's rule): a failing beat's outcome is shown on Home and
    pushed, and an exception's words can carry an address or a row's values. The job's log
    has it.
    """
    if error is not None or summary is None:
        return "failed, the check itself broke"
    line = f"ran, {summary.written} deals from {summary.retailers_with_deals} shops"
    capped = sum(1 for outcome in summary.outcomes if outcome.capped)
    if capped:
        line += f", {capped} {'shop' if capped == 1 else 'shops'} at the page limit"
    return line


def nightly_detail(
    summary: DealsRunSummary | None, previous: dict[str, Any] | None
) -> dict[str, Any]:
    """The sale check's heartbeat detail: each sale shop's night, and when the run began.

    ``shops`` is keyed by the shop's id: its name, what it kept, found and read, whether it
    reached the page limit (MK61-04), and ``nightsWithout``, the nightly runs in a row it
    kept nothing, carried from the previous beat. ``startedUtc`` is when the last run that
    completed began, which the freshness check compares deals against. **A run that broke
    changes neither:** the job's own row names that failure, and counting it as every shop's
    empty night would name one cause once per shop.
    """
    before = previous or {}
    found_before = before.get("shops")
    earlier: dict[str, Any] = found_before if isinstance(found_before, dict) else {}
    if summary is None:
        return {
            "startedUtc": before.get("startedUtc"),
            "shops": earlier,
            "capped": 0,
        }
    shops: dict[str, Any] = {}
    for outcome in summary.outcomes:
        if outcome.retailer_id is None or outcome.error == NO_DEALS_URL:
            continue
        key = str(outcome.retailer_id)
        last = earlier.get(key)
        nights = last.get("nightsWithout") if isinstance(last, dict) else 0
        nights = nights if isinstance(nights, int) and not isinstance(nights, bool) else 0
        shops[key] = {
            "name": outcome.retailer,
            "kept": outcome.kept,
            "found": outcome.found,
            "pages": outcome.pages_read,
            "read": outcome.ok,
            "capped": outcome.capped,
            "nightsWithout": 0 if outcome.kept > 0 else nights + 1,
        }
    return {
        "startedUtc": summary.started_at_utc.isoformat(),
        "shops": shops,
        "capped": sum(1 for shop in shops.values() if shop["capped"]),
    }
