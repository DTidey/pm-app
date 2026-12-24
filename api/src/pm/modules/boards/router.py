"""`GET /api/v1/projects/{project_id}/board` (interactive, KB-01, packet 012) and, packet 017,
`GET /api/v1/projects/{project_id}/board/columns/{status}` (Load more, KX-04) with Sort by
(KX-11) on both. Packet 024: the filters (KX-03) on both, and the people that the assignment
filter offers. Packet 075: the team board routes (KB-02, AC-18) with the project and origin filters
(KX-03), and the list of team boards that the actor can open. Packet 097: the custom field filters
(`cf.<key>`, CF-13) and Sort by (`sort=cf.<key>`, CF-15) on both board kinds.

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
from pm.modules.boards import service, team_board
from pm.modules.boards.field_query import field_filters, field_sort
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
    TeamBoard,
    TeamBoardList,
    TeamBoardProjects,
    TeamColumnPage,
)
from pm.modules.fields.enums import KEY_PATTERN
from pm.modules.my_tasks.schemas import WorkOrigin
from pm.modules.tasks.enums import Board, WorkflowState
from pm.modules.tasks.schemas import CandidatePage
from pm.policy.dependencies import InteractiveActor

router = APIRouter(prefix="/api/v1", tags=["boards"])

READ_RESPONSES = {**UNAUTHENTICATED_RESPONSE, **FORBIDDEN_RESPONSE, **NOT_FOUND_RESPONSE}
FILTERED_RESPONSES = {**READ_RESPONSES, **INVALID_REFERENCE_RESPONSE}
# KX-03 (packet 024): the text limit of FND-01, and a bound on each list of selected values.
TEXT_MAX = 200
VALUES_MAX = 50
# Packet 097 (CF-15): a standard option or `cf.<key>` (a custom field sort).
FIELD_KEY = KEY_PATTERN.removeprefix("^").removesuffix("$")
SORT_PATTERN = "^(" + "|".join(sort.value for sort in BoardSort) + rf"|cf\.{FIELD_KEY})$"


def board_order(
    sort: Annotated[str, Query(pattern=SORT_PATTERN)] = BoardSort.MANUAL.value,
    direction: Annotated[SortDirection, Query(alias="dir")] = SortDirection.ASC,
) -> BoardOrder:
    """KX-11: the sort is a request parameter only. Manual order has one direction. Packet 097:
    a custom field sort has both directions. The board checks the field."""
    field = field_sort(sort)
    if field is not None:
        return BoardOrder(direction=direction, field=field)
    if sort == BoardSort.MANUAL.value and direction is SortDirection.DESC:
        error = {"type": "value_error", "loc": ("query", "dir"), "msg": "manual order is asc"}
        raise RequestValidationError([error])
    return BoardOrder(BoardSort(sort), direction)


def _invalid(name: str, message: str) -> RequestValidationError:
    return RequestValidationError([{"type": "value_error", "loc": ("query", name), "msg": message}])


def _text_and_people(
    q: str | None, assignment: AssignmentMode, assignee: list[uuid.UUID] | None
) -> tuple[str | None, tuple[uuid.UUID, ...]]:
    """KX-03: a blank text is no filter. `assignee` goes with `assignment=people` only, and
    `people` needs at least one person."""
    text = q.strip() if q is not None else ""
    if len(text) > TEXT_MAX:
        raise _invalid("q", f"at most {TEXT_MAX} characters")
    people = tuple(sorted(set(assignee or [])))
    if (assignment is AssignmentMode.PEOPLE) != bool(people):
        raise _invalid("assignee", "selected people go with assignment=people only")
    return text or None, people


def board_filter(
    request: Request,
    q: Annotated[StorableText | None, Query()] = None,
    assignment: AssignmentMode = AssignmentMode.ANYONE,
    assignee: Annotated[list[uuid.UUID] | None, Query(max_length=VALUES_MAX)] = None,
    team: Annotated[list[uuid.UUID] | None, Query(max_length=VALUES_MAX)] = None,
) -> BoardFilter:
    """KX-03: the filter is a request parameter only. A project board filters by team. Packet
    097 (CF-13): and by custom fields (`cf.` parameters)."""
    text, people = _text_and_people(q, assignment, assignee)
    teams = tuple(sorted(set(team or [])))
    return BoardFilter(text, assignment, people, teams, fields=field_filters(request.query_params))


def team_board_filter(
    request: Request,
    q: Annotated[StorableText | None, Query()] = None,
    assignment: AssignmentMode = AssignmentMode.ANYONE,
    assignee: Annotated[list[uuid.UUID] | None, Query(max_length=VALUES_MAX)] = None,
    project: Annotated[list[uuid.UUID] | None, Query(max_length=VALUES_MAX)] = None,
    origin: Annotated[list[WorkOrigin] | None, Query(max_length=2)] = None,
) -> BoardFilter:
    """KX-03 (packet 075): a team board filters by project and by Project/Operational origin, as
    My tasks does. Both origins are the same filter as no origin, so they have no condition."""
    text, people = _text_and_people(q, assignment, assignee)
    origins = set(origin or [])
    return BoardFilter(
        text,
        assignment,
        people,
        projects=tuple(sorted(set(project or []))),
        origins=() if origins == set(WorkOrigin) else tuple(sorted(origins)),
        fields=field_filters(request.query_params),  # packet 097: organisation fields only
    )


Order = Annotated[BoardOrder, Depends(board_order)]
Filter = Annotated[BoardFilter, Depends(board_filter)]
TeamFilter = Annotated[BoardFilter, Depends(team_board_filter)]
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


# ---- Packet 075: the team board (KB-02, AC-18, KX-03) ----

# The team board reads give 401 or 404, never 403 (AC-02, AC-18, AT-41).
TEAM_READ_RESPONSES = {**UNAUTHENTICATED_RESPONSE, **NOT_FOUND_RESPONSE}
TEAM_FILTERED_RESPONSES = {**TEAM_READ_RESPONSES, **INVALID_REFERENCE_RESPONSE}


async def team_board_entry(request: Request, actor: InteractiveActor, team_id: uuid.UUID) -> None:
    """Round 2: the entry check of a team board, declared before every other dependency and
    query parameter. FastAPI solves dependencies in order and validates the query parameters of
    the route after them, so a denied reader gets 404 before any 400 or 422."""
    await team_board.check_entry(request.app.state.engine, actor, team_id)


Entry = Annotated[None, Depends(team_board_entry)]


@router.get("/teams/{team_id}/board", responses=TEAM_FILTERED_RESPONSES)
async def get_team_board(
    request: Request,
    actor: InteractiveActor,
    team_id: uuid.UUID,
    _entry: Entry,
    order: Order,
    board_filter: TeamFilter,
    done: DoneScope = DoneScope.RECENT,
    limit: Limit = DEFAULT_LIMIT,
) -> TeamBoard:
    """The first page of each column and the column totals. A team whose board the actor cannot
    open gives the answer of a missing record (AC-02, AC-18)."""
    state = request.app.state
    return await team_board.team_board(
        state.engine, actor, team_id, done, limit, order, state.cursor_sealer, board_filter
    )


@router.get(
    "/teams/{team_id}/board/columns/{status}",
    responses={**TEAM_FILTERED_RESPONSES, **INVALID_CURSOR_RESPONSE, **COLUMN_CHANGED_RESPONSE},
)
async def get_team_board_column(
    request: Request,
    actor: InteractiveActor,
    team_id: uuid.UUID,
    _entry: Entry,
    status: WorkflowState,
    order: Order,
    board_filter: TeamFilter,
    done: DoneScope = DoneScope.RECENT,
    limit: Limit = DEFAULT_LIMIT,
    cursor: str | None = None,
) -> TeamColumnPage:
    """KX-04: Load more and the column reload. The cursor binds the team board and its filter.
    A changed column gives 409 (DEC-40)."""
    page = ColumnContext(team_id, status, order, done, actor.user_id, board_filter, Board.TEAM)
    state = request.app.state
    return await team_board.team_column_page(
        state.engine, actor, page, limit, cursor, state.cursor_sealer
    )


@router.get(
    "/teams/{team_id}/board/people",
    responses={**TEAM_READ_RESPONSES, **INVALID_CURSOR_RESPONSE},
)
async def get_team_board_people(
    request: Request,
    actor: InteractiveActor,
    team_id: uuid.UUID,
    _entry: Entry,
    limit: Limit = DEFAULT_LIMIT,
    cursor: str | None = None,
) -> CandidatePage:
    """KX-03: the people choices of the assignment filter, names only."""
    return await team_board.team_board_people(
        request.app.state.engine, actor, team_id, limit, cursor
    )


@router.get("/teams/{team_id}/board/projects", responses=TEAM_READ_RESPONSES)
async def get_team_board_projects(
    request: Request, actor: InteractiveActor, team_id: uuid.UUID, _entry: Entry
) -> TeamBoardProjects:
    """KX-03, D-06: the project filter choices."""
    return await team_board.team_board_projects(request.app.state.engine, actor, team_id)


@router.get("/team-boards", responses=UNAUTHENTICATED_RESPONSE)
async def get_team_boards(request: Request, actor: InteractiveActor) -> TeamBoardList:
    """AC-18: the teams whose board the actor can open, for the navigation."""
    return await team_board.team_boards(request.app.state.engine, actor)
