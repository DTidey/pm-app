"""Grant and visibility changes as access changes, through the routes -- packet 158 AC7 to AC10.

AT-106 (C, AC-28, DEC-47.2, DEC-50.6): controlled pauses run the grant removal route against a
write that depends on the grant, a task edit by the grantee, in both orders. A RAG change of the
owner does not depend on the grant, so it commits in both orders and proves the order only.
AT-15 (P, new regression case of spec 147): the removal of one of two routes through the grant
route. AT-88, AT-102 and AT-107 (C, AC-27 rules 17 and 18, AC-29 rule 2): the watcher closes the
unreadable subscriptions, and a view that stays readable but loses part of its data gets
`view.refetch`. A view that keeps its data gets nothing. The `_Before.undo()` branches of
`pm.live.affected` give the state before the change (spec 147 section d).
"""

from __future__ import annotations

import time
import uuid
from collections.abc import AsyncIterator
from typing import Any

import pytest
from fastapi import FastAPI
from sqlalchemy import select

import pm.modules.projects.grants as grants_module
import pm.modules.projects.rag as rag_module
import pm.modules.tasks.edit as edit_module
from access_support import World
from admin_support import DATA, PLATFORM, send
from detail_support import INTRANET, PRIVATE, RESEARCH, events, new_task, patch_task, read_task
from grant_support import add_grant, grant_id, put_visibility, remove_grant
from inbox_support import add_notification
from link_support import is_not_found
from live_support import live_client
from pm.auth.models import Role
from pm.live.affected import _Before
from pm.modules.projects.enums import Visibility
from pm.modules.projects.models import project
from pm.policy.actor import Actor, ProjectGrant
from pm.policy.selectors import project_visible
from rag_support import disclosure, put_rag, rag_entries, rag_state, read_project
from subscription_support import (
    board,
    closed,
    frames_for,
    next_frame,
    running,
    subscribed,
    task_topic,
    token_of,
    user_topic,
)
from task_support import NOT_FOUND, task_row
from test_project_link_access import _revoke_first
from test_task_team_access import _hold_after, _ordered
from update_support import publish, published, update_rows, updates

CLOSURE_SECONDS = 5.0  # P (AC-27 rule 18)
REFETCH = "view.refetch"


async def _platform_grant(world: World) -> uuid.UUID:
    found = await grant_id(world, RESEARCH, team=PLATFORM)
    assert found is not None
    return uuid.UUID(str(found))


# ---- AT-106 through the grant route (DEC-50.6) ----


