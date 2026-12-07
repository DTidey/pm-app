"""The paging outcome of a changed column (KX-04 paging guarantees), packet 017."""

from __future__ import annotations


class ColumnChangedError(Exception):
    """The loaded range or the total of the column changed since the cursor. The answer is 409,
    and the client reloads the loaded range of the column."""

    def __init__(self) -> None:
        super().__init__("column_changed")
