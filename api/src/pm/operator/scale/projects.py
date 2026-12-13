"""Projects and grants of the scale profile, with the access path classes of FIX-02."""

from __future__ import annotations

import datetime
import random
import uuid
from dataclasses import dataclass

from pm.modules.projects.enums import PROJECT_NAME_MAX, LifecycleStatus, Priority, Visibility
from pm.modules.tasks.enums import DESCRIPTION_MAX
from pm.operator.scale import profile as p
from pm.operator.scale.access import ProjectAccess, reads_project
from pm.operator.scale.identity import DAY, SECOND, stream, uuid7
from pm.operator.scale.people import People, is_writer
from pm.operator.scale.rows import Row, TableRows
from pm.operator.scale.text import exact_length, sentence

PROJECT_COLUMNS = (
    "id", "display_number", "name", "owner_id", "visibility", "lifecycle_status", "archived",
    "revision", "created_at", "created_by", "updated_at", "updated_by", "description",
    "start_date", "target_date", "priority",
)  # fmt: skip
GRANT_COLUMNS = ("id", "project_id", "user_id", "team_id", "created_at", "created_by")
_ORGANISATION = {p.GrantClass.ORGANISATION, p.GrantClass.ORGANISATION_TEAM}
_ACTIVE_TEAMS = range(p.TEAMS - 1)


@dataclass
class ProjectPlan:
    """One project as the task generator needs it."""

    index: int  # 0-based; the display number is index + 1
    id: uuid.UUID
    created: datetime.datetime
    grant_class: p.GrantClass
    access: ProjectAccess
    home_teams: list[int]
    writers: list[int]  # enabled writers who read the project: creators and assignees


def _classes(rng: random.Random, largest: int) -> tuple[list[p.GrantClass], list[LifecycleStatus]]:
    """Seeded class lists for every project. The largest board is restricted with team and user
    grants, and Active (AT-32 "large/restricted boards")."""
    grants = dict(p.GRANT_CLASSES)
    grants[p.GrantClass.BOTH] -= 1
    states = dict(p.LIFECYCLE)
    states[LifecycleStatus.ACTIVE] -= 1
    grant_list, state_list = p.quota(grants, p.PROJECTS - 1), p.quota(states, p.PROJECTS - 1)
    rng.shuffle(grant_list)
    rng.shuffle(state_list)
    grant_list.insert(largest, p.GrantClass.BOTH)
    state_list.insert(largest, LifecycleStatus.ACTIVE)
    return grant_list, state_list


def _archived(rng: random.Random, states: list[LifecycleStatus]) -> set[int]:
    ended = [i for i, s in enumerate(states) if s in {LifecycleStatus.COMPLETED,
                                                      LifecycleStatus.CANCELLED}]  # fmt: skip
    return set(rng.sample(ended, p.ARCHIVED_PROJECTS))


def _access(
    rng: random.Random, grant_class: p.GrantClass, owner: int, largest: bool
) -> ProjectAccess:
    access = ProjectAccess(organisation=grant_class in _ORGANISATION, owner=owner)
    excluded = {*p.ADMINISTRATORS, *p.ORG_ONLY_VIEWERS, *p.SUSPENDED, owner}
    grantees = [n for n in range(1, p.ACCOUNTS + 1) if n not in excluded]
    if grant_class is p.GrantClass.ORGANISATION_TEAM:
        access.team_grants = {rng.choice(_ACTIVE_TEAMS)}
    elif grant_class in {p.GrantClass.TEAM, p.GrantClass.BOTH}:
        size = p.LARGEST_BOARD_TEAM_GRANTS if largest else rng.randint(1, 2)
        access.team_grants = set(rng.sample(_ACTIVE_TEAMS, size))
    if grant_class is p.GrantClass.USER:
        access.user_grants = set(rng.sample(grantees, rng.randint(1, 4)))
    elif grant_class is p.GrantClass.BOTH:
        access.user_grants = set(rng.sample(grantees, rng.randint(1, 3)))
    elif grant_class is p.GrantClass.RETIRED_TEAM_ONLY:
        access.team_grants = {p.RETIRED_TEAM}
    elif grant_class is p.GrantClass.SUSPENDED_USER_ONLY:
        access.user_grants = {rng.choice(sorted(p.SUSPENDED))}
    return access


def _grant_workload_writers(rng: random.Random, access: ProjectAccess, people: People) -> None:
    """AT-32: at least two workload Contributors read the largest board, so they can write on it
    at every seed. Add user grants for the missing ones, chosen by the seed."""
    contributors = [n for n in p.WORKLOAD if n in p.CONTRIBUTORS]
    readers = [n for n in contributors if reads_project(n, access, people)]
    missing = p.LARGEST_BOARD_WORKLOAD_WRITERS - len(readers)
    if missing > 0:
        others = [n for n in contributors if n not in readers]
        access.user_grants |= set(rng.sample(others, missing))


