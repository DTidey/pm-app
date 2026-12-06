"""Point 11 (packet 014): the check before send of ARCHITECTURE.md 6.3 (C, DEC-29.3).

Not an ADR-0008 validation point. It serves ARCHITECTURE.md 6.3 and the High findings R-003 and
N-001. The entitlement is the real `pm` board read check (spike0008.entitlement) on the `pm`
schema at Alembic head. The writers connect as a runtime role with the migration grants only.

Ordering is forced with pause hooks (asyncio events inside the writer) and with PostgreSQL lock
waits that the test observes in pg_stat_activity. Sleeps only pace the race loop producers.
"""

from __future__ import annotations

import asyncio
import json
import random
import sys
import time
import uuid
from collections.abc import AsyncIterator, Iterator
from pathlib import Path
from typing import Any

import psycopg
import pytest
import spike_support
import v11_support
from spike_support import Processes, env_int, percentiles, wait_until, write_module_result
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine
from testcontainers.community.postgres import PostgresContainer
from v11_support import (
    PmDb,
    RaceConfig,
    RaceStats,
    Revocation,
    World,
    access_change,
    create_pm_database,
    evaluate,
    grant_all,
    race_verdict,
    revoke_grant,
    seed,
)

from spike0008.outbox import Event, append_and_commit
from spike0008.sendcheck import (
    CHECKED,
    OBSERVED,
    CheckedHub,
    Connection,
    Frame,
    ObservedRevision,
    Subscription,
    stop_tasks,
)

SPIKE_ROOT = Path(__file__).resolve().parents[1]
CONNECTIONS = env_int("SPIKE_V11_CONNECTIONS", 30)
POOL = env_int("SPIKE_V11_POOL", 30)
CHECK_TIMEOUT_MS = env_int("SPIKE_V11_CHECK_TIMEOUT_MS", 1000)
CLOSURE_SECONDS = 5.0  # AC-27 rule 18, the P value
OBSERVED_POLL_SECONDS = 1.0  # ARCHITECTURE.md 6.4: the revision row is read every second
# The race loop offers more frames than the writers can check, so frames queue (AT-102 point 2).
RACE_GAP_SECONDS = env_int("SPIKE_V11_GAP_MS", 5) / 1000
# The bound of one whole race repetition (producer, revocations and drain). Round 2 measured
# about 21 s per default repetition. Lock waits reached 25.8 s (round 3). A breach is a Fail.
REPETITION_TIMEOUT_S = env_int("SPIKE_V11_REP_TIMEOUT_S", 300)
PRODUCER_TASK = "v11-race-producer"
REVOKER_TASK = "v11-race-revoker"
RACE_TASKS = {PRODUCER_TASK, REVOKER_TASK}
ABORT_DRAIN_SECONDS = 5.0  # writers decide queued frames before an aborted repetition is evaluated
# A paced load for the revocation wait in case f: 5 events per second to every recipient.
PACED_GAP_SECONDS = env_int("SPIKE_V11_PACED_GAP_MS", 200) / 1000

EXPECTED = [
    "a_revocation_first",
    "b_row_held_first",
    "c_check_cannot_run",
    "d_race_loop",
    "d_minimal_mixed",
    "e_observed_revision",
    "f_cost",
    "g_closure",
    "h_backend_dies_before_handoff",
    "adv_team_route",
    "adv_suspension",
    "adv_viewer_downgrade",
    "adv_batch_boundary",
    "adv_fan_out_stopped",
]
RESULTS: dict[str, dict[str, Any]] = {}


@pytest.fixture(scope="module", autouse=True)
def _write_module_result() -> Iterator[None]:
    yield
    write_module_result(
        "v11",
        EXPECTED,
        RESULTS,
        connections=CONNECTIONS,
        pool=POOL,
        check_lock_timeout_ms=CHECK_TIMEOUT_MS,
    )


@pytest.fixture
def pm_db(postgres: PostgresContainer) -> PmDb:
    return create_pm_database(postgres)


@pytest.fixture
async def engine(pm_db: PmDb) -> AsyncIterator[AsyncEngine]:
    """The writer pool, on the runtime role. The lock timeout bounds a check that waits."""
    engine = create_async_engine(
        pm_db.runtime_sqlalchemy,
        pool_size=POOL,
        max_overflow=0,
        connect_args={
            "connect_timeout": 10,
            "application_name": "v11-writer",
            "options": f"-c lock_timeout={CHECK_TIMEOUT_MS}"
            f" -c statement_timeout={CHECK_TIMEOUT_MS * 5}",
        },
    )
    yield engine
    await engine.dispose()


@pytest.fixture
async def hubs(pm_db: PmDb, engine: AsyncEngine) -> AsyncIterator[list[CheckedHub]]:
    """Hubs that the test creates. Each one is stopped at the end."""
    created: list[CheckedHub] = []
    yield created
    for hub in created:
        await hub.stop()


def new_hub(hubs: list[CheckedHub], pm_db: PmDb, engine: AsyncEngine, **kwargs: Any) -> CheckedHub:
    hub = CheckedHub(pm_db.runtime, engine, **kwargs)
    hubs.append(hub)
    return hub


async def decided(frames: list[Frame], timeout: float = 15) -> None:
    await asyncio.wait_for(asyncio.gather(*(f.decided.wait() for f in frames)), timeout)


async def send(hub: CheckedHub, topic: str, count: int = 1) -> list[Frame]:
    frames = [frame for _ in range(count) for frame in hub.fan_out(topic)]
    await decided(frames)
    return frames


def outcomes(conn: Connection, frames: list[Frame]) -> list[str]:
    return [f.outcome for f in frames if f in conn.frames]


def assert_checked_after(frames: list[Frame], rev: Revocation) -> None:
    """Positive control: each frame's check really ran after the commit and read the row."""
    for frame in frames:
        assert frame.check_started is not None and frame.check_started > rev.committed
        assert frame.revision is not None and frame.revision >= rev.revision


async def backend(dsn: str, name: str) -> tuple[int, str | None, list[int]] | None:
    """pid, wait event type and blocking pids of the session with this application name."""
    async with await psycopg.AsyncConnection.connect(dsn, autocommit=True) as conn:
        cur = await conn.execute(
            "SELECT pid, wait_event_type, pg_blocking_pids(pid) FROM pg_stat_activity"
            " WHERE application_name = %s AND datname = current_database()",
            (name,),
        )
        row = await cur.fetchone()
        return None if row is None else (int(row[0]), row[1], list(row[2]))


async def test_case_a_revocation_first_drops_frame(
    pm_db: PmDb, engine: AsyncEngine, hubs: list[CheckedHub]
) -> None:
    world = await seed(pm_db.owner, 2)
    revoked_user, control_user = world.users
    hub = new_hub(hubs, pm_db, engine)
    revoked = hub.connect(revoked_user, [world.project])
    control = hub.connect(control_user, [world.project])
    warm = await send(hub, world.topic)
    assert outcomes(revoked, warm) == outcomes(control, warm) == ["delivered"]

    rev = await revoke_grant(pm_db.owner, revoked_user, world.project)  # commits first
    after = await send(hub, world.topic, 4)

    assert outcomes(revoked, after) == ["denied"] * 4
    assert outcomes(control, after) == ["delivered"] * 4
    assert all(f.revision is not None and f.revision < rev.revision for f in warm)
    assert_checked_after([f for f in after if f in revoked.frames], rev)
    late = [f for f in revoked.socket if f.handed_at and f.handed_at > rev.lock_granted]
    assert late == []
    RESULTS["a_revocation_first"] = {
        "verdict": "Pass",
        "frames_after_revocation": 4,
        "dropped": 4,
        "control_delivered": 4,
        "check_revision": [f.revision for f in after if f in revoked.frames],
        "revocation_revision": rev.revision,
    }


