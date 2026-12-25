"""api.anthropic.com — a recorded model.

It speaks the real Messages streaming format (``message_start`` … ``message_stop``) so the real
``anthropic`` SDK parses it, and it checks what it is sent the way the real API does: an
assistant block carrying a field the API does not accept (the SDK-only ``parsed_output`` that
broke every follow-up until Batch X7) is refused with the API's own 400.

What it says comes from the scenario, else it echoes the question::

    {"anthropic": {"rules": [
        {"lastUserContains": "i watched", "toolUse": {"name": "log_watch",
                                                      "input": {"title": "...", "rating": 4}}},
        {"lastIsToolResult": true, "text": "Done."}]}}

Every request is logged as ``kind: "model"`` with the roles and block types it carried, so a
case can say the second message really carried the first answer.

The morning check's question about the key (AK1) is the Models API's ``GET /v1/models/<id>``,
answered as the real API answers it, and logged as ``kind: "model-info"``. A scenario can make
it fail with the status the real API would send::

    {"anthropic": {"modelInfo": {"status": 401}}}

A rule can also make a streamed reply fail once it has begun (AS10, AI58-02 and -03):
``"drop": true`` sends the first words and then breaks the connection, as a phone losing its
signal does (the SDK raises the HTTP library's own ``ReadError``); ``"errorEvent":
{"type": "overloaded_error"}`` sends the first words and then the API's mid-stream error
event, whose HTTP status is the stream's 200::

    {"anthropic": {"rules": [{"lastUserContains": "garage", "text": "Here are", "drop": true}]}}
"""

from __future__ import annotations

import json
from typing import Any
from uuid import uuid4

import httpx

HOSTS = ("api.anthropic.com",)

#: The header that asks ``core`` to break the connection after this response's bytes (AS10).
#: Only the fake world reads it; ``core`` takes it off before the SDK sees the response.
DROP_HEADER = "x-outside-world-drop"

#: The only fields the API accepts on a text block it is sent back. Anything else is a 400.
_TEXT_FIELDS = {"type", "text", "cache_control", "citations"}


def _blocks(message: dict[str, Any]) -> list[dict[str, Any]]:
    content = message.get("content")
    if isinstance(content, str):
        return [{"type": "text", "text": content}]
    return [block for block in content or [] if isinstance(block, dict)]


def _last_user_text(messages: list[dict[str, Any]]) -> str:
    for message in reversed(messages):
        if message.get("role") != "user":
            continue
        texts = [b.get("text", "") for b in _blocks(message) if b.get("type") == "text"]
        if texts:
            return " ".join(texts)
    return ""


def _refusal(messages: list[dict[str, Any]]) -> str | None:
    for index, message in enumerate(messages):
        if message.get("role") != "assistant":
            continue
        for position, block in enumerate(_blocks(message)):
            if block.get("type") == "text":
                extra = sorted(set(block) - _TEXT_FIELDS)
                if extra:
                    where = f"messages.{index}.content.{position}.text.{extra[0]}"
                    return f"{where}: Extra inputs are not permitted"
    return None


def _sse(events: list[tuple[str, dict[str, Any]]]) -> bytes:
    return "".join(f"event: {name}\ndata: {json.dumps(data)}\n\n" for name, data in events).encode()


