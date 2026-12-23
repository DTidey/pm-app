"""Increment 2 Gap cases of card order and Sort by -- packet 078 (DEC-50.7, test-only).

AT-92.8 (P, AC-08 note 12) and AT-92.12 (C, AC-18, AC-02): hidden neighbours and hidden cards
on the project board. AT-95.2 (C, KX-04): a new task is at the bottom of To Do on every board
where it appears. AT-96.5 and AT-96.11 (C, KX-10, CON-01): a reorder does not conflict with a
detail edit, and of two concurrent reorders the last write sets the final position. AT-97.1,
AT-97.2 and AT-97.11 (C, KX-11): the Sort by options, the order of every column, and the manual
order when the address has no sort.
"""

from __future__ import annotations

import datetime
import re
import uuid
from typing import Any

import pytest
from fastapi import FastAPI

import pm.modules.tasks.edit as edit_module
import pm.modules.tasks.reorder as reorder_module
from access_support import World, get, run, value
from detail_support import DATA, INTRANET, PLATFORM, PRIVATE, new_task, patch_task
from identity_support import Browser
from task_support import (
    CARD_KEYS,
    NOT_FOUND,
    STATES,
    board,
    board_order,
    column,
    column_page,
    create_project,
    create_task,
    insert_task,
    move,
    reorder,
    task_row,
    titles,
)
from team_board_support import team_board
from test_task_team_access import _hold_after, _ordered

# Two days ago, so the Done cards stay inside the 30-day Done window (KX-05)
BASE = datetime.datetime.now(datetime.UTC).replace(microsecond=0) - datetime.timedelta(days=2)
SORT_OPTIONS = ["manual", "task_id", "title", "state_entered_at", "updated_at"]
DIRECTED = [(sort, "asc") for sort in SORT_OPTIONS] + [
    (sort, "desc") for sort in SORT_OPTIONS if sort != "manual"
]
# Titles of each column, created in this order. Mixed case, so the title sort is not the
# creation order. Each column holds three cards.
COLUMN_TITLES = {
    "todo": ["delta", "Alpha", "charlie"],
    "in_progress": ["echo", "bravo", "Foxtrot"],
    "blocked": ["kilo", "golf", "India"],
    "done": ["mike", "Hotel", "lima"],
}
ENTERED = [5, 1, 3]  # hours after BASE, by position in each column
UPDATED = [2, 6, 4]


async def _fresh(app: FastAPI, world: World, *names: str) -> tuple[str, dict[str, Any]]:
    owner = await world.browser(app, "owner")
    project = (await create_project(owner, "Order"))["id"]
    cards = {}
    for name in names:
        result = await create_task(owner, PLATFORM, project, name)
        assert result.status == 201, result.body
        cards[name] = result.json()
    return project, cards


def _items(body: dict[str, Any], status: str) -> list[dict[str, Any]]:
    found: list[dict[str, Any]] = column(body, status)["items"]
    return found


# AT-92.8: a project board reorder names a neighbour that the actor cannot read, a task of the
# restricted Private budget. The answer has the same status, body and headers as for a missing
# neighbour, and nothing changes. With a readable second neighbour, the card goes next to it.
async def test_at92_8_hidden_neighbour_same_as_missing(app: FastAPI, world: World) -> None:
    project, cards = await _fresh(app, world, "A", "B", "C")
    owner = await world.browser(app, "owner")
    hidden = await new_task(owner, project=PRIVATE, title="Hidden")
    contributor = await world.browser(app, "contributor")
    assert (await get(contributor, f"/api/v1/tasks/{hidden['id']}")).status == 404
    before = await board_order(world.engine, "project", project, "todo")
    shown = await reorder(contributor, cards["C"]["id"], before_id=hidden["id"])
    missing = await reorder(contributor, cards["C"]["id"], before_id=uuid.uuid7())
    assert (shown.status, shown.body) == (missing.status, missing.body)
    assert shown.status == 409
    assert shown.headers == missing.headers
    assert b"Hidden" not in shown.body and hidden["id"].encode() not in shown.body
    assert await board_order(world.engine, "project", project, "todo") == before
    placed = await reorder(contributor, cards["C"]["id"], before_id=hidden["id"],
                           after_id=cards["A"]["id"])  # fmt: skip
    assert placed.status == 200, placed.body
    assert await board_order(world.engine, "project", project, "todo") == ["C", "A", "B"]


