"""Point 11 helpers (packet 014): the pm database, the seed data, the access change stand-in and
the race loop evaluation.

The point 11 database holds the `pm` schema at Alembic head, the packet 010 outbox and relay
tables and the Procrastinate schema. The packet 010 access stand-ins and export tables are
dropped first, so the `pm` tables hold the only access state.
"""

from __future__ import annotations

import os
import time
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import psycopg
import pytest
from alembic import command
from alembic.config import Config
from testcontainers.community.postgres import PostgresContainer

from spike0008.db import apply_schema
from spike0008.outbox import Event, append_and_commit
from spike0008.sendcheck import Connection, Frame

ALEMBIC_INI = Path(__file__).resolve().parents[3] / "api" / "alembic.ini"
# A test-only login role inside the throwaway container. The pm migrations grant its privileges.
RUNTIME_ROLE = "spike_runtime"
RUNTIME_PASSWORD = "spike-runtime-test-only"  # nosec B105: testcontainers role, never reused
# Bounds of the access change stand-in. The measured lock wait under an overloaded hub reached
# 19.4 s (round 2) and 25.8 s (round 3), so the 60 s statement bound leaves more than 2x margin.
# A breach raises: never a Pass.
ACCESS_CONNECT_TIMEOUT_S = int(os.environ.get("SPIKE_V11_ACCESS_CONNECT_TIMEOUT_S", "10"))
ACCESS_STATEMENT_TIMEOUT_MS = int(os.environ.get("SPIKE_V11_ACCESS_TIMEOUT_MS", "60000"))
STAND_INS = "export_file, attempt_log, export_job, access_grant, spike_user, disclosure_revision"


@dataclass(frozen=True)
class PmDb:
    owner: str  # psycopg URL, container superuser (migration role stand-in)
    runtime: str  # psycopg URL, the runtime role

    @property
    def runtime_sqlalchemy(self) -> str:
        return self.runtime.replace("postgresql://", "postgresql+psycopg://", 1)


def _url(container: PostgresContainer, dbname: str, user: str, password: str) -> str:
    host = container.get_container_host_ip()
    port = container.get_exposed_port(5432)
    return f"postgresql://{user}:{password}@{host}:{port}/{dbname}?sslmode=require"


def create_pm_database(container: PostgresContainer) -> PmDb:
    """A new database: spike outbox and relay tables, then the pm migrations at head."""
    name = f"spike11_{uuid.uuid4().hex[:12]}"
    admin = _url(container, container.dbname, container.username, container.password)
    with psycopg.connect(admin, autocommit=True) as conn:
        conn.execute(f'CREATE DATABASE "{name}"')  # type: ignore[arg-type]
        exists = conn.execute("SELECT 1 FROM pg_roles WHERE rolname = %s", (RUNTIME_ROLE,))
        if exists.fetchone() is None:
            conn.execute(
                f"CREATE ROLE {RUNTIME_ROLE} LOGIN PASSWORD '{RUNTIME_PASSWORD}'"  # type: ignore[arg-type]
            )
        conn.execute(f'GRANT CONNECT ON DATABASE "{name}" TO {RUNTIME_ROLE}')  # type: ignore[arg-type]
    owner = _url(container, name, container.username, container.password)
    apply_schema(owner)
    with psycopg.connect(owner, autocommit=True) as conn:
        conn.execute(f"DROP TABLE {STAND_INS}")  # type: ignore[arg-type]
    with pytest.MonkeyPatch.context() as patch:
        for key in list(os.environ):
            if key.startswith("PM_"):
                patch.delenv(key)
        migration_url = owner.replace("postgresql://", "postgresql+psycopg://", 1)
        patch.setenv("PM_MIGRATION_DATABASE_URL", migration_url)
        patch.setenv("PM_RUNTIME_DATABASE_ROLE", RUNTIME_ROLE)
        command.upgrade(Config(str(ALEMBIC_INI)), "head")
    with psycopg.connect(owner, autocommit=True) as conn:
        conn.execute(f"GRANT SELECT ON outbox TO {RUNTIME_ROLE}")  # type: ignore[arg-type]  # hub gap read
    return PmDb(owner, _url(container, name, RUNTIME_ROLE, RUNTIME_PASSWORD))


