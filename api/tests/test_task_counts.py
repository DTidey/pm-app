"""PR-03 task counts in the project list and detail -- packet 012 AC13.

PR-03 (C), D-03.C, D-03.P, POL-03 (C). AT-03 (C): the list shows the manual status and the four
counts, and finishing every task does not change the status. AT-41 (C, part).
"""

from __future__ import annotations

from typing import Any

from fastapi import FastAPI

from access_support import World, get, run
from pm.operator.access_fixture import project_id, team_id
from task_support import create_task, insert_task, move

PLATFORM, DATA = team_id("Platform"), team_id("Data")
INTRANET, FINANCE = project_id("Intranet refresh"), project_id("Finance review")
ZERO = {"todo": 0, "in_progress": 0, "blocked": 0, "done": 0}


def _by_name(page: dict[str, Any]) -> dict[str, dict[str, int]]:
    return {item["name"]: item["task_counts"] for item in page["items"]}


# AC13 (PR-03, AT-03): a project with tasks in every column. Moving every task to Done changes
# the counts but not the manual status.
async def test_counts_in_every_column(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    cards = [(await create_task(owner, PLATFORM, INTRANET, f"T{i}")).json() for i in range(4)]
    for card, state in zip(cards[1:], ["in_progress", "blocked", "done"], strict=True):
        assert (await move(owner, card, state)).status == 200
    listed = _by_name((await get(owner, "/api/v1/projects")).json())
    assert listed["Intranet refresh"] == {"todo": 1, "in_progress": 1, "blocked": 1, "done": 1}
    assert listed["Research pipeline"] == ZERO
    detail = (await get(owner, f"/api/v1/projects/{INTRANET}")).json()
    assert detail["task_counts"] == listed["Intranet refresh"]
    for card in cards[:3]:
        current = (await get(owner, f"/api/v1/projects/{INTRANET}/board")).json()
        fresh = next(c for col in current["columns"] for c in col["items"] if c["id"] == card["id"])
        assert (await move(owner, fresh, "done")).status == 200
    after = (await get(owner, f"/api/v1/projects/{INTRANET}")).json()
    assert after["task_counts"] == {**ZERO, "done": 4}
    assert after["lifecycle_status"] == "active"


# AC13 (D-03.C, AC-02, AT-41): a viewer reads the counts of visible projects without task records
# or links. A restricted project without a grant stays absent from the list and the counts.
async def test_viewer_reads_counts(app: FastAPI, world: World) -> None:
    admin = world.users["admin"]
    await insert_task(world.engine, DATA, FINANCE, state="blocked", created_by=admin)
    await insert_task(world.engine, DATA, project_id("Private budget"), created_by=admin)
    viewer = await world.browser(app, "viewer")
    page = (await get(viewer, "/api/v1/projects")).json()
    counts = _by_name(page)
    assert counts["Finance review"] == {**ZERO, "blocked": 1}
    assert "Private budget" not in counts
    assert page["total"] == 3
    detail = (await get(viewer, f"/api/v1/projects/{FINANCE}")).json()
    assert detail["task_counts"] == {**ZERO, "blocked": 1}
    for body in (page, detail):
        assert b"T-" not in str(body).encode()


# AC13 (D-03.P, POL-03): operational tasks and tasks with their own archive flag are not
# counted. Each task counts once. The list total and the cursor stay the same.
async def test_counts_exclude_operational_and_archived(app: FastAPI, world: World) -> None:
    admin = world.users["admin"]
    await insert_task(world.engine, PLATFORM, None, created_by=admin)
    archived = await insert_task(world.engine, PLATFORM, INTRANET, created_by=admin)
    await run(world.engine, "UPDATE task SET archived = true WHERE id = :id", id=archived)
    await insert_task(world.engine, PLATFORM, INTRANET, state="done", created_by=admin)
    browser = await world.browser(app, "admin")
    first = (await get(browser, "/api/v1/projects", "limit=1")).json()
    assert first["total"] == 5
    assert _by_name(first) == {"Intranet refresh": {**ZERO, "done": 1}}
    second = (await get(browser, "/api/v1/projects", f"cursor={first['next_cursor']}")).json()
    assert second["total"] == 5
    assert all(counts == ZERO for counts in _by_name(second).values())
