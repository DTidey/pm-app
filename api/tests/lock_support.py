"""A lock recorder on real PostgreSQL for the DEC-29.4 lock-order tests -- packet 035 (N-002).

After each statement of a watched engine, a second connection (the container superuser) asks
PostgreSQL which row locks the backend of that statement holds now (`pgrowlocks`), with their
modes. A row lock that is new, or stronger than before, is a lock of that statement. The column
and outbox locks are `pg_advisory_xact_lock(key)` statements, so their keys come from the bound
parameters. Implicit locks count too: an UPDATE locks its row, a foreign key check takes
FOR KEY SHARE on the referenced row.

A row that the transaction inserted itself is invisible to the second connection, so its locks
are not recorded. No other transaction can see that row, so none can wait for it.

The DEC-29.4 steps: 1 `disclosure_revision`, 2 project rows, 3 board columns, 4 task rows,
5 other rows, 6 the outbox lock (ARCHITECTURE.md 4.5).
"""

from __future__ import annotations

import re
import uuid
from collections.abc import Iterator, Sequence
from contextlib import contextmanager
from dataclasses import dataclass, field
from typing import Any

from sqlalchemy import Engine, event, text
from sqlalchemy.ext.asyncio import AsyncEngine

from pm.live.outbox import OUTBOX_LOCK_KEY

# One lock that a statement takes: its step, its table and its key (row ID or advisory key).
# Packet 038 used this shape first, in test_operator_access.py.
Lock = tuple[float, str, Any]  # packet 086: step 2.5 for value write definitions

# pgrowlocks modes. An UPDATE that changes no key column holds "No Key Update" on the old row.
STRENGTH = {
    "For Key Share": 1,
    "For Share": 2,
    "For No Key Update": 3,
    "No Key Update": 3,
    "For Update": 4,
    "Update": 4,
}
ROW_STEPS = {"disclosure_revision": 1, "project": 2, "task": 4}
COLUMN_STEP, OTHER_STEP, OUTBOX_STEP = 3, 5, 6
# Packet 086 (ARCHITECTURE.md 4.5, P, DEC-52.16): a custom field value write locks the named
# `field_definition` rows FOR SHARE between steps 2 and 3. A definition write (packet 084) locks
# its row FOR NO KEY UPDATE as an other row (step 5), after the advisory lock of its set.
DEFINITION_SHARE_STEP = 2.5
# Packet 110 (ARCHITECTURE.md 4.5, P, DEC-52.16): the CF-10 job locks its `field_definition` row
# FOR UPDATE at the same step, then its `field_change` row FOR UPDATE for the fencing check,
# before the task rows of step 4.
CHANGE_STEP = 2.75


def _step(table: str, mode: str) -> float:
    if table == "field_definition" and mode in {"For Share", "For Update"}:
        return DEFINITION_SHARE_STEP
    if table == "field_change":
        return CHANGE_STEP
    return ROW_STEPS.get(table, OTHER_STEP)


ADVISORY = "advisory"
EXCLUSIVE = "exclusive"
# The only form of a multi-row lock with a fixed ascending ID order: the top-level ORDER BY
# holds the ID alone, ascending, right before the FOR clause at the end of the statement.
_ASCENDING_ID = (
    r'ORDER BY "?{table}"?\.id(?: ASC)?'
    r" FOR (?:NO KEY UPDATE|UPDATE|KEY SHARE|SHARE)(?: OF [\w\", ]+)?$"
)


def assert_lock_order(locks: list[Lock]) -> None:
    """DEC-29.4: the steps only go forward. Inside one step and one table, the keys only go up
    (uuid.UUID orders like the PostgreSQL uuid type). Moved here from test_operator_access.py."""
    steps = [step for step, _table, _key in locks]
    assert steps == sorted(steps), locks
    for step, table in {(step, table) for step, table, _key in locks}:
        keys = [key for s, t, key in locks if (s, t) == (step, table)]
        assert keys == sorted(keys), (step, table, keys)


@dataclass(frozen=True)
class RecordedLock:
    step: float  # packet 086: 2.5 for the definition rows of a value write
    table: str
    key: Any
    mode: str


