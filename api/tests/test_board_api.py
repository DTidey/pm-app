"""`GET /api/v1/projects/{project_id}/board` -- packet 012 AC6 and AC7.

KB-01, KB-03, SC-04, KX-01, KX-02 and KX-04 (parts), KX-05 (C). AC-02, AC-03, AC-04, AC-18 and
VS-01 (C parts). AT-06 (C, part), AT-41 (C, part).
"""

from __future__ import annotations

import datetime
import uuid

import pytest
from fastapi import FastAPI

from access_support import World, run
from identity_support import Browser
from pm.operator.access_fixture import project_id, team_id
from task_support import (
    BOARD_CARD_KEYS,
    BOARD_KEYS,
    COLUMN_KEYS,
    DONE_WINDOW_KEYS,
    FORBIDDEN,
    NOT_FOUND,
    STATES,
    board,
    column,
    create_task,
    insert_task,
    titles,
)

PLATFORM, DATA = team_id("Platform"), team_id("Data")
INTRANET, RESEARCH = project_id("Intranet refresh"), project_id("Research pipeline")
PRIVATE, FINANCE = project_id("Private budget"), project_id("Finance review")


# AC6 (KB-01, SC-04, KX-01): four columns in the fixed order, each with its items and total.
# An empty board has four empty columns.
async def test_empty_board_shape(app: FastAPI, world: World) -> None:
    result = await board(await world.browser(app, "owner"), INTRANET)
    assert result.status == 200
    body = result.json()
    assert set(body) == BOARD_KEYS
    assert set(body["project"]) == {"id", "display_id", "name", "archived"}  # packet 167
    assert body["project"]["name"] == "Intranet refresh"
    assert [c["status"] for c in body["columns"]] == STATES
    for each in body["columns"]:
        assert set(each) == COLUMN_KEYS
        assert (each["items"], each["total"]) == ([], 0)
    assert set(body["done_window"]) == DONE_WINDOW_KEYS


# AC6 (KX-02, KX-04): a new task is a card at the bottom of To Do with exactly the card keys.
# Tasks of both teams are on the project board (TK-01, AT-04 project part).
async def test_cards_in_creation_order(app: FastAPI, world: World) -> None:
    browser = await world.browser(app, "owner")
    for title, team in (("First", PLATFORM), ("Second", DATA), ("Third", PLATFORM)):
        assert (await create_task(browser, team, INTRANET, title)).status == 201
    body = (await board(browser, INTRANET)).json()
    assert titles(body, "todo") == ["First", "Second", "Third"]
    assert column(body, "todo")["total"] == 3
    for card in column(body, "todo")["items"]:
        assert set(card) == BOARD_CARD_KEYS  # packet 102: with `card_values`
        assert set(card["team"]) == {"id", "name"}
    assert {c["team"]["name"] for c in column(body, "todo")["items"]} == {"Platform", "Data"}


# AC6 (ARCHITECTURE.md 5.3): the order is (rank, id). Equal ranks fall back to the ID.
async def test_rank_then_id_order(app: FastAPI, world: World) -> None:
    admin = world.users["admin"]
    ids = [
        await insert_task(world.engine, PLATFORM, INTRANET, title=t, rank=r, created_by=admin)
        for t, r in (("C", "a2"), ("B", "a1"), ("A2", "a0"), ("A1", "a0"))
    ]
    ties = sorted([(str(ids[2]), "A2"), (str(ids[3]), "A1")])
    body = (await board(await world.browser(app, "owner"), INTRANET)).json()
    assert titles(body, "todo") == [title for _, title in ties] + ["B", "C"]


# AC6 (KX-01, KX-04): `limit` bounds each column. `total` counts before the limit.
async def test_limit_and_totals(app: FastAPI, world: World) -> None:
    admin = world.users["admin"]
    for index in range(3):
        await insert_task(world.engine, PLATFORM, INTRANET, title=f"T{index}", rank=f"a{index}",
                          created_by=admin)  # fmt: skip
    await insert_task(
        world.engine, PLATFORM, INTRANET, title="B", state="blocked", created_by=admin
    )
    body = (await board(await world.browser(app, "owner"), INTRANET, "limit=1")).json()
    assert (titles(body, "todo"), column(body, "todo")["total"]) == (["T0"], 3)
    assert (titles(body, "blocked"), column(body, "blocked")["total"]) == (["B"], 1)


@pytest.mark.parametrize("query", ["limit=0", "limit=201", "done=old"])
async def test_bad_parameters(app: FastAPI, world: World, query: str) -> None:
    result = await board(await world.browser(app, "owner"), INTRANET, query)
    assert result.status == 422


