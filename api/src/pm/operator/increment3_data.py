"""The rows of the Increment 3 small fixture (FIX-01, spec 065 build row I3-20, packet 112).

Pure data, no database: the custom field definitions of all nine types, the values on the demo
tasks and on new operational tasks, the comments and the operational tasks of the team boards.
`increment3_fixture.py` writes them. Every value comes from these tables and the injected
reference date, so the same reference date always gives the same rows (fixed data, no random
draw).
"""

from __future__ import annotations

import datetime
import uuid
from dataclasses import dataclass, field
from typing import Any

from pm.modules.fields.enums import FieldType
from pm.modules.tasks.enums import WorkflowState
from pm.operator.demo_fixture import WAREHOUSE, WEBSITE

TEXT_MAX, LONG_TEXT_MAX, URL_MAX = 500, 10_000, 2_000  # CF-11 (C)
COMMENT_MAX = 10_000  # P (01 section 12.1)
NUMBER_EDGE = 10**15  # CF-11 (C): a number is at most 10^15 in size


def fixture_id(number: int) -> uuid.UUID:
    """A fixed, valid UUIDv7, in the same form as the access and demo fixtures."""
    return uuid.UUID(f"019ae4c0-0000-7000-8000-{number:012x}")


def exact_text(phrase: str, length: int) -> str:
    """`phrase` repeated and cut to exactly `length` characters."""
    return (phrase * (length // len(phrase) + 1))[:length]


@dataclass(frozen=True)
class FixtureField:
    number: int
    label: str
    type: FieldType
    project: str | None = None  # the demo project of a project custom field
    settings: dict[str, Any] = field(default_factory=dict)
    show_on_cards: bool = False
    retired: bool = False
    restored: bool = False  # CF-09: retired, then restored, so active again

    @property
    def id(self) -> uuid.UUID:
        return fixture_id(0x700 + self.number)

    @property
    def key(self) -> str:
        return f"f_fx{self.number:04d}"


def options(number: int, labels: list[tuple[str, str]]) -> dict[str, Any]:
    """Select settings: options with a fixed ID, a label, a palette colour and an order."""
    return {
        "options": [
            {"id": option_id(number, order), "label": label, "colour": colour, "order": order}
            for order, (label, colour) in enumerate(labels)
        ]
    }


def option_id(number: int, order: int) -> str:
    return f"opt_fx{number:02d}{order:02d}"


_T, _L, _N, _D = FieldType.TEXT, FieldType.LONG_TEXT, FieldType.NUMBER, FieldType.DATE
_S, _M, _P = FieldType.SINGLE_SELECT, FieldType.MULTI_SELECT, FieldType.PERSON
_C, _U = FieldType.CHECKBOX, FieldType.URL
PRIORITY = ["Low", "Medium", "High", "Urgent", "Obsolete"]  # "Obsolete": ready for CF-10 removal
LABELS = ["Frontend", "Backend", "Content", "=Formula label"]  # RP-09: an option label with `=`
_SINGLE, _MULTIPLE = {"cardinality": "single"}, {"cardinality": "multiple"}
_COLOURS = ["green", "yellow", "orange", "red", "grey"]

ORGANISATION_FIELDS = (
    FixtureField(1, "Supplier", _T),
    FixtureField(2, "Notes", _L),
    FixtureField(3, "Estimate", _N, settings={"decimal_places": 6, "unit": "days"},
                 show_on_cards=True),
    FixtureField(4, "Due date", _D, show_on_cards=True),  # AT-99: due date
    FixtureField(5, "Priority", _S, settings=options(5, list(zip(PRIORITY, _COLOURS, strict=True))),
                 show_on_cards=True),  # AT-99: priority
    FixtureField(6, "Labels", _M, settings=options(6, list(zip(
        LABELS, ["blue", "purple", "teal", "pink"], strict=True))), show_on_cards=True),  # labels
    FixtureField(7, "Reviewer", _P, settings=_SINGLE),
    FixtureField(8, "Stakeholders", _P, settings=_MULTIPLE),
    FixtureField(9, "Needs review", _C),
    FixtureField(10, "Reference", _U),
    FixtureField(11, "Old code", _T, retired=True),  # CF-09: retired with stored values
    FixtureField(30, "Legacy reference", _T, restored=True),  # CF-09: restored after retirement
)  # fmt: skip

_TYPES = (_T, _L, _N, _D, _S, _M, _P, _C, _U)


def _project_fields(project: str, first: int) -> tuple[FixtureField, ...]:
    """CF-02, CF-03: one project custom field of each of the nine types on tasks."""
    fields = []
    for offset, kind in enumerate(_TYPES):
        number = first + offset
        settings: dict[str, Any] = {}
        if kind in (_S, _M):
            settings = options(number, [("Yes", "green"), ("No", "red"), ("Later", "blue")])
        elif kind is _N:
            settings = {"decimal_places": 0, "unit": None}
        elif kind is _P:
            settings = _SINGLE if project == WEBSITE else _MULTIPLE
        label = f"{project.split()[0]} {kind.value.replace('_', ' ')}"
        fields.append(FixtureField(number, label, kind, project, settings))
    return tuple(fields)


WEBSITE_FIELDS = _project_fields(WEBSITE, 12)
WAREHOUSE_FIELDS = _project_fields(WAREHOUSE, 21)  # a restricted project
FIELDS = ORGANISATION_FIELDS + WEBSITE_FIELDS + WAREHOUSE_FIELDS
# CF-06: the Website project chooses two of its fields for cards, and not the other seven.
WEBSITE_CARD_KEYS = [WEBSITE_FIELDS[0].key, WEBSITE_FIELDS[4].key]


@dataclass(frozen=True)
class OperationalTask:
    """A task with no project (TK-01). It appears on its team board only (KB-02)."""

    number: int
    title: str
    team: str
    state: WorkflowState
    days_in_state: int = 0

    @property
    def id(self) -> uuid.UUID:
        return fixture_id(0x800 + self.number)


OPERATIONAL_TASKS = (
    OperationalTask(1, "Renew the TLS certificates", "Platform", WorkflowState.TODO),
    OperationalTask(2, "Patch the build agents", "Platform", WorkflowState.IN_PROGRESS, 1),
    OperationalTask(3, "Rotate the on-call rota", "Platform", WorkflowState.BLOCKED, 4),
    OperationalTask(4, "Archive the old tickets", "Platform", WorkflowState.DONE, 3),
    OperationalTask(5, "Refresh the reference data", "Data", WorkflowState.TODO),
)


@dataclass(frozen=True)
class People:
    """The user IDs that person values name."""

    owner: uuid.UUID
    contributor: uuid.UUID
    viewer: uuid.UUID  # reads no task of Data warehouse
    suspended: uuid.UUID
    pickers: list[uuid.UUID]


def _key(number: int) -> str:
    return f"f_fx{number:04d}"


def _project_values(first: int, today: datetime.date, person: uuid.UUID) -> dict[str, Any]:
    """A value for each of the nine project custom fields from `first`."""
    return {
        _key(first): "Project text",
        _key(first + 1): "Project long text.\nSecond line.",
        _key(first + 2): 42,
        _key(first + 3): (today + datetime.timedelta(days=7)).isoformat(),
        _key(first + 4): option_id(first + 4, 0),
        _key(first + 5): [option_id(first + 5, 1), option_id(first + 5, 2)],
        _key(first + 6): [str(person)],
        _key(first + 7): True,
        _key(first + 8): "https://example.invalid/project",
    }


def _day(today: datetime.date, days: int) -> str:
    return (today + datetime.timedelta(days=days)).isoformat()


def _boundary_values(today: datetime.date, people: People) -> dict[str, dict[str, Any]]:
    """The CF-11 edges, Unicode text, the 20-person value and the removal-ready option."""
    url = "https://example.invalid/"
    return {
        "Write the style guide": {
            _key(1): "Zürich – 東京 – Αθήνα",
            _key(2): exact_text("Long text value.\n", LONG_TEXT_MAX),
            _key(3): -NUMBER_EDGE,
            _key(4): _day(today, 0),
            _key(5): option_id(5, 4),
            _key(8): [str(person) for person in people.pickers[:20]],  # CF-16: 20 people
        },
        "Build the page templates": {
            _key(1): exact_text("Text value ", TEXT_MAX),
            _key(3): 0.123456,  # 6 decimal places
            _key(4): _day(today, 14),
            _key(5): option_id(5, 4),
            _key(6): [option_id(6, 3)],
            _key(7): [str(people.suspended)],  # a suspended user
            _key(10): url + exact_text("a", URL_MAX - len(url)),
        },
    }


def task_values(today: datetime.date, people: People) -> dict[str, dict[str, Any]]:
    """The stored values of each task, by title. A task that is not named has no value."""
    values: dict[str, dict[str, Any]] = {
        "Agree the page list": {
            _key(1): "=SUM(A1:A3)",  # RP-09
            _key(3): NUMBER_EDGE,
            _key(4): _day(today, -10),
            _key(5): option_id(5, 3),
            _key(6): [option_id(6, 0), option_id(6, 2)],
            _key(7): [str(people.contributor)],
            _key(9): True,
            _key(10): "https://example.invalid/pages",
            _key(11): "AX-1",
            _key(30): "LR-1",
        }
        | _project_values(12, today, people.contributor),
        "Migrate the news archive": {
            _key(1): "+44 20 7946 0000", _key(5): option_id(5, 2), _key(6): [option_id(6, 1)],
            _key(9): False, _key(11): "BX-2",
        },
        "Choose the hosting option": {_key(1): "-5 percent", _key(5): option_id(5, 0),
                                      _key(7): [str(people.owner)]},
        "Retire the old banner": {_key(1): "@helpdesk"},
        "Map the source tables": {
            _key(1): "'quoted", _key(5): option_id(5, 1),
            _key(7): [str(people.viewer)],  # a user without access to the record
        }
        | _project_values(21, today, people.contributor),
        "Load the first extract": {_key(1): "\tTab first", _key(23): 7, _key(28): False,
                                   _key(30): "LR-2"},
        "Fix the date parsing": {_key(1): "\rReturn first", _key(4): _day(today, -3)},
        "Order the floor stands": {_key(5): option_id(5, 1)},
        "Renew the TLS certificates": {_key(4): _day(today, 30), _key(5): option_id(5, 2),
                                       _key(6): [option_id(6, 1)]},
        "Patch the build agents": {_key(4): _day(today, 0), _key(5): option_id(5, 3)},
        "Rotate the on-call rota": {_key(5): option_id(5, 0), _key(9): True},
        "Refresh the reference data": {_key(3): 2.5},
    }  # fmt: skip
    return values | _boundary_values(today, people)


@dataclass(frozen=True)
class FixtureComment:
    number: int
    task: str
    author: str  # a fixture user name
    days_ago: int
    body: str
    hidden: bool = False

    @property
    def id(self) -> uuid.UUID:
        return fixture_id(0x900 + self.number)


COMMENTS = (
    FixtureComment(1, "Agree the page list", "owner", 6, "Draft list attached to the brief."),
    FixtureComment(2, "Agree the page list", "contributor", 5, "Two pages are missing."),
    FixtureComment(3, "Agree the page list", "admin", 4, "Off-topic note.", hidden=True),
    FixtureComment(4, "Write the style guide", "contributor", 3, "Zürich, 東京 and Αθήνα."),
    FixtureComment(5, "Write the style guide", "owner", 2,
                   exact_text("A long comment. ", COMMENT_MAX)),
    FixtureComment(6, "Build the page templates", "owner", 2, "=HYPERLINK(\"x\")"),  # RP-09
    FixtureComment(7, "Build the page templates", "contributor", 1, "Templates are ready."),
    FixtureComment(8, "Map the source tables", "owner", 3, "Restricted project comment."),
    FixtureComment(9, "Load the first extract", "contributor", 1, "The extract is 2 GB."),
    FixtureComment(10, "Renew the TLS certificates", "contributor", 0, "Due next month."),
    FixtureComment(11, "Patch the build agents", "owner", 0, "Two agents left."),
    FixtureComment(12, "Order the floor stands", "owner", 8, "Ordered before completion."),
)  # fmt: skip


# DEC-23, KX-04, FIX-01: on the Platform team board this task comes first in To Do. On the Kiosk
# rollout project board it stays after "Order the floor stands", so the two orders differ.
TEAM_BOARD_FIRST = "Write the visitor guide"
