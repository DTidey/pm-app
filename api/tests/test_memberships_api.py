"""Team membership routes -- packet 018 AC9, AC10.

AC-16 (C): administrators manage memberships. AC-01 (C): membership never confers a higher role.
AC-25 rule 20: adding or removing a membership increments the disclosure revision. AT-24 and
AT-39 (C parts). 01-work-management, section 5.1 (P): a retired team gets no new member.
"""

from __future__ import annotations

import uuid
from typing import Any

import pytest
from fastapi import FastAPI

from access_support import World, get
from admin_support import (
    DATA,
    LEGACY,
    PLATFORM,
    USER_KEYS,
    audit_rows,
    members,
    revision,
    role_of,
    send,
)
from pm.common.pagination import encode_cursor
from pm.operator.access_fixture import project_id
from task_support import INVALID_REFERENCE, NOT_FOUND, post
from test_team_writes_api import TEAM_RETIRED

MEMBERSHIP_EXISTS = {
    "type": "membership_exists",
    "title": "The user is already a member of the team.",
    "status": 409,
}
INVALID_CURSOR = {"type": "invalid_cursor", "title": "The cursor is not valid.", "status": 400}
RESEARCH = project_id("Research pipeline")  # restricted, granted to Platform


def _path(team: uuid.UUID, user: uuid.UUID | None = None) -> str:
    base = f"/api/v1/teams/{team}/memberships"
    return base if user is None else f"{base}/{user}"


async def _add(app: FastAPI, world: World, team: uuid.UUID, user: Any) -> Any:
    admin = await world.browser(app, "admin")
    return await send(admin, "POST", _path(team), {"user_id": str(user)})


async def _remove(app: FastAPI, world: World, team: uuid.UUID, user: uuid.UUID) -> Any:
    return await send(await world.browser(app, "admin"), "DELETE", _path(team, user))


# AC9: the members of Platform, ordered by name, with the UserView keys and the total. A retired
# team also lists its members to an administrator.
async def test_member_list(app: FastAPI, world: World) -> None:
    admin = await world.browser(app, "admin")
    page = (await get(admin, _path(PLATFORM))).json()
    assert [item["name"] for item in page["items"]] == ["Contributor", "Owner", "Suspended"]
    assert all(set(item) == USER_KEYS for item in page["items"])
    assert (page["total"], page["next_cursor"]) == (3, None)
    legacy = (await get(admin, _path(LEGACY))).json()
    assert [item["name"] for item in legacy["items"]] == ["Contributor"]


# AC9: the cursor pages through every member once. A cursor of another list gives 400.
async def test_member_list_pages(app: FastAPI, world: World) -> None:
    admin = await world.browser(app, "admin")
    seen: list[str] = []
    query = "limit=1"
    while True:
        page = (await get(admin, _path(PLATFORM), query)).json()
        assert page["total"] == 3
        seen += [item["name"] for item in page["items"]]
        if page["next_cursor"] is None:
            break
        query = f"limit=1&cursor={page['next_cursor']}"
    assert seen == ["Contributor", "Owner", "Suspended"]
    data_cursor = encode_cursor(f"memberships:{DATA}", [str(world.users["viewer"])])
    users_cursor = (await get(admin, "/api/v1/users", "limit=1")).json()["next_cursor"]
    for cursor in (data_cursor, users_cursor):
        result = await get(admin, _path(PLATFORM), f"cursor={cursor}")
        assert (result.status, result.json()) == (400, INVALID_CURSOR)


# AC10 (AC-16, AC-25 rule 20, AT-24 C part): the new member gets the team at the next request.
# One revision increment and one audit row that names the member. The role does not change.
async def test_add_member(app: FastAPI, world: World) -> None:
    stranger = world.users["stranger"]
    before = await revision(world.engine)
    result = await _add(app, world, DATA, stranger)
    assert result.status == 201, result.body
    assert (result.json()["id"], set(result.json())) == (str(stranger), USER_KEYS)
    assert stranger in await members(world.engine, DATA)
    assert DATA in (await world.actor("stranger")).team_ids
    assert await revision(world.engine) == before + 1
    (row,) = await audit_rows(world.engine)
    assert (row["action"], row["target_user_id"]) == ("team.membership_added", str(stranger))
    assert row["details"] == {"team_id": str(DATA)}
    assert await role_of(world.engine, stranger) == "contributor"


