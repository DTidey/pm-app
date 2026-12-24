"""A responsible-team change is an access change -- packet 036 AC1 to AC5.

AC-25 rule 20 (C): changing a task's responsible team increments the disclosure revision in the
same transaction. AC-17 (C): old-team members lose read access to an operational task. AC-28 (C)
and DEC-29.4 (C): a body with `team_id` takes `disclosure_revision` FOR UPDATE first, so the team
change is ordered with every other protected write. Decision 16 A (David, 2026-12-08).
"""

from __future__ import annotations

import asyncio
import uuid
from collections.abc import Awaitable
from typing import Any

import pytest
from fastapi import FastAPI
from sqlalchemy import event

import pm.modules.tasks.edit as edit_module
import pm.modules.tasks.service as task_service
from access_support import World, value
from asgi_client import Result
from detail_support import DATA, INTRANET, LEGACY, PLATFORM, new_task, patch_task, read_task
from pm.policy.write import bump_disclosure_revision, run_protected_write
from task_support import INVALID_REFERENCE, NOT_FOUND, create_task, move, task_row
from test_admin_concurrency import _wait_for_any_lock_wait

REVISION_FOR_UPDATE = "SELECT disclosure_revision.value FROM disclosure_revision FOR UPDATE"
REVISION_FOR_SHARE = "SELECT disclosure_revision.value FROM disclosure_revision FOR SHARE"
HOLD_SECONDS = 10
ROLLBACK = "ROLLBACK"


async def _revision(world: World) -> int:
    return int(await value(world.engine, "SELECT value FROM disclosure_revision"))


def _record_statements(app: FastAPI) -> list[str]:
    """Every statement that the application engine runs from now on, on one line each, and
    a ROLLBACK marker for each transaction rollback."""
    statements: list[str] = []

    def before(_conn: Any, _cursor: Any, statement: str, *_: Any) -> None:
        statements.append(" ".join(statement.split()))

    def rollback(_conn: Any) -> None:
        statements.append(ROLLBACK)

    event.listen(app.state.engine.sync_engine, "before_cursor_execute", before)
    event.listen(app.state.engine.sync_engine, "rollback", rollback)
    return statements


class Hold:
    """A patched function that runs, then waits with its transaction open."""

    def __init__(self) -> None:
        self.arrived = asyncio.Event()
        self.release = asyncio.Event()


def _hold_after(monkeypatch: pytest.MonkeyPatch, module: Any, name: str) -> Hold:
    """Patch `module.name` to run, then wait for `release`. The transaction keeps every lock
    that it took."""
    hold = Hold()
    original = getattr(module, name)

    async def run_then_hold(*args: Any, **kwargs: Any) -> Any:
        result = await original(*args, **kwargs)
        hold.arrived.set()
        async with asyncio.timeout(HOLD_SECONDS):
            await hold.release.wait()
        return result

    monkeypatch.setattr(module, name, run_then_hold)
    return hold


async def _ordered(
    world: World, hold: Hold, first: Awaitable[Result], second: Awaitable[Result]
) -> list[Result]:
    """`first` runs to the hold point. `second` starts and must wait for a lock. Then `first`
    commits. Return both answers."""
    holding = asyncio.ensure_future(first)
    async with asyncio.timeout(HOLD_SECONDS):
        await hold.arrived.wait()
    waiting = asyncio.ensure_future(second)
    await _wait_for_any_lock_wait(world.engine)
    assert not waiting.done()
    hold.release.set()
    return list(await asyncio.gather(holding, waiting))


