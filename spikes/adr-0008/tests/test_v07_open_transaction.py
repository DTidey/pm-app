"""Validation 7 (R-010): an open write transaction with a transaction ID and a long REPEATABLE
READ snapshot delay no event, no access change and no export admission.

Stand-ins: tasks and browsers do not exist yet. A `task.changed` event on `project-board:1`
stands in for a task move. In-process hub subscriptions stand in for browsers. An
`access.changed` event with a removed grant stands in for an access change.
"""

from __future__ import annotations

import asyncio
import time

import psycopg
from spike_support import (
    Processes,
    Written,
    add_users,
    asgi,
    env_int,
    percentiles,
    rows,
    scalar,
    wait_until,
    write_result,
    write_task_events,
)

from spike0008.api import create_app
from spike0008.hub import Hub
from spike0008.outbox import Event, append_and_commit

RT01_SECONDS = 1.0
CLOSURE_SECONDS = 5.0


async def revoke(dsn: str, user_id: int, project_id: int) -> float:
    """One access-change transaction: grant removal, revision bump, `access.changed` event."""
    async with await psycopg.AsyncConnection.connect(dsn) as conn:
        await conn.execute("UPDATE disclosure_revision SET value = value + 1")
        await conn.execute(
            "DELETE FROM access_grant WHERE user_id = %s AND project_id = %s", (user_id, project_id)
        )
        result = await append_and_commit(conn, [Event("access.changed", {"users": [user_id]})])
        return result.commit_started


async def test_open_transactions_hold_back_nothing(dsn: str, processes: Processes) -> None:
    moves = env_int("SPIKE_V7_MOVES", 20)
    burst = env_int("SPIKE_V7_BURST", 300)
    await add_users(dsn, 1, 2, 3, 99)
    hub = Hub(dsn)
    await hub.start()
    processes.relay()
    processes.worker("worker", "default")
    processes.worker("export-worker", "exports", "--no-catch-up")
    writer = await psycopg.AsyncConnection.connect(dsn)
    snapshot = await psycopg.AsyncConnection.connect(dsn)
    app = create_app(dsn)
    try:
        await writer.execute("UPDATE spike_user SET enabled = true WHERE id = 99")
        open_xid = (await (await writer.execute("SELECT pg_current_xact_id()")).fetchone())[0]
        await snapshot.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
        await snapshot.execute("SELECT count(*) FROM outbox")
        gate_xmin = await scalar(dsn, "SELECT pg_snapshot_xmin(pg_current_snapshot())")
        subscriber = hub.subscribe(1, 1)
        revoked = hub.subscribe(2, 2)

        move_delays = []
        for _ in range(moves):
            written = Written()
            await write_task_events(dsn, written, 1, writers=1)
            (pos,) = written.committed
            await wait_until(
                lambda pos=pos: asyncio.sleep(0, any(p == pos for p, _ in subscriber.received)),
                10,
                0.005,
            )
            received = next(t for p, t in subscriber.received if p == pos)
            move_delays.append(received - written.commit_started[pos])

        committed_at = await revoke(dsn, 2, 2)
        await wait_until(lambda: asyncio.sleep(0, revoked.closed_at), 10, 0.005)
        closure = revoked.closed_at - committed_at  # type: ignore[operator]

        requested = time.monotonic()
        status, body = await asgi(app, "POST", "/exports", {"user_id": 3})
        assert status == 202, body
        await wait_until(
            lambda: scalar(
                dsn, "SELECT count(*) = 1 FROM procrastinate_jobs WHERE task_name = 'export_report'"
            ),
            10,
            0.02,
        )
        admitted = time.monotonic() - requested
        await wait_until(
            lambda: scalar(
                dsn, "SELECT state = 'completed' FROM export_job WHERE id = %s", (body["id"],)
            ),
            20,
        )
        completed = time.monotonic() - requested

        burst_written = Written()
        await write_task_events(dsn, burst_written, burst, writers=10, seed=7)
        await wait_until(
            lambda: asyncio.sleep(0, set(burst_written.committed) <= set(hub.deliveries)), 30
        )
        still_open = await rows(
            dsn,
            "SELECT backend_xid IS NOT NULL, state FROM pg_stat_activity"
            " WHERE pid = ANY(%s) ORDER BY pid",
            ([writer.info.backend_pid, snapshot.info.backend_pid],),
        )
    finally:
        await writer.rollback()
        await snapshot.rollback()
        await writer.close()
        await snapshot.close()
        await app.state.engine.dispose()
        await hub.stop()

    burst_delays = [
        hub.deliveries[p].received_at - burst_written.commit_started[p]
        for p in burst_written.committed
    ]
    move_stats = percentiles(move_delays)
    ok = (
        move_stats["max_ms"] < RT01_SECONDS * 1000
        and closure < CLOSURE_SECONDS
        and admitted < 5
        and subscriber.closed_at is None
    )
    write_result(
        "v07",
        {
            "result": "Pass" if ok else "Fail",
            "open_write_transaction_xid": int(str(open_xid)),
            "xmin_seen_by_new_transactions": int(str(gate_xmin)),
            "old_gate_would_hold_new_events": int(str(gate_xmin)) <= int(str(open_xid)),
            "open_transactions_at_end": still_open,
            "unrelated_move_to_second_subscriber": move_stats,
            "access_change_closure_seconds": round(closure, 3),
            "export_admitted_seconds": round(admitted, 3),
            "export_completed_seconds": round(completed, 3),
            "write_burst": {
                "events": len(burst_written.committed),
                "writers": 10,
                "outbox_lock_wait": percentiles(burst_written.lock_waits),
                "outbox_lock_hold": percentiles(burst_written.lock_holds),
                "commit_to_hub": percentiles(burst_delays),
            },
        },
    )
    assert int(str(gate_xmin)) <= int(str(open_xid)), "the scenario must hold back xmin"
    assert len(still_open) == 2 and all(state == "idle in transaction" for _, state in still_open)
    assert still_open[0][0] or still_open[1][0], "the write transaction must have an xid"
    assert ok
