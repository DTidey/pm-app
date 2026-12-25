"""Custom field definitions and values of the scale profile (FIX-02, spec 065 I3-20, packet 112).

C (FIX-02, CF-11): 50 active organisation task fields (the CF-11 maximum), the maximum of 30
active project custom fields on the largest board, and one select field with 100 options. All
nine types are present in each tier. Spec 065 section j names "skewed data and dense custom
fields". The densities and skews below are workload assumptions of packet 112, not business
limits (FIX-02): spec 112, "Generated field data".

The values use the stored form of ARCHITECTURE.md 5.2, so `normalise()` returns each one
unchanged. A person value names the creator or the assignees of the task: eligible writers.
"""

from __future__ import annotations

import datetime
import json
import random
from collections.abc import Callable, Iterator
from dataclasses import dataclass, field
from typing import Any

from pm.modules.fields.enums import KEY_ALPHABET, FieldType
from pm.operator.scale.identity import DAY, stream, uuid7
from pm.operator.scale.people import People
from pm.operator.scale.projects import ProjectPlan
from pm.operator.scale.rows import TableRows
from pm.operator.scale.tasks import Group, TaskPlan
from pm.operator.scale.text import exact_length, sentence

FIELD_COLUMNS = (
    "id", "key", "tier", "record_type", "project_id", "label", "type", "settings",
    "display_order", "state", "show_on_cards", "created_at", "created_by", "updated_at",
    "updated_by",
)  # fmt: skip
ORGANISATION_FIELDS = 50  # C (FIX-02, CF-11): the maximum for tasks
PROJECT_FIELDS = 30  # C (FIX-02, CF-11): the maximum on the largest board
BIG_SELECT_OPTIONS = 100  # C (FIX-02): one select field with 100 options
# Workload assumptions (spec 112). Dense: a value on every task. Sparse: 20 percent of the
# tasks. Project fields: 50 percent of the largest board. 2 percent of the long text values
# are at the CF-11 limit of 10,000 characters.
SPARSE, PROJECT_DENSITY, BIG_SELECT_DENSITY = 0.2, 0.5, 0.8
LONG_VALUES = 0.02
LONG_TEXT_MAX = 10_000
SMALL_OPTIONS = 8
PRIORITY = ("Low", "Medium", "High", "Urgent")
PRIORITY_WEIGHTS = (10, 50, 30, 10)  # skewed: half of the tasks are Medium
CARD_LABELS = frozenset({"Priority", "Estimate", "Due date", "Component", "Owner", "Labels"})
_COLOURS = ("grey", "red", "orange", "yellow", "green", "teal", "blue", "purple", "pink")
_TYPES = tuple(FieldType)


@dataclass
class FieldPlan:
    label: str
    type: FieldType
    density: float
    settings: dict[str, Any]
    project: ProjectPlan | None = None
    key: str = ""
    weights: tuple[float, ...] = ()  # option weights of a select field (skew)
    tasks: set[int] = field(default_factory=set)  # task positions with a value


def _key(rng: random.Random, prefix: str, taken: set[str]) -> str:
    while True:
        value = prefix + "".join(rng.choice(KEY_ALPHABET) for _ in range(6))
        if value not in taken:
            taken.add(value)
            return value


def _options(rng: random.Random, labels: list[str], taken: set[str]) -> dict[str, Any]:
    return {
        "options": [
            {"id": _key(rng, "opt_", taken), "label": label,
             "colour": _COLOURS[order % len(_COLOURS)], "order": order}
            for order, label in enumerate(labels)
        ]
    }  # fmt: skip


def _settings(rng: random.Random, kind: FieldType, number: int, taken: set[str]) -> dict[str, Any]:
    if kind in (FieldType.SINGLE_SELECT, FieldType.MULTI_SELECT):
        return _options(rng, [f"Option {i + 1}" for i in range(SMALL_OPTIONS)], taken)
    if kind is FieldType.NUMBER:
        return {"decimal_places": 2, "unit": None}
    if kind is FieldType.PERSON:
        return {"cardinality": "multiple" if number % 2 else "single"}
    return {}


def _organisation(rng: random.Random, taken: set[str]) -> list[FieldPlan]:
    """Five dense fields, the 100-option select, then 44 sparse fields of the nine types."""
    big = [f"Component {i + 1:03d}" for i in range(BIG_SELECT_OPTIONS)]
    plans = [
        FieldPlan("Priority", FieldType.SINGLE_SELECT, 1.0, _options(rng, list(PRIORITY), taken),
                  weights=PRIORITY_WEIGHTS),
        FieldPlan("Estimate", FieldType.NUMBER, 1.0, {"decimal_places": 2, "unit": "days"}),
        FieldPlan("Due date", FieldType.DATE, 1.0, {}),
        FieldPlan("Approved", FieldType.CHECKBOX, 1.0, {}),
        FieldPlan("Owner", FieldType.PERSON, 1.0, {"cardinality": "single"}),
        # Zipf skew: option k has the weight 1/k, so option 1 holds about 19 percent of values.
        FieldPlan("Component", FieldType.SINGLE_SELECT, BIG_SELECT_DENSITY,
                  _options(rng, big, taken), weights=tuple(1 / k for k in range(1, 101))),
        FieldPlan("Labels", FieldType.MULTI_SELECT, SPARSE, _settings(
            rng, FieldType.MULTI_SELECT, 0, taken)),
    ]  # fmt: skip
    for number in range(len(plans), ORGANISATION_FIELDS):
        kind = _TYPES[number % len(_TYPES)]
        label = f"Organisation {kind.value} {number + 1:02d}"
        plans.append(FieldPlan(label, kind, SPARSE, _settings(rng, kind, number, taken)))
    return plans


