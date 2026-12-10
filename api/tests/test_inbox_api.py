"""The own inbox read API, Mark read and Mark all read -- packet 031 AC1 to AC5.

NT-01 (C): the inbox and the unread count. NT-02 (C): labels from current authorised data, rows
and counts with current task access. NT-03 (C): unread and all filters, Mark read, Mark all
currently accessible notifications read, newest first. AC-21 (C): Contributors and administrators
use their own inbox. No recipient can read another person's inbox. 06 names no AT for these rules.
"""

from __future__ import annotations

import asyncio
import base64
import json
import uuid
from typing import Any

from fastapi import FastAPI

from access_support import World, run
from detail_support import PRIVATE, RESEARCH, assign, patch_task, read_task
from detail_support import new_task as new_api_task
from inbox_support import (
    INBOX,
    ITEM_KEYS,
    PAGE_KEYS,
    TASK_KEYS,
    inbox,
    leave_platform,
    mark_all_read,
    mark_read,
    notify,
    read_at,
    titles,
    unread,
    unread_value,
    write_notification,
)
from outbox_support import highest_pos, outbox_after
from pm.common.problems import INVALID_CURSOR
from task_support import FORBIDDEN, NOT_FOUND, move

READ = "UPDATE notification SET read_at = now() WHERE id = :id"
UNAUTHENTICATED = {"type": "unauthenticated", "title": "Sign-in required.", "status": 401}


def _cursor(context: str, key: list[Any]) -> str:
    raw = json.dumps({"c": context, "k": key}).encode()
    return base64.urlsafe_b64encode(raw).decode().rstrip("=")


async def _three(world: World) -> dict[str, uuid.UUID]:
    """Three notifications of the Contributor, oldest first by age, and one of the owner."""
    found = {}
    for title, age in (("Oldest", "3 hours"), ("Middle", "2 hours"), ("Newest", "1 hour")):
        found[title], _ = await notify(world, "contributor", title, age=age)
    found["Owner's"], _ = await notify(world, "owner", "Owner's")
    return found


# AC1 (NT-03, NT-02): the own rows, newest first, with the exact keys and current labels
async def test_list_newest_first(app: FastAPI, world: World) -> None:
    ids = await _three(world)
    contributor = await world.browser(app, "contributor")
    result = await inbox(contributor)
    assert result.status == 200, result.body
    body = result.json()
    assert set(body) == PAGE_KEYS
    assert titles(result) == ["Newest", "Middle", "Oldest"]
    assert body["total"] == 3 and body["next_cursor"] is None
    first = body["items"][0]
    assert set(first) == ITEM_KEYS and set(first["task"]) == TASK_KEYS
    assert first["id"] == str(ids["Newest"])
    assert first["kind"] == "assignment"
    assert first["read"] is False
    assert first["actor"] == {"id": str(world.users["owner"]), "name": "Owner"}
    assert first["task"]["display_id"].startswith("T-")


# AC1 (NT-02): a label is the current title and name, never a copy
async def test_labels_are_current(app: FastAPI, world: World) -> None:
    _, task_id = await notify(world, "contributor", "Before")
    await run(world.engine, "UPDATE task SET title = 'After' WHERE id = :id", id=task_id)
    rename = "UPDATE \"user\" SET name = 'Renamed' WHERE id = :id"
    await run(world.engine, rename, id=world.users["owner"])
    contributor = await world.browser(app, "contributor")
    item = (await inbox(contributor)).json()["items"][0]
    assert item["task"]["title"] == "After"
    assert item["actor"]["name"] == "Renamed"


# AC1 (NT-03): the unread and all filters
async def test_unread_and_all_filters(app: FastAPI, world: World) -> None:
    ids = await _three(world)
    await run(world.engine, READ, id=ids["Middle"])
    contributor = await world.browser(app, "contributor")
    assert titles(await inbox(contributor, "state=unread")) == ["Newest", "Oldest"]
    everything = await inbox(contributor, "state=all")
    assert titles(everything) == ["Newest", "Middle", "Oldest"]
    assert [item["read"] for item in everything.json()["items"]] == [False, True, False]
    assert titles(await inbox(contributor)) == titles(everything)  # all is the default
    assert (await inbox(contributor, "state=read")).status == 422


