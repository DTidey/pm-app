"""AT-130 measurement runner -- packet 033 (`make measure-at130`).

It starts a throwaway e2e stack with the functions and the isolation rules of e2e/run_e2e.py,
loads the FIX-02 profile (`fixture-scale`, packet 046) instead of `dev-seed`, gives the 30
workload accounts new sessions, runs the AT-32 workload (api/tests/measure/workload.py) from this
host, and runs the Playwright project `at130` (e2e/tests/measure/at130.spec.ts) for browsers A and
B. Packet 126 adds a team board phase and a two-board phase (DEC-55.6). It computes the AT-130
numbers with api/tests/measure/stats.py, keeps the result in
e2e/test-results/<run id>/, and removes everything else that it created.

Never part of `make test`, `make e2e-dev` or CI. The database is the run's own PostgreSQL 17 test
container, never `pm_app_dev`.
"""

from __future__ import annotations

import argparse
import asyncio
import concurrent.futures
import hashlib
import http.client
import itertools
import json
import math
import os
import re
import secrets
import signal
import socket
import ssl
import subprocess  # nosec B404 - fixed argument lists, no shell
import sys
import threading
import urllib.parse
from collections import Counter
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import run_e2e as harness

sys.path.insert(0, str(harness.ROOT / "api" / "tests"))
from measure import masking, stats, target, workload  # noqa: E402 - after the measure path

# Round 3 (finding 9): every line of the runner log masks the password of a URL.
_harness_log = harness.log
harness.log = lambda message: _harness_log(masking.mask(message))

# The measurement needs sessions that stay valid for the whole run: 30 minutes of idle time
# instead of the 60 seconds of the AT-108 expiry case. Only this runner changes it.
harness.SESSION_IDLE_SECONDS = 1800
SUBJECT = re.compile(r"fix02-user-[0-9]{4}")
CONTRIBUTORS = [f"fix02-user-{n:04d}" for n in range(6, 26)]
VIEWERS = [f"fix02-user-{n:04d}" for n in range(56, 66)]
SESSION_HOURS = 8
KINDS = ("move", "reorder", "edit", "team-move", "team-reorder", "two-board-move")
PACKET_033_KINDS = ("move", "reorder", "edit")
MEASURE_TIMEOUT = 3600
LARGEST = re.compile(r"^fixture-scale: largest board ([0-9a-f-]{36}) ", re.M)
SAMPLE = re.compile(r"^(PM-MEASURE(?:-SAVED|-REFUSED|-PLAN|-FAILED-STEP)?) (\{.*\})$")
SKIPPED = re.compile(r"^\s*\d+ skipped\b", re.M)
# The plan of at130.spec.ts (BOARD_PLAN, TASK_PLAN): (kind, mode, changes at PM_E2E_CHANGES=100)
PLAN = (
    ("move", "normal", 60),
    ("reorder", "normal", 30),
    ("move", "reconnect", 5),
    ("move", "delayed-request", 3),
    ("move", "delayed-response", 2),
    ("edit", "normal", 90),
    ("edit", "reconnect", 5),
    ("edit", "delayed-request", 3),
    ("edit", "delayed-response", 2),
    # Packet 126: TEAM_PLAN and TWO_BOARD_PLAN
    ("team-move", "normal", 60),
    ("team-reorder", "normal", 30),
    ("team-move", "reconnect", 5),
    ("team-move", "delayed-request", 3),
    ("team-move", "delayed-response", 2),
    ("two-board-move", "normal", 90),
    ("two-board-move", "reconnect", 5),
    ("two-board-move", "delayed-request", 3),
    ("two-board-move", "delayed-response", 2),
)
RESERVED_CARDS = 120  # the first To Do cards of the largest board: 70 moves need room
# Packet 126: To Do cards of the largest board on the measured team board. 70 team moves and 100
# two-board moves take one card each. The rest is room for the reorders.
RESERVED_TEAM_CARDS = 200
TEAM_PAGES = 5  # column pages of 200 cards at most, for the team cards
# Finding 4: the fields of a per-change row. No token, cookie or CSRF value is one of them.
ROW_FIELDS = (
    "key", "kind", "mode", "start", "ack", "paint", "interval_ms", "save_ms", "frame",
    "closed", "resubscribed", "in_reconnect_window",
)  # fmt: skip
SUMMARY_LINE = re.compile(r"outbox_lock_waits=(\d+) outbox_lock_wait_max_ms=([0-9.]+)")


def session_hash(token: str) -> str:
    """The `session.token_hash` of a token, as pm.auth.tokens.session_token_hash() computes it."""
    return hashlib.sha256(b"pm-session:" + token.encode("utf-8")).hexdigest()


