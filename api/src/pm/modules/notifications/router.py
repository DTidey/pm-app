"""The own inbox (NT-01-NT-03, AC-21), packet 031, under `/api/v1/me/notifications` (DEC-45.11).

- `GET /api/v1/me/notifications` (interactive): one page, newest first. A poll sends no marker.
- `GET /api/v1/me/notifications/unread-count` (background, SES-01 item 4): the unread count.
- `POST /api/v1/me/notifications/{notification_id}/read` (interactive): Mark read.
- `POST /api/v1/me/notifications/read-all` (interactive): Mark all read.

Thin routes: the services apply the policy (POL-01). No table import here (import-linter,
ARCHITECTURE.md 4.5).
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
from pm.modules.notifications import inbox, marks
from pm.modules.notifications.enums import InboxState
from pm.modules.notifications.schemas import NotificationPage, UnreadCount
from pm.policy.dependencies import BackgroundActor, InteractiveActor

router = APIRouter(prefix="/api/v1/me/notifications", tags=["notifications"])

READ_RESPONSES = {**UNAUTHENTICATED_RESPONSE, **FORBIDDEN_RESPONSE}


@router.get("", responses={**READ_RESPONSES, **INVALID_CURSOR_RESPONSE})
async def get_notifications(
    request: Request,
    actor: InteractiveActor,
    state: InboxState = InboxState.ALL,
    limit: Annotated[int, Query(ge=1, le=MAX_LIMIT)] = DEFAULT_LIMIT,
    cursor: str | None = None,
) -> NotificationPage:
    return await inbox.inbox_page(request.app.state.engine, actor, state, limit, cursor)


@router.get("/unread-count", responses=READ_RESPONSES)
async def get_unread_count(request: Request, actor: BackgroundActor) -> UnreadCount:
    return await inbox.unread_count(request.app.state.engine, actor)


@router.post(
    "/{notification_id}/read",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={**WRITE_RESPONSES, **NOT_FOUND_RESPONSE},
)
async def mark_read(
    request: Request, actor: InteractiveActor, notification_id: uuid.UUID
) -> Response:
    """`204` also when the row is already read (nothing changes)."""
    await marks.mark_read(request.app.state.engine, actor, notification_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/read-all", status_code=status.HTTP_204_NO_CONTENT, responses=WRITE_RESPONSES)
async def mark_all_read(request: Request, actor: InteractiveActor) -> Response:
    await marks.mark_all_read(request.app.state.engine, actor)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
