"""The project-link options route -- packet 043 AC14 and the AT-105 second case (API part).

KX-07 (C): "Only display project-link controls to an actor who can perform that operation."
`GET /api/v1/tasks/{task_id}/project-link-options` lists the choices that the write allows, each
with the people who read the task there (03-access-control section 2.1).
"""

from __future__ import annotations

from typing import Any

import pytest
from fastapi import FastAPI

from access_support import World, run
from detail_support import (
    BOARD_PACK,
    DATA,
    FINANCE,
    INTRANET,
    LEGACY,
    PLATFORM,
    PRIVATE,
    RESEARCH,
    new_task,
)
from link_support import (
    DESTINATION_KEYS,
    OPTION_KEYS,
    is_not_found,
    link,
    operational_task,
    options,
)
from task_support import create_project, insert_task


def _names(body: dict[str, Any]) -> list[str]:
    return [item["project"]["name"] for item in body["destinations"]]


def _by_name(body: dict[str, Any], name: str) -> dict[str, Any]:
    found: list[dict[str, Any]] = [
        item for item in body["destinations"] if item["project"]["name"] == name
    ]
    (only,) = found
    return only


# AC14: an owner of three open projects on an operational task of their team. No detachment
# (the task has no project). Each destination has its audience.
async def test_owner_on_operational_task(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    created = await operational_task(owner)
    result = await options(owner, created["id"])
    assert result.status == 200, result.body
    body = result.json()
    assert set(body) == OPTION_KEYS
    assert body["team"] == {"id": str(PLATFORM), "name": "Platform"}
    assert body["detach"] is False
    assert _names(body) == ["Intranet refresh", "Private budget", "Research pipeline"]
    assert body["total"] == 3
    for item in body["destinations"]:
        assert set(item) == DESTINATION_KEYS
        assert item["owner"] == {"id": str(world.users["owner"]), "name": "Owner"}
    intranet = _by_name(body, "Intranet refresh")
    assert (intranet["visibility"], intranet["people"], intranet["teams"]) == (
        "organisation",
        [],
        [],
    )
    research = _by_name(body, "Research pipeline")
    assert research["visibility"] == "restricted"
    assert research["teams"] == [{"id": str(PLATFORM), "name": "Platform"}]
    assert _by_name(body, "Intranet refresh")["project"]["display_id"].startswith("P-")


# AC14 and AT-105 (second case, API part): an owner of both projects on a task of restricted
# Private budget. Organisation-visible Intranet is a choice, and so is a detachment.
async def test_restricted_to_organisation_choice(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    created = await new_task(owner, project=PRIVATE, title="Private")
    body = (await options(owner, created["id"])).json()
    assert body["detach"] is True
    assert _names(body) == ["Intranet refresh", "Research pipeline"]
    assert _by_name(body, "Intranet refresh")["visibility"] == "organisation"


# AC14: an administrator sees every Open project except the current one. The audience counts
# only people who read tasks (no Portfolio viewer, AC-02) and teams that are not retired.
async def test_administrator_choices(app: FastAPI, world: World) -> None:
    admin = await world.browser(app, "admin")
    created = await new_task(admin, team=DATA)
    await run(
        world.engine,
        "INSERT INTO project_access_grant (id, project_id, user_id, created_by)"
        " VALUES (gen_random_uuid(), :p, :u, :u)",
        p=FINANCE,
        u=world.users["contributor"],
    )
    body = (await options(admin, created["id"])).json()
    assert body["detach"] is True
    assert _names(body) == ["Board pack", "Finance review", "Private budget", "Research pipeline"]
    finance = _by_name(body, "Finance review")
    assert finance["people"] == [{"id": str(world.users["contributor"]), "name": "Contributor"}]
    assert finance["teams"] == []  # Legacy is retired
    assert _by_name(body, "Board pack")["teams"] == [{"id": str(DATA), "name": "Data"}]
    assert [item["project"]["id"] for item in body["destinations"]] == [
        str(BOARD_PACK),
        str(FINANCE),
        str(PRIVATE),
        str(RESEARCH),
    ]


# AC14: a reader with no authority gets no choices. The owner is not a member of Data, so a
# Data task in Intranet has destinations but no detachment (AC-17).
async def test_no_authority_no_choices(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    contributor = await world.browser(app, "contributor")
    created = await new_task(owner)
    body = (await options(contributor, created["id"])).json()
    assert (body["detach"], body["destinations"], body["total"]) == (False, [], 0)
    data_task = await new_task(owner, team=DATA, title="Data")
    data_body = (await options(owner, data_task["id"])).json()
    assert data_body["detach"] is False
    assert _names(data_body) == ["Private budget", "Research pipeline"]


# AC14: a task that the actor cannot read gets the missing-task answer. Portfolio viewers read
# no task.
async def test_unreadable_task(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    created = await new_task(owner, project=PRIVATE)
    for name in ("contributor", "viewer", "stranger"):
        assert is_not_found(await options(await world.browser(app, name), created["id"]))
    missing = await options(owner, "019ae4c0-0000-7000-8000-00000000ffff")
    assert is_not_found(missing)


# AC14 adversarial: an archived task, and Closed or archived projects, give no choices
async def test_lifecycle_limits_choices(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    created = await new_task(owner)
    await run(
        world.engine, "UPDATE project SET lifecycle_status = 'completed' WHERE id = :p", p=RESEARCH
    )
    await run(world.engine, "UPDATE project SET archived = true WHERE id = :p", p=PRIVATE)
    body = (await options(owner, created["id"])).json()
    assert (body["detach"], body["destinations"]) == (True, [])
    await run(world.engine, "UPDATE task SET archived = true WHERE id = :t", t=created["id"])
    archived = (await options(owner, created["id"])).json()
    assert (archived["detach"], archived["destinations"]) == (False, [])


# AC14 adversarial (round 2, finding 8): every offered destination and the detachment work
# through the write, for the owner and for an administrator. The choices follow the new scope.
@pytest.mark.parametrize("actor", ["owner", "admin"])
async def test_every_offered_choice_works(app: FastAPI, world: World, actor: str) -> None:
    browser = await world.browser(app, actor)
    created = await operational_task(browser)
    offered = [
        item["project"]["id"]
        for item in (await options(browser, created["id"])).json()["destinations"]
    ]
    assert offered
    revision = 1
    for project in offered:
        result = await link(browser, created["id"], project, if_match=revision)
        assert result.status == 200, (project, result.body)
        revision = result.json()["detail_revision"]
        after = (await options(browser, created["id"])).json()
        assert after["detach"] is True
        assert project not in [item["project"]["id"] for item in after["destinations"]]
    assert (await link(browser, created["id"], None, if_match=revision)).status == 200
    assert str(INTRANET) in offered


# AC14 (round 2, finding 3): an administrator moves a task to a restricted project whose owner
# reads no task: suspended, or a Portfolio viewer. The audience leaves the owner out, and a
# suspended named grantee too.
@pytest.mark.parametrize("change", ["suspended = true", "role = 'portfolio_viewer'"])
async def test_owner_who_reads_no_task(app: FastAPI, world: World, change: str) -> None:
    admin = await world.browser(app, "admin")
    owner = await world.browser(app, "owner")
    restricted = await create_project(owner, "Owned", visibility="restricted")
    await run(
        world.engine,
        "INSERT INTO project_access_grant (id, project_id, user_id, created_by)"
        " VALUES (gen_random_uuid(), :p, :u, :u)",
        p=restricted["id"],
        u=world.users["suspended"],
    )
    sql = f'UPDATE "user" SET {change} WHERE id = :u'  # nosec B608 - test constants
    await run(world.engine, sql, u=world.users["owner"])
    created = await new_task(admin, team=DATA)
    owned = _by_name((await options(admin, created["id"])).json(), "Owned")
    assert (owned["owner"], owned["people"], owned["teams"]) == (None, [], [])


# AC14 (round 2, finding 3): an administrator detaches a Done task of the retired team Legacy.
# Membership of a retired team gives no access (DEC-32.1), so the operational audience names no
# team: only administrators read the task.
async def test_detach_task_of_retired_team(app: FastAPI, world: World) -> None:
    admin = await world.browser(app, "admin")
    task_id = await insert_task(
        world.engine,
        LEGACY,
        FINANCE,
        title="Legacy done",
        state="done",
        created_by=world.users["admin"],
    )
    body = (await options(admin, task_id)).json()
    assert (body["detach"], body["team"]) == (True, None)
    assert (await link(admin, task_id, None)).status == 200
