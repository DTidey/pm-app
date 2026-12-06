"""User administration routes -- packet 018 AC3, AC4, AC5.

AC-16 (C): administrators manage local users and roles. AC-01 (C): only an administrator role
change confers a higher role. Section 2.7 rule 9 (C): nothing blocks a suspension, also of the
last enabled administrator. AC-25 rule 20: role changes and suspension changes increment the
disclosure revision. AT-24 (C part), AT-39, AT-111 (C part).
"""

from __future__ import annotations

import uuid
from typing import Any

import pytest
from fastapi import FastAPI

from access_support import World, get, run, value
from admin_support import USER_KEYS, audit_rows, revision, role_of, send
from pm.common.pagination import encode_cursor
from task_support import FORBIDDEN, NOT_FOUND, post

ORDERED = ["Admin", "Contributor", "Outsider", "Owner", "Stranger", "Suspended", "Viewer"]
INVALID_CURSOR = {"type": "invalid_cursor", "title": "The cursor is not valid.", "status": 400}
LAST_ADMINISTRATOR = {
    "type": "last_administrator",
    "title": "At least one enabled service administrator must remain.",
    "status": 409,
}


async def _patch_role(browser: Any, user_id: uuid.UUID, role: str) -> Any:
    return await send(browser, "PATCH", f"/api/v1/users/{user_id}", {"role": role})


async def _make_admin(world: World, name: str) -> None:
    await run(world.engine, "UPDATE \"user\" SET role = 'service_administrator' WHERE id = :id",
              id=world.users[name])  # fmt: skip


# AC3: every user, ordered by name, with exactly the UserView keys and the total
async def test_user_list(app: FastAPI, world: World) -> None:
    result = await get(await world.browser(app, "admin"), "/api/v1/users")
    assert result.status == 200, result.body
    page = result.json()
    assert [item["name"] for item in page["items"]] == ORDERED
    assert all(set(item) == USER_KEYS for item in page["items"])
    assert (page["total"], page["next_cursor"]) == (7, None)
    suspended = next(item for item in page["items"] if item["name"] == "Suspended")
    assert (suspended["role"], suspended["suspended"]) == ("contributor", True)


# AC3: the cursor pages through every user once. The total stays the same on each page.
async def test_user_list_pages(app: FastAPI, world: World) -> None:
    browser = await world.browser(app, "admin")
    seen: list[str] = []
    query = "limit=2"
    while True:
        page = (await get(browser, "/api/v1/users", query)).json()
        assert page["total"] == 7
        seen += [item["name"] for item in page["items"]]
        if page["next_cursor"] is None:
            break
        query = f"limit=2&cursor={page['next_cursor']}"
    assert seen == ORDERED


# AC3: a cursor that does not decode, a teams cursor and a cursor that names no user give 400
async def test_user_list_bad_cursor(app: FastAPI, world: World) -> None:
    browser = await world.browser(app, "admin")
    teams = (await get(browser, "/api/v1/teams", "limit=1")).json()["next_cursor"]
    unknown = encode_cursor("users", [str(uuid.uuid7())])
    for cursor in ("not-a-cursor", teams, unknown, encode_cursor("users", ["x"])):
        result = await get(browser, "/api/v1/users", f"cursor={cursor}")
        assert (result.status, result.json()) == (400, INVALID_CURSOR), cursor


# AC4 (AC-16, AC-25 rule 20): the role changes with one revision increment and one audit row.
# AT-39: the downgrade removes write access at the next request.
async def test_role_change(app: FastAPI, world: World) -> None:
    contributor = await world.browser(app, "contributor")
    before = await revision(world.engine)
    result = await _patch_role(await world.browser(app, "admin"), world.users["contributor"],
                               "portfolio_viewer")  # fmt: skip
    assert result.status == 200, result.body
    assert result.json()["role"] == "portfolio_viewer"
    assert set(result.json()) == USER_KEYS
    assert await revision(world.engine) == before + 1
    (row,) = await audit_rows(world.engine)
    assert row["action"] == "user.role_changed"
    assert row["operator_account"] == f"api:{world.users['admin']}"
    assert row["target_user_id"] == str(world.users["contributor"])
    assert row["details"] == {"from_role": "contributor", "to_role": "portfolio_viewer"}
    denied = await post(contributor, "/api/v1/projects", {"name": "No"})
    assert (denied.status, denied.json()) == (403, FORBIDDEN)


