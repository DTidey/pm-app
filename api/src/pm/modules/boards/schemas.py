"""Response schemas of the project board (packet 012), with Sort by and Load more (packet 017).
Packet 075: the team board (KB-02, KX-02, KX-03). No schema holds a rank (ARCHITECTURE.md 5.3)."""

from __future__ import annotations

import datetime
import uuid
from dataclasses import dataclass
from enum import StrEnum

from pydantic import BaseModel, ConfigDict

from pm.modules.my_tasks.schemas import WorkOrigin
from pm.modules.tasks.enums import WorkflowState
from pm.modules.tasks.schemas import ProjectRef, TaskCard, TeamRef


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class DoneScope(StrEnum):
    """KX-05: the recent Done window (default), or every Done task ("Show older Done")."""

    RECENT = "recent"
    ALL = "all"


class BoardSort(StrEnum):
    """KX-11 (DEC-24), standard fields: manual order (default), task ID, title, time entered the
    current column and last updated. Custom fields come with Increment 3."""

    MANUAL = "manual"
    TASK_ID = "task_id"
    TITLE = "title"
    STATE_ENTERED_AT = "state_entered_at"
    UPDATED_AT = "updated_at"


class SortDirection(StrEnum):
    ASC = "asc"
    DESC = "desc"


class AssignmentMode(StrEnum):
    """KX-03 (packet 024): one assignment mode. `people` needs the selected people. Packet 096
    (ON-02, ON-03, DEC-52.9): `needs_active` keeps the cards with `needs_active_assignee`."""

    ANYONE = "anyone"
    ME = "me"
    UNASSIGNED = "unassigned"
    PEOPLE = "people"
    NEEDS_ACTIVE = "needs_active"


@dataclass(frozen=True)
class BoardFilter:
    """KX-03 (packet 024): the filter of a board request. The server stores nothing.

    `text` is trimmed, and None when blank. `people` and `teams` are sorted and unique, so one
    filter has one form and one digest. `teams` is a project board filter only.

    Packet 075: `projects` and `origins` are team board filters only, sorted and unique. Both
    origins are the same filter as no origin, so `origins` is then empty.
    """

    text: str | None = None
    mode: AssignmentMode = AssignmentMode.ANYONE
    people: tuple[uuid.UUID, ...] = ()
    teams: tuple[uuid.UUID, ...] = ()
    projects: tuple[uuid.UUID, ...] = ()
    origins: tuple[WorkOrigin, ...] = ()


@dataclass(frozen=True)
class BoardOrder:
    """The `sort` and `dir` request parameters. The server stores nothing (KX-11)."""

    sort: BoardSort = BoardSort.MANUAL
    direction: SortDirection = SortDirection.ASC


class BoardProject(_Strict):
    id: uuid.UUID
    display_id: str
    name: str


class BoardColumn(_Strict):
    """One workflow column. `total` counts every matching card before the limit (KX-01).

    `next_cursor` (packet 017, KX-04) asks for the next page. It is null on the last page. It is
    sealed: the client cannot read it, and it holds no rank.
    """

    status: WorkflowState
    items: list[TaskCard]
    total: int
    next_cursor: str | None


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


class ColumnPage(_Strict):
    """Packet 017 (KX-04): one page of one column. `done_window` is set for the Done column."""

    status: WorkflowState
    items: list[TaskCard]
    total: int
    next_cursor: str | None
    done_window: DoneWindow | None


# ---- Packet 075: the team board (KB-02, KX-02, KX-03) ----


class TeamBoardCard(TaskCard):
    """KX-02: a team board card also names its project. `project` is null for operational work,
    and the client shows "Operational". The project board card stays `TaskCard`."""

    project: ProjectRef | None


class TeamBoardColumn(_Strict):
    """One workflow column of a team board, as `BoardColumn`."""

    status: WorkflowState
    items: list[TeamBoardCard]
    total: int
    next_cursor: str | None


class TeamBoard(_Strict):
    team: TeamRef
    columns: list[TeamBoardColumn]
    done_window: DoneWindow


class TeamColumnPage(_Strict):
    """One page of one team board column, as `ColumnPage`."""

    status: WorkflowState
    items: list[TeamBoardCard]
    total: int
    next_cursor: str | None
    done_window: DoneWindow | None


class TeamBoardProjects(_Strict):
    """The project choices of the team board filter, in name order (KX-03, D-06)."""

    items: list[ProjectRef]


class TeamBoardList(_Strict):
    """The teams whose board the actor can open, in name order (AC-18)."""

    items: list[TeamRef]
