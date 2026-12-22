"""The access step of the hand-off has a bound -- packet 028 round 2 (finding 6).

DEC-29.3, DEC-37.14 and spec 025 section d2: the hand-off holds `disclosure_revision` and the
session row FOR SHARE. `idle_in_transaction_session_timeout` does not end an active query, so the
access step runs within the send budget. On expiry the transaction rolls back, the locks go, and
no frame leaves without a completed check.
"""

from __future__ import annotations

import time
from collections.abc import Sequence

from fastapi import FastAPI
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection

from access_support import World, value
from conftest import RUNTIME_ROLE
from live_support import session_id_of
from pm.live.handoff import SEND_DEADLINE_SECONDS, Outcome, hand_off

LOCKS_OF_WRITER = (
    "SELECT count(*) FROM pg_locks l JOIN pg_stat_activity a ON a.pid = l.pid"
    " JOIN pg_class c ON c.oid = l.relation"
    " WHERE a.usename = :role AND c.relname IN ('disclosure_revision', 'session')"
)


class _StalledScreen:
    """An access step whose query does not answer within the budget."""

    def checks_needed(self, count: int) -> bool:
        return True

    async def permitted(self, connection: AsyncConnection, count: int) -> Sequence[bool]:
        await connection.execute(text("SELECT pg_sleep(10)"))
        return [True] * count

    def wanted(self, index: int) -> bool:
        return True

    def dropped(self, index: int) -> None:
        return None

    def sent(self, index: int) -> None:
        return None

    def text(self, index: int, frame: str) -> str:  # packet 081: the Screen protocol
        return frame


# Finding 6 (AC5): a stalled access query ends within the send budget, the transaction rolls back
# and releases both locks, and no frame reaches the socket
async def test_stalled_access_step_is_bounded(app: FastAPI, world: World) -> None:
    token = (await world.browser(app, "contributor")).session_token
    assert token is not None
    session_id = await session_id_of(world.engine, token)
    sent: list[str] = []

    async def send(text_frame: str) -> None:
        sent.append(text_frame)

    started = time.monotonic()
    result = await hand_off(
        app.state.engine,
        session_id,
        app.state.session_limits,
        ['{"type":"probe"}'],
        send,
        lambda: False,
        screen=_StalledScreen(),
    )
    elapsed = time.monotonic() - started
    assert elapsed < SEND_DEADLINE_SECONDS + 1.0
    assert (result.sent, sent) == (0, [])
    assert result.outcome is not Outcome.SENT
    assert await value(world.engine, LOCKS_OF_WRITER, role=RUNTIME_ROLE) == 0
