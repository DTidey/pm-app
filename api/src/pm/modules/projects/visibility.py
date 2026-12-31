"""Packet 158 (I4-09b of spec 147, section d): the visibility change with the expected revision
from `If-Match` (AC-03, AC-12, AC-25 rule 20, DEC-62.4, CON-01).

C (DEC-62.4): visibility has its own route under access management, so LIF-03 allows it on an
archived project. The rules of the grant routes apply: `project.manage_access`, 404 for a user
who cannot read the project, 403 for another reader.

Each change is an access change: `run_protected_write()` with `access_change=True` and the
`Timeouts` of DEC-62.15. The project row is locked FOR NO KEY UPDATE (DEC-29.4 step 2). A change
raises `project.revision`, bumps the disclosure revision with the `access.changed` payload
`{kind, project_id}`, writes one audit row, one history entry and `project.changed {change:
detail}` for the open project pages. The current visibility changes nothing: no revision, no
bump, no entry and no event. So every `project.visibility_changed` payload swaps the two values,
which the live undo relies on (`pm.live.affected`).
"""

from __future__ import annotations

import uuid

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine

from pm.live.enums import Change
from pm.live.outbox import project_changed
from pm.modules.activity.enums import ActivityAction
from pm.modules.projects.grants import ACCESS_TIMEOUTS, access_changed, check_manager
from pm.modules.projects.models import project
from pm.modules.projects.schemas import ProjectManagerView, VisibilityChange
from pm.modules.projects.service import manager_view
from pm.modules.tasks.errors import RevisionConflictError
from pm.policy.write import LockMode, WriteAuthority, run_protected_write

# The changed key of the `project.changed` event: a standard field, never a custom field key.
VISIBILITY_KEY = "visibility"


async def _write(
    connection: AsyncConnection,
    authority: WriteAuthority,
    project_id: uuid.UUID,
    old: str,
    new: str,
) -> None:
    actor_id = authority.actor.user_id
    await connection.execute(
        project.update()
        .where(project.c.id == project_id)
        .values(
            visibility=new,
            revision=project.c.revision + 1,
            updated_at=func.now(),
            updated_by=actor_id,
        )
    )
    await access_changed(
        connection,
        authority,
        ActivityAction.PROJECT_VISIBILITY_CHANGED,
        {"kind": ActivityAction.PROJECT_VISIBILITY_CHANGED.value, "project_id": project_id},
        {"from_visibility": old, "to_visibility": new},
    )
    project_changed(authority.events, project_id, Change.DETAIL, [VISIBILITY_KEY])


async def set_visibility(
    engine: AsyncEngine,
    actor_id: uuid.UUID,
    project_id: uuid.UUID,
    expected: int,
    body: VisibilityChange,
) -> ProjectManagerView:
    """A stale `If-Match` gets 409 with the current project, and nothing changes (CON-01)."""

    async def work(connection: AsyncConnection, authority: WriteAuthority) -> ProjectManagerView:
        check_manager(authority, project_id)
        row = (await connection.execute(select(project).where(project.c.id == project_id))).one()
        if row.revision != expected:
            raise RevisionConflictError(await manager_view(connection, authority.actor, project_id))
        if row.visibility != body.visibility.value:
            await _write(connection, authority, project_id, row.visibility, body.visibility.value)
        return await manager_view(connection, authority.actor, project_id)

    return await run_protected_write(
        engine,
        actor_id,
        {project_id: LockMode.UPDATE},
        work,
        access_change=True,
        timeouts=ACCESS_TIMEOUTS,
    )