# AC1 (NT-03): cursor paging, each row once, with the total of the filter on every page
async def test_paging(app: FastAPI, world: World) -> None:
    await _three(world)
    contributor = await world.browser(app, "contributor")
    first = await inbox(contributor, "limit=2")
    assert titles(first) == ["Newest", "Middle"] and first.json()["total"] == 3
    cursor = first.json()["next_cursor"]
    second = await inbox(contributor, f"limit=2&cursor={cursor}")
    assert titles(second) == ["Oldest"]
    assert second.json()["total"] == 3 and second.json()["next_cursor"] is None


# AC1 adversarial: a cursor of the other filter, a forged row ID, another user's row ID and a
# malformed cursor give the one 400 body
async def test_adversarial_cursors(app: FastAPI, world: World) -> None:
    ids = await _three(world)
    contributor = await world.browser(app, "contributor")
    cursor = (await inbox(contributor, "limit=1")).json()["next_cursor"]
    bad = [
        ("state=unread", cursor),
        ("state=all", _cursor("notifications:all", [str(uuid.uuid7())])),
        ("state=all", _cursor("notifications:all", [str(ids["Owner's"])])),
        ("state=all", _cursor("notifications:all", [17])),
        ("state=all", "not-a-cursor"),
    ]
    for query, value in bad:
        result = await inbox(contributor, f"{query}&cursor={value}")
        assert (result.status, result.json()) == (400, INVALID_CURSOR), query


# AC1 adversarial: a row marked read while the unread filter pages still anchors the next page
async def test_unread_paging_after_mark(app: FastAPI, world: World) -> None:
    await _three(world)
    contributor = await world.browser(app, "contributor")
    first = (await inbox(contributor, "state=unread&limit=1")).json()
    assert (await mark_read(contributor, first["items"][0]["id"])).status == 204
    second = await inbox(contributor, f"state=unread&limit=1&cursor={first['next_cursor']}")
    assert second.status == 200 and titles(second) == ["Middle"]


# AC2 (NT-01): the unread count
async def test_unread_count(app: FastAPI, world: World) -> None:
    ids = await _three(world)
    contributor = await world.browser(app, "contributor")
    assert (await unread(contributor)).json() == {"unread": 3}
    await run(world.engine, READ, id=ids["Oldest"])
    assert await unread_value(contributor) == 2
    owner = await world.browser(app, "owner")
    assert await unread_value(owner) == 1


# AC3 (NT-02, AC-21): a task that the recipient never could read shows nothing and counts nothing
async def test_unreadable_task_hidden(app: FastAPI, world: World) -> None:
    await notify(world, "contributor", "Readable")
    await notify(world, "contributor", "Private", project=PRIVATE)
    contributor = await world.browser(app, "contributor")
    result = await inbox(contributor)
    assert titles(result) == ["Readable"] and result.json()["total"] == 1
    assert await unread_value(contributor) == 1


# AC3 adversarial (NT-02): a task that became unreadable leaves the list and the count. The
# access comes back, and so does the row.
async def test_adversarial_task_became_unreadable(app: FastAPI, world: World) -> None:
    await notify(world, "contributor", "Intranet")
    await notify(world, "contributor", "Research", project=RESEARCH)
    contributor = await world.browser(app, "contributor")
    assert sorted(titles(await inbox(contributor))) == ["Intranet", "Research"]
    await leave_platform(world, "contributor")
    assert titles(await inbox(contributor)) == ["Intranet"]
    assert await unread_value(contributor) == 1
    assert sorted(titles(await inbox(contributor, "state=unread"))) == ["Intranet"]


