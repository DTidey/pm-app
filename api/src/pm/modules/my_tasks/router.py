"""`GET /api/v1/my-tasks` and `GET /api/v1/my-tasks/filter-options` (interactive, MY-01, AC-21),
packet 024.

Thin routes: the service applies the policy selectors (POL-01). No table import here
(import-linter, ARCHITECTURE.md 4.5).
"""

from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request

from pm.common.field_query import refuse_field_params
from pm.common.pagination import DEFAULT_LIMIT, MAX_LIMIT
from pm.common.problems import (
    FORBIDDEN_RESPONSE,
    INVALID_CURSOR_RESPONSE,
    INVALID_REFERENCE_RESPONSE,
    UNAUTHENTICATED_RESPONSE,
)
from pm.modules.my_tasks import service
from pm.modules.my_tasks.schemas import (
    DEFAULT_STATES,
    MyTaskFilter,
    MyTaskOptions,
    MyTaskPage,
    WorkOrigin,
)
from pm.modules.tasks.enums import ArchiveSwitch, WorkflowState
from pm.policy.dependencies import InteractiveActor

router = APIRouter(prefix="/api/v1", tags=["my-tasks"])

VALUES_MAX = 50  # a bound on each list of selected values (packet 024)
READ_RESPONSES = {**UNAUTHENTICATED_RESPONSE, **FORBIDDEN_RESPONSE}


def my_task_filter(
    state: Annotated[list[WorkflowState] | None, Query(max_length=4)] = None,
    team: Annotated[list[uuid.UUID] | None, Query(max_length=VALUES_MAX)] = None,
    project: Annotated[list[uuid.UUID] | None, Query(max_length=VALUES_MAX)] = None,
    origin: Annotated[list[WorkOrigin] | None, Query(max_length=2)] = None,
    archive_scope: ArchiveSwitch = ArchiveSwitch.UNARCHIVED_ONLY,
) -> MyTaskFilter:
    """MY-01: without `state`, To Do, In Progress and Blocked. Done comes only when named. Each
    list is sorted and unique, so one filter has one cursor context.

    Final round: the states use the board order of `WorkflowState`, the order of DEFAULT_STATES.
    An explicit selection of the default states is then the same filter as no `state`.
    Both work origins are the same filter as no `origin` (spec 024), so they have no condition.
    Packet 167 (DEC-62.5): `archive_scope` is Unarchived only or Include archived."""
    chosen = set(state or DEFAULT_STATES)
    origins = set(origin or [])
    return MyTaskFilter(
        states=tuple(value for value in WorkflowState if value in chosen),
        teams=tuple(sorted(set(team or []))),
        projects=tuple(sorted(set(project or []))),
        origins=() if origins == set(WorkOrigin) else tuple(sorted(origins)),
        archive=archive_scope,
    )


@router.get(
    "/my-tasks",
    responses={**READ_RESPONSES, **INVALID_CURSOR_RESPONSE, **INVALID_REFERENCE_RESPONSE},
)
async def get_my_tasks(
    request: Request,
    actor: InteractiveActor,
    _no_fields: Annotated[None, Depends(refuse_field_params)],  # packet 097 (AT-97)
    my_filter: Annotated[MyTaskFilter, Depends(my_task_filter)],
    limit: Annotated[int, Query(ge=1, le=MAX_LIMIT)] = DEFAULT_LIMIT,
    cursor: str | None = None,
) -> MyTaskPage:
    return await service.my_tasks(request.app.state.engine, actor, my_filter, limit, cursor)


@router.get("/my-tasks/filter-options", responses=READ_RESPONSES)
async def get_my_task_options(
    request: Request,
    actor: InteractiveActor,
    archive_scope: ArchiveSwitch = ArchiveSwitch.UNARCHIVED_ONLY,  # packet 167 (D-06)
) -> MyTaskOptions:
    return await service.my_task_options(request.app.state.engine, actor, archive_scope)
