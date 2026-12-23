"""101 Films' pictures, its "(BLU)" and "(Dual Format)" titles, and a five-card last page (#443).

**What this proves**, over the 101 Films, Arrow and Second Sight pages captured on 22 Dec
(AP1's fixtures): every 101 Films card now carries its own picture, a lazy-loaded address with
its ``{width}`` filled in, though the picture sits beside the card's text block rather than
inside it; a picture is never borrowed from another card; Arrow's and Second Sight's pictures
are as before; "(BLU)" and "(Dual Format)" name a Blu-ray, while a bare "Blu" does not make
merchandise a disc; and a five-card page of different discs at one price, four of them with a
"was" price, is a sale, while the old threshold holds on every larger page.

**What it does not:** the shop's live page. The first real check after the merge does that.
"""

from __future__ import annotations

from decimal import Decimal
from pathlib import Path
from typing import Any

import pytest

from src.services.scraping.builtins import applied_scraper_config
from src.services.scraping.deals import (
    MIN_CARDS_FOR_POPULATION_CHECKS,
    DealCandidate,
    check_page_shape,
    extract_deals,
    is_flat_price_offer,
)
from src.services.scraping.extract import looks_like_physical_media, primary_format

FIXTURES = Path(__file__).parent / "fixtures"
SALE = "https://101-films-store.com/collections/sale"


def _config(name: str) -> dict[str, Any]:
    config = applied_scraper_config(name)
    assert config is not None
    return config


def _read(fixture: str, shop: str, url: str) -> list[DealCandidate]:
    html = (FIXTURES / fixture).read_text(encoding="utf-8")
    return extract_deals(html, _config(shop), page_url=url)


# ---------------------------------------------------------------------------
# Pictures
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("fixture", "url"),
    [("101films_sale_page1.html", SALE), ("101films_sale_page2.html", f"{SALE}?page=2")],
)
def test_every_101_films_card_has_its_own_picture(fixture: str, url: str) -> None:
    """On 23 Dec all 140 of its deals had none: the picture is beside the card's text."""
    cards = _read(fixture, "101 Films", url)
    pictures = [card.image_url for card in cards]

    assert len(cards) == 50
    assert all(pictures)
    assert len(set(pictures)) == len(cards)  # each card its own, none borrowed
    for picture in pictures:
        assert picture is not None
        assert picture.startswith("https://101-films-store.com/cdn/shop/")
        assert "{width}" not in picture
        assert "_600x." in picture


def test_a_101_films_cards_picture_is_the_one_in_its_own_tile() -> None:
    """The first card is the Dollman box set, and so is its picture."""
    first = _read("101films_sale_page1.html", "101 Films", SALE)[0]

    assert first.title is not None and "Dollman" in first.title
    assert first.image_url is not None and "Dollman" in first.image_url


def test_a_picture_is_never_taken_from_the_grid() -> None:
    """A card with no picture of its own, in a grid of two, gets none rather than its
    neighbour's: the first ancestor holding two cards stops the search."""
    html = """
    <div class="grid">
      <div class="tile"><img src="/a.jpg"><div class="card">
        <a class="t" href="/p/a">Film A (Blu-ray)</a><span class="p">£8</span></div></div>
      <div class="card"><a class="t" href="/p/b">Film B (Blu-ray)</a><span class="p">£8</span></div>
    </div>
    """
    config = {"item": ".card", "title": ".t", "price": ".p", "url": ".t", "image": "img"}
    first, second = extract_deals(html, config, page_url="https://shop.example/sale")

    assert first.image_url == "https://shop.example/a.jpg"
    assert second.image_url is None


