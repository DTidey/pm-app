"""The `fixture-scale` operator command (packet 046): refuse, generate, load and report."""

from __future__ import annotations

import argparse
import datetime
import sys
import time

import psycopg
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncEngine

from pm.config import Environment, OperatorSettings
from pm.operator.database import operator_engine, target_database_names
from pm.operator.scale import profile as p
from pm.operator.scale.generate import digest, generate
from pm.operator.scale.load import (
    Refused,
    prepare_load,
    refuse_dev_database,
    write_scale_fixture,
)
from pm.operator.scale.rows import ScaleData

PREFIX = "fixture-scale:"
EXIT_OK, EXIT_REFUSED = 0, 1
ISOLATION_LEVEL = "READ COMMITTED"


def seed_argument(value: str) -> int:
    if not (value.isascii() and value.isdecimal()):
        raise argparse.ArgumentTypeError("the seed must be a non-negative integer")
    return int(value)


def reference_argument(value: str) -> datetime.datetime:
    try:
        moment = datetime.datetime.fromisoformat(value)
    except ValueError as error:
        raise argparse.ArgumentTypeError("the reference time must be ISO 8601") from error
    if moment.tzinfo is None:
        raise argparse.ArgumentTypeError("the reference time needs a time zone")
    return moment.astimezone(datetime.UTC)


def divisor_argument(value: str) -> p.ScaleProfile:
    try:
        return p.ScaleProfile(int(value))
    except ValueError as error:
        raise argparse.ArgumentTypeError(str(error)) from error


def start_of_day() -> datetime.datetime:
    """The default reference time: the start of the current UTC day."""
    now = datetime.datetime.now(datetime.UTC)
    return now.replace(hour=0, minute=0, second=0, microsecond=0)


def add_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--seed", type=seed_argument, default=p.DEFAULT_SEED)
    parser.add_argument("--reference-time", type=reference_argument, default=None)
    parser.add_argument("--divisor", type=divisor_argument, default=p.FULL)


async def _load(
    engine: AsyncEngine,
    seed: int,
    reference: datetime.datetime,
    issuer: str,
    profile: p.ScaleProfile,
) -> tuple[str, ScaleData]:
    async with engine.connect() as connection:
        # Round 4: explicit, so a server default (default_transaction_isolation) cannot change
        # it. The checks and the locks assume the PostgreSQL default that dev-seed relies on.
        await connection.execution_options(isolation_level=ISOLATION_LEVEL)
        async with connection.begin():
            revision = await prepare_load(connection)
            data = generate(seed, reference, issuer, profile)
            await write_scale_fixture(connection, data)
    return revision, data


def _report(
    revision: str,
    seed: int,
    reference: datetime.datetime,
    profile: p.ScaleProfile,
    data: ScaleData,
    seconds: float,
) -> None:
    print(
        f"{PREFIX} generator {p.GENERATOR_VERSION}, schema {revision}, seed {seed},"
        f" divisor {profile.divisor}, reference time {reference.isoformat()}"
    )
    for name, count in data.counts().items():
        print(f"{PREFIX} {name} {count}")
    print(f"{PREFIX} largest board {data.largest_project} {profile.largest_board} tasks")
    print(f"{PREFIX} digest {digest(data)}")
    print(f"{PREFIX} loaded in {seconds:.1f} s")
    for account in data.workload:
        print(
            f"{PREFIX} workload {account.subject} {account.role}"
            f" projects={account.visible_projects} tasks={account.readable_tasks}"
        )


async def run_fixture_scale(settings: OperatorSettings, arguments: argparse.Namespace) -> int:
    reference = arguments.reference_time or start_of_day()
    try:
        if settings.environment is Environment.PRODUCTION:
            raise Refused("PM_ENVIRONMENT is production (FIX-03)")
        refuse_dev_database(target_database_names(settings))
    except Refused as refusal:
        print(f"{PREFIX} refused: {refusal}", file=sys.stderr)
        return EXIT_REFUSED
    engine = operator_engine(settings)
    started = time.monotonic()
    try:
        revision, data = await _load(
            engine, arguments.seed, reference, settings.oidc_issuer, arguments.divisor
        )
    except Refused as refusal:
        print(f"{PREFIX} refused: {refusal}", file=sys.stderr)
        return EXIT_REFUSED
    except (SQLAlchemyError, psycopg.Error, OSError) as error:
        # OPS-04: the error text can hold driver diagnostics, so only its class is printed.
        print(f"{PREFIX} failed ({type(error).__name__})", file=sys.stderr)
        return EXIT_REFUSED
    finally:
        await engine.dispose()
    seconds = time.monotonic() - started
    _report(revision, arguments.seed, reference, arguments.divisor, data, seconds)
    return EXIT_OK
