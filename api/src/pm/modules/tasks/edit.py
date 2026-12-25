"""Packet 019: the general task update (KX-07, D-05, CON-01): title, description and the
responsible team, with the expected detail revision from `If-Match`.

No project field: a project-link change needs its own authority (AC-15). The move endpoint does
not change. Lock order (DEC-29.4): `disclosure_revision`, the project row, the columns of the new
team board, then the task row.

Packet 036 (AC-25 rule 20, Decision 16 A): a team change is an access change. Every update
starts with `disclosure_revision` FOR SHARE. When the body names another team, that transaction
rolls back and the update restarts once as an access change: `disclosure_revision` FOR UPDATE
first, then the same locks, and the increment in the same transaction. No lock is upgraded.

Packet 026 (spec 025, sections c and d3): a text change adds `column.changed {detail}` and
`task.changed {detail}`. A team change adds `column.changed {scope}` and `task.changed {scope}`
with the old team, and the increment adds `access.changed` with the old and new team.

Packet 043 (AC-15): a body with another `project_id` is a project-link change (`link.py`). It is
an access change too, so it restarts in the same way. The link endpoint calls `update_task()`
with a body that holds only `project_id`, so both write paths run the same checks.

Packet 077 (spec 065 section b, AT-105): a body with `project_id` cannot also name the title, the
description or the team (`422 link_with_detail_change`). The body alone decides it, so the answer
discloses nothing about the task. A project-link change checks the preview token after every
authority check, inside the access-change transaction (`preview.py`).

Packet 086 (spec 065 section f): `custom_values` sets or clears custom field values. The named
definitions are locked FOR SHARE after the projects and before the board columns and the task
row. A value change is a detail change: `detail_revision` and `change_revision` rise, with one
activity entry for each key scope and the detail events. A body with `project_id` and
`custom_values` gets `422 link_with_detail_change` after the authority check (AT-123). A project
move removes the source project's values in the same transaction (CF-17).
"""

from __future__ import annotations

import uuid
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from typing import Any

from sqlalchemy import func
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine

from pm.common.problems import LINK_WITH_DETAIL_CHANGE, ConflictError
from pm.live.enums import Change, EventType
from pm.live.outbox import OutboxEvents, column_changed, task_changed
from pm.modules.activity.enums import ActivityAction
from pm.modules.activity.service import edited_details, record_task_activity, team_details
from pm.modules.fields.task_values import (
    NO_CHANGE,
    ValuePlan,
    check_people,
    lock_definitions,
    plan_values,
    record_removal,
    record_value_activity,
    removal_expression,
    source_fields,
    value_timeouts,
    values_expression,
)
from pm.modules.tasks.detail import read_detail
from pm.modules.tasks.enums import WorkflowState
from pm.modules.tasks.errors import RevisionConflictError
from pm.modules.tasks.link import (
    NewProject,
    check_link,
    link_change,
    link_values,
    lock_link_projects,
    new_project,
    record_link,
)
from pm.modules.tasks.models import task
from pm.modules.tasks.preview import check_preview
from pm.modules.tasks.ranks import Board, Column, bottom_rank, lock_columns
from pm.modules.tasks.schemas import TaskDetail, TaskUpdate
from pm.modules.tasks.service import _lock_task, _read_row, _reference_team
from pm.policy.actions import Action, TaskRecord, TaskUpdateRecord, authorize
from pm.policy.actor import Actor
from pm.policy.errors import ForbiddenError, NotFoundError
from pm.policy.write import WriteAuthority, bump_disclosure_revision, run_protected_write

TEXT_FIELDS = ("title", "description")
VALUES_FIELD = "custom_values"  # the `fields` of the detail events of a value change
LINK_EXCLUSIVE = frozenset({*TEXT_FIELDS, "team_id"})  # packet 077: not with `project_id`
Work = Callable[[AsyncConnection, WriteAuthority], Awaitable[TaskDetail]]


def _new_team(body: TaskUpdate, row: Any) -> uuid.UUID | None:
    """The destination of a responsible team change, or None when the team stays."""
    if "team_id" in body.model_fields_set and body.team_id != row.team_id:
        return body.team_id
    return None


def _changed_fields(body: TaskUpdate, row: Any) -> list[str]:
    """The text fields whose new value differs from the stored one, in a fixed order."""
    sent = body.model_fields_set
    return [
        name for name in TEXT_FIELDS if name in sent and getattr(body, name) != getattr(row, name)
    ]


async def _new_team_columns(connection: AsyncConnection, actor: Actor, team_id: uuid.UUID) -> None:
    """A usable new team (422 otherwise), then the locks of all four of its board columns.

    The task can move to another column before its row lock (a concurrent move), so the write
    holds the lock of every column where it can land (DEC-29.4 step 3, in key order).
    """
    await _reference_team(connection, actor, team_id)
    await lock_columns(connection, [Column(Board.TEAM, team_id, state) for state in WorkflowState])


@dataclass(frozen=True)
class _Scope:
    """The task after a team change, for the event payloads."""

    id: uuid.UUID
    project_id: uuid.UUID | None
    team_id: uuid.UUID


