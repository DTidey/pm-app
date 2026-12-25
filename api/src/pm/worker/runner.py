"""Start the worker process: the Procrastinate worker on the `default` queue and the outbox relay
(ARCHITECTURE.md 12.1, packet 104).

The worker uses the runtime role and the settings of the API (`RuntimeSettings`). The API does not
depend on it: `/readyz` checks only PostgreSQL.

No background task dies in silence. The relay retries every failure itself. If the relay task
still ends, `run()` stops the Procrastinate worker and raises `RelayStopped`, so the process exits
with a non-zero status and Compose (`restart: unless-stopped`) starts it again. A failed side task
of Procrastinate (deferrer, heartbeat, listener) logs an error and stops the worker, so `run()`
returns and Compose starts the process again too.
"""

from __future__ import annotations

import asyncio
import logging

from pm.config import RuntimeSettings
from pm.db.engine import create_runtime_engine, driver_connect_args
from pm.worker import field_change, stalled
from pm.worker.app import DEFAULT_QUEUE, app, connector, conninfo
from pm.worker.relay import run_relay

logger = logging.getLogger(__name__)

WORKER_NAME = "worker"
CONCURRENCY = 1  # P (ARCHITECTURE.md 12.1): one job at a time
HEARTBEAT_SECONDS = 10.0  # Procrastinate's default, well inside the 60-second stall limit


class RelayStopped(RuntimeError):
    """The outbox relay task ended. The worker process stops, so that it restarts."""


async def run(settings: RuntimeSettings, *, install_signal_handlers: bool = True) -> None:
    """Run the worker and the relay until the worker stops (SIGTERM, SIGINT or cancellation).

    Raise `RelayStopped` when the relay task ends first.
    """
    engine = create_runtime_engine(settings)
    connect_args = driver_connect_args(tls_required=settings.tls_required)
    try:
        with app.replace_connector(connector(settings)):
            async with app.open_async():
                # ARCHITECTURE.md 7.2 (R-040): the overdue clean-up once at start-up.
                await field_change.clean_jobs(engine)
                relay = asyncio.create_task(
                    run_relay(engine, app, conninfo(settings), connect_args), name="outbox-relay"
                )
                worker = asyncio.create_task(
                    app.run_worker_async(
                        name=WORKER_NAME,
                        queues=[DEFAULT_QUEUE],
                        concurrency=CONCURRENCY,
                        update_heartbeat_interval=HEARTBEAT_SECONDS,
                        stalled_worker_timeout=stalled.STALL_SECONDS,
                        install_signal_handlers=install_signal_handlers,
                        # Packet 110: the CF-10 job and the reconciliation use this engine.
                        additional_context={field_change.ENGINE: engine},
                    ),
                    name="procrastinate-worker",
                )
                await _supervise(relay, worker)
    finally:
        await engine.dispose()


async def _supervise(relay: asyncio.Task[None], worker: asyncio.Task[None]) -> None:
    """Wait for the first task to end. A relay end stops the worker and raises."""
    try:
        done, _ = await asyncio.wait({relay, worker}, return_when=asyncio.FIRST_COMPLETED)
        if relay in done:
            error = None if relay.cancelled() else relay.exception()
            name = type(error).__name__ if error is not None else "no error"
            logger.error("Outbox relay stopped (%s). The worker stops", name)
            raise RelayStopped("the outbox relay stopped") from error
        await worker  # a worker error reaches the caller
    finally:
        for task in (relay, worker):
            task.cancel()
        await asyncio.gather(relay, worker, return_exceptions=True)