@dataclass
class World:
    """Seed data: an administrator, Contributor recipients, one restricted project, one team."""

    admin: uuid.UUID
    users: list[uuid.UUID]
    project: uuid.UUID
    team: uuid.UUID

    @property
    def topic(self) -> str:
        return f"project-board:{self.project}"


async def seed(dsn: str, recipients: int) -> World:
    admin, project, team = uuid.uuid4(), uuid.uuid4(), uuid.uuid4()
    users = [uuid.uuid4() for _ in range(recipients)]
    async with await psycopg.AsyncConnection.connect(dsn, autocommit=True) as conn:
        roles = [(admin, "service_administrator"), *((u, "contributor") for u in users)]
        for user_id, role in roles:
            await conn.execute(
                'INSERT INTO "user" (id, okta_issuer, okta_subject, name, role)'
                " VALUES (%s, 'https://issuer.test', %s, 'Spike user', %s)",
                (user_id, str(user_id), role),
            )
        await conn.execute(
            "INSERT INTO project (id, name, owner_id, visibility, created_by, updated_by)"
            " VALUES (%s, 'Restricted spike project', %s, 'restricted', %s, %s)",
            (project, admin, admin, admin),
        )
        await conn.execute(
            "INSERT INTO team (id, name, created_by, updated_by) VALUES (%s, 'Spike team', %s, %s)",
            (team, admin, admin),
        )
        await grant_all(conn, project, admin, users)
    return World(admin, users, project, team)


async def grant_all(
    conn: psycopg.AsyncConnection[Any], project: uuid.UUID, admin: uuid.UUID, users: list[uuid.UUID]
) -> None:
    """Give each user a direct grant (setup between race repetitions, writers idle)."""
    await conn.execute("UPDATE disclosure_revision SET value = value + 1")
    for user_id in users:
        await conn.execute(
            "INSERT INTO project_access_grant (id, project_id, user_id, created_by)"
            " VALUES (%s, %s, %s, %s) ON CONFLICT DO NOTHING",
            (uuid.uuid4(), project, user_id, admin),
        )


@dataclass
class Revocation:
    user_id: uuid.UUID
    project_id: uuid.UUID
    revision: int  # the disclosure revision that the access change committed
    started: float  # time.monotonic() before the UPDATE
    lock_granted: float  # after the UPDATE returned: the row is held exclusively
    committed: float  # after COMMIT returned

    @property
    def lock_wait(self) -> float:
        return self.lock_granted - self.started


async def access_change(
    dsn: str,
    user_id: uuid.UUID,
    project_id: uuid.UUID,
    statement: str,
    params: tuple[Any, ...],
    *,
    application_name: str = "v11-access-change",
    statement_timeout_ms: int | None = None,
) -> Revocation:
    """ARCHITECTURE.md 4.5: UPDATE disclosure_revision first, then the change, then the
    `access.changed` event under the outbox lock (last step), in one transaction. The connect
    and every statement are bounded."""
    timeout_ms = (
        ACCESS_STATEMENT_TIMEOUT_MS if statement_timeout_ms is None else statement_timeout_ms
    )
    async with await psycopg.AsyncConnection.connect(
        dsn,
        application_name=application_name,
        connect_timeout=ACCESS_CONNECT_TIMEOUT_S,
        options=f"-c statement_timeout={timeout_ms}",
    ) as conn:
        started = time.monotonic()
        cur = await conn.execute("UPDATE disclosure_revision SET value = value + 1 RETURNING value")
        row = await cur.fetchone()
        assert row is not None
        lock_granted = time.monotonic()
        await conn.execute(statement, params)  # type: ignore[arg-type]
        await append_and_commit(conn, [Event("access.changed", {"users": [str(user_id)]})])
        committed = time.monotonic()
    return Revocation(user_id, project_id, int(row[0]), started, lock_granted, committed)


