"""The bulk write under concurrency -- packet 087 AC6 and AC7 (I3-09, spec 065 section e).

AT-106 (C, AC-28, DEC-47.2): the bulk team change of three tasks runs against a concurrent
revocation in both orders. When the revocation commits first, the write is rejected and nothing
commits. When the write commits first, it stays and the next request is denied. DEC-29.4 (C): the
lock order of both bulk actions, and concurrent bulk and single writes with barriers and holds.
Spec 065 section g: the `timeouts` of the bulk write, tested with the disclosure lock held.
No sleeps: holds, barriers and lock waits (`pg_stat_activity`).
"""

from __future__ import annotations

import asyncio
import uuid
from typing import Any

import pytest
from fastapi import FastAPI
from sqlalchemy import event, text
from sqlalchemy.ext.asyncio import AsyncEngine

import pm.modules.tasks.assignees as assignees_module
import pm.modules.tasks.bulk as bulk_module
import pm.modules.tasks.bulk_checks as bulk_checks
import pm.modules.tasks.service as task_service
import pm.modules.users.service as users_service
import test_lock_order_board as board
from access_support import World
from admin_support import revision, send
from bulk_support import bulk, preview, rejected, replace_body, revisions_of, stale, team_body
from detail_support import (
    DATA,
    INTRANET,
    PLATFORM,
    RESEARCH,
    assign,
    assigned_names,
    events,
    new_task,
)
from lock_support import ADVISORY, EXCLUSIVE, LockRecorder, assert_dec_29_4
from pm.modules.tasks.assignees import add_assignee
from pm.modules.tasks.bulk import run_bulk
from pm.modules.tasks.bulk_schemas import AssigneeReplacementWrite, TeamChangeWrite
from pm.modules.tasks.enums import WorkflowState
from pm.modules.tasks.ranks import Board, Column
from pm.policy.write import Timeouts
from task_support import FORBIDDEN, move, task_row
from test_lock_order_board import NO_KEY_UPDATE, SHARE, UPDATE, _new, _only_write
from test_lock_order_concurrency import _Overlap, _spy_on_retries
from test_project_link_access import GRANT_REMOVAL, _grant_result, _revoke, _revoke_first
from test_task_team_access import Hold, _hold_after, _ordered

pgrowlocks, runtime, recorder = board.pgrowlocks, board.runtime, board.recorder
REVISION = "disclosure_revision"


def _team_columns(*teams: uuid.UUID) -> list[Any]:
    keys = sorted(
        {Column(Board.TEAM, team, state).lock_key for team in teams for state in WorkflowState}
    )
    return [(3, ADVISORY, key, EXCLUSIVE) for key in keys]


# ---- AC7: the lock order (DEC-29.4) ----


# AC7 (DEC-29.4, spec 065 section e steps 1 to 4): a team change takes disclosure_revision
# FOR UPDATE first, the projects FOR SHARE in ID order, every column of the old and the new team
# boards in key order, then the task rows in ID order, and the outbox lock last. No upgrade
async def test_team_change_lock_order(
    world: World, runtime: AsyncEngine, recorder: LockRecorder
) -> None:
    made = [await _new(runtime, world, f"Locked {n}") for n in range(2)]
    made.append(await _new(runtime, world, "Research", project=RESEARCH))
    ids = [task.id for task in made]
    body = TeamChangeWrite(
        action="change_team", task_ids=ids, team_id=DATA, change_revisions=[1, 1, 1]
    )
    recorder.clear()
    await run_bulk(runtime, await world.actor("owner"), body)
    write = _only_write(recorder)
    assert_dec_29_4(write)
    records = write.records()
    assert records[0] == (1, REVISION, "row", UPDATE)
    projects = [record for record in records if record[1] == "project"]
    assert projects == [(2, "project", key, SHARE) for key in sorted([INTRANET, RESEARCH])]
    assert [record for record in records if record[0] == 3] == _team_columns(PLATFORM, DATA)
    tasks = [record for record in records if record[0] == 4]
    assert tasks == [(4, "task", task_id, NO_KEY_UPDATE) for task_id in sorted(ids)]
    assert records[-1][2] == board.OUTBOX[0][2]


