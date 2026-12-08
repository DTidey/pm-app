"""My tasks -- packet 024 AC7 to AC10.

MY-01 (C): stored assignees with current task access, the default of unarchived To Do, In
Progress and Blocked work whose parent is not archived, state, team, project and work-origin
filters, explicit Done inclusion, each task once. AC-21 (C): Contributors and administrators,
every row, label and count with current task access. AT-16 (C part), AT-11 (C part), AT-37 (C
part).
"""

from __future__ import annotations

import base64
import json
import uuid
from typing import Any

import pytest
from fastapi import FastAPI

from access_support import World, run
from detail_support import DATA, INTRANET, LEGACY, OLD_PILOT, PLATFORM, PRIVATE, RESEARCH
from filter_support import (
    MY_PAGE_KEYS,
    MY_TASK_KEYS,
    OPTION_KEYS,
    assign_rows,
    my_options,
    my_tasks,
    my_titles,
    new_card,
    set_state,
)
from identity_support import Browser
from pm.common.problems import INVALID_CURSOR
from task_support import FORBIDDEN, INVALID_REFERENCE, insert_task

UNAUTHENTICATED = {"type": "unauthenticated", "title": "Sign-in required.", "status": 401}


async def _setup(app: FastAPI, world: World) -> dict[str, dict[str, Any]]:
    """Tasks assigned to the Contributor, created by the owner:
    To Do, Doing (In Progress), Stuck (Blocked) and Finished (Done) in Intranet refresh (Platform),
    Research (Research pipeline, restricted with a Platform grant, team Data), Ops (operational,
    Platform), and Other (Intranet refresh, assigned to the owner only)."""
    owner = await world.browser(app, "owner")
    cards = {
        "To Do": await new_card(owner, PLATFORM, INTRANET, "To Do"),
        "Doing": await new_card(owner, PLATFORM, INTRANET, "Doing"),
        "Stuck": await new_card(owner, PLATFORM, INTRANET, "Stuck"),
        "Finished": await new_card(owner, PLATFORM, INTRANET, "Finished"),
        "Research": await new_card(owner, DATA, RESEARCH, "Research"),
        "Ops": await new_card(owner, PLATFORM, None, "Ops"),
        "Other": await new_card(owner, PLATFORM, INTRANET, "Other"),
    }
    await set_state(world.engine, cards["Doing"]["id"], "in_progress")
    await set_state(world.engine, cards["Stuck"]["id"], "blocked")
    await set_state(world.engine, cards["Finished"]["id"], "done")
    for title, card in cards.items():
        if title != "Other":
            await assign_rows(world, card["id"], "contributor")
    await assign_rows(world, cards["Other"]["id"], "owner")
    return cards


async def _titles(browser: Browser, query: str = "") -> list[str]:
    result = await my_tasks(browser, query)
    assert result.status == 200, result.body
    return sorted(my_titles(result.json()))


# AC7 (MY-01): the default lists unarchived open tasks of the actor. Done comes only when named
async def test_default_and_done(app: FastAPI, world: World) -> None:
    await _setup(app, world)
    contributor = await world.browser(app, "contributor")
    result = await my_tasks(contributor)
    body = result.json()
    assert set(body) == MY_PAGE_KEYS
    assert all(set(item) == MY_TASK_KEYS for item in body["items"])
    assert sorted(my_titles(body)) == ["Doing", "Ops", "Research", "Stuck", "To Do"]
    assert body["total"] == 5
    assert await _titles(contributor, "state=done") == ["Finished"]
    every = "state=todo&state=in_progress&state=blocked&state=done"
    assert await _titles(contributor, every) == [
        "Doing", "Finished", "Ops", "Research", "Stuck", "To Do",
    ]  # fmt: skip
    assert await _titles(contributor, "state=blocked&state=in_progress") == ["Doing", "Stuck"]


# AC7: the rows hold the display ID, the team and the project or null, newest task first
async def test_row_content_and_order(app: FastAPI, world: World) -> None:
    cards = await _setup(app, world)
    contributor = await world.browser(app, "contributor")
    items = (await my_tasks(contributor)).json()["items"]
    numbers = [int(item["display_id"].removeprefix("T-")) for item in items]
    assert numbers == sorted(numbers, reverse=True)
    ops = next(item for item in items if item["title"] == "Ops")
    assert ops["project"] is None
    assert ops["team"] == {"id": str(PLATFORM), "name": "Platform"}
    research = next(item for item in items if item["title"] == "Research")
    assert research["project"]["name"] == "Research pipeline"
    assert research["project"]["display_id"].startswith("P-")
    assert research["id"] == cards["Research"]["id"]
    assert research["status"] == "todo"


