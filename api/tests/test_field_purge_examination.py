"""The field purges of the access examination -- packet 100 AC8.

Spec 065 section f, "Purges after a field or role change" (C, AC-29 rule 2, AC-27 rule 17): a
field retirement sends `view.refetch` only to the open views that showed the field. A task page
shows every active field of its task. Before I3-17 a board showed a field only on its cards: an
organisation field with "show on cards", or a project custom field in `card_field_keys`. Packet
109 (I3-17) adds the board filters and Sort by, so every type except long text is eligible on a
board that offers the field. A team board never shows a project field (CF-06, AC-24 rule 7). A
`contributors_only` change sends no control frame (AC-25 rule 8). AT-107 (field part), AT-57
(retire and restore).

Fixture: the contributor is a member of Platform. Platform has a team grant to Research pipeline.
"""

from __future__ import annotations

import uuid
from collections.abc import AsyncIterator
from types import SimpleNamespace
from typing import Any, cast

import pytest
from fastapi import FastAPI
from sqlalchemy import event

from access_support import World, run, value
from admin_support import PLATFORM
from card_value_support import flag, set_card_keys
from detail_support import new_task
from field_support import act, edit_field
from live_support import live_client
from pm.live.access import AccessWatcher
from pm.live.registry import LiveRegistry
from pm.live.topics import Subscription, Topic, TopicKind
from subscription_support import (
    INTRANET,
    RESEARCH,
    board,
    frames_for,
    running,
    subscribed,
    task_topic,
    token_of,
)
from value_support import field

EXAMINATION_SECONDS = 2.5  # the examination runs within the 5-second bound (AC-27 rule 18)


@pytest.fixture
async def url(app: FastAPI) -> AsyncIterator[str]:
    async with running(app) as found:
        yield found


def team(team_id: uuid.UUID) -> str:
    return f"team-board:{team_id}"


def refetched(frames: list[dict[str, Any]]) -> set[str]:
    """The subscriptions that got `view.refetch`. Every frame must be one."""
    assert all(set(frame) == {"type", "sub"} for frame in frames), frames
    assert all(frame["type"] == "view.refetch" for frame in frames), frames
    subs = [frame["sub"] for frame in frames]
    assert len(subs) == len(set(subs)), frames  # one frame for each view
    return set(subs)


async def _views(app: FastAPI, world: World) -> dict[str, Any]:
    """An Intranet task, a Research task, and the contributor's token."""
    owner = await world.browser(app, "owner")
    return {
        "intranet": await new_task(owner, title="Intranet task"),
        "research": await new_task(owner, project=RESEARCH, title="Research task"),
        "token": await token_of(world, app, "contributor"),
    }


async def _retire(admin: Any, definition: dict[str, Any], verb: str = "retire") -> None:
    result = await act(admin, definition["id"], verb)
    assert result.status == 200, result.body


# AC8 (AT-107 field part, AT-57): a retired organisation field with "show on cards" leaves an
# open task page and every open board card. A restore brings it back the same way.
async def test_at107_retired_card_field_leaves_task_page_and_boards(
    app: FastAPI, world: World, url: str
) -> None:
    admin = await world.browser(app, "admin")
    shown = await flag(admin, await field(admin, "text", label="Shown"), True)
    views = await _views(app, world)
    async with live_client(url, views["token"]) as client:
        await subscribed(client, "p", task_topic(views["intranet"]["id"]))
        await subscribed(client, "b", board(RESEARCH))
        await subscribed(client, "t", team(PLATFORM))
        await _retire(admin, shown)
        retired = await frames_for(client, EXAMINATION_SECONDS)
        await _retire(admin, shown, "restore")
        restored = await frames_for(client, EXAMINATION_SECONDS)
    assert refetched(retired) == {"p", "b", "t"}
    assert refetched(restored) == {"p", "b", "t"}


# AC8 (AT-107, AC-24 rule 7): a retired Research field in `card_field_keys` leaves the Research
# task page and the Research board. The team board, the Intranet board and the Intranet task
# page get no control frame.
async def test_at107_retired_project_field_reaches_its_project_only(
    app: FastAPI, world: World, url: str
) -> None:
    admin = await world.browser(app, "admin")
    chosen = await field(admin, "text", RESEARCH, label="Chosen")
    await set_card_keys(admin, RESEARCH, [chosen["key"]])
    views = await _views(app, world)
    async with live_client(url, views["token"]) as client:
        await subscribed(client, "rp", task_topic(views["research"]["id"]))
        await subscribed(client, "ip", task_topic(views["intranet"]["id"]))
        await subscribed(client, "rb", board(RESEARCH))
        await subscribed(client, "ib", board(INTRANET))
        await subscribed(client, "t", team(PLATFORM))
        await _retire(admin, chosen)
        frames = await frames_for(client, EXAMINATION_SECONDS)
    assert refetched(frames) == {"rp", "rb"}


