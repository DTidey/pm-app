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

from access_support import World, run, value
from admin_support import send
from detail_support import DATA, INTRANET, PLATFORM, assign, new_task, patch_task, unassign
from identity_support import Browser
from outbox_support import highest_pos, listener, outbox_after, received
from task_support import create_project, create_task, move, reorder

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
        # Packet 081: the task left the old team board
        (
            "task.left_board",
            {
                "task_id": created["id"],
                "project_id": str(INTRANET),
                "team_id": old,
                "boards": ["team"],
            },
        ),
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
    # Packet 088: the move also notifies the assignee (NT-01), so 10 events
    assert len(events) == 10
    for event_type, payload in events:
        assert SECRET_TITLE not in json.dumps(payload)
        assert "pos" not in payload
        if event_type == "column.changed":
            assert set(payload) == COLUMN_KEYS
        elif event_type == "task.changed":
            assert set(payload) == TASK_KEYS
        else:
            assert set(payload) == {"user_id", "task_id"}


# ---- Codex round 2, finding 1: a reorder that changes nothing publishes nothing (AC3) ----


async def _own_column(app: FastAPI, world: World, count: int) -> tuple[Browser, list[str]]:
    """A new team and a new project, so both To Do columns hold only `count` new cards, in
    creation order. The administrator creates and reorders them."""
    admin = await world.browser(app, "admin")
    team = (await send(admin, "POST", "/api/v1/teams", {"name": f"Own {uuid.uuid7()}"})).json()
    project = await create_project(admin, "Own column")
    ids = []
    for number in range(count):
        result = await create_task(admin, uuid.UUID(team["id"]), project["id"], f"Card {number}")
        assert result.status == 201, result.body
        ids.append(result.json()["id"])
    return admin, ids


async def _no_publish(
    world: World, outbox_url: str, admin: Browser, moved: str, board: str, **body: str
) -> None:
    """The reorder answers 200, and writes no outbox row and no NOTIFY outbox."""
    start = await highest_pos(world.engine)
    async with listener(outbox_url, "outbox") as listening:
        result = await reorder(admin, moved, board=board, **body)
        assert result.status == 200, result.body
        assert await received(listening) == []
    assert await _events(world, start) == []


# AC3 adversarial: the only card of a column, reordered to the top and to the bottom
@pytest.mark.parametrize("board", ["project", "team"])
@pytest.mark.parametrize("edge", ["top", "bottom"])
async def test_reorder_sole_card(
    app: FastAPI, world: World, identity_urls: tuple[str, str], board: str, edge: str
) -> None:
    admin, (only,) = await _own_column(app, world, 1)
    await _no_publish(world, identity_urls[0], admin, only, board, to=edge)


# AC3 adversarial: the first card to the top, and the last card to the bottom
@pytest.mark.parametrize("board", ["project", "team"])
async def test_reorder_edge_card_to_its_edge(
    app: FastAPI, world: World, identity_urls: tuple[str, str], board: str
) -> None:
    admin, (first, _middle, last) = await _own_column(app, world, 3)
    await _no_publish(world, identity_urls[0], admin, first, board, to="top")
    await _no_publish(world, identity_urls[0], admin, last, board, to="bottom")


# AC3 adversarial: a card dropped between the two neighbours that it already has
@pytest.mark.parametrize("board", ["project", "team"])
async def test_reorder_between_current_neighbours(
    app: FastAPI, world: World, identity_urls: tuple[str, str], board: str
) -> None:
    admin, (first, middle, last) = await _own_column(app, world, 3)
    await _no_publish(world, identity_urls[0], admin, middle, board, before_id=first, after_id=last)


# AC3 adversarial: an over-long key starts a rank repair (ARCHITECTURE.md 5.3). The repair keeps
# the visible order, so a reorder of the first card to the top still publishes nothing.
@pytest.mark.parametrize("board", ["project", "team"])
async def test_reorder_repair_without_change(
    app: FastAPI, world: World, identity_urls: tuple[str, str], board: str
) -> None:
    admin, (first, _second) = await _own_column(app, world, 2)
    rank = "project_board_rank" if board == "project" else "team_board_rank"
    await run(
        world.engine,
        f"UPDATE task SET {rank} = :rank WHERE id = :id",
        rank="a0" + "V" * 80,
        id=uuid.UUID(first),
    )
    await _no_publish(world, identity_urls[0], admin, first, board, to="top")
    longest = f"SELECT max(char_length({rank})) FROM task WHERE id = :id"
    assert int(await value(world.engine, longest, id=uuid.UUID(first))) <= 64


