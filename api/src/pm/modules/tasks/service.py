"""Task writes through the policy boundary (POL-01, POL-02): create and the narrow move (CON-01).

Each successful change appends its ACT-01 event in the same transaction (KX-08, CON-01). A
rejected change and a move to the current state write no event.

Packet 026: each successful change also adds its live events (spec 025, section c) to the
collector of the write. A rejected change and a move to the current state add none.

Every write runs in `run_protected_write()` and takes its locks in the DEC-29.4 order:
`disclosure_revision`, the project row, the board columns, then the task row. A move out of Done
then reads the team row FOR SHARE (packet 023). The checks use the fresh actor of that transaction.

Packet 044: a move with a drop position (KX-04, DEC-27) also locks every task row of the
destination column on the drop board, with the moved task, in ID order (`lock_task_rows()`), before
the task row lock of the move. The respace and the repair of that column can write any of them.
"""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import Select, func, select
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine

from pm.auth.models import user
from pm.common.problems import TEAM_RETIRED, ConflictError
from pm.live.enums import Change, EventType
from pm.live.outbox import column_changed, task_changed
from pm.modules.activity.enums import ActivityAction
from pm.modules.activity.service import created_details, record_task_activity, workflow_details
from pm.modules.fields.task_values import (
    ValuePlan,
    check_people,
    lock_definitions,
    plan_values,
    record_value_activity,
    value_timeouts,
)
from pm.modules.notifications.service import notify_assignees
from pm.modules.projects.enums import DISPLAY_PREFIX as PROJECT_PREFIX
from pm.modules.projects.models import project
from pm.modules.tasks.assignment import lock_users, record_assignment
from pm.modules.tasks.enums import DISPLAY_PREFIX, WorkflowState
from pm.modules.tasks.errors import ReorderConflictError, RevisionConflictError
from pm.modules.tasks.models import task, task_assignment
from pm.modules.tasks.placement import authorize_team_board, board_column, plan_placement
from pm.modules.tasks.ranks import (
    Board,
    Column,
    bottom_rank,
    lock_columns,
    lock_task_rows,
    task_columns,
    write_ranks,
)
from pm.modules.tasks.schemas import (
    ProjectRef,
    TaskCard,
    TaskCreate,
    TaskDrop,
    TaskMove,
    TaskView,
    TeamRef,
    UserRef,
)
from pm.modules.teams.models import team
from pm.policy.actions import (
    Action,
    ProjectRecord,
    TaskCreateRecord,
    TaskRecord,
    TeamRecord,
    authorize,
)
from pm.policy.actor import Actor
from pm.policy.errors import ForbiddenError, InvalidReferenceError, NotFoundError
from pm.policy.selectors import (
    eligible_assignees,
    needs_active_assignee,
    visible_tasks,
    visible_teams,
)
from pm.policy.write import LockMode, WriteAuthority, lock_projects, run_protected_write


def card_statement(actor: Actor) -> Select[tuple[object, ...]]:
    """The tasks that the actor can read, with the team name and the project display fields."""
    return (
        visible_tasks(actor)
        .join(team, team.c.id == task.c.team_id)
        .add_columns(
            team.c.name.label("team_name"),
            project.c.display_number.label("project_display_number"),
            project.c.name.label("project_name"),
            project.c.archived.label("project_archived"),  # packet 157 (D-06 labels)
            needs_active_assignee().label("needs_active_assignee"),
        )
    )


def card_from_row(row: Any, assignees: list[UserRef]) -> TaskCard:
    return TaskCard(
        id=row.id,
        display_id=f"{DISPLAY_PREFIX}{row.display_number}",
        title=row.title,
        team=TeamRef(id=row.team_id, name=row.team_name),
        status=row.workflow_state,
        workflow_revision=row.workflow_revision,
        scope_revision=row.scope_revision,
        assignees=assignees,
        needs_active_assignee=row.needs_active_assignee,
    )


async def assignees_of(
    connection: AsyncConnection, task_ids: list[uuid.UUID]
) -> dict[uuid.UUID, list[UserRef]]:
    """Packet 019 (KX-02, TK-03): the assignees of each task, in name order. The caller read the
    tasks through `visible_tasks()`, so only readable tasks are named here."""
    found: dict[uuid.UUID, list[UserRef]] = {task_id: [] for task_id in task_ids}
    if not task_ids:
        return found
    statement = (
        select(task_assignment.c.task_id, user.c.id, user.c.name)
        .join(user, user.c.id == task_assignment.c.user_id)
        .where(task_assignment.c.task_id.in_(task_ids))
        .order_by(user.c.name, user.c.id)
    )
    for row in (await connection.execute(statement)).all():
        found[row.task_id].append(UserRef(id=row.id, name=row.name))
    return found


