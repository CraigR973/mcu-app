"""The Claude client — §9.1.

**The official SDK, not raw HTTP.** The request shapes for thinking, effort and tool use
have all moved in the last year; a hand-rolled client against `/v1/messages` is a second
place for that drift to land, and this project has enough of those.

**Three things the April spec could not have known**, and each is load-bearing:

- **The model id.** `docs/phase-batches.md` says *"do not guess a model id"* — the spec
  predates the current lineup by two generations. It lives in config, validated against
  `pricing.SUPPORTED_MODELS` at load, so a typo fails at boot rather than at first use.
- **Thinking is configured, not budgeted.** `budget_tokens` is removed on the Claude 5
  family and returns a `400`. Adaptive thinking plus an `effort` level replaces it.
- **There is no assistant prefill.** A last-turn assistant prefill returns a `400`, so
  response shaping is done in the system prompt.

**Every call is logged, including the ones that fail.** A usage log holding only successes
cannot explain an outage, which is precisely the failure this project keeps meeting: the
TMDB token was missing for an unknown length of time and nothing recorded why calls were
failing.
"""

from __future__ import annotations

import time
from collections.abc import AsyncIterator
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from typing import Any, Literal, Protocol

import anthropic
import httpx2
import structlog
from anthropic.types import MessageParam
from anthropic.types.output_config_param import OutputConfigParam
from anthropic.types.thinking_config_adaptive_param import ThinkingConfigAdaptiveParam
from anthropic.types.tool_choice_param import ToolChoiceParam
from anthropic.types.tool_param import ToolParam

from src.config import settings
from src.models.profile import UserRole
from src.services.ai.pricing import estimate_cost_usd

logger = structlog.get_logger(__name__)

#: Non-streaming ceiling. Large enough that an answer about a film collection is never cut
#: off mid-sentence, small enough to stay well inside the SDK's HTTP timeout — Batch 31's
#: streaming chat is where a bigger number belongs.
MAX_TOKENS = 4096

#: Medium for a question about a catalogue: the work is retrieval and phrasing rather than
#: reasoning, and the effort dial is the first thing that trades cost for depth.
#:
#: Typed as the SDK's own literal so an invented level fails the typechecker rather than
#: the API — the skill's rule about not redefining SDK data structures, applied to a value.
Effort = Literal["low", "medium", "high", "xhigh", "max"]
DEFAULT_EFFORT: Effort = "medium"

#: What the assistant is, and what it must not pretend to be. Who is asking, what their access
#: allows, and today's date are added per call by :func:`system_prompt` (AI45-02, AS5): the model
#: logged "a watch last night" without knowing which night, and offered a member a want it could
#: not add (AI58-01). Since AS5 it names no owner and counts no people: the app has members.
BASE_PROMPT = """You are the assistant for Mark's Cinematic Universe, a private film \
collection app shared by a small group of friends. It catalogues the collection — 4K UHD, \
Blu-ray and DVD discs, and downloads — along with where each one is kept, a shared wanted \
list, each person's watch history and upcoming releases.

Answer questions about the collection plainly and briefly. These are friends talking about \
films they share, not customers being served: skip the preamble, skip the summary of what you \
are about to do, and give the answer.

Use the tools for anything about the collection. **Never invent a film, a shelf location, a \
price or a watch date.** If no tool result gives you the data, say what you would need rather \
than guessing — a confident wrong answer about which shelf something is on costs somebody a \
trip to the garage.

Every list a tool returns starts with its total. When a result says films were left out, say \
how many, or ask for the next page; never present part of a list as the whole of it.

Two tools write: add_to_wanted and log_watch. **The app shows the person a Yes/No card before \
either one runs**, so when they ask you to add a film or log a watch, call the tool straight \
away. Do not ask them to confirm in words first; the card is the confirmation. If a tool says \
a title matches more than one film, ask which one they mean. Only the tools you are given are \
yours to offer: never offer a person something no tool of yours can do.

Each person has a daily allowance of assistant calls (one question can take more than one) \
and a daily spending limit. Both reset at midnight, UK time; the app tells a person when they \
reach either, so you never need to count.

Prices are in pounds. Dates are day-first. The collection is British and region B by \
default."""

