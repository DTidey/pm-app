"""Increment 3 gap tests, part B: due dates, priority and labels are custom fields only -- packet
121.

AT-99.15, AT-99.16 and AT-99.19 (DEC-21, CF-15 note). Main has no reminder feature and no built-in
due date, priority or labels (catalogue open item 17), so these tests check the absence exactly as
each case states it. Fixture I3DATA: the access fixture with the demo fixture and the FIX-01
Increment 3 data of packet 112. The reference time of the seed is 40 days ago, so every "Due date"
of the fixture (10 days before the reference to 30 days after it) has passed when the test reads.
"""

from __future__ import annotations

import datetime
from collections.abc import AsyncIterator
from typing import Any

import pytest
from fastapi import FastAPI
from procrastinate import App
from sqlalchemy.ext.asyncio import AsyncEngine

from access_support import TEST_ISSUER, World, value
from detail_support import DETAIL_KEYS, PLATFORM, read_task
from field_change_support import dispatch_and_work, runtime_engine
from filter_support import assign_rows
from inbox_support import inbox
from outbox_support import highest_pos, types_after
from pm.modules.notifications.enums import NotificationKind
from pm.operator.demo_fixture import demo_project_id, lock_demo_columns
from pm.operator.demo_fixture import seed_demo_fixture as seed_demo
from pm.operator.increment3_fixture import (
    lock_increment3_columns,
    seed_increment3_fixture,
    task_ids,
)
from pm.worker.app import app as worker_app
from task_support import BOARD_CARD_KEYS
from team_board_support import TEAM_CARD_KEYS
from worker_support import clean_worker_tables, open_jobs_app

DUE, PRIORITY, LABELS = "f_fx0004", "f_fx0005", "f_fx0006"
LABEL_OF = {DUE: "Due date", PRIORITY: "Priority", LABELS: "Labels"}
REFERENCE = datetime.datetime.now(datetime.UTC).replace(microsecond=0) - datetime.timedelta(days=40)
BUILTIN_WORDS = ("due", "priority", "label")
WEBSITE = demo_project_id("Website relaunch")
ASSIGNEES = ("owner", "contributor")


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


async def _seed(world: World) -> dict[str, Any]:
    """Seed I3DATA at REFERENCE. Return each task ID with a "Due date" and its due date."""
    async with world.engine.begin() as connection:
        await lock_demo_columns(connection)
        await lock_increment3_columns(connection)
        await seed_demo(connection, world.users, world.users["admin"])
        await seed_increment3_fixture(connection, world.users, TEST_ISSUER, REFERENCE)
    found = await value(
        world.engine,
        "SELECT json_object_agg(id, custom_values ->> 'f_fx0004') FROM task"
        " WHERE custom_values ? 'f_fx0004'",
    )
    return dict(found)


def _check_dates(due: dict[str, str]) -> None:
    """The fixture holds a past, a today and a near "Due date" at the reference, and every one of
    them has passed now."""
    days = {(datetime.date.fromisoformat(d) - REFERENCE.date()).days for d in due.values()}
    assert {-10, -3, 0, 14, 30} <= days
    today = datetime.datetime.now(datetime.UTC).date()
    assert all(datetime.date.fromisoformat(d) < today for d in due.values())


