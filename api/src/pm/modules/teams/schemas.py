"""Response schemas of the teams module."""

from __future__ import annotations

import uuid

from pydantic import BaseModel, ConfigDict


class TeamView(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    id: uuid.UUID
    name: str
    description: str | None
    retired: bool


class TeamPage(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    items: list[TeamView]
    total: int
    next_cursor: str | None
