"""`GET /api/v1/tasks/{task_id}` and the OpenAPI entries -- packet 019 AC2 and AC15.

KX-07 (C): the task detail with a stable address. CON-01 (C): the detail revision as the `ETag`.
AC-02 (C): a Portfolio viewer gets the same 404 as for a missing task.
"""

from __future__ import annotations

from fastapi import FastAPI

from access_support import World
from detail_support import DETAIL_KEYS, INTRANET, RESEARCH, new_task, read_task
from identity_support import Browser
from task_support import NOT_FOUND

MISSING = "019ae4c0-0000-7000-8000-00000000ffff"


# AC2: the detail has exactly the listed keys and the ETag of the detail revision
async def test_detail(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    created = await new_task(owner, title="Read me")
    result = await read_task(await world.browser(app, "contributor"), created["id"])
    assert result.status == 200
    body = result.json()
    assert set(body) == DETAIL_KEYS
    assert result.header("etag") == '"1"'
    assert result.header("cache-control") == "no-store"
    assert (body["title"], body["status"], body["archived"]) == ("Read me", "todo", False)
    assert body["project"]["id"] == str(INTRANET)
    assert body["team"]["name"] == "Platform"
    assert body["assignees"] == []
    assert body["display_id"] == created["display_id"]


# AC2: an operational task has no project
async def test_operational_detail(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    created = await new_task(owner, project=None)
    assert (await read_task(owner, created["id"])).json()["project"] is None


# AC2 adversarial (AC-02, POL-01): a viewer, a Contributor without access to the restricted
# project, a Contributor outside the team of an operational task and a missing task get the same
# 404 status, body and content type
async def test_same_404(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    research = await new_task(owner, project=RESEARCH)
    operational = await new_task(owner, project=None)
    stranger = await world.browser(app, "stranger")
    answers = [
        await read_task(await world.browser(app, "viewer"), research["id"]),
        await read_task(stranger, research["id"]),
        await read_task(stranger, operational["id"]),
        await read_task(owner, MISSING),
    ]
    shapes = {(r.status, r.body, r.header("content-type"), r.header("etag")) for r in answers}
    assert len(shapes) == 1
    assert answers[0].json() == NOT_FOUND


# AC2: no session gives 401
async def test_anonymous(app: FastAPI, world: World) -> None:
    result = await read_task(Browser(app), MISSING)
    assert result.status == 401


# AC15 (DEC-19): every new route is in OpenAPI under /api/v1, with its answers
async def test_openapi(app: FastAPI, world: World) -> None:
    paths = app.openapi()["paths"]
    task = paths["/api/v1/tasks/{task_id}"]
    assert set(task) >= {"get", "patch"}
    assert {"200", "401", "404"} <= set(task["get"]["responses"])
    assert {"200", "401", "403", "404", "409", "422", "428", "503"} <= set(
        task["patch"]["responses"]
    )
    assert set(paths["/api/v1/tasks/{task_id}/assignees"]) == {"post"}
    assert {"200", "201", "422"} <= set(
        paths["/api/v1/tasks/{task_id}/assignees"]["post"]["responses"]
    )
    assert set(paths["/api/v1/tasks/{task_id}/assignees/{user_id}"]) == {"delete"}
    assert set(paths["/api/v1/tasks/{task_id}/assignee-candidates"]) == {"get"}
    assert set(paths["/api/v1/tasks/{task_id}/activity"]) == {"get"}
