"""AT-92, the viewer and project-board parts (DEC-45.15, R-005) -- packet 028 round 2 (finding 9).

C (AT-92, AC-02, AC-08, AC-18): a Portfolio viewer who knows task and board IDs sends reorder
requests directly. Every request is denied and no order changes. A granted Contributor reorders
cards on a restricted project board. On reload, a Contributor without access sees no change and
no sign of the hidden cards, their positions or their number. The live part (no reorder frame)
is in `test_live_frames.py`. Move to top and the column move were tested before this packet
(`test_task_reorder_api.py`, `test_task_move_api.py`).
"""

from __future__ import annotations

import uuid
from typing import Any

import pytest
from fastapi import FastAPI

from access_support import World
from admin_support import DATA, PLATFORM
from detail_support import read_task
from identity_support import Browser
from pm.operator.access_fixture import project_id
from subscription_support import INTRANET, PRIVATE
from task_support import NOT_FOUND, board, insert_task, reorder, task_row

FINANCE = project_id("Finance review")  # restricted, the viewer has a person grant


async def _two_cards(world: World) -> tuple[uuid.UUID, uuid.UUID]:
    """Cards A (rank a0) and B (rank a1) in the To Do column of Finance review."""
    by = world.users["admin"]
    first = await insert_task(world.engine, DATA, FINANCE, title="A", rank="a0", created_by=by)
    second = await insert_task(world.engine, DATA, FINANCE, title="B", rank="a1", created_by=by)
    return first, second


# Finding 9 (AT-92 viewer part): Move to bottom, Move up and Move down are denied as not found,
# and no order changes
@pytest.mark.parametrize("move", ["bottom", "up", "down"])
async def test_viewer_reorder_moves(app: FastAPI, world: World, move: str) -> None:
    first, second = await _two_cards(world)
    viewer = await world.browser(app, "viewer")
    before = [await task_row(world.engine, first), await task_row(world.engine, second)]
    if move == "bottom":
        result = await reorder(viewer, first, to="bottom")
    elif move == "up":  # B moves above A: A is the card after it
        result = await reorder(viewer, second, after_id=first)
    else:  # A moves below B: B is the card before it
        result = await reorder(viewer, first, before_id=second)
    assert (result.status, result.json()) == (404, NOT_FOUND)
    after = [await task_row(world.engine, first), await task_row(world.engine, second)]
    assert after == before


def _stable(body: dict[str, Any]) -> dict[str, Any]:
    """A board without the done-window cutoff, a clock value."""
    return {**body, "done_window": {**body["done_window"], "cutoff": None}}


async def _reads(contributor: Browser, shown: uuid.UUID, hidden: uuid.UUID) -> list[Any]:
    """Every read of the ungranted Contributor that touches the two projects."""
    intranet = await board(contributor, INTRANET)
    private = await board(contributor, PRIVATE)
    shown_task = await read_task(contributor, shown)
    hidden_task = await read_task(contributor, hidden)
    return [
        (intranet.status, _stable(intranet.json())),
        (private.status, private.json()),
        (shown_task.status, shown_task.json()),
        (hidden_task.status, hidden_task.json()),
    ]


# Finding 9 (AT-92 project-board part): the owner reorders cards of the restricted Private budget
# board. The reads of a Contributor without access are equal before and after: no change, and no
# hidden position or count
async def test_ungranted_reads_unchanged(app: FastAPI, world: World) -> None:
    by = world.users["owner"]
    hidden = [
        await insert_task(
            world.engine, PLATFORM, PRIVATE, title=f"H{n}", rank=f"a{n}", created_by=by
        )
        for n in range(3)
    ]
    shown = await insert_task(world.engine, PLATFORM, INTRANET, title="Shown", created_by=by)
    owner = await world.browser(app, "owner")
    contributor = await world.browser(app, "contributor")
    before = await _reads(contributor, shown, hidden[2])
    assert (await reorder(owner, hidden[2], to="top")).status == 200
    assert (await reorder(owner, hidden[0], before_id=hidden[1])).status == 200
    after = await _reads(contributor, shown, hidden[2])
    assert after == before
    assert before[1] == (404, NOT_FOUND) and before[3] == (404, NOT_FOUND)
