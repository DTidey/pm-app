"""The demo fixture (packet 012): two projects with tasks in all four board columns.

Packet 072 (DEC-50.20 A) adds a third project in the Completed state with three tasks, so the
browser reaches the real 403 of each denied task write (LIF-01, AT-136.1).

`dev-seed` writes it after the access fixture, so the demo starts with data. Each new task also
gets its ACT-01 history: a creation event, and a workflow event when it starts outside To Do.
It is separate from the access fixture, so the packet 008 and 009 expectations do not change.
The rows have fixed UUIDv7 IDs: a rerun changes nothing and takes no display number.

This module writes protected tables directly. It is a reviewed operator exception of the
import-linter contract (POL-01, ARCHITECTURE.md 4.5). Development only.
"""

from __future__ import annotations

import datetime
import uuid
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from sqlalchemy import Column, ColumnElement, func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncConnection

from pm.modules.activity.enums import ActivityAction
from pm.modules.activity.service import created_details, record_task_activity, workflow_details
from pm.modules.projects.enums import LifecycleStatus, Visibility
from pm.modules.projects.models import project, project_access_grant
from pm.modules.tasks.enums import WorkflowState
from pm.modules.tasks.models import task
from pm.modules.tasks.ranks import Board, bottom_rank, lock_columns, task_columns
from pm.modules.tasks.ranks import Column as RankColumn
from pm.operator.access_fixture import PROJECTS, team_id
from pm.operator.locks import lock_existing_rows


def _id(number: int) -> uuid.UUID:
    """A fixed, valid UUIDv7 (version 7, RFC 9562 variant)."""
    return uuid.UUID(f"019ae4c0-0000-7000-8000-{number:012x}")


@dataclass(frozen=True)
class DemoProject:
    id: uuid.UUID
    name: str
    visibility: Visibility
    owner: str
    team_grants: tuple[str, ...] = ()
    status: LifecycleStatus = LifecycleStatus.ACTIVE


@dataclass(frozen=True)
class DemoTask:
    id: uuid.UUID
    project: str
    title: str
    team: str
    state: WorkflowState
    days_in_state: int = 0  # KX-05: a Done task older than 30 days is outside the Done window


_TODO, _DOING = WorkflowState.TODO, WorkflowState.IN_PROGRESS
_BLOCKED, _DONE = WorkflowState.BLOCKED, WorkflowState.DONE
WEBSITE, WAREHOUSE = "Website relaunch", "Data warehouse"
# Packet 072: Completed, so every task write in it gets 403 while the board stays readable.
KIOSK = "Kiosk rollout"

DEMO_PROJECTS = (
    DemoProject(_id(0x401), WEBSITE, Visibility.ORGANISATION, "owner"),
    DemoProject(_id(0x402), WAREHOUSE, Visibility.RESTRICTED, "owner", ("Platform",)),
    DemoProject(
        _id(0x403), KIOSK, Visibility.ORGANISATION, "owner", status=LifecycleStatus.COMPLETED
    ),
)
DEMO_TASKS = (
    DemoTask(_id(0x501), WEBSITE, "Agree the page list", "Platform", _TODO),
    DemoTask(_id(0x502), WEBSITE, "Write the style guide", "Data", _TODO),
    DemoTask(_id(0x503), WEBSITE, "Build the page templates", "Platform", _DOING),
    DemoTask(_id(0x504), WEBSITE, "Migrate the news archive", "Data", _BLOCKED),
    DemoTask(_id(0x505), WEBSITE, "Choose the hosting option", "Platform", _DONE, 2),
    DemoTask(_id(0x506), WEBSITE, "Retire the old banner", "Platform", _DONE, 45),
    DemoTask(_id(0x511), WAREHOUSE, "Map the source tables", "Platform", _TODO),
    DemoTask(_id(0x512), WAREHOUSE, "Load the first extract", "Platform", _DOING),
    DemoTask(_id(0x513), WAREHOUSE, "Fix the date parsing", "Platform", _BLOCKED),
    DemoTask(_id(0x514), WAREHOUSE, "Set up the staging schema", "Platform", _DONE, 5),
    DemoTask(_id(0x521), KIOSK, "Order the floor stands", "Platform", _TODO),
    DemoTask(_id(0x522), KIOSK, "Write the visitor guide", "Platform", _TODO),
    DemoTask(_id(0x523), KIOSK, "Train the front desk", "Platform", _DOING),
)


def demo_project_id(name: str) -> uuid.UUID:
    (found,) = [fixture.id for fixture in DEMO_PROJECTS if fixture.name == name]
    return found


async def _missing(
    connection: AsyncConnection, column: Column[Any], ids: list[uuid.UUID]
) -> set[uuid.UUID]:
    """The fixed IDs that have no row yet."""
    rows = await connection.execute(select(column).where(column.in_(ids)))
    return set(ids) - set(rows.scalars())


