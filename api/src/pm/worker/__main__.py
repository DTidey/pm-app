"""Worker entry point: `python -m pm.worker` (the `worker` command of the image, packet 104)."""

from __future__ import annotations

import asyncio
import logging

from pm.common import app_logging
from pm.config import RuntimeSettings
from pm.worker.runner import run


def main() -> None:
    settings = RuntimeSettings()  # the PM_ variables of the API, checked before any connection
    # WARNING for the libraries: Procrastinate logs every job at INFO. The `pm` loggers log INFO.
    logging.basicConfig(level=logging.WARNING, format=app_logging.FORMAT)
    app_logging.install()
    asyncio.run(run(settings))


if __name__ == "__main__":
    main()
