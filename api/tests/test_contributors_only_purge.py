"""The "Contributors only" purge of project and risk/issue fields -- packet 170 AC1-AC5.

Spec 147 section f (I4-16a). C (AC-25 rule 20, AC-29 rule 2, AT-107 viewer project page repeat):
a mark change of a project or risk/issue field increments the disclosure revision, and a
Portfolio viewer with an open project page that showed the field gets `view.refetch`. A
Contributor or an administrator reads the field with or without the mark, so the page is not
affected and gets nothing (AC-29 rule 2: "Connections without an affected view receive
nothing"). C (AC-25 rule 8): a task field mark names no field and affects no view. A project or
risk/issue field never shows on a task page or a board.

Fixture: the viewer reads Intranet (organisation-visible) and Finance review (a user grant). The
contributor is a member of Platform, which has a team grant to Research pipeline.
"""

from __future__ import annotations

import uuid
from collections.abc import AsyncIterator
from typing import Any

import pytest
from fastapi import FastAPI

from access_support import World, value
from admin_support import PLATFORM
from detail_support import new_task
from field_support import act, edit_field, new_field, read_field
from identity_support import Browser
from live_support import live_client, registry_of, until
from outbox_support import highest_pos
from pm.live.connection import LiveConnection
from pm.live.enums import EventType
from pm.live.field_affected import FIELD_KINDS
from pm.live.outbox import PAYLOAD_KEYS
from pm.live.topics import Subscription
from pm.operator.access_fixture import project_id
from rag_support import read_project
from subscription_support import (
    INTRANET,
    RESEARCH,
    board,
    denied,
    frames_for,
    next_frame,
    running,
    subscribe,
    subscribed,
    task_topic,
    token_of,
)
from test_project_edit_api import patch_project

FINANCE = project_id("Finance review")  # restricted, a user grant to the viewer
EXAMINATION_SECONDS = 2.5  # the examination runs within the 5-second bound (AC-27 rule 18)
REVISION = "SELECT value FROM disclosure_revision"
LAST_CHANGE = (
    "SELECT payload FROM outbox WHERE event_type = 'access.changed' ORDER BY pos DESC LIMIT 1"
)


@pytest.fixture
async def url(app: FastAPI) -> AsyncIterator[str]:
    async with running(app) as found:
        yield found


def page(project: uuid.UUID) -> str:
    return f"project:{project}"


def refetch(sub: str) -> dict[str, Any]:
    return {"type": "view.refetch", "sub": sub}


def refetched(frames: list[dict[str, Any]]) -> set[str]:
    """The subscriptions that got `view.refetch`. Every frame must be one, once for each view."""
    assert all(
        frame["type"] == "view.refetch" and set(frame) == {"type", "sub"} for frame in frames
    )
    subs = [frame["sub"] for frame in frames]
    assert len(subs) == len(set(subs)), frames
    return set(subs)


