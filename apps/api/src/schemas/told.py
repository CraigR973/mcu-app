"""What became of asking somebody, on a movie night and on a cinema trip — AL3 (#422)."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel

from src.schemas.wire import UtcDatetime

#: ``told``: it reached a phone. ``held``: it goes out once their quiet hours end, or with their
#: once-a-day round-up. ``notTold``: nothing has reached them.
ToldState = Literal["told", "held", "notTold"]
#: Why it is held (``quietHours``, ``dailyRoundUp``) or has not reached them. ``quietHours`` with
#: ``notTold`` is something said for tonight that they would have heard tomorrow (AL4, #422).
#: ``cannotReach`` is every other reason, a paused account among them, which is not the others'
#: business.
WhyNotTold = Literal[
    "quietHours", "dailyRoundUp", "noPhone", "switchedOff", "cannotReach", "waiting"
]


class Told(BaseModel):
    state: ToldState
    #: When it reached a phone, or the soonest it can go out; null when not told.
    at: UtcDatetime | None = None
    #: Null once told.
    why: WhyNotTold | None = None
