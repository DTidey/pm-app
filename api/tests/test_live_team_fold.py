"""The fold of team board frames -- packet 081 round 2 (spec 065 section a, rounds 6 and 7).

A screened team board frame is a fold candidate. At the ceiling, the next team board frames fold
into one `view.refetch` that keeps the folded changes. The fold is not final: at hand-off, under
the `disclosure_revision` row lock, the writer recomputes it from the changes that are still
authorised. One survivor leaves as its own `column.changed`. Two or more leave as the refetch.

The barrier: the test holds the `disclosure_revision` row FOR UPDATE in its own transaction. The
hand-off of the watcher waits for its FOR SHARE lock, so the queue fills while the hub screens
the events (the screen reads a snapshot and takes no lock). The test inserts the events straight
into the outbox, because a protected write also waits for that lock.
"""

from __future__ import annotations

import asyncio
import json
import uuid
from collections.abc import AsyncIterator
from typing import Any

import pytest
from fastapi import FastAPI
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection

from access_support import World
from admin_support import DATA, PLATFORM, send
from handoff_hold_support import HeldHandOff, queued_kinds
from live_support import live_client, set_absolute_deadline, until
from subscription_support import (
    INTRANET,
    PRIVATE,
    RESEARCH,
    frames_for,
    running,
    subscribed,
    token_of,
)
from task_support import insert_task

BURST = 1000  # about twice the queue limit: past the fold ceiling
HIDDEN_BURST = 1100  # past the fold ceiling of 950, with room


@pytest.fixture
async def url(app: FastAPI) -> AsyncIterator[str]:
    async with running(app) as found:
        yield found


def _payload(task_id: uuid.UUID, project_id: uuid.UUID, team_id: uuid.UUID) -> str:
    return json.dumps(
        {
            "task_id": str(task_id),
            "project_id": str(project_id),
            "team_id": str(team_id),
            "boards": ["project", "team"],
            "column": "todo",
            "change": "detail",
        }
    )


async def _insert_events(connection: AsyncConnection, payloads: list[str]) -> int:
    """Committed `column.changed` events in this order, in one statement. Return the last pos."""
    statement = text(
        "INSERT INTO outbox (id, pos, event_type, payload)"
        " SELECT gen_random_uuid(), nextval('outbox_pos'), 'column.changed', CAST(p AS jsonb)"
        " FROM unnest(CAST(:payloads AS text[])) WITH ORDINALITY AS t(p, n) ORDER BY n"
        " RETURNING pos"
    )
    rows = (await connection.execute(statement, {"payloads": payloads})).scalars().all()
    await connection.execute(text("NOTIFY outbox"))
    return int(max(rows))


async def _queued(app: FastAPI, payloads: list[str], world: World) -> None:
    """Commit the events, then wait until the hub has given them to the subscriptions."""
    async with world.engine.begin() as connection:
        last = await _insert_events(connection, payloads)
    hub = app.state.live_hub
    await until(lambda: hub.cursor is not None and hub.cursor >= last)


async def _hold_revision(world: World) -> tuple[AsyncConnection, Any]:
    """A transaction that holds the disclosure_revision row FOR UPDATE, as an access change."""
    connection = await world.engine.connect()
    transaction = await connection.begin()
    await connection.execute(text("SELECT value FROM disclosure_revision FOR UPDATE"))
    return connection, transaction


async def _leave_platform_held(connection: AsyncConnection, user_id: uuid.UUID) -> None:
    """The membership removal in the held transaction: the contributor loses Research pipeline
    (the Platform grant). The commit ends the barrier."""
    await connection.execute(
        text("DELETE FROM team_membership WHERE team_id = :t AND user_id = :u"),
        {"t": PLATFORM, "u": user_id},
    )
    await connection.execute(text("UPDATE disclosure_revision SET value = value + 1"))
    change = json.dumps(
        {"kind": "membership.removed", "user_id": str(user_id), "team_id": str(PLATFORM)}
    )
    await connection.execute(
        text(
            "INSERT INTO outbox (id, pos, event_type, payload) VALUES"
            " (gen_random_uuid(), nextval('outbox_pos'), 'access.changed', CAST(:p AS jsonb))"
        ),
        {"p": change},
    )
    await connection.execute(text("NOTIFY disclosure_changed"))
    await connection.execute(text("NOTIFY outbox"))