def sessions_sql(tokens: Mapping[str, str], *, superuser: bool = True) -> str:
    """One new session for each workload account. The tokens never appear: only their hashes.
    Only a superuser can stop the server log of a failed statement, so an external database
    (the runtime role, round 4) runs without that line."""
    lines = ["SET log_min_error_statement = panic;"] if superuser else []
    for subject, token in tokens.items():
        if not SUBJECT.fullmatch(subject):
            raise harness.E2EError(f"refused account subject {subject!r}")
        lines.append(
            "INSERT INTO session (id, token_hash, user_id, authenticated_at,"
            " last_user_activity_at, absolute_expires_at)"
            f" SELECT gen_random_uuid(), decode('{session_hash(token)}', 'hex'), id, now(), now(),"
            f" now() + interval '{SESSION_HOURS} hours' FROM \"user\""
            f" WHERE okta_subject = '{subject}' AND NOT suspended;"
        )
    return "\n".join(lines) + "\n"


def largest_board(report: str) -> str:
    match = LARGEST.search(report)
    if match is None:
        raise harness.E2EError("fixture-scale printed no largest board")
    return match.group(1)


@dataclass(frozen=True)
class HttpsTransport:
    """The workload transport: HTTPS to the run's proxy on 127.0.0.1 with SNI pm.localhost and
    the full certificate check against the throwaway CA, as run_e2e.https_status() does."""

    port: int
    ca_file: Path

    def _context(self) -> ssl.SSLContext:
        context = ssl.create_default_context(cafile=str(self.ca_file))
        context.minimum_version = ssl.TLSVersion.TLSv1_2
        return context

    def _send(
        self, method: str, path: str, token: str, headers: dict[str, str], body: bytes | None
    ) -> workload.Response:
        context = self._context()
        connection = http.client.HTTPSConnection(harness.HOST, self.port, timeout=30)
        try:
            sock = socket.create_connection(("127.0.0.1", self.port), timeout=30)
            connection.sock = context.wrap_socket(sock, server_hostname=harness.HOST)
            sent = {**headers, "cookie": f"__Host-session={token}"}
            connection.request(method, path, body=body, headers=sent)
            response = connection.getresponse()
            data = response.read()
            return workload.Response(response.status, dict(response.getheaders()), data)
        finally:
            connection.close()

    async def send(
        self,
        method: str,
        path: str,
        token: str,
        *,
        headers: dict[str, str],
        body: bytes | None = None,
    ) -> workload.Response:
        return await asyncio.to_thread(self._send, method, path, token, headers, body)


class WorkloadThread:
    """The AT-32 workload in its own thread and event loop, until stop()."""

    def __init__(self, driver: workload.Driver, accounts: list[workload.Account]) -> None:
        self.driver, self.accounts = driver, accounts
        self.loop: asyncio.AbstractEventLoop | None = None
        self.ready = threading.Event()
        self.thread = threading.Thread(target=self._main, name="at32-workload", daemon=True)

    def _main(self) -> None:
        async def body() -> None:
            self.loop = asyncio.get_running_loop()
            self.loop.set_default_executor(concurrent.futures.ThreadPoolExecutor(40))
            self.ready.set()
            await self.driver.run(self.accounts)

        asyncio.run(body())

    def start(self) -> None:
        self.thread.start()
        self.ready.wait(30)

    def stop(self) -> None:
        if self.loop is not None:
            self.loop.call_soon_threadsafe(self.driver.stop.set)
        self.thread.join(60)


def reserved_cards(transport: HttpsTransport, token: str, board: str) -> list[str]:
    """Finding 1: the first RESERVED_CARDS cards of the To Do column of the largest board, as
    the board shows them. Only browser A changes them. The workload never writes them."""

    async def read() -> list[str]:
        me = await transport.send("GET", "/api/v1/me", token, headers=dict(workload.MARKER))
        headers = {workload.CSRF_HEADER: str(me.json()["csrf_token"]), **workload.MARKER}
        path = f"/api/v1/projects/{board}/board/columns/todo?limit={RESERVED_CARDS}"
        page = await transport.send("GET", path, token, headers=headers)
        if page.status != 200:
            raise harness.E2EError(f"the To Do column of the largest board answered {page.status}")
        return [str(item["id"]) for item in page.json()["items"]]

    return asyncio.run(read())


