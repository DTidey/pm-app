"""`GET /api/v1/projects`, `GET /api/v1/projects/{project_id}` (interactive, PR-01) and
`POST /api/v1/projects` (interactive, AC-05, packet 012).

Thin routes: the service applies the policy selectors (POL-01). No table import here
(import-linter, ARCHITECTURE.md 4.5).
"""

from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Query, Request, Response, status

from pm.common.pagination import DEFAULT_LIMIT, MAX_LIMIT
from pm.common.problems import (
    FORBIDDEN_RESPONSE,
    INVALID_CURSOR_RESPONSE,
    NOT_FOUND_RESPONSE,
    UNAUTHENTICATED_RESPONSE,
    WRITE_RESPONSES,
)
from pm.modules.projects import inactive_owners, service
from pm.modules.projects.enums import ArchiveScope
from pm.modules.projects.schemas import (
    InactiveOwnerPage,
    ProjectCreate,
    ProjectManagerView,
    ProjectPage,
    ProjectView,
)
from pm.policy.dependencies import InteractiveActor

router = APIRouter(prefix="/api/v1", tags=["projects"])


@router.get("/projects", responses={**UNAUTHENTICATED_RESPONSE, **INVALID_CURSOR_RESPONSE})
async def list_projects(
    request: Request,
    actor: InteractiveActor,
    archive_scope: ArchiveScope = ArchiveScope.UNARCHIVED_ONLY,
    limit: Annotated[int, Query(ge=1, le=MAX_LIMIT)] = DEFAULT_LIMIT,
    cursor: str | None = None,
) -> ProjectPage:
    return await service.list_projects(
        request.app.state.engine, actor, archive_scope, limit, cursor
    )


@router.get(
    "/projects/{project_id}",
    responses={**UNAUTHENTICATED_RESPONSE, **NOT_FOUND_RESPONSE},
)
async def get_project(
    request: Request, actor: InteractiveActor, project_id: uuid.UUID
) -> ProjectManagerView | ProjectView:
    return await service.get_project(request.app.state.engine, actor, project_id)


@router.post("/projects", status_code=status.HTTP_201_CREATED, responses=WRITE_RESPONSES)
async def create_project(
    request: Request, response: Response, actor: InteractiveActor, body: ProjectCreate
) -> ProjectManagerView:
    created = await service.create_project(request.app.state.engine, actor, body)
    response.headers["Location"] = f"/api/v1/projects/{created.id}"
    return created


@router.get(
    "/admin/inactive-owner-projects",
    responses={**UNAUTHENTICATED_RESPONSE, **FORBIDDEN_RESPONSE, **INVALID_CURSOR_RESPONSE},
)
async def list_inactive_owner_projects(
    request: Request,
    actor: InteractiveActor,
    limit: Annotated[int, Query(ge=1, le=MAX_LIMIT)] = DEFAULT_LIMIT,
    cursor: str | None = None,
) -> InactiveOwnerPage:
    """Packet 096 (ON-02, DEC-52.9): the projects owned by suspended or role-ineligible people.
    Read-only. Administrators only."""
    engine = request.app.state.engine
    return await inactive_owners.inactive_owner_projects(engine, actor, limit, cursor)
