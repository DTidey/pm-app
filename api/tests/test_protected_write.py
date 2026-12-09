"""The write-transaction helper -- packet 008 AC10, AC11.

AC-28 (P, rules 1-5 and 8), DEC-29.4 (C, the lock order). There is no write endpoint yet, so the
tests call the helper directly on the runtime role. AT-106 (P) waits for Increment 2.
"""

from __future__ import annotations

import asyncio
import uuid
from collections.abc import AsyncIterator
from typing import Any

import pytest
from fastapi import APIRouter, FastAPI
from psycopg import errors as pg_errors
from sqlalchemy import event, text
from sqlalchemy.exc import IntegrityError, OperationalError
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine, create_async_engine

from access_support import World, get, run, value
from outbox_support import highest_pos, listener, outbox_after, received
from pm.common.problems import WRITE_CONFLICT_RETRY
from pm.operator.access_fixture import project_id
from pm.policy.actions import Action, authorize
from pm.policy.dependencies import InteractiveActor
from pm.policy.errors import NotFoundError, WriteRetryExhaustedError
from pm.policy.write import (
    MAX_RETRIES,
    LockMode,
    WriteAuthority,
    bump_disclosure_revision,
    protected_write,
    run_protected_write,
)

INTRANET = project_id("Intranet refresh")
RESEARCH = project_id("Research pipeline")
PRIVATE = project_id("Private budget")
FIRST, SECOND = sorted([INTRANET, RESEARCH])
CHANGE = {"kind": "test.change"}  # packet 026: the access.changed payload of a test increment


@pytest.fixture
async def runtime(identity_urls: tuple[str, str]) -> AsyncIterator[AsyncEngine]:
    """The runtime role: the helper must work with the privileges of revision 0003."""
    engine = create_async_engine(identity_urls[1])
    yield engine
    await engine.dispose()


def _record_statements(engine: AsyncEngine) -> list[tuple[str, Any]]:
    statements: list[tuple[str, Any]] = []

    def before(_conn: Any, _cursor: Any, statement: str, parameters: Any, *_: Any) -> None:
        statements.append((" ".join(statement.split()), parameters))

    event.listen(engine.sync_engine, "before_cursor_execute", before)
    return statements


async def _wait_for_lock_wait(engine: AsyncEngine, pid: int) -> None:
    """Wait until the backend `pid` waits for a lock (pg_stat_activity), at most 10 seconds."""
    for _ in range(200):
        async with engine.connect() as connection:
            waiting = await connection.scalar(
                text("SELECT wait_event_type = 'Lock' FROM pg_stat_activity WHERE pid = :pid"),
                {"pid": pid},
            )
        if waiting:
            return
        await asyncio.sleep(0.05)
    raise AssertionError("the transaction never waited for a lock")


async def _pid(connection: AsyncConnection) -> int:
    return int(await connection.scalar(text("SELECT pg_backend_pid()")))


# AC10 (DEC-29.4): disclosure_revision FOR SHARE first, then the actor, then the projects in ID
# order, one statement and one lock for each row, in the mode that the caller names
async def test_lock_order(world: World, runtime: AsyncEngine) -> None:
    statements = _record_statements(runtime)
    async with runtime.begin() as connection:
        authority = await protected_write(
            connection,
            world.users["owner"],
            {SECOND: LockMode.UPDATE, FIRST: LockMode.SHARE},
        )
    texts = [statement for statement, _ in statements]
    revision = texts.index("SELECT disclosure_revision.value FROM disclosure_revision FOR SHARE")
    actor = next(i for i, statement in enumerate(texts) if 'FROM "user"' in statement)
    locks = [i for i, statement in enumerate(texts) if "FROM project" in statement]
    assert revision < actor < locks[0]
    assert not any(
        "project" in statement or '"user"' in statement for statement in texts[:revision]
    )
    assert len(locks) == 2
    assert texts[locks[0]].endswith("FOR SHARE OF project")
    assert texts[locks[1]].endswith("FOR NO KEY UPDATE OF project")
    locked_ids = [
        next(value for value in statements[i][1].values() if value in (FIRST, SECOND))
        for i in locks
    ]
    assert locked_ids == [FIRST, SECOND]
    assert list(authority.projects) == [FIRST, SECOND]
    assert authority.actor.user_id == world.users["owner"]