#: What a member's access is, for the model (AS5, AI58-01). `tools_for` withholds add_to_wanted
#: and `tools._for` empties money fields, but nothing told the model so: asked what it could do,
#: it offered a member the wanted list's price limits and adding wants. An emptied field reads
#: as absent (``maxPrice: null``), so the model is told it is hidden, not missing.
MEMBER_ACCESS = """{person} is a member. A member browses the shared collection, keeps their \
own watch history (log_watch is theirs) and asks to borrow discs, but does not add to or \
change the wanted list or the copies. You have no tool to add a want for a member, and there \
is no other way for them to add one: if they ask, say a member account can't change the \
wanted list, and that someone with full access can add it for them. A member may read the \
wanted list; never offer one adding a want, price limits, deals or listings.

Money is hidden from your tools for a member: prices paid, values, listing prices and the \
wanted list's price limits come back empty (null, 0 or an empty list). An empty money field \
is hidden, not missing: say it is hidden for a member account, never that there is no price \
or no limit."""

#: Full access: everything the tools offer, money included.
FULL_ACCESS = """{person} has full access: they can add to the wanted list, log their own \
watches, and see prices and values."""

#: The admin, who runs the app.
ADMIN_ACCESS = """{person} is the admin, who runs the app, with full access: they can add to \
the wanted list, log their own watches, and see prices and values."""

_ACCESS: dict[UserRole, str] = {
    UserRole.member: MEMBER_ACCESS,
    UserRole.viewer: FULL_ACCESS,
    UserRole.admin: ADMIN_ACCESS,
}


def access_paragraph(person: str, role: UserRole) -> str:
    """What this person may do, in the model's words (AS5, AI58-01)."""
    return _ACCESS[role].format(person=person)


def system_prompt(
    person: str | None = None, today: date | None = None, role: UserRole | None = None
) -> str:
    """The prompt for one call: :data:`BASE_PROMPT`, then who is asking, their access, and the
    date.

    ``today`` is the person's own date (Europe/London), not UTC's: "last night" at 00:30 in
    June is still yesterday in Britain. ``role`` adds the paragraph that says what this person's
    access allows (AS5): without it the model offered a member what a member cannot have.
    """
    lines = [BASE_PROMPT]
    if person:
        lines.append(f"You are talking to {person}.")
        if role is not None:
            lines.append(access_paragraph(person, role))
    if today is not None:
        lines.append(f"Today is {today:%A} {today.day} {today:%B %Y}.")
    return "\n\n".join(lines)


#: Kept for callers that ask without a person (none in the app today).
SYSTEM_PROMPT = BASE_PROMPT

#: What a person reads when the fault is one only Craig can fix: a rejected key, a spend limit,
#: a retired model, a request the API refuses (AI45-04). The daily check names the failure to
#: him the next morning (`health_checks.check_assistant`), which is what makes "has been told"
#: true; rephrasing would fail the same way, so the old advice to rephrase is gone.
CRAIG_HAS_BEEN_TOLD = "The assistant isn't working right now; Craig has been told."

#: What a person reads when the model declines (`stop_reason: "refusal"`), in the
#: single-turn ask and, since AG8 (AI51-01), the chat. It is also what the chat stores
#: for that turn, so the conversation replays and carries on.
DECLINED = "The assistant declined to answer that one. Try rephrasing the question."

#: What a person reads when Anthropic cannot be reached, or a reply drops midway (AS10).
UNREACHABLE = "The assistant could not be reached. Try again in a moment."

#: The start of the usage row's error for a reply that dropped once it had begun (AS10,
#: AI58-02): a connection failure, named as one, so the daily check's row says so.
DROPPED = "connection error, dropped mid-reply"

#: What a passing overload, a passing rate limit, and a server fault tell a person.
BUSY = "The assistant is busy right now. Try again in a minute."
TROUBLE = "The assistant is having trouble at the moment. Try again shortly."


class Usage(Protocol):
    """The subset of the SDK's usage object this module reads."""

    input_tokens: int
    output_tokens: int


#: Streaming lifts the HTTP-timeout constraint, so the ceiling can be generous — a turn
#: that calls two tools and then writes a real answer needs the room.
STREAM_MAX_TOKENS = 16000

#: What Anthropic said when the morning check asked about the configured model (AK1, D55-01):
#: all well, the key refused (401), the key refused that model (403), the model no longer
#: served (404), or no usable answer at all (a server error, a timeout, no connection).
Access = Literal["ok", "key_refused", "not_allowed", "model_gone", "no_answer"]

