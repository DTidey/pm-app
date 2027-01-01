"""Response schemas of the projects module, chosen per audience (ARCHITECTURE.md 4.5).

`ProjectView` is the schema for every audience, including the Portfolio viewer schema of
AC-02: it has no task record, only the task counts of PR-03 and D-03.C (packet 012).
`ProjectManagerView` adds the revision and the grant list, which only the owner and
administrators read (AC-12).

Packet 154 (PR-05, AC-10 note 6): `ProjectView.rag` is the current RAG entry for every reader of
the project. Earlier entries are only in the project history (`ProjectHistoryPage`).
"""

from __future__ import annotations

import datetime
import uuid
from typing import Annotated, Literal, Self

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, model_validator

from pm.common.text import StorableText
from pm.modules.fields.schemas import CustomValueChange, RecordFieldValue
from pm.modules.projects.enums import (
    PROJECT_NAME_MAX,
    RAG_REASON_MAX,
    GranteeKind,
    LifecycleStatus,
    Priority,
    RagRating,
    Visibility,
)
from pm.modules.tasks.enums import DESCRIPTION_MAX
from pm.modules.tasks.schemas import CustomValues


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


# Packet 154 (PR-02, PR-05, DEC-62.11): a required, nonblank reason of at most 500 characters. A
# longer reason gets 422. It is never cut.
RagReason = Annotated[
    StorableText, Field(min_length=1, max_length=RAG_REASON_MAX), AfterValidator(_nonblank)
]


class ProjectCreate(_Strict):
    """PR-02 at creation (AC-05). The creator becomes the owner and the status is Planned, so
    the body has neither. Extra fields are refused. Packet 154 (PR-02, PR-05): an optional RAG
    rating with its reason, both present or both absent. Without them the project is Not rated
    (DEC-62.11). A new project is already Not rated, so `not_rated` gets 422."""

    name: Annotated[
        StorableText, Field(min_length=1, max_length=PROJECT_NAME_MAX), AfterValidator(_nonblank)
    ]
    description: Annotated[StorableText, Field(max_length=DESCRIPTION_MAX)] | None = None
    start_date: datetime.date | None = None
    target_date: datetime.date | None = None
    priority: Priority = Priority.MEDIUM
    visibility: Visibility = Visibility.ORGANISATION
    rag: RagRating | None = None
    rag_reason: RagReason | None = None
    # Packet 168 (CF-02, CF-05): values of organisation project fields. Each active field with
    # "required when created" needs a value.
    custom_values: CustomValues | None = None

    @model_validator(mode="after")
    def _target_not_before_start(self) -> Self:
        """PR-02 (C, DEC-04): the target cannot precede the start when both are present."""
        if self.start_date and self.target_date and self.target_date < self.start_date:
            raise ValueError("target_date must not be before start_date")
        return self

    @model_validator(mode="after")
    def _rating_with_reason(self) -> Self:
        """Packet 154 (PR-02): a rating needs its reason, and a reason needs its rating."""
        if (self.rag is None) != (self.rag_reason is None):
            raise ValueError("rag and rag_reason must be present together")
        if self.rag is RagRating.NOT_RATED:
            raise ValueError("a new project is Not rated: send no rating")
        return self


class RagChange(_Strict):
    """Packet 154 (PR-02, PR-05, AT-93): `PUT /api/v1/projects/{project_id}/rag`. `not_rated`
    returns a rated project to Not rated. The reason is required, as for any change (DEC-27)."""

    rating: RagRating
    reason: RagReason


CLEARABLE = frozenset({"description", "start_date", "target_date"})  # packet 150: null clears


class ProjectUpdate(_Strict):
    """Packet 150 (AC-10, PR-02): the standard project fields of an edit with `If-Match`. Only the
    named fields change. Null clears the description or a date. The owner, visibility, the RAG
    rating, the archive flag and grants have their own routes, so they are extra fields and get 422
    (spec 147 section a, DEC-62.4). Packet 168: the custom values of the project too."""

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
    # Packet 168 (spec 147 section a): the values of organisation project fields. Only the named
    # keys change, and null clears one key. The object itself cannot be null.
    custom_values: CustomValues | None = None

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


class RagView(_Strict):
    """Packet 154 (PR-05, AC-10 note 6, AT-91): the current RAG entry. Every reader of the project
    reads it, a Portfolio viewer too. A project that was never rated has `not_rated` and nulls.
    A project returned to Not rated keeps the reason, the time and the person of that entry."""

    rating: RagRating
    reason: str | None
    set_at: datetime.datetime | None
    set_by: NamedRef | None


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
    rag: RagView
    # Packet 159 (02, DEC-10, PUB-03): the unresolved risks and issues, withdrawn ones excluded.
    risk_count: int
    issue_count: int
    # Packet 168 (spec 147 section f, AT-76): the readable active organisation project fields with
    # their values. A "Contributors only" field is absent for a Portfolio viewer (AC-25 rule 10).
    custom_values: list[RecordFieldValue] = []