def board_readers(transport: HttpsTransport, tokens: Mapping[str, str], board: str) -> list[str]:
    """The workload Contributors that read the largest board (packet 046: at least two)."""

    async def probe(subject: str) -> bool:
        token = tokens[subject]
        me = await transport.send("GET", "/api/v1/me", token, headers=dict(workload.MARKER))
        if me.status != 200:
            return False
        headers = {workload.CSRF_HEADER: str(me.json()["csrf_token"]), **workload.MARKER}
        path = f"/api/v1/projects/{board}/board?limit=1"
        return (await transport.send("GET", path, token, headers=headers)).status == 200

    async def every() -> list[str]:
        found = await asyncio.gather(*(probe(subject) for subject in CONTRIBUTORS))
        return [s for s, ok in zip(CONTRIBUTORS, found, strict=True) if ok]

    return asyncio.run(every())


# ---- packet 126: the team board ----


async def _headers(transport: HttpsTransport, token: str) -> dict[str, str]:
    me = await transport.send("GET", "/api/v1/me", token, headers=dict(workload.MARKER))
    if me.status != 200:
        raise harness.E2EError(f"GET /api/v1/me answered {me.status}")
    return {workload.CSRF_HEADER: str(me.json()["csrf_token"]), **workload.MARKER}


async def _read(transport: HttpsTransport, token: str, path: str) -> Any:
    page = await transport.send("GET", path, token, headers=await _headers(transport, token))
    if page.status != 200:
        raise harness.E2EError(f"{path.split('?')[0]} answered {page.status}")
    return page.json()


def team_boards(
    transport: HttpsTransport, tokens: Mapping[str, str], subjects: Sequence[str]
) -> dict[str, set[str]]:
    """The team boards that each account opens (AC-18: Contributor members)."""

    async def every() -> list[Any]:
        return await asyncio.gather(
            *(_read(transport, tokens[s], "/api/v1/team-boards") for s in subjects)
        )

    found = asyncio.run(every())
    return {s: {str(t["id"]) for t in f["items"]} for s, f in zip(subjects, found, strict=True)}


def pick_pair(
    readers: Sequence[str], boards: Mapping[str, set[str]]
) -> tuple[str, str, list[str]] | None:
    """The first pair of readers, in reader order, that opens a common team board, and those
    team boards. A team board drop and a team board reorder of A need the team board (packet
    044), and the page of B needs it too. The first two readers stay A and B when they share one."""
    for a, b in itertools.combinations(readers, 2):
        shared = sorted(boards[a] & boards[b])
        if shared:
            return a, b, shared
    return None


def pick_team(todo_counts: Mapping[str, int]) -> str | None:
    """The team board with the most To Do cards of the largest board. A tie takes the lower ID."""
    if not todo_counts or max(todo_counts.values()) == 0:
        return None
    return min(todo_counts, key=lambda team: (-todo_counts[team], team))


def team_todo_path(team: str, board: str, limit: int, cursor: str | None = None) -> str:
    path = f"/api/v1/teams/{team}/board/columns/todo?project={board}&limit={limit}"
    return path if cursor is None else f"{path}&cursor={urllib.parse.quote(cursor, safe='')}"


def team_todo_counts(
    transport: HttpsTransport, token: str, teams: Sequence[str], board: str
) -> dict[str, int]:
    async def every() -> list[Any]:
        paths = [team_todo_path(team, board, 1) for team in teams]
        return await asyncio.gather(*(_read(transport, token, path) for path in paths))

    return {t: int(page["total"]) for t, page in zip(teams, asyncio.run(every()), strict=True)}


def team_cards(
    transport: HttpsTransport, token: str, team: str, board: str, exclude: set[str]
) -> list[str]:
    """The first RESERVED_TEAM_CARDS To Do cards of the largest board on the team board, in team
    board order, without the reserved project board cards. Only browser A changes them."""

    async def read() -> list[str]:
        found: list[str] = []
        cursor: str | None = None
        for _ in range(TEAM_PAGES):
            page = await _read(transport, token, team_todo_path(team, board, 200, cursor))
            found += [str(i["id"]) for i in page["items"] if str(i["id"]) not in exclude]
            cursor = page["next_cursor"]
            if len(found) >= RESERVED_TEAM_CARDS or cursor is None:
                break
        return found[:RESERVED_TEAM_CARDS]

    return asyncio.run(read())


def team_board_totals(transport: HttpsTransport, token: str, team: str) -> dict[str, int]:
    """The column totals of the team board as browser B reads it (the board size of the run)."""
    board = asyncio.run(_read(transport, token, f"/api/v1/teams/{team}/board?limit=1"))
    return {str(column["status"]): int(column["total"]) for column in board["columns"]}