async def revoke_grant(
    dsn: str, user_id: uuid.UUID, project_id: uuid.UUID, **kwargs: Any
) -> Revocation:
    return await access_change(
        dsn,
        user_id,
        project_id,
        "DELETE FROM project_access_grant WHERE project_id = %s AND user_id = %s",
        (project_id, user_id),
        **kwargs,
    )


# The four race criteria, as named in v11.json.
CHECKED_AFTER_COMMIT = "checked_after_commit"  # the brief criterion
HANDED_AFTER_COMMIT = "handed_after_commit"  # the AT-102 criterion
HANDED_AFTER_ROW_LOCK = "handed_after_row_lock"  # the design criterion
REVISION_SEEN = "revision_seen"  # the check read the revocation's revision and delivered


@dataclass(frozen=True)
class RaceConfig:
    """The counts of one race loop. Each must make the case able to fail (no vacuous run)."""

    connections: int
    repetitions: int
    frames: int
    revokes: int

    def __post_init__(self) -> None:
        problems = []
        if self.repetitions < 1:
            problems.append("at least 1 repetition")
        if self.frames < 1:
            problems.append("at least 1 frame per repetition")
        if self.revokes < 1:
            problems.append("at least 1 revocation per repetition (the drop controls)")
        if self.revokes > self.connections - 1:
            problems.append(
                "at most connections - 1 revocations, so that 1 control user keeps its grant"
            )
        if problems:
            raise ValueError(f"invalid race configuration {self}: needs " + ", ".join(problems))


@dataclass
class RaceStats:
    frames: int = 0
    delivered: int = 0
    denied: int = 0
    errors: int = 0
    closed: int = 0
    delivered_then_commit_failed: int = 0  # handed over, then the proving COMMIT failed
    revocations: int = 0
    repetitions: int = 0  # complete repetitions, with the coverage checks
    partial_repetitions: int = 0  # aborted repetitions, evaluated for violations only
    undecided_at_abort: int = 0  # frames still queued when an aborted repetition was evaluated
    checked_after_commit: list[dict[str, Any]] = field(default_factory=list)  # brief criterion
    handed_after_commit: list[dict[str, Any]] = field(default_factory=list)  # AT-102 criterion
    handed_after_lock: list[dict[str, Any]] = field(default_factory=list)  # design criterion
    revision_after: list[dict[str, Any]] = field(default_factory=list)  # check saw the revocation
    boundary_frames: int = 0  # delivered while the revocation waited (accepted boundary)
    queued_then_dropped: int = 0  # queued before the revocation started, dropped at hand-off
    post_commit_checks: int = 0  # frames of a revoked user checked after its commit
    post_commit_drops: int = 0  # ... and dropped (denied)
    control_deliveries: int = 0  # deliveries to users not revoked in the repetition
    coverage_failures: list[str] = field(default_factory=list)  # the case did not exercise...
    aborted: list[str] = field(default_factory=list)  # timeouts and errors: explicit evidence
    abort_errors: list[BaseException] = field(default_factory=list)  # the original exceptions
    lock_waits: list[float] = field(default_factory=list)
    max_backlog: int = 0  # the longest writer queue seen by the producer
    offered_seconds: float = 0.0
    drained_seconds: float = 0.0
    wall_seconds: float = 0.0  # the whole race loop, set also when it stops early

    @property
    def violations(self) -> int:
        return (
            len(self.checked_after_commit)
            + len(self.handed_after_commit)
            + len(self.handed_after_lock)
            + len(self.revision_after)
        )

    def violation_lists(self) -> dict[str, list[dict[str, Any]]]:
        """Every violation of every criterion, in full (AC5). Nothing is sampled."""
        return {
            CHECKED_AFTER_COMMIT: self.checked_after_commit,
            HANDED_AFTER_COMMIT: self.handed_after_commit,
            HANDED_AFTER_ROW_LOCK: self.handed_after_lock,
            REVISION_SEEN: self.revision_after,
        }

    def summary(self) -> dict[str, Any]:
        lists = self.violation_lists()
        everything = [entry for entries in lists.values() for entry in entries]
        return {
            "repetitions_evaluated": self.repetitions,
            "partial_repetitions_evaluated": self.partial_repetitions,
            "undecided_frames_at_abort": self.undecided_at_abort,
            "frames": self.frames,
            "delivered": self.delivered,
            "denied": self.denied,
            "errors": self.errors,
            "closed": self.closed,
            "delivered_then_commit_failed": self.delivered_then_commit_failed,
            "revocations": self.revocations,
            "violations_checked_after_commit": len(self.checked_after_commit),
            "violations_handed_after_commit": len(self.handed_after_commit),
            "violations_handed_after_row_lock": len(self.handed_after_lock),
            "violations_revision_seen": len(self.revision_after),
            "boundary_frames": self.boundary_frames,
            "queued_then_dropped": self.queued_then_dropped,
            "post_commit_checks": self.post_commit_checks,
            "post_commit_drops": self.post_commit_drops,
            "control_deliveries": self.control_deliveries,
            "coverage_failures": self.coverage_failures,
            "aborted": self.aborted,
            "max_backlog": self.max_backlog,
            # The full lists hold every violation. The sample is only for a quick read.
            "violations": lists,
            "violation_sample": everything[:5],
        }


