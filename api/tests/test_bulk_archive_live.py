"""The live events of a bulk archive -- packet 161 AC2 (I4-14, spec 147 sections e and h).

DEC-29.1, AC-27 rule 12 (C): each changed task sends `task.left_board`, as the single archive of
packet 157 does. Each frame has its check before send, so no recipient gets a frame of a task that
it cannot read (AC-27 rule 7). AC-25 rule 20 (C): the one `access.changed` of the batch holds a
scope record for each changed task. An archive changes no access route (spec 147 section d), so
the record keeps the scope, and the inbox examination finds the same answer as for a single
archive.
"""

from __future__ import annotations

import uuid
from collections.abc import AsyncIterator
from typing import Any

import pytest
from fastapi import FastAPI
from sqlalchemy.ext.asyncio import AsyncEngine

import test_lock_order_board as board
from access_support import World, run
from archive_support import archive
from bulk_support import bulk
from detail_support import INTRANET, PLATFORM, PRIVATE, RESEARCH, assign
from live_support import live_client
from lock_support import LockRecorder, assert_dec_29_4
from outbox_support import highest_pos, outbox_after
from pm.live.affected import inboxes_affected
from pm.live.outbox import admissible
from pm.modules.tasks.bulk import run_bulk
from pm.modules.tasks.bulk_schemas import ArchiveWrite
from subscription_support import frames_for, running, subscribed, token_of
from task_support import insert_task
from test_live_team_board import left, team, without
from test_lock_order_board import NO_KEY_UPDATE, SHARE, UPDATE, _new, _only_write

pgrowlocks, runtime, recorder = board.pgrowlocks, board.runtime, board.recorder


@pytest.fixture
async def url(app: FastAPI) -> AsyncIterator[str]:
    async with running(app) as found:
        yield found


async def _done(world: World, project: uuid.UUID | None) -> str:
    admin = world.users["admin"]
    return str(await insert_task(world.engine, PLATFORM, project, state="done", created_by=admin))


def _body(task_ids: list[str]) -> dict[str, Any]:
    return {"action": "archive", "task_ids": task_ids}


# AC2 (AT-141, DEC-29.1, AC-27 rules 7 and 12): the admin archives three Done tasks. The
# contributor reads the Intranet and Research tasks, not the Private budget one. Its Platform
# board gets the departure of the two readable tasks only. The admin gets all three. No frame
# names a title or a team
async def test_at141_departures_only_for_readable_tasks(
    app: FastAPI, world: World, url: str
) -> None:
    admin = await world.browser(app, "admin")
    readable = [await _done(world, INTRANET), await _done(world, RESEARCH)]
    hidden = await _done(world, PRIVATE)
    ids = [*readable, hidden]
    contributor = await token_of(world, app, "contributor")
    admin_token = await token_of(world, app, "admin")
    async with live_client(url, contributor) as client, live_client(url, admin_token) as other:
        await subscribed(client, "p", team(PLATFORM))
        await subscribed(other, "p", team(PLATFORM))
        assert (await bulk(admin, _body(ids))).status == 200
        seen = without(await frames_for(other, 1.5), "view.refetch")
        frames = without(await frames_for(client, 0.5), "view.refetch")
    ordered = sorted(ids, key=uuid.UUID)
    assert frames == [left("p", task_id) for task_id in ordered if task_id != hidden]
    assert seen == [left("p", task_id) for task_id in ordered]
    assert hidden not in str(frames)


# AC2 (AC-25 rule 20, AC-29 rule 2): the batch payload is admissible. The inbox examination of a
# user notified on an archived task gives the same answer for the batch record and for the
# payload of a single archive: an archive changes no access route
async def test_batch_record_matches_single_archive(app: FastAPI, world: World) -> None:
    owner, admin = await world.browser(app, "owner"), await world.browser(app, "admin")
    in_batch, single = await _done(world, None), await _done(world, None)
    for task_id in (in_batch, single):
        assert (await assign(owner, task_id, world.users["contributor"])).status == 201
    pos = await highest_pos(world.engine)
    assert (await bulk(admin, _body([in_batch]))).status == 200
    assert (await archive(admin, single, if_match=1)).status == 200
    changes = [
        row["payload"]
        for row in await outbox_after(world.engine, pos)
        if row["event_type"] == "access.changed"
    ]
    assert len(changes) == 2
    assert all(admissible("access.changed", change) for change in changes)
    contributor = await world.actor("contributor")
    async with world.engine.connect() as connection:
        for change in changes:
            assert await inboxes_affected(connection, [change], [(contributor, 0)]) == [False]


# AC6 (DEC-29.4, spec 147 section e): a bulk archive takes disclosure_revision FOR UPDATE first,
# the project FOR SHARE, no column (an archive writes no rank), then the task rows in ID order,
# and the outbox lock last. No upgrade
async def test_bulk_archive_lock_order(
    world: World, runtime: AsyncEngine, recorder: LockRecorder
) -> None:
    made = [await _new(runtime, world, f"Done {n}") for n in range(3)]
    ids = [task.id for task in made]
    await run(world.engine, "UPDATE task SET workflow_state = 'done' WHERE id = ANY(:ids)", ids=ids)
    body = ArchiveWrite(action="archive", task_ids=ids, change_revisions=[1, 1, 1])
    recorder.clear()
    await run_bulk(runtime, await world.actor("owner"), body)
    write = _only_write(recorder)
    assert_dec_29_4(write)
    records = write.records()
    assert records[0] == (1, "disclosure_revision", "row", UPDATE)
    assert [record for record in records if record[1] == "project"] == [
        (2, "project", INTRANET, SHARE)
    ]
    assert [record for record in records if record[0] == 3] == []
    tasks = [record for record in records if record[0] == 4]
    assert tasks == [(4, "task", task_id, NO_KEY_UPDATE) for task_id in sorted(ids)]
    assert records[-1][2] == board.OUTBOX[0][2]
