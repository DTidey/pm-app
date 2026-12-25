"""The grouped live event and the lock order of the CF-10 job -- packet 110 AC6 and AC7.

DEC-52.14 (C), spec 065 section g: the job writes one `field.values_changed` outbox row. The hub
gives one `column.changed` for each group on its project board and its team board, and
`task.changed` to open task pages. Round 8 (AC-27 rules 7 and 14): a frame passes only when the
watcher reads the task now and reads its originating scope, both. Fixture: Private budget is
restricted to the owner. The contributor is a member of Platform and reads Intranet refresh.
"""

from __future__ import annotations

import json
import uuid
from collections.abc import AsyncIterator
from dataclasses import dataclass
from typing import Any, cast

import pytest
from fastapi import FastAPI
from procrastinate import App
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine

import test_lock_order_board as board
from access_support import World
from admin_support import PLATFORM
from detail_support import INTRANET, PRIVATE, new_task
from field_change_support import convert, dispatch, dispatch_and_work, runtime_engine, set_value
from field_support import new_field
from lock_support import LockRecorder
from outbox_support import highest_pos, outbox_after
from pm.live.checks import Check, Scope, TaskIds, permitted
from pm.live.connection import LiveConnection
from pm.live.fanout import event_frames, only_watched
from pm.live.hub import HubEvent
from pm.live.outbox import admissible
from pm.live.set_checks import permitted_many
from pm.live.team_screen import TeamBoardScreen, team_frames
from pm.live.topics import Subscription, Topic, TopicIndex, TopicKind
from pm.modules.fields.apply import Execution, apply_field_change, claim
from pm.policy.actor import load_actor
from pm.policy.write import Timeouts
from test_lock_order_board import (
    KEY_SHARE,
    NO_KEY_UPDATE,
    OUTBOX,
    SHARE,
    UPDATE,
    _check,
    _only_write,
)
from worker_support import clean_worker_tables, open_jobs_app

pgrowlocks, recorder = board.pgrowlocks, board.recorder
TEAM_TOPIC = Topic(TopicKind.TEAM_BOARD, PLATFORM)


@dataclass(eq=False)
class _Watcher:
    """A stand-in for a live connection: the screen reads its user only (as packet 107)."""

    user_id: uuid.UUID


@pytest.fixture
async def owner(owner_async_engine: AsyncEngine) -> AsyncIterator[AsyncEngine]:
    async with clean_worker_tables(owner_async_engine) as engine:
        yield engine


@pytest.fixture
async def runtime(identity_urls: tuple[str, str]) -> AsyncIterator[AsyncEngine]:
    async for engine in runtime_engine(identity_urls[1]):
        yield engine


@pytest.fixture
async def jobs_app(identity_urls: tuple[str, str]) -> AsyncIterator[App]:
    async with open_jobs_app(identity_urls[1]) as opened:
        yield opened


def _group(project: uuid.UUID | None, team: uuid.UUID, column: str, *tasks: uuid.UUID) -> Any:
    return {
        "project_id": None if project is None else str(project),
        "team_id": str(team),
        "column": column,
        "tasks": [str(task) for task in tasks],
    }


# AC6 (DEC-52.14): one job writes one `field.values_changed` row, grouped by originating scope and
# column. The payload holds identifiers only (AC-27 rule 6)
async def test_one_grouped_event_for_the_job(
    app: FastAPI, world: World, owner: AsyncEngine, runtime: AsyncEngine, jobs_app: App
) -> None:
    admin = await world.browser(app, "admin")
    field = await new_field(admin, "Count", "number")
    first = await new_task(admin, title="One")
    second = await new_task(admin, title="Two", project=None)
    for task, value in ((first, 1), (second, 2)):
        await set_value(admin, task["id"], field["key"], value)
    await convert(admin, field["id"], "text")
    before = await highest_pos(owner)
    await dispatch_and_work(runtime, jobs_app)
    (event,) = [
        row for row in await outbox_after(owner, before) if row["event_type"] != "access.changed"
    ]
    assert event["event_type"] == "field.values_changed"
    groups = sorted(event["payload"]["groups"], key=lambda group: str(group["project_id"]))
    assert groups == sorted(
        [
            _group(INTRANET, PLATFORM, "todo", uuid.UUID(first["id"])),
            _group(None, PLATFORM, "todo", uuid.UUID(second["id"])),
        ],
        key=lambda group: str(group["project_id"]),
    )
    assert "Count" not in json.dumps(event["payload"])


