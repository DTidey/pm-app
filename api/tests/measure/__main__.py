"""The API measurement of packet 033: `python -m measure live [options]`.

Run it with `make measure-live`. It needs PYTHONPATH=api/src:api/tests. Neither `make test` nor
CI runs it. Without `--database-url` it starts a PostgreSQL 17.12 test container with TLS and
loads FIX-02. With `--database-url` it uses the runtime URL of a throwaway database that is at
the Alembic head and holds the `fixture-scale` data. It refuses `pm_app_dev` (AC14).
"""

from __future__ import annotations

import argparse
import asyncio
import contextlib
import datetime
import json
import logging
import sys
import tempfile
import time
from collections.abc import Iterator
from dataclasses import replace
from pathlib import Path
from typing import Any

from sqlalchemy import text

import fake_issuer
from identity_support import identity_settings
from live_support import serve
from measure import database, masking, phases, probes
from measure.stats import NOT_MEASURED, Summary
from measure.workload import Account, Driver
from pm.auth.tokens import session_token_hash
from pm.config import RuntimeSettings
from pm.main import create_app
from pm.operator.scale.load import Refused

WARM_UP_SECONDS = 10.0
LIMIT_CHECK_CLIENTS = 4


def arguments(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="python -m measure", description=__doc__.splitlines()[0])
    commands = parser.add_subparsers(dest="command", required=True)
    live = commands.add_parser("live", help="the live workload test (R-038, DEC-37.10, DEC-37.15)")
    live.add_argument("--database-url", help="runtime URL of a prepared throwaway database")
    live.add_argument("--environment", default="given database", help="text for the record")
    live.add_argument("--steady", type=float, default=120.0, help="seconds of the steady phase")
    live.add_argument("--slow", type=float, default=60.0, help="seconds of the slow-client phase")
    live.add_argument("--burst", type=float, default=30.0, help="seconds of the burst phase")
    live.add_argument("--slow-clients", type=int, default=10)
    live.add_argument("--burst-connections", type=int, default=100)
    live.add_argument("--seed", type=int, default=46)
    live.add_argument("--out", type=Path, default=None, help="the JSON result file")
    return parser.parse_args(argv)


@contextlib.contextmanager
def target(options: argparse.Namespace) -> Iterator[database.Target]:
    if options.database_url:
        database.check_target(options.database_url)
        yield database.Target(options.database_url, options.environment)
        return
    with database.test_container(options.seed) as container:
        yield container


async def round_trip(app: Any) -> Summary:
    """The time of `SELECT 1` on the runtime pool: the floor under every lock wait sample."""
    values = []
    async with app.state.engine.connect() as connection:
        for _ in range(50):
            started = time.monotonic()
            await connection.execute(text("SELECT 1"))
            values.append((time.monotonic() - started) * 1000)
    return Summary.of(values)


async def accounts_and_tokens(
    app: Any, fixture: database.Fixture, options: argparse.Namespace
) -> dict[str, Any]:
    engine = app.state.engine
    subjects = database.workload_subjects()
    tokens = await database.new_sessions(engine, [fixture.users[s] for s in subjects])
    accounts = [Account(s, s < "fix02-user-0056", t) for s, t in zip(subjects, tokens, strict=True)]
    (admin,) = await database.new_sessions(
        engine, [fixture.users[database.administrator_subject()]]
    )
    contributors = [fixture.users[a.subject] for a in accounts if a.contributor]
    extra = max(0, options.burst_connections - len(accounts))
    burst = await database.new_sessions(
        engine, [contributors[i % len(contributors)] for i in range(extra)]
    )
    limit = await database.new_sessions(engine, contributors[:LIMIT_CHECK_CLIENTS])
    return {"accounts": accounts, "admin": admin, "burst": burst, "limit": limit}


async def measure(url: str, options: argparse.Namespace) -> dict[str, Any]:
    app = create_app(RuntimeSettings(database_url=url), identity_settings())
    logging.getLogger("pm").setLevel(logging.WARNING)  # one line for each connection otherwise
    try:
        fixture = await database.read_fixture(app.state.engine)
        made = await accounts_and_tokens(app, fixture, options)
        floor = await round_trip(app)
        with probes.installed() as samples:
            async with app.router.lifespan_context(app), serve(app) as live_url:
                driver = Driver(phases.AsgiTransport(app), fake_issuer.ORIGIN, options.seed)
                ctx = phases.Context(app, live_url, fake_issuer.ORIGIN, fixture, driver, samples)
                ctx.closures = probes.keep_closures(app.state.live_registry.stats)
                result = await run_phases(ctx, made, options)
        result["select_1_round_trip"] = floor.as_dict()
        return result
    finally:
        await app.state.engine.dispose()


