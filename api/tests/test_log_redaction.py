"""Driver log records during the readiness check -- packet 002-api-web-skeleton (AC5).

psycopg logs the host, port and driver error text (DEBUG on every connection attempt, WARNING
when a cancellation or a rollback fails). During the readiness check these records get a fixed
text. Records outside the check, and records of other loggers, do not change.
"""

from __future__ import annotations

import asyncio
import logging

import pytest

from asgi_client import get
from identity_support import identity_settings
from pm.config import RuntimeSettings
from pm.db.log_redaction import REDACTED_TEXT, RESOLVER_TEXT, install, readiness_check
from pm.main import create_app

MARKER_HOST = "pm-marker-4d9b2.invalid"
USERINFO = "pw-marker-81fa"
URL = f"postgresql+psycopg://marker_user:{USERINFO}@{MARKER_HOST}:5432/marker_db?sslmode=require"
SECRETS = [MARKER_HOST, "pm-marker-4d9b2", USERINFO, "marker_user", "marker_db", URL]


@pytest.fixture(autouse=True)
def _installed() -> None:
    """create_app() installs the hook. Tests that skip create_app install it here."""
    install()


def _texts(record: logging.LogRecord) -> list[str]:
    texts = [record.getMessage(), str(record.args), str(record.msg)]
    if record.exc_info:
        texts.append(repr(record.exc_info[1]))
    return texts


# AC5: no log record of a failed check holds the host, the user, the database, the password
# or the URL, and the fixed message is still logged
async def test_failed_readiness_check_logs_no_connection_details(
    caplog: pytest.LogCaptureFixture,
) -> None:
    caplog.set_level(logging.DEBUG)
    # psycopg sets its own logger to WARNING. An operator who debugs the driver lowers it.
    caplog.set_level(logging.DEBUG, logger="psycopg")
    app = create_app(RuntimeSettings(database_url=URL), identity_settings())
    try:
        status, _body = await get(app, "/readyz")
    finally:
        await app.state.engine.dispose()
    assert status == 503
    for record in caplog.records:
        for text in _texts(record):
            for secret in SECRETS:
                assert secret not in text, (record.name, text)
    health = [r.getMessage() for r in caplog.records if r.name == "pm.health"]
    assert health == ["Database readiness check failed: OperationalError"]
    # psycopg logs every connection attempt at DEBUG. These records exist, with the fixed text.
    driver = [r for r in caplog.records if r.name.startswith("psycopg")]
    assert driver != []
    assert all(r.msg == REDACTED_TEXT for r in driver)


# AC5 adversarial: WARNING and ERROR records of psycopg and of SQLAlchemy child loggers lose
# their text and exception during the check
@pytest.mark.parametrize(
    "logger_name", ["psycopg", "sqlalchemy.pool.impl.AsyncAdaptedQueuePool", "sqlalchemy.engine"]
)
def test_driver_records_redacted_during_check(
    caplog: pytest.LogCaptureFixture, logger_name: str
) -> None:
    caplog.set_level(logging.DEBUG)
    with readiness_check():
        try:
            raise OSError(f"connection to server at {MARKER_HOST} failed")
        except OSError:
            logging.getLogger(logger_name).warning(
                "query cancellation failed: %s", URL, exc_info=True
            )
    (record,) = [r for r in caplog.records if r.name == logger_name]
    assert record.msg == REDACTED_TEXT
    assert record.exc_info is None
    for secret in SECRETS:
        assert all(secret not in text for text in _texts(record))
    assert record.levelno == logging.WARNING


# AC5 adversarial: the hook is narrow. Driver records outside the check and other loggers
# inside the check keep their text, so unrelated errors stay visible
def test_records_outside_scope_unchanged(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.DEBUG)
    logging.getLogger("psycopg").warning("outside the check: %s", "detail-1")
    with readiness_check():
        logging.getLogger("pm.other").error("application error: %s", "detail-2")
        logging.getLogger("psycopgx").error("not a driver logger: %s", "detail-3")
    messages = [r.getMessage() for r in caplog.records]
    assert "outside the check: detail-1" in messages
    assert "application error: detail-2" in messages
    assert "not a driver logger: detail-3" in messages


# AC5 adversarial: the scope ends with the check, also when the check raises
def test_scope_ends_after_error(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.DEBUG)
    with pytest.raises(RuntimeError), readiness_check():
        raise RuntimeError("bug")
    logging.getLogger("psycopg").warning("after the check: %s", "detail-4")
    assert "after the check: detail-4" in [r.getMessage() for r in caplog.records]


# AC5 adversarial: with event-loop debug mode, asyncio logs the host it resolves ("Get address
# info <host>:<port>") from an executor thread. No record of any logger holds connection details.
async def test_loop_debug_mode_logs_no_connection_details(
    caplog: pytest.LogCaptureFixture,
) -> None:
    caplog.set_level(logging.DEBUG)
    caplog.set_level(logging.DEBUG, logger="asyncio")
    caplog.set_level(logging.DEBUG, logger="psycopg")
    loop = asyncio.get_running_loop()
    was_debug = loop.get_debug()
    loop.set_debug(True)
    app = create_app(RuntimeSettings(database_url=URL), identity_settings())
    try:
        status, _body = await get(app, "/readyz")
    finally:
        loop.set_debug(was_debug)
        await app.state.engine.dispose()
    assert status == 503
    for record in caplog.records:
        for text in _texts(record):
            for secret in SECRETS:
                assert secret not in text, (record.name, text)
    # The resolver record exists, with the fixed text, so the test covers the executor thread.
    resolver = [r for r in caplog.records if r.name == "asyncio" and r.msg == RESOLVER_TEXT]
    assert resolver != []


# AC5 adversarial: both asyncio resolver templates lose their text at any time, also the one
# with the resolved addresses
@pytest.mark.parametrize(
    ("template", "args"),
    [
        ("Get address info %s", (f"{MARKER_HOST}:5432, type=<SocketKind.SOCK_STREAM: 1>",)),
        (f"Getting address info {MARKER_HOST}:5432 took 1.000ms: [('10.9.8.7', 5432)]", ()),
    ],
)
def test_asyncio_resolver_records_redacted(
    caplog: pytest.LogCaptureFixture, template: str, args: tuple[str, ...]
) -> None:
    caplog.set_level(logging.DEBUG, logger="asyncio")
    logging.getLogger("asyncio").debug(template, *args)
    (record,) = [r for r in caplog.records if r.name == "asyncio"]
    assert record.msg == RESOLVER_TEXT
    assert all(MARKER_HOST not in text and "10.9.8.7" not in text for text in _texts(record))


# AC5 adversarial: other asyncio records keep their text, inside and outside the check
@pytest.mark.parametrize(
    ("template", "args"),
    [
        ("Task exception was never retrieved: %s", ("detail-5",)),
        ("Executing %s took %.3f seconds", ("<Task detail-6>", 0.2)),
        ("Get addressbook %s", ("detail-7",)),
    ],
)
def test_other_asyncio_records_unchanged(
    caplog: pytest.LogCaptureFixture, template: str, args: tuple[object, ...]
) -> None:
    caplog.set_level(logging.DEBUG, logger="asyncio")
    logging.getLogger("asyncio").warning(template, *args)
    with readiness_check():
        logging.getLogger("asyncio").warning(template, *args)
    messages = [r.getMessage() for r in caplog.records if r.name == "asyncio"]
    assert messages == [template % args, template % args]
