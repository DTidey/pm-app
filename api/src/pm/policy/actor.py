"""The actor: who acts, built once per request and passed explicitly (POL-01, ARCHITECTURE.md 4.5).

There is no thread-local or context-variable identity. A write re-reads the actor inside its
transaction (`pm.policy.write`).
"""

from __future__ import annotations

import uuid
from collections.abc import Collection
from dataclasses import dataclass
from typing import Any, NamedTuple

from sqlalchemy import Select, func, select
from sqlalchemy.ext.asyncio import AsyncConnection

from pm.auth.models import Role, user
from pm.modules.projects.enums import Visibility
from pm.modules.teams.models import team, team_membership
from pm.policy.models import disclosure_revision

CONTRIBUTOR_ROLES = frozenset({Role.CONTRIBUTOR, Role.SERVICE_ADMINISTRATOR})


class ProjectGrant(NamedTuple):
    """Packet 156: one grant row of a project, to a user or to a team (exactly one of the two)."""

    project_id: uuid.UUID
    user_id: uuid.UUID | None
    team_id: uuid.UUID | None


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
    # Packet 156 (spec 147 section d): the project access that a grant, visibility or owner change
    # replaced, for the live state before the change. `load_actor()` never sets them either.
    # Grant rows that a change removed: they count as present.
    restored_grants: frozenset[ProjectGrant] = frozenset()
    # Grant rows that a change added: they count as absent.
    hidden_grants: frozenset[ProjectGrant] = frozenset()
    # The visibility and the owner of a project before a change, one entry for each project.
    replaced_visibility: frozenset[tuple[uuid.UUID, Visibility]] = frozenset()
    replaced_owners: frozenset[tuple[uuid.UUID, uuid.UUID]] = frozenset()

    def __post_init__(self) -> None:
        if self.restored_grants & self.hidden_grants:
            raise ValueError("a grant cannot count as present and as absent")
        for grant in self.restored_grants | self.hidden_grants:
            if (grant.user_id is None) == (grant.team_id is None):
                raise ValueError("a grant names a user or a team")
        for entries in (self.replaced_visibility, self.replaced_owners):
            if len({project_id for project_id, _value in entries}) != len(entries):
                raise ValueError("one replaced value for each project")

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
