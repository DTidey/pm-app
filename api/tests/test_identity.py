"""The profile lookup by (issuer, subject) only (ID-01, AC-01) -- packet 007-identity-sessions.

AC5 (AT-20, AT-21, AT-22). The database tests use the runtime role of the application.
"""

from __future__ import annotations

import ast
import asyncio
from pathlib import Path

from fastapi import FastAPI
from sqlalchemy import Engine

from fake_issuer import FakeIssuer
from identity_support import Browser, execute, scalar, sign_in
from pm.auth.identity import sign_in_profile
from pm.auth.models import Role

PM_SRC = Path(__file__).parents[1] / "src" / "pm"
ISSUER = "https://issuer.test.invalid"


# AC5 (AT-20, AT-22, AC-01): the first sign-in creates a Portfolio viewer and nothing else
async def test_first_sign_in_creates_viewer(
    browser: Browser, issuer: FakeIssuer, clean_identity: Engine
) -> None:
    await sign_in(browser, issuer, "subject-1", email="ada@example.invalid", name="Ada")
    row = scalar(
        clean_identity,
        'SELECT row(okta_issuer, okta_subject, name, email, role, suspended)::text FROM "user"',
    )
    assert row == f"({ISSUER},subject-1,Ada,ada@example.invalid,portfolio_viewer,f)"


# AC5 (AT-21): the same subject with a changed email keeps one profile and updates the email
async def test_changed_email_keeps_one_profile(
    browser: Browser, issuer: FakeIssuer, clean_identity: Engine
) -> None:
    await sign_in(browser, issuer, "subject-1", email="old@example.invalid")
    first_id = scalar(clean_identity, 'SELECT id FROM "user"')
    execute(clean_identity, "UPDATE \"user\" SET role = 'contributor'")
    await sign_in(Browser(browser.app), issuer, "subject-1", email="new@example.invalid")
    assert scalar(clean_identity, 'SELECT count(*) FROM "user"') == 1
    assert scalar(clean_identity, 'SELECT id FROM "user"') == first_id
    assert scalar(clean_identity, 'SELECT email FROM "user"') == "new@example.invalid"
    # Sign-in never changes the role.
    assert scalar(clean_identity, 'SELECT role FROM "user"') == "contributor"


# AC5 (ID-01): the same email with another subject is another person, with no role transfer
async def test_same_email_other_subject_is_another_profile(
    browser: Browser, issuer: FakeIssuer, clean_identity: Engine
) -> None:
    email = "reused@example.invalid"
    await sign_in(browser, issuer, "leaver-subject", email=email)
    execute(clean_identity, "UPDATE \"user\" SET role = 'service_administrator'")
    await sign_in(Browser(browser.app), issuer, "new-subject", email=email)
    roles = scalar(
        clean_identity,
        "SELECT string_agg(okta_subject || '=' || role, ',' ORDER BY okta_subject) FROM \"user\"",
    )
    assert roles == "leaver-subject=service_administrator,new-subject=portfolio_viewer"


# AC5 (ID-01): the same subject from another issuer is another person
async def test_same_subject_other_issuer_is_another_profile(
    app: FastAPI, clean_identity: Engine
) -> None:
    async with app.state.engine.begin() as connection:
        one = await sign_in_profile(connection, ISSUER, "s", "A", None)
        two = await sign_in_profile(connection, "https://other.test.invalid", "s", "A", None)
    assert one.id != two.id
    assert scalar(clean_identity, 'SELECT count(*) FROM "user"') == 2


# AC5 (AT-21): concurrent first sign-ins of one person resolve to one profile
async def test_concurrent_first_sign_ins_make_one_profile(
    app: FastAPI, clean_identity: Engine
) -> None:
    async def one_sign_in(index: int) -> object:
        async with app.state.engine.begin() as connection:
            profile = await sign_in_profile(
                connection, ISSUER, "racer", f"Name {index}", f"r{index}@example.invalid"
            )
            await asyncio.sleep(0.05)  # hold the transaction open while the others insert
            return profile.id

    ids = await asyncio.gather(*(one_sign_in(index) for index in range(8)))
    assert len(set(ids)) == 1
    assert scalar(clean_identity, 'SELECT count(*) FROM "user"') == 1
    assert scalar(clean_identity, 'SELECT role FROM "user"') == Role.PORTFOLIO_VIEWER.value


# AC5 (AT-21): concurrent first callbacks through HTTP also make one profile
async def test_concurrent_callbacks_make_one_profile(
    app: FastAPI, issuer: FakeIssuer, clean_identity: Engine
) -> None:
    browsers = [Browser(app) for _ in range(5)]
    results = await asyncio.gather(*(sign_in(b, issuer, "racer") for b in browsers))
    assert [r.status for r in results] == [303] * 5
    assert scalar(clean_identity, 'SELECT count(*) FROM "user"') == 1
    assert scalar(clean_identity, "SELECT count(*) FROM session") == 5


def _email_lookups(root: Path) -> list[str]:
    """Code that compares the email column, for example `user.c.email == x` or `WHERE email`."""
    found = []
    for path in root.rglob("*.py"):
        text = path.read_text(encoding="utf-8")
        for node in ast.walk(ast.parse(text)):
            if isinstance(node, ast.Compare):
                parts = [node.left, *node.comparators]
                if any(isinstance(p, ast.Attribute) and p.attr == "email" for p in parts):
                    found.append(f"{path.name}:{node.lineno}")
            if isinstance(node, ast.Constant) and isinstance(node.value, str):
                lowered = " ".join(node.value.lower().split())
                if "where email" in lowered or "email =" in lowered:
                    found.append(f"{path.name}:{node.lineno}")
    return found


# AC5 (ID-01): no code compares the email column, so there is no email lookup path
def test_no_email_lookup_in_source() -> None:
    assert _email_lookups(PM_SRC) == []


# AC5 adversarial: the scan finds an email-only lookup that someone adds to the code
def test_adversarial_email_lookup_detected(tmp_path: Path) -> None:
    (tmp_path / "orm.py").write_text(
        "def find(user, email):\n    return select(user).where(user.c.email == email)\n",
        encoding="utf-8",
    )
    (tmp_path / "raw.py").write_text(
        "SQL = 'SELECT id FROM \"user\" WHERE email = :email'\n", encoding="utf-8"
    )
    (tmp_path / "clean.py").write_text("NAME = 'email'\n", encoding="utf-8")
    assert sorted(_email_lookups(tmp_path)) == ["orm.py:2", "raw.py:1"]
