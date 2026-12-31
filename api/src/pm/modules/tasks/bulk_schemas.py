"""Request and response schemas of the bulk actions (packet 087, BK-01, BK-02, spec 065 section e).

C (BK-01): at most 100 explicit task IDs, never a filter. Duplicates and more than 100 IDs give
`422`. C (DEC-52.5): the assignee replacement and the responsible-team change in Increment 3,
and the archive of Done tasks in Increment 4 (packet 161). There is no bulk restore.
C (DEC-52.7): the write sends the `change_revision` of each task that the preview returned.
"""

from __future__ import annotations

import uuid
from typing import Annotated, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

from pm.common.pagination import BIGINT_MAX
from pm.modules.tasks.schemas import TeamRef, UserRef

BULK_MAX = 100  # C (BK-01)
TaskIds = Annotated[list[uuid.UUID], Field(min_length=1, max_length=BULK_MAX)]
Revisions = Annotated[
    list[Annotated[int, Field(ge=1, le=BIGINT_MAX)]], Field(min_length=1, max_length=BULK_MAX)
]


class _Body(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    task_ids: TaskIds

    @model_validator(mode="after")
    def _unique(self) -> Self:
        if len(set(self.task_ids)) != len(self.task_ids):
            raise ValueError("task_ids holds a duplicate")
        return self


class AssigneeReplacement(_Body):
    """C (DEC-52.6): replace person X with person Y on each selected task, or remove X (no Y).
    The other assignees stay."""

    action: Literal["replace_assignee"]
    remove_user_id: uuid.UUID
    add_user_id: uuid.UUID | None = None

    @model_validator(mode="after")
    def _two_people(self) -> Self:
        if self.add_user_id == self.remove_user_id:
            raise ValueError("add_user_id equals remove_user_id")
        return self


class TeamChange(_Body):
    """C (BK-01): the responsible team of each selected task becomes `team_id`."""

    action: Literal["change_team"]
    team_id: uuid.UUID


class Archive(_Body):
    """Packet 161 (BK-01, DEC-52.5): archive each selected task. Done tasks only."""

    action: Literal["archive"]


class _Revisions(BaseModel):
    """C (DEC-52.7): `change_revisions[n]` is the preview revision of `task_ids[n]`."""

    change_revisions: Revisions

    @model_validator(mode="after")
    def _aligned(self) -> Self:
        if len(self.change_revisions) != len(getattr(self, "task_ids", ())):
            raise ValueError("change_revisions and task_ids differ in length")
        return self


class AssigneeReplacementWrite(AssigneeReplacement, _Revisions):
    pass


class TeamChangeWrite(TeamChange, _Revisions):
    pass


class ArchiveWrite(Archive, _Revisions):
    pass


BulkPreviewRequest = Annotated[
    AssigneeReplacement | TeamChange | Archive, Field(discriminator="action")
]
BulkRequest = Annotated[
    AssigneeReplacementWrite | TeamChangeWrite | ArchiveWrite, Field(discriminator="action")
]


class BulkItem(BaseModel):
    """One selected task, in request order: the result that the action gives it."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    task_id: uuid.UUID
    display_id: str
    change_revision: int
    changed: bool  # False: the action leaves this task as it is
    team: TeamRef
    assignees: list[UserRef]


class BulkResult(BaseModel):
    """C (BK-01): the action, the selected count and the resulting team or assignees. The
    preview answers before the change, the write after it (with the new revisions)."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    action: Literal["replace_assignee", "change_team", "archive"]
    count: int
    changed_count: int
    items: list[BulkItem]
