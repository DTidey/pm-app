"""Increment 3 gap tests, part B: the CF-10 job -- packet 121.

The cases of group B in `docs/reviews/increment-3-acceptance.md`, section 8, that need the job
worker of packet 104: AT-58.12, AT-58.13, AT-58.14 and AT-60.20. Fixture WORKER: the relay step
and a Procrastinate worker run the job in the test process, on the runtime role of the test
database (`field_change_support`). The fault hooks replace `_update_values` of
`pm.modules.fields.apply` for one test, as the packet 110 tests do. The job code does not change.
"""

from __future__ import annotations

import asyncio
import uuid
from collections.abc import AsyncIterator
from typing import Any

import pytest
from fastapi import FastAPI
from procrastinate import App
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine

import pm.modules.fields.apply as apply_module
from access_support import World
from detail_support import new_task, read_task
from field_change_support import (
    activity_count,
    change_row,
    convert,
    dispatch,
    dispatch_and_work,
    remove_option,
    runtime_engine,
    set_value,
    values_of,
)
from field_support import audit, new_field, read_field
from identity_support import Browser
from outbox_support import highest_pos, types_after
from pm.live.purge import purge_outbox
from pm.modules.fields.apply import Execution, claim
from pm.policy.write import Timeouts
from pm.worker.field_change import reconcile
from worker_support import clean_worker_tables, open_jobs_app, scalar

OPTIONS = [
    {"label": "Low", "colour": "green"},
    {"label": "Medium", "colour": "yellow"},
    {"label": "High", "colour": "red"},
]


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


async def _execute(engine: AsyncEngine, sql: str, **params: Any) -> None:
    async with engine.begin() as connection:
        await connection.execute(text(sql), params)


async def _level(admin: Browser, values: list[str]) -> tuple[dict[str, Any], list[str], list[str]]:
    """A single-select field "Level" with Low, Medium and High, and one task for each entry of
    `values` ("Low", "Medium" or "High") that holds that option. Return the field, the option IDs
    in option order and the task IDs."""
    field = await new_field(admin, "Level", "single_select", settings={"options": OPTIONS})
    ids = [option["id"] for option in field["settings"]["options"]]
    by_label = dict(zip(["Low", "Medium", "High"], ids, strict=True))
    tasks = []
    for index, label in enumerate(values):
        task = await new_task(admin, title=f"Level {index}")
        await set_value(admin, task["id"], field["key"], by_label[label])
        tasks.append(task["id"])
    return field, ids, tasks


async def _task_revisions(engine: AsyncEngine, tasks: list[str]) -> list[int]:
    return [
        int(await scalar(engine, "SELECT detail_revision FROM task WHERE id = :id", id=task))
        for task in tasks
    ]


# AT-58.12 (CF-10, JOB-01): an option removal request older than 24 hours, and an outbox purge
# before the worker starts. The worker then starts, and the background job applies the mapping.
# Control: the purge deleted the other old outbox rows, so it ran under the 24-hour rule.
async def test_at58_12_late_worker_after_purge_applies_mapping(
    admin: Browser, owner: AsyncEngine, runtime: AsyncEngine, jobs_app: App
) -> None:
    field, (low, medium, high), tasks = await _level(admin, ["Low", "Low", "High"])
    result = await remove_option(admin, field["id"], low, medium)
    assert result.status == 202, result.body
    change_id = result.json()["id"]
    await _execute(owner, "UPDATE outbox SET created_at = now() - interval '25 hours'")
    await _execute(
        owner,
        "UPDATE field_change SET created_at = now() - interval '25 hours' WHERE id = :id",
        id=change_id,
    )
    async with runtime.begin() as connection:
        assert await purge_outbox(connection) > 0
    kept = await scalar(owner, "SELECT array_agg(event_type::text) FROM outbox")
    assert kept == ["field.change_requested"]
    assert (await change_row(owner, change_id))["state"] == "pending_dispatch"
    await dispatch_and_work(runtime, jobs_app)
    assert (await change_row(owner, change_id))["state"] == "done"
    assert await values_of(owner, field["key"]) == {
        tasks[0]: medium,
        tasks[1]: medium,
        tasks[2]: high,
    }
    view = (await read_field(admin, field["id"])).json()
    assert [option["id"] for option in view["settings"]["options"]] == [medium, high]