# AC7 (DEC-29.4): a replacement takes disclosure_revision FOR SHARE (no access change), the
# project, no column, the task rows in ID order, then the `user` and assignment rows (step 5)
async def test_replacement_lock_order(
    world: World, runtime: AsyncEngine, recorder: LockRecorder
) -> None:
    owner = await world.actor("owner")
    made = [await _new(runtime, world, f"Assigned {n}") for n in range(3)]
    ids = sorted(task.id for task in made)
    x, y = world.users["contributor"], world.users["stranger"]
    for task_id in ids:
        await add_assignee(runtime, owner, task_id, x)
    body = AssigneeReplacementWrite(
        action="replace_assignee",
        task_ids=ids,
        remove_user_id=x,
        add_user_id=y,
        change_revisions=[2, 2, 2],
    )
    recorder.clear()
    await run_bulk(runtime, owner, body)
    write = _only_write(recorder)
    assert_dec_29_4(write)
    records = write.records()
    assert records[0] == (1, REVISION, "row", SHARE)
    assert [record[0] for record in records if record[0] == 3] == []
    tasks = [record for record in records if record[0] == 4]
    assert tasks == [(4, "task", task_id, NO_KEY_UPDATE) for task_id in ids]
    users = [record[2] for record in records if record[1] == "user"]
    assert users == sorted({owner.user_id, y})


# ---- AC6: AT-106, the bulk team change against a revocation (AC-28) ----


async def _research_tasks(app: FastAPI, world: World) -> tuple[Any, list[str], dict[str, Any]]:
    """Three Research tasks that the contributor reads through the Platform grant."""
    owner = await world.browser(app, "owner")
    ids = [(await new_task(owner, PLATFORM, RESEARCH, f"AT-106 {n}"))["id"] for n in range(3)]
    contributor = await world.browser(app, "contributor")
    rows = {task_id: await task_row(world.engine, task_id) for task_id in ids}
    return contributor, ids, rows


async def _nothing_committed(world: World, ids: list[str], rows: dict[str, Any]) -> None:
    for task_id in ids:
        assert await task_row(world.engine, task_id) == rows[task_id]
        assert [item["action"] for item in await events(world.engine, task_id)] == ["task.created"]


# AC6 (AT-106): a grant removal, in both orders. Revocation first: the contributor no longer
# reads the three tasks, so the batch is refused (`not_found`) and nothing commits. Write first:
# the team change commits, and the next request of the contributor gets `not_found`
@pytest.mark.parametrize("first", ["revocation", "bulk"])
async def test_at106_bulk_team_change_grant_removal(
    app: FastAPI, world: World, monkeypatch: pytest.MonkeyPatch, first: str
) -> None:
    contributor, ids, rows = await _research_tasks(app, world)
    body = team_body(ids, DATA)
    revisions = await revisions_of(contributor, body)
    params = {"project": RESEARCH, "team": PLATFORM}
    start = await revision(world.engine)
    if first == "revocation":
        hold = Hold()
        removal = _revoke(world, GRANT_REMOVAL, hold, **params)
        result = await _revoke_first(world, hold, removal, bulk(contributor, body, revisions))
        expected = rejected((0, "not_found"), (1, "not_found"), (2, "not_found"))
        assert (result.status, result.json()) == (422, expected)
        await _nothing_committed(world, ids, rows)
        assert await revision(world.engine) == start + 1  # the revocation only
        return
    hold = _hold_after(monkeypatch, bulk_module, "bump_disclosure_revision")
    result, _ = await _ordered(
        world, hold, bulk(contributor, body, revisions), _grant_result(world, params)
    )
    assert result.status == 200, result.body
    assert {(await task_row(world.engine, t))["team_id"] for t in ids} == {str(DATA)}
    assert await revision(world.engine) == start + 2
    after = await preview(contributor, team_body(ids, PLATFORM))
    assert after.status == 422 and after.json()["items"][0]["reason"] == "not_found"


