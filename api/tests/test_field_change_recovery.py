"""Attempt ownership, recovery and the budget of the CF-10 job -- packet 110 AC4 and AC5.

Spec 065 section g, the "New tests (I3-19)" list, in the test process against the testcontainers
database. These tests reach states that are hard to time with real processes: a death before the
claim, an obsolete completion, a cancelled, aborted or missing job. A death is a claim with no
transaction after it, and the job row gets the `status` and `attempts` that a real worker and the
stalled-job task leave. `test_field_change_process.py` runs `SIGSTOP` and `SIGKILL` with real
worker processes. The idle-timeout and held-lock tests hold real transactions open.
"""

from __future__ import annotations

import asyncio
import logging
import uuid
from collections.abc import AsyncIterator
from typing import Any

import pytest
from fastapi import FastAPI
from procrastinate import App
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.ext.asyncio import AsyncEngine

import pm.modules.fields.apply as apply_module
from access_support import World
from admin_support import PLATFORM
from detail_support import INTRANET, new_task, patch_task
from field_change_support import (
    change_row,
    convert,
    dispatch,
    dispatch_and_work,
    job_row,
    runtime_engine,
    set_value,
    values_of,
    work,
)
from field_support import new_field
from identity_support import Browser
from outbox_support import highest_pos, types_after
from pm.modules.fields.apply import Execution, Outcome, claim, run_execution
from pm.policy.errors import WriteRetryExhaustedError
from pm.policy.write import MAX_RETRIES, Timeouts
from pm.worker import relay
from pm.worker.field_change import TASK_NAME, clean_jobs, reconcile
from task_support import post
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


async def _execute(engine: AsyncEngine, sql: str, **params: Any) -> None:
    async with engine.begin() as connection:
        await connection.execute(text(sql), params)


async def _dispatched(
    admin: Browser, runtime: AsyncEngine, jobs_app: App, values: list[Any] | None = None
) -> tuple[dict[str, Any], list[str], str, int]:
    """A number field with values, a conversion to text, dispatched. Return the field, the task
    IDs, the change ID and its job ID."""
    field = await new_field(admin, "Count", "number")
    tasks = []
    for value in values or [1, 2]:
        task = await new_task(admin, title=f"Counted {value}")
        await set_value(admin, task["id"], field["key"], value)
        tasks.append(task["id"])
    change_id = (await convert(admin, field["id"], "text")).json()["id"]
    await dispatch(runtime, jobs_app)
    job_id = (await change_row(runtime, change_id))["procrastinate_job_id"]
    return field, tasks, change_id, int(job_id)


async def _job_ends(owner: AsyncEngine, job_id: int, status: str, attempts: int) -> None:
    """The job row as a worker leaves it: `status` after `attempts` ended executions."""
    await _execute(
        owner,
        "UPDATE procrastinate_jobs SET status = CAST(:status AS procrastinate_job_status),"
        " attempts = :attempts WHERE id = :id",
        status=status,
        attempts=attempts,
        id=job_id,
    )


# AC4 (claim): the first claim of a new job (`attempts` 0, run 1) succeeds. A late claim by an
# older execution of the same job changes nothing. The claim raises `runs` and `job_attempt`
async def test_first_claim_and_late_older_claim(
    admin: Browser, owner: AsyncEngine, runtime: AsyncEngine, jobs_app: App
) -> None:
    _field, _tasks, change_id, job_id = await _dispatched(admin, runtime, jobs_app)
    assert await claim(runtime, Execution(uuid.UUID(change_id), job_id, 1))
    assert await claim(runtime, Execution(uuid.UUID(change_id), job_id, 2))
    assert not await claim(runtime, Execution(uuid.UUID(change_id), job_id, 1))
    assert not await claim(runtime, Execution(uuid.UUID(change_id), job_id + 1000, 3))
    row = await change_row(owner, change_id)
    assert (row["state"], row["runs"], row["job_attempt"]) == ("running", 2, 2)


