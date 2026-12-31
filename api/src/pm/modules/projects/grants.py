"""Packet 158 (I4-09b of spec 147, section d): grant add and removal (AC-12, AC-03, DEC-45.15).

C (AC-12, LIF-03): the action is `project.manage_access`. The owner with the Contributor role and
administrators manage grants in every project state, an archived project included. A user who
cannot read the project gets 404, another reader 403.

C (AC-01): a grant never confers a role. A user grant can name a Portfolio viewer, who then reads
the project and nothing more. C (DEC-32.1): a retired team gets no new grant (`409 team_retired`).
A suspended or missing user, or a missing team, gets `422 invalid_reference`. A duplicate gets
`409 grant_exists`. A removal deletes the row, and the audit keeps the history.

Each change is an access change (AC-25 rule 20, AC-28): `run_protected_write()` with
`access_change=True` and the `Timeouts` of DEC-62.15. The lock order is DEC-29.4: the
`disclosure_revision` row FOR UPDATE, the fresh actor, the project row FOR SHARE (step 2), then the
user or team row FOR SHARE (step 5). The write then bumps the disclosure revision with the
`access.changed` payload `{kind, project_id, user_id}` or `{kind, project_id, team_id}`, writes one
`admin_audit` row (OPS-03, DEC-28.5) and one project history entry (DEC-62.12).
"""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import delete, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine

from pm.auth.bootstrap import api_operator_account, write_audit
from pm.auth.models import user
from pm.common.problems import GRANT_EXISTS, TEAM_RETIRED, ConflictError
from pm.modules.activity.enums import ActivityAction
from pm.modules.activity.service import record_project_activity
from pm.modules.projects.enums import GranteeKind
from pm.modules.projects.models import project_access_grant
from pm.modules.projects.schemas import GrantCreate, GrantView, NamedRef
from pm.modules.teams.models import team
from pm.policy.actions import Action, authorize
from pm.policy.errors import ForbiddenError, InvalidReferenceError, NotFoundError
from pm.policy.write import (
    LockMode,
    Timeouts,
    WriteAuthority,
    bump_disclosure_revision,
    run_protected_write,
)

# C (DEC-62.15): every access-change write of Increment 4.
ACCESS_TIMEOUTS = Timeouts(lock="2s", statement="10s")


def check_manager(authority: WriteAuthority, project_id: uuid.UUID) -> None:
    """AC-12: 403 for a reader of the project who does not manage its access. `lock_projects()`
    already gave 404 to a user who cannot read it."""
    if not authorize(authority.actor, Action.PROJECT_MANAGE_ACCESS, authority.projects[project_id]):
        raise ForbiddenError()


async def access_changed(
    connection: AsyncConnection,
    authority: WriteAuthority,
    action: ActivityAction,
    change: dict[str, Any],
    details: dict[str, Any],
    target_user_id: uuid.UUID | None = None,
) -> None:
    """The effects of one access change of a project (spec 147 section d): the bump with the
    `access.changed` payload, one audit row and one project history entry. The audit and the
    history hold IDs and visibility values only."""
    actor_id = authority.actor.user_id
    project_id = change["project_id"]
    await bump_disclosure_revision(connection, authority.events, change)
    audit = {"project_id": str(project_id), **details}
    await write_audit(
        connection, action.value, api_operator_account(actor_id), target_user_id, audit
    )
    await record_project_activity(
        connection, actor_id=actor_id, action=action, project_id=project_id, details=details
    )


async def _grantee_user(connection: AsyncConnection, user_id: uuid.UUID) -> NamedRef:
    """Step 5: the user row FOR SHARE, so a suspension waits or comes first. As `add_member()`:
    a missing or suspended user gets 422."""
    statement = select(user.c.id, user.c.name, user.c.suspended).where(user.c.id == user_id)
    found = (await connection.execute(statement.with_for_update(read=True))).one_or_none()
    if found is None or found.suspended:
        raise InvalidReferenceError()
    return NamedRef(id=found.id, name=found.name)


