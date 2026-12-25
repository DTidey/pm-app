"""The Increment 3 measurement of packet 112 (spec 065 build row I3-20): `python -m measure fields`.

Measure and report only (PM-323 A). It changes no query, index or setting. Three parts, on a
throwaway database with FIX-02 at full size (never `pm_app_dev` or `pm_app_demo`):

1. Board reads (C, 04 section 5, page response: 95% within 2 seconds): the largest project board
   and the largest team board, with custom field sorts, range and option filters, skewed and
   dense fields, and deep pages through the keyset cursor. One client in turn, then
   `--clients` clients at the same time.
2. The CF-10 job (spec 065 section g, "Risks"): the conversion of the dense Priority field on
   50,000 tasks, through `run_execution()`, with edit probes and step timing (`measure/cf10.py`).
3. The grouped job event check (spec 065 section g): `reads_any()`, one `EXISTS` over 50,000
   task IDs, for every AT-32 account, against the 1-second send deadline (P, AC-27 rule 18).

The requests go to the application in process (ASGI, no HTTP). The database is the TLS test
container of packet 033.
"""

from __future__ import annotations

import asyncio
import datetime
import json
import os
import platform
import time
import uuid
from dataclasses import dataclass, field
from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine

from identity_support import identity_settings
from measure import cf10, database
from measure.phases import AsgiTransport
from measure.stats import Summary
from measure.workload import MARKER
from pm.auth.csrf import CSRF_HEADER
from pm.auth.tokens import csrf_token
from pm.config import RuntimeSettings
from pm.live.checks import reads_any
from pm.main import create_app
from pm.modules.tasks.models import task
from pm.operator.scale.load import Refused
from pm.policy.actor import load_actor
from pm.policy.selectors import visible_tasks

PAGE_TARGET_MS = 2000.0  # C (04 section 5): 95% of board loads within 2 seconds
SEND_DEADLINE_MS = 1000.0  # P (AC-27 rule 18 and ARCHITECTURE.md 6.3): the send deadline
EXISTS_IDS = 50_000
# C (FIX-02, CF-11), spec 112 "Generated field data": what a database must hold to be measured.
ORGANISATION_FIELDS, PROJECT_FIELDS, BIG_SELECT_OPTIONS = 50, 30, 100
USED_LABELS = ("Priority", "Estimate", "Due date", "Approved", "Owner", "Component")


@dataclass
class Fields:
    """The keys and options of the FIX-02 fields that the mix uses, by label."""

    keys: dict[str, str]
    options: dict[str, list[str]]
    ids: dict[str, uuid.UUID]


@dataclass
class Series:
    name: str
    path: str
    values: list[float] = field(default_factory=list)
    statuses: dict[int, int] = field(default_factory=dict)
    notices: int = 0  # answers with a `field_notice`: the board ignored a field of the request
    cards: list[int] = field(default_factory=list)  # matching cards of each answer


_FIELDS = text(
    "SELECT id, key, label, settings, tier, project_id, state FROM field_definition"
    " WHERE record_type = 'task' ORDER BY display_order, id"
)


def check_fields(rows: list[Any], largest: uuid.UUID) -> None:
    """Refuse a database without the FIX-02 field data of generator version 5 (packet 112)."""
    active = [row for row in rows if row.state == "active"]
    organisation = sum(1 for row in active if row.tier == "organisation")
    project = sum(1 for row in active if row.tier == "project" and row.project_id == largest)
    sizes = [len(row.settings.get("options", [])) for row in active]
    missing = [label for label in USED_LABELS if label not in {row.label for row in active}]
    if (organisation, project, sizes.count(BIG_SELECT_OPTIONS)) != (
        ORGANISATION_FIELDS, PROJECT_FIELDS, 1,
    ) or missing:  # fmt: skip
        raise Refused(
            f"the database does not hold the FIX-02 field data: {organisation} organisation"
            f" fields, {project} project fields on the largest board,"
            f" {sizes.count(BIG_SELECT_OPTIONS)} select fields with 100 options, missing {missing}"
        )


async def read_fields(engine: AsyncEngine, largest: uuid.UUID) -> Fields:
    async with engine.connect() as connection:
        rows = list(await connection.execute(_FIELDS))
    check_fields(rows, largest)
    keys = {row.label: row.key for row in rows}
    options = {row.label: [o["id"] for o in row.settings.get("options", [])] for row in rows}
    return Fields(keys, options, {row.label: row.id for row in rows})


