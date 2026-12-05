"""Helpers for the spike tests: processes, waits, statistics, results and ASGI calls."""

from __future__ import annotations

import asyncio
import json
import os
import random
import signal
import statistics
import subprocess  # nosec B404: starts the spike's own worker and relay processes
import sys
import time
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import psycopg

RESULTS_DIR = Path(os.environ.get("SPIKE_RESULTS_DIR", "/dev/shm/spike0008-results"))


def env_int(name: str, default: int) -> int:
    return int(os.environ.get(name, str(default)))


def env_float(name: str, default: float) -> float:
    return float(os.environ.get(name, str(default)))


def write_result(point: str, data: dict[str, Any]) -> None:
    """Write the measurements of one validation point, and print a summary line."""
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    data = {
        "point": point,
        "recorded_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        **data,
    }
    (RESULTS_DIR / f"{point}.json").write_text(json.dumps(data, indent=2, default=str) + "\n")
    print(f"\nSPIKE RESULT {point}: {json.dumps(data, default=str)}")


def write_module_result(
    point: str, expected: list[str], cases: dict[str, dict[str, Any]], **extra: Any
) -> None:
    """Write the result of a module with several cases. Each case holds a "verdict".

    A case that is absent (for example a test that timed out before it recorded its entry)
    or that failed makes the module result Fail. A Partial case with no failure gives Partial.
    """
    missing = [name for name in expected if name not in cases]
    verdicts = [cases[name]["verdict"] for name in expected if name in cases]
    if missing or "Fail" in verdicts:
        verdict = "Fail"
    elif all(v == "Pass" for v in verdicts):
        verdict = "Pass"
    else:
        verdict = "Partial"
    write_result(
        point, {"result": verdict, "expected": expected, "missing": missing, **extra, **cases}
    )


def percentiles(values: list[float]) -> dict[str, float]:
    """p50, p95, p99 and max, in milliseconds, from values in seconds."""
    if not values:
        return {"count": 0}
    ordered = sorted(values)
    cuts = (
        statistics.quantiles(ordered, n=100, method="inclusive")
        if len(ordered) > 1
        else (ordered * 99)
    )
    return {
        "count": len(ordered),
        "p50_ms": round(cuts[49] * 1000, 2),
        "p95_ms": round(cuts[94] * 1000, 2),
        "p99_ms": round(cuts[98] * 1000, 2),
        "max_ms": round(ordered[-1] * 1000, 2),
    }


async def wait_until(
    check: Callable[[], Awaitable[Any]], timeout: float, interval: float = 0.1
) -> Any:
    """Poll until `check` returns a true value. Fail after `timeout` seconds."""
    deadline = time.monotonic() + timeout
    while True:
        remaining = max(deadline - time.monotonic(), 0.001)
        try:
            # A check that blocks (for example on a stalled database) cannot pass the deadline.
            value = await asyncio.wait_for(check(), timeout=remaining)
        except TimeoutError:
            raise AssertionError(
                f"condition not met within {timeout} s (the check blocked): {check}"
            ) from None
        if value:
            return value
        if time.monotonic() > deadline:
            raise AssertionError(f"condition not met within {timeout} s: {check}")
        await asyncio.sleep(interval)


# Timeouts for the helper connections, so a stalled database fails the test instead of hanging it.
DB_CONNECT_TIMEOUT = env_int("SPIKE_DB_CONNECT_TIMEOUT", 10)
DB_STATEMENT_TIMEOUT_MS = env_int("SPIKE_DB_STATEMENT_TIMEOUT_MS", 60_000)


async def connect(dsn: str, *, autocommit: bool = False) -> psycopg.AsyncConnection[Any]:
    """Open a helper connection with a connect timeout and a statement timeout."""
    return await psycopg.AsyncConnection.connect(
        dsn,
        autocommit=autocommit,
        connect_timeout=DB_CONNECT_TIMEOUT,
        options=f"-c statement_timeout={DB_STATEMENT_TIMEOUT_MS}",
    )


async def scalar(dsn: str, sql: str, params: tuple[Any, ...] = ()) -> Any:
    async with await connect(dsn, autocommit=True) as conn:
        cur = await conn.execute(sql, params)  # type: ignore[arg-type]
        row = await cur.fetchone()
        return None if row is None else row[0]


async def execute(dsn: str, sql: str, params: tuple[Any, ...] = ()) -> None:
    async with await connect(dsn, autocommit=True) as conn:
        await conn.execute(sql, params)  # type: ignore[arg-type]


async def rows(dsn: str, sql: str, params: tuple[Any, ...] = ()) -> list[tuple[Any, ...]]:
    async with await connect(dsn, autocommit=True) as conn:
        cur = await conn.execute(sql, params)  # type: ignore[arg-type]
        return await cur.fetchall()


