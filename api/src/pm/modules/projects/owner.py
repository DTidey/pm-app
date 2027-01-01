"""Packet 165 (I4-10 of spec 147, section d): the owner transfer with the expected revision from
`If-Match` (AC-12, D-02, AT-19, DEC-52.9, DEC-62.3, CON-01).

C (AC-12, LIF-03): the owner with the Contributor role or an administrator transfers, in every
project state. The rules of the grant routes apply: `project.manage_access`, 404 for a user who
cannot read the project, 403 for another reader.

C (D-02, AT-19, DEC-62.3): the new owner is an enabled Contributor or administrator. Another
target, a suspended one or a missing ID gets `422 invalid_reference`. The transfer adds no grant
for the former owner, who keeps only the access of other routes. A transfer to the current owner
gets `422 owner_unchanged`, and nothing changes.

The transfer is an access change: `run_protected_write()` with `access_change=True` and the
`Timeouts` of DEC-62.15. The lock order is DEC-29.4: the `disclosure_revision` row FOR UPDATE,
the fresh actor, the project row FOR NO KEY UPDATE (step 2), then the target user row FOR SHARE
(step 5). The write raises `project.revision`, bumps the disclosure revision with the
`access.changed` payload `{kind, project_id, from_user_id, to_user_id}`, writes one audit row,
one history entry and `project.changed {change: detail}` for the open project pages.

The answer is 204: after the transfer the former owner reads no manager view, and possibly not
the project. The client reads the project again.
"""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine

from pm.auth.models import user
from pm.common.problems import OWNER_UNCHANGED, ConflictError
from pm.live.enums import Change
from pm.live.outbox import project_changed
from pm.modules.activity.enums import ActivityAction
from pm.modules.projects.grants import ACCESS_TIMEOUTS, access_changed, check_manager
from pm.modules.projects.models import project
from pm.modules.projects.schemas import OwnerChange
from pm.modules.projects.service import manager_view
from pm.modules.tasks.errors import RevisionConflictError
from pm.policy.actor import CONTRIBUTOR_ROLES
from pm.policy.errors import InvalidReferenceError
from pm.policy.write import LockMode, WriteAuthority, run_protected_write

# The changed key of the `project.changed` event: a standard field, never a custom field key.
OWNER_KEY = "owner"
OWNER_ROLES = frozenset(role.value for role in CONTRIBUTOR_ROLES)


async def _check_target(connection: AsyncConnection, user_id: uuid.UUID) -> None:
    """Step 5: the user row FOR SHARE, so a suspension or a role change waits or comes first. One
    answer for a missing, suspended or role-ineligible user (AC-04, D-02)."""
    statement = select(user.c.role, user.c.suspended).where(user.c.id == user_id)
    found = (await connection.execute(statement.with_for_update(read=True))).one_or_none()
    if found is None or found.suspended or found.role not in OWNER_ROLES:
        raise InvalidReferenceError()


async def _write(
    connection: AsyncConnection, authority: WriteAuthority, project_id: uuid.UUID, row: Any, to: Any
) -> None:
    actor_id = authority.actor.user_id
    await connection.execute(
        project.update()
        .where(project.c.id == project_id)
        .values(
            owner_id=to,
            revision=project.c.revision + 1,
            updated_at=func.now(),
            updated_by=actor_id,
        )
    )
    action = ActivityAction.PROJECT_OWNER_CHANGED
    await access_changed(
        connection,
        authority,
        action,
        {
            "kind": action.value,
            "project_id": project_id,
            "from_user_id": row.owner_id,
            "to_user_id": to,
        },
        {"from_user_id": str(row.owner_id), "to_user_id": str(to)},
        to,
    )
    project_changed(authority.events, project_id, Change.DETAIL, [OWNER_KEY])


async def transfer_owner(
    engine: AsyncEngine,
    actor_id: uuid.UUID,
    project_id: uuid.UUID,
    expected: int,
    body: OwnerChange,
) -> int:
    """Return the new revision. A stale `If-Match` gets 409 with the current project, and nothing
    changes (CON-01). The revision check comes before the target checks, as for the visibility."""

    async def work(connection: AsyncConnection, authority: WriteAuthority) -> int:
        check_manager(authority, project_id)
        row = (await connection.execute(select(project).where(project.c.id == project_id))).one()
        if row.revision != expected:
            raise RevisionConflictError(await manager_view(connection, authority.actor, project_id))
        if row.owner_id == body.user_id:
            raise ConflictError(OWNER_UNCHANGED)
        await _check_target(connection, body.user_id)
        await _write(connection, authority, project_id, row, body.user_id)
        return int(row.revision) + 1

    return await run_protected_write(
        engine,
        actor_id,
        {project_id: LockMode.UPDATE},
        work,
        access_change=True,
        timeouts=ACCESS_TIMEOUTS,
    )
