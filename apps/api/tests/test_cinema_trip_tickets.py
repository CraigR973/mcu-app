"""AN1 (#430): tickets booked on a cinema trip.

The same world as AC5's tests (`test_cinema_trips.py`): real Postgres, the clock at 08:00 GMT on
Mon 9 Nov 2026, Wild Horse Nine at ODEON Glasgow Quay that evening at 20:10 and at Cineworld
Glasgow Silverburn on Tue 10 Nov at 20:00. Each request acts as one person; every push is read
back from the outbox.
"""

from __future__ import annotations

import uuid
from datetime import timedelta
from typing import Any

import pytest
from httpx import Response
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncSession

from src.models.cinema_trip import CinemaTripTicket
from src.models.profile import Profile
from src.routers import cinema_trips as trips_router
from src.services import reminders
from src.services.cinema_trips import trips as trip_service
from src.services.notifications import get_or_create_preferences
from tests.test_cinema_trips import (
    LINE,
    NOW,
    Call,
    Programme,
    _migration,
    _run,
    answer,
    outbox,
    propose,
)
from tests.test_cinema_trips import alex as alex
from tests.test_cinema_trips import as_ as as_
from tests.test_cinema_trips import clock as clock
from tests.test_cinema_trips import craig as craig
from tests.test_cinema_trips import db as db
from tests.test_cinema_trips import mark as mark
from tests.test_cinema_trips import programme as programme
from tests.test_cinema_trips import pushes as pushes
from tests.test_cinema_trips import sam as sam


async def book(
    as_: Call, who: Profile, trip: dict[str, Any], *, everyone: bool, revision: int | None = None
) -> Response:
    return await as_(
        who,
        "post",
        f"/cinema-trips/{trip['id']}/tickets",
        {"revision": revision or trip["revision"], "forEveryone": everyone},
    )


async def undo(
    as_: Call, who: Profile, trip: dict[str, Any], answer_id: str, *, revision: int | None = None
) -> Response:
    return await as_(
        who,
        "post",
        f"/cinema-trips/{trip['id']}/tickets/undo",
        {"revision": revision or trip["revision"], "answerId": answer_id},
    )


def holders(trip: dict[str, Any], *, current: bool = True) -> list[str]:
    return sorted(t["profileId"] for t in trip["tickets"] if t["current"] is current)


def ids(*people: Profile) -> list[str]:
    return sorted(str(p.id) for p in people)


def ticket_pushes(rows: list[Any]) -> list[tuple[uuid.UUID, str, str]]:
    return sorted(
        (n.user_id, n.title, n.body)
        for n in rows
        if (n.dedupe_key or "").startswith("cinema-trip-tickets:")
    )


# ---------------------------------------------------------------------------
# Who may say it, and what each answer covers
# ---------------------------------------------------------------------------


async def test_only_somebody_going_can_say_they_have_booked(
    as_: Call, programme: Programme, craig: Profile, mark: Profile, alex: Profile, sam: Profile
) -> None:
    trip = await propose(as_, craig, programme.monday, mark, alex)
    # Not on the trip: as for no trip.
    assert (await book(as_, sam, trip, everyone=False)).status_code == 404
    # Asked, but not going yet; and somebody who can't make it.
    refused = await book(as_, mark, trip, everyone=False)
    assert refused.status_code == 409
    assert refused.json()["detail"] == "Only somebody going can say they have booked"
    assert (await answer(as_, alex, trip, "notGoing")).status_code == 200
    assert (await book(as_, alex, trip, everyone=True)).status_code == 409
    # The proposer always counts as going; an invitee once their reply is Going.
    assert (await book(as_, craig, trip, everyone=False)).status_code == 200
    assert (await answer(as_, mark, trip, "going")).status_code == 200
    done = await book(as_, mark, trip, everyone=False)
    assert done.status_code == 200, done.text
    assert holders(done.json()) == ids(craig, mark)


