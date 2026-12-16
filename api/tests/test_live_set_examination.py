"""The set-based access examination -- packet 056 AC1, AC2, AC3 and AC6.

One examination re-checks the subscriptions of every user in one REPEATABLE READ snapshot. Its
result must equal the result of the per-user examination before packet 056 (the frozen copy in
`examination_reference.py`) for every subscription: closures, refetches, ended users, examined
revision, hub wait target, inbox positions and drains.
"""

from __future__ import annotations

import contextlib
import uuid
from collections.abc import AsyncIterator, Awaitable, Callable
from dataclasses import dataclass, field
from types import SimpleNamespace
from typing import Any, cast

import pytest
from fastapi import FastAPI
from sqlalchemy import event
from sqlalchemy.ext.asyncio import AsyncEngine

import pm.policy.snapshot as snapshot_module
from access_support import World, make_user, run, value
from admin_support import DATA, PLATFORM, send
from detail_support import patch_task
from examination_reference import examine_per_user
from inbox_support import add_notification
from pm.auth.models import Role
from pm.live.access import AccessWatcher, Entry, Examination
from pm.live.registry import LiveRegistry
from pm.live.topics import Subscription, Topic, TopicKind
from pm.policy.actor import load_actors
from subscription_support import INTRANET, PRIVATE, RESEARCH
from task_support import insert_task

HIGHEST = "SELECT coalesce(max(pos), 0) FROM outbox"
MAX_QUERIES = 11  # spec 056, "Query count of one examination"


@dataclass
class Setup:
    """The subscriptions of the examination, with a label for each one."""

    world: World
    task_id: uuid.UUID
    cutoff: int
    entries: list[Entry] = field(default_factory=list)
    labels: dict[int, str] = field(default_factory=dict)
    names: dict[uuid.UUID, str] = field(default_factory=dict)

    def add(self, name: str, label: str, topic: Topic, cutoff: int | None = None) -> None:
        user_id = self.world.users[name]
        subscription = Subscription(label, topic, 0, self.cutoff if cutoff is None else cutoff)
        connection = SimpleNamespace(user_id=user_id, closing=False)
        self.entries.append((cast(Any, connection), subscription))
        self.labels[id(subscription)] = f"{name}:{label}"
        self.names[user_id] = name

    def summary(self, result: Examination) -> dict[str, Any]:
        """The result in labels, so that two runs on the same entries compare."""
        return {
            "closures": [self.labels[id(s)] for _c, s in result.closures],
            "refetches": [self.labels[id(s)] for _c, s in result.refetches],
            "ended": sorted(self.names[user_id] for user_id in result.ended_users),
            "revision": result.revision,
            "target": result.target,
            "seen": [(self.labels[id(s)], position) for s, position in result.seen],
            "drains": {self.labels[key]: rows for key, rows in result.drains.items()},
        }


def board(project: uuid.UUID) -> Topic:
    return Topic(TopicKind.PROJECT_BOARD, project)


def watcher_for(engine: AsyncEngine, cursor: int) -> AccessWatcher:
    """A watcher on a registry stub: the examination reads only the engine and the cursor."""
    registry = SimpleNamespace(
        topics=SimpleNamespace(on_subscribed=None), engine=engine, position=lambda: cursor
    )
    return AccessWatcher(cast(LiveRegistry, registry), engine)


async def _setup(world: World) -> Setup:
    """An operational Platform task with a notification of the contributor, and subscriptions of
    five users. The owner and the contributor share the Research board."""
    owner = world.users["owner"]
    task_id = await insert_task(world.engine, PLATFORM, None, created_by=owner)
    await add_notification(
        world.engine,
        recipient=world.users["contributor"],
        task_id=task_id,
        actor=owner,
        project=None,
    )
    cutoff = int(await value(world.engine, HIGHEST))
    setup = Setup(world, task_id, cutoff)
    task = Topic(TopicKind.TASK, task_id)
    setup.add("contributor", "research", board(RESEARCH))
    setup.add("contributor", "intranet", board(INTRANET))
    setup.add("contributor", "task", task)
    setup.add("contributor", "inbox", Topic(TopicKind.USER, world.users["contributor"]))
    setup.add("owner", "research", board(RESEARCH))
    setup.add("owner", "task", task)
    setup.add("owner", "inbox", Topic(TopicKind.USER, owner))
    setup.add("stranger", "private", board(PRIVATE))
    setup.add("stranger", "inbox", Topic(TopicKind.USER, world.users["stranger"]))
    setup.add("viewer", "intranet", board(INTRANET))
    setup.add("admin", "task", task)
    return setup


Change = Callable[[FastAPI, Setup], Awaitable[None]]


async def _leave_platform(app: FastAPI, setup: Setup) -> None:
    admin = await setup.world.browser(app, "admin")
    path = f"/api/v1/teams/{PLATFORM}/memberships/{setup.world.users['contributor']}"
    assert (await send(admin, "DELETE", path)).status == 204


