"""`GET /api/v1/projects/{project_id}/board` (interactive, KB-01, packet 012) and, packet 017,
`GET /api/v1/projects/{project_id}/board/columns/{status}` (Load more, KX-04) with Sort by
(KX-11) on both. Packet 024: the filters (KX-03) on both, and the people that the assignment
filter offers.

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
    INVALID_REFERENCE_RESPONSE,
    NOT_FOUND_RESPONSE,
    UNAUTHENTICATED_RESPONSE,
)
from pm.common.text import StorableText
from pm.modules.boards import service
from pm.modules.boards.paging import ColumnContext
from pm.modules.boards.schemas import (
    AssignmentMode,
    BoardFilter,
    BoardOrder,
    BoardSort,
    ColumnPage,
    DoneScope,
    ProjectBoard,
    SortDirection,
)
from pm.modules.tasks.enums import WorkflowState
from pm.modules.tasks.schemas import CandidatePage
from pm.policy.dependencies import InteractiveActor

router = APIRouter(prefix="/api/v1", tags=["boards"])

READ_RESPONSES = {**UNAUTHENTICATED_RESPONSE, **FORBIDDEN_RESPONSE, **NOT_FOUND_RESPONSE}
FILTERED_RESPONSES = {**READ_RESPONSES, **INVALID_REFERENCE_RESPONSE}
# KX-03 (packet 024): the text limit of FND-01, and a bound on each list of selected values.
TEXT_MAX = 200
VALUES_MAX = 50


def board_order(
    sort: BoardSort = BoardSort.MANUAL,
    direction: Annotated[SortDirection, Query(alias="dir")] = SortDirection.ASC,
) -> BoardOrder:
    """KX-11: the sort is a request parameter only. Manual order has one direction."""
    if sort is BoardSort.MANUAL and direction is SortDirection.DESC:
        error = {"type": "value_error", "loc": ("query", "dir"), "msg": "manual order is asc"}
        raise RequestValidationError([error])
    return BoardOrder(sort, direction)


def _invalid(name: str, message: str) -> RequestValidationError:
    return RequestValidationError([{"type": "value_error", "loc": ("query", name), "msg": message}])


def board_filter(
    q: Annotated[StorableText | None, Query()] = None,
    assignment: AssignmentMode = AssignmentMode.ANYONE,
    assignee: Annotated[list[uuid.UUID] | None, Query(max_length=VALUES_MAX)] = None,
    team: Annotated[list[uuid.UUID] | None, Query(max_length=VALUES_MAX)] = None,
) -> BoardFilter:
    """KX-03: the filter is a request parameter only. A blank text is no filter. `assignee` goes
    with `assignment=people` only, and `people` needs at least one person."""
    text = q.strip() if q is not None else ""
    if len(text) > TEXT_MAX:
        raise _invalid("q", f"at most {TEXT_MAX} characters")
    people = tuple(sorted(set(assignee or [])))
    if (assignment is AssignmentMode.PEOPLE) != bool(people):
        raise _invalid("assignee", "selected people go with assignment=people only")
    teams = tuple(sorted(set(team or [])))
    return BoardFilter(text or None, assignment, people, teams)


Order = Annotated[BoardOrder, Depends(board_order)]
Filter = Annotated[BoardFilter, Depends(board_filter)]
Limit = Annotated[int, Query(ge=1, le=MAX_LIMIT)]


@router.get("/projects/{project_id}/board", responses=FILTERED_RESPONSES)
async def get_project_board(
    request: Request,
    actor: InteractiveActor,
    project_id: uuid.UUID,
    order: Order,
    board_filter: Filter,
    done: DoneScope = DoneScope.RECENT,
    limit: Limit = DEFAULT_LIMIT,
) -> ProjectBoard:
    state = request.app.state
    return await service.project_board(
        state.engine, actor, project_id, done, limit, order, state.cursor_sealer, board_filter
    )


@router.get(
    "/projects/{project_id}/board/columns/{status}",
    responses={**FILTERED_RESPONSES, **INVALID_CURSOR_RESPONSE, **COLUMN_CHANGED_RESPONSE},
)
async def get_board_column(
    request: Request,
    actor: InteractiveActor,
    project_id: uuid.UUID,
    status: WorkflowState,
    order: Order,
    board_filter: Filter,
    done: DoneScope = DoneScope.RECENT,
    limit: Limit = DEFAULT_LIMIT,
    cursor: str | None = None,
) -> ColumnPage:
    """Packet 017 (KX-04): the next page after `cursor`, or the first page without it. Packet
    024: the page reads the filtered column, and the cursor binds the filter."""
    page = ColumnContext(project_id, status, order, done, actor.user_id, board_filter)
    state = request.app.state
    return await service.column_page(
        state.engine, actor, project_id, page, limit, cursor, state.cursor_sealer
    )


@router.get(
    "/projects/{project_id}/board/people",
    responses={**READ_RESPONSES, **INVALID_CURSOR_RESPONSE},
)
async def get_board_people(
    request: Request,
    actor: InteractiveActor,
    project_id: uuid.UUID,
    limit: Limit = DEFAULT_LIMIT,
    cursor: str | None = None,
) -> CandidatePage:
    """Packet 024 (KX-03): the eligible people of the assignment filter, names only."""
    return await service.board_people(request.app.state.engine, actor, project_id, limit, cursor)