async def _ungranted_reads(contributor: Browser) -> dict[str, Any]:
    """The reads of a Contributor without access that touch the reordered board."""
    return {
        "private": await board(contributor, PRIVATE),
        "private_column": await column_page(contributor, PRIVATE, "todo"),
        "intranet": await board(contributor, INTRANET),
        "team": await team_board(contributor, PLATFORM),
        "projects": await get(contributor, "/api/v1/projects"),
    }


# AT-92.12: the owner reorders cards of the restricted Private budget board. A Contributor of
# Platform without access then reloads. No answer holds a hidden card, a hidden position or a
# hidden count: the restricted board is the missing-record answer, and the Platform team board
# and the project list count only the visible cards.
async def test_at92_12_reload_holds_no_hidden_card_position_or_count(
    app: FastAPI, world: World
) -> None:
    by = world.users["owner"]
    hidden = [
        await insert_task(
            world.engine, PLATFORM, PRIVATE, title=f"Hidden{n}", rank=f"a{n}", created_by=by
        )  # fmt: skip
        for n in range(3)
    ]
    shown = await insert_task(world.engine, PLATFORM, INTRANET, title="Shown", created_by=by)
    owner = await world.browser(app, "owner")
    assert (await reorder(owner, hidden[2], to="top")).status == 200
    assert (await reorder(owner, hidden[0], before_id=hidden[1])).status == 200
    contributor = await world.browser(app, "contributor")
    reads = await _ungranted_reads(contributor)
    for name in ("private", "private_column"):
        assert (reads[name].status, reads[name].json()) == (404, NOT_FOUND), name
    hidden_ids = {str(task) for task in hidden}
    for name in ("intranet", "team"):
        body = reads[name].json()
        assert reads[name].status == 200, name
        assert not any(marker in reads[name].body for marker in (b"Hidden", b"rank")), name
        for status in STATES:
            items = _items(body, status)
            assert not hidden_ids & {card["id"] for card in items}, (name, status)
            assert column(body, status)["total"] == len(items), (name, status)
            assert all(set(card) >= CARD_KEYS - {"assignees"} for card in items)
    assert [card["id"] for card in _items(reads["team"].json(), "todo")] == [str(shown)]
    projects = reads["projects"].json()
    assert str(PRIVATE) not in {item["id"] for item in projects["items"]}
    assert b"Private budget" not in reads["projects"].body
    for item in projects["items"]:
        if item["id"] == str(INTRANET):
            assert item["task_counts"] == {"todo": 1, "in_progress": 0, "blocked": 0, "done": 0}


# AT-95.2: a new project task is at the bottom of To Do on the project board and on the team
# board, after reordered cards. A new operational task is at the bottom of To Do on its team
# board, the only board where it appears. Both the API reads and the stored orders show it.
async def test_at95_2_new_task_at_bottom_of_every_board(app: FastAPI, world: World) -> None:
    project, cards = await _fresh(app, world, "A", "B", "C")
    owner = await world.browser(app, "owner")
    assert (await reorder(owner, cards["C"]["id"], to="top")).status == 200
    assert (await reorder(owner, cards["A"]["id"], board="team", to="bottom")).status == 200
    created = (await create_task(owner, PLATFORM, project, "New")).json()
    project_titles = titles((await board(owner, project, "limit=200")).json(), "todo")
    assert project_titles == ["C", "A", "B", "New"]
    assert await board_order(world.engine, "project", project, "todo") == project_titles
    team_todo = _items((await team_board(owner, PLATFORM, "limit=200")).json(), "todo")
    assert team_todo[-1]["id"] == created["id"]
    assert (await board_order(world.engine, "team", PLATFORM, "todo"))[-1] == "New"
    operational = (await create_task(owner, PLATFORM, None, "Operational")).json()
    team_todo = _items((await team_board(owner, PLATFORM, "limit=200")).json(), "todo")
    assert [card["id"] for card in team_todo[-2:]] == [created["id"], operational["id"]]
    assert (await task_row(world.engine, operational["id"]))["project_board_rank"] is None


