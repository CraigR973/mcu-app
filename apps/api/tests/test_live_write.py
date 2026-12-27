"""AS11 (DS57-04): one audited way for a live write run by hand.

The step here exists only in this file: it clears the label of some box sets, the shape of the
first real one (AS8). Each refusal is broken in turn and must leave every row, and the audit
log, as they were. The rows are really committed, on the test database only, because the
transaction, the locks and the single commit are what is being proved.
"""

from __future__ import annotations

import asyncio
import json
import uuid
from collections.abc import AsyncIterator, Sequence
from dataclasses import dataclass, field, replace
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest
import pytest_asyncio
from fastapi import HTTPException
from sqlalchemy import delete, func, select, text, update
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, create_async_engine

from src.clock import utcnow
from src.config import Settings, settings
from src.models.admin_action import AdminAction
from src.models.box_set import BoxSet
from src.models.cinema import CinemaFilm, CinemaScreening
from src.models.collection_item import CollectionItem
from src.models.health import JobHeartbeat
from src.models.movie import Movie
from src.models.profile import Profile, UserRole
from src.models.specs_backfill import SpecLookup
from src.schemas.cinemas import ReviewDecision
from src.scripts import live_write as command
from src.services import live_write as service
from src.services.audit import record_action
from src.services.cinemas import review
from src.services.live_write import AT_APPLY, Change, Refused, Run, Step, apply, plan
from src.services.specs.backfill import forget_page_fields
from tests.conftest import DATABASE_URL
from tests.test_cinema_review import _classic
from tests.test_cinemas import NOW as CINEMA_NOW
from tests.test_cinemas import clock as clock
from tests.test_cinemas import run as run
from tests.test_collection_write_api import api_session as api_session

WORDS = "Yes, clear those three"
COMMIT = "a" * 40
MARK = "AS11 box "


@dataclass
class World:
    engine: AsyncEngine
    boxes: list[uuid.UUID]
    film: uuid.UUID
    discs: list[uuid.UUID]
    made: list[uuid.UUID] = field(default_factory=list)

    async def labels(self) -> list[str | None]:
        async with self.engine.connect() as conn:
            rows = await conn.execute(
                select(BoxSet.label).where(BoxSet.id.in_(self.boxes)).order_by(BoxSet.name)
            )
            return list(rows.scalars())

    async def audits(self) -> list[AdminAction]:
        async with AsyncSession(self.engine) as db:
            return list(
                await db.scalars(
                    select(AdminAction).where(AdminAction.target_table == service.LIVE_WRITES)
                )
            )

    async def run(self, *statements: Any) -> None:
        async with self.engine.begin() as conn:
            for statement in statements:
                await conn.execute(statement)

    async def beat(self, age: timedelta, outcome: str = "ok", failures: int = 0) -> None:
        detail = {"run": "4242", "drill": True, "failures": failures, "cadenceHours": 192}
        await self.run(
            delete(JobHeartbeat).where(JobHeartbeat.job == "backup"),
            text(
                "INSERT INTO job_heartbeats (job, beat_utc, outcome, detail) VALUES ('backup', "
                "timezone('utc', clock_timestamp()) - make_interval(secs => :age), :outcome, "
                "cast(:detail AS jsonb))"
            ).bindparams(age=age.total_seconds(), outcome=outcome, detail=json.dumps(detail)),
        )


@pytest_asyncio.fixture
async def world() -> AsyncIterator[World]:
    if not DATABASE_URL:
        pytest.skip("DATABASE_URL not set — Postgres-backed tests skipped")
    engine = create_async_engine(Settings(database_url=DATABASE_URL).database_url)
    boxes, film, discs = [uuid.uuid4() for _ in range(3)], uuid.uuid4(), [uuid.uuid4()]
    found = World(engine, boxes, film, discs)
    async with AsyncSession(engine) as db:
        db.add_all(
            [
                *(
                    BoxSet(id=box, name=f"{MARK}{n}", label=f"Label {n}", expected_count=n + 1)
                    for n, box in enumerate(boxes)
                ),
                Movie(id=film, title="AS11 film", original_title="AS11 film"),
            ]
        )
        await db.flush()
        db.add(
            CollectionItem(
                id=discs[0],
                movie_id=film,
                formats=["blu_ray"],
                release_label="Arrow",
                region_code="B",
                edition="Steelbook",
                specs_source_url="https://www.blu-ray.com/movies/AS11-Blu-ray/1/",
                specs_fetched_at_utc=datetime(2026, 12, 1),
            )
        )
        await db.commit()
    await found.beat(timedelta(hours=5, minutes=10))
    try:
        yield found
    finally:
        await found.run(
            text("SET LOCAL app.permanent_delete = 'on'"),
            delete(AdminAction).where(
                AdminAction.target_table.in_([service.LIVE_WRITES, "as11_rows"])
            ),
            delete(JobHeartbeat).where(JobHeartbeat.job == "backup"),
            delete(BoxSet).where(BoxSet.name.like(f"{MARK}%")),
            delete(CollectionItem).where(CollectionItem.movie_id == film),
            delete(Movie).where(Movie.id == film),
            delete(Profile).where(Profile.display_name.like("AS11 %")),
        )
        await engine.dispose()


