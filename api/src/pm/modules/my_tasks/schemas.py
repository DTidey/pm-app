"""Schemas of My tasks (MY-01), packet 024. No table here (import-linter)."""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from enum import StrEnum

from pydantic import BaseModel, ConfigDict

from pm.modules.tasks.enums import ArchiveLabel, ArchiveSwitch, WorkflowState
from pm.modules.tasks.schemas import ProjectRef, TeamRef


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class WorkOrigin(StrEnum):
    """MY-01: the work-origin filter. Project work or operational work (no project)."""

    PROJECT = "project"
    OPERATIONAL = "operational"


# MY-01: the default leaves Done out. Done comes only when the request names it.
DEFAULT_STATES = (WorkflowState.TODO, WorkflowState.IN_PROGRESS, WorkflowState.BLOCKED)


@dataclass(frozen=True)
class MyTaskFilter:
    """The filter of a My tasks request. Each tuple is sorted and unique. An empty tuple of
    teams, projects or origins means no condition on that field."""

    states: tuple[WorkflowState, ...] = DEFAULT_STATES
    teams: tuple[uuid.UUID, ...] = ()
    projects: tuple[uuid.UUID, ...] = ()
    origins: tuple[WorkOrigin, ...] = ()
    # Packet 167 (MY-01, DEC-44.9, DEC-62.5): the explicit archive inclusion.
    archive: ArchiveSwitch = ArchiveSwitch.UNARCHIVED_ONLY


class MyTask(_Strict):
    """One row of My tasks. The client links it to the task page (MY-01: a direct link)."""

    id: uuid.UUID
    display_id: str
    title: str
    status: WorkflowState
    team: TeamRef
    project: ProjectRef | None
    archive_labels: list[ArchiveLabel]  # packet 157 (D-06)


class MyTaskPage(_Strict):
    """One page, newest task first, with the total before pagination."""

    items: list[MyTask]
    total: int
    next_cursor: str | None


class MyTaskOptions(_Strict):
    """The teams and projects of the actor's own rows, each in name order."""

    teams: list[TeamRef]
    projects: list[ProjectRef]
