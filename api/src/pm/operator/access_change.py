"""The operator transactions that change access (AC-25 rule 20, AC-28, packet 038).

`admin-bootstrap` and `dev-seed` write roles, memberships and grants. Each transaction takes
`disclosure_revision` FOR UPDATE as its first statement (step 1 of DEC-29.4), so it is ordered
with every protected write and every other access change. It takes the lock before it knows
whether it changes access, because a later upgrade from FOR SHARE is not allowed. It increments
the revision once, at the end, only when it changed access.
"""

from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncConnection

from pm.auth.bootstrap import BootstrapOutcome, bootstrap_administrator
from pm.operator.dev_seed import seed_demo, seed_fixture, seed_roles
from pm.policy.write import bump_disclosure_revision, lock_disclosure_revision


async def admin_bootstrap(
    connection: AsyncConnection, issuer: str, subject: str, operator_account: str
) -> BootstrapOutcome:
    """The `admin-bootstrap` transaction. `created` and `promoted` increment the revision."""
    await lock_disclosure_revision(connection, exclusive=True)
    outcome = await bootstrap_administrator(connection, issuer, subject, operator_account)
    if outcome.changes_access:
        await bump_disclosure_revision(connection)
    return outcome


async def dev_seed(
    connection: AsyncConnection, issuer: str, operator_account: str
) -> dict[str, str]:
    """The `dev-seed` transaction: roles, then the access fixture, then the demo fixture.

    One increment in total when a role changed, or a membership or grant is new. Return the
    result for each user, `fixture` and `demo`.
    """
    await lock_disclosure_revision(connection, exclusive=True)
    results, changed = await seed_roles(connection, issuer, operator_account)
    results["fixture"], fixture_changed = await seed_fixture(connection, issuer)
    results["demo"], demo_changed = await seed_demo(connection, issuer)
    if changed or fixture_changed or demo_changed:
        await bump_disclosure_revision(connection)
    return results
