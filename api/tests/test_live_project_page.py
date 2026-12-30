"""The live project page: subscribe, frames, viewer skip and closure -- packet 153 AC1-AC4.

Spec 147 section h. C (AC-27 rules 2-4): the `project:{project_id}` subscription has the check of
`GET /api/v1/projects/{project_id}`, and a denial has the answer of a missing record. C (AC-27
rule 3, AT-83 project page): a Portfolio viewer subscribes to a readable project. AT-62 (project
page): an edit reaches every open page. AT-85 (counts part): a task change on the project board
reaches the page as a counts frame with no task data. C (AC-27 rule 9, AC-25 rule 10): a viewer
skips a change of "Contributors only" fields alone, and no frame holds a field key. C (AC-27
rules 17 and 18, AT-88 project page): the page closes when its last route goes.
"""

from __future__ import annotations

import json
import uuid
from collections.abc import AsyncIterator
from typing import Any

import pytest
from fastapi import FastAPI
from websockets.asyncio.client import ClientConnection

from access_support import World, run
from admin_support import PLATFORM, send
from detail_support import new_task
from identity_support import Browser
from live_support import live_client
from pm.live.checks import Check, collapsed_check, permitted
from pm.live.enums import Change
from pm.live.outbox import OutboxEvents, project_changed, publish
from pm.live.topics import Topic, TopicKind
from pm.operator.access_fixture import project_id
from subscription_support import (
    INTRANET,
    PRIVATE,
    RESEARCH,
    clean,
    closed,
    denied,
    next_frame,
    running,
    subscribe,
    subscribed,
    token_of,
)
from task_support import create_task, move, reorder, write_headers

FINANCE = project_id("Finance review")  # restricted, a user grant to the viewer
HIDDEN_KEY = "f_0c0001"  # a "Contributors only" field
OPEN_KEY = "f_0c0002"  # a field that every reader reads


@pytest.fixture
async def url(app: FastAPI) -> AsyncIterator[str]:
    async with running(app) as found:
        yield found


def page(project: uuid.UUID) -> str:
    return f"project:{project}"


def changed(sub: str, project: uuid.UUID, change: str) -> dict[str, Any]:
    return {"type": "project.changed", "sub": sub, "project_id": str(project), "change": change}


async def rename(browser: Browser, project: uuid.UUID, name: str) -> None:
    """PATCH the project name with the current revision."""
    found = await browser.send("GET", f"/api/v1/projects/{project}")
    headers = write_headers(browser)
    headers["if-match"] = f'"{found.json()["revision"]}"'
    body = json.dumps({"name": name}).encode()
    result = await browser.send("PATCH", f"/api/v1/projects/{project}", headers=headers, body=body)
    assert result.status == 200, result.body


async def add_fields(world: World) -> None:
    """Two organisation project fields: one "Contributors only", one for every reader."""
    await run(
        world.engine,
        "INSERT INTO field_definition (id, key, tier, record_type, label, type, display_order,"
        " contributors_only, created_by, updated_by) VALUES"
        " (gen_random_uuid(), :hidden, 'organisation', 'project', 'Hidden', 'text', 1, true,"
        " :u, :u),"
        " (gen_random_uuid(), :open, 'organisation', 'project', 'Open', 'text', 2, false, :u, :u)",
        hidden=HIDDEN_KEY,
        open=OPEN_KEY,
        u=world.users["admin"],
    )


async def changed_keys(world: World, project: uuid.UUID, keys: list[str]) -> None:
    """One committed `project.changed {change: detail}` row with these changed keys."""
    events = OutboxEvents()
    project_changed(events, project, Change.DETAIL, keys)
    async with world.engine.begin() as connection:
        await publish(connection, events)


async def frames_until(client: ClientConnection, last: dict[str, Any]) -> list[dict[str, Any]]:
    """The frames up to and with `last`, the marker of the end of the test steps."""
    received: list[dict[str, Any]] = []
    while not received or received[-1] != last:
        received.append(await next_frame(client))
    return received


