"""The Increment 3 small fixture (FIX-01, spec 065 build row I3-20, packet 112).

It extends the small profile of DEC-50.2, the access fixture and the demo fixture, with the
Increment 3 data: custom fields of all nine types with values, comments, operational tasks on
the team boards and the person-field fixture of N-021 (`fields_people.py`). The rows are in
`increment3_data.py`. Every time comes from the injected reference time, and the rows have fixed
UUIDv7 IDs, so a rerun changes nothing.

The caller writes the access fixture and the demo fixture first, and takes
lock_increment3_columns() before any row lock (DEC-29.4 step 3). `dev-seed` does not write this
fixture (packet 112, log): the tests and a later acceptance packet load it.

This module writes protected tables directly. It is a reviewed operator exception of the
import-linter contract (POL-01, ARCHITECTURE.md 4.5). Development and tests only.
"""

from __future__ import annotations

import datetime
import uuid
from collections.abc import Mapping
from dataclasses import dataclass

from fractional_indexing import generate_key_between
from sqlalchemy import BindParameter, bindparam, func, select
from sqlalchemy.dialects.postgresql import JSONB, insert
from sqlalchemy.ext.asyncio import AsyncConnection

from pm.auth.bootstrap import api_operator_account
from pm.auth.models import Role, admin_audit, user
from pm.modules.activity.enums import ActivityAction
from pm.modules.activity.service import created_details, record_task_activity, workflow_details
from pm.modules.comments.models import task_comment
from pm.modules.fields.enums import RESTORED_ACTION, RETIRED_ACTION, FieldState, RecordType, Tier
from pm.modules.fields.models import field_definition
from pm.modules.projects.models import project
from pm.modules.tasks.enums import WorkflowState
from pm.modules.tasks.models import task
from pm.modules.tasks.ranks import Column as RankColumn
from pm.modules.tasks.ranks import bottom_rank, lock_columns, task_columns
from pm.modules.teams.models import team_membership
from pm.operator.access_fixture import team_id
from pm.operator.demo_fixture import DEMO_TASKS, WEBSITE, demo_project_id
from pm.operator.fields_people import seed_picker_people
from pm.operator.increment3_data import (
    COMMENTS,
    FIELDS,
    OPERATIONAL_TASKS,
    TEAM_BOARD_FIRST,
    WEBSITE_CARD_KEYS,
    FixtureField,
    OperationalTask,
    People,
    fixture_id,
    task_values,
)

SUSPENDED_PERSON = fixture_id(0x6FF)  # CF-08: a stored person value of a suspended user
SUSPENDED_SUBJECT = "increment3-suspended"
# The injected clock (FIX-01): every timestamp is an offset before the reference time.
PEOPLE_AGE = datetime.timedelta(days=60)  # users and memberships
FIELD_AGE = datetime.timedelta(days=30)  # field definitions
RETIRED_AGE, RESTORED_AGE = datetime.timedelta(days=20), datetime.timedelta(days=10)


@dataclass(frozen=True)
class Seeded:
    """The counts of new rows. A rerun gives all zeros."""

    fields: int
    tasks: int
    comments: int


def task_ids() -> dict[str, uuid.UUID]:
    """Every demo and operational task ID, by title."""
    found = {fixture.title: fixture.id for fixture in DEMO_TASKS}
    return found | {fixture.title: fixture.id for fixture in OPERATIONAL_TASKS}


def _columns(fixture: OperationalTask) -> list[RankColumn]:
    return task_columns(None, team_id(fixture.team), {fixture.state})


async def lock_increment3_columns(connection: AsyncConnection) -> None:
    """DEC-29.4 step 3: the team board column locks of the operational tasks, in key order."""
    await lock_columns(connection, [c for t in OPERATIONAL_TASKS for c in _columns(t)])


async def _seed_people(
    connection: AsyncConnection, issuer: str, actor: uuid.UUID, reference: datetime.datetime
) -> list[uuid.UUID]:
    joined = reference - PEOPLE_AGE
    pickers = await seed_picker_people(connection, issuer, actor=actor, joined=joined)
    await connection.execute(
        insert(user)
        .values(
            id=SUSPENDED_PERSON,
            okta_issuer=issuer,
            okta_subject=SUSPENDED_SUBJECT,
            name="Suspended person",
            email="suspended-person@example.invalid",
            role=Role.CONTRIBUTOR.value,
            suspended=True,
            created_at=joined,
            updated_at=joined,
        )
        .on_conflict_do_nothing()
    )
    await connection.execute(
        insert(team_membership)
        .values(
            team_id=team_id("Platform"),
            user_id=SUSPENDED_PERSON,
            created_by=actor,
            created_at=joined,
        )  # fmt: skip
        .on_conflict_do_nothing()
    )
    return pickers


