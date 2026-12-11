"""Make the INFO records of the `pm` loggers reach the output of the deployed command.

Packet 027, round 3, finding 3. `deploy/app/entrypoint.sh` starts `uvicorn --factory`. Uvicorn's
default logging configuration sets INFO and a handler only for the `uvicorn` loggers. The root
logger stays at WARNING with no handler, so the live summary line and the connection records of
`pm.live` were lost.

`install()` sets the `pm` logger to INFO when nothing set its level. It adds one stderr handler
only when neither the `pm` logger nor the root logger has a handler. So it duplicates no record
when a test runner or a logging configuration already handles them, and a second call adds
nothing. Filters on other loggers, for example the handshake filter on `uvicorn.error`, stay.
"""

from __future__ import annotations

import logging

APP_LOGGER = "pm"
FORMAT = "%(levelname)s:     %(name)s - %(message)s"


def install() -> None:
    logger = logging.getLogger(APP_LOGGER)
    if logger.level == logging.NOTSET:
        logger.setLevel(logging.INFO)
    if not logger.handlers and not logging.getLogger().handlers:
        handler = logging.StreamHandler()  # stderr, as Uvicorn's own default handler
        handler.setFormatter(logging.Formatter(FORMAT))
        logger.addHandler(handler)
