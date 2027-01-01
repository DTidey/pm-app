"""The live events, the locks and the timeouts of a project archive and restore -- packet 166 AC8
and AC9 (I4-12b, spec 147 sections e and h).

Decision 8: each write gives one `project.archive_changed` outbox row. The hub resolver finds the
open views of the project by query (`pm.live.project_archive`):
- archive (C, DEC-29.1, AT-62 project archive): `task.left_board` on the project board and the
  team board for each task with a clear own flag, and `task.changed {archive}` on its task page
- restore (spec 147 section h): `column.changed {archive}` on both boards, and `task.changed
  {archive}`
- the project page gets `project.changed {change: archive}`, a Portfolio viewer too (AT-83).
AC-27 rule 7: a team board watcher who cannot read the project gets no frame.

DEC-29.4 (C): the lock order of the one-transaction restore. Decision 15: `Timeouts(lock="2s",
statement="10s")`. No sleeps: holds, lock waits and frames.
"""

from __future__ import annotations

import json
import logging
import uuid
from collections.abc import AsyncIterator
from typing import Any, cast

import pytest
from fastapi import FastAPI
from sqlalchemy import event, text
from sqlalchemy.ext.asyncio import AsyncEngine

import test_lock_order_board as lock_board
from access_support import World, run
from detail_support import DATA, INTRANET, PLATFORM, PRIVATE, new_task
from live_support import live_client
from lock_support import LockRecorder
from pm.live.enums import EventType
from pm.live.fanout import event_frames, safe_event_frames
from pm.live.hub import HubEvent
from pm.live.project_archive import ProjectArchiveResolver, _events
from pm.live.topics import TopicIndex, TopicKind
from pm.modules.projects.archive import change_archive
from pm.modules.tasks.enums import WorkflowState
from project_archive_support import archive_project, project_state, restore_project, task_states
from subscription_support import board, clean, next_frame, running, subscribed, task_topic, token_of
from task_support import insert_task
from test_lock_order_board import (
    KEY_SHARE,
    NO_KEY_UPDATE,
    OUTBOX,
    UPDATE,
    _check,
    _columns,
    _new,
    _only_write,
)

pgrowlocks, runtime, recorder = lock_board.pgrowlocks, lock_board.runtime, lock_board.recorder


@pytest.fixture
async def url(app: FastAPI) -> AsyncIterator[str]:
    async with running(app) as found:
        yield found


def _team(team: uuid.UUID) -> str:
    return f"team-board:{team}"


async def _frames(client: Any, count: int) -> list[dict[str, Any]]:
    return [await next_frame(client) for _ in range(count)]


def _by_sub(frames: list[dict[str, Any]]) -> dict[str, list[dict[str, Any]]]:
    found: dict[str, list[dict[str, Any]]] = {}
    for item in frames:
        found.setdefault(item["sub"], []).append(item)
    return found


async def _page_changes_until_archive(client: Any) -> list[str]:
    """The `change` values of the project page frames up to the `archive` frame. Each one before
    it is a `counts` frame of the expanded board events."""
    changes: list[str] = []
    while True:
        item = await next_frame(client)
        assert item.keys() == {"type", "sub", "project_id", "change"}, item
        changes.append(item["change"])
        if item["change"] == "archive":
            return changes


