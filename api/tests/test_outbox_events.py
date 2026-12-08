"""The live events of the Increment 2 task writes -- packet 026 AC3 and AC6.

Spec 025, section c (DEC-45.6): each write adds its events in the order of the spec table. A
write that changes nothing, and a refused write, add none. Payloads hold identifiers, workflow
states, change kinds and field keys only (DEC-29.1, AC-27 rule 6). Every request runs as the
runtime role through the application.
"""

from __future__ import annotations

import json
import uuid
from typing import Any

import pytest
from fastapi import FastAPI

from access_support import World
from detail_support import DATA, INTRANET, PLATFORM, assign, new_task, patch_task, unassign
from outbox_support import highest_pos, outbox_after
from task_support import create_task, move, reorder

SECRET_TITLE = "Payload must not carry this title"
COLUMN_KEYS = {"task_id", "project_id", "team_id", "boards", "column", "change"}
TASK_KEYS = {"task_id", "project_id", "team_id", "change", "fields"}


async def _events(world: World, start: int) -> list[tuple[str, dict[str, Any]]]:
    return [(row["event_type"], row["payload"]) for row in await outbox_after(world.engine, start)]


def _column(task: dict[str, Any], column: str, change: str, **extra: Any) -> dict[str, Any]:
    project = task["project"]["id"] if task.get("project") else None
    payload = {
        "task_id": task["id"],
        "project_id": project,
        "team_id": task["team"]["id"],
        "boards": ["project", "team"] if project else ["team"],
        "column": column,
        "change": change,
    }
    return {**payload, **extra}


def _task(task: dict[str, Any], change: str, fields: list[str], **extra: Any) -> dict[str, Any]:
    project = task["project"]["id"] if task.get("project") else None
    payload = {
        "task_id": task["id"],
        "project_id": project,
        "team_id": task["team"]["id"],
        "change": change,
        "fields": fields,
    }
    return {**payload, **extra}