async def _data_member(app: FastAPI, world: World) -> None:
    admin = await world.browser(app, "admin")
    body = {"user_id": str(world.users["contributor"])}
    assert (await send(admin, "POST", f"/api/v1/teams/{DATA}/memberships", body)).status == 201


def _types(frames: list[dict[str, Any]]) -> list[str]:
    return [frame["type"] for frame in frames]


# Spec 065 section a, round 7: "Test (I3-05): a revocation after the fold and before delivery
# gives the same frame as the single change alone". The fold holds changes of two Research tasks
# and one change of a task that stays readable. The revocation commits after the fold and before
# the hand-off. The single change alone gives one `column.changed` of the readable task, then the
# `view.refetch` of the access watcher (AC-29 rule 2). AC-27 rule 14. Packet 164 (AT-107, AC5):
# the hand-off is held until the watcher refetch is queued. In the burst run the fold holds
# denied changes, so the board is superseded: the fold and the watcher refetch go, and exactly
# one refetch leaves. Both runs end in one full board read
@pytest.mark.parametrize("burst", [0, BURST])
async def test_revocation_after_fold_same_as_single_change(
    app: FastAPI, world: World, url: str, burst: int, monkeypatch: pytest.MonkeyPatch
) -> None:
    await _data_member(app, world)
    by = world.users["admin"]
    research = [
        await insert_task(world.engine, DATA, RESEARCH, title=f"R{n}", created_by=by)
        for n in range(3)
    ]
    shown = await insert_task(world.engine, DATA, INTRANET, title="Shown", created_by=by)
    token = await token_of(world, app, "contributor")
    stats = app.state.live_registry.stats
    hold = HeldHandOff(monkeypatch)
    async with live_client(url, token) as client:
        await subscribed(client, "d", f"team-board:{DATA}")
        (watcher,) = app.state.live_registry.connections()
        hold.armed = True
        connection, transaction = await _hold_revision(world)
        try:
            payloads = [_payload(research[n % 3], RESEARCH, DATA) for n in range(burst)]
            await _queued(app, [*payloads, _payload(shown, INTRANET, DATA)], world)
            if burst:
                folds = [item for item in _queue(app) if item.entries is not None]
                # Two Research tasks and Shown. The third Research task merges into its frame
                assert len(folds) == 1 and len(folds[0].entries or []) == 3
            await _leave_platform_held(connection, world.users["contributor"])
            await transaction.commit()
        finally:
            await connection.close()
        await until(lambda: "watcher refetch" in queued_kinds(watcher))
        hold.release()
        frames = await frames_for(client, 3.0)
    refetch = {"type": "view.refetch", "sub": "d"}
    single = {"type": "column.changed", "sub": "d", "column": "todo", "change": "detail"}
    assert frames == ([refetch] if burst else [single, refetch])
    assert stats.closures["slow_client"] == 0


def _queue(app: FastAPI) -> list[Any]:
    (connection,) = app.state.live_registry.connections()
    return list(connection._queue)


# Spec 065 section a, round 6: a readable burst of 1,000 team board frames to one held watcher
# folds. It does not close the connection as a slow client. Two changes stay authorised, so the
# fold leaves as one `view.refetch` after the frames before the ceiling
async def test_readable_burst_folds_into_one_refetch(app: FastAPI, world: World, url: str) -> None:
    by = world.users["admin"]
    tasks = [
        await insert_task(world.engine, PLATFORM, INTRANET, title=f"S{n}", created_by=by)
        for n in range(3)
    ]
    token = await token_of(world, app, "contributor")
    stats = app.state.live_registry.stats
    async with live_client(url, token) as client:
        await subscribed(client, "t", f"team-board:{PLATFORM}")
        connection, transaction = await _hold_revision(world)
        try:
            payloads = [_payload(tasks[n % 3], INTRANET, PLATFORM) for n in range(BURST)]
            await _queued(app, payloads, world)
            await asyncio.sleep(0)
            queued = _queue(app)
            assert len(queued) < BURST  # the fold bounds the queue
            folds = [item for item in queued if item.entries is not None]
            assert len(folds) == 1 and len(folds[0].entries or []) == 2  # the third task merges
        finally:
            await transaction.rollback()
            await connection.close()
        frames = await frames_for(client, 5.0)
    types = _types(frames)
    assert types.count("view.refetch") == 1 and types[-1] == "view.refetch"
    assert set(types[:-1]) == {"column.changed"}
    assert stats.closures["slow_client"] == 0


