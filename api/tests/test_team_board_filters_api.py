"""Team board filters, people choices and Load more -- packet 075 AC7-AC10.

KX-03 (C, DEC-44.9): title or ID text, one assignment mode, a project filter and a
Project/Operational origin filter. "A project filter excludes operational work". KX-04 and DEC-40
(C): a page request is bound to the board, the column, the filters and the sort. AC-18 (C): an
option or a reference never discloses a restricted project. AT-16 (paging part).
"""

from __future__ import annotations

import hashlib
import json
import uuid

import pytest
from fastapi import FastAPI

from access_support import World, run
from detail_support import DATA, INTRANET, PLATFORM, PRIVATE, RESEARCH
from filter_support import assign_rows, q
from identity_support import Browser
from pm.common.pagination import InvalidCursorError
from pm.common.sealing import CursorSealer
from pm.modules.boards.filters import filter_digest
from pm.modules.boards.paging import ColumnContext, Position, fingerprint, open_cursor, seal_cursor
from pm.modules.boards.schemas import AssignmentMode, BoardFilter, BoardOrder, DoneScope
from pm.modules.my_tasks.schemas import WorkOrigin
from pm.modules.tasks.enums import Board, WorkflowState
from task_support import (
    COLUMN_CHANGED,
    INVALID_CURSOR,
    INVALID_REFERENCE,
    board,
    column,
    column_page,
)
from team_board_support import (
    add,
    card_titles,
    cards,
    team_board,
    team_column,
    team_people,
    totals,
)

EVERY = ["Intranet one", "Research one", "Ops one", "Intranet two"]
SORTS = ["sort=manual", "sort=task_id&dir=desc", "sort=title&dir=asc", "sort=updated_at&dir=desc"]


async def _mixed(world: World) -> None:
    """Platform work of two readable projects and operational work, in rank order."""
    await add(world, PLATFORM, INTRANET, "Intranet one", rank="a0")
    await add(world, PLATFORM, RESEARCH, "Research one", rank="a1")
    await add(world, PLATFORM, None, "Ops one", rank="a2")
    await add(world, PLATFORM, INTRANET, "Intranet two", rank="a3")


async def _titles(browser: Browser, query: str) -> list[str]:
    result = await team_board(browser, PLATFORM, query)
    assert result.status == 200, result.body
    return card_titles(result.json())


# AC7 (KX-03): a project filter narrows to that project and excludes operational work. Repeated
# values combine with OR.
async def test_project_filter_excludes_operational(app: FastAPI, world: World) -> None:
    await _mixed(world)
    owner = await world.browser(app, "owner")
    assert await _titles(owner, f"project={INTRANET}") == ["Intranet one", "Intranet two"]
    both = await _titles(owner, f"project={INTRANET}&project={RESEARCH}")
    assert both == ["Intranet one", "Research one", "Intranet two"]
    body = (await team_board(owner, PLATFORM, f"project={RESEARCH}")).json()
    assert totals(body)["todo"] == 1


# AC7 (KX-03): the origin filter. `project` keeps project work, `operational` keeps operational
# work, and both origins are the same as no origin filter.
@pytest.mark.parametrize(
    ("query", "expected"),
    [
        ("origin=project", ["Intranet one", "Research one", "Intranet two"]),
        ("origin=operational", ["Ops one"]),
        ("origin=project&origin=operational", EVERY),
        ("", EVERY),
    ],
)
async def test_origin_filter(app: FastAPI, world: World, query: str, expected: list[str]) -> None:
    await _mixed(world)
    assert await _titles(await world.browser(app, "owner"), query) == expected


# AC7 (KX-03): different fields combine with AND: a project and an operational origin match
# nothing, and the text narrows a project filter
async def test_fields_combine_with_and(app: FastAPI, world: World) -> None:
    await _mixed(world)
    owner = await world.browser(app, "owner")
    assert await _titles(owner, f"project={INTRANET}&origin=operational") == []
    assert await _titles(owner, f"project={INTRANET}&{q('two')}") == ["Intranet two"]


# AC7 (KX-03): the text and assignment filters work on the team board
async def test_text_and_assignment(app: FastAPI, world: World) -> None:
    await _mixed(world)
    mine = await add(world, PLATFORM, None, "Mine", rank="a4")
    await assign_rows(world, mine, "owner")
    owner = await world.browser(app, "owner")
    assert await _titles(owner, q("ops")) == ["Ops one"]
    assert await _titles(owner, "assignment=me") == ["Mine"]
    assert "Mine" not in await _titles(owner, "assignment=unassigned")
    people = f"assignment=people&assignee={world.users['owner']}"
    assert await _titles(owner, people) == ["Mine"]


