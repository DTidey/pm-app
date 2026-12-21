"""The team board read routes -- packet 075 AC1-AC6.

KB-02, TK-01, KX-01, KX-02, KX-04 (read order), KX-05 (C). AC-02, AC-04, AC-17, AC-18 and D-06
(C). AT-04, AT-06 (team board), AT-11 (team board), AT-16 and AT-41 (team board).
"""

from __future__ import annotations

import datetime
import uuid

import pytest
from fastapi import FastAPI

from access_support import World, get, run
from detail_support import DATA, INTRANET, LEGACY, OLD_PILOT, PLATFORM, PRIVATE, RESEARCH
from filter_support import assign_rows
from identity_support import Browser
from task_support import (
    COLUMN_KEYS,
    DONE_WINDOW_KEYS,
    NOT_FOUND,
    STATES,
    board,
    column,
    create_task,
    titles,
)
from team_board_support import (
    PROJECT_REF_KEYS,
    TEAM_BOARD_KEYS,
    TEAM_CARD_KEYS,
    add,
    card_titles,
    cards,
    every_title,
    project_names,
    team_board,
    team_boards,
    team_column,
    team_people,
    team_projects,
    totals,
)

READS = ("board", "board/columns/todo", "board/people", "board/projects")


# AC1, AT-06 (team board): four columns in the fixed order, each with its items and total, and
# the team. An empty team board has four empty columns.
async def test_at06_empty_team_board_shape(app: FastAPI, world: World) -> None:
    result = await team_board(await world.browser(app, "owner"), PLATFORM)
    assert result.status == 200, result.body
    body = result.json()
    assert set(body) == TEAM_BOARD_KEYS
    assert body["team"] == {"id": str(PLATFORM), "name": "Platform"}
    assert [c["status"] for c in body["columns"]] == STATES
    for each in body["columns"]:
        assert set(each) == COLUMN_KEYS
        assert (each["items"], each["total"]) == ([], 0)
    assert set(body["done_window"]) == DONE_WINDOW_KEYS


# AC1, AT-06 (team board): a card in each workflow state is in its own column
async def test_at06_each_state_in_its_column(app: FastAPI, world: World) -> None:
    for state in STATES:
        await add(world, PLATFORM, None, f"Card {state}", state=state)
    body = (await team_board(await world.browser(app, "owner"), PLATFORM)).json()
    assert {state: card_titles(body, state) for state in STATES} == {
        state: [f"Card {state}"] for state in STATES
    }