# AC6 (AT-106): a downgrade to Portfolio viewer, in both orders. Revocation first: 403 and
# nothing commits. Write first: the change stays and the next request gets 403
@pytest.mark.parametrize("first", ["revocation", "bulk"])
async def test_at106_bulk_team_change_downgrade(
    app: FastAPI, world: World, monkeypatch: pytest.MonkeyPatch, first: str
) -> None:
    contributor, ids, rows = await _research_tasks(app, world)
    body = team_body(ids, DATA)
    revisions = await revisions_of(contributor, body)
    admin = await world.browser(app, "admin")
    path = f"/api/v1/users/{world.users['contributor']}"
    downgrade = send(admin, "PATCH", path, {"role": "portfolio_viewer"})
    if first == "revocation":
        hold = _hold_after(monkeypatch, users_service, "bump_disclosure_revision")
        result = await _revoke_first(world, hold, downgrade, bulk(contributor, body, revisions))
        assert (result.status, result.json()) == (403, FORBIDDEN)
        await _nothing_committed(world, ids, rows)
        return
    hold = _hold_after(monkeypatch, bulk_module, "bump_disclosure_revision")
    changed, downgraded = await _ordered(world, hold, bulk(contributor, body, revisions), downgrade)
    assert (changed.status, downgraded.status) == (200, 200), (changed.body, downgraded.body)
    assert {(await task_row(world.engine, t))["team_id"] for t in ids} == {str(DATA)}
    after = await preview(contributor, team_body(ids, PLATFORM))
    assert (after.status, after.json()) == (403, FORBIDDEN)


# ---- AC7: concurrent bulk and single writes ----


# AC7 (DEC-29.4, AC-28): the batch holds its locks. A move of one of its tasks waits, then gets
# 409 (the scope revision changed). Other order: the move holds its locks, the batch waits, then
# gets `bulk_stale` for that task. No deadlock, no retry
@pytest.mark.parametrize("first", ["bulk", "move"])
async def test_bulk_and_single_move(
    app: FastAPI, world: World, monkeypatch: pytest.MonkeyPatch, first: str
) -> None:
    owner = await world.browser(app, "owner")
    cards = [await new_task(owner, PLATFORM, INTRANET, f"Race {n}") for n in range(2)]
    body = team_body([card["id"] for card in cards], DATA)
    revisions = await revisions_of(owner, body)
    retries = _spy_on_retries(monkeypatch)
    if first == "bulk":
        hold = _hold_after(monkeypatch, bulk_module, "plan_batch")
        changed, moved = await _ordered(
            world, hold, bulk(owner, body, revisions), move(owner, cards[1], "done")
        )
        assert changed.status == 200, changed.body
        assert (moved.status, moved.json()["type"]) == (409, "revision_conflict")
    else:
        hold = _hold_after(monkeypatch, task_service, "_apply_move")
        moved, changed = await _ordered(
            world, hold, move(owner, cards[1], "done"), bulk(owner, body, revisions)
        )
        assert moved.status == 200, moved.body
        assert (changed.status, changed.json()) == (409, stale(1))
    assert retries == []


