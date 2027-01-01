"""The live team board -- packet 081 (I3-05, spec 065 section a).

The `team-board:{team_id}` topic, the fan-out of task events to it, `task.left_board` for team
changes and project-link moves, the screen before the queue and the access watcher. AT-62 (team),
AT-83 (team board subscription), AT-84 (create, edit and move), AT-86 (team board departure),
AT-92 (team part), AT-100 (team run), AT-104 and AT-107 (team board part). AC-17, AC-18, AC-27
rules 7, 8, 10, 12 and 14, AC-29 rule 2, RT-01 and RT-02 (team board).

Fixture: the owner and the contributor are members of Platform. Platform has a team grant to
Research pipeline. Private budget is restricted to the owner. The admin is a member of no team
and reads every team board by its role. Legacy is retired.
"""

from __future__ import annotations

import asyncio
import json
import time
import uuid
from collections.abc import AsyncIterator
from typing import Any

import pytest
from fastapi import FastAPI
from sqlalchemy import text

from access_support import World, run
from admin_support import DATA, LEGACY, PLATFORM, send
from detail_support import FINANCE, new_task, patch_task
from handoff_hold_support import HeldHandOff, queued_kinds
from link_support import link
from live_support import live_client, registry_of, until
from pm.live import team_screen as team_screen_module
from pm.live.set_checks import permitted_many
from subscription_support import (
    INTRANET,
    PRIVATE,
    RESEARCH,
    clean,
    closed,
    denied,
    frames_for,
    next_frame,
    running,
    subscribe,
    subscribed,
    token_of,
)
from task_support import create_task, move, reorder

RT01_SECONDS = 2.0  # C (RT-01): about 1 second. The bound leaves room for a loaded host


def team(team_id: uuid.UUID) -> str:
    return f"team-board:{team_id}"


def column(sub: str, status: str, change: str) -> dict[str, Any]:
    return {"type": "column.changed", "sub": sub, "column": status, "change": change}


def left(sub: str, task_id: str) -> dict[str, Any]:
    return {"type": "task.left_board", "sub": sub, "task_id": task_id}


def without(frames: list[dict[str, Any]], frame_type: str) -> list[dict[str, Any]]:
    return [item for item in frames if item["type"] != frame_type]


@pytest.fixture
async def url(app: FastAPI) -> AsyncIterator[str]:
    async with running(app) as found:
        yield found


# AT-83 (AC-18, AC-27 rule 2): a Contributor member and an administrator subscribe. A viewer
# member, a non-member and a missing team get the missing-record answer
async def test_at83_team_board_subscription(app: FastAPI, world: World, url: str) -> None:
    contributor = await token_of(world, app, "contributor")
    viewer = await token_of(world, app, "viewer")
    admin = await token_of(world, app, "admin")
    async with live_client(url, contributor) as client:
        await subscribed(client, "p", team(PLATFORM))
        assert await subscribe(client, "d", team(DATA)) == denied("d")  # not a member
        assert await subscribe(client, "l", team(LEGACY)) == denied("l")  # DEC-32.1: retired
        assert await subscribe(client, "m", team(uuid.uuid7())) == denied("m")
    async with live_client(url, viewer) as client:  # AT-41: a viewer member of Data
        assert await subscribe(client, "d", team(DATA)) == denied("d")
    async with live_client(url, admin) as client:
        await subscribed(client, "l", team(LEGACY))  # DEC-32.1: an administrator, retired team


# AT-84 (create, edit and move cases), AT-62 (team), RT-01: a change through the project board
# reaches the team board live, with identifiers only (AT-104)
async def test_at84_create_edit_move(app: FastAPI, world: World, url: str) -> None:
    owner = await world.browser(app, "owner")
    token = await token_of(world, app, "contributor")
    async with live_client(url, token) as client:
        await subscribed(client, "t", team(PLATFORM))
        started = time.monotonic()
        result = await create_task(owner, PLATFORM, INTRANET, "Live team")
        card = result.json()
        created = await next_frame(client)
        assert time.monotonic() - started < RT01_SECONDS
        assert (await patch_task(owner, card["id"], {"title": "Edited"})).status == 200
        edited = await next_frame(client)
        assert (await move(owner, card, "in_progress")).status == 200
        moved = [await next_frame(client), await next_frame(client)]
    assert created == column("t", "todo", "created")
    assert edited == column("t", "todo", "detail")
    assert moved == [column("t", "todo", "workflow"), column("t", "in_progress", "workflow")]
    assert clean([created, edited, *moved])


