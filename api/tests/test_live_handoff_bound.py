"""The access step of the hand-off has a bound -- packet 028 round 2 (finding 6).

DEC-29.3, DEC-37.14 and spec 025 section d2: the hand-off holds `disclosure_revision` and the
session row FOR SHARE. `idle_in_transaction_session_timeout` does not end an active query, so the
access step runs within the send budget. On expiry the transaction rolls back, the locks go, and
no frame leaves without a completed check.
"""

from __future__ import annotations

import time
import uuid
from collections.abc import Sequence
from typing import Any

import pytest
from fastapi import FastAPI
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection

from access_support import World, value
from conftest import RUNTIME_ROLE
from live_support import session_id_of
from pm.auth.sessions import SessionLimits, lock_session
from pm.live import handoff as handoff_module
from pm.live.handoff import SEND_DEADLINE_SECONDS, Outcome, Result, hand_off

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


class _CancelledScreen(_StalledScreen):
    """Packet 111: an access step that the database bound (statement_timeout) ends at once."""

    async def permitted(self, connection: AsyncConnection, count: int) -> Sequence[bool]:
        await connection.execute(text("SELECT set_config('statement_timeout', '1ms', true)"))
        await connection.execute(text("SELECT pg_sleep(1)"))
        return [True] * count


class _BrokenScreen(_StalledScreen):
    """Packet 111: an access step that fails with a database error that is not a cancel."""

    async def permitted(self, connection: AsyncConnection, count: int) -> Sequence[bool]:
        await connection.execute(text("SELECT 1 / 0"))
        return [True] * count


async def _hand_off_with_left(
    app: FastAPI,
    world: World,
    monkeypatch: pytest.MonkeyPatch,
    left: float,
    screen: Any,
) -> tuple[Result, list[str]]:
    """One hand-off whose session step locks the real session row and reports `left` seconds
    to the session deadline. So the test, not the speed of the host, decides which deadline of
    the access step comes first."""

    async def controlled(
        connection: AsyncConnection, session_id: uuid.UUID, limits: SessionLimits
    ) -> float | None:
        assert await lock_session(connection, session_id, limits) is not None
        return left

    monkeypatch.setattr(handoff_module, "lock_session", controlled)
    token = (await world.browser(app, "contributor")).session_token
    assert token is not None
    session_id = await session_id_of(world.engine, token)
    sent: list[str] = []

    async def send(text_frame: str) -> None:
        sent.append(text_frame)

    result = await hand_off(
        app.state.engine,
        session_id,
        app.state.session_limits,
        ['{"type":"probe"}'],
        send,
        lambda: False,
        screen=screen,
    )
    assert await value(world.engine, LOCKS_OF_WRITER, role=RUNTIME_ROLE) == 0
    return result, sent


# Packet 111 (AT-89, AC-27 rule 21): the session deadline comes before the end of the send
# budget and passes during the access step. The session ended, so the outcome is GUARD
# (session_ended), not FAILED (unavailable). Nothing leaves, and both locks go
@pytest.mark.parametrize("screen", [_StalledScreen(), _CancelledScreen()], ids=["loop", "database"])
async def test_access_step_past_the_session_deadline_ends_the_session(
    app: FastAPI, world: World, monkeypatch: pytest.MonkeyPatch, screen: Any
) -> None:
    result, sent = await _hand_off_with_left(app, world, monkeypatch, 0.2, screen)
    assert (result.outcome, result.sent, sent) == (Outcome.GUARD, 0, [])


# Packet 111: when the send budget ends first, a step that does not finish is still a failure
@pytest.mark.parametrize("screen", [_StalledScreen(), _CancelledScreen()], ids=["loop", "database"])
async def test_access_step_past_the_send_budget_still_fails(
    app: FastAPI, world: World, monkeypatch: pytest.MonkeyPatch, screen: Any
) -> None:
    result, sent = await _hand_off_with_left(app, world, monkeypatch, 5.0, screen)
    assert (result.outcome, result.sent, sent) == (Outcome.FAILED, 0, [])


# Packet 111: another database error of the step is a failure, also before the session deadline
async def test_failed_access_step_before_the_session_deadline_still_fails(
    app: FastAPI, world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    result, sent = await _hand_off_with_left(app, world, monkeypatch, 0.5, _BrokenScreen())
    assert (result.outcome, result.sent, sent) == (Outcome.FAILED, 0, [])
