"""One module a live write a batch needs run by hand — AS11 (`DECISIONS.md` #461).

Each module here defines ``STEP``, a :class:`src.services.live_write.Step`, and is run by its
file's name with ``python -m src.scripts.live_write``. Nothing else needs to know of it: no list,
no change to the wrapper. A step opens no database connection of its own (a test fails one that
does) and sends nothing outside, since a refused write must leave no trace. The procedure is
``docs/agent-commands/live-write.md``.
"""