@dataclass(frozen=True)
class TeamSetup:
    a: str
    b: str
    team: str
    reserved: list[str]
    totals: dict[str, int]
    largest_board_todo: int


def team_setup(
    transport: HttpsTransport,
    tokens: Mapping[str, str],
    readers: Sequence[str],
    board: str,
    reserved: Sequence[str],
) -> TeamSetup:
    """Browsers A and B, the measured team board and its reserved cards. Refuse a run without a
    team board that holds enough cards: the sample would miss its team board changes."""
    pair = pick_pair(readers, team_boards(transport, tokens, readers))
    if pair is None:
        raise harness.E2EError("no two readers of the largest board open a common team board")
    a, b, shared = pair
    counts = team_todo_counts(transport, tokens[a], shared, board)
    team = pick_team(counts)
    if team is None:
        raise harness.E2EError("no common team board shows To Do cards of the largest board")
    cards = team_cards(transport, tokens[a], team, board, set(reserved))
    if len(cards) < RESERVED_TEAM_CARDS:
        raise harness.E2EError(f"only {len(cards)} team board cards to reserve on team {team}")
    totals = team_board_totals(transport, tokens[b], team)
    return TeamSetup(a, b, team, cards, totals, counts[team])


# ---- results ----


def parse_output(lines: Sequence[str]) -> dict[str, list[dict[str, Any]]]:
    found: dict[str, list[dict[str, Any]]] = {"PM-MEASURE": [], "PM-MEASURE-SAVED": []}
    found |= {"PM-MEASURE-REFUSED": [], "PM-MEASURE-PLAN": [], "PM-MEASURE-FAILED-STEP": []}
    for line in lines:
        match = SAMPLE.match(line.strip())
        if match:
            found[match.group(1)].append(json.loads(match.group(2)))
    return found


def expected_plan(changes: int) -> dict[str, int]:
    """The counts that at130.spec.ts plans: max(1, Math.round(count * changes / 100))."""
    scale = changes / 100
    return {f"{kind} {mode}": max(1, math.floor(n * scale + 0.5)) for kind, mode, n in PLAN}


def in_reconnect_window(sample: Mapping[str, Any]) -> bool:
    """Finding 2: A saved after the socket of B closed and before the new `subscribed`."""
    closed, reopened = sample.get("closed"), sample.get("resubscribed")
    if closed is None or reopened is None:
        return False
    return bool(closed <= sample["start"] and sample["ack"] <= reopened)