@dataclass
class Transaction:
    """The locks of one transaction of the watched engine, in the order that it took them."""

    pid: int
    locks: list[RecordedLock] = field(default_factory=list)
    # (table, key, old mode, new mode): a row that the transaction locked again, stronger.
    upgrades: list[tuple[str, Any, str, str]] = field(default_factory=list)
    # Statements whose own lock order PostgreSQL does not fix (see `_order_inside()`).
    unordered: list[str] = field(default_factory=list)
    end: str | None = None  # "commit" or "rollback"
    held: dict[tuple[str, Any], str] = field(default_factory=dict)

    def order(self) -> list[Lock]:
        return [(lock.step, lock.table, lock.key) for lock in self.locks]

    def records(self) -> list[tuple[float, str, Any, str]]:
        """The locks in order with their first mode (round 3, Codex finding 4)."""
        return [(lock.step, lock.table, lock.key, lock.mode) for lock in self.locks]

    def keys(self, step: int, table: str) -> list[Any]:
        return [lock.key for lock in self.locks if (lock.step, lock.table) == (step, table)]


def assert_dec_29_4(transaction: Transaction) -> None:
    """The whole DEC-29.4 check of one transaction: the order, no upgrade, and no statement that
    locks several rows (or steps) in an order that PostgreSQL does not fix."""
    assert_lock_order(transaction.order())
    assert transaction.upgrades == [], transaction.upgrades
    assert transaction.unordered == [], transaction.unordered


def _key(table: str, value: str) -> Any:
    if table == "disclosure_revision":
        return "row"  # the one row
    try:
        return uuid.UUID(value)
    except ValueError:
        return value  # a composite primary key, as text


def _lock_query(observer: Engine) -> str:
    """One query over every table of the schema: the rows that one backend holds locked now."""
    with observer.connect() as connection:
        rows = connection.execute(
            text(
                "SELECT quote_ident(c.relname), c.relname,"
                " array_agg('r.' || quote_ident(a.attname) ORDER BY k.n)"
                " FROM pg_class c JOIN pg_namespace s ON s.oid = c.relnamespace"
                " JOIN pg_index i ON i.indrelid = c.oid AND i.indisprimary"
                " CROSS JOIN LATERAL unnest(i.indkey) WITH ORDINALITY AS k(attnum, n)"
                " JOIN pg_attribute a ON a.attrelid = c.oid AND a.attnum = k.attnum"
                " WHERE s.nspname = 'public' AND c.relkind = 'r'"
                " AND c.relname <> 'alembic_version' GROUP BY c.relname ORDER BY c.relname"
            )
        ).all()
    parts = []
    for quoted, name, columns in rows:
        key = columns[0] if len(columns) == 1 else f"row({', '.join(columns)})"
        parts.append(
            f"SELECT '{name}' AS tbl, ({key})::text AS key, u.mode"  # nosec B608
            f" FROM pgrowlocks('public.{quoted}') p"
            f" JOIN public.{quoted} r ON r.ctid = p.locked_row"
            " CROSS JOIN LATERAL unnest(p.modes, p.pids) AS u(mode, pid)"
            " WHERE u.pid = :pid"
        )
    return " UNION ALL ".join(parts)


