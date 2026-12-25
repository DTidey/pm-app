"""The outbox purge keeps the request event of a `pending_dispatch` field change -- packet 113.

Packet 110 (spec 065 section g): only the relay dispatches a `pending_dispatch` row, from its
`field.change_requested` event. Without the cursor row of the jobs consumer, the purge used the
24-hour rule alone, so a worker that started more than 24 hours after the request found no event,
and the field kept `409 field_change_pending`. The purge now keeps that event while the change is
`pending_dispatch`, also after the cursor passed it.
"""

from __future__ import annotations

import uuid
from collections.abc import AsyncIterator
from typing import Any

import pytest
from fastapi import FastAPI
from procrastinate import App
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine

from access_support import World
from field_change_support import change_row, convert, dispatch, runtime_engine
from field_support import new_field
from identity_support import Browser
from pm.live.purge import purge_outbox
from pm.worker import relay
from worker_support import clean_worker_tables, open_jobs_app, scalar

OLD = "25 hours"


@pytest.fixture
async def owner(owner_async_engine: AsyncEngine) -> AsyncIterator[AsyncEngine]:
    async with clean_worker_tables(owner_async_engine) as engine:
        yield engine


@pytest.fixture
async def runtime(identity_urls: tuple[str, str]) -> AsyncIterator[AsyncEngine]:
    async for engine in runtime_engine(identity_urls[1]):
        yield engine


@pytest.fixture
async def jobs_app(identity_urls: tuple[str, str]) -> AsyncIterator[App]:
    async with open_jobs_app(identity_urls[1]) as opened:
        yield opened


@pytest.fixture
async def admin(app: FastAPI, world: World) -> Browser:
    return await world.browser(app, "admin")


async def _execute(engine: AsyncEngine, sql: str, **params: Any) -> None:
    async with engine.begin() as connection:
        await connection.execute(text(sql), params)


async def _request(admin: Browser, label: str = "Count") -> str:
    """A conversion request: a `pending_dispatch` row and its `field.change_requested` event."""
    field = await new_field(admin, label, "number")
    result = await convert(admin, field["id"], "text")
    assert result.status == 202, result.body
    return str(result.json()["id"])


async def _event_pos(owner: AsyncEngine, change_id: str) -> int:
    found = await scalar(
        owner,
        "SELECT pos FROM outbox WHERE event_type = 'field.change_requested'"
        " AND payload ->> 'change_id' = :id",
        id=str(uuid.UUID(change_id)),
    )
    assert isinstance(found, int)
    return found


async def _age_all(owner: AsyncEngine) -> None:
    await _execute(owner, f"UPDATE outbox SET created_at = now() - interval '{OLD}'")


async def _old_row(owner: AsyncEngine, event_type: str, payload: str) -> int:
    """One old outbox row of `event_type`. Return its `pos`."""
    async with owner.begin() as connection:
        pos = await connection.scalar(
            text(
                "INSERT INTO outbox (id, pos, created_at, event_type, payload) VALUES"
                " (:id, nextval('outbox_pos'), now() - CAST(:age AS interval), :type,"
                " CAST(:payload AS jsonb)) RETURNING pos"
            ),
            {"id": uuid.uuid7(), "age": OLD, "type": event_type, "payload": payload},
        )
    assert isinstance(pos, int)
    return pos


async def _kept(owner: AsyncEngine) -> list[int]:
    async with owner.connect() as connection:
        return list(await connection.scalars(text("SELECT pos FROM outbox ORDER BY pos")))


async def _purge(runtime: AsyncEngine) -> int:
    async with runtime.begin() as connection:
        return await purge_outbox(connection)


async def _set_cursor(owner: AsyncEngine, pos: int) -> None:
    await _execute(
        owner,
        "INSERT INTO outbox_relay_progress (consumer, last_pos) VALUES ('jobs', :pos)"
        " ON CONFLICT (consumer) DO UPDATE SET last_pos = :pos",
        pos=pos,
    )


async def _set_state(owner: AsyncEngine, change_id: str, state: str) -> None:
    await _execute(
        owner, "UPDATE field_change SET state = :s WHERE id = :id", s=state, id=change_id
    )


