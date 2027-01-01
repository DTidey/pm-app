"""The owner transfer as an access change -- packet 165 AC6 to AC9.

Spec 147 section d (I4-10). C (AC-28 rules 1, 5 and 8, AT-106, DEC-47.2): the transfer and an
owner-only write are ordered by `disclosure_revision`, through the route, with controlled pauses.
C (AC-27 rules 17 and 18): a former owner who loses the project has the project page closed. C
(AC-29 rules 1 and 2): a former owner or a downgraded owner who keeps the page gets `view.refetch`,
so the RAG history and the grant list leave. The `_Before.undo()` branch of the transfer gives the
team board purge (AT-107 style).
"""

from __future__ import annotations

import uuid
from collections.abc import AsyncIterator
from typing import Any

import pytest
from fastapi import FastAPI
from sqlalchemy import select

import pm.modules.projects.grants as grants_module
import pm.modules.projects.rag as rag_module
from access_support import World, run
from admin_support import DATA, PLATFORM, send
from detail_support import INTRANET, PRIVATE, RESEARCH, new_task
from grant_support import grant_id, list_grants, remove_grant
from inbox_support import add_notification
from live_support import live_client
from owner_support import project_state, put_owner
from pm.auth.models import Role
from pm.live.affected import _Before
from pm.live.project_affected import project_pages_affected
from pm.modules.projects.models import project
from pm.policy.actor import Actor
from pm.policy.selectors import project_visible
from rag_support import disclosure, put_rag, rag_entries, rag_state, read_history, read_project
from subscription_support import (
    closed,
    frames_for,
    next_frame,
    running,
    subscribed,
    token_of,
    user_topic,
)
from task_support import FORBIDDEN
from test_project_link_access import _revoke_first
from test_task_team_access import _hold_after, _ordered

CLOSURE_SECONDS = 5.0  # P (AC-27 rule 18)
REFETCH = "view.refetch"


# ---- AT-106 through the transfer route (AC-28 rules 1, 5 and 8, DEC-47.2) ----


