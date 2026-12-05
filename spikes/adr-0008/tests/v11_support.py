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
from spike0008.sendcheck import Connection

ALEMBIC_INI = Path(__file__).resolve().parents[3] / "api" / "alembic.ini"
# A test-only login role inside the throwaway container. The pm migrations grant its privileges.
RUNTIME_ROLE = "spike_runtime"
RUNTIME_PASSWORD = "spike-runtime-test-only"  # nosec B105: testcontainers role, never reused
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
) -> Revocation:
    """ARCHITECTURE.md 4.5: UPDATE disclosure_revision first, then the change, then the
    `access.changed` event under the outbox lock (last step), in one transaction."""
    async with await psycopg.AsyncConnection.connect(
        dsn, application_name=application_name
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


@dataclass
class RaceStats:
    frames: int = 0
    delivered: int = 0
    denied: int = 0
    errors: int = 0
    revocations: int = 0
    checked_after_commit: list[dict[str, Any]] = field(default_factory=list)  # brief criterion
    handed_after_commit: list[dict[str, Any]] = field(default_factory=list)  # AT-102 criterion
    handed_after_lock: list[dict[str, Any]] = field(default_factory=list)  # design criterion
    revision_after: list[dict[str, Any]] = field(default_factory=list)  # check saw the revocation
    boundary_frames: int = 0  # delivered while the revocation waited (accepted boundary)
    queued_then_dropped: int = 0  # queued before the revocation started, dropped at hand-off
    lock_waits: list[float] = field(default_factory=list)
    max_backlog: int = 0  # the longest writer queue seen by the producer
    offered_seconds: float = 0.0
    drained_seconds: float = 0.0

    def summary(self) -> dict[str, Any]:
        return {
            "frames": self.frames,
            "delivered": self.delivered,
            "denied": self.denied,
            "errors": self.errors,
            "revocations": self.revocations,
            "violations_checked_after_commit": len(self.checked_after_commit),
            "violations_handed_after_commit": len(self.handed_after_commit),
            "violations_handed_after_row_lock": len(self.handed_after_lock),
            "violations_revision_seen": len(self.revision_after),
            "boundary_frames": self.boundary_frames,
            "queued_then_dropped": self.queued_then_dropped,
            "max_backlog": self.max_backlog,
            "examples": (self.checked_after_commit + self.handed_after_commit)[:5],
        }


def evaluate(
    stats: RaceStats,
    conns: dict[uuid.UUID, Connection],
    starts: dict[uuid.UUID, int],
    revocations: list[Revocation],
) -> None:
    """Add one repetition: frame outcomes, then every frame of a revoked user against its
    revocation."""
    for user_id, conn in conns.items():
        for frame in conn.frames[starts[user_id] :]:
            stats.frames += 1
            stats.delivered += frame.outcome == "delivered"
            stats.denied += frame.outcome == "denied"
            stats.errors += frame.outcome == "error"
    for rev in revocations:
        stats.revocations += 1
        stats.lock_waits.append(rev.lock_wait)
        conn = conns[rev.user_id]
        for frame in conn.frames[starts[rev.user_id] :]:
            if frame.project_id != rev.project_id:
                continue
            if frame.outcome == "denied" and frame.enqueued_at < rev.started:
                stats.queued_then_dropped += 1
            if frame.outcome != "delivered":
                continue
            assert frame.check_started is not None and frame.handed_at is not None
            info = {
                "user": str(rev.user_id)[:8],
                "event": frame.event_id,
                "check_minus_commit_ms": round((frame.check_started - rev.committed) * 1000, 2),
                "handoff_minus_commit_ms": round((frame.handed_at - rev.committed) * 1000, 2),
            }
            if frame.check_started > rev.committed:
                stats.checked_after_commit.append(info)
            if frame.handed_at > rev.committed:
                stats.handed_after_commit.append(info)
            if frame.handed_at > rev.lock_granted:
                stats.handed_after_lock.append(info)
            elif frame.handed_at >= rev.started:
                stats.boundary_frames += 1
            if frame.revision is not None and frame.revision >= rev.revision:
                stats.revision_after.append(info)
