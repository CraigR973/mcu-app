"""AK1 (D55-01): the morning check asks Anthropic about the assistant's key and model.

A dead key or a retired model used to show only when someone asked the assistant something, as
on 7 Dec. These drive the real SDK over a recorded transport, so each status becomes the
exception the SDK really raises, and every case proves the check sends nothing to the model:
the Models API is free, a message is not.
"""

from __future__ import annotations

import uuid
from collections.abc import AsyncIterator
from datetime import datetime, timedelta
from typing import Any, cast

import anthropic
import httpx2
import pytest
import pytest_asyncio
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncSession

from src.config import settings
from src.models.health import HealthCheck, JobHeartbeat
from src.models.notification import Notification
from src.models.profile import Profile, UserRole
from src.services import health_checks
from src.services.ai.client import ClaudeClient

NOW = datetime(2026, 12, 16, 8, 2)


class Anthropic:
    """The Models API as a recorded transport: one answer, and every path asked."""

    def __init__(self, answer: int | Exception = 200) -> None:
        self.answer = answer
        self.asked: list[str] = []

    def _handle(self, request: httpx2.Request) -> httpx2.Response:
        self.asked.append(f"{request.method} {request.url.path}")
        if isinstance(self.answer, Exception):
            raise self.answer
        if self.answer == 200:
            return httpx2.Response(
                200,
                json={
                    "type": "model",
                    "id": request.url.path.rsplit("/", 1)[-1],
                    "display_name": "A recorded model",
                    "created_at": "2026-01-01T00:00:00Z",
                },
            )
        return httpx2.Response(
            self.answer, json={"type": "error", "error": {"type": "error", "message": "recorded"}}
        )

    def client(self) -> ClaudeClient:
        sdk = anthropic.AsyncAnthropic(
            api_key="a-recorded-key",
            max_retries=0,
            http_client=anthropic.DefaultAsyncHttpxClient(
                transport=httpx2.MockTransport(self._handle)
            ),
        )
        return ClaudeClient(client=sdk)


def _asking(monkeypatch: pytest.MonkeyPatch, answer: int | Exception = 200) -> Anthropic:
    fake = Anthropic(answer)
    monkeypatch.setattr(health_checks, "assistant_client", fake.client)
    return fake


async def _check() -> list[tuple[str, str | None]]:
    # The check reads no table, so it is handed no session.
    return await health_checks.check_assistant_key(cast(AsyncSession, None), NOW)


async def test_a_live_key_and_model_are_no_problem(monkeypatch: pytest.MonkeyPatch) -> None:
    fake = _asking(monkeypatch)
    assert await _check() == [("assistant:key", None)]
    assert fake.asked == [f"GET /v1/models/{settings.ai_model}"]


@pytest.mark.parametrize(
    ("status", "says"),
    [
        (
            401,
            "Anthropic refused the assistant's key at 16 Dec, 08:02 UTC, so the assistant "
            "cannot answer until the key is replaced.",
        ),
        (
            403,
            f"Anthropic refused the assistant's key the use of {settings.ai_model} at "
            "16 Dec, 08:02 UTC, so the assistant cannot answer.",
        ),
        (
            404,
            f"Anthropic no longer serves {settings.ai_model}, the assistant's model, so the "
            "assistant cannot answer until it moves to a newer one.",
        ),
        (
            500,
            "Anthropic did not answer the morning check on the assistant's key at 16 Dec, "
            "08:02 UTC (status 500); tomorrow's check asks again.",
        ),
        (
            529,
            "Anthropic did not answer the morning check on the assistant's key at 16 Dec, "
            "08:02 UTC (status 529); tomorrow's check asks again.",
        ),
    ],
)
async def test_each_refusal_is_said_for_what_it_is(
    monkeypatch: pytest.MonkeyPatch, status: int, says: str
) -> None:
    fake = _asking(monkeypatch, status)
    assert await _check() == [("assistant:key", says)]
    assert fake.asked == [f"GET /v1/models/{settings.ai_model}"], "nothing sent to the model"


@pytest.mark.parametrize(
    ("failure", "named"),
    [
        (httpx2.ConnectError("no route"), "APIConnectionError"),
        (httpx2.ReadTimeout("slow"), "APITimeoutError"),
    ],
)
async def test_no_answer_is_not_called_a_dead_key(
    monkeypatch: pytest.MonkeyPatch, failure: Exception, named: str
) -> None:
    fake = _asking(monkeypatch, failure)
    [(key, message)] = await _check()
    assert key == "assistant:key"
    assert message == (
        "Anthropic did not answer the morning check on the assistant's key at 16 Dec, 08:02 "
        f"UTC ({named}); tomorrow's check asks again."
    )
    assert "refused" not in message
    assert all(path.startswith("GET /v1/models/") for path in fake.asked)


async def test_no_key_is_left_to_the_readiness_check(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(settings, "anthropic_api_key", "")
    monkeypatch.setattr(health_checks, "assistant_client", ClaudeClient)
    assert await _check() == []


def test_the_key_check_is_one_of_the_morning_checks() -> None:
    names = [check.__name__ for check in health_checks.CHECKS]
    assert names.index("check_assistant_key") == names.index("check_assistant") + 1


# ---------------------------------------------------------------------------
# Through the morning run: told once, recorded while it lasts, cleared when it ends
# ---------------------------------------------------------------------------


@pytest_asyncio.fixture
async def db(db_conn: AsyncConnection) -> AsyncIterator[AsyncSession]:
    session = AsyncSession(
        bind=db_conn, expire_on_commit=False, join_transaction_mode="create_savepoint"
    )
    for model in (JobHeartbeat, HealthCheck):
        await session.execute(delete(model))
    await session.flush()
    try:
        yield session
    finally:
        await session.close()


async def _admin(db: AsyncSession) -> Profile:
    person = Profile(
        id=uuid.uuid4(),
        display_name=f"Tester {uuid.uuid4().hex[:6]}",
        role=UserRole.admin,
        pin_hash="test-pin-hash",
    )
    db.add(person)
    await db.flush()
    return person


async def _pushes(db: AsyncSession, person: Profile) -> list[Any]:
    rows = await db.scalars(
        select(Notification).where(
            Notification.user_id == person.id, Notification.category == "attention"
        )
    )
    return [note for note in rows.all() if "assistant's key" in note.body]


async def test_a_refused_key_is_pushed_once_and_clears_when_replaced(
    db: AsyncSession, monkeypatch: pytest.MonkeyPatch
) -> None:
    admin = await _admin(db)
    fake = _asking(monkeypatch, 401)

    summary = await health_checks.run_daily_check(db, now=NOW)
    assert any(
        line.startswith("Anthropic refused the assistant's key") for line in summary.new or []
    )
    assert len(await _pushes(db, admin)) == 1
    row = await db.get(HealthCheck, "assistant:key")
    assert row is not None and (row.ok, row.failing_since_utc) == (False, NOW)

    # Still refused the next morning: recorded again, not pushed again.
    await health_checks.run_daily_check(db, now=NOW + timedelta(days=1))
    assert len(await _pushes(db, admin)) == 1

    # The key replaced: the row clears.
    fake.answer = 200
    await health_checks.run_daily_check(db, now=NOW + timedelta(days=2))
    await db.refresh(row)
    assert (row.ok, row.message, row.failing_since_utc) == (True, None, None)
    assert all(path.startswith("GET /v1/models/") for path in fake.asked)