def board_mix(
    project: uuid.UUID, team: uuid.UUID, fields: Fields, today: datetime.date
) -> list[tuple[str, str]]:
    """The named requests of the mix. Sorts and filters use the dense and skewed fields. `today`
    is the reference date of the load: the date values lie within 365 days of it."""
    k, o = fields.keys, fields.options
    board, team_board = f"/api/v1/projects/{project}/board", f"/api/v1/teams/{team}/board"
    rare, top = o["Component"][-1], o["Component"][0]
    mix = [
        ("project board, manual order", board),
        ("project board, sort number desc", f"{board}?sort=cf.{k['Estimate']}&dir=desc"),
        ("project board, sort date asc", f"{board}?sort=cf.{k['Due date']}&dir=asc"),
        ("project board, sort 100-option select", f"{board}?sort=cf.{k['Component']}&dir=asc"),
        ("project board, sort person", f"{board}?sort=cf.{k['Owner']}&dir=asc"),
        ("project board, sort sparse text", f"{board}?sort=cf.{_label(k, 'text')}&dir=asc"),
        ("project board, number range filter",
         f"{board}?cf.{k['Estimate']}.from=100&cf.{k['Estimate']}.to=300"),
        ("project board, date range filter",
         f"{board}?cf.{k['Due date']}.from={_day(today, -30)}"
         f"&cf.{k['Due date']}.to={_day(today, 30)}"),
        ("project board, top option filter", f"{board}?cf.{k['Component']}={top}"),
        ("project board, rare option filter", f"{board}?cf.{k['Component']}={rare}"),
        ("project board, range filter and sort", f"{board}?cf.{k['Estimate']}.from=500"
         f"&cf.{k['Approved']}=true&sort=cf.{k['Due date']}&dir=desc"),
        ("team board, manual order", team_board),
        ("team board, sort number asc", f"{team_board}?sort=cf.{k['Estimate']}&dir=asc"),
        ("team board, number range filter",
         f"{team_board}?cf.{k['Estimate']}.from=250&cf.{k['Estimate']}.to=750"),
    ]  # fmt: skip
    return mix


def _label(keys: dict[str, str], kind: str) -> str:
    (label,) = [name for name in keys if name.startswith(f"Organisation {kind} ")][:1]
    return keys[label]


def _day(today: datetime.date, offset: int) -> str:
    return (today + datetime.timedelta(days=offset)).isoformat()


async def timed_get(app: Any, path: str, token: str) -> tuple[float, int, Any]:
    # Packet 051 (DEC-48): a read sends the CSRF token of its session too.
    headers = {**MARKER, CSRF_HEADER: csrf_token(token)}
    started = time.monotonic()
    response = await AsgiTransport(app).send("GET", path, token, headers=headers)
    elapsed = (time.monotonic() - started) * 1000
    body = json.loads(response.body) if response.status == 200 else None
    return elapsed, response.status, body


def _record(series: Series, elapsed: float, status: int, body: Any = None) -> None:
    series.values.append(elapsed)
    series.statuses[status] = series.statuses.get(status, 0) + 1
    if isinstance(body, dict):
        series.notices += body.get("field_notice") is not None
        columns = body.get("columns")
        series.cards.append(sum(c["total"] for c in columns) if columns else body.get("total", 0))


async def run_mix(
    app: Any, tokens: dict[str, str], mix: list[tuple[str, str]], rounds: int
) -> dict[str, Series]:
    """`tokens` maps "projects" and "teams" to the session of a reader of that board."""
    found = {name: Series(name, path) for name, path in mix}
    for _ in range(rounds):
        for name, path in mix:
            elapsed, status, body = await timed_get(app, path, tokens[path.split("/")[3]])
            _record(found[name], elapsed, status, body)
    return found


async def deep_pages(app: Any, token: str, read: str, query: str, depth: int) -> Series:
    """Every page of the To do column through the cursor, 50 cards a page, to `depth` pages.
    The series holds only pages 2 and later: the cursor pages."""
    series = Series(f"deep pages: {read.split('/')[3]} board {query}", read)
    _elapsed, _status, body = await timed_get(app, f"{read}?{query}", token)
    (column,) = [c for c in body["columns"] if c["status"] == "todo"]
    cursor = column["next_cursor"]
    for _ in range(depth):
        if cursor is None:
            break
        path = f"{read}/columns/todo?{query}&cursor={cursor}"
        elapsed, status, page = await timed_get(app, path, token)
        _record(series, elapsed, status, page)
        cursor = page["next_cursor"] if page else None
    return series


