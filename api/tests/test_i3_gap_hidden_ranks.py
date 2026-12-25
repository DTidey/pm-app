"""Increment 3 Gap tests of AT-104, hidden cards in a team board column -- packet 122 (test-only).

C (AT-104, AC-08 note 13, AC-27, AC-18): a reader R1, a Platform Contributor without a grant to
Private budget, reads and watches the To Do column of the Platform team board. The column holds
readable cards and hidden Private budget cards. Hidden writes, the rank maintenance (the rank
repair of ARCHITECTURE.md 5.3) and every team board answer leave no sign of the hidden cards and
no rank value.

Every negative assertion has a positive control in the same test.
"""

from __future__ import annotations

import uuid
from collections.abc import AsyncIterator
from typing import Any

import pytest
from fastapi import FastAPI

from access_support import World, run, value
from detail_support import INTRANET, PLATFORM, PRIVATE, new_task
from identity_support import Browser
from live_support import live_client
from pm.modules.tasks.ranks import RANK_REPAIR_LENGTH
from subscription_support import frames_for, next_frame, running, subscribed, token_of
from task_support import board_order, create_task, move, reorder
from team_board_support import card_titles, team_board, team_column
from test_live_team_board import column, team

LONG_RANK = "a0" + "V" * 80  # longer than RANK_REPAIR_LENGTH: the next placement repairs


@pytest.fixture
async def url(app: FastAPI) -> AsyncIterator[str]:
    async with running(app) as found:
        yield found


def _timeless(body: dict[str, Any]) -> dict[str, Any]:
    """The board without the done-window cutoff, a clock value."""
    return {**body, "done_window": {**body["done_window"], "cutoff": None}}


async def _read(browser: Browser) -> dict[str, Any]:
    result = await team_board(browser, PLATFORM)
    assert result.status == 200, result.body
    body: dict[str, Any] = result.json()
    return body