#: Seconds for each try of the morning check. The SDK tries twice more on a timeout, a 429 or
#: a 5xx, so a check that cannot get through still ends inside two minutes.
ACCESS_TIMEOUT_S = 20.0


@dataclass
class TurnEvent:
    """One thing that happened while a turn streamed.

    `text` arrives many times, then exactly one `done` (carrying the assembled message and
    its accounting) **or** one `error`. The caller forwards the first kind to the browser
    and acts on the second.
    """

    kind: Literal["text", "done", "error"]
    text: str = ""
    message: Any = None
    reply: AiReply | None = None
    error: str | None = None
    #: On `error`: the API's HTTP status (``None`` when it was never reached) and its error
    #: type ("invalid_request_error", "rate_limit_error"…), so a failure is logged as what it was.
    status: int | None = None
    error_type: str | None = None


@dataclass
class AiReply:
    """One answer, with what it cost to produce."""

    text: str
    model: str
    input_tokens: int = 0
    output_tokens: int = 0
    cache_read_tokens: int = 0
    cache_write_tokens: int = 0
    cost_usd: Decimal = field(default_factory=lambda: Decimal("0"))
    stop_reason: str | None = None
    latency_ms: int = 0
    #: Set when the call failed. `text` is then a sentence a person can read.
    error: str | None = None


def _text_of(message: Any) -> str:
    """Join the text blocks of a response, ignoring thinking and tool blocks.

    `content` is a list of typed blocks and only some of them are text; reading
    `content[0].text` works right up until the first response that starts with a thinking
    block, which is a runtime `AttributeError` in front of a person.
    """
    return "".join(
        block.text
        for block in getattr(message, "content", [])
        if getattr(block, "type", "") == "text"
    ).strip()


def _int_field(usage: Any, name: str) -> int:
    """Read an optional usage counter. Cache fields are absent when nothing was cached."""
    value = getattr(usage, name, None)
    return int(value) if isinstance(value, int) else 0