@pytest.fixture
def asked(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """Round 4: the `sub` of each `LiveConnection.refetch()` call, the refetch requests of the
    access examination."""
    calls: list[str] = []
    real = LiveConnection.refetch

    def counted(connection: LiveConnection, subscription: Subscription) -> None:
        calls.append(subscription.sub)
        real(connection, subscription)

    monkeypatch.setattr(LiveConnection, "refetch", counted)
    return calls


async def _decided(app: FastAPI, world: World, user: str, sub: str) -> None:
    """Round 4 positive control: wait until the watcher examined the fields of the page `sub` of
    `user` up to the last outbox row. A refetch of that examination is then already requested."""
    (connection,) = [c for c in registry_of(app).connections() if c.user_id == world.users[user]]
    subscription = connection.subscriptions[sub]
    position = await highest_pos(world.engine)

    def done() -> bool:
        seen = subscription.fields_seen
        return seen is not None and seen >= position

    await until(done, 10.0)


async def _trigger(admin: Browser) -> None:
    """An access change that affects no project page: a task field mark (AC-25 rule 8). It makes
    the watcher examine every open page."""
    await _mark(admin, await _field(admin, "task", None, "Trigger"), True)


async def _field(
    admin: Browser, record_type: str, project: uuid.UUID | None = None, label: str = "Budget"
) -> dict[str, Any]:
    definition: dict[str, Any] = await new_field(
        admin, label, "text", project, record_type=record_type
    )
    return definition


async def _mark(admin: Browser, definition: dict[str, Any], on: bool) -> dict[str, Any]:
    """Set or clear "Contributors only" with the current revision. Return the new definition."""
    result = await edit_field(
        admin, definition["id"], {"contributors_only": on}, definition["revision"]
    )
    assert result.status == 200, result.body
    edited: dict[str, Any] = result.json()
    return edited


# AC1, AC3 (AT-107 viewer project page repeat, AC-25 rule 20, AC-29 rule 2): an organisation
# project field becomes "Contributors only". The viewer's open project page gets `view.refetch`.
# The Contributor's page gets nothing. The mark cleared again refetches the viewer page too
# (spec 147 edge case: the viewer gets the field after the refetch, not through the event).
async def test_at107_project_field_mark_refetches_viewer_page(
    app: FastAPI, world: World, url: str
) -> None:
    admin = await world.browser(app, "admin")
    budget = await _field(admin, "project")
    before = int(await value(world.engine, REVISION))
    async with (
        live_client(url, await token_of(world, app, "viewer")) as viewer,
        live_client(url, await token_of(world, app, "contributor")) as contributor,
    ):
        await subscribed(viewer, "v", page(INTRANET))
        await subscribed(contributor, "c", page(INTRANET))
        budget = await _mark(admin, budget, True)
        assert await next_frame(viewer) == refetch("v")
        marked = int(await value(world.engine, REVISION))
        payload = await value(world.engine, LAST_CHANGE)
        assert await frames_for(contributor, EXAMINATION_SECONDS) == []
        await _mark(admin, budget, False)
        assert await next_frame(viewer) == refetch("v")
        assert await frames_for(contributor, EXAMINATION_SECONDS) == []
    assert marked == before + 1
    assert int(await value(world.engine, REVISION)) == before + 2
    assert payload == {
        "kind": "field.contributors_only_changed",
        "field_id": budget["id"],
        "show_on_cards": False,
    }


# AC1, AC3 (AT-107 viewer project page repeat, risk/issue view): a project custom field on the
# risks/issues of Intranet becomes "Contributors only". Only the viewer's Intranet page, which
# holds the Intranet register, gets `view.refetch`. The Finance review page never showed it.
async def test_at107_project_risk_field_mark_refetches_its_project_page(
    app: FastAPI, world: World, url: str
) -> None:
    admin = await world.browser(app, "admin")
    impact = await _field(admin, "risk_issue", INTRANET, "Impact")
    async with live_client(url, await token_of(world, app, "viewer")) as viewer:
        await subscribed(viewer, "i", page(INTRANET))
        await subscribed(viewer, "f", page(FINANCE))
        await _mark(admin, impact, True)
        frames = await frames_for(viewer, EXAMINATION_SECONDS)
    assert refetched(frames) == {"i"}


# AC1, AC3 (AT-107 viewer project page repeat, risk/issue view): an organisation risk/issue field
# shows on the register of every project page, so both open pages of the viewer get the frame.
async def test_at107_organisation_risk_field_mark_refetches_every_page(
    app: FastAPI, world: World, url: str
) -> None:
    admin = await world.browser(app, "admin")
    likelihood = await _field(admin, "risk_issue", None, "Likelihood")
    async with live_client(url, await token_of(world, app, "viewer")) as viewer:
        await subscribed(viewer, "i", page(INTRANET))
        await subscribed(viewer, "f", page(FINANCE))
        await _mark(admin, likelihood, True)
        frames = await frames_for(viewer, EXAMINATION_SECONDS)
    assert refetched(frames) == {"i", "f"}


# AC2 (AC-25 rules 8 and 20): a task field mark still names no field, still increments the
# revision, and sends nothing to a viewer's project page or a Contributor's task page or board.
async def test_task_field_mark_names_no_field_and_sends_nothing(
    app: FastAPI, world: World, url: str
) -> None:
    admin = await world.browser(app, "admin")
    owner = await world.browser(app, "owner")
    shown = await _field(admin, "task", None, "Shown")
    created = await new_task(owner, title="Intranet task")
    before = int(await value(world.engine, REVISION))
    async with (
        live_client(url, await token_of(world, app, "viewer")) as viewer,
        live_client(url, await token_of(world, app, "contributor")) as contributor,
    ):
        await subscribed(viewer, "v", page(INTRANET))
        await subscribed(contributor, "p", task_topic(created["id"]))
        await subscribed(contributor, "b", board(INTRANET))
        await _mark(admin, shown, True)
        assert await frames_for(viewer, EXAMINATION_SECONDS) == []
        assert await frames_for(contributor, 0.5) == []
    assert int(await value(world.engine, REVISION)) == before + 1
    assert await value(world.engine, LAST_CHANGE) == {"kind": "field.contributors_only_changed"}


# AC4 (spec 147 section f, AT-107): a retired organisation project field and a retired
# organisation risk/issue field leave the open project page of every reader, the Contributor's
# here. Neither shows on a task page, a project board or a team board, so those get nothing.
@pytest.mark.parametrize("record_type", ["project", "risk_issue"])
async def test_record_field_never_on_task_pages_or_boards(
    app: FastAPI, world: World, url: str, record_type: str
) -> None:
    admin = await world.browser(app, "admin")
    owner = await world.browser(app, "owner")
    record_field = await _field(admin, record_type)
    created = await new_task(owner, title="Intranet task")
    async with live_client(url, await token_of(world, app, "contributor")) as client:
        await subscribed(client, "pp", page(INTRANET))
        await subscribed(client, "p", task_topic(created["id"]))
        await subscribed(client, "b", board(INTRANET))
        await subscribed(client, "t", f"team-board:{PLATFORM}")
        assert (await act(admin, record_field["id"], "retire")).status == 200
        frames = await frames_for(client, EXAMINATION_SECONDS)
    assert refetched(frames) == {"pp"}


# AC3 adversarial (AC-29 rule 2): an administrator's open project page is not affected by a mark
# change. An administrator reads "Contributors only" fields.
async def test_administrator_page_gets_no_mark_control(
    app: FastAPI, world: World, url: str
) -> None:
    admin = await world.browser(app, "admin")
    budget = await _field(admin, "project")
    async with live_client(url, await token_of(world, app, "admin")) as client:
        await subscribed(client, "a", page(INTRANET))
        await _mark(admin, budget, True)
        assert await frames_for(client, EXAMINATION_SECONDS) == []


# AC1 adversarial: a mark change before the subscribe was already decided. A viewer page that
# opens after it gets no control frame for it.
# Round 4: a task field mark after the subscribe makes the watcher examine the page. The test
# waits for that examination, then reads the refetch requests.
async def test_mark_before_subscribe_sends_nothing(
    app: FastAPI, world: World, url: str, asked: list[str]
) -> None:
    admin = await world.browser(app, "admin")
    await _mark(admin, await _field(admin, "project"), True)
    async with live_client(url, await token_of(world, app, "viewer")) as viewer:
        await subscribed(viewer, "v", page(INTRANET))
        await _trigger(admin)
        await _decided(app, world, "viewer", "v")
        assert asked == []
        assert await frames_for(viewer, 0.5) == []


# AC1 adversarial (AC-25 rule 20): an edit that names the mark with its current value changes
# nothing. It writes no `access.changed` and sends no frame to the viewer page.
# Round 4: the unchanged edit writes nothing, so a task field mark makes the watcher examine.
async def test_unchanged_mark_sends_nothing(
    app: FastAPI, world: World, url: str, asked: list[str]
) -> None:
    admin = await world.browser(app, "admin")
    budget = await _field(admin, "project")
    before = int(await value(world.engine, REVISION))
    async with live_client(url, await token_of(world, app, "viewer")) as viewer:
        await subscribed(viewer, "v", page(INTRANET))
        await _mark(admin, budget, False)
        assert int(await value(world.engine, REVISION)) == before
        await _trigger(admin)
        await _decided(app, world, "viewer", "v")
        assert asked == []
        assert await frames_for(viewer, 0.5) == []


# AC1 adversarial: a Research project custom risk/issue field becomes "Contributors only". The
# viewer cannot read Research, and the viewer's Intranet page never showed the field.
async def test_other_project_risk_field_spares_the_page(
    app: FastAPI, world: World, url: str, asked: list[str]
) -> None:
    admin = await world.browser(app, "admin")
    research = await _field(admin, "risk_issue", RESEARCH, "Research impact")
    async with live_client(url, await token_of(world, app, "viewer")) as viewer:
        await subscribed(viewer, "v", page(INTRANET))
        await _mark(admin, research, True)
        await _decided(app, world, "viewer", "v")  # round 4: the mark change was examined
        assert asked == []
        assert await frames_for(viewer, 0.5) == []


async def _keys(browser: Browser, project: uuid.UUID) -> set[str]:
    """The keys of the custom values of the project read."""
    result = await read_project(browser, project)
    assert result.status == 200, result.body
    return {item["key"] for item in result.json()["custom_values"]}


# AT-107.32 (API part, AC-25 rule 10): the refetch after the mark change returns no value of the
# field to the viewer. The client purge in every tab is I4-16b (AT-107.33).
async def test_at107_32_refetch_holds_no_marked_value(app: FastAPI, world: World, url: str) -> None:
    admin = await world.browser(app, "admin")
    viewer = await world.browser(app, "viewer")
    budget = await _field(admin, "project")
    revision = int((await read_project(admin, INTRANET)).json()["revision"])
    values = {"custom_values": {budget["key"]: "B-17"}}
    assert (await patch_project(admin, INTRANET, values, revision)).status == 200
    assert budget["key"] in await _keys(viewer, INTRANET)
    async with live_client(url, await token_of(world, app, "viewer")) as client:
        await subscribed(client, "v", page(INTRANET))
        await _mark(admin, budget, True)
        assert await next_frame(client) == refetch("v")
    assert budget["key"] not in await _keys(viewer, INTRANET)
    assert budget["key"] in await _keys(admin, INTRANET)


# AT-107.34 (AC-29 rule 2): a connection of the viewer with no project page open gets no purge
# control for the mark change. A Portfolio viewer cannot hold a task page or a board (AC-02), so
# those subscribes are denied. A Contributor connection with a task page and a board, which never
# show a project field, gets nothing either. A viewer connection with the page open gets the
# control, so the examination ran.
async def test_at107_34_viewer_without_page_gets_nothing(
    app: FastAPI, world: World, url: str
) -> None:
    admin = await world.browser(app, "admin")
    owner = await world.browser(app, "owner")
    budget = await _field(admin, "project")
    created = await new_task(owner, title="Intranet task")
    token = await token_of(world, app, "viewer")
    async with (
        live_client(url, token) as bare,
        live_client(url, token) as tried,
        live_client(url, await token_of(world, app, "contributor")) as tasks,
        live_client(url, token) as open_page,
    ):
        assert await subscribe(tried, "p", task_topic(created["id"])) == denied("p")
        assert await subscribe(tried, "b", board(INTRANET)) == denied("b")
        await subscribed(tasks, "p", task_topic(created["id"]))
        await subscribed(tasks, "b", board(INTRANET))
        await subscribed(open_page, "v", page(INTRANET))
        await _mark(admin, budget, True)
        assert await next_frame(open_page) == refetch("v")
        assert await frames_for(bare, EXAMINATION_SECONDS) == []
        assert await frames_for(tried, 0.5) == []
        assert await frames_for(tasks, 0.5) == []


async def _marked(admin: Browser, record_type: str) -> dict[str, Any]:
    """A new "Contributors only" field: an organisation project field, or an Intranet project
    custom field on risks/issues."""
    project = INTRANET if record_type == "risk_issue" else None
    label = f"Marked {record_type}"
    created: dict[str, Any] = await new_field(
        admin, label, "text", project, record_type=record_type, contributors_only=True
    )
    return created


# Round 2 (AC-25 rule 6, AC-27 rule 9, AC-29 rule 2): a retirement and a restore of a field that is
# already "Contributors only" send nothing to the viewer's project page. The viewer never read
# the field. The Contributor's page showed it and gets `view.refetch` each time.
@pytest.mark.parametrize("record_type", ["project", "risk_issue"])
async def test_marked_field_retire_restore_spares_viewer(
    app: FastAPI, world: World, url: str, record_type: str
) -> None:
    admin = await world.browser(app, "admin")
    marked = await _marked(admin, record_type)
    async with (
        live_client(url, await token_of(world, app, "viewer")) as viewer,
        live_client(url, await token_of(world, app, "contributor")) as contributor,
    ):
        await subscribed(viewer, "v", page(INTRANET))
        await subscribed(contributor, "c", page(INTRANET))
        for verb in ("retire", "restore"):
            assert (await act(admin, marked["id"], verb)).status == 200
            assert await next_frame(contributor) == refetch("c")
            assert await frames_for(viewer, 0.5) == []


async def _unreadable_change(admin: Browser, kind: str) -> None:
    """One change of `kind` on a field that the viewer cannot read: a marked field for a
    retirement or a restore, a retired field for a mark change."""
    marked = await _marked(admin, "project")
    if kind == "field.retired":
        assert (await act(admin, marked["id"], "retire")).status == 200
        return
    assert (await act(admin, marked["id"], "retire")).status == 200
    if kind == "field.restored":
        assert (await act(admin, marked["id"], "restore")).status == 200
        return
    await _mark(admin, (await read_field(admin, marked["id"])).json(), False)


KINDS = ["field.retired", "field.restored", "field.contributors_only_changed"]


# Round 2 (AC-25 rule 6): for every kind of `FIELD_KINDS`, a change of a field that the viewer
# cannot read sends no frame to the viewer's project page. The mark change of a retired field
# names no field (`_bump()`), so it affects no view.
@pytest.mark.parametrize("kind", KINDS)
async def test_every_kind_spares_unreadable_field(
    app: FastAPI, world: World, url: str, kind: str, asked: list[str]
) -> None:
    assert set(KINDS) == FIELD_KINDS
    admin = await world.browser(app, "admin")
    async with live_client(url, await token_of(world, app, "viewer")) as viewer:
        await subscribed(viewer, "v", page(INTRANET))
        await _unreadable_change(admin, kind)
        await _decided(app, world, "viewer", "v")  # round 4: every change was examined
        assert asked == []
        assert await frames_for(viewer, 0.5) == []
    if kind == "field.contributors_only_changed":
        assert await value(world.engine, LAST_CHANGE) == {"kind": kind}


# Round 3 (AC-29 rule 2): a retirement and a restore of an unmarked field refetch the viewer's
# project page each time. This catches a skip that is widened to every field.
@pytest.mark.parametrize("record_type", ["project", "risk_issue"])
async def test_unmarked_field_retire_restore_refetches_viewer(
    app: FastAPI, world: World, url: str, record_type: str
) -> None:
    admin = await world.browser(app, "admin")
    project = INTRANET if record_type == "risk_issue" else None
    shown = await _field(admin, record_type, project, f"Shown {record_type}")
    async with live_client(url, await token_of(world, app, "viewer")) as viewer:
        await subscribed(viewer, "v", page(INTRANET))
        for verb in ("retire", "restore"):
            assert (await act(admin, shown["id"], verb)).status == 200
            assert await next_frame(viewer) == refetch("v")


ACCESS_KEYS = {
    "kind",
    "user_id",
    "from_role",
    "to_role",
    "team_id",
    "task_id",
    "project_id",
    "from_project_id",
    "from_team_id",
    "to_team_id",
    "tasks",
    "field_id",
    "show_on_cards",
    "contributors_only",
    "from_user_id",
    "to_user_id",
}


# Round 4 (outbox payload contract): the allowed keys of `access.changed`, exactly. Packet 170
# adds `contributors_only`.
def test_access_changed_payload_keys_pinned() -> None:
    assert PAYLOAD_KEYS[EventType.ACCESS_CHANGED] == ACCESS_KEYS


# Round 4 (outbox payload contract, rounds 2 and 3): a retirement and a restore write the field,
# its "show on cards" flag and the mark at the change, for a marked and an unmarked field.
@pytest.mark.parametrize("marked", [True, False], ids=["marked", "unmarked"])
async def test_retire_restore_payload_holds_mark(app: FastAPI, world: World, marked: bool) -> None:
    admin = await world.browser(app, "admin")
    item: dict[str, Any] = await new_field(
        admin, "Payload", "text", record_type="project", contributors_only=marked
    )
    found: dict[str, Any] = {}
    for verb, kind in (("retire", "field.retired"), ("restore", "field.restored")):
        assert (await act(admin, item["id"], verb)).status == 200
        found[kind] = await value(world.engine, LAST_CHANGE)
    for kind in ("field.retired", "field.restored"):
        assert found[kind] == {
            "kind": kind,
            "field_id": item["id"],
            "show_on_cards": False,
            "contributors_only": marked,
        }