# AC7 adversarial (spec 065 test guidance, AC-18): a `project` value that names a restricted
# project that the actor cannot read gives the same answer as an unknown project. A readable value
# narrows the result, so the test shows that the parameter is read.
async def test_restricted_project_same_as_unknown(app: FastAPI, world: World) -> None:
    await _mixed(world)
    await add(world, PLATFORM, PRIVATE, "Private work", rank="a5")
    contributor = await world.browser(app, "contributor")
    hidden = await team_board(contributor, PLATFORM, f"project={PRIVATE}")
    unknown = await team_board(contributor, PLATFORM, f"project={uuid.uuid7()}")
    assert (hidden.status, hidden.json()) == (422, INVALID_REFERENCE)
    assert hidden.body == unknown.body
    assert hidden.headers == unknown.headers
    hidden_page = await team_column(contributor, PLATFORM, "todo", f"project={PRIVATE}")
    assert (hidden_page.status, hidden_page.json()) == (422, INVALID_REFERENCE)
    assert await _titles(contributor, f"project={RESEARCH}") == ["Research one"]


# AC7: a project that the actor can read but that has no task on this team board is a valid
# filter with an empty result. Its tasks are on another team only.
async def test_readable_project_without_cards(app: FastAPI, world: World) -> None:
    await add(world, PLATFORM, INTRANET, "Intranet one")
    await add(world, PLATFORM, None, "Ops one", rank="a1")
    await add(world, DATA, RESEARCH, "Data research")
    owner = await world.browser(app, "owner")
    result = await team_board(owner, PLATFORM, f"project={RESEARCH}")
    assert result.status == 200, result.body
    body = result.json()
    assert [card for column in body["columns"] for card in column["items"]] == []
    assert set(totals(body).values()) == {0}


# AC7 (bounds): at most 50 `project` values. One readable project, repeated, is accepted 50
# times and refused 51 times, so the length limit gives the 422, not the reference check.
async def test_project_value_limit(app: FastAPI, world: World) -> None:
    await _mixed(world)
    owner = await world.browser(app, "owner")
    fifty = "&".join(f"project={INTRANET}" for _ in range(50))
    assert await _titles(owner, fifty) == ["Intranet one", "Intranet two"]
    assert (await team_column(owner, PLATFORM, "todo", fifty)).status == 200
    fifty_one = f"{fifty}&project={INTRANET}"
    assert (await team_board(owner, PLATFORM, fifty_one)).status == 422
    assert (await team_column(owner, PLATFORM, "todo", fifty_one)).status == 422


# AC7 (bounds): at most two `origin` values, known origins only, UUID project values
@pytest.mark.parametrize(
    "query",
    [
        "origin=project&origin=operational&origin=project",
        "origin=archived",
        "project=not-a-uuid",
    ],
)
async def test_filter_bounds(app: FastAPI, world: World, query: str) -> None:
    owner = await world.browser(app, "owner")
    assert (await team_board(owner, PLATFORM, query)).status == 422
    assert (await team_column(owner, PLATFORM, "todo", query)).status == 422