async def _seed_projects(
    connection: AsyncConnection, users: Mapping[str, uuid.UUID], actor: uuid.UUID
) -> tuple[int, int]:
    """Return the counts of new projects and new grants."""
    missing = await _missing(connection, project.c.id, [p.id for p in DEMO_PROJECTS])
    grants = 0
    for fixture in DEMO_PROJECTS:
        if fixture.id in missing:
            await connection.execute(
                project.insert().values(
                    id=fixture.id,
                    name=fixture.name,
                    owner_id=users[fixture.owner],
                    visibility=fixture.visibility.value,
                    lifecycle_status=fixture.status.value,
                    created_by=actor,
                    updated_by=actor,
                )
            )
        for index, team in enumerate(fixture.team_grants):
            result = await connection.execute(
                insert(project_access_grant)
                .values(
                    id=_id(0x480 + (fixture.id.int & 0xF) * 0x10 + index),
                    project_id=fixture.id,
                    team_id=team_id(team),
                    created_by=actor,
                )
                .on_conflict_do_nothing()
                .returning(project_access_grant.c.id)
            )
            grants += len(result.all())
    return len(missing), grants


async def lock_fixture_projects(connection: AsyncConnection) -> None:
    """DEC-29.4 step 2: the existing projects of the access fixture and the demo fixture
    FOR KEY SHARE, in ID order, in one statement. The caller takes them before the column locks
    and before any grant, task or activity row that references them (packet 038)."""
    ids = [fixture.id for fixture in PROJECTS] + [fixture.id for fixture in DEMO_PROJECTS]
    await lock_existing_rows(connection, project, ids)


def _columns(fixture: DemoTask) -> list[RankColumn]:
    return task_columns(demo_project_id(fixture.project), team_id(fixture.team), {fixture.state})


async def lock_demo_columns(connection: AsyncConnection) -> None:
    """Step 3 of DEC-29.4: the column locks of every demo task, in key order (packet 038).

    The caller takes them before any task, user or other row lock of its transaction, and
    before seed_demo_fixture(). `dev-seed` takes them right after `disclosure_revision`.
    """
    await lock_columns(connection, [column for t in DEMO_TASKS for column in _columns(t)])


async def _insert_task(connection: AsyncConnection, fixture: DemoTask, actor: uuid.UUID) -> None:
    """At the bottom of its column on both boards, as a create and a Move to do (KX-04).

    The caller already holds the column locks (lock_demo_columns()).
    """
    project_id, team = demo_project_id(fixture.project), team_id(fixture.team)
    columns = _columns(fixture)
    ranks = {column.board: await bottom_rank(connection, column) for column in columns}
    # The row agrees with its seeded history: created at the task.created event, and for a task
    # outside To Do, moved once at the workflow event (workflow_revision 2, updated then).
    moved = fixture.state is not WorkflowState.TODO
    created = func.now() - datetime.timedelta(days=fixture.days_in_state + 1)
    entered = func.now() - datetime.timedelta(days=fixture.days_in_state) if moved else created
    await connection.execute(
        task.insert().values(
            id=fixture.id,
            title=fixture.title,
            team_id=team,
            project_id=project_id,
            workflow_state=fixture.state.value,
            workflow_revision=2 if moved else 1,
            state_entered_at=entered,
            project_board_rank=ranks[Board.PROJECT],
            team_board_rank=ranks[Board.TEAM],
            created_at=created,
            created_by=actor,
            updated_at=entered,
            updated_by=actor,
        )
    )
    await _record_history(connection, fixture, project_id, team, actor, created, entered)


async def _record_history(
    connection: AsyncConnection,
    fixture: DemoTask,
    project_id: uuid.UUID,
    team: uuid.UUID,
    actor: uuid.UUID,
    created: ColumnElement[datetime.datetime],
    entered: ColumnElement[datetime.datetime],
) -> None:
    """ACT-01: the history that a create and a move through the API write."""
    await record_task_activity(
        connection,
        actor_id=actor,
        action=ActivityAction.TASK_CREATED,
        task_id=fixture.id,
        project_id=project_id,
        details=created_details(team, project_id),
        occurred_at=created,
    )
    if fixture.state is WorkflowState.TODO:
        return
    await record_task_activity(
        connection,
        actor_id=actor,
        action=ActivityAction.TASK_WORKFLOW_CHANGED,
        task_id=fixture.id,
        project_id=project_id,
        details=workflow_details(WorkflowState.TODO.value, fixture.state.value),
        occurred_at=entered,
    )


async def seed_demo_fixture(
    connection: AsyncConnection, users: Mapping[str, uuid.UUID], actor: uuid.UUID
) -> tuple[int, int, int]:
    """Write the demo projects and tasks after the access fixture. `actor` is `created_by`.
    The caller holds lock_demo_columns() first (DEC-29.4 step 3).

    Return the counts of new projects, new tasks and new grants (AC-25 rule 20). A rerun
    returns (0, 0, 0) and changes nothing.
    """
    projects, grants = await _seed_projects(connection, users, actor)
    missing = await _missing(connection, task.c.id, [t.id for t in DEMO_TASKS])
    for fixture in DEMO_TASKS:
        if fixture.id in missing:
            await _insert_task(connection, fixture, actor)
    return projects, len(missing), grants