# AT-84 and AT-100 (team run), AC-27 rules 6, 7 and 14: a member without access to the
# restricted project watches the team board. The session runs twice: in the second run, another
# user makes 50 changes to three tasks of that project, in one column. The watcher disconnects
# and reconnects in both runs. It receives the same frames in both runs. A granted watcher gets a
# frame for each change
@pytest.mark.parametrize("changes", [0, 50])
async def test_at100_team_run(app: FastAPI, world: World, url: str, changes: int) -> None:
    owner = await world.browser(app, "owner")
    hidden = [await new_task(owner, PLATFORM, PRIVATE, f"Hidden {n}") for n in range(3)]
    contributor = await token_of(world, app, "contributor")
    owner_token = await token_of(world, app, "owner")
    async with live_client(url, owner_token) as other:
        await subscribed(other, "o", team(PLATFORM))
        async with live_client(url, contributor) as client:
            await subscribed(client, "t", team(PLATFORM))
            # Three hidden tasks of one column in turn, so the 50 changes do not merge in the queue
            for n in range(changes):
                body = {"title": f"Changed {n}"}
                target, revision = hidden[n % 3]["id"], n // 3 + 1
                assert (await patch_task(owner, target, body, if_match=revision)).status == 200
            first = await frames_for(client, 1.0)
        async with live_client(url, contributor) as client:  # the reconnect
            await subscribed(client, "t", team(PLATFORM))
            assert (await create_task(owner, PLATFORM, INTRANET, "Shown")).status == 201
            second = await frames_for(client, 1.5)
        seen = await frames_for(other, 1.0)
    assert first == []
    assert second == [column("t", "todo", "created")]
    assert clean(second)
    # Identical queued frames can merge (spec 025 section d), so the owner gets 1 to 51 frames
    assert seen[-1] == column("o", "todo", "created")
    assert len(seen) >= (2 if changes else 1)


# AC-27 rule 8 (AT-86): an operational task event goes only to members and administrators. A
# member who leaves the team gets no later frame of its operational work
async def test_operational_task_recipients(app: FastAPI, world: World, url: str) -> None:
    owner = await world.browser(app, "owner")
    contributor = await token_of(world, app, "contributor")
    admin_token = await token_of(world, app, "admin")
    async with live_client(url, contributor) as client, live_client(url, admin_token) as other:
        await subscribed(client, "p", team(PLATFORM))
        await subscribed(other, "p", team(PLATFORM))
        assert (await create_task(owner, PLATFORM, None, "Operational")).status == 201
        assert await next_frame(client) == column("p", "todo", "created")
        assert await next_frame(other) == column("p", "todo", "created")
        await _leave_platform(app, world)
        assert await next_frame(client) == closed("p")
        assert (await create_task(owner, PLATFORM, None, "Later")).status == 201
        assert without(await frames_for(client, 1.0), "view.refetch") == []
        assert without(await frames_for(other, 1.0), "view.refetch") == [
            column("p", "todo", "created")
        ]


