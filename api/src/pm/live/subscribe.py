"""The client messages after `hello`: `subscribe` and `unsubscribe` (packet 028).

Spec 025 sections b and d, AC-27 rules 2-4. A subscription is a protected read: the check runs
the REST policy functions in a snapshot that loads the actor first. A denied, missing, hidden or
unknown topic gets one answer, `error {sub, code: not_found}`. The 51st open subscription gets
`error {sub, code: limit}` (P, ARCHITECTURE.md 6.8). The log records a denial with the user ID and
the topic kind only (OPS-04).
"""

from __future__ import annotations

import asyncio
import logging
from typing import TYPE_CHECKING

from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncEngine

from pm.auth.dependencies import UnauthenticatedError
from pm.live.checks import subscribe_allowed
from pm.live.protocol import (
    MAX_SUBSCRIPTIONS,
    CloseReason,
    ErrorCode,
    Subscribe,
    Unsubscribe,
    client_message,
    frame,
)
from pm.live.topics import Subscription, parse_topic

if TYPE_CHECKING:
    from pm.live.connection import LiveConnection

logger = logging.getLogger(__name__)


HUB_READY_SECONDS = 5.0  # round 3 (finding 6, rule R3): the bound of the wait for the hub
HUB_READY_POLL_SECONDS = 0.05
SUBSCRIBE_RETRY_SECONDS = 2.0  # round 4 (finding 2, rule R3): the bound of the snapshot retries
SUBSCRIBE_ATTEMPTS = 3  # at least one retry, at most two


async def _hub_ready(connection: LiveConnection) -> bool:
    """Round 3 (finding 6): wait until the hub has its first cursor, so the subscribe snapshot
    comes after it and the hub gives every event after the cutoff. Bounded by 5 seconds."""
    loop = asyncio.get_running_loop()
    end = loop.time() + HUB_READY_SECONDS
    while not connection.topics.ready():
        if loop.time() >= end:
            return False
        await asyncio.sleep(HUB_READY_POLL_SECONDS)
    return True


async def handle_message(
    connection: LiveConnection, engine: AsyncEngine, text: str
) -> CloseReason | None:
    """Handle one client message. Return the close reason of a refused message, else None."""
    message = client_message(text)
    if message is None:
        return CloseReason.PROTOCOL
    if isinstance(message, Unsubscribe):
        open_one = connection.subscriptions.get(message.sub)
        if open_one is not None:  # a `sub` that is not open: the server closed it first
            connection.drop_subscription(open_one)
        return None
    return await _subscribe(connection, engine, message)


async def _subscribe(
    connection: LiveConnection, engine: AsyncEngine, message: Subscribe
) -> CloseReason | None:
    if message.sub in connection.subscriptions:
        return CloseReason.PROTOCOL  # one `sub` with two meanings would make frames ambiguous
    if len(connection.subscriptions) >= MAX_SUBSCRIPTIONS:
        connection.enqueue(frame("error", sub=message.sub, code=ErrorCode.LIMIT))
        return None
    topic = parse_topic(message.topic)
    if topic is None:
        _deny(connection, message, "unknown")
        return None
    if not await _hub_ready(connection):
        return CloseReason.UNAVAILABLE
    loop = asyncio.get_running_loop()
    end = loop.time() + SUBSCRIBE_RETRY_SECONDS
    for attempt in range(1, SUBSCRIBE_ATTEMPTS + 1):
        try:
            allowed = await subscribe_allowed(engine, connection.user_id, topic)
        except UnauthenticatedError:
            return CloseReason.SESSION_ENDED
        except SQLAlchemyError, OSError:
            return CloseReason.UNAVAILABLE
        if allowed is None:
            _deny(connection, message, topic.kind.value)
            return None
        revision, cutoff = allowed
        # Round 4 (finding 2, rule R1): one synchronous step from here. The hub gave every event
        # up to its cursor. When the cursor is past the cutoff, the hub gave events after the
        # snapshot while the subscription was not in the index: read the snapshot again.
        position = connection.topics.position()
        if position is None or position <= cutoff:
            connection.open_subscription(Subscription(message.sub, topic, revision, cutoff))
            return None
        if attempt > 1 and loop.time() >= end:
            break  # a second snapshot also came too late
    return CloseReason.UNAVAILABLE  # fail closed (rule R3): the client reconnects


def _deny(connection: LiveConnection, message: Subscribe, kind: str) -> None:
    logger.info("Live subscription denied (%s) for user %s", kind, connection.user_id)
    connection.enqueue(frame("error", sub=message.sub, code=ErrorCode.NOT_FOUND))
