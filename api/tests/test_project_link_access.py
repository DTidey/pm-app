"""The project-link change as an access change -- packet 043 AC10-AC13.

AC-25 rule 20 (C): "changing a task's scope: its project link (AC-15)" increments the disclosure
revision in the same transaction. DEC-29.4 (C): the link restarts with `disclosure_revision`
FOR UPDATE first, as the team change of packet 036 does. AT-106 (C, AC-28), the project-link
scenario (DEC-47.2): controlled pauses run the link against each revocation in both orders.
No sleeps: holds and lock waits (`pg_stat_activity`).
"""

from __future__ import annotations

import asyncio
import uuid
from collections.abc import Awaitable
from typing import Any

import pytest
from fastapi import FastAPI
from sqlalchemy import text

import pm.modules.memberships.service as memberships_service
import pm.modules.tasks.edit as edit_module
import pm.modules.users.service as users_service
from access_support import World, get, value
from admin_support import send
from asgi_client import Result
from detail_support import (
    DATA,
    INTRANET,
    PLATFORM,
    PRIVATE,
    RESEARCH,
    events,
    new_task,
    patch_task,
    read_task,
)
from link_support import is_not_found, link, operational_task, revision
from outbox_support import highest_pos, outbox_after
from pm.policy.write import bump_disclosure_revision
from task_support import move, task_row
from test_admin_concurrency import _wait_for_any_lock_wait
from test_task_team_access import (
    HOLD_SECONDS,
    REVISION_FOR_SHARE,
    REVISION_FOR_UPDATE,
    ROLLBACK,
    Hold,
    _hold_after,
    _is_lock,
    _ordered,
    _record_statements,
)


