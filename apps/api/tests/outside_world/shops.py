"""The shops the app reads for prices (Zavvi, Arrow and the rest of the built-in list).

Every host in ``services/scraping/builtins.py`` is answered, so a scrape cannot reach a real
shop. A search page lists what the scenario says that shop has for what was asked, in the
markup the verified configs read::

    {"shops": {"www.zavvi.com": [{"match": "midnight ferry", "title": "Midnight Ferry Blu-ray",
                                   "price": "8.99"}]}}

A shop with nothing for the query answers a plain "no results" page, as a real one does.

**A sale page** (AS3): any page that is not a search, on a shop the scenario gives ``sales``,
lists those cards in the same product-card markup with the RRP span and picture the sale
configs read (Zavvi's and Arrow's); every other shop's sale page has no cards::

    {"sales": {"www.zavvi.com": [{"title": "Harbour Lights (1961) Blu-ray", "price": "12.00",
                                  "was": "24.99", "image": "/images/harbour-lights.jpg"}]}}
"""

from __future__ import annotations

import html
import re
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

import httpx

_BUILTINS = Path(__file__).resolve().parents[2] / "src" / "services" / "scraping" / "builtins.py"


def _shop_hosts() -> tuple[str, ...]:
    text = _BUILTINS.read_text()
    found = re.findall(r'"(?:search|url|base)":\s*"https?://([^/"]+)', text)
    # Blu-ray.com is a shop in this list and a page source elsewhere; it has its own module.
    return tuple(sorted({host for host in found if host != "www.blu-ray.com"}))


HOSTS = _shop_hosts()


def _card(title: str, price: str, path: str) -> str:
    return (
        '<div class="product-card" data-testid="product-item">'
        f'<a data-testid="product-title" href="{html.escape(path)}">{html.escape(title)}</a>'
        '<div data-testid="product-price">'
        f'<p class="text-md font-bold">£{html.escape(price)}</p></div>'
        "</div>"
    )


def _sale_card(rule: dict[str, Any]) -> str:
    path = rule.get("path", "/p/" + re.sub(r"\W+", "-", rule["title"].lower()) + "/1/")
    image = f'<img src="{html.escape(rule["image"])}" alt="">' if rule.get("image") else ""
    return (
        '<div class="product-card" data-testid="product-item">'
        f"{image}"
        f'<a data-testid="product-title" href="{html.escape(path)}">'
        f"{html.escape(rule['title'])}</a>"
        '<div data-testid="product-price">'
        f'<p class="text-md font-bold">£{html.escape(str(rule["price"]))}</p></div>'
        f'<span data-product-price="rrp">RRP: £{html.escape(str(rule["was"]))}</span>'
        "</div>"
    )


def handle(request: httpx.Request, world: Any) -> httpx.Response:
    host = request.url.host
    sales = world.scenario().get("sales", {}).get(host)
    # Every built-in search address has "search" in its path, except Amazon's "/s".
    path = urlsplit(str(request.url)).path
    searching = "search" in path or path == "/s"
    if sales and not searching:
        cards = "".join(_sale_card(rule) for rule in sales)
        body = f"<html><body><main>{cards}</main></body></html>"
        return httpx.Response(200, text=body, headers={"content-type": "text/html; charset=utf-8"})
    scenario = world.scenario().get("shops", {})
    query = " ".join(request.url.params.values()).lower()
    if not query and "search" in urlsplit(str(request.url)).path:
        query = request.url.path.lower()
    rules = [r for r in scenario.get(host, []) if r["match"].lower() in query]
    if not rules:
        body = "<html><body><main><p>No results found.</p></main></body></html>"
    else:
        cards = "".join(
            _card(
                r["title"],
                str(r["price"]),
                r.get("path", "/p/blu-ray/" + re.sub(r"\W+", "-", r["title"].lower()) + "/1/"),
            )
            for r in rules
        )
        body = f"<html><body><main>{cards}</main></body></html>"
    return httpx.Response(200, text=body, headers={"content-type": "text/html; charset=utf-8"})
