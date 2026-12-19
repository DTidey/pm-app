"""Operator commands: `python -m pm.operator <command>` (the image entry point calls this).

  admin-bootstrap --issuer ISSUER --subject SUBJECT   create or restore an administrator (AC-16)
  sessions-purge                                      delete every session (SES-01 item 9)
  notifications-purge                                 delete notifications older than 90 days
                                                      (NT-03), the same run as the API timer
  dev-seed                                            development only: synthetic user roles,
                                                      the access fixture and the demo fixture
  fixture-scale [--seed N] [--reference-time ISO] [--divisor N]
                                                      load the FIX-02 scale profile into an
                                                      empty database (packet 046)

Exit status: 0 done, 1 refused (or, for notifications-purge, a database failure), 2 invalid input
or settings.
"""

from __future__ import annotations

import argparse
import asyncio
import getpass
import logging
import sys
from collections.abc import Sequence

from pydantic import ValidationError
from sqlalchemy.exc import SQLAlchemyError

from pm.auth.bootstrap import BootstrapOutcome
from pm.auth.sessions import purge_sessions
from pm.config import Environment, OperatorSettings
from pm.modules.notifications.purge import purge_notifications
from pm.operator.access_change import admin_bootstrap, dev_seed
from pm.operator.database import operator_engine
from pm.operator.dev_seed import is_dex_issuer
from pm.operator.scale.command import add_arguments, run_fixture_scale

EXIT_OK = 0
EXIT_REFUSED = 1
EXIT_INVALID = 2


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="pm-operator")
    commands = parser.add_subparsers(dest="command", required=True)
    bootstrap = commands.add_parser("admin-bootstrap", help="create or restore an administrator")
    bootstrap.add_argument("--issuer", required=True)
    bootstrap.add_argument("--subject", required=True)
    commands.add_parser("sessions-purge", help="delete every session")
    commands.add_parser(
        "notifications-purge", help="delete notifications older than 90 days (NT-03)"
    )
    commands.add_parser(
        "dev-seed",
        help="development only: roles of the synthetic Dex users, access and demo fixtures",
    )
    scale = commands.add_parser(
        "fixture-scale", help="load the FIX-02 scale profile into an empty database"
    )
    add_arguments(scale)
    return parser


def _operator_account(settings: OperatorSettings) -> str:
    if settings.operator_account:
        return settings.operator_account
    try:
        return getpass.getuser()
    except OSError:
        return "unknown"


async def _bootstrap(settings: OperatorSettings, issuer: str, subject: str) -> int:
    # Section 2.7, rule 3: only the configured issuer. Exact match, no normalisation.
    if issuer != settings.oidc_issuer:
        print("admin-bootstrap: the issuer is not the configured PM_OIDC_ISSUER.", file=sys.stderr)
        return EXIT_INVALID
    if not subject:
        print("admin-bootstrap: the subject is empty.", file=sys.stderr)
        return EXIT_INVALID
    engine = operator_engine(settings)
    try:
        async with engine.begin() as connection:
            outcome = await admin_bootstrap(
                connection, issuer, subject, _operator_account(settings)
            )
    finally:
        await engine.dispose()
    print(f"admin-bootstrap: {outcome.value}")
    return EXIT_REFUSED if outcome is BootstrapOutcome.REFUSED_SUSPENDED else EXIT_OK


async def _purge(settings: OperatorSettings) -> int:
    engine = operator_engine(settings)
    try:
        async with engine.begin() as connection:
            sessions, requests = await purge_sessions(connection)
    finally:
        await engine.dispose()
    print(f"sessions-purge: deleted {sessions} sessions and {requests} login requests")
    return EXIT_OK


async def _purge_notifications(settings: OperatorSettings) -> int:
    """Packet 031 (DEC-45.17): a manual run of the hourly notification purge.

    Round 3 (OPS-04): a database or network failure prints the error class only. Its text can
    hold driver diagnostics, so it never reaches the output."""
    engine = operator_engine(settings)
    try:
        async with engine.begin() as connection:
            count, events = await purge_notifications(connection)
    except (SQLAlchemyError, OSError) as error:
        print(f"notifications-purge: failed ({type(error).__name__})", file=sys.stderr)
        return EXIT_REFUSED
    finally:
        await engine.dispose()
    print(f"notifications-purge: deleted {count} notifications, published {events} inbox events")
    return EXIT_OK


async def _dev_seed(settings: OperatorSettings) -> int:
    # Packet 015: the Dex issuer of any port of the dev profile (PM_DEV_HTTPS_PORT). Packet 066
    # (DEC-51): also the Dex issuer of the configured public origin.
    issuer = settings.oidc_issuer
    dex_issuer = is_dex_issuer(issuer, settings.dev_public_origin)
    if settings.environment is not Environment.DEVELOPMENT or not dex_issuer:
        print("dev-seed: needs PM_ENVIRONMENT=development and the Dex issuer.", file=sys.stderr)
        return EXIT_REFUSED
    engine = operator_engine(settings)
    try:
        async with engine.begin() as connection:
            results = await dev_seed(connection, issuer, _operator_account(settings))
    finally:
        await engine.dispose()
    for username, result in results.items():
        print(f"dev-seed: {username}: {result}")
    return EXIT_OK


def main(argv: Sequence[str] | None = None) -> int:
    arguments = _parser().parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s [%(name)s] %(message)s")
    try:
        settings = OperatorSettings()
    except ValidationError as exc:
        # hide_input_in_errors: the text names the variables, never their values.
        print(f"{arguments.command}: invalid settings\n{exc}", file=sys.stderr)
        return EXIT_INVALID
    if arguments.command == "admin-bootstrap":
        return asyncio.run(_bootstrap(settings, arguments.issuer, arguments.subject))
    if arguments.command == "sessions-purge":
        return asyncio.run(_purge(settings))
    if arguments.command == "notifications-purge":
        return asyncio.run(_purge_notifications(settings))
    if arguments.command == "fixture-scale":
        return asyncio.run(run_fixture_scale(settings, arguments))
    return asyncio.run(_dev_seed(settings))


if __name__ == "__main__":
    sys.exit(main())
