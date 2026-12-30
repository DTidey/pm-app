"""Packet 154 (I4-04 of spec 147, section g): the manual RAG rating with the expected revision
from `If-Match` (PR-02, PR-05, AC-10 notes 2 to 5, DEC-22, DEC-27, CON-01).

Only the owner with the Contributor role and administrators set the rating. Completed and
Cancelled projects accept a change. An archived project refuses it for everyone. The reason is
required. The same colour with a new reason is a new entry. Not rated on a project that is Not
rated gets `422 rag_unchanged`.

Note 8 (C, DEC-61.1): a RAG change never grants or removes access. So the write runs in the
shared mode of `run_protected_write()`: `disclosure_revision` FOR SHARE, the fresh actor, then the
project row FOR NO KEY UPDATE (AC-28 rules 1 and 8, DEC-29.4). It never calls
`bump_disclosure_revision()` and writes no `access.changed`.

A change raises `project.revision`, writes one `project.rag_changed` history entry and the event
`project.changed {change: detail}`. It changes no status, priority, date or task (PR-05).
"""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine

from pm.common.problems import RAG_UNCHANGED, ConflictError
from pm.live.enums import Change
from pm.live.outbox import project_changed
from pm.modules.activity.enums import ActivityAction
from pm.modules.activity.service import record_project_activity
from pm.modules.projects.enums import RagRating
from pm.modules.projects.models import project
from pm.modules.projects.schemas import ProjectManagerView, RagChange
from pm.modules.projects.service import manager_view, rag_details
from pm.modules.tasks.errors import RevisionConflictError
from pm.policy.actions import Action, authorize
from pm.policy.actor import Actor
from pm.policy.errors import ForbiddenError
from pm.policy.write import LockMode, WriteAuthority, run_protected_write

# The changed key of the `project.changed` event: a standard field, never a custom field key.
RAG_KEY = "rag"


def _stored(rating: RagRating) -> str | None:
    """The column value: null for Not rated (DEC-62.11)."""
    return None if rating is RagRating.NOT_RATED else rating.value


async def _write(
    connection: AsyncConnection, authority: WriteAuthority, project_id: uuid.UUID, body: RagChange
) -> None:
    actor_id = authority.actor.user_id
    await connection.execute(
        project.update()
        .where(project.c.id == project_id)
        .values(
            rag=_stored(body.rating),
            rag_reason=body.reason,
            rag_set_at=func.now(),
            rag_set_by=actor_id,
            revision=project.c.revision + 1,
            updated_at=func.now(),
            updated_by=actor_id,
        )
    )
    await record_project_activity(
        connection,
        actor_id=actor_id,
        action=ActivityAction.PROJECT_RAG_CHANGED,
        project_id=project_id,
        details=rag_details(body.rating, body.reason),
    )
    project_changed(authority.events, project_id, Change.DETAIL, [RAG_KEY])


def _check_change(row: Any, body: RagChange) -> None:
    """Spec 147 section g: Not rated on a project that is Not rated changes nothing."""
    if body.rating is RagRating.NOT_RATED and row.rag is None:
        raise ConflictError(RAG_UNCHANGED)


async def set_rag(
    engine: AsyncEngine, actor: Actor, project_id: uuid.UUID, expected: int, body: RagChange
) -> ProjectManagerView:
    """AC-10 notes 2 to 5: a project that the actor cannot read gets 404. A reader without the
    authority gets 403, and an archived project 403 for everyone (DEC-27). A stale `If-Match`
    gets 409 with the current project, and nothing changes (CON-01)."""

    async def work(connection: AsyncConnection, authority: WriteAuthority) -> ProjectManagerView:
        fresh = authority.actor
        if not authorize(fresh, Action.PROJECT_SET_RAG, authority.projects[project_id]):
            raise ForbiddenError()
        row = (await connection.execute(select(project).where(project.c.id == project_id))).one()
        if row.revision != expected:
            raise RevisionConflictError(await manager_view(connection, fresh, project_id))
        _check_change(row, body)
        await _write(connection, authority, project_id, body)
        return await manager_view(connection, fresh, project_id)

    return await run_protected_write(engine, actor.user_id, {project_id: LockMode.UPDATE}, work)
