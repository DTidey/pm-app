"""The DEC-29.4 lock order of every write that locks a board column or a task row -- packet 035.

N-002 (DEC-37.13), Increment 2 evidence. DEC-29.4 (C): `disclosure_revision`, then project
rows, then board columns, then task rows, then other rows, then the outbox lock, and no lock
upgrade. Each test runs one write path on the runtime role and compares the locks that
PostgreSQL reports (`lock_support.LockRecorder`) with the exact list in spec 035. AT-106 parts.
"""

from __future__ import annotations

import uuid
from collections.abc import AsyncIterator, Iterator
from typing import Any

import pytest
from sqlalchemy import Engine, text
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine

from access_support import World
from detail_support import DATA, INTRANET, PLATFORM
from lock_support import (
    ADVISORY,
    LockRecorder,
    Transaction,
    assert_dec_29_4,
    assert_lock_order,
    recording,
)
from pm.live.outbox import OUTBOX_LOCK_KEY
from pm.modules.tasks.assignees import add_assignee, remove_assignee
from pm.modules.tasks.edit import update_task
from pm.modules.tasks.enums import Board, WorkflowState
from pm.modules.tasks.ranks import Column, task_columns
from pm.modules.tasks.reorder import reorder_task
from pm.modules.tasks.schemas import (
    ReorderEdge,
    TaskCreate,
    TaskMove,
    TaskReorder,
    TaskUpdate,
    TaskView,
)
from pm.modules.tasks.service import create_task, move_task

TODO, IN_PROGRESS, DONE = WorkflowState.TODO, WorkflowState.IN_PROGRESS, WorkflowState.DONE
REVISION = "disclosure_revision"
# The one statement with a known step 5 order gap (spec 035, "Questions for David").
ASSIGNMENT_INSERT = "INSERT INTO task_assignment"


@pytest.fixture
def pgrowlocks(owner_engine: Engine) -> Iterator[None]:
    """The contrib extension that the recorder reads row locks with. Dropped after the test."""
    with owner_engine.begin() as connection:
        connection.exec_driver_sql("CREATE EXTENSION IF NOT EXISTS pgrowlocks")
    yield
    with owner_engine.begin() as connection:
        connection.exec_driver_sql("DROP EXTENSION IF EXISTS pgrowlocks")


@pytest.fixture
async def runtime(identity_urls: tuple[str, str]) -> AsyncIterator[AsyncEngine]:
    """The runtime role, as the API uses it."""
    engine = create_async_engine(identity_urls[1])
    yield engine
    await engine.dispose()


@pytest.fixture
def recorder(
    world: World, runtime: AsyncEngine, owner_engine: Engine, pgrowlocks: None
) -> Iterator[LockRecorder]:
    with recording(owner_engine, runtime) as found:
        yield found


async def _new(
    runtime: AsyncEngine, world: World, title: str, project: uuid.UUID | None = INTRANET
) -> TaskView:
    actor = await world.actor("owner" if project is not None else "admin")
    return await create_task(
        runtime, actor, TaskCreate(title=title, team_id=PLATFORM, project_id=project)
    )


def _columns(project: uuid.UUID | None, team: uuid.UUID, *states: WorkflowState) -> list[Any]:
    """The step 3 locks of these columns, in key order."""
    keys = sorted({column.lock_key for column in task_columns(project, team, set(states))})
    return [(3, ADVISORY, key) for key in keys]


def _only_write(recorder: LockRecorder) -> Transaction:
    (write,) = recorder.writes()
    assert write.end == "commit"
    return write


def _start() -> list[Any]:
    return [(1, REVISION, "row")]


OUTBOX = [(6, ADVISORY, OUTBOX_LOCK_KEY)]


def _check(write: Transaction, expected: list[Any], modes: dict[tuple[str, Any], str]) -> None:
    """The exact lock list, the DEC-29.4 checks and the first mode of the named rows."""
    assert_dec_29_4(write)
    assert write.order() == expected
    for (table, key), mode in modes.items():
        assert write.mode(table, key) == mode, (table, key)