# AT-96.5: a detail edit and a reorder of the same task, in both orders, with controlled pauses.
# The first write holds the task row, the second waits for it. Both succeed: the edit keeps its
# fields and its detail revision, the reorder keeps its position, and neither gets a conflict.
@pytest.mark.parametrize("first", ["edit", "reorder"])
async def test_at96_5_reorder_does_not_conflict_with_detail_edit(
    app: FastAPI, world: World, monkeypatch: pytest.MonkeyPatch, first: str
) -> None:
    project, cards = await _fresh(app, world, "A", "B", "C")
    editor = await world.browser(app, "owner")
    orderer = await world.browser(app, "contributor")
    target = cards["C"]["id"]
    edit = patch_task(editor, target, {"title": "C edited", "description": "Text"}, if_match=1)
    ordering = reorder(orderer, target, to="top")
    if first == "edit":
        hold = _hold_after(monkeypatch, edit_module, "_lock_task")
        edited, reordered = await _ordered(world, hold, edit, ordering)
    else:
        hold = _hold_after(monkeypatch, reorder_module, "lock_task_rows")
        reordered, edited = await _ordered(world, hold, ordering, edit)
    assert (edited.status, reordered.status) == (200, 200), (edited.body, reordered.body)
    row = await task_row(world.engine, target)
    assert (row["title"], row["description"], row["detail_revision"]) == ("C edited", "Text", 2)
    assert (row["workflow_revision"], row["scope_revision"]) == (1, 1)
    order = await board_order(world.engine, "project", project, "todo")
    assert order == ["C edited", "A", "B"]
    # the next edit with the revision of the first edit succeeds: the reorder changed no revision
    assert (await patch_task(editor, target, {"title": "C again"}, if_match=2)).status == 200


# AT-96.11: A and B reorder two cards of one column to the top at the same moment. Both read the
# column before either commits. The first holds the column lock, the second waits and commits
# last. The card of the last write is at the top, in both orders.
@pytest.mark.parametrize("last", ["C", "D"])
async def test_at96_11_last_write_sets_final_position(
    app: FastAPI, world: World, monkeypatch: pytest.MonkeyPatch, last: str
) -> None:
    project, cards = await _fresh(app, world, "A", "B", "C", "D")
    earlier = "D" if last == "C" else "C"
    owner, contributor = await world.browser(app, "owner"), await world.browser(app, "contributor")
    hold = _hold_after(monkeypatch, reorder_module, "lock_task_rows")
    first, second = await _ordered(
        world,
        hold,
        reorder(owner, cards[earlier]["id"], to="top"),
        reorder(contributor, cards[last]["id"], to="top"),
    )
    assert (first.status, second.status) == (200, 200), (first.body, second.body)
    assert await board_order(world.engine, "project", project, "todo") == [last, earlier, "A", "B"]
    shown = titles((await board(await world.browser(app, "admin"), project)).json(), "todo")
    assert shown == [last, earlier, "A", "B"]


# AT-97.1: the Sort by options of the board routes are exactly manual order (the default), task
# ID, title, time in the current column and last updated, with ascending and descending
@pytest.mark.parametrize(
    "path",
    ["/api/v1/projects/{project_id}/board", "/api/v1/projects/{project_id}/board/columns/{status}"],
)
async def test_at97_1_sort_options_listed(app: FastAPI, path: str) -> None:
    schema = app.openapi()
    parameters = {param["name"]: param for param in schema["paths"][path]["get"]["parameters"]}
    sort = _resolve(schema, parameters["sort"]["schema"])
    # Packet 097 (CF-15): a pattern of the standard options and `cf.<key>`, not an enum.
    pattern = re.compile(sort["pattern"])
    assert all(pattern.fullmatch(option) for option in SORT_OPTIONS)
    assert pattern.fullmatch("cf.f_7k2m9q")
    assert not any(pattern.fullmatch(other) for other in ("rank", "cf.", "manualx", "title\x00"))
    assert parameters["sort"]["schema"].get("default", sort.get("default")) == "manual"
    direction = _resolve(schema, parameters["dir"]["schema"])
    assert direction["enum"] == ["asc", "desc"]