# AC-27 rule 14 (spec 065 section a, "a hidden burst that crosses the queue limit"): the hand-off
# is held, and 1,100 events of three hidden tasks arrive, then one readable event. The tasks
# alternate, so the events do not merge. Without the screen they cross the queue limit and fold,
# and a `view.refetch` leaves. With the screen, none of them queues: the watcher gets exactly the
# readable `column.changed`, no `view.refetch` and no slow-client closure
async def test_held_hidden_burst_gives_one_frame(app: FastAPI, world: World, url: str) -> None:
    by = world.users["admin"]
    hidden = [
        await insert_task(world.engine, PLATFORM, PRIVATE, title=f"H{n}", created_by=by)
        for n in range(3)
    ]
    shown = await insert_task(world.engine, PLATFORM, INTRANET, title="Shown", created_by=by)
    token = await token_of(world, app, "contributor")
    stats = app.state.live_registry.stats
    async with live_client(url, token) as client:
        await subscribed(client, "t", f"team-board:{PLATFORM}")
        connection, transaction = await _hold_revision(world)
        try:
            payloads = [_payload(hidden[n % 3], PRIVATE, PLATFORM) for n in range(HIDDEN_BURST)]
            await _queued(app, [*payloads, _payload(shown, INTRANET, PLATFORM)], world)
            assert len(_queue(app)) <= 1  # only the readable frame
        finally:
            await transaction.rollback()
            await connection.close()
        frames = await frames_for(client, 3.0)
    assert frames == [{"type": "column.changed", "sub": "t", "column": "todo", "change": "detail"}]
    assert stats.closures["slow_client"] == 0


# The `screened is None` path of the registry (`SCREEN_ROUNDS`): a frame that no screen round
# covered queues with its task check, and the check before send still decides it
async def test_frame_without_screen_round_is_checked(
    app: FastAPI, world: World, url: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    from pm.live import team_screen

    monkeypatch.setattr(team_screen, "SCREEN_ROUNDS", 0)
    by = world.users["admin"]
    hidden = await insert_task(world.engine, PLATFORM, PRIVATE, title="Hidden", created_by=by)
    shown = await insert_task(world.engine, PLATFORM, INTRANET, title="Shown", created_by=by)
    contributor = await token_of(world, app, "contributor")
    async with live_client(url, contributor) as client:
        await subscribed(client, "t", f"team-board:{PLATFORM}")
        payloads = [_payload(hidden, PRIVATE, PLATFORM), _payload(shown, INTRANET, PLATFORM)]
        await _queued(app, payloads, world)
        frames = await frames_for(client, 1.5)
    assert frames == [{"type": "column.changed", "sub": "t", "column": "todo", "change": "detail"}]


# Spec 065 section a (C, SES-01, DEC-45.8): every team board frame passes the session row lock at
# hand-off. The session ends in the database after the frame is queued and before its hand-off.
# The frame never leaves, and the connection closes with `session_ended`
async def test_team_frame_stops_at_session_end(app: FastAPI, world: World, url: str) -> None:
    by = world.users["admin"]
    shown = await insert_task(world.engine, PLATFORM, INTRANET, title="Shown", created_by=by)
    token = await token_of(world, app, "contributor")
    async with live_client(url, token) as client:
        await subscribed(client, "t", f"team-board:{PLATFORM}")
        connection, transaction = await _hold_revision(world)
        try:
            await _queued(app, [_payload(shown, INTRANET, PLATFORM)], world)
            await set_absolute_deadline(world.engine, token, -60)
        finally:
            await transaction.rollback()
            await connection.close()
        frames = await frames_for(client, 3.0)
        await until(lambda: client.close_code is not None)
    assert frames == []
    assert client.close_reason == "session_ended"
