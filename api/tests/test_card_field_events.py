"""`column.changed` for card field changes -- packet 102 AC4 and AC5.

Spec 065 section f (New, P by DEC-52.16): a change of "show on cards" or of `card_field_keys` is
no access change. It writes `column.changed`, so open boards refetch and show the new card fields.
AC-29 rule 2 (C): only views that the change affects get the event. A `card_field_keys` change
reaches that project's board only, never a team board or another project board. AC-27 rules 2,
6 and 14 (C): each frame passes the board read check and holds identifiers and a coarse change
type only. AT-56 (display part), AT-84 (live board refetch) and AT-107 (team board part).

Fixture: the owner and the contributor are members of Platform. Platform has a team grant to
Research pipeline. Private budget is restricted to the owner.
"""

from __future__ import annotations

import json
import uuid
from collections.abc import AsyncIterator
from typing import Any

import pytest
from fastapi import FastAPI

from access_support import World
from admin_support import DATA, PLATFORM
from card_value_support import flag, set_card_keys, shown_setup
from field_support import act, card_fields, create_field, edit_field, promote
from live_support import live_client
from outbox_support import highest_pos, outbox_after
from pm.live.checks import Check
from pm.live.fanout import event_frames, only_watched
from pm.live.topics import Topic, TopicKind
from subscription_support import (
    INTRANET,
    PRIVATE,
    RESEARCH,
    board,
    clean,
    frames_for,
    next_frame,
    running,
    subscribed,
    token_of,
)
from value_support import field

COLUMNS = ["todo", "in_progress", "blocked", "done"]
EVERY_BOARD = {"boards": ["project", "team"], "change": "fields"}


def project_event(project: uuid.UUID) -> dict[str, Any]:
    return {"boards": ["project"], "change": "fields", "project_id": str(project)}


def team(team_id: uuid.UUID) -> str:
    return f"team-board:{team_id}"


def refetch(sub: str) -> list[dict[str, Any]]:
    """The four frames of a card field change on one board, one for each column."""
    return [
        {"type": "column.changed", "sub": sub, "column": column, "change": "fields"}
        for column in COLUMNS
    ]


async def events_of(world: World, call: Any) -> list[dict[str, Any]]:
    pos = await highest_pos(world.engine)
    result = await call
    assert result.status in (200, 201), result.body
    return [
        {"event_type": row["event_type"], **row["payload"]}
        for row in await outbox_after(world.engine, pos)
    ]


def column_event(payload: dict[str, Any]) -> dict[str, Any]:
    return {"event_type": "column.changed", **payload}


# ---- AC4: the outbox events of the field writes ----


# AC4: a new organisation field with "show on cards" on adds an entry to `card_fields`, so its
# create writes one event for every board. A create with the flag off writes none.
async def test_create_on_cards_writes_board_event(app: FastAPI, world: World) -> None:
    admin = await world.browser(app, "admin")
    shown = create_field(admin, "Shown", "text", show_on_cards=True)
    assert await events_of(world, shown) == [column_event(EVERY_BOARD)]
    assert await events_of(world, create_field(admin, "Plain", "text")) == []
    project = create_field(admin, "Project", "text", RESEARCH)
    assert await events_of(world, project) == []


# AC4: "show on cards" on and off of an active organisation field writes one event for every
# board, without a task. A label change, an unchanged flag and a retired field write none.
async def test_show_on_cards_writes_board_event(app: FastAPI, world: World) -> None:
    admin = await world.browser(app, "admin")
    created = await field(admin, "text", label="Org")
    on = await events_of(world, edit_field(admin, created["id"], {"show_on_cards": True}, 1))
    assert on == [column_event(EVERY_BOARD)]
    off = await events_of(world, edit_field(admin, created["id"], {"show_on_cards": False}, 2))
    assert off == [column_event(EVERY_BOARD)]
    assert await events_of(world, edit_field(admin, created["id"], {"label": "New"}, 3)) == []
    unchanged = edit_field(admin, created["id"], {"show_on_cards": False}, 4)
    assert await events_of(world, unchanged) == []
    assert (await act(admin, created["id"], "retire")).status == 200
    retired = edit_field(admin, created["id"], {"show_on_cards": True}, 5)
    assert await events_of(world, retired) == []


# AC4 (AC-29 rule 2): a `card_field_keys` change writes one event for that project board only.
# The same keys again write nothing.
async def test_card_keys_write_project_event(app: FastAPI, world: World) -> None:
    admin = await world.browser(app, "admin")
    found = await shown_setup(admin)
    keys = [found["other"]["key"]]
    changed = await events_of(world, _put(admin, keys))
    assert changed == [column_event(project_event(RESEARCH))]
    assert await events_of(world, _put(admin, keys)) == []
    assert await events_of(world, _put(admin, [])) == [column_event(project_event(RESEARCH))]


def _put(admin: Any, keys: list[str]) -> Any:
    return card_fields(admin, RESEARCH, keys)


# AC4: a promotion removes the key from `card_field_keys`. A chosen field writes the project
# board event before `access.changed`. A field that was not chosen writes `access.changed` only.
async def test_promotion_of_chosen_field(app: FastAPI, world: World) -> None:
    admin = await world.browser(app, "admin")
    found = await shown_setup(admin)
    chosen = await events_of(world, promote(admin, found["chosen"]["id"], 1))
    assert [row["event_type"] for row in chosen] == ["column.changed", "access.changed"]
    assert chosen[0] == column_event(project_event(RESEARCH))
    other = await events_of(world, promote(admin, found["other"]["id"], 1))
    assert [row["event_type"] for row in other] == ["access.changed"]