# AC7 (DEC-29.4 step 4): two replacements of the same tasks, selected in opposite orders, meet at
# a barrier right before their task row locks. Both lock in ID order, so one waits for the other:
# no deadlock and no retry. The second one finds the revisions changed: `bulk_stale`
async def test_two_batches_opposite_order(
    app: FastAPI, world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    owner = await world.browser(app, "owner")
    ids = [(await new_task(owner, PLATFORM, INTRANET, f"Pair {n}"))["id"] for n in range(2)]
    x = world.users["contributor"]
    for task_id in ids:
        assert (await assign(owner, task_id, x)).status == 201
    one = replace_body(ids, x, world.users["stranger"])
    two = replace_body(list(reversed(ids)), x, world.users["admin"])
    revisions = (await revisions_of(owner, one), await revisions_of(owner, two))
    retries = _spy_on_retries(monkeypatch)
    overlap = _Overlap()
    original = bulk_checks.read_rows

    async def barrier_before_lock(*args: Any, lock: bool) -> Any:
        if lock:
            await overlap.wait()
        return await original(*args, lock=lock)

    monkeypatch.setattr(bulk_module, "read_rows", barrier_before_lock)
    results = await asyncio.gather(bulk(owner, one, revisions[0]), bulk(owner, two, revisions[1]))
    assert sorted(result.status for result in results) == [200, 409]
    assert retries == []


# ---- AC7: the timeouts of the bulk write (spec 065 section g) ----


# AC7 (spec 065 sections e and g): `lock_timeout` and `statement_timeout` are set before the first
# lock. With the disclosure lock held by another transaction, each attempt stops at the lock
# timeout, the helper retries 3 times and answers 503. Nothing changes
@pytest.mark.parametrize("action", ["change_team", "replace_assignee"])
async def test_timeouts_with_disclosure_lock_held(app: FastAPI, world: World, action: str) -> None:
    owner = await world.browser(app, "owner")
    (card,) = [await new_task(owner, PLATFORM, INTRANET, "Waiting")]
    x = world.users["contributor"]
    assert (await assign(owner, card["id"], x)).status == 201
    if action == "change_team":
        body = team_body([card["id"]], DATA)
    else:  # FOR SHARE waits for the FOR UPDATE of the holder too
        body = replace_body([card["id"]], x, world.users["stranger"])
    unchanged = await task_row(world.engine, card["id"])
    revisions = await revisions_of(owner, body)
    statements: list[str] = []

    def before(_conn: Any, _cursor: Any, statement: str, *_: Any) -> None:
        statements.append(" ".join(statement.split()))

    event.listen(app.state.engine.sync_engine, "before_cursor_execute", before)
    async with world.engine.begin() as holder:
        await holder.execute(text("SELECT value FROM disclosure_revision FOR UPDATE"))
        result = await bulk(owner, body, revisions)
    event.remove(app.state.engine.sync_engine, "before_cursor_execute", before)
    assert (result.status, result.json()["type"]) == (503, "write_conflict_retry")
    first_lock = next(n for n, s in enumerate(statements) if "FROM disclosure_revision FOR" in s)
    assert statements[first_lock - 2 : first_lock] == [
        "SET LOCAL lock_timeout = '2s'",
        "SET LOCAL statement_timeout = '30s'",
    ]
    assert statements.count("SET LOCAL lock_timeout = '2s'") == 4  # 1 + MAX_RETRIES
    assert await task_row(world.engine, card["id"]) == unchanged


# Item 4 of round 2: the settings accept only digits and a unit, never other SQL text
@pytest.mark.parametrize(
    ("lock", "statement"), [("2s; DROP TABLE task", "30s"), ("2s", "30 minutes"), ("", "1s")]
)
def test_timeouts_refuse_other_text(lock: str, statement: str) -> None:
    with pytest.raises(ValueError, match="duration literal"):
        Timeouts(lock=lock, statement=statement).statements()


# AC7 (DEC-29.4, BK-02): a replacement against a single assignee write of the same task. Bulk
# first: the batch holds its task row lock, the single add waits and then adds its person to the
# new state (X gone, Y there). Single first: the add holds the row, the batch waits and then finds
# the revision changed: `bulk_stale`. No deadlock, no retry
@pytest.mark.parametrize("first", ["bulk", "single"])
async def test_replacement_and_single_assignee_add(
    app: FastAPI, world: World, monkeypatch: pytest.MonkeyPatch, first: str
) -> None:
    owner = await world.browser(app, "owner")
    card = await new_task(owner, PLATFORM, INTRANET, "Shared")
    x, y, z = world.users["contributor"], world.users["stranger"], world.users["admin"]
    assert (await assign(owner, card["id"], x)).status == 201
    body = replace_body([card["id"]], x, y)
    revisions = await revisions_of(owner, body)
    retries = _spy_on_retries(monkeypatch)
    if first == "bulk":
        hold = _hold_after(monkeypatch, bulk_module, "plan_batch")
        replaced, added = await _ordered(
            world, hold, bulk(owner, body, revisions), assign(owner, card["id"], z)
        )
        assert (replaced.status, added.status) == (200, 201), (replaced.body, added.body)
        assert await assigned_names(world.engine, card["id"]) == ["Admin", "Stranger"]
    else:
        hold = _hold_after(monkeypatch, assignees_module, "_insert")
        added, replaced = await _ordered(
            world, hold, assign(owner, card["id"], z), bulk(owner, body, revisions)
        )
        assert added.status == 201, added.body
        assert (replaced.status, replaced.json()) == (409, stale(0))
        assert await assigned_names(world.engine, card["id"]) == ["Admin", "Contributor"]
    assert retries == []
