"""`POST /api/v1/tasks/{task_id}/move` with a drop position -- packet 044 AC1 to AC7.

KX-04 (C, DEC-23, DEC-27): a drag to another column places the card at the drop position on the
board where the drag happened, and at the bottom of the destination column on the other board.
KX-04 and KX-11 (C): a sorted drop sends no position, so the card goes to the bottom on both
boards. KX-08, CON-01 and ACT-01 (C): one narrow write with one activity event. KX-10 (C): the
neighbour model and its answers. AT-95 bullet 3 and AT-139 bullet 2 (project-board drag parts).
"""

from __future__ import annotations

import uuid
from typing import Any

import pytest
from fastapi import FastAPI

from access_support import World, run, value
from identity_support import Browser
from outbox_support import highest_pos, outbox_after
from pm.operator.access_fixture import project_id, team_id
from task_support import (
    CARD_KEYS,
    FORBIDDEN,
    INVALID_REFERENCE,
    NOT_FOUND,
    REORDER_CONFLICT_KEYS,
    board,
    board_order,
    create_project,
    create_task,
    move,
    post,
    reorder,
    task_row,
    titles,
)
from test_outbox_events import _column, _task

PLATFORM, DATA = team_id("Platform"), team_id("Data")
PRIVATE = project_id("Private budget")


async def _cards(browser: Browser, project: str, *names: str, team: uuid.UUID = PLATFORM) -> Any:
    created = {}
    for name in names:
        result = await create_task(browser, team, project, name)
        assert result.status == 201, result.body
        created[name] = result.json()
    return created


async def _setup(
    app: FastAPI, world: World, *, team: uuid.UUID = PLATFORM
) -> tuple[str, dict[str, Any]]:
    """A new organisation project of the owner. A is in To Do. X, Y and Z are in In Progress, in
    this order on both boards (Move to puts each at the bottom)."""
    owner = await world.browser(app, "owner")
    project = (await create_project(owner, "Drop"))["id"]
    cards = await _cards(owner, project, "A", "X", "Y", "Z", team=team)
    for name in ("X", "Y", "Z"):
        moved = await move(await world.browser(app, "admin"), cards[name], "in_progress")
        assert moved.status == 200, moved.body
        cards[name] = moved.json()
    return project, cards


def _ids(**neighbours: dict[str, Any]) -> dict[str, str]:
    return {key: card["id"] for key, card in neighbours.items()}


async def _drop(browser: Browser, card: dict[str, Any], status: str, **drop: Any) -> Any:
    """The move of a drag: the destination, the revisions and the drop position."""
    return await move(browser, card, status, drop={"board": "project", **drop})


async def _orders(world: World, project: str, state: str = "in_progress") -> tuple[list[str], ...]:
    """The whole column on the project board and on the Platform team board, by title. The team
    board holds only this test's Platform tasks in In Progress."""
    on_project = await board_order(world.engine, "project", project, state)
    on_team = await board_order(world.engine, "team", PLATFORM, state)
    return on_project, on_team


# AC1 (KX-04, DEC-27, AT-95 bullet 3): a drop between two cards of another column lands between
# them on the project board, and at the bottom of that column on the team board
async def test_drop_between_neighbours(app: FastAPI, world: World) -> None:
    project, cards = await _setup(app, world)
    contributor = await world.browser(app, "contributor")
    result = await _drop(contributor, cards["A"], "in_progress", **_ids(before_id=cards["X"],
                         after_id=cards["Y"]))  # fmt: skip
    assert result.status == 200, result.body
    assert set(result.json()) == CARD_KEYS
    assert (result.json()["status"], result.json()["workflow_revision"]) == ("in_progress", 2)
    assert await _orders(world, project) == (["X", "A", "Y", "Z"], ["X", "Y", "Z", "A"])
    assert await board_order(world.engine, "project", project, "todo") == []


