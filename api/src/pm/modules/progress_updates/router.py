"""The progress update routes (packet 155, spec 147 section c).

- `GET /api/v1/projects/{project_id}/updates`: published updates, newest first, 50 for each page,
  at most 200. `include_withdrawn=true`: the administrator list (AC-20)
- `POST /api/v1/projects/{project_id}/updates` with `{body}`: publish (AC-10)
- `POST /api/v1/progress-updates/{update_id}/correct` with `If-Match` and `{body, reason}`
- `POST /api/v1/progress-updates/{update_id}/withdraw` with `If-Match` and `{reason}`
- `POST /api/v1/progress-updates/{update_id}/restore` with `{reason}`: administrators only
- `GET /api/v1/progress-updates/{update_id}/revisions`: administrators only.

Thin routes: the services apply the policy (POL-01, POL-02). No table import here (import-linter,
ARCHITECTURE.md 4.5).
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
    UNAUTHENTICATED_RESPONSE,
    UPDATE_NOT_WITHDRAWN,
    UPDATE_WRITE_RESPONSES,
    WRITE_RESPONSES,
    conflict_response,
)
from pm.modules.progress_updates import reading, service
from pm.modules.progress_updates.schemas import (
    RevisionPage,
    UpdateCorrection,
    UpdatePage,
    UpdatePublish,
    UpdateReason,
    UpdateView,
)
from pm.modules.tasks.router import expected_revision
from pm.policy.dependencies import InteractiveActor

router = APIRouter(prefix="/api/v1", tags=["progress updates"])

Limit = Annotated[int, Query(ge=1, le=MAX_LIMIT)]
READ_RESPONSES = {**UNAUTHENTICATED_RESPONSE, **NOT_FOUND_RESPONSE, **INVALID_CURSOR_RESPONSE}


def _set_etag(response: Response, update: UpdateView) -> UpdateView:
    response.headers["ETag"] = f'"{update.revision}"'
    return update


@router.get("/projects/{project_id}/updates", responses={**READ_RESPONSES, **FORBIDDEN_RESPONSE})
async def list_updates(
    request: Request,
    actor: InteractiveActor,
    project_id: uuid.UUID,
    limit: Limit = DEFAULT_LIMIT,
    cursor: str | None = None,
    include_withdrawn: bool = False,
) -> UpdatePage:
    """PUB-02: the first item is the latest update. A withdrawn update is not listed (PUB-01).
    `include_withdrawn=true` lists it with its reason, for administrators only (AC-20)."""
    engine = request.app.state.engine
    return await reading.update_page(engine, actor, project_id, limit, cursor, include_withdrawn)


@router.post(
    "/projects/{project_id}/updates",
    status_code=status.HTTP_201_CREATED,
    responses={**WRITE_RESPONSES, **NOT_FOUND_RESPONSE},
)
async def publish_update(
    request: Request,
    response: Response,
    actor: InteractiveActor,
    project_id: uuid.UUID,
    body: UpdatePublish,
) -> UpdateView:
    """AC-10: the owner or an administrator, in the Open and Closed states (LIF-03). The server
    sets `progress_published_at` (PUB-02)."""
    engine = request.app.state.engine
    published = await service.publish_update(engine, actor, project_id, body.body)
    return _set_etag(response, published)


@router.post(
    "/progress-updates/{update_id}/correct",
    responses={**WRITE_RESPONSES, **NOT_FOUND_RESPONSE, **UPDATE_WRITE_RESPONSES},
)
async def correct_update(
    request: Request,
    response: Response,
    actor: InteractiveActor,
    update_id: uuid.UUID,
    body: UpdateCorrection,
    if_match: Annotated[str | None, Header()] = None,
) -> UpdateView:
    """PUB-01, PUB-02: the owner or an administrator replaces the body with a reason. The
    publication time stays, and `edited_at` is set."""
    expected = expected_revision(if_match)
    engine = request.app.state.engine
    corrected = await service.correct_update(
        engine, actor, update_id, expected, body.body, body.reason
    )
    return _set_etag(response, corrected)


@router.post(
    "/progress-updates/{update_id}/withdraw",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={**WRITE_RESPONSES, **NOT_FOUND_RESPONSE, **UPDATE_WRITE_RESPONSES},
)
async def withdraw_update(
    request: Request,
    actor: InteractiveActor,
    update_id: uuid.UUID,
    body: UpdateReason,
    if_match: Annotated[str | None, Header()] = None,
) -> None:
    """PUB-01: the owner or an administrator withdraws with a reason. No body in the answer: only
    administrators read withdrawn content (AC-20)."""
    expected = expected_revision(if_match)
    engine = request.app.state.engine
    await service.withdraw_update(engine, actor, update_id, expected, body.reason)


@router.post(
    "/progress-updates/{update_id}/restore",
    responses={**WRITE_RESPONSES, **NOT_FOUND_RESPONSE, **conflict_response(UPDATE_NOT_WITHDRAWN)},
)
async def restore_update(
    request: Request,
    response: Response,
    actor: InteractiveActor,
    update_id: uuid.UUID,
    body: UpdateReason,
) -> UpdateView:
    """AC-20, PUB-01: administrators restore with a reason. The original publication time stays."""
    engine = request.app.state.engine
    restored = await service.restore_update(engine, actor, update_id, body.reason)
    return _set_etag(response, restored)


@router.get(
    "/progress-updates/{update_id}/revisions",
    responses={**READ_RESPONSES, **FORBIDDEN_RESPONSE},
)
async def list_revisions(
    request: Request,
    actor: InteractiveActor,
    update_id: uuid.UUID,
    limit: Limit = DEFAULT_LIMIT,
    cursor: str | None = None,
) -> RevisionPage:
    """AC-20, PUB-01: administrators read every revision, oldest first."""
    engine = request.app.state.engine
    return await reading.revision_page(engine, actor, update_id, limit, cursor)
