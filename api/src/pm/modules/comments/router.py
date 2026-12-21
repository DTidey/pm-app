"""The comment routes (packet 077, spec 065 section b).

- `GET /api/v1/tasks/{task_id}/comments`: oldest first, 50 for each page, with a cursor
- `POST /api/v1/tasks/{task_id}/comments` with `{body}`: the comment and its `ETag`
- `PATCH /api/v1/comments/{comment_id}` with `If-Match` and `{body}`
- `POST /api/v1/comments/{comment_id}/hide` and `.../unhide`: administrators only.

Deploy order (spec 065 section b): the routes answer only when `PM_COMMENTS_ENABLED` is true
(step 2). Until then each one answers 404, as for a missing task. Thin routes: the services apply
the policy (POL-01, POL-02). No table import here (import-linter, ARCHITECTURE.md 4.5).
"""

from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Header, Query, Request, Response, status

from pm.common.pagination import DEFAULT_LIMIT, MAX_LIMIT
from pm.common.problems import (
    IF_MATCH_REQUIRED_RESPONSE,
    INVALID_CURSOR_RESPONSE,
    INVALID_REFERENCE_RESPONSE,
    NOT_FOUND_RESPONSE,
    REVISION_CONFLICT_RESPONSE,
    UNAUTHENTICATED_RESPONSE,
    WRITE_RESPONSES,
)
from pm.modules.comments import reading, service
from pm.modules.comments.schemas import CommentPage, CommentView, CommentWrite
from pm.modules.tasks.router import _expected_revision
from pm.policy.dependencies import InteractiveActor
from pm.policy.errors import NotFoundError

router = APIRouter(prefix="/api/v1", tags=["comments"])

Limit = Annotated[int, Query(ge=1, le=MAX_LIMIT)]


def _enabled(request: Request) -> None:
    """Deploy step 1: the comment routes are off, and each answers like a missing task."""
    if not request.app.state.comments_enabled:
        raise NotFoundError()


def _set_etag(response: Response, comment: CommentView) -> CommentView:
    response.headers["ETag"] = f'"{comment.revision}"'
    return comment


@router.get(
    "/tasks/{task_id}/comments",
    responses={**UNAUTHENTICATED_RESPONSE, **NOT_FOUND_RESPONSE, **INVALID_CURSOR_RESPONSE},
)
async def list_comments(
    request: Request,
    actor: InteractiveActor,
    task_id: uuid.UUID,
    limit: Limit = DEFAULT_LIMIT,
    cursor: str | None = None,
) -> CommentPage:
    """DEC-52.4: oldest first. A hidden comment is a placeholder for an ordinary reader."""
    _enabled(request)
    engine = request.app.state.engine
    return await reading.comment_page(engine, actor, task_id, limit, cursor)


@router.post(
    "/tasks/{task_id}/comments",
    status_code=status.HTTP_201_CREATED,
    responses={**WRITE_RESPONSES, **NOT_FOUND_RESPONSE, **INVALID_REFERENCE_RESPONSE},
)
async def add_comment(
    request: Request,
    response: Response,
    actor: InteractiveActor,
    task_id: uuid.UUID,
    body: CommentWrite,
) -> CommentView:
    """AC-09: a Contributor or administrator who reads the task, in the Open state (LIF-03)."""
    _enabled(request)
    engine = request.app.state.engine
    return _set_etag(response, await service.add_comment(engine, actor, task_id, body.body))


@router.patch(
    "/comments/{comment_id}",
    responses={
        **WRITE_RESPONSES,
        **NOT_FOUND_RESPONSE,
        **REVISION_CONFLICT_RESPONSE,
        **INVALID_REFERENCE_RESPONSE,
        **IF_MATCH_REQUIRED_RESPONSE,
    },
)
async def edit_comment(
    request: Request,
    response: Response,
    actor: InteractiveActor,
    comment_id: uuid.UUID,
    body: CommentWrite,
    if_match: Annotated[str | None, Header()] = None,
) -> CommentView:
    """AC-09, CO-01: the author edits, with no time limit (DEC-52.3). 409 `revision_conflict`
    with the current comment, or 409 `comment_hidden`."""
    _enabled(request)
    expected = _expected_revision(if_match)
    engine = request.app.state.engine
    edited = await service.edit_comment(engine, actor, comment_id, expected, body.body)
    return _set_etag(response, edited)


@router.post(
    "/comments/{comment_id}/hide",
    responses={**WRITE_RESPONSES, **NOT_FOUND_RESPONSE},
)
async def hide_comment(
    request: Request, response: Response, actor: InteractiveActor, comment_id: uuid.UUID
) -> CommentView:
    """AC-09: administrators only. The record and its body stay (AT-29)."""
    _enabled(request)
    engine = request.app.state.engine
    return _set_etag(response, await service.set_hidden(engine, actor, comment_id, True))


@router.post(
    "/comments/{comment_id}/unhide",
    responses={**WRITE_RESPONSES, **NOT_FOUND_RESPONSE},
)
async def unhide_comment(
    request: Request, response: Response, actor: InteractiveActor, comment_id: uuid.UUID
) -> CommentView:
    """DEC-52.3: administrators only. The moderation fields of the last hide stay."""
    _enabled(request)
    engine = request.app.state.engine
    return _set_etag(response, await service.set_hidden(engine, actor, comment_id, False))
