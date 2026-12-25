"""Tasks, board ranks, assignments and task history of the scale profile.

Three groups: the largest board, the other project tasks and the operational tasks. Each class
(state, assignees, long text, archive flag, Done window) is a quota of its group, placed by a
seeded shuffle. Each task row agrees with its history (ACT-01), as in the demo fixture.
"""

from __future__ import annotations

import datetime
import json
import random
import uuid
from collections import Counter
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from enum import StrEnum
from itertools import accumulate

from fractional_indexing import generate_n_keys_between

from pm.modules.activity.enums import ActivityAction, Audience
from pm.modules.activity.service import assignee_details, created_details, workflow_details
from pm.modules.tasks.enums import DESCRIPTION_MAX, TASK_TITLE_MAX, WorkflowState
from pm.operator.scale import profile as p
from pm.operator.scale.identity import DAY, SECOND, seconds_before, stream, uuid7
from pm.operator.scale.people import People, is_writer
from pm.operator.scale.projects import ProjectPlan
from pm.operator.scale.rows import Row, TableRows
from pm.operator.scale.text import exact_length, sentence

TASK_COLUMNS = (
    "id", "display_number", "title", "description", "team_id", "project_id", "workflow_state",
    "archived", "detail_revision", "workflow_revision", "scope_revision", "state_entered_at",
    "project_board_rank", "team_board_rank", "created_at", "created_by", "updated_at",
    "updated_by", "custom_values",
)  # fmt: skip
ASSIGNMENT_COLUMNS = ("task_id", "user_id", "created_at", "created_by")
ACTIVITY_COLUMNS = (
    "id", "occurred_at", "actor_id", "action", "audience", "task_id", "project_id", "details",
)  # fmt: skip
HOUR = datetime.timedelta(hours=1)
PARETO_ALPHA = 1.2
PARETO_CAP = 10.0  # no other project board comes near the largest board


class Group(StrEnum):
    LARGEST = "largest"
    PROJECT = "project"
    OPERATIONAL = "operational"


@dataclass(slots=True)
class TaskPlan:
    group: Group
    state: WorkflowState
    assignee_class: int
    long_text: bool
    short_text: bool
    archived: bool
    in_window: bool
    project: int | None = None
    team: int = 0
    created: datetime.datetime = datetime.datetime.min
    entered: datetime.datetime = datetime.datetime.min
    creator: int = 0
    assignees: list[int] = field(default_factory=list)
    number: int = 0
    id: uuid.UUID = uuid.UUID(int=0)
    ranks: dict[str, str] = field(default_factory=dict)


def _shuffled[T](rng: random.Random, shares: dict[T, int], size: int) -> list[T]:
    labels = p.quota(shares, size)
    rng.shuffle(labels)
    return labels


def _group(rng: random.Random, group: Group, size: int) -> list[TaskPlan]:
    states = _shuffled(rng, p.STATE_SHARES, size)
    assignees = _shuffled(rng, p.ASSIGNEE_SHARES, size)
    long_text = _shuffled(rng, {True: p.LONG_TEXT_TASKS, False: 100 - p.LONG_TEXT_TASKS}, size)
    short = {True: p.SHORT_TASK_DESCRIPTIONS, False: 100 - p.SHORT_TASK_DESCRIPTIONS}
    short_text = _shuffled(rng, short, size)
    archive = 0 if group is Group.LARGEST else p.ARCHIVED_TASKS
    archived = _shuffled(rng, {True: archive, False: 100 - archive}, size)
    done = states.count(WorkflowState.DONE)
    window = 100 if group is Group.LARGEST else p.DONE_IN_WINDOW
    in_window = iter(_shuffled(rng, {True: window, False: 100 - window}, done))
    return [
        TaskPlan(group, state, assignee_class, long, short, archive_flag,
                 next(in_window) if state is WorkflowState.DONE else False)
        for state, assignee_class, long, short, archive_flag in zip(
            states, assignees, long_text, short_text, archived, strict=True)
    ]  # fmt: skip


@dataclass
class _Capacity:
    """No other project board and no team board reaches the size of the largest board, at every
    seed and divisor (AC5). The cap counts every task, archived and old Done tasks included, so
    it holds for every board view."""

    cap: int
    projects: Counter[int] = field(default_factory=Counter)
    teams: Counter[int] = field(default_factory=Counter)

    def team(self, rng: random.Random, preferred: list[int]) -> int:
        """A seeded choice among the preferred teams with room, else among all active teams."""
        for candidates in (preferred, list(range(p.TEAMS - 1))):
            room = [t for t in candidates if self.teams[t] < self.cap]
            if room:
                chosen = rng.choice(room)
                self.teams[chosen] += 1
                return chosen
        raise ValueError("the active teams have no room for another task")

    def take(self, team: int) -> int:
        """Round 3: a fixed team, so the largest board has a task on each of its home teams."""
        self.teams[team] += 1
        return team