def rows(samples: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    """Finding 4: one row for each change, with the ROW_FIELDS only (AT-130.14)."""
    found = []
    for sample in samples:
        interval = stats.live_interval(sample["ack"], sample["paint"])
        row = {name: sample.get(name) for name in ROW_FIELDS}
        row["interval_ms"] = None if math.isinf(interval) else round(interval, 1)
        row["save_ms"] = round(sample["ack"] - sample["start"], 1)
        row["in_reconnect_window"] = (
            in_reconnect_window(sample) if sample["mode"] == "reconnect" else None
        )
        found.append(row)
    return found


def validate(
    output: Mapping[str, list[dict[str, Any]]], changes: int, status: int, text: str
) -> list[str]:
    """Finding 3: every reason to refuse a verdict. An empty list means a complete sample."""
    problems = []
    samples = output["PM-MEASURE"]
    if status != 0:
        problems.append(f"Playwright exited with status {status}")
    if SKIPPED.search(text):
        problems.append("Playwright skipped the measurement")
    if not samples:
        problems.append("the sample is empty")
    for step in output["PM-MEASURE-FAILED-STEP"]:
        problems.append(f"A could not save a {step['kind']} {step['mode']} change")
    planned = output["PM-MEASURE-PLAN"]
    expected = expected_plan(changes)
    if planned != [expected]:
        problems.append(f"the plan {planned} is not the expected plan {expected}")
    counted = Counter(f"{s['kind']} {s['mode']}" for s in samples)
    for name, count in expected.items():
        if counted.get(name, 0) != count:
            problems.append(
                f"{name}: {counted.get(name, 0)} changes in the sample, {count} planned"
            )
    problems += _one_to_one(output)
    early = [s for s in samples if s["mode"] == "delayed-response"]
    if any(s["paint"] is None or s["paint"] >= s["ack"] for s in early):
        problems.append("a delayed-response change did not paint before its acknowledgement")
    outside = [s["key"] for s in samples if s["mode"] == "reconnect" and not in_reconnect_window(s)]
    if outside:
        problems.append(f"reconnect changes saved outside the reconnect window: {outside}")
    return problems


def _one_to_one(output: Mapping[str, list[dict[str, Any]]]) -> list[str]:
    saved = [s["key"] for s in output["PM-MEASURE-SAVED"]]
    measured = [s["key"] for s in output["PM-MEASURE"]]
    problems = []
    if len(set(saved)) != len(saved) or len(set(measured)) != len(measured):
        problems.append("a change key appears twice")
    missing = stats.sample_complete(saved, measured)
    extra = stats.sample_complete(measured, saved)
    if missing:
        problems.append(f"saved changes without a sample entry: {missing}")
    if extra:
        problems.append(f"sample entries without a saved change: {extra}")
    return problems


def verdict(summary: dict[str, Any], problems: Sequence[str]) -> dict[str, Any]:
    """Round 3 (finding 3): an invalid sample has no verdict. `pass` is None, never True."""
    if problems:
        summary["live_interval"]["pass"] = None
        summary["save_time"]["pass"] = None
    return summary


def exit_status(result: Mapping[str, Any]) -> int:
    """0 only for a valid sample that meets both thresholds. 1 for an invalid sample, a live
    interval over one second, or a save time over one second."""
    if result["problems"]:
        return 1
    passed = result["live_interval"]["pass"] and result["save_time"]["pass"]
    return 0 if passed else 1


def summarise(output: Mapping[str, list[dict[str, Any]]]) -> dict[str, Any]:
    """The AT-130 numbers. The p95 threshold applies once, to the whole sample (AT-130.1)."""
    samples = output["PM-MEASURE"]
    intervals = {s["key"]: stats.live_interval(s["ack"], s["paint"]) for s in samples}

    def series(select: Any) -> dict[str, Any]:
        return stats.Summary.of([intervals[s["key"]] for s in samples if select(s)]).as_dict()

    whole = stats.Summary.of(list(intervals.values()))
    saves = stats.Summary.of([s["ack"] - s["start"] for s in samples])
    frames = [s for s in samples if s["frame"] is not None and s["paint"] is not None]
    reconnects = [s for s in samples if s["mode"] == "reconnect"]
    return {
        "live_interval": {
            "whole_sample": whole.as_dict(),
            "pass": whole.passes(stats.LIVE_THRESHOLD_MS),
            "by_kind": {k: series(lambda s, k=k: s["kind"] == k) for k in KINDS},
            "by_mode": {
                m: series(lambda s, m=m: s["mode"] == m)
                for m in ("normal", "reconnect", "delayed-request", "delayed-response")
            },
            "without_reconnects": series(lambda s: s["mode"] != "reconnect"),
            # Packet 126: the kinds of the packet 033 sample, to compare with earlier runs.
            "packet_033_kinds": series(lambda s: s["kind"] in PACKET_033_KINDS),
            "zero_ms": sum(1 for s in samples if s["paint"] is not None and s["paint"] < s["ack"]),
        },
        "reconnect_window": {
            "planned": len(reconnects),
            "inside": sum(1 for s in reconnects if in_reconnect_window(s)),
        },
        "save_time": {**saves.as_dict(), "pass": saves.passes(stats.WRITE_THRESHOLD_MS)},
        # The delayed-request saves wait 750 ms on purpose (AT-130.10), so this series leaves
        # them out. It is the save time of the network path as it is.
        "save_time_without_injected_delays": stats.Summary.of(
            [s["ack"] - s["start"] for s in samples if not s["mode"].startswith("delayed")]
        ).as_dict(),
        "completeness": {
            "saved": len(output["PM-MEASURE-SAVED"]),
            "in_sample": len(samples),
            "missing": stats.sample_complete(
                [s["key"] for s in output["PM-MEASURE-SAVED"]], [s["key"] for s in samples]
            ),
            "refused_writes": len(output["PM-MEASURE-REFUSED"]),
        },
        "diagnostics_only": {
            "ack_to_first_frame_ms": stats.Summary.of(
                [max(0.0, s["frame"] - s["ack"]) for s in frames]
            ).as_dict(),
            "first_frame_to_paint_ms": stats.Summary.of(
                [max(0.0, s["paint"] - s["frame"]) for s in frames]
            ).as_dict(),
        },
        "changes": rows(samples),
    }


def log_kinds(output: Mapping[str, list[dict[str, Any]]]) -> None:
    """Packet 126: one summary line for each kind of change (AT-130.11, AT-130.13)."""
    samples = output["PM-MEASURE"]
    for kind in KINDS:
        values = [stats.live_interval(s["ack"], s["paint"]) for s in samples if s["kind"] == kind]
        harness.log(f"kind {kind}: {stats.Summary.of(values).text()}")


def server_lock_waits(stack_log: str) -> dict[str, Any]:
    """The `Live summary` lines of the API (packet 027): count and maximum of each minute."""
    found = [(int(n), float(ms)) for n, ms in SUMMARY_LINE.findall(stack_log)]
    return {
        "summary_lines": len(found),
        "outbox_lock_waits": sum(n for n, _ in found),
        "max_ms": max((ms for _, ms in found), default=None),
    }


def workload_problems(driver: workload.Driver, accounts: list[workload.Account]) -> list[str]:
    """Round 4 (finding 4): every workload account must take part, else the sample is invalid."""
    absent = driver.absent(accounts)
    if not absent:
        return []
    return [f"workload accounts that did not take part: {absent} (failed /me: {driver.refused})"]


def workload_summary(driver: workload.Driver) -> dict[str, Any]:
    log = driver.log
    return {
        "refused_me": dict(driver.refused),
        "requests": len(log.requests),
        "writes": sum(1 for r in log.requests if r.write),
        "statuses": {str(k): v for k, v in sorted(log.statuses().items())},
        "write_response": stats.Summary.of(log.write_times()).as_dict(),
        "seconds": round(log.requests[-1].started - log.requests[0].started, 1)
        if log.requests
        else 0,
    }


# ---- round 4 (finding 7): a prepared throwaway database ----


@dataclass(frozen=True)
class External:
    """The runtime role URL of a throwaway database that is at the Alembic head and holds the
    `fixture-scale` data, and the absolute host path of its root certificate. The URL passes the
    guard of `measure.target`, the same rule as `python -m measure live`."""

    url: str
    ca: Path


def external_from(url: str | None, ca: str | None) -> External | None:
    """None without a URL. Raise E2EError, before any Docker step, for a refused URL."""
    if url is None:
        return None
    reason = target.refusal(url)
    if reason is not None:
        raise harness.E2EError(f"refused: {reason}")
    if ca is not None and target.has_control_character(ca):
        raise harness.E2EError("refused: --database-ca holds a control character")
    if ca is None or not Path(ca).is_absolute() or not Path(ca).is_file():
        raise harness.E2EError("refused: --database-ca must be the absolute path of a CA file")
    return External(url, Path(ca))


def libpq_url(url: str) -> str:
    return re.sub(r"^postgresql\+psycopg://", "postgresql://", url)


PSQL_SCRIPT = 'psql "$PM_PSQL_URL" -v ON_ERROR_STOP=1 -At'


def psql_command(run: harness.Run, external: External, script: str = PSQL_SCRIPT) -> list[str]:
    """The `docker run` of the SQL client. Round 5 (finding 1): `--interactive` keeps the
    standard input open, so psql reads the SQL from it."""
    return [
        *("docker", "run", "--rm", "--interactive", "--name", f"{run.project}-psql"),
        *("--label", f"{harness.PROJECT_LABEL}={run.project}", "--network", run.network),
        *("--env-file", str(run.folder / "psql.env")),
        *("--volume", f"{external.ca}:{external.ca}:ro"),
        *("--entrypoint", "sh", harness.postgres_image()),
        *("-c", script),
    ]


def external_psql(run: harness.Run, external: External, sql: str) -> str:
    """Run SQL in a PostgreSQL client container on the network of the run. The URL goes in an
    env file (mode 600), not in the arguments of a process."""
    harness.write_env_file(run.folder / "psql.env", {"PM_PSQL_URL": libpq_url(external.url)})
    command = psql_command(run, external)
    return harness.execute(command, "external database", stdin=sql).stdout


FIX02_SQL = """SELECT count(*) FROM "user" WHERE okta_subject LIKE 'fix02-user-%';
SELECT count(*) FROM team;
SELECT count(*) FROM project;
SELECT count(*) FROM task;
SELECT project_id || '|' || count(*) FROM task WHERE project_id IS NOT NULL
  GROUP BY project_id ORDER BY count(*) DESC LIMIT 1;
"""


def external_fixture(output: str) -> str:
    """The largest board of a prepared database. Refuse it without FIX-02 at full size."""
    lines = [line.strip() for line in output.splitlines() if line.strip()]
    if len(lines) != 5:
        raise harness.E2EError("refused: the database holds no FIX-02 data")
    board, _, largest = lines[4].partition("|")
    found = dict(zip(target.FIX02_SIZE, [*map(int, lines[:4]), int(largest or 0)], strict=True))
    wrong = {name: n for name, n in found.items() if n != target.FIX02_SIZE[name]}
    if wrong:
        raise harness.E2EError(f"refused: the database does not hold FIX-02 at full size: {wrong}")
    return board


# ---- run ----


def load_fix02(run: harness.Run) -> str:
    harness.log("migrate (migration role, sslmode=verify-full)")
    harness.execute(
        harness.compose_command(run, "run", "--rm", "--pull", "never", "migrate"), "migrate"
    )
    harness.log("fixture-scale: the FIX-02 profile at full size")
    command = harness.compose_command(
        run,
        *("run", "--rm", "--pull", "never", "--env", "PM_ENVIRONMENT=development"),
        *("--env", f"PM_OIDC_ISSUER={run.issuer}", "operator", "fixture-scale"),
    )
    report = harness.execute(command, "fixture-scale", timeout=1200).stdout
    print(report, flush=True)
    return largest_board(report)


def give_sessions(run: harness.Run) -> dict[str, str]:
    tokens = {subject: secrets.token_urlsafe(32) for subject in CONTRIBUTORS + VIEWERS}
    command = harness.compose_command(
        run, "exec", "-T", "db", "psql", "-v", "ON_ERROR_STOP=1", "-U", "postgres", "-d"
    )
    harness.execute([*command, harness.DATABASE_NAME], "sessions", stdin=sessions_sql(tokens))
    return tokens


def run_browsers(run: harness.Run, env: Mapping[str, str]) -> tuple[int, list[str]]:
    # Created here, by this user: Docker would create a missing mount point as root.
    run.results.mkdir(parents=True, exist_ok=True)
    env_file = run.folder / "measure.env"
    harness.write_env_file(env_file, env)
    command = harness.runner_command(run, os.getuid(), os.getgid())
    image = command.pop()
    command += ["--env-file", str(env_file), image, "--project", "at130"]
    lines: list[str] = []
    process = subprocess.Popen(  # nosec B603 - fixed argument list, no shell
        command,
        cwd=harness.ROOT,
        env=harness.child_environment(os.environ),
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        start_new_session=True,
    )
    assert process.stdout is not None  # nosec B101 - Popen with stdout=PIPE
    for line in process.stdout:
        lines.append(line)
        if not line.startswith("PM-MEASURE"):
            print(line, end="", flush=True)
    return process.wait(timeout=MEASURE_TIMEOUT), lines


def external_env(values: dict[str, str], external: External) -> dict[str, str]:
    """The env file values for a prepared database: the checked URL and CA path, unchanged.
    Nothing migrates the database: it is at the head already."""
    merged = dict(values)
    merged |= {"PM_DATABASE_URL": external.url, "PM_DATABASE_CA_FILE": str(external.ca)}
    merged["PM_MIGRATION_DATABASE_URL"] = external.url
    return merged


def read_env_file(path: Path) -> dict[str, str]:
    lines = path.read_text("utf-8").splitlines()
    return dict(line.split("=", 1) for line in lines if "=" in line)


def prepare(run: harness.Run, external: External | None) -> tuple[str, dict[str, str]]:
    """Start the stack on its own test container, or on a prepared throwaway database."""
    passwords = {"owner": secrets.token_hex(24), "runtime": secrets.token_hex(24)}
    harness.make_certificates(run.folder)
    values = harness.env_values(run, passwords, harness.network_prefix(0, 0))
    if external is not None:
        values = external_env(values, external)
    harness.write_env_file(run.env_file, values)
    harness.build_images(run)
    harness.pull_images(run)
    if external is None:
        harness.start_database(run, passwords)
        harness.create_runtime_role(run, passwords["runtime"])
        board = load_fix02(run)
        tokens = give_sessions(run)
        harness.start_stack(run)
        return board, tokens
    return prepare_external(run, external, passwords)


def prepare_external(
    run: harness.Run, external: External, passwords: dict[str, str]
) -> tuple[str, dict[str, str]]:
    """Round 5 (finding 2): check FIX-02 before the API starts, so the start-up purges of the API
    never change a database that the check then refuses. The throwaway test container of the run
    starts first only to create the Compose network. Its start rewrites the env file, so the
    external values go back in, with the network prefix that it chose."""
    harness.start_database(run, passwords)
    harness.write_env_file(run.env_file, external_env(read_env_file(run.env_file), external))
    board = external_fixture(external_psql(run, external, FIX02_SQL))
    tokens = {subject: secrets.token_urlsafe(32) for subject in CONTRIBUTORS + VIEWERS}
    external_psql(run, external, sessions_sql(tokens, superuser=False))
    harness.start_stack(run)
    return board, tokens


def measure(run: harness.Run, changes: int, external: External | None = None) -> int:
    harness.log(f"project {run.project}, port {run.port}, tag {run.tag}")
    board, tokens = prepare(run, external)
    transport = HttpsTransport(run.port, run.ca_file)
    readers = board_readers(transport, tokens, board)
    if len(readers) < 2:
        raise harness.E2EError(f"only {len(readers)} workload Contributors read the largest board")
    first = readers[0]  # the reserved cards are the first cards of the board for every reader
    reserved = reserved_cards(transport, tokens[first], board)
    if len(reserved) < RESERVED_CARDS:
        raise harness.E2EError(f"only {len(reserved)} To Do cards to reserve on the largest board")
    setup = team_setup(transport, tokens, readers, board, reserved)
    a, b = setup.a, setup.b
    harness.log(f"browser A: {a}, browser B: {b}, largest board {board}, team board {setup.team}")
    accounts = [
        workload.Account(s, s in CONTRIBUTORS, tokens[s], home=board if s in readers else None)
        for s in CONTRIBUTORS + VIEWERS
        if s not in (a, b)
    ]
    driver = workload.Driver(
        transport,
        run.base_url,
        seed=46,
        reserved=frozenset(reserved) | frozenset(setup.reserved),
        no_reorder=frozenset({board}),
    )
    thread = WorkloadThread(driver, accounts)
    thread.start()
    try:
        env = {"PM_E2E_MEASURE": "at130", "PM_E2E_TOKEN_A": tokens[a], "PM_E2E_TOKEN_B": tokens[b]}
        env |= {"PM_E2E_BOARD": board, "PM_E2E_CHANGES": str(changes)}
        env["PM_E2E_RESERVED"] = ",".join(reserved)
        env |= {"PM_E2E_TEAM": setup.team, "PM_E2E_TEAM_RESERVED": ",".join(setup.reserved)}
        # The delayed-response change fetches the answer in Node (route.fetch). Node then trusts
        # the throwaway CA of the run too. The certificate check stays on.
        env["NODE_EXTRA_CA_CERTS"] = "/run/pm-e2e/ca.pem"
        status, lines = run_browsers(run, env)
    finally:
        thread.stop()
    harness.save_stack_log(run)
    output = parse_output(lines)
    problems = validate(output, changes, status, "".join(lines))
    problems += workload_problems(driver, accounts)
    where = (
        "PostgreSQL 17 test container with TLS on the run's Compose network"
        if external is None
        else "a prepared throwaway database (--database-url)"
    )
    result = {
        "environment": "throwaway e2e stack (make e2e-dev harness): api-dev, proxy-dev, Dex,"
        f" {where}, Chromium in the runner image",
        "accounts": {"a": a, "b": b, "workload": len(accounts), "board": board},
        "playwright_status": status,
        "reserved_cards": len(reserved),
        "team_board": {
            "team": setup.team,
            "column_totals": setup.totals,
            "largest_board_todo_cards": setup.largest_board_todo,
            "reserved_cards": len(setup.reserved),
        },
        "problems": problems,
        **verdict(summarise(output), problems),
        "workload": workload_summary(driver),
        "server_outbox_lock_waits": server_lock_waits(
            (run.results / "stack.log").read_text("utf-8")
        ),
        "exports": "not run: exports do not exist yet (DEC-47.5, Increment 6)",
    }
    out = run.results / "at130-result.json"
    out.write_text(json.dumps(result, indent=2), "utf-8")
    print(json.dumps(result, indent=2), flush=True)
    harness.log(f"result: {out}")
    log_kinds(output)
    for problem in problems:
        harness.log(f"FAILED: {problem}")
    return exit_status(result)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--changes-per-kind", type=int, default=100, help="changes per phase")
    parser.add_argument("--database-url", help="runtime URL of a prepared pm_measure database")
    parser.add_argument("--database-ca", help="absolute path of the CA file of that database")
    arguments = parser.parse_args(argv)
    try:
        external = external_from(arguments.database_url, arguments.database_ca)
    except harness.E2EError as error:
        harness.log(str(error))
        return 1
    harness.check_tools()
    signal.signal(signal.SIGTERM, harness._terminate)
    run = harness.new_run(os.environ)
    status = 1
    try:
        status = measure(run, arguments.changes_per_kind, external)
    except harness.STEP_ERRORS as error:
        harness.log(f"error: {error}")
    except KeyboardInterrupt:
        harness.log("interrupted")
        status = 130
    finally:
        signal.signal(signal.SIGINT, signal.SIG_IGN)
        signal.signal(signal.SIGTERM, signal.SIG_IGN)
        remaining = harness.cleanup(run, failed=status != 0)
    return harness.report(status, remaining, run.results)


if __name__ == "__main__":
    sys.exit(main())
