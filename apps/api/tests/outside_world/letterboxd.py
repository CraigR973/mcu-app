"""letterboxd.com — a person's public diary feed, read by the weekly sync and Sync now (AS5).

Answers a diary with nothing in it unless a case says otherwise, which is what Letterboxd sends
for a private diary, a name nobody has, or a diary with nothing logged yet (AS5, UX62-05)::

    {"letterboxd": {"diaries": {"robin_watches": [{"viewing": 9000001, "title": "Heat",
                                                   "year": 1995, "watched": "2026-12-20",
                                                   "tmdb": 949, "rating": 4.0}]}}}
"""

from __future__ import annotations

from typing import Any
from xml.sax.saxutils import escape

import httpx

HOSTS = ("letterboxd.com",)


def _item(entry: dict[str, Any]) -> str:
    title = escape(str(entry["title"]))
    year = entry.get("year")
    parts = [
        f"<guid>letterboxd-watch-{entry['viewing']}</guid>",
        f"<title>{title}{f', {year}' if year else ''}</title>",
        f"<letterboxd:filmTitle>{title}</letterboxd:filmTitle>",
        f"<letterboxd:watchedDate>{entry['watched']}</letterboxd:watchedDate>",
    ]
    if year:
        parts.append(f"<letterboxd:filmYear>{year}</letterboxd:filmYear>")
    if entry.get("tmdb"):
        parts.append(f"<tmdb:movieId>{entry['tmdb']}</tmdb:movieId>")
    if entry.get("rating") is not None:
        parts.append(f"<letterboxd:memberRating>{entry['rating']}</letterboxd:memberRating>")
    return f"<item>{''.join(parts)}</item>"


def handle(request: httpx.Request, world: Any) -> httpx.Response:
    segments = [part for part in request.url.path.split("/") if part]
    if len(segments) != 2 or segments[1] != "rss":
        return httpx.Response(404)
    diaries = world.scenario().get("letterboxd", {}).get("diaries", {})
    items = "".join(_item(entry) for entry in diaries.get(segments[0], []))
    body = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<rss version="2.0" xmlns:letterboxd="https://letterboxd.com" '
        'xmlns:tmdb="https://themoviedb.org">'
        f"<channel><title>Letterboxd - {escape(segments[0])}</title>{items}</channel></rss>"
    )
    return httpx.Response(200, text=body, headers={"Content-Type": "application/rss+xml"})
