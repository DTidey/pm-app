"""Helpers for the notification inbox tests -- packet 031-notification-inbox.

`add_notification()` writes an assignment activity row and its notification directly on the owner
role, with a chosen age, so the tests control `created_at`. The API path of packet 019 writes the
same rows (`assign()` in detail_support).
"""

from __future__ import annotations

import json
import uuid
from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine

from access_support import World, get, run, value
from asgi_client import Result
from detail_support import INTRANET, PLATFORM
from identity_support import Browser
from task_support import insert_task, write_headers

INBOX = "/api/v1/me/notifications"
COUNT = f"{INBOX}/unread-count"
READ_ALL = f"{INBOX}/read-all"
PAGE_KEYS = {"items", "total", "next_cursor"}
ITEM_KEYS = {"id", "kind", "to_state", "created_at", "read", "actor", "task"}  # packet 088
TASK_KEYS = {"id", "display_id", "title"}

ACTIVITY = (
    "INSERT INTO activity (id, occurred_at, actor_id, action, audience, task_id, project_id,"
    " details) VALUES (:id, now() - CAST(:age AS interval), :actor, 'task.assignee_added',"
    " 'task_readers', :task, :project, CAST(:details AS jsonb))"
)
NOTIFICATION = (
    "INSERT INTO notification (id, recipient_id, task_id, activity_id, created_at)"
    " VALUES (:id, :recipient, :task, :activity, now() - CAST(:age AS interval))"
)


async def write_notification(
    connection: AsyncConnection,
    *,
    recipient: uuid.UUID,
    task_id: uuid.UUID,
    actor: uuid.UUID,
    project: uuid.UUID | None = INTRANET,
    age: str = "0 seconds",
) -> uuid.UUID:
    """The activity row and the notification in the caller's transaction. Returns the ID."""
    activity_id, notification_id = uuid.uuid7(), uuid.uuid7()
    details = json.dumps({"user_id": str(recipient)})
    await connection.execute(
        text(ACTIVITY),
        {
            "id": activity_id,
            "age": age,
            "actor": actor,
            "task": task_id,
            "project": project,
            "details": details,
        },
    )
    await connection.execute(
        text(NOTIFICATION),
        {
            "id": notification_id,
            "recipient": recipient,
            "task": task_id,
            "activity": activity_id,
            "age": age,
        },
    )
    return notification_id


async def add_notification(
    engine: AsyncEngine,
    *,
    recipient: uuid.UUID,
    task_id: uuid.UUID,
    actor: uuid.UUID,
    project: uuid.UUID | None = INTRANET,
    age: str = "0 seconds",
) -> uuid.UUID:
    async with engine.begin() as connection:
        return await write_notification(
            connection, recipient=recipient, task_id=task_id, actor=actor, project=project, age=age
        )


async def new_task(
    world: World,
    title: str,
    project: uuid.UUID | None = INTRANET,
    team: uuid.UUID = PLATFORM,
) -> uuid.UUID:
    return await insert_task(
        world.engine, team, project, title=title, created_by=world.users["owner"]
    )


async def notify(
    world: World,
    recipient: str,
    title: str,
    *,
    project: uuid.UUID | None = INTRANET,
    team: uuid.UUID = PLATFORM,
    age: str = "0 seconds",
) -> tuple[uuid.UUID, uuid.UUID]:
    """A new task assigned to `recipient` by the owner. Returns (notification ID, task ID)."""
    task_id = await new_task(world, title, project, team)
    notification_id = await add_notification(
        world.engine,
        recipient=world.users[recipient],
        task_id=task_id,
        actor=world.users["owner"],
        project=project,
        age=age,
    )
    return notification_id, task_id


async def inbox(browser: Browser, query: str = "") -> Result:
    return await get(browser, INBOX, query)


async def unread(browser: Browser) -> Result:
    """The count route is `background`: no marker (SES-01 item 4)."""
    return await browser.send("GET", COUNT)


async def unread_value(browser: Browser) -> int:
    result = await unread(browser)
    assert result.status == 200, result.body
    found: int = result.json()["unread"]
    return found


def titles(result: Result) -> list[str]:
    return [item["task"]["title"] for item in result.json()["items"]]


async def mark_read(browser: Browser, notification_id: uuid.UUID | str) -> Result:
    path = f"{INBOX}/{notification_id}/read"
    return await browser.send("POST", path, headers=write_headers(browser), body=b"")


async def mark_all_read(browser: Browser) -> Result:
    return await browser.send("POST", READ_ALL, headers=write_headers(browser), body=b"")


async def read_at(engine: AsyncEngine, notification_id: uuid.UUID) -> Any:
    return await value(
        engine, "SELECT read_at FROM notification WHERE id = :id", id=notification_id
    )


async def leave_platform(world: World, name: str) -> None:
    """The user leaves Platform, so the Research pipeline grant no longer applies to the user."""
    await run(
        world.engine,
        "DELETE FROM team_membership WHERE team_id = :t AND user_id = :u",
        t=PLATFORM,
        u=world.users[name],
    )
