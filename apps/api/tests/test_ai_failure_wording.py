"""AS10 — the assistant says what happened (AI58-02, AI58-03).

Driven as `test_ai_repair` drives the chat: the **real** SDK and the real client over a fake
wire, so each failure reaches the chat loop in the shape the SDK really raises it. No call
leaves the machine.

- **A reply that drops midway** (the SDK's own `httpx2.ReadError` after the first words) used
  to escape the loop with no usage row, and the daily check read green. It is a connection
  failure now: the person reads the connection sentence, the row is written, the check sees it.
- **The error's own type is read before the status:** an overload that arrives once the stream
  has started carries the stream's 200, and told the person the admin would fix it.
- **Money limits are named in the admin's row:** a spend limit set in the Console answers 400
  `invalid_request_error`, which the admin read as a bug in a request.
"""

from __future__ import annotations

import json
import uuid
from collections.abc import AsyncIterator
from datetime import timedelta
from typing import Any

import httpx2 as httpx
import pytest
import pytest_asyncio
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncSession

from src.clock import utcnow
from src.models.ai import AiConversation, AiMessage, AiUsageLogEntry
from src.models.profile import Profile, UserRole
from src.services import health_checks
from src.services.ai.caps import usage_today
from src.services.ai.client import (
    BILLING,
    BUSY,
    CRAIG_HAS_BEEN_TOLD,
    DROPPED,
    FAILURE_LEADS,
    SPEND_CAP,
    SPEND_LIMIT,
    TROUBLE,
    UNREACHABLE,
    _friendly,
)
from tests.test_ai_repair import Wire, _turn, streamed, text

# ---------------------------------------------------------------------------
# The wire's failures, as the API and the network produce them
# ---------------------------------------------------------------------------


def _event(name: str, data: dict[str, Any]) -> bytes:
    return f"event: {name}\ndata: {json.dumps(data)}\n\n".encode()


#: The first words of a reply: the stream has started, and the person has seen them.
FIRST_WORDS = "Here are the films"


def _head() -> bytes:
    return (
        _event(
            "message_start",
            {
                "type": "message_start",
                "message": {
                    "id": "msg_as10",
                    "type": "message",
                    "role": "assistant",
                    "model": "claude-sonnet-5",
                    "content": [],
                    "stop_reason": None,
                    "stop_sequence": None,
                    "usage": {"input_tokens": 1000, "output_tokens": 1},
                },
            },
        )
        + _event(
            "content_block_start",
            {
                "type": "content_block_start",
                "index": 0,
                "content_block": {"type": "text", "text": ""},
            },
        )
        + _event(
            "content_block_delta",
            {
                "type": "content_block_delta",
                "index": 0,
                "delta": {"type": "text_delta", "text": FIRST_WORDS},
            },
        )
    )


class _Dropping(httpx.AsyncByteStream):
    """A stream whose connection breaks after its first words, as a phone's signal does."""

    async def __aiter__(self) -> AsyncIterator[bytes]:
        yield _head()
        raise httpx.ReadError("Connection reset by peer")

    async def aclose(self) -> None:
        return None


def dropped() -> httpx.Response:
    return httpx.Response(200, headers={"content-type": "text/event-stream"}, stream=_Dropping())


def failed_mid_reply(error_type: str, message: str = "Overloaded") -> httpx.Response:
    """An error event after the stream began: its HTTP status is the stream's 200."""
    error = {"type": "error", "error": {"type": error_type, "message": message}}
    return httpx.Response(
        200,
        headers={"content-type": "text/event-stream"},
        content=_head() + _event("error", error),
    )


def refused(
    status: int,
    error_type: str,
    message: str = "no",
    *,
    code: str | None = None,
    retry_after: str | None = None,
) -> httpx.Response:
    error: dict[str, Any] = {"type": error_type, "message": message}
    if code:
        error["details"] = {"error_code": code}
    headers = {"retry-after": retry_after} if retry_after else {}
    return httpx.Response(
        status,
        headers=headers,
        json={"type": "error", "error": error, "request_id": "req_as10"},
    )


#: Anthropic's own messages (error reference and rate-limits page, read 25 Dec).
SPEND_LIMIT_MESSAGE = (
    "You have reached your specified API usage limits. You will regain access on "
    "2027-01-01 at 00:00 UTC."
)
WORKSPACE_LIMIT_MESSAGE = (
    "You have reached your specified workspace API usage limits. You will regain access on "
    "2027-01-01 at 00:00 UTC."
)
SPEND_CAP_MESSAGE = (
    "You have reached your API usage limits: your organization has crossed its monthly API "
    "usage threshold. You will regain access on 2027-01-01 at 00:00 UTC."
)

# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest_asyncio.fixture
async def db(db_conn: AsyncConnection) -> AsyncIterator[AsyncSession]:
    session = AsyncSession(
        bind=db_conn, expire_on_commit=False, join_transaction_mode="create_savepoint"
    )
    try:
        yield session
    finally:
        await session.close()


async def _person(db: AsyncSession, role: UserRole) -> Profile:
    profile = Profile(
        id=uuid.uuid4(), display_name=f"{role.value}-{uuid.uuid4().hex[:4]}", role=role
    )
    db.add(profile)
    await db.flush()
    return profile


@pytest_asyncio.fixture
async def asker(db: AsyncSession) -> Profile:
    """A member: the wording a person reads is the same for every role."""
    return await _person(db, UserRole.member)


@pytest_asyncio.fixture
async def chat(db: AsyncSession, asker: Profile) -> AiConversation:
    row = AiConversation(id=uuid.uuid4(), user_id=asker.id)
    db.add(row)
    await db.flush()
    return row


async def _rows(db: AsyncSession, person: Profile) -> list[AiUsageLogEntry]:
    return list(
        (
            await db.execute(select(AiUsageLogEntry).where(AiUsageLogEntry.user_id == person.id))
        ).scalars()
    )


async def _admins_row(db: AsyncSession) -> str:
    [(key, message)] = await health_checks.check_assistant(db, utcnow() + timedelta(minutes=1))
    assert key == "assistant:failures"
    assert message is not None
    return message


# ---------------------------------------------------------------------------
# AI58-02 — a reply that drops midway is a recorded connection failure
# ---------------------------------------------------------------------------


class TestADroppedReply:
    async def test_the_person_reads_the_connection_sentence_after_the_first_words(
        self, db: AsyncSession, chat: AiConversation, asker: Profile
    ) -> None:
        events = await _turn(db, chat, asker, Wire([dropped()]).client(), "What's on the shelf?")

        assert [(event.kind, event.text) for event in events] == [
            ("text", FIRST_WORDS),
            ("error", UNREACHABLE),
        ]

    async def test_it_leaves_a_usage_row_the_daily_check_reads(
        self, db: AsyncSession, chat: AiConversation, asker: Profile
    ) -> None:
        assert await health_checks.check_assistant(db, utcnow()) == [("assistant:failures", None)]

        await _turn(db, chat, asker, Wire([dropped()]).client(), "What's on the shelf?")

        [row] = await _rows(db, asker)
        assert row.stop_reason == "error"
        assert row.error is not None and row.error.startswith(f"{DROPPED}: ReadError")
        assert row.cost_usd == 0
        message = await _admins_row(db)
        # The cause leads: Home shows a row's first two lines on a phone.
        assert message.startswith("A lost connection cut off the assistant's reply at ")
        assert message.endswith(
            "; it failed once in the last day (connection error, dropped mid-reply)."
        )

    async def test_it_does_not_count_against_the_allowance_or_store_half_an_answer(
        self, db: AsyncSession, chat: AiConversation, asker: Profile
    ) -> None:
        await _turn(db, chat, asker, Wire([dropped()]).client(), "What's on the shelf?")

        usage = await usage_today(db, asker.id)
        assert usage.messages == 0
        stored = await db.scalar(
            select(func.count(AiMessage.id)).where(
                AiMessage.conversation_id == chat.id, AiMessage.role == "assistant"
            )
        )
        assert stored == 0

    async def test_the_next_question_is_answered(
        self, db: AsyncSession, chat: AiConversation, asker: Profile
    ) -> None:
        wire = Wire([dropped(), streamed([text("Brazil, Front 2nd.")])])
        client = wire.client()

        await _turn(db, chat, asker, client, "What's on the shelf?")
        events = await _turn(db, chat, asker, client, "And again?")

        assert events[-1].kind == "done"


# ---------------------------------------------------------------------------
# AI58-03 — the error's own type before the status; money limits named
# ---------------------------------------------------------------------------