# AC2 (create, project task): revision FOR SHARE, the project FOR SHARE, the To Do column of
# both boards in key order, then the foreign key rows of the new task. No existing task row.
async def test_create_project_task(
    world: World, runtime: AsyncEngine, recorder: LockRecorder
) -> None:
    await _new(runtime, world, "Created")
    owner = world.users["owner"]
    expected = [
        *_start(),
        (2, "project", INTRANET),
        *_columns(INTRANET, PLATFORM, TODO),
        (5, "team", PLATFORM),
        (5, "user", owner),
        *OUTBOX,
    ]
    modes = {
        (REVISION, "row"): "For Share",
        ("project", INTRANET): "For Share",
        ("team", PLATFORM): "For Key Share",
    }
    _check(_only_write(recorder), expected, modes)


# AC2 (create, operational task): no project row, the To Do column of the team board only
async def test_create_operational_task(
    world: World, runtime: AsyncEngine, recorder: LockRecorder
) -> None:
    await _new(runtime, world, "Operational", project=None)
    expected = [
        *_start(),
        *_columns(None, PLATFORM, TODO),
        (5, "team", PLATFORM),
        (5, "user", world.users["admin"]),
        *OUTBOX,
    ]
    _check(_only_write(recorder), expected, {(REVISION, "row"): "For Share"})


async def _move(
    runtime: AsyncEngine, world: World, task: Any, status: WorkflowState, revision: int = 1
) -> Any:
    body = TaskMove(status=status, expected_workflow_revision=revision, expected_scope_revision=1)
    return await move_task(runtime, await world.actor("owner"), task.id, body)


# AC2 (move): the columns of the old and the new state on both boards, in key order, before the
# task row FOR NO KEY UPDATE. The later UPDATE takes no new lock: no upgrade.
async def test_move(world: World, runtime: AsyncEngine, recorder: LockRecorder) -> None:
    created = await _new(runtime, world, "Moved")
    recorder.clear()
    await _move(runtime, world, created, IN_PROGRESS)
    expected = [
        *_start(),
        (2, "project", INTRANET),
        *_columns(INTRANET, PLATFORM, TODO, IN_PROGRESS),
        (4, "task", created.id),
        (5, "user", world.users["owner"]),
        *OUTBOX,
    ]
    assert len(_columns(INTRANET, PLATFORM, TODO, IN_PROGRESS)) == 4
    _check(_only_write(recorder), expected, {("task", created.id): "For No Key Update"})


# AC2 (move out of Done, packet 023): the team row FOR SHARE comes after the task row (step 5)
async def test_move_out_of_done(world: World, runtime: AsyncEngine, recorder: LockRecorder) -> None:
    created = await _new(runtime, world, "Reopened")
    done = await _move(runtime, world, created, DONE)
    recorder.clear()
    await _move(runtime, world, created, TODO, done.workflow_revision)
    expected = [
        *_start(),
        (2, "project", INTRANET),
        *_columns(INTRANET, PLATFORM, TODO, DONE),
        (4, "task", created.id),
        (5, "team", PLATFORM),
        (5, "user", world.users["owner"]),
        *OUTBOX,
    ]
    _check(_only_write(recorder), expected, {("team", PLATFORM): "For Share"})


async def _reorder(runtime: AsyncEngine, world: World, task: Any, board: Board) -> None:
    body = TaskReorder(board=board, column=TODO, to=ReorderEdge.TOP)
    await reorder_task(runtime, await world.actor("owner"), task.id, body)


# AC2 (reorder, both boards): one column lock, then every task row of the named column in one
# statement with ORDER BY id, FOR NO KEY UPDATE. The rank UPDATE takes no new lock.
@pytest.mark.parametrize("board", [Board.PROJECT, Board.TEAM])
async def test_reorder(
    world: World, runtime: AsyncEngine, recorder: LockRecorder, board: Board
) -> None:
    made = [await _new(runtime, world, title) for title in ("one", "two", "three")]
    recorder.clear()
    await _reorder(runtime, world, made[-1], board)
    scope = INTRANET if board is Board.PROJECT else PLATFORM
    expected = [
        *_start(),
        (2, "project", INTRANET),
        (3, ADVISORY, Column(board, scope, TODO).lock_key),
        *[(4, "task", task.id) for task in sorted(made, key=lambda task: task.id)],
        *OUTBOX,
    ]
    _check(_only_write(recorder), expected, {("task", made[0].id): "For No Key Update"})