async def _column(owner: Browser) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Two readable cards and two hidden Private budget cards in To Do, in the order V1, H1, V2,
    H2 on the team board."""
    v1 = await new_task(owner, PLATFORM, INTRANET, "V1")
    h1 = await new_task(owner, PLATFORM, PRIVATE, "H1")
    v2 = await new_task(owner, PLATFORM, INTRANET, "V2")
    h2 = await new_task(owner, PLATFORM, PRIVATE, "H2")
    return [v1, v2], [h1, h2]


async def _team_ranks(world: World) -> dict[str, str]:
    found: dict[str, str] = await value(
        world.engine,
        "SELECT json_object_agg(title, team_board_rank) FROM task WHERE team_id = :team",
        team=PLATFORM,
    )
    return found


# AT-104.6: R1 has read the team board. Another user inserts a hidden card and moves a hidden card
# to the bottom. The refetched team board and column page of R1 do not change. The whole column
# order changed, so the hidden writes ran
async def test_at104_6_hidden_insert_and_bottom_move_leave_r1_order(
    app: FastAPI, world: World
) -> None:
    owner, reader = await world.browser(app, "owner"), await world.browser(app, "contributor")
    _shown, hidden = await _column(owner)
    before = await _read(reader)
    page_before = await team_column(reader, PLATFORM, "todo")
    assert card_titles(before) == ["V1", "V2"]
    assert (await create_task(owner, PLATFORM, PRIVATE, "H3")).status == 201
    assert (await reorder(owner, hidden[0]["id"], board="team", to="bottom")).status == 200
    assert await board_order(world.engine, "team", PLATFORM, "todo") == [
        "V1", "V2", "H2", "H3", "H1",
    ]  # fmt: skip
    after = await _read(reader)
    page_after = await team_column(reader, PLATFORM, "todo")
    assert _timeless(after) == _timeless(before)
    assert page_after.json() == page_before.json()
    assert card_titles(await _read(owner)) == ["V1", "V2", "H2", "H3", "H1"]


# AT-104.4, AT-104.7: a hidden card has a rank that starts a rank repair. A hidden write (Move to
# top of a hidden card) runs the rank maintenance on the column. R1, on the team board, gets no
# frame, and the refetched order of R1 does not change. The granted owner gets the order frame,
# and the readable cards got new rank keys, so the repair ran on the whole column
async def test_at104_4_7_rank_repair_by_hidden_write(app: FastAPI, world: World, url: str) -> None:
    owner, reader = await world.browser(app, "owner"), await world.browser(app, "contributor")
    _shown, hidden = await _column(owner)
    await run(
        world.engine,
        "UPDATE task SET team_board_rank = :rank WHERE id = :id",
        rank=LONG_RANK,
        id=uuid.UUID(hidden[0]["id"]),
    )
    ranks_before = await _team_ranks(world)
    before = await _read(reader)
    r1, granted = await token_of(world, app, "contributor"), await token_of(world, app, "owner")
    async with live_client(url, r1) as watcher, live_client(url, granted) as other:
        await subscribed(watcher, "r", team(PLATFORM))
        await subscribed(other, "g", team(PLATFORM))
        assert (await reorder(owner, hidden[1]["id"], board="team", to="top")).status == 200
        seen = await next_frame(other)
        frames = await frames_for(watcher, 1.5)
    assert seen == column("g", "todo", "order")
    assert frames == []  # AT-104.4
    ranks_after = await _team_ranks(world)
    assert max(len(rank) for rank in ranks_after.values()) <= RANK_REPAIR_LENGTH
    assert ranks_after["V1"] != ranks_before["V1"] and ranks_after["V2"] != ranks_before["V2"]
    assert _timeless(await _read(reader)) == _timeless(before)  # AT-104.7
    assert card_titles(await _read(owner)) == ["H2", "V1", "H1", "V2"]


def _rank_leaks(found: Any, ranks: set[str]) -> list[str]:
    """Every key that names a rank and every string value that equals a stored rank."""
    if isinstance(found, dict):
        named = [key for key in found if "rank" in key.lower()]
        return named + [leak for item in found.values() for leak in _rank_leaks(item, ranks)]
    if isinstance(found, list):
        return [leak for item in found for leak in _rank_leaks(item, ranks)]
    return [found] if isinstance(found, str) and found in ranks else []


async def _all_ranks(world: World) -> set[str]:
    found: list[str] = await value(
        world.engine,
        "SELECT json_agg(r) FROM (SELECT team_board_rank AS r FROM task"
        " UNION SELECT project_board_rank FROM task) AS ranks",
    )
    return set(found)


# AT-104.9: team board reads, column pages, reorder answers, team board drops and their 409
# answers. No answer contains a rank value or a rank key. Each answer has its expected status, so
# each check reads a real answer
async def test_at104_9_no_answer_contains_a_rank(app: FastAPI, world: World) -> None:
    owner, reader = await world.browser(app, "owner"), await world.browser(app, "contributor")
    shown, hidden = await _column(owner)
    other = await new_task(owner, PLATFORM, INTRANET, "In progress")
    assert (await move(owner, other, "in_progress")).status == 200
    answers = [(await team_board(browser, PLATFORM), 200) for browser in (owner, reader)]
    first = await team_column(reader, PLATFORM, "todo", "limit=1")
    cursor = first.json()["next_cursor"]
    following = await team_column(reader, PLATFORM, "todo", f"cursor={cursor}")
    answers += [(first, 200), (following, 200)]
    answers.append((await reorder(reader, shown[1]["id"], board="team", to="top"), 200))
    named = {"before_id": hidden[0]["id"]}
    answers.append((await reorder(reader, shown[0]["id"], board="team", **named), 409))
    drop = {"board": "team", "before_id": other["id"]}
    answers.append((await move(reader, shown[0], "in_progress", drop=drop), 200))
    answers.append((await move(reader, shown[0], "blocked", drop=drop), 409))  # stale revision
    hidden_drop = {"board": "team", "before_id": hidden[1]["id"]}
    answers.append((await move(reader, shown[1], "in_progress", drop=hidden_drop), 409))
    ranks = await _all_ranks(world)
    some = next(iter(ranks))
    assert _rank_leaks({"x": [some], "team_board_rank": 1}, ranks) == ["team_board_rank", some]
    assert [result.status for result, _expected in answers] == [code for _r, code in answers]
    for result, _expected in answers:
        assert _rank_leaks(result.json(), ranks) == [], result.body
    assert "current" in answers[5][0].json() and "current" in answers[7][0].json()
