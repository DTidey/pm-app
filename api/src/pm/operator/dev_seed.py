"""Development only: map the synthetic Dex users to roles by (issuer, subject) (LOCAL-01), then
write the access fixture for them (packet 008) and the demo fixture (packet 012).

Never by email. The subjects are the `sub` values that Dex puts in its ID tokens. Dex encodes the
static user ID and the connector ID `local` as a protobuf message, then base64url without
padding. A Docker test compares these values with real Dex tokens.
"""

from __future__ import annotations

import base64
import uuid
from urllib.parse import urlsplit

from sqlalchemy import select, tuple_
from sqlalchemy.ext.asyncio import AsyncConnection

from pm.auth.bootstrap import promote_administrator, write_audit
from pm.auth.identity import insert_profile, lock_profiles, set_role
from pm.auth.models import Role, user
from pm.operator.access_fixture import seed_access_fixture
from pm.operator.demo_fixture import seed_demo_fixture

DEX_HOST = "pm.localhost"
DEFAULT_DEV_HTTPS_PORT = 8443
DEX_CONNECTOR = "local"
MAX_PORT = 65535
SEED_ACTION = "dev_seed_role"

# Username: (Dex userID in deploy/dex/config.dev.yaml, role)
DEV_USERS: dict[str, tuple[str, Role]] = {
    "admin": ("00000000-0000-4000-8000-000000000001", Role.SERVICE_ADMINISTRATOR),
    "owner": ("00000000-0000-4000-8000-000000000002", Role.CONTRIBUTOR),
    "contributor": ("00000000-0000-4000-8000-000000000003", Role.CONTRIBUTOR),
    "viewer": ("00000000-0000-4000-8000-000000000004", Role.PORTFOLIO_VIEWER),
}


def dex_issuer(port: int = DEFAULT_DEV_HTTPS_PORT) -> str:
    """The Dex issuer of the dev profile on this port (PM_DEV_HTTPS_PORT, packet 015)."""
    return f"https://{DEX_HOST}:{port}/dex"


DEX_ISSUER = dex_issuer()


def is_dex_issuer(issuer: str, public_origin: str | None = None) -> bool:
    """True only for the exact form https://pm.localhost:<port>/dex with a port 1-65535, or
    for exactly <public_origin>/dex when the public origin of DEC-51 is set (packet 066).

    OperatorSettings has already checked the form of the public origin.
    """
    if public_origin is not None and issuer == f"{public_origin}/dex":
        return True
    try:
        port = urlsplit(issuer).port
    except ValueError:
        return False
    return port is not None and 0 < port <= MAX_PORT and issuer == dex_issuer(port)


def _field(number: int, value: str) -> bytes:
    data = value.encode("utf-8")
    return bytes([number << 3 | 2, len(data)]) + data


def dex_subject(user_id: str, connector: str = DEX_CONNECTOR) -> str:
    """The Dex `sub` claim: IDTokenSubject{user_id = 1, conn_id = 2}, base64url, no padding."""
    message = _field(1, user_id) + _field(2, connector)
    return base64.urlsafe_b64encode(message).decode("ascii").rstrip("=")


async def seed_roles(
    connection: AsyncConnection, issuer: str, operator_account: str
) -> tuple[dict[str, str], bool]:
    """Give each synthetic user of this Dex issuer its role. Return the result for each user,
    and True when a role changed (AC-25 rule 20). A new profile with the default role is not a
    role change.

    DEC-29.4 step 5: first insert the missing profiles (no lock on an existing row), then lock
    all synthetic profiles in one statement, in ID order, then write the roles (packet 038).
    """
    subjects = {name: dex_subject(user_id) for name, (user_id, _) in DEV_USERS.items()}
    created = {name: await insert_profile(connection, issuer, s) for name, s in subjects.items()}
    profiles = await lock_profiles(connection, issuer, list(subjects.values()))
    results = {}
    changed = False
    for username, (_user_id, role) in DEV_USERS.items():
        subject, profile = subjects[username], profiles[subjects[username]]
        if role is Role.SERVICE_ADMINISTRATOR:
            outcome = await promote_administrator(
                connection, profile, created[username], issuer, subject, operator_account
            )
            results[username] = outcome.value
            changed |= outcome.changes_access
            continue
        if profile.role is role:
            results[username] = "unchanged"
            continue
        await set_role(connection, profile.id, role)
        details = {"role": role.value, "issuer": issuer, "subject": subject}
        await write_audit(connection, SEED_ACTION, operator_account, profile.id, details)
        results[username] = f"role {role.value}"
        changed = True
    return results, changed


async def _dev_user_ids(connection: AsyncConnection, issuer: str) -> dict[str, uuid.UUID]:
    """The profile IDs of the synthetic users, found by (issuer, subject) only."""
    keys = {(issuer, dex_subject(user_id)): name for name, (user_id, _) in DEV_USERS.items()}
    rows = await connection.execute(
        select(user.c.id, user.c.okta_issuer, user.c.okta_subject).where(
            tuple_(user.c.okta_issuer, user.c.okta_subject).in_(list(keys))
        )
    )
    return {keys[(row.okta_issuer, row.okta_subject)]: row.id for row in rows}


async def seed_fixture(connection: AsyncConnection, issuer: str) -> tuple[str, bool]:
    """Write the access fixture after seed_roles(). The admin profile is `created_by`.

    Return the result, and True when a membership or a grant is new (AC-25 rule 20).
    """
    users = await _dev_user_ids(connection, issuer)
    teams, projects, access = await seed_access_fixture(connection, users, users["admin"])
    if teams == projects == 0:
        return "unchanged", access > 0
    return f"created {teams} teams and {projects} projects", access > 0


async def seed_demo(connection: AsyncConnection, issuer: str) -> tuple[str, bool]:
    """Write the demo fixture after seed_fixture(). The admin profile is `created_by`.

    Return the result, and True when a grant is new (AC-25 rule 20).
    """
    users = await _dev_user_ids(connection, issuer)
    projects, tasks, grants = await seed_demo_fixture(connection, users, users["admin"])
    if projects == tasks == 0:
        return "unchanged", grants > 0
    return f"created {projects} projects and {tasks} tasks", grants > 0
