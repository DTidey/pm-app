"""A retired team gives no access on every path -- packet 009 AC6.

David's decision of 2026-12-04 (to be recorded as DEC-32), part 1: a grant to a retired team, or
membership of a retired team, gives no access. Packet 008 already denies. These tests show it for
a Portfolio viewer and a Contributor on each path: the actor, project visibility, the project
list total, the team list, the team detail and the team board decision.

`outsider` (viewer) and `stranger` (Contributor) have no other relation. Each joins the retired
team Legacy, which holds a grant on the restricted project Finance review.
"""

from __future__ import annotations

import pytest
from fastapi import FastAPI
from sqlalchemy import select

from access_support import World, get, names, run
from pm.operator.access_fixture import project_id, team_id
from pm.policy.actions import Action, TeamRecord, authorize
from pm.policy.actor import Actor
from pm.policy.selectors import visible_projects, visible_teams

USERS = ["outsider", "stranger"]
FINANCE = project_id("Finance review")
LEGACY = team_id("Legacy")


async def _join_legacy(world: World, name: str) -> None:
    await run(
        world.engine,
        "INSERT INTO team_membership (team_id, user_id, created_by) VALUES (:t, :u, :u)",
        t=LEGACY,
        u=world.users[name],
    )


def _stale(actor: Actor) -> Actor:
    """The actor as a buggy loader would build it: with the retired team ID."""
    return Actor(actor.user_id, actor.role, True, actor.team_ids | {LEGACY}, 0)


# AC6: the actor holds no retired team
@pytest.mark.parametrize("name", USERS)
async def test_actor_holds_no_retired_team(world: World, name: str) -> None:
    await _join_legacy(world, name)
    assert (await world.actor(name)).team_ids == frozenset()


# AC6: a grant to a retired team opens no project, also for a stale actor
@pytest.mark.parametrize("name", USERS)
async def test_retired_grant_opens_no_project(world: World, name: str) -> None:
    await _join_legacy(world, name)
    actor = await world.actor(name)
    async with world.engine.connect() as connection:
        for candidate in (actor, _stale(actor)):
            statement = select(visible_projects(candidate).subquery().c.id)
            ids = set((await connection.scalars(statement)).all())
            assert FINANCE not in ids


# AC6: the project list, its total and the detail leave out Finance review
@pytest.mark.parametrize("name", USERS)
async def test_retired_grant_absent_from_api(app: FastAPI, world: World, name: str) -> None:
    await _join_legacy(world, name)
    browser = await world.browser(app, name)
    page = (await get(browser, "/api/v1/projects")).json()
    assert (names(page), page["total"]) == (["Intranet refresh"], 1)
    assert (await get(browser, f"/api/v1/projects/{FINANCE}")).status == 404


# AC6: the team list, its total and the detail leave out the retired team for its members
@pytest.mark.parametrize("name", USERS)
async def test_retired_team_absent_from_team_routes(app: FastAPI, world: World, name: str) -> None:
    await _join_legacy(world, name)
    browser = await world.browser(app, name)
    result = await get(browser, "/api/v1/teams")
    assert (names(result.json()), result.json()["total"]) == (["Data", "Platform"], 2)
    assert b"Legacy" not in result.body
    assert (await get(browser, f"/api/v1/teams/{LEGACY}")).status == 404
    async with world.engine.connect() as connection:
        statement = select(visible_teams(_stale(await world.actor(name))).subquery().c.id)
        assert LEGACY not in set((await connection.scalars(statement)).all())


# AC6 (AC-18): the team board of a retired team is denied to its members, also to a stale actor
@pytest.mark.parametrize("name", USERS)
async def test_retired_team_board_denied(world: World, name: str) -> None:
    await _join_legacy(world, name)
    actor = await world.actor(name)
    record = TeamRecord(id=LEGACY, retired=True)
    assert not authorize(actor, Action.TEAM_BOARD_READ, record)
    assert not authorize(_stale(actor), Action.TEAM_BOARD_READ, record)
    assert not authorize(_stale(actor), Action.TEAM_READ, record)
