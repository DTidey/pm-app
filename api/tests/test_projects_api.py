"""`GET /api/v1/projects` and `GET /api/v1/projects/{project_id}` -- packet 008 AC6, AC7, AC13,
AC14.

PR-01, AC-02, AC-03, AC-12, POL-01, POL-03, D-03.P, D-06 (P), AT-14 (C), AT-38 (C part),
AT-41 (C part). Each denied case is a direct JSON API request (03-access-control, section 5.2).
"""

from __future__ import annotations

import uuid

import pytest
from fastapi import FastAPI

from access_support import World, get, names, run, value
from identity_support import Browser
from pm.common.pagination import encode_cursor
from pm.common.problems import NOT_FOUND
from pm.operator.access_fixture import EXPECTED_VISIBLE, PROJECTS, project_id

ORDER = [fixture.name for fixture in PROJECTS]
VIEW_KEYS = {"id", "display_id", "name", "owner", "visibility", "lifecycle_status", "archived"}
# Packet 012 AC13: the PR-02 fields and the PR-03 task counts, for every audience.
VIEW_KEYS |= {"description", "start_date", "target_date", "priority", "task_counts"}
# Packet 154 (PR-05, AC-10 note 6): the current RAG entry, for every audience.
VIEW_KEYS |= {"rag"}
# Packet 159 (02, PUB-03): the unresolved risk and issue counts, for every audience.
VIEW_KEYS |= {"risk_count", "issue_count"}
# Packet 168 (spec 147 section f, AT-76): the readable custom values, for every audience.
VIEW_KEYS |= {"custom_values"}


def _in_order(selected: set[str] | tuple[str, ...]) -> list[str]:
    return [name for name in ORDER if name in selected]


# AC13 (AC6): each synthetic user sees the projects of the spec table, in display-number order,
# and the total counts only those projects
@pytest.mark.parametrize("name", sorted(EXPECTED_VISIBLE))
async def test_fixture_visibility_per_user(app: FastAPI, world: World, name: str) -> None:
    result = await get(await world.browser(app, name), "/api/v1/projects")
    assert result.status == 200
    page = result.json()
    assert names(page) == _in_order(EXPECTED_VISIBLE[name])
    assert page["total"] == len(EXPECTED_VISIBLE[name])
    assert page["next_cursor"] is None


# AC6 (D-06 P): the archive scopes
@pytest.mark.parametrize(
    ("scope", "expected"),
    [
        ("include_archived", ["Intranet refresh", "Research pipeline", "Old pilot"]),
        ("archived_only", ["Old pilot"]),
    ],
)
async def test_archive_scopes(app: FastAPI, world: World, scope: str, expected: list[str]) -> None:
    browser = await world.browser(app, "contributor")
    page = (await get(browser, "/api/v1/projects", f"archive_scope={scope}")).json()
    assert names(page) == expected
    assert page["total"] == len(expected)


# AC6 (POL-03, D-03.P): the total comes before pagination, and pages never hold invisible rows
async def test_pagination_keeps_total(app: FastAPI, world: World) -> None:
    browser = await world.browser(app, "admin")
    seen: list[str] = []
    query = "limit=2"
    while True:
        page = (await get(browser, "/api/v1/projects", query)).json()
        assert page["total"] == 5
        assert len(page["items"]) <= 2
        seen += names(page)
        if page["next_cursor"] is None:
            break
        query = f"limit=2&cursor={page['next_cursor']}"
    assert seen == _in_order(EXPECTED_VISIBLE["admin"])


# AC6 adversarial: a count computed after pagination would be 1 here. The total stays 3 for the
# viewer, and never includes the 3 restricted projects that the viewer cannot see.
async def test_adversarial_total_before_pagination(app: FastAPI, world: World) -> None:
    page = (await get(await world.browser(app, "viewer"), "/api/v1/projects", "limit=1")).json()
    assert (len(page["items"]), page["total"]) == (1, 3)


# AC6 (limits, ARCHITECTURE.md 10.2): 1 to 200, default 50
@pytest.mark.parametrize("limit", ["0", "201", "x"])
async def test_limit_bounds(app: FastAPI, world: World, limit: str) -> None:
    browser = await world.browser(app, "admin")
    assert (await get(browser, "/api/v1/projects", f"limit={limit}")).status == 422


# AC6: a cursor of another archive scope, a broken cursor or a changed key gives 400
@pytest.mark.parametrize(
    "cursor",
    [
        encode_cursor("projects:archived_only", [1]),
        encode_cursor("teams", ["Platform", str(uuid.uuid7())]),
        encode_cursor("projects:unarchived_only", ["1"]),
        encode_cursor("projects:unarchived_only", [1, 2]),
        "",  # cursor= with no value
        "not-base64!",
        "e30",  # {} without context
        "x" * 2000,
    ],
)
async def test_invalid_cursor(app: FastAPI, world: World, cursor: str) -> None:
    result = await get(await world.browser(app, "admin"), "/api/v1/projects", f"cursor={cursor}")
    assert result.status == 400
    assert result.json() == {
        "type": "invalid_cursor",
        "title": "The cursor is not valid.",
        "status": 400,
    }


