"""Packet 167 (I4-13, spec 147 section e, DEC-62.6): `GET
/api/v1/projects/{project_id}/archived-tasks` and `GET /api/v1/teams/{team_id}/archived-tasks`
(interactive, D-04, D-06 Archived only, AC-02, AC-17, AC-18).

Thin routes: the service applies the policy selectors (POL-01). No table import here
(import-linter, ARCHITECTURE.md 4.5).
"""

from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request

from pm.common.pagination import DEFAULT_LIMIT, MAX_LIMIT
from pm.common.problems import (
    FORBIDDEN_RESPONSE,
    INVALID_CURSOR_RESPONSE,
    NOT_FOUND_RESPONSE,
    UNAUTHENTICATED_RESPONSE,
)
from pm.modules.tasks import archived_views
from pm.modules.tasks.archived_schemas import ArchivedTaskPage
from pm.policy.dependencies import InteractiveActor

router = APIRouter(prefix="/api/v1", tags=["tasks"])

Limit = Annotated[int, Query(ge=1, le=MAX_LIMIT)]


@router.get(
    "/projects/{project_id}/archived-tasks",
    responses={
        **UNAUTHENTICATED_RESPONSE,
        **FORBIDDEN_RESPONSE,
        **NOT_FOUND_RESPONSE,
        **INVALID_CURSOR_RESPONSE,
    },
)
async def get_project_archived_tasks(
    request: Request,
    actor: InteractiveActor,
    project_id: uuid.UUID,
    limit: Limit = DEFAULT_LIMIT,
    cursor: str | None = None,
) -> ArchivedTaskPage:
    """The effectively archived tasks of a readable project. A Portfolio viewer gets 403 (AC-02)."""
    return await archived_views.project_archived_tasks(
        request.app.state.engine, actor, project_id, limit, cursor
    )


async def team_entry(request: Request, actor: InteractiveActor, team_id: uuid.UUID) -> None:
    """The entry check of the team board, declared before the query parameters (AC-18)."""
    await archived_views.check_team_entry(request.app.state.engine, actor, team_id)


@router.get(
    "/teams/{team_id}/archived-tasks",
    responses={**UNAUTHENTICATED_RESPONSE, **NOT_FOUND_RESPONSE, **INVALID_CURSOR_RESPONSE},
)
async def get_team_archived_tasks(
    request: Request,
    actor: InteractiveActor,
    team_id: uuid.UUID,
    _entry: Annotated[None, Depends(team_entry)],
    limit: Limit = DEFAULT_LIMIT,
    cursor: str | None = None,
) -> ArchivedTaskPage:
    """The effectively archived tasks of the team. Every denied case gives 404 (AT-41)."""
    return await archived_views.team_archived_tasks(
        request.app.state.engine, actor, team_id, limit, cursor
    )