# AC3: a project task create writes one column event for To Do on both boards
async def test_create(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    start = await highest_pos(world.engine)
    created = await new_task(owner)
    assert await _events(world, start) == [("column.changed", _column(created, "todo", "created"))]


# AC3: an operational task is on its team board only
async def test_create_operational(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    start = await highest_pos(world.engine)
    created = await new_task(owner, project=None)
    events = await _events(world, start)
    assert events == [("column.changed", _column(created, "todo", "created"))]
    assert events[0][1]["boards"] == ["team"]


# AC3: a move writes the old column, the new column, then the task event
async def test_move(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    created = await new_task(owner)
    start = await highest_pos(world.engine)
    assert (await move(owner, created, "blocked")).status == 200
    assert await _events(world, start) == [
        ("column.changed", _column(created, "todo", "workflow")),
        ("column.changed", _column(created, "blocked", "workflow")),
        ("task.changed", _task(created, "workflow", ["status"])),
    ]


# AC3 adversarial: a move to the current state and a stale move (409) write nothing
async def test_move_without_change(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    created = await new_task(owner)
    start = await highest_pos(world.engine)
    assert (await move(owner, created, "todo")).status == 200
    stale = await move(owner, created, "done", expected_workflow_revision=7)
    assert stale.status == 409
    assert await _events(world, start) == []


# AC3: a reorder writes one order event for the named board only, with no rank
@pytest.mark.parametrize("board", ["project", "team"])
async def test_reorder(app: FastAPI, world: World, board: str) -> None:
    owner = await world.browser(app, "owner")
    first = await new_task(owner, title="First")
    second = await new_task(owner, title="Second")
    start = await highest_pos(world.engine)
    assert (await reorder(owner, second["id"], board=board, to="top")).status == 200
    expected = _column(second, "todo", "order", boards=[board])
    assert await _events(world, start) == [("column.changed", expected)]
    assert first["id"] != second["id"]


# AC3: a text edit writes the detail events with the changed field keys only
async def test_edit(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    created = await new_task(owner)
    start = await highest_pos(world.engine)
    body = {"title": SECRET_TITLE, "description": "Kept"}
    assert (await patch_task(owner, created["id"], body, if_match=1)).status == 200
    assert await _events(world, start) == [
        ("column.changed", _column(created, "todo", "detail")),
        ("task.changed", _task(created, "detail", ["title", "description"])),
    ]


# AC3 adversarial: an edit that changes nothing, and a stale If-Match, write nothing
async def test_edit_without_change(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    created = await new_task(owner, title="Same")
    start = await highest_pos(world.engine)
    assert (await patch_task(owner, created["id"], {"title": "Same"}, if_match=1)).status == 200
    assert (await patch_task(owner, created["id"], {"title": "New"}, if_match=9)).status == 409
    assert await _events(world, start) == []


# AC3 (spec 025, d3): text and team in one edit: the detail events, the scope events with the old
# team, then access.changed with the old and new team
async def test_edit_with_team_change(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    created = await new_task(owner)
    start = await highest_pos(world.engine)
    body = {"title": "Moved", "team_id": str(DATA)}
    assert (await patch_task(owner, created["id"], body, if_match=1)).status == 200
    moved = {**created, "team": {"id": str(DATA)}}
    old = str(PLATFORM)
    access = {
        "kind": "task.team_changed",
        "task_id": created["id"],
        "project_id": str(INTRANET),
        "from_team_id": old,
        "to_team_id": str(DATA),
    }
    assert await _events(world, start) == [
        ("column.changed", _column(created, "todo", "detail")),
        ("task.changed", _task(created, "detail", ["title"])),
        ("column.changed", _column(moved, "todo", "scope", old_team_id=old)),
        ("task.changed", _task(moved, "scope", ["team_id"], old_team_id=old)),
        ("access.changed", access),
    ]


# AC3: an assignee add writes the detail events and notifications.changed for the recipient
async def test_assign_other(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    created = await new_task(owner)
    contributor = world.users["contributor"]
    start = await highest_pos(world.engine)
    assert (await assign(owner, created["id"], contributor)).status == 201
    assert await _events(world, start) == [
        ("column.changed", _column(created, "todo", "detail")),
        ("task.changed", _task(created, "detail", ["assignees"])),
        ("notifications.changed", {"user_id": str(contributor), "task_id": created["id"]}),
    ]


# AC3 (NT-01): a self-assignment records no notification, so it writes no notifications.changed.
# A second add of the same person writes nothing.
async def test_assign_self_and_again(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    created = await new_task(owner)
    start = await highest_pos(world.engine)
    assert (await assign(owner, created["id"], world.users["owner"])).status == 201
    assert (await assign(owner, created["id"], world.users["owner"])).status == 200
    assert await _events(world, start) == [
        ("column.changed", _column(created, "todo", "detail")),
        ("task.changed", _task(created, "detail", ["assignees"])),
    ]


# AC3: a removal writes the detail events and no notification. Removing a non-assignee: nothing.
async def test_unassign(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    created = await new_task(owner)
    assert (await assign(owner, created["id"], world.users["owner"])).status == 201
    start = await highest_pos(world.engine)
    assert (await unassign(owner, created["id"], world.users["owner"])).status == 200
    assert (await unassign(owner, created["id"], world.users["owner"])).status == 200
    assert await _events(world, start) == [
        ("column.changed", _column(created, "todo", "detail")),
        ("task.changed", _task(created, "detail", ["assignees"])),
    ]


# AC3 adversarial: refused writes (viewer create 403, a stranger's move of an operational task
# 404, unknown team 422) write nothing
async def test_refused_writes(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    created = await new_task(owner, project=None)
    start = await highest_pos(world.engine)
    viewer, stranger = await world.browser(app, "viewer"), await world.browser(app, "stranger")
    assert (await create_task(viewer, PLATFORM, INTRANET, "No")).status == 403
    assert (await move(stranger, created, "done")).status == 404
    assert (await create_task(owner, uuid.uuid7(), INTRANET, "No")).status == 422
    assert await _events(world, start) == []


# AC6 (DEC-29.1, AC-27 rules 6 and 14): payloads hold only the listed keys and no text or pos
async def test_payloads_hold_identifiers_only(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    start = await highest_pos(world.engine)
    created = await new_task(owner, title=SECRET_TITLE)
    await patch_task(owner, created["id"], {"description": SECRET_TITLE}, if_match=1)
    await assign(owner, created["id"], world.users["contributor"])
    await move(owner, created, "done")
    events = await _events(world, start)
    assert len(events) == 9
    for event_type, payload in events:
        assert SECRET_TITLE not in json.dumps(payload)
        assert "pos" not in payload
        if event_type == "column.changed":
            assert set(payload) == COLUMN_KEYS
        elif event_type == "task.changed":
            assert set(payload) == TASK_KEYS
        else:
            assert set(payload) == {"user_id", "task_id"}
