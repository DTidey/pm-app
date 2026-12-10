"""Keep the query string out of Uvicorn's WebSocket handshake log records (round 2, finding 3).

`--no-access-log` turns off the HTTP access log only. Each Uvicorn WebSocket protocol also logs the
handshake through the `uvicorn.error` logger at INFO, as `'%s - "WebSocket %s" [accepted]'`,
`'... 403'` or `'... %d'`. The second argument is the path with the query string (OPS-04,
SES-01 item 10). The filter cuts that argument at the first `?`.

Uvicorn configures logging before it calls the application factory, and `dictConfig` keeps the
filters of a logger, so the filter that `create_app()` installs stays in place.
"""

from __future__ import annotations

import logging

HANDSHAKE_LOGGER = "uvicorn.error"
HANDSHAKE_TEMPLATE = '"WebSocket %s"'


class HandshakeQueryFilter(logging.Filter):
    """Drop the query string from the path argument of a WebSocket handshake record."""

    def filter(self, record: logging.LogRecord) -> bool:
        if not isinstance(record.msg, str) or HANDSHAKE_TEMPLATE not in record.msg:
            return True
        args = record.args
        if isinstance(args, tuple) and len(args) >= 2 and isinstance(args[1], str):
            record.args = (args[0], args[1].split("?", 1)[0], *args[2:])
        return True


def install() -> None:
    """Add the filter once, however often the application factory runs."""
    logger = logging.getLogger(HANDSHAKE_LOGGER)
    if not any(isinstance(existing, HandshakeQueryFilter) for existing in logger.filters):
        logger.addFilter(HandshakeQueryFilter())