# AC10 (AC-28 rules 3 and 4): an access change that holds disclosure_revision makes the helper
# wait. After the change commits, the helper checks the new state: the grant is gone, so 404.
async def test_waits_for_access_change(world: World, runtime: AsyncEngine) -> None:
    async with world.engine.connect() as change:
        await change.begin()
        await change.execute(text("UPDATE disclosure_revision SET value = value + 1"))
        await change.execute(
            text("DELETE FROM team_membership WHERE user_id = :u"),
            {"u": world.users["contributor"]},
        )
        async with runtime.connect() as writer:
            await writer.begin()
            pid = await _pid(writer)
            task = asyncio.create_task(
                protected_write(writer, world.users["contributor"], {RESEARCH: LockMode.SHARE})
            )
            await _wait_for_lock_wait(world.engine, pid)
            assert not task.done()
            await change.commit()
            with pytest.raises(NotFoundError):
                await task
            await writer.rollback()


# AC10 (AC-28 rule 6): a write that holds the lock first commits under the old authority, and
# the access change waits for it
async def test_access_change_waits_for_write(world: World, runtime: AsyncEngine) -> None:
    async with runtime.connect() as writer:
        await writer.begin()
        authority = await protected_write(
            writer, world.users["contributor"], {RESEARCH: LockMode.SHARE}
        )
        assert authorize(authority.actor, Action.PROJECT_BOARD_READ, authority.projects[RESEARCH])
        async with world.engine.connect() as change:
            await change.begin()
            pid = await _pid(change)
            task = asyncio.create_task(
                change.execute(text("UPDATE disclosure_revision SET value = value + 1"))
            )
            await _wait_for_lock_wait(world.engine, pid)
            await writer.commit()
            await task
            await change.commit()


# AC10 (DEC-29.4): two helpers that name the same projects in opposite order do not deadlock.
# The second helper waits on FIRST and holds nothing on SECOND, so the first one can still lock
# SECOND at once.
async def test_opposite_order_does_not_deadlock(world: World, runtime: AsyncEngine) -> None:
    owner = world.users["owner"]
    async with runtime.connect() as one, runtime.connect() as two:
        await one.begin()
        await protected_write(one, owner, {FIRST: LockMode.UPDATE})
        await two.begin()
        pid = await _pid(two)
        task = asyncio.create_task(
            protected_write(two, owner, {SECOND: LockMode.UPDATE, FIRST: LockMode.UPDATE})
        )
        await _wait_for_lock_wait(world.engine, pid)
        await one.execute(text("SET LOCAL lock_timeout = '2s'"))
        await one.execute(
            text("SELECT id FROM project WHERE id = :id FOR NO KEY UPDATE"), {"id": SECOND}
        )
        await one.commit()
        await task
        await two.rollback()


# AC10 adversarial: the control case. Locking in the opposite order by hand blocks the first
# transaction, which is the deadlock that the ID order prevents.
async def test_adversarial_unsorted_order_blocks(world: World, runtime: AsyncEngine) -> None:
    lock = "SELECT id FROM project WHERE id = :id FOR NO KEY UPDATE"
    async with runtime.connect() as one, runtime.connect() as two:
        await one.begin()
        await one.execute(text(lock), {"id": FIRST})
        await two.begin()
        await two.execute(text(lock), {"id": SECOND})  # the wrong order: SECOND first
        await one.execute(text("SET LOCAL lock_timeout = '200ms'"))
        with pytest.raises(OperationalError, match="lock timeout"):
            await one.execute(text(lock), {"id": SECOND})
        await one.rollback()
        await two.rollback()


# AC10 (AC-28 rule 5, AC-04 C): the helper re-reads the actor. A suspension or a role change
# that committed before the write is used, not the actor of the request.
async def test_rereads_actor(world: World, runtime: AsyncEngine) -> None:
    request_actor = await world.actor("owner")
    await run(
        world.engine,
        "UPDATE \"user\" SET role = 'portfolio_viewer' WHERE id = :u",
        u=world.users["owner"],
    )
    async with runtime.begin() as connection:
        authority = await protected_write(
            connection, world.users["owner"], {PRIVATE: LockMode.UPDATE}
        )
    assert authorize(request_actor, Action.PROJECT_UPDATE, authority.projects[PRIVATE])
    assert not authorize(authority.actor, Action.PROJECT_UPDATE, authority.projects[PRIVATE])
    await run(
        world.engine, 'UPDATE "user" SET suspended = true WHERE id = :u', u=world.users["owner"]
    )
    with pytest.raises(NotFoundError):
        async with runtime.begin() as connection:
            await protected_write(connection, world.users["owner"], {})


