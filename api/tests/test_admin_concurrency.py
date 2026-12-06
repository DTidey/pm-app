"""Administration writes under concurrent access changes -- packet 018 AC12.

AC-28 (C, rules 1-5): authority is checked inside the write transaction, and a concurrent change
of suspension, role or team state is ordered with the write. DEC-29.4 (C): one lock order. The
tests hold an access change open on the owner role, start the API write, wait until the write
waits for a lock, then commit the change. AT-106 (C) part: the mechanism for these writes.
"""

from __future__ import annotations

import asyncio
from collections.abc import Awaitable
from typing import Any

import pytest
from fastapi import FastAPI
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine

from access_support import World, value
from admin_support import DATA, audit_rows, members, role_of, send
from task_support import FORBIDDEN, NOT_FOUND
from test_team_writes_api import TEAM_RETIRED
from test_users_api import LAST_ADMINISTRATOR


async def _wait_for_any_lock_wait(engine: AsyncEngine) -> None:
    """Wait until some backend of this database waits for a lock, at most 10 seconds."""
    for _ in range(200):
        async with engine.connect() as connection:
            waiting = await connection.scalar(
                text(
                    "SELECT count(*) FROM pg_stat_activity"
                    " WHERE wait_event_type = 'Lock' AND datname = current_database()"
                )
            )
        if waiting:
            return
        await asyncio.sleep(0.05)
    raise AssertionError("the write never waited for a lock")


async def _while_change_holds(world: World, change_sql: str, write: Awaitable[Any]) -> Any:
    """Hold an access change (the revision row exclusively), start the write, wait until it
    waits, then commit the change and return the answer of the write."""
    async with world.engine.connect() as change:
        await change.begin()
        await change.execute(text("UPDATE disclosure_revision SET value = value + 1"))
        await change.execute(text(change_sql), {"admin": world.users["admin"], "data": DATA})
        task = asyncio.ensure_future(write)
        await _wait_for_any_lock_wait(world.engine)
        assert not task.done()
        await change.commit()
    return await task


# AC12 (AC-28 rules 3-5): the administrator is downgraded while the role change waits. The write
# is checked under the new role: 403, and nothing commits.
async def test_role_change_after_actor_downgrade(app: FastAPI, world: World) -> None:
    admin = await world.browser(app, "admin")
    path = f"/api/v1/users/{world.users['contributor']}"
    write = send(admin, "PATCH", path, {"role": "service_administrator"})
    demote = "UPDATE \"user\" SET role = 'contributor' WHERE id = :admin"
    result = await _while_change_holds(world, demote, write)
    assert (result.status, result.json()) == (403, FORBIDDEN)
    assert await role_of(world.engine, world.users["contributor"]) == "contributor"
    assert await audit_rows(world.engine) == []


# AC12 (AC-28 rule 5): the administrator is suspended while a suspension waits. The fresh actor
# is disabled, so the answer is the non-disclosing 404, and nothing commits.
async def test_suspension_after_actor_suspension(app: FastAPI, world: World) -> None:
    admin = await world.browser(app, "admin")
    path = f"/api/v1/users/{world.users['owner']}/suspend"
    suspend_actor = 'UPDATE "user" SET suspended = true WHERE id = :admin'
    result = await _while_change_holds(world, suspend_actor, send(admin, "POST", path))
    assert (result.status, result.json()) == (404, NOT_FOUND)
    suspended = await value(
        world.engine, 'SELECT suspended FROM "user" WHERE id = :id', id=world.users["owner"]
    )
    assert suspended is False


# AC12 (DEC-33, 01-work-management 5.1): a membership add that waits for the retirement of its
# team is checked against the retired team: 409 team_retired, and no membership
async def test_add_member_after_retirement(app: FastAPI, world: World) -> None:
    admin = await world.browser(app, "admin")
    path = f"/api/v1/teams/{DATA}/memberships"
    write = send(admin, "POST", path, {"user_id": str(world.users["stranger"])})
    retire = "UPDATE team SET retired = true WHERE id = :data"
    result = await _while_change_holds(world, retire, write)
    assert (result.status, result.json()) == (409, TEAM_RETIRED)
    assert world.users["stranger"] not in await members(world.engine, DATA)


# AC12 adversarial: the last two enabled administrators downgrade themselves at the same time.
# The access changes are ordered, so exactly one passes and one enabled administrator remains.
@pytest.mark.parametrize("attempt", range(3))
async def test_concurrent_self_downgrades(app: FastAPI, world: World, attempt: int) -> None:
    await send(
        await world.browser(app, "admin"),
        "PATCH",
        f"/api/v1/users/{world.users['owner']}",
        {"role": "service_administrator"},
    )
    admin, owner = await world.browser(app, "admin"), await world.browser(app, "owner")
    results = await asyncio.gather(
        send(admin, "PATCH", f"/api/v1/users/{world.users['admin']}", {"role": "contributor"}),
        send(owner, "PATCH", f"/api/v1/users/{world.users['owner']}", {"role": "contributor"}),
    )
    assert sorted(result.status for result in results) == [200, 409]
    assert LAST_ADMINISTRATOR in [result.json() for result in results]
    enabled = await value(
        world.engine,
        "SELECT count(*) FROM \"user\" WHERE role = 'service_administrator' AND NOT suspended",
    )
    assert enabled == 1