class GrantView(_Strict):
    id: uuid.UUID
    grantee_type: Literal["user", "team"]
    grantee: NamedRef


class GrantCreate(_Strict):
    """Packet 158 (AC-12, spec 147 section d): `POST /api/v1/projects/{project_id}/grants`. The
    body names exactly one grantee, a user or a team. A grant never confers a role (AC-01)."""

    user_id: uuid.UUID | None = None
    team_id: uuid.UUID | None = None

    @model_validator(mode="after")
    def _one_grantee(self) -> Self:
        if (self.user_id is None) == (self.team_id is None):
            raise ValueError("name exactly one of user_id and team_id")
        return self


class GrantList(_Strict):
    """Packet 158 (AC-12): the grants of a project, oldest first. Managers only. No limit
    (DEC-62.11)."""

    items: list[GrantView]


class GrantCandidate(_Strict):
    """Packet 158 (spec 147 section d): an enabled user or a team that is not retired. The ID and
    the name only."""

    id: uuid.UUID
    name: str


class GrantCandidatePage(_Strict):
    """Packet 158: 20 candidates for each page, by name. No total."""

    kind: GranteeKind
    items: list[GrantCandidate]
    next_cursor: str | None


class VisibilityChange(_Strict):
    """Packet 158 (AC-03, DEC-62.4): `PUT /api/v1/projects/{project_id}/visibility` with
    `If-Match`."""

    visibility: Visibility


class OwnerChange(_Strict):
    """Packet 165 (AC-12, D-02, DEC-62.3): `PUT /api/v1/projects/{project_id}/owner` with
    `If-Match`. The new owner is an enabled Contributor or administrator."""

    user_id: uuid.UUID


class OwnerCandidatePage(_Strict):
    """Packet 165: 20 enabled Contributors and administrators for each page, by name, without the
    current owner. The ID and the name only. No total."""

    items: list[GrantCandidate]
    next_cursor: str | None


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


class _HistoryEntry(_Strict):
    id: uuid.UUID
    occurred_at: datetime.datetime
    actor: NamedRef


class ProjectEditedEntry(_HistoryEntry):
    """Packet 150: the names of the changed standard fields, never their values."""

    action: Literal["project.edited"]
    fields: list[str]


class LifecycleChangedEntry(_HistoryEntry):
    """Packet 150: an edit that changed the status, with the old and the new status."""

    action: Literal["project.lifecycle_changed"]
    fields: list[str]
    from_status: LifecycleStatus
    to_status: LifecycleStatus


class RagChangedEntry(_HistoryEntry):
    """Packet 154 (PR-05): the value and the reason of one RAG change. The entry also holds the
    actor and the time."""

    action: Literal["project.rag_changed"]
    rating: RagRating
    reason: str


class GrantChangedEntry(_HistoryEntry):
    """Packet 158 (DEC-62.12): a grant added or removed, with its grantee. The entry stores the
    grantee ID only. The name is the current one at each read."""

    action: Literal["project.grant_added", "project.grant_removed"]
    grantee_type: GranteeKind
    grantee: NamedRef


class VisibilityChangedEntry(_HistoryEntry):
    """Packet 158 (DEC-62.12): the visibility before and after the change."""

    action: Literal["project.visibility_changed"]
    from_visibility: Visibility
    to_visibility: Visibility


class OwnerChangedEntry(_HistoryEntry):
    """Packet 165 (DEC-62.12): the former and the new owner. The entry stores the IDs only. The
    names are the current ones at each read."""

    action: Literal["project.owner_changed"]
    from_owner: NamedRef
    to_owner: NamedRef


class ArchiveChangedEntry(_HistoryEntry):
    """Packet 166 (DEC-62.12): a project archive or restore. The entry holds the actor and the
    time only."""

    action: Literal["project.archived", "project.restored"]


class CustomValuesChangedEntry(_HistoryEntry):
    """Packet 168 (CF-12): one changed custom value of the project."""

    action: Literal["project.custom_values_changed"]
    change: CustomValueChange


ProjectHistoryEntry = Annotated[
    ProjectEditedEntry
    | LifecycleChangedEntry
    | RagChangedEntry
    | GrantChangedEntry
    | VisibilityChangedEntry
    | OwnerChangedEntry
    | ArchiveChangedEntry
    | CustomValuesChangedEntry,
    Field(discriminator="action"),
]


class ProjectHistoryPage(_Strict):
    """Packet 154 (DEC-62.12, AC-10 note 6): the project history, newest first. Only the current
    owner with the Contributor role and administrators read it."""

    items: list[ProjectHistoryEntry]
    total: int
    next_cursor: str | None