# AC1: one neighbour or a column edge, as in a reorder (KX-10)
@pytest.mark.parametrize(
    ("drop", "expected"),
    [
        ({"before_id": "Y"}, ["X", "Y", "A", "Z"]),
        ({"after_id": "X"}, ["A", "X", "Y", "Z"]),
        ({"before_id": "Z"}, ["X", "Y", "Z", "A"]),
        ({"to": "top"}, ["A", "X", "Y", "Z"]),
        ({"to": "bottom"}, ["X", "Y", "Z", "A"]),
    ],
)
async def test_drop_forms(
    app: FastAPI, world: World, drop: dict[str, str], expected: list[str]
) -> None:
    project, cards = await _setup(app, world)
    body = {key: cards[name]["id"] if key != "to" else name for key, name in drop.items()}
    owner = await world.browser(app, "owner")
    assert (await _drop(owner, cards["A"], "in_progress", **body)).status == 200
    assert await _orders(world, project) == (expected, ["X", "Y", "Z", "A"])


# AC1 (KX-04, AT-95): the order stays after a reload, for another user in a new session
async def test_drop_survives_reload(app: FastAPI, world: World) -> None:
    project, cards = await _setup(app, world)
    owner = await world.browser(app, "owner")
    assert (
        await _drop(owner, cards["A"], "in_progress", **_ids(after_id=cards["X"]))
    ).status == 200
    shown = (await board(await world.browser(app, "admin"), project)).json()
    assert titles(shown, "in_progress") == ["A", "X", "Y", "Z"]
    assert titles(shown, "todo") == []


# AC2 (KX-04, DEC-27): a drop on the team board places the card there, and at the bottom of the
# destination column on the project board. Each board keeps its own order.
async def test_team_board_drop(app: FastAPI, world: World) -> None:
    project, cards = await _setup(app, world)
    owner = await world.browser(app, "owner")
    result = await move(owner, cards["A"], "in_progress",
                        drop={"board": "team", "after_id": cards["X"]["id"]})  # fmt: skip
    assert result.status == 200, result.body
    assert await _orders(world, project) == (["X", "Y", "Z", "A"], ["A", "X", "Y", "Z"])


# AC3 (KX-04, KX-11, AT-139 bullets 2 and 3): while a sort is active the client sends no drop
# position. The card goes to the bottom of the destination column in the manual order on both
# boards. The sorted board shows the sort, and clearing the sort shows the card at the bottom.
async def test_sorted_drop_goes_to_bottom(app: FastAPI, world: World) -> None:
    project, cards = await _setup(app, world)
    owner = await world.browser(app, "owner")
    assert (await reorder(owner, cards["Z"]["id"], column="in_progress", to="top")).status == 200
    sorted_before = (await board(owner, project, "sort=title&dir=desc")).json()
    assert titles(sorted_before, "in_progress") == ["Z", "Y", "X"]
    assert (await move(owner, cards["A"], "in_progress")).status == 200
    assert await _orders(world, project) == (["Z", "X", "Y", "A"], ["X", "Y", "Z", "A"])
    sorted_after = (await board(owner, project, "sort=title&dir=desc")).json()
    assert titles(sorted_after, "in_progress") == ["Z", "Y", "X", "A"]
    manual = (await board(owner, project)).json()
    assert titles(manual, "in_progress") == ["Z", "X", "Y", "A"]


# AC4 (KX-08, CON-01, ACT-01): one narrow write. Only the workflow fields and the two ranks
# change. The detail and scope revisions stay. One `task.workflow_changed` activity event.
async def test_drop_is_one_narrow_write(app: FastAPI, world: World) -> None:
    _project, cards = await _setup(app, world)
    before = await task_row(world.engine, cards["A"]["id"])
    contributor = await world.browser(app, "contributor")
    result = await _drop(contributor, cards["A"], "in_progress", **_ids(after_id=cards["Y"]))
    assert result.status == 200
    after = await task_row(world.engine, cards["A"]["id"])
    changed = {key for key in before if before[key] != after[key]}
    assert changed == {
        "workflow_state",
        "workflow_revision",
        "change_revision",  # packet 030 (DEC-45.9): a move raises it
        "state_entered_at",
        "updated_at",
        "updated_by",
        "project_board_rank",
        "team_board_rank",
    }
    assert (after["detail_revision"], after["scope_revision"]) == (1, 1)
    events = await value(world.engine, "SELECT json_agg(row_to_json(a) ORDER BY a.occurred_at)"
                         " FROM activity a WHERE task_id = :t AND action <> 'task.created'",
                         t=uuid.UUID(cards["A"]["id"]))  # fmt: skip
    (event,) = events
    assert event["action"] == "task.workflow_changed"
    assert event["details"] == {"from_state": "todo", "to_state": "in_progress"}
    assert event["actor_id"] == str(world.users["contributor"])


