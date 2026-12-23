"""Team retirement skips the tasks of a Closed or archived project -- packet 089 AC1 to AC4.

Decided by the approver on 2026-12-22 (the 087 review). A task of a Completed, Cancelled or
archived project, not Done and not archived, does not block the retirement of its team. LIF-03
refuses its team move for every role, so it keeps the retired team as history. The outstanding
route and `retire_team()` use one rule. 01-work-management, section 5.1 (C) and DEC-41.1 (C) stay
for every other task. The bulk team change keeps LIF-03 (BK-02, AC-19).

Fixture: Board pack is On Hold, restricted and granted to Data. Old pilot is Completed and
archived. Data has no task.
"""

from __future__ import annotations

import uuid
from typing import Any

import pytest
from fastapi import FastAPI

from access_support import World, run, value
from admin_support import revision, send
from bulk_support import bulk, outstanding, rejected, team_body
from detail_support import BOARD_PACK, DATA, OLD_PILOT, PLATFORM, events
from outbox_support import highest_pos, types_after
from task_support import insert_task, task_row

RETIRE = f"/api/v1/teams/{DATA}/retire"
RETIRED_SQL = "SELECT retired FROM team WHERE id = :id"


async def _closed(world: World, status: str, archived: bool) -> uuid.UUID:
    """A To do task of Data in Board pack, after Board pack gets this status and archive flag."""
    found = await insert_task(world.engine, DATA, BOARD_PACK, created_by=world.users["admin"])
    await run(
        world.engine,
        "UPDATE project SET lifecycle_status = :status, archived = :archived WHERE id = :id",
        status=status,
        archived=archived,
        id=BOARD_PACK,
    )
    return found


async def _retire(browser: Any) -> Any:
    return await send(browser, "POST", RETIRE)


# AC1, AC2: a team whose only open task is in a Completed, Cancelled or archived project retires.
# The outstanding route does not list the task. The task keeps its team and its revisions. The
# retirement writes no activity row for it and no live event: the outbox gets only the one
# `access.changed` of the retirement
@pytest.mark.parametrize(
    ("status", "archived"),
    [("completed", False), ("cancelled", False), ("on_hold", True), ("completed", True)],
    ids=["completed", "cancelled", "archived-open-status", "archived-completed"],
)
async def test_closed_project_task_does_not_block(
    app: FastAPI, world: World, status: str, archived: bool
) -> None:
    admin = await world.browser(app, "admin")
    closed = await _closed(world, status, archived)
    before = await task_row(world.engine, closed)
    listed = await outstanding(admin, DATA)
    assert listed.status == 200, listed.body
    assert (listed.json()["items"], listed.json()["total"]) == ([], 0)
    pos, start = await highest_pos(world.engine), await revision(world.engine)
    result = await _retire(admin)
    assert (result.status, result.json()["retired"]) == (200, True)
    assert await task_row(world.engine, closed) == before
    assert before["team_id"] == str(DATA)
    assert await events(world.engine, closed) == []
    assert await types_after(world.engine, pos) == ["access.changed"]
    assert await revision(world.engine) == start + 1


# AC3, AC4: an operational task and a task of an Open project still block. The outstanding route
# lists them and not the Closed-project task. LIF-03 still gives `denied` for the bulk team
# change of the Closed-project task, also to an administrator. After the move of the listed
# tasks the team retires, and the Closed-project task keeps Data
async def test_open_tasks_still_block(app: FastAPI, world: World) -> None:
    admin = await world.browser(app, "admin")
    by = world.users["admin"]
    operational = await insert_task(world.engine, DATA, None, created_by=by)
    open_project = await insert_task(world.engine, DATA, BOARD_PACK, created_by=by)
    closed = await insert_task(world.engine, DATA, OLD_PILOT, created_by=by)
    body = (await outstanding(admin, DATA)).json()
    assert body["total"] == 2
    assert [item["id"] for item in body["items"]] == [str(operational), str(open_project)]
    refused = await _retire(admin)
    assert (refused.status, refused.json()["type"]) == (409, "team_has_outstanding_work")
    denied = await bulk(admin, team_body([closed], PLATFORM), [1])
    assert (denied.status, denied.json()) == (422, rejected((0, "denied")))
    moved = await bulk(admin, team_body([operational, open_project], PLATFORM))
    assert moved.status == 200, moved.body
    assert (await _retire(admin)).status == 200
    assert (await task_row(world.engine, closed))["team_id"] == str(DATA)


# AC4 (AC-16): a non-administrator gets the same refusals with or without a Closed-project task.
# The team stays active
@pytest.mark.parametrize("who", ["owner", "contributor", "viewer"])
async def test_non_administrator_refusals_unchanged(app: FastAPI, world: World, who: str) -> None:
    browser = await world.browser(app, who)

    async def answers() -> list[tuple[int, Any]]:
        results = [await _retire(browser), await outstanding(browser, DATA)]
        return [(result.status, result.json()) for result in results]

    first = await answers()
    assert all(status in (403, 404) for status, _ in first)
    await _closed(world, "completed", False)
    assert await answers() == first
    assert await value(world.engine, RETIRED_SQL, id=DATA) is False


# Adversarial: a Done task and an archived task of an Open project never counted. With a
# Closed-project task beside them the team retires, and no row changes
async def test_done_and_archived_with_closed(app: FastAPI, world: World) -> None:
    admin = await world.browser(app, "admin")
    by = world.users["admin"]
    done = await insert_task(world.engine, DATA, BOARD_PACK, state="done", created_by=by)
    archived = await insert_task(world.engine, DATA, BOARD_PACK, created_by=by)
    await run(world.engine, "UPDATE task SET archived = true WHERE id = :id", id=archived)
    closed = await insert_task(world.engine, DATA, OLD_PILOT, created_by=by)
    rows = [await task_row(world.engine, found) for found in (done, archived, closed)]
    assert (await outstanding(admin, DATA)).json()["total"] == 0
    assert (await _retire(admin)).status == 200
    assert [await task_row(world.engine, found) for found in (done, archived, closed)] == rows


# Adversarial: the rule reads the project state at the retirement. A project that reopens after
# the retirement makes its task outstanding again, as a task of the retired team. An
# administrator moves it with the bulk team change
async def test_reopened_project_after_retirement(app: FastAPI, world: World) -> None:
    admin = await world.browser(app, "admin")
    closed = await _closed(world, "completed", False)
    assert (await _retire(admin)).status == 200
    await run(
        world.engine, "UPDATE project SET lifecycle_status = 'active' WHERE id = :id", id=BOARD_PACK
    )
    body = (await outstanding(admin, DATA)).json()
    assert [item["id"] for item in body["items"]] == [str(closed)]
    moved = await bulk(admin, team_body([closed], PLATFORM))
    assert moved.status == 200, moved.body
    assert (await task_row(world.engine, closed))["team_id"] == str(PLATFORM)


# Adversarial: a Closed project of another team does not hide an open task of Data. The rule
# excludes by the project of each task, not by the team
async def test_other_team_closed_project(app: FastAPI, world: World) -> None:
    admin = await world.browser(app, "admin")
    by = world.users["admin"]
    await insert_task(world.engine, PLATFORM, OLD_PILOT, created_by=by)
    still = await insert_task(world.engine, DATA, None, created_by=by)
    body = (await outstanding(admin, DATA)).json()
    assert [item["id"] for item in body["items"]] == [str(still)]
    refused = await _retire(admin)
    assert (refused.status, refused.json()["type"]) == (409, "team_has_outstanding_work")