# AC8 (DEC-29.1, AT-62 project archive, AT-83): a Contributor watches the project board, the team
# board and one task page. A Portfolio viewer watches the project page. The archive gives
# `task.left_board` on both boards for each task with a clear flag, `task.changed {archive}` on
# the task page and `project.changed {archive}` on the project page. No frame holds a title,
# count or revision. The individually archived task leaves no board
async def test_at62_archive_frames(app: FastAPI, world: World, url: str) -> None:
    owner = await world.browser(app, "owner")
    first = await new_task(owner, project=INTRANET, title="First")
    second = await new_task(owner, project=INTRANET, title="Second")
    flagged = await new_task(owner, project=INTRANET, title="Flagged")
    await run(world.engine, "UPDATE task SET archived = true WHERE id = :id", id=flagged["id"])
    async with (
        live_client(url, await token_of(world, app, "contributor")) as contributor,
        live_client(url, await token_of(world, app, "viewer")) as viewer,
    ):
        await subscribed(contributor, "b", board(INTRANET))
        await subscribed(contributor, "t", _team(PLATFORM))
        await subscribed(contributor, "p", task_topic(first["id"]))
        await subscribed(viewer, "v", f"project:{INTRANET}")
        assert (await archive_project(owner, INTRANET, 1)).status == 200
        seen = _by_sub(await _frames(contributor, 5))
        await new_task(owner, project=None, title="Sentinel")
        sentinel = await next_frame(contributor)
        page = await _page_changes_until_archive(viewer)
    left = {"type": "task.left_board"}
    for sub in ("b", "t"):
        assert sorted(item["task_id"] for item in seen[sub]) == sorted([first["id"], second["id"]])
        assert all(item.keys() == {"type", "sub", "task_id"} for item in seen[sub])
        assert all(item.items() >= left.items() for item in seen[sub])
    assert seen["p"] == [
        {"type": "task.changed", "sub": "p", "task_id": first["id"], "change": "archive"}
    ]
    assert (sentinel["sub"], sentinel["type"], sentinel["change"]) == (
        "t",
        "column.changed",
        "created",
    )
    assert set(page[:-1]) <= {"counts"}
    assert clean([*seen["b"], *seen["t"], *seen["p"], sentinel])


# AC8 (spec 147 section h, AT-62 project archive): the restore gives `column.changed {archive}` in
# the column of each returning task on both boards, `task.changed {archive}` on the task page and
# `project.changed {archive}` on the project page
async def test_at62_restore_frames(app: FastAPI, world: World, url: str) -> None:
    owner = await world.browser(app, "owner")
    first = await new_task(owner, project=INTRANET, title="First")
    await run(world.engine, "UPDATE task SET workflow_state = 'blocked' WHERE id = :id",
              id=first["id"])  # fmt: skip
    assert (await archive_project(owner, INTRANET, 1)).status == 200
    async with (
        live_client(url, await token_of(world, app, "contributor")) as contributor,
        live_client(url, await token_of(world, app, "viewer")) as viewer,
    ):
        await subscribed(contributor, "b", board(INTRANET))
        await subscribed(contributor, "t", _team(PLATFORM))
        await subscribed(contributor, "p", task_topic(first["id"]))
        await subscribed(viewer, "v", f"project:{INTRANET}")
        assert (await restore_project(owner, INTRANET, 2)).status == 200
        seen = _by_sub(await _frames(contributor, 3))
        page = await _page_changes_until_archive(viewer)
    column = {"type": "column.changed", "column": "blocked", "change": "archive"}
    assert seen["b"] == [{**column, "sub": "b"}]
    assert seen["t"] == [{**column, "sub": "t"}]
    assert seen["p"] == [
        {"type": "task.changed", "sub": "p", "task_id": first["id"], "change": "archive"}
    ]
    assert set(page[:-1]) <= {"counts"}


# AC8 (AC-27 rule 7): a Platform member who cannot read Private budget watches the team board. The
# archive of Private budget gives the member no frame. The next frame is the sentinel of a task
# that the member reads
async def test_ac27_rule7_unreadable_project_gives_no_team_frame(
    app: FastAPI, world: World, url: str
) -> None:
    owner = await world.browser(app, "owner")
    hidden = await new_task(owner, project=PRIVATE, team=PLATFORM, title="Hidden")
    async with live_client(url, await token_of(world, app, "contributor")) as contributor:
        await subscribed(contributor, "t", _team(PLATFORM))
        assert (await archive_project(owner, PRIVATE, 1)).status == 200
        await new_task(owner, project=None, title="Sentinel")
        frame = await next_frame(contributor)
    assert (frame["type"], frame["change"]) == ("column.changed", "created")
    assert hidden["id"] not in str(frame)