def _resolve(schema: dict[str, Any], node: dict[str, Any]) -> dict[str, Any]:
    if "$ref" in node:
        name = node["$ref"].rsplit("/", 1)[1]
        found: dict[str, Any] = schema["components"]["schemas"][name]
        return found
    return node


async def _four_columns(app: FastAPI, world: World) -> tuple[Browser, str]:
    """A project with three cards in each column, mixed-case titles and set timestamps."""
    owner = await world.browser(app, "owner")
    project = (await create_project(owner, "Sorting"))["id"]
    for status, names in COLUMN_TITLES.items():
        for position, name in enumerate(names):
            created = await create_task(owner, DATA if position == 1 else PLATFORM, project, name)
            assert created.status == 201, created.body
            if status != "todo":
                assert (await move(owner, created.json(), status)).status == 200
            await run(
                world.engine,
                "UPDATE task SET state_entered_at = :entered, updated_at = :updated WHERE id = :id",
                entered=BASE + datetime.timedelta(hours=ENTERED[position]),
                updated=BASE + datetime.timedelta(hours=UPDATED[position]),
                id=uuid.UUID(created.json()["id"]),
            )
    return owner, project


async def _expected(world: World, project: str, status: str, sort: str, direction: str) -> Any:
    rows: list[dict[str, Any]] = await value(
        world.engine,
        "SELECT json_agg(json_build_object('id', id, 'title', title, 'n', display_number,"
        " 'rank', project_board_rank, 'entered', state_entered_at, 'updated', updated_at))"
        " FROM task WHERE project_id = :p AND workflow_state = :s",
        p=uuid.UUID(project),
        s=status,
    )
    keys = {
        "manual": lambda r: r["rank"],
        "task_id": lambda r: r["n"],
        "title": lambda r: r["title"].lower(),
        "state_entered_at": lambda r: datetime.datetime.fromisoformat(r["entered"]),
        "updated_at": lambda r: datetime.datetime.fromisoformat(r["updated"]),
    }
    ordered = sorted(rows, key=lambda r: uuid.UUID(r["id"]))
    ordered.sort(key=keys[sort], reverse=direction == "desc")
    return [row["title"] for row in ordered]


# AT-97.2: for each standard option, ascending and descending, every one of the four populated
# columns has the order of that option and direction, on the board and on the column route
async def test_at97_2_every_column_sorted(app: FastAPI, world: World) -> None:
    owner, project = await _four_columns(app, world)
    for sort, direction in DIRECTED:
        query = f"sort={sort}&dir={direction}"
        body = (await board(owner, project, query)).json()
        for status in STATES:
            expected = await _expected(world, project, status, sort, direction)
            assert len(expected) == 3
            assert titles(body, status) == expected, (sort, direction, status)
            page = (await column_page(owner, project, status, query)).json()
            assert [card["title"] for card in page["items"]] == expected, (sort, status)
    # adversarial: the title order differs from the manual order in each column
    for status in STATES:
        manual = await _expected(world, project, status, "manual", "asc")
        assert manual != await _expected(world, project, status, "title", "asc")


# AT-97.11: a user sorted the board before. The same user then opens the board, in the same
# session and in a new session, with no sort in the address. The manual order shows.
async def test_at97_11_board_without_sort_shows_manual_order(app: FastAPI, world: World) -> None:
    owner, project = await _four_columns(app, world)
    manual = {s: await _expected(world, project, s, "manual", "asc") for s in STATES}
    sorted_body = (await board(owner, project, "sort=title&dir=desc")).json()
    assert any(titles(sorted_body, s) != manual[s] for s in STATES)
    for browser in (owner, await world.browser(app, "owner")):
        body = (await board(browser, project)).json()
        assert {s: titles(body, s) for s in STATES} == manual
        page = (await column_page(browser, project, "todo")).json()
        assert [card["title"] for card in page["items"]] == manual["todo"]