# AC10: a project that the fresh actor cannot see, and a missing project, give NotFoundError
@pytest.mark.parametrize("project", [PRIVATE, uuid.UUID(int=1)])
async def test_invisible_project(world: World, runtime: AsyncEngine, project: uuid.UUID) -> None:
    with pytest.raises(NotFoundError):
        async with runtime.begin() as connection:
            await protected_write(connection, world.users["stranger"], {project: LockMode.SHARE})


def _error(orig: Exception) -> OperationalError:
    return OperationalError("SELECT 1", {}, orig)


# AC11: a deadlock or lock timeout retries, and a later success returns the result
@pytest.mark.parametrize("error", [pg_errors.DeadlockDetected, pg_errors.LockNotAvailable])
async def test_retry_then_success(
    world: World, runtime: AsyncEngine, error: type[Exception]
) -> None:
    attempts: list[int] = []

    async def work(_connection: AsyncConnection, authority: WriteAuthority) -> str:
        attempts.append(1)
        if len(attempts) < 3:
            raise _error(error("retry me"))
        return str(authority.actor.user_id)

    result = await run_protected_write(
        runtime, world.users["owner"], {INTRANET: LockMode.SHARE}, work
    )
    assert (result, len(attempts)) == (str(world.users["owner"]), 3)


# AC11 (review round 3): a real lock timeout rolls back the partial write of the failed attempt.
# Attempt 1 updates Intranet refresh, then times out on a row that a second connection holds.
# Attempt 2 runs after the release. Only the change of attempt 2 is committed, once.
async def test_lock_timeout_rolls_back_failed_attempt(world: World, runtime: AsyncEngine) -> None:
    attempts: list[int] = []
    blocker = await world.engine.connect()
    try:
        await blocker.begin()
        await blocker.execute(
            text("SELECT id FROM project WHERE id = :id FOR UPDATE"), {"id": RESEARCH}
        )

        async def work(connection: AsyncConnection, _authority: WriteAuthority) -> int:
            attempts.append(1)
            await connection.execute(
                text("UPDATE project SET name = :name, revision = revision + 1 WHERE id = :id"),
                {"name": f"Intranet refresh (attempt {len(attempts)})", "id": INTRANET},
            )
            if len(attempts) == 1:
                await connection.execute(text("SET LOCAL lock_timeout = '100ms'"))
            else:
                await blocker.rollback()  # release the row before attempt 2 locks it
            await connection.execute(
                text("SELECT id FROM project WHERE id = :id FOR NO KEY UPDATE"), {"id": RESEARCH}
            )
            return len(attempts)

        result = await run_protected_write(
            runtime, world.users["owner"], {INTRANET: LockMode.UPDATE}, work
        )
    finally:
        await blocker.close()
    assert result == 2
    row = await value(
        world.engine,
        "SELECT json_build_array(name, revision) FROM project WHERE id = :id",
        id=INTRANET,
    )
    assert row == ["Intranet refresh (attempt 2)", 2]


# AC11: the first attempt and 3 retries, then WriteRetryExhaustedError
async def test_retries_exhausted(world: World, runtime: AsyncEngine) -> None:
    attempts: list[int] = []

    async def work(_connection: AsyncConnection, _authority: WriteAuthority) -> None:
        attempts.append(1)
        raise _error(pg_errors.DeadlockDetected("always"))

    with pytest.raises(WriteRetryExhaustedError):
        await run_protected_write(runtime, world.users["owner"], {}, work)
    assert len(attempts) == 1 + MAX_RETRIES


