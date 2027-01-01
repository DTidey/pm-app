"""Response schemas of the project board (packet 012), with Sort by and Load more (packet 017).
Packet 075: the team board (KB-02, KX-02, KX-03). No schema holds a rank (ARCHITECTURE.md 5.3)."""

from __future__ import annotations

import datetime
import uuid
from dataclasses import dataclass
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, ConfigDict

from pm.modules.fields.enums import FieldType, Tier
from pm.modules.my_tasks.schemas import WorkOrigin
from pm.modules.tasks.enums import WorkflowState
from pm.modules.tasks.schemas import PersonRef, ProjectRef, TaskCard, TeamRef


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


# ---- Packet 097: custom field filters and Sort by (CF-13, CF-15, KX-11) ----


@dataclass(frozen=True)
class FieldFilter:
    """One custom field filter (`cf.<key>`, `cf.<key>.from`, `cf.<key>.to`). The route reads the
    request form. The board then checks the field and sets `type`, and normalises the values:
    option IDs, user IDs or `true`/`false` in `values`, sorted and unique, or an inclusive range in
    `low` and `high`."""

    key: str
    values: tuple[str, ...] = ()
    low: str | None = None
    high: str | None = None
    type: FieldType | None = None


@dataclass(frozen=True)
class FieldSort:
    """A sort by a custom field. The board checks the field and sets `type`. `options` holds the
    option IDs of a single-select field in option order (CF-15)."""

    key: str
    type: FieldType | None = None
    options: tuple[str, ...] = ()


class FieldNotice(_Strict):
    """P (ARCHITECTURE.md 5.3): the board ignored the custom fields in `keys`, because they are
    retired, unknown or not available to the actor on this board. One answer for every cause
    (AC-25, AT-72, AT-77). `sort_reset` is true when the sort fell back to the manual order. The
    keys are the request keys, sorted, so the notice discloses nothing new."""

    keys: list[str]
    sort_reset: bool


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
    fields: tuple[FieldFilter, ...] = ()  # packet 097 (CF-13): sorted by key


@dataclass(frozen=True)
class BoardOrder:
    """The `sort` and `dir` request parameters. The server stores nothing (KX-11).

    Packet 097 (CF-15): `field` is set for a sort by a custom field (`sort=cf.<key>`). `sort` is
    then not used."""

    sort: BoardSort = BoardSort.MANUAL
    direction: SortDirection = SortDirection.ASC
    field: FieldSort | None = None


# ---- Packet 102: the fields shown on cards (CF-06, KX-02, AC-24 rule 7) ----


class CardField(_Strict):
    """Packet 102 (CF-06): one field that the board shows on its cards, with its display data.
    The board answer lists each field once. Select values are option IDs, and `settings` holds
    the options with their current labels and colours."""

    field_id: uuid.UUID
    key: str
    tier: Tier
    label: str
    type: FieldType
    settings: dict[str, Any]
    display_order: int


class CardValue(_Strict):
    """Packet 102 (CF-06, KX-02): the value of one field of `card_fields` on one card. `value` is
    the stored value, or null when the key is absent (empty). `people` holds the stored people of
    a person field with their current name and state (CF-08, CF-16), null for the other types."""

    key: str
    value: Any
    people: list[PersonRef] | None


class BoardCard(TaskCard):
    """Packet 102: a board card with the values of the fields shown on cards, one for each entry
    of `card_fields` in the same order. A field that the board does not show is absent (AC-25
    rule 10, CF-09). The write answers of a move and a reorder stay `TaskCard`."""

    card_values: list[CardValue]


class BoardProject(_Strict):
    id: uuid.UUID
    display_id: str
    name: str
    # Packet 167 (D-06, spec 147 section e): the board of an archived project shows empty columns
    # and a notice with a link to the project page.
    archived: bool


class BoardColumn(_Strict):
    """One workflow column. `total` counts every matching card before the limit (KX-01).

    `next_cursor` (packet 017, KX-04) asks for the next page. It is null on the last page. It is
    sealed: the client cannot read it, and it holds no rank.
    """

    status: WorkflowState
    items: list[BoardCard]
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
    # Packet 097 (ARCHITECTURE.md 5.3): null when the board used every field of the request.
    field_notice: FieldNotice | None = None
    # Packet 102 (CF-06): the organisation fields with "show on cards", then the project custom
    # fields in `card_field_keys`, each in display order.
    card_fields: list[CardField]


class ColumnPage(_Strict):
    """Packet 017 (KX-04): one page of one column. `done_window` is set for the Done column."""

    status: WorkflowState
    items: list[BoardCard]
    total: int
    next_cursor: str | None
    done_window: DoneWindow | None
    # Packet 097 (ARCHITECTURE.md 5.3): null when the board used every field of the request.
    field_notice: FieldNotice | None = None
    # Packet 102 (CF-06): the fields shown on cards, as on the board answer.
    card_fields: list[CardField]


# ---- Packet 075: the team board (KB-02, KX-02, KX-03) ----


class TeamBoardCard(BoardCard):
    """KX-02: a team board card also names its project. `project` is null for operational work,
    and the client shows "Operational". The project board card stays `BoardCard`."""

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
    # Packet 097 (ARCHITECTURE.md 5.3): null when the board used every field of the request.
    field_notice: FieldNotice | None = None
    # Packet 102 (CF-06, AC-24 rule 7): organisation fields with "show on cards" only.
    card_fields: list[CardField]


class TeamColumnPage(_Strict):
    """One page of one team board column, as `ColumnPage`."""

    status: WorkflowState
    items: list[TeamBoardCard]
    total: int
    next_cursor: str | None
    done_window: DoneWindow | None
    # Packet 097 (ARCHITECTURE.md 5.3): null when the board used every field of the request.
    field_notice: FieldNotice | None = None
    # Packet 102 (CF-06): the fields shown on cards, as on the board answer.
    card_fields: list[CardField]


class TeamBoardProjects(_Strict):
    """The project choices of the team board filter, in name order (KX-03, D-06)."""

    items: list[ProjectRef]


class TeamBoardList(_Strict):
    """The teams whose board the actor can open, in name order (AC-18)."""

    items: list[TeamRef]