# AC7 (MY-01): archived tasks and tasks of an archived project stay out
async def test_archive_excluded(app: FastAPI, world: World) -> None:
    cards = await _setup(app, world)
    await run(world.engine, "UPDATE task SET archived = true WHERE id = :id",
              id=uuid.UUID(cards["Stuck"]["id"]))  # fmt: skip
    old = await insert_task(
        world.engine, PLATFORM, OLD_PILOT, title="Old", created_by=world.users["admin"]
    )
    await assign_rows(world, old, "contributor")
    contributor = await world.browser(app, "contributor")
    every = "state=todo&state=in_progress&state=blocked&state=done"
    titles = await _titles(contributor, every)
    assert "Stuck" not in titles
    assert "Old" not in titles


# AC7 (AT-11): a task with three assignees is one row and counts once
async def test_each_task_once(app: FastAPI, world: World) -> None:
    cards = await _setup(app, world)
    await assign_rows(world, cards["To Do"]["id"], "owner", "admin")
    contributor = await world.browser(app, "contributor")
    body = (await my_tasks(contributor)).json()
    assert my_titles(body).count("To Do") == 1
    assert body["total"] == 5


# AC8 (MY-01): team, project and origin filters, OR within one field and AND across fields
async def test_filters(app: FastAPI, world: World) -> None:
    await _setup(app, world)
    contributor = await world.browser(app, "contributor")
    assert await _titles(contributor, f"team={DATA}") == ["Research"]
    both = f"team={DATA}&team={PLATFORM}"
    assert await _titles(contributor, both) == ["Doing", "Ops", "Research", "Stuck", "To Do"]
    assert await _titles(contributor, f"project={RESEARCH}") == ["Research"]
    # a project filter excludes operational work
    projects = f"project={RESEARCH}&project={INTRANET}"
    assert await _titles(contributor, projects) == ["Doing", "Research", "Stuck", "To Do"]
    assert await _titles(contributor, "origin=operational") == ["Ops"]
    assert await _titles(contributor, "origin=project") == ["Doing", "Research", "Stuck", "To Do"]
    assert len(await _titles(contributor, "origin=project&origin=operational")) == 5
    assert await _titles(contributor, f"team={PLATFORM}&origin=project&state=todo") == ["To Do"]
    assert await _titles(contributor, f"project={RESEARCH}&origin=operational") == []


# AC8: a hidden or missing team or project gives one 422 answer
async def test_references_refused(app: FastAPI, world: World) -> None:
    await _setup(app, world)
    contributor = await world.browser(app, "contributor")
    for query in (
        f"team={LEGACY}",
        f"team={uuid.uuid7()}",
        f"project={PRIVATE}",
        f"project={uuid.uuid7()}",
        f"project={INTRANET}&project={PRIVATE}",
    ):
        result = await my_tasks(contributor, query)
        assert (result.status, result.json()) == (422, INVALID_REFERENCE), query
    admin = await world.browser(app, "admin")
    assert (await my_tasks(admin, f"team={LEGACY}&project={PRIVATE}")).status == 200


@pytest.mark.parametrize(
    "query",
    ["state=archived", "origin=team", "team=x", "project=x", "limit=0", "limit=201"],
)
async def test_bad_values(app: FastAPI, world: World, query: str) -> None:
    contributor = await world.browser(app, "contributor")
    assert (await my_tasks(contributor, query)).status == 422


# AC8 (AT-37): paging gives each row once, and the total stays complete
async def test_paging(app: FastAPI, world: World) -> None:
    await _setup(app, world)
    contributor = await world.browser(app, "contributor")
    whole = (await my_tasks(contributor)).json()
    seen: list[str] = []
    cursor = None
    while True:
        query = "limit=2" + (f"&cursor={cursor}" if cursor else "")
        page = (await my_tasks(contributor, query)).json()
        assert page["total"] == 5
        seen += [item["id"] for item in page["items"]]
        cursor = page["next_cursor"]
        if cursor is None:
            break
    assert seen == [item["id"] for item in whole["items"]]


def _forged(context: str, key: list[Any]) -> str:
    raw = json.dumps({"c": context, "k": key}).encode()
    return base64.urlsafe_b64encode(raw).decode().rstrip("=")