async def _downgrade(app: FastAPI, setup: Setup) -> None:
    admin = await setup.world.browser(app, "admin")
    path = f"/api/v1/users/{setup.world.users['contributor']}"
    assert (await send(admin, "PATCH", path, {"role": "portfolio_viewer"})).status == 200


async def _move_project(app: FastAPI, setup: Setup) -> None:
    """The Research team grant moves from Platform to Data (no API writes a grant)."""
    await run(
        setup.world.engine,
        "UPDATE project_access_grant SET team_id = :data WHERE project_id = :p AND team_id = :t",
        data=DATA,
        p=RESEARCH,
        t=PLATFORM,
    )


async def _suspend(app: FastAPI, setup: Setup) -> None:
    admin = await setup.world.browser(app, "admin")
    path = f"/api/v1/users/{setup.world.users['contributor']}/suspend"
    assert (await send(admin, "POST", path)).status == 200


async def _move_task(app: FastAPI, setup: Setup) -> None:
    admin = await setup.world.browser(app, "admin")
    assert (await patch_task(admin, setup.task_id, {"team_id": str(DATA)})).status == 200


async def _stranger_joins(app: FastAPI, setup: Setup) -> None:
    admin = await setup.world.browser(app, "admin")
    body = {"user_id": str(setup.world.users["stranger"])}
    assert (await send(admin, "POST", f"/api/v1/teams/{DATA}/memberships", body)).status == 201


async def _shared_topic(app: FastAPI, setup: Setup) -> None:
    """The contributor gets a person grant on Research, then leaves Platform (AC-27 rule 20)."""
    contributor = setup.world.users["contributor"]
    await run(
        setup.world.engine,
        "INSERT INTO project_access_grant (id, project_id, user_id, created_by)"
        " VALUES (:id, :p, :u, :u)",
        id=uuid.uuid7(),
        p=RESEARCH,
        u=contributor,
    )
    await _leave_platform(app, setup)


async def _no_remaining(app: FastAPI, setup: Setup) -> None:
    """The contributor keeps only the subscriptions that the downgrade closes."""
    await _downgrade(app, setup)


@dataclass(frozen=True)
class Case:
    change: Change
    expect: Callable[[dict[str, Any]], bool]  # the case is not empty
    drop: frozenset[str] = frozenset()  # labels left out of this case


CASES = {
    "membership_removed": Case(
        _leave_platform,
        lambda r: (
            "contributor:research" in r["closures"]
            and "owner:research" not in r["closures"]
            and "contributor:inbox" in r["refetches"]
        ),
    ),
    "role_change": Case(
        _downgrade, lambda r: {"contributor:intranet", "contributor:inbox"} <= set(r["closures"])
    ),
    "project_moved": Case(
        _move_project,
        lambda r: "contributor:research" in r["closures"] and "owner:research" not in r["closures"],
    ),
    "deactivated": Case(_suspend, lambda r: r["ended"] == ["contributor"]),
    "inbox_affected": Case(
        _move_task,
        lambda r: r["refetches"] == ["contributor:inbox"] and "contributor:task" in r["closures"],
    ),
    "inbox_not_affected": Case(
        _stranger_joins, lambda r: r["refetches"] == [] and len(r["seen"]) == 3
    ),
    "shared_topic": Case(
        _shared_topic,
        lambda r: (
            "contributor:research" not in r["closures"] and "contributor:task" in r["closures"]
        ),
    ),
    "no_remaining": Case(
        _no_remaining,
        lambda r: (
            [c for c in r["closures"] if c.startswith("contributor:")]
            == ["contributor:research", "contributor:task"]
        ),
        frozenset({"contributor:intranet", "contributor:inbox"}),
    ),
}


# AC1, AC6: the same closures, refetches, ended users, revision, target, positions and drains as
# the per-user examination, for each case. The hub cursor is the position before the change, so
# the drains hold the frame events of the change
@pytest.mark.parametrize("name", sorted(CASES))
async def test_set_examination_matches_per_user(app: FastAPI, world: World, name: str) -> None:
    case = CASES[name]
    setup = await _setup(world)
    await case.change(app, setup)
    entries = [e for e in setup.entries if setup.labels[id(e[1])] not in case.drop]
    engine: AsyncEngine = app.state.live_check_engine
    revision = int(await value(world.engine, "SELECT value FROM disclosure_revision"))
    old = await examine_per_user(engine, lambda: setup.cutoff, entries, revision)
    new = await watcher_for(engine, setup.cutoff)._examine(entries, revision)
    assert setup.summary(new) == setup.summary(old)
    assert case.expect(setup.summary(new)), setup.summary(new)


class CountingEngine:
    """The engine with a counted `connect()`. Every other attribute is the real one."""

    def __init__(self, engine: AsyncEngine) -> None:
        self._engine = engine
        self.connects = 0

    def __getattr__(self, name: str) -> Any:
        return getattr(self._engine, name)

    @contextlib.asynccontextmanager
    async def connect(self) -> AsyncIterator[Any]:
        self.connects += 1
        async with self._engine.connect() as connection:
            yield connection