async def cards_from_rows(connection: AsyncConnection, rows: list[Any]) -> list[TaskCard]:
    """The cards of `card_statement()` rows, with their assignees (one more query)."""
    assignees = await assignees_of(connection, [row.id for row in rows])
    return [card_from_row(row, assignees[row.id]) for row in rows]


async def read_card(connection: AsyncConnection, actor: Actor, task_id: uuid.UUID) -> TaskCard:
    """The card of one task that the actor can read. 404 otherwise."""
    (card,) = await cards_from_rows(connection, [await _read_row(connection, actor, task_id)])
    return card


def _view_from_row(row: Any) -> TaskView:
    project_ref = None
    if row.project_id is not None:
        project_ref = ProjectRef(
            id=row.project_id,
            display_id=f"{PROJECT_PREFIX}{row.project_display_number}",
            name=row.project_name,
        )
    return TaskView(
        id=row.id,
        display_id=f"{DISPLAY_PREFIX}{row.display_number}",
        title=row.title,
        description=row.description,
        team=TeamRef(id=row.team_id, name=row.team_name),
        project=project_ref,
        status=row.workflow_state,
        detail_revision=row.detail_revision,
        workflow_revision=row.workflow_revision,
        scope_revision=row.scope_revision,
    )


async def _read_row(connection: AsyncConnection, actor: Actor, task_id: uuid.UUID) -> Any:
    statement = card_statement(actor).where(task.c.id == task_id)
    row = (await connection.execute(statement)).one_or_none()
    if row is None:
        raise NotFoundError()
    return row


async def _reference_project(
    connection: AsyncConnection, actor: Actor, project_id: uuid.UUID | None
) -> ProjectRecord | None:
    """Lock the project of a new task FOR SHARE. Missing and invisible give one answer."""
    if project_id is None:
        return None
    try:
        locked = await lock_projects(connection, actor, {project_id: LockMode.SHARE})
    except NotFoundError:
        raise InvalidReferenceError() from None
    return locked[project_id]


async def _reference_team(
    connection: AsyncConnection, actor: Actor, team_id: uuid.UUID
) -> TeamRecord:
    """A team that the actor can see and that is not retired. Every other case: one answer."""
    statement = visible_teams(actor).where(team.c.id == team_id)
    row = (await connection.execute(statement)).one_or_none()
    if row is None or row.retired:
        raise InvalidReferenceError()
    return TeamRecord.from_row(row)


async def _check_assignees(connection: AsyncConnection, body: TaskCreate) -> None:
    """Packet 045 (TK-03.P, AC-17): every new assignee is eligible now, under the rule of the
    assignee add. A missing, ineligible or hidden person: one answer, and nothing is written."""
    if not body.assignee_ids:
        return
    eligible = eligible_assignees(body.project_id, body.team_id).where(
        user.c.id.in_(body.assignee_ids)
    )
    found = await connection.scalar(select(func.count()).select_from(eligible.subquery()))
    if found != len(body.assignee_ids):
        raise InvalidReferenceError()


async def _insert_assignees(
    connection: AsyncConnection, actor: Actor, task_id: uuid.UUID, body: TaskCreate
) -> list[uuid.UUID]:
    """Packet 045: the assignment rows, then the activity and the notification of each person, in
    ID order (ACT-01, NT-01). Returns the notified people."""
    people = sorted(body.assignee_ids)
    if not people:
        return []
    rows = [
        {"task_id": task_id, "user_id": person, "created_by": actor.user_id} for person in people
    ]
    await connection.execute(task_assignment.insert(), rows)
    notified = []
    for person in people:
        if await record_assignment(connection, actor, task_id, body.project_id, person):
            notified.append(person)
    return notified


async def _insert_task(
    connection: AsyncConnection, actor: Actor, body: TaskCreate, plan: ValuePlan
) -> uuid.UUID:
    """KX-04 and ARCHITECTURE.md 5.3: the bottom of To Do on every board where the task appears.

    Packet 045: with assignees, the actor and assignee `user` rows are locked at step 5 in ID
    order before the task insert, so no foreign key check of this write takes another one."""
    columns = task_columns(body.project_id, body.team_id, {WorkflowState.TODO})
    await lock_columns(connection, columns)
    ranks = {column.board: await bottom_rank(connection, column) for column in columns}
    if body.assignee_ids:
        await lock_users(connection, {actor.user_id, *body.assignee_ids})
    task_id = uuid.uuid7()
    await connection.execute(
        task.insert().values(
            id=task_id,
            title=body.title,
            description=body.description,
            team_id=body.team_id,
            project_id=body.project_id,
            custom_values=plan.set,  # packet 086 (DEC-52.11): the optional values
            project_board_rank=ranks.get(Board.PROJECT),
            team_board_rank=ranks[Board.TEAM],
            created_by=actor.user_id,
            updated_by=actor.user_id,
        )
    )
    await record_task_activity(
        connection,
        actor_id=actor.user_id,
        action=ActivityAction.TASK_CREATED,
        task_id=task_id,
        project_id=body.project_id,
        details=created_details(body.team_id, body.project_id),
    )
    if plan.changes:
        created = await _read_row(connection, actor, task_id)
        await record_value_activity(connection, actor, created, plan)
    return task_id