class LockRecorder:
    """Records the locks of every transaction of the watched async engines, statement by
    statement. Needs the `pgrowlocks` extension (the `lock_recorder` fixture creates it)."""

    def __init__(self, observer: Engine) -> None:
        self.observer = observer
        self.transactions: list[Transaction] = []
        self._query = text(_lock_query(observer))
        self._current: dict[int, Transaction] = {}

    @staticmethod
    def _pid(conn: Any) -> int:
        return int(conn.connection.driver_connection.info.backend_pid)

    def _begin(self, conn: Any) -> None:
        transaction = Transaction(self._pid(conn))
        self._current[transaction.pid] = transaction
        self.transactions.append(transaction)

    def _end(self, conn: Any, how: str) -> None:
        transaction = self._current.pop(self._pid(conn), None)
        if transaction is not None:
            transaction.end = how

    def _after(self, conn: Any, _cursor: Any, statement: str, parameters: Any, *_: Any) -> None:
        transaction = self._current.get(self._pid(conn))
        if transaction is None:
            return
        sql = " ".join(statement.split())
        if "pg_advisory_xact_lock" in sql:
            self._advisory(transaction, parameters)
            return
        with self.observer.connect() as observer:
            rows = observer.execute(self._query, {"pid": transaction.pid}).all()
        self._rows(transaction, sql, rows)

    def _advisory(self, transaction: Transaction, parameters: Any) -> None:
        values = parameters.values() if isinstance(parameters, dict) else parameters
        for key in values:
            step = OUTBOX_STEP if key == OUTBOX_LOCK_KEY else COLUMN_STEP
            if (ADVISORY, key) not in transaction.held:
                transaction.held[(ADVISORY, key)] = EXCLUSIVE
                transaction.locks.append(RecordedLock(step, ADVISORY, key, EXCLUSIVE))

    def _rows(self, transaction: Transaction, sql: str, rows: Sequence[Any]) -> None:
        now: dict[tuple[str, Any], str] = {}
        for table, value, mode in rows:
            row = (table, _key(table, value))
            if row not in now or STRENGTH[mode] > STRENGTH[now[row]]:
                now[row] = mode
        new: list[RecordedLock] = []
        for (table, key), mode in now.items():
            old = transaction.held.get((table, key))
            if old is not None and STRENGTH[mode] <= STRENGTH[old]:
                continue
            if old is not None:
                transaction.upgrades.append((table, key, old, mode))
            transaction.held[(table, key)] = mode
            new.append(RecordedLock(_step(table, mode), table, key, mode))
        transaction.locks.extend(_order_inside(transaction, sql, new))

    def attach(self, engine: AsyncEngine) -> None:
        sync = engine.sync_engine
        event.listen(sync, "begin", self._begin)
        event.listen(sync, "after_cursor_execute", self._after)
        event.listen(sync, "commit", self._commit)
        event.listen(sync, "rollback", self._rollback)

    def detach(self, engine: AsyncEngine) -> None:
        sync = engine.sync_engine
        event.remove(sync, "begin", self._begin)
        event.remove(sync, "after_cursor_execute", self._after)
        event.remove(sync, "commit", self._commit)
        event.remove(sync, "rollback", self._rollback)

    def _commit(self, conn: Any) -> None:
        self._end(conn, "commit")

    def _rollback(self, conn: Any) -> None:
        self._end(conn, "rollback")

    def writes(self) -> list[Transaction]:
        """The protected write transactions: the ones whose first lock is step 1."""
        return [t for t in self.transactions if t.locks and t.locks[0].step == 1]

    def clear(self) -> None:
        self.transactions.clear()


def _order_inside(
    transaction: Transaction, sql: str, new: list[RecordedLock]
) -> list[RecordedLock]:
    """The new locks of one statement in the order that PostgreSQL took them.

    A SELECT ... FOR statement locks its rows in the order of its top-level ORDER BY. So only a
    statement that ends with `ORDER BY <table>.id [ASC] FOR ...` locks in ascending ID order
    (round 2, Codex finding 2). DESC, another leading key and a sort inside a subquery do not
    count. Any other statement that newly locks two rows of one table, or rows at two steps
    (foreign key checks run in constraint order), has an order that the recorder cannot see.
    It is reported, and the sort below only makes the record stable.
    """
    tables = {lock.table for lock in new}
    steps = {lock.step for lock in new}
    for table in tables:
        count = sum(1 for lock in new if lock.table == table)
        ordered = _ASCENDING_ID.format(table=re.escape(table))
        if count > 1 and re.search(ordered, sql) is None:
            transaction.unordered.append(f"{count} {table} rows: {sql}")
    if len(steps) > 1:
        transaction.unordered.append(f"steps {sorted(steps)}: {sql}")
    return sorted(new, key=lambda lock: (lock.step, lock.table, str(lock.key)))


@contextmanager
def recording(observer: Engine, *engines: AsyncEngine) -> Iterator[LockRecorder]:
    """Record the locks of these engines while the block runs."""
    recorder = LockRecorder(observer)
    for engine in engines:
        recorder.attach(engine)
    try:
        yield recorder
    finally:
        for engine in engines:
            recorder.detach(engine)
