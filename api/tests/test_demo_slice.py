"""The demo slice end to end -- packet 012 AC11, AC12 and AC14.

06-delivery-and-acceptance, section 2.4 (C) without its live part: create a project, create a
task with a responsible team, show the project board, change the status, reload and see the
change. AT-01, AT-06, AT-13 (C). ARCHITECTURE.md 5.3: ranks never leave the server. DEC-19,
DEC-29.5, SES-01 item 4.
"""

from __future__ import annotations

import json
import uuid

import pytest
from fastapi import FastAPI

import fake_issuer
from access_support import World, get, value
from asgi_client import Result
from identity_support import USER_MARKER, Browser
from pm.auth.cookies import SESSION_COOKIE
from pm.auth.tokens import csrf_token
from pm.operator.access_fixture import team_id
from task_support import (
    BOARD_KEYS,
    CARD_KEYS,
    COLUMN_KEYS,
    COLUMN_PAGE_KEYS,
    TASK_KEYS,
    board,
    column,
    create_project,
    create_task,
    move,
    post,
    titles,
)

PLATFORM = team_id("Platform")


# AC11 (section 2.4): the whole slice. The final board read is a new request in a new browser
# session, so the state comes from the database.
async def test_reload_shows_saved_state(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    project = await create_project(owner, "Demo launch")
    task = (await create_task(owner, PLATFORM, project["id"], "Write the brief")).json()
    first = (await board(owner, project["id"])).json()
    assert titles(first, "todo") == ["Write the brief"]
    moved = await move(owner, column(first, "todo")["items"][0], "blocked")
    assert moved.status == 200
    reloaded = (await board(await world.browser(app, "contributor"), project["id"])).json()
    assert titles(reloaded, "todo") == []
    (card,) = column(reloaded, "blocked")["items"]
    assert (card["id"], card["status"], card["workflow_revision"]) == (task["id"], "blocked", 2)
    assert card.pop("card_values") == []  # packet 102: only board cards carry card values
    assert card == moved.json()
    listed = (await get(owner, "/api/v1/projects")).json()
    (item,) = [p for p in listed["items"] if p["id"] == project["id"]]
    assert item["task_counts"] == {"todo": 0, "in_progress": 0, "blocked": 1, "done": 0}


def _keys(value: object) -> set[str]:
    if isinstance(value, dict):
        return set(value) | {k for child in value.values() for k in _keys(child)}
    if isinstance(value, list):
        return {k for child in value for k in _keys(child)}
    return set()


# AC12 (ARCHITECTURE.md 5.3): no response of the slice holds a rank key or a rank value. The
# cards and tasks have exactly their schema keys.
async def test_no_rank_in_any_response(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    project = await create_project(owner, "Ranks")
    created = await create_task(owner, PLATFORM, project["id"], "Hidden order")
    assert set(created.json()) == TASK_KEYS
    task = created.json()
    responses: list[Result] = [created]
    responses.append(await move(owner, task, "done"))
    responses.append(await move(owner, task, "todo"))  # 409 with the current card
    responses.append(await board(owner, project["id"]))
    responses.append(await board(owner, project["id"], "done=all"))
    responses.append(await get(owner, "/api/v1/projects"))
    responses.append(await get(owner, f"/api/v1/projects/{project['id']}"))
    # Packet 017 AC10: the reorder, its 409, the board with a cursor and the column pages.
    second = (await create_task(owner, PLATFORM, project["id"], "Second")).json()
    third = (await create_task(owner, PLATFORM, project["id"], "Third")).json()
    reorder_path = f"/api/v1/tasks/{second['id']}/reorder"
    responses.append(await post(owner, reorder_path, {"board": "project", "column": "todo",
                                                      "before_id": third["id"]}))  # fmt: skip
    responses.append(await post(owner, reorder_path, {"board": "project", "column": "done",
                                                      "to": "top"}))  # fmt: skip
    paged = await board(owner, project["id"], "limit=1&sort=title&dir=desc")
    cursor = column(paged.json(), "todo")["next_cursor"]
    columns = f"/api/v1/projects/{project['id']}/board/columns"
    responses.append(paged)
    responses.append(
        await get(owner, f"{columns}/todo", f"limit=1&sort=title&dir=desc&cursor={cursor}")
    )
    responses.append(await get(owner, f"{columns}/done", "done=all"))
    responses.append(await get(owner, f"{columns}/todo", f"cursor={cursor}"))  # 400
    assert [r.status for r in responses] == [
        201, 200, 409, 200, 200, 200, 200, 200, 409, 200, 200, 200, 400
    ]  # fmt: skip
    assert set(responses[1].json()) == CARD_KEYS
    assert set(responses[2].json()["current"]) == CARD_KEYS
    assert set(responses[7].json()) == CARD_KEYS
    assert set(responses[8].json()) == {"type", "title", "status", "current"}
    assert set(responses[8].json()["current"]) == CARD_KEYS
    for each in responses[9].json()["columns"]:
        assert set(each) == COLUMN_KEYS
    assert set(responses[10].json()) == COLUMN_PAGE_KEYS
    assert set(responses[11].json()) == COLUMN_PAGE_KEYS
    assert set(responses[12].json()) == {"type", "title", "status"}
    ranks = await value(
        world.engine,
        "SELECT json_agg(r) FROM task, LATERAL (VALUES (project_board_rank), (team_board_rank))"
        " AS v(r) WHERE project_id = :id",
        id=uuid.UUID(project["id"]),
    )
    for result in responses:
        keys = _keys(result.json())
        assert not {key for key in keys if "rank" in key}, keys
        for rank in ranks:
            assert f'"{rank}"'.encode() not in result.body


# AC14 (SES-01, DEC-29.5): every new route needs a session and answers with no-store
@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("GET", f"/api/v1/projects/{uuid.uuid7()}/board"),
        ("POST", "/api/v1/projects"),
        ("POST", "/api/v1/tasks"),
        ("POST", f"/api/v1/tasks/{uuid.uuid7()}/move"),
        ("POST", f"/api/v1/tasks/{uuid.uuid7()}/reorder"),  # packet 017
        ("GET", f"/api/v1/projects/{uuid.uuid7()}/board/columns/todo"),  # packet 017
    ],
)
async def test_new_routes_need_a_session(
    app: FastAPI, world: World, method: str, path: str
) -> None:
    # A made-up session token with its matching CSRF token: the CSRF check passes and the
    # session check refuses.
    browser = Browser(app, cookies={SESSION_COOKIE: "made-up-session"})
    headers = {
        "origin": fake_issuer.ORIGIN,
        "x-pm-csrf-token": csrf_token("made-up-session"),
        "content-type": "application/json",
        **USER_MARKER,
    }
    result = await browser.send(method, path, headers=headers, body=b"{}")
    assert (result.status, result.json()["type"]) == (401, "unauthenticated")
    assert result.header("cache-control") == "no-store"


