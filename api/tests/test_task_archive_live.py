"""The disclosure bump, the live events, the locks and the timeouts of a task archive and restore
-- packet 157 AC3, AC8 and AC9 (I4-12a).

AC-25 rule 20 (C): each archive and restore increments the disclosure revision in the same
transaction and writes `access.changed` with the task, the project and the team. DEC-62.15:
`Timeouts(lock="2s", statement="10s")`. DEC-29.1 (C): an archive gives `task.left_board` on the
project board and the team board and `task.changed {archive}`. Spec 147 section h: a restore gives
`column.changed {archive}` on each board where the task returns and `task.changed {archive}`. The
hub maps the project board events to `project.changed {counts}` (packet 153, AT-62 task archive).
DEC-29.4 (C): the lock order. No sleeps: holds and lock waits.
"""

from __future__ import annotations

import uuid
from collections.abc import AsyncIterator
from typing import Any

import pytest
from fastapi import FastAPI
from sqlalchemy import event, text
from sqlalchemy.ext.asyncio import AsyncEngine

import pm.modules.tasks.archive as archive_module
import pm.modules.tasks.service as task_service
import test_lock_order_board as board
from access_support import World, run, value
from archive_support import archive, restore, set_archived
from detail_support import INTRANET, OLD_PILOT, PLATFORM, events, new_task
from link_support import revision
from live_support import live_client
from lock_support import LockRecorder
from outbox_support import highest_pos, outbox_after
from pm.live.checks import permitted, task_teams
from pm.live.enums import EventType
from pm.live.fanout import event_frames
from pm.live.topics import TopicKind
from pm.modules.tasks.archive import change_archive
from pm.modules.tasks.enums import WorkflowState
from subscription_support import next_frame, running, subscribed, token_of
from task_support import NOT_FOUND, insert_task, move, task_row
from test_lock_order_board import (
    KEY_SHARE,
    NO_KEY_UPDATE,
    OUTBOX,
    SHARE,
    UPDATE,
    _check,
    _columns,
    _new,
    _only_write,
)
from test_task_team_access import _hold_after, _ordered

pgrowlocks, runtime, recorder = board.pgrowlocks, board.runtime, board.recorder


@pytest.fixture
async def url(app: FastAPI) -> AsyncIterator[str]:
    async with running(app) as found:
        yield found


def _scope(task: dict[str, Any], kind: str) -> dict[str, Any]:
    return {
        "kind": kind,
        "task_id": task["id"],
        "project_id": task["project"]["id"] if task.get("project") else None,
        "team_id": task["team"]["id"],
    }


def _types_and_payloads(rows: list[dict[str, Any]]) -> list[tuple[str, dict[str, Any]]]:
    return [(row["event_type"], row["payload"]) for row in rows]