# AC10 (AC-01, AT-39 C part): a Portfolio viewer who joins Platform reads its granted project,
# but gets no board and no write
async def test_member_viewer_stays_viewer(app: FastAPI, world: World) -> None:
    viewer = await world.browser(app, "viewer")
    assert (await get(viewer, f"/api/v1/projects/{RESEARCH}")).status == 404
    assert (await _add(app, world, PLATFORM, world.users["viewer"])).status == 201
    assert (await get(viewer, f"/api/v1/projects/{RESEARCH}")).status == 200
    assert (await get(viewer, f"/api/v1/projects/{RESEARCH}/board")).status == 403
    assert (await post(viewer, "/api/v1/projects", {"name": "No"})).status == 403
    assert await role_of(world.engine, world.users["viewer"]) == "portfolio_viewer"


# AC10: a retired team, a suspended or unknown user and an existing member are refused. Nothing
# changes.
@pytest.mark.parametrize(
    ("team", "name", "status", "body"),
    [
        (LEGACY, "stranger", 409, TEAM_RETIRED),
        (DATA, "suspended", 422, INVALID_REFERENCE),
        (DATA, "unknown", 422, INVALID_REFERENCE),
        (DATA, "viewer", 409, MEMBERSHIP_EXISTS),
    ],
    ids=["retired-team", "suspended-user", "unknown-user", "existing-member"],
)
async def test_add_refused(
    app: FastAPI, world: World, team: uuid.UUID, name: str, status: int, body: dict[str, Any]
) -> None:
    user = world.users.get(name, uuid.uuid7())
    before = (await revision(world.engine), await members(world.engine, team))
    result = await _add(app, world, team, user)
    assert (result.status, result.json()) == (status, body)
    assert (await revision(world.engine), await members(world.engine, team)) == before
    assert await audit_rows(world.engine) == []


# AC10: a bad user ID, an extra field and no body give 422
@pytest.mark.parametrize("body", [{"user_id": "x"}, {"user_id": None}, {}, {"extra": 1}])
async def test_add_validation(app: FastAPI, world: World, body: dict[str, Any]) -> None:
    result = await send(await world.browser(app, "admin"), "POST", _path(DATA), body)
    assert result.status == 422


# AC10 (AC-01, AT-24 C part): removal loses the team grant at the next request. One revision
# increment and one audit row. The role does not change.
async def test_remove_member(app: FastAPI, world: World) -> None:
    contributor = await world.browser(app, "contributor")
    assert (await get(contributor, f"/api/v1/projects/{RESEARCH}")).status == 200
    before = await revision(world.engine)
    result = await _remove(app, world, PLATFORM, world.users["contributor"])
    assert (result.status, result.body) == (204, b"")
    assert (await get(contributor, f"/api/v1/projects/{RESEARCH}")).status == 404
    assert await revision(world.engine) == before + 1
    (row,) = await audit_rows(world.engine)
    assert row["action"] == "team.membership_removed"
    assert row["target_user_id"] == str(world.users["contributor"])
    assert await role_of(world.engine, world.users["contributor"]) == "contributor"


# AC10 (AC-01): removing the last membership of a user changes no role
async def test_remove_last_membership(app: FastAPI, world: World) -> None:
    assert (await _remove(app, world, DATA, world.users["viewer"])).status == 204
    assert (await world.actor("viewer")).team_ids == frozenset()
    assert await role_of(world.engine, world.users["viewer"]) == "portfolio_viewer"


# AC10: a retired team allows a removal. A user who is not a member gives 404.
async def test_remove_cases(app: FastAPI, world: World) -> None:
    assert (await _remove(app, world, LEGACY, world.users["contributor"])).status == 204
    before = await revision(world.engine)
    for user in (world.users["stranger"], uuid.uuid7()):
        result = await _remove(app, world, DATA, user)
        assert (result.status, result.json()) == (404, NOT_FOUND)
    assert await revision(world.engine) == before