# AC6: the frames of one group, a project board, a team board and an open task page. Each frame
# names the column and the change only. The change request event gives no frame
def test_frames_of_a_group() -> None:
    task_id = uuid.uuid7()
    payload = {"groups": [_group(INTRANET, PLATFORM, "blocked", task_id)]}
    assert admissible("field.values_changed", payload)
    task_topic = Topic(TopicKind.TASK, task_id)
    frames = event_frames("field.values_changed", payload, only_watched(task_topic))
    scope = Scope(INTRANET, PLATFORM)
    assert [(item.topic, item.check) for item in frames] == [
        (
            Topic(TopicKind.PROJECT_BOARD, INTRANET),
            Check(board=INTRANET, changed=TaskIds.of((task_id,)), change_scope=scope),
        ),
        (
            Topic(TopicKind.TEAM_BOARD, PLATFORM),
            Check(team_board=PLATFORM, changed=TaskIds.of((task_id,)), change_scope=scope),
        ),
        (task_topic, Check(changed=TaskIds.of((task_id,)), change_scope=scope)),
    ]
    assert json.loads(frames[0].render("s")) == {
        "type": "column.changed",
        "sub": "s",
        "column": "blocked",
        "change": "detail",
    }
    assert json.loads(frames[2].render("t")) == {
        "type": "task.changed",
        "sub": "t",
        "task_id": str(task_id),
        "change": "detail",
    }
    assert event_frames("field.change_requested", {"change_id": str(task_id)}) == []


# AC6 adversarial: a group with an extra key, or a `pos`, is not admissible
def test_adversarial_group_shape() -> None:
    group = _group(INTRANET, PLATFORM, "todo", uuid.uuid7())
    assert not admissible("field.values_changed", {"groups": [{**group, "title": "x"}]})
    assert not admissible("field.values_changed", {"groups": [{**group, "pos": 1}]})
    assert not admissible("field.values_changed", {"groups": {}})


async def _move(engine: AsyncEngine, task_id: str, project: uuid.UUID) -> None:
    async with engine.begin() as connection:
        await connection.execute(
            text("UPDATE task SET project_id = :project WHERE id = :id"),
            {"project": project, "id": task_id},
        )


# AC6 (round 8, AC-27 rules 7 and 14, the I3-19 test): a task moves from a restricted project to
# a project that the team board watcher reads. The earlier frame from the restricted project is
# absent for that watcher. The project owner, who reads both, gets it. With the OR rule of
# `old_scope`, the watcher would get it
async def test_moved_task_carries_no_restricted_change(
    app: FastAPI, world: World, owner: AsyncEngine
) -> None:
    project_owner = await world.browser(app, "owner")
    task = await new_task(project_owner, title="Restricted", project=PRIVATE)
    task_id = uuid.UUID(task["id"])
    payload = {"groups": [_group(PRIVATE, PLATFORM, "todo", task_id)]}
    await _move(owner, task["id"], INTRANET)  # after the job, before the hand-off
    task_topic = Topic(TopicKind.TASK, task_id)
    frames = event_frames("field.values_changed", payload, only_watched(task_topic))
    team_frame = next(item for item in frames if item.topic.kind is TopicKind.TEAM_BOARD)
    task_frame = next(item for item in frames if item.topic.kind is TopicKind.TASK)
    async with owner.connect() as connection:
        contributor = await load_actor(connection, world.users["contributor"])
        reader = await load_actor(connection, world.users["owner"])
        assert await permitted(connection, contributor, [team_frame.check, task_frame.check]) == [
            False,
            False,
        ]
        assert await permitted(connection, reader, [team_frame.check, task_frame.check]) == [
            True,
            True,
        ]
        old_rule = Check(team_board=PLATFORM, task=task_id, old_scope=Scope(PRIVATE, PLATFORM))
        assert await permitted(connection, contributor, [old_rule]) == [True]


# AC6 adversarial: a watcher who reads the scope but not one of the changed tasks now gets no
# frame (no board fallback)
async def test_adversarial_no_board_fallback(
    app: FastAPI, world: World, owner: AsyncEngine
) -> None:
    project_owner = await world.browser(app, "owner")
    task = await new_task(project_owner, title="Moved away", project=INTRANET)
    await _move(owner, task["id"], PRIVATE)
    payload = {"groups": [_group(INTRANET, PLATFORM, "todo", uuid.UUID(task["id"]))]}
    frames = event_frames("field.values_changed", payload)
    async with owner.connect() as connection:
        contributor = await load_actor(connection, world.users["contributor"])
        assert await permitted(connection, contributor, [item.check for item in frames]) == [
            False,
            False,
        ]


# AC4 (spec 065 section g, step 4): the job timeouts include the idle backstop
def test_job_timeouts() -> None:
    assert Timeouts("2s", "120s", "5s").statements() == [
        "SET LOCAL lock_timeout = '2s'",
        "SET LOCAL statement_timeout = '120s'",
        "SET LOCAL idle_in_transaction_session_timeout = '5s'",
    ]
    with pytest.raises(ValueError, match="duration"):
        Timeouts("2s", "120s", "5s; DROP TABLE task").statements()


