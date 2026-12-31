"""`GET /api/v1/projects/{project_id}/responsible-candidates?q=` (packet 159, spec 147 section b,
Decision 10).

C (DEC-10): "A selected responsible person must be active and able to view the project." The
candidates come from `responsible_candidates()`: unsuspended users who can read the project,
Portfolio viewers included. New (spec 147): only a manager of the project calls it. Other callers
get the answer of a missing record. Each candidate holds the user ID and the name only, 20 for
each page in name order. A read in `actor_snapshot()`: no lock.
"""

from __future__ import annotations

import uuid

from sqlalchemy import tuple_
from sqlalchemy.ext.asyncio import AsyncEngine

from pm.auth.models import user
from pm.common.pagination import (
    InvalidCursorError,
    decode_cursor,
    encode_cursor,
    key_parts,
    uuid_key,
)
from pm.modules.risks_issues.enums import CANDIDATE_PAGE
from pm.modules.risks_issues.reading import readable_project
from pm.modules.risks_issues.schemas import Candidate, CandidatePage
from pm.policy.actions import Action, authorize
from pm.policy.actor import Actor
from pm.policy.errors import NotFoundError
from pm.policy.selectors import responsible_candidates
from pm.policy.snapshot import actor_snapshot


def cursor_context(project_id: uuid.UUID) -> str:
    """The cursor context of the candidates of one project. The anchor must be in the same
    filtered set (packet 019 rule), so a cursor of another search gives 400 `invalid_cursor`."""
    return f"responsible:{project_id}"


async def candidate_page(
    engine: AsyncEngine, actor: Actor, project_id: uuid.UUID, text: str | None, cursor: str | None
) -> CandidatePage:
    context = cursor_context(project_id)
    async with actor_snapshot(engine, actor.user_id) as (connection, actor):
        record = await readable_project(connection, actor, project_id)
        if not authorize(actor, Action.RISK_ISSUE_CANDIDATES_READ, record):
            raise NotFoundError()
        statement = responsible_candidates(project_id)
        if text is not None:
            statement = statement.where(user.c.name.icontains(text, autoescape=True))
        page = statement.order_by(user.c.name, user.c.id).limit(CANDIDATE_PAGE + 1)
        if cursor is not None:
            (after,) = key_parts(decode_cursor(cursor, context), 1)
            anchor_statement = statement.where(user.c.id == uuid_key(after))
            anchor = (await connection.execute(anchor_statement)).one_or_none()
            if anchor is None:
                raise InvalidCursorError()
            page = page.where(tuple_(user.c.name, user.c.id) > tuple_(anchor.name, anchor.id))
        rows = (await connection.execute(page)).all()
    shown = rows[:CANDIDATE_PAGE]
    next_cursor = None
    if len(rows) > CANDIDATE_PAGE:
        next_cursor = encode_cursor(context, [str(shown[-1].id)])
    items = [Candidate(id=row.id, name=row.name) for row in shown]
    return CandidatePage(items=items, next_cursor=next_cursor)
