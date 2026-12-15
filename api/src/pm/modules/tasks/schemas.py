"""Request and response schemas of the tasks module (packet 012).

No schema holds a rank (ARCHITECTURE.md 5.3). Requests refuse extra fields, so a caller cannot
set the owner, display numbers, ranks or revisions.
"""

from __future__ import annotations

import uuid
from enum import StrEnum
from typing import Annotated, Self

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, model_validator

from pm.common.text import StorableText
from pm.modules.projects.enums import Visibility
from pm.modules.tasks.enums import (
    ASSIGNEES_MAX,
    DESCRIPTION_MAX,
    TASK_TITLE_MAX,
    Board,
    WorkflowState,
)


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


def nonblank(value: str) -> str:
    """DEC-04: a required name or title is not blank."""
    if not value.strip():
        raise ValueError("must not be blank")
    return value


Title = Annotated[
    StorableText, Field(min_length=1, max_length=TASK_TITLE_MAX), AfterValidator(nonblank)
]
Description = Annotated[StorableText, Field(max_length=DESCRIPTION_MAX)]


def distinct(value: list[uuid.UUID]) -> list[uuid.UUID]:
    """Packet 045 (task fields table, P): no duplicate assignment, so each person once."""
    if len(set(value)) != len(value):
        raise ValueError("must name each person once")
    return value


AssigneeIds = Annotated[list[uuid.UUID], Field(max_length=ASSIGNEES_MAX), AfterValidator(distinct)]


class TaskCreate(_Strict):
    """KX-06: title (required), description (optional), one team, project or operational.

    Packet 045: optional multiple assignees (TK-03), saved in the same transaction."""

    title: Title
    description: Description | None = None
    team_id: uuid.UUID
    project_id: uuid.UUID | None = None
    assignee_ids: AssigneeIds = []


class ReorderEdge(StrEnum):
    """KX-10: Move to top and Move to bottom act on the whole column."""

    TOP = "top"
    BOTTOM = "bottom"


def check_placement(
    before_id: uuid.UUID | None, after_id: uuid.UUID | None, to: ReorderEdge | None
) -> None:
    """KX-10: either one or two different neighbours, or a column edge."""
    neighbours = [n for n in (before_id, after_id) if n is not None]
    if to is None and not neighbours:
        raise ValueError("name a neighbour or a column edge")
    if to is not None and neighbours:
        raise ValueError("name either neighbours or a column edge, not both")
    if len(neighbours) == 2 and before_id == after_id:
        raise ValueError("the two neighbours must differ")


class TaskDrop(_Strict):
    """Packet 044 (KX-04, DEC-27): the drop position of a drag to another column, on the board
    where the drag happened. The neighbours are cards of the destination column, as in a reorder
    (KX-10), or `to` names an edge of that column. No rank."""

    board: Board
    before_id: uuid.UUID | None = None
    after_id: uuid.UUID | None = None
    to: ReorderEdge | None = None

    @model_validator(mode="after")
    def _one_form(self) -> Self:
        check_placement(self.before_id, self.after_id, self.to)
        return self


class TaskMove(_Strict):
    """KX-08 and CON-01: the destination and the revisions that the client saw.

    Packet 044: `drop` is the drop position of a drag to another column. Without it, the card goes
    to the bottom of the destination column on every board (KX-04, Move to).
    """

    status: WorkflowState
    expected_workflow_revision: Annotated[int, Field(ge=1)]
    expected_scope_revision: Annotated[int, Field(ge=1)]
    drop: TaskDrop | None = None


class TaskReorder(_Strict):
    """KX-10 and ARCHITECTURE.md 5.3: the board and the column that the user saw (the intended
    column), and either the new neighbours or a column edge. No rank and no revision.

    `before_id` is the card directly before (above) the moved card after the reorder. `after_id`
    is the card directly after (below) it.
    """

    board: Board
    column: WorkflowState
    before_id: uuid.UUID | None = None
    after_id: uuid.UUID | None = None
    to: ReorderEdge | None = None

    @model_validator(mode="after")
    def _one_form(self) -> Self:
        check_placement(self.before_id, self.after_id, self.to)
        return self


class TeamRef(_Strict):
    id: uuid.UUID
    name: str


