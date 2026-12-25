"""The CF-10 change state on the task read -- packet 117 AC1.

Spec 065 section g: while a field has a change in `pending_dispatch`, `dispatched` or `running`,
the task read names that state on the field (`change_state`), so the task page shows it and holds
the editor. One query reads the state of all fields of the task. A failed change and a done
change give null. The read keeps the authorisation of the task read (AC-25 rules 4 and 8).

Fixture: the contributor is a member of Platform, the team of the new tasks.
"""

from __future__ import annotations

from collections.abc import AsyncIterator
from typing import Any

import pytest
from fastapi import FastAPI
from procrastinate import App
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine

from access_support import World
from card_value_support import statements
from detail_support import INTRANET, RESEARCH, new_task, read_task
from field_change_support import convert, dispatch, runtime_engine, set_value, work
from field_support import act, new_field, read_field
from identity_support import Browser
from worker_support import clean_worker_tables, open_jobs_app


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


async def _states(browser: Browser, task_id: str) -> dict[str, Any]:
    result = await read_task(browser, task_id)
    assert result.status == 200, result.body
    return {item["key"]: item["change_state"] for item in result.json()["custom_fields"]}


async def _set_change(engine: AsyncEngine, change_id: str, state: str, error: str | None) -> None:
    async with engine.begin() as connection:
        await connection.execute(
            text("UPDATE field_change SET state = :state, error = :error WHERE id = :id"),
            {"state": state, "error": error, "id": change_id},
        )


# AC1: the task read names each active state of the change on its field, for every reader of the
# task, and only on that field. After the job, the state is null and the value is the new one
async def test_task_read_names_the_active_change_state(
    app: FastAPI,
    world: World,
    admin: Browser,
    owner: AsyncEngine,
    runtime: AsyncEngine,
    jobs_app: App,
) -> None:
    contributor = await world.browser(app, "contributor")
    notes = await new_field(admin, "Notes", "text")
    other = await new_field(admin, "Other", "text")
    task = await new_task(admin)
    await set_value(admin, task["id"], notes["key"], "kept")
    assert await _states(admin, task["id"]) == {notes["key"]: None, other["key"]: None}
    change = (await convert(admin, notes["id"], "long_text")).json()
    for browser in (admin, contributor):
        assert await _states(browser, task["id"]) == {
            notes["key"]: "pending_dispatch",
            other["key"]: None,
        }
    await dispatch(runtime, jobs_app)
    assert (await _states(contributor, task["id"]))[notes["key"]] == "dispatched"
    await _set_change(owner, change["id"], "running", None)
    assert (await _states(contributor, task["id"]))[notes["key"]] == "running"
    await work(runtime, jobs_app)
    detail = (await read_task(contributor, task["id"])).json()
    (item,) = [item for item in detail["custom_fields"] if item["key"] == notes["key"]]
    assert (item["change_state"], item["type"], item["value"]) == (None, "long_text", "kept")


# AC1: a failed change gives null on the task read. Its reason code stays on the field read
async def test_failed_change_is_null_on_the_task(admin: Browser, owner: AsyncEngine) -> None:
    notes = await new_field(admin, "Notes", "text")
    task = await new_task(admin)
    change = (await convert(admin, notes["id"], "long_text")).json()
    await _set_change(owner, change["id"], "failed", "job_missing")
    assert await _states(admin, task["id"]) == {notes["key"]: None}
    shown = (await read_field(admin, notes["id"])).json()["change"]
    assert (shown["state"], shown["error"]) == ("failed", "job_missing")


# AC1: one query reads the change state of all fields of the task, and a task without a field
# sends none
async def test_one_query_for_all_fields(app: FastAPI, admin: Browser, owner: AsyncEngine) -> None:
    bare = await new_task(admin, project=None, title="No fields")
    with statements(app) as traced:
        assert (await read_task(admin, bare["id"])).status == 200
    assert [statement for statement in traced if "field_change" in statement] == []
    fields = [await new_field(admin, f"Field {index}", "text") for index in range(3)]
    for field in fields[:2]:
        assert (await convert(admin, field["id"], "long_text")).status == 202
    task = await new_task(admin)
    with statements(app) as traced:
        states = await _states(admin, task["id"])
    assert len([statement for statement in traced if "field_change" in statement]) == 1
    assert sorted(value or "" for value in states.values()) == [
        "",
        "pending_dispatch",
        "pending_dispatch",
    ]


# Adversarial: a change of a project field of another project does not show on this task, and a
# retired field with an active change is not on the task at all (CF-09)
async def test_adversarial_other_project_and_retired_field(
    app: FastAPI, world: World, admin: Browser, owner: AsyncEngine
) -> None:
    elsewhere = await new_field(admin, "Elsewhere", "text", project=RESEARCH)
    here = await new_field(admin, "Here", "text", project=INTRANET)
    retired = await new_field(admin, "Retired", "text")
    assert (await act(admin, retired["id"], "retire")).status == 200
    for field in (elsewhere, retired):
        assert (await convert(admin, field["id"], "long_text")).status == 202
    task = await new_task(admin)
    assert await _states(admin, task["id"]) == {here["key"]: None}


# Adversarial: an older done change and a newer active change of the same field: the task shows
# the active one. The done change alone gives null
async def test_adversarial_done_then_active(
    admin: Browser, owner: AsyncEngine, runtime: AsyncEngine, jobs_app: App
) -> None:
    count = await new_field(admin, "Count", "number")
    task = await new_task(admin)
    assert (await convert(admin, count["id"], "text")).status == 202
    await dispatch(runtime, jobs_app)
    await work(runtime, jobs_app)
    assert await _states(admin, task["id"]) == {count["key"]: None}
    assert (await convert(admin, count["id"], "long_text")).status == 202
    assert await _states(admin, task["id"]) == {count["key"]: "pending_dispatch"}