def clearing(boxes: Sequence[uuid.UUID], **more: Any) -> Step:
    """The test-only step: these box sets show no label."""

    async def read(db: AsyncSession, run: Run) -> list[Change]:
        rows = await db.scalars(
            select(BoxSet).where(BoxSet.id.in_(boxes), BoxSet.label.is_not(None))
        )
        return [Change("box_sets", box.id, {"label": None}, box.name) for box in rows]

    return Step("test-only-labels", "Clear the label of box sets that disagree", read, **more)


async def go(world: World, step: Step, **changed: Any) -> service.Applied:
    """A dry run, then the write it approves, with anything ``changed`` about the approval."""
    found = await plan(world.engine, step)
    given: dict[str, Any] = {
        "expect_hash": found.hash,
        "expect_rows": len(found.rows),
        "words": WORDS,
        "commit": COMMIT,
        **changed,
    }
    return await apply(world.engine, step, **given)


async def refused(world: World, step: Step, **changed: Any) -> str:
    """The write is refused, and neither a row nor the audit log moved."""
    before = await world.labels()
    audits = len(await world.audits())
    with pytest.raises(Refused) as stopped:
        await go(world, step, **changed)
    assert await world.labels() == before
    assert len(await world.audits()) == audits
    return str(stopped.value)


# ---------------------------------------------------------------------------
# The dry run
# ---------------------------------------------------------------------------


async def test_the_dry_run_says_every_row_and_writes_nothing(world: World) -> None:
    found = await plan(world.engine, clearing(world.boxes))
    assert found.counts() == ["box sets: 3 changed"]
    assert sorted(row.label for row in found.rows) == [f"{MARK}{n}" for n in range(3)]
    assert sorted(row.before["label"] for row in found.rows) == ["Label 0", "Label 1", "Label 2"]
    assert {row.after["label"] for row in found.rows} == {None}
    assert found.backup.problem is None and found.backup.run == "4242"
    assert await world.labels() == ["Label 0", "Label 1", "Label 2"]
    assert await world.audits() == []