@dataclass(frozen=True)
class _Changes:
    """What one update changes: text fields, the team (packet 019) or the project (packet 043)."""

    fields: list[str]
    new_team: uuid.UUID | None
    link: NewProject | None
    values: ValuePlan = NO_CHANGE  # packet 086: the custom field values to set or clear
    removed: dict[str, Any] = field(default_factory=dict)  # packet 086: CF-17, key to value


async def _values(connection: AsyncConnection, locked: Any, changes: _Changes) -> dict[str, Any]:
    """The scope columns of the change: the team (packet 019) or the project (packet 043)."""
    values: dict[str, Any] = {}
    if changes.new_team is not None:
        # KX-04: the card enters the new team board at the bottom of its current column. The
        # project board rank stays: the task stays on its project board.
        column = Column(Board.TEAM, changes.new_team, WorkflowState(locked.workflow_state))
        values["team_id"] = changes.new_team
        values["team_board_rank"] = await bottom_rank(connection, column)
    if changes.link is not None:
        values.update(await link_values(connection, locked, changes.link))
        if changes.removed:
            values["custom_values"] = removal_expression(list(changes.removed))  # CF-17
    if values:
        values["scope_revision"] = task.c.scope_revision + 1  # CON-01: a scope change
    return values


async def _apply(
    connection: AsyncConnection,
    actor: Actor,
    locked: Any,
    body: TaskUpdate,
    changes: _Changes,
    events: OutboxEvents,
) -> None:
    """Write the changed values and one event for each kind of change (ACT-01)."""
    fields, new_team = changes.fields, changes.new_team
    values: dict[str, Any] = {name: getattr(body, name) for name in fields}
    values.update(await _values(connection, locked, changes))
    if changes.values.changes:
        values["custom_values"] = values_expression(changes.values)
    if not values:
        return
    values.update(
        detail_revision=task.c.detail_revision + 1,
        change_revision=task.c.change_revision + 1,  # DEC-45.9 (packet 030)
        updated_at=func.now(),
        updated_by=actor.user_id,
    )
    await connection.execute(task.update().where(task.c.id == locked.id).values(**values))
    event = {"actor_id": actor.user_id, "task_id": locked.id, "project_id": locked.project_id}
    if fields:
        details = edited_details(fields)
        await record_task_activity(
            connection, action=ActivityAction.TASK_EDITED, details=details, **event
        )
    if changes.values.changes:
        await record_value_activity(connection, actor, locked, changes.values)
    if new_team is not None:
        details = team_details(locked.team_id, new_team)
        await record_task_activity(
            connection, action=ActivityAction.TASK_TEAM_CHANGED, details=details, **event
        )
    detail_fields = [*fields, VALUES_FIELD] if changes.values.changes else fields
    _live_events(events, locked, detail_fields, new_team)
    if changes.link is not None:
        await record_link(connection, actor, locked, changes.link, events)
        if changes.removed:
            to_project = changes.link.project_id
            await record_removal(connection, actor, locked, to_project, changes.removed)


def _live_events(
    events: OutboxEvents, locked: Any, fields: list[str], new_team: uuid.UUID | None
) -> None:
    """Spec 025, section c: the detail events, then the scope events with the old team."""
    column = locked.workflow_state
    if fields:
        column_changed(events, locked, column, Change.DETAIL)
        task_changed(events, locked, Change.DETAIL, fields)
    if new_team is not None:
        # Packet 081 (AC-27 rule 12): the task left the old team board
        source = {"task_id": locked.id, "project_id": locked.project_id, "team_id": locked.team_id}
        events.add(EventType.TASK_LEFT_BOARD, {**source, "boards": [Board.TEAM.value]})
        moved = _Scope(locked.id, locked.project_id, new_team)
        column_changed(events, moved, column, Change.SCOPE, old_team_id=locked.team_id)
        task_changed(events, moved, Change.SCOPE, ["team_id"], old_team_id=locked.team_id)


def _team_change(locked: Any, new_team: uuid.UUID) -> dict[str, Any]:
    """The `access.changed` payload: the hub reads the old and the new team (spec 025, d3)."""
    return {
        "kind": ActivityAction.TASK_TEAM_CHANGED.value,
        "task_id": locked.id,
        "project_id": locked.project_id,
        "from_team_id": locked.team_id,
        "to_team_id": new_team,
    }


class _AccessChangeNeeded(Exception):
    """The body names another team (packet 036) or another project (packet 043): restart the
    update as an access change."""


def _check(actor: Actor, locked: Any, projects: Any, changes: _Changes, link_request: bool) -> None:
    """AC-08 and AC-17 (packet 019). A project-link change also needs AC-15. Every denial of a
    request that names `project_id`, also the current project, gets the missing-task answer
    (section 2.1, DEC-37.8). A text-only update keeps its 403."""
    project = projects.get(locked.project_id) if locked.project_id is not None else None
    record = TaskRecord(locked.id, locked.team_id, locked.archived, project)
    allowed = authorize(actor, Action.TASK_UPDATE, TaskUpdateRecord(record, changes.new_team))
    if not allowed:
        raise NotFoundError() if link_request else ForbiddenError()
    if changes.link is not None:
        check_link(actor, record, projects, changes.link)


