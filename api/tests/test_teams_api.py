"""`GET /api/v1/teams` and `GET /api/v1/teams/{team_id}` -- packet 008 AC8 (AC-02, AC-16).

Packet 009 (AC3, AC4, AC5, AC8, AC9): David's decision of 2026-12-04 (to be recorded as
DEC-32). Portfolio viewers list and read the teams that are not retired, with `id`, `name` and
`retired` only. Contributors and administrators keep the packet 008 answers.
"""

from __future__ import annotations

import uuid

import pytest
from fastapi import FastAPI

from access_support import World, get, names, run
from pm.common.problems import NOT_FOUND
from pm.operator.access_fixture import EXPECTED_TEAMS, team_id

FULL_KEYS = {"id", "name", "description", "retired"}
VIEWER_KEYS = {"id", "name", "retired"}


# Packet 009 AC3 and AC5: each role lists the teams it can see by name, with the total
@pytest.mark.parametrize(
    ("name", "expected", "keys"),
    [
        ("admin", ["Data", "Legacy", "Platform"], FULL_KEYS),
        ("contributor", ["Data", "Platform"], FULL_KEYS),
        ("stranger", ["Data", "Platform"], FULL_KEYS),
        ("viewer", ["Data", "Platform"], VIEWER_KEYS),
        ("outsider", ["Data", "Platform"], VIEWER_KEYS),
    ],
)
async def test_team_list(
    app: FastAPI, world: World, name: str, expected: list[str], keys: set[str]
) -> None:
    result = await get(await world.browser(app, name), "/api/v1/teams")
    assert result.status == 200
    page = result.json()
    assert set(page) == {"items", "total", "next_cursor"}
    assert names(page) == expected
    assert page["total"] == len(expected)
    assert [set(item) for item in page["items"]] == [keys] * len(expected)


# Packet 009 AC9: the README and fixture expectations match the API for each synthetic user
@pytest.mark.parametrize("name", sorted(EXPECTED_TEAMS))
async def test_fixture_teams_per_user(app: FastAPI, world: World, name: str) -> None:
    page = (await get(await world.browser(app, name), "/api/v1/teams")).json()
    assert tuple(names(page)) == EXPECTED_TEAMS[name]


# Packet 009 AC3: a viewer item holds exactly the allowed fields, with the real values
async def test_viewer_team_list_fields(app: FastAPI, world: World) -> None:
    result = await get(await world.browser(app, "viewer"), "/api/v1/teams")
    assert result.json()["items"] == [
        {"id": str(team_id("Data")), "name": "Data", "retired": False},
        {"id": str(team_id("Platform")), "name": "Platform", "retired": False},
    ]
    for leak in (b"Legacy", b"description", b"members", b"grants"):
        assert leak not in result.body, leak


# Packet 009 AC3 adversarial: the total is counted before pagination and without retired teams.
# A count after pagination gives 1, and a count without the retired filter gives 3.
async def test_viewer_team_pagination(app: FastAPI, world: World) -> None:
    browser = await world.browser(app, "viewer")
    first = (await get(browser, "/api/v1/teams", "limit=1")).json()
    assert (names(first), first["total"]) == (["Data"], 2)
    query = f"limit=1&cursor={first['next_cursor']}"
    second = (await get(browser, "/api/v1/teams", query)).json()
    assert (names(second), second["total"], second["next_cursor"]) == (["Platform"], 2, None)
    assert set(second["items"][0]) == VIEWER_KEYS


# Packet 009 AC3: an administrator cursor that starts before the retired team moves the start
# for a viewer, but never adds the retired team
async def test_viewer_with_admin_cursor(app: FastAPI, world: World) -> None:
    admin = (await get(await world.browser(app, "admin"), "/api/v1/teams", "limit=1")).json()
    viewer = await world.browser(app, "viewer")
    page = (await get(viewer, "/api/v1/teams", f"cursor={admin['next_cursor']}")).json()
    assert (names(page), page["total"]) == (["Platform"], 2)


