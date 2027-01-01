"""`GET /api/v1/projects`, `GET /api/v1/projects/{project_id}` (interactive, PR-01) and
`POST /api/v1/projects` (interactive, AC-05, packet 012). Packet 150: `PATCH
/api/v1/projects/{project_id}` with `If-Match` (AC-10, PR-02). Packet 154: `PUT
/api/v1/projects/{project_id}/rag` with `If-Match` (PR-05, AC-10 notes 2 to 5) and `GET
/api/v1/projects/{project_id}/history` (AC-10 note 6, DEC-62.12). Packet 158: the grant
routes, the visibility change and the access reads (AC-12, AC-03, spec 147 section d). Packet
165: the owner transfer and its candidates (AC-12, D-02, DEC-62.3).
Packet 166: `POST /api/v1/projects/{project_id}/archive` and `.../restore` with `If-Match` (AC-13,
D-04, LIF-02, spec 147 section e).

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
    GRANT_RESPONSES,
    INVALID_CURSOR_RESPONSE,
    NOT_FOUND_RESPONSE,
    OWNER_RESPONSES,
    PROJECT_ARCHIVE_RESPONSES,
    PROJECT_EDIT_RESPONSES,
    RAG_RESPONSES,
    UNAUTHENTICATED_RESPONSE,
    VISIBILITY_RESPONSES,
    WRITE_RESPONSES,
)
from pm.common.text import StorableText
from pm.modules.projects import (
    archive,
    edit,
    grant_reads,
    grants,
    history,
    inactive_owners,
    owner,
    rag,
    service,
    visibility,
)
from pm.modules.projects.enums import ArchiveScope, GranteeKind
from pm.modules.projects.schemas import (
    GrantCandidatePage,
    GrantCreate,
    GrantList,
    GrantView,
    InactiveOwnerPage,
    OwnerCandidatePage,
    OwnerChange,
    ProjectCreate,
    ProjectHistoryPage,
    ProjectManagerView,
    ProjectPage,
    ProjectUpdate,
    ProjectView,
    RagChange,
    VisibilityChange,
)
from pm.modules.tasks.router import expected_revision
from pm.policy.dependencies import InteractiveActor

# Packet 158: the longest name text of a candidate search, as `PEOPLE_TEXT_MAX`.
CANDIDATE_TEXT_MAX = 200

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
    request: Request,
    actor: InteractiveActor,
    project_id: uuid.UUID,
    archive_scope: ArchiveScope = ArchiveScope.UNARCHIVED_ONLY,  # packet 167 (DEC-62.7)
) -> ProjectManagerView | ProjectView:
    return await service.get_project(request.app.state.engine, actor, project_id, archive_scope)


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


async def _archive_route(
    request: Request,
    response: Response,
    actor_id: uuid.UUID,
    project_id: uuid.UUID,
    if_match: str | None,
    archived: bool,
) -> ProjectManagerView:
    expected = expected_revision(if_match)
    engine = request.app.state.engine
    updated = await archive.change_archive(engine, actor_id, project_id, expected, archived)
    response.headers["ETag"] = f'"{updated.revision}"'
    return updated


@router.post(
    "/projects/{project_id}/archive",
    responses={**WRITE_RESPONSES, **NOT_FOUND_RESPONSE, **PROJECT_ARCHIVE_RESPONSES},
)
async def archive_project(
    request: Request,
    response: Response,
    actor: InteractiveActor,
    project_id: uuid.UUID,
    if_match: Annotated[str | None, Header()] = None,
) -> ProjectManagerView:
    """Packet 166 (AC-13, D-04, LIF-02): the owner or an administrator archives the project, in
    every lifecycle state. No task changes. `If-Match` holds `revision`. The `ETag` header holds
    the new revision."""
    return await _archive_route(request, response, actor.user_id, project_id, if_match, True)


@router.post(
    "/projects/{project_id}/restore",
    responses={**WRITE_RESPONSES, **NOT_FOUND_RESPONSE, **PROJECT_ARCHIVE_RESPONSES},
)
async def restore_project(
    request: Request,
    response: Response,
    actor: InteractiveActor,
    project_id: uuid.UUID,
    if_match: Annotated[str | None, Header()] = None,
) -> ProjectManagerView:
    """Packet 166 (AC-13, D-04, LIF-02, Decision 13 A): the owner or an administrator restores the
    project in one transaction. Only tasks whose own flag is clear return, at the bottom of their
    columns. `If-Match` holds `revision`. The `ETag` header holds the new revision."""
    return await _archive_route(request, response, actor.user_id, project_id, if_match, False)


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
    "/projects/{project_id}/grants",
    responses={**UNAUTHENTICATED_RESPONSE, **FORBIDDEN_RESPONSE, **NOT_FOUND_RESPONSE},
)
async def list_grants(
    request: Request, actor: InteractiveActor, project_id: uuid.UUID
) -> GrantList:
    """Packet 158 (AC-12): the grants of the project, oldest first. Managers only."""
    return await grant_reads.list_grants(request.app.state.engine, actor, project_id)


@router.post(
    "/projects/{project_id}/grants",
    status_code=status.HTTP_201_CREATED,
    responses={**WRITE_RESPONSES, **NOT_FOUND_RESPONSE, **GRANT_RESPONSES},
)
async def add_grant(
    request: Request, actor: InteractiveActor, project_id: uuid.UUID, body: GrantCreate
) -> GrantView:
    """Packet 158 (AC-12, AC-01): the owner or an administrator grants read access to an enabled
    user or a team that is not retired, in every project state. No role changes."""
    return await grants.add_grant(request.app.state.engine, actor.user_id, project_id, body)


@router.delete(
    "/projects/{project_id}/grants/{grant_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={**WRITE_RESPONSES, **NOT_FOUND_RESPONSE},
)
async def remove_grant(
    request: Request, actor: InteractiveActor, project_id: uuid.UUID, grant_id: uuid.UUID
) -> None:
    """Packet 158 (AC-12): the owner or an administrator removes a grant of the project."""
    await grants.remove_grant(request.app.state.engine, actor.user_id, project_id, grant_id)


@router.put(
    "/projects/{project_id}/visibility",
    responses={**WRITE_RESPONSES, **NOT_FOUND_RESPONSE, **VISIBILITY_RESPONSES},
)
async def set_project_visibility(
    request: Request,
    response: Response,
    actor: InteractiveActor,
    project_id: uuid.UUID,
    body: VisibilityChange,
    if_match: Annotated[str | None, Header()] = None,
) -> ProjectManagerView:
    """Packet 158 (AC-03, DEC-62.4): the owner or an administrator changes the visibility, in
    every project state. `If-Match` holds `revision`. The `ETag` header holds the revision."""
    expected = expected_revision(if_match)
    engine = request.app.state.engine
    updated = await visibility.set_visibility(engine, actor.user_id, project_id, expected, body)
    response.headers["ETag"] = f'"{updated.revision}"'
    return updated


@router.get(
    "/projects/{project_id}/grant-candidates",
    responses={
        **UNAUTHENTICATED_RESPONSE,
        **FORBIDDEN_RESPONSE,
        **NOT_FOUND_RESPONSE,
        **INVALID_CURSOR_RESPONSE,
    },
)
async def grant_candidates(
    request: Request,
    actor: InteractiveActor,
    project_id: uuid.UUID,
    kind: GranteeKind,
    q: Annotated[StorableText | None, Query(max_length=CANDIDATE_TEXT_MAX)] = None,
    cursor: str | None = None,
) -> GrantCandidatePage:
    """Packet 158 (spec 147 section d): 20 enabled users or teams that are not retired for each
    page, by name, with the ID and the name only. Managers only."""
    engine = request.app.state.engine
    return await grant_reads.grant_candidates(engine, actor, project_id, kind, q or None, cursor)


@router.put(
    "/projects/{project_id}/owner",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={**WRITE_RESPONSES, **NOT_FOUND_RESPONSE, **OWNER_RESPONSES},
)
async def transfer_project_owner(
    request: Request,
    response: Response,
    actor: InteractiveActor,
    project_id: uuid.UUID,
    body: OwnerChange,
    if_match: Annotated[str | None, Header()] = None,
) -> None:
    """Packet 165 (AC-12, D-02, DEC-62.3): the owner or an administrator transfers the project to
    an enabled Contributor or administrator, in every project state. `If-Match` holds `revision`.
    The answer is 204 with the new revision in `ETag`. The former owner gets no grant."""
    expected = expected_revision(if_match)
    engine = request.app.state.engine
    revision = await owner.transfer_owner(engine, actor.user_id, project_id, expected, body)
    response.headers["ETag"] = f'"{revision}"'


@router.get(
    "/projects/{project_id}/owner-candidates",
    responses={
        **UNAUTHENTICATED_RESPONSE,
        **FORBIDDEN_RESPONSE,
        **NOT_FOUND_RESPONSE,
        **INVALID_CURSOR_RESPONSE,
    },
)
async def owner_candidates(
    request: Request,
    actor: InteractiveActor,
    project_id: uuid.UUID,
    q: Annotated[StorableText | None, Query(max_length=CANDIDATE_TEXT_MAX)] = None,
    cursor: str | None = None,
) -> OwnerCandidatePage:
    """Packet 165 (D-02, DEC-62.3): 20 enabled Contributors and administrators for each page, by
    name, without the current owner. The ID and the name only. Managers only."""
    engine = request.app.state.engine
    return await grant_reads.owner_candidates(engine, actor, project_id, q or None, cursor)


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