# AC10 (AC-25 rule 20): a link change increments the revision by exactly one
async def test_link_bumps_once(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    created = await new_task(owner)
    start = await revision(world)
    assert (await link(owner, created["id"], PRIVATE)).status == 200
    assert await revision(world) == start + 1


# AC10: the current project changes nothing, takes the shared lock only and increments nothing
@pytest.mark.parametrize("project", [INTRANET, None], ids=["same-project", "still-operational"])
async def test_no_bump_without_change(
    app: FastAPI, world: World, project: uuid.UUID | None
) -> None:
    owner = await world.browser(app, "owner")
    created = await new_task(owner, project=project)
    before = await task_row(world.engine, created["id"])
    start = await revision(world)
    statements = _record_statements(app)
    result = await link(owner, created["id"], project)
    assert result.status == 200, result.body
    assert await task_row(world.engine, created["id"]) == before
    assert await revision(world) == start
    assert [row["action"] for row in await events(world.engine, created["id"])] == ["task.created"]
    assert statements.count(REVISION_FOR_SHARE) == 1
    assert REVISION_FOR_UPDATE not in statements
    assert not any(s.startswith("UPDATE disclosure_revision") for s in statements)


# AC10: a failure after the increment rolls back the task change and the increment together
async def test_link_rollback_keeps_revision(
    app: FastAPI, world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    owner = await world.browser(app, "owner")
    created = await new_task(owner)
    before = await task_row(world.engine, created["id"])
    start = await revision(world)

    async def bump_then_fail(*args: Any) -> None:
        await bump_disclosure_revision(*args)
        raise RuntimeError("after the increment")

    monkeypatch.setattr(edit_module, "bump_disclosure_revision", bump_then_fail)
    with pytest.raises(RuntimeError):
        await link(owner, created["id"], PRIVATE)
    assert await task_row(world.engine, created["id"]) == before
    assert await revision(world) == start


# AC11 (DEC-29.4): the shared attempt rolls back after the first read. The restart takes
# disclosure_revision FOR UPDATE as its first lock. No FOR SHARE on that row comes after it.
async def test_link_restarts_as_access_change(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    created = await new_task(owner)
    statements = _record_statements(app)
    assert (await link(owner, created["id"], PRIVATE)).status == 200
    assert (statements.count(REVISION_FOR_SHARE), statements.count(REVISION_FOR_UPDATE)) == (1, 1)
    shared = statements.index(REVISION_FOR_SHARE)
    rollback = statements.index(ROLLBACK, shared)
    restart = statements.index(REVISION_FOR_UPDATE)
    assert shared < rollback < restart
    assert not any(_is_lock(s) for s in statements[shared + 1 : rollback])
    locks = [i for i, s in enumerate(statements) if i >= restart and _is_lock(s)]
    assert locks[0] == restart
    projects = [i for i in locks if statements[i].endswith("FOR SHARE OF project")]
    task_lock = next(i for i in locks if statements[i].endswith("FOR NO KEY UPDATE OF task"))
    advisory = [i for i in locks if "pg_advisory_xact_lock" in statements[i]]
    columns = [i for i in advisory if i < task_lock]
    bump = next(i for i, s in enumerate(statements) if s.startswith("UPDATE disclosure_revision"))
    # the source and the destination, then the four columns of the destination board
    assert (len(projects), len(columns)) == (2, 4)
    assert restart < projects[0] < projects[1] < columns[0]
    assert columns[-1] < task_lock < bump < advisory[-1]


# AC13 (spec 025 section c, ARCHITECTURE.md 6.3): the events in order, identifiers only
async def test_link_events(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    created = await new_task(owner, project=PRIVATE, title="Secret title")
    start = await highest_pos(world.engine)
    assert (await link(owner, created["id"], INTRANET)).status == 200
    rows = await outbox_after(world.engine, start)
    task, team = created["id"], str(PLATFORM)
    assert [(row["event_type"], row["payload"]) for row in rows] == [
        (
            "task.left_board",
            {
                "task_id": task,
                "project_id": str(PRIVATE),
                "team_id": team,
                "boards": ["project", "team"],  # packet 081: the team board too
            },
        ),
        (
            "column.changed",
            {
                "task_id": task,
                "project_id": str(INTRANET),
                "team_id": team,
                "boards": ["project", "team"],
                "column": "todo",
                "change": "scope",
            },
        ),
        (
            "task.changed",
            {
                "task_id": task,
                "project_id": str(INTRANET),
                "team_id": team,
                "change": "scope",
                "fields": ["project_id"],
            },
        ),
        (
            "access.changed",
            {
                "kind": "task.project_changed",
                "task_id": task,
                "project_id": str(INTRANET),
                "from_project_id": str(PRIVATE),  # packet 088: the source of the inbox undo
                "team_id": team,
            },
        ),
    ]
    assert "Secret" not in str(rows)


# AC13: a detachment of an operational task names only the team board. Packet 081: an attachment
# has a task.left_board on the team board, with the old operational scope (AC-27 rule 12)
async def test_link_events_operational(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    created = await new_task(owner)
    start = await highest_pos(world.engine)
    assert (await link(owner, created["id"], None)).status == 200
    detached = await outbox_after(world.engine, start)
    assert [row["event_type"] for row in detached] == [
        "task.left_board",
        "column.changed",
        "task.changed",
        "access.changed",
    ]
    assert detached[1]["payload"]["boards"] == ["team"]
    middle = await highest_pos(world.engine)
    assert (await link(owner, created["id"], INTRANET, if_match=2)).status == 200
    attached = await outbox_after(world.engine, middle)
    assert [row["event_type"] for row in attached] == [
        "task.left_board",
        "column.changed",
        "task.changed",
        "access.changed",
    ]


# ---- AT-106, the project-link scenario (AC-28, DEC-47.2) ----


async def _revoke(world: World, sql: str, hold: Hold | None = None, **params: Any) -> None:
    """A revocation that has no route yet (Increment 4), run as an access change on the owner
    role: disclosure_revision FOR UPDATE first, the change, then the increment."""
    async with world.engine.begin() as connection:
        await connection.execute(text("SELECT value FROM disclosure_revision FOR UPDATE"))
        await connection.execute(text(sql), params)
        await connection.execute(text("UPDATE disclosure_revision SET value = value + 1"))
        if hold is not None:
            hold.arrived.set()
            async with asyncio.timeout(HOLD_SECONDS):
                await hold.release.wait()


async def _revoke_first(
    world: World, hold: Hold, revocation: Awaitable[Any], write: Awaitable[Result]
) -> Result:
    """The revocation holds after its increment. The link starts and must wait. Then the
    revocation commits, and the link runs under the new state."""
    holding = asyncio.ensure_future(revocation)
    async with asyncio.timeout(HOLD_SECONDS):
        await hold.arrived.wait()
    waiting = asyncio.ensure_future(write)
    await _wait_for_any_lock_wait(world.engine)
    assert not waiting.done()
    hold.release.set()
    await holding
    return await waiting


OWNER_TRANSFER = "UPDATE project SET owner_id = :admin WHERE id = :project"
GRANT_REMOVAL = "DELETE FROM project_access_grant WHERE project_id = :project AND team_id = :team"


async def _attach_case(
    app: FastAPI, world: World
) -> tuple[Any, dict[str, Any], dict[str, Any], int]:
    """The owner attaches an operational Platform task to Intranet."""
    owner = await world.browser(app, "owner")
    created = await operational_task(owner, title="Attach")
    return owner, created, await task_row(world.engine, created["id"]), await revision(world)


async def _assert_rejected(
    world: World, result: Result, created: dict[str, Any], before: dict[str, Any], start: int
) -> None:
    """Revocation first: the link is rejected and nothing of it commits."""
    assert is_not_found(result), result.body
    assert await task_row(world.engine, created["id"]) == before
    assert await revision(world) == start + 1  # the revocation only
    assert [row["action"] for row in await events(world.engine, created["id"])] == ["task.created"]


# AC12 (AT-106): a downgrade to Portfolio viewer, in both orders
@pytest.mark.parametrize("first", ["revocation", "link"])
async def test_at106_downgrade(
    app: FastAPI, world: World, monkeypatch: pytest.MonkeyPatch, first: str
) -> None:
    owner, created, before, start = await _attach_case(app, world)
    admin = await world.browser(app, "admin")
    path = f"/api/v1/users/{world.users['owner']}"
    downgrade = send(admin, "PATCH", path, {"role": "portfolio_viewer"})
    if first == "revocation":
        hold = _hold_after(monkeypatch, users_service, "bump_disclosure_revision")
        result = await _revoke_first(world, hold, downgrade, link(owner, created["id"], INTRANET))
        await _assert_rejected(world, result, created, before, start)
        return
    hold = _hold_after(monkeypatch, edit_module, "bump_disclosure_revision")
    linked, downgraded = await _ordered(
        world, hold, link(owner, created["id"], INTRANET), downgrade
    )
    assert (linked.status, downgraded.status) == (200, 200), (linked.body, downgraded.body)
    assert (await task_row(world.engine, created["id"]))["project_id"] == str(INTRANET)
    assert is_not_found(await link(owner, created["id"], None, if_match=2))


# AC12 (AT-106): an owner transfer of the destination, in both orders. No route exists yet.
@pytest.mark.parametrize("first", ["revocation", "link"])
async def test_at106_owner_transfer(
    app: FastAPI, world: World, monkeypatch: pytest.MonkeyPatch, first: str
) -> None:
    owner, created, before, start = await _attach_case(app, world)
    params = {"admin": world.users["admin"], "project": INTRANET}
    if first == "revocation":
        hold = Hold()
        transfer = _revoke(world, OWNER_TRANSFER, hold, **params)
        result = await _revoke_first(world, hold, transfer, link(owner, created["id"], INTRANET))
        await _assert_rejected(world, result, created, before, start)
        return
    hold = _hold_after(monkeypatch, edit_module, "bump_disclosure_revision")
    linked, _ = await _ordered(
        world, hold, link(owner, created["id"], INTRANET), _transfer_result(world, params)
    )
    assert linked.status == 200, linked.body
    assert (await task_row(world.engine, created["id"]))["project_id"] == str(INTRANET)
    # the next request: the owner no longer manages the source
    assert is_not_found(await link(owner, created["id"], None, if_match=2))


async def _transfer_result(world: World, params: dict[str, Any]) -> Result:
    await _revoke(world, OWNER_TRANSFER, **params)
    return Result(status=200, headers=[], body=b"")


# AC12 (AT-106): a removal of the actor's team membership (AC-17), in both orders
@pytest.mark.parametrize("first", ["revocation", "link"])
async def test_at106_membership_removal(
    app: FastAPI, world: World, monkeypatch: pytest.MonkeyPatch, first: str
) -> None:
    owner, created, before, start = await _attach_case(app, world)
    admin = await world.browser(app, "admin")
    path = f"/api/v1/teams/{PLATFORM}/memberships/{world.users['owner']}"
    removal = send(admin, "DELETE", path)
    if first == "revocation":
        hold = _hold_after(monkeypatch, memberships_service, "bump_disclosure_revision")
        result = await _revoke_first(world, hold, removal, link(owner, created["id"], INTRANET))
        await _assert_rejected(world, result, created, before, start)
        return
    hold = _hold_after(monkeypatch, edit_module, "bump_disclosure_revision")
    linked, removed = await _ordered(world, hold, link(owner, created["id"], INTRANET), removal)
    assert (linked.status, removed.status) == (200, 204), (linked.body, removed.body)
    # the next request: a detachment needs membership of the team (AC-17)
    assert is_not_found(await link(owner, created["id"], None, if_match=2))


# AC12 (AT-106): a grant removal, in both orders. A grant gives no project-link authority
# (AC-15), so the move commits in both orders: the pair proves the commit order only (David,
# 2026-12-11). In both orders the grantee, a Platform member, loses read access to Research.
@pytest.mark.parametrize("first", ["revocation", "link"])
async def test_at106_grant_removal(
    app: FastAPI, world: World, monkeypatch: pytest.MonkeyPatch, first: str
) -> None:
    owner = await world.browser(app, "owner")
    grantee = await world.browser(app, "contributor")
    created = await new_task(owner, project=RESEARCH, title="Granted")
    staying = await new_task(owner, project=RESEARCH, title="Stays in Research")
    assert (await read_task(grantee, staying["id"])).status == 200
    start = await revision(world)
    params = {"project": RESEARCH, "team": PLATFORM}
    if first == "revocation":
        hold = Hold()
        removal = _revoke(world, GRANT_REMOVAL, hold, **params)
        result = await _revoke_first(world, hold, removal, link(owner, created["id"], INTRANET))
    else:
        hold = _hold_after(monkeypatch, edit_module, "bump_disclosure_revision")
        result, _ = await _ordered(
            world, hold, link(owner, created["id"], INTRANET), _grant_result(world, params)
        )
    assert result.status == 200, result.body
    assert (await task_row(world.engine, created["id"]))["project_id"] == str(INTRANET)
    assert await revision(world) == start + 2
    granted = "SELECT count(*) FROM project_access_grant WHERE project_id = :p AND team_id = :t"
    assert await value(world.engine, granted, p=RESEARCH, t=PLATFORM) == 0
    # the grantee loses read access to the project and its tasks
    assert is_not_found(await read_task(grantee, staying["id"]))
    assert (await get(grantee, f"/api/v1/projects/{RESEARCH}")).status == 404


async def _grant_result(world: World, params: dict[str, Any]) -> Result:
    await _revoke(world, GRANT_REMOVAL, **params)
    return Result(status=200, headers=[], body=b"")


# AC12 (AC-28, CON-01): a move of the same task that starts during the link waits. Then its
# scope revision is stale: 409, and the column stays.
async def test_move_waits_for_link(
    app: FastAPI, world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    owner = await world.browser(app, "owner")
    created = await new_task(owner)
    hold = _hold_after(monkeypatch, edit_module, "bump_disclosure_revision")
    linked, moved = await _ordered(
        world, hold, link(owner, created["id"], PRIVATE), move(owner, created, "blocked")
    )
    assert linked.status == 200, linked.body
    assert moved.status == 409
    assert moved.json()["current"]["scope_revision"] == 2
    assert (await task_row(world.engine, created["id"]))["workflow_state"] == "todo"


# AC12 adversarial: two concurrent link changes of one task with the same If-Match are ordered.
# One succeeds, the other gets 409, and the revision increments once.
async def test_concurrent_links(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    admin = await world.browser(app, "admin")
    created = await new_task(owner)
    start = await revision(world)
    results = await asyncio.gather(
        link(owner, created["id"], PRIVATE), link(admin, created["id"], None)
    )
    assert sorted(result.status for result in results) == [200, 409]
    assert await revision(world) == start + 1


# AC12 adversarial: a link change and a team change of one task at the same moment never
# deadlock. One wins, the other gets 409.
async def test_link_against_team_change(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    admin = await world.browser(app, "admin")
    created = await new_task(owner)
    results = await asyncio.gather(
        link(owner, created["id"], PRIVATE),
        patch_task(admin, created["id"], {"team_id": str(DATA)}, if_match=1),
    )
    assert sorted(result.status for result in results) == [200, 409]
