"""Increment 2 Gap cases of task writes and viewer task requests -- packet 078 (DEC-50.7).

AT-07.6 (C, AC-02, AC-08): the direct writes of a Portfolio viewer change nothing, also an
unassign of a real assignee. AT-28.1, AT-28.3 and AT-28.7 (C, D-05, CON-01): a stale write gets
the conflict answer with the reload message, commits no field, and never overwrites the committed
edit. AT-37.4 (P, 01 section 12.1): each client text field of a write refuses a NUL character.
AT-38.7, AT-41.4 and AT-38.11 (C, AC-02, POL-01): a viewer gets 404 for a task read and for a team
change on a project that the viewer can read.
"""

from __future__ import annotations

import asyncio
import uuid
from typing import Any

import pytest
from fastapi import FastAPI

from access_support import World, get, value
from admin_support import send
from asgi_client import Result
from detail_support import (
    DATA,
    DETAIL_KEYS,
    FINANCE,
    INTRANET,
    PLATFORM,
    assign,
    assigned_names,
    events,
    new_task,
    patch_task,
    read_task,
    unassign,
)
from identity_support import Browser
from task_support import NOT_FOUND, post, task_row
from test_task_edit_concurrency import _overlap

MISSING = "019ae4c0-0000-7000-8000-00000000ffff"
RELOAD_CONFLICT_TITLE = "The record changed. Reload it and try again."
NUL_VALUES = ["Edited\x00", "\x00", "a\x00b"]


async def _snapshot(world: World) -> Any:
    """Every row that a task, project or team write can change."""
    return await value(
        world.engine,
        "SELECT json_build_object("
        "'tasks', (SELECT json_agg(t ORDER BY t.id) FROM task t),"
        "'projects', (SELECT json_agg(p ORDER BY p.id) FROM project p),"
        "'teams', (SELECT json_agg(t ORDER BY t.id) FROM team t),"
        "'assignments', (SELECT json_agg(a ORDER BY a.task_id, a.user_id) FROM task_assignment a),"
        "'activity', (SELECT count(*) FROM activity),"
        "'audit', (SELECT count(*) FROM admin_audit))",
    )


