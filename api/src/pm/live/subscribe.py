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
    allowed = None
    if topic is not None and not await _hub_ready(connection):
        return CloseReason.UNAVAILABLE
    if topic is not None:
        try:
            allowed = await subscribe_allowed(engine, connection.user_id, topic)
        except UnauthenticatedError:
            return CloseReason.SESSION_ENDED
        except SQLAlchemyError, OSError:
            return CloseReason.UNAVAILABLE
    if topic is None or allowed is None:
        kind = topic.kind.value if topic is not None else "unknown"
        logger.info("Live subscription denied (%s) for user %s", kind, connection.user_id)
        connection.enqueue(frame("error", sub=message.sub, code=ErrorCode.NOT_FOUND))
        return None
    revision, cutoff = allowed
    connection.open_subscription(Subscription(message.sub, topic, revision, cutoff))
    return None
