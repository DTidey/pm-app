"""Request and response schemas of the tasks module (packet 012).

No schema holds a rank (ARCHITECTURE.md 5.3). Requests refuse extra fields, so a caller cannot
set the owner, display numbers, ranks or revisions.
"""

from __future__ import annotations

import uuid
from typing import Annotated

from pydantic import AfterValidator, BaseModel, ConfigDict, Field

from pm.common.text import StorableText
from pm.modules.tasks.enums import DESCRIPTION_MAX, TASK_TITLE_MAX, WorkflowState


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


class TaskCreate(_Strict):
    """KX-06: title (required), description (optional), one team, project or operational."""

    title: Title
    description: Description | None = None
    team_id: uuid.UUID
    project_id: uuid.UUID | None = None


class TaskMove(_Strict):
    """KX-08 and CON-01: the destination and the revisions that the client saw."""

    status: WorkflowState
    expected_workflow_revision: Annotated[int, Field(ge=1)]
    expected_scope_revision: Annotated[int, Field(ge=1)]


class TeamRef(_Strict):
    id: uuid.UUID
    name: str


class ProjectRef(_Strict):
    id: uuid.UUID
    display_id: str
    name: str


class TaskCard(_Strict):
    """KX-02 (part): one card on a board. The revisions serve the narrow move (KX-08)."""

    id: uuid.UUID
    display_id: str
    title: str
    team: TeamRef
    status: WorkflowState
    workflow_revision: int
    scope_revision: int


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