async def run_phases(
    ctx: phases.Context, made: dict[str, Any], options: argparse.Namespace
) -> dict[str, Any]:
    accounts: list[Account] = made["accounts"]
    topics = await phases.board_topics(ctx, accounts)
    accounts = [replace(a, home=home(mine)) for a, mine in zip(accounts, topics, strict=True)]
    readers = [
        a.token
        for a, mine in zip(accounts, topics, strict=True)
        if mine and mine[0].endswith(str(ctx.fixture.largest_project))
    ]
    memberships = await phases.spare_memberships(ctx)
    opened = await phases.open_all(ctx, [a.token for a in accounts], topics)
    tasks = [asyncio.create_task(ctx.driver.run(accounts))]
    tasks.append(asyncio.create_task(phases.access_changes(ctx, made["admin"], memberships)))
    await phases.hold(WARM_UP_SECONDS)
    steady = phases.Window(
        "steady",
        time.monotonic(),
        notes={"live_connections": sum(1 for o in opened if o is not None)},
    )
    await phases.hold(options.steady)
    steady.end = time.monotonic()
    slow = phases.Window("slow", time.monotonic())
    slow_tokens = (
        [readers[i % len(readers)] for i in range(options.slow_clients)] if readers else []
    )
    slow.notes = await phases.slow_phase(ctx, await fresh(ctx, slow_tokens), options.slow)
    slow.end = time.monotonic()
    stall = phases.Window("stall", time.monotonic())
    if readers:
        (stalled,) = await fresh(ctx, readers[:1])
        bounds = await phases.stall_phase(ctx, stalled, made["admin"], memberships[-1])
        stall.notes = {"bounds": bounds}
    stall.end = time.monotonic()
    burst = phases.Window("burst", time.monotonic())
    burst.notes = await burst_phase(ctx, accounts, topics, made, options)
    burst.end = time.monotonic()
    windows = [steady, slow, stall, burst]
    ctx.driver.stop.set()
    await asyncio.gather(*tasks)
    await phases.close_all(ctx)
    return {
        "fixture": {
            "largest_project": str(ctx.fixture.largest_project),
            "largest_board_readers": len(readers),
        },
        "spare_memberships": len(memberships),
        "phases": [phases.summarise(ctx, window) for window in windows],
        "all_statuses": {str(k): v for k, v in sorted(ctx.driver.log.statuses().items())},
        "closures_whole_run": dict(ctx.closures.all()),
        "view_reloads": ctx.reloads,
        # Round 4 (finding 4): every workload account must take part
        "workload_absent": ctx.driver.absent(accounts),
        "workload_refused_me": ctx.driver.refused,
        "subscribe_errors": ctx.open_errors,
    }


def home(topics: list[str]) -> str | None:
    boards = [t.partition(":")[2] for t in topics if t.startswith("project-board:")]
    return boards[0] if boards else None


async def fresh(ctx: phases.Context, tokens: list[str]) -> list[str]:
    """Each slow client gets its own new session of the same account, so the connection limit
    of a session (10) never closes a workload connection."""
    if not tokens:
        return []
    async with ctx.app.state.engine.connect() as connection:
        rows = await connection.execute(
            text("SELECT user_id FROM session WHERE token_hash = ANY(:h)"),
            {"h": [session_token_hash(t) for t in tokens]},
        )
        users = {row.user_id for row in rows}
    ordered = sorted(users)
    return await database.new_sessions(
        ctx.app.state.engine, [ordered[i % len(ordered)] for i in range(len(tokens))]
    )


async def burst_phase(
    ctx: phases.Context,
    accounts: list[Account],
    topics: list[list[str]],
    made: dict[str, Any],
    options: argparse.Namespace,
) -> dict[str, Any]:
    started = time.monotonic()
    await phases.close_all(ctx)
    tokens = [a.token for a in accounts] + list(made["burst"])
    # A burst connection uses a session of a Contributor, so it gets that Contributor's topics.
    contributor_topics = [mine for a, mine in zip(accounts, topics, strict=True) if a.contributor]
    all_topics = topics + [
        contributor_topics[i % len(contributor_topics)] for i in range(len(made["burst"]))
    ]
    times = await phases.open_all(ctx, tokens, all_topics)
    # Round 3 (finding 4): a viewer has no topic, so its open has no `subscribed` to wait for.
    # Its connection is part of the burst load, but not of the timings or the count.
    counted = with_topics(times, all_topics)
    reconnected = [t * 1000 for t in counted if t is not None]
    limits = await phases.limit_checks(ctx, made["limit"])
    await phases.hold(max(0.0, options.burst - (time.monotonic() - started)))
    return {
        "burst_connections": len(counted),
        "connections_without_topic": len(tokens) - len(counted),
        "reconnected": len(reconnected),
        "reconnect_to_subscribed": Summary.of(reconnected).as_dict(),
        "limit_checks": limits,
    }