class ClaudeClient:
    """A thin wrapper that always returns an :class:`AiReply`, never raises.

    Not raising is deliberate. Every caller is answering a person who asked a question, and
    the useful outcomes are "here is the answer" and "here is why there isn't one" — an
    exception crossing this boundary becomes a 500 and tells them neither.
    """

    def __init__(self, client: anthropic.AsyncAnthropic | None = None) -> None:
        self._client = client
        self._model = settings.ai_model

    @property
    def configured(self) -> bool:
        """Whether this deployment can talk to Claude at all.

        Asked by the readiness endpoint. A key that lives only in a Railway variable has
        nothing testing it — the lesson `STATUS.md` records against the TMDB outage.
        """
        return bool(self._client or settings.anthropic_api_key)

    def _resolve(self) -> anthropic.AsyncAnthropic | None:
        if self._client is not None:
            return self._client
        if not settings.anthropic_api_key:
            return None
        self._client = anthropic.AsyncAnthropic(api_key=settings.anthropic_api_key)
        return self._client

    async def check_access(self) -> tuple[Access, str]:
        """Whether Anthropic still takes this deployment's key, for its model (AK1, D55-01).

        Asks the Models API about the configured model: free, no tokens, nothing sent to the
        model. Before this, a dead key or a retired model showed only when someone asked, as
        on 7 Dec. Returns the outcome and, for ``no_answer``, what went wrong (a status or an
        exception's type, never its text). Never raises, like everything on this class.
        """
        client = self._resolve()
        if client is None:
            return "no_answer", "no key"
        try:
            await client.with_options(timeout=ACCESS_TIMEOUT_S).models.retrieve(self._model)
        except anthropic.AuthenticationError:
            outcome: tuple[Access, str] = ("key_refused", "401")
        except anthropic.PermissionDeniedError:
            outcome = ("not_allowed", "403")
        except anthropic.NotFoundError:
            outcome = ("model_gone", "404")
        except anthropic.APIStatusError as exc:
            outcome = ("no_answer", f"status {exc.status_code}")
        except anthropic.APIConnectionError as exc:
            outcome = ("no_answer", type(exc).__name__)
        else:
            return "ok", ""
        logger.warning("assistant_access", model=self._model, outcome=outcome[0], why=outcome[1])
        return outcome

    async def ask(
        self,
        prompt: str,
        *,
        history: list[MessageParam] | None = None,
        system: str | None = None,
        max_tokens: int = MAX_TOKENS,
        effort: Effort = DEFAULT_EFFORT,
    ) -> AiReply:
        """Ask one question and return the answer with its token and cost accounting."""
        client = self._resolve()
        if client is None:
            return AiReply(
                text=(
                    "The assistant is not configured on the server yet, so there is "
                    "nothing to ask. Nothing else in the app is affected."
                ),
                model=self._model,
                error="ANTHROPIC_API_KEY is not set",
            )

        messages: list[MessageParam] = [*(history or []), {"role": "user", "content": prompt}]
        started = time.perf_counter()
        try:
            message = await client.messages.create(
                model=self._model,
                max_tokens=max_tokens,
                system=system or SYSTEM_PROMPT,
                # Adaptive is the only on-mode on the Claude 5 family; `budget_tokens`
                # is removed and returns a 400.
                thinking=ThinkingConfigAdaptiveParam(type="adaptive"),
                output_config=OutputConfigParam(effort=effort),
                messages=messages,
            )
        except anthropic.APIStatusError as exc:
            return self._failure(_describe(exc), exc, started, friendly=_friendly_for(exc))
        except anthropic.APIConnectionError as exc:
            return self._failure(
                "connection error",
                exc,
                started,
                friendly=UNREACHABLE,
            )

        usage = getattr(message, "usage", None)
        input_tokens = _int_field(usage, "input_tokens")
        output_tokens = _int_field(usage, "output_tokens")
        cache_read = _int_field(usage, "cache_read_input_tokens")
        cache_write = _int_field(usage, "cache_creation_input_tokens")
        model_used = getattr(message, "model", self._model)

        reply = AiReply(
            text=_text_of(message),
            model=model_used,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            cache_read_tokens=cache_read,
            cache_write_tokens=cache_write,
            # Priced by the configured id, not the one the response names: an alias can answer
            # under a dated id (Haiku 4.5 does) that the table does not hold, which priced every
            # call at $0 and left the cost cap unable to bind (AI45-08).
            cost_usd=estimate_cost_usd(
                self._model,
                input_tokens=input_tokens,
                output_tokens=output_tokens,
                cache_read_tokens=cache_read,
                cache_write_tokens=cache_write,
            ),
            stop_reason=getattr(message, "stop_reason", None),
            latency_ms=int((time.perf_counter() - started) * 1000),
        )

        # A safety decline arrives as a **200** with `stop_reason: "refusal"`, so reading
        # `content` without checking would hand the person an empty answer and no reason.
        if reply.stop_reason == "refusal":
            reply.text = DECLINED
        elif not reply.text:
            reply.text = "The assistant returned an empty answer. Try asking again."

        logger.info(
            "ai_reply",
            model=reply.model,
            input_tokens=reply.input_tokens,
            output_tokens=reply.output_tokens,
            cost_usd=str(reply.cost_usd),
            latency_ms=reply.latency_ms,
            stop_reason=reply.stop_reason,
        )
        return reply

    async def stream_turn(
        self,
        messages: list[MessageParam],
        *,
        tools: list[ToolParam] | None = None,
        tool_choice: ToolChoiceParam | None = None,
        system: str | None = None,
        max_tokens: int = STREAM_MAX_TOKENS,
        effort: Effort = DEFAULT_EFFORT,
    ) -> AsyncIterator[TurnEvent]:
        """Stream one turn, yielding text as it arrives and the final message at the end.

        **Streaming rather than `create`, because §9.3's acceptance is that the response
        "renders progressively"** — and because a turn that calls tools and then writes a
        long answer is exactly the shape that hits an HTTP timeout without it.

        The final message is *yielded* rather than returned: an async generator cannot
        return a value, and the caller needs both halves — the deltas to forward to the
        browser, and the assembled message to persist and inspect for tool calls.
        """
        client = self._resolve()
        if client is None:
            yield TurnEvent(
                kind="error",
                text=(
                    "The assistant is not configured on the server yet. Nothing else in "
                    "the app is affected."
                ),
                error="ANTHROPIC_API_KEY is not set",
            )
            return

        started = time.perf_counter()
        try:
            async with client.messages.stream(
                model=self._model,
                max_tokens=max_tokens,
                system=system or SYSTEM_PROMPT,
                thinking=ThinkingConfigAdaptiveParam(type="adaptive"),
                output_config=OutputConfigParam(effort=effort),
                tools=tools or [],
                # `{"type": "none"}` on a question's last round makes the model answer with
                # what it has rather than ask for another tool it will never get (AI45-05).
                tool_choice=tool_choice if tool_choice is not None else anthropic.omit,
                messages=messages,
            ) as stream:
                async for chunk in stream.text_stream:
                    yield TurnEvent(kind="text", text=chunk)
                final = await stream.get_final_message()
        except anthropic.APIStatusError as exc:
            error_type = _error_type(exc)
            logger.warning(
                "ai_stream_failed",
                status=exc.status_code,
                error_type=error_type,
                error=str(exc)[:300],
            )
            yield TurnEvent(
                kind="error",
                text=_friendly_for(exc),
                error=_describe(exc),
                status=exc.status_code,
                error_type=error_type,
            )
            return
        except anthropic.APIConnectionError as exc:
            logger.warning("ai_stream_unreachable", error=str(exc)[:300])
            yield TurnEvent(
                kind="error",
                text=UNREACHABLE,
                error=f"connection error: {exc}"[:1000],
                error_type=type(exc).__name__,
            )
            return
        except httpx2.TransportError as exc:
            # A reply that drops or stalls once it has started (AS10, AI58-02). The SDK does
            # not wrap this one: Anthropic's error reference lists a stream broken midway as
            # the HTTP library's own `TransportError`, outside `APIError`. Before, it escaped
            # the chat loop, left no usage row, and the daily check read green while a phone
            # with poor signal failed every question. Now it is a connection failure like
            # any other: the person reads the same sentence, the row is written.
            logger.warning("ai_stream_dropped", error_type=type(exc).__name__, error=str(exc)[:300])
            yield TurnEvent(
                kind="error",
                text=UNREACHABLE,
                error=f"{DROPPED}: {type(exc).__name__} {exc}"[:1000],
                error_type=type(exc).__name__,
            )
            return

        usage = getattr(final, "usage", None)
        input_tokens = _int_field(usage, "input_tokens")
        output_tokens = _int_field(usage, "output_tokens")
        cache_read = _int_field(usage, "cache_read_input_tokens")
        cache_write = _int_field(usage, "cache_creation_input_tokens")
        model_used = getattr(final, "model", self._model)

        yield TurnEvent(
            kind="done",
            message=final,
            reply=AiReply(
                text=_text_of(final),
                model=model_used,
                input_tokens=input_tokens,
                output_tokens=output_tokens,
                cache_read_tokens=cache_read,
                cache_write_tokens=cache_write,
                # By the configured id, as `ask` prices (AI45-08).
                cost_usd=estimate_cost_usd(
                    self._model,
                    input_tokens=input_tokens,
                    output_tokens=output_tokens,
                    cache_read_tokens=cache_read,
                    cache_write_tokens=cache_write,
                ),
                stop_reason=getattr(final, "stop_reason", None),
                latency_ms=int((time.perf_counter() - started) * 1000),
            ),
        )

    def _failure(self, kind: str, exc: Exception, started: float, *, friendly: str) -> AiReply:
        latency = int((time.perf_counter() - started) * 1000)
        logger.warning("ai_call_failed", kind=kind, error=str(exc)[:300], latency_ms=latency)
        return AiReply(
            text=friendly,
            model=self._model,
            latency_ms=latency,
            error=f"{kind}: {exc}"[:1000],
        )


