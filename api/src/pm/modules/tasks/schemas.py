"""Request and response schemas of the tasks module (packet 012).

No schema holds a rank (ARCHITECTURE.md 5.3). Requests refuse extra fields, so a caller cannot
set the owner, display numbers, ranks or revisions.
"""

from __future__ import annotations

import uuid
from enum import StrEnum
from typing import Annotated, Any, Self

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, model_validator

from pm.common.text import StorableText
from pm.modules.fields.enums import (
    KEY_PATTERN,
    ORGANISATION_FIELDS_MAX,
    PROJECT_FIELDS_MAX,
    ChangeState,
    FieldType,
    Tier,
)
from pm.modules.projects.enums import Visibility
from pm.modules.tasks.enums import (
    ASSIGNEES_MAX,
    DESCRIPTION_MAX,
    TASK_TITLE_MAX,
    ArchiveLabel,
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


# Packet 077 (spec 065 section b): the project-link preview token, a SHA-256 digest in hex.
PreviewToken = Annotated[StorableText, Field(min_length=1, max_length=64)]

AssigneeIds = Annotated[list[uuid.UUID], Field(max_length=ASSIGNEES_MAX), AfterValidator(distinct)]

# Packet 086 (spec 065 section f): custom field values by field key. A `null` value clears the key.
# The service checks each key against the live definitions and each value against its type. At
# most one value for each field that a task can hold (CF-11: 50 organisation and 30 project fields).
FieldKey = Annotated[str, Field(pattern=KEY_PATTERN)]
CustomValues = Annotated[
    dict[FieldKey, Any],
    Field(min_length=1, max_length=ORGANISATION_FIELDS_MAX + PROJECT_FIELDS_MAX),
]


class TaskCreate(_Strict):
    """KX-06: title (required), description (optional), one team, project or operational.

    Packet 045: optional multiple assignees (TK-03), saved in the same transaction."""

    title: Title
    description: Description | None = None
    team_id: uuid.UUID
    project_id: uuid.UUID | None = None
    assignee_ids: AssigneeIds = []
    # Packet 086 (DEC-52.11): optional custom field values. A task with the KX-06 inputs alone
    # still works. A null value means empty, as an absent key does.
    custom_values: CustomValues | None = None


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
    # Packet 096 (ON-03, DEC-52.9): state not Done and no stored assignee currently eligible.
    needs_active_assignee: bool


class PersonRef(_Strict):
    """Packet 094 (CF-16, CF-08): one stored person of a person field. `name` is the current
    name. `active` is false for a suspended user, who stays stored and shows as inactive."""

    id: uuid.UUID
    name: str
    active: bool


class FieldValue(_Strict):
    """Packet 086 (CF-06, KX-07): one active field of the task, its display data and its value.
    `value` is the stored value (ARCHITECTURE.md 5.2), or null when the key is absent (empty).
    Select values are option IDs. `settings` holds the options with their current labels."""

    field_id: uuid.UUID
    key: str
    tier: Tier
    label: str
    help_text: str | None
    type: FieldType
    settings: dict[str, Any]
    display_order: int
    value: Any
    # Packet 094: the stored people of a person field in value order, null for the other types.
    people: list[PersonRef] | None
    # Packet 117 (spec 065 section g): the state of an active CF-10 change of the field, so the
    # task page shows it and holds the editor. Null when no change is active. A failed change is
    # null too: its reason code stays on the field list of the defining authority.
    change_state: ChangeState | None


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
    # Packet 157 (D-06): `archived`, `project_archived` or both. Empty for an unarchived task with
    # an unarchived parent.
    archive_labels: list[ArchiveLabel]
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
    # Packet 086 (CF-06, KX-07): every active organisation task field in display order, then every
    # active project custom field of the task's project. Every reader of the task reads them
    # (AC-25 rules 4 and 8). A retired field is absent (CF-09).
    custom_fields: list[FieldValue]


class TaskUpdate(_Strict):
    """Packet 019: the general task update (`PATCH`). Only the fields to change, at least one.

    Packet 043: `project_id` changes the project link (null: operational work). The service then
    applies the AC-15 authority, as the link endpoint does.

    Packet 077 (spec 065 section b): `preview_token` is the token of the project-link preview that
    the user confirmed. It needs `project_id`. A body with `project_id` and another field gets
    `422 link_with_detail_change` from the service, so the move publishes the previewed text.
    """

    title: Title | None = None
    description: Description | None = None
    team_id: uuid.UUID | None = None
    project_id: uuid.UUID | None = None
    preview_token: PreviewToken | None = None
    # Packet 086 (spec 065 section f): the custom field values to set or clear (null). Only the
    # named keys change. Not with `project_id`: `422 link_with_detail_change` (AT-123).
    custom_values: CustomValues | None = None

    @model_validator(mode="after")
    def _some_field(self) -> Self:
        sent = self.model_fields_set
        if not sent:
            raise ValueError("name at least one field to change")
        if "custom_values" in sent and self.custom_values is None:
            raise ValueError("custom_values must be an object of keys and values")
        if "title" in sent and self.title is None:
            raise ValueError("the title cannot be cleared")
        if "team_id" in sent and self.team_id is None:
            raise ValueError("every task needs a responsible team")
        if "preview_token" in sent and "project_id" not in sent:
            raise ValueError("a preview token needs project_id")
        return self


class ProjectLink(_Strict):
    """Packet 043 (AC-15): the destination of a project-link change. Null is operational work.
    The field is required, so an empty body is refused."""

    project_id: uuid.UUID | None
    # Packet 077: the token of the confirmed preview. Required from deploy step 2 (428 without it).
    preview_token: PreviewToken | None = None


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
    # Packet 077 (AT-105): the token of the preview with this destination. The save sends it.
    preview_token: str


class ProjectLinkOptions(_Strict):
    """Packet 043 (KX-07): the project-link choices of the actor. `team` is the team whose
    Contributor members read operational work, or null for a retired team (then administrators
    only). `detach` is true when the actor can move the task to operational work. `total` counts
    the destinations before the limit.

    Packet 077 (AT-105): `detach_preview_token` is the token of the move to operational work, or
    null when `detach` is false. `detail_revision` and `description` are the task text of the
    preview snapshot. The save sends that revision in `If-Match`."""

    team: TeamRef | None
    detach: bool
    destinations: list[LinkDestination]
    total: int
    detach_preview_token: str | None
    detail_revision: int
    description: str | None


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
