"""Reading a retailer's sale page — Batch 22, Phase 5.9.

**The ledger's risk note is the whole design brief:**

> A deals page that changes layout does not error — it selects the wrong node and stores a
> plausible wrong discount, which then feeds the feed. Batch 19's `check_shape` is the
> pattern; extend it rather than adding a bare success counter.

So this module is `extract.check_shape`'s reasoning applied to a different shape, plus one
thing that module could not have: a **page-level** assertion.

**Why a per-result check is not enough here, and was enough for §5.3.** A wanted-item
scrape asks one question — "what does this shop charge for *this film*?" — and
`check_shape`'s strongest guard is that the title on the page matches the film asked for.
A deals page has no expected title. Whatever the shop has discounted is the answer, so the
single most powerful rule in the existing checker simply does not apply, and something has
to replace it.

What replaces it is **agreement across the page**. A sale page yields forty cards, and the
ways a selector goes wrong are visible in the population even when each individual result
looks fine:

- Every card carrying the **same** discount is one shared node being read forty times —
  a "Up to 70% off" banner matched by the `was` selector. Each row is plausible; the set
  is impossible.
- Every card yielding **no** `was` price is the sale-price selector having moved, which
  turns a sale page into a price list and makes every discount null.
- A page that yields **nothing at all** after previously yielding forty is drift, and is
  the one case a success counter does catch — which is why a success counter feels
  sufficient right up until it is not.

:func:`check_page_shape` is those three. :func:`check_deal_shape` is the per-card half.

**`discount_percent` is arithmetic, never a selector.** A shop's own "save 60%" badge is
exactly the kind of node a layout change hands to the wrong reader, and it is redundant:
two prices that have each passed a range and currency check already contain the answer.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass, field
from decimal import ROUND_HALF_UP, Decimal
from urllib.parse import urljoin, urlparse

from bs4 import BeautifulSoup, Tag

from src.services.scraping.extract import (
    MAX_PLAUSIBLE,
    MIN_PLAUSIBLE,
    ShapeVerdict,
    _same_site,
    _select_one,
    _text_of,
    looks_like_physical_media,
    parse_price,
    primary_format,
)

#: Below this a "discount" is rounding or a penny difference in a variant price, not an
#: offer worth putting in a feed.
MIN_DISCOUNT_PERCENT = 3

#: At or above this the `was` price is almost certainly not this product's. A genuine 95%
#: off a disc means a £40 box set at £2, which shops do not do; a selector that caught a
#: bundle's total, or a "from £1" placeholder, does exactly this.
MAX_DISCOUNT_PERCENT = 95

#: How many cards a sale page has to yield before the population checks mean anything.
#: Below this, "every card has the same discount" is a coincidence rather than a signal.
MIN_CARDS_FOR_POPULATION_CHECKS = 5

#: How many rejected cards' reasons one shop's outcome carries: enough to say why a page
#: that passed as a whole kept little, without one bad page flooding the report.
REJECTED_REASON_EXAMPLES = 3


def discount_between(price: Decimal | None, was: Decimal | None) -> int | None:
    """How far ``price`` is under ``was``, in whole percent; ``None`` when it is not under it."""
    if price is None or was is None or was <= 0 or was <= price:
        return None
    return int(round((was - price) / was * 100))


@dataclass(frozen=True)
class DealCandidate:
    """One card on a sale page, before it has been judged."""

    title: str | None
    price: Decimal | None
    was_price: Decimal | None
    currency: str | None
    url: str | None
    image_url: str | None = None
    raw_price_text: str | None = None
    raw_was_text: str | None = None

    @property
    def discount_percent(self) -> int | None:
        """Arithmetic on the two prices. Never a number read off the page."""
        return discount_between(self.price, self.was_price)


@dataclass
class PageVerdict:
    """Whether a sale page as a whole looks like a sale page."""

    ok: bool = True
    reasons: list[str] = field(default_factory=list)

    def fail(self, reason: str) -> None:
        self.ok = False
        self.reasons.append(reason)


def extract_deals(html: str, config: dict[str, object], *, page_url: str) -> list[DealCandidate]:
    """Every product card on a sale page.

    ``config`` extends §3.16's ``scraper_config`` with one key: ``was`` — the selector for
    the struck-through original price. Everything else (``item``, ``title``, ``price``,
    ``url``, ``image``) is the same vocabulary the wanted-item scrapers already use, and
    the **same selectors work**: a Shopify collection page and a Shopify search page render
    the same product card. That reuse is why this batch ships selectors that were verified
    live in Batch 19 rather than selectors nobody has run.
    """
    item_selector = config.get("item")
    if not isinstance(item_selector, str) or not item_selector:
        # Without a card selector every selector runs over the whole page independently,
        # so the title comes from one product and the price from another. `extract` makes
        # the same point; here it would be worse, because there is no expected title to
        # catch the mismatch.
        return []

    soup = BeautifulSoup(html, "html.parser")
    candidates: list[DealCandidate] = []

    for card in soup.select(item_selector):
        if not isinstance(card, Tag):
            continue
        candidates.append(_card_to_candidate(card, config, page_url=page_url))
    return candidates


#: A multibuy as a shop words one: "3 for £45", "2 for £40 on selected UHDs".
_OFFER = re.compile(r"\b(\d{1,2})\s+for\s+£\s?(\d{1,3}(?:\.\d{2})?)(?![\d.]*\d)", re.IGNORECASE)

#: Arrow's breadcrumb read as text, "Home Offers 2 for £40 on selected UHDs": the words its
#: own listing put there on 22 Dec, whatever elements carry them.
_OFFERS_TRAIL = re.compile(rf"\bHome[\s/>›»|]+Offers[\s/>›»|]+({_OFFER.pattern})", re.IGNORECASE)

#: The breadcrumb of the platform Arrow and Zavvi share, and its usual other spellings.
_BREADCRUMB = "[aria-label*='readcrumb'], nav[class*='readcrumb'], ol[class*='readcrumb']"


def listing_offer(html: str) -> str | None:
    """The multibuy a sale listing is for, in its own words, or ``None`` — AS4 (MK61-02).

    Arrow sells each disc at its everyday price, and the saving is the multibuy ("3 for £45"),
    which its cards never mention. **Only where a page names itself is read**: its ``h1``, the
    current page in its breadcrumb, and the breadcrumb's words in its main part. A banner or a
    menu can advertise another offer (101 Films' menu says "2 for £10" on every page), so
    anywhere else is ignored. Every place that names an offer must name the same one, and a page
    that names none gives none: a card with no label is better than one that is wrong once the
    shop changes its offer.
    """
    soup = BeautifulSoup(html, "html.parser")
    places = [heading.get_text(" ", strip=True) for heading in soup.select("h1")]
    for crumbs in soup.select(_BREADCRUMB):
        here = crumbs.select("[aria-current='page']") or crumbs.select("li")[-1:]
        places += [crumb.get_text(" ", strip=True) for crumb in here]
    main = soup.select_one("main")
    if main is not None:
        trail = _OFFERS_TRAIL.search(main.get_text(" ", strip=True))
        if trail is not None:
            places.append(trail.group(1))
    named = {
        f"{int(count)} for £{total.removesuffix('.00')}"
        for place in places
        for count, total in _OFFER.findall(place)
    }
    return named.pop() if len(named) == 1 else None


def offer_each(offer: str | None) -> Decimal | None:
    """What one disc costs inside a multibuy: "3 for £45" is £15.00 each."""
    match = _OFFER.fullmatch(offer or "")
    if match is None or int(match.group(1)) == 0:
        return None
    each = Decimal(match.group(2)) / int(match.group(1))
    return each.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def _pick(card: Tag, selector: object) -> Tag | None:
    """``_select_one`` for a selector that came out of a JSONB config.

    A retailer's ``scraper_config`` is free-form JSON, so a missing or non-string key is
    an ordinary state rather than a bug — a half-configured retailer should yield a
    candidate that fails the shape checks, which is legible, not a ``TypeError``.
    """
    return _select_one(card, selector) if isinstance(selector, str) and selector else None


#: How far up from a card to look for its picture, when the card selector names the text
#: block beside the picture rather than the whole tile (101 Films, below).
MAX_IMAGE_ANCESTORS = 3

#: The width asked for when a shop's image address leaves it to the browser (``{width}``).
IMAGE_WIDTH = "600"


def _image_beside(card: Tag, config: dict[str, object]) -> Tag | None:
    """The card's picture when it sits beside the card rather than inside it.

    101 Films' card selector, ``.product-info-inner``, is the title-and-price block; the
    picture is in a sibling block of the same tile, so every one of its 140 deals on 23 Dec
    had none (#442). The selector is shared with its verified search scraper, so rather than
    widen it this looks up through the card's ancestors, **only while an ancestor holds this
    one card**: the first ancestor that holds two is the grid, and its first picture would
    belong to another disc.
    """
    selector, item = config.get("image"), config.get("item")
    if not isinstance(selector, str) or not selector or not isinstance(item, str) or not item:
        return None
    node = card.parent
    for _ in range(MAX_IMAGE_ANCESTORS):
        if not isinstance(node, Tag) or len(node.select(item)) != 1:
            return None
        found = _select_one(node, selector)
        if isinstance(found, Tag):
            return found
        node = node.parent
    return None


def _image_address(image: Tag) -> str | None:
    """Where a card's picture really is.

    A lazy-loading theme leaves ``src`` empty or a ``data:`` placeholder and puts the address
    in ``data-src`` (or a ``srcset``), sometimes with a ``{width}`` for the browser to fill:
    101 Films writes ``//101-films-store.com/cdn/shop/files/Bad_Lieut_{width}x.jpg``.
    """
    for attribute in ("src", "data-src", "data-srcset", "srcset"):
        value = image.get(attribute)
        raw = " ".join(value) if isinstance(value, list) else str(value or "")
        raw = raw.strip()
        if not raw or raw.startswith("data:"):
            continue
        if attribute.endswith("srcset"):
            raw = raw.split(",")[0].strip().split(" ")[0]
        return raw.replace("{width}", IMAGE_WIDTH)
    return None


def _card_to_candidate(card: Tag, config: dict[str, object], *, page_url: str) -> DealCandidate:
    title = _text_of(_pick(card, config.get("title")))
    price_text = _text_of(_pick(card, config.get("price")))
    was_text = _text_of(_pick(card, config.get("was")))

    price, currency = parse_price(price_text)
    was_price, was_currency = parse_price(was_text)

    # A `was` in a different currency is not this product's previous price.
    if was_currency is not None and currency is not None and was_currency != currency:
        was_price = None

    link = _pick(card, config.get("url"))
    href = link.get("href") if isinstance(link, Tag) else None
    if not href:
        # **The configured `url` selector often points at the title, and a title is not
        # always a link.** A deal with no URL is unclickable, and every such deal from one
        # shop would collide on `''` under the `(retailer_id, url)` uniqueness key.
        #
        # So: the card's own href if it is an anchor, else the first anchor inside it —
        # the same "a card can be its own match" reasoning `_select_one` already applies.
        # *Corrected in Batch 22b:* this was added believing Zavvi's `product-title` is a
        # heading. It is a link; a test helper had put the sale page's address where the
        # `url` selector belongs. The fallback stays, for a theme whose title is not a link.
        anchor = card if card.name == "a" and card.get("href") else card.select_one("a[href]")
        href = anchor.get("href") if isinstance(anchor, Tag) else None
    # Retailer cards carry relative links. Resolving against the page makes the stored
    # link usable *and* lets the same-site guard see a hostname at all — an unresolved
    # relative URL has none, so the guard was skipped entirely (`DECISIONS.md` #94).
    url = urljoin(page_url, str(href)) if href else None

    image = _pick(card, config.get("image")) or _image_beside(card, config)
    image_url = None
    if isinstance(image, Tag):
        raw = _image_address(image)
        image_url = urljoin(page_url, raw) if raw else None

    return DealCandidate(
        title=title,
        price=price,
        was_price=was_price,
        currency=currency,
        url=url,
        image_url=image_url,
        raw_price_text=price_text,
        raw_was_text=was_text,
    )


def check_deal_shape(
    candidate: DealCandidate,
    *,
    expected_currency: str = "GBP",
    retailer_host: str | None = None,
) -> ShapeVerdict:
    """`extract.check_shape`'s per-result rules, restated for a card with two prices.

    Every rule is one way a sale-page selector has a plausible wrong answer:

    - **No sale price** — the card matched but the price node moved.
    - **A price outside the plausible range** — the same floor and ceiling the wanted-item
      checker uses, for the same reasons.
    - **No currency marker** — the single strongest signal that a number is not a price.
    - **A `was` that is not above the `now`** — the most likely layout failure of all, and
      the one unique to this page type: the *same node read twice*. Both figures parse,
      both are plausible, and the discount is zero or negative.
    - **An implausible discount** — a `was` belonging to a bundle, or a "from £1"
      placeholder read as the sale price.
    - **A link off the retailer's domain** — an advert in the grid.
    - **A title naming no disc format** — a sale page sells merchandise too, and Zavvi's
      in particular sells a great deal of it.

    There is deliberately **no title-match rule**. A deals page has no expected title;
    :func:`check_page_shape` is what covers the ground that rule covered.
    """
    verdict = ShapeVerdict(ok=True)

    if candidate.price is None:
        verdict.fail("no sale price found — the selector matched nothing usable")
        return verdict

    if candidate.price < MIN_PLAUSIBLE:
        verdict.fail(f"price {candidate.price} is below the plausible floor")
    if candidate.price > MAX_PLAUSIBLE:
        verdict.fail(f"price {candidate.price} is above the plausible ceiling")

    if candidate.currency is None:
        verdict.fail(
            "no currency marker beside the number — probably not a price "
            f"(node read: {candidate.raw_price_text!r})"
        )
    elif candidate.currency != expected_currency:
        verdict.fail(f"currency {candidate.currency} is not the expected {expected_currency}")

    if candidate.was_price is not None:
        if candidate.was_price <= candidate.price:
            verdict.fail(
                f"'was' price {candidate.was_price} is not above the sale price "
                f"{candidate.price} — the two selectors are probably reading one node"
            )
        else:
            discount = candidate.discount_percent
            if discount is not None and discount < MIN_DISCOUNT_PERCENT:
                verdict.fail(f"a {discount}% discount is rounding, not an offer")
            if discount is not None and discount >= MAX_DISCOUNT_PERCENT:
                verdict.fail(
                    f"a {discount}% discount is implausible — the 'was' price "
                    f"{candidate.was_price} probably belongs to something else"
                )

    if candidate.url and retailer_host:
        host = urlparse(candidate.url).hostname
        if host and not _same_site(host, retailer_host):
            verdict.fail(f"listing URL is on {host}, not {retailer_host}")

    if not looks_like_physical_media(candidate.title, candidate.url):
        verdict.fail(
            "card names no disc format, so it is probably merchandise rather than a film "
            f"(title read: {candidate.title!r})"
        )

    return verdict


#: The page-level reason for a page with no "was" price on any card. AP1 reads a listing's
#: later pages, and treats this one reason differently there (``deals_runner``).
NO_WAS_PRICE = (
    "no card on the page has a 'was' price — the sale-price selector has "
    "probably moved, which turns a sale page into a price list"
)


def is_flat_price_offer(candidates: list[DealCandidate]) -> bool:
    """A page of different discs at one price: a flat-price sale, not a shared node — AP1.

    Arrow's "3 for £45" listing sells each disc at £18, RRP £24.99, and 101 Films' later sale
    pages are a flat £8 tier (#438). The two "same value on every card" guards refused both,
    though nothing was read twice. **What a node read twice looks like is cards that are not
    different**: one title or one link on every card. So a page passes those two guards only
    when every card has its own title and link, no two cards share either, and at least
    :data:`MIN_CARDS_FOR_POPULATION_CHECKS` of them carry a "was" price above their price. A
    page with no "was" price at all is still refused, and so is one whose cards repeat.

    *Since #443:* "at least five" became **three quarters of the cards, or five, whichever is
    fewer**. It differs only on a five-card page, which now needs four: 101 Films' last sale
    page on 23 Dec was five £8 discs, one without a "was" price, and its five were lost. A
    card without one is evidence of per-card reading, not against it.
    """
    if len(candidates) < MIN_CARDS_FOR_POPULATION_CHECKS:
        return False
    titles = [candidate.title for candidate in candidates]
    links = [candidate.url for candidate in candidates]
    if not all(titles) or not all(links):
        return False
    if len(set(titles)) != len(titles) or len(set(links)) != len(links):
        return False
    discounted = [c for c in candidates if c.discount_percent is not None]
    needed = min(MIN_CARDS_FOR_POPULATION_CHECKS, math.ceil(len(candidates) * 3 / 4))
    return len(discounted) >= needed


def check_page_shape(candidates: list[DealCandidate]) -> PageVerdict:
    """The assertion a per-result check cannot make — Batch 22's extension of #79.

    A wanted-item scrape can ask "is this the film I wanted?". A sale page cannot, so the
    evidence has to come from the population. Each of these is a real shape a broken
    selector produces, and each leaves every individual card looking entirely reasonable.
    """
    verdict = PageVerdict()

    if not candidates:
        verdict.fail("the page yielded no product cards at all")
        return verdict

    if len(candidates) < MIN_CARDS_FOR_POPULATION_CHECKS:
        # Too few to reason about. Not a failure — a small sale is a real thing — but the
        # population rules below would be superstition at this size.
        return verdict

    discounts = [candidate.discount_percent for candidate in candidates]
    present = [value for value in discounts if value is not None]
    flat = is_flat_price_offer(candidates)

    if not present:
        verdict.fail(NO_WAS_PRICE)
    elif len(set(present)) == 1 and len(present) >= MIN_CARDS_FOR_POPULATION_CHECKS and not flat:
        verdict.fail(
            f"every one of {len(present)} cards shows the same {present[0]}% discount — "
            "the 'was' selector is reading one shared node, probably a banner"
        )

    prices = [candidate.price for candidate in candidates if candidate.price is not None]
    if len(set(prices)) == 1 and len(prices) >= MIN_CARDS_FOR_POPULATION_CHECKS and not flat:
        verdict.fail(
            f"every one of {len(prices)} cards shows the same price — the price selector "
            "is reading one shared node"
        )

    titled = [candidate for candidate in candidates if candidate.title]
    if not titled:
        verdict.fail("no card on the page yielded a title")

    return verdict


@dataclass
class JudgedCards:
    """A sale page's cards after the per-card judgement, before any database work."""

    deals: list[DealCandidate] = field(default_factory=list)
    not_discounted: int = 0
    rejected: int = 0
    #: The first reason of each of the first few rejected cards.
    rejected_reasons: list[str] = field(default_factory=list)
    #: AS4: every card that passed the checks, discounted or not, for the nightly record of
    #: what each disc sold at (``sale_prices.py``). A card that fails one is left out: its price
    #: is not trusted, or it names no disc format and could never be a deal.
    priced: list[DealCandidate] = field(default_factory=list)


def judge_cards(
    candidates: list[DealCandidate],
    *,
    expected_currency: str = "GBP",
    retailer_host: str | None = None,
) -> JudgedCards:
    """Which cards on a page that passed :func:`check_page_shape` are deals.

    **A card with a price and no struck-through price is not discounted, so it is not a
    deal** (Batch 22b). A shop's sale collection is not only discounts: on 28 Sep fifteen
    of the sixteen cards on Second Sight's first sale page were at a single price. Kept,
    they would have gone into the feed with no discount and counted towards §5.9's "≥ 20
    rows" as deals they are not.

    **They are counted apart from `rejected`**, which is a card that failed a check. A
    listing at its normal price is a normal answer, and reporting it as a failure is the
    mistake #125 corrected for the price scraper.

    Neither part of that loosens a check:

    - A page on which **no** card has a `was` price is still refused whole, by
      :func:`check_page_shape`, before any card is judged. That is what a moved `was`
      selector looks like, so it still reads as broken rather than as a quiet sale.
    - A card whose `was` is **not above** its price is still rejected, because that is
      the same node read twice. Only a `was` that is absent entirely counts as undiscounted.
    - A card with **no price at all** still goes to :func:`check_deal_shape`, which rejects
      it: that is a broken read, not a listing at its normal price.
    """
    judged = JudgedCards()
    for candidate in candidates:
        verdict = check_deal_shape(
            candidate, expected_currency=expected_currency, retailer_host=retailer_host
        )
        if verdict.ok:
            judged.priced.append(candidate)
        if candidate.price is not None and candidate.was_price is None:
            judged.not_discounted += 1
            continue
        if not verdict.ok:
            judged.rejected += 1
            if len(judged.rejected_reasons) < REJECTED_REASON_EXAMPLES:
                judged.rejected_reasons.append(verdict.reasons[0])
            continue
        judged.deals.append(candidate)
    return judged


def deal_format(candidate: DealCandidate) -> str | None:
    """Which disc format a card is, by the same rule the wanted-item scrapers use."""
    return primary_format(candidate.title, candidate.url)
