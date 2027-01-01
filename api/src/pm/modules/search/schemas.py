"""Schemas of global search (FND-01, packet 037). No table here (import-linter)."""

from __future__ import annotations

import uuid
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field

from pm.modules.tasks.enums import ArchiveLabel, WorkflowState
from pm.modules.tasks.schemas import ProjectRef, TeamRef


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class SearchProject(_Strict):
    """A project result. The client links it to the project board."""

    type: Literal["project"] = "project"
    id: uuid.UUID
    display_id: str
    name: str
    archived: bool  # packet 167 (D-06): true only under Include archived


class SearchTask(_Strict):
    """A task result, for Contributors and administrators only (AC-02, AC-21). The client links
    it to the task page."""

    type: Literal["task"] = "task"
    id: uuid.UUID
    display_id: str
    title: str
    status: WorkflowState
    team: TeamRef
    project: ProjectRef | None
    archive_labels: list[ArchiveLabel]  # packet 157 (D-06)


SearchResult = Annotated[SearchProject | SearchTask, Field(discriminator="type")]


class SearchPage(_Strict):
    """One page in the FND-01 order, with the authorised total before pagination."""

    items: list[SearchResult]
    total: int
    next_cursor: str | None