# AC2 (text edit): no column lock. The project, then the task row.
async def test_text_edit(world: World, runtime: AsyncEngine, recorder: LockRecorder) -> None:
    created = await _new(runtime, world, "Edited")
    recorder.clear()
    await update_task(runtime, await world.actor("owner"), created.id, 1, TaskUpdate(title="New"))
    expected = [
        *_start(),
        (2, "project", INTRANET),
        (4, "task", created.id),
        (5, "user", world.users["owner"]),
        *OUTBOX,
    ]
    _check(_only_write(recorder), expected, {(REVISION, "row"): "For Share"})


# AC3 (team change, spec 025 section d3): the shared attempt takes only the revision FOR SHARE
# and rolls back. The access change then takes the revision FOR UPDATE first, then the project,
# the four columns of the new team board in key order, and the task row. The increment takes no
# new lock and upgrades nothing.
@pytest.mark.parametrize("project", [INTRANET, None])
async def test_team_change(
    world: World, runtime: AsyncEngine, recorder: LockRecorder, project: uuid.UUID | None
) -> None:
    created = await _new(runtime, world, "Team change", project)
    actor = await world.actor("owner" if project is not None else "admin")
    recorder.clear()
    await update_task(runtime, actor, created.id, 1, TaskUpdate(team_id=DATA))
    shared, change = recorder.writes()
    assert shared.end == "rollback"
    assert shared.order() == _start()
    assert shared.mode(REVISION, "row") == "For Share"
    new_columns = sorted(Column(Board.TEAM, DATA, state).lock_key for state in WorkflowState)
    expected = [
        *_start(),
        *([(2, "project", project)] if project is not None else []),
        *[(3, ADVISORY, key) for key in new_columns],
        (4, "task", created.id),
        (5, "team", DATA),
        (5, "user", actor.user_id),
        *OUTBOX,
    ]
    assert change.end == "commit"
    _check(change, expected, {(REVISION, "row"): "For Update", ("team", DATA): "For Key Share"})


# AC2 (assignee add): no column lock. The project, the task row, then the foreign key rows. The
# INSERT checks two `user` foreign keys in constraint order, not in ID order: the one step 5 gap
# that spec 035 reports. Steps 1 to 4 have no gap.
async def test_assignee_add(world: World, runtime: AsyncEngine, recorder: LockRecorder) -> None:
    created = await _new(runtime, world, "Assigned")
    recorder.clear()
    owner, contributor = world.users["owner"], world.users["contributor"]
    await add_assignee(runtime, await world.actor("owner"), created.id, contributor)
    write = _only_write(recorder)
    expected = [
        *_start(),
        (2, "project", INTRANET),
        (4, "task", created.id),
        *[(5, "user", user_id) for user_id in sorted([owner, contributor])],
        *OUTBOX,
    ]
    assert write.order() == expected
    assert_lock_order(write.order())
    assert write.upgrades == []
    (gap,) = write.unordered
    assert gap.startswith("2 user rows: " + ASSIGNMENT_INSERT), gap


# AC2 (assignee remove): the DELETE locks the assignment row at step 5
async def test_assignee_remove(world: World, runtime: AsyncEngine, recorder: LockRecorder) -> None:
    created = await _new(runtime, world, "Unassigned")
    owner, contributor = world.users["owner"], world.users["contributor"]
    await add_assignee(runtime, await world.actor("owner"), created.id, contributor)
    recorder.clear()
    await remove_assignee(runtime, await world.actor("owner"), created.id, contributor)
    write = _only_write(recorder)
    assert [lock.table for lock in write.locks] == [
        REVISION,
        "project",
        "task",
        "task_assignment",
        "user",
        ADVISORY,
    ]
    assert write.keys(5, "user") == [owner]
    assert write.mode("task", created.id) == "For No Key Update"
    assert_dec_29_4(write)


# ---- AC4: the recorder itself fails on a wrong order, an upgrade and an unordered statement ----


async def _raw(engine: AsyncEngine, *statements: str, **ids: Any) -> None:
    async with engine.begin() as connection:
        for statement in statements:
            await connection.execute(text(statement), ids)


