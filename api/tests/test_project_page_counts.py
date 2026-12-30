"""Packet 152 AC3: the project read counts under Unarchived only (D-06, DEC-62.7, PR-03).

The project page reads `GET /api/v1/projects/{project_id}`. An archived project shows zero in
each column there. The project list keeps the counts of its archive scope (I4-13 owns the scope
rule of the list).
"""

from __future__ import annotations

from typing import Any

from fastapi import FastAPI

from access_support import World, get, run
from pm.operator.access_fixture import project_id, team_id
from task_support import insert_task

PLATFORM = team_id("Platform")
INTRANET, OLD_PILOT = project_id("Intranet refresh"), project_id("Old pilot")
ZERO = {"todo": 0, "in_progress": 0, "blocked": 0, "done": 0}


def _counts_of(page: dict[str, Any], name: str) -> dict[str, int]:
    counts: dict[str, int] = next(
        item["task_counts"] for item in page["items"] if item["name"] == name
    )
    return counts


# AC3 (DEC-62.7, AT-02 read): the read of an archived project gives zero in each column, for the
# manager view and the viewer view. The archive flag stays in the answer.
async def test_archived_project_read_counts_zero(app: FastAPI, world: World) -> None:
    admin = world.users["admin"]
    await insert_task(world.engine, PLATFORM, OLD_PILOT, created_by=admin)
    await insert_task(world.engine, PLATFORM, OLD_PILOT, state="done", created_by=admin)
    for name in ("admin", "viewer"):
        browser = await world.browser(app, name)
        detail = (await get(browser, f"/api/v1/projects/{OLD_PILOT}")).json()
        assert detail["archived"] is True
        assert detail["task_counts"] == ZERO


# AC3 adversarial: the list in the "include_archived" scope still counts the tasks of the same
# archived project. Only the project read applies the page default.
async def test_archived_project_list_counts_unchanged(app: FastAPI, world: World) -> None:
    admin = world.users["admin"]
    await insert_task(world.engine, PLATFORM, OLD_PILOT, state="blocked", created_by=admin)
    browser = await world.browser(app, "admin")
    page = (await get(browser, "/api/v1/projects", "archive_scope=include_archived")).json()
    assert _counts_of(page, "Old pilot") == {**ZERO, "blocked": 1}


# AC3 adversarial (PR-03, AT-03): an unarchived project keeps its counts on the read, and a task
# with its own archive flag stays out.
async def test_unarchived_project_read_counts(app: FastAPI, world: World) -> None:
    admin = world.users["admin"]
    await insert_task(world.engine, PLATFORM, INTRANET, state="in_progress", created_by=admin)
    archived = await insert_task(world.engine, PLATFORM, INTRANET, created_by=admin)
    await run(world.engine, "UPDATE task SET archived = true WHERE id = :id", id=archived)
    browser = await world.browser(app, "owner")
    detail = (await get(browser, f"/api/v1/projects/{INTRANET}")).json()
    assert detail["archived"] is False
    assert detail["task_counts"] == {**ZERO, "in_progress": 1}
