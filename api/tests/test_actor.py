"""The actor: built once per request from current state -- packet 008 AC2 (POL-01).

ARCHITECTURE.md 4.5: user ID, role, enabled state, team IDs and the current disclosure revision.
"""

from __future__ import annotations

import uuid

from fastapi import FastAPI

from access_support import World, get, run
from pm.auth.models import Role
from pm.operator.access_fixture import team_id
from pm.policy.actor import load_actor


# AC2: role, enabled state, memberships of teams that are not retired, disclosure revision
async def test_load_actor_fields(world: World) -> None:
    await run(world.engine, "UPDATE disclosure_revision SET value = 7")
    contributor = await world.actor("contributor")
    assert contributor.role is Role.CONTRIBUTOR
    assert contributor.enabled is True
    # Platform only: the contributor is also a member of the retired team Legacy.
    assert contributor.team_ids == {team_id("Platform")}
    assert contributor.disclosure_revision == 7
    assert contributor.is_contributor and not contributor.is_administrator
    viewer = await world.actor("viewer")
    assert viewer.team_ids == {team_id("Data")}
    assert not viewer.is_contributor


# AC2: a suspended user is a disabled actor, and no role helper is true for it
async def test_suspended_actor_is_disabled(world: World) -> None:
    actor = await world.actor("suspended")
    assert actor.enabled is False
    assert not actor.is_contributor and not actor.is_administrator


# AC2: an unknown user gives no actor
async def test_unknown_user_has_no_actor(world: World) -> None:
    async with world.engine.connect() as connection:
        assert await load_actor(connection, uuid.uuid7()) is None


# AC2 adversarial: a user with no membership gets an empty set, not None
async def test_actor_without_memberships(world: World) -> None:
    assert (await world.actor("stranger")).team_ids == frozenset()


# AC2: the dependency builds the actor from the session user, so a role change applies at the
# next request (C, AC-04: current state at each protected request). Packet 009: the team schema
# shows the role, because a viewer gets no description.
async def test_dependency_uses_current_role(app: FastAPI, world: World) -> None:
    browser = await world.browser(app, "viewer")
    path = f"/api/v1/teams/{team_id('Data')}"
    assert "description" not in (await get(browser, path)).json()
    await run(
        world.engine,
        "UPDATE \"user\" SET role = 'contributor' WHERE id = :id",
        id=world.users["viewer"],
    )
    assert "description" in (await get(browser, path)).json()
