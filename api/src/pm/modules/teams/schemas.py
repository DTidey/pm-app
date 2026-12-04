"""Response schemas of the teams module."""

from __future__ import annotations

import uuid

from pydantic import BaseModel, ConfigDict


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