def _project_choice(
    rng: random.Random, others: list[ProjectPlan], weights: list[float], capacity: _Capacity
) -> ProjectPlan:
    """A weighted, seeded choice of a project with room. A full project is drawn again."""
    cumulative = list(accumulate(weights))
    while True:
        (project,) = rng.choices(others, cum_weights=cumulative)
        if capacity.projects[project.index] < capacity.cap:
            capacity.projects[project.index] += 1
            return project


def _place(
    rng: random.Random, plans: list[TaskPlan], projects: list[ProjectPlan], largest_index: int
) -> None:
    """The project and the team of each task. The largest board takes its teams first."""
    largest = projects[largest_index]
    others = [plan for plan in projects if plan is not largest]
    weights = [min(rng.paretovariate(PARETO_ALPHA), PARETO_CAP) for _ in others]
    capacity = _Capacity(cap=sum(1 for plan in plans if plan.group is Group.LARGEST) - 1)
    for group in Group:
        for number, plan in enumerate(plan for plan in plans if plan.group is group):
            if group is Group.LARGEST and number < len(largest.home_teams):
                plan.project, plan.team = largest.index, capacity.take(largest.home_teams[number])
            elif group is Group.LARGEST:
                plan.project, plan.team = largest.index, capacity.team(rng, largest.home_teams)
            elif group is Group.PROJECT:
                project = _project_choice(rng, others, weights, capacity)
                plan.project, plan.team = project.index, capacity.team(rng, project.home_teams)
            else:
                plan.team = capacity.team(rng, list(range(p.TEAMS - 1)))


def _times(rng: random.Random, plan: TaskPlan, reference: datetime.datetime) -> None:
    """The creation time and the time that the task entered its state. A moved task entered its
    state at least an hour after its creation and its assignee events."""
    if plan.state is WorkflowState.TODO:
        plan.created = plan.entered = seconds_before(reference, rng, HOUR, 400 * DAY)
        return
    if plan.state is WorkflowState.DONE and plan.in_window:  # KX-05: inside 30 days
        plan.entered = seconds_before(reference, rng, HOUR, 29 * DAY)
    elif plan.state is WorkflowState.DONE:
        plan.entered = seconds_before(reference, rng, 31 * DAY, 395 * DAY)
    else:
        plan.entered = seconds_before(reference, rng, HOUR, 395 * DAY)
    plan.created = seconds_before(plan.entered, rng, HOUR, 30 * DAY)


def _people(rng: random.Random, plan: TaskPlan, pool: list[int]) -> None:
    """TK-03.P, AC-17: the creator and the assignees are eligible writers of the task."""
    if len(pool) < 2:
        raise ValueError("every task needs at least two eligible writers")
    plan.creator = rng.choice(pool)
    size = plan.assignee_class if plan.assignee_class < 2 else rng.randint(2, p.MAX_ASSIGNEES)
    plan.assignees = sorted(rng.sample(pool, min(size, len(pool))))


def in_default_view(plan: TaskPlan) -> bool:
    """The board read without the expanded Done section: no archived task, and no Done task
    outside the KX-05 window of the reference time."""
    return not plan.archived and (plan.state is not WorkflowState.DONE or plan.in_window)


def in_expanded_view(plan: TaskPlan) -> bool:
    """The board read with the older Done tasks: every task that is not archived."""
    return not plan.archived


def _differ(column: list[TaskPlan]) -> None:
    """In a shuffled project column, the tasks of each team must not keep their team board
    order (display order) in any board view (round 3).

    The default view is a subset of the expanded view, which is a subset of all tasks. So one
    inverted pair in the smallest view with two tasks inverts every larger view. Where the
    shuffle kept the order there, swap the first and the last of them."""
    positions: dict[int, list[int]] = {}
    for position, plan in enumerate(column):
        positions.setdefault(plan.team, []).append(position)
    for team_positions in positions.values():
        shown = team_positions
        for view in (in_default_view, in_expanded_view):
            visible = [i for i in team_positions if view(column[i])]
            if len(visible) > 1:
                shown = visible
                break
        numbers = [column[i].number for i in shown]
        if len(numbers) > 1 and numbers == sorted(numbers):
            first, last = shown[0], shown[-1]
            column[first], column[last] = column[last], column[first]


def _ranks(rng: random.Random, plans: list[TaskPlan]) -> None:
    """DEC-23: fresh keys for every column. The team board follows the display numbers. The
    project board is a seeded shuffle, so the two orders differ for the same tasks of every
    project, team and state with more than one task."""
    columns: dict[tuple[str, int, WorkflowState], list[TaskPlan]] = {}
    for plan in plans:  # display order
        columns.setdefault(("team", plan.team, plan.state), []).append(plan)
        if plan.project is not None:
            columns.setdefault(("project", plan.project, plan.state), []).append(plan)
    for (board, _scope, _state), column in columns.items():  # insertion order: deterministic
        if board == "project":
            rng.shuffle(column)
            _differ(column)
        keys = generate_n_keys_between(None, None, len(column))
        for plan, key in zip(column, keys, strict=True):
            plan.ranks[board] = key


