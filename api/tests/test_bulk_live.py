"""The live events of a bulk team change -- packet 087 AC8 (I3-09, spec 065 section e, steps 8
and 9).

AC-27 rule 12 (C): each changed task sends `task.left_board` on its old team board and
`column.changed` on the new one, as a single team change does (packet 081). Each frame has its
check before send, so no recipient gets a frame of a task that it cannot read. AC-29 rule 2 (C):
the one `access.changed` of the batch holds a scope record for each changed task, and the inbox
examination (`inboxes_affected()`) reads every record.
"""

from __future__ import annotations

import uuid
from collections.abc import AsyncIterator
from typing import Any

import pytest
from fastapi import FastAPI

from access_support import World
from bulk_support import bulk, team_body
from detail_support import DATA, INTRANET, PLATFORM, PRIVATE, RESEARCH, assign, new_task
from live_support import live_client
from outbox_support import highest_pos, outbox_after
from pm.live.affected import inboxes_affected
from pm.live.enums import EventType
from pm.live.outbox import OutboxEvents, admissible
from subscription_support import frames_for, running, subscribed, token_of
from test_live_team_board import left, team, without


@pytest.fixture
async def url(app: FastAPI) -> AsyncIterator[str]:
    async with running(app) as found:
        yield found


# AC8 (AC-27 rule 12, AT-86 for a batch): the admin changes the team of three tasks. The
# contributor reads the Intranet and Research tasks, not the Private budget one. Its Platform
# board gets the departure of the two readable tasks only. The admin gets all three, and the
# column reload on the Data board. No frame names a title or a team
async def test_departures_only_for_readable_tasks(app: FastAPI, world: World, url: str) -> None:
    owner, admin = await world.browser(app, "owner"), await world.browser(app, "admin")
    readable = [
        (await new_task(owner, PLATFORM, project, f"Live {n}"))["id"]
        for n, project in enumerate((INTRANET, RESEARCH))
    ]
    hidden = (await new_task(owner, PLATFORM, PRIVATE, "Hidden"))["id"]
    ids = [*readable, hidden]
    contributor = await token_of(world, app, "contributor")
    admin_token = await token_of(world, app, "admin")
    async with live_client(url, contributor) as client, live_client(url, admin_token) as other:
        await subscribed(client, "p", team(PLATFORM))
        await subscribed(other, "p", team(PLATFORM))
        await subscribed(other, "d", team(DATA))
        assert (await bulk(admin, team_body(ids, DATA))).status == 200
        seen = without(await frames_for(other, 1.5), "view.refetch")
        frames = without(await frames_for(client, 0.5), "view.refetch")
    ordered = sorted(ids, key=uuid.UUID)
    assert frames == [left("p", task_id) for task_id in ordered if task_id != hidden]
    assert [item for item in seen if item["sub"] == "p"] == [left("p", t) for t in ordered]
    assert {item["type"] for item in seen if item["sub"] == "d"} == {"column.changed"}
    assert hidden not in str(frames)


# AC8 (spec 065 step 8): the payload of the batch is admissible, and a malformed scope record
# is not (the hub drops it and the collector refuses it)
def test_scope_records_admissible() -> None:
    record = {
        "task_id": str(uuid.uuid7()),
        "project_id": None,
        "from_team_id": str(PLATFORM),
        "to_team_id": str(DATA),
    }
    assert admissible("access.changed", {"kind": "task.team_changed", "tasks": [record]})
    extra = {**record, "title": "Leak"}
    assert not admissible("access.changed", {"kind": "task.team_changed", "tasks": [extra]})
    assert not admissible("access.changed", {"tasks": "not a list"})
    with pytest.raises(ValueError, match="payload keys"):
        OutboxEvents().add(EventType.ACCESS_CHANGED, {"tasks": [{"task_id": uuid.uuid7()}]})


# AC8 (AC-29 rule 2, spec 065 step 8): the inbox of a user is affected when a task of one of its
# notifications left its readable scope in the batch. The examination undoes every scope record
# of the one `access.changed`. The contributor, notified on an operational Platform task, loses
# it to Data. The owner has no notification, so its inbox is not affected
async def test_inbox_affected_by_each_record(app: FastAPI, world: World) -> None:
    owner, admin = await world.browser(app, "owner"), await world.browser(app, "admin")
    first = (await new_task(owner, PLATFORM, None, "First"))["id"]
    notified = (await new_task(owner, PLATFORM, None, "Notified"))["id"]
    assert (await assign(owner, notified, world.users["contributor"])).status == 201
    pos = await highest_pos(world.engine)
    assert (await bulk(admin, team_body([first, notified], DATA))).status == 200
    (change,) = [
        row["payload"]
        for row in await outbox_after(world.engine, pos)
        if row["event_type"] == "access.changed"
    ]
    assert [record["task_id"] for record in change["tasks"]] == sorted(
        [first, notified], key=uuid.UUID
    )
    cases: list[tuple[Any, int]] = [
        (await world.actor("contributor"), 0),
        (await world.actor("owner"), 0),
    ]
    async with world.engine.connect() as connection:
        assert await inboxes_affected(connection, [change], cases) == [True, False]
