"""`POST /api/v1/tasks`, `POST /api/v1/tasks/{task_id}/move` (interactive, packet 012),
`POST /api/v1/tasks/{task_id}/reorder` (packet 017), and the task detail, the general update and
the assignee routes (packet 019). Packet 043: the project-link change and its options. Packet 157:
the task archive and restore.

Thin routes: the services apply the policy (POL-01, POL-02). The CSRF middleware checks every
unsafe method. No table import here (import-linter, ARCHITECTURE.md 4.5).
"""

from __future__ import annotations

import re
import uuid
from typing import Annotated, Any

from fastapi import APIRouter, Header, Query, Request, Response, status

from pm.common.pagination import DEFAULT_LIMIT, MAX_LIMIT
from pm.common.problems import (
    ARCHIVE_RESPONSES,
    BULK_RESPONSES,
    FORBIDDEN_RESPONSE,
    INVALID_CURSOR_RESPONSE,
    INVALID_REFERENCE_RESPONSE,
    LINK_PREVIEW_CHANGED,
    LINK_RESPONSES,
    MOVE_CONFLICT_RESPONSE,
    NOT_FOUND_RESPONSE,
    REORDER_CONFLICT_RESPONSE,
    UNAUTHENTICATED_RESPONSE,
    VALUE_INVALID_RESPONSE,
    WRITE_RESPONSES,
    conflict_response,
)
from pm.modules.tasks import (
    archive,
    assignees,
    bulk,
    detail,
    edit,
    link_options,
    reorder,
    service,
)
from pm.modules.tasks.bulk_schemas import BulkPreviewRequest, BulkRequest, BulkResult
from pm.modules.tasks.errors import PreconditionRequiredError
from pm.modules.tasks.preview_schemas import PreviewCommentPage, ProjectLinkPreview
from pm.modules.tasks.schemas import (
    AssigneeAdd,
    CandidatePage,
    ProjectLink,
    TaskCard,
    TaskCreate,
    TaskDetail,
    TaskMove,
    TaskReorder,
    TaskUpdate,
    TaskView,
)
from pm.policy.dependencies import InteractiveActor

router = APIRouter(prefix="/api/v1", tags=["tasks"])

# Packet 044 round 3 (Codex finding 8): the move route answers 422 in two formats. A missing or
# unusable reference is a problem body. A malformed field is the FastAPI `detail` list
# (`main._validation_failed`).
MISSING_FIELD = {"type": "missing", "loc": ["body", "status"], "msg": "Field required"}
MOVE_INVALID_RESPONSE: dict[int | str, dict[str, Any]] = {
    422: {
        "description": "A referenced record is unusable (problem body), or a field is malformed"
        " (`detail` list).",
        "content": {
            **INVALID_REFERENCE_RESPONSE[422]["content"],
            # Round 4 (Codex finding 3): keep the schema that FastAPI generates for a validation
            # error. A route-level 422 replaces the generated entry, so the route names it again.
            "application/json": {
                "schema": {"$ref": "#/components/schemas/HTTPValidationError"},
                "example": {"detail": [MISSING_FIELD]},
            },
        },
    }
}

# CON-01 (packet 019): one strong entity tag of at most 18 digits, the detail revision.
ENTITY_TAG = re.compile(r'"([0-9]{1,18})"')
Limit = Annotated[int, Query(ge=1, le=MAX_LIMIT)]


def _set_etag(response: Response, task: TaskDetail) -> TaskDetail:
    response.headers["ETag"] = f'"{task.detail_revision}"'
    return task


def expected_revision(if_match: str | None) -> int:
    match = ENTITY_TAG.fullmatch(if_match.strip()) if if_match is not None else None
    if match is None:
        raise PreconditionRequiredError()
    return int(match.group(1))


@router.post(
    "/tasks",
    status_code=status.HTTP_201_CREATED,
    responses={**WRITE_RESPONSES, **VALUE_INVALID_RESPONSE},
)
async def create_task(request: Request, actor: InteractiveActor, body: TaskCreate) -> TaskView:
    return await service.create_task(request.app.state.engine, actor, body)


@router.post("/tasks/bulk/preview", responses={**WRITE_RESPONSES, **BULK_RESPONSES})
async def bulk_preview(
    request: Request, actor: InteractiveActor, body: BulkPreviewRequest
) -> BulkResult:
    """Packet 087 (BK-01): the action, the count, the resulting team or assignees and the
    `change_revision` of each selected task. The same refusal as the write. Nothing changes."""
    return await bulk.preview(request.app.state.engine, actor, body)


