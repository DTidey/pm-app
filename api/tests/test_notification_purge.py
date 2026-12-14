"""The 90-day notification purge and its inbox events -- packet 031 AC8 and AC9.

C (NT-03): notification retention is 90 days. Deleting notifications does not delete task
activity. C (DEC-45.17): the API process runs the purge at start-up and every hour, with the
outbox purge of packet 026. The operator command `notifications-purge` runs the same function.

DEC-45 build-plan condition 2 (NT-03, RT-04): the purge publishes `notifications.changed` through
the outbox in its own transaction, one event for each recipient whose inbox showed a deleted row
(AC-27 rule 13: the event names only that recipient). No client transport exists yet (packets
027 and 028), so the tests use the hub test interface of packet 026. The end-to-end check on a
connected browser inbox is a follow-up of packets 028 and 032.
"""

from __future__ import annotations

import asyncio
import logging
import uuid
from collections.abc import AsyncIterator
from typing import Any

import pytest
from sqlalchemy import Engine
from sqlalchemy.exc import OperationalError
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine, create_async_engine

from access_support import LIMITS, World, value
from detail_support import PRIVATE, RESEARCH
from inbox_support import leave_platform, notify
from lock_wait_support import backend_pid, wait_until_blocked_by
from outbox_support import HubProbe, highest_pos, outbox_after, running_hub
from pm.live import purge as live_purge
from pm.live.hub import HubEvent
from pm.live.stats import LiveStats
from pm.modules.notifications import purge as purge_module
from pm.modules.notifications.purge import purge_notifications, run_notification_purge
from pm.operator import __main__ as operator_main
from pm.operator.__main__ import main

OLD, YOUNG = "91 days", "89 days"


@pytest.fixture
async def runtime(identity_urls: tuple[str, str]) -> AsyncIterator[AsyncEngine]:
    engine = create_async_engine(identity_urls[1])
    yield engine
    await engine.dispose()


async def _exists(world: World, notification_id: uuid.UUID) -> bool:
    found = await value(
        world.engine, "SELECT count(*) FROM notification WHERE id = :id", id=notification_id
    )
    return bool(found)


async def _purge(engine: AsyncEngine) -> tuple[int, int]:
    async with engine.begin() as connection:
        return await purge_notifications(connection)


def _inbox_events(probe: HubProbe) -> list[dict[str, Any]]:
    return [
        dict(message.payload)
        for message in probe.messages
        if isinstance(message, HubEvent) and message.event_type == "notifications.changed"
    ]


# AC8 (NT-03): as the runtime role, a row 91 days old goes and a row 89 days old stays. The
# activity row of the deleted notification stays.
async def test_purge_boundary_as_runtime_role(world: World, runtime: AsyncEngine) -> None:
    old, old_task = await notify(world, "contributor", "Old", age=OLD)
    young, _ = await notify(world, "contributor", "Young", age=YOUNG)
    assert await _purge(runtime) == (1, 1)
    assert not await _exists(world, old)
    assert await _exists(world, young)
    activity = await value(
        world.engine, "SELECT count(*) FROM activity WHERE task_id = :t", t=old_task
    )
    assert activity == 1


# AC8 (NT-03): the cutoff is exactly 2,160 hours, independent of the session time zone
async def test_purge_exact_cutoff(world: World, runtime: AsyncEngine) -> None:
    over, _ = await notify(world, "contributor", "Over", age="2160 hours 1 minute")
    under, _ = await notify(world, "contributor", "Under", age="2159 hours 59 minutes")
    async with runtime.begin() as connection:
        await connection.exec_driver_sql("SET LOCAL TIME ZONE 'Europe/London'")
        assert (await purge_notifications(connection))[0] == 1
    assert not await _exists(world, over)
    assert await _exists(world, under)