def with_topics(times: list[float | None], topics: list[list[str]]) -> list[float | None]:
    """Round 3 (finding 4): the open times of the connections that subscribe to a topic. A
    connection with no topic (a Portfolio viewer) waits for no `subscribed`."""
    return [t for t, mine in zip(times, topics, strict=True) if mine]


def problems(result: dict[str, Any]) -> list[str]:
    """What makes the run fail: an unmeasured phase, a refused subscription, a 503, or a
    hand-off bound that did not apply (a fault to report, not to hide)."""
    found = []
    for phase in result["phases"]:
        if phase["outbox_review_trigger"] == NOT_MEASURED:
            found.append(f"{phase['phase']}: no outbox lock wait was measured")
        if "503" in phase["statuses"]:
            found.append(f"{phase['phase']}: {phase['statuses']['503']} writes got 503")
        bounds = phase.get("bounds")
        if phase["phase"] == "stall" and not (bounds and bounds["all_bounds_applied"]):
            found.append(f"stall: a hand-off bound did not apply: {bounds}")
        if phase.get("reconnected", 0) < phase.get("burst_connections", 0):
            found.append(
                f"burst: {phase['reconnected']} of {phase['burst_connections']} reconnected"
            )
        limits = phase.get("limit_checks")
        if limits is not None and not limits["all_expected"]:
            found.append(f"{phase['phase']}: a limit close had another code: {limits['results']}")
    unavailable = result.get("closures_whole_run", {}).get("unavailable", 0)
    if unavailable:
        found.append(f"{unavailable} connections closed as unavailable (the access check failed)")
    if result.get("workload_absent"):
        found.append(f"workload accounts that did not take part: {result['workload_absent']}")
    if result["subscribe_errors"]:
        found.append(f"{result['subscribe_errors']} subscriptions got error")
    return found


def text_report(result: dict[str, Any]) -> str:
    lines = [
        f"environment: {result['environment']}",
        f"SELECT 1 round trip: {result['select_1_round_trip']}",
        f"view reloads: {result['view_reloads']}, subscribe errors: {result['subscribe_errors']}",
    ]
    for phase in result["phases"]:
        write = phase["write_response"]
        verdict = "pass" if phase["write_response_pass"] else "fail"
        lines.append(
            f"[{phase['phase']}] {phase['seconds']} s, requests {phase['requests']},"
            f" statuses {phase['statuses']}"
        )
        lines.append(
            f"  outbox lock wait: {phase['outbox_lock_wait']}"
            f" (review trigger: {phase['outbox_review_trigger']})"
            f" failed attempts: {phase['failed_attempts']}"
        )
        lines.append(f"  write response: {write} ({verdict} against 1000 ms)")
        lines.append(
            f"  access change: lock {phase['access_change_lock_wait']}"
            f" request {phase['access_change_request']}"
            f" statuses {phase['access_change_statuses']}"
        )
        lines.append(f"  event frames received: {phase['event_frames']}")
        extra = {k: v for k, v in phase.items() if k in NOTE_KEYS}
        if extra:
            lines.append(f"  {extra}")
    return "\n".join(lines)


NOTE_KEYS = {
    "live_connections",
    "slow_clients",
    "closed_by_server",
    "closures",
    "observed",
    "bounds",
    "burst_connections",
    "reconnected",
    "reconnect_to_subscribed",
    "limit_checks",
}


def main(argv: list[str] | None = None) -> int:
    masking.install()  # round 3 (finding 9): no log line shows a password
    options = arguments(argv)
    started = datetime.datetime.now(datetime.UTC)
    try:
        with target(options) as chosen:
            result = asyncio.run(measure(chosen.runtime_url, options))
            result["environment"] = chosen.environment
    except Refused as refusal:
        print(masking.mask(f"measure: refused: {refusal}"), file=sys.stderr)
        return 1
    result["started_at"] = started.isoformat(timespec="seconds")
    result["parameters"] = {
        k: v for k, v in vars(options).items() if k not in {"database_url", "out"}
    }
    out = (
        options.out or Path(tempfile.gettempdir()) / f"pm-measure-live-{started:%Y%m%dT%H%M%S}.json"
    )
    result["problems"] = problems(result)
    out.write_text(masking.mask(json.dumps(result, indent=2, default=str)), "utf-8")
    print(masking.mask(text_report(result)))
    print(f"live closures of the whole run: {result['closures_whole_run']}")
    print(f"result: {out}")
    found = problems(result)
    for problem in found:
        print(masking.mask(f"measure: FAILED: {problem}"), file=sys.stderr)
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