# AC8 (Decision 8): with no open view, the resolver runs no query. With a watched board it runs one
# query for the row
async def test_resolver_queries_only_for_open_views(app: FastAPI, world: World, url: str) -> None:
    owner = await world.browser(app, "owner")
    await new_task(owner, project=INTRANET, title="First")
    resolver = app.state.live_registry.project_archive
    async with live_client(url, await token_of(world, app, "viewer")) as viewer:
        await subscribed(viewer, "v", f"project:{INTRANET}")
        assert (await archive_project(owner, INTRANET, 1)).status == 200
        assert (await next_frame(viewer))["change"] in {"archive", "counts"}
    assert resolver.queries == 0
    async with live_client(url, await token_of(world, app, "contributor")) as contributor:
        await subscribed(contributor, "b", board(INTRANET))
        assert (await restore_project(owner, INTRANET, 2)).status == 200
        assert (await next_frame(contributor))["type"] == "column.changed"
    assert resolver.queries == 1


# AC8 adversarial: the expansion of one row. A task with its own flag gets no board event, only
# its task page event. A task page that is not open gets no event. The board events reach both
# boards and map to the project page counts
def test_adversarial_expansion_of_one_row() -> None:
    shown, flagged = uuid.uuid7(), uuid.uuid7()
    rows = [
        _Row(shown, PLATFORM, "todo", archived=False),
        _Row(flagged, PLATFORM, "done", archived=True),
    ]
    event_id = uuid.uuid7()
    archived = _events(event_id, INTRANET, True, rows, {flagged})
    assert [(item.event_type, item.payload["task_id"]) for item in archived] == [
        ("task.left_board", str(shown)),
        ("task.changed", str(flagged)),
    ]
    restored = _events(event_id, INTRANET, False, rows, set())
    assert [item.event_type for item in restored] == ["column.changed"]
    assert restored[0].payload["column"] == "todo"
    frames = event_frames(restored[0].event_type, restored[0].payload)
    kinds = {item.topic.kind for item in frames}
    assert kinds == {TopicKind.PROJECT_BOARD, TopicKind.TEAM_BOARD, TopicKind.PROJECT}


# AC8 adversarial: a row with a flag that is not a boolean is admissible (its keys are allowed),
# but the fan-out drops it. A row with an extra key is not admissible. The resolver skips the
# bad row before any query. An event of another type is not expanded
async def test_adversarial_bad_archive_row() -> None:
    payload = {"project_id": str(INTRANET), "archived": "yes"}
    assert safe_event_frames("e", EventType.PROJECT_ARCHIVE_CHANGED, payload) == []
    extra = {"project_id": str(INTRANET), "archived": True, "title": "Hidden"}
    assert safe_event_frames("e", EventType.PROJECT_ARCHIVE_CHANGED, extra) == []
    for bad_row in BAD_ROWS.values():  # each gives no frame and raises nothing
        assert safe_event_frames("e", EventType.PROJECT_ARCHIVE_CHANGED, bad_row) == []
    page = event_frames(EventType.PROJECT_ARCHIVE_CHANGED, {**payload, "archived": True})
    assert [item.topic.kind for item in page] == [TopicKind.PROJECT]
    assert '"change":"archive"' in page[0].render("s").replace(" ", "")
    resolver = ProjectArchiveResolver(cast(AsyncEngine, None), TopicIndex())
    other = HubEvent(uuid.uuid7(), EventType.TASK_CHANGED.value, {})
    row = HubEvent(uuid.uuid7(), EventType.PROJECT_ARCHIVE_CHANGED.value, payload)
    await resolver.prepare([other, row])  # the flag is not a boolean: no query, no expansion
    assert resolver.expand(other) == [other]
    assert resolver.expand(row) == [row]
    assert resolver.queries == 0