async def create_task(engine: AsyncEngine, actor: Actor, body: TaskCreate) -> TaskView:
    """AC-06 (project task) or AC-07 and AC-17 (operational task). New tasks start in To Do.
    Packet 045 (KX-06): the assignees are checked after the create authority and saved in the
    same transaction.

    Packet 086 (DEC-52.11): optional custom field values, checked as in an update against the
    organisation fields and the fields of the chosen project. The definitions are locked FOR
    SHARE after the project and before the board columns."""
    requested = body.custom_values or {}

    async def work(connection: AsyncConnection, authority: WriteAuthority) -> TaskView:
        fresh = authority.actor
        # The role check comes first, so a viewer learns nothing about the references.
        if not fresh.is_contributor:
            raise ForbiddenError()
        locked_project = await _reference_project(connection, fresh, body.project_id)
        team_record = await _reference_team(connection, fresh, body.team_id)
        if not authorize(fresh, Action.TASK_CREATE, TaskCreateRecord(locked_project, team_record)):
            raise ForbiddenError()
        await _check_assignees(connection, body)
        definitions = await lock_definitions(connection, list(requested))
        plan = plan_values(definitions, body.project_id, requested, {})
        await check_people(connection, plan)  # packet 094 (CF-08)
        task_id = await _insert_task(connection, fresh, body, plan)
        notified = await _insert_assignees(connection, fresh, task_id, body)
        row = await _read_row(connection, fresh, task_id)
        column_changed(authority.events, row, WorkflowState.TODO.value, Change.CREATED)
        # Packet 045: the event of each notification, as the assignee add sends it. No detail
        # events: no client holds the page or the card of a task that did not exist.
        for person in notified:
            authority.events.add(
                EventType.NOTIFICATIONS_CHANGED, {"user_id": person, "task_id": task_id}
            )
        return _view_from_row(row)

    timeouts = value_timeouts(body.custom_values)  # packet 110: a value write waits 2 s a lock
    return await run_protected_write(engine, actor.user_id, {}, work, timeouts=timeouts)


async def _lock_task(connection: AsyncConnection, actor: Actor, task_id: uuid.UUID) -> Any:
    statement = (
        visible_tasks(actor).where(task.c.id == task_id).with_for_update(of=task, key_share=True)
    )
    row = (await connection.execute(statement)).one_or_none()
    if row is None:
        raise NotFoundError()
    return row


def _scope(row: Any) -> tuple[Any, ...]:
    return (row.workflow_state, row.project_id, row.team_id)


async def _destination_ranks(
    connection: AsyncConnection,
    actor: Actor,
    row: Any,
    state: WorkflowState,
    drop: tuple[TaskDrop, Column] | None,
) -> dict[Board, str]:
    """KX-04: the bottom of the destination column on every board (Move to, a drop without a
    position, a sorted drop). Packet 044 (DEC-27): a drop places the card at its position on the
    drop board, and at the bottom on the other board. 409 when every named neighbour left."""
    target = drop[1] if drop is not None else None
    ranks = {
        column.board: await bottom_rank(connection, column)
        for column in task_columns(row.project_id, row.team_id, {state})
        if column != target
    }
    if drop is not None:
        placement, target = drop
        plan = await plan_placement(connection, actor, target, row.id, placement)
        if plan is None:
            raise ReorderConflictError(await read_card(connection, actor, row.id))
        # Review round 2: each other row of the respace or the repair is written once here. The
        # move UPDATE writes the moved row once, so no foreign key check runs twice.
        await write_ranks(connection, target, plan.others)
        ranks[target.board] = plan.moved_key
    return ranks


async def _apply_move(
    connection: AsyncConnection,
    actor: Actor,
    row: Any,
    state: WorkflowState,
    drop: tuple[TaskDrop, Column] | None = None,
) -> uuid.UUID:
    """Save only workflow fields (CON-01), with the ranks of `_destination_ranks()`.
    detail_revision and scope_revision stay. Packet 030: change_revision rises (DEC-45.9).
    Returns the ID of the `task.workflow_changed` event (packet 088: the notification event)."""
    ranks = await _destination_ranks(connection, actor, row, state, drop)
    await connection.execute(
        task.update()
        .where(task.c.id == row.id)
        .values(
            workflow_state=state.value,
            workflow_revision=task.c.workflow_revision + 1,
            change_revision=task.c.change_revision + 1,  # DEC-45.9 (packet 030)
            state_entered_at=func.now(),
            updated_at=func.now(),
            updated_by=actor.user_id,
            project_board_rank=ranks.get(Board.PROJECT),
            team_board_rank=ranks[Board.TEAM],
        )
    )
    return await record_task_activity(
        connection,
        actor_id=actor.user_id,
        action=ActivityAction.TASK_WORKFLOW_CHANGED,
        task_id=row.id,
        project_id=row.project_id,
        details=workflow_details(row.workflow_state, state.value),
    )