# AT-86 (team board departure, AC-27 rule 12): a team change sends task.left_board on the old
# team board and column.changed on the new one. The frame names only the task
async def test_at86_team_change_departure(app: FastAPI, world: World, url: str) -> None:
    owner = await world.browser(app, "owner")
    admin = await world.browser(app, "admin")
    card = await new_task(owner, PLATFORM, INTRANET, "Moving")
    contributor = await token_of(world, app, "contributor")
    admin_token = await token_of(world, app, "admin")
    async with live_client(url, contributor) as client, live_client(url, admin_token) as other:
        await subscribed(client, "p", team(PLATFORM))
        await subscribed(other, "p", team(PLATFORM))
        await subscribed(other, "d", team(DATA))
        assert (await patch_task(admin, card["id"], {"team_id": str(DATA)})).status == 200
        frames = without(await frames_for(client, 1.5), "view.refetch")
        both = without(await frames_for(other, 0.5), "view.refetch")
    assert frames == [left("p", card["id"])]
    assert both == [left("p", card["id"]), column("d", "todo", "scope")]


# AC-27 rule 12, AT-86: a team change of a task that the watcher reads in neither scope. The
# contributor has no grant to Private budget, so its Platform board gets no task.left_board. The
# administrator on the same board gets the departure, so the event did reach the hub
async def test_team_change_unreadable_task_no_departure(
    app: FastAPI, world: World, url: str
) -> None:
    owner = await world.browser(app, "owner")
    admin = await world.browser(app, "admin")
    card = await new_task(owner, PLATFORM, PRIVATE, "Hidden moving")
    contributor = await token_of(world, app, "contributor")
    admin_token = await token_of(world, app, "admin")
    async with live_client(url, contributor) as client, live_client(url, admin_token) as other:
        await subscribed(client, "p", team(PLATFORM))
        await subscribed(other, "p", team(PLATFORM))
        assert (await patch_task(admin, card["id"], {"team_id": str(DATA)})).status == 200
        seen = without(await frames_for(other, 1.5), "view.refetch")
        frames = await frames_for(client, 0.5)
    assert seen == [left("p", card["id"])]
    assert frames == []


# AT-86 (spec 065 section a): an operational task attached to a restricted project leaves the
# team board of a member without a grant. A member who reads the project keeps the card: the
# column reloads, and no task.left_board removes it
async def test_at86_attach_to_restricted_project(app: FastAPI, world: World, url: str) -> None:
    owner = await world.browser(app, "owner")
    card = await new_task(owner, PLATFORM, None, "Operational")
    contributor = await token_of(world, app, "contributor")
    owner_token = await token_of(world, app, "owner")
    async with live_client(url, contributor) as client, live_client(url, owner_token) as other:
        await subscribed(client, "t", team(PLATFORM))
        await subscribed(other, "t", team(PLATFORM))
        assert (await link(owner, card["id"], PRIVATE)).status == 200
        frames = without(await frames_for(client, 1.5), "view.refetch")
        kept = without(await frames_for(other, 0.5), "view.refetch")
    assert frames == [left("t", card["id"])]
    assert kept == [column("t", "todo", "scope")]


# AT-86: a project-link move between two projects that the watcher reads keeps the card
async def test_link_between_readable_projects_keeps(app: FastAPI, world: World, url: str) -> None:
    owner = await world.browser(app, "owner")
    card = await new_task(owner, PLATFORM, INTRANET, "Linked")
    token = await token_of(world, app, "contributor")
    async with live_client(url, token) as client:
        await subscribed(client, "t", team(PLATFORM))
        assert (await link(owner, card["id"], RESEARCH)).status == 200
        frames = without(await frames_for(client, 1.5), "view.refetch")
    assert frames == [column("t", "todo", "scope")]


# AC-27 rule 12, AT-86: a project-link move of a task that the watcher reads in neither project.
# Private budget to Finance review: the contributor reads neither, so its team board gets no
# task.left_board and no column reload. The administrator reads both and gets the column reload
async def test_link_between_unreadable_projects_no_departure(
    app: FastAPI, world: World, url: str
) -> None:
    admin = await world.browser(app, "admin")
    card = await new_task(admin, PLATFORM, PRIVATE, "Hidden linked")
    contributor = await token_of(world, app, "contributor")
    admin_token = await token_of(world, app, "admin")
    async with live_client(url, contributor) as client, live_client(url, admin_token) as other:
        await subscribed(client, "t", team(PLATFORM))
        await subscribed(other, "t", team(PLATFORM))
        assert (await link(admin, card["id"], FINANCE)).status == 200
        seen = without(await frames_for(other, 1.5), "view.refetch")
        frames = await frames_for(client, 0.5)
    assert seen == [column("t", "todo", "scope")]
    assert frames == []


