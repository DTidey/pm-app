"""Text that a PostgreSQL text column can hold (packets 008 and 012).

PostgreSQL refuses the NUL character in text, and psycopg cannot encode an unpaired surrogate.
Both end a request with a database error (500), so every client string that reaches the database
goes through `storable_text()` first: request schemas through `StorableText`, cursor keys through
`pm.common.pagination.text_key()`.
"""

from __future__ import annotations

from typing import Annotated

from pydantic import AfterValidator


def storable_text(value: str) -> str:
    """Return the value when PostgreSQL can store it. Raise ValueError otherwise."""
    if "\x00" in value:
        raise ValueError("must not contain the NUL character")
    try:
        value.encode("utf-8")
    except UnicodeEncodeError:  # an unpaired surrogate, for example "\ud800"
        raise ValueError("must be valid Unicode text") from None
    return value


# A request string that reaches the database. Pydantic turns the ValueError into a 422.
StorableText = Annotated[str, AfterValidator(storable_text)]
