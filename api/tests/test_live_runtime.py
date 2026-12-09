"""The live tasks in the API lifespan -- packet 026 AC9.

DEC-45.3 and DEC-45.17 (C): the API process runs the hub and the outbox purge. The lifespan starts
both at start-up and stops both at shutdown. The other API tests call the application without the
lifespan, so they start no hub.
"""

from __future__ import annotations

import asyncio
import json
import uuid
from collections.abc import Callable

from fastapi import FastAPI
from sqlalchemy import text

from access_support import World, value
from conftest import RUNTIME_ROLE
from outbox_support import tagged
from pm.live.hub import HubEvent, HubMessage, LiveHub

OLD_ROW = (
    "INSERT INTO outbox (id, pos, created_at, event_type, payload)"
    " VALUES (:id, nextval('outbox_pos'), now() - interval '25 hours', 'task.changed', '{}')"
)
LISTENERS = (
    "SELECT count(*) FROM pg_stat_activity"
    " WHERE usename = :role AND datname = current_database() AND query LIKE 'LISTEN %'"
)


async def _until(condition: Callable[[], bool], timeout: float = 10.0) -> None:
    async with asyncio.timeout(timeout):
        while not condition():
            await asyncio.sleep(0.02)


# AC9: start-up runs the purge and starts the hub on its own LISTEN connection. Shutdown stops both.
async def test_lifespan_runs_live_tasks(app: FastAPI, world: World) -> None:
    old = uuid.uuid7()
    async with world.engine.begin() as connection:
        await connection.execute(text(OLD_ROW), {"id": old})
    hub: LiveHub = app.state.live_hub
    messages: list[HubMessage] = []
    hub.add_receiver(messages.append)
    async with app.router.lifespan_context(app):
        await _until(lambda: hub.listening)
        assert await value(world.engine, LISTENERS, role=RUNTIME_ROLE) == 1
        gone = "SELECT count(*) = 0 FROM outbox WHERE id = :id"
        async with asyncio.timeout(10):
            while not await value(world.engine, gone, id=old):
                await asyncio.sleep(0.05)
        async with world.engine.begin() as connection:
            await connection.execute(
                text(
                    "INSERT INTO outbox (id, pos, event_type, payload)"
                    " VALUES (:id, nextval('outbox_pos'), 'task.changed', CAST(:p AS jsonb))"
                ),
                {"id": uuid.uuid7(), "p": json.dumps(tagged("runtime"))},
            )
            await connection.execute(text("SELECT pg_notify('outbox', '')"))
        await _until(lambda: any(isinstance(m, HubEvent) for m in messages))
    async with asyncio.timeout(10):
        while await value(world.engine, LISTENERS, role=RUNTIME_ROLE):
            await asyncio.sleep(0.05)