# AC3 (AC-21): a Portfolio viewer gets the normal 403 on every route. No session gives 401.
async def test_viewer_and_signed_out(app: FastAPI, world: World) -> None:
    notification_id, _ = await notify(world, "contributor", "Mine")
    viewer = await world.browser(app, "viewer")
    for result in (
        await inbox(viewer),
        await unread(viewer),
        await mark_read(viewer, notification_id),
        await mark_all_read(viewer),
    ):
        assert (result.status, result.json()) == (403, FORBIDDEN)
    assert await read_at(world.engine, notification_id) is None
    anonymous = await world.browser(app, "contributor")
    anonymous.cookies.clear()
    for path in (INBOX, f"{INBOX}/unread-count"):
        result = await anonymous.send("GET", path)
        assert (result.status, result.json()) == (401, UNAUTHENTICATED)


# AC3 (AC-21): an administrator reads only the own inbox, not the rows of other users
async def test_administrator_reads_own_rows_only(app: FastAPI, world: World) -> None:
    await notify(world, "contributor", "Contributor's")
    await notify(world, "admin", "Admin's", project=PRIVATE)
    admin = await world.browser(app, "admin")
    assert titles(await inbox(admin)) == ["Admin's"]
    assert await unread_value(admin) == 1


# AC4 (NT-03): Mark read sets read_at once. A second call changes nothing.
async def test_mark_read(app: FastAPI, world: World) -> None:
    ids = await _three(world)
    contributor = await world.browser(app, "contributor")
    result = await mark_read(contributor, ids["Middle"])
    assert result.status == 204 and result.body == b""
    first = await read_at(world.engine, ids["Middle"])
    assert first is not None
    assert (await mark_read(contributor, ids["Middle"])).status == 204
    assert await read_at(world.engine, ids["Middle"]) == first
    assert await unread_value(contributor) == 2
    assert await read_at(world.engine, ids["Newest"]) is None


# AC4 adversarial (AC-21, NT-02): another user's ID, a missing ID and the ID of a row whose task
# became unreadable give the same 404 and change nothing
async def test_adversarial_mark_read_not_found(app: FastAPI, world: World) -> None:
    ids = await _three(world)
    research, _ = await notify(world, "contributor", "Research", project=RESEARCH)
    await leave_platform(world, "contributor")
    contributor = await world.browser(app, "contributor")
    for target in (ids["Owner's"], uuid.uuid7(), research):
        result = await mark_read(contributor, target)
        assert (result.status, result.json()) == (404, NOT_FOUND)
    assert await read_at(world.engine, ids["Owner's"]) is None
    assert await read_at(world.engine, research) is None
    assert (await mark_read(contributor, "not-a-uuid")).status == 422


# AC4 (CSRF, packet 007): Mark read without the CSRF header is refused and changes nothing
async def test_mark_read_needs_csrf(app: FastAPI, world: World) -> None:
    notification_id, _ = await notify(world, "contributor", "Mine")
    contributor = await world.browser(app, "contributor")
    result = await contributor.send("POST", f"{INBOX}/{notification_id}/read", body=b"")
    assert result.status == 403
    assert await read_at(world.engine, notification_id) is None


# AC4 (spec 025 f): Mark read publishes one `notifications.changed` for the actor. A Mark read
# that changes nothing publishes nothing.
async def test_mark_read_event(app: FastAPI, world: World) -> None:
    notification_id, _ = await notify(world, "contributor", "Mine")
    contributor = await world.browser(app, "contributor")
    start = await highest_pos(world.engine)
    assert (await mark_read(contributor, notification_id)).status == 204
    rows = await outbox_after(world.engine, start)
    assert [(row["event_type"], row["payload"]) for row in rows] == [
        ("notifications.changed", {"user_id": str(world.users["contributor"])})
    ]
    middle = await highest_pos(world.engine)
    assert (await mark_read(contributor, notification_id)).status == 204
    assert (await mark_all_read(contributor)).status == 204
    assert await outbox_after(world.engine, middle) == []