# AT-106 (owner transfer), spec 147 section d (I4-10): the transfer holds its locks after its
# bump. The owner's RAG change waits, then runs under the committed transfer: 403, and nothing of
# it commits. The transfer stays
async def test_at106_45_46_route_transfer_first_rejects_rag(
    app: FastAPI, world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    owner = await world.browser(app, "owner")
    admin = await world.browser(app, "admin")
    start = await disclosure(world)
    hold = _hold_after(monkeypatch, grants_module, "bump_disclosure_revision")
    transfer = put_owner(admin, INTRANET, world.users["contributor"])
    change = put_rag(owner, INTRANET, "red", "After the transfer", if_match=2)
    result = await _revoke_first(world, hold, transfer, change)
    assert (result.status, result.json()) == (403, FORBIDDEN)
    stored = await rag_state(world, INTRANET)
    assert (stored["rag"], stored["revision"]) == (None, 2)
    assert await rag_entries(world, INTRANET) == []
    assert await disclosure(world) == start + 1
    assert (await project_state(world, INTRANET))["owner_id"] == str(world.users["contributor"])


# AT-106 (owner transfer, the other order): the RAG change holds its locks after its history
# entry. The transfer waits for `disclosure_revision`, then commits on the new revision. The RAG
# change stays, and the next RAG change of the former owner is denied
async def test_at106_47_48_route_rag_first_stays(
    app: FastAPI, world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    owner = await world.browser(app, "owner")
    admin = await world.browser(app, "admin")
    hold = _hold_after(monkeypatch, rag_module, "record_project_activity")
    rag, transfer = await _ordered(
        world,
        hold,
        put_rag(owner, INTRANET, "red", "Before the transfer"),
        put_owner(admin, INTRANET, world.users["contributor"], if_match=2),
    )
    assert (rag.status, transfer.status) == (200, 204), (rag.body, transfer.body)
    assert (await rag_state(world, INTRANET))["rag"] == "red"
    following = await put_rag(owner, INTRANET, "green", "Next", if_match=3)
    assert (following.status, following.json()) == (403, FORBIDDEN)
    assert (await rag_state(world, INTRANET))["rag"] == "red"
    assert len(await rag_entries(world, INTRANET)) == 1


# ---- The `_Before.undo()` branch of the transfer (spec 147 section d) ----


def _transfer(old: uuid.UUID, new: uuid.UUID, project_id: uuid.UUID = PRIVATE) -> dict[str, Any]:
    return {
        "kind": "project.owner_changed",
        "project_id": str(project_id),
        "from_user_id": str(old),
        "to_user_id": str(new),
    }


def _undone(actor: Actor, changes: list[dict[str, Any]]) -> Actor:
    before = _Before(actor.role, set(actor.team_ids), set())
    for change in reversed(changes):  # newest first
        before.undo(actor, change)
    undone = before.actor(actor, set())
    assert undone is not None
    return undone


# Spec 147 section d: a transfer is undone as the former owner. For two transfers of one project,
# the oldest decides. The branch changes no role, membership or grant
def test_undo_owner_branch() -> None:
    first, second, third = uuid.UUID(int=1), uuid.UUID(int=2), uuid.UUID(int=3)
    actor = Actor(first, Role.CONTRIBUTOR, True, frozenset({DATA}), 1)
    one = _undone(actor, [_transfer(first, second)])
    assert one.replaced_owners == {(PRIVATE, first)}
    two = _undone(actor, [_transfer(first, second), _transfer(second, third)])
    assert two.replaced_owners == {(PRIVATE, first)}
    other = _undone(actor, [_transfer(first, second), _transfer(third, first, RESEARCH)])
    assert other.replaced_owners == {(PRIVATE, first), (RESEARCH, third)}
    assert (two.role, two.team_ids) == (Role.CONTRIBUTOR, frozenset({DATA}))
    assert two.restored_grants == frozenset() and two.hidden_grants == frozenset()


async def _visible(world: World, actor: Actor, project_id: uuid.UUID) -> bool:
    statement = select(project.c.id).where(project.c.id == project_id, project_visible(actor))
    async with world.engine.connect() as connection:
        return (await connection.execute(statement)).one_or_none() is not None


# Spec 147 section d: after the transfer of Private budget, the undone state of the former owner
# reads it again, and the undone state of the new owner does not. The current states are the
# other way round
async def test_undo_owner_branch_in_selectors(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    assert (await put_owner(owner, PRIVATE, world.users["contributor"])).status == 204
    change = _transfer(world.users["owner"], world.users["contributor"])
    former, new = await world.actor("owner"), await world.actor("contributor")
    assert (await _visible(world, former, PRIVATE), await _visible(world, new, PRIVATE)) == (
        False,
        True,
    )
    assert await _visible(world, _undone(former, [change]), PRIVATE) is True
    assert await _visible(world, _undone(new, [change]), PRIVATE) is False


# ---- The project page rule (AC-29 rules 1 and 2, spec 147 section d) ----


def _role(user: uuid.UUID, old: str, new: str) -> dict[str, Any]:
    return {"kind": "user.role_changed", "user_id": str(user), "from_role": old, "to_role": new}


# Spec 147 section d (I4-10): the manager status before and after decides. A downgrade of the
# owner or of an administrator, a promotion to administrator, and a transfer to or from the user
# affect the page. A grant removal, a role change of another user and a transfer of another
# project do not. The snapshot holds the transfer of Research to the contributor
async def test_project_pages_affected_cases(world: World) -> None:
    owner, contributor = await world.actor("owner"), await world.actor("contributor")
    admin = await world.actor("admin")
    await run(
        world.engine,
        "UPDATE project SET owner_id = :u WHERE id = :p",
        u=contributor.user_id,
        p=RESEARCH,
    )
    viewer_owner = Actor(owner.user_id, Role.PORTFOLIO_VIEWER, True, owner.team_ids, 1)
    staff = Actor(contributor.user_id, Role.SERVICE_ADMINISTRATOR, True, frozenset(), 1)
    demoted = Actor(admin.user_id, Role.CONTRIBUTOR, True, frozenset(), 1)
    removal = {"kind": "project.grant_removed", "project_id": str(INTRANET), "user_id": "x"}
    changes = [
        _role(owner.user_id, "contributor", "portfolio_viewer"),  # 0
        _role(contributor.user_id, "contributor", "service_administrator"),  # 1
        _role(admin.user_id, "service_administrator", "contributor"),  # 2
        removal,  # 3
        _transfer(owner.user_id, contributor.user_id, RESEARCH),  # 4
    ]
    cases = [
        (viewer_owner, 0, INTRANET),  # the owner downgraded
        (staff, 1, INTRANET),  # promoted to administrator
        (demoted, 2, INTRANET),  # an administrator demoted, not the owner
        (owner, 3, INTRANET),  # a grant removal only
        (contributor, 3, INTRANET),  # a transfer of another project only
        (owner, 2, INTRANET),  # another user's role change and later changes
        (owner, 4, RESEARCH),  # the former owner of Research
        (contributor, 3, RESEARCH),  # the new owner of Research
    ]
    async with world.engine.connect() as connection:
        found = await project_pages_affected(connection, changes, cases)
        whole = await project_pages_affected(connection, [{"kind": "x"}], [(owner, 0, INTRANET)])
    assert found == [True, True, True, False, False, False, True, True]
    assert whole == [True]


# ---- Live: the project page purge (AC-27 rules 17 and 18, AC-29 rules 1 and 2) ----


@pytest.fixture
async def url(app: FastAPI) -> AsyncIterator[str]:
    async with running(app) as found:
        yield found


def _types(frames: list[dict[str, Any]]) -> list[str]:
    return sorted(frame["type"] for frame in frames)


# Spec 147 section d (the I4-10 test), AC-29 rules 1 and 2, AC-10 note 6: the owner has the
# project page open in two tabs and is downgraded to Portfolio viewer. Both tabs get
# view.refetch. The refetch holds no grant list, and the history is 403. A viewer with the page
# open gets nothing
async def test_at107_36_38_downgrade_refetches_both_project_tabs(
    app: FastAPI, world: World, url: str
) -> None:
    admin = await world.browser(app, "admin")
    token = await token_of(world, app, "owner")
    async with (
        live_client(url, token) as first,
        live_client(url, token) as second,
        live_client(url, await token_of(world, app, "viewer")) as viewer,
    ):
        for client in (first, second, viewer):
            await subscribed(client, "p", f"project:{INTRANET}")
        path = f"/api/v1/users/{world.users['owner']}"
        assert (await send(admin, "PATCH", path, {"role": "portfolio_viewer"})).status == 200
        assert await next_frame(first, CLOSURE_SECONDS) == {"type": REFETCH, "sub": "p"}
        assert await next_frame(second, CLOSURE_SECONDS) == {"type": REFETCH, "sub": "p"}
        assert await frames_for(viewer, 1.0) == []
    owner = await world.browser(app, "owner")
    refetch = await read_project(owner, INTRANET)
    assert refetch.status == 200 and "grants" not in refetch.json()
    assert (await read_history(owner, INTRANET)).status == 403
    assert (await list_grants(owner, INTRANET)).status == 403


# AT-103 (live refetch after a transfer), AC-29 rule 2: the owner transfers an organisation
# project. The former owner and the new owner keep the page: each gets the `detail` frame and
# view.refetch. A viewer gets the `detail` frame only
async def test_transfer_refetches_former_and_new_owner(
    app: FastAPI, world: World, url: str
) -> None:
    owner = await world.browser(app, "owner")
    async with (
        live_client(url, await token_of(world, app, "owner")) as former,
        live_client(url, await token_of(world, app, "contributor")) as new,
        live_client(url, await token_of(world, app, "viewer")) as viewer,
    ):
        for client in (former, new, viewer):
            await subscribed(client, "p", f"project:{INTRANET}")
        assert (await put_owner(owner, INTRANET, world.users["contributor"])).status == 204
        seen_former = await frames_for(former, CLOSURE_SECONDS)
        seen_new = await frames_for(new, 1.0)
        seen_viewer = await frames_for(viewer, 0.5)
    detail = {"type": "project.changed", "sub": "p", "project_id": str(INTRANET)}
    assert _types(seen_former) == ["project.changed", REFETCH]
    assert _types(seen_new) == ["project.changed", REFETCH]
    assert seen_viewer == [{**detail, "change": "detail"}]


# Spec 147 edge case, DEC-62.3: the owner transfers a restricted project with no other route of
# its own. The former owner's open project page gets subscription.closed, and the next read is 404
async def test_at88_17_transfer_closes_former_owner_page(
    app: FastAPI, world: World, url: str
) -> None:
    owner = await world.browser(app, "owner")
    async with live_client(url, await token_of(world, app, "owner")) as former:
        await subscribed(former, "p", f"project:{PRIVATE}")
        assert (await put_owner(owner, PRIVATE, world.users["contributor"])).status == 204
        frames = await frames_for(former, CLOSURE_SECONDS)
    assert frames[-1] == closed("p")
    assert REFETCH not in _types(frames)
    assert (await read_project(owner, PRIVATE)).status == 404


# AT-107 style, the `_Before.undo()` branch: the former owner is a Data member and watches the
# Data team board, which holds a task of Private budget. The transfer removes the owner's only
# route, so the board gets view.refetch. A Data Contributor who never read the project gets
# nothing
async def test_transfer_refetches_former_owner_team_board(
    app: FastAPI, world: World, url: str
) -> None:
    admin = await world.browser(app, "admin")
    path = f"/api/v1/teams/{DATA}/memberships"
    for name in ("owner", "stranger"):
        body = {"user_id": str(world.users[name])}
        assert (await send(admin, "POST", path, body)).status == 201
    owner = await world.browser(app, "owner")
    await new_task(owner, DATA, PRIVATE, "Private work")
    async with (
        live_client(url, await token_of(world, app, "owner")) as former,
        live_client(url, await token_of(world, app, "stranger")) as member,
    ):
        for client in (former, member):
            await subscribed(client, "d", f"team-board:{DATA}")
        assert (await put_owner(owner, PRIVATE, world.users["contributor"])).status == 204
        assert await next_frame(former, CLOSURE_SECONDS) == {"type": REFETCH, "sub": "d"}
        assert await frames_for(member, 1.0) == []


# AC8 (AC-29 rule 2, spec 147 section d), the `_Before.undo()` branch on the inbox path: the
# owner holds a notification on a task of Private budget, a restricted project with no other
# route. After the transfer the owner's inbox gets view.refetch. The stranger holds a
# notification of the same task, never read it, and gets nothing
async def test_transfer_refetches_former_owner_inbox(app: FastAPI, world: World, url: str) -> None:
    owner = await world.browser(app, "owner")
    created = await new_task(owner, project=PRIVATE, title="Private work")
    task_id = uuid.UUID(created["id"])
    for name in ("owner", "stranger"):
        await add_notification(
            world.engine,
            recipient=world.users[name],
            task_id=task_id,
            actor=world.users["admin"],
            project=PRIVATE,
        )
    async with (
        live_client(url, await token_of(world, app, "owner")) as former,
        live_client(url, await token_of(world, app, "stranger")) as other,
    ):
        await subscribed(former, "u", user_topic(world.users["owner"]))
        await subscribed(other, "u", user_topic(world.users["stranger"]))
        assert (await put_owner(owner, PRIVATE, world.users["contributor"])).status == 204
        assert await next_frame(former, CLOSURE_SECONDS) == {"type": REFETCH, "sub": "u"}
        assert await frames_for(other, 1.0) == []


# Adversarial (AT-107, AC-29 rule 2): a grant removal leaves the owner a manager, so the owner's
# project page gets no view.refetch. The grantee loses the project and its page closes
async def test_grant_removal_no_owner_refetch(app: FastAPI, world: World, url: str) -> None:
    admin = await world.browser(app, "admin")
    async with (
        live_client(url, await token_of(world, app, "owner")) as keeper,
        live_client(url, await token_of(world, app, "contributor")) as grantee,
    ):
        for client in (keeper, grantee):
            await subscribed(client, "p", f"project:{RESEARCH}")
        grant = await grant_id(world, RESEARCH, team=PLATFORM)
        assert (await remove_grant(admin, RESEARCH, grant)).status == 204
        assert await next_frame(grantee, CLOSURE_SECONDS) == closed("p")
        assert await frames_for(keeper, 1.5) == []
