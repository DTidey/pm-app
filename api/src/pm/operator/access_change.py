"""The operator transactions that change access (AC-25 rule 20, AC-28, packet 038).

`admin-bootstrap` and `dev-seed` write roles, memberships and grants. Each transaction takes
`disclosure_revision` FOR UPDATE as its first statement (step 1 of DEC-29.4), so it is ordered
with every protected write and every other access change. It takes the lock before it knows
whether it changes access, because a later upgrade from FOR SHARE is not allowed. It increments
the revision once, only when it changed access, which also adds one `access.changed` event
(packet 026). The events go to the outbox as the last lock before the commit (step 6), as in
`run_protected_write()`.
"""

from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncConnection

from pm.auth.bootstrap import BOOTSTRAP_ACTION, BootstrapOutcome, bootstrap_administrator
from pm.auth.models import Role
from pm.live.outbox import OutboxEvents, publish
from pm.operator.access_fixture import lock_fixture_teams
from pm.operator.demo_fixture import lock_demo_columns, lock_fixture_projects
from pm.operator.dev_seed import seed_demo, seed_fixture, seed_roles
from pm.policy.write import bump_disclosure_revision, lock_disclosure_revision

# One `dev-seed` run can change many roles, memberships and grants. Its one `access.changed`
# event names no ID: a consumer treats it as a change of the whole access state.
DEV_SEED_KIND = "dev_seed"


async def admin_bootstrap(
    connection: AsyncConnection, issuer: str, subject: str, operator_account: str
) -> BootstrapOutcome:
    """The `admin-bootstrap` transaction. `created` and `promoted` increment the revision and
    publish `access.changed` with the role before and after (`from_role` is None for a new
    profile), like a role change through the API."""
    await lock_disclosure_revision(connection, exclusive=True)
    outcome, profile = await bootstrap_administrator(connection, issuer, subject, operator_account)
    events = OutboxEvents()
    if outcome.changes_access:
        created = outcome is BootstrapOutcome.CREATED
        change = {
            "kind": BOOTSTRAP_ACTION,
            "user_id": profile.id,
            "from_role": None if created else profile.role.value,
            "to_role": Role.SERVICE_ADMINISTRATOR.value,
        }
        await bump_disclosure_revision(connection, events, change)
    await publish(connection, events)
    return outcome


async def dev_seed(
    connection: AsyncConnection, issuer: str, operator_account: str
) -> dict[str, str]:
    """The `dev-seed` transaction: roles, then the access fixture, then the demo fixture.

    Locks only go forward in DEC-29.4: the revision row (1), the existing fixture projects (2),
    every demo column lock (3), the `user` rows of seed_roles() and then the existing fixture
    teams (5), the outbox (6). Each set is in ID or key order.

    One increment and one `access.changed` in total when a role changed, or a membership or grant
    is new. Return the result for each
    user, `fixture` and `demo`.
    """
    await lock_disclosure_revision(connection, exclusive=True)
    await lock_fixture_projects(connection)
    await lock_demo_columns(connection)
    results, changed = await seed_roles(connection, issuer, operator_account)
    await lock_fixture_teams(connection)
    results["fixture"], fixture_changed = await seed_fixture(connection, issuer)
    results["demo"], demo_changed = await seed_demo(connection, issuer)
    events = OutboxEvents()
    if changed or fixture_changed or demo_changed:
        await bump_disclosure_revision(connection, events, {"kind": DEV_SEED_KIND})
    await publish(connection, events)
    return results