async def test_the_whole_dry_run_is_read_only(
    world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Not only while the step reads: Postgres holds the rest of it read-only too."""
    held: list[str] = []
    looked = service.last_backup

    async def spying(conn: Any) -> service.Backup:
        held.append(str(await conn.scalar(text("SHOW transaction_read_only"))))
        return await looked(conn)

    monkeypatch.setattr(service, "last_backup", spying)
    await plan(world.engine, clearing(world.boxes))
    assert held == ["on"]


async def test_postgres_itself_refuses_a_write_while_the_rows_are_read(world: World) -> None:
    async def writes(db: AsyncSession, run: Run) -> list[Change]:
        await db.execute(update(BoxSet).where(BoxSet.id == world.boxes[0]).values(label="x"))
        return []

    step = Step("test-only-writes", "Writes while it reads", writes)
    with pytest.raises(Refused, match="needs a `read` beside"):
        await plan(world.engine, step)
    # The live write reads the plan again inside its own, writable, transaction: still refused.
    with pytest.raises(Refused, match="needs a `read` beside"):
        await apply(world.engine, step, expect_hash="0", expect_rows=0, words=WORDS, commit=COMMIT)
    assert await world.labels() == ["Label 0", "Label 1", "Label 2"]


async def test_the_hash_is_of_rows_and_values_whatever_their_order(world: World) -> None:
    step = clearing(world.boxes)

    async def backwards(db: AsyncSession, run: Run) -> list[Change]:
        return list(reversed(await step.read(db, run)))

    first = await plan(world.engine, step)
    second = await plan(world.engine, replace(step, read=backwards))
    assert second.hash == first.hash and second.snapshot() == first.snapshot()

    async def to_another(db: AsyncSession, run: Run) -> list[Change]:
        return [replace(c, to={"label": "Arrow"}) for c in await step.read(db, run)]

    saved = [row.saved() for row in first.rows]
    assert service._digest(step.name, saved[::-1]) == service._digest(step.name, saved)

    hashes = {first.hash}
    hashes.add((await plan(world.engine, replace(step, read=to_another))).hash)  # after
    hashes.add((await plan(world.engine, clearing(world.boxes[:2]))).hash)  # rows
    hashes.add((await plan(world.engine, replace(step, name="test-only-other"))).hash)  # step
    await world.run(update(BoxSet).where(BoxSet.id == world.boxes[0]).values(label="Other"))
    hashes.add((await plan(world.engine, step)).hash)  # before
    assert len(hashes) == 5


def test_a_value_reads_the_same_from_any_driver() -> None:
    """The hash must agree between a read-only dry run on the Mac and the live container."""
    aware = datetime(2026, 12, 27, 16, 30, tzinfo=UTC)
    assert service.plain(aware) == service.plain(aware.replace(tzinfo=None))
    assert service.plain(Decimal("12.50")) == service.plain(Decimal("12.5")) == "12.5"
    assert service.plain(Decimal("1200")) == "1200"
    assert service.plain(date(2026, 12, 27)) == "2026-12-27"
    assert service.plain(UserRole.admin) == "admin"
    same = [{"b": 1, "a": (1, None)}, {"a": [1, None], "b": 1}]
    assert service._canonical(service.plain(same[0])) == service._canonical(service.plain(same[1]))
    with pytest.raises(Refused, match="bytes"):
        service.plain(b"a photo")


def test_only_the_time_of_the_run_is_left_out_of_the_hash() -> None:
    now = utcnow()
    run = Run(now, uuid.uuid4())
    assert service.plain({"atUtc": now.isoformat(), "on": now}, run) == {
        "atUtc": AT_APPLY,
        "on": AT_APPLY,
    }
    earlier = now - timedelta(hours=1)
    assert service.plain(earlier, run) == earlier.isoformat()
    assert service.plain(earlier.isoformat(), run) == earlier.isoformat()
    assert service.plain(now) == now.isoformat(), "what a row holds now is never a stamp"


# ---------------------------------------------------------------------------
# The write
# ---------------------------------------------------------------------------


async def test_the_approved_plan_is_written_once_with_one_audit_row(world: World) -> None:
    done = await go(world, clearing(world.boxes), words=f"  {WORDS} ")
    assert await world.labels() == [None, None, None]
    [entry] = await world.audits()
    assert entry.id == done.audit_id
    assert entry.action_type == "update" and entry.target_id == "test-only-labels"
    assert entry.changes == {
        "step": "test-only-labels",
        "what": "Clear the label of box sets that disagree",
        "counts": ["box sets: 3 changed"],
        "way_back": "backup run 4242, 5 h 10 min old",
        "owner_said": WORDS,
        "code_commit": COMMIT,
        "plan_sha256": done.plan.hash,
    }
    async with AsyncSession(world.engine) as db:
        actor = await db.get_one(Profile, entry.user_id)
        assert actor.role == UserRole.admin


async def test_the_audit_screen_shows_the_row_in_an_order_that_reads(world: World) -> None:
    """The screen prints a row's keys as Postgres keeps them: shortest first, then by letter."""
    await go(world, clearing(world.boxes))
    [entry] = await world.audits()
    assert list(entry.changes) == [
        "step",
        "what",
        "counts",
        "way_back",
        "owner_said",
        "code_commit",
        "plan_sha256",
    ]
    assert not any(isinstance(value, dict) for value in entry.changes.values())


async def test_a_step_may_write_through_code_that_commits_and_audits(world: World) -> None:
    async def write(db: AsyncSession, run: Run) -> None:
        for box in await db.scalars(select(BoxSet).where(BoxSet.id.in_(world.boxes))):
            box.label = None
            record_action(
                db,
                user_id=run.admin,
                action_type="update",
                target_table="as11_rows",
                target_id=box.id,
            )
            await db.commit()

    done = await go(world, clearing(world.boxes, write=write))
    assert done.changes["counts"] == ["box sets: 3 changed", "audit log: 3 by the step"]
    assert await world.labels() == [None, None, None]


async def test_rows_can_be_added_and_deleted(world: World) -> None:
    new = uuid.uuid5(uuid.NAMESPACE_URL, "as11")

    async def read(db: AsyncSession, run: Run) -> list[Change]:
        return [
            Change("box_sets", new, {"name": f"{MARK}9", "label": "New", "created_at": run.now}),
            Change("box_sets", uuid.uuid4(), {"name": f"{MARK}8", "label": "Newer"}),
            Change("box_sets", world.boxes[0], None),
        ]

    step = Step("test-only-swap", "Swap a box", read)
    first, second = await plan(world.engine, step), await plan(world.engine, step)
    assert first.hash == second.hash, "a random id and the time of the run are not in the hash"
    assert first.counts() == ["box sets: 2 added, 1 deleted"]
    await go(world, step)
    async with AsyncSession(world.engine) as db:
        names = await db.scalars(
            select(BoxSet.name).where(BoxSet.name.like(f"{MARK}%")).order_by(BoxSet.name)
        )
        assert list(names) == [f"{MARK}{n}" for n in (1, 2, 8, 9)]


# ---------------------------------------------------------------------------
# Every refusal
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("words", ["", "   ", "\n"])
async def test_no_words_from_the_owner_is_refused(world: World, words: str) -> None:
    assert "own words" in await refused(world, clearing(world.boxes), words=words)


@pytest.mark.parametrize("commit", [None, ""])
async def test_code_that_is_not_deployed_is_refused(world: World, commit: str | None) -> None:
    assert "not a deployed copy" in await refused(world, clearing(world.boxes), commit=commit)


async def test_another_count_is_refused(world: World) -> None:
    assert "3 rows, not the 4 approved" in await refused(
        world, clearing(world.boxes), expect_rows=4
    )


async def test_another_hash_is_refused(world: World) -> None:
    assert "not the one approved" in await refused(
        world, clearing(world.boxes), expect_hash="0" * 64
    )


async def test_a_row_changed_since_the_dry_run_is_refused(world: World) -> None:
    """Same rows, same count: only a value before the write differs."""
    step = clearing(world.boxes)
    found = await plan(world.engine, step)
    await world.run(update(BoxSet).where(BoxSet.id == world.boxes[1]).values(label="Typed since"))
    assert "not the one approved" in await refused(world, step, expect_hash=found.hash)


async def test_a_plan_with_nothing_in_it_is_refused(world: World) -> None:
    assert "nothing to write" in await refused(world, clearing([]))


@pytest.mark.parametrize(
    ("age", "outcome", "failures", "why"),
    [
        (timedelta(hours=24), "ok", 0, "1 day 0 h old; the limit is 24 hours"),
        (timedelta(days=6, hours=2), "ok", 0, "6 days 2 h old"),
        (timedelta(minutes=5), "failed", 1, "(run 4242) failed"),
        (timedelta(minutes=5), "failed", 0, "(run 4242) failed"),
        (timedelta(minutes=5), "ok", 1, "(run 4242) failed"),
        (timedelta(minutes=-5), "ok", 0, "dated in the future"),
    ],
)
async def test_a_backup_that_does_not_cover_the_write_is_refused(
    world: World, age: timedelta, outcome: str, failures: int, why: str
) -> None:
    await world.beat(age, outcome, failures)
    assert why in await refused(world, clearing(world.boxes))


async def test_no_backup_at_all_is_refused(world: World) -> None:
    await world.run(delete(JobHeartbeat).where(JobHeartbeat.job == "backup"))
    assert "No backup has ever been recorded" in await refused(world, clearing(world.boxes))


async def test_a_backup_just_inside_a_day_covers_it(world: World) -> None:
    await world.beat(timedelta(hours=23, minutes=50))
    done = await go(world, clearing(world.boxes))
    assert done.changes["way_back"] == "backup run 4242, 23 h 50 min old"


async def test_the_same_plan_is_never_applied_twice(world: World) -> None:
    step = clearing(world.boxes)
    done = await go(world, step)
    # Even with every row put back by other means, so the plan reads exactly as approved.
    for n, box in enumerate(world.boxes):
        await world.run(update(BoxSet).where(BoxSet.id == box).values(label=f"Label {n}"))
    assert "already applied" in await refused(world, step, expect_hash=done.plan.hash)


async def test_two_live_writes_at_once_the_second_is_refused(world: World) -> None:
    entered, release = asyncio.Event(), asyncio.Event()

    async def slow(db: AsyncSession, run: Run) -> None:
        await db.execute(update(BoxSet).where(BoxSet.id == world.boxes[0]).values(label=None))
        entered.set()
        await release.wait()

    first = asyncio.create_task(go(world, clearing(world.boxes[:1], write=slow)))
    await asyncio.wait_for(entered.wait(), 10)
    try:
        assert "Another live write is running" in await refused(world, clearing(world.boxes[1:]))
    finally:
        release.set()
    await asyncio.wait_for(first, 10)
    assert await world.labels() == [None, "Label 1", "Label 2"]


async def test_a_row_changed_while_the_write_starts_is_refused(world: World) -> None:
    """After the plan is read again somebody edits one of its rows. The rows are locked before
    the step writes, so its own code, which may be the app's, never starts."""
    started: list[Run] = []

    async def write(db: AsyncSession, run: Run) -> None:
        started.append(run)

    step = clearing(world.boxes, write=write)
    found = await plan(world.engine, step)

    async def read(db: AsyncSession, run: Run) -> Sequence[Change]:
        changes = await step.read(db, run)
        await world.run(update(BoxSet).where(BoxSet.id == world.boxes[2]).values(notes="edited"))
        return changes

    with pytest.raises(Refused, match="Something else changed these rows"):
        await apply(
            world.engine,
            replace(step, read=read),
            expect_hash=found.hash,
            expect_rows=3,
            words=WORDS,
            commit=COMMIT,
        )
    assert started == []
    assert await world.labels() == ["Label 0", "Label 1", "Label 2"]
    assert await world.audits() == []


async def test_two_admins_is_refused(world: World) -> None:
    step = clearing(world.boxes)
    found = await plan(world.engine, step)
    async with AsyncSession(world.engine) as db:
        db.add(Profile(id=uuid.uuid4(), display_name="AS11 second", role=UserRole.admin))
        await db.commit()
    with pytest.raises(Refused, match="2 active admins"):
        await apply(
            world.engine,
            step,
            expect_hash=found.hash,
            expect_rows=3,
            words=WORDS,
            commit=COMMIT,
        )
    assert await world.labels() == ["Label 0", "Label 1", "Label 2"]


async def test_a_connection_that_may_only_read_is_refused(world: World) -> None:
    """The dry run's own address, given to the live write by mistake."""
    step = clearing(world.boxes)
    found = await plan(world.engine, step)
    url = Settings(database_url=DATABASE_URL).database_url
    only_reads = create_async_engine(
        url, connect_args={"server_settings": {"default_transaction_read_only": "on"}}
    )
    try:
        assert (await plan(only_reads, step)).hash == found.hash
        with pytest.raises(Refused, match="may only read"):
            await apply(
                only_reads,
                step,
                expect_hash=found.hash,
                expect_rows=3,
                words=WORDS,
                commit=COMMIT,
            )
    finally:
        await only_reads.dispose()


async def test_what_the_app_refuses_is_a_refusal(world: World) -> None:
    async def write(db: AsyncSession, run: Run) -> None:
        await db.execute(update(BoxSet).where(BoxSet.id == world.boxes[0]).values(label=None))
        raise HTTPException(status_code=409, detail="Somebody answered it.")

    assert "Somebody answered it." in await refused(world, clearing(world.boxes, write=write))


async def test_an_error_half_way_writes_nothing(world: World) -> None:
    async def write(db: AsyncSession, run: Run) -> None:
        await db.execute(update(BoxSet).where(BoxSet.id == world.boxes[0]).values(label=None))
        await db.commit()
        raise RuntimeError("the network went")

    with pytest.raises(RuntimeError):
        await go(world, clearing(world.boxes, write=write))
    assert await world.labels() == ["Label 0", "Label 1", "Label 2"]
    assert await world.audits() == []


# ---------------------------------------------------------------------------
# It wrote the plan, and nothing else
# ---------------------------------------------------------------------------


def _writes(*statements: Any) -> service.Act:
    async def write(db: AsyncSession, run: Run) -> None:
        for statement in statements:
            await db.execute(statement)

    return write


@pytest.mark.parametrize("wrong", ["short", "value", "extra", "column", "table", "gone", "log"])
async def test_a_write_that_is_not_its_plan_is_rolled_back(world: World, wrong: str) -> None:
    first, second, third = world.boxes
    cleared = update(BoxSet).where(BoxSet.id.in_([first, second])).values(label=None)
    why, statements = {
        "short": ("reads differently", [cleared.where(BoxSet.id == first)]),
        "value": ("reads differently", [cleared.values(label="")]),
        "extra": (
            "1 unplanned rows were written",
            [cleared, update(BoxSet).where(BoxSet.id == third).values(notes="too")],
        ),
        "column": ("another column of a planned row", [cleared.values(label=None, notes="x")]),
        "table": (
            "touched movies",
            [cleared, update(Movie).where(Movie.id == world.film).values(tagline="x")],
        ),
        "gone": (
            "deleted that were not planned",
            [cleared, delete(BoxSet).where(BoxSet.id == third)],
        ),
        "log": (
            "changed the audit log",
            [cleared, update(AdminAction).values(target_id="rewritten")],
        ),
    }[wrong]
    if wrong == "log":
        async with AsyncSession(world.engine) as db:
            record_action(
                db, user_id=None, action_type="update", target_table="as11_rows", target_id="x"
            )
            await db.commit()
    step = clearing([first, second], write=_writes(*statements))
    assert why in await refused(world, step)


async def test_a_planned_delete_that_did_not_happen_is_refused(world: World) -> None:
    async def read(db: AsyncSession, run: Run) -> list[Change]:
        return [Change("box_sets", world.boxes[0], None)]

    step = Step("test-only-delete", "Delete a box", read, write=_writes())
    assert "still there" in await refused(world, step)


async def test_a_planned_new_row_that_was_not_made_is_refused(world: World) -> None:
    async def read(db: AsyncSession, run: Run) -> list[Change]:
        return [Change("box_sets", uuid.uuid4(), {"name": f"{MARK}8"})]

    step = Step("test-only-add", "Add a box", read, write=_writes())
    assert "planned new row is missing" in await refused(world, step)


async def test_a_consequence_is_allowed_only_when_the_step_names_it(world: World) -> None:
    """A disc's label is on ``collection_items``, whose trigger rewrites its film's row."""

    async def read(db: AsyncSession, run: Run) -> list[Change]:
        return [Change("collection_items", world.discs[0], {"release_label": None}, "AS11 film")]

    step = Step("test-only-disc", "Clear a disc's label", read)
    assert "touched movies" in await refused(world, step)
    done = await go(world, replace(step, also={"movies": "its derived fields, by a trigger"}))
    assert done.changes["counts"] == ["collection items: 1 changed"]


# ---------------------------------------------------------------------------
# What a step may not plan
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("change", "why"),
    [
        (Change("no_such_table", 1, {"a": 1}), "does not exist"),
        (Change("box_sets", uuid.uuid4(), {"no_such_column": 1}), "no_such_column"),
        (Change("box_sets", None, {"name": "x"}), "whole key"),
        (Change("box_set_items", uuid.uuid4(), {"disc_number": 1}), "whole key"),
        (Change("box_sets", uuid.uuid4(), None), "not there"),
        (Change("admin_actions", uuid.uuid4(), {"target_id": "x"}), "audit log"),
        (Change("refresh_tokens", uuid.uuid4(), None), "credential"),
        (Change("profiles", uuid.uuid4(), {"pin_hash": "x"}), "credential"),
        (Change("profiles", uuid.uuid4(), None), "credential"),
    ],
)
async def test_a_plan_a_step_may_not_make(world: World, change: Change, why: str) -> None:
    async def read(db: AsyncSession, run: Run) -> list[Change]:
        return [change]

    with pytest.raises(Refused, match=why):
        await plan(world.engine, Step("test-only-bad", "A bad step", read))