def test_a_placeholder_src_gives_way_to_the_lazy_loaded_address() -> None:
    html = """
    <div class="card">
      <img src="data:image/gif;base64,R0lGOD" data-src="//cdn.example/x_{width}x.jpg">
      <a class="t" href="/p/x">Film X (Blu-ray)</a><span class="p">£8</span></div>
    <div class="card"><img srcset="//cdn.example/y_300.jpg 300w, //cdn.example/y_600.jpg 600w">
      <a class="t" href="/p/y">Film Y (Blu-ray)</a><span class="p">£8</span></div>
    """
    config = {"item": ".card", "title": ".t", "price": ".p", "url": ".t", "image": "img"}
    x, y = extract_deals(html, config, page_url="https://shop.example/sale")

    assert x.image_url == "https://cdn.example/x_600x.jpg"
    assert y.image_url == "https://cdn.example/y_300.jpg"


@pytest.mark.parametrize(
    ("fixture", "shop", "url"),
    [
        (
            "arrow_multibuy_bluray_page1.html",
            "Arrow Video",
            "https://www.arrowfilms.com/c/offers/multibuy/blu-ray/",
        ),
        (
            "secondsight_sale_page5.html",
            "Second Sight",
            "https://secondsightfilms.co.uk/collections/sale?page=5",
        ),
    ],
)
def test_arrow_and_second_sight_pictures_are_as_before(fixture: str, shop: str, url: str) -> None:
    cards = _read(fixture, shop, url)
    pictures = [card.image_url for card in cards]

    assert cards and all(pictures)
    assert len(set(pictures)) == len(cards)


# ---------------------------------------------------------------------------
# "(BLU)" and "(Dual Format)"
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "title",
    [
        "Left Behind: Rise Of The Antichrist (2023) (BLU)",
        "Nightmares (1983) (Dual Format)",
        "Class of 1984 (1982) (Limited Edition) (Dual Format)",
        "Something [BLU]",
        "Something (Dual-Format)",
    ],
)
def test_101_films_ways_of_writing_a_blu_ray_name_a_disc(title: str) -> None:
    """7 of its cards were refused as merchandise on 23 Dec for these."""
    assert looks_like_physical_media(title, None)
    assert primary_format(title) == "blu_ray"


@pytest.mark.parametrize("title", ["Blu Dragon T-Shirt", "Blue Velvet Poster", "Jaws Beach Towel"])
def test_a_bare_blu_does_not_make_merchandise_a_disc(title: str) -> None:
    assert not looks_like_physical_media(title, None)
    assert primary_format(title) is None


def test_a_4k_dual_format_pack_is_still_a_4k() -> None:
    assert primary_format("Trancers (1984) (4K UHD) (Dual Format)") == "4k_uhd"


# ---------------------------------------------------------------------------
# A five-card last page
# ---------------------------------------------------------------------------


def _card(index: int, *, was: str | None) -> DealCandidate:
    return DealCandidate(
        title=f"Film {index} (Blu-ray)",
        price=Decimal("8.00"),
        was_price=Decimal(was) if was is not None else None,
        currency="GBP",
        url=f"https://101-films-store.com/products/film-{index}",
        raw_price_text="£8.00",
        raw_was_text=f"£{was}" if was else None,
    )


def test_five_discs_at_one_price_four_with_a_was_price_are_a_sale() -> None:
    """101 Films' page 4 on 23 Dec: refused, and its five discs lost."""
    cards = [_card(i, was="17.00" if i < 4 else None) for i in range(5)]

    assert is_flat_price_offer(cards)
    assert check_page_shape(cards).ok


def test_five_discs_three_with_a_was_price_are_still_refused() -> None:
    cards = [_card(i, was="17.00" if i < 3 else None) for i in range(5)]

    assert not is_flat_price_offer(cards)
    assert not check_page_shape(cards).ok


@pytest.mark.parametrize("size", [6, 10, 50])
def test_larger_pages_still_need_five_was_prices(size: int) -> None:
    """The change is the five-card page only: everywhere else the old threshold holds."""
    short = [
        _card(i, was="17.00" if i < MIN_CARDS_FOR_POPULATION_CHECKS - 1 else None)
        for i in range(size)
    ]
    enough = [
        _card(i, was="17.00" if i < MIN_CARDS_FOR_POPULATION_CHECKS else None) for i in range(size)
    ]

    assert not is_flat_price_offer(short)
    assert is_flat_price_offer(enough)