def _error_type(exc: anthropic.APIStatusError) -> str:
    """The API's own error type ("invalid_request_error"), or the SDK's class name."""
    body = exc.body
    if isinstance(body, dict):
        error = body.get("error")
        if isinstance(error, dict) and isinstance(error.get("type"), str):
            return str(error["type"])
    return type(exc).__name__


def _retry_after(exc: anthropic.APIStatusError) -> str | None:
    return exc.response.headers.get("retry-after") if exc.response is not None else None


def _error_field(exc: anthropic.APIStatusError, name: str) -> str:
    """One string field of the API's error object ("message"), or empty."""
    body = exc.body
    error = body.get("error") if isinstance(body, dict) else None
    value = error.get(name) if isinstance(error, dict) else None
    return value if isinstance(value, str) else ""


def _error_code(exc: anthropic.APIStatusError) -> str:
    """The API's `error.details.error_code` ("enforced_spend_limit_reached"), or empty."""
    body = exc.body
    error = body.get("error") if isinstance(body, dict) else None
    details = error.get("details") if isinstance(error, dict) else None
    code = details.get("error_code") if isinstance(details, dict) else None
    return code if isinstance(code, str) else ""


#: The money limits Anthropic answers with, named for the admin's row (AS10, AI58-03).
SPEND_LIMIT = "the spend limit set in the Claude Console was reached"
SPEND_CAP = "the usage tier's monthly spend cap was reached"
BILLING = "Anthropic refused the account's billing"