async def test_a_row_planned_twice_or_already_right_is_refused(world: World) -> None:
    box = world.boxes[0]

    async def twice(db: AsyncSession, run: Run) -> list[Change]:
        return [Change("box_sets", box, {"label": None}), Change("box_sets", box, {"notes": "x"})]

    async def already(db: AsyncSession, run: Run) -> list[Change]:
        return [Change("box_sets", box, {"label": "Label 0"})]

    with pytest.raises(Refused, match="twice"):
        await plan(world.engine, Step("test-only-twice", "Twice", twice))
    with pytest.raises(Refused, match="already reads"):
        await plan(world.engine, Step("test-only-already", "Already", already))


# ---------------------------------------------------------------------------
# The snapshot, and putting back
# ---------------------------------------------------------------------------


async def _saved(world: World, step: Step, path: Path) -> Path:
    command.save(path, (await plan(world.engine, step)).snapshot())
    return path


async def test_a_snapshot_stands_in_for_the_backup_and_is_on_the_audit_row(
    world: World, tmp_path: Path
) -> None:
    await world.beat(timedelta(days=3))
    step = clearing(world.boxes)
    file = await _saved(world, step, tmp_path / "labels.json")
    done = await go(world, step, snapshot=file)
    assert done.changes["way_back"] == "snapshot labels.json"
    assert done.changes["snapshot_sha256"] == service.Snapshot.read(file).sha256
    assert await world.labels() == [None, None, None]


