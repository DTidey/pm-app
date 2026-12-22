"""Increment 2 Gap cases of access changes -- packet 078 (DEC-50.7, DEC-50.6).

AT-15.3 and AT-15.6 (P, D-02, AC-04, AC-08): a user with two routes to the project of a task
loses one route, and the task stays readable and writable. AT-22.2 to AT-22.4 (C, AC-01, AC-12,
AC-16, DEC-37.4): a Portfolio viewer promoted to Contributor keeps the same memberships, gains no
restricted project and no administration. AT-106.7 and AT-106.12 (C, AC-28): DEC-50.6 pairs the
grant removal with a write that depends on the grant, a task edit by the grantee. When the
removal commits first, the edit is rejected and nothing of it commits.
"""

from __future__ import annotations

import uuid
from typing import Any

import pytest
from fastapi import FastAPI

import pm.modules.tasks.edit as edit_module
from access_support import World, get, value
from admin_support import send, state
from asgi_client import Result
from detail_support import (
    PLATFORM,
    PRIVATE,
    RESEARCH,
    events,
    new_task,
    patch_task,
    read_task,
    team_names,
)
from link_support import is_not_found, revision
from task_support import FORBIDDEN, NOT_FOUND, post, task_row
from test_admin_denials import _all_requests, _call
from test_project_link_access import GRANT_REMOVAL, _revoke, _revoke_first
from test_task_team_access import Hold, _hold_after, _ordered

PERSON_GRANT = (
    "INSERT INTO project_access_grant (id, project_id, user_id, created_by)"
    " VALUES (gen_random_uuid(), :project, :user, :user)"
)
PERSON_GRANT_REMOVAL = (
    "DELETE FROM project_access_grant WHERE project_id = :project AND user_id = :user"
)
MEMBERSHIPS = (
    "SELECT coalesce(json_agg(json_build_object('team', team_id, 'by', created_by,"
    " 'at', created_at) ORDER BY team_id), '[]') FROM team_membership WHERE user_id = :user"
)


# AT-15.3 and AT-15.6: "contributor" reads Research through the Platform team grant. A person
# grant adds a second route. One route goes: the person grant (an access change on the owner
# role, no grant route exists yet), or the Platform membership (through the API). The task stays
# readable and writable, and the edit is stored. Adversarial: the last route then goes, and the
# next read and edit get the missing-task answer.
@pytest.mark.parametrize("removed", ["person-grant", "membership"])
async def test_at15_3_6_one_of_two_routes_removed(app: FastAPI, world: World, removed: str) -> None:
    owner = await world.browser(app, "owner")
    created = await new_task(owner, project=RESEARCH, title="Two routes")
    user = world.users["contributor"]
    await _revoke(world, PERSON_GRANT, project=RESEARCH, user=user)
    contributor = await world.browser(app, "contributor")
    assert (await read_task(contributor, created["id"])).status == 200
    if removed == "person-grant":
        await _revoke(world, PERSON_GRANT_REMOVAL, project=RESEARCH, user=user)
    else:
        path = f"/api/v1/teams/{PLATFORM}/memberships/{user}"
        assert (await send(await world.browser(app, "admin"), "DELETE", path)).status == 204
    read = await read_task(contributor, created["id"])
    assert read.status == 200, read.body
    assert read.json()["title"] == "Two routes"
    edited = await patch_task(contributor, created["id"], {"title": "Still mine"}, if_match=1)
    assert edited.status == 200, edited.body
    row = await task_row(world.engine, created["id"])
    assert (row["title"], row["updated_by"]) == ("Still mine", str(user))
    if removed == "person-grant":
        path = f"/api/v1/teams/{PLATFORM}/memberships/{user}"
        assert (await send(await world.browser(app, "admin"), "DELETE", path)).status == 204
    else:
        await _revoke(world, PERSON_GRANT_REMOVAL, project=RESEARCH, user=user)
    assert is_not_found(await read_task(contributor, created["id"]))
    assert is_not_found(await patch_task(contributor, created["id"], {"title": "No"}, if_match=2))
    assert (await task_row(world.engine, created["id"]))["title"] == "Still mine"


async def _promote_viewer(app: FastAPI, world: World) -> Any:
    """AT-22.1: the administrator changes the role of the viewer to Contributor."""
    path = f"/api/v1/users/{world.users['viewer']}"
    result = await send(await world.browser(app, "admin"), "PATCH", path, {"role": "contributor"})
    assert (result.status, result.json()["role"]) == (200, "contributor"), result.body
    return result


