"""Member responses hide financial details outside the collection price views.

Members read the stored figures on copies and the collection summary via dedicated response
fields. The full valuation detail, listing prices, want limits, deals and spending chart remain
outside that access. Two layers enforce the boundary:

- **Whole pages of money are full access** at their routes: the collection's value, deals, eBay,
  the exports and the retailers. A member is refused them like any other full-access call.
- **Money inside a page a member may read is taken out here**, as the answer leaves the API. A
  signed-in member is marked on the request by ``get_current_user``, and this middleware empties
  the fields named in :data:`MEMBER_HIDDEN_KEYS` from that person's JSON answers, at any depth:
  a list becomes ``[]``, a count ``0``, anything else ``null``, so every answer still parses.

``tests/test_member_view.py`` plants a sentinel price, value, limit and deal, walks every read
route a member may call, and fails if any of them appears, or if a read route is missing from its
map, so a new route is considered rather than assumed.
"""

from __future__ import annotations

import json
from typing import Any

from starlette.types import ASGIApp, Message, Receive, Scope, Send

#: Fields a member's answers never carry. Each is money in every answer that has it.
MEMBER_HIDDEN_KEYS = frozenset(
    {
        "purchasePrice",  # what a copy cost
        "listingPrice",  # what a copy is listed for
        "valuation",  # what a copy is worth
        "maxPrice",  # a want's price limit
        "shopPrices",  # the shops' prices for a want
        "mostValuable",  # Home's most valuable discs
        "spendOverTime",  # Home's spending chart
        "itemsWithPrice",  # how many copies have a price
        "deals",  # the deals count on the navigation
    }
)

#: The request state key ``get_current_user`` sets for a member.
MEMBER_VIEW = "member_view"


def emptied(value: Any) -> Any:
    """What a hidden field becomes: still the shape the web parses, with nothing in it."""
    if isinstance(value, list):
        return []
    if isinstance(value, int | float) and not isinstance(value, bool):
        return 0
    return None


def redact(data: Any) -> Any:
    """``data`` with every hidden field emptied, at any depth."""
    if isinstance(data, dict):
        return {
            key: emptied(value) if key in MEMBER_HIDDEN_KEYS else redact(value)
            for key, value in data.items()
        }
    if isinstance(data, list):
        return [redact(item) for item in data]
    return data


_HIDDEN_KEYS_AS_JSON = tuple(json.dumps(key).encode("utf-8") for key in MEMBER_HIDDEN_KEYS)


def _names_a_hidden_key(raw: bytes) -> bool:
    """Whether ``raw`` could hold a hidden field: every one is written as its quoted name.

    A cheap byte search, so the Archive's 875 kB list, which has none, is not parsed and
    rewritten for a member. A quoted name inside a string value only costs a needless parse.
    """
    return any(key in raw for key in _HIDDEN_KEYS_AS_JSON)


class MemberMoneyFilter:
    """Empties the hidden fields from a member's JSON answers; anyone else's pass untouched.

    Pure ASGI, inside GZip, so it reads the answer before it is compressed. Streams
    (``text/event-stream``) pass untouched: the assistant keeps money out of its own tools for a
    member (``services/ai/tools.py``), and the movie night's stream carries none.
    """

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        held: Message | None = None
        chunks: list[bytes] = []

        async def filtered(message: Message) -> None:
            nonlocal held
            if message["type"] == "http.response.start":
                state = scope.get("state") or {}
                headers = {key.lower(): value for key, value in message.get("headers", [])}
                is_json = headers.get(b"content-type", b"").startswith(b"application/json")
                if state.get(MEMBER_VIEW) and is_json:
                    held = message
                    return
                await send(message)
                return
            if message["type"] == "http.response.body" and held is not None:
                chunks.append(message.get("body", b""))
                if message.get("more_body", False):
                    return
                raw = b"".join(chunks)
                if not _names_a_hidden_key(raw):
                    # Nothing to take out (or a HEAD's empty body): sent exactly as written.
                    await send(held)
                    await send({"type": "http.response.body", "body": raw})
                    return
                body = json.dumps(
                    redact(json.loads(raw)),
                    ensure_ascii=False,
                    allow_nan=False,
                    separators=(",", ":"),
                ).encode("utf-8")
                sent_headers = [
                    (key, value)
                    for key, value in held.get("headers", [])
                    if key.lower() != b"content-length"
                ]
                sent_headers.append((b"content-length", str(len(body)).encode("latin-1")))
                await send({**held, "headers": sent_headers})
                await send({"type": "http.response.body", "body": body})
                return
            await send(message)

        await self.app(scope, receive, filtered)