# AC-27 rule 12, AT-86: a project-link move into a project that the watcher reads, from one that
# it cannot read. Private budget to Intranet refresh: the card arrives with the column reload. The
# old scope is not readable and the task stays on the board, so no task.left_board goes out
async def test_link_from_unreadable_to_readable_arrives(
    app: FastAPI, world: World, url: str
) -> None:
    owner = await world.browser(app, "owner")
    card = await new_task(owner, PLATFORM, PRIVATE, "Arriving")
    token = await token_of(world, app, "contributor")
    async with live_client(url, token) as client:
        await subscribed(client, "t", team(PLATFORM))
        assert (await link(owner, card["id"], INTRANET)).status == 200
        frames = without(await frames_for(client, 1.5), "view.refetch")
    assert frames == [column("t", "todo", "scope")]


# AT-92 (team part), AT-104: a reorder on the team board names the column and `order` only. A
# member without access gets nothing when another user inserts hidden cards, reorders them and
# moves them to the top and the bottom of the column
async def test_at92_team_reorder(app: FastAPI, world: World, url: str) -> None:
    owner = await world.browser(app, "owner")
    hidden = [await new_task(owner, PLATFORM, PRIVATE, f"Hidden {n}") for n in range(2)]
    shown = [await new_task(owner, PLATFORM, INTRANET, f"Shown {n}") for n in range(2)]
    token = await token_of(world, app, "contributor")
    async with live_client(url, token) as client:
        await subscribed(client, "t", team(PLATFORM))
        assert (await create_task(owner, PLATFORM, PRIVATE, "Hidden new")).status == 201
        assert (await reorder(owner, hidden[1]["id"], board="team", to="top")).status == 200
        assert (await reorder(owner, hidden[0]["id"], board="team", to="bottom")).status == 200
        after = {"after_id": shown[0]["id"]}  # below a readable card
        assert (await reorder(owner, hidden[1]["id"], board="team", **after)).status == 200
        hidden_frames = await frames_for(client, 1.5)
        assert (await reorder(owner, shown[1]["id"], board="team", to="top")).status == 200
        frames = await frames_for(client, 1.5)
    assert hidden_frames == []
    assert frames == [column("t", "todo", "order")]


# AC-27 rules 18 and 20: a membership removal closes the team board subscription. The
# administrator, who passes the rule without membership, keeps it
async def test_membership_removal_closes_team_board(app: FastAPI, world: World, url: str) -> None:
    admin = await world.browser(app, "admin")
    contributor = await token_of(world, app, "contributor")
    admin_token = await token_of(world, app, "admin")
    async with live_client(url, contributor) as client, live_client(url, admin_token) as other:
        await subscribed(client, "t", team(PLATFORM))
        await subscribed(other, "t", team(PLATFORM))
        await _leave_platform(app, world)
        assert await next_frame(client) == closed("t")
        assert (await create_task(admin, PLATFORM, INTRANET, "Still live")).status == 201
        frames = without(await frames_for(other, 2.0), "view.refetch")
    assert frames == [column("t", "todo", "created")]


async def _join_data(app: FastAPI, world: World) -> None:
    """The admin adds the contributor to Data, so it keeps a team board after it leaves
    Platform, and with it the grant to Research pipeline."""
    admin = await world.browser(app, "admin")
    body = {"user_id": str(world.users["contributor"])}
    assert (await send(admin, "POST", f"/api/v1/teams/{DATA}/memberships", body)).status == 201


async def _research_on_data(app: FastAPI, world: World) -> dict[str, Any]:
    await _join_data(app, world)
    admin = await world.browser(app, "admin")
    return await new_task(admin, DATA, RESEARCH, "Research work")