# AT-22.2: after the promotion the team memberships of the user are the same rows as before
async def test_at22_2_promotion_keeps_memberships(app: FastAPI, world: World) -> None:
    user = world.users["viewer"]
    before = await value(world.engine, MEMBERSHIPS, user=user)
    assert await team_names(world.engine, user) == ["Data"]
    await _promote_viewer(app, world)
    assert await value(world.engine, MEMBERSHIPS, user=user) == before
    assert await team_names(world.engine, user) == ["Data"]
    promoted = await world.browser(app, "viewer")
    assert (await post(promoted, "/api/v1/projects", {"name": "Promoted"})).status == 201


# AT-22.3: after the promotion, a direct read of a restricted project with no grant to the user
# gets 404, the same answer as a missing project. The projects that the user read before stay.
@pytest.mark.parametrize("project", [RESEARCH, PRIVATE], ids=["research", "private"])
async def test_at22_3_promotion_gives_no_restricted_project(
    app: FastAPI, world: World, project: uuid.UUID
) -> None:
    await _promote_viewer(app, world)
    promoted = await world.browser(app, "viewer")
    denied = await get(promoted, f"/api/v1/projects/{project}")
    missing = await get(promoted, f"/api/v1/projects/{uuid.uuid7()}")
    assert (denied.status, denied.json()) == (missing.status, missing.json()) == (404, NOT_FOUND)
    listed = [item["name"] for item in (await get(promoted, "/api/v1/projects")).json()["items"]]
    assert listed == ["Intranet refresh", "Finance review", "Board pack"]


# AT-22.4: after the promotion, each administration request of the user is denied: 403 on the
# user routes and the routes of a visible team, 404 on a retired team. Nothing changes.
async def test_at22_4_promoted_viewer_gets_no_administration(app: FastAPI, world: World) -> None:
    await _promote_viewer(app, world)
    promoted = await world.browser(app, "viewer")
    before = await state(world.engine)
    expected = [*[(403, FORBIDDEN)] * 10, *[(404, NOT_FOUND)] * 5]
    requests = _all_requests(world)
    assert len(requests) == len(expected)
    for (method, path, body), (status, problem) in zip(requests, expected, strict=True):
        result = await _call(promoted, method, path, body)
        assert (result.status, result.json()) == (status, problem), (method, path)
    assert await state(world.engine) == before


# AT-106.7 and AT-106.12 (DEC-50.6): controlled pauses. The removal of the Platform team grant to
# Research holds after its revision increment. The grantee, a Platform member, then edits a task
# of Research, a write that depends on the grant. The edit waits for the lock. The removal
# commits first, so the edit is rejected with the missing-task answer and nothing of it commits:
# no field, no revision, no activity event and no extra revision increment.
async def test_at106_7_12_grant_removal_rejects_grantee_edit(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    grantee = await world.browser(app, "contributor")
    created = await new_task(owner, project=RESEARCH, title="Granted")
    # control: before the removal the grant lets the grantee edit
    first = await patch_task(grantee, created["id"], {"title": "Edited by grant"}, if_match=1)
    assert first.status == 200, first.body
    before = await task_row(world.engine, created["id"])
    before_events = await events(world.engine, created["id"])
    start = await revision(world)
    hold = Hold()
    removal = _revoke(world, GRANT_REMOVAL, hold, project=RESEARCH, team=PLATFORM)
    edit = patch_task(grantee, created["id"], {"title": "After removal"}, if_match=2)
    result = await _revoke_first(world, hold, removal, edit)
    assert is_not_found(result), result.body
    assert await task_row(world.engine, created["id"]) == before
    assert await events(world.engine, created["id"]) == before_events
    assert await revision(world) == start + 1  # the removal only
    granted = "SELECT count(*) FROM project_access_grant WHERE project_id = :p AND team_id = :t"
    assert await value(world.engine, granted, p=RESEARCH, t=PLATFORM) == 0


# DEC-50.6, the other order (supplementary to AT-106.8): the edit of the grantee holds its locks.
# The removal waits, then commits after the edit. The edit stays committed, and the next edit of
# the grantee is rejected.
async def test_at106_grantee_edit_first_stays_committed(
    app: FastAPI, world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    owner = await world.browser(app, "owner")
    grantee = await world.browser(app, "contributor")
    created = await new_task(owner, project=RESEARCH, title="Granted")
    hold = _hold_after(monkeypatch, edit_module, "_lock_task")
    edited, _ = await _ordered(
        world,
        hold,
        patch_task(grantee, created["id"], {"title": "Edit first"}, if_match=1),
        _removal_result(world),
    )
    assert edited.status == 200, edited.body
    assert (await task_row(world.engine, created["id"]))["title"] == "Edit first"
    assert is_not_found(await patch_task(grantee, created["id"], {"title": "No"}, if_match=2))
    assert (await task_row(world.engine, created["id"]))["title"] == "Edit first"


async def _removal_result(world: World) -> Result:
    await _revoke(world, GRANT_REMOVAL, project=RESEARCH, team=PLATFORM)
    return Result(status=200, headers=[], body=b"")