# AC3: a real reorder in the own column still writes exactly one column.changed {order}
@pytest.mark.parametrize("board", ["project", "team"])
async def test_reorder_real_change_publishes_once(
    app: FastAPI, world: World, identity_urls: tuple[str, str], board: str
) -> None:
    admin, (_first, _middle, last) = await _own_column(app, world, 3)
    start = await highest_pos(world.engine)
    async with listener(identity_urls[0], "outbox") as listening:
        assert (await reorder(admin, last, board=board, to="top")).status == 200
        assert await received(listening) == [("outbox", "")]
    events = await _events(world, start)
    assert [(kind, payload["change"], payload["boards"]) for kind, payload in events] == [
        ("column.changed", "order", [board])
    ]


# ---- Codex round 2, generalising check: the no-op forms not covered above ----


# AC3 adversarial: an edit body with the current team (200) and an empty body (422) publish
# nothing
@pytest.mark.parametrize(("body", "status"), [({"team_id": str(PLATFORM)}, 200), ({}, 422)])
async def test_edit_noop_bodies(
    app: FastAPI, world: World, body: dict[str, Any], status: int
) -> None:
    owner = await world.browser(app, "owner")
    created = await new_task(owner)
    start = await highest_pos(world.engine)
    assert (await patch_task(owner, created["id"], body, if_match=1)).status == status
    assert await _events(world, start) == []


# ---- Codex round 3, finding 1: archived cards do not count in the comparison (AC3) ----


async def _archive(world: World, task_id: str) -> None:
    await run(world.engine, "UPDATE task SET archived = true WHERE id = :id", id=uuid.UUID(task_id))


# AC3 adversarial: an archived card before the first visible card. The first visible card to the
# top goes above the archived card, but no board shows a change.
@pytest.mark.parametrize("board", ["project", "team"])
async def test_reorder_past_archived_to_top(
    app: FastAPI, world: World, identity_urls: tuple[str, str], board: str
) -> None:
    admin, (hidden, first, _last) = await _own_column(app, world, 3)
    await _archive(world, hidden)
    await _no_publish(world, identity_urls[0], admin, first, board, to="top")


# AC3 adversarial: an archived card after the last visible card, and the last visible card to
# the bottom
@pytest.mark.parametrize("board", ["project", "team"])
async def test_reorder_past_archived_to_bottom(
    app: FastAPI, world: World, identity_urls: tuple[str, str], board: str
) -> None:
    admin, (_first, last, hidden) = await _own_column(app, world, 3)
    await _archive(world, hidden)
    await _no_publish(world, identity_urls[0], admin, last, board, to="bottom")


# AC3 adversarial: a drop between the current visible neighbours, with an archived card between
# them. The new key can land on the other side of the archived card.
@pytest.mark.parametrize("board", ["project", "team"])
async def test_reorder_between_visible_neighbours_past_archived(
    app: FastAPI, world: World, identity_urls: tuple[str, str], board: str
) -> None:
    admin, (first, hidden, middle, last) = await _own_column(app, world, 4)
    await _archive(world, hidden)
    # Keys a0, a4, a5, a6: the new key of `middle` between a0 and a6 is a1, before the archived
    # card, so the whole-column order changes while the visible order stays.
    rank = "project_board_rank" if board == "project" else "team_board_rank"
    for task_id, key in zip((first, hidden, middle, last), ("a0", "a4", "a5", "a6"), strict=True):
        await run(
            world.engine,
            f"UPDATE task SET {rank} = :key WHERE id = :id",
            key=key,
            id=uuid.UUID(task_id),
        )
    await _no_publish(world, identity_urls[0], admin, middle, board, before_id=first, after_id=last)


# AC3: a real visible reorder in a column with archived cards writes exactly one event
@pytest.mark.parametrize("board", ["project", "team"])
async def test_reorder_with_archived_real_change(
    app: FastAPI, world: World, identity_urls: tuple[str, str], board: str
) -> None:
    admin, (first, hidden, last) = await _own_column(app, world, 3)
    await _archive(world, hidden)
    start = await highest_pos(world.engine)
    async with listener(identity_urls[0], "outbox") as listening:
        assert (await reorder(admin, last, board=board, to="top")).status == 200
        assert await received(listening) == [("outbox", "")]
    events = await _events(world, start)
    assert [(kind, payload["change"], payload["boards"]) for kind, payload in events] == [
        ("column.changed", "order", [board])
    ]
    assert first != last
