"""Ids for test rows that sit under a unique index: never the same one twice in a run.

A random id can repeat. `test_deal_pushes` drew film ids from 99,999 and now and then gave two
films in one test the same one, which `uq_movies_tmdb_id` refused: a red run that said nothing
about the code.
"""

from __future__ import annotations

from itertools import count

#: Above every id written out in a test, and inside Postgres's INTEGER, which ends at
#: 2,147,483,647.
_blocks = count(2_000_000_000, 1_000)


def unique_id() -> int:
    """An id no other call returns. The 999 after it are the caller's too, for `base + 1`."""
    return next(_blocks)
