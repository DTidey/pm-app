"""The live task page: delivery and the late commit -- packet 030 AC4 and AC5.

RT-01 and RT-03 (C): a change of another user reaches an open task page, and the reload names the
actor. DEC-29.1 (C): the frame holds identifiers only. DEC-45.9 (C): `change_revision` rises in
commit order, so a change cannot hide from an editor that opened while its transaction ran.
Spec 025, "Build plan", 030, the New test: a transaction that starts before the editor opens and
commits after it. The activity entry of that change sorts before the editor read (`occurred_at` is
the transaction start time), but the counter still rises.
"""

from __future__ import annotations

import asyncio
import datetime
from collections.abc import AsyncIterator
from typing import Any

import pytest
from fastapi import FastAPI
from sqlalchemy import text

from access_support import World, value
from detail_support import assign, events, new_task, patch_task, read_task
from identity_support import Browser
from live_support import live_client
from lock_wait_support import backend_pid, wait_until_blocked_by
from subscription_support import (
    INTRANET,
    clean,
    frames_for,
    next_frame,
    running,
    subscribed,
    task_topic,
    token_of,
)
from task_support import move


@pytest.fixture
async def url(app: FastAPI) -> AsyncIterator[str]:
    async with running(app) as found:
        yield found


async def _detail(browser: Browser, task_id: str) -> dict[str, Any]:
    result = await read_task(browser, task_id)
    assert result.status == 200, result.body
    found: dict[str, Any] = result.json()
    return found


def _frame(task_id: str, change: str) -> dict[str, Any]:
    return {"type": "task.changed", "sub": "t", "task_id": task_id, "change": change}


# AC4 (RT-01, RT-03, AT-62.5, AT-62.19, AT-62.20, AT-63.1): an assignee change, an edit and a move
# of the owner each reach the task subscriber as one frame with identifiers only. The next read
# shows the raised counter and the owner as the last actor.
async def test_changes_reach_the_task_page(app: FastAPI, world: World, url: str) -> None:
    owner = await world.browser(app, "owner")
    reader = await world.browser(app, "contributor")
    task_id = (await new_task(owner, project=INTRANET, title="Live"))["id"]
    owner_ref = {"id": str(world.users["owner"]), "name": "Owner"}
    async with live_client(url, await token_of(world, app, "contributor")) as watcher:
        await subscribed(watcher, "t", task_topic(task_id))
        assert (await assign(owner, task_id, world.users["contributor"])).status in (200, 201)
        assert await next_frame(watcher) == _frame(task_id, "detail")
        shown = await _detail(reader, task_id)
        assert (shown["change_revision"], shown["updated_by"]) == (2, owner_ref)
        assert [person["name"] for person in shown["assignees"]] == ["Contributor"]
        assert (await patch_task(owner, task_id, {"title": "Edited"}, if_match=1)).status == 200
        assert await next_frame(watcher) == _frame(task_id, "detail")
        shown = await _detail(reader, task_id)
        assert (shown["title"], shown["change_revision"]) == ("Edited", 3)
        assert (await move(owner, shown, "blocked")).status == 200
        assert await next_frame(watcher) == _frame(task_id, "workflow")
        shown = await _detail(reader, task_id)
        assert (shown["status"], shown["change_revision"], shown["updated_by"]) == (
            "blocked",
            4,
            owner_ref,
        )
        rest = await frames_for(watcher, 0.5)
    assert rest == []
    assert clean([_frame(task_id, "detail"), _frame(task_id, "workflow")])


# AC5 (spec 025, "Build plan", 030, New): the assignee change of the administrator starts its
# transaction, then waits for the task row. The editor of the contributor reads the task in that
# time. The write then commits. Its activity entry sorts before the editor read, but the counter
# is higher than the value that the editor read, and the last actor is the administrator. Round 2:
# the writer is a third user, not the creator (owner) and not the editor, so a reload that kept
# the actor of the create cannot pass. The subscriber gets the frame only after the commit.
async def test_late_commit_still_raises_the_counter(app: FastAPI, world: World, url: str) -> None:
    owner = await world.browser(app, "owner")
    editor = await world.browser(app, "contributor")
    writer = await world.browser(app, "admin")
    task_id = (await new_task(owner, project=INTRANET, title="Late"))["id"]
    async with live_client(url, await token_of(world, app, "contributor")) as watcher:
        await subscribed(watcher, "t", task_topic(task_id))
        async with world.engine.connect() as holder:
            transaction = await holder.begin()
            await holder.execute(
                text("SELECT 1 FROM task WHERE id = :id FOR UPDATE"), {"id": task_id}
            )
            pid = await backend_pid(holder)
            write = asyncio.create_task(assign(writer, task_id, world.users["owner"]))
            await wait_until_blocked_by(world.engine, pid)
            opened = await _detail(editor, task_id)  # the editor opens: its base
            opened_at = await value(world.engine, "SELECT clock_timestamp()")
            assert await frames_for(watcher, 0.3) == []  # nothing committed yet
            await transaction.rollback()
        result = await write
        assert result.status in (200, 201), result.body
        assert await next_frame(watcher) == _frame(task_id, "detail")
    reloaded = await _detail(editor, task_id)
    assert opened["change_revision"] == 1
    assert opened["updated_by"] == {"id": str(world.users["owner"]), "name": "Owner"}
    assert reloaded["change_revision"] > opened["change_revision"]
    assert reloaded["change_revision"] == 2
    assert reloaded["updated_by"] == {"id": str(world.users["admin"]), "name": "Admin"}
    # The reason for the counter: the entry of the late commit sorts before the editor read
    added = [
        row for row in await events(world.engine, task_id) if row["action"] == "task.assignee_added"
    ]
    assert len(added) == 1
    occurred = datetime.datetime.fromisoformat(added[0]["occurred_at"])
    assert occurred < opened_at
    # D-05, CON-01: the editor still saves with its base detail revision
    saved = await patch_task(
        editor, task_id, {"title": "Saved"}, if_match=opened["detail_revision"]
    )
    assert saved.status == 200, saved.body
