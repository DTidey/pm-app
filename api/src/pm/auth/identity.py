"""Find or create a profile by the exact validated (issuer, subject) pair only (ID-01).

Email and name are mutable attributes. No function in this module, or anywhere else, looks up a
profile by email. A new profile gets the Portfolio viewer role and nothing else (AC-01).
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncConnection

from pm.auth.models import Role, user


@dataclass(frozen=True)
class Profile:
    id: uuid.UUID
    role: Role
    suspended: bool


async def sign_in_profile(
    connection: AsyncConnection, issuer: str, subject: str, name: str, email: str | None
) -> Profile:
    """Find or create the profile in one statement. Update name and email, never role or state.

    Concurrent first sign-ins of one person resolve to one row through the unique constraint.
    The row lock of the update orders this statement with a concurrent suspension.
    """
    values = insert(user).values(
        id=uuid.uuid7(), okta_issuer=issuer, okta_subject=subject, name=name, email=email
    )
    statement = values.on_conflict_do_update(
        constraint="uq_user_okta_identity",
        set_={
            "name": values.excluded.name,
            "email": values.excluded.email,
            "updated_at": func.now(),
        },
    ).returning(user.c.id, user.c.role, user.c.suspended)
    row = (await connection.execute(statement)).one()
    return Profile(id=row.id, role=Role(row.role), suspended=row.suspended)


async def ensure_profile(
    connection: AsyncConnection, issuer: str, subject: str
) -> tuple[Profile, bool]:
    """Create a profile without attributes if none exists, then lock and return it.

    The operator commands use this. A profile that exists keeps its name and email. The flag is
    True when this call created the profile.
    """
    created = (
        await connection.execute(
            insert(user)
            .values(id=uuid.uuid7(), okta_issuer=issuer, okta_subject=subject)
            .on_conflict_do_nothing(constraint="uq_user_okta_identity")
            .returning(user.c.id)
        )
    ).one_or_none() is not None
    row = (
        await connection.execute(
            select(user.c.id, user.c.role, user.c.suspended)
            .where(user.c.okta_issuer == issuer, user.c.okta_subject == subject)
            .with_for_update()
        )
    ).one()
    return Profile(id=row.id, role=Role(row.role), suspended=row.suspended), created


async def set_role(connection: AsyncConnection, user_id: uuid.UUID, role: Role) -> None:
    await connection.execute(
        user.update().where(user.c.id == user_id).values(role=role.value, updated_at=func.now())
    )
