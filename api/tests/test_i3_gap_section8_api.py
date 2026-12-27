"""Increment 3 Gap cases of AT-140 and AT-142 -- packet 135 (catalogue section 8).

AT-140 (C, NT-01, DEC-42.3): a status change notifies the current eligible assignees, minus the
actor. A person removed before the change is not a current assignee.
AT-142 (C, DEC-41.1, DEC-53.1): the team retirement checklist. An outstanding task is not Done,
not archived, and operational or of an open project: Planned, Active or On Hold, not archived.

Fixture: the owner and the contributor are members of Platform. Data has the viewer and no task.
Finance review and Private budget are Planned and not archived. The admin reads every task.
"""

from __future__ import annotations

import uuid
from typing import Any

from fastapi import FastAPI

from access_support import World, run, value
from admin_support import send
from bulk_support import outstanding
from detail_support import (
    DATA,
    FINANCE,
    INTRANET,
    PLATFORM,
    PRIVATE,
    assign,
    new_task,
    notifications,
    unassign,
)
from task_support import insert_task, move, task_row

RETIRE = f"/api/v1/teams/{DATA}/retire"


def _card(row: dict[str, Any]) -> dict[str, Any]:
    """The move inputs of a task row."""
    return {
        "id": row["id"],
        "workflow_revision": row["workflow_revision"],
        "scope_revision": row["scope_revision"],
    }


# AT-140.2: a task with `admin` as assignee. `contributor` was an assignee and was removed before
# the change. The owner moves the task to In Progress. `contributor` gets no status notification.
# `admin` gets one, so the move notified the current assignees.
async def test_at140_2_removed_assignee_gets_no_status_notification(
    app: FastAPI, world: World
) -> None:
    owner = await world.browser(app, "owner")
    card = await new_task(owner, PLATFORM, INTRANET, "Removed before the change")
    for name in ("admin", "contributor"):
        assert (await assign(owner, card["id"], world.users[name])).status == 201
    assert (await unassign(owner, card["id"], world.users["contributor"])).status == 200
    await run(world.engine, "DELETE FROM notification WHERE task_id = :t", t=uuid.UUID(card["id"]))
    row = await task_row(world.engine, card["id"])
    moved = await move(owner, _card(row), "in_progress")
    assert moved.status == 200, moved.body
    recipients = [note["recipient_id"] for note in await notifications(world.engine, card["id"])]
    assert recipients == [str(world.users["admin"])]
    assert str(world.users["contributor"]) not in recipients


# AT-142.4: Data has a To Do task of each Planned project that is not archived: Finance review and
# Private budget. The outstanding tasks of Data list both. A Done task of Finance review is not
# listed.
async def test_at142_4_outstanding_lists_planned_project_tasks(app: FastAPI, world: World) -> None:
    admin = await world.browser(app, "admin")
    by = world.users["admin"]
    for project in (FINANCE, PRIVATE):
        sql = "SELECT lifecycle_status || ':' || archived FROM project WHERE id = :p"
        assert await value(world.engine, sql, p=project) == "planned:false"
    planned = {
        str(await insert_task(world.engine, DATA, project, created_by=by))
        for project in (FINANCE, PRIVATE)
    }
    await insert_task(world.engine, DATA, FINANCE, state="done", created_by=by)
    listed = await outstanding(admin, DATA)
    assert listed.status == 200, listed.body
    body = listed.json()
    assert {item["id"] for item in body["items"]} == planned
    assert body["total"] == 2
    names = {item["project"]["name"] for item in body["items"]}
    assert names == {"Finance review", "Private budget"}


async def _data_tasks(world: World) -> dict[str, uuid.UUID]:
    """The setup of AT-142.1: a To Do and an In Progress operational task, a Done task and an
    archived task of Data."""
    by = world.users["admin"]
    found = {}
    for name, state in (("todo", "todo"), ("doing", "in_progress"), ("done", "done")):
        found[name] = await insert_task(world.engine, DATA, None, state=state, created_by=by)
    found["archived"] = await insert_task(world.engine, DATA, None, created_by=by)
    await run(world.engine, "UPDATE task SET archived = true WHERE id = :id", id=found["archived"])
    return found


# AT-142.9: the setup of AT-142.1 after the refusal. The administrator moves each listed task to
# Done with the move route, then retires Data. The retirement succeeds. Each moved task is Done and
# keeps Data.
async def test_at142_9_retire_after_listed_tasks_done(app: FastAPI, world: World) -> None:
    admin = await world.browser(app, "admin")
    found = await _data_tasks(world)
    refused = await send(admin, "POST", RETIRE)
    assert (refused.status, refused.json()["type"]) == (409, "team_has_outstanding_work")
    listed = [item["id"] for item in (await outstanding(admin, DATA)).json()["items"]]
    assert sorted(listed) == sorted(str(found[name]) for name in ("todo", "doing"))
    for task_id in listed:
        moved = await move(admin, _card(await task_row(world.engine, task_id)), "done")
        assert moved.status == 200, moved.body
    assert (await outstanding(admin, DATA)).json()["total"] == 0
    result = await send(admin, "POST", RETIRE)
    assert (result.status, result.json()["retired"]) == (200, True)
    for task_id in listed:
        row = await task_row(world.engine, task_id)
        assert (row["workflow_state"], row["team_id"]) == ("done", str(DATA))


# AT-142.18: Platform has an open operational task. Data has no task. The administrator retires
# Data. The retirement succeeds. The Platform task does not change.
async def test_at142_18_retire_with_open_task_of_other_team_only(
    app: FastAPI, world: World
) -> None:
    admin = await world.browser(app, "admin")
    other = await insert_task(world.engine, PLATFORM, None, created_by=world.users["admin"])
    count = "SELECT count(*) FROM task WHERE team_id = :t"
    assert await value(world.engine, count, t=DATA) == 0
    before = await task_row(world.engine, other)
    assert (await outstanding(admin, DATA)).json()["total"] == 0
    result = await send(admin, "POST", RETIRE)
    assert (result.status, result.json()["retired"]) == (200, True)
    assert await value(world.engine, "SELECT retired FROM team WHERE id = :t", t=DATA) is True
    assert await task_row(world.engine, other) == before
