"""The dedicated person-field fixture of FIX-01 (N-021, packet 112).

The 12 accounts of the small profile cannot supply 20 and 21 distinct people for one person
field. This fixture adds 21 enabled Contributors, who are eligible for the person picker (CF-08,
CF-16). AT-122 uses them for the 20-person and 21-person cases. Packet 094 added the same people
as a test helper. Packet 112 moves them here, so the tests and the Increment 3 fixture share one
definition (`api/tests/person_support.py` calls `seed_picker_people()`).

The identities are synthetic, with a fixed ID, name, subject and e-mail address for each index.
Person 1 is a member of Platform, Data and the retired Legacy team. Every other odd person is a
member of Platform. A rerun changes nothing.

This module writes protected tables directly. It is a reviewed operator exception of the
import-linter contract (POL-01, ARCHITECTURE.md 4.5). Development and tests only.
"""

from __future__ import annotations

import datetime
import uuid
from typing import Any

from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncConnection

from pm.auth.models import Role, user
from pm.modules.teams.models import team_membership
from pm.operator.access_fixture import team_id

PICKER_PEOPLE = 21


def picker_person_id(index: int) -> uuid.UUID:
    """A fixed, valid UUIDv7 (version 7, RFC 9562 variant) for each index from 1."""
    return uuid.UUID(f"019ae4c0-0000-7000-8000-{0x600 + index:012x}")


def picker_person_name(index: int) -> str:
    return f"Picker person {index:02d}"


def _teams(index: int) -> list[str]:
    if index == 1:
        return ["Platform", "Data", "Legacy"]
    return ["Platform"] if index % 2 == 1 else []


async def seed_picker_people(
    connection: AsyncConnection,
    issuer: str,
    count: int = PICKER_PEOPLE,
    actor: uuid.UUID | None = None,
    joined: datetime.datetime | None = None,
) -> list[uuid.UUID]:
    """Write `count` enabled Contributors and their memberships. Return their IDs in index
    order. `actor` is `created_by` of the memberships, or the person when it is None.

    `joined` is the time of the user and membership rows. The Increment 3 fixture passes a time
    from its reference clock. The packet 094 tests pass none, so the database time applies, as
    for the users and memberships of the access fixture."""
    times: dict[str, Any] = {} if joined is None else {"created_at": joined}
    ids = []
    for index in range(1, count + 1):
        person = picker_person_id(index)
        await connection.execute(
            insert(user)
            .values(
                id=person,
                okta_issuer=issuer,
                okta_subject=f"picker-{index:02d}",
                name=picker_person_name(index),
                email=f"picker{index:02d}@example.invalid",
                role=Role.CONTRIBUTOR.value,
                **times,
                **({} if joined is None else {"updated_at": joined}),
            )
            .on_conflict_do_nothing()
        )
        for name in _teams(index):
            await connection.execute(
                insert(team_membership)
                .values(team_id=team_id(name), user_id=person, created_by=actor or person, **times)
                .on_conflict_do_nothing()
            )
        ids.append(person)
    return ids