def _home_teams(rng: random.Random, access: ProjectAccess, largest: bool) -> list[int]:
    """The teams of the project's tasks: its active granted teams first, then random ones."""
    teams = sorted(access.team_grants - {p.RETIRED_TEAM})
    size = p.LARGEST_BOARD_TEAMS if largest else max(len(teams), rng.randint(1, 3))
    others = [t for t in _ACTIVE_TEAMS if t not in teams]
    return teams + rng.sample(others, size - len(teams))


def _text(rng: random.Random, index: int, long: bool, short: bool) -> tuple[str, str | None]:
    name = f"Scale project {index + 1:03d} {sentence(rng, 1, 4).lower()}"
    if long:
        prefix = f"Scale project {index + 1:03d} "
        name = exact_length(rng, prefix, PROJECT_NAME_MAX)
        return name, exact_length(rng, "Long text. ", DESCRIPTION_MAX, paragraphs=True)
    return name, sentence(rng, 8, 40) if short else None


def _dates(
    rng: random.Random, created: datetime.datetime
) -> tuple[datetime.date | None, datetime.date | None]:
    if rng.random() < 0.2:
        return None, None
    start = created.date() + rng.randint(0, 60) * DAY
    return start, start + rng.randint(30, 400) * DAY if rng.random() < 0.8 else None


@dataclass
class _Context:
    rng: random.Random
    reference: datetime.datetime
    people: People
    largest: int
    archived: set[int]
    long_text: set[int]
    short: list[bool]


def _project(
    context: _Context, index: int, grant_class: p.GrantClass, state: LifecycleStatus
) -> tuple[Row, ProjectPlan]:
    rng, people = context.rng, context.people
    created = context.reference - 450 * DAY + index * 60 * SECOND
    owner = rng.choice([n for n in range(1, p.ACCOUNTS + 1) if is_writer(n)])
    largest = index == context.largest
    access = _access(rng, grant_class, owner, largest)
    if largest:
        _grant_workload_writers(rng, access, people)
    name, description = _text(rng, index, index in context.long_text, context.short[index])
    start, target = _dates(rng, created)
    priority = rng.choice(list(Priority)).value
    visibility = Visibility.ORGANISATION if access.organisation else Visibility.RESTRICTED
    project_id = uuid7(created, rng)
    row = (project_id, index + 1, name, people.users[owner], visibility.value, state.value,
           index in context.archived, 1, created, people.operator, created, people.operator,
           description, start, target, priority)  # fmt: skip
    writers = [n for n in people.users if is_writer(n) and reads_project(n, access, people)]
    home = _home_teams(rng, access, largest)
    return row, ProjectPlan(index, project_id, created, grant_class, access, home, writers)


def _grant_rows(
    plans: list[ProjectPlan], people: People, seed: int, reference: datetime.datetime
) -> TableRows:
    rng = stream(seed, "project_access_grant")
    table = TableRows("project_access_grant", GRANT_COLUMNS)
    created = reference - 440 * DAY
    for plan in plans:
        row: Row
        for number in sorted(plan.access.user_grants):
            row = (uuid7(created, rng), plan.id, people.users[number], None, created,
                   people.operator)  # fmt: skip
            table.rows.append(row)
        for team in sorted(plan.access.team_grants):
            row = (uuid7(created, rng), plan.id, None, people.teams[team], created,
                   people.operator)  # fmt: skip
            table.rows.append(row)
    return table


def generate_projects(
    seed: int, reference: datetime.datetime, people: People
) -> tuple[list[ProjectPlan], list[TableRows], int]:
    """The projects, their tables and the index of the project with the largest board."""
    rng = stream(seed, "project")
    largest = rng.randrange(p.PROJECTS)
    grant_classes, states = _classes(rng, largest)
    long_text = set(rng.sample(range(p.PROJECTS), p.LONG_TEXT_PROJECTS))
    short = p.quota({True: p.SHORT_PROJECT_DESCRIPTIONS,
                     False: 100 - p.SHORT_PROJECT_DESCRIPTIONS}, p.PROJECTS)  # fmt: skip
    rng.shuffle(short)
    context = _Context(rng, reference, people, largest, _archived(rng, states), long_text, short)
    table = TableRows("project", PROJECT_COLUMNS)
    plans = []
    for index in range(p.PROJECTS):
        row, plan = _project(context, index, grant_classes[index], states[index])
        table.rows.append(row)
        plans.append(plan)
    return plans, [table, _grant_rows(plans, people, seed, reference)], largest