async def test_for_everyone_covers_everyone_going_then_and_nobody_going_afterwards(
    db: AsyncSession, as_: Call, programme: Programme, craig: Profile, mark: Profile, alex: Profile
) -> None:
    trip = await propose(as_, craig, programme.monday, mark, alex)
    assert (await answer(as_, mark, trip, "going")).status_code == 200
    booked = (await book(as_, craig, trip, everyone=True)).json()
    assert holders(booked) == ids(craig, mark)
    [first, second] = booked["tickets"]
    # The proposer's first; one answer, said by Craig, for everyone.
    assert first["profileId"] == str(craig.id) and second["profileId"] == str(mark.id)
    assert first["answerId"] == second["answerId"]
    assert {t["saidById"] for t in booked["tickets"]} == {str(craig.id)}
    assert all(t["forEveryone"] and t["current"] for t in booked["tickets"])
    assert first["saidByYou"] is True and first["saidByName"] == craig.display_name
    assert first["startsAtUtc"] == "2026-11-09T20:10:00Z"
    assert first["venueName"] == "ODEON Glasgow Quay"
    # Alex says Going afterwards: not covered.
    after = (await answer(as_, alex, trip, "going")).json()
    assert holders(after) == ids(craig, mark)
    # As Mark reads it, the answer was somebody else's.
    as_mark = (await as_(mark, "get", f"/cinema-trips/{trip['id']}")).json()
    assert {t["saidByYou"] for t in as_mark["tickets"]} == {False}
    rows = (await db.scalars(select(CinemaTripTicket))).all()
    assert {(r.trip_revision, r.for_everyone) for r in rows} == {(1, True)}


async def test_just_mine_is_theirs_alone_and_for_everyone_then_covers_the_rest(
    as_: Call, programme: Programme, craig: Profile, mark: Profile, alex: Profile
) -> None:
    trip = await propose(as_, craig, programme.monday, mark, alex)
    for who in (mark, alex):
        assert (await answer(as_, who, trip, "going")).status_code == 200
    mine = (await book(as_, mark, trip, everyone=False)).json()
    assert holders(mine) == ids(mark)
    assert mine["tickets"][0]["forEveryone"] is False
    rest = (await book(as_, craig, trip, everyone=True)).json()
    assert holders(rest) == ids(craig, mark, alex)
    by_person = {t["profileId"]: t for t in rest["tickets"]}
    # Mark's stays his own; Craig's answer wrote the two who had none.
    assert by_person[str(mark.id)]["saidById"] == str(mark.id)
    assert by_person[str(alex.id)]["saidById"] == str(craig.id)


# ---------------------------------------------------------------------------
# The others going are told once
# ---------------------------------------------------------------------------


async def test_the_others_going_are_told_once_and_never_whoever_said_it(
    db: AsyncSession, as_: Call, programme: Programme, craig: Profile, mark: Profile, alex: Profile
) -> None:
    trip = await propose(as_, craig, programme.monday, mark, alex)
    assert (await answer(as_, mark, trip, "going")).status_code == 200
    # Alex is asked but not going: told nothing.
    assert (await book(as_, craig, trip, everyone=True)).status_code == 200
    assert ticket_pushes(await outbox(db, trip)) == [
        (mark.id, f"{craig.display_name} booked the tickets for Wild Horse Nine", LINE)
    ]
    # The same answer again, a retry whose answer was lost: nothing written, nobody told twice.
    again = await book(as_, craig, trip, everyone=True)
    assert again.status_code == 200
    assert len(ticket_pushes(await outbox(db, trip))) == 1
    assert len((await db.scalars(select(CinemaTripTicket))).all()) == 2