def plan_tasks(
    seed: int,
    reference: datetime.datetime,
    profile: p.ScaleProfile,
    people: People,
    projects: list[ProjectPlan],
    largest: int,
) -> list[TaskPlan]:
    """Every task, in display order, with its people, times and ranks."""
    rng = stream(seed, "task")
    plans = _group(rng, Group.LARGEST, profile.largest_board)
    plans += _group(rng, Group.PROJECT, profile.project_tasks - profile.largest_board)
    plans += _group(rng, Group.OPERATIONAL, profile.operational_tasks)
    _place(rng, plans, projects, largest)
    team_pools = {t: sorted(n for n in members if is_writer(n))
                  for t, members in people.members.items()}  # fmt: skip
    for plan in plans:
        _times(rng, plan, reference)
        pool = projects[plan.project].writers if plan.project is not None else team_pools[plan.team]
        _people(rng, plan, pool)
    order = sorted(range(len(plans)), key=lambda i: (plans[i].created, i))
    plans = [plans[i] for i in order]
    ids = stream(seed, "task_id")
    for number, plan in enumerate(plans, start=1):
        plan.number, plan.id = number, uuid7(plan.created, ids)
    _ranks(stream(seed, "rank"), plans)
    return plans


def _task_row(
    rng: random.Random,
    plan: TaskPlan,
    people: People,
    projects: list[ProjectPlan],
    custom_values: str,
) -> tuple[object, ...]:
    if plan.long_text:
        title = exact_length(rng, "Long title ", TASK_TITLE_MAX)
        description: str | None = exact_length(rng, "Long text. ", DESCRIPTION_MAX, paragraphs=True)
    else:
        title = sentence(rng, 3, 9)
        description = sentence(rng, 10, 60) if plan.short_text else None
    moved = plan.state is not WorkflowState.TODO
    updated = plan.entered if moved else plan.created + len(plan.assignees) * SECOND
    project_id = projects[plan.project].id if plan.project is not None else None
    creator = people.users[plan.creator]
    return (plan.id, plan.number, title, description, people.teams[plan.team], project_id,
            plan.state.value, plan.archived, 1, 2 if moved else 1, 1, plan.entered,
            plan.ranks.get("project"), plan.ranks["team"], plan.created, creator, updated,
            creator, custom_values)  # fmt: skip


def _history(
    plan: TaskPlan, people: People, project_id: uuid.UUID | None, event_id: Callable[..., uuid.UUID]
) -> tuple[list[Row], list[Row]]:
    """ACT-01: the created event, one event for each assignee, then the move from To do."""
    creator, team = people.users[plan.creator], people.teams[plan.team]
    events: list[tuple[datetime.datetime, ActivityAction, dict[str, object]]] = [
        (plan.created, ActivityAction.TASK_CREATED, created_details(team, project_id))
    ]
    assignments: list[Row] = []
    for offset, number in enumerate(plan.assignees, start=1):
        moment = plan.created + offset * SECOND
        assignments.append((plan.id, people.users[number], moment, creator))
        events.append((moment, ActivityAction.TASK_ASSIGNEE_ADDED,
                       assignee_details(people.users[number])))  # fmt: skip
    if plan.state is not WorkflowState.TODO:
        details = workflow_details(WorkflowState.TODO.value, plan.state.value)
        events.append((plan.entered, ActivityAction.TASK_WORKFLOW_CHANGED, details))
    activity: list[Row] = [
        (event_id(moment), moment, creator, action.value, Audience.TASK_READERS.value, plan.id,
         project_id, json.dumps(details, sort_keys=True))
        for moment, action, details in events
    ]  # fmt: skip
    return assignments, activity


def task_tables(
    seed: int,
    plans: list[TaskPlan],
    people: People,
    projects: list[ProjectPlan],
    custom_values: Iterable[str],
) -> list[TableRows]:
    """Packet 112: `custom_values` holds the JSON text of each task, in task order."""
    rng, ids = stream(seed, "task_text"), stream(seed, "activity")
    tasks = TableRows("task", TASK_COLUMNS)
    assignments = TableRows("task_assignment", ASSIGNMENT_COLUMNS)
    activity = TableRows("activity", ACTIVITY_COLUMNS)
    for plan, values in zip(plans, custom_values, strict=True):
        tasks.rows.append(_task_row(rng, plan, people, projects, values))
        project_id = projects[plan.project].id if plan.project is not None else None
        added, events = _history(plan, people, project_id, lambda moment: uuid7(moment, ids))
        assignments.rows.extend(added)
        activity.rows.extend(events)
    return [tasks, assignments, activity]