# AC1 (AC-25 rule 20): a team change increments the revision by exactly one
async def test_team_change_bumps_once(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    created = await new_task(owner)
    start = await _revision(world)
    body = {"title": "Both", "team_id": str(DATA)}
    result = await patch_task(owner, created["id"], body, if_match=1)
    assert result.status == 200, result.body
    assert await _revision(world) == start + 1


# AC1: a failure after the increment rolls back the team change and the increment together
async def test_team_change_rollback_keeps_revision(
    app: FastAPI, world: World, monkeypatch: pytest.MonkeyPatch
) -> None:

    async def bump_then_fail(*args: Any) -> None:
        await bump_disclosure_revision(*args)
        raise RuntimeError("after the increment")

    owner = await world.browser(app, "owner")
    created = await new_task(owner)
    start = await _revision(world)
    monkeypatch.setattr(edit_module, "bump_disclosure_revision", bump_then_fail)
    with pytest.raises(RuntimeError):
        await patch_task(owner, created["id"], {"team_id": str(DATA)}, if_match=1)
    assert await _revision(world) == start
    row = await task_row(world.engine, created["id"])
    assert (row["team_id"], row["detail_revision"]) == (str(PLATFORM), 1)


# AC2: no team_id, and the current team, change no access and do not increment
@pytest.mark.parametrize("body", [{"title": "Text only"}, {"team_id": str(PLATFORM)}])
async def test_no_bump_without_change(app: FastAPI, world: World, body: dict[str, Any]) -> None:
    owner = await world.browser(app, "owner")
    created = await new_task(owner)
    start = await _revision(world)
    assert (await patch_task(owner, created["id"], body, if_match=1)).status == 200
    assert await _revision(world) == start
    assert (await task_row(world.engine, created["id"]))["team_id"] == str(PLATFORM)


# AC2 adversarial: a refused team change does not increment. 403 (operational task, no
# membership of Data), 404 (invisible task), 409 (stale If-Match), 422 (retired team), 428.
@pytest.mark.parametrize(
    ("who", "operational", "team", "if_match", "status"),
    [
        ("owner", True, DATA, 1, 403),
        ("stranger", True, DATA, 1, 404),
        ("owner", False, DATA, 7, 409),
        ("owner", False, LEGACY, 1, 422),
        ("owner", False, DATA, None, 428),
    ],
)
async def test_refused_team_change_no_bump(
    app: FastAPI,
    world: World,
    who: str,
    operational: bool,
    team: uuid.UUID,
    if_match: int | None,
    status: int,
) -> None:
    owner = await world.browser(app, "owner")
    created = await new_task(owner, project=None if operational else INTRANET)
    start = await _revision(world)
    browser = owner if who == "owner" else await world.browser(app, who)
    result = await patch_task(browser, created["id"], {"team_id": str(team)}, if_match=if_match)
    assert result.status == status, result.body
    if status == 422:
        assert result.json() == INVALID_REFERENCE
    assert await _revision(world) == start
    assert (await task_row(world.engine, created["id"]))["team_id"] == str(PLATFORM)


# AC3 (DEC-29.4): a real team change first runs in the shared mode, which takes no other lock
# and rolls back. The restart takes disclosure_revision FOR UPDATE first, then the project, the
# four column locks of the new board and the task row, with the increment last. No upgrade.
async def test_team_body_lock_order(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    created = await new_task(owner)
    statements = _record_statements(app)
    assert (
        await patch_task(owner, created["id"], {"team_id": str(DATA)}, if_match=1)
    ).status == 200
    assert (statements.count(REVISION_FOR_SHARE), statements.count(REVISION_FOR_UPDATE)) == (1, 1)
    share = statements.index(REVISION_FOR_SHARE)
    rollback = statements.index(ROLLBACK, share)
    revision = statements.index(REVISION_FOR_UPDATE)
    assert share < rollback < revision
    assert not any(_is_lock(s) for s in statements[share + 1 : rollback])
    locks = [i for i, s in enumerate(statements) if i >= revision and _is_lock(s)]
    assert locks[0] == revision
    project = next(i for i in locks if statements[i].endswith("FOR SHARE OF project"))
    task_lock = next(i for i in locks if statements[i].endswith("FOR NO KEY UPDATE OF task"))
    advisory = [i for i in locks if "pg_advisory_xact_lock" in statements[i]]
    columns = [i for i in advisory if i < task_lock]
    bump = next(i for i, s in enumerate(statements) if s.startswith("UPDATE disclosure_revision"))
    assert len(columns) == 4
    assert revision < project < columns[0] and columns[-1] < task_lock < bump
    # Packet 026: the outbox lock is the last lock, after the increment (DEC-37.10)
    assert advisory[4:] == [advisory[-1]] and bump < advisory[-1]


def _is_lock(statement: str) -> bool:
    return " FOR " in statement or "pg_advisory" in statement


# AC3: a body without team_id, and a body with the current team, keep the shared lock, run once
# and write no increment
@pytest.mark.parametrize("body", [{"title": "Shared"}, {"team_id": str(PLATFORM)}])
async def test_text_edit_keeps_share_lock(app: FastAPI, world: World, body: dict[str, Any]) -> None:
    owner = await world.browser(app, "owner")
    created = await new_task(owner)
    statements = _record_statements(app)
    assert (await patch_task(owner, created["id"], body, if_match=1)).status == 200
    assert statements.count(REVISION_FOR_SHARE) == 1
    assert REVISION_FOR_UPDATE not in statements
    assert not any(s.startswith("UPDATE disclosure_revision") for s in statements)


async def _beside(hold: Hold, first: Awaitable[Result], second: Awaitable[Result]) -> list[Result]:
    """`first` runs to the hold point. `second` must finish while `first` still holds."""
    holding = asyncio.ensure_future(first)
    async with asyncio.timeout(HOLD_SECONDS):
        await hold.arrived.wait()
    async with asyncio.timeout(HOLD_SECONDS):
        done = await second
    assert not holding.done()
    hold.release.set()
    return [await holding, done]


# AC3 adversarial: a same-team body does not wait for a running protected write (a held move of
# another task), and a protected write does not wait for a held same-team body
@pytest.mark.parametrize("held", ["move", "same_team"])
async def test_same_team_does_not_block(
    app: FastAPI, world: World, monkeypatch: pytest.MonkeyPatch, held: str
) -> None:
    owner = await world.browser(app, "owner")
    edited, moving = await new_task(owner, title="Edited"), await new_task(owner, title="Moving")
    start = await _revision(world)
    same_team = patch_task(owner, edited["id"], {"team_id": str(PLATFORM)}, if_match=1)
    moved = move(owner, moving, "blocked")
    if held == "move":
        hold = _hold_after(monkeypatch, task_service, "_apply_move")
        results = await _beside(hold, moved, same_team)
    else:
        hold = _hold_after(monkeypatch, edit_module, "_apply")
        results = await _beside(hold, same_team, moved)
    assert [result.status for result in results] == [200, 200]
    assert await _revision(world) == start


# AC1 and AC2 adversarial: the team changes between the shared attempt and the restart. The
# restart reads the task again under its locks and checks If-Match again. Racing team change:
# a stale If-Match gives 409, a fresh one takes the same-team path. A racing title edit: 409.
# Only the racing team change increments the revision.
@pytest.mark.parametrize(
    ("racer", "if_match", "status", "step", "final_team"),
    [
        ({"team_id": str(DATA)}, 1, 409, 1, DATA),
        ({"team_id": str(DATA)}, 2, 200, 1, DATA),
        ({"title": "Racer"}, 1, 409, 0, PLATFORM),
    ],
)
async def test_restart_race(
    app: FastAPI,
    world: World,
    monkeypatch: pytest.MonkeyPatch,
    racer: dict[str, Any],
    if_match: int,
    status: int,
    step: int,
    final_team: uuid.UUID,
) -> None:
    owner, admin = await world.browser(app, "owner"), await world.browser(app, "admin")
    created = await new_task(owner)
    raced: list[Result] = []
    calls: list[bool] = []

    # Packet 110: the update passes `timeouts` (None without custom values)
    async def race_before_restart(
        *args: Any, access_change: bool = False, timeouts: Any = None
    ) -> Any:
        calls.append(access_change)
        if access_change and len(raced) == 0 and calls.count(True) == 1:
            raced.append(await patch_task(admin, created["id"], racer, if_match=1))
        return await run_protected_write(*args, access_change=access_change, timeouts=timeouts)

    monkeypatch.setattr(edit_module, "run_protected_write", race_before_restart)
    start = await _revision(world)
    result = await patch_task(owner, created["id"], {"team_id": str(DATA)}, if_match=if_match)
    assert raced[0].status == 200, raced[0].body
    assert result.status == status, result.body
    assert await _revision(world) == start + step
    assert (await task_row(world.engine, created["id"]))["team_id"] == str(final_team)
    assert calls.count(True) == 1 + (1 if "team_id" in racer else 0)  # one restart per request


# AC4 (AC-28 rule 3): a team change waits for a running protected write, here a move of another
# task. Then both succeed and the revision increments once.
async def test_team_change_waits_for_write(
    app: FastAPI, world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    owner = await world.browser(app, "owner")
    moving, changing = await new_task(owner, title="Moving"), await new_task(owner, title="Team")
    start = await _revision(world)
    hold = _hold_after(monkeypatch, task_service, "_apply_move")
    moved, changed = await _ordered(
        world,
        hold,
        move(owner, moving, "blocked"),
        patch_task(owner, changing["id"], {"team_id": str(DATA)}, if_match=1),
    )
    assert (moved.status, changed.status) == (200, 200)
    assert await _revision(world) == start + 1


# AC4 (AC-28 rules 3 and 4): a protected write that starts during a team change waits for it.
# A move of another task then succeeds. A move of the changed task is checked under the new
# scope: 409 with scope revision 2, and the task stays in To Do.
@pytest.mark.parametrize("same_task", [False, True])
async def test_write_waits_for_team_change(
    app: FastAPI, world: World, monkeypatch: pytest.MonkeyPatch, same_task: bool
) -> None:
    owner = await world.browser(app, "owner")
    changing = await new_task(owner, title="Team")
    target = changing if same_task else await new_task(owner, title="Other")
    hold = _hold_after(monkeypatch, edit_module, "bump_disclosure_revision")
    changed, moved = await _ordered(
        world,
        hold,
        patch_task(owner, changing["id"], {"team_id": str(DATA)}, if_match=1),
        move(owner, target, "blocked"),
    )
    assert changed.status == 200, changed.body
    if same_task:
        assert moved.status == 409
        assert moved.json()["current"]["scope_revision"] == 2
        assert (await task_row(world.engine, target["id"]))["workflow_state"] == "todo"
    else:
        assert moved.status == 200, moved.body


# AC4 adversarial: two concurrent team changes of one task with the same If-Match are ordered.
# One succeeds, the other gets 409, and the revision increments once.
async def test_concurrent_team_changes(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    created = await new_task(owner)
    admin = await world.browser(app, "admin")
    start = await _revision(world)
    results = await asyncio.gather(
        patch_task(owner, created["id"], {"team_id": str(DATA)}, if_match=1),
        patch_task(admin, created["id"], {"team_id": str(DATA)}, if_match=1),
    )
    assert sorted(result.status for result in results) == [200, 409]
    assert await _revision(world) == start + 1


async def _operational_platform_task(app: FastAPI, world: World) -> dict[str, Any]:
    admin = await world.browser(app, "admin")
    result = await create_task(admin, PLATFORM, None, "Operational")
    assert result.status == 201, result.body
    created: dict[str, Any] = result.json()
    return created


# AC5 (AC-17): after an administrator moves an operational task from Platform to Data, the
# Platform members (owner, contributor) cannot read it, and their writes get the missing-task 404
async def test_old_member_loses_read(app: FastAPI, world: World) -> None:
    created = await _operational_platform_task(app, world)
    contributor = await world.browser(app, "contributor")
    assert (await read_task(contributor, created["id"])).status == 200
    admin = await world.browser(app, "admin")
    assert (
        await patch_task(admin, created["id"], {"team_id": str(DATA)}, if_match=1)
    ).status == 200
    missing = await read_task(contributor, uuid.uuid7())
    for who in ("owner", "contributor"):
        browser = await world.browser(app, who)
        hidden = await read_task(browser, created["id"])
        assert (hidden.status, hidden.json()) == (missing.status, missing.json())
        edit = await patch_task(browser, created["id"], {"title": "Late"}, if_match=2)
        assert (edit.status, edit.json()) == (404, NOT_FOUND)
        moved = await move(browser, created, "blocked")
        assert (moved.status, moved.json()) == (404, NOT_FOUND)
    row = await task_row(world.engine, created["id"])
    assert (row["title"], row["workflow_state"]) == ("Operational", "todo")


# AC5 (AC-28 rules 3 to 5): an old-team write that starts while the team change holds its
# transaction waits, then is checked under the new team: 404, and nothing changes
async def test_old_member_write_during_change(
    app: FastAPI, world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    created = await _operational_platform_task(app, world)
    admin, contributor = await world.browser(app, "admin"), await world.browser(app, "contributor")
    hold = _hold_after(monkeypatch, edit_module, "bump_disclosure_revision")
    changed, late = await _ordered(
        world,
        hold,
        patch_task(admin, created["id"], {"team_id": str(DATA)}, if_match=1),
        patch_task(contributor, created["id"], {"title": "Late"}, if_match=1),
    )
    assert changed.status == 200, changed.body
    assert (late.status, late.json()) == (404, NOT_FOUND)
    row = await task_row(world.engine, created["id"])
    assert (row["title"], row["team_id"], row["detail_revision"]) == ("Operational", str(DATA), 2)
