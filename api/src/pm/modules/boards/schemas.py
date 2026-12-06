"""Response schemas of the project board (packet 012). No schema holds a rank (ARCHITECTURE.md
5.3)."""

from __future__ import annotations

import datetime
import uuid
from enum import StrEnum

from pydantic import BaseModel, ConfigDict

from pm.modules.tasks.enums import WorkflowState
from pm.modules.tasks.schemas import TaskCard


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class DoneScope(StrEnum):
    """KX-05: the recent Done window (default), or every Done task ("Show older Done")."""

    RECENT = "recent"
    ALL = "all"


class BoardProject(_Strict):
    id: uuid.UUID
    display_id: str
    name: str


class BoardColumn(_Strict):
    """One workflow column. `total` counts every matching card before the limit (KX-01)."""

    status: WorkflowState
    items: list[TaskCard]
    total: int


class DoneWindow(_Strict):
    """KX-05: the exact UTC cutoff, the recent Done count and the complete Done count."""

    scope: DoneScope
    cutoff: datetime.datetime
    recent_total: int
    all_total: int


class ProjectBoard(_Strict):
    project: BoardProject
    columns: list[BoardColumn]
    done_window: DoneWindow