def _project(rng: random.Random, largest: ProjectPlan, taken: set[str]) -> list[FieldPlan]:
    plans = []
    for number in range(PROJECT_FIELDS):
        kind = _TYPES[number % len(_TYPES)]
        settings = _settings(rng, kind, number, taken)
        plans.append(FieldPlan(f"Project {kind.value} {number + 1:02d}", kind, PROJECT_DENSITY,
                               settings, largest))  # fmt: skip
    return plans


def plan_fields(
    seed: int, tasks: list[TaskPlan], projects: list[ProjectPlan], largest: int
) -> list[FieldPlan]:
    """Every definition, with the positions of the tasks that hold a value (exact counts)."""
    rng, taken = stream(seed, "field"), set[str]()
    plans = _organisation(rng, taken) + _project(rng, projects[largest], taken)
    on_largest = [i for i, plan in enumerate(tasks) if plan.group is Group.LARGEST]
    for plan in plans:
        plan.key = _key(rng, "f_", taken)
        pool = on_largest if plan.project is not None else list(range(len(tasks)))
        plan.tasks = set(rng.sample(pool, round(plan.density * len(pool))))
    return plans


def _person(rng: random.Random, plan: FieldPlan, task: TaskPlan, people: People) -> list[str]:
    writers = sorted({task.creator, *task.assignees})
    if plan.settings.get("cardinality") == "multiple":
        chosen = rng.sample(writers, rng.randint(1, min(3, len(writers))))
        return [str(people.users[n]) for n in sorted(chosen)]
    return [str(people.users[task.creator])]


def _option(rng: random.Random, plan: FieldPlan) -> str:
    options: list[str] = [option["id"] for option in plan.settings["options"]]
    if plan.weights:
        return rng.choices(options, weights=plan.weights)[0]
    return rng.choice(options)


def _value(
    rng: random.Random, plan: FieldPlan, task: TaskPlan, people: People, today: datetime.date
) -> Any:
    makers: dict[FieldType, Callable[[], Any]] = {
        FieldType.TEXT: lambda: sentence(rng, 1, 6),
        FieldType.LONG_TEXT: lambda: exact_length(rng, "Field text. ", LONG_TEXT_MAX)
        if rng.random() < LONG_VALUES else sentence(rng, 10, 40),
        FieldType.NUMBER: lambda: round(rng.uniform(0, 1000), 2),
        FieldType.DATE: lambda: (today + rng.randint(-365, 365) * DAY).isoformat(),
        FieldType.SINGLE_SELECT: lambda: _option(rng, plan),
        FieldType.MULTI_SELECT: lambda: sorted(
            rng.sample([o["id"] for o in plan.settings["options"]], rng.randint(1, 3))),
        FieldType.PERSON: lambda: _person(rng, plan, task, people),
        FieldType.CHECKBOX: lambda: rng.random() < 0.3,
        FieldType.URL: lambda: f"https://example.invalid/{task.number}/{rng.randint(1, 999)}",
    }  # fmt: skip
    return makers[plan.type]()


def task_values(
    seed: int,
    reference: datetime.datetime,
    tasks: list[TaskPlan],
    plans: list[FieldPlan],
    people: People,
) -> Iterator[str]:
    """The `custom_values` JSON text of each task, in task order."""
    rng, today = stream(seed, "field_value"), reference.date()
    for position, task in enumerate(tasks):
        values = {
            plan.key: _value(rng, plan, task, people, today)
            for plan in plans
            if position in plan.tasks
        }
        yield json.dumps(values, sort_keys=True, ensure_ascii=False)


def field_table(
    seed: int, reference: datetime.datetime, plans: list[FieldPlan], people: People
) -> TableRows:
    ids, table = stream(seed, "field_id"), TableRows("field_definition", FIELD_COLUMNS)
    created = reference - 400 * DAY
    for order, plan in enumerate(plans):
        tier = "organisation" if plan.project is None else "project"
        project_id = None if plan.project is None else plan.project.id
        table.rows.append((
            uuid7(created, ids), plan.key, tier, "task", project_id, plan.label, plan.type.value,
            json.dumps(plan.settings, sort_keys=True), order, "active",
            plan.project is None and plan.label in CARD_LABELS, created, people.operator, created,
            people.operator,
        ))  # fmt: skip
    return table