async def _final_changes(
    connection: AsyncConnection,
    body: TaskUpdate,
    locked: Any,
    changes: _Changes,
    definitions: dict[str, Any],
) -> _Changes:
    """The changes against the locked row: the text fields, the value plan (packet 086) and, for a
    project move, the source project's values that CF-17 removes."""
    requested = body.custom_values or {}
    plan = plan_values(definitions, locked.project_id, requested, locked.custom_values)
    await check_people(connection, plan)  # packet 094 (CF-08)
    removed: dict[str, Any] = {}
    if changes.link is not None:
        fields = await source_fields(connection, locked)
        removed = {row.key: locked.custom_values[row.key] for row in fields}
    return _Changes(_changed_fields(body, locked), changes.new_team, changes.link, plan, removed)


async def _update(
    connection: AsyncConnection,
    actor: Actor,
    task_id: uuid.UUID,
    expected: int,
    body: TaskUpdate,
    access_change: bool,
    events: OutboxEvents,
    require_token: bool = False,
) -> TaskDetail:
    """One attempt of the update, after the `disclosure_revision` lock of `run_protected_write()`.

    In the shared mode, no team or project change can commit during the transaction (each one
    holds the row exclusively), so the unlocked first read shows the committed scope. A different
    team or project then restarts the update before any other lock.
    """
    seen = await _read_row(connection, actor, task_id)  # no lock yet: it names the locks
    changes = _Changes(_changed_fields(body, seen), _new_team(body, seen), new_project(body, seen))
    scope_change = changes.new_team is not None or changes.link is not None
    if scope_change and not access_change:
        raise _AccessChangeNeeded()
    projects = await lock_link_projects(connection, actor, seen, changes.link)
    requested = body.custom_values or {}
    # After the projects. A body with `project_id` ends in `link_with_detail_change` below, so it
    # locks no definition (round 2).
    linking = "project_id" in body.model_fields_set
    definitions = {} if linking else await lock_definitions(connection, list(requested))
    if changes.new_team is not None:
        await _new_team_columns(connection, actor, changes.new_team)
    locked = await _lock_task(connection, actor, task_id)
    if (locked.project_id, locked.team_id) != (seen.project_id, seen.team_id):
        raise RevisionConflictError(await read_detail(connection, actor, task_id))
    _check(actor, locked, projects, changes, linking)
    if linking and requested:
        raise ConflictError(LINK_WITH_DETAIL_CHANGE)  # spec 065 round 7: after the authority
    if locked.detail_revision != expected:
        raise RevisionConflictError(await read_detail(connection, actor, task_id))
    if changes.link is not None:
        link = changes.link.project_id
        await check_preview(connection, locked, link, body.preview_token, required=require_token)
    changes = await _final_changes(connection, body, locked, changes, definitions)
    await _apply(connection, actor, locked, body, changes, events)
    if changes.new_team is not None:
        # AC-25 rule 20: old-team access ends
        await bump_disclosure_revision(connection, events, _team_change(locked, changes.new_team))
    if changes.link is not None:
        # AC-25 rule 20: the readers of the old scope can lose access
        await bump_disclosure_revision(connection, events, link_change(locked, changes.link))
    return await read_detail(connection, actor, task_id)


async def update_task(
    engine: AsyncEngine,
    actor: Actor,
    task_id: uuid.UUID,
    expected: int,
    body: TaskUpdate,
    require_token: bool = False,
) -> TaskDetail:
    """AC-08 and AC-17: any Contributor or administrator who can view the task. LIF-03. A stale
    `If-Match` (`expected`) gives 409 with the current detail, and nothing changes.

    A body without another team runs once in the shared mode. A team change restarts once in
    the access-change mode, where every check runs again (DEC-29.4: no lock upgrade).

    Packet 077: `require_token` is deploy step 2 (`PM_COMMENTS_ENABLED`). A project-link change
    without `preview_token` then gets 428.
    """
    if "project_id" in body.model_fields_set and body.model_fields_set & LINK_EXCLUSIVE:
        raise ConflictError(LINK_WITH_DETAIL_CHANGE)

    def attempt(access_change: bool) -> Work:
        async def work(connection: AsyncConnection, authority: WriteAuthority) -> TaskDetail:
            return await _update(
                connection,
                authority.actor,
                task_id,
                expected,
                body,
                access_change,
                authority.events,
                require_token,
            )

        return work

    timeouts = value_timeouts(body.custom_values)  # packet 110: a value write waits 2 s a lock
    try:
        return await run_protected_write(
            engine, actor.user_id, {}, attempt(False), timeouts=timeouts
        )
    except _AccessChangeNeeded:
        pass  # the shared transaction rolled back and wrote nothing
    return await run_protected_write(
        engine, actor.user_id, {}, attempt(True), access_change=True, timeouts=timeouts
    )
