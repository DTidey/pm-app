"""Response schemas of the task activity route (packet 019, ACT-01, AC-22).

Entries hold identifiers and current labels only, never titles or descriptions. A team or a
project that the reader cannot read now is redacted: its fields are null.
"""

from __future__ import annotations

import datetime
import uuid
from typing import Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from pm.modules.tasks.enums import WorkflowState
from pm.modules.tasks.schemas import UserRef


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class TeamLabel(_Strict):
    """A team as the reader sees it now. Both fields are null when the reader cannot read it."""

    id: uuid.UUID | None
    name: str | None


class ProjectLabel(_Strict):
    """A project as the reader sees it now. All fields are null when the reader cannot read it."""

    id: uuid.UUID | None
    display_id: str | None
    name: str | None


class _Entry(_Strict):
    id: uuid.UUID
    occurred_at: datetime.datetime
    actor: UserRef


class CreatedEntry(_Entry):
    action: Literal["task.created"]
    state: WorkflowState
    team: TeamLabel
    project: ProjectLabel | None  # null for an operational task


class WorkflowEntry(_Entry):
    action: Literal["task.workflow_changed"]
    from_state: WorkflowState
    to_state: WorkflowState


class EditedEntry(_Entry):
    action: Literal["task.edited"]
    fields: list[Literal["title", "description"]]


class TeamChangedEntry(_Entry):
    action: Literal["task.team_changed"]
    from_team: TeamLabel
    to_team: TeamLabel


class ProjectChangedEntry(_Entry):
    """Packet 043: a project-link change. A null project is operational work."""

    action: Literal["task.project_changed"]
    from_project: ProjectLabel | None
    to_project: ProjectLabel | None


class AssigneeEntry(_Entry):
    action: Literal["task.assignee_added", "task.assignee_removed"]
    assignee: UserRef


class AssigneeReplacedEntry(_Entry):
    """Packet 087 (spec 065 section e): a bulk assignee replacement, "replaced X with Y"."""

    action: Literal["task.assignee_replaced"]
    removed_assignee: UserRef
    added_assignee: UserRef


class CommentAddedEntry(_Entry):
    """Packet 077: a new comment. No text and no comment ID (NT-02, AC-27 rule 10)."""

    action: Literal["task.comment_added"]


class ArchiveEntry(_Entry):
    """Packet 157 (ACT-01): a task archive or restore. No other data."""

    action: Literal["task.archived", "task.restored"]


class ValueItem(_Strict):
    """Packet 086 (CF-12, AC-25 rule 22): one field of a value change. `values_shown` is false for
    a retired field (Decision 10 A, DEC-52.10) and for long text (CF-12: an edit, no text). Then
    `before` and `after` are null. Select values show the current option labels."""

    key: str
    label: str
    values_shown: bool
    before: Any
    after: Any


class ValuesChangedEntry(_Entry):
    """Packet 086: custom field values changed. Entries of another project scope, and entries
    from before the latest project move of the task, are not returned (AC-25 rule 23, CF-17)."""

    action: Literal["task.custom_values_changed"]
    changes: list[ValueItem]


class ValuesRemovedEntry(_Entry):
    """Packet 086 (CF-17): a project move removed the values of the fields of `project`. No key and
    no value (AC-25 rule 23)."""

    action: Literal["task.custom_values_removed"]
    project: ProjectLabel


ActivityEntry = Annotated[
    CreatedEntry
    | WorkflowEntry
    | EditedEntry
    | TeamChangedEntry
    | ProjectChangedEntry
    | AssigneeEntry
    | AssigneeReplacedEntry
    | CommentAddedEntry
    | ArchiveEntry
    | ValuesChangedEntry
    | ValuesRemovedEntry,
    Field(discriminator="action"),
]


class ActivityPage(_Strict):
    """Newest first. `total` counts every entry that the reader gets, before the limit."""

    items: list[ActivityEntry]
    total: int
    next_cursor: str | None
