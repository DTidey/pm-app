"""Generate the whole scale profile in memory, and its digest."""

from __future__ import annotations

import datetime
import hashlib
from dataclasses import astuple

from pm.operator.scale import profile as p
from pm.operator.scale.access import readable_tasks, reads_project
from pm.operator.scale.fields import field_table, plan_fields, task_values
from pm.operator.scale.people import People, generate_people, role_of, subject
from pm.operator.scale.projects import ProjectPlan, generate_projects
from pm.operator.scale.rows import ScaleData, WorkloadAccount
from pm.operator.scale.tasks import TaskPlan, plan_tasks, task_tables


def _workload(
    people: People, projects: list[ProjectPlan], tasks: list[TaskPlan]
) -> tuple[WorkloadAccount, ...]:
    """FIX-03: the expected counts of each AT-32 account, from the generated data only."""
    scopes = [(plan.project, plan.team) for plan in tasks]
    accounts = []
    for number in p.WORKLOAD:
        readable = {plan.index for plan in projects if reads_project(number, plan.access, people)}
        accounts.append(
            WorkloadAccount(
                number=number,
                subject=subject(number),
                role=role_of(number).value,
                visible_projects=len(readable),
                readable_tasks=readable_tasks(number, scopes, readable, people),
            )
        )
    return tuple(accounts)


def generate(
    seed: int, reference: datetime.datetime, issuer: str, profile: p.ScaleProfile = p.FULL
) -> ScaleData:
    """The rows of the scale profile. The same arguments always give the same rows."""
    if reference.tzinfo is None:
        raise ValueError("the reference time needs a time zone")
    reference = reference.astimezone(datetime.UTC)
    people, people_tables = generate_people(seed, reference, issuer)
    projects, project_tables, largest = generate_projects(seed, reference, people)
    tasks = plan_tasks(seed, reference, profile, people, projects, largest)
    fields = plan_fields(seed, tasks, projects, largest)  # packet 112
    values = task_values(seed, reference, tasks, fields, people)
    tables = people_tables + project_tables + [field_table(seed, reference, fields, people)]
    tables += task_tables(seed, tasks, people, projects, values)
    return ScaleData(tuple(tables), projects[largest].id, _workload(people, projects, tasks))


def _text(value: object) -> str:
    if value is None:
        return "\\N"
    if isinstance(value, datetime.datetime | datetime.date):
        return value.isoformat()
    return str(value)


def digest(data: ScaleData) -> str:
    """A SHA-256 value of every table name, column name and value, in row order, then of the
    workload list. Round 4: the list is part of the data that packet 033 records, and another
    list can leave every row the same (seed 46)."""
    hasher = hashlib.sha256()
    for table in data.tables:
        hasher.update(f"{table.name}\x1e{'\x1f'.join(table.columns)}\x1e".encode())
        for row in table.rows:
            hasher.update(("\x1f".join(_text(value) for value in row) + "\x1e").encode())
    hasher.update(b"workload\x1e")
    for account in data.workload:
        fields = astuple(account)
        hasher.update(("\x1f".join(_text(value) for value in fields) + "\x1e").encode())
    return hasher.hexdigest()