# AC4 (SIGSTOP of an attempt): execution 1 claims and stops. Execution 2 claims and applies the
# change. Execution 1 resumes: its fencing check fails, so it changes no value and writes no
# outbox row. Only one `field.values_changed` exists
async def test_stopped_attempt_resumes_after_newer_attempt(
    admin: Browser, owner: AsyncEngine, runtime: AsyncEngine, jobs_app: App
) -> None:
    field, tasks, change_id, job_id = await _dispatched(admin, runtime, jobs_app)
    before = await highest_pos(owner)
    stopped = Execution(uuid.UUID(change_id), job_id, 1)
    assert await claim(runtime, stopped)  # then the process stops
    newer = Execution(uuid.UUID(change_id), job_id, 2)
    assert await run_execution(runtime, newer) is Outcome.DONE
    after_newer = await highest_pos(owner)
    with pytest.raises(apply_module._Fenced):
        await apply_module.apply_field_change(runtime, stopped)  # the resumed process
    assert await highest_pos(owner) == after_newer
    assert await types_after(owner, before) == ["field.values_changed"]
    assert await values_of(owner, field["key"]) == {tasks[0]: "1", tasks[1]: "2"}


# AC4 adversarial (SIGSTOP while the newer attempt holds its locks): the stopped execution
# resumes while the newer one is inside its transaction. It waits for the definition row, then
# its fencing check fails
async def test_stopped_attempt_resumes_during_newer_transaction(
    admin: Browser,
    owner: AsyncEngine,
    runtime: AsyncEngine,
    jobs_app: App,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    field, tasks, change_id, job_id = await _dispatched(admin, runtime, jobs_app)
    stopped = Execution(uuid.UUID(change_id), job_id, 1)
    newer = Execution(uuid.UUID(change_id), job_id, 2)
    assert await claim(runtime, stopped)
    assert await claim(runtime, newer)
    inside, release = asyncio.Event(), asyncio.Event()
    original = apply_module._apply_values

    async def held(*args: Any) -> Any:
        inside.set()
        await release.wait()
        return await original(*args)

    monkeypatch.setattr(apply_module, "_apply_values", held)
    running = asyncio.create_task(apply_module.apply_field_change(runtime, newer))
    await inside.wait()
    monkeypatch.setattr(apply_module, "_apply_values", original)
    resumed = asyncio.create_task(apply_module.apply_field_change(runtime, stopped))
    await asyncio.sleep(0.3)
    assert not resumed.done()  # it waits for the definition row
    release.set()
    await running
    with pytest.raises(apply_module._Fenced):
        await resumed
    assert await values_of(owner, field["key"]) == {tasks[0]: "1", tasks[1]: "2"}


# AC5 (obsolete completion, then death of the newer attempt): the obsolete execution completes
# the shared job (`succeeded`) while execution 2 runs, then execution 2 dies. The check replaces
# the job, and the field ends `done`
async def test_obsolete_completion_then_newer_death(
    admin: Browser, owner: AsyncEngine, runtime: AsyncEngine, jobs_app: App
) -> None:
    field, tasks, change_id, job_id = await _dispatched(admin, runtime, jobs_app)
    assert await claim(runtime, Execution(uuid.UUID(change_id), job_id, 1))
    assert await claim(runtime, Execution(uuid.UUID(change_id), job_id, 2))
    await _job_ends(owner, job_id, "succeeded", 2)  # completed by the obsolete execution
    assert await reconcile(runtime, jobs_app) == {"replaced": 1}
    row = await change_row(owner, change_id)
    assert (row["state"], row["runs"], row["job_attempt"]) == ("dispatched", 2, 0)
    assert row["procrastinate_job_id"] != job_id
    await work(runtime, jobs_app)
    row = await change_row(owner, change_id)
    assert (row["state"], row["runs"]) == ("done", 3)
    assert await values_of(owner, field["key"]) == {tasks[0]: "1", tasks[1]: "2"}


# AC5 (budget, spec 065 "three runs across two job IDs end failed"). The job rows hold the
# `attempts` that a real worker and the stalled-job task leave (Procrastinate budget of 3 runs):
# - job 1: runs 1 and 2 die before their claim. A death before the claim writes nothing, so the
#   test has no call for them: `attempts` 3 on the job row is their only trace. Run 3 claims
#   (`runs` 1) and dies. The stalled-job task fails the job with `attempts` 3. The last run
#   claimed, so the check adds no run (spec 065 section g), and it replaces the job
# - job 2: runs 1 and 2 claim and die, so `runs` is 3. Run 3 finds the budget, its claim is
#   refused, and the job succeeds with `attempts` 3. That run did not claim, so the check adds it
# So `runs` ends at 4, one past the budget: 1 claim of job 1, 2 claims of job 2 and the refused
# run of job 2. The two deaths before the claim in job 1 do not count, because the check counts
# only the last run of an ended job. The row ends `failed`.
# `test_sigkill_on_every_claim_ends_failed` runs the one-job case with real worker processes
async def test_three_runs_across_two_job_ids_end_failed(
    admin: Browser, owner: AsyncEngine, runtime: AsyncEngine, jobs_app: App
) -> None:
    field, tasks, change_id, first = await _dispatched(admin, runtime, jobs_app)
    change = uuid.UUID(change_id)
    assert await claim(runtime, Execution(change, first, 3))  # killed after the claim
    await _job_ends(owner, first, "failed", 3)
    assert await reconcile(runtime, jobs_app) == {"replaced": 1}
    row = await change_row(owner, change_id)
    assert (row["runs"], row["job_attempt"], row["state"]) == (1, 0, "dispatched")
    second = int(row["procrastinate_job_id"])
    assert second != first
    assert await claim(runtime, Execution(change, second, 1))  # killed
    assert await claim(runtime, Execution(change, second, 2))  # killed
    assert not await claim(runtime, Execution(change, second, 3))  # the budget refuses it
    await _job_ends(owner, second, "succeeded", 3)
    assert await reconcile(runtime, jobs_app) == {"exhausted": 1}
    row = await change_row(owner, change_id)
    assert (row["state"], row["runs"], row["error"]) == ("failed", 4, "attempts_exhausted")
    assert await values_of(owner, field["key"]) == {tasks[0]: 1, tasks[1]: 2}
    view = (await admin.send("GET", f"/api/v1/fields/{field['id']}")).json()
    assert (view["type"], view["change"]["state"]) == ("number", "failed")
    assert (await convert(admin, field["id"], "text")).status == 202  # the field accepts again


# AC5: a scheduled retry in `todo` is not replaced. A `doing` job is left alone too
async def test_scheduled_retry_is_not_replaced(
    admin: Browser, owner: AsyncEngine, runtime: AsyncEngine, jobs_app: App
) -> None:
    _field, _tasks, change_id, job_id = await _dispatched(admin, runtime, jobs_app)
    assert await claim(runtime, Execution(uuid.UUID(change_id), job_id, 1))
    await _job_ends(owner, job_id, "todo", 1)
    assert await reconcile(runtime, jobs_app) == {}
    await _job_ends(owner, job_id, "doing", 1)
    assert await reconcile(runtime, jobs_app) == {}
    row = await change_row(owner, change_id)
    assert (row["procrastinate_job_id"], row["runs"]) == (job_id, 1)


# AC5: a death before the claim counts one run at reconciliation
async def test_death_before_claim_counts_one_run(
    admin: Browser, owner: AsyncEngine, runtime: AsyncEngine, jobs_app: App
) -> None:
    _field, _tasks, change_id, job_id = await _dispatched(admin, runtime, jobs_app)
    await _job_ends(owner, job_id, "failed", 1)
    assert await reconcile(runtime, jobs_app) == {"replaced": 1}
    row = await change_row(owner, change_id)
    assert (row["state"], row["runs"], row["job_attempt"]) == ("dispatched", 1, 0)


# AC5: a `pending_dispatch` row is never replaced. After 10 minutes it raises an operator alert
async def test_pending_dispatch_not_replaced(
    admin: Browser,
    owner: AsyncEngine,
    runtime: AsyncEngine,
    jobs_app: App,
    caplog: pytest.LogCaptureFixture,
) -> None:
    field = await new_field(admin, "Count", "number")
    change_id = (await convert(admin, field["id"], "text")).json()["id"]
    assert await reconcile(runtime, jobs_app) == {}
    await _execute(
        owner,
        "UPDATE field_change SET created_at = now() - interval '11 minutes' WHERE id = :id",
        id=change_id,
    )
    with caplog.at_level(logging.ERROR, logger="pm.worker.field_change"):
        assert await reconcile(runtime, jobs_app) == {}
    assert "1 field changes wait for dispatch" in caplog.text
    assert change_id not in caplog.text
    row = await change_row(owner, change_id)
    assert (row["state"], row["procrastinate_job_id"]) == ("pending_dispatch", None)


# AC5: a missing job ends `failed`. A cancelled or aborted job ends `failed` and is not requeued
@pytest.mark.parametrize(
    ("status", "action", "error"),
    [
        (None, "missing", "job_missing"),
        ("cancelled", "cancelled", "job_cancelled"),
        ("aborted", "cancelled", "job_cancelled"),
    ],
)
async def test_missing_and_cancelled_jobs_fail(
    admin: Browser,
    owner: AsyncEngine,
    runtime: AsyncEngine,
    jobs_app: App,
    status: str | None,
    action: str,
    error: str,
) -> None:
    _field, _tasks, change_id, job_id = await _dispatched(admin, runtime, jobs_app)
    if status is None:
        await _execute(owner, "DELETE FROM procrastinate_jobs WHERE id = :id", id=job_id)
    else:
        await _job_ends(owner, job_id, status, 0)
    assert await reconcile(runtime, jobs_app) == {action: 1}
    row = await change_row(owner, change_id)
    assert (row["state"], row["error"], row["procrastinate_job_id"]) == ("failed", error, job_id)
    jobs = await _count(
        owner, f"SELECT count(*) FROM procrastinate_jobs WHERE task_name = '{TASK_NAME}'"
    )
    assert jobs == (0 if status is None else 1)


async def _count(engine: AsyncEngine, sql: str) -> int:
    async with engine.connect() as connection:
        return int(await connection.scalar(text(sql)) or 0)


# AC4 (C, AC-28, AC-23 rule 6, spec 065 test guidance): an administrator loses the role while the
# job waits. The job fails with no change. A suspended requester gets the same outcome
@pytest.mark.parametrize("loss", ["role", "suspension"])
async def test_denied_when_requester_loses_authority(
    admin: Browser,
    world: World,
    owner: AsyncEngine,
    runtime: AsyncEngine,
    jobs_app: App,
    loss: str,
) -> None:
    field, tasks, change_id, _job = await _dispatched(admin, runtime, jobs_app)
    before = await highest_pos(owner)
    change = "role = 'contributor'" if loss == "role" else "suspended = true"
    await _execute(owner, f'UPDATE "user" SET {change} WHERE id = :id', id=world.users["admin"])
    await work(runtime, jobs_app)
    row = await change_row(owner, change_id)
    assert (row["state"], row["error"]) == ("failed", "denied")
    assert await values_of(owner, field["key"]) == {tasks[0]: 1, tasks[1]: 2}
    assert await types_after(owner, before) == []


# AC4 (C, LIF-03, AT-120 worker job row): a project field change whose project is archived while
# the job waits fails with no change, as a direct request would be refused
async def test_lif03_archived_project_while_waiting(
    app: FastAPI, world: World, owner: AsyncEngine, runtime: AsyncEngine, jobs_app: App
) -> None:
    project_owner = await world.browser(app, "owner")
    field = await new_field(project_owner, "Stage", "date", project=INTRANET)
    task = await new_task(project_owner, title="Dated")
    await set_value(project_owner, task["id"], field["key"], "2026-12-24")
    change_id = (await convert(project_owner, field["id"], "text")).json()["id"]
    await dispatch(runtime, jobs_app)
    await _execute(owner, "UPDATE project SET archived = true WHERE id = :id", id=INTRANET)
    await work(runtime, jobs_app)
    assert (await change_row(owner, change_id))["error"] == "denied"
    async with owner.connect() as connection:
        kind = await connection.scalar(
            text("SELECT type FROM field_definition WHERE id = :id"), {"id": field["id"]}
        )
    assert kind == "date"


# AC5 (spec 065 section i, rollback floor I3-19): a request waits in `pending_dispatch` while the
# worker is down. A worker of this image starts again: the relay dispatches the request, and the
# field ends `done`
async def test_rollback_to_this_image_then_forward(
    admin: Browser, owner: AsyncEngine, runtime: AsyncEngine, identity_urls: tuple[str, str]
) -> None:
    field = await new_field(admin, "Count", "number")
    task = await new_task(admin, title="Counted")
    await set_value(admin, task["id"], field["key"], 5)
    change_id = (await convert(admin, field["id"], "text")).json()["id"]
    assert (await change_row(owner, change_id))["state"] == "pending_dispatch"
    async with open_jobs_app(identity_urls[1]) as restarted:
        await dispatch_and_work(runtime, restarted)
    assert (await change_row(owner, change_id))["state"] == "done"
    assert await values_of(owner, field["key"]) == {task["id"]: "5"}


# AC5 adversarial (the floor): an I3-18 relay has no handler for `field.change_requested`. It
# passes over the event, so the request stays `pending_dispatch`. This is why a rollback below
# I3-19 needs a DEC and a data repair (spec 065 section i)
async def test_adversarial_i3_18_relay_passes_over_request(
    admin: Browser, owner: AsyncEngine, runtime: AsyncEngine, jobs_app: App
) -> None:
    field = await new_field(admin, "Count", "number")
    change_id = (await convert(admin, field["id"], "text")).json()["id"]
    await relay.ensure_cursor(runtime)
    assert await relay.jobs_step(runtime, jobs_app, job_kinds={}) == 1
    await dispatch_and_work(runtime, jobs_app)
    assert (await change_row(owner, change_id))["state"] == "pending_dispatch"


# AC5 adversarial: the relay never dispatches a row that is no longer `pending_dispatch`, and a
# replayed event creates no second job
async def test_adversarial_relay_skips_a_failed_row(
    admin: Browser, owner: AsyncEngine, runtime: AsyncEngine, jobs_app: App
) -> None:
    field = await new_field(admin, "Count", "number")
    change_id = (await convert(admin, field["id"], "text")).json()["id"]
    await _execute(owner, "UPDATE field_change SET state = 'failed' WHERE id = :id", id=change_id)
    await dispatch(runtime, jobs_app)
    assert await _count(owner, "SELECT count(*) FROM procrastinate_jobs") == 0
    await _execute(owner, "UPDATE outbox_relay_progress SET last_pos = 0")
    await dispatch(runtime, jobs_app)
    assert await _count(owner, "SELECT count(*) FROM procrastinate_jobs") == 0


# AC5 (spec 065 section g, timeouts): a worker stops after the fencing check and the task locks.
# PostgreSQL ends its session within the idle timeout of 5 seconds, and a task edit then proceeds
async def test_stopped_worker_loses_session_within_idle_timeout(
    admin: Browser,
    owner: AsyncEngine,
    runtime: AsyncEngine,
    jobs_app: App,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    field, tasks, change_id, job_id = await _dispatched(admin, runtime, jobs_app, [3])
    locked = asyncio.Event()
    original = apply_module._update_values

    async def stopped(*args: Any) -> Any:
        locked.set()
        await asyncio.sleep(8)  # the process is stopped with its transaction open
        return await original(*args)

    monkeypatch.setattr(apply_module, "_update_values", stopped)
    execution = Execution(uuid.UUID(change_id), job_id, 1)
    assert await claim(runtime, execution)
    held = asyncio.create_task(apply_module.apply_field_change(runtime, execution))
    await locked.wait()
    await asyncio.sleep(6)
    await set_value(admin, tasks[0], field["key"], 4)  # the task row is free again
    with pytest.raises(DBAPIError):
        await held
    assert await values_of(owner, field["key"]) == {tasks[0]: 4}
    assert (await change_row(owner, change_id))["state"] == "running"


# AC5 (ARCHITECTURE.md 5.5, DEC-52.16): the nightly clean-up deletes old ended jobs and keeps
# every job that an active `field_change` names
async def test_clean_up_keeps_active_change_jobs(
    admin: Browser, owner: AsyncEngine, runtime: AsyncEngine, jobs_app: App
) -> None:
    _field, _tasks, change_id, kept = await _dispatched(admin, runtime, jobs_app)
    await _job_ends(owner, kept, "succeeded", 1)
    async with owner.begin() as connection:
        other = await connection.scalar(
            text(
                "INSERT INTO procrastinate_jobs (queue_name, task_name, status)"
                " VALUES ('default', 'old', 'succeeded') RETURNING id"
            )
        )
        await connection.execute(
            text(
                "UPDATE procrastinate_events SET at = now() - interval '15 days'"
                " WHERE job_id IN (:kept, :other)"
            ),
            {"kept": kept, "other": other},
        )
        await connection.execute(
            text(
                "INSERT INTO procrastinate_events (job_id, type, at)"
                " SELECT id, 'deferred', now() - interval '15 days' FROM procrastinate_jobs"
                " WHERE id IN (:kept, :other)"
            ),
            {"kept": kept, "other": other},
        )
    assert await clean_jobs(runtime) == 1
    assert await job_row(owner, kept) == ("succeeded", 1)
    assert await job_row(owner, int(other)) is None
    assert (await change_row(owner, change_id))["state"] == "dispatched"


# Spec 065 section g ("I3-09 and I3-19 test this with the disclosure lock held"): another
# transaction holds `disclosure_revision` FOR UPDATE. The job timeouts run before the first lock,
# so each attempt of `run_protected_write()` stops at the 2-second `lock_timeout`. After its 3
# retries the job raises `WriteRetryExhaustedError`, so Procrastinate retries it. Nothing commits,
# no outbox row exists, and the row stays `running`. A later run applies the change
async def test_job_with_disclosure_lock_held(
    admin: Browser, owner: AsyncEngine, runtime: AsyncEngine, jobs_app: App
) -> None:
    field, tasks, change_id, job_id = await _dispatched(admin, runtime, jobs_app)
    before = await highest_pos(owner)
    execution = Execution(uuid.UUID(change_id), job_id, 1)
    async with owner.connect() as holder:
        transaction = await holder.begin()
        await holder.execute(text("SELECT value FROM disclosure_revision FOR UPDATE"))
        started = asyncio.get_running_loop().time()
        with pytest.raises(WriteRetryExhaustedError):
            await run_execution(runtime, execution)
        elapsed = asyncio.get_running_loop().time() - started
        await transaction.rollback()
    assert 4 * 2 - 0.5 <= elapsed < 4 * 2 + 10  # 1 + MAX_RETRIES attempts, 2 seconds each
    assert MAX_RETRIES == 3
    row = await change_row(owner, change_id)
    assert (row["state"], row["runs"], row["job_attempt"]) == ("running", 1, 1)
    assert await types_after(owner, before) == []
    assert await values_of(owner, field["key"]) == {tasks[0]: 1, tasks[1]: 2}
    retried = Execution(uuid.UUID(change_id), job_id, 2)
    assert await run_execution(runtime, retried) is Outcome.DONE
    assert await values_of(owner, field["key"]) == {tasks[0]: "1", tasks[1]: "2"}


# AC4 (spec 065 section g, step 5): the definition changes between the request and the job, so
# the request no longer applies. The job rolls back and marks the change `failed` with
# `not_applicable`. No value and no definition changes
async def test_not_applicable_when_definition_changed(
    admin: Browser, owner: AsyncEngine, runtime: AsyncEngine, jobs_app: App
) -> None:
    field, tasks, change_id, _job = await _dispatched(admin, runtime, jobs_app)
    before = await highest_pos(owner)
    await _execute(
        owner, "UPDATE field_definition SET type = 'date' WHERE id = :id", id=field["id"]
    )
    await work(runtime, jobs_app)
    row = await change_row(owner, change_id)
    assert (row["state"], row["error"]) == ("failed", "not_applicable")
    assert await values_of(owner, field["key"]) == {tasks[0]: 1, tasks[1]: 2}
    assert await types_after(owner, before) == []
    assert (await admin.send("GET", f"/api/v1/fields/{field['id']}")).json()["revision"] == 1


# Spec 065 section j ("CF-10 job on a large field"): while the job holds its definition row and
# task rows, a value edit of an affected task and a create with a value of the field wait at
# most 2 seconds for each lock. After the retries of `run_protected_write()` they get the
# retryable 503. Once the job commits, the edit succeeds against the new type
async def test_value_writes_wait_bounded_while_job_holds_locks(
    admin: Browser,
    owner: AsyncEngine,
    runtime: AsyncEngine,
    jobs_app: App,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    field, tasks, change_id, job_id = await _dispatched(admin, runtime, jobs_app, [3])
    holding, release = asyncio.Event(), asyncio.Event()
    original = apply_module._update_values

    async def held(*args: Any) -> None:
        await original(*args)
        holding.set()
        await release.wait()

    monkeypatch.setattr(apply_module, "_update_values", held)
    monkeypatch.setattr(apply_module, "JOB_TIMEOUTS", Timeouts("2s", "120s", "60s"))
    execution = Execution(uuid.UUID(change_id), job_id, 1)
    assert await claim(runtime, execution)
    job = asyncio.create_task(apply_module.apply_field_change(runtime, execution))
    await holding.wait()
    started = asyncio.get_running_loop().time()
    edit = await patch_task(admin, tasks[0], {"custom_values": {field["key"]: 9}}, 2)
    edit_seconds = asyncio.get_running_loop().time() - started
    created = await post(
        admin,
        "/api/v1/tasks",
        {"title": "New", "team_id": str(PLATFORM), "custom_values": {field["key"]: 1}},
    )
    release.set()
    await job
    assert (edit.status, edit.json()["type"]) == (503, "write_conflict_retry")
    assert 4 * 2 - 0.5 <= edit_seconds < 4 * 2 + 10
    assert created.status == 503
    assert await values_of(owner, field["key"]) == {tasks[0]: "3"}
    revision = (await admin.send("GET", f"/api/v1/tasks/{tasks[0]}")).json()["detail_revision"]
    after = await patch_task(admin, tasks[0], {"custom_values": {field["key"]: "nine"}}, revision)
    assert after.status == 200, after.body