# AC8 adversarial: a cursor of another filter and a forged key give 400, never a database error
async def test_cursor_rules(app: FastAPI, world: World) -> None:
    await _setup(app, world)
    contributor = await world.browser(app, "contributor")
    cursor = (await my_tasks(contributor, "limit=2")).json()["next_cursor"]
    for query in (
        f"state=done&cursor={cursor}",
        f"origin=project&cursor={cursor}",
        f"team={PLATFORM}&cursor={cursor}",
        "cursor=not-a-cursor",
        f"cursor={_forged('my-tasks:x', [5])}",
    ):
        result = await my_tasks(contributor, f"limit=2&{query}")
        assert (result.status, result.json()) == (400, INVALID_CURSOR), query
    context = json.loads(base64.urlsafe_b64decode(cursor + "=" * (-len(cursor) % 4)))["c"]
    for key in ([2**63], [0], [1.5], [True], ["5"], [], [1, 2]):
        result = await my_tasks(contributor, f"cursor={_forged(context, key)}")
        assert (result.status, result.json()) == (400, INVALID_CURSOR), key


# AC9 (AC-04, AT-16): an assignment without project access, an operational task of another team
# and another person's task never show in the rows, the total or the options
async def test_scope(app: FastAPI, world: World) -> None:
    cards = await _setup(app, world)
    admin_id = world.users["admin"]
    hidden = await insert_task(world.engine, PLATFORM, PRIVATE, title="Hidden", created_by=admin_id)
    foreign = await insert_task(world.engine, DATA, None, title="Foreign ops", created_by=admin_id)
    await assign_rows(world, hidden, "contributor")
    await assign_rows(world, foreign, "contributor")
    contributor = await world.browser(app, "contributor")
    every = "state=todo&state=in_progress&state=blocked&state=done"
    body = (await my_tasks(contributor, every)).json()
    assert "Hidden" not in my_titles(body)
    assert "Foreign ops" not in my_titles(body)
    assert "Other" not in my_titles(body)
    assert body["total"] == 6
    options = (await my_options(contributor)).json()
    assert [project["name"] for project in options["projects"]] == [
        "Intranet refresh",
        "Research pipeline",
    ]
    assert [team["name"] for team in options["teams"]] == ["Data", "Platform"]
    # the administrator reads every task, so the same assignments show for an administrator
    await assign_rows(world, hidden, "admin")
    await assign_rows(world, cards["Ops"]["id"], "admin")
    admin = await world.browser(app, "admin")
    assert await _titles(admin) == ["Hidden", "Ops"]


# AC9 (AC-04): a person who loses the grant of a restricted project loses its rows at once
async def test_lost_access(app: FastAPI, world: World) -> None:
    await _setup(app, world)
    contributor = await world.browser(app, "contributor")
    assert "Research" in await _titles(contributor)
    await run(world.engine, "DELETE FROM team_membership WHERE team_id = :t AND user_id = :u",
              t=PLATFORM, u=world.users["contributor"])  # fmt: skip
    titles = await _titles(contributor)
    assert "Research" not in titles
    assert "Ops" not in titles  # the operational task of Platform needs membership (AC-17)
    options = (await my_options(contributor)).json()
    assert [project["name"] for project in options["projects"]] == ["Intranet refresh"]


# AC7 (MY-01): the options are the teams and projects of the actor's rows in every state
async def test_options(app: FastAPI, world: World) -> None:
    await _setup(app, world)
    owner = await world.browser(app, "owner")
    body = (await my_options(owner)).json()
    assert set(body) == OPTION_KEYS
    assert body["teams"] == [{"id": str(PLATFORM), "name": "Platform"}]
    assert [project["name"] for project in body["projects"]] == ["Intranet refresh"]
    assert set(body["projects"][0]) == {"id", "display_id", "name"}
    stranger = await world.browser(app, "stranger")
    assert (await my_options(stranger)).json() == {"teams": [], "projects": []}
    assert (await my_tasks(stranger)).json() == {"items": [], "total": 0, "next_cursor": None}


# AC9 (AC-21, AC-02): a Portfolio viewer gets 403, and no session gives 401, on both routes
@pytest.mark.parametrize("name", ["viewer", "outsider"])
async def test_viewer_forbidden(app: FastAPI, world: World, name: str) -> None:
    viewer = await world.browser(app, name)
    for result in (
        await my_tasks(viewer),
        await my_options(viewer),
        await my_tasks(viewer, "state=done"),
    ):
        assert (result.status, result.json()) == (403, FORBIDDEN)


async def test_anonymous(app: FastAPI) -> None:
    anonymous = Browser(app)
    for result in (await my_tasks(anonymous), await my_options(anonymous)):
        assert (result.status, result.json()) == (401, UNAUTHENTICATED)