def descendants(pid: int) -> list[int]:
    """All descendant PIDs of `pid`, from /proc. Only our own process trees are killed."""
    parents: dict[int, list[int]] = {}
    for entry in Path("/proc").iterdir():
        if not entry.name.isdigit():
            continue
        try:
            stat = (entry / "stat").read_text()
        except OSError:
            continue
        ppid = int(stat.rsplit(")", 1)[1].split()[1])
        parents.setdefault(ppid, []).append(int(entry.name))
    found, todo = [], [pid]
    while todo:
        for child in parents.get(todo.pop(), []):
            found.append(child)
            todo.append(child)
    return found


@dataclass
class Proc:
    name: str
    args: list[str]
    env: dict[str, str]
    popen: subprocess.Popen[bytes]
    starts: int = 1
    kills: list[str] = field(default_factory=list)


class Processes:
    """Start, kill and restart the spike's relay and worker processes. Track every PID."""

    def __init__(self, dsn: str, tmp: Path, spike_root: Path) -> None:
        self.dsn = dsn
        self.tmp = tmp
        self.spike_root = spike_root
        self.procs: dict[str, Proc] = {}
        self.crash_log = tmp / "crash.log"

    def _env(self, name: str, extra: dict[str, str]) -> dict[str, str]:
        env = {k: v for k, v in os.environ.items() if not k.startswith(("PM_", "SPIKE_CRASH"))}
        worker_tmp = self.tmp / f"work-{name}"
        worker_tmp.mkdir(exist_ok=True)
        env.update(
            SPIKE_DSN=self.dsn,
            SPIKE_WORKER_NAME=name,
            SPIKE_TMP=str(worker_tmp),
            SPIKE_CRASH_LOG=str(self.crash_log),
            PYTHONPATH=str(self.spike_root),
        )
        env.update(extra)
        return env

    def _spawn(self, name: str, args: list[str], env: dict[str, str]) -> subprocess.Popen[bytes]:
        log = (self.tmp / f"{name}.log").open("ab")
        return subprocess.Popen(  # nosec B603: fixed interpreter and spike module
            [sys.executable, "-m", *args],
            env=env,
            stdout=log,
            stderr=subprocess.STDOUT,
            start_new_session=True,
        )

    def start(self, name: str, args: list[str], **extra: str) -> Proc:
        env = self._env(name, extra)
        proc = Proc(name, args, env, self._spawn(name, args, env))
        self.procs[name] = proc
        return proc

    def worker(self, name: str, queues: str = "default", *flags: str, **extra: str) -> Proc:
        return self.start(
            name, ["spike0008.worker", "--name", name, "--queues", queues, *flags], **extra
        )

    def relay(self, name: str = "relay", **extra: str) -> Proc:
        return self.start(name, ["spike0008.relay"], **extra)

    def alive(self, name: str) -> bool:
        return self.procs[name].popen.poll() is None

    def kill(self, name: str, reason: str = "test") -> None:
        """SIGKILL the process and its descendants (for example a renderer)."""
        proc = self.procs[name]
        tree = [proc.popen.pid, *descendants(proc.popen.pid)]
        for pid in tree:
            try:
                os.kill(pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
        proc.popen.wait(timeout=10)
        proc.kills.append(reason)

    def signal(self, name: str, sig: signal.Signals) -> None:
        os.kill(self.procs[name].popen.pid, sig)

    def stop(self, name: str) -> None:
        """A clean stop: SIGTERM, as Compose sends."""
        proc = self.procs[name]
        if proc.popen.poll() is None:
            proc.popen.send_signal(signal.SIGTERM)
            try:
                proc.popen.wait(timeout=20)
            except subprocess.TimeoutExpired:
                self.kill(name, "stop timeout")

    def restart(self, name: str) -> None:
        proc = self.procs[name]
        if proc.popen.poll() is None:
            self.kill(name, "restart")
        proc.popen = self._spawn(name, proc.args, proc.env)
        proc.starts += 1

    def crashes(self) -> list[str]:
        """The named crash points that fired, from the crash log."""
        if not self.crash_log.exists():
            return []
        return [line.split()[2] for line in self.crash_log.read_text().splitlines()]

    def kill_all(self) -> None:
        for name, proc in self.procs.items():
            if proc.popen.poll() is None:
                try:
                    os.kill(proc.popen.pid, signal.SIGCONT)
                except ProcessLookupError:
                    pass
                self.kill(name, "teardown")


async def asgi(app: Any, method: str, path: str, body: Any = None) -> tuple[int, Any]:
    """Call an ASGI application directly. Return the status and the JSON body."""
    raw = b"" if body is None else json.dumps(body).encode()
    headers = [
        (b"host", b"testserver"),
        (b"content-type", b"application/json"),
        (b"content-length", str(len(raw)).encode()),
    ]
    scope = {
        "type": "http",
        "asgi": {"version": "3.0"},
        "http_version": "1.1",
        "method": method,
        "scheme": "http",
        "path": path,
        "raw_path": path.encode(),
        "query_string": b"",
        "root_path": "",
        "headers": headers,
        "client": ("127.0.0.1", 50000),
        "server": ("testserver", 80),
    }
    sent = False
    messages: list[dict[str, Any]] = []

    async def receive() -> dict[str, Any]:
        nonlocal sent
        if sent:
            await asyncio.sleep(3600)
        sent = True
        return {"type": "http.request", "body": raw, "more_body": False}

    async def send(message: dict[str, Any]) -> None:
        messages.append(message)

    await app(scope, receive, send)
    start = next(m for m in messages if m["type"] == "http.response.start")
    data = b"".join(m.get("body", b"") for m in messages if m["type"] == "http.response.body")
    return int(start["status"]), json.loads(data) if data else None


@dataclass
class Written:
    committed: dict[int, str] = field(default_factory=dict)  # pos -> event id
    rolled_back: list[int] = field(default_factory=list)
    commit_started: dict[int, float] = field(default_factory=dict)  # pos -> time.time()
    lock_waits: list[float] = field(default_factory=list)
    lock_holds: list[float] = field(default_factory=list)


async def write_task_events(
    dsn: str,
    written: Written,
    count: int,
    *,
    writers: int,
    rollback_share: float = 0.0,
    pause: float = 0.0,
    hold: float = 0.0,
    seed: int = 0,
    topic: str = "project-board:1",
) -> None:
    """Concurrent writers append `count` task.changed events in transactions of 1-3 events."""
    from spike0008.outbox import Event, append_and_commit

    rng = random.Random(seed)
    remaining = [count]

    async def one_writer() -> None:
        async with await connect(dsn) as conn:
            while remaining[0] > 0:
                size = min(remaining[0], rng.randint(1, 3))
                remaining[0] -= size
                events = [
                    Event("task.changed", {"task_id": rng.randint(1, 50), "topic": topic})
                    for _ in range(size)
                ]
                rollback = rng.random() < rollback_share
                result = await append_and_commit(
                    conn, events, rollback=rollback, hold=rng.uniform(0, hold)
                )
                written.lock_waits.append(result.lock_wait)
                written.lock_holds.append(result.lock_hold)
                for pos, event in zip(result.positions, events, strict=True):
                    if rollback:
                        written.rolled_back.append(pos)
                    else:
                        written.committed[pos] = str(event.id)
                        written.commit_started[pos] = result.commit_started
                if pause:
                    await asyncio.sleep(rng.uniform(0, pause))

    await asyncio.gather(*(one_writer() for _ in range(writers)))


async def diagnostics(dsn: str) -> dict[str, Any]:
    """Database state for a failure message: cursors, job states and sessions."""
    return {
        "cursors": await rows(dsn, "SELECT consumer, last_pos FROM outbox_relay_progress"),
        "max_pos": await scalar(dsn, "SELECT max(pos) FROM outbox"),
        "jobs": await rows(
            dsn,
            "SELECT task_name, status::text, count(*) FROM procrastinate_jobs"
            " GROUP BY 1, 2 ORDER BY 1, 2",
        ),
        "workers": await rows(dsn, "SELECT id, now() - last_heartbeat FROM procrastinate_workers"),
        "sessions": await rows(
            dsn,
            "SELECT pid, state, wait_event_type, wait_event,"
            " left(query, 80) FROM pg_stat_activity"
            " WHERE datname = current_database()"
            " AND pid <> pg_backend_pid()",
        ),
    }


async def request_export(
    dsn: str, user_id: int, *, mode: str = "ok", seconds: list[float] | None = None
) -> int:
    """The export request transaction: `export_job` and its outbox event, committed together."""
    from spike0008.outbox import Event, append_and_commit

    async with await connect(dsn) as conn:
        cur = await conn.execute(
            "INSERT INTO export_job (user_id, request_revision, render_mode, render_seconds)"
            " SELECT %s, value, %s, %s FROM disclosure_revision RETURNING id",
            (user_id, mode, [float(s) for s in seconds or [0.2]]),
        )
        row = await cur.fetchone()
        assert row is not None
        payload = {"export_id": row[0], "topic": f"user:{user_id}"}
        await append_and_commit(conn, [Event("export.requested", payload)])
        return int(row[0])


async def export_state(dsn: str, export_id: int) -> tuple[str, int, str | None]:
    found = await rows(
        dsn, "SELECT state, attempt, error FROM export_job WHERE id = %s", (export_id,)
    )
    return found[0]  # type: ignore[return-value]


async def add_users(dsn: str, *user_ids: int) -> None:
    async with await connect(dsn, autocommit=True) as conn:
        for user_id in user_ids:
            await conn.execute("INSERT INTO spike_user (id) VALUES (%s)", (user_id,))
            await conn.execute(
                "INSERT INTO access_grant VALUES (%s, 1), (%s, 2)", (user_id, user_id)
            )