def field_times(
    fixture: FixtureField, reference: datetime.datetime
) -> tuple[datetime.datetime, datetime.datetime]:
    """`created_at` and `updated_at` of a field: the last retire or restore updates it."""
    created = reference - FIELD_AGE
    if fixture.restored:
        return created, reference - RESTORED_AGE
    return created, reference - RETIRED_AGE if fixture.retired else created


def _definition(
    fixture: FixtureField, order: int, actor: uuid.UUID, reference: datetime.datetime
) -> dict[str, object]:
    created, updated = field_times(fixture, reference)
    return {
        "id": fixture.id,
        "key": fixture.key,
        "tier": (Tier.PROJECT if fixture.project else Tier.ORGANISATION).value,
        "record_type": RecordType.TASK.value,
        "project_id": demo_project_id(fixture.project) if fixture.project else None,
        "label": fixture.label,
        "type": fixture.type.value,
        "settings": fixture.settings,
        "display_order": order,
        "state": (FieldState.RETIRED if fixture.retired else FieldState.ACTIVE).value,
        # CON-01: each retire and each restore raises the revision once (packet 084 service).
        "revision": 1 + int(fixture.retired) + 2 * int(fixture.restored),
        "show_on_cards": fixture.show_on_cards,
        "created_at": created,
        "created_by": actor,
        "updated_at": updated,
        "updated_by": actor,
    }


def _history(
    fixture: FixtureField, actor: uuid.UUID, reference: datetime.datetime
) -> list[dict[str, object]]:
    """CF-12: the administrator audit rows that the retire and restore routes write, one for
    each change, with the details of `_audit_base()` in `pm.modules.fields.service`."""
    actions = [RETIRED_ACTION] * (fixture.retired or fixture.restored)
    actions += [RESTORED_ACTION] * fixture.restored
    details = {"field_id": str(fixture.id), "key": fixture.key, "tier": Tier.ORGANISATION.value,
               "record_type": RecordType.TASK.value, "project_id": None}  # fmt: skip
    return [
        {"id": fixture_id(0xA00 + fixture.number * 0x10 + order), "action": action,
         "occurred_at": reference - (RETIRED_AGE if order == 0 else RESTORED_AGE),
         "operator_account": api_operator_account(actor), "details": details}
        for order, action in enumerate(actions)
    ]  # fmt: skip


async def _seed_history(
    connection: AsyncConnection, actor: uuid.UUID, reference: datetime.datetime
) -> None:
    for fixture in FIELDS:
        for row in _history(fixture, actor, reference):
            await connection.execute(insert(admin_audit).values(**row).on_conflict_do_nothing())


async def _seed_fields(
    connection: AsyncConnection, actor: uuid.UUID, reference: datetime.datetime
) -> int:
    created = 0
    for order, fixture in enumerate(FIELDS):
        result = await connection.execute(
            insert(field_definition)
            .values(**_definition(fixture, order, actor, reference))
            .on_conflict_do_nothing()
            .returning(field_definition.c.id)
        )
        created += len(result.all())
    await connection.execute(
        project.update()
        .where(project.c.id == demo_project_id(WEBSITE))
        .values(card_field_keys=WEBSITE_CARD_KEYS)
    )
    return created


async def _insert_task(
    connection: AsyncConnection,
    fixture: OperationalTask,
    actor: uuid.UUID,
    reference: datetime.datetime,
) -> None:
    """At the bottom of its team board column, with the history of a create and a move."""
    team = team_id(fixture.team)
    (column,) = _columns(fixture)
    moved = fixture.state is not WorkflowState.TODO
    created = reference - datetime.timedelta(days=fixture.days_in_state + 1)
    entered = reference - datetime.timedelta(days=fixture.days_in_state) if moved else created
    await connection.execute(
        task.insert().values(
            id=fixture.id,
            title=fixture.title,
            team_id=team,
            project_id=None,
            workflow_state=fixture.state.value,
            workflow_revision=2 if moved else 1,
            state_entered_at=entered,
            team_board_rank=await bottom_rank(connection, column),
            created_at=created,
            created_by=actor,
            updated_at=entered,
            updated_by=actor,
        )
    )
    await record_task_activity(
        connection,
        actor_id=actor,
        action=ActivityAction.TASK_CREATED,
        task_id=fixture.id,
        project_id=None,
        details=created_details(team, None),
        occurred_at=created,
    )
    if moved:
        await record_task_activity(
            connection,
            actor_id=actor,
            action=ActivityAction.TASK_WORKFLOW_CHANGED,
            task_id=fixture.id,
            project_id=None,
            details=workflow_details(WorkflowState.TODO.value, fixture.state.value),
            occurred_at=entered,
        )