# AC1 (AC-27 rules 2 and 3, AT-83 project page): the owner, a Contributor with an organisation
# route, a Portfolio viewer and a viewer with a user grant subscribe to a readable project page
@pytest.mark.parametrize(
    ("user", "project"),
    [("owner", PRIVATE), ("contributor", INTRANET), ("viewer", INTRANET), ("viewer", FINANCE)],
)
async def test_subscribe_readable_page(
    app: FastAPI, world: World, url: str, user: str, project: uuid.UUID
) -> None:
    async with live_client(url, await token_of(world, app, user)) as client:
        await subscribed(client, "p", page(project))


# AC1 (AC-27 rule 4, OPS-04): a hidden page, a page that the viewer cannot read and a missing
# project get the same `not_found` frame, and the connection stays open
@pytest.mark.parametrize(
    ("user", "topic"),
    [
        ("contributor", page(PRIVATE)),
        ("viewer", page(RESEARCH)),
        ("outsider", page(FINANCE)),
        ("contributor", page(uuid.uuid7())),
        ("contributor", page(INTRANET).upper().replace("PROJECT", "project")),
    ],
)
async def test_unreadable_page_denied(
    app: FastAPI, world: World, url: str, user: str, topic: str
) -> None:
    async with live_client(url, await token_of(world, app, user)) as client:
        assert await subscribe(client, "p", topic) == denied("p")
        assert client.close_code is None


# AC2 (AT-62 project page, AC-27 rules 6 and 14): an edit in one session reaches the open page of
# the owner, a Contributor and a Portfolio viewer as one `detail` frame with identifiers only
async def test_edit_reaches_every_page(app: FastAPI, world: World, url: str) -> None:
    owner = await world.browser(app, "owner")
    async with (
        live_client(url, await token_of(world, app, "contributor")) as contributor,
        live_client(url, await token_of(world, app, "viewer")) as viewer,
    ):
        await subscribed(contributor, "c", page(INTRANET))
        await subscribed(viewer, "v", page(INTRANET))
        await rename(owner, INTRANET, "Intranet live")
        seen = [await next_frame(contributor), await next_frame(viewer)]
    assert seen == [changed("c", INTRANET, "detail"), changed("v", INTRANET, "detail")]
    assert clean(seen)


# AC3 (AT-85 counts part, AT-62 project page): a create and a move reach a viewer's page as
# counts frames with no task data. A reorder maps to nothing: the next frame after it is the
# `detail` frame of a later edit
async def test_counts_reach_the_viewer(app: FastAPI, world: World, url: str) -> None:
    owner = await world.browser(app, "owner")
    async with live_client(url, await token_of(world, app, "viewer")) as viewer:
        await subscribed(viewer, "v", page(INTRANET))
        created = await new_task(owner, PLATFORM, INTRANET, title="Counted secret")
        assert await next_frame(viewer) == changed("v", INTRANET, "counts")
        assert (await move(owner, created, "blocked")).status == 200
        moved = await frames_until(viewer, changed("v", INTRANET, "counts"))
        other = await new_task(owner, PLATFORM, INTRANET, title="Second")
        await frames_until(viewer, changed("v", INTRANET, "counts"))
        assert (await reorder(owner, other["id"], to="top")).status == 200
        await rename(owner, INTRANET, "After reorder")
        assert await next_frame(viewer) == changed("v", INTRANET, "detail")
    assert all(created["id"] not in json.dumps(item) for item in moved)
    assert all("Counted secret" not in json.dumps(item) for item in moved)


# AC2 (AC-27 rule 9, ARCHITECTURE.md 6.3, AC-25 rule 10): a change of a "Contributors only" field
# alone skips the viewer but reaches a Contributor. A change that also names a readable key
# reaches both. No frame to any recipient holds a field key
async def test_viewer_skips_contributors_only(app: FastAPI, world: World, url: str) -> None:
    owner = await world.browser(app, "owner")
    await add_fields(world)
    async with (
        live_client(url, await token_of(world, app, "contributor")) as contributor,
        live_client(url, await token_of(world, app, "viewer")) as viewer,
    ):
        await subscribed(contributor, "c", page(INTRANET))
        await subscribed(viewer, "v", page(INTRANET))
        await changed_keys(world, INTRANET, [HIDDEN_KEY])
        await changed_keys(world, INTRANET, [HIDDEN_KEY, OPEN_KEY])
        await new_task(owner, PLATFORM, INTRANET)  # the marker: a counts frame
        to_viewer = await frames_until(viewer, changed("v", INTRANET, "counts"))
        to_contributor = await frames_until(contributor, changed("c", INTRANET, "counts"))
    assert to_viewer == [changed("v", INTRANET, "detail"), changed("v", INTRANET, "counts")]
    assert to_contributor == [
        changed("c", INTRANET, "detail"),
        changed("c", INTRANET, "detail"),
        changed("c", INTRANET, "counts"),
    ]
    text = json.dumps(to_viewer + to_contributor)
    assert HIDDEN_KEY not in text and OPEN_KEY not in text and "changed_keys" not in text


