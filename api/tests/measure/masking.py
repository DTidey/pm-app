"""Round 3 (finding 9): no measurement log line shows a password. Standard library only, so the
e2e runner (e2e/run_measure.py) uses it too.

`mask()` replaces the password of every URL in a text with `***`. `install()` masks every log
record of the process, whichever logger writes it, through the log record factory.
"""

from __future__ import annotations

import logging
import re
from typing import Any

PASSWORD_IN_URL = re.compile(r"(\b[a-z][a-z0-9+.-]*://[^:/@\s]*:)[^@\s]*@", re.IGNORECASE)
MASK = "***"


def mask(text: str) -> str:
    return PASSWORD_IN_URL.sub(rf"\g<1>{MASK}@", text)


def install() -> None:
    """Mask the message of every log record that the process creates from now on."""
    previous = logging.getLogRecordFactory()
    if getattr(previous, "masks_passwords", False):
        return

    def factory(*args: Any, **kwargs: Any) -> logging.LogRecord:
        record = previous(*args, **kwargs)
        message = record.getMessage()
        masked = mask(message)
        if masked != message:
            record.msg, record.args = masked, None
        return record

    factory.masks_passwords = True  # type: ignore[attr-defined]
    logging.setLogRecordFactory(factory)