def _stream(model: str, text: str | None, tool: dict[str, Any] | None) -> bytes:
    events: list[tuple[str, dict[str, Any]]] = [
        (
            "message_start",
            {
                "type": "message_start",
                "message": {
                    "id": "msg_e2e",
                    "type": "message",
                    "role": "assistant",
                    "model": model,
                    "content": [],
                    "stop_reason": None,
                    "stop_sequence": None,
                    "usage": {"input_tokens": 120, "output_tokens": 1},
                },
            },
        )
    ]
    index = 0
    if text:
        events.append(
            (
                "content_block_start",
                {
                    "type": "content_block_start",
                    "index": index,
                    "content_block": {"type": "text", "text": ""},
                },
            )
        )
        third = max(1, len(text) // 3)
        for start in range(0, len(text), third):
            events.append(
                (
                    "content_block_delta",
                    {
                        "type": "content_block_delta",
                        "index": index,
                        "delta": {"type": "text_delta", "text": text[start : start + third]},
                    },
                )
            )
        events.append(("content_block_stop", {"type": "content_block_stop", "index": index}))
        index += 1
    if tool:
        events.append(
            (
                "content_block_start",
                {
                    "type": "content_block_start",
                    "index": index,
                    "content_block": {
                        "type": "tool_use",
                        "id": f"toolu_e2e_{uuid4().hex}",
                        "name": tool["name"],
                        "input": {},
                    },
                },
            )
        )
        events.append(
            (
                "content_block_delta",
                {
                    "type": "content_block_delta",
                    "index": index,
                    "delta": {
                        "type": "input_json_delta",
                        "partial_json": json.dumps(tool["input"]),
                    },
                },
            )
        )
        events.append(("content_block_stop", {"type": "content_block_stop", "index": index}))
    events.append(
        (
            "message_delta",
            {
                "type": "message_delta",
                "delta": {"stop_reason": "tool_use" if tool else "end_turn", "stop_sequence": None},
                "usage": {"output_tokens": 40},
            },
        )
    )
    events.append(("message_stop", {"type": "message_stop"}))
    return _sse(events)


#: The error type the real API names for each status the morning check tells apart.
_ERROR_TYPES = {
    401: "authentication_error",
    403: "permission_error",
    404: "not_found_error",
    429: "rate_limit_error",
    529: "overloaded_error",
}


def _model_info(request: httpx.Request, world: Any) -> httpx.Response:
    """``GET /v1/models/<id>``: the model's card, or the failure the scenario names."""
    model = request.url.path.removeprefix("/v1/models/")
    world.log(kind="model-info", model=model)
    status = int(world.scenario().get("anthropic", {}).get("modelInfo", {}).get("status", 200))
    if status != 200:
        kind = _ERROR_TYPES.get(status, "api_error")
        return httpx.Response(
            status, json={"type": "error", "error": {"type": kind, "message": "recorded"}}
        )
    return httpx.Response(
        200,
        json={
            "type": "model",
            "id": model,
            "display_name": "A recorded model",
            "created_at": "2026-01-01T00:00:00Z",
            "max_input_tokens": 1000000,
            "max_tokens": 128000,
        },
    )


def handle(request: httpx.Request, world: Any) -> httpx.Response:
    if request.method == "GET" and request.url.path.startswith("/v1/models/"):
        return _model_info(request, world)
    if request.url.path != "/v1/messages" or request.method != "POST":
        world.log(kind="unknown", host=request.url.host, path=request.url.path)
        return httpx.Response(
            404,
            json={"type": "error", "error": {"type": "not_found_error", "message": "not faked"}},
        )

    body: dict[str, Any] = json.loads(request.content)
    messages: list[dict[str, Any]] = body.get("messages", [])
    world.log(
        kind="model",
        roles=[m.get("role") for m in messages],
        blocks=[[b.get("type") for b in _blocks(m)] for m in messages],
        lastUser=_last_user_text(messages)[:200],
        toolChoice=body.get("tool_choice"),
        stream=bool(body.get("stream")),
    )

    problem = _refusal(messages)
    if problem:
        return httpx.Response(
            400,
            json={"type": "error", "error": {"type": "invalid_request_error", "message": problem}},
        )

    last = messages[-1] if messages else {}
    last_is_result = any(b.get("type") == "tool_result" for b in _blocks(last))
    question = _last_user_text(messages)

    text: str | None = None
    tool: dict[str, Any] | None = None
    failure: dict[str, Any] = {}
    for rule in world.scenario().get("anthropic", {}).get("rules", []):
        if rule.get("lastIsToolResult") and not last_is_result:
            continue
        needle = rule.get("lastUserContains")
        if needle and (last_is_result or needle.lower() not in question.lower()):
            continue
        text, tool = rule.get("text"), rule.get("toolUse")
        failure = {key: rule[key] for key in ("drop", "errorEvent") if key in rule}
        break
    else:
        text = (
            "Done."
            if last_is_result
            else f"You asked: {question.strip()[:120]}. This answer is recorded."
        )

    model = body.get("model", "claude-sonnet-5")
    if not body.get("stream"):
        content: list[dict[str, Any]] = []
        if text:
            content.append({"type": "text", "text": text})
        if tool:
            content.append(
                {
                    "type": "tool_use",
                    "id": f"toolu_e2e_{uuid4().hex}",
                    "name": tool["name"],
                    "input": tool["input"],
                }
            )
        return httpx.Response(
            200,
            json={
                "id": "msg_e2e",
                "type": "message",
                "role": "assistant",
                "model": model,
                "content": content,
                "stop_reason": "tool_use" if tool else "end_turn",
                "stop_sequence": None,
                "usage": {"input_tokens": 120, "output_tokens": 40},
            },
        )
    if failure and body.get("stream"):
        return _failed_stream(model, text or "Here are", failure)
    return httpx.Response(
        200, content=_stream(model, text, tool), headers={"content-type": "text/event-stream"}
    )


def _failed_stream(model: str, text: str, failure: dict[str, Any]) -> httpx.Response:
    """The first words of a reply, then a broken connection or the API's error event (AS10)."""
    whole = _stream(model, text, None).split(b"\n\n")
    # message_start and content_block_start, then the rule's text as one delta: what the
    # person sees before the reply fails.
    delta = {
        "type": "content_block_delta",
        "index": 0,
        "delta": {"type": "text_delta", "text": text},
    }
    head = b"\n\n".join(whole[:2]) + b"\n\n" + _sse([("content_block_delta", delta)])
    headers = {"content-type": "text/event-stream"}
    if failure.get("drop"):
        headers[DROP_HEADER] = "1"
        return httpx.Response(200, content=head, headers=headers)
    error = {"type": "error", "error": {"message": "recorded", **failure["errorEvent"]}}
    return httpx.Response(
        200, content=head + f"event: error\ndata: {json.dumps(error)}\n\n".encode(), headers=headers
    )
