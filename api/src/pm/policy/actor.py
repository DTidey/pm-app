"""The actor: who acts, built once per request and passed explicitly (POL-01, ARCHITECTURE.md 4.5).

There is no thread-local or context-variable identity. A write re-reads the actor inside its
transaction (`pm.policy.write`).
"""

from __future__ import annotations

import uuid
from collections.abc import Collection
from dataclasses import dataclass
from typing import Any

from sqlalchemy import Select, func, select
from sqlalchemy.ext.asyncio import AsyncConnection

from pm.auth.models import Role, user
from pm.modules.teams.models import team, team_membership
from pm.policy.models import disclosure_revision

CONTRIBUTOR_ROLES = frozenset({Role.CONTRIBUTOR, Role.SERVICE_ADMINISTRATOR})


@dataclass(frozen=True)
class Actor:
    user_id: uuid.UUID
    role: Role
    enabled: bool
    # Memberships of teams that are not retired. A retired team gives no access.
    team_ids: frozenset[uuid.UUID]
    disclosure_revision: int
    # Packet 028 round 2: teams that are retired now but count as not retired, for the live
    # state before a retirement. `load_actor()` never sets it: a retired team gives no access.
    restored_team_ids: frozenset[uuid.UUID] = frozenset()

    @property
    def is_administrator(self) -> bool:
        return self.enabled and self.role is Role.SERVICE_ADMINISTRATOR

    @property
    def is_contributor(self) -> bool:
        """An enabled Contributor or administrator: the roles with business-write rights."""
        return self.enabled and self.role in CONTRIBUTOR_ROLES


def _actor_statement() -> Select[Any]:
    """The role, suspension, memberships and disclosure revision of each user, in one statement."""
    team_ids = (
        select(func.array_agg(team_membership.c.team_id))
        .join(team, team.c.id == team_membership.c.team_id)
        .where(team_membership.c.user_id == user.c.id, team.c.retired.is_(False))
        .scalar_subquery()
    )
    revision = select(disclosure_revision.c.value).scalar_subquery()
    return select(
        user.c.id,
        user.c.role,
        user.c.suspended,
        team_ids.label("team_ids"),
        revision.label("revision"),
    )


def _actor_of(row: Any) -> Actor:
    return Actor(
        user_id=row.id,
        role=Role(row.role),
        enabled=not row.suspended,
        team_ids=frozenset(row.team_ids or ()),
        disclosure_revision=int(row.revision),
    )


async def load_actor(connection: AsyncConnection, user_id: uuid.UUID) -> Actor | None:
    """Read the current role, suspension, memberships and disclosure revision in one statement.

    Return None for an unknown user.
    """
    statement = _actor_statement().where(user.c.id == user_id)
    row = (await connection.execute(statement)).one_or_none()
    return _actor_of(row) if row is not None else None


async def load_actors(
    connection: AsyncConnection, user_ids: Collection[uuid.UUID]
) -> dict[uuid.UUID, Actor]:
    """Packet 056: `load_actor()` for many users, in one statement. An unknown user has no entry."""
    statement = _actor_statement().where(user.c.id.in_(sorted(user_ids)))
    return {row.id: _actor_of(row) for row in await connection.execute(statement)}
