"""The order after a `LISTEN` reconnect -- packet 028 AC9 (spec 027, "Follow-ups").

Codex round 4, finding 2 of packet 027: after a `LISTEN` reconnect, the hub must wait for the
session query and the close requests before it reads a backlog. The test uses a real reconnect,
a session that ended without `session_ended`, and a backlog of events for a subscribed task that
committed while `LISTEN` was down. No backlog frame enters the queue of the ended session.
"""

from __future__ import annotations

import asyncio
from typing import Any

import pytest
from fastapi import FastAPI
from sqlalchemy import text

from access_support import World, run
from admin_support import PLATFORM
from conftest import RUNTIME_ROLE
from live_support import close_of, live_client, only_connection, until
from pm.auth.sessions import valid_session_ids
from pm.auth.tokens import session_token_hash
from pm.live import registry as registry_module
from pm.live.connection import LiveConnection
from pm.live.hub import HubEvent, HubMessage, LiveHub
from subscription_support import INTRANET, running, subscribed, task_topic, token_of
from task_support import insert_task

LISTEN_BACKEND = (
    "SELECT pid FROM pg_stat_activity"
    " WHERE usename = :role AND datname = current_database() AND query LIKE 'LISTEN %'"
)
# Valid task.changed rows for one task, without NOTIFY (spec 026, "Event types")
BACKLOG = (
    "INSERT INTO outbox (id, pos, event_type, payload)"
    " SELECT gen_random_uuid(), nextval('outbox_pos'), 'task.changed', jsonb_build_object("
    "'task_id', CAST(:task AS text), 'project_id', CAST(:project AS text),"
    " 'team_id', CAST(:team AS text), 'change', 'detail', 'fields', jsonb_build_array('title'))"
    " FROM generate_series(1, :rows)"
)
ROWS = 200


# AC9: the reconciliation query and the close request come before the backlog read. The session
# query is slowed down (within its 1-second bound), so a hub that did not wait for it would read
# the backlog first and queue its frames for the ended session
async def test_backlog_after_session_check(
    app: FastAPI, world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(registry_module, "RECONCILE_SECONDS", 600.0)  # only the reconnect checks
    real_valid = valid_session_ids

    async def slow_valid(*args: Any) -> set[Any]:
        await asyncio.sleep(0.5)
        return await real_valid(*args)

    monkeypatch.setattr(registry_module, "valid_session_ids", slow_valid)
    accepted: list[str] = []  # backlog frames that entered the queue
    real_enqueue = LiveConnection.enqueue

    def recording(self: LiveConnection, frame_text: str, *args: Any) -> bool:
        queued = real_enqueue(self, frame_text, *args)
        if queued and '"task.changed"' in frame_text:
            accepted.append(frame_text)
        return queued

    monkeypatch.setattr(LiveConnection, "enqueue", recording)
    task_id = await insert_task(world.engine, PLATFORM, INTRANET, created_by=world.users["owner"])
    token = await token_of(world, app, "contributor")
    hub: LiveHub = app.state.live_hub
    delivered: list[HubMessage] = []
    hub.add_receiver(
        lambda message: delivered.append(message) if isinstance(message, HubEvent) else None
    )
    async with running(app) as url, live_client(url, token) as client:
        await subscribed(client, "t", task_topic(task_id))
        await only_connection(app)
        await run(
            world.engine, "DELETE FROM session WHERE token_hash = :h", h=session_token_hash(token)
        )
        async with world.engine.begin() as connection:
            pid = (
                await connection.execute(text(LISTEN_BACKEND), {"role": RUNTIME_ROLE})
            ).scalar_one()
            await connection.execute(text("SELECT pg_terminate_backend(:p)"), {"p": pid})
        await run(world.engine, BACKLOG, task=task_id, project=INTRANET, team=PLATFORM, rows=ROWS)
        assert await close_of(client) == (4001, "session_ended")
        await until(lambda: len(delivered) >= ROWS)  # the hub read the whole backlog
    assert accepted == []