# ---- AC4: the fan-out ----


def _topics(frames: list[Any]) -> list[tuple[Topic, Check]]:
    return [(item.topic, item.check) for item in frames]


def _watched(kind: TopicKind) -> list[Topic]:
    projects = [Topic(TopicKind.PROJECT_BOARD, p) for p in (RESEARCH, INTRANET)]
    teams = [Topic(TopicKind.TEAM_BOARD, t) for t in (PLATFORM, DATA)]
    return {TopicKind.PROJECT_BOARD: projects, TopicKind.TEAM_BOARD: teams}.get(kind, [])


# AC4 (AC-29 rule 2): a project event gives four frames to its project board only, with the
# board read check. No team board and no other project board gets a frame.
def test_project_event_fans_out_to_its_board() -> None:
    frames = event_frames("column.changed", project_event(RESEARCH), _watched)
    topic = Topic(TopicKind.PROJECT_BOARD, RESEARCH)
    assert _topics(frames) == [(topic, Check(board=RESEARCH))] * 4
    rendered = [json.loads(item.render("s")) for item in frames]
    assert rendered == refetch("s")


# AC4: an organisation event gives four frames to every watched project and team board. A team
# board frame checks the team board read (AC-18).
def test_organisation_event_fans_out_to_every_board() -> None:
    frames = event_frames("column.changed", EVERY_BOARD, _watched)
    expected = []
    for topic in _watched(TopicKind.PROJECT_BOARD) + _watched(TopicKind.TEAM_BOARD):
        if topic.kind is TopicKind.PROJECT_BOARD:
            check = Check(board=topic.id)
        else:
            check = Check(team_board=topic.id)
        expected += [(topic, check)] * 4
    assert _topics(frames) == expected
    assert event_frames("column.changed", EVERY_BOARD) == []  # no watcher, no frame


# AC4 adversarial: `only_watched()`, the `watched` argument that the drain passes, limits an
# all-boards event to its one topic. A task topic never gets a card field frame. This test does
# not run the drain query (`AccessWatcher._frame_statement`). That query selects by `project_id`
# or `team_id`, so it never selects an all-boards event (spec 102, "Design").
def test_only_watched_limits_frames_to_one_topic() -> None:
    own = Topic(TopicKind.TEAM_BOARD, PLATFORM)
    frames = event_frames("column.changed", EVERY_BOARD, only_watched(own))
    assert {item.topic for item in frames} == {own}
    task = Topic(TopicKind.TASK, uuid.uuid7())
    assert event_frames("column.changed", EVERY_BOARD, only_watched(task)) == []
    other = Topic(TopicKind.PROJECT_BOARD, INTRANET)
    named = event_frames("column.changed", project_event(RESEARCH), only_watched(other))
    assert {item.topic for item in named} == {Topic(TopicKind.PROJECT_BOARD, RESEARCH)}


# ---- AC5: the live boards ----


@pytest.fixture
async def url(app: FastAPI) -> AsyncIterator[str]:
    async with running(app) as found:
        yield found


# AC5 (AC-29 rule 2, AT-107 team board part): a `card_field_keys` change of Research reaches the
# open Research board only. The Platform team board and the Intranet board get no frame.
async def test_card_keys_reach_project_board_only(app: FastAPI, world: World, url: str) -> None:
    admin = await world.browser(app, "admin")
    found = await shown_setup(admin)
    token = await token_of(world, app, "contributor")
    async with live_client(url, token) as client:
        await subscribed(client, "r", board(RESEARCH))
        await subscribed(client, "i", board(INTRANET))
        await subscribed(client, "t", team(PLATFORM))
        await set_card_keys(admin, RESEARCH, [found["other"]["key"]])
        received = [await next_frame(client) for _ in COLUMNS]
        received += await frames_for(client, 1.0)
    assert received == refetch("r")
    assert clean(received)


# AC5 (AT-84, RT-01): "show on cards" of an organisation field reaches every open board of the
# reader: the project board and the team board, four frames each.
async def test_show_on_cards_reaches_every_board(app: FastAPI, world: World, url: str) -> None:
    admin = await world.browser(app, "admin")
    created = await field(admin, "text", label="Org")
    token = await token_of(world, app, "contributor")
    async with live_client(url, token) as client:
        await subscribed(client, "r", board(RESEARCH))
        await subscribed(client, "t", team(PLATFORM))
        await flag(admin, created, True)
        received = [await next_frame(client) for _ in range(8)]
        received += await frames_for(client, 1.0)
    assert sorted(received, key=json.dumps) == sorted(refetch("r") + refetch("t"), key=json.dumps)


# AC5 adversarial (AC-29 rule 2, AC-18): the owner watches Private budget. The contributor cannot
# subscribe to it and watches the Platform team board. A change of the Private card keys reaches
# the owner only. The check before send is not exercised here: the contributor has no Private
# subscription.
async def test_card_keys_of_restricted_project(app: FastAPI, world: World, url: str) -> None:
    admin = await world.browser(app, "admin")
    private = await field(admin, "text", PRIVATE, label="Private")
    owner = await token_of(world, app, "owner")
    contributor = await token_of(world, app, "contributor")
    async with live_client(url, owner) as watcher, live_client(url, contributor) as other:
        await subscribed(watcher, "p", board(PRIVATE))
        await subscribed(other, "t", team(PLATFORM))
        await set_card_keys(admin, PRIVATE, [private["key"]])
        received = [await next_frame(watcher) for _ in COLUMNS]
        assert await frames_for(other, 1.0) == []
    assert received == refetch("p")