# AC5 (NT-03): Mark all read marks every accessible unread row of the actor and no other row
async def test_mark_all_read(app: FastAPI, world: World) -> None:
    ids = await _three(world)
    private, _ = await notify(world, "contributor", "Private", project=PRIVATE)
    contributor = await world.browser(app, "contributor")
    start = await highest_pos(world.engine)
    assert (await mark_all_read(contributor)).status == 204
    for title in ("Oldest", "Middle", "Newest"):
        assert await read_at(world.engine, ids[title]) is not None
    assert await read_at(world.engine, ids["Owner's"]) is None  # another person's row
    assert await read_at(world.engine, private) is None  # not accessible now (NT-03)
    assert await unread_value(contributor) == 0
    assert titles(await inbox(contributor, "state=unread")) == []
    events = await outbox_after(world.engine, start)
    assert [row["payload"] for row in events] == [{"user_id": str(world.users["contributor"])}]


# AC5 adversarial: Mark all read racing a new notification. A row whose transaction has not
# committed when Mark all read runs stays unread, and the count shows it after its commit.
async def test_adversarial_mark_all_read_races_new_row(app: FastAPI, world: World) -> None:
    await notify(world, "contributor", "Seen")
    _, task_id = await notify(world, "owner", "Late task")
    contributor = await world.browser(app, "contributor")
    async with world.engine.connect() as connection:
        transaction = await connection.begin()
        late = await write_notification(
            connection,
            recipient=world.users["contributor"],
            task_id=task_id,
            actor=world.users["owner"],
        )
        assert (await mark_all_read(contributor)).status == 204
        await transaction.commit()
    assert await read_at(world.engine, late) is None
    assert await unread_value(contributor) == 1
    assert titles(await inbox(contributor, "state=unread")) == ["Late task"]


# AC5 adversarial: two concurrent Mark all read calls mark each row once and publish one event
async def test_adversarial_concurrent_mark_all_read(app: FastAPI, world: World) -> None:
    await _three(world)
    contributor = await world.browser(app, "contributor")
    start = await highest_pos(world.engine)
    results = await asyncio.gather(mark_all_read(contributor), mark_all_read(contributor))
    assert [result.status for result in results] == [204, 204]
    assert len(await outbox_after(world.engine, start)) == 1
    assert await unread_value(contributor) == 0


# AC11 (AT-80, NT-01): only a newly added assignee other than the actor gets a notification. A
# self-assignment, a task edit and a state move add none.
async def test_only_assignment_notifies(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    contributor = await world.browser(app, "contributor")
    card = await new_api_task(owner, title="Edited")
    assert (await assign(owner, card["id"], world.users["owner"])).status == 201
    detail = (await read_task(owner, card["id"])).json()
    edited = await patch_task(owner, card["id"], {"title": "Edited 2"}, detail["detail_revision"])
    assert edited.status == 200, edited.body
    assert (await move(owner, card, "in_progress")).status == 200
    assert await unread_value(owner) == 0
    assert await unread_value(contributor) == 0
    assert (await assign(owner, card["id"], world.users["contributor"])).status == 201
    assert titles(await inbox(contributor)) == ["Edited 2"]
    assert titles(await inbox(owner)) == []


# AC3 adversarial (round 2, NT-02, AC-21): a cursor whose anchor row belongs to a task that the
# actor can no longer read gives the same 400 as a forged cursor, so it does not disclose that
# the hidden notification still exists
async def test_adversarial_revoked_cursor_anchor(app: FastAPI, world: World) -> None:
    await notify(world, "contributor", "Intranet", age="2 hours")
    await notify(world, "contributor", "Research", project=RESEARCH, age="1 hour")
    contributor = await world.browser(app, "contributor")
    first = await inbox(contributor, "limit=1")
    assert titles(first) == ["Research"]
    cursor = first.json()["next_cursor"]
    await leave_platform(world, "contributor")
    revoked = await inbox(contributor, f"limit=1&cursor={cursor}")
    forged = await inbox(
        contributor, f"limit=1&cursor={_cursor('notifications:all', [str(uuid.uuid7())])}"
    )
    assert (forged.status, forged.json()) == (400, INVALID_CURSOR)
    assert (revoked.status, revoked.json()) == (forged.status, forged.json())
