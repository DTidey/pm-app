"""The activity entries of the CF-10 job in one statement -- packet 114 AC1 and AC2.

C (CF-10, CF-12, ACT-01): each changed task gets one `task.custom_values_changed` entry. Packet 114
writes the entries with one `INSERT ... SELECT` over `unnest()` instead of one single-row INSERT
for each entry. The stored rows must not change: the tests compare the new statement with the
former `executemany` form row by row, and read the job's entries back field by field.
"""

from __future__ import annotations

import uuid
from collections.abc import AsyncIterator, Iterator
from contextlib import contextmanager
from typing import Any

import pytest
from fastapi import FastAPI
from procrastinate import App
from sqlalchemy import event, text
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine

from access_support import World
from detail_support import INTRANET, new_task
from field_change_support import (
    change_row,
    convert,
    dispatch_and_work,
    remove_option,
    runtime_engine,
    set_value,
)
from field_support import new_field
from identity_support import Browser
from pm.modules.activity.enums import ActivityAction, Audience
from pm.modules.activity.models import activity
from pm.modules.activity.service import record_task_activities
from worker_support import clean_worker_tables, open_jobs_app

ACTION = ActivityAction.TASK_CUSTOM_VALUES_CHANGED
OPTIONS = [{"label": "Low", "colour": "green"}, {"label": "High", "colour": "red"}]
READ = text(
    "SELECT id, occurred_at = now() AS at_now, actor_id, action, audience, task_id, project_id,"
    " details FROM activity WHERE action = :action AND occurred_at = now() ORDER BY id"
)


@pytest.fixture
async def owner(owner_async_engine: AsyncEngine) -> AsyncIterator[AsyncEngine]:
    async with clean_worker_tables(owner_async_engine) as engine:
        yield engine


@pytest.fixture
async def runtime(identity_urls: tuple[str, str]) -> AsyncIterator[AsyncEngine]:
    async for engine in runtime_engine(identity_urls[1]):
        yield engine


@pytest.fixture
async def jobs_app(identity_urls: tuple[str, str]) -> AsyncIterator[App]:
    async with open_jobs_app(identity_urls[1]) as opened:
        yield opened


@pytest.fixture
async def admin(app: FastAPI, world: World) -> Browser:
    return await world.browser(app, "admin")


@contextmanager
def statements(connection: AsyncConnection) -> Iterator[list[tuple[str, bool]]]:
    """Each statement that the connection sends, with its executemany flag."""
    seen: list[tuple[str, bool]] = []

    def record(*args: Any) -> None:
        seen.append((args[2], args[5]))

    target = connection.sync_engine
    event.listen(target, "before_cursor_execute", record)
    try:
        yield seen
    finally:
        event.remove(target, "before_cursor_execute", record)


def _entries(tasks: list[uuid.UUID]) -> list[tuple[uuid.UUID, uuid.UUID | None, dict[str, Any]]]:
    """Details with the awkward JSON values: unicode, quotes, a backslash, a JSON null, a list,
    a fraction, a large integer and the long text form. Projects: one, none, one."""
    field = str(uuid.uuid7())
    changes: list[dict[str, Any]] = [
        {"key": "f_a", "field_id": field, "before": 'Größe "a" \\ b', "after": None},
        {"key": "f_a", "field_id": field, "before": ["x", "y"], "after": 0.5},
        {"key": "f_a", "field_id": field, "edited": True},
    ]
    projects: list[uuid.UUID | None] = [INTRANET, None, INTRANET]
    scopes = [str(INTRANET), None, None]
    return [
        (task, project, {"scope_project_id": scope, "changes": [change]})
        for task, project, scope, change in zip(tasks, projects, scopes, changes, strict=True)
    ] + [(tasks[0], INTRANET, {"scope_project_id": None, "changes": [{"after": -(10**15)}]})]


async def _written(
    engine: AsyncEngine, actor: uuid.UUID, entries: list[Any], former: bool
) -> tuple[list[Any], list[tuple[str, bool]]]:
    """The rows that one form writes, read in its transaction, then rolled back."""
    async with engine.connect() as connection, connection.begin() as transaction:
        with statements(connection) as seen:
            if former:  # packet 110: a list of parameter rows
                rows = [
                    {"id": uuid.uuid7(), "actor_id": actor, "action": ACTION.value,
                     "audience": Audience.TASK_READERS.value, "task_id": task_id,
                     "project_id": project_id, "details": details}
                    for task_id, project_id, details in entries
                ]  # fmt: skip
                await connection.execute(activity.insert(), rows)
            else:
                await record_task_activities(connection, actor, ACTION, entries)
        written = list(await connection.execute(READ, {"action": ACTION.value}))
        await transaction.rollback()
    return written, seen


