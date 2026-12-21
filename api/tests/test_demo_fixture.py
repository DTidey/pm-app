"""The demo fixture of `dev-seed` -- packet 012 AC15.

The demo starts with data: two projects with tasks in all four columns, one Done task outside the
KX-05 window. A rerun changes nothing and takes no display number.

Packet 072 (DEC-50.20 A, AT-136.1): a third project, Kiosk rollout, is Completed. Its board opens,
and a task edit, move, reorder or create in it gets the real 403 (LIF-01).
"""

from __future__ import annotations

import uuid
from typing import Any

from fastapi import FastAPI

from access_support import World, get, run, value
from asgi_client import Result
from detail_support import patch_task
from identity_support import Browser
from pm.operator.access_fixture import team_id
from pm.operator.demo_fixture import (
    DEMO_PROJECTS,
    DEMO_TASKS,
    KIOSK,
    WAREHOUSE,
    WEBSITE,
    demo_project_id,
    lock_demo_columns,
    seed_demo_fixture,
)
from task_support import FORBIDDEN, STATES, board, column, create_task, move, reorder, titles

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


async def _seed(world: World) -> tuple[int, int, int]:
    async with world.engine.begin() as connection:
        await lock_demo_columns(connection)  # packet 038: the caller takes the column locks
        return await seed_demo_fixture(connection, world.users, world.users["admin"])


# AC15: the first run writes 3 projects (packet 072: Kiosk rollout), 13 tasks and (packet 038)
# 1 grant. A rerun changes nothing.
async def test_seed_is_idempotent(world: World) -> None:
    assert await _seed(world) == (len(DEMO_PROJECTS), len(DEMO_TASKS), 1) == (3, 13, 1)
    before = await value(world.engine, _STATE)
    assert await _seed(world) == (0, 0, 0)
    assert await value(world.engine, _STATE) == before


# AC15 (ACT-01): every demo task has a creation event. The 8 tasks outside To Do also have one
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
    assert await value(world.engine, "SELECT count(*) FROM activity") == 21


# AC15 (round 2): each seeded task row agrees with its history. created_at is the time of its
# task.created event, updated_at and state_entered_at are the time of its last event, and
# workflow_revision is 1 plus the number of workflow events.
async def test_demo_rows_match_history(world: World) -> None:
    await _seed(world)
    rows = await value(
        world.engine,
        "SELECT json_agg(json_build_object('title', t.title,"
        " 'created', t.created_at = (SELECT occurred_at FROM activity"
        "   WHERE task_id = t.id AND action = 'task.created'),"
        " 'updated', t.updated_at = (SELECT max(occurred_at) FROM activity WHERE task_id = t.id),"
        " 'entered', t.state_entered_at = (SELECT max(occurred_at) FROM activity"
        "   WHERE task_id = t.id),"
        " 'revision', t.workflow_revision = 1 + (SELECT count(*) FROM activity"
        "   WHERE task_id = t.id AND action = 'task.workflow_changed'),"
        " 'order', t.created_at <= t.state_entered_at)) FROM task t",
    )
    assert len(rows) == len(DEMO_TASKS)
    for row in rows:
        assert all(row[key] for key in ("created", "updated", "entered", "revision", "order")), row
    revisions = await value(
        world.engine,
        "SELECT json_object_agg(title, workflow_revision) FROM task",
    )
    for fixture in DEMO_TASKS:
        assert revisions[fixture.title] == (1 if fixture.state.value == "todo" else 2)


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


KIOSK_TODO = ["Order the floor stands", "Write the visitor guide"]
KIOSK_STATE = (
    "SELECT json_build_object("
    "'project', (SELECT row_to_json(p) FROM project p WHERE id = :project),"
    "'tasks', (SELECT json_agg(row_to_json(t) ORDER BY t.id) FROM task t"
    " WHERE project_id = :project),"
    "'activity', (SELECT count(*) FROM activity),"
    "'task_sequence', (SELECT last_value FROM task_display_number_seq))"
)


async def _kiosk_cards(browser: Browser) -> dict[str, dict[str, Any]]:
    body = (await board(browser, demo_project_id(KIOSK))).json()
    return {card["title"]: card for c in body["columns"] for card in c["items"]}