# AC1: no cursor row. The old request event of a `pending_dispatch` change stays, and every other
# old row goes. Once the change leaves `pending_dispatch`, its event goes too
async def test_no_cursor_keeps_pending_request(
    admin: Browser, owner: AsyncEngine, runtime: AsyncEngine
) -> None:
    change_id = await _request(admin)
    event = await _event_pos(owner, change_id)
    other = await _old_row(owner, "task.changed", "{}")
    await _age_all(owner)
    assert await scalar(owner, "SELECT count(*) FROM outbox_relay_progress") == 0
    await _purge(runtime)
    assert await _kept(owner) == [event]
    assert other not in await _kept(owner)
    await _set_state(owner, change_id, "failed")
    assert await _purge(runtime) == 1
    assert await _kept(owner) == []


# AC1: a cursor past the event, with no job (the I3-18 relay of a rollback passes over it). The
# event stays while the change is `pending_dispatch`, so a cursor reset can dispatch it later
async def test_cursor_past_keeps_pending_request(
    admin: Browser, owner: AsyncEngine, runtime: AsyncEngine, jobs_app: App
) -> None:
    change_id = await _request(admin)
    event = await _event_pos(owner, change_id)
    await relay.ensure_cursor(runtime)
    while await relay.jobs_step(runtime, jobs_app, job_kinds={}):
        pass
    passed = await _old_row(owner, "task.changed", "{}")
    await _set_cursor(owner, passed)
    await _age_all(owner)
    assert await _purge(runtime) >= 1
    assert await _kept(owner) == [event]
    await _set_state(owner, change_id, "dispatched")
    assert await _purge(runtime) == 1
    assert await _kept(owner) == []


# AC1: an old row after the cursor still stays under the cursor rule, and a young row stays in
# every case. The keep rule adds rows, it removes none from the other rules
async def test_other_rules_unchanged(
    admin: Browser, owner: AsyncEngine, runtime: AsyncEngine
) -> None:
    change_id = await _request(admin)
    event = await _event_pos(owner, change_id)
    await _set_state(owner, change_id, "done")
    await _age_all(owner)
    after = await _old_row(owner, "task.changed", "{}")
    await _set_cursor(owner, after - 1)
    young = await _old_row(owner, "task.changed", "{}")
    await _execute(owner, "UPDATE outbox SET created_at = now() WHERE pos = :p", p=young)
    await _purge(runtime)
    assert event not in await _kept(owner)
    assert await _kept(owner) == [after, young]


# AC2: the worker starts more than 24 hours after the request, after a purge. The relay still
# finds the event and creates the job, so the field leaves `409 field_change_pending`
async def test_late_worker_start_dispatches_pending_change(
    admin: Browser, owner: AsyncEngine, runtime: AsyncEngine, jobs_app: App
) -> None:
    change_id = await _request(admin)
    await _age_all(owner)
    await _purge(runtime)
    await dispatch(runtime, jobs_app)
    row = await change_row(owner, change_id)
    assert row["state"] == "dispatched"
    assert row["procrastinate_job_id"] is not None
    await _purge(runtime)
    assert await _kept(owner) == []


# AC1 adversarial: another event type that names a pending change in `change_id` is not kept.
# Only `field.change_requested` counts
async def test_adversarial_other_type_with_change_id(
    admin: Browser, owner: AsyncEngine, runtime: AsyncEngine
) -> None:
    change_id = await _request(admin)
    event = await _event_pos(owner, change_id)
    await _old_row(owner, "task.changed", f'{{"change_id": "{change_id}"}}')
    await _age_all(owner)
    await _purge(runtime)
    assert await _kept(owner) == [event]


# AC1 adversarial: a request event with no `change_id`, a malformed one or the ID of a missing
# change does not stop the purge. The purge deletes it and raises no cast error
@pytest.mark.parametrize(
    "payload", ["{}", '{"change_id": "not-a-uuid"}', '{"change_id": 7}', '{"change_id": null}']
)
async def test_adversarial_malformed_request_payload(
    owner: AsyncEngine, runtime: AsyncEngine, payload: str
) -> None:
    await _old_row(owner, "field.change_requested", payload)
    missing = f'{{"change_id": "{uuid.uuid7()}"}}'
    await _old_row(owner, "field.change_requested", missing)
    assert await _purge(runtime) == 2
    assert await _kept(owner) == []


# AC1 adversarial: two pending changes on two fields and one done change. Only the two pending
# request events stay
async def test_adversarial_only_pending_requests_stay(
    admin: Browser, owner: AsyncEngine, runtime: AsyncEngine
) -> None:
    first = await _request(admin, "First")
    second = await _request(admin, "Second")
    done = await _request(admin, "Done")
    kept = [await _event_pos(owner, first), await _event_pos(owner, second)]
    await _set_state(owner, done, "done")
    await _age_all(owner)
    await _purge(runtime)
    assert await _kept(owner) == kept
