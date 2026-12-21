"""Increment 2 Gap cases of last-administrator recovery -- packet 078 (DEC-50.7, DEC-50.5).

AT-111.2 (C, AC-16, DEC-41.2): administrators A and B are both enabled. A suspends B, then A
tries to downgrade their own role. The service refuses with `409 last_administrator`. AT-111.7
(P, section 2.7, AC-16): the administrator audit records the suspension of B. DEC-50.5: the
refused downgrade writes no audit row, so AT-111.8 is not a case.
"""

from __future__ import annotations

import pytest
from fastapi import FastAPI

from access_support import World, run
from admin_support import audit_rows, revision, role_of, send
from test_users_api import LAST_ADMINISTRATOR


async def _two_administrators(world: World) -> None:
    """The fixture "admin" is A. "owner" becomes B, an enabled administrator."""
    await run(world.engine, "UPDATE \"user\" SET role = 'service_administrator' WHERE id = :id",
              id=world.users["owner"])  # fmt: skip


# AT-111.2 and AT-111.7: A suspends B at once (AT-111.1), then A tries each downgrade of their
# own role. Each attempt gets 409 last_administrator and changes nothing. The audit holds one row,
# the suspension of B by A, and no row for the refused downgrades.
@pytest.mark.parametrize("role", ["contributor", "portfolio_viewer"])
async def test_at111_2_7_suspend_then_refused_downgrade(
    app: FastAPI, world: World, role: str
) -> None:
    await _two_administrators(world)
    admin = await world.browser(app, "admin")
    b_id, a_id = world.users["owner"], world.users["admin"]
    suspended = await send(admin, "POST", f"/api/v1/users/{b_id}/suspend")
    assert (suspended.status, suspended.json()["suspended"]) == (200, True), suspended.body
    before = await revision(world.engine)
    refused = await send(admin, "PATCH", f"/api/v1/users/{a_id}", {"role": role})
    assert (refused.status, refused.json()) == (409, LAST_ADMINISTRATOR)
    assert refused.header("content-type") == "application/problem+json"
    assert await role_of(world.engine, a_id) == "service_administrator"
    assert await revision(world.engine) == before
    (row,) = await audit_rows(world.engine)
    assert row["action"] == "user.suspended"
    assert row["operator_account"] == f"api:{a_id}"
    assert row["target_user_id"] == str(b_id)
    assert row["details"] == {"revoked_sessions": 0}
    assert row["occurred_at"] is not None


# AT-111.7 adversarial: B had an open session. The audit row of the suspension counts the
# revoked session, and the next request of B gets 401.
async def test_at111_7_audit_counts_revoked_session(app: FastAPI, world: World) -> None:
    await _two_administrators(world)
    b_browser = await world.browser(app, "owner")
    admin = await world.browser(app, "admin")
    path = f"/api/v1/users/{world.users['owner']}/suspend"
    assert (await send(admin, "POST", path)).status == 200
    (row,) = await audit_rows(world.engine)
    assert (row["action"], row["target_user_id"]) == ("user.suspended", str(world.users["owner"]))
    assert row["details"] == {"revoked_sessions": 1}
    assert (await b_browser.me()).status == 401