#: How the admin's daily-check row begins when the last failure is one of these (AS10). Home
#: shows a row's first two lines on a phone, so the cause leads and the detail follows; the
#: row's first form put it last, where a phone cut it off.
FAILURE_LEADS = {
    SPEND_LIMIT: "The spend limit set in the Claude Console stopped the assistant",
    SPEND_CAP: "The usage tier's monthly spend cap stopped the assistant",
    BILLING: "Anthropic refused the account's billing, which stopped the assistant",
    DROPPED: "A lost connection cut off the assistant's reply",
}


def _money_limit(exc: anthropic.APIStatusError) -> str | None:
    """Which money limit stopped the call, if one did (AS10, AI58-03).

    Anthropic's error reference (read 25 Dec): a spend limit you set answers **400
    `invalid_request_error`**, the type a malformed request has, with a message beginning
    "You have reached your specified (workspace) API usage limits"; the usage tier's monthly
    cap answers **429 `rate_limit_error`** with `error_code` "enforced_spend_limit_reached",
    no `retry-after`, and a message beginning "You have reached your API usage limits";
    billing answers **402 `billing_error`**. The admin read "invalid request" for the first
    and looked for a bug. The message is read only where no code says it.
    """
    message = _error_field(exc, "message")
    if _error_code(exc) == "enforced_spend_limit_reached":
        return SPEND_CAP
    if exc.status_code == 402 or _error_type(exc) == "billing_error":
        return BILLING
    if exc.status_code == 400 and message.startswith("You have reached your specified"):
        return SPEND_LIMIT
    if (
        exc.status_code == 429
        and not _retry_after(exc)
        and message.startswith("You have reached your API usage limits")
    ):
        return SPEND_CAP
    return None


def _describe(exc: anthropic.APIStatusError) -> str:
    """What the usage log records: status, type, any money limit by name, and the API's
    message, bounded. The daily check's row shows what comes before the first colon."""
    named = _money_limit(exc)
    head = f"{exc.status_code} {_error_type(exc)}" + (f", {named}" if named else "")
    return f"{head}: {exc}"[:1000]


def _friendly_for(exc: anthropic.APIStatusError) -> str:
    """What to show a person for a failed call, from the error itself (AS10)."""
    return _friendly(
        exc.status_code,
        _retry_after(exc),
        error_type=_error_type(exc),
        money_limit=_money_limit(exc) is not None,
    )


def _friendly(
    status_code: int,
    retry_after: str | None = None,
    *,
    error_type: str | None = None,
    money_limit: bool = False,
) -> str:
    """What to show a person for a failure. Never the raw error (AI45-04).

    **The error's own type is read before the status** (AS10, AI58-03): an error that
    arrives after the stream has started carries the stream's 200, so an overload mid-reply
    told the person the admin would fix it, when a minute's wait would have done.

    A money limit lasts until the admin acts, so the person is told the admin knows. A 429
    with ``retry-after`` is a passing rate limit; one without is a spend cap, which lasts until
    access resumes, so waiting a minute would not help. 400, 401, 402, 403, 404 and 413 are
    faults in the key, the account, the model or the request: rephrasing fails the same way
    every time.
    """
    if money_limit:
        return CRAIG_HAS_BEEN_TOLD
    if error_type == "overloaded_error":
        return BUSY
    if error_type == "rate_limit_error" and (retry_after or status_code < 400):
        return BUSY
    if error_type in ("api_error", "timeout_error"):
        return TROUBLE
    if status_code == 429 and retry_after:
        return BUSY
    if status_code >= 500:
        return TROUBLE
    return CRAIG_HAS_BEEN_TOLD
