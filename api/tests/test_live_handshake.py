"""The live handshake and `hello` -- packet 027 AC2.

DEC-45.5 (C), spec 025 section a: the `Origin` check, the subprotocol `pm.live.v1`, the session
check (AC-27 rule 1) and the CSRF token in the first `hello` message. Steps 2 to 4 have one refused
form: `403` with an empty body. A full process gets `503` (P, ARCHITECTURE.md 6.8). A real Uvicorn
server and a real `websockets` client.
"""

from __future__ import annotations

import json
from collections.abc import AsyncIterator
from typing import Any

import pytest
from fastapi import FastAPI
from websockets.exceptions import InvalidStatus

from access_support import World, run
from live_support import (
    close_of,
    dial,
    frames_until_close,
    hello,
    live_client,
    only_connection,
    records_of,
    serve,
    set_absolute_deadline,
    until,
)
from pm.auth.tokens import csrf_token, session_token_hash
from pm.live import connection as connection_module
from pm.live import protocol, registry
from pm.live.protocol import SUBPROTOCOL


@pytest.fixture
async def url(app: FastAPI) -> AsyncIterator[str]:
    async with serve(app) as found:
        yield found


async def _token(app: FastAPI, world: World, name: str = "contributor") -> str:
    token = (await world.browser(app, name)).session_token
    assert token is not None
    return token


async def _refused(url: str, token: str | None, **kwargs: Any) -> InvalidStatus:
    with pytest.raises(InvalidStatus) as refused:
        async with dial(url, token, **kwargs):
            pass
    return refused.value