async def _seed_tasks(
    connection: AsyncConnection, actor: uuid.UUID, reference: datetime.datetime
) -> int:
    ids = [fixture.id for fixture in OPERATIONAL_TASKS]
    rows = await connection.execute(select(task.c.id).where(task.c.id.in_(ids)))
    existing = set(rows.scalars())
    missing = [fixture for fixture in OPERATIONAL_TASKS if fixture.id not in existing]
    for fixture in missing:
        await _insert_task(connection, fixture, actor, reference)
    return len(missing)


async def _seed_team_order(connection: AsyncConnection) -> None:
    """Move TEAM_BOARD_FIRST to the top of its team board column, if it is not there yet. The
    caller holds the column lock of Platform To Do (lock_increment3_columns())."""
    moved = task_ids()[TEAM_BOARD_FIRST]
    first = await connection.scalar(
        select(func.min(task.c.team_board_rank)).where(
            task.c.team_id == team_id("Platform"),
            task.c.workflow_state == WorkflowState.TODO.value,
            task.c.id != moved,
        )
    )
    current = await connection.scalar(select(task.c.team_board_rank).where(task.c.id == moved))
    if first is not None and current is not None and current > first:
        await connection.execute(
            task.update()
            .where(task.c.id == moved)
            .values(team_board_rank=generate_key_between(None, first))
        )


async def _seed_values(connection: AsyncConnection, people: People, today: datetime.date) -> None:
    """Merge the fixture values into each task. A rerun gives the same values."""
    ids = task_ids()
    for title, values in task_values(today, people).items():
        await connection.execute(
            task.update()
            .where(task.c.id == ids[title])
            .values(custom_values=task.c.custom_values.op("||")(_jsonb(values)))
        )


def _jsonb(values: dict[str, object]) -> BindParameter[object]:
    return bindparam("values", values, type_=JSONB)


async def _seed_comments(
    connection: AsyncConnection, users: Mapping[str, uuid.UUID], reference: datetime.datetime
) -> int:
    ids, created = task_ids(), 0
    for fixture in COMMENTS:
        moment = reference - datetime.timedelta(days=fixture.days_ago)
        author = users[fixture.author]
        hidden = {"hidden": True, "hidden_at": moment, "hidden_by": users["admin"], "revision": 2}
        result = await connection.execute(
            insert(task_comment)
            .values(
                id=fixture.id,
                task_id=ids[fixture.task],
                body=fixture.body,
                created_at=moment,
                created_by=author,
                updated_at=moment,
                updated_by=users["admin"] if fixture.hidden else author,
                **(hidden if fixture.hidden else {}),
            )
            .on_conflict_do_nothing()
            .returning(task_comment.c.id)
        )
        created += len(result.all())
    return created


async def seed_increment3_fixture(
    connection: AsyncConnection,
    users: Mapping[str, uuid.UUID],
    issuer: str,
    reference: datetime.datetime,
) -> Seeded:
    """Write the Increment 3 data after the access and demo fixtures. `users` holds `admin`,
    `owner`, `contributor` and `viewer`. The admin is `created_by`. `reference` is the injected
    clock, with a time zone."""
    if reference.tzinfo is None:
        raise ValueError("the reference time needs a time zone")
    actor = users["admin"]
    pickers = await _seed_people(connection, issuer, actor, reference)
    fields = await _seed_fields(connection, actor, reference)
    await _seed_history(connection, actor, reference)
    tasks = await _seed_tasks(connection, actor, reference)
    people = People(users["owner"], users["contributor"], users["viewer"], SUSPENDED_PERSON,
                    pickers)  # fmt: skip
    await _seed_values(connection, people, reference.astimezone(datetime.UTC).date())
    await _seed_team_order(connection)
    comments = await _seed_comments(connection, users, reference)
    return Seeded(fields, tasks, comments)
