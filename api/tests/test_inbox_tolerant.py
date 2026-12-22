"""The tolerant inbox reader -- packet 077 AC9.

Spec 065 section c, "Rollback of the inbox reader": one selector, `own_supported()`, keeps only the
user's readable rows whose activity action is in `KINDS`. The list, the unread count, the cursor
anchors, Mark read and Mark all read all use it. An image that does not know a later kind shows
nothing for its rows, counts nothing and never marks them read, so they are still unread after
the roll forward. Packet 077 used `task.comment_added`. Packet 088 (I3-08) gives that action its
notification kind, so the test row now uses `task.assignee_removed`, an action with no kind.
"""

from __future__ import annotations

import uuid

from fastapi import FastAPI
from sqlalchemy import func, select

from access_support import World, run
from detail_support import PRIVATE
from inbox_support import inbox, mark_all_read, mark_read, notify, read_at, titles, unread_value
from pm.common.pagination import encode_cursor
from pm.modules.notifications.enums import InboxState
from pm.modules.notifications.inbox import inbox_rows, own_supported
from pm.modules.notifications.models import notification

UNKNOWN = "task.assignee_removed"


async def _unknown_kind(world: World, title: str) -> uuid.UUID:
    """A notification of the contributor whose activity row has an action outside `KINDS`."""
    notification_id, _task = await notify(world, "contributor", title)
    await run(
        world.engine,
        "UPDATE activity SET action = :action, details = '{}'::jsonb"
        " WHERE id = (SELECT activity_id FROM notification WHERE id = :id)",
        action=UNKNOWN,
        id=notification_id,
    )
    return notification_id


# AC9 (spec 065 "New test (I3-06)"): with one row of an unknown action, the list, the count and
# Mark all read ignore it, and the row stays unread
async def test_unknown_kind_ignored(app: FastAPI, world: World) -> None:
    known, _task = await notify(world, "contributor", "Known kind")
    unknown = await _unknown_kind(world, "Later kind")
    contributor = await world.browser(app, "contributor")
    listed = await inbox(contributor)
    assert listed.status == 200, listed.body
    assert (titles(listed), listed.json()["total"]) == (["Known kind"], 1)
    unread_listed = await inbox(contributor, "state=unread")
    assert titles(unread_listed) == ["Known kind"]
    assert await unread_value(contributor) == 1
    assert (await mark_all_read(contributor)).status == 204
    assert await read_at(world.engine, known) is not None
    assert await read_at(world.engine, unknown) is None
    assert await unread_value(contributor) == 0


# AC9: Mark read of such a row gets the missing-row answer and changes nothing
async def test_mark_read_of_unknown_kind(app: FastAPI, world: World) -> None:
    unknown = await _unknown_kind(world, "Later kind")
    contributor = await world.browser(app, "contributor")
    result = await mark_read(contributor, unknown)
    assert result.status == 404
    assert await read_at(world.engine, unknown) is None


# AC9 adversarial: a cursor anchored on such a row gets the 400 of a missing anchor, as for a row
# of a task that the user cannot read
async def test_cursor_anchor_of_unknown_kind(app: FastAPI, world: World) -> None:
    unknown = await _unknown_kind(world, "Later kind")
    contributor = await world.browser(app, "contributor")
    cursor = encode_cursor("notifications:all", [str(unknown)])
    assert (await inbox(contributor, f"cursor={cursor}")).status == 400


# AC9 adversarial: after the roll forward (the kind becomes known again), the row shows and is
# still unread
async def test_roll_forward_keeps_unread(app: FastAPI, world: World) -> None:
    unknown = await _unknown_kind(world, "Later kind")
    contributor = await world.browser(app, "contributor")
    assert (await mark_all_read(contributor)).status == 204
    await run(
        world.engine,
        "UPDATE activity SET action = 'task.assignee_added',"
        " details = jsonb_build_object('user_id', CAST(:user AS text))"
        " WHERE id = (SELECT activity_id FROM notification WHERE id = :id)",
        user=str(world.users["contributor"]),
        id=unknown,
    )
    assert titles(await inbox(contributor)) == ["Later kind"]
    assert await unread_value(contributor) == 1


# Round 6 (AC9): `inbox_rows()` writes the rule of `own_supported()` on its own joins. The two
# give the same notification IDs for rows of a known kind, an unknown kind, another recipient and
# a task that the reader cannot read
async def test_inbox_rows_match_own_supported(world: World) -> None:
    await notify(world, "contributor", "Known kind")
    await _unknown_kind(world, "Later kind")
    await notify(world, "owner", "Another recipient")
    await notify(world, "contributor", "Hidden task", project=PRIVATE)
    actor = await world.actor("contributor")
    async with world.engine.connect() as connection:
        listed = set((await connection.execute(inbox_rows(actor, InboxState.ALL))).scalars())
        supported = set((await connection.execute(own_supported(actor))).scalars())
        everything = int(
            await connection.scalar(select(func.count()).select_from(notification)) or 0
        )
    assert listed == supported
    assert (len(supported), everything) == (1, 4)