# AT-99.15, AT-99.16 (DEC-21, CF-15 note): tasks with assignees and a past, a today and a near
# "Due date". After the dates pass, the relay and the worker run every due job of main, with the
# two periodic jobs of every minute. No deadline reminder exists for any of the tasks: no
# notification row refers to them, the inbox of each assignee holds no item for them, the worker
# wrote no event, no job names them, and main has no reminder notification kind and no reminder
# job. The assignments are fixture rows, so they write no assignment notification.
async def test_at99_15_at99_16_passed_due_dates_create_no_reminder(
    app: FastAPI, world: World, owner: AsyncEngine, runtime: AsyncEngine, jobs_app: App
) -> None:
    due = await _seed(world)
    _check_dates(due)
    for task in due:
        await assign_rows(world, task, *ASSIGNEES)
    pos = await highest_pos(owner)
    await dispatch_and_work(runtime, jobs_app)
    ran = await value(
        owner,
        "SELECT coalesce(json_agg(DISTINCT task_name), '[]') FROM procrastinate_jobs"
        " WHERE status = 'succeeded'",
    )
    assert set(ran) == {"reconcile_field_changes", "retry_stalled_jobs"}  # the minute jobs
    assert await types_after(owner, pos) == []
    tasks = list(due)
    count = await value(
        owner,
        "SELECT count(*) FROM notification WHERE task_id::text = ANY(:ids)",
        ids=tasks,
    )
    assert count == 0
    named = await value(
        owner,
        "SELECT count(*) FROM procrastinate_jobs WHERE EXISTS"
        " (SELECT 1 FROM unnest(CAST(:ids AS text[])) AS i WHERE args::text LIKE '%' || i || '%')",
        ids=tasks,
    )
    assert named == 0
    for name in ASSIGNEES:
        browser = await world.browser(app, name)
        result = await inbox(browser, "state=all")
        assert result.status == 200, result.body
        assert [item for item in result.json()["items"] if item["task"]["id"] in due] == []
    assert {kind.value for kind in NotificationKind} == {"assignment", "status", "comment"}
    for word in ("remind", "deadline", "due"):
        assert [name for name in worker_app.tasks if word in name.lower()] == []


def _cards(board: dict[str, Any]) -> list[dict[str, Any]]:
    return [item for column in board["columns"] for item in column["items"]]


def _builtin_names(record: dict[str, Any]) -> list[str]:
    """The top-level keys that name a due date, a priority or labels. The custom field entries
    (`custom_fields`, `card_values`) are lists below these keys, so they are not counted. Packet
    157: `archive_labels` is the D-06 archive state of spec 147, not a built-in labels field."""
    found = [key for key in record if any(word in key.lower() for word in BUILTIN_WORDS)]
    return [key for key in found if key != "archive_labels"]


def _as_custom_fields(card_fields: list[dict[str, Any]]) -> dict[str, tuple[str, str]]:
    return {f["key"]: (f["label"], f["tier"]) for f in card_fields if f["key"] in LABEL_OF}


# AT-99.19 (DEC-21, CF-15 note): tasks with "Due date", "Priority" and "Labels" values. The task
# detail and the board cards show the values only as organisation custom fields. The task detail
# and each card have exactly the keys of main, and no top-level key of them names a due date, a
# priority or labels. Only the custom field entries carry those names.
async def test_at99_19_values_only_as_custom_fields(
    app: FastAPI, world: World, owner: AsyncEngine
) -> None:
    await _seed(world)
    browser = await world.browser(app, "owner")
    task = str(task_ids()["Agree the page list"])
    stored = await value(owner, "SELECT custom_values FROM task WHERE id = :id", id=task)
    detail = (await read_task(browser, task)).json()
    assert set(detail) == DETAIL_KEYS
    assert _builtin_names(detail) == []  # independent of DETAIL_KEYS
    shown = {i["key"]: i for i in detail["custom_fields"] if i["key"] in LABEL_OF}
    assert {k: (i["label"], i["tier"], i["value"]) for k, i in shown.items()} == {
        k: (label, "organisation", stored[k]) for k, label in LABEL_OF.items()
    }
    reads = [
        (f"/api/v1/projects/{WEBSITE}/board", BOARD_CARD_KEYS),
        (f"/api/v1/teams/{PLATFORM}/board", TEAM_CARD_KEYS),
    ]
    for path, keys in reads:
        result = await browser.send("GET", path)
        assert result.status == 200, result.body
        body = result.json()
        expected = {k: (label, "organisation") for k, label in LABEL_OF.items()}
        assert _as_custom_fields(body["card_fields"]) == expected
        cards = {card["id"]: card for card in _cards(body)}
        assert all(set(card) == keys for card in cards.values())
        assert [_builtin_names(card) for card in cards.values()] == [[]] * len(cards)
        values = {v["key"]: v["value"] for v in cards[task]["card_values"]}
        assert {k: values[k] for k in LABEL_OF} == {k: stored[k] for k in LABEL_OF}