async def test_a_snapshot_that_is_not_of_these_rows_is_refused(
    world: World, tmp_path: Path
) -> None:
    step = clearing(world.boxes)
    good = await _saved(world, step, tmp_path / "good.json")

    other = await _saved(world, clearing(world.boxes[:2]), tmp_path / "other.json")
    assert "of another plan" in await refused(world, step, snapshot=other)

    edited = tmp_path / "edited.json"
    edited.write_text(good.read_text().replace("Label 1", "Label 7"))
    assert "changed after it was saved" in await refused(world, step, snapshot=edited)

    typed = tmp_path / "typed.json"
    typed.write_text("the snapshot I took earlier")
    assert "not one a dry run saved" in await refused(world, step, snapshot=typed)

    older = tmp_path / "older.json"
    older.write_text(good.read_text().replace('"format": 1', '"format": 0'))
    assert "another format" in await refused(world, step, snapshot=older)

    assert "cannot be read" in await refused(world, step, snapshot=tmp_path / "none.json")


async def test_a_write_is_put_back_from_its_snapshot(world: World, tmp_path: Path) -> None:
    async def read(db: AsyncSession, run: Run) -> list[Change]:
        return [
            Change("box_sets", world.boxes[0], {"label": None, "deleted_at": run.now}),
            Change("box_sets", world.boxes[1], None),
        ]

    step = Step("test-only-mixed", "Trash one box and delete another", read)
    file = await _saved(world, step, tmp_path / "mixed.json")
    await go(world, step)
    assert await world.labels() == [None, "Label 2"]

    back = service.put_back(service.Snapshot.read(file))
    done = await go(world, back, words="Put them back")
    assert done.changes["step"] == "put-back-test-only-mixed"
    assert done.changes["counts"] == ["box sets: 1 added, 1 changed"]
    assert await world.labels() == ["Label 0", "Label 1", "Label 2"]
    async with AsyncSession(world.engine) as db:
        assert (await db.get_one(BoxSet, world.boxes[0])).deleted_at is None
        assert (await db.get_one(BoxSet, world.boxes[1])).expected_count == 2