async def _leave_platform(app: FastAPI, world: World) -> None:
    admin = await world.browser(app, "admin")
    path = f"/api/v1/teams/{PLATFORM}/memberships/{world.users['contributor']}"
    assert (await send(admin, "DELETE", path)).status == 204


# AT-107 (team board part), AC-29 rule 2: the contributor loses Research pipeline (the Platform
# grant) but keeps the Data board, which holds a Research task. The subscription of each tab gets
# view.refetch, which names only the view, and stays open
async def test_at107_lost_project_refetches(app: FastAPI, world: World, url: str) -> None:
    await _research_on_data(app, world)
    admin = await world.browser(app, "admin")
    token = await token_of(world, app, "contributor")
    async with live_client(url, token) as client, live_client(url, token) as tab:
        await subscribed(client, "d", team(DATA))
        await subscribed(tab, "x", team(DATA))  # a second tab of the same user
        await _leave_platform(app, world)
        assert await next_frame(client) == {"type": "view.refetch", "sub": "d"}
        assert await next_frame(tab) == {"type": "view.refetch", "sub": "x"}
        assert (await create_task(admin, DATA, INTRANET, "After")).status == 201
        assert await next_frame(client) == column("d", "todo", "created")


# AC-29 rule 2: a purge control goes only to an affected view. The Data board without a Research
# task gets no view.refetch
async def test_unaffected_team_board_no_refetch(app: FastAPI, world: World, url: str) -> None:
    await _join_data(app, world)
    token = await token_of(world, app, "contributor")
    async with live_client(url, token) as client:
        await subscribed(client, "d", team(DATA))
        await _leave_platform(app, world)
        assert await frames_for(client, 2.0) == []