# Packet 109 AC9 (spec 065 round 7): a Research number field that is not in `card_field_keys`
# is in the Research board filters and Sort by from I3-17 on. Its retirement now reaches the
# Research board too. The team board never offers it (AC-24 rule 7).
async def test_retired_project_field_off_cards_reaches_its_board(
    app: FastAPI, world: World, url: str
) -> None:
    admin = await world.browser(app, "admin")
    other = await field(admin, "number", RESEARCH, label="Other")
    views = await _views(app, world)
    async with live_client(url, views["token"]) as client:
        await subscribed(client, "rp", task_topic(views["research"]["id"]))
        await subscribed(client, "rb", board(RESEARCH))
        await subscribed(client, "ib", board(INTRANET))
        await subscribed(client, "t", team(PLATFORM))
        await _retire(admin, other)
        frames = await frames_for(client, EXAMINATION_SECONDS)
    assert refetched(frames) == {"rp", "rb"}


# Packet 109 AC9 adversarial: a Research long-text field that is not in `card_field_keys` is in
# no board filter or Sort by, so it leaves the Research task page only.
async def test_retired_project_long_text_off_cards_spares_the_board(
    app: FastAPI, world: World, url: str
) -> None:
    admin = await world.browser(app, "admin")
    notes = await field(admin, "long_text", RESEARCH, label="Research notes")
    views = await _views(app, world)
    async with live_client(url, views["token"]) as client:
        await subscribed(client, "rp", task_topic(views["research"]["id"]))
        await subscribed(client, "rb", board(RESEARCH))
        await _retire(admin, notes)
        frames = await frames_for(client, EXAMINATION_SECONDS)
    assert refetched(frames) == {"rp"}


# Packet 109 AC9 (spec 065 round 7, the I3-17 half of the I3-15 test): a sortable organisation
# field with card display off sent no control frame to a board before I3-17. From I3-17 on, every
# board offers it in Sort by, so the task page and both board kinds get one.
async def test_sortable_field_off_cards_sends_board_control(
    app: FastAPI, world: World, url: str
) -> None:
    admin = await world.browser(app, "admin")
    sortable = await field(admin, "number", label="Points")
    views = await _views(app, world)
    async with live_client(url, views["token"]) as client:
        await subscribed(client, "p", task_topic(views["intranet"]["id"]))
        await subscribed(client, "b", board(RESEARCH))
        await subscribed(client, "t", team(PLATFORM))
        await _retire(admin, sortable)
        frames = await frames_for(client, EXAMINATION_SECONDS)
    assert refetched(frames) == {"p", "b", "t"}


# Packet 109 AC9 adversarial: a multi-select field is filterable but not sortable (CF-13, CF-15).
# With card display off, its retirement still reaches every board, because the filters offer it.
async def test_filter_only_field_off_cards_sends_board_control(
    app: FastAPI, world: World, url: str
) -> None:
    admin = await world.browser(app, "admin")
    tags = await field(admin, "multi_select", label="Tags")
    token = await token_of(world, app, "contributor")
    async with live_client(url, token) as client:
        await subscribed(client, "b", board(RESEARCH))
        await subscribed(client, "t", team(PLATFORM))
        await _retire(admin, tags)
        frames = await frames_for(client, EXAMINATION_SECONDS)
    assert refetched(frames) == {"b", "t"}


# AC8 (spec 065 named test): a retired long-text field with "show on cards" off sends no control
# frame to any board.
async def test_retired_long_text_off_cards_sends_no_board_frame(
    app: FastAPI, world: World, url: str
) -> None:
    admin = await world.browser(app, "admin")
    notes = await field(admin, "long_text", label="Notes")
    token = await token_of(world, app, "contributor")
    async with live_client(url, token) as client:
        await subscribed(client, "rb", board(RESEARCH))
        await subscribed(client, "ib", board(INTRANET))
        await subscribed(client, "t", team(PLATFORM))
        await _retire(admin, notes)
        assert await frames_for(client, EXAMINATION_SECONDS) == []


