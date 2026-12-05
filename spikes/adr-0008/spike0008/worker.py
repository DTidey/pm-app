"""Worker process: the start-up catch-up, then a Procrastinate worker.

Usage: python -m spike0008.worker --name w1 --queues default [--no-catch-up]
SPIKE_DSN holds the database URL. SPIKE_HEARTBEAT is the heartbeat interval in seconds.
"""

from __future__ import annotations

import argparse
import asyncio
import logging
import os

from spike0008 import jobs


async def main(args: argparse.Namespace) -> None:
    dsn = os.environ["SPIKE_DSN"]
    os.environ["SPIKE_WORKER_NAME"] = args.name
    if not args.no_catch_up:
        await jobs.startup_catch_up(dsn)
    app = jobs.use_dsn(dsn)
    async with app.open_async():
        await app.run_worker_async(
            name=args.name,
            queues=args.queues.split(","),
            concurrency=1,
            update_heartbeat_interval=float(os.environ.get("SPIKE_HEARTBEAT", "0.5")),
            stalled_worker_timeout=jobs.STALL_SECONDS,
            fetch_job_polling_interval=0.5,
            install_signal_handlers=True,
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--name", required=True)
    parser.add_argument("--queues", default="default")
    parser.add_argument("--no-catch-up", action="store_true")
    logging.basicConfig(level=os.environ.get("SPIKE_LOG_LEVEL", "WARNING"))
    asyncio.run(main(parser.parse_args()))