def evaluate(
    stats: RaceStats,
    conns: dict[uuid.UUID, Connection],
    starts: dict[uuid.UUID, int],
    revocations: list[Revocation],
    *,
    expected_frames: int,
    expected_revocations: int,
    checked: bool = True,
    partial: bool = False,
) -> None:
    """Add one repetition: frame outcomes, coverage, then every frame of a revoked user against
    its revocation. A frame that reached the socket counts as delivered for the criteria, also
    when its COMMIT failed afterwards.

    `partial=True` is for an aborted repetition: it keeps every violation against the
    revocations that did commit, but the coverage checks do not apply (the run stopped early).
    """
    frames = [f for user_id, conn in conns.items() for f in conn.frames[starts[user_id] :]]
    if partial:
        stats.partial_repetitions += 1
        rep = stats.repetitions + stats.partial_repetitions
        _count_outcomes(stats, frames)
        # Still queued, or cancelled in flight when the writers stopped: never handed over.
        stats.undecided_at_abort += sum(
            f.outcome == "queued" or (f.outcome == "error" and f.reason == "cancelled")
            for f in frames
        )
        for rev in revocations:
            stats.revocations += 1
            stats.lock_waits.append(rev.lock_wait)
            frames_of_user = conns[rev.user_id].frames[starts[rev.user_id] :]
            _evaluate_revocation(stats, frames_of_user, rev, checked, rep, coverage=False)
        return
    stats.repetitions += 1
    rep = stats.repetitions + stats.partial_repetitions
    _count_outcomes(stats, frames)
    if not frames:
        stats.coverage_failures.append(f"rep {rep}: no frame")
    if not revocations:
        stats.coverage_failures.append(f"rep {rep}: no revocation, so no drop control")
    if len(frames) != expected_frames:
        stats.coverage_failures.append(
            f"rep {rep}: {len(frames)} frames, {expected_frames} expected"
        )
    if len(revocations) != expected_revocations:
        stats.coverage_failures.append(
            f"rep {rep}: {len(revocations)} revocations, {expected_revocations} expected"
        )
    if any(f.outcome == "error" for f in frames):
        stats.coverage_failures.append(f"rep {rep}: frames with outcome error")
    revoked = {rev.user_id for rev in revocations}
    if not set(conns) - revoked:
        stats.coverage_failures.append(f"rep {rep}: every user revoked, so no delivery control")
    for user_id, conn in conns.items():
        if user_id in revoked:
            continue
        delivered = sum(f.outcome == "delivered" for f in conn.frames[starts[user_id] :])
        stats.control_deliveries += delivered
        if delivered == 0:
            stats.coverage_failures.append(f"rep {rep}: control user {user_id} got none")
    for rev in revocations:
        stats.revocations += 1
        stats.lock_waits.append(rev.lock_wait)
        frames_of_user = conns[rev.user_id].frames[starts[rev.user_id] :]
        _evaluate_revocation(stats, frames_of_user, rev, checked, rep)