# AC5 (spec 025 section c): the events of a move, in its order: the old column, the new column,
# then the task. A refused drop (409) writes no event.
async def test_drop_events(app: FastAPI, world: World) -> None:
    _project, cards = await _setup(app, world)
    owner = await world.browser(app, "owner")
    start = await highest_pos(world.engine)
    assert (
        await _drop(owner, cards["A"], "in_progress", **_ids(after_id=cards["X"]))
    ).status == 200
    found = [(row["event_type"], row["payload"]) for row in await outbox_after(world.engine, start)]
    created = cards["A"]  # the create answer names the project
    assert found == [
        ("column.changed", _column(created, "todo", "workflow")),
        ("column.changed", _column(created, "in_progress", "workflow")),
        ("task.changed", _task(created, "workflow", ["status"])),
    ]
    refused = await _drop(owner, cards["X"], "done", before_id=str(uuid.uuid7()))
    assert refused.status == 409
    assert len(await outbox_after(world.engine, start)) == 3


# AC6 (KX-10): one named neighbour left the destination column. The card goes next to the other.
@pytest.mark.parametrize("kept", ["before", "after"])
async def test_one_neighbour_left(app: FastAPI, world: World, kept: str) -> None:
    project, cards = await _setup(app, world)
    owner = await world.browser(app, "owner")
    assert (await move(owner, cards["Y"], "done")).status == 200
    body = _ids(before_id=cards["X"], after_id=cards["Y"])
    if kept == "after":
        body = _ids(before_id=cards["Y"], after_id=cards["Z"])
    assert (await _drop(owner, cards["A"], "in_progress", **body)).status == 200
    assert (await _orders(world, project))[0] == ["X", "A", "Z"]


# AC6 (KX-10): every named neighbour left the destination column. 409 `reorder_conflict` with
# the current card. Nothing changes: no move, no activity, no rank.
async def test_every_neighbour_left(app: FastAPI, world: World) -> None:
    project, cards = await _setup(app, world)
    owner = await world.browser(app, "owner")
    for name in ("X", "Y"):
        assert (await move(owner, cards[name], "blocked")).status == 200
    before = await task_row(world.engine, cards["A"]["id"])
    activity = await value(world.engine, "SELECT count(*) FROM activity")
    result = await _drop(owner, cards["A"], "in_progress", **_ids(before_id=cards["X"],
                         after_id=cards["Y"]))  # fmt: skip
    assert result.status == 409
    assert set(result.json()) == REORDER_CONFLICT_KEYS
    assert result.json()["type"] == "reorder_conflict"
    assert (result.json()["current"]["id"], result.json()["current"]["status"]) == (
        cards["A"]["id"],
        "todo",
    )
    assert await task_row(world.engine, cards["A"]["id"]) == before
    assert await value(world.engine, "SELECT count(*) FROM activity") == activity
    assert await _orders(world, project) == (["Z"], ["Z"])


# AC6 adversarial (AC-08 note 12, P): a neighbour that the actor cannot read counts as left, with
# the same answer as a neighbour that does not exist. Hidden cards stay hidden.
async def test_unreadable_neighbour_counts_as_left(app: FastAPI, world: World) -> None:
    project, cards = await _setup(app, world)
    owner = await world.browser(app, "owner")
    hidden = (await _cards(owner, str(PRIVATE), "Hidden"))["Hidden"]
    assert (await move(owner, hidden, "in_progress")).status == 200
    contributor = await world.browser(app, "contributor")
    alone = await move(contributor, cards["A"], "in_progress",
                       drop={"board": "team", "before_id": hidden["id"]})  # fmt: skip
    missing = await move(contributor, cards["A"], "in_progress",
                         drop={"board": "team", "before_id": str(uuid.uuid7())})  # fmt: skip
    assert alone.status == missing.status == 409
    assert alone.body == missing.body
    assert hidden["id"] not in alone.body.decode()
    placed = await move(contributor, cards["A"], "in_progress",
                        drop={"board": "team", "before_id": hidden["id"],
                              "after_id": cards["X"]["id"]})  # fmt: skip
    assert placed.status == 200
    team = (await _orders(world, project))[1]
    assert team.index("A") == team.index("X") - 1


