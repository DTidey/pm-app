"""`visible_projects()` for each role and relation -- packet 008 AC3.

AC-03, AC-04 (C / P), VS-01, AT-14 (C), AT-16 (P part), AT-39 (C part).
"""

from __future__ import annotations

import dataclasses

import pytest
from sqlalchemy import select

from access_support import World, run
from pm.modules.projects.models import project
from pm.operator.access_fixture import EXPECTED_VISIBLE, PROJECTS, project_id, team_id
from pm.policy.actor import Actor
from pm.policy.selectors import project_grants, visible_projects

ALL_NAMES = {fixture.name for fixture in PROJECTS}


async def _visible(world: World, actor: Actor | None, *, archived: bool = False) -> set[str]:
    statement = visible_projects(actor)
    if not archived:
        statement = statement.where(project.c.archived.is_(False))
    async with world.engine.connect() as connection:
        return set((await connection.scalars(select(statement.subquery().c.name))).all())


# AC3: the fixture table of the spec, for each synthetic user (owner, named grant, team grant,
# organisation-visible, none)
@pytest.mark.parametrize("name", sorted(EXPECTED_VISIBLE))
async def test_fixture_visibility(world: World, name: str) -> None:
    assert await _visible(world, await world.actor(name)) == set(EXPECTED_VISIBLE[name])


# AC3 (AT-14, AC-03): an administrator sees every project, archived ones too, without a grant
async def test_administrator_sees_everything(world: World) -> None:
    assert await _visible(world, await world.actor("admin"), archived=True) == ALL_NAMES


# AC3: a user with no relation sees the organisation-visible projects only
@pytest.mark.parametrize("name", ["stranger", "outsider"])
async def test_no_relation_sees_organisation_projects(world: World, name: str) -> None:
    visible = await _visible(world, await world.actor(name), archived=True)
    assert visible == {"Intranet refresh", "Old pilot"}


# AC3 (AC-04 C): suspension takes precedence over membership of a granted team
async def test_suspended_actor_sees_nothing(world: World) -> None:
    actor = await world.actor("suspended")
    assert team_id("Platform") in actor.team_ids
    assert await _visible(world, actor, archived=True) == set()


# AC3 (POL-01): a missing actor sees nothing
async def test_missing_actor_sees_nothing(world: World) -> None:
    assert await _visible(world, None, archived=True) == set()


# AC3 (AT-39 C): grants give visibility, never a role. The viewer's grants keep the viewer role.
async def test_grants_do_not_change_role(world: World) -> None:
    viewer = await world.actor("viewer")
    assert "Finance review" in await _visible(world, viewer)
    assert viewer.role.value == "portfolio_viewer"


# AC3 (AC-04 P): an owner who is now a Portfolio viewer still sees the owned project
async def test_downgraded_owner_keeps_visibility(world: World) -> None:
    await run(
        world.engine, "UPDATE \"user\" SET role = 'portfolio_viewer' WHERE id = :id",
        id=world.users["owner"],
    )  # fmt: skip
    assert "Private budget" in await _visible(world, await world.actor("owner"))


# AC3 adversarial: a grant to a retired team opens nothing, even when a stale actor still
# carries the team ID (the selector checks the team row, not only the actor)
async def test_adversarial_retired_team_grant(world: World) -> None:
    contributor = await world.actor("contributor")
    stale = dataclasses.replace(contributor, team_ids=contributor.team_ids | {team_id("Legacy")})
    assert "Finance review" not in await _visible(world, stale)


# AC3 adversarial: team membership alone never opens a restricted project (AC-18, AT-16)
async def test_adversarial_membership_without_grant(world: World) -> None:
    viewer = await world.actor("viewer")
    # Platform is granted Research pipeline. The viewer joins Data only, never Platform.
    assert "Research pipeline" not in await _visible(world, viewer)


# AC3 adversarial: the selector, not the caller, filters visibility. A raw select of the same
# table would show restricted names, so every caller must start from the selector.
async def test_adversarial_unfiltered_select_differs(world: World) -> None:
    async with world.engine.connect() as connection:
        raw = set((await connection.scalars(select(project.c.name))).all())
    assert raw - await _visible(world, await world.actor("stranger"), archived=True) == {
        "Research pipeline",
        "Finance review",
        "Board pack",
        "Private budget",
    }


# AC3: the grant list goes to managers only, with both grant kinds and their names
async def test_project_grants_for_managers_only(world: World) -> None:
    finance = project_id("Finance review")

    async def grants(name: str) -> set[tuple[object, object]]:
        statement = project_grants(await world.actor(name), finance)
        async with world.engine.connect() as connection:
            rows = (await connection.execute(statement)).all()
        return {(row.user_name, row.team_name) for row in rows}

    assert await grants("admin") == {("Viewer", None), (None, "Legacy")}
    assert await grants("viewer") == set()  # a grantee is not a manager
    assert await grants("owner") == set()  # owner of other projects only
    assert await grants("suspended") == set()
