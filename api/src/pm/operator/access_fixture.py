"""The small access fixture (Increment 1): teams, memberships, projects and grants.

`dev-seed` writes it for the four synthetic Dex users, and the tests use the same data. The
rows have fixed UUIDv7 IDs, so a rerun changes nothing and takes no display number.

This module writes protected tables directly. It is the reviewed operator exception of the
import-linter contract (POL-01, ARCHITECTURE.md 4.5).
"""

from __future__ import annotations

import uuid
from collections.abc import Mapping
from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncConnection

from pm.modules.projects.enums import LifecycleStatus, Visibility
from pm.modules.projects.models import project, project_access_grant
from pm.modules.teams.models import team, team_membership
from pm.operator.locks import lock_existing_rows


def _id(number: int) -> uuid.UUID:
    """A fixed, valid UUIDv7 (version 7, RFC 9562 variant)."""
    return uuid.UUID(f"019ae4c0-0000-7000-8000-{number:012x}")


@dataclass(frozen=True)
class FixtureTeam:
    id: uuid.UUID
    name: str
    retired: bool
    members: tuple[str, ...]


@dataclass(frozen=True)
class FixtureProject:
    id: uuid.UUID
    name: str
    visibility: Visibility
    owner: str
    status: LifecycleStatus
    archived: bool
    user_grants: tuple[str, ...] = ()
    team_grants: tuple[str, ...] = ()


TEAMS = (
    FixtureTeam(_id(0x101), "Platform", False, ("owner", "contributor")),
    FixtureTeam(_id(0x102), "Data", False, ("viewer",)),
    FixtureTeam(_id(0x103), "Legacy", True, ("contributor",)),
)

_ORG = Visibility.ORGANISATION
_RESTRICTED = Visibility.RESTRICTED
PROJECTS = (
    FixtureProject(_id(0x201), "Intranet refresh", _ORG, "owner", LifecycleStatus.ACTIVE, False),
    FixtureProject(
        _id(0x202), "Research pipeline", _RESTRICTED, "owner", LifecycleStatus.ACTIVE, False,
        team_grants=("Platform",),
    ),
    FixtureProject(
        _id(0x203), "Finance review", _RESTRICTED, "admin", LifecycleStatus.PLANNED, False,
        user_grants=("viewer",), team_grants=("Legacy",),
    ),
    FixtureProject(
        _id(0x204), "Board pack", _RESTRICTED, "admin", LifecycleStatus.ON_HOLD, False,
        team_grants=("Data",),
    ),
    FixtureProject(
        _id(0x205), "Old pilot", _ORG, "contributor", LifecycleStatus.COMPLETED, True
    ),
    FixtureProject(
        _id(0x206), "Private budget", _RESTRICTED, "owner", LifecycleStatus.PLANNED, False
    ),
)  # fmt: skip

# What each synthetic user sees with the default archive scope (README, tests).
EXPECTED_VISIBLE = {
    "admin": (
        "Intranet refresh",
        "Research pipeline",
        "Finance review",
        "Board pack",
        "Private budget",
    ),
    "owner": ("Intranet refresh", "Research pipeline", "Private budget"),
    "contributor": ("Intranet refresh", "Research pipeline"),
    "viewer": ("Intranet refresh", "Finance review", "Board pack"),
}

# What each synthetic user sees in GET /api/v1/teams, by name (README, tests). Packet 009:
# viewers see the teams that are not retired, with the name and the status only.
EXPECTED_TEAMS = {
    "admin": ("Data", "Legacy", "Platform"),
    "owner": ("Data", "Platform"),
    "contributor": ("Data", "Platform"),
    "viewer": ("Data", "Platform"),
}


def team_id(name: str) -> uuid.UUID:
    (found,) = [fixture.id for fixture in TEAMS if fixture.name == name]
    return found


def project_id(name: str) -> uuid.UUID:
    (found,) = [fixture.id for fixture in PROJECTS if fixture.name == name]
    return found


async def lock_fixture_teams(connection: AsyncConnection) -> None:
    """DEC-29.4 step 5: the existing fixture teams FOR KEY SHARE, in ID order, before any
    membership, grant or task that references them (packet 038)."""
    await lock_existing_rows(connection, team, [fixture.id for fixture in TEAMS])


def _grant_id(project_number: uuid.UUID, index: int) -> uuid.UUID:
    return _id(0x300 + (project_number.int & 0xFF) * 0x10 + index)


async def _seed_teams(
    connection: AsyncConnection, users: Mapping[str, uuid.UUID], actor: uuid.UUID
) -> tuple[int, int]:
    """Return the counts of new teams and new memberships."""
    created = members = 0
    for fixture in TEAMS:
        values = {"name": fixture.name, "retired": fixture.retired}
        result = await connection.execute(
            insert(team)
            .values(id=fixture.id, created_by=actor, updated_by=actor, **values)
            .on_conflict_do_nothing(index_elements=[team.c.id])
            .returning(team.c.id)
        )
        # RETURNING gives a row only for a new team (rowcount is not reliable here).
        created += len(result.all())
        for member in fixture.members:
            result = await connection.execute(
                insert(team_membership)
                .values(team_id=fixture.id, user_id=users[member], created_by=actor)
                .on_conflict_do_nothing()
                .returning(team_membership.c.user_id)
            )
            members += len(result.all())
    return created, members


async def _seed_projects(
    connection: AsyncConnection, users: Mapping[str, uuid.UUID], actor: uuid.UUID
) -> tuple[int, int]:
    """Return the counts of new projects and new grants."""
    existing = set(
        (
            await connection.execute(
                select(project.c.id).where(project.c.id.in_([p.id for p in PROJECTS]))
            )
        ).scalars()
    )
    created = grants = 0
    for fixture in PROJECTS:
        if fixture.id not in existing:
            # A plain INSERT, so the display number comes from the sequence only for new rows.
            await connection.execute(
                project.insert().values(
                    id=fixture.id,
                    name=fixture.name,
                    owner_id=users[fixture.owner],
                    visibility=fixture.visibility.value,
                    lifecycle_status=fixture.status.value,
                    archived=fixture.archived,
                    created_by=actor,
                    updated_by=actor,
                )
            )
            created += 1
        grants += await _seed_grants(connection, fixture, users, actor)
    return created, grants


async def _seed_grants(
    connection: AsyncConnection,
    fixture: FixtureProject,
    users: Mapping[str, uuid.UUID],
    actor: uuid.UUID,
) -> int:
    """Return the count of new grants."""
    grantees = [{"user_id": users[name]} for name in fixture.user_grants]
    grantees += [{"team_id": team_id(name)} for name in fixture.team_grants]
    inserted = 0
    for index, grantee in enumerate(grantees):
        result = await connection.execute(
            insert(project_access_grant)
            .values(
                id=_grant_id(fixture.id, index),
                project_id=fixture.id,
                created_by=actor,
                **grantee,
            )
            .on_conflict_do_nothing()
            .returning(project_access_grant.c.id)
        )
        inserted += len(result.all())
    return inserted


async def seed_access_fixture(
    connection: AsyncConnection, users: Mapping[str, uuid.UUID], actor: uuid.UUID
) -> tuple[int, int, int]:
    """Write the fixture for the users `admin`, `owner`, `contributor` and `viewer`.

    `actor` is the profile recorded in `created_by`. Return the counts of new teams, new
    projects and new access rows (memberships and grants, AC-25 rule 20). A rerun returns
    (0, 0, 0) and changes nothing.
    """
    teams, members = await _seed_teams(connection, users, actor)
    projects, grants = await _seed_projects(connection, users, actor)
    return teams, projects, members + grants