# AC7 (DEC-29.4, ARCHITECTURE.md 4.5): the job transaction locks `disclosure_revision` FOR SHARE,
# the project of a project field, the definition row FOR UPDATE, the `field_change` row FOR UPDATE
# (the fencing check), the task rows in ID order, then the actor row of the foreign keys and the
# outbox lock last
async def test_field_change_job_lock_order(
    app: FastAPI,
    world: World,
    owner: AsyncEngine,
    runtime: AsyncEngine,
    jobs_app: App,
    recorder: LockRecorder,
) -> None:
    project_owner = await world.browser(app, "owner")
    field = await new_field(project_owner, "Stage", "date", project=INTRANET)
    tasks = sorted([(await new_task(project_owner, title=f"Dated {n}"))["id"] for n in range(2)])
    for task_id in tasks:
        await set_value(project_owner, task_id, field["key"], "2026-12-24")
    change_id = (await convert(project_owner, field["id"], "text")).json()["id"]
    await dispatch(runtime, jobs_app)
    async with owner.connect() as connection:
        job_id = await connection.scalar(
            text("SELECT procrastinate_job_id FROM field_change WHERE id = :id"), {"id": change_id}
        )
    execution = Execution(uuid.UUID(change_id), int(job_id), 1)
    assert await claim(runtime, execution)
    recorder.clear()
    await apply_field_change(runtime, execution)
    expected = [
        (1, "disclosure_revision", "row", SHARE),
        (2, "project", INTRANET, SHARE),
        (2.5, "field_definition", uuid.UUID(field["id"]), UPDATE),
        (2.75, "field_change", uuid.UUID(change_id), UPDATE),
        *[(4, "task", uuid.UUID(task_id), NO_KEY_UPDATE) for task_id in tasks],
        (5, "user", world.users["owner"], KEY_SHARE),
        *OUTBOX,
    ]
    _check(_only_write(recorder), expected)


async def _moved_and_readable(app: FastAPI, world: World, owner: AsyncEngine) -> dict[str, Any]:
    """Two groups of one CF-10 event on the Platform team board: a task that moved from Private
    budget to Intranet refresh after the job, and a task that stayed in Intranet refresh."""
    project_owner = await world.browser(app, "owner")
    moved = await new_task(project_owner, title="Restricted", project=PRIVATE)
    stayed = await new_task(project_owner, title="Open", project=INTRANET)
    await _move(owner, moved["id"], INTRANET)
    return {
        "groups": [
            _group(PRIVATE, PLATFORM, "todo", uuid.UUID(moved["id"])),
            _group(INTRANET, PLATFORM, "blocked", uuid.UUID(stayed["id"])),
        ]
    }


# AC6 (review round 2): the moved-task case through `permitted_many()`, the set check of the team
# board screen and the access examination. The contributor fails the restricted group and passes
# the open group. The owner passes both
async def test_moved_task_through_permitted_many(
    app: FastAPI, world: World, owner: AsyncEngine
) -> None:
    payload = await _moved_and_readable(app, world, owner)
    frames = team_frames("field.values_changed", payload, only_watched(TEAM_TOPIC))
    assert [item.topic for item in frames] == [TEAM_TOPIC, TEAM_TOPIC]
    async with owner.connect() as connection:
        contributor = await load_actor(connection, world.users["contributor"])
        reader = await load_actor(connection, world.users["owner"])
        pairs = [(actor, item.check) for actor in (contributor, reader) for item in frames]
        assert await permitted_many(connection, pairs) == [False, True, True, True]


# AC6 (review round 2): the team board screen keeps one result for each frame check. The two
# groups of one event on one team board get their own results, so the restricted group never
# queues for the contributor and the open group does
async def test_moved_task_through_team_board_screen(
    app: FastAPI, world: World, owner: AsyncEngine
) -> None:
    payload = await _moved_and_readable(app, world, owner)
    topics = TopicIndex()
    subscriptions = {"c": Subscription("c", TEAM_TOPIC, 0), "o": Subscription("o", TEAM_TOPIC, 0)}
    for sub, name in (("c", "contributor"), ("o", "owner")):
        topics.add(cast(LiveConnection, _Watcher(world.users[name])), subscriptions[sub])
    event = HubEvent(uuid.uuid7(), "field.values_changed", payload)
    screen = TeamBoardScreen(owner, topics)
    await screen.prepare([event])
    restricted, open_group = team_frames(event.event_type, payload, topics.watched)
    found = {
        (sub, name): screen.result(event.event_id, subscription, item.check)
        for sub, subscription in subscriptions.items()
        for name, item in (("restricted", restricted), ("open", open_group))
    }
    assert {key: None if value is None else value.passed for key, value in found.items()} == {
        ("c", "restricted"): False,
        ("c", "open"): True,
        ("o", "restricted"): True,
        ("o", "open"): True,
    }
    assert screen.queries == 1
