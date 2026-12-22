"""Status and comment notifications -- packet 088 (I3-08, spec 065 section c).

C (NT-01, DEC-42.3): a workflow-state change and another person's new comment notify the current
eligible assignees, minus the actor. A comment edit notifies nobody. C (NT-02): the rows commit
with the event, the (recipient, event) pair is unique, no comment text is copied, and the inbox
rechecks access. C (RT-04): each new row writes `notifications.changed` on the recipient's topic.
AT-64 (comment part). Spec 065 section f, round 7: the inbox that loses the task of a status, a
comment and an assignment notification through a project move gets `view.refetch`.

Fixture: the owner and the contributor are members of Platform. Platform has a team grant to
Research pipeline. Private budget is restricted to the owner. The admin is a member of no team.
"""

from __future__ import annotations

import json
import uuid
from collections.abc import AsyncIterator
from typing import Any

import pytest
from fastapi import FastAPI

from access_support import World, run, value
from asgi_client import Result
from comment_support import add_comment, edit_comment, enable_comments, moderate, new_comment
from detail_support import (
    INTRANET,
    PRIVATE,
    RESEARCH,
    assign,
    new_task,
    notifications,
)
from identity_support import Browser
from inbox_support import ITEM_KEYS, inbox, leave_platform, unread_value
from link_support import options
from live_support import live_client
from outbox_support import highest_pos, outbox_after
from pm.modules.notifications.service import record_task_notifications
from subscription_support import frames_for, next_frame, running, subscribed, user_topic
from task_support import move, write_headers

SECRET = "Comment text that no notification holds"
REFETCH = {"type": "view.refetch", "sub": "u"}
CHANGED = {"type": "notifications.changed", "sub": "u"}


@pytest.fixture(autouse=True)
def _comments_on(app: FastAPI) -> None:
    """Deploy step 2 of packet 077: the comment routes are on."""
    enable_comments(app)


@pytest.fixture
async def url(app: FastAPI) -> AsyncIterator[str]:
    async with running(app) as found:
        yield found


async def _assigned(
    world: World,
    owner: Browser,
    people: list[str],
    project: uuid.UUID | None = INTRANET,
    title: str = "Notified",
) -> dict[str, Any]:
    """A new task of the owner with `people` as its assignees. The assignment rows are cleared, so
    each test counts only its own status and comment rows."""
    card = await new_task(owner, project=project, title=title)
    for name in people:
        assert (await assign(owner, card["id"], world.users[name])).status == 201
    await run(world.engine, "DELETE FROM notification WHERE task_id = :t", t=uuid.UUID(card["id"]))
    return card


async def _rows(world: World, task_id: str) -> list[tuple[str, str]]:
    """(recipient name, activity action) of every notification of the task, sorted."""
    names = {str(user_id): name for name, user_id in world.users.items()}
    found = []
    for row in await notifications(world.engine, task_id):
        sql = "SELECT action FROM activity WHERE id = :i"
        action = await value(world.engine, sql, i=uuid.UUID(row["activity_id"]))
        found.append((names[row["recipient_id"]], str(action)))
    return sorted(found)


async def _link(owner: Browser, task_id: str, project: uuid.UUID) -> Result:
    """The project-link save of deploy step 2, with the preview token of the destination."""
    preview = (await options(owner, task_id)).json()
    (found,) = [d for d in preview["destinations"] if d["project"]["id"] == str(project)]
    headers = {**write_headers(owner), "if-match": '"1"'}
    body = json.dumps({"project_id": str(project), "preview_token": found["preview_token"]})
    path = f"/api/v1/tasks/{task_id}/project-link"
    return await owner.send("POST", path, headers=headers, body=body.encode())


