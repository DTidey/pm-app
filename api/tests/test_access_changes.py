"""Access changes apply at the next request -- packet 008 AC9.

AC-04 (C part), D-02 (C / P), AT-15 (P part), AT-24 (P part), AT-39 (C / P part). There are no
write endpoints yet, so the tests change the rows directly with the owner role.
"""

from __future__ import annotations

from fastapi import FastAPI

from access_support import World, get, names, run
from pm.operator.access_fixture import project_id, team_id

BOARD_PACK = project_id("Board pack")


# AC9 (AT-15 P part, D-02 P): two routes, remove one, access stays. Remove the last, 404.
async def test_removing_routes(app: FastAPI, world: World) -> None:
    viewer = world.users["viewer"]
    await run(
        world.engine,
        "INSERT INTO project_access_grant (id, project_id, user_id, created_by)"
        " VALUES (gen_random_uuid(), :p, :u, :u)",
        p=BOARD_PACK,
        u=viewer,
    )
    browser = await world.browser(app, "viewer")
    path = f"/api/v1/projects/{BOARD_PACK}"
    assert (await get(browser, path)).status == 200
    await run(
        world.engine,
        "DELETE FROM team_membership WHERE user_id = :u AND team_id = :t",
        u=viewer,
        t=team_id("Data"),
    )
    assert (await get(browser, path)).status == 200  # the named grant remains
    await run(
        world.engine,
        "DELETE FROM project_access_grant WHERE project_id = :p AND user_id = :u",
        p=BOARD_PACK,
        u=viewer,
    )
    assert (await get(browser, path)).status == 404
    assert "Board pack" not in names((await get(browser, "/api/v1/projects")).json())


# AC9 (AT-24 P part): a new grant applies at the next request
async def test_new_grant_applies_next_request(app: FastAPI, world: World) -> None:
    browser = await world.browser(app, "stranger")
    assert (await get(browser, f"/api/v1/projects/{BOARD_PACK}")).status == 404
    await run(
        world.engine,
        "INSERT INTO project_access_grant (id, project_id, user_id, created_by)"
        " VALUES (gen_random_uuid(), :p, :u, :u)",
        p=BOARD_PACK,
        u=world.users["stranger"],
    )
    assert (await get(browser, f"/api/v1/projects/{BOARD_PACK}")).status == 200


# AC9: retiring a team removes the access of its grant at the next request
async def test_team_retirement_applies_next_request(app: FastAPI, world: World) -> None:
    browser = await world.browser(app, "contributor")
    path = f"/api/v1/projects/{project_id('Research pipeline')}"
    assert (await get(browser, path)).status == 200
    await run(world.engine, "UPDATE team SET retired = true WHERE id = :t", t=team_id("Platform"))
    assert (await get(browser, path)).status == 404


# AC9 (AT-39 P part), packet 009 AC5: a downgrade to Portfolio viewer gives the viewer team
# schema at the next request
async def test_downgrade_applies_next_request(app: FastAPI, world: World) -> None:
    browser = await world.browser(app, "contributor")
    path = f"/api/v1/teams/{team_id('Platform')}"
    assert "description" in (await get(browser, path)).json()
    await run(
        world.engine,
        "UPDATE \"user\" SET role = 'portfolio_viewer' WHERE id = :u",
        u=world.users["contributor"],
    )
    assert set((await get(browser, path)).json()) == {"id", "name", "retired"}
    items = (await get(browser, "/api/v1/teams")).json()["items"]
    assert all("description" not in item for item in items)


# Packet 009 AC6: retiring a team removes it from a viewer's list and detail at the next request
async def test_team_retirement_hides_team_from_viewer(app: FastAPI, world: World) -> None:
    browser = await world.browser(app, "viewer")
    path = f"/api/v1/teams/{team_id('Data')}"
    assert (await get(browser, path)).status == 200
    await run(world.engine, "UPDATE team SET retired = true WHERE id = :t", t=team_id("Data"))
    assert (await get(browser, path)).status == 404
    page = (await get(browser, "/api/v1/teams")).json()
    assert (page["total"], [item["name"] for item in page["items"]]) == (1, ["Platform"])
    # Board pack was open only through the Data grant.
    assert (await get(browser, f"/api/v1/projects/{project_id('Board pack')}")).status == 404


# AC9 (AC-04 C, OPS-02): suspension ends the session, so the next request gets 401
async def test_suspension_applies_next_request(app: FastAPI, world: World) -> None:
    browser = await world.browser(app, "owner")
    assert (await get(browser, "/api/v1/projects")).status == 200
    await run(
        world.engine, 'UPDATE "user" SET suspended = true WHERE id = :u', u=world.users["owner"]
    )
    assert (await get(browser, "/api/v1/projects")).status == 401


# AC9: changing a project to organisation-visible opens it to everyone at the next request
async def test_visibility_change_applies_next_request(app: FastAPI, world: World) -> None:
    browser = await world.browser(app, "outsider")
    path = f"/api/v1/projects/{project_id('Private budget')}"
    assert (await get(browser, path)).status == 404
    await run(
        world.engine,
        "UPDATE project SET visibility = 'organisation' WHERE id = :p",
        p=project_id("Private budget"),
    )
    assert (await get(browser, path)).status == 200
