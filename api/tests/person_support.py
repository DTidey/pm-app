"""The dedicated person-field fixture and helpers -- packet 094-person-fields-api.

FIX-01, N-021 (06-delivery-and-acceptance, section 4): the 12 accounts of the small profile
cannot supply 20 and 21 distinct people for one person field. This fixture adds 21 enabled
Contributors, who are eligible for the person picker (CF-08, CF-16). AT-122 uses them for the
20-person and 21-person cases. The identities are synthetic, with a fixed name and e-mail address
for each index. The fixture writes no account of the small profile and no demo data.
"""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine

from access_support import TEST_ISSUER, get
from admin_support import send
from asgi_client import Result
from detail_support import DATA, LEGACY, PLATFORM, add_member
from identity_support import Browser
from pm.auth.models import Role

PICKER_PEOPLE = 21
CANDIDATE_KEYS = {"id", "name", "teams"}
PAGE_KEYS = {"items", "next_cursor"}


def person_name(index: int) -> str:
    return f"Picker person {index:02d}"


async def seed_people(engine: AsyncEngine, count: int = PICKER_PEOPLE) -> list[uuid.UUID]:
    """`count` enabled Contributors, in index order. Person 1 is a member of Platform, Data and
    the retired Legacy team. Every other odd person is a member of Platform."""
    ids = []
    async with engine.begin() as connection:
        for index in range(1, count + 1):
            user_id = uuid.uuid7()
            await connection.execute(
                text(
                    'INSERT INTO "user" (id, okta_issuer, okta_subject, name, email, role)'
                    " VALUES (:id, :issuer, :subject, :name, :email, :role)"
                ),
                {
                    "id": user_id,
                    "issuer": TEST_ISSUER,
                    "subject": f"picker-{index:02d}",
                    "name": person_name(index),
                    "email": f"picker{index:02d}@example.invalid",
                    "role": Role.CONTRIBUTOR.value,
                },
            )
            ids.append(user_id)
    for index, user_id in enumerate(ids, start=1):
        if index % 2 == 1:
            await add_member(engine, PLATFORM, user_id)
        if index == 1:
            await add_member(engine, DATA, user_id)
            await add_member(engine, LEGACY, user_id)
    return ids


async def people(browser: Browser, query: str) -> Result:
    return await get(browser, "/api/v1/people", query)


async def suspend(admin: Browser, user_id: uuid.UUID) -> None:
    result = await send(admin, "POST", f"/api/v1/users/{user_id}/suspend")
    assert result.status == 200, result.body


def ids(values: list[Any]) -> list[str]:
    return [str(item) for item in values]
