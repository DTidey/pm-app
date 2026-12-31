"""AT-102 with the grant removal route -- packet 158 AC9.

C / P (AT-102, AC-27 rules 5, 18 and 24): the 06 index places the grant removal part of AT-102
in Increment 4. Packet 080 removes the last route to Research pipeline with a membership removal
at the three points. This module reruns those cases with the removal of the Platform team grant
through `DELETE /api/v1/projects/{project_id}/grants/{grant_id}`. The commit clock then starts at
the commit of the grant row delete.
"""

from __future__ import annotations

from typing import Any

import pytest
from fastapi import FastAPI
from sqlalchemy.engine import Connection

import test_live_i2_gap_handoff as handoff
from access_support import World
from admin_support import PLATFORM
from grant_support import grant_id, remove_grant
from subscription_support import RESEARCH
from test_live_i2_gap_handoff import CommitClock, commit_clock, url  # noqa: F401 (fixtures)


async def _remove_by_grant_route(app: FastAPI, world: World) -> None:
    """The administrator removes the Platform team grant: the last route of the contributor."""
    admin = await world.browser(app, "admin")
    grant = await grant_id(world, RESEARCH, team=PLATFORM)
    assert (await remove_grant(admin, RESEARCH, grant)).status == 204


def _grant_delete(self: CommitClock, conn: Connection, cursor: Any, sql: str, *args: Any) -> None:
    if sql.lstrip().upper().startswith("DELETE FROM PROJECT_ACCESS_GRANT"):
        conn.info["membership_removal"] = True


@pytest.fixture(autouse=True)
def grant_route(monkeypatch: pytest.MonkeyPatch) -> None:
    """The removal of the packet 080 cases goes through the grant route, and the clock follows
    the grant row delete. Autouse, so it runs before `commit_clock` binds its hooks."""
    monkeypatch.setattr(handoff, "_remove", _remove_by_grant_route)
    monkeypatch.setattr(CommitClock, "statement", _grant_delete)


# AT-102.1, AT-102.8 (point 1) through the grant route
async def test_at102_1_8_grant_route_after_first_check(
    app: FastAPI,
    world: World,
    url: str,  # noqa: F811
    commit_clock: CommitClock,  # noqa: F811
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    await handoff.test_at102_1_at102_8_revocation_after_first_check(
        app, world, url, commit_clock, monkeypatch
    )


# AT-102.11 (point 2) through the grant route: queued frames get no grace
async def test_at102_11_grant_route_queued_frames(
    app: FastAPI,
    world: World,
    url: str,  # noqa: F811
    commit_clock: CommitClock,  # noqa: F811
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    await handoff.test_at102_11_queued_frames_get_no_grace_from_old_revision(
        app, world, url, commit_clock, monkeypatch
    )


# AT-102.9 (point 2) through the grant route: queued events close within 5 seconds
async def test_at102_9_grant_route_queued_events(
    app: FastAPI,
    world: World,
    url: str,  # noqa: F811
    commit_clock: CommitClock,  # noqa: F811
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    await handoff.test_at102_9_queued_events_close_within_5s_of_commit(
        app, world, url, commit_clock, monkeypatch
    )


# AT-102.4, AT-102.10 (point 3) through the grant route: the fan-out is stopped
async def test_at102_4_10_grant_route_stopped_fan_out(
    app: FastAPI,
    world: World,
    url: str,  # noqa: F811
    commit_clock: CommitClock,  # noqa: F811
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    await handoff.test_at102_4_at102_10_event_during_stopped_fan_out(
        app, world, url, commit_clock, monkeypatch
    )


# AT-102.7 through the grant route: a stalled examination still closes within 5 seconds
async def test_at102_7_grant_route_stalled_examination(
    app: FastAPI,
    world: World,
    url: str,  # noqa: F811
    commit_clock: CommitClock,  # noqa: F811
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    await handoff.test_at102_7_stalled_examination_closes_within_5s_of_commit(
        app, world, url, commit_clock, monkeypatch
    )
