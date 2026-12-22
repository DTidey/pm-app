"""Team board drag and reorder through the existing `board: team` paths -- packet 079 (I3-03).

`POST /api/v1/tasks/{id}/reorder` and `POST /api/v1/tasks/{id}/move` with `board: team`, read back
through the team board routes of packet 075. KX-04, KX-10 and KX-11 (C, DEC-23, DEC-24, DEC-27).
AT-95 (team board parts), AT-139 (team board) and AT-92 (team board, C part and P part).
"""

from __future__ import annotations

import uuid
from typing import Any

from fastapi import FastAPI

from access_support import World
from identity_support import Browser
from pm.operator.access_fixture import project_id, team_id
from task_support import (
    CARD_KEYS,
    NOT_FOUND,
    board,
    board_order,
    create_project,
    create_task,
    move,
    reorder,
    task_row,
    titles,
)
from team_board_support import card_titles, team_board, team_column

PLATFORM, DATA = team_id("Platform"), team_id("Data")
PRIVATE, FINANCE = project_id("Private budget"), project_id("Finance review")


async def _cards(
    browser: Browser, project: uuid.UUID | str | None, *names: str, team: uuid.UUID = PLATFORM
) -> dict[str, dict[str, Any]]:
    """Create tasks in To Do, in this order. Returns the cards by title."""
    created = {}
    for name in names:
        result = await create_task(browser, team, project, name)
        assert result.status == 201, result.body
        created[name] = result.json()
    return created


async def _setup(app: FastAPI, world: World) -> tuple[str, dict[str, Any]]:
    """A new organisation project with Platform tasks. A is in To Do. X, Y and Z are in In
    Progress, in this order on both boards (Move to puts each at the bottom)."""
    owner = await world.browser(app, "owner")
    project = (await create_project(owner, "Team order"))["id"]
    cards = await _cards(owner, project, "A", "X", "Y", "Z")
    for name in ("X", "Y", "Z"):
        moved = await move(owner, cards[name], "in_progress")
        assert moved.status == 200, moved.body
        cards[name] = moved.json()
    return project, cards


async def _shown(
    browser: Browser, project: str, state: str, query: str = ""
) -> tuple[list[str], list[str]]:
    """The column as the project board and the Platform team board show it to `browser`."""
    on_project = titles((await board(browser, project, query)).json(), state)
    on_team = card_titles((await team_board(browser, PLATFORM, query)).json(), state)
    return on_project, on_team


def _timeless(body: dict[str, Any]) -> dict[str, Any]:
    """The answer without the Done cutoff, which moves with the clock (KX-05)."""
    window = body.get("done_window")
    if window is None:
        return body
    return {**body, "done_window": {k: v for k, v in window.items() if k != "cutoff"}}


