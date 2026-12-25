"""The People screen's wire shapes (AJ3, #411). camelCase, no envelope (#6)."""

from __future__ import annotations

import uuid
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field

from src.models.profile import DISPLAY_NAME_MAX_LENGTH
from src.schemas.wire import UtcDatetime

#: ``admin`` is shown and never changed here; ``full`` is the ``viewer`` role, as Mark has.
PersonAccess = Literal["admin", "full", "member"]
#: ``waiting``: added, with no PIN yet, so not yet able to sign in.
PersonState = Literal["active", "paused", "waiting"]


class AssistantLimits(BaseModel):
    dailyMessageCap: int = Field(ge=0)
    #: Two decimal places, as a string, as the assistant's own settings send it.
    dailyCostCapUsd: str


class PersonRow(BaseModel):
    id: uuid.UUID
    displayName: str
    access: PersonAccess
    state: PersonState
    keepsShelves: bool
    lastSignInUtc: UtcDatetime | None
    #: The admin reading the list. The screen offers nothing on this row, nor on any admin's.
    isYou: bool
    #: When a live setup link stops working. Never the link: it is shown once, when issued.
    setupLinkExpiresUtc: UtcDatetime | None
    #: A member's assistant limits, which the admin sets. ``None`` for anyone else, who sets
    #: their own.
    assistantLimits: AssistantLimits | None
    #: AS5 (UX62-05): when a sync of their Letterboxd username last read no diary entries at
    #: all, so the admin can ask them to check it; null otherwise. Never the username itself.
    letterboxdReadNothingUtc: UtcDatetime | None = None


class PeopleResponse(BaseModel):
    items: list[PersonRow]
    #: The most a member's limits may be set to: the house maximum.
    houseMaximum: AssistantLimits


class AddPersonRequest(BaseModel):
    displayName: str = Field(min_length=1, max_length=DISPLAY_NAME_MAX_LENGTH)
    access: Literal["full", "member"]


class ChangePersonRequest(BaseModel):
    """Partial: what is left out stays as it is."""

    access: Literal["full", "member"] | None = None
    keepsShelves: bool | None = None


class AssistantLimitsRequest(BaseModel):
    """A member's limits, within the house maximum (``services/ai/caps.py``)."""

    dailyMessageCap: int | None = Field(default=None, ge=0, le=200)
    dailyCostCapUsd: Decimal | None = Field(
        default=None, gt=0, le=Decimal("10.00"), max_digits=6, decimal_places=2
    )


class SetupLinkIssuedResponse(BaseModel):
    """A new link, shown once. The web builds ``/setup#<setupToken>`` from it."""

    person: PersonRow
    setupToken: str
    expiresUtc: UtcDatetime


#: AS6 (PV59-03): what "Remove and erase" does to a table's rows. ``deleted``: gone;
#: ``reassigned``: a collection question moved to the admin; ``renamed``: their name replaced
#: where it was kept as text; ``unlinked``: kept, without them.
EraseEffect = Literal["deleted", "reassigned", "renamed", "unlinked"]


class EraseLine(BaseModel):
    #: The table, as the audit row names it.
    table: str
    effect: EraseEffect
    count: int = Field(ge=0)
    #: Of the rows deleted, those that were someone else's: a reply to a trip they proposed.
    others: int = Field(ge=0)
    #: How the screen says it: "watches", "diary questions"…
    label: str


class ErasePlanResponse(BaseModel):
    """The dry run (AS6): counts per table, and what stops the erase. Reads only."""

    personId: uuid.UUID
    displayName: str
    access: PersonAccess
    lines: list[EraseLine]
    total: int = Field(ge=0)
    #: Why it cannot run yet, as the screen says it; empty when it can.
    blockers: list[str]
    #: The counts in a few characters: the erase refuses when they have changed since.
    fingerprint: str


class EraseRequest(BaseModel):
    #: Their name, typed: the screen asks for it before the button works.
    confirmName: str = Field(min_length=1, max_length=DISPLAY_NAME_MAX_LENGTH)
    #: The dry run's fingerprint, so the erase does exactly what the admin was shown.
    fingerprint: str = Field(min_length=16, max_length=16)


class ErasedResponse(BaseModel):
    """What the erase did, as the audit row records it, never their name."""

    personId: uuid.UUID
    access: PersonAccess
    lines: list[EraseLine]
    total: int = Field(ge=0)