async def test_putting_back_never_loses_a_later_change(world: World, tmp_path: Path) -> None:
    step = clearing(world.boxes)
    file = await _saved(world, step, tmp_path / "labels.json")
    await go(world, step)
    await world.run(update(BoxSet).where(BoxSet.id == world.boxes[1]).values(label="Typed since"))
    with pytest.raises(Refused, match="1 of the 3 rows no longer read"):
        await plan(world.engine, service.put_back(service.Snapshot.read(file)))


async def test_a_row_added_under_a_random_id_cannot_be_put_back(
    world: World, tmp_path: Path
) -> None:
    async def read(db: AsyncSession, run: Run) -> list[Change]:
        return [Change("box_sets", uuid.uuid4(), {"name": f"{MARK}8"})]

    file = await _saved(world, Step("test-only-add", "Add a box", read), tmp_path / "add.json")
    with pytest.raises(Refused, match="new id"):
        await plan(world.engine, service.put_back(service.Snapshot.read(file)))


# ---------------------------------------------------------------------------
# The app's own code as a step: the shapes AS8 and AS9 need
# ---------------------------------------------------------------------------


async def test_the_apps_own_code_is_a_step_as_it_stands(world: World) -> None:
    """AS8's shape: the app forgets a copy's page fields and puts its search back."""
    disc = world.discs[0]

    async def requeue(db: AsyncSession, run: Run) -> None:
        item = await db.get_one(CollectionItem, disc)
        await forget_page_fields(db, item, None)
        db.add(
            SpecLookup(
                id=uuid.uuid5(disc, "lookup"),
                collection_item_id=disc,
                status="needs_you",
                attempts=0,
                found_for="AS11",
                decided_utc=run.now,
            )
        )
        await db.commit()

    step = Step.through_the_app(
        "test-only-requeue",
        "Look a copy up again",
        requeue,
        also={"movies": "its derived fields, by a trigger"},
    )
    found = await plan(world.engine, step)
    assert found.counts() == ["collection items: 1 changed", "spec lookups: 1 added"]
    [item] = [row for row in found.rows if row.table == "collection_items"]
    assert item.before == {
        "release_label": "Arrow",
        "region_code": "B",
        "specs_source_url": "https://www.blu-ray.com/movies/AS11-Blu-ray/1/",
        "specs_fetched_at_utc": "2026-12-01T00:00:00",
    }
    async with AsyncSession(world.engine) as db:
        assert (await db.get_one(CollectionItem, disc)).release_label == "Arrow"
        assert await db.scalar(select(func.count()).select_from(SpecLookup)) == 0

    await go(world, step)
    async with AsyncSession(world.engine) as db:
        after = await db.get_one(CollectionItem, disc)
        assert (after.release_label, after.edition) == (None, "Steelbook")


