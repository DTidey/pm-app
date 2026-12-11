"""The re-examination after a `LISTEN` reconnect and the reconciliation cadence -- packet 027 AC8,
round 3 finding 4.

DEC-45.8: a re-examination after each `LISTEN` reconnect and a 5-second reconciliation cover a
lost `session_ended`. The listen hooks run once `LISTEN` succeeds, before the catch-up read of the
outbox. The reconciliation runs on a fixed cadence from the start of each run, so a session end
closes within the cadence plus one query.
"""

from __future__ import annotations

import asyncio
import time
from typing import Any

import psycopg
import pytest
from fastapi import FastAPI
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine, create_async_engine

from access_support import World, run
from conftest import RUNTIME_ROLE
from live_support import close_of, live_client, only_connection, serve
from outbox_support import running_hub
from pm.auth.sessions import valid_session_ids
from pm.auth.tokens import session_token_hash
from pm.live import registry as registry_module
from pm.live.hub import HubEvent

LISTEN_BACKEND = (
    "SELECT pid FROM pg_stat_activity"
    " WHERE usename = :role AND datname = current_database() AND query LIKE 'LISTEN %'"
)
# A valid task.changed payload for each row, without NOTIFY (spec 026, "Event types")
BACKLOG = (
    "INSERT INTO outbox (id, pos, event_type, payload)"
    " SELECT gen_random_uuid(), nextval('outbox_pos'), 'task.changed', jsonb_build_object("
    "'task_id', gen_random_uuid()::text, 'project_id', null, 'team_id', gen_random_uuid()::text,"
    " 'change', 'detail', 'fields', jsonb_build_array('backlog'))"
    " FROM generate_series(1, :rows)"
)
ROWS = 3000


# Finding 4: after a LISTEN reconnect the hook runs before the catch-up read of the backlog
async def test_listen_hook_before_catch_up(world: World, identity_urls: tuple[str, str]) -> None:
    runtime: AsyncEngine = create_async_engine(identity_urls[1])
    order: list[str] = []
    try:
        async with running_hub(runtime) as probe:

            async def hook() -> None:  # packet 028: the listen hooks are async
                order.append("listen")

            probe.hub.add_listen_hook(hook)
            probe.hub.add_receiver(
                lambda message: order.append("event") if isinstance(message, HubEvent) else None
            )
            async with world.engine.begin() as connection:
                pid = (
                    await connection.execute(text(LISTEN_BACKEND), {"role": RUNTIME_ROLE})
                ).scalar_one()
                await connection.execute(text("SELECT pg_terminate_backend(:p)"), {"p": pid})
            await run(world.engine, BACKLOG, rows=ROWS)  # committed while LISTEN is down
            await probe.until(lambda: order.count("event") >= ROWS, timeout=20)
    finally:
        await runtime.dispose()
    assert order.index("listen") < order.index("event")


# Finding 4: the reconciliation starts every RECONCILE_SECONDS, measured from the start of each
# run, also when its query is slow. A session that ends just after a snapshot closes on the next
# run, within the cadence plus one query.
async def test_fixed_cadence(app: FastAPI, world: World, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(registry_module, "RECONCILE_SECONDS", 1.0)
    token = (await world.browser(app, "contributor")).session_token
    assert token is not None
    starts: list[float] = []
    ended_at: list[float] = []

    async def slow(*args: Any) -> set[Any]:
        starts.append(time.monotonic())
        found = await valid_session_ids(*args)
        if len(starts) == 2:  # the sign-out commits just after this snapshot
            await run(
                world.engine,
                "DELETE FROM session WHERE token_hash = :h",
                h=session_token_hash(token),
            )
            ended_at.append(starts[-1])
        await asyncio.sleep(0.4)
        return found

    monkeypatch.setattr(registry_module, "valid_session_ids", slow)
    registry = app.state.live_registry
    async with serve(app) as url, live_client(url, token) as client:
        await only_connection(app)
        task = asyncio.create_task(registry.run_reconciliation())
        try:
            assert await close_of(client) == (4001, "session_ended")
            closed_at = time.monotonic()
        finally:
            task.cancel()
            await asyncio.gather(task, return_exceptions=True)
    gaps = [later - earlier for earlier, later in zip(starts, starts[1:], strict=False)]
    assert gaps and all(gap < 1.15 for gap in gaps), gaps
    assert closed_at - ended_at[0] < 1.0 + 0.4 + 0.3


# Round 4, finding 1 (AC8, ADR-0009): with the real cadence and query limit, a sign-out that
# commits just after a snapshot, with a lost session_ended, closes the socket within 5 seconds.
# The snapshot query takes 0.5 seconds here.
async def test_lost_sign_out_closes_within_five_seconds(
    app: FastAPI, world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    token = (await world.browser(app, "contributor")).session_token
    assert token is not None
    ended: list[float] = []

    async def snapshot(*args: Any) -> set[Any]:
        found = await valid_session_ids(*args)
        if not ended:
            await run(
                world.engine,
                "DELETE FROM session WHERE token_hash = :h",
                h=session_token_hash(token),
            )
            ended.append(time.monotonic())
        await asyncio.sleep(0.5)
        return found

    monkeypatch.setattr(registry_module, "valid_session_ids", snapshot)
    registry = app.state.live_registry
    async with serve(app) as url, live_client(url, token) as client:
        await only_connection(app)
        task = asyncio.create_task(registry.run_reconciliation())
        try:
            assert await close_of(client) == (4001, "session_ended")
            closed_at = time.monotonic()
        finally:
            task.cancel()
            await asyncio.gather(task, return_exceptions=True)
    assert closed_at - ended[0] < 5.0, closed_at - ended[0]


# Round 4, finding 1 (PM-52 A): a session query that does not answer within its limit closes every
# connection that the check covers with unavailable. It does not wait for the query cancel.
async def test_unanswered_session_query_fails_closed(
    app: FastAPI, world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    real_cancel = psycopg.AsyncConnection._try_cancel

    async def slow_cancel(self: Any, *, timeout: float = 5.0) -> None:
        await asyncio.sleep(6.0)
        await real_cancel(self, timeout=timeout)

    monkeypatch.setattr(psycopg.AsyncConnection, "_try_cancel", slow_cancel)

    async def unanswered(connection: AsyncConnection, *args: Any) -> set[Any]:
        await connection.execute(text("SELECT pg_sleep(30)"))
        return await valid_session_ids(connection, *args)

    monkeypatch.setattr(registry_module, "valid_session_ids", unanswered)
    first = (await world.browser(app, "contributor")).session_token
    second = (await world.browser(app, "owner")).session_token
    assert first is not None and second is not None
    registry = app.state.live_registry
    async with serve(app) as url, live_client(url, first) as one, live_client(url, second) as two:
        await asyncio.sleep(0.3)
        started = time.monotonic()
        task = asyncio.create_task(registry.run_reconciliation())
        try:
            assert await close_of(one) == (4002, "unavailable")
            assert await close_of(two) == (4002, "unavailable")
            assert time.monotonic() - started < 2.5
        finally:
            task.cancel()
            await asyncio.gather(task, return_exceptions=True)
    async with asyncio.timeout(20):
        while len(registry.cleanup):
            await asyncio.sleep(0.1)
