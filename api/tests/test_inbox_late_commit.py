"""Late notifications: a commit below the loaded cutoff -- packet 031 AC6.

DEC-45 build-plan condition 1 (AT-64 groundwork): `created_at` is the start time of the writing
transaction. A notification whose transaction starts first and commits last sorts below rows that
a client loaded before the commit. The refresh of packet 031 (spec 031, "Refresh") reads the
newest rows again from the top, at least as many as the client shows, and keys rows by ID. It
never asks for rows "newer than" a loaded row. Rows below the refreshed range stay reachable
through its `next_cursor`. The client part is in `web/src/Inbox.test.tsx`.
"""

from __future__ import annotations

import asyncio
import uuid
from datetime import datetime
from typing import Any

from fastapi import FastAPI
from sqlalchemy import text

from access_support import World, value
from identity_support import Browser
from inbox_support import inbox, new_task, notify, unread_value, write_notification


async def _created(world: World, notification_id: uuid.UUID) -> datetime:
    found: datetime = await value(
        world.engine, "SELECT created_at FROM notification WHERE id = :id", id=notification_id
    )
    return found


async def _ids(browser: Browser, query: str) -> tuple[list[str], Any]:
    result = await inbox(browser, query)
    assert result.status == 200, result.body
    body = result.json()
    return [item["id"] for item in body["items"]], body["next_cursor"]


async def _late_row(world: World, after: Any) -> uuid.UUID:
    """A notification whose transaction starts first, waits until `after()` committed the newer
    rows and the client loaded, and then commits. Returns its ID."""
    task_id = await new_task(world, "Late")
    async with world.engine.connect() as connection:
        transaction = await connection.begin()
        await connection.execute(text("SELECT now()"))  # fixes the transaction start time
        await asyncio.sleep(0.05)
        await after()
        late = await write_notification(
            connection,
            recipient=world.users["contributor"],
            task_id=task_id,
            actor=world.users["owner"],
        )
        await transaction.commit()
    return late


# AC6: a late row sorts below the newest loaded row. The refresh from the top finds it once, and
# the bottom row moves to the next page, where Load more finds it once.
async def test_late_commit_below_the_top_cutoff(app: FastAPI, world: World) -> None:
    old, _ = await notify(world, "contributor", "Old", age="1 hour")
    contributor = await world.browser(app, "contributor")
    loaded: dict[str, Any] = {}

    async def newer_then_load() -> None:
        loaded["new"], _ = await notify(world, "contributor", "New")
        loaded["ids"], _ = await _ids(contributor, "limit=2")

    late = await _late_row(world, newer_then_load)
    assert loaded["ids"] == [str(loaded["new"]), str(old)]  # the client view before the commit
    # The late row is older than the top of the loaded page: a "newer than" read misses it.
    assert await _created(world, late) < await _created(world, loaded["new"])
    refreshed, cursor = await _ids(contributor, f"limit={len(loaded['ids'])}")
    assert refreshed == [str(loaded["new"]), str(late)]
    assert cursor is not None
    rest, end = await _ids(contributor, f"limit=2&cursor={cursor}")
    assert rest == [str(old)] and end is None
    assert await unread_value(contributor) == 3


# AC6: the client shows every row, and the late row sorts below the bottom of the loaded range. A
# refresh of at least one page from the top still finds it.
async def test_late_commit_below_the_bottom_cutoff(app: FastAPI, world: World) -> None:
    contributor = await world.browser(app, "contributor")
    loaded: dict[str, Any] = {}

    async def newer_then_load() -> None:
        loaded["new"], _ = await notify(world, "contributor", "New")
        loaded["ids"], loaded["cursor"] = await _ids(contributor, "")

    late = await _late_row(world, newer_then_load)
    assert loaded["ids"] == [str(loaded["new"])] and loaded["cursor"] is None
    assert await _created(world, late) < await _created(world, loaded["new"])
    refreshed, cursor = await _ids(contributor, "")
    assert refreshed == [str(loaded["new"]), str(late)] and cursor is None
    unread_ids, _ = await _ids(contributor, "state=unread")
    assert unread_ids == refreshed