# AC6 adversarial: a neighbour in the source column, or an archived neighbour, is not in the
# destination column, so it counts as left
async def test_neighbour_outside_destination_counts_as_left(app: FastAPI, world: World) -> None:
    project, cards = await _setup(app, world)
    owner = await world.browser(app, "owner")
    other = (await _cards(owner, project, "B"))["B"]  # in To Do, the source column
    await run(world.engine, "UPDATE task SET archived = true WHERE id = :id",
              id=uuid.UUID(cards["Z"]["id"]))  # fmt: skip
    for neighbour in (other, cards["Z"]):
        result = await _drop(owner, cards["A"], "in_progress", before_id=neighbour["id"])
        assert result.status == 409, neighbour["title"]
    assert (await _drop(owner, cards["A"], "in_progress", before_id=other["id"],
                        after_id=cards["X"]["id"])).status == 200  # fmt: skip
    assert (await _orders(world, project))[0][:2] == ["A", "X"]


# AC6 (CON-01, KX-08): a stale revision gives the move's 409 first, also with a drop position.
# Round 5 (Codex finding 3): the request fails two checks at once. The revision is stale, and the
# only named neighbour does not exist (every neighbour left: `reorder_conflict`). The answer is
# the revision conflict, which AC6 gives first.
async def test_stale_revision_with_drop(app: FastAPI, world: World) -> None:
    _project, cards = await _setup(app, world)
    owner = await world.browser(app, "owner")
    assert (await move(owner, cards["A"], "blocked")).status == 200
    result = await _drop(owner, cards["A"], "in_progress", after_id=str(uuid.uuid7()))
    assert (result.status, result.json()["type"]) == (409, "revision_conflict")
    assert (await task_row(world.engine, cards["A"]["id"]))["workflow_state"] == "blocked"


# AC7 (AC-02, AC-17, POL-01): a Portfolio viewer and a reader without access get the 404 of a
# missing task, with a drop position too
async def test_denied_drop_is_not_found(app: FastAPI, world: World) -> None:
    _project, cards = await _setup(app, world)
    owner = await world.browser(app, "owner")
    hidden = (await _cards(owner, str(PRIVATE), "Hidden"))["Hidden"]
    contributor = await world.browser(app, "contributor")
    drop = _ids(after_id=cards["X"])
    for browser, card in ((await world.browser(app, "viewer"), cards["A"]), (contributor, hidden)):
        result = await _drop(browser, card, "in_progress", **drop)
        assert (result.status, result.json()) == (404, NOT_FOUND)
    assert (await task_row(world.engine, cards["A"]["id"]))["workflow_state"] == "todo"


# AC7 (LIF-03, AC-19): no drop for an archived task or in a closed project. 403, nothing changes.
@pytest.mark.parametrize(
    "change",
    [
        "UPDATE task SET archived = true WHERE id = :task",
        "UPDATE project SET lifecycle_status = 'completed' WHERE id = :project",
    ],
    ids=["archived-task", "completed"],
)
async def test_drop_refused_by_lifecycle(app: FastAPI, world: World, change: str) -> None:
    project, cards = await _setup(app, world)
    await run(world.engine, change, task=uuid.UUID(cards["A"]["id"]), project=uuid.UUID(project))
    before = await task_row(world.engine, cards["A"]["id"])
    result = await _drop(await world.browser(app, "owner"), cards["A"], "in_progress",
                         **_ids(after_id=cards["X"]))  # fmt: skip
    assert (result.status, result.json()) == (403, FORBIDDEN)
    assert await task_row(world.engine, cards["A"]["id"]) == before


