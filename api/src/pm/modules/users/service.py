"""User administration (AC-16, packet 018): the user list, the role change, suspension and
reactivation. Administrators only (`user.manage`).

Every write is an access change (AC-25 rule 20). It runs in `run_protected_write()` with
`access_change=True`, so two access changes never overlap and the actor is re-read after the
exclusive `disclosure_revision` lock (AC-28, DEC-29.4). Then the target `user` row is locked
(step 5 of the lock order). A request that changes nothing writes nothing.

Packet 026: the increment also writes the internal `access.changed` event with the user ID, and
for a role change the old and new role (spec 025, section d).
"""

from __future__ import annotations

import uuid
from collections.abc import Awaitable, Callable
from typing import Any

from sqlalchemy import Select, func, select, tuple_
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine

from pm.auth.bootstrap import api_operator_account, write_audit
from pm.auth.identity import set_role
from pm.auth.models import Role, user
from pm.auth.sessions import reactivate_user, suspend_user
from pm.common.pagination import (
    InvalidCursorError,
    decode_cursor,
    encode_cursor,
    key_parts,
    uuid_key,
)
from pm.common.problems import LAST_ADMINISTRATOR, ConflictError
from pm.modules.users.schemas import UserPage, UserView
from pm.policy.actions import Action, authorize
from pm.policy.actor import Actor
from pm.policy.errors import ForbiddenError, NotFoundError
from pm.policy.snapshot import actor_snapshot
from pm.policy.write import WriteAuthority, bump_disclosure_revision, run_protected_write

CURSOR_CONTEXT = "users"
ROLE_CHANGED = "user.role_changed"
SUSPENDED = "user.suspended"
REACTIVATED = "user.reactivated"
ROLE_KEYS = ("from_role", "to_role")  # the audit details that `access.changed` also carries

# The audit action and details of a change, or None when the request changes nothing.
Change = tuple[str, dict[str, Any]] | None
Apply = Callable[[AsyncConnection, Any], Awaitable[Change]]


def user_columns() -> Select[tuple[object, ...]]:
    return select(user.c.id, user.c.name, user.c.email, user.c.role, user.c.suspended)


def user_view(row: Any) -> UserView:
    return UserView(
        id=row.id, name=row.name, email=row.email, role=Role(row.role), suspended=row.suspended
    )


async def read_user_page(
    connection: AsyncConnection,
    statement: Select[tuple[object, ...]],
    context: str,
    limit: int,
    cursor: str | None,
) -> UserPage:
    """A page of `statement` (user columns), ordered by name and ID, with the total first.

    The cursor holds the ID of the last user only: Okta names have no length limit, so a name
    can exceed the cursor limit. The name comes from the same snapshot.
    """
    page = statement.order_by(user.c.name, user.c.id).limit(limit + 1)
    if cursor is not None:
        (after,) = key_parts(decode_cursor(cursor, context), 1)
        anchor = (
            await connection.execute(
                select(user.c.name, user.c.id).where(user.c.id == uuid_key(after))
            )
        ).one_or_none()
        if anchor is None:
            raise InvalidCursorError()
        page = page.where(tuple_(user.c.name, user.c.id) > tuple_(anchor.name, anchor.id))
    total = await connection.scalar(select(func.count()).select_from(statement.subquery()))
    rows = (await connection.execute(page)).all()
    next_cursor = None
    if len(rows) > limit:
        next_cursor = encode_cursor(context, [str(rows[limit - 1].id)])
    items = [user_view(row) for row in rows[:limit]]
    return UserPage(items=items, total=int(total or 0), next_cursor=next_cursor)


async def list_users(engine: AsyncEngine, actor: Actor, limit: int, cursor: str | None) -> UserPage:
    async with actor_snapshot(engine, actor.user_id) as (connection, actor):
        if not authorize(actor, Action.USER_MANAGE):
            raise ForbiddenError()
        return await read_user_page(connection, user_columns(), CURSOR_CONTEXT, limit, cursor)


async def _write(engine: AsyncEngine, actor: Actor, user_id: uuid.UUID, apply: Apply) -> UserView:
    """One user write: the checks, the row lock, the change, the revision and the audit row.

    A non-administrator gets 403 before any read of the target, so the answer does not show
    whether the user exists, and never takes the exclusive lock.
    """
    if not authorize(actor, Action.USER_MANAGE):
        raise ForbiddenError()

    async def work(connection: AsyncConnection, authority: WriteAuthority) -> UserView:
        fresh = authority.actor
        if not authorize(fresh, Action.USER_MANAGE):
            raise ForbiddenError()
        locked = user_columns().where(user.c.id == user_id).with_for_update(key_share=True)
        row = (await connection.execute(locked)).one_or_none()
        if row is None:
            raise NotFoundError()
        change = await apply(connection, row)
        if change is not None:
            action, details = change
            access = {"kind": action, "user_id": user_id}
            access.update({key: details[key] for key in ROLE_KEYS if key in details})
            await bump_disclosure_revision(connection, authority.events, access)
            await write_audit(
                connection, action, api_operator_account(fresh.user_id), user_id, details
            )
        current = (await connection.execute(user_columns().where(user.c.id == user_id))).one()
        return user_view(current)

    return await run_protected_write(engine, actor.user_id, {}, work, access_change=True)


async def _other_enabled_administrators(connection: AsyncConnection, user_id: uuid.UUID) -> int:
    statement = select(func.count()).where(
        user.c.role == Role.SERVICE_ADMINISTRATOR.value,
        user.c.suspended.is_(False),
        user.c.id != user_id,
    )
    return int(await connection.scalar(statement) or 0)


async def change_role(
    engine: AsyncEngine, actor: Actor, user_id: uuid.UUID, role: Role
) -> UserView:
    """AC-01, AC-16: only an administrator changes a role. Section 2.7 rule 9 (P): downgrading
    the last enabled administrator is not decided, so this packet refuses it."""

    async def apply(connection: AsyncConnection, row: Any) -> Change:
        old = Role(row.role)
        if old is role:
            return None
        demotes = old is Role.SERVICE_ADMINISTRATOR and not row.suspended
        if demotes and await _other_enabled_administrators(connection, row.id) == 0:
            raise ConflictError(LAST_ADMINISTRATOR)
        await set_role(connection, row.id, role)
        return ROLE_CHANGED, {"from_role": old.value, "to_role": role.value}

    return await _write(engine, actor, user_id, apply)


async def suspend(engine: AsyncEngine, actor: Actor, user_id: uuid.UUID) -> UserView:
    """OPS-02, SES-01 item 8: `suspend_user()` also revokes every open session. Section 2.7
    rule 9 (C): nothing blocks a suspension, also of the last enabled administrator."""

    async def apply(connection: AsyncConnection, row: Any) -> Change:
        if row.suspended:
            return None
        revoked = await suspend_user(connection, row.id)
        return SUSPENDED, {"revoked_sessions": revoked}

    return await _write(engine, actor, user_id, apply)


async def reactivate(engine: AsyncEngine, actor: Actor, user_id: uuid.UUID) -> UserView:
    """Lifting a suspension is a separate, audited administrator action (section 2.7 rule 7)."""

    async def apply(connection: AsyncConnection, row: Any) -> Change:
        if not row.suspended:
            return None
        await reactivate_user(connection, row.id)
        return REACTIVATED, {}

    return await _write(engine, actor, user_id, apply)
