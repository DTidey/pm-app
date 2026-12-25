"""Increment 3 Gap cases of the bulk team change -- packet 120 (part A).

AT-106.21 to AT-106.24 (C, AC-28, DEC-29.4, DEC-47.2): the owner of the restricted project
Private budget, with no other access to it, makes a bulk team change of three of its tasks. An
owner transfer of the project runs at the same time. No owner transfer route exists before
Increment 4 (DEC-52.9), so the transfer runs with SQL as an access change, as the Increment 2
project-link tests do (`test_project_link_access.py`). David chose this on 2026-12-25 (Q3, A).
Transfer first: the bulk write is rejected and nothing commits. Write first: the change stays,
and the next bulk request of the former owner is denied.
"""

from __future__ import annotations

from typing import Any

import pytest
from fastapi import FastAPI

import pm.modules.tasks.bulk as bulk_module
from access_support import World, value
from admin_support import revision
from bulk_support import BULK, bulk, preview, rejected, revisions_of, team_body
from detail_support import DATA, PLATFORM, PRIVATE, events, new_task
from task_support import post, task_row
from test_project_link_access import OWNER_TRANSFER, _revoke_first, _transfer_result
from test_project_link_access import _revoke as _access_change
from test_task_team_access import Hold, _hold_after, _ordered

NOT_FOUND_ITEMS = rejected((0, "not_found"), (1, "not_found"), (2, "not_found"))


async def _private_tasks(app: FastAPI, world: World) -> tuple[Any, list[str], dict[str, Any]]:
    """Three Platform tasks of Private budget. The owner reads Private budget only as its
    owner: the project has no grant."""
    grants = await value(
        world.engine,
        "SELECT count(*) FROM project_access_grant WHERE project_id = :p",
        p=PRIVATE,
    )
    assert grants == 0
    owner = await world.browser(app, "owner")
    ids = [(await new_task(owner, PLATFORM, PRIVATE, f"AT-106 {n}"))["id"] for n in range(3)]
    rows = {task_id: await task_row(world.engine, task_id) for task_id in ids}
    return owner, ids, rows


async def _nothing_committed(world: World, ids: list[str], rows: dict[str, Any]) -> None:
    for task_id in ids:
        assert await task_row(world.engine, task_id) == rows[task_id]
        assert [item["action"] for item in await events(world.engine, task_id)] == ["task.created"]


def _params(world: World) -> dict[str, Any]:
    return {"admin": world.users["admin"], "project": PRIVATE}


# AT-106.21 and AT-106.22: the owner transfer holds after its revision increment. The bulk team
# change starts and waits for the lock. Then the transfer commits. The bulk write is rejected,
# because the former owner no longer reads the three tasks. Nothing of it commits for any of the
# three tasks, and only the transfer increments the revision.
async def test_at106_21_22_owner_transfer_first_rejects_bulk(app: FastAPI, world: World) -> None:
    owner, ids, rows = await _private_tasks(app, world)
    body = team_body(ids, DATA)
    revisions = await revisions_of(owner, body)
    start = await revision(world.engine)
    hold = Hold()
    transfer = _access_change(world, OWNER_TRANSFER, hold, **_params(world))
    result = await _revoke_first(world, hold, transfer, bulk(owner, body, revisions))
    assert (result.status, result.json()) == (422, NOT_FOUND_ITEMS)
    await _nothing_committed(world, ids, rows)
    assert await revision(world.engine) == start + 1  # the transfer only
    owner_id = await value(world.engine, "SELECT owner_id FROM project WHERE id = :p", p=PRIVATE)
    assert owner_id == world.users["admin"]


# AT-106.23 and AT-106.24: the bulk team change holds after its revision increment. The owner
# transfer starts and waits for the lock. Then the bulk write commits, and the team change of the
# three tasks stays committed after the transfer. The former owner then sends the next bulk
# request for the three tasks, as a preview and as a write. Each request is denied, and nothing
# changes.
@pytest.mark.parametrize("next_request", ["preview", "write"])
async def test_at106_23_24_bulk_first_stays_then_denied(
    app: FastAPI, world: World, monkeypatch: pytest.MonkeyPatch, next_request: str
) -> None:
    owner, ids, _rows = await _private_tasks(app, world)
    body = team_body(ids, DATA)
    revisions = await revisions_of(owner, body)
    start = await revision(world.engine)
    hold = _hold_after(monkeypatch, bulk_module, "bump_disclosure_revision")
    changed, _ = await _ordered(
        world, hold, bulk(owner, body, revisions), _transfer_result(world, _params(world))
    )
    assert changed.status == 200, changed.body
    assert await revision(world.engine) == start + 2
    after = {task_id: await task_row(world.engine, task_id) for task_id in ids}
    assert {row["team_id"] for row in after.values()} == {str(DATA)}
    for task_id in ids:
        actions = [item["action"] for item in await events(world.engine, task_id)]
        assert actions == ["task.created", "task.team_changed"]
    back = team_body(ids, PLATFORM)
    if next_request == "preview":
        denied = await preview(owner, back)
    else:
        current = [row["change_revision"] for row in after.values()]
        denied = await post(owner, BULK, {**back, "change_revisions": current})
    assert (denied.status, denied.json()) == (422, NOT_FOUND_ITEMS)
    assert {task_id: await task_row(world.engine, task_id) for task_id in ids} == after
