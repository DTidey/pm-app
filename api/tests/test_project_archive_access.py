"""The project restore against concurrent revocations -- packet 166 AC7 (AT-106 style pairs).

Spec 147 section e (Decision 13 A, AC-28 rules 1, 2, 5 and 8, AT-106): controlled pauses run an
owner's restore against each revocation, in both orders.
- Owner downgrade or owner transfer first: the restore is rejected, the project stays archived
  and no rank changes. Nothing of the restore commits.
- Restore first: the restore stays, and the next archive or restore request of the former owner
  is denied.
- Grant removal: the owner's restore does not depend on the grant, so it commits in both orders.
  The pair proves the commit order only (DEC-50.6).

Pairs 1 to 3 use the SQL access changes of `test_project_link_access.py`. Pair 4 sends the
transfer through `PUT .../owner` (packet 165). No sleeps: holds and lock waits.
"""

from __future__ import annotations

from typing import Any

import pytest
from fastapi import FastAPI

import pm.modules.projects.archive as archive_module
import pm.modules.projects.grants as grants_module
from access_support import World
from asgi_client import Result
from detail_support import INTRANET, PLATFORM, RESEARCH, new_task
from identity_support import Browser
from link_support import revision
from owner_support import put_owner
from project_archive_support import (
    archive_entries,
    archive_project,
    project_state,
    restore_project,
    task_states,
)
from rag_support import read_project
from task_support import FORBIDDEN
from test_project_link_access import (
    GRANT_REMOVAL,
    OWNER_TRANSFER,
    _grant_result,
    _revoke,
    _revoke_first,
    _transfer_result,
)
from test_project_rag_access import DOWNGRADE, _downgrade_result
from test_task_team_access import Hold, _hold_after, _ordered


async def _archived(app: FastAPI, world: World, project: Any) -> tuple[Browser, list[Any], int]:
    """The owner adds two tasks and archives the project. Return the owner, the task rows and the
    disclosure revision."""
    owner = await world.browser(app, "owner")
    for title in ("First", "Second"):
        await new_task(owner, project=project, team=PLATFORM, title=title)
    assert (await archive_project(owner, project, 1)).status == 200
    return owner, await task_states(world, project), await revision(world)


async def _assert_rejected(
    world: World, result: Result, tasks: list[Any], start: int, project: Any = INTRANET
) -> None:
    """Revocation first: the restore gets 403 and nothing of it commits."""
    assert (result.status, result.json()) == (403, FORBIDDEN)
    assert await project_state(world, project) == (True, 2)
    assert await task_states(world, project) == tasks  # no rank changes
    assert await archive_entries(world, project) == ["project.archived"]
    assert await revision(world) == start + 1  # the revocation only


async def _assert_restore_stays(world: World, owner: Browser, restored: Result) -> None:
    """Restore first: it stays, and the next request of the former owner is denied."""
    assert restored.status == 200, restored.body
    assert await project_state(world, INTRANET) == (False, 3)
    for send in (archive_project, restore_project):
        following = await send(owner, INTRANET, 3)
        assert (following.status, following.json()) == (403, FORBIDDEN)
    assert await project_state(world, INTRANET) == (False, 3)
    assert await archive_entries(world, INTRANET) == ["project.archived", "project.restored"]


async def _restore_first(
    world: World, owner: Browser, monkeypatch: pytest.MonkeyPatch, revocation: Any
) -> Result:
    """The restore holds its locks after its history entry, with the ranks moved. The revocation
    waits for `disclosure_revision`, then commits after the restore."""
    hold = _hold_after(monkeypatch, archive_module, "record_project_activity")
    restored, _ = await _ordered(world, hold, restore_project(owner, INTRANET, 2), revocation)
    return restored


# AT-106 restore pair 1 (AC-28 rules 1, 5 and 8): a downgrade of the owner to Portfolio viewer.
# Downgrade first: the restore is rejected and no rank changes. Restore first: it stays, and the
# next request of the former owner is denied
@pytest.mark.parametrize("first", ["revocation", "restore"])
async def test_at106_restore_against_downgrade(
    app: FastAPI, world: World, monkeypatch: pytest.MonkeyPatch, first: str
) -> None:
    owner, tasks, start = await _archived(app, world, INTRANET)
    if first == "revocation":
        hold = Hold()
        downgrade = _revoke(world, DOWNGRADE, hold, owner=world.users["owner"])
        result = await _revoke_first(world, hold, downgrade, restore_project(owner, INTRANET, 2))
        await _assert_rejected(world, result, tasks, start)
        return
    restored = await _restore_first(world, owner, monkeypatch, _downgrade_result(world))
    await _assert_restore_stays(world, owner, restored)
    assert await task_states(world, INTRANET) != tasks  # the ranks moved


# AT-106 restore pair 2 (AC-28 rules 1, 5 and 8): an owner transfer to another Contributor.
# Transfer first: the restore is rejected and no rank changes. Restore first: it stays, and the
# next request of the former owner is denied
@pytest.mark.parametrize("first", ["revocation", "restore"])
async def test_at106_restore_against_owner_transfer(
    app: FastAPI, world: World, monkeypatch: pytest.MonkeyPatch, first: str
) -> None:
    owner, tasks, start = await _archived(app, world, INTRANET)
    params = {"admin": world.users["contributor"], "project": INTRANET}
    if first == "revocation":
        hold = Hold()
        transfer = _revoke(world, OWNER_TRANSFER, hold, **params)
        result = await _revoke_first(world, hold, transfer, restore_project(owner, INTRANET, 2))
        await _assert_rejected(world, result, tasks, start)
        return
    restored = await _restore_first(world, owner, monkeypatch, _transfer_result(world, params))
    await _assert_restore_stays(world, owner, restored)
    new_owner = await world.browser(app, "contributor")
    assert (await archive_project(new_owner, INTRANET, 3)).status == 200