# AC2: a valid handshake gets 101 with pm.live.v1. After hello, heartbeats arrive.
async def test_valid_handshake(
    app: FastAPI, world: World, url: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(connection_module, "HEARTBEAT_SECONDS", 0.1)
    token = await _token(app, world)
    async with live_client(url, token) as client:
        assert client.subprotocol == SUBPROTOCOL
        assert client.response is not None and client.response.status_code == 101
        connection = await only_connection(app)
        assert connection.user_id == world.users["contributor"]
        for _ in range(3):
            assert json.loads(await client.recv()) == {"type": "heartbeat"}


# AC2 edge: the subprotocol offered after another value is accepted alone
async def test_subprotocol_among_others(app: FastAPI, world: World, url: str) -> None:
    token = await _token(app, world)
    async with live_client(url, token, subprotocols=("x-other", SUBPROTOCOL)) as client:
        assert client.subprotocol == SUBPROTOCOL


REFUSALS: dict[str, dict[str, Any]] = {
    "wrong origin": {"origin": "https://evil.example"},
    "origin with a path": {"origin": "https://pm.test.invalid/x"},
    "null origin": {"origin": "null"},
    # Round 2 generalising check: urlsplit raises ValueError for a broken IPv6 literal
    "broken IPv6 origin": {"origin": "https://[::1"},
    "bad port origin": {"origin": "https://pm.test.invalid:99999"},
    "no origin": {"origin": None},
    "no subprotocol": {"subprotocols": None},
    "other subprotocol": {"subprotocols": ("pm.live.v2",)},
}


# AC2: a wrong origin or subprotocol gets the one refused form, 403 with an empty body
@pytest.mark.parametrize("case", sorted(REFUSALS))
async def test_refused_handshake(app: FastAPI, world: World, url: str, case: str) -> None:
    refused = await _refused(url, await _token(app, world), **REFUSALS[case])
    assert (refused.response.status_code, refused.response.body) == (403, b"")


# AC2 adversarial: two Origin headers, one of them correct, are refused. The websockets server
# protocol refuses a repeated Origin with 400 before the application runs.
async def test_two_origin_headers_refused(app: FastAPI, world: World, url: str) -> None:
    token = await _token(app, world)
    refused = await _refused(url, token, headers={"Origin": "https://evil.example"})
    assert refused.response.status_code == 400
    assert len(app.state.live_registry) == 0


# AC2 (AC-27 rule 1): no cookie, an unknown token, an expired session and a suspended user get the
# same form as a wrong origin
@pytest.mark.parametrize("case", ["no cookie", "unknown", "expired", "revoked", "suspended"])
async def test_refused_session(app: FastAPI, world: World, url: str, case: str) -> None:
    name = "suspended" if case == "suspended" else "contributor"
    token: str | None = await _token(app, world, name)
    if case == "no cookie":
        token = None
    elif case == "unknown":
        token = "not-a-session"
    elif case == "expired":
        assert token is not None
        await set_absolute_deadline(world.engine, token, -1)
    elif case == "revoked":
        assert token is not None
        await run(
            world.engine,
            "UPDATE session SET revoked_at = now() WHERE token_hash = :h",
            h=session_token_hash(token),
        )
    refused = await _refused(url, token)
    assert (refused.response.status_code, refused.response.body) == (403, b"")


# AC2 (P, ARCHITECTURE.md 6.8): a full process refuses with 503 and Retry-After, before any
# session check, so an unknown cookie gets the same answer
async def test_process_limit(
    app: FastAPI, world: World, url: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(registry, "MAX_CONNECTIONS", 1)
    token = await _token(app, world)
    async with live_client(url, token):
        await only_connection(app)
        for cookie in (token, "not-a-session"):
            refused = await _refused(url, cookie)
            assert refused.response.status_code == 503
            assert refused.response.headers["Retry-After"] == "1"


# AC2: a connection that waits for hello holds a place of the process limit
async def test_waiting_connection_counts(
    app: FastAPI, world: World, url: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(registry, "MAX_CONNECTIONS", 1)
    token = await _token(app, world)
    async with dial(url, token):
        refused = await _refused(url, token)
        assert refused.response.status_code == 503


async def _closed_after(url: str, token: str, *messages: str | bytes) -> tuple[Any, Any]:
    async with dial(url, token) as client:
        for message in messages:
            await client.send(message)
        return await close_of(client)


# AC2: a wrong token, a malformed hello, another message type and a binary hello close with
# protocol (1008)
@pytest.mark.parametrize(
    "message",
    [
        '{"type": "hello", "csrf_token": "wrong"}',
        '{"type": "hello"}',
        '{"type": "hello", "csrf_token": 1}',
        '{"type": "subscribe", "topic": "x"}',
        "not json",
        "[]",
        b"\x00",
    ],
)
async def test_bad_hello(app: FastAPI, world: World, url: str, message: str | bytes) -> None:
    token = await _token(app, world)
    assert await _closed_after(url, token, message) == (1008, "protocol")
    await until(lambda: len(app.state.live_registry) == 0)


# AC2 adversarial: the right token with an extra key is refused; the CSRF token of another
# session is refused
async def test_hello_strict(app: FastAPI, world: World, url: str) -> None:
    token = await _token(app, world)
    other = await _token(app, world, "owner")
    extra = json.dumps({"type": "hello", "csrf_token": csrf_token(token), "x": 1})
    assert await _closed_after(url, token, extra) == (1008, "protocol")
    swapped = json.dumps({"type": "hello", "csrf_token": csrf_token(other)})
    assert await _closed_after(url, token, swapped) == (1008, "protocol")


# AC2: no hello within the limit closes with protocol
async def test_hello_timeout(
    app: FastAPI, world: World, url: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(protocol, "HELLO_SECONDS", 0.3)
    monkeypatch.setattr("pm.live.router.HELLO_SECONDS", 0.3)
    token = await _token(app, world)
    assert await _closed_after(url, token) == (1008, "protocol")


# AC2 and AC3: a message after hello closes the connection. Packet 027 knows no other message.
async def test_message_after_hello(app: FastAPI, world: World, url: str) -> None:
    token = await _token(app, world)
    async with live_client(url, token) as client:
        await only_connection(app)
        await hello(client, token)
        assert await close_of(client) == (1008, "protocol")


# AC3: a hello of more than 16 KiB closes with message_too_big (1009)
# Round 3 finding 7: at the deployed --ws-max-size 16384, Uvicorn's websockets protocol closes the
# connection itself, with 1009 and the library's reason, before the application sees the message.
async def test_hello_too_big(app: FastAPI, world: World, url: str) -> None:
    token = await _token(app, world)
    big = json.dumps({"type": "hello", "csrf_token": "x" * (16 * 1024)})
    assert await _closed_after(url, token, big) == (1009, "frame exceeds limit of 16384 bytes")
    await until(lambda: len(app.state.live_registry) == 0)


# Round 3 finding 7: a message of exactly 16 KiB passes the deployed server limit and reaches the
# application, so both limits agree at the boundary
async def test_message_at_the_limit(app: FastAPI, world: World, url: str) -> None:
    token = await _token(app, world)
    head, tail = '{"type": "hello", "csrf_token": "', '"}'
    exact = head + "x" * (16 * 1024 - len(head) - len(tail)) + tail
    assert len(exact.encode()) == 16 * 1024
    assert await _closed_after(url, token, exact) == (1008, "protocol")


# AC3: with a higher server limit, the application check closes with message_too_big
async def test_hello_too_big_app_check(app: FastAPI, world: World) -> None:
    token = await _token(app, world)
    big = json.dumps({"type": "hello", "csrf_token": "x" * (16 * 1024)})
    async with serve(app, ws_max_size=1 << 24) as wide:
        assert await _closed_after(wide, token, big) == (1009, "message_too_big")


# AC2: a refused handshake and a refused hello leave no connection behind
async def test_nothing_left_after_refusals(app: FastAPI, world: World, url: str) -> None:
    token = await _token(app, world)
    await _refused(url, token, origin="https://evil.example")
    async with dial(url, token) as client:
        await client.send("nope")
        await frames_until_close(client)
    await until(lambda: len(app.state.live_registry) == 0)
    assert app.state.live_registry._waiting == 0


# Round 2, finding 4 (AC2): deep nesting within 16 KiB and a token with an unpaired surrogate
# (a JSON escape) close with protocol. Nothing ends abnormally and no traceback is logged.
@pytest.mark.parametrize(
    "message",
    [
        "[" * 8000 + "]" * 8000,
        '{"type": "hello", "csrf_token": "' + "[" * 4000 + '"}',
        '{"type": "hello", "csrf_token": "\\ud800"}',
        '{"type": "hello", "csrf_token": "caf\u00e9"}',
        '{"type": "hello", "csrf_token": "a b"}',
    ],
    ids=["deep nesting", "brackets in token", "unpaired surrogate", "non-ASCII", "space"],
)
async def test_hostile_hello(app: FastAPI, world: World, url: str, message: str) -> None:
    token = await _token(app, world)
    with records_of("uvicorn.error", "pm.live") as records:
        assert await _closed_after(url, token, message) == (1008, "protocol")
        await until(lambda: len(app.state.live_registry) == 0)
    assert not [record for record in records if record.exc_info]
    assert not [record for record in records if "Exception in ASGI" in record.getMessage()]
