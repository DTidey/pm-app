"""`POST /api/v1/projects` -- packet 012 AC4.

AC-05 (C): any Contributor or administrator creates a project and becomes its owner. PR-02 (C):
nonblank name, optional description and dates, target not before start, priority Medium and
status Planned by default, organisation visibility by default. AT-01 (C). AT-38 (C, part).
"""

from __future__ import annotations

from typing import Any

import pytest
from fastapi import FastAPI

from access_support import World, get, names, run, value
from task_support import FORBIDDEN, create_project, post
from test_projects_api import VIEW_KEYS

MANAGER_KEYS = VIEW_KEYS | {"revision", "grants"}


# AC4 (AC-05, AT-01): administrators, owners and other Contributors create projects. The creator
# is the owner. The PR-02 defaults apply. The answer has a Location header.
@pytest.mark.parametrize("name", ["admin", "owner", "contributor", "stranger"])
async def test_contributors_create_projects(app: FastAPI, world: World, name: str) -> None:
    browser = await world.browser(app, name)
    result = await post(browser, "/api/v1/projects", {"name": "Launch"})
    assert result.status == 201, result.body
    body = result.json()
    assert set(body) == MANAGER_KEYS
    assert body["owner"]["id"] == str(world.users[name])
    assert body["display_id"].startswith("P-")
    expected: dict[str, Any] = {
        "name": "Launch",
        "description": None,
        "start_date": None,
        "target_date": None,
        "priority": "medium",
        "lifecycle_status": "planned",
        "visibility": "organisation",
        "archived": False,
        "revision": 1,
        "grants": [],
        "task_counts": {"todo": 0, "in_progress": 0, "blocked": 0, "done": 0},
    }
    assert {key: body[key] for key in expected} == expected
    assert result.header("location") == f"/api/v1/projects/{body['id']}"
    row = await value(
        world.engine,
        "SELECT json_build_object('c', created_by, 'u', updated_by) FROM project WHERE id = :id",
        id=body["id"],
    )
    assert row == {"c": str(world.users[name]), "u": str(world.users[name])}


# AC4 (PR-02): every optional field, and a restricted project that only its owner sees
async def test_create_with_all_fields(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    fields: dict[str, Any] = {
        "description": "Plan the launch.",
        "start_date": "2026-12-07",
        "target_date": "2027-01-31",
        "priority": "high",
        "visibility": "restricted",
    }
    body = await create_project(owner, "Secret launch", **fields)
    assert {key: body[key] for key in fields} == fields
    assert "Secret launch" in names((await get(owner, "/api/v1/projects")).json())
    for other in ("contributor", "viewer"):
        listed = (await get(await world.browser(app, other), "/api/v1/projects")).json()
        assert "Secret launch" not in names(listed)
    admin = await world.browser(app, "admin")
    assert "Secret launch" in names((await get(admin, "/api/v1/projects")).json())


# AC4 (PR-01, AT-01): an organisation project appears in the list of every user, viewers too
async def test_created_project_in_every_list(app: FastAPI, world: World) -> None:
    await create_project(await world.browser(app, "contributor"), "Shared plan")
    for name in ("admin", "owner", "viewer", "outsider", "stranger"):
        listed = (await get(await world.browser(app, name), "/api/v1/projects")).json()
        assert "Shared plan" in names(listed), name


# AC4 (AC-05, AT-38): Portfolio viewers cannot create projects, also with a grant or as owner
@pytest.mark.parametrize("name", ["viewer", "outsider"])
async def test_viewer_cannot_create(app: FastAPI, world: World, name: str) -> None:
    before = await value(world.engine, "SELECT count(*) FROM project")
    result = await post(await world.browser(app, name), "/api/v1/projects", {"name": "No"})
    assert (result.status, result.json()) == (403, FORBIDDEN)
    assert await value(world.engine, "SELECT count(*) FROM project") == before


# AC4 (AC-04 C): an owner who is now a Portfolio viewer creates nothing at the next request
async def test_downgraded_owner_cannot_create(app: FastAPI, world: World) -> None:
    browser = await world.browser(app, "owner")
    await run(world.engine, "UPDATE \"user\" SET role = 'portfolio_viewer' WHERE id = :id",
              id=world.users["owner"])  # fmt: skip
    result = await post(browser, "/api/v1/projects", {"name": "No"})
    assert (result.status, result.json()) == (403, FORBIDDEN)


# AC4 (PR-02, DEC-04): validation failures give 422 and write nothing
@pytest.mark.parametrize(
    "body",
    [
        {"name": "   "},
        {"name": ""},
        {"name": "x" * 201},
        {},
        {"name": "Dates", "start_date": "2027-02-01", "target_date": "2027-01-31"},
        {"name": "Priority", "priority": "urgent"},
        {"name": "Visibility", "visibility": "public"},
        {"name": "Long", "description": "x" * 20001},
        {"name": "Date", "start_date": "2027-02-30"},
    ],
    ids=[
        "blank",
        "empty",
        "long-name",
        "no-name",
        "target-before-start",
        "priority",
        "visibility",
        "long-description",
        "bad-date",
    ],
)
async def test_validation(app: FastAPI, world: World, body: dict[str, Any]) -> None:
    before = await value(world.engine, "SELECT count(*) FROM project")
    result = await post(await world.browser(app, "owner"), "/api/v1/projects", body)
    assert result.status == 422
    assert await value(world.engine, "SELECT count(*) FROM project") == before


# AC4 (PR-02): the target date can equal the start date
async def test_target_equal_to_start(app: FastAPI, world: World) -> None:
    body = await create_project(
        await world.browser(app, "owner"), "Day", start_date="2027-01-01", target_date="2027-01-01"
    )
    assert body["start_date"] == body["target_date"] == "2027-01-01"


# AC4 adversarial: the body cannot set the owner, the status, the display number, the revision
# or the archive flag. Extra fields are refused, so nothing is written.
@pytest.mark.parametrize(
    "extra",
    [
        {"owner_id": "00000000-0000-7000-8000-000000000001"},
        {"lifecycle_status": "active"},
        {"display_number": 1},
        {"revision": 9},
        {"archived": True},
        {"grants": []},
    ],
    ids=["owner", "status", "display-number", "revision", "archived", "grants"],
)
async def test_adversarial_extra_fields_refused(
    app: FastAPI, world: World, extra: dict[str, Any]
) -> None:
    before = await value(world.engine, "SELECT count(*) FROM project")
    result = await post(
        await world.browser(app, "owner"), "/api/v1/projects", {"name": "X", **extra}
    )
    assert result.status == 422
    assert await value(world.engine, "SELECT count(*) FROM project") == before