class ProjectRef(_Strict):
    id: uuid.UUID
    display_id: str
    name: str


class UserRef(_Strict):
    """Packet 019: a person on a task. `name` is empty for a profile without a name. No email."""

    id: uuid.UUID
    name: str


class TaskCard(_Strict):
    """KX-02 (part): one card on a board. The revisions serve the narrow move (KX-08).

    Packet 019: `assignees` lists every assignee in name order. Multiple assignees never
    duplicate a card (KX-02).
    """

    id: uuid.UUID
    display_id: str
    title: str
    team: TeamRef
    status: WorkflowState
    workflow_revision: int
    scope_revision: int
    assignees: list[UserRef]


class TaskDetail(_Strict):
    """Packet 019 (KX-07): the task detail. `detail_revision` is also the `ETag` (CON-01).

    Packet 030 (DEC-45.9, RT-03): `change_revision` rises with every change of what the task page
    shows, and `updated_by` is the actor of the latest committed change. An open editor compares
    the counter with its base and names that actor ("Changed by <name>").
    """

    id: uuid.UUID
    display_id: str
    title: str
    description: str | None
    status: WorkflowState
    archived: bool
    project: ProjectRef | None
    team: TeamRef
    assignees: list[UserRef]
    detail_revision: int
    workflow_revision: int
    scope_revision: int
    change_revision: Annotated[
        int,
        Field(description="Rises by 1 with every change of the task, in commit order (RT-03)."),
    ]
    updated_by: Annotated[
        UserRef, Field(description="The actor of the latest committed change of the task.")
    ]


class TaskUpdate(_Strict):
    """Packet 019: the general task update (`PATCH`). Only the fields to change, at least one.

    Packet 043: `project_id` changes the project link (null: operational work). The service then
    applies the AC-15 authority, as the link endpoint does. A project-link change keeps the team,
    so a body cannot change both.
    """

    title: Title | None = None
    description: Description | None = None
    team_id: uuid.UUID | None = None
    project_id: uuid.UUID | None = None

    @model_validator(mode="after")
    def _some_field(self) -> Self:
        sent = self.model_fields_set
        if not sent:
            raise ValueError("name at least one field to change")
        if "title" in sent and self.title is None:
            raise ValueError("the title cannot be cleared")
        if "team_id" in sent and self.team_id is None:
            raise ValueError("every task needs a responsible team")
        if {"team_id", "project_id"} <= sent:
            raise ValueError("change the project link and the team in separate requests")
        return self


class ProjectLink(_Strict):
    """Packet 043 (AC-15): the destination of a project-link change. Null is operational work.
    The field is required, so an empty body is refused."""

    project_id: uuid.UUID | None


class LinkDestination(_Strict):
    """Packet 043: a project that the actor can move the task into, and who reads the task there.

    `people` are the enabled Contributors and administrators with a named grant. `teams` are the
    granted teams that are not retired. The actor manages the project, so it reads the grants
    (AC-12). Names only, never email.
    """

    project: ProjectRef
    visibility: Visibility
    owner: UserRef | None  # null when the owner reads no task (suspended, or not a Contributor)
    people: list[UserRef]
    teams: list[TeamRef]


class ProjectLinkOptions(_Strict):
    """Packet 043 (KX-07): the project-link choices of the actor. `team` is the team whose
    Contributor members read operational work, or null for a retired team (then administrators
    only). `detach` is true when the actor can move the task to operational work. `total` counts
    the destinations before the limit."""

    team: TeamRef | None
    detach: bool
    destinations: list[LinkDestination]
    total: int


class AssigneeAdd(_Strict):
    """Packet 019 (TK-03): the person to add."""

    user_id: uuid.UUID


class CandidatePage(_Strict):
    """Packet 019: the eligible people for a new assignment, in name order (section 6.2)."""

    items: list[UserRef]
    total: int
    next_cursor: str | None


class TaskView(_Strict):
    """The created task."""

    id: uuid.UUID
    display_id: str
    title: str
    description: str | None
    team: TeamRef
    project: ProjectRef | None
    status: WorkflowState
    detail_revision: int
    workflow_revision: int
    scope_revision: int