# AC6 (TK-01, AC-17): the project board shows no operational task and no task of another project
# or with its own archive flag
async def test_board_holds_only_project_cards(app: FastAPI, world: World) -> None:
    admin = world.users["admin"]
    await insert_task(world.engine, PLATFORM, None, title="Operational", created_by=admin)
    await insert_task(world.engine, PLATFORM, RESEARCH, title="Other project", created_by=admin)
    archived = await insert_task(world.engine, PLATFORM, INTRANET, title="Gone", created_by=admin)
    await run(world.engine, "UPDATE task SET archived = true WHERE id = :id", id=archived)
    await insert_task(world.engine, PLATFORM, INTRANET, title="Mine", created_by=admin)
    body = (await board(await world.browser(app, "admin"), INTRANET)).json()
    assert titles(body, "todo") == ["Mine"]
    assert column(body, "todo")["total"] == 1


# AC6 (AC-03, AC-04, VS-01, AC-18): who opens which board. A person grant and a team grant
# open a restricted project. Team membership alone opens nothing.
@pytest.mark.parametrize(
    ("name", "project", "status"),
    [
        ("admin", PRIVATE, 200),
        ("owner", PRIVATE, 200),
        ("contributor", RESEARCH, 200),  # team grant (Platform)
        ("stranger", RESEARCH, 404),  # no route
        ("contributor", PRIVATE, 404),
        ("contributor", FINANCE, 404),  # the grant to retired Legacy opens nothing
        ("stranger", INTRANET, 200),  # organisation project
        ("suspended", INTRANET, 401),
    ],
)
async def test_board_access(
    app: FastAPI, world: World, name: str, project: uuid.UUID, status: int
) -> None:
    result = await board(await world.browser(app, name), project)
    assert result.status == status
    if status == 404:
        assert result.json() == NOT_FOUND


async def test_person_grant_opens_board(app: FastAPI, world: World) -> None:
    await run(
        world.engine,
        "INSERT INTO project_access_grant (id, project_id, user_id, created_by)"
        " VALUES (:id, :p, :u, :u)",
        id=uuid.uuid7(),
        p=PRIVATE,
        u=world.users["stranger"],
    )
    assert (await board(await world.browser(app, "stranger"), PRIVATE)).status == 200


# AC6 (AC-02, AT-41): a Portfolio viewer sees the project but never its board, also with a
# person grant (Finance review) or a team grant (Board pack through Data)
@pytest.mark.parametrize("project", ["Intranet refresh", "Finance review", "Board pack"])
async def test_viewer_board_denied(app: FastAPI, world: World, project: str) -> None:
    await insert_task(world.engine, DATA, project_id(project), created_by=world.users["admin"])
    result = await board(await world.browser(app, "viewer"), project_id(project))
    assert (result.status, result.json()) == (403, FORBIDDEN)


# AC6 adversarial (POL-01): an invisible project gives the same status, body and headers as a
# missing project
async def test_adversarial_invisible_board_same_as_missing(app: FastAPI, world: World) -> None:
    browser = await world.browser(app, "stranger")
    hidden = await board(browser, PRIVATE)
    missing = await board(browser, uuid.uuid7())
    assert hidden.status == missing.status == 404
    assert hidden.body == missing.body
    assert hidden.json() == NOT_FOUND
    assert hidden.headers == missing.headers


async def test_board_needs_session(app: FastAPI, world: World) -> None:
    assert (await board(Browser(app), INTRANET)).status == 401


async def _done_task(world: World, title: str, age: datetime.timedelta) -> None:
    task_id = await insert_task(
        world.engine, PLATFORM, INTRANET, title=title, state="done", created_by=world.users["admin"]
    )
    await run(
        world.engine,
        "UPDATE task SET state_entered_at = now() - :age, project_board_rank = :r WHERE id = :id",
        age=age,
        r=title,
        id=task_id,
    )


# AC7 (KX-05): Done shows the last 30 days by default, with the exact UTC cutoff, the recent
# count and the complete count. `done=all` shows every Done task.
async def test_done_window(app: FastAPI, world: World) -> None:
    await _done_task(world, "a-fresh", datetime.timedelta(days=1))
    await _done_task(world, "b-edge", datetime.timedelta(days=29, hours=23))
    await _done_task(world, "c-old", datetime.timedelta(days=30, seconds=5))
    await _done_task(world, "d-older", datetime.timedelta(days=90))
    browser = await world.browser(app, "owner")
    before = datetime.datetime.now(datetime.UTC)
    recent = (await board(browser, INTRANET)).json()
    after = datetime.datetime.now(datetime.UTC)
    window = recent["done_window"]
    cutoff = datetime.datetime.fromisoformat(window["cutoff"])
    assert cutoff.utcoffset() == datetime.timedelta(0)
    assert before - datetime.timedelta(days=30) <= cutoff <= after - datetime.timedelta(days=30)
    assert (window["scope"], window["recent_total"], window["all_total"]) == ("recent", 2, 4)
    assert titles(recent, "done") == ["a-fresh", "b-edge"]
    assert column(recent, "done")["total"] == 2
    every = (await board(browser, INTRANET, "done=all")).json()
    assert titles(every, "done") == ["a-fresh", "b-edge", "c-old", "d-older"]
    assert column(every, "done")["total"] == 4
    assert (every["done_window"]["scope"], every["done_window"]["recent_total"]) == ("all", 2)