BAD_ROWS: dict[str, dict[str, Any]] = {
    "archived-not-boolean": {"project_id": str(INTRANET), "archived": "no"},
    "project-id-malformed": {"project_id": "not-a-uuid", "archived": True},
    "project-id-not-text": {"project_id": 7, "archived": True},
    "archived-missing": {"project_id": str(INTRANET)},
}


# AC8 adversarial (AC-27 rule 18): with an open team board of the project, one outbox read holds
# a row with a non-boolean flag, a malformed project ID, a project ID that is not text and a row
# with a missing key, then a valid archive row. Each bad row expands to nothing with one log line
# that holds no payload value, the hook does not raise, and the valid row still expands. Through
# the hub, the same rows in one commit give the watcher the departure frame of the valid row
async def test_adversarial_bad_rows_beside_a_valid_row(
    app: FastAPI, world: World, url: str, caplog: pytest.LogCaptureFixture
) -> None:
    owner = await world.browser(app, "owner")
    shown = await new_task(owner, project=INTRANET, title="Shown")
    resolver = app.state.live_registry.project_archive
    valid = {"project_id": str(INTRANET), "archived": True}
    async with live_client(url, await token_of(world, app, "contributor")) as contributor:
        await subscribed(contributor, "t", _team(PLATFORM))
        bad = [HubEvent(uuid.uuid7(), EventType.PROJECT_ARCHIVE_CHANGED.value, row)
               for row in BAD_ROWS.values()]  # fmt: skip
        good = HubEvent(uuid.uuid7(), EventType.PROJECT_ARCHIVE_CHANGED.value, valid)
        with caplog.at_level(logging.ERROR, logger="pm.live.project_archive"):
            await resolver.prepare([*bad, good])
        assert all(resolver.expand(item) == [item] for item in bad)
        expanded = resolver.expand(good)
        assert [(e.event_type, e.payload["task_id"]) for e in expanded[1:]] == [
            ("task.left_board", shown["id"])
        ]
        skipped = [r.getMessage() for r in caplog.records if "skipped" in r.getMessage()]
        assert len(skipped) == len(BAD_ROWS)
        assert not any("not-a-uuid" in line or "'no'" in line for line in skipped)
        await run(world.engine, "UPDATE project SET archived = true WHERE id = :p", p=INTRANET)
        async with world.engine.begin() as connection:
            for row in [*BAD_ROWS.values(), valid]:
                await connection.execute(
                    text(
                        "INSERT INTO outbox (id, pos, event_type, payload) VALUES"
                        " (gen_random_uuid(), nextval('outbox_pos'), 'project.archive_changed',"
                        " CAST(:payload AS jsonb))"
                    ),
                    {"payload": json.dumps(row)},
                )
        frame = await next_frame(contributor)
    assert frame == {"type": "task.left_board", "sub": "t", "task_id": shown["id"]}


class _Row:
    def __init__(self, task_id: uuid.UUID, team_id: uuid.UUID, state: str, *, archived: bool):
        self.id, self.team_id, self.workflow_state, self.archived = (
            task_id,
            team_id,
            state,
            archived,
        )