async def test_just_mine_tells_the_others_going_a_ticket_was_booked(
    db: AsyncSession, as_: Call, programme: Programme, craig: Profile, mark: Profile, alex: Profile
) -> None:
    trip = await propose(as_, craig, programme.monday, mark, alex)
    for who in (mark, alex):
        assert (await answer(as_, who, trip, "going")).status_code == 200
    assert (await book(as_, mark, trip, everyone=False)).status_code == 200
    heading = f"{mark.display_name} booked a ticket for Wild Horse Nine"
    assert ticket_pushes(await outbox(db, trip)) == sorted(
        [(craig.id, heading, LINE), (alex.id, heading, LINE)]
    )
    keys = [
        n.dedupe_key
        for n in await outbox(db, trip)
        if (n.dedupe_key or "").startswith("cinema-trip-tickets:")
    ]
    # The key carries the trip's revision.
    assert all(f":{trip['id']}:1:{mark.id}:mine:" in key for key in keys)


async def test_somebody_with_movie_night_off_is_written_suppressed(
    db: AsyncSession, as_: Call, programme: Programme, craig: Profile, mark: Profile
) -> None:
    off = await get_or_create_preferences(db, mark.id)
    off.movie_night_enabled = False
    await db.flush()
    trip = await propose(as_, craig, programme.monday, mark)
    assert (await answer(as_, mark, trip, "going")).status_code == 200
    assert (await book(as_, craig, trip, everyone=True)).status_code == 200
    [row] = [n for n in await outbox(db, trip) if n.dedupe_key.startswith("cinema-trip-tickets:")]
    assert (row.status, row.suppressed_reason) == ("suppressed", "category_disabled")


# ---------------------------------------------------------------------------
# Every write as every trip write (#346)
# ---------------------------------------------------------------------------


async def test_an_answer_against_an_old_time_is_refused_and_a_retry_is_answered(
    db: AsyncSession, as_: Call, programme: Programme, craig: Profile, mark: Profile
) -> None:
    trip = await propose(as_, craig, programme.monday, mark)
    assert (await answer(as_, mark, trip, "going")).status_code == 200
    assert (await book(as_, mark, trip, everyone=False)).status_code == 200
    moved = await as_(
        craig,
        "post",
        f"/cinema-trips/{trip['id']}/move",
        {"revision": 1, "showingId": str(programme.tuesday.id)},
    )
    assert moved.status_code == 200, moved.text
    # Mark's retry of the answer he gave at the old time: answered, nothing written.
    retry = await book(as_, mark, trip, everyone=False, revision=1)
    assert retry.status_code == 200
    assert len((await db.scalars(select(CinemaTripTicket))).all()) == 1
    # Craig, on a screen still showing the old time: refused in words.
    stale = await book(as_, craig, trip, everyone=True, revision=1)
    assert stale.status_code == 409
    assert stale.json()["detail"] == "The trip has moved. Check the new time and reply again."