# AC8 (KX-03): the people choices are the enabled Contributor and administrator members of the
# team, names only. A person outside the choices gives `invalid_reference`.
async def test_people_choices(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    result = await team_people(owner, PLATFORM)
    assert result.status == 200, result.body
    body = result.json()
    assert set(body) == {"items", "total", "next_cursor"}
    assert [item["name"] for item in body["items"]] == ["Contributor", "Owner"]
    for item in body["items"]:
        assert set(item) == {"id", "name"}
    assert body["total"] == 2
    page = (await team_people(owner, PLATFORM, "limit=1")).json()
    second = await team_people(owner, PLATFORM, f"limit=1&cursor={page['next_cursor']}")
    assert [item["name"] for item in second.json()["items"]] == ["Owner"]
    for outsider in ("admin", "stranger", "suspended"):
        query = f"assignment=people&assignee={world.users[outsider]}"
        result = await team_board(owner, PLATFORM, query)
        assert (result.status, result.json()) == (422, INVALID_REFERENCE), outsider


# AC8 adversarial: a people cursor of another team board does not open. The anchor person is
# eligible on both teams, so only the team binding of the cursor refuses it.
async def test_people_cursor_bound_to_team(app: FastAPI, world: World) -> None:
    for name in ("owner", "contributor"):
        await run(
            world.engine,
            "INSERT INTO team_membership (team_id, user_id, created_by) VALUES (:t, :u, :u)",
            t=DATA,
            u=world.users[name],
        )
    owner = await world.browser(app, "owner")
    page = (await team_people(owner, PLATFORM, "limit=1")).json()
    assert [item["name"] for item in page["items"]] == ["Contributor"]  # the anchor
    data_page = (await team_people(owner, DATA)).json()
    assert {item["name"] for item in data_page["items"]} >= {"Contributor", "Owner"}
    same = await team_people(owner, PLATFORM, f"cursor={page['next_cursor']}")
    assert same.status == 200, same.body
    assert [item["name"] for item in same.json()["items"]] == ["Owner"]
    result = await team_people(owner, DATA, f"cursor={page['next_cursor']}")
    assert (result.status, result.json()) == (400, INVALID_CURSOR)


async def _nine(world: World) -> list[uuid.UUID]:
    """Nine To Do cards: even indexes in Intranet, odd ones operational. Repeated titles give
    ties under the title sort."""
    ids = []
    for index in range(9):
        project = INTRANET if index % 2 == 0 else None
        ids.append(await add(world, PLATFORM, project, f"Card {index % 3}", rank=f"a{index}"))
    return ids


async def _page_through(browser: Browser, query: str, limit: int) -> list[str]:
    first = await team_board(browser, PLATFORM, f"{query}&limit={limit}")
    assert first.status == 200, first.body
    page = column(first.json(), "todo")
    ids = [card["id"] for card in page["items"]]
    while page["next_cursor"] is not None:
        result = await team_column(
            browser, PLATFORM, "todo", f"{query}&limit={limit}&cursor={page['next_cursor']}"
        )
        assert result.status == 200, result.body
        page = result.json()
        ids += [card["id"] for card in page["items"]]
    return ids


# AC9 (KX-04): with unchanged data, filtered paging gives each matching card once, in the order of
# a single read, under every sort
@pytest.mark.parametrize("sort", SORTS)
@pytest.mark.parametrize("query", [f"project={INTRANET}", "origin=operational", q("card 1")])
async def test_each_matching_card_once(app: FastAPI, world: World, sort: str, query: str) -> None:
    await _nine(world)
    owner = await world.browser(app, "owner")
    whole = column((await team_board(owner, PLATFORM, f"{sort}&{query}&limit=200")).json(), "todo")
    expected = [card["id"] for card in whole["items"]]
    assert 0 < len(expected) < 9
    assert await _page_through(owner, f"{sort}&{query}", 2) == expected
    assert whole["total"] == len(expected)


async def _cursor(browser: Browser, query: str, team: uuid.UUID = PLATFORM) -> str:
    body = (await team_board(browser, team, f"{query}&limit=2")).json()
    cursor: str = column(body, "todo")["next_cursor"]
    assert cursor
    return cursor


# AC9 (KX-04): a cursor used with another team board filter gives 400 invalid_cursor, so the
# cursor binds the project and origin filters
@pytest.mark.parametrize(
    ("issued", "used"),
    [
        (f"project={INTRANET}", ""),
        (f"project={INTRANET}", f"project={INTRANET}&project={RESEARCH}"),
        ("", f"project={INTRANET}"),
        ("origin=operational", "origin=project"),
        ("origin=operational", ""),
        ("", "origin=operational"),
        ("assignment=unassigned", ""),
        (q("card"), q("card 1")),
        ("sort=title", "sort=task_id"),
    ],
)
async def test_cursor_bound_to_filter(app: FastAPI, world: World, issued: str, used: str) -> None:
    await _nine(world)
    owner = await world.browser(app, "owner")
    cursor = await _cursor(owner, issued)
    result = await team_column(owner, PLATFORM, "todo", f"{used}&cursor={cursor}")
    assert (result.status, result.json()) == (400, INVALID_CURSOR)


# AC9 adversarial: the order of repeated values does not change the filter, and both origins are
# the same filter as no origin, so the cursor still opens
async def test_same_filter_other_spelling(app: FastAPI, world: World) -> None:
    await _nine(world)
    await add(world, PLATFORM, RESEARCH, "Card 0", rank="b0")
    owner = await world.browser(app, "owner")
    cursor = await _cursor(owner, f"project={INTRANET}&project={RESEARCH}")
    again = f"project={RESEARCH}&project={INTRANET}&project={RESEARCH}&cursor={cursor}"
    assert (await team_column(owner, PLATFORM, "todo", again)).status == 200
    plain = await _cursor(owner, "")
    both = f"origin=operational&origin=project&cursor={plain}"
    assert (await team_column(owner, PLATFORM, "todo", both)).status == 200


# AC9 adversarial: a team board cursor does not open on another team board, on another column or
# on the project board, and a project board cursor does not open on a team board
async def test_cursor_bound_to_board(app: FastAPI, world: World) -> None:
    await _nine(world)
    for index in range(3):
        await add(world, DATA, INTRANET, f"Data {index}", rank=f"a{index}")
    admin = await world.browser(app, "admin")
    platform = await _cursor(admin, "")
    other_team = await team_column(admin, DATA, "todo", f"cursor={platform}")
    assert (other_team.status, other_team.json()) == (400, INVALID_CURSOR)
    other_column = await team_column(admin, PLATFORM, "done", f"cursor={platform}")
    assert (other_column.status, other_column.json()) == (400, INVALID_CURSOR)
    on_project = await column_page(admin, INTRANET, "todo", f"cursor={platform}")
    assert (on_project.status, on_project.json()) == (400, INVALID_CURSOR)
    project_body = (await board(admin, INTRANET, "limit=2")).json()
    project_cursor = column(project_body, "todo")["next_cursor"]
    on_team = await team_column(admin, PLATFORM, "todo", f"cursor={project_cursor}")
    assert (on_team.status, on_team.json()) == (400, INVALID_CURSOR)


# AC9 adversarial (no Docker): the board kind is bound on its own. A cursor of a project board
# does not open in a team board context with the same scope ID, and the reverse.
def test_board_kind_bound_in_cursor() -> None:
    sealer = CursorSealer.random()
    scope, actor = uuid.uuid7(), uuid.uuid7()
    project = ColumnContext(scope, WorkflowState.TODO, BoardOrder(), DoneScope.RECENT, actor)
    team = ColumnContext(
        scope, WorkflowState.TODO, BoardOrder(), DoneScope.RECENT, actor, BoardFilter(), Board.TEAM
    )
    position = Position(uuid.uuid7(), 1, fingerprint(3, []), None)
    for issued, used in ((project, team), (team, project)):
        token = seal_cursor(sealer, issued, position)
        assert open_cursor(sealer, token, issued) == position
        with pytest.raises(InvalidCursorError):
            open_cursor(sealer, token, used)


# AC9 (DEC-40): a card that enters the loaded range gives 409 column_changed
async def test_card_enters_loaded_range(app: FastAPI, world: World) -> None:
    await _nine(world)
    owner = await world.browser(app, "owner")
    cursor = await _cursor(owner, "")
    await add(world, PLATFORM, None, "Early", rank="a")  # before every loaded card
    result = await team_column(owner, PLATFORM, "todo", f"cursor={cursor}")
    assert (result.status, result.json()) == (409, COLUMN_CHANGED)


# AC9 (DEC-40): a change of the total after the loaded range gives 409
async def test_total_changes(app: FastAPI, world: World) -> None:
    await _nine(world)
    owner = await world.browser(app, "owner")
    cursor = await _cursor(owner, "")
    await add(world, PLATFORM, None, "Late", rank="z")
    result = await team_column(owner, PLATFORM, "todo", f"cursor={cursor}")
    assert (result.status, result.json()) == (409, COLUMN_CHANGED)


async def _set_rank(world: World, task_id: uuid.UUID, rank: str) -> None:
    await run(
        world.engine, "UPDATE task SET team_board_rank = :r WHERE id = :id", r=rank, id=task_id
    )


# Round 2, AC9 (DEC-40): a reorder that changes the loaded range with the column total held
# fixed gives 409. One card enters the loaded range, or one loaded card leaves it. Only
# `team_board_rank` changes, and the test checks that the total stays the same.
@pytest.mark.parametrize(("moved", "rank"), [(5, "a00"), (0, "z")])
async def test_reorder_changes_loaded_range(
    app: FastAPI, world: World, moved: int, rank: str
) -> None:
    ids = await _nine(world)
    owner = await world.browser(app, "owner")
    first = column((await team_board(owner, PLATFORM, "limit=2")).json(), "todo")
    loaded = [card["id"] for card in first["items"]]
    await _set_rank(world, ids[moved], rank)
    after = column((await team_board(owner, PLATFORM, "limit=2")).json(), "todo")
    assert after["total"] == first["total"] == 9
    assert [card["id"] for card in after["items"]] != loaded
    result = await team_column(owner, PLATFORM, "todo", f"cursor={first['next_cursor']}")
    assert (result.status, result.json()) == (409, COLUMN_CHANGED)


# Round 2, AC9 (DEC-40): a reorder only among the cards after the loaded range keeps the loaded
# range and the total, so the next page follows without 409
async def test_reorder_after_loaded_range_pages(app: FastAPI, world: World) -> None:
    ids = await _nine(world)
    owner = await world.browser(app, "owner")
    first = column((await team_board(owner, PLATFORM, "limit=2")).json(), "todo")
    await _set_rank(world, ids[8], "a25")  # from the end to the middle of the unloaded cards
    result = await team_column(owner, PLATFORM, "todo", f"limit=50&cursor={first['next_cursor']}")
    assert result.status == 200, result.body
    assert result.json()["total"] == 9


# Round 2, AC6 and AC9 (KX-11): Sort by "time entered the current column", in an order that
# differs from the manual order, across pages of one card
@pytest.mark.parametrize("direction", ["asc", "desc"])
async def test_state_entered_at_sort_across_pages(
    app: FastAPI, world: World, direction: str
) -> None:
    ages = {"First rank": 2, "Second rank": 4, "Third rank": 1, "Fourth rank": 3}  # days ago
    for index, (title, days) in enumerate(ages.items()):
        task_id = await add(world, PLATFORM, None, title, rank=f"a{index}")
        await run(
            world.engine,
            "UPDATE task SET state_entered_at = now() - make_interval(days => :d) WHERE id = :id",
            d=days,
            id=task_id,
        )
    owner = await world.browser(app, "owner")
    oldest_first = sorted(ages, key=lambda title: -ages[title])
    expected = oldest_first if direction == "asc" else list(reversed(oldest_first))
    assert expected != list(ages)  # not the manual order
    query = f"sort=state_entered_at&dir={direction}"
    first = (await team_board(owner, PLATFORM, f"{query}&limit=1")).json()
    seen = card_titles(first)
    cursor = column(first, "todo")["next_cursor"]
    while cursor is not None:
        page = await team_column(owner, PLATFORM, "todo", f"{query}&limit=1&cursor={cursor}")
        assert page.status == 200, page.body
        seen += [card["title"] for card in page.json()["items"]]
        cursor = page.json()["next_cursor"]
    assert seen == expected


# AC9 adversarial (AT-16, DEC-40): a new task of a project that the reader cannot read changes
# nothing that the reader sees, so it gives no 409. The column change check is no oracle for
# hidden work.
async def test_hidden_card_gives_no_conflict(app: FastAPI, world: World) -> None:
    await _nine(world)
    contributor = await world.browser(app, "contributor")
    first = column((await team_board(contributor, PLATFORM, "limit=2")).json(), "todo")
    await add(world, PLATFORM, PRIVATE, "Hidden early", rank="a")
    await add(world, PLATFORM, PRIVATE, "Hidden late", rank="z")
    result = await team_column(
        contributor, PLATFORM, "todo", f"limit=50&cursor={first['next_cursor']}"
    )
    assert result.status == 200, result.body
    page = result.json()
    assert page["total"] == 9
    assert "Hidden" not in str(page)
    assert len(page["items"]) == 7


# AC9: the column route without a cursor reloads the first page with the same cards as the board
async def test_column_reload(app: FastAPI, world: World) -> None:
    await _nine(world)
    owner = await world.browser(app, "owner")
    body = (await team_board(owner, PLATFORM, "limit=3")).json()
    page = (await team_column(owner, PLATFORM, "todo", "limit=3")).json()
    assert [c["id"] for c in page["items"]] == [c["id"] for c in cards(body)]
    assert page["next_cursor"] is not None


# AC10 (packet 024 compatibility): a project board filter keeps the digest of packet 024, so the
# project board cursor payload is the same as before under the same sealing key
def test_project_board_digest_unchanged() -> None:
    person, team = uuid.uuid7(), uuid.uuid7()
    current = BoardFilter("x", AssignmentMode.PEOPLE, (person,), (team,))
    canonical = {"q": "x", "m": "people", "p": [str(person)], "t": [str(team)]}
    raw = json.dumps(canonical, ensure_ascii=False, separators=(",", ":"), sort_keys=True)
    assert filter_digest(current) == hashlib.sha256(raw.encode("utf-8")).hexdigest()


# AC10: the team board filters change the digest, each on its own
def test_team_filter_digest_differs() -> None:
    project = uuid.uuid7()
    plain = filter_digest(BoardFilter())
    digests = {
        plain,
        filter_digest(BoardFilter(projects=(project,))),
        filter_digest(BoardFilter(origins=(WorkOrigin.PROJECT,))),
        filter_digest(BoardFilter(origins=(WorkOrigin.OPERATIONAL,))),
        filter_digest(BoardFilter(projects=(project,), origins=(WorkOrigin.PROJECT,))),
    }
    assert len(digests) == 5