async def test_case_b_held_row_delays_revocation(
    pm_db: PmDb, engine: AsyncEngine, hubs: list[CheckedHub]
) -> None:
    world = await seed(pm_db.owner, 1)
    (user,) = world.users
    hub = new_hub(hubs, pm_db, engine)
    conn = hub.connect(user, [world.project])
    pause = hub.writer(conn).hooks.arm("after_confirm")
    (held,) = hub.fan_out(world.topic)
    await asyncio.wait_for(pause.reached.wait(), 10)  # confirmed, row held, hand-off is next
    assert pause.db is not None
    writer_pid = (await pause.db.exec_driver_sql("SELECT pg_backend_pid()")).scalar_one()

    name = f"v11-b-{uuid.uuid4().hex[:8]}"
    revocation = asyncio.create_task(
        revoke_grant(pm_db.owner, user, world.project, application_name=name)
    )
    try:
        waiting = await wait_until(lambda: _lock_wait(pm_db.owner, name), timeout=10, interval=0.02)
        assert not revocation.done()
        assert writer_pid in waiting[2], "the revocation must wait for the writer's row lock"
        paused_at = time.monotonic()
        pause.release.set()
        rev = await asyncio.wait_for(asyncio.shield(revocation), 15)
    finally:
        pause.release.set()
        await stop_tasks([revocation])
    await decided([held])

    assert hub.writer(conn).hooks.paused == ["after_confirm"]
    assert rev.lock_granted > paused_at, "the revocation took the row only after the release"
    assert held.outcome == "delivered"
    assert held.handed_at is not None and held.handed_at < rev.lock_granted
    (after,) = await send(hub, world.topic)
    assert after.outcome == "denied"
    assert_checked_after([after], rev)
    RESULTS["b_row_held_first"] = {
        "verdict": "Pass",
        "held_frame": held.outcome,
        "next_frame": after.outcome,
        "revocation_lock_wait_ms": round(rev.lock_wait * 1000, 2),
        "wait_after_release_ms": round((rev.lock_granted - paused_at) * 1000, 2),
        "handoff_before_lock_granted_ms": round((rev.lock_granted - held.handed_at) * 1000, 2),
        "blocking_pid_was_writer": True,
    }


async def _lock_wait(dsn: str, name: str) -> tuple[int, str | None, list[int]] | None:
    found = await backend(dsn, name)
    return found if found and found[1] == "Lock" else None


async def test_case_c_check_cannot_run(
    pm_db: PmDb, engine: AsyncEngine, hubs: list[CheckedHub]
) -> None:
    world = await seed(pm_db.owner, 1)
    (user,) = world.users
    hub = new_hub(hubs, pm_db, engine)
    conn = hub.connect(user, [world.project])
    writer_task = hub._writer_tasks[0]

    # Variant 1: the check connection dies while the writer holds the row.
    pause = hub.writer(conn).hooks.arm("locked")
    (killed,) = hub.fan_out(world.topic)
    await asyncio.wait_for(pause.reached.wait(), 10)
    assert pause.db is not None
    pid = (await pause.db.exec_driver_sql("SELECT pg_backend_pid()")).scalar_one()
    async with await psycopg.AsyncConnection.connect(pm_db.owner, autocommit=True) as admin:
        await admin.execute("SELECT pg_terminate_backend(%s)", (pid,))
    pause.release.set()
    await decided([killed])
    assert killed.outcome == "error" and killed.handed_at is None
    assert "AdminShutdown" in (killed.reason or ""), killed.reason
    assert hub.writer(conn).hooks.paused == ["locked"]
    assert not writer_task.done()
    (after_kill,) = await send(hub, world.topic)
    assert after_kill.outcome == "delivered"

    # Variant 2: another session holds the row exclusively; the check reaches its lock timeout.
    async with await psycopg.AsyncConnection.connect(pm_db.owner) as blocker:
        await blocker.execute("UPDATE disclosure_revision SET value = value")
        started = time.monotonic()
        (timed_out,) = await send(hub, world.topic)
        dropped_after = time.monotonic() - started
        await blocker.rollback()
    assert timed_out.outcome == "error" and timed_out.handed_at is None
    assert "lock timeout" in (timed_out.reason or "")
    assert not writer_task.done()
    (after_timeout,) = await send(hub, world.topic)
    assert after_timeout.outcome == "delivered"
    RESULTS["c_check_cannot_run"] = {
        "verdict": "Pass",
        "killed_connection": {"frame": killed.outcome, "reason": killed.reason},
        "lock_timeout": {
            "frame": timed_out.outcome,
            "reason": timed_out.reason,
            "dropped_after_ms": round(dropped_after * 1000, 1),
        },
        "next_frame_after_each": [after_kill.outcome, after_timeout.outcome],
        "writer_survived": True,
    }


async def race_repetition(
    hub: CheckedHub,
    pm_db: PmDb,
    world: World,
    conns: dict[uuid.UUID, Connection],
    stats: RaceStats,
    rng: random.Random,
    frames: int,
    revokes: int,
    gap: float = RACE_GAP_SECONDS,
    timeout: float = REPETITION_TIMEOUT_S,
    abort_drain: float = ABORT_DRAIN_SECONDS,
) -> bool:
    """One repetition: a frame stream (mean `gap` seconds apart) and revocations at random
    points, concurrently. The whole repetition is bounded. A timeout or a failed access change
    is recorded in `stats.aborted` (a Fail). After the cleanup, an aborted repetition is still
    evaluated for violations against the revocations that committed. Return whether it
    completed."""
    starts = {user_id: len(conn.frames) for user_id, conn in conns.items()}
    duration = frames * gap
    revocations = []

    async def producer() -> None:
        begun = time.monotonic()
        for _ in range(frames):
            hub.fan_out(world.topic)
            stats.max_backlog = max(stats.max_backlog, *(c.queue.qsize() for c in conns.values()))
            await asyncio.sleep(rng.uniform(0, 2 * gap))
        stats.offered_seconds += time.monotonic() - begun

    async def revoker() -> None:
        for user_id in rng.sample(world.users, revokes):
            await asyncio.sleep(rng.uniform(0, 2 * duration / revokes))
            revocations.append(await revoke_grant(pm_db.owner, user_id, world.project))
            hub.fan_out(world.topic)  # coverage: a frame that is surely checked after the commit

    started = time.monotonic()
    tasks = [
        asyncio.create_task(producer(), name=PRODUCER_TASK),
        asyncio.create_task(revoker(), name=REVOKER_TASK),
    ]
    completed = False
    unexpected: BaseException | None = None  # re-raised after the evaluation
    try:
        async with asyncio.timeout(timeout):
            await asyncio.gather(*tasks)  # the first error propagates at once
            await hub.drain()
        completed = True
    except TimeoutError as error:
        stats.aborted.append(f"repetition timed out after {timeout} s")
        stats.abort_errors.append(error)
    except psycopg.Error as error:
        stats.aborted.append(f"access change failed: {type(error).__name__}: {error}")
        stats.abort_errors.append(error)
    except (Exception, asyncio.CancelledError) as error:  # any other exit: evaluate, re-raise
        record_unexpected(stats, error)
        unexpected = error
    finally:
        # On every exit path: no producer or revoker keeps running into the next step.
        try:
            await stop_tasks(tasks)
        except RuntimeError as error:
            record_unexpected(stats, error)
            unexpected = unexpected or error
            completed = False
    if not completed:
        # Keep every leak: the frames so far against the revocations that did commit. The
        # writers get a short, bounded chance to decide the queued frames. Then they stop, so
        # the snapshot below is final: no frame can be handed over after it.
        try:
            async with asyncio.timeout(abort_drain):
                await hub.drain()
        except TimeoutError:
            pass  # the undecided frames are counted in the summary
        await stop_tasks(hub._writer_tasks)
        evaluate(
            stats,
            conns,
            starts,
            revocations,
            expected_frames=0,
            expected_revocations=0,
            checked=hub.mode == CHECKED,
            partial=True,
        )
        if unexpected is not None:
            raise unexpected
        return False
    stats.drained_seconds += time.monotonic() - started
    evaluate(
        stats,
        conns,
        starts,
        revocations,
        expected_frames=(frames + revokes) * len(conns),
        expected_revocations=revokes,
        checked=hub.mode == CHECKED,
    )
    return True


