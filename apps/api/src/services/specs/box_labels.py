"""The release label inside a box set — AS8 (decision 6 of `DECISIONS.md` #452, amending #406).

A disc in a box takes its film's own page for its specs (AI1), and that page is a single
release's: its label is that release's, not the box's. Inside one box the labels then disagree
(four of a Daniel Craig box under two studios), and at least one of them is wrong about the
thing on the shelf. So **discs that disagree inside one box show no label.**

The rule runs where a page's label is stored (:func:`settle_box_label`), over the whole box:

- the new label agrees with the others, or is the first: it stays;
- it disagrees: the box's labels all go, the new one's too;
- the box was cleared before: the new one goes. That needs no column of its own. A page gives a
  label nearly always (all 69 boxed discs with a page had one on 27 Dec, and 925 of the 926
  others), so a box whose paged discs carry none is one this cleared.

**A box here is a copy's grouping**, as the matcher reads one (:func:`names_a_box_set`): "The
James Bond Collection Box Set". The owned copies that share it, word for word, are its discs.

**Not covered:** a disc moved into or out of a box by hand, until a page's label is next stored
in that box; and labels that agree again after a disc leaves, which stay cleared.
"""

from __future__ import annotations

from collections.abc import Sequence

import structlog
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.collection_item import CollectionItem, owned_copy
from src.services.specs.candidates import names_a_box_set

logger = structlog.get_logger(__name__)


def labels(discs: Sequence[CollectionItem]) -> set[str]:
    return {disc.release_label for disc in discs if disc.release_label}


async def settle_box_label(db: AsyncSession, item: CollectionItem) -> None:
    """Judge the box ``item`` came in, now that its page's label is on it. Flushes; does not
    commit. A copy in no box, or with no label, changes nothing."""
    if not names_a_box_set(item.sub_category) or not item.release_label:
        return
    others = list(
        await db.scalars(
            select(CollectionItem)
            .where(
                owned_copy(),
                CollectionItem.sub_category == item.sub_category,
                CollectionItem.id != item.id,
            )
            .order_by(CollectionItem.id)
        )
    )
    theirs = labels(others)
    if theirs <= {item.release_label} and (theirs or not any(o.specs_source_url for o in others)):
        return
    for disc in (item, *others):
        disc.release_label = None
    await db.flush()
    logger.info("box_labels_cleared", box=item.sub_category, discs=1 + len(others))


async def boxes_that_disagree(db: AsyncSession) -> dict[str, list[CollectionItem]]:
    """Each box whose discs' labels disagree, and its labelled discs. Reads only."""
    labelled = await db.scalars(
        select(CollectionItem)
        .where(
            owned_copy(),
            CollectionItem.sub_category.is_not(None),
            CollectionItem.release_label.is_not(None),
        )
        .order_by(CollectionItem.sub_category, CollectionItem.id)
    )
    boxes: dict[str, list[CollectionItem]] = {}
    for disc in labelled:
        if disc.sub_category and names_a_box_set(disc.sub_category):
            boxes.setdefault(disc.sub_category, []).append(disc)
    return {box: discs for box, discs in boxes.items() if len(labels(discs)) > 1}
