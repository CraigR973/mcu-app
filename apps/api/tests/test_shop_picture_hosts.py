"""Every shop with a sale page has had its pictures decided in the web app's security header."""

import json
from pathlib import Path
from urllib.parse import urlsplit

from src.services.scraping.builtins import BUILT_IN_SCRAPERS

VERCEL = Path(__file__).resolve().parents[3] / "vercel.json"

#: Sale shops whose pictures the header does not allow yet: allowing one is the owner's call.
NOT_ALLOWED = {
    "secondsightfilms.co.uk",
    "www.powerhousefilms.co.uk",
    "www.zavvi.com",
}


def _image_sources() -> list[str]:
    headers = json.loads(VERCEL.read_text())["headers"]
    policy = next(
        header["value"]
        for entry in headers
        for header in entry["headers"]
        if header["key"] == "Content-Security-Policy"
    )
    rule = next(part.split() for part in policy.split(";") if part.split()[0] == "img-src")
    return rule[1:]


def test_every_sale_shop_is_allowed_or_listed_as_not() -> None:
    shops = {
        urlsplit(shop["base"]).netloc for shop in BUILT_IN_SCRAPERS.values() if "deals" in shop
    }
    allowed = {urlsplit(source).netloc for source in _image_sources() if "//" in source}
    assert shops - allowed == NOT_ALLOWED
    assert allowed - shops == {"image.tmdb.org"}
