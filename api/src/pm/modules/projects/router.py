"""`GET /api/v1/projects`, `GET /api/v1/projects/{project_id}` (interactive, PR-01) and
`POST /api/v1/projects` (interactive, AC-05, packet 012). Packet 150: `PATCH
/api/v1/projects/{project_id}` with `If-Match` (AC-10, PR-02). Packet 154: `PUT
/api/v1/projects/{project_id}/rag` with `If-Match` (PR-05, AC-10 notes 2 to 5) and `GET
/api/v1/projects/{project_id}/history` (AC-10 note 6, DEC-62.12).

Thin routes: the service applies the policy selectors (POL-01). No table import here
(import-linter, ARCHITECTURE.md 4.5).
"""

from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Header, Query, Request, Response, status

from pm.common.pagination import DEFAULT_LIMIT, MAX_LIMIT
from pm.common.problems import (
    FORBIDDEN_RESPONSE,
    INVALID_CURSOR_RESPONSE,
    NOT_FOUND_RESPONSE,
    PROJECT_EDIT_RESPONSES,
    RAG_RESPONSES,
    UNAUTHENTICATED_RESPONSE,
    WRITE_RESPONSES,
)
from pm.modules.projects import edit, history, inactive_owners, rag, service
from pm.modules.projects.enums import ArchiveScope
from pm.modules.projects.schemas import (
    InactiveOwnerPage,
    ProjectCreate,
    ProjectHistoryPage,
    ProjectManagerView,
    ProjectPage,
    ProjectUpdate,
    ProjectView,
    RagChange,
)
from pm.modules.tasks.router import expected_revision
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


@router.patch(
    "/projects/{project_id}",
    responses={**WRITE_RESPONSES, **NOT_FOUND_RESPONSE, **PROJECT_EDIT_RESPONSES},
)
async def update_project(
    request: Request,
    response: Response,
    actor: InteractiveActor,
    project_id: uuid.UUID,
    body: ProjectUpdate,
    if_match: Annotated[str | None, Header()] = None,
) -> ProjectManagerView:
    """Packet 150 (AC-10, PR-02, D-05): the owner or an administrator edits the standard project
    fields. `If-Match` holds `revision`. The status changes only when the body names it (PR-03).
    The `ETag` header holds the new revision."""
    expected = expected_revision(if_match)
    updated = await edit.update_project(request.app.state.engine, actor, project_id, expected, body)
    response.headers["ETag"] = f'"{updated.revision}"'
    return updated


@router.put(
    "/projects/{project_id}/rag",
    responses={**WRITE_RESPONSES, **NOT_FOUND_RESPONSE, **RAG_RESPONSES},
)
async def set_project_rag(
    request: Request,
    response: Response,
    actor: InteractiveActor,
    project_id: uuid.UUID,
    body: RagChange,
    if_match: Annotated[str | None, Header()] = None,
) -> ProjectManagerView:
    """Packet 154 (PR-05, AC-10 notes 2 to 5, DEC-27): the owner or an administrator sets the RAG
    rating with a reason. `If-Match` holds `revision`. The `ETag` header holds the new revision."""
    expected = expected_revision(if_match)
    updated = await rag.set_rag(request.app.state.engine, actor, project_id, expected, body)
    response.headers["ETag"] = f'"{updated.revision}"'
    return updated


@router.get(
    "/projects/{project_id}/history",
    responses={
        **UNAUTHENTICATED_RESPONSE,
        **FORBIDDEN_RESPONSE,
        **NOT_FOUND_RESPONSE,
        **INVALID_CURSOR_RESPONSE,
    },
)
async def project_history(
    request: Request,
    actor: InteractiveActor,
    project_id: uuid.UUID,
    limit: Annotated[int, Query(ge=1, le=MAX_LIMIT)] = DEFAULT_LIMIT,
    cursor: str | None = None,
) -> ProjectHistoryPage:
    """Packet 154 (AC-10 note 6, DEC-62.12): the project history, newest first. The current owner
    with the Contributor role and administrators only, checked at each request."""
    engine = request.app.state.engine
    return await history.project_history(engine, actor, project_id, limit, cursor)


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