def race_config(repetitions_var: str, repetitions_default: int) -> RaceConfig:
    """The validated race counts. An invalid value fails the case before it runs."""
    return RaceConfig(
        connections=CONNECTIONS,
        repetitions=env_int(repetitions_var, repetitions_default),
        frames=env_int("SPIKE_V11_FRAMES", 400),
        revokes=env_int("SPIKE_V11_REVOKES", 10),
    )


async def regrant(pm_db: PmDb, world: World) -> None:
    async with await psycopg.AsyncConnection.connect(pm_db.owner, autocommit=True) as conn:
        await grant_all(conn, world.project, world.admin, world.users)


async def run_checked_race(
    hubs: list[CheckedHub],
    pm_db: PmDb,
    engine: AsyncEngine,
    config: RaceConfig,
    seed_value: int,
    stats: RaceStats,
) -> float:
    """Run the repetitions into `stats`, which the caller owns: an unexpected error keeps the
    evidence gathered so far (recorded in `stats.aborted`, then raised)."""
    rng = random.Random(seed_value)
    started = time.monotonic()
    try:
        world = await seed(pm_db.owner, config.connections)
        hub = new_hub(hubs, pm_db, engine)
        conns = {user_id: hub.connect(user_id, [world.project]) for user_id in world.users}
        for _ in range(config.repetitions):
            await regrant(pm_db, world)
            args = (hub, pm_db, world, conns, stats, rng, config.frames, config.revokes)
            if not await race_repetition(*args):
                break
    except Exception as error:
        record_unexpected(stats, error)
        raise
    finally:
        stats.wall_seconds = time.monotonic() - started
    return stats.wall_seconds


def record_unexpected(stats: RaceStats, error: BaseException) -> None:
    """Record an unexpected error once, also when several layers see it."""
    if any(known is error for known in stats.abort_errors):
        return
    stats.aborted.append(f"unexpected error: {type(error).__name__}: {error}")
    stats.abort_errors.append(error)


async def test_case_d_race_loop(pm_db: PmDb, engine: AsyncEngine, hubs: list[CheckedHub]) -> None:
    config = race_config("SPIKE_V11_REPS", 5)
    reps, revokes = config.repetitions, config.revokes
    seed_value = env_int("SPIKE_V11_SEED", int(time.time()))
    stats = RaceStats()
    try:
        await run_checked_race(hubs, pm_db, engine, config, seed_value, stats)
    finally:
        record_case_d(stats, config, seed_value)
    summary = stats.summary()
    verdict = race_verdict(stats)
    assert verdict == "Pass", summary
    assert stats.post_commit_drops >= stats.revocations == reps * revokes
    assert stats.control_deliveries > 0


def record_case_d(stats: RaceStats, config: RaceConfig, seed_value: int) -> None:
    reps, frames, revokes = config.repetitions, config.frames, config.revokes
    seconds = stats.wall_seconds
    RESULTS["d_race_loop"] = {
        "verdict": race_verdict(stats),
        "seed": seed_value,
        "repetitions": reps,
        "frames_per_repetition": frames,
        "revocations_per_repetition": revokes,
        "connections": config.connections,
        "seconds": round(seconds, 1),
        "repetition_timeout_s": REPETITION_TIMEOUT_S,
        "gap_ms_mean": RACE_GAP_SECONDS * 1000,
        "offered_checks_per_second": round(stats.frames / max(stats.offered_seconds, 1e-9), 1),
        "served_checks_per_second": round(stats.frames / max(stats.drained_seconds, 1e-9), 1),
        "revocation_lock_wait": percentiles(stats.lock_waits),
        **stats.summary(),
    }


async def test_case_d_minimal_mixed_configuration(
    pm_db: PmDb, engine: AsyncEngine, hubs: list[CheckedHub]
) -> None:
    """The smallest supported race: 2 connections, 1 revocation, 1 control user."""
    config = RaceConfig(connections=2, repetitions=1, frames=20, revokes=1)
    stats = RaceStats()
    try:
        await run_checked_race(hubs, pm_db, engine, config, 11, stats)
    finally:
        RESULTS["d_minimal_mixed"] = {
            "verdict": race_verdict(stats),
            "configuration": {"connections": 2, "repetitions": 1, "frames": 20, "revokes": 1},
            "seconds": round(stats.wall_seconds, 1),
            **stats.summary(),
        }
    verdict = race_verdict(stats)
    assert verdict == "Pass", stats.summary()
    assert stats.revocations == 1 and stats.post_commit_drops >= 1
    assert stats.control_deliveries == 21  # 20 frames and 1 coverage frame to the control user


async def test_case_e_observed_revision_race_loop(
    pm_db: PmDb, engine: AsyncEngine, hubs: list[CheckedHub]
) -> None:
    config = race_config("SPIKE_V11_V05_REPS", 5)
    reps, frames, revokes = config.repetitions, config.frames, config.revokes
    seed_value = env_int("SPIKE_V11_SEED", int(time.time()))
    rng = random.Random(seed_value)
    world = await seed(pm_db.owner, CONNECTIONS)
    observed = ObservedRevision(engine, OBSERVED_POLL_SECONDS)
    await observed.start()
    hub = new_hub(hubs, pm_db, engine, mode=OBSERVED, observed=observed)
    conns = {user_id: hub.connect(user_id, [world.project]) for user_id in world.users}
    stats = RaceStats()
    ran = 0
    try:
        while ran < reps and not stats.checked_after_commit and not stats.aborted:
            await regrant(pm_db, world)
            current = await _revision(pm_db.owner)
            await wait_until(lambda c=current: asyncio.sleep(0, observed.value == c), 10)
            await race_repetition(hub, pm_db, world, conns, stats, rng, frames, revokes)
            ran += 1
    except Exception as error:
        record_unexpected(stats, error)
        raise
    finally:
        await observed.stop()
        RESULTS["e_observed_revision"] = {
            "verdict": verdict_case_e(stats),
            "meaning": "Pass: the race loop finds the v0.5 violation, so it can see the difference",
            "seed": seed_value,
            "repetitions_run": ran,
            "repetitions_allowed": reps,
            "poll_seconds": OBSERVED_POLL_SECONDS,
            **stats.summary(),
        }
    found = bool(stats.checked_after_commit)
    covered = stats.repetitions > 0 and not stats.coverage_failures
    assert not stats.aborted, stats.aborted
    assert found, f"no v0.5 violation within {ran} repetitions: {stats.summary()}"
    assert covered, stats.coverage_failures


def verdict_case_e(stats: RaceStats) -> str:
    found = bool(stats.checked_after_commit)
    covered = stats.repetitions > 0 and not stats.coverage_failures
    return "Fail" if stats.aborted else "Pass" if found and covered else "Partial"


async def _revision(dsn: str) -> int:
    async with await psycopg.AsyncConnection.connect(dsn, autocommit=True) as conn:
        row = await (await conn.execute("SELECT value FROM disclosure_revision")).fetchone()
        assert row is not None
        return int(row[0])


def _check_times(conns: list[Connection], *, per_frame: bool) -> list[float]:
    times = []
    for conn in conns:
        for seconds, count in conn.transactions:
            times.extend([seconds / count] * count if per_frame else [seconds])
    return times