# AC6 adversarial: a forged cursor only moves the start. It never widens the result.
async def test_adversarial_forged_cursor_stays_filtered(app: FastAPI, world: World) -> None:
    browser = await world.browser(app, "viewer")
    # Start after the first fixture project. Research pipeline (hidden) follows it.
    first = await value(
        world.engine,
        "SELECT display_number FROM project WHERE id = :id",
        id=project_id("Intranet refresh"),
    )
    cursor = encode_cursor("projects:unarchived_only", [first])
    page = (await get(browser, "/api/v1/projects", f"cursor={cursor}")).json()
    assert names(page) == ["Finance review", "Board pack"]


# AC7 (AC-02, AT-38): a viewer reads a permitted project with the general schema
async def test_viewer_reads_project_detail(app: FastAPI, world: World) -> None:
    browser = await world.browser(app, "viewer")
    result = await get(browser, f"/api/v1/projects/{project_id('Finance review')}")
    assert result.status == 200
    body = result.json()
    assert set(body) == VIEW_KEYS
    assert body["owner"]["name"] == "Admin"
    assert body["display_id"].startswith("P-")
    assert (body["visibility"], body["lifecycle_status"]) == ("restricted", "planned")


# AC7 (AC-12): only managers get the revision and the grant list
@pytest.mark.parametrize(
    ("name", "project", "manager"),
    [
        ("admin", "Finance review", True),
        ("owner", "Research pipeline", True),
        ("contributor", "Research pipeline", False),  # team grant, not the owner
        ("viewer", "Board pack", False),
    ],
)
async def test_manager_schema(
    app: FastAPI, world: World, name: str, project: str, manager: bool
) -> None:
    body = (
        await get(await world.browser(app, name), f"/api/v1/projects/{project_id(project)}")
    ).json()
    if manager:
        assert set(body) == VIEW_KEYS | {"revision", "grants"}
        assert body["revision"] == 1
    else:
        assert set(body) == VIEW_KEYS


# AC7 (AC-12): the grant list names the grantees, users and teams
async def test_grant_list(app: FastAPI, world: World) -> None:
    browser = await world.browser(app, "admin")
    body = (await get(browser, f"/api/v1/projects/{project_id('Finance review')}")).json()
    grantees = {(grant["grantee_type"], grant["grantee"]["name"]) for grant in body["grants"]}
    assert grantees == {("user", "Viewer"), ("team", "Legacy")}


# AC7 (AC-04 C): a downgraded owner still reads the project but loses the manager schema
async def test_downgraded_owner_loses_manager_schema(app: FastAPI, world: World) -> None:
    await run(
        world.engine, "UPDATE \"user\" SET role = 'portfolio_viewer' WHERE id = :id",
        id=world.users["owner"],
    )  # fmt: skip
    browser = await world.browser(app, "owner")
    body = (await get(browser, f"/api/v1/projects/{project_id('Private budget')}")).json()
    assert set(body) == VIEW_KEYS


# AC7 (AT-41, POL-01): an invisible project gives the same response as a missing project
@pytest.mark.parametrize("name", ["viewer", "contributor", "stranger", "outsider"])
async def test_invisible_project_same_as_missing(app: FastAPI, world: World, name: str) -> None:
    browser = await world.browser(app, name)
    hidden = await get(browser, f"/api/v1/projects/{project_id('Private budget')}")
    missing = await get(browser, f"/api/v1/projects/{uuid.uuid7()}")
    assert hidden.status == missing.status == 404
    assert hidden.body == missing.body
    assert hidden.json() == NOT_FOUND
    assert hidden.headers == missing.headers
    assert b"Private budget" not in hidden.body


# AC7 adversarial: a grant to a retired team gives 404, not the project
async def test_adversarial_retired_team_grant_detail(app: FastAPI, world: World) -> None:
    browser = await world.browser(app, "contributor")
    result = await get(browser, f"/api/v1/projects/{project_id('Finance review')}")
    assert result.status == 404


# AC14: without a session every new route gives 401
@pytest.mark.parametrize(
    "path", ["/api/v1/projects", f"/api/v1/projects/{uuid.uuid7()}", "/api/v1/teams"]
)
async def test_routes_need_a_session(app: FastAPI, world: World, path: str) -> None:
    assert (await get(Browser(app), path)).status == 401


# AC14 (DEC-19): OpenAPI lists the routes with their error responses
async def test_openapi_lists_access_routes(app: FastAPI) -> None:
    paths = app.openapi()["paths"]
    assert set(paths["/api/v1/projects"]["get"]["responses"]) == {"200", "400", "401", "422"}
    assert set(paths["/api/v1/projects/{project_id}"]["get"]["responses"]) == {
        "200",
        "401",
        "404",
        "422",
    }
    assert set(paths["/api/v1/teams"]["get"]["responses"]) >= {"200", "401", "403"}
    assert "404" in paths["/api/v1/teams/{team_id}"]["get"]["responses"]
    schemas = app.openapi()["components"]["schemas"]
    assert {"ProjectView", "ProjectManagerView", "ProjectPage", "TeamView"} <= set(schemas)
    assert "revision" not in schemas["ProjectView"]["properties"]
