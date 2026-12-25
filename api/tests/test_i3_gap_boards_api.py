"""Increment 3 Gap cases of the team board reads -- packet 120 (part A).

AT-09.5 (P, D-01, KB-02, DEC-17): a drop on the project board moves a shared task to another
column. A read of the team board route shows it there. AT-10.1 (C, TK-01, TK-02): after a team
change, a read of the old team board does not show the task. AT-11.5 (C, DB-05 by DEC-10, PR-03):
the project list counts a task with three assignees once. AT-95.13 and AT-95.27 (C, KX-04): a
team change back and a Move to each put the card at the bottom of its column on the team board,
below the cards that are already there.
"""

from __future__ import annotations

import uuid
from typing import Any

import pytest
from fastapi import FastAPI

from access_support import World, get
from detail_support import DATA, INTRANET, PLATFORM, patch_task
from filter_support import assign_rows
from identity_support import Browser
from task_support import (
    board,
    board_order,
    column,
    create_project,
    create_task,
    move,
    reorder,
    titles,
)
from team_board_support import add, card_titles, every_title, team_board, team_column, totals

STATES = ["todo", "in_progress", "blocked", "done"]


async def _cards(
    browser: Browser, project: uuid.UUID | str | None, *names: str
) -> dict[str, dict[str, Any]]:
    """Platform tasks in To Do, created in this order. Returns the cards by title."""
    created = {}
    for name in names:
        result = await create_task(browser, PLATFORM, project, name)
        assert result.status == 201, result.body
        created[name] = result.json()
    return created


async def _team_column(browser: Browser, team: uuid.UUID, state: str) -> list[str]:
    """The titles of one column, read through the team board and the column page routes."""
    shown = card_titles((await team_board(browser, team)).json(), state)
    page = await team_column(browser, team, state)
    assert page.status == 200, page.body
    assert [item["title"] for item in page.json()["items"]] == shown
    return shown


