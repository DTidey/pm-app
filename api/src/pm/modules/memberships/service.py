"""Team memberships (AC-16, packet 018): the member list, add and remove. Administrators only
(`team.membership.manage`).

Adding or removing a membership is an access change (AC-25 rule 20). Each write runs in
`run_protected_write()` with `access_change=True`. Then it locks the team row, then the user row
(step 5 of the lock order). No membership change touches a role (AC-01). Packet 026: the
increment also writes the internal `access.changed` event with the team and user IDs.
"""

from __future__ import annotations

import uuid

from sqlalchemy import delete
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine

from pm.auth.bootstrap import api_operator_account, write_audit
from pm.auth.models import user
from pm.common.problems import MEMBERSHIP_EXISTS, TEAM_RETIRED, ConflictError
from pm.modules.teams.models import team_membership
from pm.modules.teams.service import check_team, lock_team, team_row
from pm.modules.users.schemas import UserPage, UserView
from pm.modules.users.service import read_user_page, user_columns, user_view
from pm.policy.actions import Action
from pm.policy.actor import Actor
from pm.policy.errors import InvalidReferenceError, NotFoundError
from pm.policy.snapshot import actor_snapshot
from pm.policy.write import WriteAuthority, bump_disclosure_revision, run_protected_write

MEMBERSHIP_ADDED = "team.membership_added"
MEMBERSHIP_REMOVED = "team.membership_removed"


def cursor_context(team_id: uuid.UUID) -> str:
    """A member list cursor is valid only for its team."""
    return f"memberships:{team_id}"


async def list_members(
    engine: AsyncEngine, actor: Actor, team_id: uuid.UUID, limit: int, cursor: str | None
) -> UserPage:
    """The members of a team, ordered by name and ID. 404 for a team that the actor cannot see,
    403 for every non-administrator."""
    async with actor_snapshot(engine, actor.user_id) as (connection, actor):
        await team_row(connection, actor, team_id, Action.TEAM_MEMBERSHIP_MANAGE, lock=None)
        members = user_columns().join(team_membership, team_membership.c.user_id == user.c.id)
        members = members.where(team_membership.c.team_id == team_id)
        return await read_user_page(connection, members, cursor_context(team_id), limit, cursor)


async def _audit(
    connection: AsyncConnection, actor: Actor, action: str, team_id: uuid.UUID, member: uuid.UUID
) -> None:
    operator = api_operator_account(actor.user_id)
    await write_audit(connection, action, operator, member, {"team_id": str(team_id)})


async def add_member(
    engine: AsyncEngine, actor: Actor, team_id: uuid.UUID, user_id: uuid.UUID
) -> UserView:
    """A retired team gets no new member (01-work-management, section 5.1). The user must exist
    and be enabled."""
    await check_team(engine, actor, team_id, Action.TEAM_MEMBERSHIP_MANAGE)

    async def work(connection: AsyncConnection, authority: WriteAuthority) -> UserView:
        fresh = authority.actor
        locked = await lock_team(
            connection, fresh, team_id, Action.TEAM_MEMBERSHIP_MANAGE, share=True
        )
        if locked.retired:
            raise ConflictError(TEAM_RETIRED)
        statement = user_columns().where(user.c.id == user_id).with_for_update(read=True)
        member = (await connection.execute(statement)).one_or_none()
        if member is None or member.suspended:
            raise InvalidReferenceError()
        inserted = await connection.execute(
            insert(team_membership)
            .values(team_id=team_id, user_id=user_id, created_by=fresh.user_id)
            .on_conflict_do_nothing()
            .returning(team_membership.c.user_id)
        )
        # RETURNING gives a row only for a new membership (rowcount is not reliable here).
        if not inserted.all():
            raise ConflictError(MEMBERSHIP_EXISTS)
        change = {"kind": MEMBERSHIP_ADDED, "team_id": team_id, "user_id": user_id}
        await bump_disclosure_revision(connection, authority.events, change)
        await _audit(connection, fresh, MEMBERSHIP_ADDED, team_id, user_id)
        return user_view(member)

    return await run_protected_write(engine, actor.user_id, {}, work, access_change=True)


async def remove_member(
    engine: AsyncEngine, actor: Actor, team_id: uuid.UUID, user_id: uuid.UUID
) -> None:
    """Delete the membership row. The audit row keeps the history. A retired team also allows
    the removal. 404 when the user is not a member."""
    await check_team(engine, actor, team_id, Action.TEAM_MEMBERSHIP_MANAGE)

    async def work(connection: AsyncConnection, authority: WriteAuthority) -> None:
        fresh = authority.actor
        await lock_team(connection, fresh, team_id, Action.TEAM_MEMBERSHIP_MANAGE, share=True)
        deleted = await connection.execute(
            delete(team_membership)
            .where(team_membership.c.team_id == team_id, team_membership.c.user_id == user_id)
            .returning(team_membership.c.user_id)
        )
        if not deleted.all():
            raise NotFoundError()
        change = {"kind": MEMBERSHIP_REMOVED, "team_id": team_id, "user_id": user_id}
        await bump_disclosure_revision(connection, authority.events, change)
        await _audit(connection, fresh, MEMBERSHIP_REMOVED, team_id, user_id)

    await run_protected_write(engine, actor.user_id, {}, work, access_change=True)
