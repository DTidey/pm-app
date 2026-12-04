"""`GET /api/v1/teams` and `GET /api/v1/teams/{team_id}` -- packet 008 AC8 (AC-02, AC-16)."""

from __future__ import annotations

import uuid

import pytest
from fastapi import FastAPI

from access_support import World, get, names
from pm.common.problems import FORBIDDEN, NOT_FOUND
from pm.operator.access_fixture import team_id


# AC8: Contributors list the teams that are not retired, administrators every team, by name
@pytest.mark.parametrize(
    ("name", "expected"),
    [("admin", ["Data", "Legacy", "Platform"]), ("contributor", ["Data", "Platform"])],
)
async def test_team_list(app: FastAPI, world: World, name: str, expected: list[str]) -> None:
    page = (await get(await world.browser(app, name), "/api/v1/teams")).json()
    assert names(page) == expected
    assert page["total"] == len(expected)


# AC8 (AC-02): a Portfolio viewer gets 403 on the list, also as a team member
@pytest.mark.parametrize("name", ["viewer", "outsider"])
async def test_viewer_cannot_list_teams(app: FastAPI, world: World, name: str) -> None:
    result = await get(await world.browser(app, name), "/api/v1/teams")
    assert result.status == 403
    assert result.json() == FORBIDDEN
    assert b"Platform" not in result.body


# AC8: team pages keep the total and continue by (name, ID)
async def test_team_pagination(app: FastAPI, world: World) -> None:
    browser = await world.browser(app, "admin")
    first = (await get(browser, "/api/v1/teams", "limit=2")).json()
    assert (names(first), first["total"]) == (["Data", "Legacy"], 3)
    second = (await get(browser, "/api/v1/teams", f"limit=2&cursor={first['next_cursor']}")).json()
    assert (names(second), second["total"], second["next_cursor"]) == (["Platform"], 3, None)


# AC8: a visible team gives its fields
async def test_team_detail(app: FastAPI, world: World) -> None:
    browser = await world.browser(app, "contributor")
    result = await get(browser, f"/api/v1/teams/{team_id('Platform')}")
    assert result.status == 200
    assert set(result.json()) == {"id", "name", "description", "retired"}


# AC8: a retired team is 404 for a Contributor and visible for an administrator. A viewer gets
# 404 for every team. Each 404 is the same as for a missing team.
@pytest.mark.parametrize(
    ("name", "team", "status"),
    [
        ("contributor", "Legacy", 404),
        ("admin", "Legacy", 200),
        ("viewer", "Data", 404),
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