async def test_nothing_is_asked_once_the_showing_has_started(
    as_: Call,
    programme: Programme,
    craig: Profile,
    mark: Profile,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    trip = await propose(as_, craig, programme.monday, mark)
    booked = (await book(as_, craig, trip, everyone=False)).json()
    started = NOW + timedelta(hours=13)
    monkeypatch.setattr(trips_router, "utcnow", lambda: started)
    late = await book(as_, craig, trip, everyone=True)
    assert late.status_code == 409 and late.json()["detail"] == "This showing has started"
    gone = await undo(as_, craig, trip, booked["tickets"][0]["answerId"])
    assert gone.status_code == 409


# ---------------------------------------------------------------------------
# Mistakes and changes
# ---------------------------------------------------------------------------


async def test_undo_removes_exactly_what_that_answer_wrote_and_only_its_sayer_can(
    db: AsyncSession, as_: Call, programme: Programme, craig: Profile, mark: Profile, alex: Profile
) -> None:
    trip = await propose(as_, craig, programme.monday, mark, alex)
    for who in (mark, alex):
        assert (await answer(as_, who, trip, "going")).status_code == 200
    marks = (await book(as_, mark, trip, everyone=False)).json()
    mark_answer = marks["tickets"][0]["answerId"]
    craigs = (await book(as_, craig, trip, everyone=True)).json()
    craig_answer = next(t["answerId"] for t in craigs["tickets"] if t["profileId"] == str(craig.id))
    # Not Craig's to take back, though it covered him.
    refused = await undo(as_, alex, trip, craig_answer)
    assert refused.status_code == 403
    assert refused.json()["detail"] == f"Only {craig.display_name} can take that back"
    left = (await undo(as_, craig, trip, craig_answer)).json()
    assert holders(left) == ids(mark)
    # Taken back already: a retry changes nothing.
    assert holders((await undo(as_, craig, trip, craig_answer)).json()) == ids(mark)
    assert holders((await undo(as_, mark, trip, mark_answer)).json()) == []
    pushes_before = len(ticket_pushes(await outbox(db, trip)))
    assert pushes_before == 4  # Mark's to Craig and Alex, Craig's to Mark and Alex; none for undo


async def test_a_move_keeps_the_old_tickets_as_for_the_old_time_and_asks_again(
    as_: Call, programme: Programme, craig: Profile, mark: Profile
) -> None:
    trip = await propose(as_, craig, programme.monday, mark)
    assert (await answer(as_, mark, trip, "going")).status_code == 200
    booked = (await book(as_, craig, trip, everyone=True)).json()
    moved = (
        await as_(
            craig,
            "post",
            f"/cinema-trips/{trip['id']}/move",
            {"revision": 1, "showingId": str(programme.tuesday.id)},
        )
    ).json()
    assert holders(moved) == [] and holders(moved, current=False) == ids(craig, mark)
    old = moved["tickets"][0]
    assert old["startsAtUtc"] == "2026-11-09T20:10:00Z"
    assert old["venueName"] == "ODEON Glasgow Quay"
    # The new time asks again: Craig can say so for it. Mark is asked again (Invited).
    again = (await book(as_, craig, moved, everyone=True)).json()
    assert holders(again) == ids(craig)
    # The old ones stay until taken back.
    assert holders(again, current=False) == ids(craig, mark)
    cleared = (await undo(as_, craig, again, booked["tickets"][0]["answerId"])).json()
    assert holders(cleared, current=False) == []
    assert holders(cleared) == ids(craig)


async def test_a_cancelled_trip_keeps_its_tickets_and_takes_no_more(
    as_: Call, programme: Programme, craig: Profile, mark: Profile
) -> None:
    trip = await propose(as_, craig, programme.monday, mark)
    assert (await book(as_, craig, trip, everyone=False)).status_code == 200
    cancelled = (await as_(craig, "post", f"/cinema-trips/{trip['id']}/cancel")).json()
    assert holders(cancelled) == ids(craig)
    refused = await book(as_, craig, trip, everyone=True)
    assert refused.status_code == 409
    assert refused.json()["detail"] == f"{craig.display_name} cancelled this trip"


# ---------------------------------------------------------------------------
# Nobody forgets: the day before, and the morning of
# ---------------------------------------------------------------------------


async def test_the_day_before_reminds_the_proposer_once_only_when_nobody_has_a_ticket(
    db: AsyncSession, as_: Call, programme: Programme, craig: Profile, mark: Profile
) -> None:
    # Tomorrow (Tue 10 Nov 20:00), nobody booked; tomorrow too, with a ticket; and today.
    unbooked = await propose(as_, craig, programme.tuesday, mark)
    booked = await propose(as_, mark, programme.early, craig)
    assert (await book(as_, mark, booked, everyone=False)).status_code == 200
    today = await propose(as_, craig, programme.monday, mark)
    summary = await reminders.run_reminders(db, now=NOW, seed_seasons=False)
    assert summary.unbooked_trips == 1
    again = await reminders.run_reminders(db, now=NOW, seed_seasons=False)
    assert again.unbooked_trips == 1 and again.queued == 0
    [sent] = [
        n for n in await outbox(db, unbooked) if n.dedupe_key.startswith("cinema-trip-unbooked:")
    ]
    assert (sent.user_id, sent.title, sent.body) == (
        craig.id,
        "Nobody has booked tickets for Wild Horse Nine tomorrow",
        "20:00 at Cineworld Glasgow Silverburn. If you have, say so on the trip.",
    )
    for other in (booked, today):
        assert not [n for n in await outbox(db, other) if "unbooked" in n.dedupe_key]


async def test_a_ticket_said_for_an_old_time_does_not_count_the_day_before(
    db: AsyncSession, as_: Call, programme: Programme, craig: Profile, mark: Profile
) -> None:
    trip = await propose(as_, craig, programme.monday, mark)
    assert (await book(as_, craig, trip, everyone=False)).status_code == 200
    moved = await as_(
        craig,
        "post",
        f"/cinema-trips/{trip['id']}/move",
        {"revision": 1, "showingId": str(programme.tuesday.id)},
    )
    assert moved.status_code == 200
    summary = await reminders.run_reminders(db, now=NOW, seed_seasons=False)
    assert summary.unbooked_trips == 1


async def test_the_morning_of_reminder_says_who_booked(
    db: AsyncSession, as_: Call, programme: Programme, craig: Profile, mark: Profile, alex: Profile
) -> None:
    everyone = await propose(as_, craig, programme.monday, mark)
    assert (await answer(as_, mark, everyone, "going")).status_code == 200
    assert (await book(as_, craig, everyone, everyone=True)).status_code == 200
    await reminders.run_reminders(db, now=NOW, seed_seasons=False)
    said = {
        n.user_id: n.body
        for n in await outbox(db, everyone)
        if n.dedupe_key.startswith("cinema-trip-reminder:")
    }
    assert said[craig.id].endswith(" Tickets: you booked for everyone.")
    assert said[mark.id].endswith(f" Tickets: {craig.display_name} booked for everyone.")


def test_the_tickets_sentence_reads_each_case() -> None:
    def who(name: str) -> Profile:
        return Profile(id=uuid.uuid4(), display_name=name)

    craig, mark, sam = who("Craig"), who("Mark"), who("Sam")
    going = [craig, mark, sam]
    answer_id = uuid.uuid4()

    def ticket(holder: Profile, sayer: Profile, everyone: bool, answer: uuid.UUID) -> Any:
        return CinemaTripTicket(
            profile_id=holder.id, said_by=sayer.id, for_everyone=everyone, answer_id=answer
        )

    sentence = trip_service.tickets_sentence
    assert sentence(going, {}, mark.id) == " Nobody has said they booked tickets."
    all_craig = {p.id: ticket(p, craig, True, answer_id) for p in going}
    assert sentence(going, all_craig, mark.id) == " Tickets: Craig booked for everyone."
    assert sentence(going, all_craig, craig.id) == " Tickets: you booked for everyone."
    mixed = {p.id: ticket(p, p, False, uuid.uuid4()) for p in going}
    assert sentence(going, mixed, craig.id) == " Tickets: everyone going has one."
    one = {mark.id: ticket(mark, mark, False, uuid.uuid4())}
    assert sentence(going, one, craig.id) == " Tickets: Mark has one; you and Sam have not said."
    assert sentence(going, one, sam.id) == " Tickets: Mark has one; Craig and you have not said."
    two = {**one, craig.id: ticket(craig, craig, False, uuid.uuid4())}
    assert sentence(going, two, mark.id) == " Tickets: Craig and you have one; Sam has not said."


# ---------------------------------------------------------------------------
# Home's next-trip card
# ---------------------------------------------------------------------------


async def test_home_s_next_trip_counts_the_tickets_for_its_time(
    as_: Call, programme: Programme, craig: Profile, mark: Profile, alex: Profile
) -> None:
    trip = await propose(as_, craig, programme.monday, mark, alex)
    assert (await answer(as_, mark, trip, "going")).status_code == 200

    async def next_trip() -> dict[str, Any]:
        response = await as_(craig, "get", "/needs-you")
        assert response.status_code == 200, response.text
        found: dict[str, Any] = response.json()["nextTrip"]
        return found

    first = await next_trip()
    assert (first["ticketsBooked"], first["peopleGoing"]) == (0, 2)
    assert (await book(as_, mark, trip, everyone=False)).status_code == 200
    second = await next_trip()
    assert (second["ticketsBooked"], second["peopleGoing"]) == (1, 2)
    assert (await book(as_, craig, trip, everyone=True)).status_code == 200
    third = await next_trip()
    assert (third["ticketsBooked"], third["peopleGoing"]) == (2, 2)


# ---------------------------------------------------------------------------
# The table
# ---------------------------------------------------------------------------


async def test_089_will_not_drop_a_ticket_and_round_trips_when_there_is_none(
    db_conn: AsyncConnection,
) -> None:
    migration = _migration("089_cinema_trip_tickets.py")
    proposer, trip = uuid.uuid4(), uuid.uuid4()
    await db_conn.execute(
        text("INSERT INTO profiles (id, display_name, role) VALUES (:id, :name, 'viewer')"),
        {"id": proposer, "name": f"an1-{proposer.hex[:8]}"},
    )
    await db_conn.execute(
        text(
            "INSERT INTO cinema_trips (id, client_request_id, proposer_id, film_key, film_title,"
            " venue_name, starts_utc) VALUES (:id, :request, :proposer, 'tmdb-891621',"
            " 'Wild Horse Nine', 'ODEON Glasgow Quay', '2026-11-09 20:10')"
        ),
        {"id": trip, "request": uuid.uuid4(), "proposer": proposer},
    )
    await db_conn.execute(
        text(
            "INSERT INTO cinema_trip_tickets (id, trip_id, profile_id, said_by, answer_id,"
            " for_everyone, trip_revision, starts_utc, venue_name) VALUES (:id, :trip, :who,"
            " :who, :answer, false, 1, '2026-11-09 20:10', 'ODEON Glasgow Quay')"
        ),
        {"id": uuid.uuid4(), "trip": trip, "who": proposer, "answer": uuid.uuid4()},
    )
    with pytest.raises(Exception, match="downgrade 089 requires owner review"):
        async with db_conn.begin_nested():
            await db_conn.run_sync(_run(migration.downgrade))
    await db_conn.execute(text("DELETE FROM cinema_trip_tickets WHERE trip_id = :id"), {"id": trip})
    await db_conn.run_sync(_run(migration.downgrade))
    assert await db_conn.scalar(text("SELECT to_regclass('cinema_trip_tickets')")) is None
    await db_conn.run_sync(_run(migration.upgrade))
    names = set(
        (
            await db_conn.execute(
                text("SELECT indexname FROM pg_indexes WHERE tablename = 'cinema_trip_tickets'")
            )
        )
        .scalars()
        .all()
    )
    assert names >= {
        "ix_cinema_trip_tickets_trip",
        "ix_cinema_trip_tickets_answer",
        "uq_cinema_trip_ticket",
    }
    # A ticket is for one of the trip's times, numbered from 1.
    with pytest.raises(Exception, match="ck_cinema_trip_ticket_revision"):
        async with db_conn.begin_nested():
            await db_conn.execute(
                text(
                    "INSERT INTO cinema_trip_tickets (id, trip_id, profile_id, answer_id,"
                    " for_everyone, trip_revision, starts_utc, venue_name) VALUES"
                    " (gen_random_uuid(), :trip, :who, gen_random_uuid(), false, 0,"
                    " '2026-11-09 20:10', 'ODEON Glasgow Quay')"
                ),
                {"trip": trip, "who": proposer},
            )