# AC14 (packet 007 CSRF, ARCHITECTURE.md 4.1): every POST without the CSRF token or with a
# foreign Origin is refused before it writes
@pytest.mark.parametrize(
    "path",
    [
        "/api/v1/projects",
        "/api/v1/tasks",
        f"/api/v1/tasks/{uuid.uuid7()}/move",
        f"/api/v1/tasks/{uuid.uuid7()}/reorder",  # packet 017
    ],
)
@pytest.mark.parametrize("problem", ["no-token", "bad-token", "foreign-origin"])
async def test_posts_need_csrf(app: FastAPI, world: World, path: str, problem: str) -> None:
    browser = await world.browser(app, "admin")
    headers = {"content-type": "application/json", "origin": fake_issuer.ORIGIN, **USER_MARKER}
    if problem == "bad-token":
        headers["x-pm-csrf-token"] = "forged"
    if problem == "foreign-origin":
        good = await post(browser, "/api/v1/projects", {"name": "Probe"})  # a valid baseline
        assert good.status == 201
        headers["origin"] = "https://evil.test.invalid"
    before = await value(world.engine, "SELECT count(*) FROM project")
    body = json.dumps({"name": "X", "title": "X", "team_id": str(PLATFORM)}).encode()
    result = await browser.send("POST", path, headers=headers, body=body)
    assert result.status == 403
    assert result.json()["type"] == "csrf_rejected"
    assert await value(world.engine, "SELECT count(*) FROM project") == before


# AC14 (DEC-19): OpenAPI lists the new routes with their answers and the new schemas
async def test_openapi_lists_demo_routes(app: FastAPI) -> None:
    openapi = app.openapi()
    paths = openapi["paths"]
    create = {"201", "401", "403", "422", "503"}
    assert set(paths["/api/v1/projects"]["post"]["responses"]) == create
    assert set(paths["/api/v1/tasks"]["post"]["responses"]) == create
    assert set(paths["/api/v1/tasks/{task_id}/move"]["post"]["responses"]) == {
        "200", "401", "403", "404", "409", "422", "503"
    }  # fmt: skip
    assert set(paths["/api/v1/projects/{project_id}/board"]["get"]["responses"]) == {
        "200", "401", "403", "404", "422"
    }  # fmt: skip
    # Packet 017 AC11: the reorder and the column page of Load more
    assert set(paths["/api/v1/tasks/{task_id}/reorder"]["post"]["responses"]) == {
        "200", "401", "403", "404", "409", "422", "503"
    }  # fmt: skip
    column_page = paths["/api/v1/projects/{project_id}/board/columns/{status}"]["get"]
    assert set(column_page["responses"]) == {"200", "400", "401", "403", "404", "409", "422"}
    board_params = {
        p["name"] for p in paths["/api/v1/projects/{project_id}/board"]["get"]["parameters"]
    }
    assert {"sort", "dir", "done", "limit"} <= board_params
    schemas = openapi["components"]["schemas"]
    assert set(schemas["TaskCard"]["properties"]) == CARD_KEYS
    assert set(schemas["TaskView"]["properties"]) == TASK_KEYS
    assert set(schemas["ProjectBoard"]["properties"]) == BOARD_KEYS
    assert set(schemas["BoardColumn"]["properties"]) == COLUMN_KEYS
    assert set(schemas["ColumnPage"]["properties"]) == COLUMN_PAGE_KEYS
    assert set(schemas["TaskReorder"]["properties"]) == {
        "board", "column", "before_id", "after_id", "to"
    }  # fmt: skip
    for name, schema in schemas.items():
        assert not [key for key in schema.get("properties", {}) if "rank" in key], name
