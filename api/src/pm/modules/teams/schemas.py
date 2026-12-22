"""Request and response schemas of the teams module."""

from __future__ import annotations

import uuid
from typing import Annotated, Self

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, model_validator

from pm.common.text import StorableText
from pm.modules.tasks.enums import DESCRIPTION_MAX
from pm.modules.tasks.schemas import ProjectRef
from pm.modules.teams.enums import TEAM_NAME_MAX


class TeamView(BaseModel):
    """A team for Contributors and administrators."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    id: uuid.UUID
    name: str
    description: str | None
    retired: bool


class TeamViewerView(BaseModel):
    """A team for Portfolio viewers: the name and the status only (DEC-32 to record).

    No description, member, membership, grant or count. A viewer never sees a retired team.
    """

    model_config = ConfigDict(extra="forbid", frozen=True)

    id: uuid.UUID
    name: str
    retired: bool


class TeamPage(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    items: list[TeamView]
    total: int
    next_cursor: str | None


class TeamViewerPage(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    items: list[TeamViewerView]
    total: int
    next_cursor: str | None


def _nonblank(value: str) -> str:
    """The team name is not blank (01-work-management, section 12.1, `ck_team_name`)."""
    if not value.strip():
        raise ValueError("must not be blank")
    return value


TeamName = Annotated[
    StorableText, Field(min_length=1, max_length=TEAM_NAME_MAX), AfterValidator(_nonblank)
]
TeamDescription = Annotated[StorableText, Field(max_length=DESCRIPTION_MAX)]


class TeamCreate(BaseModel):
    """`POST /api/v1/teams` (packet 018, AC-16). Extra fields are refused."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    name: TeamName
    description: TeamDescription | None = None


class TeamUpdate(BaseModel):
    """`PATCH /api/v1/teams/{team_id}`: only the fields to change. `description: null` clears the
    description. The name cannot be null."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    name: TeamName | None = None
    description: TeamDescription | None = None

    @model_validator(mode="after")
    def _one_field(self) -> Self:
        if not self.model_fields_set:
            raise ValueError("name or description is required")
        if "name" in self.model_fields_set and self.name is None:
            raise ValueError("name must not be null")
        return self


class OutstandingTask(BaseModel):
    """Packet 087 (DEC-41.1, spec 065 section e): one outstanding task of a team, for the
    retirement checklist. `project` is null for an operational task."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    id: uuid.UUID
    display_id: str
    title: str
    status: str
    project: ProjectRef | None
    change_revision: int


class OutstandingTaskPage(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    items: list[OutstandingTask]
    total: int
    next_cursor: str | None