@router.post("/tasks/bulk", responses={**WRITE_RESPONSES, **BULK_RESPONSES})
async def bulk_change(request: Request, actor: InteractiveActor, body: BulkRequest) -> BulkResult:
    """Packet 087 (BK-02): the batch in one transaction, with the revisions of the preview.
    One stale, denied or invalid item changes nothing."""
    return await bulk.run_bulk(request.app.state.engine, actor, body)


@router.post(
    "/tasks/{task_id}/move",
    responses={
        **WRITE_RESPONSES,
        **NOT_FOUND_RESPONSE,
        **MOVE_CONFLICT_RESPONSE,
        **MOVE_INVALID_RESPONSE,
    },
)
async def move_task(
    request: Request, actor: InteractiveActor, task_id: uuid.UUID, body: TaskMove
) -> TaskCard:
    """Packet 044: `drop` places the card at the drop position of a drag to another column."""
    return await service.move_task(request.app.state.engine, actor, task_id, body)


@router.post(
    "/tasks/{task_id}/reorder",
    responses={
        **WRITE_RESPONSES,
        **NOT_FOUND_RESPONSE,
        **REORDER_CONFLICT_RESPONSE,
        **INVALID_REFERENCE_RESPONSE,
    },
)
async def reorder_task(
    request: Request, actor: InteractiveActor, task_id: uuid.UUID, body: TaskReorder
) -> TaskCard:
    """Packet 017 (KX-10): the narrow manual reorder within the column that the user saw."""
    return await reorder.reorder_task(request.app.state.engine, actor, task_id, body)


@router.get("/tasks/{task_id}", responses={**UNAUTHENTICATED_RESPONSE, **NOT_FOUND_RESPONSE})
async def get_task(
    request: Request, response: Response, actor: InteractiveActor, task_id: uuid.UUID
) -> TaskDetail:
    """Packet 019 (KX-07): the task detail. The `ETag` header holds the detail revision."""
    found = await detail.task_detail(request.app.state.engine, actor, task_id)
    return _set_etag(response, found)


@router.patch(
    "/tasks/{task_id}",
    responses={**WRITE_RESPONSES, **NOT_FOUND_RESPONSE, **LINK_RESPONSES, **VALUE_INVALID_RESPONSE},
)
async def update_task(
    request: Request,
    response: Response,
    actor: InteractiveActor,
    task_id: uuid.UUID,
    body: TaskUpdate,
    if_match: Annotated[str | None, Header()] = None,
) -> TaskDetail:
    """Packet 019: the general update of title, description and responsible team (D-05).
    Packet 043: also `project_id`, with the project-link authority (AC-15). Packet 077: a
    project change also checks `preview_token` (AT-105)."""
    expected = expected_revision(if_match)
    engine, required = request.app.state.engine, request.app.state.comments_enabled
    updated = await edit.update_task(engine, actor, task_id, expected, body, required)
    return _set_etag(response, updated)


@router.post(
    "/tasks/{task_id}/project-link",
    responses={**WRITE_RESPONSES, **NOT_FOUND_RESPONSE, **LINK_RESPONSES},
)
async def link_project(
    request: Request,
    response: Response,
    actor: InteractiveActor,
    task_id: uuid.UUID,
    body: ProjectLink,
    if_match: Annotated[str | None, Header()] = None,
) -> TaskDetail:
    """Packet 043 (AC-15): move the task to a project, or to operational work (`null`). The
    general update with this body runs the same checks. Every denial gets the missing-task 404
    (03-access-control section 2.1, DEC-37.8). Packet 077: the save checks `preview_token`."""
    expected = expected_revision(if_match)
    update = TaskUpdate(project_id=body.project_id, preview_token=body.preview_token)
    engine, required = request.app.state.engine, request.app.state.comments_enabled
    updated = await edit.update_task(engine, actor, task_id, expected, update, required)
    return _set_etag(response, updated)


@router.get(
    "/tasks/{task_id}/project-link-options",
    responses={**UNAUTHENTICATED_RESPONSE, **NOT_FOUND_RESPONSE},
)
async def project_link_options(
    request: Request, actor: InteractiveActor, task_id: uuid.UUID
) -> ProjectLinkPreview:
    """Packet 043 (KX-07): the destinations that the actor can choose, with their audience.
    Packet 077 (AT-105): the description, the comments and a preview token for each choice."""
    engine = request.app.state.engine
    return await link_options.project_link_options(engine, actor, task_id)


