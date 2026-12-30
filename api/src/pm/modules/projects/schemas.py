"""Response schemas of the projects module, chosen per audience (ARCHITECTURE.md 4.5).

`ProjectView` is the schema for every audience, including the Portfolio viewer schema of
AC-02: it has no task record, only the task counts of PR-03 and D-03.C (packet 012).
`ProjectManagerView` adds the revision and the grant list, which only the owner and
administrators read (AC-12).
"""

from __future__ import annotations

import datetime
import uuid
from typing import Annotated, Literal, Self

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, model_validator

from pm.common.text import StorableText
from pm.modules.projects.enums import PROJECT_NAME_MAX, LifecycleStatus, Priority, Visibility
from pm.modules.tasks.enums import DESCRIPTION_MAX


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class NamedRef(_Strict):
    id: uuid.UUID
    name: str


def _nonblank(value: str) -> str:
    """DEC-04: the project name is not blank."""
    if not value.strip():
        raise ValueError("must not be blank")
    return value


class ProjectCreate(_Strict):
    """PR-02 at creation (AC-05). The creator becomes the owner and the status is Planned, so
    the body has neither. Extra fields are refused."""

    name: Annotated[
        StorableText, Field(min_length=1, max_length=PROJECT_NAME_MAX), AfterValidator(_nonblank)
    ]
    description: Annotated[StorableText, Field(max_length=DESCRIPTION_MAX)] | None = None
    start_date: datetime.date | None = None
    target_date: datetime.date | None = None
    priority: Priority = Priority.MEDIUM
    visibility: Visibility = Visibility.ORGANISATION

    @model_validator(mode="after")
    def _target_not_before_start(self) -> Self:
        """PR-02 (C, DEC-04): the target cannot precede the start when both are present."""
        if self.start_date and self.target_date and self.target_date < self.start_date:
            raise ValueError("target_date must not be before start_date")
        return self


CLEARABLE = frozenset({"description", "start_date", "target_date"})  # packet 150: null clears


class ProjectUpdate(_Strict):
    """Packet 150 (AC-10, PR-02): the standard project fields of an edit with `If-Match`. Only the
    named fields change. Null clears the description or a date. The owner, visibility, the RAG
    rating, the archive flag, grants and custom values have their own routes, so they are extra
    fields and get 422 (spec 147 section a, DEC-62.4)."""

    name: (
        Annotated[
            StorableText,
            Field(min_length=1, max_length=PROJECT_NAME_MAX),
            AfterValidator(_nonblank),
        ]
        | None
    ) = None
    description: Annotated[StorableText, Field(max_length=DESCRIPTION_MAX)] | None = None
    start_date: datetime.date | None = None
    target_date: datetime.date | None = None
    priority: Priority | None = None
    lifecycle_status: LifecycleStatus | None = None

    @model_validator(mode="after")
    def _no_null(self) -> Self:
        """Only the description and the dates can be cleared."""
        for name in self.model_fields_set - CLEARABLE:
            if getattr(self, name) is None:
                raise ValueError(f"{name} must not be null")
        return self


class TaskCounts(_Strict):
    """PR-03 and D-03.C: the task count of each column. Aggregates only, no task records."""

    todo: int = 0
    in_progress: int = 0
    blocked: int = 0
    done: int = 0


class ProjectView(_Strict):
    id: uuid.UUID
    display_id: str
    name: str
    owner: NamedRef
    visibility: Visibility
    lifecycle_status: LifecycleStatus
    archived: bool
    description: str | None
    start_date: datetime.date | None
    target_date: datetime.date | None
    priority: Priority
    task_counts: TaskCounts


class GrantView(_Strict):
    id: uuid.UUID
    grantee_type: Literal["user", "team"]
    grantee: NamedRef


class ProjectManagerView(ProjectView):
    revision: int
    grants: list[GrantView]


class ProjectPage(_Strict):
    items: list[ProjectView]
    total: int
    next_cursor: str | None


class InactiveOwnerProject(_Strict):
    """Packet 096 (ON-02, DEC-52.9): a project whose owner is suspended (`suspended`) or not an
    enabled Contributor or administrator (`not_contributor`, AC-04). Read-only."""

    id: uuid.UUID
    display_id: str
    name: str
    lifecycle_status: LifecycleStatus
    archived: bool
    owner: NamedRef
    owner_state: Literal["suspended", "not_contributor"]


class InactiveOwnerPage(_Strict):
    items: list[InactiveOwnerProject]
    total: int
    next_cursor: str | None