# AC4 (AC-01): only the administrator role change confers Contributor rights
async def test_role_change_grants_contributor(app: FastAPI, world: World) -> None:
    viewer = await world.browser(app, "viewer")
    assert (await post(viewer, "/api/v1/projects", {"name": "No"})).status == 403
    result = await _patch_role(await world.browser(app, "admin"), world.users["viewer"],
                               "contributor")  # fmt: skip
    assert result.status == 200
    assert (await post(viewer, "/api/v1/projects", {"name": "Yes"})).status == 201


# AC4: the same role changes nothing: no revision increment and no audit row
async def test_same_role_changes_nothing(app: FastAPI, world: World) -> None:
    before = await revision(world.engine)
    result = await _patch_role(await world.browser(app, "admin"), world.users["owner"],
                               "contributor")  # fmt: skip
    assert (result.status, result.json()["role"]) == (200, "contributor")
    assert await revision(world.engine) == before
    assert await audit_rows(world.engine) == []


# AC4 (section 2.7 rule 9 P, deferred): the last enabled administrator cannot downgrade
# themselves. Nothing changes.
@pytest.mark.parametrize("role", ["contributor", "portfolio_viewer"])
async def test_last_administrator(app: FastAPI, world: World, role: str) -> None:
    before = await revision(world.engine)
    result = await _patch_role(await world.browser(app, "admin"), world.users["admin"], role)
    assert (result.status, result.json()) == (409, LAST_ADMINISTRATOR)
    assert result.header("content-type") == "application/problem+json"
    assert await role_of(world.engine, world.users["admin"]) == "service_administrator"
    assert (await revision(world.engine), await audit_rows(world.engine)) == (before, [])


# AC4: with a second enabled administrator, an administrator can downgrade themselves. The next
# request of the former administrator is denied.
async def test_self_downgrade_with_other_administrator(app: FastAPI, world: World) -> None:
    await _make_admin(world, "owner")
    admin = await world.browser(app, "admin")
    result = await _patch_role(admin, world.users["admin"], "contributor")
    assert (result.status, result.json()["role"]) == (200, "contributor")
    assert (await get(admin, "/api/v1/users")).status == 403


# AC4 adversarial: a suspended administrator does not count as enabled. Downgrading them leaves
# the enabled administrator, so it passes. The enabled one still cannot leave.
async def test_suspended_administrator_does_not_count(app: FastAPI, world: World) -> None:
    await _make_admin(world, "suspended")
    admin = await world.browser(app, "admin")
    result = await _patch_role(admin, world.users["suspended"], "contributor")
    assert result.status == 200
    await _make_admin(world, "suspended")
    result = await _patch_role(admin, world.users["admin"], "contributor")
    assert (result.status, result.json()) == (409, LAST_ADMINISTRATOR)


# AC4: an unknown user gives the 404 body. A bad role, an extra field and no body give 422.
async def test_role_change_errors(app: FastAPI, world: World) -> None:
    admin = await world.browser(app, "admin")
    missing = await _patch_role(admin, uuid.uuid7(), "contributor")
    assert (missing.status, missing.json()) == (404, NOT_FOUND)
    path = f"/api/v1/users/{world.users['owner']}"
    for body in ({"role": "root"}, {"role": "contributor", "name": "x"}, {}):
        assert (await send(admin, "PATCH", path, body)).status == 422, body
    assert await audit_rows(world.engine) == []


