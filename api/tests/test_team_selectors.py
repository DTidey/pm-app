"""`visible_teams()` for each role -- packet 008 AC4 (AC-02, AC-16)."""

from __future__ import annotations

import pytest
from sqlalchemy import select

from access_support import World
from pm.policy.actor import Actor
from pm.policy.selectors import visible_teams


async def _teams(world: World, actor: Actor | None) -> set[str]:
    async with world.engine.connect() as connection:
        statement = select(visible_teams(actor).subquery().c.name)
        return set((await connection.scalars(statement)).all())


# AC4: viewers none, Contributors the teams that are not retired, administrators every team
@pytest.mark.parametrize(
    ("name", "expected"),
    [
        ("admin", {"Platform", "Data", "Legacy"}),
        ("owner", {"Platform", "Data"}),
        ("stranger", {"Platform", "Data"}),
        ("viewer", set()),
        ("outsider", set()),
        ("suspended", set()),
    ],
)
async def test_visible_teams(world: World, name: str, expected: set[str]) -> None:
    assert await _teams(world, await world.actor(name)) == expected


# AC4 adversarial: a viewer who is a team member still sees no team (AC-02 deny by default)
async def test_adversarial_viewer_member_sees_no_team(world: World) -> None:
    viewer = await world.actor("viewer")
    assert viewer.team_ids
    assert await _teams(world, viewer) == set()


# AC4: a missing actor sees no team
async def test_missing_actor_sees_no_team(world: World) -> None:
    assert await _teams(world, None) == set()
