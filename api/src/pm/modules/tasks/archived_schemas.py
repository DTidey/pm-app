"""Packet 167 (I4-13, spec 147 section e): the schemas of the archived task lists. No table here
(import-linter)."""

from __future__ import annotations

import uuid

from pydantic import BaseModel, ConfigDict

from pm.modules.tasks.enums import ArchiveLabel, WorkflowState
from pm.modules.tasks.schemas import ProjectRef, TeamRef


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class ArchivedTask(_Strict):
    """One effectively archived task (D-06, Archived only). The client links it to the task page.

    `scope_revision` is the `If-Match` value of a restore (CON-01). `can_restore` is true when the
    task has its own archive flag and the actor passes `task.restore` (AC-14, AC-17). A task that
    is archived only through its project has nothing to restore (LIF-02)."""

    id: uuid.UUID
    display_id: str
    title: str
    status: WorkflowState
    team: TeamRef
    project: ProjectRef | None
    archive_labels: list[ArchiveLabel]
    scope_revision: int
    can_restore: bool


class ArchivedTaskPage(_Strict):
    """One page, newest task first, with the total before pagination."""

    items: list[ArchivedTask]
    total: int
    next_cursor: str | None
