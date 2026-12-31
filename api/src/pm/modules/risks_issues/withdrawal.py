"""Risk/issue withdrawal and restoration (packet 159, spec 147 section b, PUB-01, AC-20).

Both run in the access-change mode with the DEC-62.15 timeouts. AC-25 rule 20 lists them as
disclosure revision triggers, so each calls `bump_disclosure_revision()` with the project ID in
the same transaction. Each appends one revision with the current text and the reason, and one
history entry without text. LIF-03: every project state, an archived project too.
"""

from __future__ import annotations

import uuid

from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine

from pm.common.problems import RISK_ISSUE_NOT_WITHDRAWN, ConflictError
from pm.live.enums import Change
from pm.live.outbox import project_changed
from pm.modules.activity.enums import ActivityAction
from pm.modules.risks_issues.enums import AccessKind, RevisionKind
from pm.modules.risks_issues.reading import read_risk_issue
from pm.modules.risks_issues.schemas import RiskIssueView
from pm.modules.risks_issues.service import (
    Revision,
    access_write,
    append_revision,
    bump,
    checked_risk_issue,
    history,
    locked_risk_issue,
    update_row,
)
from pm.policy.actions import Action, authorize
from pm.policy.actor import Actor
from pm.policy.errors import ForbiddenError
from pm.policy.write import WriteAuthority


async def withdraw_risk_issue(
    engine: AsyncEngine, actor: Actor, risk_issue_id: uuid.UUID, expected: int, reason: str
) -> None:
    """PUB-01: the owner or an administrator withdraws with a reason. The risk/issue leaves every
    ordinary read, the register and the unresolved counts (PUB-03). Its text stays for
    administrators (AC-20). A withdrawn one: 409 for an administrator, 404 for others. A stale
    `If-Match`: 409 `revision_conflict` (CON-01)."""

    async def work(connection: AsyncConnection, authority: WriteAuthority) -> None:
        fresh = authority.actor
        action = Action.RISK_ISSUE_CORRECT
        row = await checked_risk_issue(connection, fresh, risk_issue_id, action, expected)
        values = {"withdrawn": True, "withdrawn_by": fresh.user_id}
        at = await update_row(connection, authority, row, values, ("withdrawn_at",))
        revision = Revision(RevisionKind.WITHDRAWN, row._mapping, fresh.user_id, reason)
        await append_revision(connection, row.id, revision, at)
        await history(connection, authority, row, ActivityAction.RISK_ISSUE_WITHDRAWN, {})
        await bump(connection, authority, row, AccessKind.WITHDRAWN)
        project_changed(authority.events, row.project_id, Change.WITHDRAWN, [])

    await access_write(engine, actor, work)


async def restore_risk_issue(
    engine: AsyncEngine, actor: Actor, risk_issue_id: uuid.UUID, reason: str
) -> RiskIssueView:
    """AC-20, PUB-01: administrators only, with a reason. The restoration is audited by its
    revision and its history entry. A risk/issue that is not withdrawn: 409
    `risk_issue_not_withdrawn`. No `If-Match`, as for progress updates: the state check orders two
    restorations."""

    async def work(connection: AsyncConnection, authority: WriteAuthority) -> RiskIssueView:
        fresh = authority.actor
        row, record = await locked_risk_issue(connection, fresh, risk_issue_id)
        if not authorize(fresh, Action.RISK_ISSUE_RESTORE, record):
            raise ForbiddenError()
        if not row.withdrawn:
            raise ConflictError(RISK_ISSUE_NOT_WITHDRAWN)
        at = await update_row(connection, authority, row, {"withdrawn": False})
        revision = Revision(RevisionKind.RESTORED, row._mapping, fresh.user_id, reason)
        await append_revision(connection, row.id, revision, at)
        await history(connection, authority, row, ActivityAction.RISK_ISSUE_RESTORED, {})
        await bump(connection, authority, row, AccessKind.RESTORED)
        project_changed(authority.events, row.project_id, Change.RISKS_ISSUES, [])
        return await read_risk_issue(connection, fresh, risk_issue_id)

    return await access_write(engine, actor, work)