def _count_outcomes(stats: RaceStats, frames: list[Frame]) -> None:
    for frame in frames:
        stats.frames += 1
        stats.delivered += frame.outcome == "delivered"
        stats.denied += frame.outcome == "denied"
        stats.errors += frame.outcome == "error"
        stats.closed += frame.outcome == "closed"
        stats.delivered_then_commit_failed += frame.outcome == "delivered_then_commit_failed"


def _violation(criterion: str, repetition: int, frame: Frame, rev: Revocation) -> dict[str, Any]:
    """One violation with the values that the evaluator compared (times in ms from the
    revocation's own marks, and the raw time.monotonic() values)."""
    assert frame.check_started is not None and frame.handed_at is not None
    return {
        "criterion": criterion,
        "repetition": repetition,
        "user": str(rev.user_id),
        "project": str(rev.project_id),
        "event": frame.event_id,
        "outcome": frame.outcome,
        "frame_revision": frame.revision,
        "revocation_revision": rev.revision,
        "check_minus_commit_ms": round((frame.check_started - rev.committed) * 1000, 3),
        "handoff_minus_commit_ms": round((frame.handed_at - rev.committed) * 1000, 3),
        "handoff_minus_row_lock_ms": round((frame.handed_at - rev.lock_granted) * 1000, 3),
        "monotonic": {
            "enqueued": frame.enqueued_at,
            "check_started": frame.check_started,
            "handed_over": frame.handed_at,
            "revocation_started": rev.started,
            "revocation_row_lock": rev.lock_granted,
            "revocation_committed": rev.committed,
        },
    }


def _evaluate_revocation(
    stats: RaceStats,
    frames: list[Frame],
    rev: Revocation,
    checked: bool,
    rep: int,
    *,
    coverage: bool = True,
) -> None:
    post_checks = post_drops = 0
    for frame in frames:
        if frame.project_id != rev.project_id:
            continue
        if frame.check_started is not None and frame.check_started > rev.committed:
            post_checks += 1
            post_drops += frame.outcome == "denied"
        if frame.outcome == "denied" and frame.enqueued_at < rev.started:
            stats.queued_then_dropped += 1
        if frame.handed_at is None:
            continue
        assert frame.check_started is not None
        if frame.check_started > rev.committed:
            stats.checked_after_commit.append(_violation(CHECKED_AFTER_COMMIT, rep, frame, rev))
        if frame.handed_at > rev.committed:
            stats.handed_after_commit.append(_violation(HANDED_AFTER_COMMIT, rep, frame, rev))
        if frame.handed_at > rev.lock_granted:
            stats.handed_after_lock.append(_violation(HANDED_AFTER_ROW_LOCK, rep, frame, rev))
        elif frame.handed_at >= rev.started:
            stats.boundary_frames += 1
        if checked and frame.revision is not None and frame.revision >= rev.revision:
            stats.revision_after.append(_violation(REVISION_SEEN, rep, frame, rev))
    stats.post_commit_checks += post_checks
    stats.post_commit_drops += post_drops
    user = str(rev.user_id)
    if not coverage:
        return
    if post_checks == 0:
        stats.coverage_failures.append(f"no frame of {user} was checked after its revocation")
    elif checked and post_drops == 0:
        stats.coverage_failures.append(f"no post-commit frame of {user} was dropped")


def race_verdict(stats: RaceStats) -> str:
    """Fail on a violation or an aborted repetition. Partial when the loop did not exercise
    what it claims, also when no repetition was evaluated. Pass only with full coverage."""
    if stats.violations or stats.delivered_then_commit_failed or stats.aborted:
        return "Fail"
    if stats.repetitions == 0 or stats.coverage_failures:
        return "Partial"
    return "Pass"