# Spec 065 section a ("A revocation between enqueue and hand-off drops the frame"): the screen
# passes a frame, then a revocation commits before the hand-off. The hand-off checks it again
# under the row lock (DEC-29.3), so the frame never leaves. Packet 164 (AT-107): the hand-off is
# held until both the screened frame and the watcher refetch of the membership removal are
# queued. The denied frame supersedes the board, so both go and exactly one refetch leaves
async def test_revocation_after_screen_drops_frame(
    app: FastAPI, world: World, url: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    card = await _research_on_data(app, world)
    admin = await world.browser(app, "admin")
    token = await token_of(world, app, "contributor")
    screened, release = asyncio.Event(), asyncio.Event()

    async def barrier(*args: Any) -> list[bool]:
        """The first screen passes, then holds the hub until the revocation has committed."""
        result = await permitted_many(*args)
        if not screened.is_set():
            screened.set()
            await release.wait()
        return result

    monkeypatch.setattr(team_screen_module, "permitted_many", barrier)
    hold = HeldHandOff(monkeypatch)
    async with live_client(url, token) as client:
        await subscribed(client, "d", team(DATA))
        (connection,) = registry_of(app).connections()
        hold.armed = True
        assert (await patch_task(admin, card["id"], {"title": "Screened"})).status == 200
        await asyncio.wait_for(screened.wait(), 10)
        await _leave_platform(app, world)  # commits after the screen, before the queue
        release.set()
        await until(lambda: queued_kinds(connection) == {"screened", "watcher refetch"})
        hold.release()
        frames = await frames_for(client, 2.0)
    assert frames == [{"type": "view.refetch", "sub": "d"}]


# AC-27 rule 14 (spec 065 section a, "a hidden burst that crosses the queue limit"): one
# readable column.changed, once alone and once after 600 events of three hidden tasks. The tasks
# alternate, so the events do not merge in the queue. The recipient gets the same frames in both
# runs. `test_live_team_fold.py::test_held_hidden_burst_gives_one_frame` holds the hand-off too
@pytest.mark.parametrize("burst", [0, 600])
async def test_hidden_burst_same_frames(app: FastAPI, world: World, url: str, burst: int) -> None:
    owner = await world.browser(app, "owner")
    hidden = [(await new_task(owner, PLATFORM, PRIVATE, f"Hidden {n}"))["id"] for n in range(3)]
    token = await token_of(world, app, "contributor")
    stats = app.state.live_registry.stats
    async with live_client(url, token) as client:
        await subscribed(client, "t", team(PLATFORM))
        if burst:
            await _insert_burst(world, hidden, burst)
        assert (await create_task(owner, PLATFORM, INTRANET, "Readable")).status == 201
        frames = await frames_for(client, 2.0)
    assert frames == [column("t", "todo", "created")]
    assert stats.closures["slow_client"] == 0


async def _insert_burst(world: World, task_ids: list[str], count: int) -> None:
    """`count` committed `column.changed` events that cycle over the tasks, in one transaction."""
    payloads = [
        json.dumps(
            {
                "task_id": task_ids[n % len(task_ids)],
                "project_id": str(PRIVATE),
                "team_id": str(PLATFORM),
                "boards": ["project", "team"],
                "column": "todo",
                "change": "detail",
            }
        )
        for n in range(count)
    ]
    statement = (
        "INSERT INTO outbox (id, pos, event_type, payload) SELECT gen_random_uuid(),"
        " nextval('outbox_pos'), 'column.changed', CAST(p AS jsonb)"
        " FROM unnest(CAST(:payloads AS text[])) WITH ORDINALITY AS t(p, n) ORDER BY n"
    )
    await run(world.engine, statement, payloads=payloads)
    async with world.engine.begin() as connection:
        await connection.execute(text("NOTIFY outbox"))


# AC-27 rule 12, AT-86: the departure goes to a watcher who reads the task only in its old scope.
# The contributor has a person grant to Private budget only. The admin links a task of Private
# budget to Finance review, which the contributor cannot read. The project board and the team
# board of the contributor each get `task.left_board`. The admin reads both projects, so its team
# board gets the column reload and no departure (`off_team`)
async def test_departure_to_old_scope_only_watcher(app: FastAPI, world: World, url: str) -> None:
    admin = await world.browser(app, "admin")
    card = await new_task(admin, PLATFORM, PRIVATE, "Leaving")
    await run(
        world.engine,
        "INSERT INTO project_access_grant (id, project_id, user_id, created_by)"
        " VALUES (:id, :p, :u, :by)",
        id=uuid.uuid7(),
        p=PRIVATE,
        u=world.users["contributor"],
        by=world.users["admin"],
    )
    contributor = await token_of(world, app, "contributor")
    admin_token = await token_of(world, app, "admin")
    async with live_client(url, contributor) as client, live_client(url, admin_token) as other:
        await subscribed(client, "p", f"project-board:{PRIVATE}")
        await subscribed(client, "t", team(PLATFORM))
        await subscribed(other, "t", team(PLATFORM))
        assert (await link(admin, card["id"], FINANCE)).status == 200
        frames = without(await frames_for(client, 1.5), "view.refetch")
        kept = without(await frames_for(other, 0.5), "view.refetch")
    assert sorted(frames, key=lambda frame: frame["sub"]) == [
        left("p", card["id"]),
        left("t", card["id"]),
    ]
    assert kept == [column("t", "todo", "scope")]


# AC-27 rule 20 (and rule 18): after a team retirement, `AccessWatcher` checks
# `team.board.read` again. The Contributor member loses the board, so its subscription closes. The
# administrator passes the rule on a retired team (DEC-32.1) and keeps the subscription
async def test_team_retirement_closes_team_board(app: FastAPI, world: World, url: str) -> None:
    admin = await world.browser(app, "admin")
    contributor = await token_of(world, app, "contributor")
    admin_token = await token_of(world, app, "admin")
    async with live_client(url, contributor) as client, live_client(url, admin_token) as other:
        await subscribed(client, "t", team(PLATFORM))
        await subscribed(other, "t", team(PLATFORM))
        assert (await send(admin, "POST", f"/api/v1/teams/{PLATFORM}/retire")).status == 200
        assert await next_frame(client) == closed("t")
        kept = await frames_for(other, 2.0)
    assert closed("t") not in kept
    assert all(frame["type"] == "view.refetch" for frame in kept)