# AC5 (OPS-02, SES-01 item 8, AT-24 C part): suspension revokes the open sessions. The next
# request of the user gives 401. One revision increment and one audit row.
async def test_suspend(app: FastAPI, world: World) -> None:
    contributor = await world.browser(app, "contributor")
    before = await revision(world.engine)
    path = f"/api/v1/users/{world.users['contributor']}/suspend"
    result = await send(await world.browser(app, "admin"), "POST", path)
    assert result.status == 200, result.body
    assert result.json()["suspended"] is True
    assert (await contributor.me()).status == 401
    open_sessions = await value(
        world.engine,
        "SELECT count(*) FROM session WHERE user_id = :u AND revoked_at IS NULL",
        u=world.users["contributor"],
    )
    assert open_sessions == 0
    assert await revision(world.engine) == before + 1
    (row,) = await audit_rows(world.engine)
    assert (row["action"], row["details"]) == ("user.suspended", {"revoked_sessions": 1})


# AC5 (section 2.7 rule 9 C, AT-111 C part): administrator A suspends administrator B at once,
# also when B is the only other one. The last enabled administrator can suspend themselves.
async def test_suspend_administrators(app: FastAPI, world: World) -> None:
    await _make_admin(world, "owner")
    admin = await world.browser(app, "admin")
    owner_path = f"/api/v1/users/{world.users['owner']}/suspend"
    assert (await send(admin, "POST", owner_path)).status == 200
    self_path = f"/api/v1/users/{world.users['admin']}/suspend"
    result = await send(admin, "POST", self_path)
    assert (result.status, result.json()["suspended"]) == (200, True)
    assert (await admin.me()).status == 401
    enabled = await value(
        world.engine,
        "SELECT count(*) FROM \"user\" WHERE role = 'service_administrator' AND NOT suspended",
    )
    assert enabled == 0  # section 2.7 rule 10: the operator command restores access


# AC5: reactivation clears the suspension with one revision increment and one audit row. The
# revoked sessions stay revoked, so the user signs in again.
async def test_reactivate(app: FastAPI, world: World) -> None:
    admin = await world.browser(app, "admin")
    contributor = await world.browser(app, "contributor")
    base = f"/api/v1/users/{world.users['contributor']}"
    assert (await send(admin, "POST", f"{base}/suspend")).status == 200
    before = await revision(world.engine)
    result = await send(admin, "POST", f"{base}/reactivate")
    assert (result.status, result.json()["suspended"]) == (200, False)
    assert await revision(world.engine) == before + 1
    assert [row["action"] for row in await audit_rows(world.engine)] == [
        "user.suspended",
        "user.reactivated",
    ]
    assert (await contributor.me()).status == 401
    fresh = await world.browser(app, "contributor")
    assert (await fresh.me()).status == 200


# AC5: a suspension of a suspended user and a reactivation of an enabled user change nothing
@pytest.mark.parametrize(("name", "action"), [("suspended", "suspend"), ("owner", "reactivate")])
async def test_suspension_requests_that_change_nothing(
    app: FastAPI, world: World, name: str, action: str
) -> None:
    before = await revision(world.engine)
    path = f"/api/v1/users/{world.users[name]}/{action}"
    result = await send(await world.browser(app, "admin"), "POST", path)
    assert result.status == 200
    assert result.json()["suspended"] is (name == "suspended")
    assert (await revision(world.engine), await audit_rows(world.engine)) == (before, [])


# AC5: suspend and reactivate an unknown user give the 404 body
@pytest.mark.parametrize("action", ["suspend", "reactivate"])
async def test_suspension_unknown_user(app: FastAPI, world: World, action: str) -> None:
    path = f"/api/v1/users/{uuid.uuid7()}/{action}"
    result = await send(await world.browser(app, "admin"), "POST", path)
    assert (result.status, result.json()) == (404, NOT_FOUND)
