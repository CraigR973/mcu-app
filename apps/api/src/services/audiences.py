"""Who is told what (AJ2, #411): the people a push concerns, and nobody else.

With two people every push went to "the other one". With members, each kind of push has its
audience, decided here so the senders cannot disagree:

- **A request to borrow** goes to the people who keep the shelves, never the one asking.
- **An overdue loan** goes to the people who keep the shelves and the borrower.
- **Market alerts** (price drops, deals, sale seasons, discs about to go on sale) go to full
  access only.
- **A disc added** goes to the admins (AJ1, ``services/collection_additions.py``).

The keepers are the admins and anyone with ``keeps_shelves`` (AJ1): a stored flag, never a role
alone, and never a member.
"""

from __future__ import annotations

import uuid

from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.notification import NotificationCategory
from src.models.profile import FULL_ACCESS_ROLES, Profile, UserRole


def keeps_the_shelves(person: Profile) -> bool:
    """The people who keep the shelves: the admins, and anyone with ``keeps_shelves``.

    AJ1 (#411) put this on a stored flag, set for Mark by migration 085, where #306 matched
    Mark's id. Never by role alone, so a later full-access person is given no shelf jobs
    unless the admin says so, and never a member: a check holds that.
    """
    return person.role == UserRole.admin or person.keeps_shelves


def puts_discs_back(keepers: list[Profile]) -> Profile | None:
    """Whoever puts discs back (AF1, #372): a keeper who is not an admin (Mark), or ``None``,
    and then each keeper's own are theirs, as before."""
    return next((k for k in keepers if k.keeps_shelves and k.role != UserRole.admin), None)


async def shelf_keepers(db: AsyncSession) -> list[Profile]:
    """The active people who keep the shelves, by name: whom AE8 shares Needs you between."""
    return list(
        (
            await db.scalars(
                select(Profile)
                .where(
                    Profile.is_active.is_(True),
                    Profile.deleted_at.is_(None),
                    or_(Profile.role == UserRole.admin, Profile.keeps_shelves.is_(True)),
                )
                .order_by(Profile.display_name, Profile.id)
            )
        ).all()
    )


async def full_access_people(db: AsyncSession) -> list[Profile]:
    """The active people with full access: who hears about money."""
    return list(
        (
            await db.scalars(
                select(Profile)
                .where(
                    Profile.is_active.is_(True),
                    Profile.deleted_at.is_(None),
                    Profile.role.in_(FULL_ACCESS_ROLES),
                )
                .order_by(Profile.display_name, Profile.id)
            )
        ).all()
    )


async def borrow_request_audience(db: AsyncSession, asker: uuid.UUID) -> list[uuid.UUID]:
    """Who hears that someone asked to borrow a disc: the keepers, never the asker."""
    return [keeper.id for keeper in await shelf_keepers(db) if keeper.id != asker]


async def overdue_audience(db: AsyncSession, borrower: uuid.UUID | None) -> list[Profile]:
    """Who hears that a loan is overdue: the keepers, and the borrower when they use the app."""
    people = await shelf_keepers(db)
    if borrower is not None and all(person.id != borrower for person in people):
        found = await db.scalar(
            select(Profile).where(
                Profile.id == borrower,
                Profile.is_active.is_(True),
                Profile.deleted_at.is_(None),
            )
        )
        if found is not None:
            people.append(found)
    return people


#: What only full access is sent: money, which a member never sees.
MONEY_CATEGORIES = (
    NotificationCategory.deals,
    NotificationCategory.sale_events,
    NotificationCategory.releases,
)


def categories_for(person: Profile) -> list[str]:
    """The pushes ``person`` can be sent, so their settings offer only those switches.

    Everyone: loans (a keeper's requests and overdue loans, a borrower's own overdue loan), movie
    nights and cinema trips, the cinema digest and the morning Needs you summary (AQ1). Full
    access adds money; an admin adds discs added (AJ1). ``attention`` has no switch, by design
    (Batch X2).
    """
    receives = [
        NotificationCategory.loans,
        NotificationCategory.movie_night,
        NotificationCategory.cinemas,
        NotificationCategory.daily_reminder,
    ]
    if person.role in FULL_ACCESS_ROLES:
        receives += MONEY_CATEGORIES
    if person.role == UserRole.admin:
        receives.append(NotificationCategory.collection_additions)
    order = list(NotificationCategory)
    return [category.value for category in sorted(receives, key=order.index)]