async def _crowd(world: World, count: int, task_id: uuid.UUID) -> list[uuid.UUID]:
    """`count` Contributors. The even ones are Platform members. Each has a notification of the
    task. Bulk SQL keeps the setup short."""
    users = [
        await make_user(world.engine, f"crowd{count}-{index}", Role.CONTRIBUTOR)
        for index in range(count)
    ]
    for index, user_id in enumerate(users):
        if index % 2 == 0:
            await run(
                world.engine,
                "INSERT INTO team_membership (team_id, user_id, created_by) VALUES (:t, :u, :u)",
                t=PLATFORM,
                u=user_id,
            )
        await add_notification(
            world.engine,
            recipient=user_id,
            task_id=task_id,
            actor=world.users["owner"],
            project=None,
        )
    return users


async def _examined_queries(app: FastAPI, world: World, count: int) -> tuple[int, int, int]:
    """Statements, connections and closures of one examination of `count` users, each with a
    Research board, the task and its inbox, after the task moved to Data."""
    task_id = await insert_task(world.engine, PLATFORM, None, created_by=world.users["owner"])
    users = await _crowd(world, count, task_id)
    cutoff = int(await value(world.engine, HIGHEST))
    admin = await world.browser(app, "admin")
    assert (await patch_task(admin, task_id, {"team_id": str(DATA)})).status == 200
    entries: list[Entry] = []
    for user_id in users:
        connection = cast(Any, SimpleNamespace(user_id=user_id, closing=False))
        for topic in (
            board(RESEARCH),
            Topic(TopicKind.TASK, task_id),
            Topic(TopicKind.USER, user_id),
        ):
            entries.append((connection, Subscription(str(topic), topic, 0, cutoff)))
    engine: AsyncEngine = app.state.live_check_engine
    counting = CountingEngine(engine)
    watcher = watcher_for(engine, cutoff)
    watcher.engine = cast(AsyncEngine, counting)
    statements: list[str] = []

    def trace(conn: Any, cursor: Any, statement: str, *args: Any) -> None:
        statements.append(statement)

    event.listen(engine.sync_engine, "before_cursor_execute", trace)
    try:
        result = await watcher._examine(entries, 0)
    finally:
        event.remove(engine.sync_engine, "before_cursor_execute", trace)
    old = await examine_per_user(engine, lambda: cutoff, entries, 0)
    assert len(result.closures) == len(old.closures)
    assert len(result.refetches) == len(old.refetches)
    return len(statements), counting.connects, len(result.closures)


# AC2: one connection and the same fixed number of queries for 2 users and for 100 users. Each
# examination has closures, drains and inbox decisions, so every query kind runs
async def test_query_count_is_fixed(app: FastAPI, world: World) -> None:
    small, small_connects, small_closures = await _examined_queries(app, world, 2)
    large, large_connects, large_closures = await _examined_queries(app, world, 100)
    assert small_connects == large_connects == 1
    assert small_closures > 0 and large_closures > small_closures
    assert small == large <= MAX_QUERIES, (small, large)


# AC3: an access change commits after the actor read of the examination. No read of the
# examination sees it: the contributor keeps the board in this examination, which reports the
# revision before the change. The watcher therefore examines again, and that examination closes it
async def test_write_after_actor_read_is_not_seen(
    app: FastAPI, world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    setup = await _setup(world)
    entries = [e for e in setup.entries if setup.names[e[0].user_id] == "contributor"]
    before = int(await value(world.engine, "SELECT value FROM disclosure_revision"))
    real = load_actors

    async def write_after(connection: Any, user_ids: Any) -> Any:
        actors = await real(connection, user_ids)
        await _leave_platform(app, setup)  # commits on another connection
        return actors

    monkeypatch.setattr(snapshot_module, "load_actors", write_after)
    watcher = watcher_for(app.state.live_check_engine, setup.cutoff)
    first = setup.summary(await watcher._examine(entries, before))
    monkeypatch.setattr(snapshot_module, "load_actors", real)
    after = int(await value(world.engine, "SELECT value FROM disclosure_revision"))
    assert after > before
    assert first["closures"] == [] and first["refetches"] == []
    assert first["revision"] == before  # older than the read: the next tick examines again
    second = setup.summary(await watcher._examine(entries, after))
    assert second["revision"] == after
    assert second["closures"] == ["contributor:research", "contributor:task"]


# Edge case: every user of the examination is suspended or missing. No topic query runs, and the
# examined revision is the revision that the tick read, as in the per-user examination
async def test_only_ended_users(app: FastAPI, world: World) -> None:
    setup = await _setup(world)
    await _suspend(app, setup)
    entries = [e for e in setup.entries if setup.names[e[0].user_id] == "contributor"]
    engine: AsyncEngine = app.state.live_check_engine
    old = await examine_per_user(engine, lambda: setup.cutoff, entries, 99)
    new = await watcher_for(engine, setup.cutoff)._examine(entries, 99)
    assert setup.summary(new) == setup.summary(old)
    assert setup.summary(new)["ended"] == ["contributor"] and new.revision == 99
    assert new.target == 0 and new.closures == []
