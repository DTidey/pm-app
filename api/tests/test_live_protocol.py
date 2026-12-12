"""The protocol helpers and the limits -- packet 027 AC2 and AC3. No Docker.

P (ARCHITECTURE.md 6.8, DEC-45.12): 16 KiB and 20 messages per second for incoming messages, 500
frames or 1 MiB for the outbound queue, 10 connections per session, and the hand-off batch budget
of 50 frames or 256 KiB (spec 025 section d2). New (spec 027): the close reasons and codes.
"""

from __future__ import annotations

import json
import uuid
from typing import Any, cast

import pytest

from access_support import LIMITS
from pm.live import registry as registry_module
from pm.live.connection import LiveConnection
from pm.live.handoff import BATCH_BYTES, BATCH_FRAMES, batch
from pm.live.outqueue import QUEUE_BYTES, QUEUE_FRAMES
from pm.live.protocol import (
    CLOSE_CODES,
    HEARTBEAT,
    MAX_MESSAGE_BYTES,
    MAX_MESSAGES_PER_SECOND,
    CloseReason,
    MessageGate,
    frame,
    hello_token,
)
from pm.live.registry import LiveRegistry
from pm.live.stats import LiveStats


def _connection(session_id: uuid.UUID | None = None) -> LiveConnection:
    """A connection object that never runs: the queue and the close request only."""
    return LiveConnection(
        cast(Any, None),
        cast(Any, None),
        LIMITS,
        session_id or uuid.uuid7(),
        uuid.uuid7(),
        LiveStats(),
        MessageGate(),
    )


def _reason(connection: LiveConnection) -> CloseReason | None:
    return connection._close_reason


# AC2: the hello message has exactly the type and a string token
@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ('{"type": "hello", "csrf_token": "abc"}', "abc"),
        ('{"csrf_token": "abc", "type": "hello"}', "abc"),
        ('{"type": "hello", "csrf_token": "abc", "extra": 1}', None),
        ('{"type": "Hello", "csrf_token": "abc"}', None),
        ('{"type": "hello", "csrf_token": null}', None),
        ('{"type": "hello"}', None),
        ('"hello"', None),
        ("{", None),
        ("", None),
    ],
)
def test_hello_token(text: str, expected: str | None) -> None:
    assert hello_token(text) == expected


# Round 2, finding 4 (AC2): a parser RecursionError is a protocol error. On Python 3.14.10,
# nesting that fits in 16 KiB parses without one, so this calls the parser past the size limit.
def test_hello_token_deep_nesting() -> None:
    assert hello_token("[" * 100_000 + "]" * 100_000) is None


# Round 2, finding 4 (AC2): only a URL-safe base64 token reaches the constant-time comparison
@pytest.mark.parametrize("token", ["\ud800", "café", "a b", "a" * 129, "", "abc=="])
def test_hello_token_alphabet(token: str) -> None:
    expected = token if token == "abc==" else None
    assert hello_token(json.dumps({"type": "hello", "csrf_token": token})) == expected


