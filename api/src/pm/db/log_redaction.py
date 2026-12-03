"""Remove connection details from driver log records during the readiness check.

psycopg logs the host, the port and the driver error text: at DEBUG for every connection
attempt, and at WARNING when a cancellation or a rollback fails. SQLAlchemy can log the
connection repr. During the readiness check, records of the `psycopg` and `sqlalchemy` loggers
and their child loggers get a fixed text. A log-record factory, not a logger filter, does this:
a filter on a parent logger does not run for records of child loggers such as
`sqlalchemy.pool.impl.AsyncAdaptedQueuePool`.

In event-loop debug mode, asyncio logs every host that it resolves, and the resolved addresses,
from an executor thread. The context variable does not reach that thread. These resolver records
therefore get a fixed text at any time, selected by their message template. Other asyncio
records do not change.
"""

from __future__ import annotations

import logging
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from typing import Any

DRIVER_LOGGERS = ("psycopg", "sqlalchemy")
REDACTED_TEXT = "Database driver record during the readiness check (connection details removed)"
RESOLVER_TEXT = "asyncio address resolution record (host and addresses removed)"
# The two templates of asyncio's BaseEventLoop._getaddrinfo_debug. The second is an f-string, so
# the host and the resolved addresses are already in the message.
RESOLVER_TEMPLATES = ("Get address info ", "Getting address info ")

_in_readiness_check: ContextVar[bool] = ContextVar("pm_in_readiness_check", default=False)


def _is_driver_logger(name: str) -> bool:
    return any(name == prefix or name.startswith(f"{prefix}.") for prefix in DRIVER_LOGGERS)


def _is_resolver_record(record: logging.LogRecord) -> bool:
    return (
        record.name == "asyncio"
        and isinstance(record.msg, str)
        and record.msg.startswith(RESOLVER_TEMPLATES)
    )


def _clear(record: logging.LogRecord, text: str) -> None:
    # Keep the logger name and the level, so the record still shows that something happened.
    record.msg = text
    record.args = None
    record.exc_info = None
    record.exc_text = None
    record.stack_info = None


def _redacting(previous: Callable[..., logging.LogRecord]) -> Callable[..., logging.LogRecord]:
    def factory(*args: Any, **kwargs: Any) -> logging.LogRecord:
        record = previous(*args, **kwargs)
        if _is_resolver_record(record):
            _clear(record, RESOLVER_TEXT)
        elif _in_readiness_check.get() and _is_driver_logger(record.name):
            _clear(record, REDACTED_TEXT)
        return record

    factory.pm_redacting = True  # type: ignore[attr-defined]
    return factory


def install() -> None:
    """Install the factory once. It chains the factory that is already set."""
    current = logging.getLogRecordFactory()
    if not getattr(current, "pm_redacting", False):
        logging.setLogRecordFactory(_redacting(current))


@contextmanager
def readiness_check() -> Iterator[None]:
    """Mark the current task as running the readiness check."""
    token = _in_readiness_check.set(True)
    try:
        yield
    finally:
        _in_readiness_check.reset(token)