# AC9 (Decision 15): `lock_timeout` 2s and `statement_timeout` 10s run before the first lock. With
# the disclosure lock held, each attempt stops at the lock timeout, the helper retries 3 times and
# answers 503. Nothing changes
@pytest.mark.parametrize("verb", ["archive", "restore"])
async def test_timeouts_with_disclosure_lock_held(app: FastAPI, world: World, verb: str) -> None:
    owner = await world.browser(app, "owner")
    await new_task(owner, project=INTRANET)
    if verb == "restore":
        assert (await archive_project(owner, INTRANET, 1)).status == 200
    unchanged = (await project_state(world, INTRANET), await task_states(world, INTRANET))
    statements: list[str] = []

    def before(_conn: Any, _cursor: Any, statement: str, *_: Any) -> None:
        statements.append(" ".join(statement.split()))

    send = archive_project if verb == "archive" else restore_project
    event.listen(app.state.engine.sync_engine, "before_cursor_execute", before)
    try:
        async with world.engine.begin() as holder:
            await holder.execute(text("SELECT value FROM disclosure_revision FOR UPDATE"))
            result = await send(owner, INTRANET, 1 if verb == "archive" else 2)
    finally:  # a failed request must not leave the listener on the shared engine
        event.remove(app.state.engine.sync_engine, "before_cursor_execute", before)
    assert (result.status, result.json()["type"]) == (503, "write_conflict_retry")
    first_lock = next(n for n, s in enumerate(statements) if "FROM disclosure_revision FOR" in s)
    assert statements[first_lock - 2 : first_lock] == [
        "SET LOCAL lock_timeout = '2s'",
        "SET LOCAL statement_timeout = '10s'",
    ]
    assert "FOR UPDATE" in statements[first_lock]
    assert statements.count("SET LOCAL lock_timeout = '2s'") == 4  # 1 + MAX_RETRIES
    assert (await project_state(world, INTRANET), await task_states(world, INTRANET)) == unchanged


# AC9 (DEC-29.4, D-04): an archive takes disclosure_revision FOR UPDATE, the project row FOR NO
# KEY UPDATE, the `user` row of `updated_by` and the outbox. No column and no task row
async def test_project_archive_lock_order(
    world: World, runtime: AsyncEngine, recorder: LockRecorder
) -> None:
    await _new(runtime, world, "Kept")
    recorder.clear()
    await change_archive(runtime, world.users["owner"], INTRANET, 1, archive=True)
    expected = [
        (1, "disclosure_revision", "row", UPDATE),
        (2, "project", INTRANET, NO_KEY_UPDATE),
        (5, "user", world.users["owner"], KEY_SHARE),
        *OUTBOX,
    ]
    _check(_only_write(recorder), expected)


# AC9 (DEC-29.4, Decision 13 A): a restore takes disclosure_revision FOR UPDATE, the project row,
# the columns of both boards in key order, the returning task rows in ID order, the `user` row of
# `updated_by` and the outbox, in one transaction. The returning tasks span two teams and two
# states, so the restore locks four columns: To Do and Blocked of the project board, To Do of the
# Platform board and Blocked of the Data board. The column locks follow the sorted key order
async def test_project_restore_lock_order(
    world: World, runtime: AsyncEngine, recorder: LockRecorder
) -> None:
    made = [(await _new(runtime, world, title)).id for title in ("One", "Two")]
    by = world.users["admin"]
    for title in ("Data blocked", "Data blocked too"):
        made.append(
            await insert_task(
                world.engine, DATA, INTRANET, title=title, state="blocked", created_by=by
            )
        )
    await change_archive(runtime, world.users["owner"], INTRANET, 1, archive=True)
    recorder.clear()
    await change_archive(runtime, world.users["owner"], INTRANET, 2, archive=False)
    columns = {
        *_columns(INTRANET, PLATFORM, WorkflowState.TODO),
        *_columns(INTRANET, DATA, WorkflowState.BLOCKED),
    }
    assert len(columns) == 4  # two project board columns and one column of each team board
    expected = [
        (1, "disclosure_revision", "row", UPDATE),
        (2, "project", INTRANET, NO_KEY_UPDATE),
        *sorted(columns, key=lambda record: record[2]),
        *[(4, "task", task_id, NO_KEY_UPDATE) for task_id in sorted(made)],
        (5, "user", world.users["owner"], KEY_SHARE),
        *OUTBOX,
    ]
    write = _only_write(recorder)
    _check(write, expected)
    taken = [record[2] for record in write.records() if record[0] == 3]
    assert taken == sorted(taken) and len(taken) == len(set(taken)) == 4
