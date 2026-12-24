"""The SQL value forms of the board custom field keys match the value normaliser -- packet 097
review round 3.

`field_filters.DATE_FORM` and `field_filters.USER_ID_FORM` are PostgreSQL regular expressions.
They repeat the forms that `pm.modules.fields.values` compiles for the stored values
(ARCHITECTURE.md 5.2). PostgreSQL itself applies each SQL form here (`~`), so the test checks
the real operator.
"""

from __future__ import annotations

import re

import pytest

from access_support import World, value
from pm.modules.boards.field_filters import DATE_FORM, USER_ID_FORM
from pm.modules.fields import values

SAMPLES = [
    "2026-01-10",
    "2026-13-01",  # the form only: both accept it, the date check is not a form check
    "0001-01-01",
    "2026-1-01",
    "20260101",
    "2026-01-10\n",
    " 2026-01-10",
    "２０２６-01-10",  # full-width digits
    "hello",
    "",
    "01a2a3f2-64ed-7750-b8b3-96596f507e0a",
    "01A2A3F2-64ED-7750-B8B3-96596F507E0A",
    "01a2a3f2-64ed-7750-b8b3-96596f507e0",  # one character short
    "01a2a3f2-64ed-7750-b8b3-96596f507e0aa",  # one character long
    "01a2a3f264ed7750b8b396596f507e0a",  # no hyphens
    "{01a2a3f2-64ed-7750-b8b3-96596f507e0a}",
    "01a2a3f2-64ed-7750-b8b3-96596f507e0a\n",
    "g1a2a3f2-64ed-7750-b8b3-96596f507e0a",
]


# Round 3: the SQL forms accept and refuse the same strings as the compiled forms of values.py
@pytest.mark.parametrize(
    ("sql_form", "compiled"),
    [(DATE_FORM, values.DATE_FORM), (USER_ID_FORM, values.USER_ID_FORM)],
    ids=["date", "user-id"],
)
async def test_sql_forms_match_value_forms(
    world: World, sql_form: str, compiled: re.Pattern[str]
) -> None:
    for sample in SAMPLES:
        in_sql = await value(
            world.engine, "SELECT CAST(:s AS text) ~ CAST(:p AS text)", s=sample, p=sql_form
        )
        in_python = compiled.fullmatch(sample) is not None
        assert in_sql is in_python, repr(sample)