# AC10 (DEC-19, DEC-29.5): the routes are in OpenAPI with their answers, and no answer is stored
async def test_openapi_and_no_store(app: FastAPI, world: World) -> None:
    paths = app.openapi()["paths"]
    assert set(paths["/api/v1/my-tasks"]["get"]["responses"]) >= {"200", "400", "401", "403", "422"}
    assert set(paths["/api/v1/my-tasks/filter-options"]["get"]["responses"]) >= {
        "200",
        "401",
        "403",
    }
    board_people = paths["/api/v1/projects/{project_id}/board/people"]["get"]["responses"]
    assert set(board_people) >= {"200", "400", "401", "403", "404"}
    board_params = {
        p["name"] for p in paths["/api/v1/projects/{project_id}/board"]["get"]["parameters"]
    }
    assert board_params >= {"q", "assignment", "assignee", "team"}
    contributor = await world.browser(app, "contributor")
    for result in (await my_tasks(contributor), await my_options(contributor)):
        assert result.header("cache-control") == "no-store"


# Review round 2 (AC8, AC14, POL-01): the options pass the same selectors as the reference check.
# A readable assigned task of a team that is retired later does not offer that team to a
# Contributor, who cannot select it. An administrator sees retired teams, so the team stays.
async def test_options_leave_out_a_retired_team(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    card = await new_card(owner, DATA, INTRANET, "Old data work")
    await set_state(world.engine, card["id"], "done")
    await assign_rows(world, card["id"], "contributor", "admin")
    await run(world.engine, "UPDATE team SET retired = true WHERE id = :t", t=DATA)
    contributor = await world.browser(app, "contributor")
    assert await _titles(contributor, "state=done") == ["Old data work"]
    options = (await my_options(contributor)).json()
    assert [team["name"] for team in options["teams"]] == []
    assert [project["name"] for project in options["projects"]] == ["Intranet refresh"]
    for team in options["teams"]:
        assert (await my_tasks(contributor, f"team={team['id']}")).status == 200
    result = await my_tasks(contributor, f"team={DATA}")
    assert (result.status, result.json()) == (422, INVALID_REFERENCE)
    admin = await world.browser(app, "admin")
    admin_teams = [team["name"] for team in (await my_options(admin)).json()["teams"]]
    assert admin_teams == ["Data"]
    assert (await my_tasks(admin, f"team={DATA}&state=done")).status == 200


# Final round (AC8): no `state` and an explicit selection of the default states are one filter, in
# any order, so a cursor continues across the two forms. Another effective filter still gives 400.
async def test_cursor_across_default_state_forms(app: FastAPI, world: World) -> None:
    await _setup(app, world)
    contributor = await world.browser(app, "contributor")
    whole = [item["id"] for item in (await my_tasks(contributor)).json()["items"]]
    explicit = "state=todo&state=in_progress&state=blocked"
    reversed_order = "state=blocked&state=in_progress&state=todo&state=todo"
    for first, then in (("", explicit), (explicit, ""), (reversed_order, explicit)):
        page = (await my_tasks(contributor, f"{first}&limit=2")).json()
        rest = await my_tasks(contributor, f"{then}&limit=10&cursor={page['next_cursor']}")
        assert rest.status == 200, (first, then, rest.body)
        seen = [item["id"] for item in page["items"]] + [i["id"] for i in rest.json()["items"]]
        assert seen == whole
    page = (await my_tasks(contributor, "limit=2")).json()
    for other in (f"{explicit}&state=done", "state=todo&state=in_progress"):
        result = await my_tasks(contributor, f"{other}&cursor={page['next_cursor']}")
        assert (result.status, result.json()) == (400, INVALID_CURSOR), other


# Final round (AC8): both work origins are the same filter as no `origin`, in any order, so a
# cursor continues across the forms. One origin is another effective filter and still gives 400.
async def test_cursor_across_origin_forms(app: FastAPI, world: World) -> None:
    await _setup(app, world)
    contributor = await world.browser(app, "contributor")
    whole = [item["id"] for item in (await my_tasks(contributor)).json()["items"]]
    both = "origin=project&origin=operational"
    reversed_order = "origin=operational&origin=project"
    for first, then in (("", both), (both, ""), (reversed_order, "")):
        page = (await my_tasks(contributor, f"{first}&limit=2")).json()
        rest = await my_tasks(contributor, f"{then}&limit=10&cursor={page['next_cursor']}")
        assert rest.status == 200, (first, then, rest.body)
        seen = [item["id"] for item in page["items"]] + [i["id"] for i in rest.json()["items"]]
        assert seen == whole
    page = (await my_tasks(contributor, f"{both}&limit=2")).json()
    for other in ("origin=project", "origin=operational"):
        result = await my_tasks(contributor, f"{other}&cursor={page['next_cursor']}")
        assert (result.status, result.json()) == (400, INVALID_CURSOR), other
