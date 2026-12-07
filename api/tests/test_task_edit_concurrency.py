"""Concurrent edits, moves and assignments -- packet 019 AC6 and AC7.

D-05 and CON-01 (C): of two edits with the same revision, one succeeds and the other gets 409. A
detail edit and a move are unrelated and both succeed. A team change makes an older move scope
stale. NT-02 (C): two concurrent adds of one person give one row, one event and one notification.
The barrier makes both requests read the task before either locks it (adversarial).
"""

from __future__ import annotations

import asyncio
from typing import Any

import pytest
from fastapi import FastAPI

import pm.modules.tasks.service as task_service
from access_support import World
from detail_support import DATA, assign, count, events, new_task, notifications, patch_task
from task_support import move, task_row

TIMEOUT_SECONDS = 10


def _overlap(monkeypatch: pytest.MonkeyPatch, module: str, parties: int = 2) -> list[str]:
    """Each request waits at a barrier before it locks the task row, so all of them read first."""
    barrier = asyncio.Barrier(parties)
    arrivals: list[str] = []
    target = f"pm.modules.tasks.{module}._lock_task"

    original = task_service._lock_task

    async def lock_after_barrier(connection: Any, actor: Any, task_id: Any) -> Any:
        async with asyncio.timeout(TIMEOUT_SECONDS):
            await barrier.wait()
        arrivals.append("passed")
        return await original(connection, actor, task_id)

    monkeypatch.setattr(target, lock_after_barrier)
    return arrivals


# AC6 (AT-28): two edits with the same If-Match: exactly one succeeds, the other gets 409 with
# the winner's state. One edit event.
async def test_concurrent_edits(
    app: FastAPI, world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    owner = await world.browser(app, "owner")
    created = await new_task(owner)
    arrivals = _overlap(monkeypatch, "edit")
    other = await world.browser(app, "contributor")
    results = await asyncio.gather(
        patch_task(owner, created["id"], {"title": "Mine"}, if_match=1),
        patch_task(other, created["id"], {"title": "Yours"}, if_match=1),
    )
    assert arrivals == ["passed", "passed"]
    assert sorted(result.status for result in results) == [200, 409]
    winner = next(result for result in results if result.status == 200).json()["title"]
    loser = next(result for result in results if result.status == 409).json()
    assert loser["current"]["title"] == winner
    assert [e["action"] for e in await events(world.engine, created["id"])].count(
        "task.edited"
    ) == 1


# AC6 (CON-01, KX-08): a detail edit and a move of the same task both succeed. The edit changes
# only the detail revision, the move only the workflow revision.
async def test_edit_and_move_coexist(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    created = await new_task(owner)
    edited, moved = await asyncio.gather(
        patch_task(owner, created["id"], {"description": "Unrelated"}, if_match=1),
        move(await world.browser(app, "contributor"), created, "blocked"),
    )
    assert (edited.status, moved.status) == (200, 200)
    row = await task_row(world.engine, created["id"])
    assert (row["detail_revision"], row["workflow_revision"], row["scope_revision"]) == (2, 2, 1)
    assert (row["description"], row["workflow_state"]) == ("Unrelated", "blocked")


# AC6 (CON-01, KX-08 "changed scope requires reload"): after a team change, a move with the old
# scope revision gets 409, and the team change stays
async def test_team_change_makes_move_stale(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    created = await new_task(owner)
    assert (
        await patch_task(owner, created["id"], {"team_id": str(DATA)}, if_match=1)
    ).status == 200
    stale = await move(owner, created, "done")
    assert stale.status == 409
    assert stale.json()["current"]["scope_revision"] == 2
    assert (await task_row(world.engine, created["id"]))["workflow_state"] == "todo"


# AC7 adversarial (NT-02 unique pair): two concurrent adds of one person give one row, one event
# and one notification. One answer is 201, the other 200.
async def test_concurrent_double_assign(
    app: FastAPI, world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    owner = await world.browser(app, "owner")
    created = await new_task(owner)
    arrivals = _overlap(monkeypatch, "assignees")
    admin = await world.browser(app, "admin")
    results = await asyncio.gather(
        assign(owner, created["id"], world.users["contributor"]),
        assign(admin, created["id"], world.users["contributor"]),
    )
    assert arrivals == ["passed", "passed"]
    assert sorted(result.status for result in results) == [200, 201]
    assert await count(world.engine, "SELECT count(*) FROM task_assignment") == 1
    assert len(await notifications(world.engine, created["id"])) == 1
    actions = [event["action"] for event in await events(world.engine, created["id"])]
    assert actions.count("task.assignee_added") == 1