# AT-95 bullet 1 (team board), KX-04: a reorder on the team board changes only the team board,
# and a reorder on the project board changes only the project board. Bullet 7: after a reload.
async def test_at95_team_reorder_keeps_project_order(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    project = (await create_project(owner, "Per board"))["id"]
    cards = await _cards(owner, project, "A", "B", "C")
    result = await reorder(owner, cards["C"]["id"], board="team", to="top")
    assert result.status == 200, result.body
    assert set(result.json()) == CARD_KEYS  # no rank in the answer (AC-08 note 13)
    assert await _shown(owner, project, "todo") == (["A", "B", "C"], ["C", "A", "B"])
    assert (await reorder(owner, cards["A"]["id"], to="bottom")).status == 200
    assert await _shown(owner, project, "todo") == (["B", "C", "A"], ["C", "A", "B"])
    admin = await world.browser(app, "admin")  # a reload in a new session of another user
    assert await _shown(admin, project, "todo") == (["B", "C", "A"], ["C", "A", "B"])


# AT-95 bullet 3 (drag on a team board), KX-04, DEC-27: the drop position applies on the team
# board. On the project board the card goes to the bottom of the destination column.
async def test_at95_team_drag_places_at_drop(app: FastAPI, world: World) -> None:
    project, cards = await _setup(app, world)
    contributor = await world.browser(app, "contributor")
    drop = {"board": "team", "before_id": cards["X"]["id"], "after_id": cards["Y"]["id"]}
    result = await move(contributor, cards["A"], "in_progress", drop=drop)
    assert result.status == 200, result.body
    assert await _shown(contributor, project, "in_progress") == (
        ["X", "Y", "Z", "A"],
        ["X", "A", "Y", "Z"],
    )
    assert await _shown(contributor, project, "todo") == ([], [])
    admin = await world.browser(app, "admin")
    assert await _shown(admin, project, "in_progress") == (
        ["X", "Y", "Z", "A"],
        ["X", "A", "Y", "Z"],
    )


# AT-95 bullet 3: an operational card is on the team board only. A team board drop places it.
async def test_at95_operational_drop_on_team_board(app: FastAPI, world: World) -> None:
    contributor = await world.browser(app, "contributor")
    cards = await _cards(contributor, None, "Op", "P1", "P2")
    for name in ("P1", "P2"):
        moved = await move(contributor, cards[name], "blocked")
        assert moved.status == 200, moved.body
        cards[name] = moved.json()
    drop = {"board": "team", "after_id": cards["P1"]["id"]}
    assert (await move(contributor, cards["Op"], "blocked", drop=drop)).status == 200
    shown = (await team_board(contributor, PLATFORM)).json()
    assert card_titles(shown, "blocked") == ["Op", "P1", "P2"]
    assert next(c for c in shown["columns"][2]["items"] if c["title"] == "Op")["project"] is None


# AT-139 (team board), KX-11: with an active sort the client sends no drop position. The card goes
# to the bottom of the destination column on both boards. The sorted team board shows the sort,
# and clearing the sort shows the manual order with the card at the bottom.
async def test_at139_sorted_team_drop_goes_to_bottom(app: FastAPI, world: World) -> None:
    project, cards = await _setup(app, world)
    owner = await world.browser(app, "owner")
    assert (
        await reorder(owner, cards["Z"]["id"], column="in_progress", board="team", to="top")
    ).status == 200
    sorted_query = "sort=title&dir=desc"
    assert card_titles((await team_board(owner, PLATFORM, sorted_query)).json(), "in_progress") == [
        "Z",
        "Y",
        "X",
    ]
    assert (await move(owner, cards["A"], "in_progress")).status == 200
    assert await board_order(world.engine, "team", PLATFORM, "in_progress") == ["Z", "X", "Y", "A"]
    assert await board_order(world.engine, "project", project, "in_progress") == [
        "X",
        "Y",
        "Z",
        "A",
    ]
    assert card_titles((await team_board(owner, PLATFORM, sorted_query)).json(), "in_progress") == [
        "Z",
        "Y",
        "X",
        "A",
    ]
    manual = (await team_board(owner, PLATFORM)).json()
    assert card_titles(manual, "in_progress") == ["Z", "X", "Y", "A"]


# AT-139 bullet 1 is a client rule (no reorder controls while sorted). The column route of a
# sorted team board still pages in the sort, so the manual order of a reorder does not leak in.
async def test_at139_sorted_team_column_ignores_manual_order(app: FastAPI, world: World) -> None:
    _project, cards = await _setup(app, world)
    owner = await world.browser(app, "owner")
    assert (
        await reorder(owner, cards["X"]["id"], column="in_progress", board="team", to="bottom")
    ).status == 200
    page = (await team_column(owner, PLATFORM, "in_progress", "sort=title&dir=asc")).json()
    assert [item["title"] for item in page["items"]] == ["X", "Y", "Z"]
    manual = (await team_column(owner, PLATFORM, "in_progress")).json()
    assert [item["title"] for item in manual["items"]] == ["Y", "Z", "X"]


# AT-92 (team board, C part), AC-02, AC-08 note 11: a Portfolio viewer who knows the task and the
# team board sends reorder, Move to top and bottom and a column move with a team drop directly.
# Every request gets the answer of a missing task, and no order changes. The viewer is a member
# of Data, so membership alone gives no reorder.
async def test_at92_viewer_direct_team_requests_denied(app: FastAPI, world: World) -> None:
    admin = await world.browser(app, "admin")
    cards = await _cards(admin, FINANCE, "F1", "F2", team=DATA)
    before = [await task_row(world.engine, cards[name]["id"]) for name in ("F1", "F2")]
    viewer = await world.browser(app, "viewer")
    target = cards["F2"]
    attempts = [
        await reorder(viewer, target["id"], board="team", to="top"),
        await reorder(viewer, target["id"], board="team", to="bottom"),
        await reorder(viewer, target["id"], board="team", before_id=cards["F1"]["id"]),
        await move(viewer, target, "blocked", drop={"board": "team", "to": "top"}),
    ]
    for attempt in attempts:
        assert (attempt.status, attempt.json()) == (404, NOT_FOUND)
    after = [await task_row(world.engine, cards[name]["id"]) for name in ("F1", "F2")]
    assert after == before
    assert await board_order(world.engine, "team", DATA, "todo") == ["F1", "F2"]


# AT-92 (team board, C part), AC-18: a granted Contributor reorders restricted project cards on
# the team board. A member without access to the project sees no change on reload, and no sign
# of the hidden cards, their positions or their number.
async def test_at92_hidden_reorder_leaves_no_sign(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")  # granted to Private budget
    contributor = await world.browser(app, "contributor")  # a Platform member without the grant
    visible = await _cards(owner, None, "V1", "V2")
    hidden = await _cards(owner, PRIVATE, "H1", "H2")
    seen_before = await team_board(contributor, PLATFORM)
    column_before = await team_column(contributor, PLATFORM, "todo", "limit=1")
    for card in hidden.values():
        assert card["title"] not in seen_before.body.decode()
    result = await reorder(owner, hidden["H2"]["id"], board="team", to="top")
    assert result.status == 200, result.body
    assert (
        await reorder(owner, hidden["H1"]["id"], board="team", before_id=visible["V1"]["id"])
    ).status == 200
    assert await board_order(world.engine, "team", PLATFORM, "todo") == ["H2", "V1", "H1", "V2"]
    seen_after = await team_board(contributor, PLATFORM)
    assert seen_after.status == 200
    assert _timeless(seen_after.json()) == _timeless(seen_before.json())
    assert card_titles(seen_after.json(), "todo") == ["V1", "V2"]
    # DEC-40: the loaded range of the contributor did not change, so the cursor of the earlier page
    # still reads the next page. A 409 would be a sign of the hidden reorder.
    cursor = column_before.json()["next_cursor"]
    following = await team_column(contributor, PLATFORM, "todo", f"limit=1&cursor={cursor}")
    assert following.status == 200, following.body
    assert [item["title"] for item in following.json()["items"]] == ["V2"]
    assert following.json()["total"] == 2
    owner_view = card_titles((await team_board(owner, PLATFORM)).json(), "todo")
    assert owner_view == ["H2", "V1", "H1", "V2"]


# AT-92 (team board, P part), AC-08 note 12: a reorder or a team drop that names a hidden
# neighbour gets the same answer as for a missing card. A reorder of the hidden card itself gets
# the answer of a missing task.
async def test_at92_hidden_neighbour_same_as_missing(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    contributor = await world.browser(app, "contributor")
    visible = await _cards(owner, None, "V1", "V2")
    hidden = (await _cards(owner, PRIVATE, "H"))["H"]
    named = await reorder(contributor, visible["V2"]["id"], board="team", before_id=hidden["id"])
    missing = await reorder(contributor, visible["V2"]["id"], board="team", before_id=uuid.uuid7())
    assert named.status == missing.status == 409
    assert named.body == missing.body
    assert hidden["id"] not in named.body.decode()
    dropped = await move(contributor, visible["V2"], "blocked",
                         drop={"board": "team", "before_id": hidden["id"]})  # fmt: skip
    gone = await move(contributor, visible["V2"], "blocked",
                      drop={"board": "team", "before_id": str(uuid.uuid7())})  # fmt: skip
    assert (dropped.status, dropped.body) == (gone.status, gone.body)
    itself = await reorder(contributor, hidden["id"], board="team", to="top")
    absent = await reorder(contributor, uuid.uuid7(), board="team", to="top")
    assert (itself.status, itself.json()) == (absent.status, absent.json()) == (404, NOT_FOUND)


# Adversarial (KX-10, AC-08 note 13): Move to top on the team board uses the whole column, with
# the cards that the actor cannot read. The answer holds no rank.
async def test_move_to_top_uses_whole_team_column(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    contributor = await world.browser(app, "contributor")
    hidden = await _cards(owner, PRIVATE, "H")
    visible = await _cards(owner, None, "V1", "V2")
    assert await board_order(world.engine, "team", PLATFORM, "todo") == ["H", "V1", "V2"]
    result = await reorder(contributor, visible["V2"]["id"], board="team", to="top")
    assert result.status == 200, result.body
    assert "rank" not in result.body.decode()
    assert await board_order(world.engine, "team", PLATFORM, "todo") == ["V2", "H", "V1"]
    assert card_titles((await team_board(contributor, PLATFORM)).json()) == ["V2", "V1"]
    assert hidden["H"]["id"] not in result.body.decode()


# Adversarial (KX-10): a team board reorder that names another column than the one the card is
# in gets 409 with the current card. Neither board changes.
async def test_team_reorder_in_wrong_column(app: FastAPI, world: World) -> None:
    project, cards = await _setup(app, world)
    owner = await world.browser(app, "owner")
    before = await _shown(owner, project, "in_progress")
    result = await reorder(owner, cards["A"]["id"], column="in_progress", board="team", to="top")
    assert (result.status, result.json()["current"]["status"]) == (409, "todo")
    assert await _shown(owner, project, "in_progress") == before
    assert await _shown(owner, project, "todo") == (["A"], ["A"])
