"""`visible_teams()` for each role -- packet 008 AC4 (AC-02, AC-16), packet 009 AC1.

Packet 009: David's decision of 2026-12-04 (to be recorded as DEC-32). Portfolio viewers see the
teams that are not retired. A retired team gives no access.
"""

from __future__ import annotations

import pytest
from sqlalchemy import select

from access_support import World, run
from pm.operator.access_fixture import team_id
from pm.policy.actor import Actor
from pm.policy.selectors import visible_teams


async def _teams(world: World, actor: Actor | None) -> set[str]:
    async with world.engine.connect() as connection:
        statement = select(visible_teams(actor).subquery().c.name)
        return set((await connection.scalars(statement)).all())


# Packet 009 AC1: viewers and Contributors the teams that are not retired, administrators every
# team, a suspended actor none
@pytest.mark.parametrize(
    ("name", "expected"),
    [
        ("admin", {"Platform", "Data", "Legacy"}),
        ("owner", {"Platform", "Data"}),
        ("stranger", {"Platform", "Data"}),
        ("viewer", {"Platform", "Data"}),
        ("outsider", {"Platform", "Data"}),
        ("suspended", set()),
    ],
)
async def test_visible_teams(world: World, name: str, expected: set[str]) -> None:
    assert await _teams(world, await world.actor(name)) == expected


# Packet 009 AC1 and AC6 adversarial: a viewer who is a member of the retired team still does
# not see it. A selector that forgets the retired filter for viewers fails here.
async def test_adversarial_viewer_member_of_retired_team(world: World) -> None:
    await run(
        world.engine,
        "INSERT INTO team_membership (team_id, user_id, created_by) VALUES (:t, :u, :u)",
        t=team_id("Legacy"),
        u=world.users["viewer"],
    )
    viewer = await world.actor("viewer")
    assert team_id("Legacy") not in viewer.team_ids
    assert await _teams(world, viewer) == {"Platform", "Data"}
    # A stale actor that still carries the retired team ID sees no more.
    stale = Actor(viewer.user_id, viewer.role, True, frozenset({team_id("Legacy")}), 0)
    assert await _teams(world, stale) == {"Platform", "Data"}


# AC4: a missing actor sees no team
async def test_missing_actor_sees_no_team(world: World) -> None:
    assert await _teams(world, None) == set()