# AT-58.13 (CF-10, R-027): an option removal with values on four tasks. Each run of the job
# changes two of the tasks inside its transaction and then fails. Procrastinate retries it within
# the budget of 3 runs, and the reconciliation ends the change `failed` with `attempts_exhausted`.
# Every task keeps its old value, its revision and its activity, and the definition, the audit
# and the outbox do not change. Control: the hook saw two changed tasks inside each run.
async def test_at58_13_failed_job_after_some_tasks_keeps_old_values(
    admin: Browser,
    owner: AsyncEngine,
    runtime: AsyncEngine,
    jobs_app: App,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    field, (low, medium, high), tasks = await _level(admin, ["Low", "Low", "Low", "High"])
    key = field["key"]
    before = await values_of(owner, key)
    revisions = await _task_revisions(owner, tasks)
    original = apply_module._update_values
    seen: list[int] = []

    async def partial(
        connection: AsyncConnection, key: str, ids: list[Any], after: list[Any]
    ) -> None:
        await original(connection, key, ids[:2], after[:2])
        changed = await connection.scalar(
            text("SELECT count(*) FROM task WHERE custom_values ->> :key = :target"),
            {"key": key, "target": medium},
        )
        seen.append(int(changed or 0))
        raise RuntimeError("AT-58.13: the job fails after it changed some tasks")

    monkeypatch.setattr(apply_module, "_update_values", partial)
    result = await remove_option(admin, field["id"], low, medium)
    assert result.status == 202, result.body
    change_id = result.json()["id"]
    pos = await highest_pos(owner)
    await dispatch_and_work(runtime, jobs_app)
    assert seen == [2, 2, 2]  # three runs, each changed two tasks before it failed
    await reconcile(runtime, jobs_app)  # the worker's periodic run can have done this already
    row = await change_row(owner, change_id)
    assert (row["state"], row["error"]) == ("failed", "attempts_exhausted")
    assert await values_of(owner, key) == before
    assert await _task_revisions(owner, tasks) == revisions
    assert [await activity_count(owner, task, key) for task in tasks] == [1, 1, 1, 1]
    for task in tasks:
        detail = (await read_task(admin, task)).json()
        (item,) = [item for item in detail["custom_fields"] if item["key"] == key]
        assert (item["value"], item["change_state"]) == (before[task], None)
    view = (await read_field(admin, field["id"])).json()
    assert [option["id"] for option in view["settings"]["options"]] == [low, medium, high]
    assert (view["revision"], view["change"]["state"]) == (1, "failed")
    page = (await audit(admin, f"field_id={field['id']}")).json()
    assert [item["action"] for item in page["items"]] == ["field.created"]
    assert await types_after(owner, pos) == []


# AT-58.14 (CF-10, R-027): an option removal with values on four tasks. While the job
# transaction is open after its value update, every read shows all old values: one SQL read of
# the four tasks and the task read of each task, which names the `running` change (packet 117).
# After the commit every read shows all new values. A reader that polls the four values in one
# statement through the whole job never sees a mix.
async def test_at58_14_read_during_open_job_is_all_old_or_all_new(
    admin: Browser,
    owner: AsyncEngine,
    runtime: AsyncEngine,
    jobs_app: App,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    field, (low, medium, _high), tasks = await _level(admin, ["Low"] * 4)
    key = field["key"]
    change_id = (await remove_option(admin, field["id"], low, medium)).json()["id"]
    await dispatch(runtime, jobs_app)
    job_id = int((await change_row(owner, change_id))["procrastinate_job_id"])
    holding, release = asyncio.Event(), asyncio.Event()
    original = apply_module._update_values

    async def held(*args: Any) -> None:
        await original(*args)
        holding.set()
        await release.wait()

    monkeypatch.setattr(apply_module, "_update_values", held)
    monkeypatch.setattr(apply_module, "JOB_TIMEOUTS", Timeouts("2s", "120s", "60s"))
    snapshots: list[frozenset[str]] = []
    done = asyncio.Event()

    async def poll() -> None:
        while not done.is_set():
            found = await values_of(owner, key)
            snapshots.append(frozenset(str(found[task]) for task in tasks))
            await asyncio.sleep(0.01)

    poller = asyncio.create_task(poll())
    job: asyncio.Task[None] | None = None
    try:
        execution = Execution(uuid.UUID(change_id), job_id, 1)
        assert await claim(runtime, execution)
        job = asyncio.create_task(apply_module.apply_field_change(runtime, execution))
        async with asyncio.timeout(60):
            await holding.wait()
        assert await values_of(owner, key) == dict.fromkeys(tasks, low)
        for task in tasks:
            detail = (await read_task(admin, task)).json()
            (item,) = [item for item in detail["custom_fields"] if item["key"] == key]
            assert (item["value"], item["change_state"]) == (low, "running")
        release.set()
        await job
        assert await values_of(owner, key) == dict.fromkeys(tasks, medium)
        for task in tasks:
            detail = (await read_task(admin, task)).json()
            (item,) = [item for item in detail["custom_fields"] if item["key"] == key]
            assert (item["value"], item["change_state"]) == (medium, None)
        await asyncio.sleep(0.05)
    finally:
        # A failed assertion must not leave the job transaction held or the poller running, so
        # the teardown TRUNCATE does not wait for their locks.
        release.set()
        done.set()
        await asyncio.gather(poller, *([job] if job else []), return_exceptions=True)
    assert set(snapshots) == {frozenset({low}), frozenset({medium})}


# AT-60.20 (CF-12, CF-10): the administrator starts an allowed type conversion of a text, a number
# and a date field. The administrator audit has a `field.converted` entry for the type change,
# with the old and the new type. Control: the entry comes with the job, not with the request.
@pytest.mark.parametrize(
    ("source", "target", "sent"),
    [("text", "long_text", "alpha"), ("number", "text", 12), ("date", "text", "2026-12-24")],
    ids=["text", "number", "date"],
)
async def test_at60_20_type_conversion_audited(
    app: FastAPI,
    world: World,
    admin: Browser,
    owner: AsyncEngine,
    runtime: AsyncEngine,
    jobs_app: App,
    source: str,
    target: str,
    sent: Any,
) -> None:
    field = await new_field(admin, "Converted", source)
    task = await new_task(admin)
    await set_value(admin, task["id"], field["key"], sent)
    result = await convert(admin, field["id"], target)
    assert result.status == 202, result.body
    waiting = (await audit(admin, f"field_id={field['id']}")).json()["items"]
    assert [item["action"] for item in waiting] == ["field.created"]
    await dispatch_and_work(runtime, jobs_app)
    assert (await change_row(owner, result.json()["id"]))["state"] == "done"
    items = (await audit(admin, f"field_id={field['id']}")).json()["items"]
    assert [item["action"] for item in items] == ["field.converted", "field.created"]
    assert items[0]["details"] == {
        "field_id": field["id"],
        "key": field["key"],
        "tier": "organisation",
        "record_type": "task",
        "project_id": None,
        "from_type": source,
        "to_type": target,
    }
    assert items[0]["operator_account"] == f"api:{world.users['admin']}"