# AT-106.7, AT-106.12 (DEC-50.6) through the route: the removal of the Platform grant holds after
# its bump. The grantee's task edit waits, then gets the missing-task answer. Nothing of the edit
# commits: no field, no revision, no activity event and no extra bump
async def test_at106_route_removal_first_rejects_grantee_edit(
    app: FastAPI, world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    owner = await world.browser(app, "owner")
    admin = await world.browser(app, "admin")
    grantee = await world.browser(app, "contributor")
    created = await new_task(owner, project=RESEARCH, title="Granted")
    assert (
        await patch_task(grantee, created["id"], {"title": "By grant"}, if_match=1)
    ).status == 200
    before = await task_row(world.engine, created["id"])
    before_events = await events(world.engine, created["id"])
    start = await disclosure(world)
    hold = _hold_after(monkeypatch, grants_module, "bump_disclosure_revision")
    removal = remove_grant(admin, RESEARCH, await _platform_grant(world))
    edit = patch_task(grantee, created["id"], {"title": "After removal"}, if_match=2)
    result = await _revoke_first(world, hold, removal, edit)
    assert is_not_found(result), result.body
    assert await task_row(world.engine, created["id"]) == before
    assert await events(world.engine, created["id"]) == before_events
    assert await disclosure(world) == start + 1
    assert await grant_id(world, RESEARCH, team=PLATFORM) is None


# AT-106 (DEC-50.6, the other order) through the route: the grantee's edit holds its task lock.
# The removal waits, then commits. The edit stays, and the next edit of the grantee is denied
async def test_at106_route_edit_first_stays(
    app: FastAPI, world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    owner = await world.browser(app, "owner")
    admin = await world.browser(app, "admin")
    grantee = await world.browser(app, "contributor")
    created = await new_task(owner, project=RESEARCH, title="Granted")
    grant = await _platform_grant(world)
    hold = _hold_after(monkeypatch, edit_module, "_lock_task")
    edited, removed = await _ordered(
        world,
        hold,
        patch_task(grantee, created["id"], {"title": "Edit first"}, if_match=1),
        remove_grant(admin, RESEARCH, grant),
    )
    assert (edited.status, removed.status) == (200, 204), (edited.body, removed.body)
    assert (await task_row(world.engine, created["id"]))["title"] == "Edit first"
    assert is_not_found(await patch_task(grantee, created["id"], {"title": "No"}, if_match=2))
    assert (await task_row(world.engine, created["id"]))["title"] == "Edit first"


# AT-106 (DEC-50.6, spec 147 section d) through the route: the owner's RAG change does not depend
# on the grant, so it commits in both orders. The pair proves the commit order only
@pytest.mark.parametrize("first", ["removal", "rag"])
async def test_at106_route_removal_against_rag(
    app: FastAPI, world: World, monkeypatch: pytest.MonkeyPatch, first: str
) -> None:
    owner = await world.browser(app, "owner")
    admin = await world.browser(app, "admin")
    grantee = await world.browser(app, "contributor")
    start = await disclosure(world)
    removal = remove_grant(admin, RESEARCH, await _platform_grant(world))
    change = put_rag(owner, RESEARCH, "amber", "Order only")
    if first == "removal":
        hold = _hold_after(monkeypatch, grants_module, "bump_disclosure_revision")
        result = await _revoke_first(world, hold, removal, change)
    else:
        hold = _hold_after(monkeypatch, rag_module, "record_project_activity")
        result, removed = await _ordered(world, hold, change, removal)
        assert removed.status == 204, removed.body
    assert result.status == 200, result.body
    assert (await rag_state(world, RESEARCH))["rag"] == "amber"
    assert len(await rag_entries(world, RESEARCH)) == 1
    assert await disclosure(world) == start + 1
    assert (await read_project(grantee, RESEARCH)).status == 404


# AT-15 (P, new regression case, AC-04, AC-08): the contributor reads Research through the
# Platform team grant and a user grant. The route removes the user grant: the task stays readable
# and writable. Then the route removes the team grant: the next read and edit get 404
async def test_at15_route_removes_one_of_two_routes(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    contributor = await world.browser(app, "contributor")
    created = await new_task(owner, project=RESEARCH, title="Two routes")
    added = await add_grant(owner, RESEARCH, user=world.users["contributor"])
    assert added.status == 201, added.body
    assert (await remove_grant(owner, RESEARCH, added.json()["id"])).status == 204
    assert (await read_task(contributor, created["id"])).status == 200
    edited = await patch_task(contributor, created["id"], {"title": "Still mine"}, if_match=1)
    assert edited.status == 200, edited.body
    assert (await remove_grant(owner, RESEARCH, await _platform_grant(world))).status == 204
    assert is_not_found(await read_task(contributor, created["id"]))
    assert is_not_found(await patch_task(contributor, created["id"], {"title": "No"}, if_match=2))
    assert (await task_row(world.engine, created["id"]))["title"] == "Still mine"


# ---- The `_Before.undo()` branches (spec 147 section d) ----


def _actor(user: uuid.UUID, teams: frozenset[uuid.UUID] = frozenset()) -> Actor:
    return Actor(user, Role.CONTRIBUTOR, True, teams, 1)


def _undone(changes: list[dict[str, Any]], visibility: dict[uuid.UUID, Any] | None = None) -> Any:
    """The before-state actor of a Contributor after the changes are undone, newest first."""
    user = uuid.UUID(int=1)
    before = _Before(Role.CONTRIBUTOR, {PLATFORM}, set())
    before.visibility = dict(visibility or {})
    actor = _actor(user, frozenset({PLATFORM}))
    for change in reversed(changes):
        before.undo(actor, change)
    return before.actor(actor, set())


def _grant(kind: str, **grantee: Any) -> dict[str, Any]:
    return {"kind": f"project.grant_{kind}", "project_id": str(RESEARCH)} | {
        key: str(value) for key, value in grantee.items()
    }


# Spec 147 section d: an addition is undone as a hidden grant, a removal as a restored grant. For
# one grant, the oldest change decides. A payload of another user's grant counts the same way:
# the selectors use only the grants of the actor
def test_undo_grant_branches() -> None:
    user = uuid.UUID(int=1)
    added = _undone([_grant("added", user_id=user)])
    assert added.hidden_grants == {ProjectGrant(RESEARCH, user, None)}
    assert added.restored_grants == frozenset()
    removed = _undone([_grant("removed", team_id=PLATFORM)])
    assert removed.restored_grants == {ProjectGrant(RESEARCH, None, PLATFORM)}
    # added, then removed: before both the grant was absent
    both = _undone([_grant("added", user_id=user), _grant("removed", user_id=user)])
    assert both.hidden_grants == {ProjectGrant(RESEARCH, user, None)}
    assert both.restored_grants == frozenset()
    # removed, then added again: before both the grant was present
    again = _undone([_grant("removed", user_id=user), _grant("added", user_id=user)])
    assert again.restored_grants == {ProjectGrant(RESEARCH, user, None)}


# Spec 147 section d: each visibility payload swaps the two values, from the snapshot value on.
# Two changes give the snapshot value back. A project without a snapshot value is left alone
def test_undo_visibility_branch() -> None:
    change = {"kind": "project.visibility_changed", "project_id": str(RESEARCH)}
    now = {RESEARCH: Visibility.RESTRICTED}
    one = _undone([change], now)
    assert one.replaced_visibility == {(RESEARCH, Visibility.ORGANISATION)}
    two = _undone([change, change], now)
    assert two.replaced_visibility == {(RESEARCH, Visibility.RESTRICTED)}
    assert _undone([change]).replaced_visibility == frozenset()


# Adversarial: a grant payload never changes the role, the memberships or a task scope. A grant
# payload that names no grantee changes nothing
def test_undo_grant_keeps_other_state() -> None:
    user = uuid.UUID(int=1)
    undone = _undone([_grant("removed", user_id=user, team_id=DATA), _grant("added")])
    assert undone.team_ids == {PLATFORM}
    assert undone.restored_grants == frozenset() and undone.hidden_grants == frozenset()
    assert undone.restored_team_ids == frozenset()


# Spec 147 section d, mixed undo: in one examination Intranet changes to restricted, then the
# user grant of the stranger is removed. The snapshot holds the state after both. Undoing both
# gives the organisation visibility and the grant. Undoing only the removal gives the grant on a
# restricted project. The combined `project_visible()` result is checked for the stranger, who
# had the grant, and for the viewer, who had none
async def test_undo_mixed_visibility_and_grant(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    added = await add_grant(owner, INTRANET, user=world.users["stranger"])
    assert added.status == 201
    assert (await put_visibility(owner, INTRANET, "restricted")).status == 200
    assert (await remove_grant(owner, INTRANET, added.json()["id"])).status == 204
    restrict = {"kind": "project.visibility_changed", "project_id": str(INTRANET)}
    removal = {
        "kind": "project.grant_removed",
        "project_id": str(INTRANET),
        "user_id": str(world.users["stranger"]),
    }
    changes = [restrict, removal]
    found: dict[tuple[str, int], bool] = {}
    for name in ("stranger", "viewer"):
        actor = await world.actor(name)
        for start in (0, 1):  # both changes undone, or only the removal
            before = _Before(actor.role, set(actor.team_ids), set())
            before.visibility = {INTRANET: Visibility.RESTRICTED}  # the snapshot value
            for change in reversed(changes[start:]):
                before.undo(actor, change)
            undone = before.actor(actor, set())
            assert undone is not None
            found[(name, start)] = await _visible(world, undone, INTRANET)
        assert await _visible(world, actor, INTRANET) is False  # the state after both
    assert found == {
        ("stranger", 0): True,
        ("stranger", 1): True,
        ("viewer", 0): True,
        ("viewer", 1): False,
    }


async def _visible(world: World, actor: Actor, project_id: uuid.UUID) -> bool:
    statement = select(project.c.id).where(project.c.id == project_id, project_visible(actor))
    async with world.engine.connect() as connection:
        return (await connection.execute(statement)).one_or_none() is not None


# ---- Live: closures, refetches and no-purge cases (AT-88, AT-102, AT-107) ----


@pytest.fixture
async def url(app: FastAPI) -> AsyncIterator[str]:
    async with running(app) as found:
        yield found


def team(team_id: uuid.UUID) -> str:
    return f"team-board:{team_id}"


async def _join(app: FastAPI, world: World, name: str, team_id: uuid.UUID) -> None:
    admin = await world.browser(app, "admin")
    body = {"user_id": str(world.users[name])}
    path = f"/api/v1/teams/{team_id}/memberships"
    assert (await send(admin, "POST", path, body)).status == 201


# AT-88, AT-102 (C, AC-27 rules 17 and 18) through the route: the grantee's project board,
# project page and task page close within 5 seconds of the removal. Its Intranet board stays
# open and silent
async def test_at88_102_removal_closes(app: FastAPI, world: World, url: str) -> None:
    admin = await world.browser(app, "admin")
    owner = await world.browser(app, "owner")
    created = await new_task(owner, project=RESEARCH, title="Research work")
    token = await token_of(world, app, "contributor")
    async with live_client(url, token) as client:
        await subscribed(client, "r", board(RESEARCH))
        await subscribed(client, "p", f"project:{RESEARCH}")
        await subscribed(client, "t", task_topic(created["id"]))
        await subscribed(client, "i", board(INTRANET))
        assert (await remove_grant(admin, RESEARCH, await _platform_grant(world))).status == 204
        committed = time.monotonic()
        frames = [await next_frame(client) for _ in range(3)]
        assert time.monotonic() - committed < CLOSURE_SECONDS
        assert await frames_for(client, 1.0) == []
    assert sorted(frames, key=lambda item: item["sub"]) == [closed("p"), closed("r"), closed("t")]


async def _restrict_intranet(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    assert (await put_visibility(owner, INTRANET, "restricted")).status == 200


async def _remove_research_grant(app: FastAPI, world: World) -> None:
    admin = await world.browser(app, "admin")
    assert (await remove_grant(admin, RESEARCH, await _platform_grant(world))).status == 204


# Spec 147 sections d and h, for each purge path of this packet: the grant removal (Research,
# the Platform grant) and the change to restricted (Intranet). The contributor loses the
# project: its project board, project page and task page close, and its inbox with a
# notification of the task gets view.refetch. The owner keeps the project: no closure and no
# refetch. A visibility change also gives the owner's project page its `detail` frame
@pytest.mark.parametrize("path", ["grant-removal", "visibility-restrict"])
async def test_purge_paths_close_every_lost_view(
    app: FastAPI, world: World, url: str, path: str
) -> None:
    project = RESEARCH if path == "grant-removal" else INTRANET
    owner = await world.browser(app, "owner")
    created = await new_task(owner, project=project, title="Watched work")
    task_id = uuid.UUID(created["id"])
    for name in ("contributor", "owner"):
        await add_notification(
            world.engine,
            recipient=world.users[name],
            task_id=task_id,
            actor=world.users["admin"],
            project=project,
        )
    async with (
        live_client(url, await token_of(world, app, "contributor")) as loser,
        live_client(url, await token_of(world, app, "owner")) as keeper,
    ):
        for client, name in ((loser, "contributor"), (keeper, "owner")):
            await subscribed(client, "b", board(project))
            await subscribed(client, "p", f"project:{project}")
            await subscribed(client, "t", task_topic(task_id))
            await subscribed(client, "u", user_topic(world.users[name]))
        if path == "grant-removal":
            await _remove_research_grant(app, world)
        else:
            await _restrict_intranet(app, world)
        lost = [await next_frame(loser, CLOSURE_SECONDS) for _ in range(4)]
        assert await frames_for(loser, 1.0) == []
        kept = await frames_for(keeper, 1.5)
    assert sorted(lost, key=lambda item: item["sub"]) == [
        closed("b"),
        closed("p"),
        closed("t"),
        {"type": REFETCH, "sub": "u"},
    ]
    if path == "grant-removal":
        assert kept == []
    else:
        detail = {"type": "project.changed", "sub": "p", "project_id": str(project)}
        assert kept == [detail | {"change": "detail"}]


# AT-107 (C, AC-29 rule 2, DEC-45.15) through the route: the contributor loses Research but keeps
# the Data board, which holds a Research task: view.refetch. The owner of Research watches the
# same board and keeps its cards: nothing
async def test_at107_removal_refetches_team_board(app: FastAPI, world: World, url: str) -> None:
    await _join(app, world, "contributor", DATA)
    await _join(app, world, "owner", DATA)
    admin = await world.browser(app, "admin")
    await new_task(admin, DATA, RESEARCH, "Research work")
    async with (
        live_client(url, await token_of(world, app, "contributor")) as client,
        live_client(url, await token_of(world, app, "owner")) as keeper,
    ):
        await subscribed(client, "d", team(DATA))
        await subscribed(keeper, "d", team(DATA))
        assert (await remove_grant(admin, RESEARCH, await _platform_grant(world))).status == 204
        assert await next_frame(client, CLOSURE_SECONDS) == {"type": REFETCH, "sub": "d"}
        assert await frames_for(keeper, 2.0) == []


# Spec 147 section d (the visibility test): a change to restricted gives view.refetch to a team
# board watcher who loses that project's cards. A watcher who keeps them, through ownership or a
# user grant, gets nothing
async def test_visibility_restricted_refetches_team_board(
    app: FastAPI, world: World, url: str
) -> None:
    for name in ("contributor", "owner", "stranger"):
        await _join(app, world, name, DATA)
    admin = await world.browser(app, "admin")
    owner = await world.browser(app, "owner")
    assert (await add_grant(owner, INTRANET, user=world.users["stranger"])).status == 201
    await new_task(admin, DATA, INTRANET, "Intranet work")
    async with (
        live_client(url, await token_of(world, app, "contributor")) as loser,
        live_client(url, await token_of(world, app, "owner")) as keeper,
        live_client(url, await token_of(world, app, "stranger")) as granted,
    ):
        for client in (loser, keeper, granted):
            await subscribed(client, "d", team(DATA))
        assert (await put_visibility(owner, INTRANET, "restricted")).status == 200
        assert await next_frame(loser, CLOSURE_SECONDS) == {"type": REFETCH, "sub": "d"}
        assert await frames_for(keeper, 1.5) == []
        assert await frames_for(granted, 0.5) == []


# AT-107 adversarial: a grant added on an organisation project changes no readable card. No
# watcher of the board gets a frame
async def test_grant_on_organisation_project_no_refetch(
    app: FastAPI, world: World, url: str
) -> None:
    await _join(app, world, "contributor", DATA)
    admin = await world.browser(app, "admin")
    await new_task(admin, DATA, INTRANET, "Intranet work")
    async with live_client(url, await token_of(world, app, "contributor")) as client:
        await subscribed(client, "d", team(DATA))
        added = await add_grant(admin, INTRANET, user=world.users["contributor"])
        assert added.status == 201
        assert await frames_for(client, 2.0) == []


# AC-29 rule 2 (inbox): the contributor has a notification of a Research task. The removal makes
# it unreadable: the inbox gets view.refetch. The owner's inbox with a notification of the same
# task, and its open task page, keep their data and get nothing
async def test_removal_refetches_inbox_only_when_affected(
    app: FastAPI, world: World, url: str
) -> None:
    owner = await world.browser(app, "owner")
    admin = await world.browser(app, "admin")
    created = await new_task(owner, project=RESEARCH, title="Notified")
    task_id = uuid.UUID(created["id"])
    for name in ("contributor", "owner"):
        await add_notification(
            world.engine,
            recipient=world.users[name],
            task_id=task_id,
            actor=world.users["admin"],
            project=RESEARCH,
        )
    async with (
        live_client(url, await token_of(world, app, "contributor")) as client,
        live_client(url, await token_of(world, app, "owner")) as keeper,
    ):
        await subscribed(client, "u", user_topic(world.users["contributor"]))
        await subscribed(keeper, "u", user_topic(world.users["owner"]))
        await subscribed(keeper, "t", task_topic(task_id))
        assert (await remove_grant(admin, RESEARCH, await _platform_grant(world))).status == 204
        assert await next_frame(client, CLOSURE_SECONDS) == {"type": REFETCH, "sub": "u"}
        assert await frames_for(keeper, 1.5) == []


# AC-29 rule 2 (inbox) for a grant added: the stranger gains a readable notification of a
# Private budget task, so its inbox gets view.refetch
async def test_grant_added_refetches_inbox(app: FastAPI, world: World, url: str) -> None:
    owner = await world.browser(app, "owner")
    created = await new_task(owner, project=PRIVATE, title="Private work")
    await add_notification(
        world.engine,
        recipient=world.users["stranger"],
        task_id=uuid.UUID(created["id"]),
        actor=world.users["owner"],
        project=PRIVATE,
    )
    async with live_client(url, await token_of(world, app, "stranger")) as client:
        await subscribed(client, "u", user_topic(world.users["stranger"]))
        assert (await add_grant(owner, PRIVATE, user=world.users["stranger"])).status == 201
        assert await next_frame(client, CLOSURE_SECONDS) == {"type": REFETCH, "sub": "u"}


# AT-106.39 to AT-106.42 (DEC-50.6): the same pair when the only route of the grantee is a user
# grant. Removal first: the edit gets the missing-task answer and nothing commits. Edit first: it
# stays, and the next edit is denied
@pytest.mark.parametrize("first", ["removal", "edit"])
async def test_at106_39_42_user_grant_route_pair(
    app: FastAPI, world: World, monkeypatch: pytest.MonkeyPatch, first: str
) -> None:
    owner = await world.browser(app, "owner")
    admin = await world.browser(app, "admin")
    added = await add_grant(owner, RESEARCH, user=world.users["stranger"])
    assert added.status == 201, added.body
    grantee = await world.browser(app, "stranger")
    created = await new_task(owner, project=RESEARCH, title="User grant")
    before = await task_row(world.engine, created["id"])
    start = await disclosure(world)
    removal = remove_grant(admin, RESEARCH, added.json()["id"])
    edit = patch_task(grantee, created["id"], {"title": "Edited"}, if_match=1)
    if first == "removal":
        hold = _hold_after(monkeypatch, grants_module, "bump_disclosure_revision")
        result = await _revoke_first(world, hold, removal, edit)
        assert is_not_found(result), result.body
        assert await task_row(world.engine, created["id"]) == before
        assert await disclosure(world) == start + 1
        return
    hold = _hold_after(monkeypatch, edit_module, "_lock_task")
    edited, removed = await _ordered(world, hold, edit, removal)
    assert (edited.status, removed.status) == (200, 204), (edited.body, removed.body)
    assert (await task_row(world.engine, created["id"]))["title"] == "Edited"
    assert is_not_found(await patch_task(grantee, created["id"], {"title": "No"}, if_match=2))


# AT-88.14 (AC-27, D-02): a user grant and a team grant. The route removes the user grant, and
# the board subscription stays open and receives the next event
async def test_at88_14_remaining_route_keeps(app: FastAPI, world: World, url: str) -> None:
    owner = await world.browser(app, "owner")
    added = await add_grant(owner, RESEARCH, user=world.users["contributor"])
    assert added.status == 201
    async with live_client(url, await token_of(world, app, "contributor")) as client:
        await subscribed(client, "r", board(RESEARCH))
        assert (await remove_grant(owner, RESEARCH, added.json()["id"])).status == 204
        assert await frames_for(client, 2.0) == []
        await new_task(owner, project=RESEARCH, title="Still")
        frame = await next_frame(client)
    assert (frame["type"], frame["sub"]) == ("column.changed", "r")


# AT-88.16 (AC-27 rule 17, AC-25 rule 20): a Contributor without a grant has the board of an
# organisation project open. The owner changes the visibility to restricted: the subscription
# closes within 5 seconds
async def test_at88_16_visibility_change_closes(app: FastAPI, world: World, url: str) -> None:
    owner = await world.browser(app, "owner")
    async with live_client(url, await token_of(world, app, "contributor")) as client:
        await subscribed(client, "i", board(INTRANET))
        assert (await put_visibility(owner, INTRANET, "restricted")).status == 200
        committed = time.monotonic()
        assert await next_frame(client, CLOSURE_SECONDS) == closed("i")
        assert time.monotonic() - committed < CLOSURE_SECONDS


# Spec 147 section d, mixed undo, live: the stranger watches the Data board with an Intranet task
# and reads Intranet through a user grant. Intranet changes to restricted (the grant keeps the
# cards), then the grant goes (the cards leave). The stranger gets one view.refetch. The owner,
# who keeps Intranet, gets nothing
async def test_mixed_restrict_then_removal_refetches_once(
    app: FastAPI, world: World, url: str
) -> None:
    for name in ("stranger", "owner"):
        await _join(app, world, name, DATA)
    admin = await world.browser(app, "admin")
    owner = await world.browser(app, "owner")
    added = await add_grant(owner, INTRANET, user=world.users["stranger"])
    assert added.status == 201
    await new_task(admin, DATA, INTRANET, "Intranet work")
    async with (
        live_client(url, await token_of(world, app, "stranger")) as client,
        live_client(url, await token_of(world, app, "owner")) as keeper,
    ):
        await subscribed(client, "d", team(DATA))
        await subscribed(keeper, "d", team(DATA))
        assert (await put_visibility(owner, INTRANET, "restricted")).status == 200
        assert (await remove_grant(owner, INTRANET, added.json()["id"])).status == 204
        assert await next_frame(client, CLOSURE_SECONDS) == {"type": REFETCH, "sub": "d"}
        assert await frames_for(client, 1.5) == []
        assert await frames_for(keeper, 0.5) == []


# ---- Written updates (packet 155) and the grant routes ----


# Spec 147 sections c and d: the updates of a project follow its project access. The grantee
# reads the Research updates through the Platform grant. After the removal through the route,
# the list and a publication both get the missing-project answer
async def test_updates_follow_grant_removal(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    admin = await world.browser(app, "admin")
    grantee = await world.browser(app, "contributor")
    await published(owner, RESEARCH, "Research progress")
    listed = await updates(grantee, RESEARCH)
    assert listed.status == 200 and len(listed.json()["items"]) == 1, listed.body
    assert (await remove_grant(admin, RESEARCH, await _platform_grant(world))).status == 204
    for result in (await updates(grantee, RESEARCH), await publish(grantee, RESEARCH, "No")):
        assert (result.status, result.json()) == (404, NOT_FOUND), result.body
    assert len(await update_rows(world, RESEARCH)) == 1


# AT-45.2 (C, AT-45 sentence 3): a grant change does not refresh a written update. The owner
# publishes, then adds and removes a grant and changes the visibility twice. The update row,
# with its publication time, is unchanged
async def test_at45_2_grant_change_keeps_update_time(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    await published(owner, INTRANET, "Intranet progress")
    before = await update_rows(world, INTRANET)
    added = await add_grant(owner, INTRANET, user=world.users["stranger"])
    assert added.status == 201
    assert (await remove_grant(owner, INTRANET, added.json()["id"])).status == 204
    assert (await put_visibility(owner, INTRANET, "restricted")).status == 200
    assert (await put_visibility(owner, INTRANET, "organisation", if_match=2)).status == 200
    assert await update_rows(world, INTRANET) == before


# Adversarial: the `{kind, project_id}` payloads of the update corrections, withdrawals and
# restorations name no grant and no visibility change. The undo leaves the before-state alone
@pytest.mark.parametrize("kind", ["corrected", "withdrawn", "restored"])
def test_undo_ignores_update_payloads(kind: str) -> None:
    change = {"kind": f"progress_update.{kind}", "project_id": str(RESEARCH)}
    undone = _undone([change], {RESEARCH: Visibility.RESTRICTED})
    assert undone.restored_grants == frozenset() and undone.hidden_grants == frozenset()
    assert undone.replaced_visibility == {(RESEARCH, Visibility.RESTRICTED)}
