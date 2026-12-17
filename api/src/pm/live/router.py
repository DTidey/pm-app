"""The live endpoint `/api/v1/live` and its handshake (DEC-45.1, DEC-45.5, packet 027).

Spec 025 section a. Before the upgrade the server checks, in order, the process limit, the
`Origin`, the subprotocol `pm.live.v1` and the session cookie (AC-27 rule 1). The last three have
one refused form: `403` with an empty body. After the upgrade, the first message must be `hello`
with the CSRF token of the session within 5 seconds. The endpoint is `background` (SES-01 item 4):
nothing here refreshes the idle clock (RT-05). No log line holds a token or the cookie (OPS-04).
"""

from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass, field

from fastapi import APIRouter, WebSocket
from starlette.responses import Response

from pm.auth.cookies import SESSION_COOKIE
from pm.auth.csrf import origin_allowed
from pm.auth.dependencies import ActivityClass
from pm.auth.sessions import ActiveSession, check_session_time_left
from pm.auth.tokens import csrf_token, same, session_token_hash
from pm.live.connection import LiveConnection, transport_closed
from pm.live.protocol import HELLO_SECONDS, SUBPROTOCOL, CloseReason, MessageGate, hello_token
from pm.live.registry import LiveRegistry

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1", tags=["live"])

RETRY_AFTER_SECONDS = "1"


@dataclass(frozen=True)
class Admission:
    session: ActiveSession
    csrf_token: str = field(repr=False)
    # Packet 055: (loop time after the checkout and before the query, seconds left until the
    # earlier session deadline, packet 059: loop time after the query).
    # The deadline timer starts from it, so it reads nothing when the connection opens.
    time_left: tuple[float, float, float]
    # Packet 059: the window of the absolute expiry in loop time, from the clock before the query
    # to the clock after it. The connection closes at its end, so never early
    expiry: tuple[float, float]


async def _admit(websocket: WebSocket, registry: LiveRegistry) -> Admission | str:
    """The admission of a valid handshake, or the name of the failed step (for the log only)."""
    if not origin_allowed(websocket.headers, websocket.app.state.allowed_origin):
        return "origin"
    if SUBPROTOCOL not in websocket.scope.get("subprotocols", []):
        return "subprotocol"
    token = websocket.cookies.get(SESSION_COOKIE)
    if not token:
        return "session"
    async with registry.engine.begin() as connection:
        # Round 3: after the pool checkout, so a checkout wait does not make the timer early.
        # Before the query, which measures the time left, so the timer is never late.
        loop = asyncio.get_running_loop()
        started = loop.time()
        found = await check_session_time_left(
            connection, session_token_hash(token), registry.limits
        )
        finished = loop.time()
    if found is None:
        return "session"
    active, left, absolute_left = found
    expiry = (started + absolute_left, finished + absolute_left)
    return Admission(active, csrf_token(token), (started, left, finished), expiry)


async def _hello(websocket: WebSocket, expected: str, gate: MessageGate) -> CloseReason | None:
    """None for a valid `hello` within 5 seconds, else the close reason."""
    try:
        async with asyncio.timeout(HELLO_SECONDS):
            message = await websocket.receive()
    except TimeoutError:
        return CloseReason.PROTOCOL
    if message["type"] == "websocket.disconnect":
        return CloseReason.DISCONNECTED
    refusal = gate.refusal(message, asyncio.get_running_loop().time())
    if refusal is not None:
        return refusal
    token = hello_token(message["text"])
    if token is None or not same(token, expected):
        return CloseReason.PROTOCOL
    return None


async def _open(websocket: WebSocket, registry: LiveRegistry) -> LiveConnection | None:
    """The handshake. After the upgrade the connection is in the registry at once, so the session
    limit and the closure rules cover the `hello` wait (round 2, finding 2). Return the connection,
    or None after a refusal. Only the connection keeps the expected CSRF token, until `hello`."""
    with registry.waiting() as place:
        if not place:
            logger.info("Live handshake refused (capacity)")
            headers = {"Retry-After": RETRY_AFTER_SECONDS}
            await websocket.send_denial_response(Response(status_code=503, headers=headers))
            return None
        admission = await _admit(websocket, registry)
        if isinstance(admission, str):
            logger.info("Live handshake refused (%s)", admission)
            await websocket.close()  # before the upgrade: 403 with an empty body
            return None
        await websocket.accept(subprotocol=SUBPROTOCOL)
        session = admission.session
        connection = LiveConnection(
            websocket,
            registry.connection_engine,  # packet 055: outside the request pool
            registry.limits,
            session.session_id,
            session.user_id,
            registry.stats,
            MessageGate(),
            admission.csrf_token,
            registry.cleanup,
            registry.topics,
            admission.time_left,
            admission.expiry,
        )
        registry.add(connection)  # before the place is free, so the process count never drops
    return connection


@router.websocket("/live")
async def live(websocket: WebSocket) -> None:
    registry: LiveRegistry = websocket.app.state.live_registry
    connection = await _open(websocket, registry)
    if connection is None:
        return
    logger.info("Live connection %s opened for user %s", connection.id, connection.user_id)

    async def hello(expected: str) -> CloseReason | None:
        refusal = await _hello(websocket, expected, connection.gate)
        if refusal is not None:
            logger.info("Live hello refused (%s) for user %s", refusal, connection.user_id)
        return refusal

    try:
        reason = await connection.run(hello)
        # Round 4, finding 3: the process limit counts the connection until the transport closes
        await transport_closed(websocket)
    finally:
        registry.remove(connection)
    logger.info(
        "Live connection %s closed (%s) for user %s", connection.id, reason, connection.user_id
    )


live.pm_activity_class = ActivityClass.BACKGROUND  # type: ignore[attr-defined]
