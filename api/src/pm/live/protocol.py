"""The `pm.live.v1` protocol: frames, close reasons and the incoming message limits (packet 027).

Spec 025 sections a, b and h. The client sends JSON text messages and the server JSON text frames,
each an object with a `type` key. `connection.closed {reason}` is the WebSocket close frame: its
code and reason text carry the reason, and it holds no data (spec 027, "Frames and close reasons").
"""

from __future__ import annotations

import json
import re
from collections import deque
from collections.abc import Mapping
from dataclasses import dataclass
from enum import StrEnum
from typing import Any

SUBPROTOCOL = "pm.live.v1"  # New (spec 025 section a): implements the `live/v1` schema

# P (ARCHITECTURE.md 6.8, DEC-45.12): incoming message limits
MAX_MESSAGE_BYTES = 16 * 1024
MAX_MESSAGES_PER_SECOND = 20
HELLO_SECONDS = 5.0  # New (spec 025 section a): the first message must come within 5 seconds


class CloseReason(StrEnum):
    SESSION_ENDED = "session_ended"
    UNAVAILABLE = "unavailable"
    CONNECTION_LIMIT = "connection_limit"
    PROTOCOL = "protocol"
    RATE_LIMIT = "rate_limit"
    MESSAGE_TOO_BIG = "message_too_big"
    SLOW_CLIENT = "slow_client"  # abort: no close frame
    DISCONNECTED = "disconnected"  # the client or the server already closed the socket


# The WebSocket close code of each reason that sends a close frame. 4000-4999 are private codes.
CLOSE_CODES: Mapping[CloseReason, int] = {
    CloseReason.SESSION_ENDED: 4001,
    CloseReason.UNAVAILABLE: 4002,
    CloseReason.CONNECTION_LIMIT: 4003,
    CloseReason.PROTOCOL: 1008,
    CloseReason.RATE_LIMIT: 1008,
    CloseReason.MESSAGE_TOO_BIG: 1009,
}


def frame(frame_type: str, **fields: Any) -> str:
    """One server frame as compact JSON text. Fields hold identifiers only (DEC-29.1)."""
    return json.dumps({"type": frame_type, **fields}, separators=(",", ":"))


HEARTBEAT = frame("heartbeat")


# A CSRF token is URL-safe base64 (pm.auth.tokens.csrf_token): 44 ASCII characters. Anything else
# never reaches the constant-time comparison, which cannot encode an unpaired surrogate.
TOKEN_PATTERN = re.compile(r"[A-Za-z0-9_-]{1,128}={0,2}")


def hello_token(text: str) -> str | None:
    """The CSRF token of a `{"type": "hello", "csrf_token": "..."}` message, else None.

    Round 2, finding 4: `json.loads` raises ValueError for malformed text and RecursionError for
    deep nesting within 16 KiB. Both are protocol errors, as is a token outside the alphabet."""
    try:
        message = json.loads(text)
    except ValueError, RecursionError:
        return None
    if not isinstance(message, dict) or set(message) != {"type", "csrf_token"}:
        return None
    token = message["csrf_token"]
    if message["type"] != "hello" or not isinstance(token, str):
        return None
    if TOKEN_PATTERN.fullmatch(token) is None:
        return None
    return token


MAX_SUBSCRIPTIONS = 50  # P (ARCHITECTURE.md 6.8, DEC-45.12): subscriptions per connection
# Packet 028 (New): the client's own subscription ID, echoed in every frame of the subscription
SUB_PATTERN = re.compile(r"[A-Za-z0-9_-]{1,64}")


class ErrorCode(StrEnum):
    NOT_FOUND = "not_found"  # AC-27 rule 4: missing, hidden, denied and unknown topics alike
    LIMIT = "limit"


class CloseFor(StrEnum):
    """The reason of `subscription.closed`."""

    ACCESS = "access"


@dataclass(frozen=True)
class Subscribe:
    sub: str
    topic: str


@dataclass(frozen=True)
class Unsubscribe:
    sub: str


ClientMessage = Subscribe | Unsubscribe

_MESSAGE_KEYS = {"subscribe": {"type", "sub", "topic"}, "unsubscribe": {"type", "sub"}}


def client_message(text: str) -> ClientMessage | None:
    """The `subscribe` or `unsubscribe` message of `text`, else None (a protocol error).

    Exact keys, string values and a `sub` that matches SUB_PATTERN. The topic is parsed later,
    so a well-formed message with an unknown topic gets `not_found`, not a close."""
    try:
        message = json.loads(text)
    except ValueError, RecursionError:
        return None
    if not isinstance(message, dict) or not all(isinstance(v, str) for v in message.values()):
        return None  # also an unhashable `type`, which a dict lookup would raise on
    if set(message) != _MESSAGE_KEYS.get(message.get("type", "")):
        return None
    if SUB_PATTERN.fullmatch(message["sub"]) is None:
        return None
    if message["type"] == "subscribe":
        return Subscribe(message["sub"], message["topic"])
    return Unsubscribe(message["sub"])


class MessageGate:
    """The size and rate limits of incoming messages (P, ARCHITECTURE.md 6.8)."""

    def __init__(self) -> None:
        self._arrivals: deque[float] = deque()

    def refusal(self, message: Mapping[str, Any], now: float) -> CloseReason | None:
        """The close reason for an ASGI `websocket.receive` message, or None when it passes.

        A binary message is a protocol error: the protocol uses text only."""
        self._arrivals.append(now)
        while self._arrivals and self._arrivals[0] <= now - 1.0:
            self._arrivals.popleft()
        if len(self._arrivals) > MAX_MESSAGES_PER_SECOND:
            return CloseReason.RATE_LIMIT
        text = message.get("text")
        if text is None:
            return CloseReason.PROTOCOL
        if len(text.encode("utf-8", "surrogatepass")) > MAX_MESSAGE_BYTES:
            return CloseReason.MESSAGE_TOO_BIG
        return None