async def _refuse_retired_reopen(
    connection: AsyncConnection, locked: Any, state: WorkflowState
) -> None:
    """Packet 023 (DEC-43): a task of a retired team does not leave Done. 409 `team_retired`.

    The team row is read FOR SHARE (DEC-29.4 step 5, after the task row). A retirement also holds
    `disclosure_revision` exclusively, so it commits before this write starts or waits for it.
    """
    if locked.workflow_state != WorkflowState.DONE.value or state is WorkflowState.DONE:
        return
    statement = select(team.c.retired).where(team.c.id == locked.team_id).with_for_update(read=True)
    if await connection.scalar(statement):
        raise ConflictError(TEAM_RETIRED)


async def _checked_drop(
    connection: AsyncConnection, actor: Actor, locked: Any, body: TaskMove, target: Column | None
) -> tuple[TaskDrop, Column] | None:
    """Packet 044: the drop and its column, after the move authority passed. A drop in the current
    column is a reorder (422). An operational task is on no project board (409, as the reorder).
    A team board drop also needs the team board (403, as the reorder)."""
    if body.drop is None:
        return None
    if body.status.value == locked.workflow_state:
        raise InvalidReferenceError()
    if target is None:
        raise ReorderConflictError(await read_card(connection, actor, locked.id))
    if body.drop.board is Board.TEAM:
        await authorize_team_board(connection, actor, locked.team_id)
    return body.drop, target


async def move_task(
    engine: AsyncEngine, actor: Actor, task_id: uuid.UUID, body: TaskMove
) -> TaskCard:
    """The narrow workflow move (CON-01, KX-08): any of the four states to any other. Packet 023
    (DEC-43): not out of Done when the responsible team is retired. Packet 044: an optional drop
    position on the board where the drag happened (KX-04, DEC-27)."""
    if body.drop is not None and task_id in (body.drop.before_id, body.drop.after_id):
        raise InvalidReferenceError()  # a card is never its own neighbour (422)

    async def work(connection: AsyncConnection, authority: WriteAuthority) -> TaskCard:
        fresh = authority.actor
        seen = await _read_row(connection, fresh, task_id)  # no lock yet: it names the columns
        projects: dict[uuid.UUID, ProjectRecord] = {}
        if seen.project_id is not None:
            projects = await lock_projects(connection, fresh, {seen.project_id: LockMode.SHARE})
        states = {WorkflowState(seen.workflow_state), body.status}
        await lock_columns(connection, task_columns(seen.project_id, seen.team_id, states))
        target = None if body.drop is None else board_column(seen, body.drop.board, body.status)
        if target is not None:
            await lock_task_rows(connection, target, task_id)  # step 4, before any UPDATE
        locked = await _lock_task(connection, fresh, task_id)
        expected = (body.expected_workflow_revision, body.expected_scope_revision)
        # A change after the first read also gives 409, so the locked columns are the right ones.
        stale = (locked.workflow_revision, locked.scope_revision) != expected
        if stale or _scope(locked) != _scope(seen):
            raise RevisionConflictError(await read_card(connection, fresh, task_id))
        record = TaskRecord(
            locked.id, locked.team_id, locked.archived, projects.get(seen.project_id)
        )
        if not authorize(fresh, Action.TASK_MOVE, record):
            raise ForbiddenError()
        await _refuse_retired_reopen(connection, locked, body.status)
        drop = await _checked_drop(connection, fresh, locked, body, target)
        if body.status.value != locked.workflow_state:
            event_id = await _apply_move(connection, fresh, locked, body.status, drop)
            # Packet 088 (NT-01, DEC-42.3): the current eligible assignees, minus the actor.
            await notify_assignees(
                connection,
                authority.events,
                actor_id=fresh.user_id,
                row=locked,
                activity_id=event_id,
            )
            # Spec 025, section c: the old and the new column, then the task page.
            column_changed(authority.events, locked, locked.workflow_state, Change.WORKFLOW)
            column_changed(authority.events, locked, body.status.value, Change.WORKFLOW)
            task_changed(authority.events, locked, Change.WORKFLOW, ["status"])
        return await read_card(connection, fresh, task_id)

    return await run_protected_write(engine, actor.user_id, {}, work)