# AC2 adversarial: a viewer change of standard fields only still reaches the viewer. A key that
# names no field definition is never "Contributors only"
async def test_viewer_gets_standard_fields(app: FastAPI, world: World, url: str) -> None:
    await add_fields(world)
    async with live_client(url, await token_of(world, app, "viewer")) as viewer:
        await subscribed(viewer, "v", page(INTRANET))
        await changed_keys(world, INTRANET, ["f_0c0009"])
        assert await next_frame(viewer) == changed("v", INTRANET, "detail")


# AC4 (AC-27 rules 17 and 18, AT-88 project page): the contributor leaves Platform, the last
# route to the restricted project. Its page closes for access, and the page of an organisation
# project stays open. No later change of the restricted project reaches the connection
async def test_access_loss_closes_the_page(app: FastAPI, world: World, url: str) -> None:
    owner = await world.browser(app, "owner")
    admin = await world.browser(app, "admin")
    async with live_client(url, await token_of(world, app, "contributor")) as client:
        await subscribed(client, "r", page(RESEARCH))
        await subscribed(client, "i", page(INTRANET))
        path = f"/api/v1/teams/{PLATFORM}/memberships/{world.users['contributor']}"
        assert (await send(admin, "DELETE", path)).status == 204
        assert await next_frame(client) == closed("r")
        await rename(owner, RESEARCH, "Research hidden")
        assert (await create_task(owner, PLATFORM, RESEARCH, "Hidden")).status == 201
        await rename(owner, INTRANET, "Intranet shown")
        assert await next_frame(client) == changed("i", INTRANET, "detail")
        # The same `sub` subscribes again only to the answer of a missing record
        assert await subscribe(client, "r", page(RESEARCH)) == denied("r")


# AC4 adversarial (AC-27 rules 3 and 20): a role downgrade to Portfolio viewer keeps both pages
# open, because the project read stays through the organisation route and the team grant. The
# pages still get the next edits, and no `subscription.closed` comes before them
async def test_downgrade_keeps_readable_pages(app: FastAPI, world: World, url: str) -> None:
    owner = await world.browser(app, "owner")
    admin = await world.browser(app, "admin")
    async with live_client(url, await token_of(world, app, "contributor")) as client:
        await subscribed(client, "i", page(INTRANET))
        await subscribed(client, "r", page(RESEARCH))
        path = f"/api/v1/users/{world.users['contributor']}"
        assert (await send(admin, "PATCH", path, {"role": "portfolio_viewer"})).status == 200
        await rename(owner, RESEARCH, "Still open")
        await rename(owner, INTRANET, "Still open too")
        seen = [await next_frame(client), await next_frame(client)]
    assert seen == [changed("r", RESEARCH, "detail"), changed("i", INTRANET, "detail")]


# Round 2 (AC-25 rule 10, AC-27 rule 9): the check that replaces 65 checks of hidden keys past the
# queue bound still fails for a viewer at hand-off, and still passes for a Contributor
async def test_collapsed_check_still_skips_the_viewer(world: World) -> None:
    await add_fields(world)
    checks = [Check(project=INTRANET, keys=(HIDDEN_KEY,)) for _ in range(65)]
    collapsed = collapsed_check(Topic(TopicKind.PROJECT, INTRANET), checks)
    widened = collapsed_check(
        Topic(TopicKind.PROJECT, INTRANET), [collapsed, Check(project=INTRANET, keys=(OPEN_KEY,))]
    )
    async with world.engine.connect() as connection:
        viewer, contributor = await world.actor("viewer"), await world.actor("contributor")
        assert await permitted(connection, viewer, [collapsed, widened]) == [False, True]
        assert await permitted(connection, contributor, [collapsed]) == [True]