# AC7 (AC-08 note 10, AC-18): a team board drop needs the team board, as a team board reorder. A
# Contributor who is not a member of the team gets 403 there and can still drop on the project
# board.
async def test_team_board_drop_needs_membership(app: FastAPI, world: World) -> None:
    _project, cards = await _setup(app, world, team=DATA)
    contributor = await world.browser(app, "contributor")  # a Platform member, not a Data member
    denied = await move(contributor, cards["A"], "in_progress",
                        drop={"board": "team", "after_id": cards["X"]["id"]})  # fmt: skip
    assert (denied.status, denied.json()) == (403, FORBIDDEN)
    assert (await task_row(world.engine, cards["A"]["id"]))["workflow_state"] == "todo"
    allowed = await _drop(contributor, cards["A"], "in_progress", **_ids(after_id=cards["X"]))
    assert allowed.status == 200


# AC7 (KX-10): an operational task is on no project board. A project board drop gives 409
# `reorder_conflict`, as the reorder does. A team board drop works.
async def test_operational_task_on_project_board(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    operational = (await create_task(owner, PLATFORM, None, "Ops")).json()
    result = await _drop(owner, operational, "blocked", to="top")
    assert (result.status, result.json()["type"]) == (409, "reorder_conflict")
    assert (await task_row(world.engine, operational["id"]))["workflow_state"] == "todo"
    team = await move(owner, operational, "blocked", drop={"board": "team", "to": "top"})
    assert team.status == 200


# AC7 adversarial: a drop position on a move to the current column is a reorder, so it gets 422.
# The card as its own neighbour gets 422. Nothing changes.
async def test_drop_in_current_column_and_self(app: FastAPI, world: World) -> None:
    _project, cards = await _setup(app, world)
    owner = await world.browser(app, "owner")
    before = await task_row(world.engine, cards["X"]["id"])
    same = await _drop(owner, cards["X"], "in_progress", **_ids(after_id=cards["Z"]))
    assert (same.status, same.json()) == (422, INVALID_REFERENCE)
    itself = await _drop(owner, cards["X"], "done", **_ids(before_id=cards["X"]))
    assert (itself.status, itself.json()) == (422, INVALID_REFERENCE)
    assert itself.header("content-type") == "application/problem+json"  # round 3, finding 8
    assert await task_row(world.engine, cards["X"]["id"]) == before


# AC7 adversarial: drop bodies that are not valid give 422, and nothing changes
@pytest.mark.parametrize(
    "drop",
    [
        {"board": "project"},  # no neighbour and no edge
        {"board": "project", "to": "top", "before_id": str(uuid.uuid7())},
        {"board": "project", "to": "middle"},
        {"board": "portfolio", "to": "top"},
        {"to": "top"},
        {"board": "project", "to": "top", "rank": "a0"},
        {"board": "project", "before_id": "not-a-uuid"},
        "top",
    ],
)
async def test_adversarial_drop_bodies(app: FastAPI, world: World, drop: Any) -> None:
    _project, cards = await _setup(app, world)
    before = await task_row(world.engine, cards["A"]["id"])
    body = {"status": "in_progress", "expected_workflow_revision": 1,
            "expected_scope_revision": 1, "drop": drop}  # fmt: skip
    result = await post(await world.browser(app, "owner"), f"/api/v1/tasks/{cards['A']['id']}/move",
                        body)  # fmt: skip
    assert result.status == 422, drop
    # Round 3 (finding 8): a malformed field answers the `detail` list as application/json
    assert result.header("content-type") == "application/json"
    assert set(result.json()) == {"detail"}
    assert await task_row(world.engine, cards["A"]["id"]) == before


# AC7 adversarial: two equal neighbours give 422, as in a reorder
async def test_adversarial_same_neighbours(app: FastAPI, world: World) -> None:
    _project, cards = await _setup(app, world)
    owner = await world.browser(app, "owner")
    result = await _drop(owner, cards["A"], "in_progress", **_ids(before_id=cards["X"],
                         after_id=cards["X"]))  # fmt: skip
    assert result.status == 422
