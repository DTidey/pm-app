"""`GET /api/v1/projects/{project_id}/board` (interactive, KB-01, packet 012) and, packet 017,
`GET /api/v1/projects/{project_id}/board/columns/{status}` (Load more, KX-04) with Sort by
(KX-11) on both.

Thin routes: the service applies the policy selectors (POL-01). No table import here
(import-linter, ARCHITECTURE.md 4.5).
"""

from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request
from fastapi.exceptions import RequestValidationError

from pm.common.pagination import DEFAULT_LIMIT, MAX_LIMIT
from pm.common.problems import (
    COLUMN_CHANGED_RESPONSE,
    FORBIDDEN_RESPONSE,
    INVALID_CURSOR_RESPONSE,
    NOT_FOUND_RESPONSE,
    UNAUTHENTICATED_RESPONSE,
)
from pm.modules.boards import service
from pm.modules.boards.paging import ColumnContext
from pm.modules.boards.schemas import (
    BoardOrder,
    BoardSort,
    ColumnPage,
    DoneScope,
    ProjectBoard,
    SortDirection,
)
from pm.modules.tasks.enums import WorkflowState
from pm.policy.dependencies import InteractiveActor

router = APIRouter(prefix="/api/v1", tags=["boards"])

READ_RESPONSES = {**UNAUTHENTICATED_RESPONSE, **FORBIDDEN_RESPONSE, **NOT_FOUND_RESPONSE}


def board_order(
    sort: BoardSort = BoardSort.MANUAL,
    direction: Annotated[SortDirection, Query(alias="dir")] = SortDirection.ASC,
) -> BoardOrder:
    """KX-11: the sort is a request parameter only. Manual order has one direction."""
    if sort is BoardSort.MANUAL and direction is SortDirection.DESC:
        error = {"type": "value_error", "loc": ("query", "dir"), "msg": "manual order is asc"}
        raise RequestValidationError([error])
    return BoardOrder(sort, direction)


Order = Annotated[BoardOrder, Depends(board_order)]
Limit = Annotated[int, Query(ge=1, le=MAX_LIMIT)]


@router.get("/projects/{project_id}/board", responses=READ_RESPONSES)
async def get_project_board(
    request: Request,
    actor: InteractiveActor,
    project_id: uuid.UUID,
    order: Order,
    done: DoneScope = DoneScope.RECENT,
    limit: Limit = DEFAULT_LIMIT,
) -> ProjectBoard:
    state = request.app.state
    return await service.project_board(
        state.engine, actor, project_id, done, limit, order, state.cursor_sealer
    )


@router.get(
    "/projects/{project_id}/board/columns/{status}",
    responses={**READ_RESPONSES, **INVALID_CURSOR_RESPONSE, **COLUMN_CHANGED_RESPONSE},
)
async def get_board_column(
    request: Request,
    actor: InteractiveActor,
    project_id: uuid.UUID,
    status: WorkflowState,
    order: Order,
    done: DoneScope = DoneScope.RECENT,
    limit: Limit = DEFAULT_LIMIT,
    cursor: str | None = None,
) -> ColumnPage:
    """Packet 017 (KX-04): the next page after `cursor`, or the first page without it."""
    page = ColumnContext(project_id, status, order, done, actor.user_id)
    state = request.app.state
    return await service.column_page(
        state.engine, actor, project_id, page, limit, cursor, state.cursor_sealer
    )