# AT-07.6: a Portfolio viewer who can read the project sends an edit, an assign and an unassign
# directly. The task has a real assignee, so a wrong unassign would have a visible effect. Each
# request gets the missing-task answer, and the task, its assignees and its activity stay.
async def test_at07_6_viewer_writes_change_nothing(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    created = await new_task(owner, project=INTRANET)
    task_id = created["id"]
    assert (await assign(owner, task_id, world.users["contributor"])).status == 201
    before_row = await task_row(world.engine, task_id)
    before_events = await events(world.engine, task_id)
    assert await assigned_names(world.engine, task_id) == ["Contributor"]
    viewer = await world.browser(app, "viewer")
    assert (await get(viewer, f"/api/v1/projects/{INTRANET}")).status == 200
    requests = [
        await patch_task(viewer, task_id, {"title": "Viewer edit"}, if_match=1),
        await assign(viewer, task_id, world.users["stranger"]),
        await unassign(viewer, task_id, world.users["contributor"]),
    ]
    for result in requests:
        assert (result.status, result.json()) == (404, NOT_FOUND)
    assert await task_row(world.engine, task_id) == before_row
    assert await assigned_names(world.engine, task_id) == ["Contributor"]
    assert await events(world.engine, task_id) == before_events


# AT-28.1: editors A and B read revision 1. A saves. B saves a detail edit with revision 1. B
# gets the conflict answer with the reload message, as a problem document.
async def test_at28_1_stale_write_gets_reload_message(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    created = await new_task(owner)
    other = await world.browser(app, "contributor")
    assert (await read_task(other, created["id"])).json()["detail_revision"] == 1
    assert (await patch_task(owner, created["id"], {"title": "A"}, if_match=1)).status == 200
    stale = await patch_task(other, created["id"], {"title": "B"}, if_match=1)
    assert stale.status == 409
    assert stale.header("content-type") == "application/problem+json"
    body = stale.json()
    assert (body["type"], body["title"], body["status"]) == (
        "revision_conflict",
        RELOAD_CONFLICT_TITLE,
        409,
    )
    assert "Reload" in body["title"]


# AT-28.3: the stale write of AT-28.1 changes two fields, the title and the description. A read
# of the task shows no field of the stale write. Only the edit of A is in the activity.
async def test_at28_3_stale_write_commits_no_field(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    created = await new_task(owner, title="Original")
    other = await world.browser(app, "contributor")
    first = await patch_task(owner, created["id"], {"title": "Title of A"}, if_match=1)
    assert first.status == 200
    stale_body = {"title": "Title of B", "description": "Description of B"}
    stale = await patch_task(other, created["id"], stale_body, if_match=1)
    assert stale.status == 409
    read = await read_task(other, created["id"])
    assert read.status == 200
    shown = read.json()
    assert (shown["title"], shown["description"], shown["detail_revision"]) == (
        "Title of A",
        None,
        2,
    )
    row = await task_row(world.engine, created["id"])
    assert (row["title"], row["description"], row["detail_revision"]) == ("Title of A", None, 2)
    assert row["updated_by"] == str(world.users["owner"])
    edits = [e for e in await events(world.engine, created["id"]) if e["action"] == "task.edited"]
    assert [(e["actor_id"], e["details"]) for e in edits] == [
        (str(world.users["owner"]), {"fields": ["title"]})
    ]


# AT-28.7: A and B save with revision 1 at the same time. Both read the task before either locks
# it. The stored title is the title of the committed edit, not the title of the other write.
async def test_at28_7_committed_edit_not_overwritten(
    app: FastAPI, world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    owner = await world.browser(app, "owner")
    created = await new_task(owner)
    arrivals = _overlap(monkeypatch, "edit")
    other = await world.browser(app, "contributor")
    mine, yours = await asyncio.gather(
        patch_task(owner, created["id"], {"title": "Mine", "description": "A"}, if_match=1),
        patch_task(other, created["id"], {"title": "Yours", "description": "B"}, if_match=1),
    )
    assert arrivals == ["passed", "passed"]
    assert sorted([mine.status, yours.status]) == [200, 409]
    winner, loser = (mine, yours) if mine.status == 200 else (yours, mine)
    won = winner.json()
    lost_title = "Yours" if winner is mine else "Mine"
    row = await task_row(world.engine, created["id"])
    assert (row["title"], row["description"], row["detail_revision"]) == (
        won["title"],
        won["description"],
        2,
    )
    assert row["title"] != lost_title
    assert loser.json()["current"]["title"] == won["title"]
    reread = (await read_task(await world.browser(app, "admin"), created["id"])).json()
    assert (reread["title"], reread["detail_revision"]) == (won["title"], 2)


def _team_create(_task: str, _team: uuid.UUID, field: str, bad: str) -> tuple[str, str, Any]:
    body = {"name": "Nul team", field: bad} if field == "description" else {field: bad}
    return "POST", "/api/v1/teams", body


def _team_update(_task: str, team: uuid.UUID, field: str, bad: str) -> tuple[str, str, Any]:
    return "PATCH", f"/api/v1/teams/{team}", {field: bad}


def _task_edit(task: str, _team: uuid.UUID, field: str, bad: str) -> tuple[str, str, Any]:
    return "PATCH", f"/api/v1/tasks/{task}", {field: bad}


def _task_create(_task: str, team: uuid.UUID, field: str, bad: str) -> tuple[str, str, Any]:
    body = {"title": "Draft", "team_id": str(team), "project_id": str(INTRANET), field: bad}
    return "POST", "/api/v1/tasks", body


def _project_create(_task: str, _team: uuid.UUID, field: str, bad: str) -> tuple[str, str, Any]:
    return "POST", "/api/v1/projects", {"name": "Launch", field: bad}


TEXT_FIELDS = [
    ("task-edit", _task_edit, "title"),
    ("task-edit", _task_edit, "description"),
    ("task-create", _task_create, "title"),
    ("task-create", _task_create, "description"),
    ("project-create", _project_create, "name"),
    ("project-create", _project_create, "description"),
    ("team-create", _team_create, "name"),
    ("team-create", _team_create, "description"),
    ("team-update", _team_update, "name"),
    ("team-update", _team_update, "description"),
]


async def _send_text(browser: Browser, method: str, path: str, body: Any) -> Result:
    if method == "POST":
        return await post(browser, path, body)
    if path.startswith("/api/v1/tasks/"):
        return await patch_task(browser, path.rsplit("/", 1)[1], body, if_match=1)
    return await send(browser, method, path, body)


# AT-37.4: each client text field of each write route, also the task edit, refuses a NUL
# character with 422. The answer never echoes the value, and no row, event or audit changes.
@pytest.mark.parametrize("bad", NUL_VALUES)
@pytest.mark.parametrize(
    ("route", "builder", "field"), TEXT_FIELDS, ids=[f"{r}-{f}" for r, _b, f in TEXT_FIELDS]
)
async def test_at37_4_each_text_field_refuses_nul(
    app: FastAPI, world: World, route: str, builder: Any, field: str, bad: str
) -> None:
    owner = await world.browser(app, "owner")
    created = await new_task(owner)
    actor = await world.browser(app, "admin" if route.startswith("team") else "owner")
    before = await _snapshot(world)
    method, path, body = builder(created["id"], DATA, field, bad)
    result = await _send_text(actor, method, path, body)
    assert result.status == 422, (route, field, result.body)
    assert b"\\u0000" not in result.body and b"\x00" not in result.body
    assert await _snapshot(world) == before


# AT-37.4 control: the same task edit and team update without the NUL succeed, so the 422 above
# comes from the NUL and not from the route or the role
async def test_at37_4_control_without_nul(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    created = await new_task(owner)
    edited = await patch_task(owner, created["id"], {"description": "Clean"}, if_match=1)
    assert edited.status == 200, edited.body
    admin = await world.browser(app, "admin")
    renamed = await send(admin, "PATCH", f"/api/v1/teams/{DATA}", {"description": "Clean"})
    assert renamed.status == 200, renamed.body


# AT-38.7 and AT-41.4: a Portfolio viewer sends GET /api/v1/tasks/{id} for a task of a project
# that the viewer can read: an organisation project, and a restricted project with a person
# grant. The answer is the missing-task answer, with the same status, body and headers as for a
# task that does not exist. Adversarial: a Contributor reads the same task.
@pytest.mark.parametrize("project", [INTRANET, FINANCE], ids=["organisation", "granted"])
async def test_at38_7_at41_4_viewer_task_read_is_not_found(
    app: FastAPI, world: World, project: uuid.UUID
) -> None:
    admin = await world.browser(app, "admin")
    created = await new_task(admin, team=DATA, project=project)
    viewer = await world.browser(app, "viewer")
    assert (await get(viewer, f"/api/v1/projects/{project}")).status == 200
    denied = await read_task(viewer, created["id"])
    missing = await read_task(viewer, MISSING)
    assert (denied.status, denied.json()) == (missing.status, missing.json()) == (404, NOT_FOUND)
    assert denied.headers == missing.headers
    assert created["display_id"].encode() not in denied.body
    allowed = await read_task(admin, created["id"])
    assert allowed.status == 200 and set(allowed.json()) == DETAIL_KEYS


# AT-38.11: a Portfolio viewer sends a team change for a task of an organisation project. The
# request gets 404 like a missing task, and the task keeps its team, revisions and activity.
async def test_at38_11_viewer_team_change_is_not_found(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    created = await new_task(owner, team=PLATFORM, project=INTRANET)
    before = await task_row(world.engine, created["id"])
    before_events = await events(world.engine, created["id"])
    viewer = await world.browser(app, "viewer")
    body = {"team_id": str(DATA)}
    denied = await patch_task(viewer, created["id"], body, if_match=1)
    missing = await patch_task(viewer, MISSING, body, if_match=1)
    assert (denied.status, denied.json()) == (missing.status, missing.json()) == (404, NOT_FOUND)
    after = await task_row(world.engine, created["id"])
    assert after == before
    assert after["team_id"] == str(PLATFORM)
    assert await events(world.engine, created["id"]) == before_events
    # control: the same body succeeds for a Contributor
    allowed = await patch_task(await world.browser(app, "contributor"), created["id"], body, 1)
    assert allowed.status == 200, allowed.body