# AT-106 restore pair 4 (AC-28 rules 1, 5 and 8, spec 147 "Concurrency with owner-only actions"):
# the owner transfer through the route. Transfer first: the former owner's restore gets 403 and
# nothing of it commits. Restore first: the transfer commits on the new revision, and the next
# archive or restore request of the former owner is denied
@pytest.mark.parametrize("first", ["transfer", "restore"])
async def test_at106_restore_against_route_owner_transfer(
    app: FastAPI, world: World, monkeypatch: pytest.MonkeyPatch, first: str
) -> None:
    owner, tasks, start = await _archived(app, world, INTRANET)
    admin = await world.browser(app, "admin")
    if first == "transfer":
        hold = _hold_after(monkeypatch, grants_module, "bump_disclosure_revision")
        transfer = put_owner(admin, INTRANET, world.users["contributor"], if_match=2)
        result = await _revoke_first(world, hold, transfer, restore_project(owner, INTRANET, 2))
        assert (result.status, result.json()) == (403, FORBIDDEN)
        assert await project_state(world, INTRANET) == (True, 3)  # the transfer only
        assert await task_states(world, INTRANET) == tasks  # no rank changes
        assert await archive_entries(world, INTRANET) == ["project.archived"]
        assert await revision(world) == start + 1
        return
    hold = _hold_after(monkeypatch, archive_module, "record_project_activity")
    restored, transferred = await _ordered(
        world,
        hold,
        restore_project(owner, INTRANET, 2),
        put_owner(admin, INTRANET, world.users["contributor"], if_match=3),
    )
    assert (restored.status, transferred.status) == (200, 204), (restored.body, transferred.body)
    assert await project_state(world, INTRANET) == (False, 4)
    for send in (archive_project, restore_project):
        following = await send(owner, INTRANET, 4)
        assert (following.status, following.json()) == (403, FORBIDDEN)
    assert await project_state(world, INTRANET) == (False, 4)
    assert await archive_entries(world, INTRANET) == ["project.archived", "project.restored"]
    assert await revision(world) == start + 2


# AT-106 restore pair 3 (DEC-50.6, spec 147 section e): the removal of the Platform team grant to
# Research. The owner's restore does not depend on a grant, so it commits in both orders. The pair
# proves the commit order only. The grantee loses the read in both orders
@pytest.mark.parametrize("first", ["revocation", "restore"])
async def test_at106_restore_against_grant_removal(
    app: FastAPI, world: World, monkeypatch: pytest.MonkeyPatch, first: str
) -> None:
    grantee = await world.browser(app, "contributor")
    assert (await read_project(grantee, RESEARCH)).status == 200
    owner, _tasks, start = await _archived(app, world, RESEARCH)
    params = {"project": RESEARCH, "team": PLATFORM}
    restore = restore_project(owner, RESEARCH, 2)
    if first == "revocation":
        hold = Hold()
        removal = _revoke(world, GRANT_REMOVAL, hold, **params)
        result = await _revoke_first(world, hold, removal, restore)
    else:
        hold = _hold_after(monkeypatch, archive_module, "record_project_activity")
        result, _ = await _ordered(world, hold, restore, _grant_result(world, params))
    assert result.status == 200, result.body
    assert await project_state(world, RESEARCH) == (False, 3)
    assert await archive_entries(world, RESEARCH) == ["project.archived", "project.restored"]
    assert await revision(world) == start + 2  # the restore and the removal
    assert (await read_project(grantee, RESEARCH)).status == 404


# AT-106 adversarial: the archive against a downgrade of the owner, downgrade first. The archive is
# rejected and the project stays unarchived. A short exclusive section has the same rule
async def test_at106_archive_against_downgrade(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    start = await revision(world)
    hold = Hold()
    downgrade = _revoke(world, DOWNGRADE, hold, owner=world.users["owner"])
    result = await _revoke_first(world, hold, downgrade, archive_project(owner, INTRANET, 1))
    assert (result.status, result.json()) == (403, FORBIDDEN)
    assert await project_state(world, INTRANET) == (False, 1)
    assert await archive_entries(world, INTRANET) == []
    assert await revision(world) == start + 1


# AT-106 adversarial: a failure after the rank moves rolls back the whole restore. No rank, flag,
# entry or bump commits (Decision 13 A: one transaction)
async def test_adversarial_failure_rolls_back_everything(
    app: FastAPI, world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    owner, tasks, start = await _archived(app, world, INTRANET)

    async def fail(*_args: Any, **_kwargs: Any) -> None:
        raise RuntimeError("stop after the ranks")

    monkeypatch.setattr(archive_module, "record_project_activity", fail)
    with pytest.raises(RuntimeError, match="stop after the ranks"):
        await restore_project(owner, INTRANET, 2)
    assert await project_state(world, INTRANET) == (True, 2)
    assert await task_states(world, INTRANET) == tasks
    assert await archive_entries(world, INTRANET) == ["project.archived"]
    assert await revision(world) == start