# Packet 072 AC1 (DEC-50.20 A, LIF-01): Kiosk rollout is a Completed organisation project of
# `owner`, not archived. Every synthetic user lists it, and a Contributor opens its board with
# 2 To Do cards and 1 In Progress card.
async def test_kiosk_is_completed_and_readable(app: FastAPI, world: World) -> None:
    await _seed(world)
    contributor = await world.browser(app, "contributor")
    listed = (await get(contributor, "/api/v1/projects")).json()
    (item,) = [p for p in listed["items"] if p["name"] == KIOSK]
    assert (item["lifecycle_status"], item["archived"], item["visibility"]) == (
        "completed",
        False,
        "organisation",
    )
    assert item["task_counts"] == {"todo": 2, "in_progress": 1, "blocked": 0, "done": 0}
    result = await board(contributor, demo_project_id(KIOSK))
    assert result.status == 200, result.body
    assert titles(result.json(), "todo") == KIOSK_TODO
    assert titles(result.json(), "in_progress") == ["Train the front desk"]
    viewer = await world.browser(app, "viewer")
    names = [p["name"] for p in (await get(viewer, "/api/v1/projects")).json()["items"]]
    assert KIOSK in names


async def _denied_writes(browser: Browser) -> list[Result]:
    """The task writes of the browser that this packet tests in Kiosk rollout: Save, Move to
    (and the drag, which sends the same move), the reorder and Create task."""
    cards = await _kiosk_cards(browser)
    second = cards[KIOSK_TODO[1]]
    return [
        await patch_task(browser, second["id"], {"title": "Denied save"}, if_match=1),
        await move(browser, second, "blocked"),
        await move(browser, second, "in_progress"),
        await reorder(browser, second["id"], to="top"),
        await create_task(browser, team_id("Platform"), demo_project_id(KIOSK), "Denied create"),
    ]


# Packet 072 AC2 (AT-136.1, LIF-01, AC-19): in Kiosk rollout, the tested task writes of the
# browser get the real 403 for the Contributor, the owner and the administrator. Nothing changes:
# no row, no activity event and no display number.
async def test_kiosk_task_writes_are_denied(app: FastAPI, world: World) -> None:
    await _seed(world)
    before = await value(world.engine, KIOSK_STATE, project=demo_project_id(KIOSK))
    for name in ("contributor", "owner", "admin"):
        results = await _denied_writes(await world.browser(app, name))
        assert [(r.status, r.json()) for r in results] == [(403, FORBIDDEN)] * 5, name
    assert await value(world.engine, KIOSK_STATE, project=demo_project_id(KIOSK)) == before


# Packet 072 AC3 (adversarial): the same writes in the open project Website relaunch succeed for
# the Contributor, so the 403 in Kiosk rollout comes from its Completed state, not from the role.
async def test_open_project_control(app: FastAPI, world: World) -> None:
    await _seed(world)
    contributor = await world.browser(app, "contributor")
    created = await create_task(contributor, team_id("Platform"), demo_project_id(WEBSITE), "Ok")
    assert created.status == 201, created.body
    moved = await move(contributor, created.json(), "blocked")
    assert moved.status == 200, moved.body


# Packet 072 AC4: a rerun on a database that holds only the packet 012 demo rows adds Kiosk
# rollout and its 3 tasks with 4 activity events, and no grant. The other rows do not change.
async def test_rerun_adds_only_kiosk(world: World) -> None:
    await _seed(world)
    kiosk = demo_project_id(KIOSK)
    await run(world.engine, "DELETE FROM activity WHERE project_id = :p", p=kiosk)
    await run(world.engine, "DELETE FROM task WHERE project_id = :p", p=kiosk)
    await run(world.engine, "DELETE FROM project WHERE id = :p", p=kiosk)
    others = (
        "SELECT json_build_object("
        "'projects', (SELECT json_agg(row_to_json(p) ORDER BY id) FROM project p),"
        "'tasks', (SELECT json_agg(row_to_json(t) ORDER BY id) FROM task t),"
        "'activity', (SELECT json_agg(row_to_json(a) ORDER BY id) FROM activity a),"
        "'grants', (SELECT json_agg(row_to_json(g) ORDER BY id) FROM project_access_grant g))"
    )
    before = await value(world.engine, others)
    assert await _seed(world) == (1, 3, 0)
    after = await value(
        world.engine,
        others.replace("FROM project p", "FROM project p WHERE id <> :p")
        .replace("FROM task t", "FROM task t WHERE project_id <> :p")
        .replace("FROM activity a", "FROM activity a WHERE project_id IS DISTINCT FROM :p"),
        p=kiosk,
    )
    assert after == before
    added = await value(
        world.engine, "SELECT count(*) FROM activity WHERE project_id = :p", p=kiosk
    )
    assert added == 4
    assert await _seed(world) == (0, 0, 0)


# Packet 072 AC1 (adversarial): the fixed IDs of the new rows do not reuse an ID of the packet
# 012 rows, so a rerun never skips a new row because an old row holds its ID.
def test_kiosk_ids_are_new() -> None:
    ids = [p.id for p in DEMO_PROJECTS] + [t.id for t in DEMO_TASKS]
    assert len(ids) == len(set(ids))
    assert all(isinstance(i, uuid.UUID) and i.version == 7 for i in ids)