async def _two_tasks(
    world: World, runtime: AsyncEngine, recorder: LockRecorder
) -> tuple[uuid.UUID, uuid.UUID]:
    """Two task rows in ID order. The setup transactions are not part of the record."""
    low, high = sorted([(await _new(runtime, world, "a")).id, (await _new(runtime, world, "b")).id])
    recorder.clear()
    return low, high


@pytest.fixture
def owner_recorder(world: World, owner_engine: Engine, pgrowlocks: None) -> Iterator[LockRecorder]:
    with recording(owner_engine, world.engine) as found:
        yield found


TASK_FOR_UPDATE = "SELECT id FROM task WHERE id = :{name} FOR NO KEY UPDATE"


# AC4 adversarial: a project row after a task row breaks the step order
async def test_recorder_fails_on_project_after_task(
    world: World, runtime: AsyncEngine, owner_recorder: LockRecorder
) -> None:
    low, _high = await _two_tasks(world, runtime, owner_recorder)
    await _raw(
        world.engine,
        TASK_FOR_UPDATE.format(name="low"),
        "SELECT id FROM project WHERE id = :project FOR SHARE",
        low=low,
        project=INTRANET,
    )
    (write,) = owner_recorder.transactions
    assert write.order() == [(4, "task", low), (2, "project", INTRANET)]
    with pytest.raises(AssertionError):
        assert_dec_29_4(write)


# AC4 adversarial: two task rows in falling ID order, and a column lock after a task row
async def test_recorder_fails_on_key_order(
    world: World, runtime: AsyncEngine, owner_recorder: LockRecorder
) -> None:
    low, high = await _two_tasks(world, runtime, owner_recorder)
    column = Column(Board.PROJECT, INTRANET, TODO).lock_key
    await _raw(
        world.engine,
        TASK_FOR_UPDATE.format(name="high"),
        TASK_FOR_UPDATE.format(name="low"),
        low=low,
        high=high,
    )
    await _raw(
        world.engine,
        TASK_FOR_UPDATE.format(name="low"),
        "SELECT pg_advisory_xact_lock(:key)",
        low=low,
        key=column,
    )
    falling, late_column = owner_recorder.transactions
    assert falling.order() == [(4, "task", high), (4, "task", low)]
    assert late_column.order() == [(4, "task", low), (3, ADVISORY, column)]
    for write in (falling, late_column):
        with pytest.raises(AssertionError):
            assert_dec_29_4(write)


# AC4 adversarial: FOR SHARE, then UPDATE of the same row, is an upgrade. This is the upgrade
# that packet 036 avoids for the revision row, and the one DEC-29.4 forbids for a task row.
@pytest.mark.parametrize(
    ("first", "then"),
    [
        (
            "SELECT value FROM disclosure_revision FOR SHARE",
            "UPDATE disclosure_revision SET value = value + 1",
        ),
        (
            "SELECT id FROM task WHERE id = :low FOR SHARE",
            "UPDATE task SET title = 'upgraded' WHERE id = :low",
        ),
    ],
)
async def test_recorder_fails_on_upgrade(
    world: World, runtime: AsyncEngine, owner_recorder: LockRecorder, first: str, then: str
) -> None:
    low, _high = await _two_tasks(world, runtime, owner_recorder)
    await _raw(world.engine, first, then, low=low)
    (write,) = owner_recorder.transactions
    assert_lock_order(write.order())  # the order alone is fine
    assert [(old, new) for _table, _key, old, new in write.upgrades] == [
        ("For Share", "No Key Update")
    ]
    with pytest.raises(AssertionError):
        assert_dec_29_4(write)


# AC4 adversarial: one statement that locks two task rows with no ORDER BY id has no fixed order
async def test_recorder_fails_on_unordered_statement(
    world: World, runtime: AsyncEngine, owner_recorder: LockRecorder
) -> None:
    low, high = await _two_tasks(world, runtime, owner_recorder)
    await _raw(
        world.engine,
        "SELECT id FROM task WHERE id IN (:low, :high) FOR NO KEY UPDATE",
        low=low,
        high=high,
    )
    (write,) = owner_recorder.transactions
    assert len(write.unordered) == 1
    with pytest.raises(AssertionError):
        assert_dec_29_4(write)