# NT-01 (status part, DEC-42.3): a move notifies every current eligible assignee except the actor.
# The item names the destination state, the actor and the current task label
async def test_nt01_status_notifies_assignees_not_actor(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    card = await _assigned(world, owner, ["owner", "contributor", "admin"])
    moved = await move(owner, card, "blocked")
    assert moved.status == 200, moved.body
    assert await _rows(world, card["id"]) == [
        ("admin", "task.workflow_changed"),
        ("contributor", "task.workflow_changed"),
    ]
    contributor = await world.browser(app, "contributor")
    (item,) = (await inbox(contributor)).json()["items"]
    assert set(item) == ITEM_KEYS
    assert (item["kind"], item["to_state"], item["read"]) == ("status", "blocked", False)
    assert item["actor"] == {"id": str(world.users["owner"]), "name": "Owner"}
    assert item["task"]["id"] == card["id"]
    assert await unread_value(owner) == 0


# NT-01 (comment part), AT-64 (comment part): another person's comment notifies the assignees.
# The author is omitted. The item holds no comment text (NT-02)
async def test_nt01_at64_comment_notifies_assignees_not_author(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    card = await _assigned(world, owner, ["owner", "contributor"])
    contributor = await world.browser(app, "contributor")
    await new_comment(contributor, card["id"], SECRET)
    assert await _rows(world, card["id"]) == [("owner", "task.comment_added")]
    listed = await inbox(owner)
    (item,) = listed.json()["items"]
    assert set(item) == ITEM_KEYS
    assert (item["kind"], item["to_state"]) == ("comment", None)
    assert item["actor"]["id"] == str(world.users["contributor"])
    assert SECRET not in listed.body.decode()
    assert await unread_value(contributor) == 0


# NT-01: a comment edit creates no notification. A hide and an unhide create none either
async def test_nt01_edit_hide_unhide_notify_nobody(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    card = await _assigned(world, owner, ["owner", "contributor"])
    comment = await new_comment(owner, card["id"], "First")
    assert (await edit_comment(owner, comment["id"], "Second", 1)).status == 200
    admin = await world.browser(app, "admin")
    assert (await moderate(admin, comment["id"], "hide")).status == 200
    assert (await moderate(admin, comment["id"], "unhide")).status == 200
    assert await _rows(world, card["id"]) == [("contributor", "task.comment_added")]


# AC-09, AC-27 rule 10, NT-02: a hidden comment never reaches a reader through a notification. The
# row stays, as a pointer to the task, and the inbox shows no comment text before or after the hide
async def test_hidden_comment_text_never_in_inbox(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    card = await _assigned(world, owner, ["contributor"])
    comment = await new_comment(owner, card["id"], SECRET)
    contributor = await world.browser(app, "contributor")
    before = await inbox(contributor)
    admin = await world.browser(app, "admin")
    assert (await moderate(admin, comment["id"], "hide")).status == 200
    after = await inbox(contributor)
    for listed in (before, after):
        assert SECRET not in listed.body.decode()
        assert [item["kind"] for item in listed.json()["items"]] == ["comment"]
    stored = await notifications(world.engine, card["id"])
    assert SECRET not in str(stored)


# NT-01, AC-18 (adversarial): an assignee who cannot read the task now gets no row. The contributor
# reads Research pipeline through Platform only, then leaves Platform
async def test_assignee_without_access_not_notified(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    card = await _assigned(world, owner, ["contributor"], project=RESEARCH)
    await leave_platform(world, "contributor")
    assert (await move(owner, card, "done")).status == 200
    await new_comment(owner, card["id"], "After the departure")
    assert await _rows(world, card["id"]) == []


# Spec 065 edge case (AC-17, P packet 019): an assignee who leaves the team of an operational task
# gets no status notification. The stored assignment stays
async def test_operational_member_left_not_notified(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    card = await _assigned(world, owner, ["contributor"], project=None)
    await leave_platform(world, "contributor")
    assert (await move(owner, card, "in_progress")).status == 200
    assert await _rows(world, card["id"]) == []
    sql = "SELECT count(*) FROM task_assignment WHERE task_id = :t"
    assert await value(world.engine, sql, t=uuid.UUID(card["id"])) == 1


# TK-03.P, AC-01, AC-02 (adversarial): a suspended assignee and an assignee downgraded to Portfolio
# viewer are not eligible now, so they get no row
@pytest.mark.parametrize(
    "change",
    [
        'UPDATE "user" SET suspended = true WHERE id = :u',
        "UPDATE \"user\" SET role = 'portfolio_viewer' WHERE id = :u",
    ],
)
async def test_ineligible_assignee_not_notified(app: FastAPI, world: World, change: str) -> None:
    owner = await world.browser(app, "owner")
    card = await _assigned(world, owner, ["contributor", "admin"])
    await run(world.engine, change, u=world.users["contributor"])
    assert (await move(owner, card, "blocked")).status == 200
    assert await _rows(world, card["id"]) == [("admin", "task.workflow_changed")]


# NT-02 (adversarial): a refused move and a refused comment write no row. A stale revision gives
# 409, and a Portfolio viewer gets the missing-task answer
async def test_refused_writes_notify_nobody(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    card = await _assigned(world, owner, ["contributor"])
    stale = await move(owner, {**card, "workflow_revision": 99}, "done")
    assert stale.status == 409
    viewer = await world.browser(app, "viewer")
    assert (await add_comment(viewer, card["id"], "No")).status == 404
    assert await _rows(world, card["id"]) == []


# Spec 065 section c: the destination state comes from the event, not from the current task. Two
# moves give two rows, newest first, each with its own state
async def test_status_label_uses_event_state(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    card = await _assigned(world, owner, ["contributor"])
    first = await move(owner, card, "blocked")
    assert first.status == 200
    assert (await move(owner, first.json(), "done")).status == 200
    contributor = await world.browser(app, "contributor")
    items = (await inbox(contributor)).json()["items"]
    assert [(item["kind"], item["to_state"]) for item in items] == [
        ("status", "done"),
        ("status", "blocked"),
    ]


# NT-02: the (recipient, event) pair is unique. A second write of the same event adds no row and
# reports no new recipient
async def test_nt02_one_row_for_each_recipient_and_event(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    card = await _assigned(world, owner, ["contributor"])
    await new_comment(owner, card["id"])
    (row,) = await notifications(world.engine, card["id"])
    people = [world.users["contributor"], world.users["contributor"]]
    async with world.engine.begin() as connection:
        added = await record_task_notifications(
            connection,
            recipients=people,
            task_id=uuid.UUID(card["id"]),
            activity_id=uuid.UUID(row["activity_id"]),
        )
    assert added == []
    assert len(await notifications(world.engine, card["id"])) == 1


# RT-04, AC-27 rule 13: one `notifications.changed` for each new row, with the recipient and the
# task IDs only. The author and the actor get none
async def test_rt04_one_event_for_each_recipient(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    card = await _assigned(world, owner, ["owner", "contributor", "admin"])
    start = await highest_pos(world.engine)
    await new_comment(owner, card["id"], SECRET)
    rows = await outbox_after(world.engine, start)
    changed = [row["payload"] for row in rows if row["event_type"] == "notifications.changed"]
    expected = sorted(str(world.users[name]) for name in ("contributor", "admin"))
    assert sorted(payload["user_id"] for payload in changed) == expected
    assert all(
        payload == {"user_id": payload["user_id"], "task_id": card["id"]} for payload in changed
    )
    assert SECRET not in str(rows)


# AT-64 (comment part), RT-04: B's open inbox gets `notifications.changed` live for an assignment,
# a comment and a move by A, and the list holds the three kinds without a manual refresh
async def test_at64_comment_reaches_open_inbox_live(app: FastAPI, world: World, url: str) -> None:
    owner = await world.browser(app, "owner")
    card = await new_task(owner, title="Live comment")
    contributor = await world.browser(app, "contributor")
    assert contributor.session_token is not None
    async with live_client(url, contributor.session_token) as client:
        await subscribed(client, "u", user_topic(world.users["contributor"]))
        assert (await assign(owner, card["id"], world.users["contributor"])).status == 201
        assert await next_frame(client) == CHANGED
        await new_comment(owner, card["id"], SECRET)
        assert await next_frame(client) == CHANGED
        assert (await move(owner, card, "in_progress")).status == 200
        assert await next_frame(client) == CHANGED
    items = (await inbox(contributor)).json()["items"]
    assert [item["kind"] for item in items] == ["status", "comment", "assignment"]
    assert await unread_value(contributor) == 3


# Spec 065 section f, round 7 (New test I3-08), AC-29 rule 2: an inbox with a status, a comment and
# an assignment notification of the task loses them after a move to an unreadable project. The
# inbox gets `view.refetch`, and the refetch shows no row and no count
async def test_inbox_loses_rows_after_move_to_unreadable_project(
    app: FastAPI, world: World, url: str
) -> None:
    owner = await world.browser(app, "owner")
    card = await new_task(owner, title="Moving away")
    assert (await assign(owner, card["id"], world.users["contributor"])).status == 201
    await new_comment(owner, card["id"])
    moved = await move(owner, card, "blocked")
    assert moved.status == 200
    contributor = await world.browser(app, "contributor")
    assert [item["kind"] for item in (await inbox(contributor)).json()["items"]] == [
        "status",
        "comment",
        "assignment",
    ]
    assert contributor.session_token is not None
    async with live_client(url, contributor.session_token) as client:
        await subscribed(client, "u", user_topic(world.users["contributor"]))
        assert (await _link(owner, card["id"], PRIVATE)).status == 200
        assert await next_frame(client) == REFETCH
        assert await frames_for(client, 1.0) == []
    assert (await inbox(contributor)).json()["items"] == []
    assert await unread_value(contributor) == 0


# Round 7 (adversarial): an operational task attached to a restricted project. The member loses
# the task, so the inbox gets `view.refetch`
async def test_inbox_loses_operational_task_attached_to_restricted(
    app: FastAPI, world: World, url: str
) -> None:
    owner = await world.browser(app, "owner")
    card = await new_task(owner, project=None, title="Attached")
    assert (await assign(owner, card["id"], world.users["contributor"])).status == 201
    contributor = await world.browser(app, "contributor")
    assert contributor.session_token is not None
    async with live_client(url, contributor.session_token) as client:
        await subscribed(client, "u", user_topic(world.users["contributor"]))
        assert (await _link(owner, card["id"], PRIVATE)).status == 200
        assert await next_frame(client) == REFETCH
    assert (await inbox(contributor)).json()["items"] == []


# Round 7 (adversarial), AC-29 rule 2: a move between two readable projects changes no
# readability, so the inbox gets no `view.refetch`
async def test_move_between_readable_projects_no_refetch(
    app: FastAPI, world: World, url: str
) -> None:
    owner = await world.browser(app, "owner")
    card = await new_task(owner, title="Still readable")
    assert (await assign(owner, card["id"], world.users["contributor"])).status == 201
    contributor = await world.browser(app, "contributor")
    assert contributor.session_token is not None
    async with live_client(url, contributor.session_token) as client:
        await subscribed(client, "u", user_topic(world.users["contributor"]))
        assert (await _link(owner, card["id"], RESEARCH)).status == 200
        assert REFETCH not in await frames_for(client, 1.5)
    assert len((await inbox(contributor)).json()["items"]) == 1