async def concurrent_mix(
    app: Any, tokens: dict[str, str], clients: int, mix: list[tuple[str, str]], rounds: int
) -> Series:
    """`clients` clients at the same time, each through the whole mix `rounds` times."""
    combined = Series(f"{clients} clients at the same time, whole mix", "")
    runs = (run_mix(app, tokens, mix, rounds) for _ in range(clients))
    results = await asyncio.gather(*runs)
    for found in results:
        for series in found.values():
            for value in series.values:
                combined.values.append(value)
            for status, count in series.statuses.items():
                combined.statuses[status] = combined.statuses.get(status, 0) + count
            combined.notices += series.notices
    return combined


def report(series: Series, target_ms: float) -> dict[str, Any]:
    summary = Summary.of(series.values)
    # A sample with another status than 200 is not a board load, and an answer with a field
    # notice did not use the field, so the series is no pass.
    complete = set(series.statuses) == {200} and series.notices == 0
    return {
        "series": series.name,
        **summary.as_dict(),
        "statuses": {str(k): v for k, v in sorted(series.statuses.items())},
        "field_notices": series.notices,
        "cards": [min(series.cards), max(series.cards)] if series.cards else None,
        "target_ms": target_ms,
        "verdict": "pass" if complete and summary.passes(target_ms) else "miss",
    }


# ---- The grouped job event check ----


async def exists_check(engine: AsyncEngine, users: dict[str, uuid.UUID], rounds: int) -> Any:
    """`reads_any()` with 50,000 IDs for each AT-32 account: every task ID (the first readable
    ID ends the scan), and the worst case, where no ID is readable, so the scan visits all."""
    async with engine.connect() as connection:
        every = list((await connection.execute(text("SELECT id FROM task ORDER BY id"))).scalars())
    hits, misses = Series("EXISTS, all 50,000 task IDs", ""), Series("EXISTS, no readable ID", "")
    for subject in database.workload_subjects():
        async with engine.connect() as connection:
            actor = await load_actor(connection, users[subject])
            assert actor is not None
            readable = await _readable(connection, users[subject])
            unreadable = [i for i in every if i not in readable]
            padding = [uuid.uuid7() for _ in range(EXISTS_IDS - len(unreadable))]
            for ids, series in ((every, hits), (unreadable + padding, misses)):
                for _ in range(rounds):
                    started = time.monotonic()
                    await reads_any(connection, actor, ids)
                    _record(series, (time.monotonic() - started) * 1000, 200)
    return hits, misses


async def _readable(connection: Any, user_id: uuid.UUID) -> set[uuid.UUID]:
    actor = await load_actor(connection, user_id)
    assert actor is not None
    statement = visible_tasks(actor).with_only_columns(task.c.id)
    return set((await connection.execute(statement)).scalars())


def host() -> dict[str, Any]:
    load = os.getloadavg()
    return {"node": platform.node(), "cpus": os.cpu_count(), "python": platform.python_version(),
            "load_1_5_15": [round(value, 2) for value in load]}  # fmt: skip


# ---- The run ----


async def _team_and_reader(engine: AsyncEngine) -> tuple[uuid.UUID, str]:
    """The active team with the most tasks, and a workload Contributor who is its member."""
    async with engine.connect() as connection:
        row = (
            await connection.execute(
                text(
                    "SELECT t.team_id, u.okta_subject FROM task t JOIN team_membership m"
                    ' ON m.team_id = t.team_id JOIN "user" u ON u.id = m.user_id'
                    " WHERE u.okta_subject = ANY(:subjects) AND u.role = 'contributor'"
                    " GROUP BY t.team_id, u.okta_subject ORDER BY count(*) DESC, 2 LIMIT 1"
                ),
                {"subjects": database.workload_subjects()},
            )
        ).one()
    return row.team_id, str(row.okta_subject)


async def _board_reader(app: Any, fixture: database.Fixture, tokens: dict[str, str]) -> str:
    """The first workload Contributor who reads the largest board (AT-32 large board)."""
    statuses = []
    for subject, token in tokens.items():
        path = f"/api/v1/projects/{fixture.largest_project}/board"
        status = (await timed_get(app, path, token))[1]
        if status == 200:
            return subject
        statuses.append(status)
    raise RuntimeError(f"no workload account reads the largest board: {statuses}")