async def _grantee_team(connection: AsyncConnection, team_id: uuid.UUID | None) -> NamedRef:
    """Step 5: the team row FOR SHARE, so a retirement waits or comes first. A missing team gets
    422, a retired team 409 (DEC-32.1). `GrantCreate` names exactly one grantee, so a null team
    never reaches here. It gets 422 all the same."""
    if team_id is None:
        raise InvalidReferenceError()
    statement = select(team.c.id, team.c.name, team.c.retired).where(team.c.id == team_id)
    found = (await connection.execute(statement.with_for_update(read=True))).one_or_none()
    if found is None:
        raise InvalidReferenceError()
    if found.retired:
        raise ConflictError(TEAM_RETIRED)
    return NamedRef(id=found.id, name=found.name)


def _kind(user_id: uuid.UUID | None) -> GranteeKind:
    return GranteeKind.USER if user_id is not None else GranteeKind.TEAM


def _grantee_details(kind: GranteeKind, grantee_id: uuid.UUID) -> dict[str, Any]:
    return {"grantee_type": kind.value, "grantee_id": str(grantee_id)}


def _change(kind: str, project_id: uuid.UUID, grantee: GranteeKind, grantee_id: uuid.UUID) -> Any:
    """The `access.changed` payload (spec 147 section d): existing keys only."""
    return {"kind": kind, "project_id": project_id, f"{grantee.value}_id": grantee_id}


async def add_grant(
    engine: AsyncEngine, actor_id: uuid.UUID, project_id: uuid.UUID, body: GrantCreate
) -> GrantView:
    async def work(connection: AsyncConnection, authority: WriteAuthority) -> GrantView:
        check_manager(authority, project_id)
        kind = _kind(body.user_id)
        if body.user_id is not None:
            grantee = await _grantee_user(connection, body.user_id)
        else:
            grantee = await _grantee_team(connection, body.team_id)
        grant_id = uuid.uuid7()
        inserted = await connection.execute(
            insert(project_access_grant)
            .values(
                id=grant_id,
                project_id=project_id,
                user_id=body.user_id,
                team_id=body.team_id,
                created_by=authority.actor.user_id,
            )
            .on_conflict_do_nothing()
            .returning(project_access_grant.c.id)
        )
        # RETURNING gives a row only for a new grant (rowcount is not reliable here).
        if not inserted.all():
            raise ConflictError(GRANT_EXISTS)
        await access_changed(
            connection,
            authority,
            ActivityAction.PROJECT_GRANT_ADDED,
            _change(ActivityAction.PROJECT_GRANT_ADDED.value, project_id, kind, grantee.id),
            {"grant_id": str(grant_id), **_grantee_details(kind, grantee.id)},
            body.user_id,
        )
        return GrantView(id=grant_id, grantee_type=kind.value, grantee=grantee)

    return await run_protected_write(
        engine,
        actor_id,
        {project_id: LockMode.SHARE},
        work,
        access_change=True,
        timeouts=ACCESS_TIMEOUTS,
    )


async def remove_grant(
    engine: AsyncEngine, actor_id: uuid.UUID, project_id: uuid.UUID, grant_id: uuid.UUID
) -> None:
    """Delete the grant row. 404 for a grant that is not a grant of this project."""

    async def work(connection: AsyncConnection, authority: WriteAuthority) -> None:
        check_manager(authority, project_id)
        deleted = await connection.execute(
            delete(project_access_grant)
            .where(
                project_access_grant.c.id == grant_id,
                project_access_grant.c.project_id == project_id,
            )
            .returning(project_access_grant.c.user_id, project_access_grant.c.team_id)
        )
        row = deleted.one_or_none()
        if row is None:
            raise NotFoundError()
        kind = _kind(row.user_id)
        grantee_id = row.user_id if row.user_id is not None else row.team_id
        await access_changed(
            connection,
            authority,
            ActivityAction.PROJECT_GRANT_REMOVED,
            _change(ActivityAction.PROJECT_GRANT_REMOVED.value, project_id, kind, grantee_id),
            {"grant_id": str(grant_id), **_grantee_details(kind, grantee_id)},
            row.user_id,
        )

    await run_protected_write(
        engine,
        actor_id,
        {project_id: LockMode.SHARE},
        work,
        access_change=True,
        timeouts=ACCESS_TIMEOUTS,
    )
