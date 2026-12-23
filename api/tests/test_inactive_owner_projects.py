"""The inactive-owner list -- packet 096 AC10 (I3-10, spec 065 section e).

C (ON-02, DEC-52.9): an administrator list of projects owned by suspended or role-ineligible
people, read-only. C (AC-04): an owner must be an enabled Contributor or administrator to use
owner powers. Owner transfer stays in Increment 4.

Fixture: the owner owns every fixture project. `suspended` is a suspended Contributor.
`outsider` is an enabled Portfolio viewer.
"""

from __future__ import annotations

import uuid

from fastapi import FastAPI

from access_support import World, get, run
from detail_support import INTRANET, OLD_PILOT, PRIVATE, RESEARCH

PATH = "/api/v1/admin/inactive-owner-projects"
ITEM_KEYS = {"id", "display_id", "name", "lifecycle_status", "archived", "owner", "owner_state"}


async def _own(world: World, project: uuid.UUID, name: str) -> None:
    await run(
        world.engine,
        "UPDATE project SET owner_id = :u WHERE id = :p",
        u=world.users[name],
        p=project,
    )


async def test_on02_list_names_suspended_and_viewer_owners(app: FastAPI, world: World) -> None:
    await _own(world, INTRANET, "suspended")
    await _own(world, RESEARCH, "outsider")
    await _own(world, OLD_PILOT, "suspended")  # an archived or closed project is listed too
    browser = await world.browser(app, "admin")
    result = await get(browser, PATH, "limit=200")
    assert result.status == 200, result.body
    body = result.json()
    states = {item["id"]: item["owner_state"] for item in body["items"]}
    assert states == {
        str(INTRANET): "suspended",
        str(RESEARCH): "not_contributor",
        str(OLD_PILOT): "suspended",
    }
    assert body["total"] == 3
    assert body["next_cursor"] is None
    for item in body["items"]:
        assert set(item) == ITEM_KEYS
        assert item["display_id"].startswith("P-")
    owners = {item["owner"]["id"] for item in body["items"]}
    assert owners == {str(world.users["suspended"]), str(world.users["outsider"])}


async def test_on02_list_excludes_enabled_contributor_owners(app: FastAPI, world: World) -> None:
    await _own(world, PRIVATE, "admin")  # an administrator owner is eligible (AC-04)
    browser = await world.browser(app, "admin")
    assert (await get(browser, PATH, "")).json() == {"items": [], "total": 0, "next_cursor": None}


async def test_on02_list_follows_a_suspension(app: FastAPI, world: World) -> None:
    """The list reads the current state: suspending the owner lists every owned project."""
    browser = await world.browser(app, "admin")
    await run(
        world.engine, 'UPDATE "user" SET suspended = true WHERE id = :u', u=world.users["owner"]
    )
    body = (await get(browser, PATH, "limit=200")).json()
    assert {item["owner_state"] for item in body["items"]} == {"suspended"}
    assert body["total"] >= 3


async def test_on02_list_pages_with_cursor(app: FastAPI, world: World) -> None:
    for project in (INTRANET, RESEARCH, PRIVATE):
        await _own(world, project, "suspended")
    browser = await world.browser(app, "admin")
    first = (await get(browser, PATH, "limit=2")).json()
    assert len(first["items"]) == 2 and first["total"] == 3
    second = (await get(browser, PATH, f"limit=2&cursor={first['next_cursor']}")).json()
    assert len(second["items"]) == 1 and second["next_cursor"] is None
    ids = [item["id"] for item in first["items"] + second["items"]]
    assert ids == sorted(ids) and len(set(ids)) == 3


async def test_on02_list_for_administrators_only(app: FastAPI, world: World) -> None:
    await _own(world, INTRANET, "suspended")
    for name in ("owner", "contributor", "viewer"):
        browser = await world.browser(app, name)
        assert (await get(browser, PATH, "")).status == 403


async def test_on02_list_refuses_a_foreign_cursor(app: FastAPI, world: World) -> None:
    """Adversarial: a cursor of another list is refused with 400."""
    browser = await world.browser(app, "admin")
    teams = (await get(browser, "/api/v1/users", "limit=1")).json()
    assert teams["next_cursor"] is not None
    assert (await get(browser, PATH, f"cursor={teams['next_cursor']}")).status == 400
    assert (await get(browser, PATH, "cursor=not-a-cursor")).status == 400