async def board_part(
    app: Any, fixture: database.Fixture, tokens: dict[str, str], options: Any
) -> tuple[dict[str, Any], Fields]:
    fields = await read_fields(app.state.engine, fixture.largest_project)
    team, team_reader = await _team_and_reader(app.state.engine)
    reader = await _board_reader(app, fixture, tokens)
    mix = board_mix(fixture.largest_project, team, fields, options.reference_date)
    readers = {"projects": tokens[reader], "teams": tokens[team_reader]}
    await run_mix(app, readers, mix, 1)  # warm-up, not recorded
    serial = await run_mix(app, readers, mix, options.rounds)
    board = f"/api/v1/projects/{fixture.largest_project}/board"
    team_board = f"/api/v1/teams/{team}/board"
    deep = [
        await deep_pages(app, tokens[reader], board, "limit=50", options.depth),
        await deep_pages(app, tokens[reader], board,
                         f"limit=50&sort=cf.{fields.keys['Estimate']}&dir=desc", options.depth),
        await deep_pages(app, tokens[reader], board,
                         f"limit=50&sort=cf.{fields.keys['Component']}&dir=asc", options.depth),
        await deep_pages(app, tokens[team_reader], team_board,
                         f"limit=50&sort=cf.{fields.keys['Due date']}&dir=asc", options.depth),
    ]  # fmt: skip
    together = await concurrent_mix(app, readers, options.clients, mix, options.concurrent_rounds)
    return {
        "largest_project": str(fixture.largest_project),
        "team": str(team),
        "readers": [reader, team_reader],
        "serial": [report(s, PAGE_TARGET_MS) for s in serial.values()],
        "deep_pages": [report(s, PAGE_TARGET_MS) for s in deep],
        "concurrent": report(together, PAGE_TARGET_MS),
    }, fields


async def measure_fields(url: str, options: Any) -> dict[str, Any]:
    app = create_app(RuntimeSettings(database_url=url), identity_settings())
    try:
        fixture = await database.read_fixture(app.state.engine)
        subjects = database.workload_subjects()
        made = await database.new_sessions(app.state.engine, [fixture.users[s] for s in subjects])
        tokens = dict(zip(subjects, made, strict=True))
        result: dict[str, Any] = {"host_before": host()}
        async with app.router.lifespan_context(app):
            result["boards"], fields = await board_part(app, fixture, tokens, options)
        hits, misses = await exists_check(app.state.engine, fixture.users, options.exists_rounds)
        result["exists"] = [report(s, SEND_DEADLINE_MS) for s in (hits, misses)]
        admin = fixture.users[database.administrator_subject()]
        result["cf10_job"] = await cf10.cf10_job(
            app.state.engine, admin, fields.ids["Priority"], fields.keys["Priority"]
        )
        result["host_after"] = host()
        return result
    finally:
        await app.state.engine.dispose()


def text_report(result: dict[str, Any]) -> str:
    def line(item: dict[str, Any]) -> str:
        return (
            f"  {item['series']}: n={item['count']} p50={item['p50_ms']} p95={item['p95_ms']}"
            f" max={item['max_ms']} ms, statuses {item['statuses']},"
            f" notices {item.get('field_notices', 0)}, cards {item.get('cards')},"
            f" {item['verdict']} against {item['target_ms']:.0f} ms"
        )

    boards = result["boards"]
    lines = [f"environment: {result['environment']}", f"host before: {result['host_before']}"]
    lines.append("board reads, one client:")
    lines += [line(item) for item in boards["serial"]]
    lines.append("deep pages (cursor pages only):")
    lines += [line(item) for item in boards["deep_pages"]]
    lines.append("board reads, clients at the same time:")
    lines.append(line(boards["concurrent"]))
    lines.append("grouped job event EXISTS (50,000 IDs):")
    lines += [line(item) for item in result["exists"]]
    job = result["cf10_job"]
    lines.append(
        f"CF-10 job: {job['affected_tasks']} tasks, outcome {job['outcome']}, {job['job_ms']} ms,"
        f" edit wait {job['edit_wait']}, {job['verdict']} against {job['write_target_ms']:.0f} ms"
    )
    lines.append(f"  edit probes: {job['edit_probes']}")
    lines.append(f"  job transaction: {json.dumps(job['timing'])}")
    lines.append(f"  lock waits: {job['locks']}")
    lines.append(f"host after: {result['host_after']}")
    return "\n".join(lines)
