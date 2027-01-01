"""Packet 150 (I4-01 of spec 147, section a): the project edit with the expected revision from
`If-Match` (AC-10, PR-02, PR-03, D-05, CON-01).

The edit changes the standard project fields and, from packet 168, the custom values of the
organisation project fields (spec 147 sections a and f). The owner, visibility, the RAG rating,
the archive flag and grants have their own routes (DEC-62.4). So the edit is never an
access change: `disclosure_revision` FOR SHARE, the fresh actor, then the project row FOR NO KEY
UPDATE (AC-28 rules 1 and 8, DEC-29.4).

A change raises `project.revision`, writes one project history entry (DEC-62.12) and the outbox
event `project.changed {change: detail}`. The status changes only when the body names it, and
the edit never touches a task (PR-03, LIF-01).

Packet 168: the edit is the next ordinary edit of CF-05 (C). Every active required organisation
project field needs a value after the edit, also when the body names no value. The definitions of
the named keys are locked FOR SHARE after the project row (DEC-29.4). Each changed value writes one
`project.custom_values_changed` entry (CF-12). The outbox event names the changed field keys, so
the hub skips a Portfolio viewer for a change of "Contributors only" fields alone (AT-85).
"""

from __future__ import annotations

import datetime
import uuid
from enum import Enum
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine

from pm.common.problems import PROJECT_DATES_NOT_VALID, ConflictError
from pm.live.enums import Change
from pm.live.outbox import project_changed
from pm.modules.activity.enums import ActivityAction
from pm.modules.activity.service import record_project_activity
from pm.modules.fields.record_values import (
    PROJECT_VALUES,
    changed_keys,
    plan_record_values,
    record_value_history,
)
from pm.modules.fields.task_values import (
    ValuePlan,
    lock_definitions,
    value_timeouts,
    values_expression,
)
from pm.modules.projects.models import project
from pm.modules.projects.schemas import ProjectManagerView, ProjectUpdate
from pm.modules.projects.service import manager_view
from pm.modules.tasks.errors import RevisionConflictError
from pm.policy.actions import Action, authorize
from pm.policy.actor import Actor
from pm.policy.errors import ForbiddenError
from pm.policy.write import LockMode, WriteAuthority, run_protected_write

# The editable fields, in the fixed order of `fields` and `changed_keys`.
EDITABLE = ("name", "description", "start_date", "target_date", "priority", "lifecycle_status")
STATUS = "lifecycle_status"


def _changes(row: Any, body: ProjectUpdate) -> dict[str, Any]:
    """The named fields whose new value differs from the stored one, as stored values."""
    named = {name: getattr(body, name) for name in EDITABLE if name in body.model_fields_set}
    stored = {name: _stored(value) for name, value in named.items()}
    return {name: value for name, value in stored.items() if getattr(row, name) != value}


def _stored(value: Any) -> Any:
    """The column value: the text of an enum member, every other value as it is."""
    return value.value if isinstance(value, Enum) else value


def _check_dates(row: Any, changes: dict[str, Any]) -> None:
    """PR-02 (C, DEC-04): the target cannot precede the start, also against a stored date.
    `ck_project_dates` stays the second guard."""
    start: datetime.date | None = changes.get("start_date", row.start_date)
    target: datetime.date | None = changes.get("target_date", row.target_date)
    if start is not None and target is not None and target < start:
        raise ConflictError(PROJECT_DATES_NOT_VALID)


def _history(row: Any, changes: dict[str, Any]) -> tuple[ActivityAction, dict[str, Any]]:
    """DEC-62.12: one entry for each edit. A status change names the old and the new status. The
    details hold key names and statuses only, never text (ACT-01)."""
    details: dict[str, Any] = {"fields": list(changes)}
    if STATUS not in changes:
        return ActivityAction.PROJECT_EDITED, details
    details.update(from_status=row.lifecycle_status, to_status=changes[STATUS])
    return ActivityAction.PROJECT_LIFECYCLE_CHANGED, details


async def _write(
    connection: AsyncConnection,
    authority: WriteAuthority,
    project_id: uuid.UUID,
    row: Any,
    changes: dict[str, Any],
    plan: ValuePlan,
) -> None:
    actor = authority.actor
    values = dict(changes)
    if plan.changes:
        values["custom_values"] = values_expression(plan, project.c.custom_values)
    await connection.execute(
        project.update()
        .where(project.c.id == project_id)
        .values(
            **values,
            revision=project.c.revision + 1,
            updated_at=func.now(),
            updated_by=actor.user_id,
        )
    )
    if changes:
        action, details = _history(row, changes)
        await record_project_activity(
            connection,
            actor_id=actor.user_id,
            action=action,
            project_id=project_id,
            details=details,
        )
    record = (project_id, None)
    await record_value_history(connection, actor.user_id, PROJECT_VALUES, record, plan)
    keys = [*changes, *changed_keys(plan)]
    project_changed(authority.events, project_id, Change.DETAIL, keys)


async def update_project(
    engine: AsyncEngine, actor: Actor, project_id: uuid.UUID, expected: int, body: ProjectUpdate
) -> ProjectManagerView:
    """AC-10: the owner with the Contributor role or an administrator, on a project that is not
    archived (LIF-02, LIF-03). A project that the actor cannot read: 404. A stale `If-Match`:
    409 with the current project, and nothing changes (CON-01). No change: the current project,
    with no revision, entry or event."""

    async def work(connection: AsyncConnection, authority: WriteAuthority) -> ProjectManagerView:
        fresh = authority.actor
        if not authorize(fresh, Action.PROJECT_UPDATE, authority.projects[project_id]):
            raise ForbiddenError()
        row = (await connection.execute(select(project).where(project.c.id == project_id))).one()
        if row.revision != expected:
            raise RevisionConflictError(await manager_view(connection, fresh, project_id))
        changes = _changes(row, body)
        _check_dates(row, changes)
        requested = body.custom_values or {}
        definitions = await lock_definitions(connection, list(requested))
        stored = row.custom_values
        plan = await plan_record_values(
            connection, PROJECT_VALUES, None, definitions, requested, stored
        )
        if changes or plan.changes:
            await _write(connection, authority, project_id, row, changes, plan)
        return await manager_view(connection, fresh, project_id)

    timeouts = value_timeouts(body.custom_values)  # packet 168: a value write waits 2 s a lock
    locks = {project_id: LockMode.UPDATE}
    return await run_protected_write(engine, actor.user_id, locks, work, timeouts=timeouts)