# AT-09.5: a Contributor drops a shared task between two cards of In Progress on the project
# board. A read of the Platform team board route, by the Contributor and by another user, shows
# the task in In Progress and no longer in To Do.
async def test_at09_5_project_drop_shows_on_team_board_read(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    project = (await create_project(owner, "Shared"))["id"]
    cards = await _cards(owner, project, "A", "X", "Y")
    for name in ("X", "Y"):
        cards[name] = (await move(owner, cards[name], "in_progress")).json()
    contributor = await world.browser(app, "contributor")
    assert await _team_column(contributor, PLATFORM, "todo") == ["A"]
    drop = {"board": "project", "before_id": cards["X"]["id"], "after_id": cards["Y"]["id"]}
    result = await move(contributor, cards["A"], "in_progress", drop=drop)
    assert result.status == 200, result.body
    for reader in (contributor, owner):
        assert await _team_column(reader, PLATFORM, "in_progress") == ["X", "Y", "A"]
        assert await _team_column(reader, PLATFORM, "todo") == []
    assert titles((await board(owner, project)).json(), "in_progress") == ["X", "A", "Y"]


# AT-10.1: a project task of Platform is on the Platform team board. The owner changes the
# responsible team to Data. A read of the Platform team board, in every column and through the
# column page route, does not show the task. The Data team board shows it (control).
@pytest.mark.parametrize("state", ["todo", "blocked"])
async def test_at10_1_old_team_board_does_not_show_task(
    app: FastAPI, world: World, state: str
) -> None:
    owner = await world.browser(app, "owner")
    cards = await _cards(owner, INTRANET, "Leaving", "Staying")
    if state != "todo":
        for name in ("Leaving", "Staying"):
            cards[name] = (await move(owner, cards[name], state)).json()
    assert await _team_column(owner, PLATFORM, state) == ["Leaving", "Staying"]
    changed = await patch_task(owner, cards["Leaving"]["id"], {"team_id": str(DATA)}, if_match=1)
    assert changed.status == 200, changed.body
    for reader in ("owner", "contributor", "admin"):
        browser = await world.browser(app, reader)
        body = (await team_board(browser, PLATFORM)).json()
        assert every_title(body) == {"Staying"}
        assert totals(body)[state] == 1
        for status in STATES:
            page = (await team_column(browser, PLATFORM, status)).json()
            assert "Leaving" not in [item["title"] for item in page["items"]]
    admin = await world.browser(app, "admin")
    assert await _team_column(admin, DATA, state) == ["Leaving"]


def _counts(page: dict[str, Any]) -> dict[str, dict[str, int]]:
    return {item["name"]: item["task_counts"] for item in page["items"]}


# AT-11.5: one project task of Platform in To Do with three assignees, on its project board and
# on the Platform team board. A read of the project list counts it once in To Do, for each
# reader. The project detail, the project board and the team board agree (open item 32).
async def test_at11_5_project_list_counts_shared_task_once(app: FastAPI, world: World) -> None:
    task_id = await add(world, PLATFORM, INTRANET, "Shared")
    await assign_rows(world, task_id, "owner", "contributor", "admin")
    expected = {"todo": 1, "in_progress": 0, "blocked": 0, "done": 0}
    for name in ("owner", "contributor", "admin"):
        browser = await world.browser(app, name)
        listed = _counts((await get(browser, "/api/v1/projects")).json())
        assert listed["Intranet refresh"] == expected
        detail = (await get(browser, f"/api/v1/projects/{INTRANET}")).json()
        assert detail["task_counts"] == expected
    owner = await world.browser(app, "owner")
    assert column((await board(owner, INTRANET)).json(), "todo")["total"] == 1
    assert totals((await team_board(owner, PLATFORM)).json())["todo"] == 1
    # Adversarial: a second shared task with the same assignees counts as one more task.
    second = await add(world, PLATFORM, INTRANET, "Also shared", rank="a1")
    await assign_rows(world, second, "owner", "contributor", "admin")
    listed = _counts((await get(owner, "/api/v1/projects")).json())
    assert listed["Intranet refresh"] == {**expected, "todo": 2}


# AT-95.13: a task leaves the Platform team board by a team change to Data. The team changes
# back. The card is at the bottom of its column on the Platform team board, below the cards that
# stayed there, also when it was at the top before. The project board order does not change.
@pytest.mark.parametrize("state", ["todo", "blocked"])
async def test_at95_13_team_change_back_goes_to_bottom(
    app: FastAPI, world: World, state: str
) -> None:
    owner = await world.browser(app, "owner")
    cards = await _cards(owner, INTRANET, "Returning", "First", "Second")
    if state != "todo":
        for name in ("Returning", "First", "Second"):
            cards[name] = (await move(owner, cards[name], state)).json()
    assert await _team_column(owner, PLATFORM, state) == ["Returning", "First", "Second"]
    task_id = cards["Returning"]["id"]
    for revision, team in enumerate((DATA, PLATFORM), start=1):
        result = await patch_task(owner, task_id, {"team_id": str(team)}, if_match=revision)
        assert result.status == 200, result.body
    contributor = await world.browser(app, "contributor")
    for reader in (owner, contributor):
        assert await _team_column(reader, PLATFORM, state) == ["First", "Second", "Returning"]
    assert await board_order(world.engine, "team", PLATFORM, state) == [
        "First",
        "Second",
        "Returning",
    ]
    assert await board_order(world.engine, "team", DATA, state) == []
    on_project = titles((await board(owner, INTRANET)).json(), state)
    assert on_project == ["Returning", "First", "Second"]


# AT-95.27: In Progress on the Platform team board holds an operational card and a project
# card, reordered so that the team order differs from the order of the moves. Move to puts a
# third card in In Progress. It is at the bottom of In Progress on the team board.
async def test_at95_27_move_to_goes_below_existing_team_cards(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    cards = await _cards(owner, INTRANET, "Moved", "Project card")
    cards.update(await _cards(owner, None, "Ops card"))
    for name in ("Project card", "Ops card"):
        cards[name] = (await move(owner, cards[name], "in_progress")).json()
    top = await reorder(owner, cards["Ops card"]["id"], "in_progress", board="team", to="top")
    assert top.status == 200, top.body
    assert await _team_column(owner, PLATFORM, "in_progress") == ["Ops card", "Project card"]
    contributor = await world.browser(app, "contributor")
    result = await move(contributor, cards["Moved"], "in_progress")
    assert result.status == 200, result.body
    for reader in (owner, contributor):
        shown = await _team_column(reader, PLATFORM, "in_progress")
        assert shown == ["Ops card", "Project card", "Moved"]
    assert titles((await board(owner, INTRANET)).json(), "in_progress") == ["Project card", "Moved"]
