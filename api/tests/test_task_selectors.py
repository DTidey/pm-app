"""`visible_tasks()` and `counted_project_tasks()` -- packet 012 AC2 and AC13 (selector part).

AC-02, AC-04, AC-17, AC-18 (C parts), D-03.C, D-03.P, POL-01 and POL-03 (C).
"""

from __future__ import annotations

import uuid

from sqlalchemy import func, select

from access_support import World, run
from pm.modules.tasks.models import task
from pm.operator.access_fixture import project_id, team_id
from pm.policy.actor import Actor
from pm.policy.selectors import counted_project_tasks, visible_tasks
from task_support import insert_task

PLATFORM, DATA, LEGACY = team_id("Platform"), team_id("Data"), team_id("Legacy")


async def _seed(world: World) -> dict[str, uuid.UUID]:
    """One task in each project, and one operational task for each team."""
    admin = world.users["admin"]
    tasks = {}
    for name in ("Intranet refresh", "Research pipeline", "Finance review", "Board pack",
                 "Old pilot", "Private budget"):  # fmt: skip
        tasks[name] = await insert_task(
            world.engine, DATA, project_id(name), title=name, created_by=admin
        )
    for name, team in (("ops-platform", PLATFORM), ("ops-data", DATA), ("ops-legacy", LEGACY)):
        tasks[name] = await insert_task(world.engine, team, None, title=name, created_by=admin)
    return tasks


async def _titles(world: World, actor: Actor | None) -> set[str]:
    async with world.engine.connect() as connection:
        rows = await connection.execute(visible_tasks(actor).with_only_columns(task.c.title))
        return set(rows.scalars())


ALL_PROJECT_TASKS = {
    "Intranet refresh",
    "Research pipeline",
    "Finance review",
    "Board pack",
    "Old pilot",
    "Private budget",
}


# AC2: each role and relation sees exactly these task records
async def test_visible_tasks(world: World) -> None:
    await _seed(world)
    expected = {
        # Administrator: every task, also operational tasks of a retired team.
        "admin": ALL_PROJECT_TASKS | {"ops-platform", "ops-data", "ops-legacy"},
        # Owner: organisation projects, own restricted projects, team grant via Platform, and
        # operational tasks of Platform.
        "owner": {
            "Intranet refresh",
            "Old pilot",
            "Research pipeline",
            "Private budget",
            "ops-platform",
        },  # fmt: skip
        # Member of Platform and of retired Legacy: Legacy opens neither Finance review nor
        # its operational task (DEC-32.1).
        "contributor": {"Intranet refresh", "Old pilot", "Research pipeline", "ops-platform"},
        # No relation: organisation projects only, no operational task (AC-17, AC-18).
        "stranger": {"Intranet refresh", "Old pilot"},
        # Portfolio viewers read no task record, also with grants and memberships (AC-02).
        "viewer": set(),
        "outsider": set(),
        "suspended": set(),
    }
    for name, titles in expected.items():
        assert await _titles(world, await world.actor(name)) == titles, name


async def test_missing_actor_sees_no_task(world: World) -> None:
    await _seed(world)
    assert await _titles(world, None) == set()


# AC2 (AC-04, VS-01): a person grant opens the tasks of a restricted project
async def test_person_grant(world: World) -> None:
    await _seed(world)
    await run(
        world.engine,
        "INSERT INTO project_access_grant (id, project_id, user_id, created_by)"
        " VALUES (:id, :p, :u, :u)",
        id=uuid.uuid7(),
        p=project_id("Private budget"),
        u=world.users["stranger"],
    )
    assert "Private budget" in await _titles(world, await world.actor("stranger"))


# AC2 adversarial (AC-18, DEC-32.1): a stale actor that still holds a retired team ID gets
# that team's operational task only while the team is in team_ids. load_actor() drops it, so
# the next request sees nothing.
async def test_adversarial_retired_team_operational_task(world: World) -> None:
    await _seed(world)
    actor = await world.actor("contributor")
    assert LEGACY not in actor.team_ids
    assert "ops-legacy" not in await _titles(world, actor)


async def _counts(world: World, actor: Actor | None) -> dict[tuple[str, str], int]:
    counted = counted_project_tasks(actor).subquery()
    statement = select(counted.c.project_id, counted.c.workflow_state, func.count()).group_by(
        counted.c.project_id, counted.c.workflow_state
    )
    names = {project_id(name): name for name in ALL_PROJECT_TASKS}
    async with world.engine.connect() as connection:
        rows = (await connection.execute(statement)).all()
    return {(names[p], state): int(count) for p, state, count in rows}


# AC13 (D-03.C, POL-03): viewers count the tasks of the projects that they can see, without
# task records. Operational tasks, archived tasks and invisible projects add nothing.
async def test_counted_project_tasks(world: World) -> None:
    tasks = await _seed(world)
    await run(world.engine, "UPDATE task SET archived = true WHERE id = :id",
              id=tasks["Board pack"])  # fmt: skip
    viewer = await _counts(world, await world.actor("viewer"))
    assert viewer == {("Intranet refresh", "todo"): 1, ("Old pilot", "todo"): 1,
                      ("Finance review", "todo"): 1}  # fmt: skip
    stranger = await _counts(world, await world.actor("stranger"))
    assert set(stranger) == {("Intranet refresh", "todo"), ("Old pilot", "todo")}
    assert await _counts(world, await world.actor("suspended")) == {}
    assert await _counts(world, None) == {}