# Packet 009 AC3: with every team retired, a viewer gets an empty page with a zero total
async def test_viewer_empty_team_page(app: FastAPI, world: World) -> None:
    await run(world.engine, "UPDATE team SET retired = true")
    result = await get(await world.browser(app, "viewer"), "/api/v1/teams")
    assert result.status == 200
    assert result.json() == {"items": [], "total": 0, "next_cursor": None}


# AC8: team pages keep the total and continue by (name, ID)
async def test_team_pagination(app: FastAPI, world: World) -> None:
    browser = await world.browser(app, "admin")
    first = (await get(browser, "/api/v1/teams", "limit=2")).json()
    assert (names(first), first["total"]) == (["Data", "Legacy"], 3)
    second = (await get(browser, "/api/v1/teams", f"limit=2&cursor={first['next_cursor']}")).json()
    assert (names(second), second["total"], second["next_cursor"]) == (["Platform"], 3, None)


# AC8 and packet 009 AC5: a Contributor still gets the full team fields
async def test_team_detail(app: FastAPI, world: World) -> None:
    browser = await world.browser(app, "contributor")
    result = await get(browser, f"/api/v1/teams/{team_id('Platform')}")
    assert result.status == 200
    assert set(result.json()) == FULL_KEYS


# Packet 009 AC4: a viewer reads a team that is not retired, with exactly the allowed fields.
# The viewer need not be a member: `outsider` has no membership.
@pytest.mark.parametrize(("name", "team"), [("viewer", "Data"), ("outsider", "Platform")])
async def test_viewer_team_detail_fields(app: FastAPI, world: World, name: str, team: str) -> None:
    result = await get(await world.browser(app, name), f"/api/v1/teams/{team_id(team)}")
    assert result.status == 200
    assert result.json() == {"id": str(team_id(team)), "name": team, "retired": False}


# AC8 and packet 009 AC4: a retired team is 404 for a viewer and a Contributor and visible for
# an administrator. Each 404 has the same status, body and headers as a missing team.
@pytest.mark.parametrize(
    ("name", "team", "status"),
    [
        ("contributor", "Legacy", 404),
        ("admin", "Legacy", 200),
        ("viewer", "Legacy", 404),
        ("outsider", "Legacy", 404),
        ("viewer", "Data", 200),
    ],
)
async def test_team_detail_access(
    app: FastAPI, world: World, name: str, team: str, status: int
) -> None:
    browser = await world.browser(app, name)
    result = await get(browser, f"/api/v1/teams/{team_id(team)}")
    assert result.status == status
    if status == 404:
        missing = await get(browser, f"/api/v1/teams/{uuid.uuid7()}")
        assert result.json() == missing.json() == NOT_FOUND
        assert result.body == missing.body
        assert result.headers == missing.headers


# Packet 009 AC8 (DEC-19): OpenAPI shows both team schemas, and the viewer schema has exactly
# the allowed properties
async def test_openapi_team_schemas(app: FastAPI) -> None:
    document = app.openapi()
    schemas = document["components"]["schemas"]
    assert set(schemas["TeamViewerView"]["properties"]) == VIEWER_KEYS
    assert set(schemas["TeamView"]["properties"]) == FULL_KEYS
    assert set(schemas["TeamViewerPage"]["properties"]) == {"items", "total", "next_cursor"}

    def refs(path: str) -> set[str]:
        content = document["paths"][path]["get"]["responses"]["200"]["content"]
        options = content["application/json"]["schema"]["anyOf"]
        return {option["$ref"].rsplit("/", 1)[-1] for option in options}

    assert refs("/api/v1/teams") == {"TeamPage", "TeamViewerPage"}
    assert refs("/api/v1/teams/{team_id}") == {"TeamView", "TeamViewerView"}
    list_responses = document["paths"]["/api/v1/teams"]["get"]["responses"]
    assert set(list_responses) >= {"200", "400", "401", "403"}
