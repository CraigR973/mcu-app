"""Which copies of the database are kept — Batch AS11 (DS57-05, `DECISIONS.md` #461).

Until AS11 the newest 8 were kept, whatever started them. Four of the eight held on 24 Dec had
been run by hand before a live write, so they pushed out scheduled ones: the copies reached back
23 days. Kept by kind, a run by hand can only push out another run by hand.

An artifact's name does not say its kind; the event of the run that made it does. A copy whose
kind cannot be told is kept, and named: deleting is the one thing here that cannot be undone.
Nothing outlives GitHub's own 90 days (``retention-days`` in ``backup.yml``).
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

#: How many of each kind are kept, by the event that started the run.
KEEP = {"schedule": 8, "workflow_dispatch": 3}

KINDS = {"schedule": "scheduled", "workflow_dispatch": "by hand"}


@dataclass(frozen=True)
class Copy:
    """One ``db-backup-…`` artifact, and what started the run that made it."""

    id: int
    name: str
    #: ISO 8601 in UTC, as GitHub gives it, so it sorts as text.
    created: str
    run: str
    #: The run's event, or ``None`` when GitHub did not say.
    event: str | None

    @property
    def kind(self) -> str:
        return KINDS.get(self.event or "", "of a kind that could not be told")


@dataclass(frozen=True)
class Verdict:
    delete: tuple[Copy, ...]
    unknown: tuple[Copy, ...]
    #: Why nothing may be deleted this time, or ``None``.
    held: str | None = None


def to_delete(copies: Sequence[Copy], this_run: str) -> Verdict:
    """The copies past the newest :data:`KEEP` of their kind. The run's own is never one.

    A list without the copy this run has just stored is not the whole list, so nothing is
    deleted on its word: an empty one is that case too.
    """
    unknown = tuple(copy for copy in copies if copy.event not in KEEP)
    if not any(copy.run == this_run for copy in copies):
        return Verdict((), unknown, "the list does not hold the copy this run has just stored")
    gone: list[Copy] = []
    for event, limit in KEEP.items():
        ranked = sorted(
            (copy for copy in copies if copy.event == event),
            key=lambda copy: (copy.run == this_run, copy.created, copy.id),
            reverse=True,
        )
        gone += ranked[limit:]
    return Verdict(tuple(sorted(gone, key=lambda copy: copy.created)), unknown)
