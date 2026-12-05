"""The demo fixture of `dev-seed` -- packet 012 AC15.

The demo starts with data: two projects with tasks in all four columns, one Done task outside the
KX-05 window. A rerun changes nothing and takes no display number.
"""

from __future__ import annotations

from fastapi import FastAPI

from access_support import World, get, value
from pm.operator.demo_fixture import (
    DEMO_PROJECTS,
    DEMO_TASKS,
    WAREHOUSE,
    WEBSITE,
    demo_project_id,
    seed_demo_fixture,
)
from task_support import STATES, board, column

_STATE = (
    "SELECT json_build_object("
    "'projects', (SELECT json_agg(json_build_array(name, display_number) ORDER BY name)"
    " FROM project),"
    "'tasks', (SELECT json_agg(json_build_array(title, display_number, workflow_state,"
    " project_board_rank, team_board_rank) ORDER BY title) FROM task),"
    "'grants', (SELECT count(*) FROM project_access_grant),"
    "'activity', (SELECT count(*) FROM activity),"
    "'task_sequence', (SELECT last_value FROM task_display_number_seq))"
)


async def _seed(world: World) -> tuple[int, int]:
    async with world.engine.begin() as connection:
        return await seed_demo_fixture(connection, world.users, world.users["admin"])


# AC15: the first run writes 2 projects and 10 tasks. A rerun changes nothing.
async def test_seed_is_idempotent(world: World) -> None:
    assert await _seed(world) == (len(DEMO_PROJECTS), len(DEMO_TASKS)) == (2, 10)
    before = await value(world.engine, _STATE)
    assert await _seed(world) == (0, 0)
    assert await value(world.engine, _STATE) == before


# AC15 (ACT-01): every demo task has a creation event. The 7 tasks outside To Do also have one
# workflow event from To Do, at the time that they entered their state.
async def test_demo_history(world: World) -> None:
    await _seed(world)
    history = await value(
        world.engine,
        "SELECT json_object_agg(t.title, (SELECT json_agg(json_build_array(a.action,"
        " a.details->>'to_state', a.occurred_at <= t.state_entered_at) ORDER BY a.occurred_at)"
        " FROM activity a WHERE a.task_id = t.id)) FROM task t",
    )
    for fixture in DEMO_TASKS:
        events = history[fixture.title]
        assert events[0][0] == "task.created"
        if fixture.state.value == "todo":
            assert len(events) == 1
        else:
            assert events[1:] == [["task.workflow_changed", fixture.state.value, True]]
    assert await value(world.engine, "SELECT count(*) FROM activity") == 17


# AC15 (KX-05): every column of the demo boards has cards, and one Done task is outside the
# 30-day window. The restricted demo project opens through its Platform team grant only.
async def test_demo_boards(app: FastAPI, world: World) -> None:
    await _seed(world)
    owner = await world.browser(app, "owner")
    website = (await board(owner, demo_project_id(WEBSITE))).json()
    assert all(column(website, state)["items"] for state in STATES)
    assert (website["done_window"]["recent_total"], website["done_window"]["all_total"]) == (1, 2)
    contributor = await world.browser(app, "contributor")
    warehouse = (await board(contributor, demo_project_id(WAREHOUSE))).json()
    assert [column(warehouse, state)["total"] for state in STATES] == [1, 1, 1, 1]
    stranger = await world.browser(app, "stranger")
    assert (await board(stranger, demo_project_id(WAREHOUSE))).status == 404
    viewer = await world.browser(app, "viewer")
    listed = (await get(viewer, "/api/v1/projects")).json()
    (item,) = [p for p in listed["items"] if p["name"] == WEBSITE]
    assert item["task_counts"] == {"todo": 2, "in_progress": 1, "blocked": 1, "done": 2}