async def test_the_apps_code_that_sends_its_own_update_needs_a_read(world: World) -> None:
    step = Step.through_the_app(
        "test-only-bulk",
        "A bulk update",
        _writes(update(BoxSet).where(BoxSet.id.in_(world.boxes)).values(label=None)),
    )
    with pytest.raises(Refused, match="needs a `read` beside"):
        await plan(world.engine, step)


async def test_a_cinema_review_decision_is_read_without_being_sent(api_session, run) -> None:
    """AS9's shape: the app's own ``review.decide``, called as it stands, twice."""
    await _classic(api_session, run)
    admin = await api_session.scalar(select(Profile.id).where(Profile.role == UserRole.admin))

    async def decide(db: AsyncSession, run: Run) -> None:
        for item in (await review.review_list(db, CINEMA_NOW)).items:
            if item.title == "Rocky":
                await review.decide(db, item.key, ReviewDecision(tmdbId=1366), run.admin, run.now)

    conn = await api_session.connection()
    step = Step.through_the_app("test-only-review", "Settle a film", decide)
    plans = [
        service.Plan(
            step,
            await service._planned(conn, step, Run(utcnow(), admin)),
            service.Backup("1", timedelta(0), None),
        )
        for _ in range(2)
    ]
    assert plans[0].hash == plans[1].hash
    assert plans[0].counts() == ["cinema films: 2 changed", "cinema screenings: 2 changed"]
    [film, _] = [row for row in plans[0].rows if row.table == "cinema_films"]
    assert film.after["identity_status"] == "verified"
    assert film.after["evidence"]["reviewed"]["atUtc"] == AT_APPLY
    api_session.expire_all()
    waiting = await api_session.scalars(select(CinemaFilm).where(CinemaFilm.title == "Rocky"))
    assert {row.identity_status for row in waiting} == {"review"}
    shown = await api_session.scalars(select(CinemaScreening.release_category))
    assert "olderFilm" not in set(shown)