class TestTheErrorsOwnType:
    async def test_an_overload_mid_reply_says_try_again_in_a_minute(
        self, db: AsyncSession, chat: AiConversation, asker: Profile
    ) -> None:
        events = await _turn(
            db, chat, asker, Wire([failed_mid_reply("overloaded_error")]).client(), "Hello?"
        )

        assert events[-1].kind == "error"
        assert events[-1].text == BUSY
        assert "minute" in BUSY
        [row] = await _rows(db, asker)
        assert row.error is not None and row.error.startswith("200 overloaded_error:")
        assert "(200 overloaded_error)" in await _admins_row(db)

    async def test_a_server_fault_mid_reply_says_try_again_shortly(
        self, db: AsyncSession, chat: AiConversation, asker: Profile
    ) -> None:
        events = await _turn(
            db, chat, asker, Wire([failed_mid_reply("api_error", "Internal")]).client(), "Hello?"
        )

        assert events[-1].text == TROUBLE

    async def test_a_529_overload_says_try_again_in_a_minute(
        self, db: AsyncSession, chat: AiConversation, asker: Profile
    ) -> None:
        events = await _turn(
            db, chat, asker, Wire([refused(529, "overloaded_error")]).client(), "Hello?"
        )

        assert events[-1].text == BUSY

    @pytest.mark.parametrize(
        ("status", "error_type", "retry_after", "expected"),
        [
            (200, "overloaded_error", None, BUSY),
            (503, "overloaded_error", None, BUSY),
            (200, "rate_limit_error", None, BUSY),
            (429, "rate_limit_error", "30", BUSY),
            (200, "api_error", None, TROUBLE),
            (500, "timeout_error", None, TROUBLE),
            (429, "rate_limit_error", None, CRAIG_HAS_BEEN_TOLD),
            (400, "invalid_request_error", None, CRAIG_HAS_BEEN_TOLD),
            (401, "authentication_error", None, CRAIG_HAS_BEEN_TOLD),
            (402, "billing_error", None, CRAIG_HAS_BEEN_TOLD),
        ],
    )
    def test_each_type_says_what_a_person_can_do(
        self, status: int, error_type: str, retry_after: str | None, expected: str
    ) -> None:
        assert _friendly(status, retry_after, error_type=error_type) == expected

    def test_a_money_limit_is_never_try_again(self) -> None:
        assert _friendly(429, "30", error_type="rate_limit_error", money_limit=True) == (
            CRAIG_HAS_BEEN_TOLD
        )


class TestMoneyLimitsAreNamed:
    @pytest.mark.parametrize(
        ("response", "head"),
        [
            (
                lambda: refused(400, "invalid_request_error", SPEND_LIMIT_MESSAGE),
                f"400 invalid_request_error, {SPEND_LIMIT}",
            ),
            (
                lambda: refused(400, "invalid_request_error", WORKSPACE_LIMIT_MESSAGE),
                f"400 invalid_request_error, {SPEND_LIMIT}",
            ),
            (
                lambda: refused(
                    429, "rate_limit_error", SPEND_CAP_MESSAGE, code="enforced_spend_limit_reached"
                ),
                f"429 rate_limit_error, {SPEND_CAP}",
            ),
            (
                lambda: refused(429, "rate_limit_error", SPEND_CAP_MESSAGE),
                f"429 rate_limit_error, {SPEND_CAP}",
            ),
            (
                lambda: refused(402, "billing_error", "Your credit balance is too low."),
                f"402 billing_error, {BILLING}",
            ),
        ],
        ids=[
            "spend-limit",
            "workspace-limit",
            "tier-cap-by-code",
            "tier-cap-by-message",
            "billing",
        ],
    )
    async def test_the_admins_row_names_the_limit(
        self,
        db: AsyncSession,
        chat: AiConversation,
        asker: Profile,
        response: Any,
        head: str,
    ) -> None:
        events = await _turn(db, chat, asker, Wire([response()]).client(), "Hello?")

        # The person's sentence is unchanged: the admin is the one who can act.
        assert events[-1].text == CRAIG_HAS_BEEN_TOLD
        [row] = await _rows(db, asker)
        assert row.error is not None and row.error.startswith(f"{head}:")
        row = await _admins_row(db)
        assert f"({head})" in row
        assert row.startswith(FAILURE_LEADS[head.split(", ", 1)[1]])

    async def test_a_malformed_request_is_not_called_a_limit(
        self, db: AsyncSession, chat: AiConversation, asker: Profile
    ) -> None:
        response = refused(400, "invalid_request_error", "messages: Field required")

        events = await _turn(db, chat, asker, Wire([response]).client(), "Hello?")

        assert events[-1].text == CRAIG_HAS_BEEN_TOLD
        row = await _admins_row(db)
        assert "(400 invalid_request_error)" in row
        assert "spend" not in row

    async def test_a_passing_rate_limit_is_not_called_a_cap(
        self, db: AsyncSession, chat: AiConversation, asker: Profile
    ) -> None:
        response = refused(429, "rate_limit_error", "Rate limited", retry_after="20")

        events = await _turn(db, chat, asker, Wire([response]).client(), "Hello?")

        assert events[-1].text == BUSY
        assert "(429 rate_limit_error)" in await _admins_row(db)