# AC3: the size limit is 16 KiB of UTF-8, inclusive
def test_message_size_limit() -> None:
    assert MAX_MESSAGE_BYTES == 16 * 1024
    assert MessageGate().refusal({"text": "x" * MAX_MESSAGE_BYTES}, 0.0) is None
    too_big = {"text": "x" * (MAX_MESSAGE_BYTES + 1)}
    assert MessageGate().refusal(too_big, 0.0) is CloseReason.MESSAGE_TOO_BIG
    # adversarial: multi-byte characters count as bytes, not characters
    wide = {"text": "é" * (MAX_MESSAGE_BYTES // 2 + 1)}
    assert MessageGate().refusal(wide, 0.0) is CloseReason.MESSAGE_TOO_BIG


# AC3: 20 messages in one second pass, the 21st closes. After one second the window is free.
def test_message_rate_limit() -> None:
    gate = MessageGate()
    for number in range(MAX_MESSAGES_PER_SECOND):
        assert gate.refusal({"text": "{}"}, number * 0.01) is None
    assert gate.refusal({"text": "{}"}, 0.5) is CloseReason.RATE_LIMIT
    later = MessageGate()
    for number in range(MAX_MESSAGES_PER_SECOND):
        assert later.refusal({"text": "{}"}, number * 0.01) is None
    assert later.refusal({"text": "{}"}, 1.5) is None


# AC2 adversarial: a binary message is a protocol error
def test_binary_message_refused() -> None:
    assert MessageGate().refusal({"bytes": b"{}"}, 0.0) is CloseReason.PROTOCOL


# AC2: the close codes. A slow client and a disconnect send no close frame.
def test_close_codes() -> None:
    assert CLOSE_CODES == {
        CloseReason.SESSION_ENDED: 4001,
        CloseReason.UNAVAILABLE: 4002,
        CloseReason.CONNECTION_LIMIT: 4003,
        CloseReason.PROTOCOL: 1008,
        CloseReason.RATE_LIMIT: 1008,
        CloseReason.MESSAGE_TOO_BIG: 1009,
    }
    assert CloseReason.SLOW_CLIENT not in CLOSE_CODES
    assert CloseReason.DISCONNECTED not in CLOSE_CODES


# AC3: frames are compact JSON with a type. The heartbeat holds nothing else.
def test_frames() -> None:
    assert json.loads(HEARTBEAT) == {"type": "heartbeat"}
    assert frame("x", sub="s1") == '{"type":"x","sub":"s1"}'


# AC4: the batch budget is 50 frames or 256 KiB, and always at least one frame
@pytest.mark.parametrize(
    ("sizes", "expected"),
    [
        ([10] * 120, BATCH_FRAMES),
        ([10] * 7, 7),
        ([100 * 1024] * 5, 2),
        ([BATCH_BYTES] * 3, 1),
        ([BATCH_BYTES + 1], 1),
        ([BATCH_BYTES // 2, BATCH_BYTES // 2, 1], 2),
    ],
)
def test_batch_budget(sizes: list[int], expected: int) -> None:
    assert batch(["{}"] * len(sizes), sizes) == expected


# AC3: the queue holds 500 frames. The 501st aborts the connection as a slow client.
def test_queue_frame_limit() -> None:
    connection = _connection()
    for _ in range(QUEUE_FRAMES):
        assert connection.enqueue("{}")
    assert not connection.enqueue("{}")
    assert connection._close_reason is CloseReason.SLOW_CLIENT


# AC3: the queue holds 1 MiB. A frame that does not fit aborts as a slow client.
def test_queue_byte_limit() -> None:
    connection = _connection()
    assert connection.enqueue("x" * (QUEUE_BYTES - 10))
    assert not connection.enqueue("x" * 11)
    assert connection._close_reason is CloseReason.SLOW_CLIENT
    assert not connection.enqueue("{}")  # nothing more after the close request


# AC3 adversarial: a slow client wins over an earlier reason, because a stalled socket cannot take
# a close frame. Other reasons do not replace the first one.
def test_close_reason_precedence() -> None:
    connection = _connection()
    connection.request_close(CloseReason.PROTOCOL)
    connection.request_close(CloseReason.SESSION_ENDED)
    assert _reason(connection) is CloseReason.PROTOCOL
    connection.request_close(CloseReason.SLOW_CLIENT)
    assert _reason(connection) is CloseReason.SLOW_CLIENT


# AC3: the eleventh connection of one session closes the oldest one. Other sessions do not count.
def test_session_limit() -> None:
    registry = LiveRegistry(cast(Any, None), LIMITS, LiveStats())
    session = uuid.uuid7()
    connections = [_connection(session) for _ in range(registry_module.MAX_SESSION_CONNECTIONS)]
    for connection in connections:
        registry.add(connection)
    registry.add(_connection())
    assert not any(connection.closing for connection in connections)
    registry.add(_connection(session))
    assert [connection.closing for connection in connections] == [True] + [False] * 9
    assert connections[0]._close_reason is CloseReason.CONNECTION_LIMIT


# AC3: a waiting connection holds a place, and a full process refuses
def test_process_limit(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(registry_module, "MAX_CONNECTIONS", 2)
    registry = LiveRegistry(cast(Any, None), LIMITS, LiveStats())
    registry.add(_connection())
    with registry.waiting() as first:
        assert first
        with registry.waiting() as second:
            assert not second
    with registry.waiting() as again:
        assert again