# ---------------------------------------------------------------------------
# The command
# ---------------------------------------------------------------------------


@pytest.fixture
def step_file(world: World, monkeypatch: pytest.MonkeyPatch) -> str:
    """The step as a batch ships it: a module in ``src/live_steps``, found by name."""
    module = ModuleType("src.live_steps.test_only")
    module.STEP = clearing(world.boxes)  # type: ignore[attr-defined]
    monkeypatch.setitem(__import__("sys").modules, "src.live_steps.test_only", module)
    monkeypatch.setattr(
        settings, "database_url", str(Settings(database_url=DATABASE_URL).database_url)
    )
    monkeypatch.setattr(settings, "railway_git_commit_sha", COMMIT)
    return "test_only"


async def _main(*argv: str) -> int:
    return await asyncio.to_thread(command.main, list(argv))


async def test_the_command_plans_then_applies(
    world: World, step_file: str, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    file = tmp_path / "kept" / "labels.json"
    assert await _main("plan", step_file, "--out", str(file)) == 0
    said = capsys.readouterr().out
    assert "box sets: 3 changed" in said and "label: Label 0 -> nothing" in said
    assert "run 4242, 5 h 10 min old. Recent enough." in said
    assert "Nothing was written" in said
    assert file.stat().st_mode & 0o777 == 0o600
    planned = service.Snapshot.read(file).hash
    assert f"apply {step_file} --rows 3 --hash {planned}" in said
    assert await world.labels() == ["Label 0", "Label 1", "Label 2"]

    approved = ["apply", step_file, "--hash", planned, "--words", WORDS]
    assert await _main(*approved, "--rows", "2") == command.REFUSED
    refusal = capsys.readouterr().err
    assert (
        refusal == "Refused: The plan now holds 3 rows, not the 2 approved. Nothing was written.\n"
    )
    assert await world.labels() == ["Label 0", "Label 1", "Label 2"]

    assert await _main(*approved, "--rows", "3", "--snapshot", str(file)) == 0
    assert "way back: snapshot labels.json" in capsys.readouterr().out
    assert await world.labels() == [None, None, None]

    back = tmp_path / "back.json"
    assert await _main("plan", "--put-back", str(file), "--out", str(back)) == 0
    said = capsys.readouterr().out
    assert f"apply --put-back {file} --rows 3" in said and "label: nothing -> Label 0" in said


async def test_the_command_never_overwrites_a_snapshot(tmp_path: Path) -> None:
    file = tmp_path / "kept.json"
    command.save(file, b"one")
    command.save(file, b"one")
    with pytest.raises(Refused, match="another snapshot"):
        command.save(file, b"two")
    assert file.read_bytes() == b"one"


@pytest.mark.parametrize(
    ("argv", "why"),
    [
        (["plan", "no_such_step", "--out", "x"], "no step called no_such_step"),
        (["plan", "../secrets", "--out", "x"], "not the name of a module"),
        (["plan", "--out", "x"], "Give a step's name, or --put-back"),
        (["plan", "a", "--put-back", "b", "--out", "x"], "Give a step's name, or --put-back"),
    ],
)
def test_the_command_says_what_is_wrong(
    argv: list[str], why: str, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setenv("DATABASE_URL", "postgresql://nobody@localhost/none")
    assert command.main(argv) == command.REFUSED
    assert why in capsys.readouterr().err


def test_the_command_never_falls_back_on_an_env_file(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.delenv("DATABASE_URL", raising=False)
    assert command.main(["plan", "anything", "--out", "x"]) == command.REFUSED
    assert "DATABASE_URL is not set" in capsys.readouterr().err


@pytest.mark.parametrize("missing", ["--rows", "--hash", "--words"])
def test_the_approval_is_never_defaulted(missing: str, capsys: pytest.CaptureFixture[str]) -> None:
    given = {"--rows": "3", "--hash": "0", "--words": WORDS}
    argv = [part for flag, value in given.items() if flag != missing for part in (flag, value)]
    with pytest.raises(SystemExit):
        command.main(["apply", "a_step", *argv])
    assert f"required: {missing}" in capsys.readouterr().err
