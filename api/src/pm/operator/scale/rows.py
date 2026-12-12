"""The generated rows: one `TableRows` for each table, in foreign key order."""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from typing import Any

Row = tuple[Any, ...]


@dataclass
class TableRows:
    """The rows of one table. Each row has one value for each column, in column order."""

    name: str
    columns: tuple[str, ...]
    rows: list[Row] = field(default_factory=list)


@dataclass(frozen=True)
class WorkloadAccount:
    """One of the 30 AT-32 accounts, with the counts that the generator expects (FIX-03)."""

    number: int
    subject: str
    role: str
    visible_projects: int
    readable_tasks: int


@dataclass(frozen=True)
class ScaleData:
    tables: tuple[TableRows, ...]
    largest_project: uuid.UUID
    workload: tuple[WorkloadAccount, ...]

    def table(self, name: str) -> TableRows:
        (found,) = [table for table in self.tables if table.name == name]
        return found

    def counts(self) -> dict[str, int]:
        return {table.name: len(table.rows) for table in self.tables}