# AC1 (CF-12, ACT-01): for the same entries, the new statement stores the same rows as the former
# form: actor, action, audience, task, project and details, `occurred_at` of the transaction, and
# IDs that rise in entry order. One statement, not one for each entry
async def test_same_rows_as_the_former_form(
    admin: Browser, world: World, owner: AsyncEngine
) -> None:
    tasks = [uuid.UUID((await new_task(admin, title=f"Entry {i}"))["id"]) for i in range(3)]
    entries = _entries(tasks)
    actor = world.users["admin"]
    former, former_statements = await _written(owner, actor, entries, former=True)
    new, new_statements = await _written(owner, actor, entries, former=False)
    assert [row[1:] for row in new] == [row[1:] for row in former]
    assert [row.task_id for row in new] == [entry[0] for entry in entries]
    assert all(row.at_now for row in new)
    assert [row.id for row in new] == sorted(row.id for row in new)
    assert {row.id.version for row in new} == {7}
    assert len(former_statements) == 1 and former_statements[0][1]  # executemany
    ((sql, many),) = new_statements
    assert sql.startswith("INSERT INTO activity") and "unnest" in sql and not many


# AC1 (adversarial): no entry sends no statement and writes no row
async def test_no_entry_writes_nothing(owner: AsyncEngine, world: World) -> None:
    written, seen = await _written(owner, world.users["admin"], [], former=False)
    assert (written, seen) == ([], [])


# AC1 (adversarial): 2,500 entries are still one statement, and every row is there once
async def test_many_entries_one_statement(admin: Browser, world: World, owner: AsyncEngine) -> None:
    task = uuid.UUID((await new_task(admin))["id"])
    entries = [(task, None, {"changes": [{"n": n}]}) for n in range(2500)]
    written, seen = await _written(owner, world.users["admin"], entries, former=False)
    assert [many for _sql, many in seen] == [False]  # not a list of parameter rows
    assert [row.details["changes"][0]["n"] for row in written] == list(range(2500))


async def _job_entries(owner: AsyncEngine, key: str) -> list[tuple[str, dict[str, Any]]]:
    async with owner.connect() as connection:
        rows = await connection.execute(
            text(
                "SELECT task_id::text, details FROM activity WHERE action = :action"
                " AND actor_id = (SELECT actor_id FROM field_change ORDER BY created_at DESC"
                " LIMIT 1) AND details -> 'changes' -> 0 ->> 'key' = :key"
                " AND occurred_at >= (SELECT created_at FROM field_change ORDER BY created_at"
                " DESC LIMIT 1) ORDER BY id"
            ),
            {"action": ACTION.value, "key": key},
        )
        return [(row[0], row[1]) for row in rows]


def _details(field: Any, before: Any, after: Any, scope: str | None = None) -> dict[str, Any]:
    """The details of one job entry, as packet 110 writes them (`apply._record`)."""
    item = {"key": field["key"], "field_id": field["id"], "before": before, "after": after}
    return {"scope_project_id": scope, "changes": [item]}


# AC2 (CF-10, CF-12): the job's entries hold exactly the former content. Number to text records
# the exact numeric text before and after, with no scope for an organisation field
async def test_job_entries_number_to_text(
    admin: Browser, owner: AsyncEngine, runtime: AsyncEngine, jobs_app: App
) -> None:
    field = await new_field(admin, "Estimate", "number")
    tasks = [(await new_task(admin, title=f"Number {i}"))["id"] for i in range(2)]
    for task, value in zip(tasks, [12, 0.5], strict=True):
        await set_value(admin, task, field["key"], value)
    change = (await convert(admin, field["id"], "text")).json()
    await dispatch_and_work(runtime, jobs_app)
    assert (await change_row(owner, change["id"]))["state"] == "done"
    assert await _job_entries(owner, field["key"]) == [
        (tasks[0], _details(field, "12", "12")),
        (tasks[1], _details(field, "0.5", "0.5")),
    ]


# AC2 (adversarial, CF-10): a project field keeps its project as the scope. Single-select to
# multi-select records the option and the list
async def test_job_entries_project_single_to_multi(
    admin: Browser, owner: AsyncEngine, runtime: AsyncEngine, jobs_app: App
) -> None:
    settings = {"options": OPTIONS}
    field = await new_field(admin, "Level", "single_select", INTRANET, settings=settings)
    low = field["settings"]["options"][0]["id"]
    task = (await new_task(admin, title="Select"))["id"]
    await set_value(admin, task, field["key"], low)
    await convert(admin, field["id"], "multi_select")
    await dispatch_and_work(runtime, jobs_app)
    assert await _job_entries(owner, field["key"]) == [
        (task, _details(field, low, [low], str(INTRANET)))
    ]


# AC2 (adversarial, CF-10): a multi-select removal to empty records a JSON null after, not a
# missing key and not an empty list
async def test_job_entries_removal_to_empty(
    admin: Browser, owner: AsyncEngine, runtime: AsyncEngine, jobs_app: App
) -> None:
    field = await new_field(admin, "Tags", "multi_select", settings={"options": OPTIONS})
    low, high = (option["id"] for option in field["settings"]["options"])
    tasks = [(await new_task(admin, title=f"Tags {i}"))["id"] for i in range(2)]
    await set_value(admin, tasks[0], field["key"], [low])
    await set_value(admin, tasks[1], field["key"], [high, low])
    await remove_option(admin, field["id"], low, None)
    await dispatch_and_work(runtime, jobs_app)
    assert await _job_entries(owner, field["key"]) == [
        (tasks[0], _details(field, [low], None)),
        (tasks[1], _details(field, [high, low], [high])),
    ]