@router.get(
    "/tasks/{task_id}/project-link-comments",
    responses={
        **UNAUTHENTICATED_RESPONSE,
        **NOT_FOUND_RESPONSE,
        **INVALID_CURSOR_RESPONSE,
        **conflict_response(LINK_PREVIEW_CHANGED),
    },
)
async def project_link_comments(
    request: Request,
    actor: InteractiveActor,
    task_id: uuid.UUID,
    cursor: str,
    limit: Limit = MAX_LIMIT,
) -> PreviewCommentPage:
    """Packet 077 round 2 (AT-105): the next page of the preview comments, with the
    `comments_next_cursor` of the options. 409 when the preview changed."""
    engine = request.app.state.engine
    return await link_options.preview_comment_page(engine, actor, task_id, cursor, limit)


@router.get(
    "/tasks/{task_id}/assignee-candidates",
    responses={
        **UNAUTHENTICATED_RESPONSE,
        **FORBIDDEN_RESPONSE,
        **NOT_FOUND_RESPONSE,
        **INVALID_CURSOR_RESPONSE,
    },
)
async def assignee_candidates(
    request: Request,
    actor: InteractiveActor,
    task_id: uuid.UUID,
    limit: Limit = DEFAULT_LIMIT,
    cursor: str | None = None,
) -> CandidatePage:
    """Packet 019 (TK-03.P): the people who can become a new assignee, names only."""
    engine = request.app.state.engine
    return await assignees.assignee_candidates(engine, actor, task_id, limit, cursor)


@router.post(
    "/tasks/{task_id}/assignees",
    responses={
        201: {"description": "The person is a new assignee.", "model": TaskDetail},
        **WRITE_RESPONSES,
        **NOT_FOUND_RESPONSE,
        **INVALID_REFERENCE_RESPONSE,
    },
)
async def add_assignee(
    request: Request,
    response: Response,
    actor: InteractiveActor,
    task_id: uuid.UUID,
    body: AssigneeAdd,
) -> TaskDetail:
    """Packet 019: `201` for a new assignee, `200` when the person is an assignee already."""
    engine = request.app.state.engine
    found, added = await assignees.add_assignee(engine, actor, task_id, body.user_id)
    response.status_code = status.HTTP_201_CREATED if added else status.HTTP_200_OK
    return _set_etag(response, found)


@router.delete(
    "/tasks/{task_id}/assignees/{user_id}",
    responses={**WRITE_RESPONSES, **NOT_FOUND_RESPONSE},
)
async def remove_assignee(
    request: Request,
    response: Response,
    actor: InteractiveActor,
    task_id: uuid.UUID,
    user_id: uuid.UUID,
) -> TaskDetail:
    """Packet 019: `200` also when the person is not an assignee (nothing changes)."""
    engine = request.app.state.engine
    found = await assignees.remove_assignee(engine, actor, task_id, user_id)
    return _set_etag(response, found)


@router.post(
    "/tasks/{task_id}/archive",
    responses={**WRITE_RESPONSES, **NOT_FOUND_RESPONSE, **ARCHIVE_RESPONSES},
)
async def archive_task(
    request: Request,
    response: Response,
    actor: InteractiveActor,
    task_id: uuid.UUID,
    if_match: Annotated[str | None, Header()] = None,
) -> TaskDetail:
    """Packet 157 (AC-14, D-04): archive the task. `If-Match` holds the scope revision (CON-01).
    The `ETag` of the answer is the detail revision, as for every task detail."""
    expected = expected_revision(if_match)
    engine = request.app.state.engine
    changed = await archive.change_archive(engine, actor, task_id, expected, archive=True)
    return _set_etag(response, changed)


@router.post(
    "/tasks/{task_id}/restore",
    responses={**WRITE_RESPONSES, **NOT_FOUND_RESPONSE, **ARCHIVE_RESPONSES},
)
async def restore_task(
    request: Request,
    response: Response,
    actor: InteractiveActor,
    task_id: uuid.UUID,
    if_match: Annotated[str | None, Header()] = None,
) -> TaskDetail:
    """Packet 157 (AC-14, LIF-02, AT-95.14): restore the task. `If-Match` holds the scope
    revision."""
    expected = expected_revision(if_match)
    engine = request.app.state.engine
    changed = await archive.change_archive(engine, actor, task_id, expected, archive=False)
    return _set_etag(response, changed)
