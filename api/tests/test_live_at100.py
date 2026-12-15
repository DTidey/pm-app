"""AT-100, the Increment 2 part (DEC-45.15, R-001) -- packet 028 AC4.

C (AT-100, AC-27 rules 6 and 14): a watcher who cannot read restricted project R runs the same
session twice. In the second run, another user makes 50 changes to R tasks. The watcher disconnects
and reconnects in both runs. The frames are the same in both runs, and the refetches after the
reconnect return the same data. No frame carries a sequence number, a resume token, a count, a
field value or the disclosure revision. DEC-45.15: in Increment 2 the watcher is a project-board
watcher and a task-page watcher of project P. The team board run is Increment 3.
"""

from __future__ import annotations

from collections.abc import AsyncIterator
from typing import Any

import pytest
from fastapi import FastAPI

from access_support import World
from admin_support import PLATFORM
from detail_support import new_task, patch_task, read_task
from identity_support import Browser
from live_support import live_client
from subscription_support import (
    INTRANET,
    PRIVATE,
    board,
    clean,
    frames_for,
    running,
    subscribed,
    task_topic,
)
from task_support import board as read_board
from task_support import create_task

CHANGES = 50
VISIBLE_CHANGES = 1  # each run makes one visible change, the title edit of the shown task


@pytest.fixture
async def url(app: FastAPI) -> AsyncIterator[str]:
    async with running(app) as found:
        yield found


async def _hidden_changes(owner: Browser) -> None:
    """50 changes to R tasks: 25 creates and 25 edits."""
    edited = await new_task(owner, PLATFORM, PRIVATE, "Hidden")
    for number in range(CHANGES // 2 - 1):
        assert (await create_task(owner, PLATFORM, PRIVATE, f"Hidden {number}")).status == 201
    for number in range(CHANGES // 2):
        result = await patch_task(owner, edited["id"], {"title": f"Edit {number}"}, number + 1)
        assert result.status == 200


def _stable(board_body: dict[str, Any]) -> dict[str, Any]:
    """The board without the done-window cutoff, a clock value that differs between runs."""
    return {**board_body, "done_window": {**board_body["done_window"], "cutoff": None}}


async def _session(
    url: str, watcher: Browser, owner: Browser, task_id: str, revision: int, hidden: bool
) -> tuple[list[dict[str, Any]], dict[str, Any], dict[str, Any]]:
    """One run: watch, one visible change (and the hidden changes), disconnect, reconnect, watch
    again, refetch. Afterwards the visible change is undone with no watcher connected."""
    token = watcher.session_token
    assert token is not None
    frames: list[dict[str, Any]] = []
    # Round 2: the counter of the shown task before the run. The run must raise it by exactly its
    # one visible change, also when 50 hidden changes of other tasks run in between.
    before = await read_task(watcher, task_id)
    assert before.status == 200
    counter = before.json()["change_revision"]
    async with live_client(url, token) as client:
        await subscribed(client, "b", board(INTRANET))
        await subscribed(client, "t", task_topic(task_id))
        if hidden:
            await _hidden_changes(owner)
        result = await patch_task(owner, task_id, {"title": "Visible"}, revision)
        assert result.status == 200
        frames += await frames_for(client, 1.5)
    async with live_client(url, token) as client:
        await subscribed(client, "b", board(INTRANET))
        await subscribed(client, "t", task_topic(task_id))
        frames += await frames_for(client, 1.0)
    shown_board = await read_board(watcher, INTRANET)
    shown_task = await read_task(watcher, task_id)
    assert shown_board.status == shown_task.status == 200
    assert shown_task.json()["change_revision"] == counter + VISIBLE_CHANGES
    undo = await patch_task(owner, task_id, {"title": "Shown"}, revision + 1)
    assert undo.status == 200
    # The detail revision counts the visible changes of both runs, so it differs by design. Packet
    # 030: so does the change revision of this task. The check above holds its rise in each run.
    counters = {"detail_revision", "change_revision"}
    task_body = {key: item for key, item in shown_task.json().items() if key not in counters}
    return frames, _stable(shown_board.json()), task_body


# AC4 (AT-100, Increment 2 part): the two runs give the same frames and the same refetches. The
# frames hold only the visible change, with no sequence, resume token, count, value or revision
async def test_hidden_changes_are_invisible(app: FastAPI, world: World, url: str) -> None:
    owner = await world.browser(app, "owner")
    watcher = await world.browser(app, "contributor")
    shown = await new_task(owner, PLATFORM, INTRANET, "Shown")
    quiet = await _session(url, watcher, owner, shown["id"], 1, hidden=False)
    busy = await _session(url, watcher, owner, shown["id"], 3, hidden=True)
    assert busy == quiet
    assert quiet[0] == [
        {"type": "column.changed", "sub": "b", "column": "todo", "change": "detail"},
        {"type": "task.changed", "sub": "t", "task_id": shown["id"], "change": "detail"},
    ]
    assert clean(busy[0])
    assert all(set(item) <= {"type", "sub", "column", "change", "task_id"} for item in busy[0])