# AC8 (DEC-45.17): the hourly timer of packet 026 runs the notification purge at start-up and
# then every interval, after the outbox purge, and logs the number of deleted rows
async def test_timer_runs_with_the_outbox_purge(
    world: World,
    runtime: AsyncEngine,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    old, _ = await notify(world, "contributor", "Old", age=OLD)
    monkeypatch.setattr(live_purge, "PURGE_INTERVAL_SECONDS", 0.05)
    caplog.set_level(logging.INFO)
    task = asyncio.create_task(live_purge.run_purges(runtime, LIMITS, LiveStats()))
    try:
        async with asyncio.timeout(10):
            while sum("Notification purge" in r.message for r in caplog.records) < 2:
                await asyncio.sleep(0.02)
    finally:
        task.cancel()
        await asyncio.gather(task, return_exceptions=True)
    assert not await _exists(world, old)
    lines = [r.message for r in caplog.records if "purge" in r.message]
    assert lines[0].startswith("Outbox purge deleted")
    assert lines[1] == "Notification purge deleted 1 rows and published 1 inbox events"
    assert "Notification purge deleted 0 rows and published 0 inbox events" in lines[2:]


# AC8 adversarial: a failed notification purge logs the error class only, and the timer goes on
async def test_failed_run_logs_class_only(
    runtime: AsyncEngine, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    async def broken(_connection: AsyncConnection) -> tuple[int, int]:
        raise OperationalError("DELETE FROM notification", {}, Exception("secret detail"))

    monkeypatch.setattr(purge_module, "purge_notifications", broken)
    caplog.set_level(logging.INFO, logger="pm.modules.notifications.purge")
    await run_notification_purge(runtime)
    messages = [r.getMessage() for r in caplog.records]
    assert messages == ["Notification purge failed (OperationalError). Next run in 1 hour"]


# AC8 (DEC-45.17): the operator command runs the same function and prints the counts
async def test_operator_command(
    world: World, identity_urls: tuple[str, str], monkeypatch: pytest.MonkeyPatch, capsys: Any
) -> None:
    old, _ = await notify(world, "contributor", "Old", age=OLD)
    monkeypatch.setenv("PM_MIGRATION_DATABASE_URL", identity_urls[0])
    monkeypatch.setenv("PM_OIDC_ISSUER", "https://issuer.test.invalid")
    monkeypatch.setenv("PM_ENVIRONMENT", "test")
    assert await asyncio.to_thread(main, ["notifications-purge"]) == 0
    assert not await _exists(world, old)
    out = capsys.readouterr().out
    assert "notifications-purge: deleted 1 notifications, published 1 inbox events" in out


# AC9 (condition 2, AC-27 rule 13): a connected hub listener receives exactly one event for each
# recipient whose inbox showed a deleted row, and none for other users
async def test_purge_publishes_one_event_per_recipient(world: World, runtime: AsyncEngine) -> None:
    for title in ("Old 1", "Old 2"):
        await notify(world, "contributor", title, age=OLD)
    await notify(world, "owner", "Old owner", age=OLD)
    await notify(world, "admin", "Young admin", age=YOUNG)  # not affected
    async with running_hub(runtime) as probe:
        assert await _purge(runtime) == (3, 2)
        await probe.until(lambda: len(_inbox_events(probe)) >= 2)
        await asyncio.sleep(1.2)  # one more hub read: no further event arrives
        events = _inbox_events(probe)
    recipients = sorted([world.users["contributor"], world.users["owner"]])
    assert events == [{"user_id": str(user_id)} for user_id in recipients]


# AC9 adversarial (NT-02): a recipient whose deleted rows all belong to tasks that the recipient
# cannot read now saw no change, so gets no event. The rows go all the same.
async def test_adversarial_unreadable_rows_publish_nothing(
    world: World, runtime: AsyncEngine
) -> None:
    hidden, _ = await notify(world, "contributor", "Private", project=PRIVATE, age=OLD)
    gone, _ = await notify(world, "stranger", "Research", project=RESEARCH, age=OLD)
    await leave_platform(world, "contributor")  # no effect on the stranger, who never had access
    start = await highest_pos(world.engine)
    assert await _purge(runtime) == (2, 0)
    assert not await _exists(world, hidden) and not await _exists(world, gone)
    assert await outbox_after(world.engine, start) == []


# AC9 adversarial: a rolled-back purge deletes nothing and publishes nothing
async def test_adversarial_rolled_back_purge(world: World, runtime: AsyncEngine) -> None:
    old, _ = await notify(world, "contributor", "Old", age=OLD)
    start = await highest_pos(world.engine)
    async with running_hub(runtime) as probe:
        async with runtime.connect() as connection:
            transaction = await connection.begin()
            assert await purge_notifications(connection) == (1, 1)
            await transaction.rollback()
        await asyncio.sleep(1.2)
        assert _inbox_events(probe) == []
    assert await _exists(world, old)
    assert await outbox_after(world.engine, start) == []


# AC9 adversarial: a suspended recipient gets no event, because no session can show the inbox
async def test_adversarial_suspended_recipient(world: World, runtime: AsyncEngine) -> None:
    await notify(world, "suspended", "Old", age=OLD)
    start = await highest_pos(world.engine)
    assert await _purge(runtime) == (1, 0)
    assert await outbox_after(world.engine, start) == []


# AC8: the purge takes `disclosure_revision` FOR SHARE first (DEC-29.4). An access change that
# holds it FOR UPDATE makes the purge wait. Packet 052: the test waits for a backend that the
# access change blocks, not for a fixed time.
async def test_purge_waits_for_an_access_change(
    world: World, runtime: AsyncEngine, clean_identity: Engine
) -> None:
    await notify(world, "contributor", "Old", age=OLD)
    async with world.engine.connect() as connection:
        transaction = await connection.begin()
        await connection.exec_driver_sql("SELECT value FROM disclosure_revision FOR UPDATE")
        holder_pid = await backend_pid(connection)
        purge = asyncio.create_task(_purge(runtime))
        await wait_until_blocked_by(world.engine, holder_pid)
        assert not purge.done()
        await transaction.commit()
    assert await asyncio.wait_for(purge, 10) == (1, 1)


# AC8 adversarial (round 3, OPS-04): a database failure of the operator command prints the error
# class only and exits nonzero. The driver text, with its marker, never reaches the output.
async def test_operator_command_failure_prints_class_only(
    identity_urls: tuple[str, str], monkeypatch: pytest.MonkeyPatch, capsys: Any
) -> None:
    marker = "secret-diagnostic-7f3a"

    async def broken(_connection: AsyncConnection) -> tuple[int, int]:
        raise OperationalError("DELETE FROM notification", {}, Exception(marker))

    monkeypatch.setattr(operator_main, "purge_notifications", broken)
    monkeypatch.setenv("PM_MIGRATION_DATABASE_URL", identity_urls[0])
    monkeypatch.setenv("PM_OIDC_ISSUER", "https://issuer.test.invalid")
    monkeypatch.setenv("PM_ENVIRONMENT", "test")
    code = await asyncio.to_thread(main, ["notifications-purge"])
    out, err = capsys.readouterr()
    assert code == operator_main.EXIT_REFUSED
    assert marker not in out + err
    assert err == "notifications-purge: failed (OperationalError)\n"