# AC2, AT-04 (KB-02, TK-01): a project with tasks of Platform and Data. Its board shows both sets.
# Each team board shows only its own tasks plus that team's operational tasks.
async def test_at04_team_board_membership(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    for title, team in (("Intranet Platform", PLATFORM), ("Intranet Data", DATA)):
        assert (await create_task(owner, team, INTRANET, title)).status == 201
    assert (await create_task(owner, PLATFORM, None, "Platform ops")).status == 201
    await add(world, DATA, None, "Data ops")
    project_body = (await board(owner, INTRANET)).json()
    assert set(titles(project_body, "todo")) == {"Intranet Platform", "Intranet Data"}
    platform = (await team_board(owner, PLATFORM)).json()
    assert card_titles(platform) == ["Intranet Platform", "Platform ops"]
    admin = await world.browser(app, "admin")
    data = (await team_board(admin, DATA)).json()
    assert card_titles(data) == ["Intranet Data", "Data ops"]


# AC2 (KB-02.P): assignment plays no part. A Platform member assigned to a Data task does not see
# it on the Platform board.
async def test_assignment_does_not_place_a_card(app: FastAPI, world: World) -> None:
    task_id = await add(world, DATA, INTRANET, "Data work")
    await assign_rows(world, task_id, "owner")
    body = (await team_board(await world.browser(app, "owner"), PLATFORM)).json()
    assert every_title(body) == set()


# AC4, AT-11 (team board): one task with three assignees appears once on the project board and
# once on the team board. Each total counts it once.
async def test_at11_shared_task_counted_once(app: FastAPI, world: World) -> None:
    task_id = await add(world, PLATFORM, INTRANET, "Shared")
    await assign_rows(world, task_id, "owner", "contributor", "admin")
    owner = await world.browser(app, "owner")
    team_body = (await team_board(owner, PLATFORM)).json()
    project_body = (await board(owner, INTRANET)).json()
    assert card_titles(team_body) == ["Shared"]
    assert totals(team_body)["todo"] == 1
    assert column(project_body, "todo")["total"] == 1
    (card,) = cards(team_body)
    assert len(card["assignees"]) == 3
    page = (await team_column(owner, PLATFORM, "todo")).json()
    assert ([c["title"] for c in page["items"]], page["total"]) == (["Shared"], 1)


# AC5 (KX-02): a card has the card keys plus the project, never a rank. A project task names its
# project. An operational task has a null project, and the client shows "Operational".
async def test_cards_name_project_or_operational(app: FastAPI, world: World) -> None:
    await add(world, PLATFORM, RESEARCH, "Project card", rank="a0")
    await add(world, PLATFORM, None, "Ops card", rank="a1")
    body = (await team_board(await world.browser(app, "owner"), PLATFORM)).json()
    project_card, ops_card = cards(body)
    for card in (project_card, ops_card):
        assert set(card) == TEAM_CARD_KEYS
        assert "rank" not in str(card)
    assert set(project_card["project"]) == PROJECT_REF_KEYS
    assert project_card["project"]["id"] == str(RESEARCH)
    assert project_card["project"]["name"] == "Research pipeline"
    assert project_card["project"]["display_id"].startswith("P-")
    assert ops_card["project"] is None
    assert project_card["team"] == {"id": str(PLATFORM), "name": "Platform"}


# AC4 (KX-04, DEC-23): the team board orders each column by (team_board_rank, id). The project
# board keeps its own order.
async def test_team_rank_order(app: FastAPI, world: World) -> None:
    for title, team_rank, project_rank in (("A", "c", "a"), ("B", "a", "c"), ("C", "b", "b")):
        task_id = await add(world, PLATFORM, INTRANET, title)
        await run(
            world.engine,
            "UPDATE task SET team_board_rank = :t, project_board_rank = :p WHERE id = :id",
            t=team_rank,
            p=project_rank,
            id=task_id,
        )
    await add(world, PLATFORM, None, "D", rank="b")  # the rank of C, a later ID
    owner = await world.browser(app, "owner")
    team_order = card_titles((await team_board(owner, PLATFORM)).json())
    assert team_order == ["B", "C", "D", "A"]
    assert titles((await board(owner, INTRANET)).json(), "todo") == ["A", "C", "B"]


# AC4 (KX-04): ties of team_board_rank are ordered by task ID
async def test_rank_tie_by_id(app: FastAPI, world: World) -> None:
    first = await add(world, PLATFORM, None, "First", rank="a")
    second = await add(world, PLATFORM, None, "Second", rank="a")
    body = (await team_board(await world.browser(app, "owner"), PLATFORM)).json()
    expected = [t for _, t in sorted([(first, "First"), (second, "Second")])]
    assert card_titles(body) == expected


# AC4 (D-06): "Unarchived only". A task with its own archive flag and a task of an archived
# project are absent from the cards, the totals and the project choices.
async def test_unarchived_only(app: FastAPI, world: World) -> None:
    await add(world, PLATFORM, INTRANET, "Live")
    archived = await add(world, PLATFORM, INTRANET, "Own flag")
    await run(world.engine, "UPDATE task SET archived = true WHERE id = :id", id=archived)
    await add(world, PLATFORM, OLD_PILOT, "Archived project")
    await add(world, PLATFORM, None, "Ops archived", state="done")
    ops = await add(world, PLATFORM, None, "Ops flagged")
    await run(world.engine, "UPDATE task SET archived = true WHERE id = :id", id=ops)
    contributor = await world.browser(app, "contributor")
    body = (await team_board(contributor, PLATFORM, "done=all")).json()
    assert every_title(body) == {"Live", "Ops archived"}
    assert totals(body) == {"todo": 1, "in_progress": 0, "blocked": 0, "done": 1}
    projects = (await team_projects(contributor, PLATFORM)).json()
    assert project_names(projects) == ["Intranet refresh"]


# AC3, AT-16 (AC-18, AC-04): a restricted project task that the reader cannot read is absent
# from the cards, the totals and the project choices. Assignment and team membership do not
# grant project access. The owner, who can read the project, sees it on the same board.
async def test_at16_restricted_task_absent(app: FastAPI, world: World) -> None:
    hidden = await add(world, PLATFORM, PRIVATE, "Private work", rank="a0")
    await add(world, PLATFORM, RESEARCH, "Research work", rank="a1")
    await add(world, PLATFORM, None, "Ops work", rank="a2")
    await assign_rows(world, hidden, "contributor")
    contributor = await world.browser(app, "contributor")
    body = (await team_board(contributor, PLATFORM)).json()
    assert card_titles(body) == ["Research work", "Ops work"]
    assert totals(body)["todo"] == 2
    assert b"Private" not in (await team_board(contributor, PLATFORM)).body
    projects = (await team_projects(contributor, PLATFORM)).json()
    assert project_names(projects) == ["Research pipeline"]
    owner = await world.browser(app, "owner")
    owner_body = (await team_board(owner, PLATFORM)).json()
    assert card_titles(owner_body) == ["Private work", "Research work", "Ops work"]
    assert totals(owner_body)["todo"] == 3
    owner_projects = (await team_projects(owner, PLATFORM)).json()
    assert project_names(owner_projects) == ["Private budget", "Research pipeline"]


# AC3, AT-16 adversarial: the restricted task is also absent from the paging. The reader pages one
# card at a time and never meets it. The reader's column page total excludes it.
async def test_at16_restricted_task_absent_from_paging(app: FastAPI, world: World) -> None:
    for index, project in enumerate((RESEARCH, PRIVATE, None, PRIVATE, RESEARCH)):
        await add(world, PLATFORM, project, f"Card {index}", rank=f"a{index}")
    contributor = await world.browser(app, "contributor")
    first = (await team_board(contributor, PLATFORM, "limit=1")).json()
    seen = card_titles(first)
    cursor = cards_cursor(first)
    while cursor is not None:
        page = await team_column(contributor, PLATFORM, "todo", f"limit=1&cursor={cursor}")
        assert page.status == 200, page.body
        seen += [card["title"] for card in page.json()["items"]]
        assert page.json()["total"] == 3
        cursor = page.json()["next_cursor"]
    assert seen == ["Card 0", "Card 2", "Card 4"]


def cards_cursor(body: dict[str, object]) -> str | None:
    columns = body["columns"]
    assert isinstance(columns, list)
    cursor: str | None = columns[0]["next_cursor"]
    return cursor


# AC3, AT-41 (team board, AC-02): a Portfolio viewer who is a member of Data gets the answer of a
# missing record on every team board read, with the same body and headers as a missing team
@pytest.mark.parametrize("name", ["viewer", "outsider"])
@pytest.mark.parametrize("read", READS)
async def test_at41_viewer_gets_missing_record(
    app: FastAPI, world: World, name: str, read: str
) -> None:
    await add(world, DATA, None, "Data ops")
    browser = await world.browser(app, name)
    denied = await get(browser, f"/api/v1/teams/{DATA}/{read}")
    missing = await get(browser, f"/api/v1/teams/{uuid.uuid7()}/{read}")
    assert (denied.status, denied.json()) == (404, NOT_FOUND)
    assert denied.body == missing.body
    assert denied.headers == missing.headers
    assert b"Data ops" not in denied.body


# AC3 (AC-18): a Contributor who is not a member of the team gets the answer of a missing record,
# also when the board holds a task of a project that the Contributor can read
@pytest.mark.parametrize(("name", "team"), [("stranger", PLATFORM), ("owner", DATA)])
@pytest.mark.parametrize("read", READS)
async def test_nonmember_gets_missing_record(
    app: FastAPI, world: World, name: str, team: uuid.UUID, read: str
) -> None:
    await add(world, team, INTRANET, "Readable project task")
    result = await get(await world.browser(app, name), f"/api/v1/teams/{team}/{read}")
    assert (result.status, result.json()) == (404, NOT_FOUND)


# AC3 (AC-04, DEC-32.1): membership of a retired team gives no access. The administrator opens
# the retired team's board, and it shows its Done tasks.
async def test_retired_team(app: FastAPI, world: World) -> None:
    await add(world, LEGACY, None, "Legacy done", state="done")
    contributor = await world.browser(app, "contributor")  # a member of Legacy
    for read in READS:
        result = await get(contributor, f"/api/v1/teams/{LEGACY}/{read}")
        assert (result.status, result.json()) == (404, NOT_FOUND), read
    admin = await world.browser(app, "admin")
    body = (await team_board(admin, LEGACY)).json()
    assert body["team"] == {"id": str(LEGACY), "name": "Legacy"}
    assert every_title(body) == {"Legacy done"}
    assert totals(body) == {"todo": 0, "in_progress": 0, "blocked": 0, "done": 1}
    people = (await team_people(admin, LEGACY)).json()
    assert people["items"] == []  # a retired team has no eligible assignee


# AC3 (AC-18): an administrator opens every team board and reads every task of the team,
# without membership
async def test_administrator_opens_any_board(app: FastAPI, world: World) -> None:
    await add(world, PLATFORM, PRIVATE, "Private work", rank="a0")
    await add(world, PLATFORM, None, "Ops work", rank="a1")
    admin = await world.browser(app, "admin")
    body = (await team_board(admin, PLATFORM)).json()
    assert card_titles(body) == ["Private work", "Ops work"]


# AC1 (AC-18): the team board list. A Contributor gets the member teams that are not retired.
# An administrator gets every team that is not retired. A viewer and a Contributor without a team
# get none.
@pytest.mark.parametrize(
    ("name", "expected"),
    [
        ("owner", ["Platform"]),
        ("contributor", ["Platform"]),
        ("admin", ["Data", "Platform"]),
        ("viewer", []),
        ("outsider", []),
        ("stranger", []),
    ],
)
async def test_team_board_list(app: FastAPI, world: World, name: str, expected: list[str]) -> None:
    result = await team_boards(await world.browser(app, name))
    assert result.status == 200, result.body
    body = result.json()
    assert set(body) == {"items"}
    assert [item["name"] for item in body["items"]] == expected
    for item in body["items"]:
        assert set(item) == {"id", "name"}


# AC1: every team board read needs a session
@pytest.mark.parametrize("read", [*READS, "list"])
async def test_needs_session(app: FastAPI, world: World, read: str) -> None:
    path = "/api/v1/team-boards" if read == "list" else f"/api/v1/teams/{PLATFORM}/{read}"
    assert (await get(Browser(app), path)).status == 401


async def _done(world: World, title: str, age: datetime.timedelta) -> None:
    task_id = await add(world, PLATFORM, None, title, state="done", rank=title)
    await run(
        world.engine,
        "UPDATE task SET state_entered_at = now() - :age WHERE id = :id",
        age=age,
        id=task_id,
    )


# AC6 (KX-05): the Done window works as on the project board. Done shows the last 30 days by
# default, with the recent count and the complete count. `done=all` shows every Done task.
async def test_done_window(app: FastAPI, world: World) -> None:
    await _done(world, "a-fresh", datetime.timedelta(days=1))
    await _done(world, "b-old", datetime.timedelta(days=31))
    owner = await world.browser(app, "owner")
    recent = (await team_board(owner, PLATFORM)).json()
    window = recent["done_window"]
    assert (window["scope"], window["recent_total"], window["all_total"]) == ("recent", 1, 2)
    assert card_titles(recent, "done") == ["a-fresh"]
    every = (await team_board(owner, PLATFORM, "done=all")).json()
    assert card_titles(every, "done") == ["a-fresh", "b-old"]
    page = (await team_column(owner, PLATFORM, "done")).json()
    assert page["done_window"]["recent_total"] == 1
    assert [c["title"] for c in page["items"]] == ["a-fresh"]
    assert (await team_column(owner, PLATFORM, "todo")).json()["done_window"] is None


# AC6 (KX-11): the standard sort options work on the team board, and manual order has one
# direction
async def test_sort_options(app: FastAPI, world: World) -> None:
    for title, rank in (("beta", "a"), ("Alpha", "b"), ("gamma", "c")):
        await add(world, PLATFORM, None, title, rank=rank)
    owner = await world.browser(app, "owner")
    by_title = (await team_board(owner, PLATFORM, "sort=title&dir=asc")).json()
    assert card_titles(by_title) == ["Alpha", "beta", "gamma"]
    by_id = (await team_board(owner, PLATFORM, "sort=task_id&dir=desc")).json()
    assert card_titles(by_id) == ["gamma", "Alpha", "beta"]
    assert (await team_board(owner, PLATFORM, "sort=manual&dir=desc")).status == 422
    assert (await team_board(owner, PLATFORM, "sort=rank")).status == 422


# AC5 adversarial: an unknown status in the column route is 422, and a bad team ID is 422
@pytest.mark.parametrize(
    "path",
    [f"/api/v1/teams/{PLATFORM}/board/columns/archived", "/api/v1/teams/not-a-uuid/board"],
)
async def test_bad_path(app: FastAPI, world: World, path: str) -> None:
    assert (await get(await world.browser(app, "owner"), path)).status == 422


# ---- Round 2: a denied reader gets 404 before any input check ----

_MISSING = uuid.uuid7()
DENIED = [
    ("viewer", DATA),  # a Portfolio viewer who is a member of Data
    ("stranger", PLATFORM),  # a Contributor who is not a member
    ("contributor", LEGACY),  # a member of a retired team
    ("owner", _MISSING),  # a missing team
]
_MANY = "&".join(f"project={INTRANET}" for _ in range(51))
# Queries that give 400 or 422 to a reader who can open the board.
BOARD_INPUTS = [
    "limit=0",
    "limit=201",
    "sort=rank",
    "sort=manual&dir=desc",
    "done=never",
    "origin=archived",
    _MANY,
    f"project={PRIVATE}",
    f"project={uuid.uuid7()}",
    f"assignment=people&assignee={uuid.uuid7()}",
    "assignment=people",
    "q=" + "x" * 201,
]


async def _foreign_cursors(app: FastAPI, world: World) -> tuple[str, str]:
    """A sealed board cursor and a people cursor, both valid for the Platform board of the
    administrator, so for another board and another actor."""
    for index in range(3):
        await add(world, PLATFORM, None, f"Foreign {index}", rank=f"a{index}")
    admin = await world.browser(app, "admin")
    board_body = (await team_board(admin, PLATFORM, "limit=1")).json()
    people_body = (await team_people(admin, PLATFORM, "limit=1")).json()
    board_cursor: str = column(board_body, "todo")["next_cursor"]
    people_cursor: str = people_body["next_cursor"]
    assert board_cursor and people_cursor
    return board_cursor, people_cursor


# Round 2 (AC3, AT-41): a missing team, a viewer, a nonmember and a member of a retired team send
# a malformed cursor, a valid cursor of another board and every other invalid input. Each request
# gets the same 404 body and headers as the same read without the input.
@pytest.mark.parametrize(("name", "team"), DENIED)
async def test_denied_reader_gets_404_before_input_checks(
    app: FastAPI, world: World, name: str, team: uuid.UUID
) -> None:
    board_cursor, people_cursor = await _foreign_cursors(app, world)
    browser = await world.browser(app, name)
    cursors = ["cursor=not-a-cursor", f"cursor={board_cursor}", f"cursor={people_cursor}"]
    cases = {
        "board": BOARD_INPUTS,
        "board/columns/todo": [*BOARD_INPUTS, *cursors],
        "board/people": ["limit=0", "limit=201", *cursors],
        "board/projects": [],
    }
    for read, queries in cases.items():
        path = f"/api/v1/teams/{team}/{read}"
        plain = await get(browser, path)
        assert (plain.status, plain.json()) == (404, NOT_FOUND), (name, read)
        for query in queries:
            result = await get(browser, path, query)
            assert (result.status, result.body) == (404, plain.body), (name, read, query[:40])
            assert result.headers == plain.headers, (name, read, query[:40])


# Round 2 (AC3): the same inputs reach their own checks for a reader who can open the board, so
# the test above proves the order, not a missing check
async def test_allowed_reader_gets_input_errors(app: FastAPI, world: World) -> None:
    board_cursor, _ = await _foreign_cursors(app, world)
    owner = await world.browser(app, "contributor")  # a member without a grant to Private budget
    for query in BOARD_INPUTS:
        result = await team_board(owner, PLATFORM, query)
        assert result.status == 422, query[:40]
    for cursor in ("not-a-cursor", board_cursor):
        result = await team_column(owner, PLATFORM, "todo", f"cursor={cursor}")
        assert result.status == 400, cursor[:20]
    for cursor in ("not-a-cursor", board_cursor):
        result = await team_people(owner, PLATFORM, f"cursor={cursor}")
        assert result.status == 400, cursor[:20]