# AC3 (AC-25 rule 20, DEC-29.1, AT-62 task archive): an archive bumps once and writes, in order,
# `access.changed`, `task.left_board` on both boards and `task.changed {archive}`
async def test_archive_bump_and_events(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    created = await new_task(owner, project=INTRANET)
    start, pos = await revision(world), await highest_pos(world.engine)
    found = await archive(owner, created["id"], if_match=1)
    assert found.status == 200
    detail = found.json()
    assert await revision(world) == start + 1
    ids = {"task_id": created["id"], "project_id": str(INTRANET), "team_id": str(PLATFORM)}
    assert _types_and_payloads(await outbox_after(world.engine, pos)) == [
        ("access.changed", _scope(detail, "task.archived")),
        ("task.left_board", {**ids, "boards": ["project", "team"]}),
        ("task.changed", {**ids, "change": "archive", "fields": ["archived"]}),
    ]


# AC3 (spec 147 section h, AT-62): a restore with an unarchived project bumps once and writes
# `access.changed`, `column.changed {archive}` on both boards and `task.changed {archive}`
async def test_restore_bump_and_events(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    created = await new_task(owner, project=INTRANET)
    assert (await archive(owner, created["id"], if_match=1)).status == 200
    start, pos = await revision(world), await highest_pos(world.engine)
    detail = (await restore(owner, created["id"], if_match=2)).json()
    assert await revision(world) == start + 1
    ids = {"task_id": created["id"], "project_id": str(INTRANET), "team_id": str(PLATFORM)}
    column = {**ids, "boards": ["project", "team"], "column": "todo", "change": "archive"}
    assert _types_and_payloads(await outbox_after(world.engine, pos)) == [
        ("access.changed", _scope(detail, "task.restored")),
        ("column.changed", column),
        ("task.changed", {**ids, "change": "archive", "fields": ["archived"]}),
    ]


# AC3 (LIF-02, AT-26): a restore inside an archived project enters no board. It changes the
# project counts, so it writes `column.changed {archive}` on the project board alone, for the counts
# frame of the project page. No team board event. The bump and the task page event stay
async def test_restore_inside_archived_project_events(app: FastAPI, world: World) -> None:
    admin = await world.browser(app, "admin")
    task_id = await insert_task(world.engine, PLATFORM, OLD_PILOT, created_by=world.users["admin"])
    await set_archived(world, task_id)
    start, pos = await revision(world), await highest_pos(world.engine)
    assert (await restore(admin, task_id, if_match=1)).status == 200
    assert await revision(world) == start + 1
    rows = await outbox_after(world.engine, pos)
    assert [row["event_type"] for row in rows] == [
        "access.changed",
        "column.changed",
        "task.changed",
    ]
    column = rows[1]["payload"]
    assert (column["boards"], column["project_id"], column["change"]) == (
        ["project"],
        str(OLD_PILOT),
        "archive",
    )


# AC3: an operational restore returns to the team board only
async def test_operational_restore_events(app: FastAPI, world: World) -> None:
    admin = await world.browser(app, "admin")
    created = await new_task(admin, project=None)
    assert (await archive(admin, created["id"], if_match=1)).status == 200
    pos = await highest_pos(world.engine)
    assert (await restore(admin, created["id"], if_match=2)).status == 200
    rows = await outbox_after(world.engine, pos)
    (column,) = [row["payload"] for row in rows if row["event_type"] == "column.changed"]
    assert (column["boards"], column["project_id"]) == (["team"], None)


# AC3 adversarial: a refused request (404, 409, 422) bumps nothing and writes no outbox row
async def test_refusals_write_nothing(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    created = await new_task(owner, project=INTRANET)
    start, pos = await revision(world), await highest_pos(world.engine)
    assert (await archive(owner, created["id"], if_match=9)).status == 409
    assert (await restore(owner, created["id"], if_match=1)).status == 422
    assert (await archive(await world.browser(app, "viewer"), created["id"])).status == 404
    assert await revision(world) == start
    assert await outbox_after(world.engine, pos) == []
    assert len(await events(world.engine, created["id"])) == 1


# AC8 (AT-62 task archive, AC-27 rule 12): the frames of the archive events. The departure from
# the team board passes for a team member: an archived task is on no team board now (D-06). The
# project page gets a counts frame. A Contributor who cannot read the board gets no board frame
async def test_at62_archive_frames_pass(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    created = await new_task(owner, project=INTRANET)
    pos = await highest_pos(world.engine)
    assert (await archive(owner, created["id"], if_match=1)).status == 200
    rows = await outbox_after(world.engine, pos)
    (left,) = [row["payload"] for row in rows if row["event_type"] == "task.left_board"]
    frames = event_frames(EventType.TASK_LEFT_BOARD, left)
    kinds = {item.topic.kind for item in frames}
    assert kinds == {TopicKind.PROJECT_BOARD, TopicKind.TEAM_BOARD, TopicKind.PROJECT}
    checks = [item.check for item in frames]
    async with world.engine.connect() as connection:
        member = await permitted(connection, await world.actor("contributor"), checks)
        stranger = await permitted(connection, await world.actor("stranger"), checks)
    assert member == [True, True, True]
    team = [item.topic.kind is TopicKind.TEAM_BOARD for item in frames]
    assert [ok for ok, on_team in zip(stranger, team, strict=True) if on_team] == [False]


# AC8 (AT-62): a restore's `column.changed {archive}` maps to the project page counts
async def test_at62_restore_counts_frame(app: FastAPI, world: World) -> None:
    task_id = str(uuid.uuid7())
    payload: dict[str, Any] = {
        "task_id": task_id,
        "project_id": str(INTRANET),
        "team_id": str(PLATFORM),
        "boards": ["project", "team"],
        "column": "todo",
        "change": "archive",
    }
    frames = event_frames(EventType.COLUMN_CHANGED, payload)
    (page,) = [item for item in frames if item.topic.kind is TopicKind.PROJECT]
    assert '"change":"counts"' in page.render("p").replace(" ", "")
    assert task_id not in page.render("p")


# AC8 (packet 081 `off_team`, D-06): only a task that a team board shows has a team for the
# departure check: not an archived task, not a task of an archived project
async def test_task_teams_leave_out_archived(app: FastAPI, world: World) -> None:
    by = world.users["admin"]
    shown = await insert_task(world.engine, PLATFORM, INTRANET, created_by=by)
    flagged = await insert_task(world.engine, PLATFORM, INTRANET, created_by=by)
    parent = await insert_task(world.engine, PLATFORM, OLD_PILOT, created_by=by)
    operational = await insert_task(world.engine, PLATFORM, None, created_by=by)
    await set_archived(world, flagged)
    async with world.engine.connect() as connection:
        found = await task_teams(connection, {shown, flagged, parent, operational})
    assert found == {shown: PLATFORM, operational: PLATFORM}


# AC9 (DEC-62.15): `lock_timeout` 2s and `statement_timeout` 10s run before the first lock. With
# the disclosure lock held, each attempt stops at the lock timeout, the helper retries 3 times and
# answers 503. Nothing changes
@pytest.mark.parametrize("verb", ["archive", "restore"])
async def test_timeouts_with_disclosure_lock_held(app: FastAPI, world: World, verb: str) -> None:
    owner = await world.browser(app, "owner")
    created = await new_task(owner, project=INTRANET)
    if verb == "restore":
        assert (await archive(owner, created["id"], if_match=1)).status == 200
    unchanged = await task_row(world.engine, created["id"])
    statements: list[str] = []

    def before(_conn: Any, _cursor: Any, statement: str, *_: Any) -> None:
        statements.append(" ".join(statement.split()))

    send = archive if verb == "archive" else restore
    event.listen(app.state.engine.sync_engine, "before_cursor_execute", before)
    async with world.engine.begin() as holder:
        await holder.execute(text("SELECT value FROM disclosure_revision FOR UPDATE"))
        result = await send(owner, created["id"], 1 if verb == "archive" else 2)
    event.remove(app.state.engine.sync_engine, "before_cursor_execute", before)
    assert (result.status, result.json()["type"]) == (503, "write_conflict_retry")
    first_lock = next(n for n, s in enumerate(statements) if "FROM disclosure_revision FOR" in s)
    assert statements[first_lock - 2 : first_lock] == [
        "SET LOCAL lock_timeout = '2s'",
        "SET LOCAL statement_timeout = '10s'",
    ]
    assert "FOR UPDATE" in statements[first_lock]
    assert statements.count("SET LOCAL lock_timeout = '2s'") == 4  # 1 + MAX_RETRIES
    assert await task_row(world.engine, created["id"]) == unchanged


# AC9 (DEC-29.4): an archive takes disclosure_revision FOR UPDATE, the project FOR SHARE, no
# column (no rank changes), then the task row, the `user` row of `updated_by` and the outbox
async def test_archive_lock_order(
    world: World, runtime: AsyncEngine, recorder: LockRecorder
) -> None:
    created = await _new(runtime, world, "Archived")
    recorder.clear()
    await change_archive(runtime, await world.actor("owner"), created.id, 1, archive=True)
    expected = [
        (1, "disclosure_revision", "row", UPDATE),
        (2, "project", INTRANET, SHARE),
        (4, "task", created.id, NO_KEY_UPDATE),
        (5, "user", world.users["owner"], KEY_SHARE),
        *OUTBOX,
    ]
    _check(_only_write(recorder), expected)


# AC9 (DEC-29.4, AT-95.14): a restore also takes the columns of its state on both boards, in key
# order, before the task row
async def test_restore_lock_order(
    world: World, runtime: AsyncEngine, recorder: LockRecorder
) -> None:
    created = await _new(runtime, world, "Restored")
    owner = await world.actor("owner")
    await change_archive(runtime, owner, created.id, 1, archive=True)
    recorder.clear()
    await change_archive(runtime, owner, created.id, 2, archive=False)
    expected = [
        (1, "disclosure_revision", "row", UPDATE),
        (2, "project", INTRANET, SHARE),
        *_columns(INTRANET, PLATFORM, WorkflowState.TODO),
        (4, "task", created.id, NO_KEY_UPDATE),
        (5, "user", world.users["owner"], KEY_SHARE),
        *OUTBOX,
    ]
    _check(_only_write(recorder), expected)


# AC9 (AC-28, DEC-29.4): an archive against a move of the same task. Archive first: the move waits
# for the disclosure lock, then finds the scope revision changed (409) and changes nothing. Move
# first: the archive waits, then archives the moved task with its scope revision unchanged
@pytest.mark.parametrize("first", ["archive", "move"])
async def test_archive_against_move(
    app: FastAPI, world: World, monkeypatch: pytest.MonkeyPatch, first: str
) -> None:
    owner = await world.browser(app, "owner")
    created = await new_task(owner, project=INTRANET)
    card = {**created, "workflow_revision": 1, "scope_revision": 1}
    if first == "archive":
        hold = _hold_after(monkeypatch, archive_module, "_apply")
        results = await _ordered(
            world, hold, archive(owner, created["id"], 1), move(owner, card, "blocked")
        )
        assert [r.status for r in results] == [200, 409]
        row = await task_row(world.engine, created["id"])
        assert (row["archived"], row["workflow_state"]) == (True, "todo")
    else:
        hold = _hold_after(monkeypatch, task_service, "_apply_move")
        results = await _ordered(
            world, hold, move(owner, card, "blocked"), archive(owner, created["id"], 1)
        )
        assert [r.status for r in results] == [200, 200]
        row = await task_row(world.engine, created["id"])
        assert (row["archived"], row["workflow_state"]) == (True, "blocked")


# AC9 adversarial: two archives of one task at once. The second waits for the disclosure lock of
# the first, then finds the scope revision changed: one 200 and one 409, one bump and one entry
async def test_two_archives_at_once(
    app: FastAPI, world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    owner = await world.browser(app, "owner")
    contributor = await world.browser(app, "contributor")
    created = await new_task(owner, project=INTRANET)
    start = await revision(world)
    hold = _hold_after(monkeypatch, archive_module, "_apply")
    results = await _ordered(
        world, hold, archive(owner, created["id"], 1), archive(contributor, created["id"], 1)
    )
    assert [r.status for r in results] == [200, 409]
    assert await revision(world) == start + 1
    actions = [e["action"] for e in await events(world.engine, created["id"])]
    assert actions.count("task.archived") == 1


# AC9 adversarial (AC-28): a role downgrade to Portfolio viewer that commits before the request.
# The write re-reads the actor after the disclosure lock. A viewer reads no task, so the answer is
# the 404 of a missing task, and nothing commits
async def test_downgrade_first_denies(app: FastAPI, world: World) -> None:
    contributor = await world.browser(app, "contributor")
    created = await new_task(contributor, project=INTRANET)
    await run(world.engine, "UPDATE \"user\" SET role = 'portfolio_viewer' WHERE id = :u",
              u=world.users["contributor"])  # fmt: skip
    start = await revision(world)
    result = await archive(contributor, created["id"], 1)
    assert (result.status, result.json()) == (404, NOT_FOUND)
    assert await revision(world) == start
    assert (await task_row(world.engine, created["id"]))["archived"] is False


async def _counted(world: World, project: uuid.UUID | None) -> int | None:
    """The tasks of the project that `counted_project_tasks()` counts: no own archive flag."""
    if project is None:
        return None
    return int(
        await value(
            world.engine,
            "SELECT count(*) FROM task WHERE project_id = :p AND NOT archived",
            p=project,
        )
    )


def _counts_frames(rows: list[dict[str, Any]], project: uuid.UUID | None) -> int:
    """The project page counts frames that the hub makes from these outbox rows."""
    found = 0
    for row in rows:
        for item in event_frames(EventType(row["event_type"]), row["payload"]):
            if item.topic.kind is TopicKind.PROJECT and item.topic.id == project:
                found += '"change":"counts"' in item.render("p").replace(" ", "")
    return found


# AC8 (brief item 3, packet 153 counts mapping): every archive and restore that changes the counts
# of `counted_project_tasks()` gives exactly one counts frame to the page of its project. The six
# cases: (archive, restore) x (unarchived project, archived project, no project). A task with no
# project changes no project count and gives no counts frame
@pytest.mark.parametrize("verb", ["archive", "restore"])
@pytest.mark.parametrize("parent", ["open", "archived", "none"])
async def test_every_case_that_changes_counts_sends_a_counts_frame(
    app: FastAPI, world: World, verb: str, parent: str
) -> None:
    admin = await world.browser(app, "admin")
    project = {"open": INTRANET, "archived": INTRANET, "none": None}[parent]
    created = await new_task(admin, project=project)
    if verb == "restore":
        await set_archived(world, created["id"])
    if parent == "archived":
        await run(world.engine, "UPDATE project SET archived = true WHERE id = :p", p=INTRANET)
    before, pos = await _counted(world, project), await highest_pos(world.engine)
    send = archive if verb == "archive" else restore
    assert (await send(admin, created["id"], 1)).status == 200
    after = await _counted(world, project)
    frames = _counts_frames(await outbox_after(world.engine, pos), project)
    assert (after != before) is (project is not None)
    assert frames == (1 if after != before else 0)


# AC8 (brief item 3, AT-62): an open project page of an archived project gets the counts frame
# of a restore and of an archive of one of its tasks, as a live frame with no task data
@pytest.mark.parametrize("verb", ["restore", "archive"])
async def test_archived_project_page_gets_counts(
    app: FastAPI, world: World, url: str, verb: str
) -> None:
    owner = await world.browser(app, "owner")
    created = await new_task(owner, project=INTRANET, title="Counted archive secret")
    if verb == "restore":
        await set_archived(world, created["id"])
    await run(world.engine, "UPDATE project SET archived = true WHERE id = :p", p=INTRANET)
    send = archive if verb == "archive" else restore
    async with live_client(url, await token_of(world, app, "owner")) as client:
        await subscribed(client, "p", f"project:{INTRANET}")
        assert (await send(owner, created["id"], 1)).status == 200
        frame = await next_frame(client)
    assert frame == {
        "type": "project.changed",
        "sub": "p",
        "project_id": str(INTRANET),
        "change": "counts",
    }