# AC8 (AC-25 rule 8, spec 065 named test): a `contributors_only` change bumps the revision but
# sends no control frame to an open task page or board.
async def test_contributors_only_change_sends_no_control(
    app: FastAPI, world: World, url: str
) -> None:
    admin = await world.browser(app, "admin")
    shown = await flag(admin, await field(admin, "text", label="Shown"), True)
    views = await _views(app, world)
    async with live_client(url, views["token"]) as client:
        await subscribed(client, "p", task_topic(views["intranet"]["id"]))
        await subscribed(client, "b", board(RESEARCH))
        result = await edit_field(
            admin, shown["id"], {"contributors_only": True}, shown["revision"]
        )
        assert result.status == 200, result.body
        assert await frames_for(client, EXAMINATION_SECONDS) == []


# AC8 adversarial: a retirement before the subscribe was already decided. A view that opens
# after it gets no control frame for it.
async def test_retirement_before_subscribe_sends_nothing(
    app: FastAPI, world: World, url: str
) -> None:
    admin = await world.browser(app, "admin")
    shown = await flag(admin, await field(admin, "text", label="Shown"), True)
    views = await _views(app, world)
    await _retire(admin, shown)
    async with live_client(url, views["token"]) as client:
        await subscribed(client, "p", task_topic(views["intranet"]["id"]))
        await subscribed(client, "b", board(RESEARCH))
        assert await frames_for(client, EXAMINATION_SECONDS) == []


# AC8 adversarial (AT-107): an administrator's open task page gets the control frame too. The
# comment purge of packet 077 skips administrators, the field purge does not.
async def test_administrator_task_page_gets_field_control(
    app: FastAPI, world: World, url: str
) -> None:
    admin = await world.browser(app, "admin")
    plain = await field(admin, "checkbox", label="Done check")
    views = await _views(app, world)
    token = await token_of(world, app, "admin")
    async with live_client(url, token) as client:
        await subscribed(client, "p", task_topic(views["intranet"]["id"]))
        await _retire(admin, plain)
        frames = await frames_for(client, EXAMINATION_SECONDS)
    assert refetched(frames) == {"p"}


ROLE_CHANGE = (
    "INSERT INTO outbox (id, pos, event_type, payload)"
    " VALUES (gen_random_uuid(), nextval('outbox_pos'), 'access.changed',"
    " jsonb_build_object('kind', 'user.role_changed', 'user_id', CAST(:user AS text),"
    " 'from_role', NULL, 'to_role', 'contributor'))"
)
HIGHEST = "SELECT coalesce(max(pos), 0) FROM outbox"


async def _changes(world: World, count: int) -> int:
    """`count` access changes of the stranger. Return the highest outbox position after them."""
    for _ in range(count):
        await run(world.engine, ROLE_CHANGE, user=str(world.users["stranger"]))
    return int(await value(world.engine, HIGHEST))


# Round 3 (AC8, spec 056 query budget): a project board never advances `seen`, so its subscribe
# cutoff must not start the changes read. The read starts at the position up to which its fields
# were examined, and so it does not grow with the age of the tab.
async def test_board_changes_read_starts_at_field_position(world: World) -> None:
    cutoff = await _changes(world, 0)
    examined = await _changes(world, 3)  # old changes, already examined for the fields
    await _changes(world, 2)
    topic = Topic(TopicKind.PROJECT_BOARD, RESEARCH)
    subscription = Subscription(str(topic), topic, 0, cutoff)
    subscription.fields_seen = examined
    owner = cast(Any, SimpleNamespace(user_id=world.users["contributor"], closing=False))
    registry = SimpleNamespace(
        topics=SimpleNamespace(on_subscribed=None), engine=world.engine, position=lambda: examined
    )
    watcher = AccessWatcher(cast(LiveRegistry, registry), world.engine)
    starts: list[Any] = []

    def trace(_conn: Any, _cursor: Any, statement: str, parameters: Any, *_args: Any) -> None:
        if "outbox.event_type =" in statement and "ORDER BY outbox.pos" in statement:
            starts.extend(v for v in dict(parameters).values() if isinstance(v, int))

    event.listen(world.engine.sync_engine, "before_cursor_execute", trace)
    try:
        result = await watcher._examine([(owner, subscription)], 0)
    finally:
        event.remove(world.engine.sync_engine, "before_cursor_execute", trace)
    assert starts == [examined]
    assert result.refetches == [] and result.seen == []
    assert result.fields_seen == [(subscription, result.target)]