async def cost_run(
    hubs: list[CheckedHub],
    pm_db: PmDb,
    engine: AsyncEngine,
    world: World,
    recipients: int,
    frames: int,
    batch: int,
) -> dict[str, Any]:
    hub = new_hub(hubs, pm_db, engine, batch=batch)
    conns = [hub.connect(user_id, [world.project]) for user_id in world.users[:recipients]]
    await send(hub, world.topic)  # warm the pool
    for conn in conns:
        conn.transactions.clear()
    sent = []
    for _ in range(max(frames // batch, 1)):
        sent += [f for _ in range(batch) for f in hub.fan_out(world.topic)]  # queued together
        await decided(sent[-batch * recipients :], timeout=60)
        await asyncio.sleep(0.005)  # pacing: the next round starts on idle writers
    delivered = sum(f.outcome == "delivered" for f in sent)
    frames_per_txn = [count for conn in conns for _s, count in conn.transactions]
    expected = max(frames // batch, 1) * batch * recipients
    return {
        "recipients": recipients,
        "expected_frames": expected,
        "frames": len(sent),
        "transactions": len(frames_per_txn),
        "delivered": delivered,
        "batch": batch,
        "mean_frames_per_transaction": round(sum(frames_per_txn) / len(frames_per_txn), 2),
        "check_per_frame": percentiles(_check_times(conns, per_frame=True)),
        "check_per_transaction": percentiles(_check_times(conns, per_frame=False)),
    }


async def test_case_f_check_cost(pm_db: PmDb, engine: AsyncEngine, hubs: list[CheckedHub]) -> None:
    frames = env_int("SPIKE_V11_COST_FRAMES", 100)
    batch = env_int("SPIKE_V11_BATCH", 10)
    world = await seed(pm_db.owner, CONNECTIONS)
    single = await cost_run(hubs, pm_db, engine, world, 1, frames, 1)
    many = await cost_run(hubs, pm_db, engine, world, CONNECTIONS, frames, 1)
    batched = await cost_run(hubs, pm_db, engine, world, CONNECTIONS, frames, batch)
    paced = await paced_revocation_wait(hubs, pm_db, engine, world)
    runs = [single, many, batched]
    ok = (
        all(run["delivered"] == run["frames"] == run["expected_frames"] for run in runs)
        and all(run["mean_frames_per_transaction"] == run["batch"] for run in runs)
        and all(run["check_per_frame"]["count"] == run["frames"] for run in runs)
        and paced["verdict"] == "Pass"
    )
    RESULTS["f_cost"] = {
        "verdict": "Pass" if ok else "Fail",
        "meaning": "Pass: measured with no failed check. No documented numeric target exists",
        "one_connection": single,
        "connections_one_frame_per_transaction": many,
        "connections_batched": batched,
        "revocation_wait_paced": paced,
    }
    assert ok, (runs, paced)


async def paced_revocation_wait(
    hubs: list[CheckedHub], pm_db: PmDb, engine: AsyncEngine, world: World
) -> dict[str, Any]:
    """The access change lock wait while the writers keep up with a paced frame stream."""
    config = RaceConfig(
        connections=len(world.users),
        repetitions=1,
        frames=env_int("SPIKE_V11_PACED_FRAMES", 50),
        revokes=min(5, len(world.users) - 1),  # 1 control user stays
    )
    frames, revokes = config.frames, config.revokes
    hub = new_hub(hubs, pm_db, engine)
    conns = {user_id: hub.connect(user_id, [world.project]) for user_id in world.users}
    stats = RaceStats()
    rng = random.Random(env_int("SPIKE_V11_SEED", int(time.time())))
    try:
        await race_repetition(
            hub, pm_db, world, conns, stats, rng, frames, revokes, gap=PACED_GAP_SECONDS
        )
    except Exception as error:  # recorded as a Fail of case f, with the evidence so far
        record_unexpected(stats, error)
    return paced_result(stats)


def paced_result(stats: RaceStats) -> dict[str, Any]:
    """The paced run result: the same full summary as case d, including every violation."""
    return {
        "gap_ms": PACED_GAP_SECONDS * 1000,
        "revocation_lock_wait": percentiles(stats.lock_waits),
        "violations_total": stats.violations + stats.delivered_then_commit_failed,
        "verdict": race_verdict(stats),
        **stats.summary(),
    }


async def test_case_g_closure_after_access_changed(
    pm_db: PmDb, engine: AsyncEngine, hubs: list[CheckedHub], tmp_path: Path
) -> None:
    closures = env_int("SPIKE_V11_CLOSURES", 5)
    world = await seed(pm_db.owner, closures + 1)
    hub = new_hub(hubs, pm_db, engine)
    conns = [hub.connect(user_id, [world.project]) for user_id in world.users]
    await hub.start()  # LISTEN live, as in packet 010
    processes = Processes(pm_db.owner, tmp_path, SPIKE_ROOT)
    processes.relay()
    times: list[float] = []
    queued_outcomes: list[list[str]] = []
    after_close: list[str] = []
    try:
        await _publish_and_wait(pm_db, world, conns)
        for conn in conns[:closures]:
            times.append(await _close_with_queued_frames(pm_db, hub, world, conn, queued_outcomes))
            sub = conn.subscriptions[0]
            submitted = Frame(sub, "submitted-after-close", time.monotonic())
            conn.frames.append(submitted)
            conn.queue.put_nowait(submitted)
            await decided([submitted])
            after_close.append(submitted.outcome)
        received_before = [len(c.socket) for c in conns]
        await _publish_and_wait(pm_db, world, conns[closures:])
        received_after = [len(c.socket) for c in conns]
    finally:
        processes.kill_all()
    assert received_after[:closures] == received_before[:closures]
    assert after_close == ["closed"] * closures
    relayed = sum(d.event_type == "access.changed" for d in hub.deliveries.values())
    assert relayed == closures and len(hub.closures) == closures  # closed by the re-check
    ok = max(times) <= CLOSURE_SECONDS
    RESULTS["g_closure"] = {
        "verdict": "Pass" if ok else "Fail",
        "closure_value_seconds_p": CLOSURE_SECONDS,
        "revocations": closures,
        "access_changed_through_relay": relayed,
        "commit_to_closure": percentiles(times),
        "commit_to_closure_ms": [round(t * 1000, 1) for t in times],
        "frames_queued_while_open": queued_outcomes,
        "frame_submitted_after_close": after_close,
    }
    assert ok, times


async def _close_with_queued_frames(
    pm_db: PmDb, hub: CheckedHub, world: World, conn: Connection, record: list[list[str]]
) -> float:
    """Queue two frames while the subscription is open, with the writer paused before it takes
    the row. Revoke, wait for the closure, resume: neither frame may reach the socket."""
    writer = hub.writer(conn)
    pause = writer.hooks.arm("before_lock")
    first = [f for f in hub.fan_out(world.topic) if f in conn.frames]
    await asyncio.wait_for(pause.reached.wait(), 10)
    second = [f for f in hub.fan_out(world.topic) if f in conn.frames]
    mine = first + second
    assert len(mine) == 2 and conn.queue.qsize() == 1  # one held by the writer, one queued
    socket_before = len(conn.socket)
    rev = await revoke_grant(pm_db.owner, conn.user_id, world.project)
    sub = conn.subscriptions[0]
    await wait_until(lambda: asyncio.sleep(0, sub.closed_at is not None), 15, 0.005)
    assert sub.closed_at is not None
    assert all(f.enqueued_at < rev.committed < sub.closed_at for f in mine)
    pause.release.set()
    await decided(mine)
    assert writer.hooks.paused[-1] == "before_lock"
    assert len(conn.socket) == socket_before
    assert all(f.handed_at is None and f.outcome in ("closed", "denied") for f in mine)
    record.append([f.outcome for f in mine])
    return sub.closed_at - rev.committed


async def _publish_and_wait(pm_db: PmDb, world: World, conns: list[Connection]) -> None:
    """A task.changed event through the outbox, the relay and LISTEN/NOTIFY to the writers."""
    before = [len(c.socket) for c in conns]
    async with await psycopg.AsyncConnection.connect(pm_db.owner) as conn:
        await append_and_commit(conn, [Event("task.changed", {"topic": world.topic})])

    async def arrived() -> bool:
        return all(len(c.socket) > n for c, n in zip(conns, before, strict=True))

    await wait_until(arrived, 15, 0.01)


async def _change_then_send(
    pm_db: PmDb,
    hub: CheckedHub,
    world: World,
    user: uuid.UUID,
    statement: str,
    params: tuple[Any, ...],
) -> str:
    """A delivered frame first (the path works), then the access change, then a frame whose
    check provably ran after the commit. Return that frame's outcome."""
    (before,) = [f for f in await send(hub, world.topic) if f.subscription.user_id == user]
    assert before.outcome == "delivered"
    rev = await access_change(pm_db.owner, user, world.project, statement, params)
    (frame,) = [f for f in await send(hub, world.topic) if f.subscription.user_id == user]
    assert_checked_after([frame], rev)
    return frame.outcome


async def test_adversarial_team_route_keeps_frames(
    pm_db: PmDb, engine: AsyncEngine, hubs: list[CheckedHub]
) -> None:
    """AC-27 rule 20: removing one route keeps the frames that another valid route allows."""
    world = await seed(pm_db.owner, 1)
    (user,) = world.users
    async with await psycopg.AsyncConnection.connect(pm_db.owner, autocommit=True) as conn:
        await conn.execute(
            "INSERT INTO team_membership (team_id, user_id, created_by) VALUES (%s, %s, %s)",
            (world.team, user, world.admin),
        )
        await conn.execute(
            "INSERT INTO project_access_grant (id, project_id, team_id, created_by)"
            " VALUES (%s, %s, %s, %s)",
            (uuid.uuid4(), world.project, world.team, world.admin),
        )
    hub = new_hub(hubs, pm_db, engine)
    hub.connect(user, [world.project])
    direct = "DELETE FROM project_access_grant WHERE project_id = %s AND user_id = %s"
    after_direct = await _change_then_send(pm_db, hub, world, user, direct, (world.project, user))
    membership = "DELETE FROM team_membership WHERE team_id = %s AND user_id = %s"
    after_team = await _change_then_send(pm_db, hub, world, user, membership, (world.team, user))
    assert (after_direct, after_team) == ("delivered", "denied")
    RESULTS["adv_team_route"] = {
        "verdict": "Pass",
        "after_direct_grant_removed": after_direct,
        "after_team_membership_removed": after_team,
    }


async def test_adversarial_suspension_drops_frames(
    pm_db: PmDb, engine: AsyncEngine, hubs: list[CheckedHub]
) -> None:
    world = await seed(pm_db.owner, 1)
    (user,) = world.users
    hub = new_hub(hubs, pm_db, engine)
    hub.connect(user, [world.project])
    statement = 'UPDATE "user" SET suspended = true WHERE id = %s AND %s IS NOT NULL'
    outcome = await _change_then_send(pm_db, hub, world, user, statement, (user, world.project))
    assert outcome == "denied"
    RESULTS["adv_suspension"] = {"verdict": "Pass", "after_suspension": outcome}


async def test_adversarial_viewer_downgrade_drops_frames(
    pm_db: PmDb, engine: AsyncEngine, hubs: list[CheckedHub]
) -> None:
    """AC-02: a Portfolio viewer can still see the project through its grant, but not the board."""
    world = await seed(pm_db.owner, 1)
    (user,) = world.users
    hub = new_hub(hubs, pm_db, engine)
    hub.connect(user, [world.project])
    statement = "UPDATE \"user\" SET role = 'portfolio_viewer' WHERE id = %s AND %s IS NOT NULL"
    outcome = await _change_then_send(pm_db, hub, world, user, statement, (user, world.project))
    assert outcome == "denied"
    RESULTS["adv_viewer_downgrade"] = {"verdict": "Pass", "after_downgrade": outcome}


async def test_adversarial_batch_boundary(
    pm_db: PmDb, engine: AsyncEngine, hubs: list[CheckedHub]
) -> None:
    """A batch checked in one transaction holds the row for the whole batch: the revocation
    waits, every frame of the batch arrives, and the next batch is dropped."""
    size = 5
    world = await seed(pm_db.owner, 1)
    (user,) = world.users
    hub = new_hub(hubs, pm_db, engine, batch=size)
    conn = hub.connect(user, [world.project])
    pause = hub.writer(conn).hooks.arm("before_handoff")
    held = [f for _ in range(size) for f in hub.fan_out(world.topic)]
    await asyncio.wait_for(pause.reached.wait(), 10)
    name = f"v11-batch-{uuid.uuid4().hex[:8]}"
    revocation = asyncio.create_task(
        revoke_grant(pm_db.owner, user, world.project, application_name=name)
    )
    try:
        await wait_until(lambda: _lock_wait(pm_db.owner, name), timeout=10, interval=0.02)
        pause.release.set()
        rev = await asyncio.wait_for(asyncio.shield(revocation), 15)
    finally:
        pause.release.set()
        await stop_tasks([revocation])
    await decided(held)
    after = await send(hub, world.topic, size)
    assert [f.outcome for f in held] == ["delivered"] * size
    assert all(f.handed_at is not None and f.handed_at < rev.lock_granted for f in held)
    assert [f.outcome for f in after] == ["denied"] * size
    assert conn.transactions[0][1] == size
    assert hub.writer(conn).hooks.paused == ["before_handoff"]
    assert_checked_after(after, rev)
    RESULTS["adv_batch_boundary"] = {
        "verdict": "Pass",
        "batch": size,
        "held_batch": [f.outcome for f in held],
        "next_batch": [f.outcome for f in after],
        "revocation_lock_wait_ms": round(rev.lock_wait * 1000, 2),
    }


async def test_adversarial_fan_out_stopped(
    pm_db: PmDb, engine: AsyncEngine, hubs: list[CheckedHub]
) -> None:
    """AT-102 point 3: the revocation commits while the event fan-out is stopped (no relay), so
    `access.changed` never reaches the hub. Queued and late frames still meet the check."""
    world = await seed(pm_db.owner, 1)
    (user,) = world.users
    hub = new_hub(hubs, pm_db, engine)
    conn = hub.connect(user, [world.project])
    await hub.start()  # LISTEN live, but no relay runs
    warm = await send(hub, world.topic)
    assert outcomes(conn, warm) == ["delivered"]
    rev = await revoke_grant(pm_db.owner, user, world.project)
    after = await send(hub, world.topic, 3)  # for example frames from a gap read
    assert outcomes(conn, after) == ["denied"] * 3
    assert_checked_after(after, rev)
    assert not hub.deliveries, "no event may reach the hub without the relay"
    sub = conn.subscriptions[0]
    try:
        await wait_until(lambda: asyncio.sleep(0, sub.closed_at is not None), CLOSURE_SECONDS)
        closed = True
    except AssertionError:
        closed = False
    RESULTS["adv_fan_out_stopped"] = {
        "verdict": "Pass",
        "meaning": "Pass: the check before send drops every frame without the fan-out",
        "frames_after_commit": outcomes(conn, after),
        "subscription_closed_within_closure_value": closed,
        "closure_path": "access.changed through the relay only (the spike has no independent"
        " disclosure_changed signal of ARCHITECTURE.md 6.4)",
    }


async def test_case_h_backend_dies_before_handoff(
    pm_db: PmDb, engine: AsyncEngine, hubs: list[CheckedHub]
) -> None:
    """The writer's backend dies after the check, so PostgreSQL releases the row and a
    revocation commits without waiting. Variant 1: before the confirmation round trip, which
    then fails, and the frame drops. Variant 2: after the confirmation (the window that remains):
    the frame is handed over and cannot be recalled. The failed COMMIT marks it, and the writer
    closes the connection's subscriptions."""
    world = await seed(pm_db.owner, 2)
    hub = new_hub(hubs, pm_db, engine)
    conns = [hub.connect(user_id, [world.project]) for user_id in world.users]
    before = await _kill_then_revoke(pm_db, hub, world, conns[0], "before_handoff")
    assert before["frame"].outcome == "error" and before["frame"].handed_at is None
    (next_frame,) = [f for f in await send(hub, world.topic) if f in conns[0].frames]
    assert next_frame.outcome == "denied"
    after = await _kill_then_revoke(pm_db, hub, world, conns[1], "after_confirm")
    frame, rev = after["frame"], after["rev"]
    assert frame.outcome == "delivered_then_commit_failed"
    assert frame.handed_at is not None and frame.handed_at > rev.committed  # a real late frame
    assert conns[1].closed_reason == "unconfirmed_handoff"
    assert [f for f in hub.fan_out(world.topic) if f in conns[1].frames] == []
    RESULTS["h_backend_dies_before_handoff"] = {
        "verdict": "Partial",
        "meaning": "Partial: the confirmation closes the window up to its reply. A backend death"
        " between the reply and the hand-off still lets one frame out after the commit. The"
        " failed COMMIT detects it, and the writer closes the subscriptions",
        "before_confirmation": {
            "frame": before["frame"].outcome,
            "reason": before["frame"].reason,
            "revocation_lock_wait_ms": round(before["rev"].lock_wait * 1000, 2),
            "next_frame": next_frame.outcome,
        },
        "after_confirmation": {
            "frame": frame.outcome,
            "reason": frame.reason,
            "revocation_lock_wait_ms": round(rev.lock_wait * 1000, 2),
            "handoff_minus_commit_ms": round((frame.handed_at - rev.committed) * 1000, 2),
            "connection_closed_reason": conns[1].closed_reason,
        },
    }


async def _kill_then_revoke(
    pm_db: PmDb, hub: CheckedHub, world: World, conn: Connection, point: str
) -> dict[str, Any]:
    """Pause the writer at `point`, terminate its backend, commit a revocation (it must not wait
    for the writer), then release the writer."""
    writer = hub.writer(conn)
    pause = writer.hooks.arm(point)
    (frame,) = [f for f in hub.fan_out(world.topic) if f in conn.frames]
    await asyncio.wait_for(pause.reached.wait(), 10)
    assert pause.db is not None
    pid = (await pause.db.exec_driver_sql("SELECT pg_backend_pid()")).scalar_one()
    async with await psycopg.AsyncConnection.connect(pm_db.owner, autocommit=True) as admin:
        await admin.execute("SELECT pg_terminate_backend(%s, 5000)", (pid,))
    rev = await asyncio.wait_for(revoke_grant(pm_db.owner, conn.user_id, world.project), 10)
    assert not pause.release.is_set() and frame.outcome == "queued"  # committed while paused
    assert writer.hooks.paused[-1] == point
    pause.release.set()
    await decided([frame])
    return {"frame": frame, "rev": rev}


# ---- Round 3 regressions: the shared evaluator gives no Pass without its controls (no Docker).


def _fake_race(
    users: int, revoked: int, *, deny_all: bool = False, frames: int = 2
) -> tuple[RaceStats, dict[uuid.UUID, Connection], dict[uuid.UUID, int], list[Revocation]]:
    """Synthetic outcomes: each revoked user's post-commit frames are denied, controls get
    deliveries unless `deny_all`."""
    project = uuid.uuid4()
    conns = {}
    revocations = []
    for index in range(users):
        user = uuid.uuid4()
        conn = Connection(user, [Subscription(user, project)])
        is_revoked = index < revoked
        rev = Revocation(user, project, 2, started=1.0, lock_granted=1.1, committed=1.2)
        for number in range(frames):
            frame = Frame(conn.subscriptions[0], f"e{number}", enqueued_at=2.0)
            frame.check_started, frame.revision = 2.0, 2
            frame.outcome = "denied" if is_revoked or deny_all else "delivered"
            frame.handed_at = None if frame.outcome == "denied" else 2.1
            conn.frames.append(frame)
        conns[user] = conn
        if is_revoked:
            revocations.append(rev)
    return RaceStats(), conns, {user: 0 for user in conns}, revocations


def _evaluate_fake(users: int, revoked: int, **kwargs: Any) -> RaceStats:
    stats, conns, starts, revocations = _fake_race(users, revoked, **kwargs)
    evaluate(
        stats,
        conns,
        starts,
        revocations,
        expected_frames=sum(len(c.frames) for c in conns.values()),
        expected_revocations=revoked,
    )
    return stats


def test_regression_evaluator_passes_a_mixed_run() -> None:
    assert race_verdict(_evaluate_fake(3, 1)) == "Pass"  # the positive control of the fakes


@pytest.mark.parametrize(
    ("users", "revoked", "deny_all", "reason"),
    [
        (3, 0, False, "no revocation"),
        (3, 3, False, "every user revoked"),
        (3, 1, True, "got none"),
    ],
    ids=["zero-revocations", "all-users-revoked", "always-deny"],
)
def test_regression_evaluator_refuses_a_vacuous_pass(
    users: int, revoked: int, deny_all: bool, reason: str
) -> None:
    stats = _evaluate_fake(users, revoked, deny_all=deny_all)
    assert race_verdict(stats) == "Partial"
    assert any(reason in failure for failure in stats.coverage_failures), stats.coverage_failures


def test_regression_evaluator_refuses_zero_frames() -> None:
    stats = _evaluate_fake(3, 1, frames=0)
    assert race_verdict(stats) == "Partial"
    assert any("no frame" in failure for failure in stats.coverage_failures)


def test_regression_no_repetition_is_not_a_pass() -> None:
    assert race_verdict(RaceStats()) == "Partial"


def test_regression_aborted_repetition_is_a_fail() -> None:
    stats = _evaluate_fake(3, 1)
    stats.aborted.append("repetition timed out after 1 s")
    assert race_verdict(stats) == "Fail"


@pytest.mark.parametrize(
    "counts",
    [
        {"repetitions": 0},
        {"frames": 0},
        {"revokes": 0},
        {"revokes": 30},
        {"revokes": 31},
    ],
    ids=["zero-repetitions", "zero-frames", "zero-revokes", "all-revoked", "more-than-all"],
)
def test_regression_race_config_rejects_vacuous_counts(counts: dict[str, int]) -> None:
    values = {"connections": 30, "repetitions": 5, "frames": 400, "revokes": 10, **counts}
    with pytest.raises(ValueError, match="invalid race configuration"):
        RaceConfig(**values)


def test_regression_race_config_accepts_supported_counts() -> None:
    RaceConfig(connections=2, repetitions=1, frames=1, revokes=1)  # minimal mixed
    RaceConfig(connections=30, repetitions=5, frames=400, revokes=10)  # the defaults
    RaceConfig(connections=30, repetitions=1, frames=1, revokes=29)  # 1 control user


# ---- Round 3 regressions: bounded waits. A timeout is explicit evidence, never a Pass.


async def test_regression_access_change_wait_is_bounded(pm_db: PmDb) -> None:
    world = await seed(pm_db.owner, 1)
    async with await psycopg.AsyncConnection.connect(pm_db.owner) as blocker:
        await blocker.execute("UPDATE disclosure_revision SET value = value")  # holds the row
        started = time.monotonic()
        # The outer bound turns a missing statement bound into a fast failure, not a hang.
        with pytest.raises(psycopg.errors.QueryCanceled):
            async with asyncio.timeout(5):
                await revoke_grant(
                    pm_db.owner, world.users[0], world.project, statement_timeout_ms=300
                )
        waited = time.monotonic() - started
        await blocker.rollback()
    assert 0.25 < waited < 5


async def test_regression_race_repetition_timeout_is_a_fail(
    pm_db: PmDb, engine: AsyncEngine, hubs: list[CheckedHub]
) -> None:
    world = await seed(pm_db.owner, 2)
    hub = new_hub(hubs, pm_db, engine)
    conns = {user_id: hub.connect(user_id, [world.project]) for user_id in world.users}
    stats = RaceStats()
    async with await psycopg.AsyncConnection.connect(pm_db.owner) as blocker:
        await blocker.execute("UPDATE disclosure_revision SET value = value")  # stalls both sides
        completed = await race_repetition(
            hub, pm_db, world, conns, stats, random.Random(1), 5, 1, timeout=0.5
        )
        await blocker.rollback()
    assert not completed and stats.repetitions == 0
    assert stats.aborted == ["repetition timed out after 0.5 s"]
    assert race_verdict(stats) == "Fail"


# ---- Round 4 regressions: every violation reaches v11.json, and no background task leaks.


def _violating_race() -> tuple[RaceStats, dict[uuid.UUID, Connection], list[Revocation]]:
    """One revoked user with 5 frames that break the criteria in different ways, and 1 control
    user. Revocation marks: started 1.0, row lock 1.1, committed 1.2, revision 5."""
    project = uuid.uuid4()
    revoked, control = uuid.uuid4(), uuid.uuid4()
    rev = Revocation(revoked, project, 5, started=1.0, lock_granted=1.1, committed=1.2)
    conns = {u: Connection(u, [Subscription(u, project)]) for u in (revoked, control)}
    shapes = [  # (check started, handed over, revision read)
        (1.05, 1.15, 4),  # lock-only: handed after the row lock, before the commit
        (1.30, 1.31, 4),  # checked and handed after the commit
        (1.30, 1.32, 4),
        (1.30, 1.33, 4),
        (1.05, 1.25, 5),  # read the revocation's revision, handed after the commit
        (2.00, None, 5),  # dropped after the commit: coverage, not a violation
    ]
    for number, (checked, handed, revision) in enumerate(shapes):
        frame = Frame(conns[revoked].subscriptions[0], f"r{number}", enqueued_at=0.9)
        frame.check_started, frame.handed_at, frame.revision = checked, handed, revision
        frame.outcome = "denied" if handed is None else "delivered"
        conns[revoked].frames.append(frame)
    delivered = Frame(conns[control].subscriptions[0], "c0", enqueued_at=0.9)
    delivered.check_started, delivered.handed_at, delivered.revision = 1.3, 1.31, 5
    delivered.outcome = "delivered"
    conns[control].frames.append(delivered)
    return RaceStats(), conns, [rev]


def test_regression_every_violation_reaches_the_json(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    stats, conns, revocations = _violating_race()
    evaluate(
        stats,
        conns,
        {user: 0 for user in conns},
        revocations,
        expected_frames=7,
        expected_revocations=1,
    )
    monkeypatch.setattr(spike_support, "RESULTS_DIR", tmp_path)
    case = {"verdict": race_verdict(stats), **stats.summary()}
    write_module_result("v11_violations", ["case"], {"case": case})
    written = json.loads((tmp_path / "v11_violations.json").read_text())["case"]
    lists = written["violations"]
    expected = {
        "checked_after_commit": {"r1", "r2", "r3"},
        "handed_after_commit": {"r1", "r2", "r3", "r4"},
        "handed_after_row_lock": {"r0", "r1", "r2", "r3", "r4"},
        "revision_seen": {"r4"},
    }
    assert {name: {v["event"] for v in entries} for name, entries in lists.items()} == expected
    assert sum(len(entries) for entries in lists.values()) == 13 > 5
    assert written["violations_checked_after_commit"] == len(lists["checked_after_commit"])
    assert written["violations_handed_after_commit"] == len(lists["handed_after_commit"])
    assert written["violations_handed_after_row_lock"] == len(lists["handed_after_row_lock"])
    assert written["violations_revision_seen"] == len(lists["revision_seen"])
    lock_only = [v for v in lists["handed_after_row_lock"] if v["event"] == "r0"]
    assert lock_only == [v for v in lock_only if v["handoff_minus_commit_ms"] < 0]
    assert lock_only[0]["handoff_minus_row_lock_ms"] == pytest.approx(50.0)
    for entries in lists.values():
        for entry in entries:
            assert entry["repetition"] == 1
            assert entry["user"] == str(revocations[0].user_id)  # the full ID, not a prefix
            assert set(entry["monotonic"]) >= {"check_started", "handed_over"}
    assert written["verdict"] == "Fail"


class _EarlyRandom(random.Random):
    """Every sleep of the race is 5 ms, so the revocation starts at once and fails while the
    producer still has most of its frames to send."""

    def uniform(self, a: float, b: float) -> float:
        return min(b, 0.005)


async def test_regression_failed_revocation_stops_the_producer(
    pm_db: PmDb, engine: AsyncEngine, hubs: list[CheckedHub], monkeypatch: pytest.MonkeyPatch
) -> None:
    """A revocation that fails with a database error ends the repetition at once: the error is
    kept as it was raised, the producer is cancelled, and no race task is left."""
    world = await seed(pm_db.owner, 2)
    hub = new_hub(hubs, pm_db, engine)
    conns = {user_id: hub.connect(user_id, [world.project]) for user_id in world.users}
    stats = RaceStats()
    monkeypatch.setattr(v11_support, "ACCESS_STATEMENT_TIMEOUT_MS", 300)
    frames = 2000  # about 10 seconds of frames: the producer still runs when the error comes
    async with await psycopg.AsyncConnection.connect(pm_db.owner) as blocker:
        await blocker.execute("UPDATE disclosure_revision SET value = value")  # holds the row
        started = time.monotonic()
        completed = await race_repetition(
            hub, pm_db, world, conns, stats, _EarlyRandom(4), frames, 1, timeout=60
        )
        elapsed = time.monotonic() - started
        await blocker.rollback()
    produced = sum(len(conn.frames) for conn in conns.values()) // len(conns)
    leaked = [t.get_name() for t in asyncio.all_tasks() if t.get_name() in RACE_TASKS]
    assert not completed and stats.repetitions == 0
    assert len(stats.abort_errors) == 1
    assert isinstance(stats.abort_errors[0], psycopg.errors.QueryCanceled)
    assert stats.aborted[0].startswith("access change failed: QueryCanceled: ")
    assert str(stats.abort_errors[0]) in stats.aborted[0]  # the full original message
    assert 0 < produced < frames, "the producer ran, and the failure cancelled it"
    assert elapsed < 10
    assert leaked == []
    assert race_verdict(stats) == "Fail"


# ---- Round 5 regressions: the paced result and an aborted repetition keep every violation.


def test_regression_paced_result_keeps_every_violation(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    stats, conns, revocations = _violating_race()
    evaluate(
        stats,
        conns,
        {user: 0 for user in conns},
        revocations,
        expected_frames=7,
        expected_revocations=1,
    )
    monkeypatch.setattr(spike_support, "RESULTS_DIR", tmp_path)
    write_module_result("v11_paced", ["paced"], {"paced": paced_result(stats)})
    written = json.loads((tmp_path / "v11_paced.json").read_text())["paced"]
    lists = written["violations"]
    assert {name: len(entries) for name, entries in lists.items()} == {
        "checked_after_commit": 3,
        "handed_after_commit": 4,
        "handed_after_row_lock": 5,
        "revision_seen": 1,
    }
    for name, entries in lists.items():
        assert written["violations_" + name] == len(entries)  # each count equals its list
    assert written["violations_total"] == 13
    assert written["verdict"] == "Fail"


async def _always_allow(_db: Any, _user: uuid.UUID, _project: uuid.UUID) -> bool:
    return True  # a broken entitlement: it lets a frame leak after a revocation commits


async def test_regression_aborted_repetition_keeps_its_violations(
    pm_db: PmDb,
    engine: AsyncEngine,
    hubs: list[CheckedHub],
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """Revocation 1 commits. A frame of that user is handed over after the commit (the
    entitlement is broken on purpose). Only then does revocation 2 fail with a database error.
    The leak must reach the summary and v11.json, with the original error and a Fail."""
    world = await seed(pm_db.owner, 3)
    hub = new_hub(hubs, pm_db, engine)
    conns = {user_id: hub.connect(user_id, [world.project]) for user_id in world.users}
    for conn in conns.values():
        hub.writer(conn).entitlement = _always_allow
    committed: list[Revocation] = []
    real_revoke = revoke_grant

    async def scripted_revoke(dsn: str, user_id: uuid.UUID, project_id: uuid.UUID) -> Revocation:
        if not committed:
            rev = await real_revoke(dsn, user_id, project_id)
            committed.append(rev)
            return rev
        leaked = conns[committed[0].user_id]  # controlled pause: wait for the late hand-off
        await wait_until(
            lambda: asyncio.sleep(
                0, any(f.handed_at and f.handed_at > committed[0].committed for f in leaked.socket)
            ),
            10,
            0.005,
        )
        async with await psycopg.AsyncConnection.connect(dsn) as blocker:
            await blocker.execute("UPDATE disclosure_revision SET value = value")
            try:
                return await real_revoke(dsn, user_id, project_id, statement_timeout_ms=300)
            finally:
                await blocker.rollback()

    monkeypatch.setattr(sys.modules[__name__], "revoke_grant", scripted_revoke)
    stats = RaceStats()
    completed = await race_repetition(
        hub, pm_db, world, conns, stats, _EarlyRandom(5), 2000, 2, timeout=60
    )
    leaked_tasks = [t.get_name() for t in asyncio.all_tasks() if t.get_name() in RACE_TASKS]
    assert not completed
    assert stats.partial_repetitions == 1 and stats.repetitions == 0
    assert isinstance(stats.abort_errors[0], psycopg.errors.QueryCanceled)
    assert stats.aborted[0].startswith("access change failed: QueryCanceled: ")
    assert stats.revocations == 1  # only the revocation that committed
    revoked = str(committed[0].user_id)
    late = [v for v in stats.checked_after_commit if v["user"] == revoked]
    assert late and stats.handed_after_commit
    assert race_verdict(stats) == "Fail"
    assert leaked_tasks == []
    monkeypatch.setattr(spike_support, "RESULTS_DIR", tmp_path)
    write_module_result("v11_aborted", ["aborted"], {"aborted": paced_result(stats)})
    written = json.loads((tmp_path / "v11_aborted.json").read_text())["aborted"]
    assert len(written["violations"]["checked_after_commit"]) == len(stats.checked_after_commit)
    assert written["violations_checked_after_commit"] == len(stats.checked_after_commit)
    assert written["partial_repetitions_evaluated"] == 1
    assert all(v["repetition"] == 1 for v in written["violations"]["checked_after_commit"])


# ---- Round 6 regressions: evaluation on every exit path, on a final snapshot.


async def test_regression_unexpected_error_keeps_the_violations(
    pm_db: PmDb,
    engine: AsyncEngine,
    hubs: list[CheckedHub],
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """Revocation 1 commits and a frame of that user leaks after the commit (the entitlement is
    broken on purpose). Then the revoker raises RuntimeError. The repetition is still
    evaluated, the RuntimeError surfaces once, and the leak reaches v11.json."""
    world = await seed(pm_db.owner, 3)
    hub = new_hub(hubs, pm_db, engine)
    conns = {user_id: hub.connect(user_id, [world.project]) for user_id in world.users}
    for conn in conns.values():
        hub.writer(conn).entitlement = _always_allow
    committed: list[Revocation] = []
    real_revoke = revoke_grant

    async def scripted_revoke(dsn: str, user_id: uuid.UUID, project_id: uuid.UUID) -> Revocation:
        if not committed:
            committed.append(await real_revoke(dsn, user_id, project_id))
            return committed[0]
        leaked = conns[committed[0].user_id]  # controlled pause: wait for the late hand-off
        await wait_until(
            lambda: asyncio.sleep(
                0, any(f.handed_at and f.handed_at > committed[0].committed for f in leaked.socket)
            ),
            10,
            0.005,
        )
        raise RuntimeError("forced revoker failure")

    monkeypatch.setattr(sys.modules[__name__], "revoke_grant", scripted_revoke)
    stats = RaceStats()
    with pytest.raises(RuntimeError, match="forced revoker failure"):
        await race_repetition(hub, pm_db, world, conns, stats, _EarlyRandom(6), 2000, 2, timeout=60)
    record_unexpected(stats, stats.abort_errors[0])  # a caller seeing it again records nothing
    leaked_tasks = [t.get_name() for t in asyncio.all_tasks() if t.get_name() in RACE_TASKS]
    assert stats.aborted == ["unexpected error: RuntimeError: forced revoker failure"]
    assert len(stats.abort_errors) == 1 and isinstance(stats.abort_errors[0], RuntimeError)
    assert stats.partial_repetitions == 1 and stats.revocations == 1
    revoked = str(committed[0].user_id)
    assert [v for v in stats.checked_after_commit if v["user"] == revoked]
    assert race_verdict(stats) == "Fail"
    assert leaked_tasks == []
    monkeypatch.setattr(spike_support, "RESULTS_DIR", tmp_path)
    write_module_result("v11_unexpected", ["case"], {"case": paced_result(stats)})
    written = json.loads((tmp_path / "v11_unexpected.json").read_text())["case"]
    assert len(written["violations"]["checked_after_commit"]) == len(stats.checked_after_commit)
    assert written["violations_checked_after_commit"] == len(stats.checked_after_commit) > 0


async def test_regression_writers_stop_before_the_aborted_snapshot(
    pm_db: PmDb, engine: AsyncEngine, hubs: list[CheckedHub], monkeypatch: pytest.MonkeyPatch
) -> None:
    """A writer pauses at the hand-off point, holding the row. The revocation waits behind it
    and hits its statement bound, so the repetition aborts. The drain bound expires. The
    writers must stop before the evaluation, and the paused frame is never handed over."""
    world = await seed(pm_db.owner, 3)
    hub = new_hub(hubs, pm_db, engine)
    conns = {user_id: hub.connect(user_id, [world.project]) for user_id in world.users}
    paused_conn = conns[world.users[0]]
    pause = hub.writer(paused_conn).hooks.arm("after_confirm")
    monkeypatch.setattr(v11_support, "ACCESS_STATEMENT_TIMEOUT_MS", 300)
    real_revoke = revoke_grant

    async def revoke_after_pause(dsn: str, user_id: uuid.UUID, project_id: uuid.UUID) -> Revocation:
        await asyncio.wait_for(pause.reached.wait(), 10)  # the writer holds the row first
        return await real_revoke(dsn, user_id, project_id)

    writers_done_at_evaluate: list[bool] = []
    real_evaluate = evaluate

    def checking_evaluate(*args: Any, **kwargs: Any) -> None:
        writers_done_at_evaluate.append(all(t.done() for t in hub._writer_tasks))
        real_evaluate(*args, **kwargs)

    monkeypatch.setattr(sys.modules[__name__], "revoke_grant", revoke_after_pause)
    monkeypatch.setattr(sys.modules[__name__], "evaluate", checking_evaluate)
    stats = RaceStats()
    completed = await race_repetition(
        hub, pm_db, world, conns, stats, _EarlyRandom(7), 40, 1, timeout=60, abort_drain=0.5
    )
    paused_frames = [f for f in paused_conn.frames if f.check_started is not None]
    held = paused_frames[0]
    pause.release.set()  # too late: the writer is already stopped
    await asyncio.sleep(0.2)
    assert not completed and pause.reached.is_set()
    assert stats.aborted[0].startswith("access change failed: QueryCanceled: ")
    assert writers_done_at_evaluate == [True]
    assert held.handed_at is None and held not in paused_conn.socket
    assert (held.outcome, held.reason) == ("error", "cancelled")
    assert stats.undecided_at_abort >= 1
    assert race_verdict(stats) == "Fail"