# AC11 adversarial: other database errors are not retried, so a failed write is never repeated
async def test_other_errors_not_retried(world: World, runtime: AsyncEngine) -> None:
    attempts: list[int] = []

    async def work(_connection: AsyncConnection, _authority: WriteAuthority) -> None:
        attempts.append(1)
        raise IntegrityError("INSERT", {}, pg_errors.UniqueViolation("duplicate"))

    with pytest.raises(IntegrityError):
        await run_protected_write(runtime, world.users["owner"], {}, work)
    assert len(attempts) == 1


# AC11: the application answers 503 with the fixed body and Retry-After
async def test_retry_exhausted_gives_503(app: FastAPI, world: World) -> None:
    router = APIRouter()

    @router.get("/api/v1/test-retry")
    async def exhausted(actor: InteractiveActor) -> None:
        raise WriteRetryExhaustedError()

    app.include_router(router)
    result = await get(await world.browser(app, "owner"), "/api/v1/test-retry")
    assert (result.status, result.json()) == (503, WRITE_CONFLICT_RETRY)
    assert result.header("retry-after") == "1"


# ---- Packet 018 AC2: the access-change mode (AC-25 rule 20, DEC-29.4) ----


# AC2: an access change takes disclosure_revision FOR UPDATE as its first statement, then re-reads
# the actor. It takes no FOR SHARE lock on the row, so there is no lock upgrade.
async def test_access_change_lock(world: World, runtime: AsyncEngine) -> None:
    statements = _record_statements(runtime)
    async with runtime.begin() as connection:
        authority = await protected_write(connection, world.users["admin"], {}, access_change=True)
        await bump_disclosure_revision(connection, authority.events, CHANGE)
    texts = [statement for statement, _ in statements]
    first = texts.index("SELECT disclosure_revision.value FROM disclosure_revision FOR UPDATE")
    actor = next(i for i, statement in enumerate(texts) if 'FROM "user"' in statement)
    assert first < actor
    assert not any('"user"' in statement for statement in texts[:first])
    assert not any(statement.endswith("FOR SHARE") for statement in texts)
    assert any(statement.startswith("UPDATE disclosure_revision") for statement in texts[actor:])


# AC2: the increment commits with the write. A write that fails after the increment rolls it
# back, so the value stays. Packet 026 (Codex round 3, finding 4): the failed write also leaves no
# access.changed row and sends no disclosure_changed and no outbox notification.
async def test_bump_commits_or_rolls_back(
    world: World, runtime: AsyncEngine, identity_urls: tuple[str, str]
) -> None:
    start = await value(world.engine, "SELECT value FROM disclosure_revision")

    async def bump(connection: AsyncConnection, authority: WriteAuthority) -> None:
        await bump_disclosure_revision(connection, authority.events, CHANGE)

    await run_protected_write(runtime, world.users["admin"], {}, bump, access_change=True)
    assert await value(world.engine, "SELECT value FROM disclosure_revision") == start + 1

    async def bump_then_fail(connection: AsyncConnection, authority: WriteAuthority) -> None:
        await bump_disclosure_revision(connection, authority.events, CHANGE)
        raise NotFoundError()

    before = await highest_pos(world.engine)
    async with listener(identity_urls[0], "disclosure_changed", "outbox") as listening:
        with pytest.raises(NotFoundError):
            await run_protected_write(
                runtime, world.users["admin"], {}, bump_then_fail, access_change=True
            )
        assert await received(listening) == []
    assert await value(world.engine, "SELECT value FROM disclosure_revision") == start + 1
    assert await outbox_after(world.engine, before) == []


# AC2 (AC-28 rules 3 and 4): an access change waits for a protected write that holds the row FOR
# SHARE, and a second access change waits for the first. Each then re-reads the actor.
async def test_access_changes_are_ordered(world: World, runtime: AsyncEngine) -> None:
    async with runtime.connect() as first, runtime.connect() as second:
        await first.begin()
        await protected_write(first, world.users["admin"], {}, access_change=True)
        await second.begin()
        pid = await _pid(second)
        task = asyncio.create_task(
            protected_write(second, world.users["admin"], {}, access_change=True)
        )
        await _wait_for_lock_wait(world.engine, pid)
        assert not task.done()
        await first.execute(
            text('UPDATE "user" SET suspended = true WHERE id = :id'),
            {"id": world.users["admin"]},
        )
        await first.commit()
        with pytest.raises(NotFoundError):  # the admin is suspended now
            await task
        await second.rollback()
