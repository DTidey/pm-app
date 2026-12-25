"""The dedicated person-field fixture and helpers -- packet 094-person-fields-api.

FIX-01, N-021 (06-delivery-and-acceptance, section 4): the 12 accounts of the small profile
cannot supply 20 and 21 distinct people for one person field. This fixture adds 21 enabled
Contributors, who are eligible for the person picker (CF-08, CF-16). AT-122 uses them for the
20-person and 21-person cases. The identities are synthetic, with a fixed ID, name and e-mail
address for each index. The fixture writes no account of the small profile and no demo data.
Packet 112 moves the people to `pm.operator.fields_people`, so the Increment 3 fixture uses them.
"""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy.ext.asyncio import AsyncEngine

from access_support import TEST_ISSUER, get
from admin_support import send
from asgi_client import Result
from identity_support import Browser
from pm.operator.fields_people import PICKER_PEOPLE as PICKER_PEOPLE
from pm.operator.fields_people import picker_person_name, seed_picker_people

CANDIDATE_KEYS = {"id", "name", "teams"}
PAGE_KEYS = {"items", "next_cursor"}


def person_name(index: int) -> str:
    return picker_person_name(index)


async def seed_people(engine: AsyncEngine, count: int = PICKER_PEOPLE) -> list[uuid.UUID]:
    """`count` enabled Contributors, in index order. Person 1 is a member of Platform, Data and
    the retired Legacy team. Every other odd person is a member of Platform. Packet 112: the
    people come from the operator fixture `pm.operator.fields_people` (FIX-01, N-021)."""
    async with engine.begin() as connection:
        return await seed_picker_people(connection, TEST_ISSUER, count)


async def people(browser: Browser, query: str) -> Result:
    return await get(browser, "/api/v1/people", query)


async def suspend(admin: Browser, user_id: uuid.UUID) -> None:
    result = await send(admin, "POST", f"/api/v1/users/{user_id}/suspend")
    assert result.status == 200, result.body


def ids(values: list[Any]) -> list[str]:
    return [str(item) for item in values]
