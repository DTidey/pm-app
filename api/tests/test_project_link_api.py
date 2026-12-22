"""The project-link change through the API -- packet 043 AC1-AC3 and AC7-AC9.

AC-15 (C): the three directions and the ownership rules (AT-17). AT-18 (C): identity and
history persist, destination visibility applies, and the general update runs the same check.
KX-04 and AT-95 bullet 6: the card goes to the bottom of its column on the destination board.
AT-98: the display ID never changes. ACT-01: one activity entry with redacted labels.

Fixture facts: `owner` owns Intranet refresh (organisation), Research pipeline (restricted, a
Platform grant) and Private budget (restricted, no grant), and is a Platform member.
`contributor` is a Platform member and owns no open project.
"""

from __future__ import annotations

import json
import uuid
from typing import Any

import pytest
from fastapi import FastAPI

from access_support import World
from asgi_client import Result
from detail_support import (
    DATA,
    DETAIL_KEYS,
    ENTRY_FIELDS,
    ENTRY_KEYS,
    INTRANET,
    PLATFORM,
    PRIVATE,
    RESEARCH,
    activity,
    assign,
    events,
    new_task,
    patch_task,
    read_task,
)
from link_support import is_not_found, link, operational_task, owned_project
from task_support import board_order, move, task_row, write_headers


def _project_of(result: Result) -> str | None:
    found = result.json()["project"]
    return None if found is None else str(found["id"])


# AC1: operational to project. The target owner, a member of the team, attaches the task.
async def test_attach_operational_task(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    created = await operational_task(owner)
    result = await link(owner, created["id"], INTRANET)
    assert result.status == 200, result.body
    body = result.json()
    assert set(body) == DETAIL_KEYS
    assert body["project"]["id"] == str(INTRANET)
    assert result.header("etag") == '"2"'
    assert (body["detail_revision"], body["scope_revision"]) == (2, 2)
    row = await task_row(world.engine, created["id"])
    assert row["project_board_rank"] is not None
    assert row["updated_by"] == str(world.users["owner"])


# AC1: project to operational. The source owner, a member of the team, detaches the task.
async def test_detach_project_task(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    created = await new_task(owner)
    result = await link(owner, created["id"], None)
    assert result.status == 200, result.body
    assert result.json()["project"] is None
    row = await task_row(world.engine, created["id"])
    assert (row["project_id"], row["project_board_rank"]) == (None, None)


# AC1: project A to project B by the owner of both
async def test_move_between_projects(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    created = await new_task(owner, project=PRIVATE)
    result = await link(owner, created["id"], INTRANET)
    assert result.status == 200, result.body
    assert _project_of(result) == str(INTRANET)


# AC2 (AT-17): a Contributor who does not manage every affected project gets the missing-task
# answer in each direction. A target owner attaches, a source owner detaches, A to B needs both
# ownerships or the administrator role.
async def test_at17_ownership_matrix(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    contributor = await world.browser(app, "contributor")
    admin = await world.browser(app, "admin")
    first = await owned_project(contributor, "Contributor one")
    second = await owned_project(contributor, "Contributor two")
    intranet_task = await new_task(owner, title="In Intranet")
    # A to B: target owner only, source owner only, neither
    assert is_not_found(await link(contributor, intranet_task["id"], first))
    assert is_not_found(await link(owner, intranet_task["id"], first))
    assert is_not_found(await link(contributor, intranet_task["id"], RESEARCH))
    # project to operational without the source ownership
    assert is_not_found(await link(contributor, intranet_task["id"], None))
    # operational to project without the target ownership
    loose = await operational_task(owner, title="Loose")
    assert is_not_found(await link(contributor, loose["id"], INTRANET))
    assert (await task_row(world.engine, intranet_task["id"]))["project_id"] == str(INTRANET)
    # A to B with both ownerships, and by an administrator
    own_task = await new_task(contributor, project=first, title="Own")
    assert (await link(contributor, own_task["id"], second)).status == 200
    assert (await link(admin, intranet_task["id"], first)).status == 200
    # source owner detaches, target owner attaches
    assert (await link(contributor, own_task["id"], None, if_match=2)).status == 200
    assert (await link(owner, loose["id"], INTRANET)).status == 200


# AC3: the general update runs the same checks and gives the same answers
@pytest.mark.parametrize(
    ("actor", "source", "destination", "status"),
    [
        ("owner", None, INTRANET, 200),
        ("owner", INTRANET, None, 200),
        ("owner", PRIVATE, INTRANET, 200),
        ("contributor", INTRANET, None, 404),
        ("contributor", None, INTRANET, 404),
        ("contributor", INTRANET, RESEARCH, 404),
        ("viewer", INTRANET, RESEARCH, 404),
    ],
)
async def test_general_update_same_answers(
    app: FastAPI,
    world: World,
    actor: str,
    source: uuid.UUID | None,
    destination: uuid.UUID | None,
    status: int,
) -> None:
    owner = await world.browser(app, "owner")
    browser = await world.browser(app, actor)
    by_link = await new_task(owner, project=source, title="Link")
    by_patch = await new_task(owner, project=source, title="Patch")
    linked = await link(browser, by_link["id"], destination)
    target = str(destination) if destination is not None else None
    patched = await patch_task(browser, by_patch["id"], {"project_id": target}, if_match=1)
    assert (linked.status, patched.status) == (status, status), (linked.body, patched.body)
    if status == 200:
        assert _project_of(linked) == _project_of(patched) == target
    else:
        assert linked.json() == patched.json()


# AC3, packet 077 (spec 065 section b, round 3): a body that changes the project link cannot also
# change the text. The body alone decides it, so a denied actor and the owner get the same 422
# `link_with_detail_change`, and nothing changes.
async def test_text_and_link_in_one_update(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    contributor = await world.browser(app, "contributor")
    created = await new_task(owner, title="Before")
    cases: list[tuple[Any, dict[str, Any]]] = [
        (contributor, {"title": "Denied", "project_id": None}),
        (owner, {"title": "After", "project_id": str(PRIVATE)}),
        (owner, {"description": "After", "project_id": str(PRIVATE)}),
    ]
    for browser, body in cases:
        result = await patch_task(browser, created["id"], body, if_match=1)
        assert result.status == 422, result.body
        assert result.json()["type"] == "link_with_detail_change"
    row = await task_row(world.engine, created["id"])
    assert (row["title"], row["project_id"]) == ("Before", str(INTRANET))
    actions = [row["action"] for row in await events(world.engine, created["id"])]
    assert actions == ["task.created"]


# AC3: body rules of the link endpoint and of the general update
@pytest.mark.parametrize(
    "body",
    [{}, {"project_id": "x"}, {"project_id": None, "title": "T"}, {"project_id": 7}],
    ids=["empty", "not-uuid", "extra-field", "number"],
)
async def test_link_body_rules(app: FastAPI, world: World, body: dict[str, Any]) -> None:
    owner = await world.browser(app, "owner")
    created = await new_task(owner)
    headers = {**write_headers(owner), "if-match": '"1"'}
    path = f"/api/v1/tasks/{created['id']}/project-link"
    result = await owner.send("POST", path, headers=headers, body=json.dumps(body).encode())
    assert result.status == 422
    assert (await task_row(world.engine, created["id"]))["project_id"] == str(INTRANET)


# AC3 adversarial: a body that changes the link and the team gets 422 and changes nothing
async def test_link_with_team_change_refused(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    created = await new_task(owner)
    body = {"project_id": None, "team_id": str(DATA)}
    refused = await patch_task(owner, created["id"], body, if_match=1)
    assert refused.status == 422
    assert refused.json()["type"] == "link_with_detail_change"  # packet 077 (spec 065, round 6)
    row = await task_row(world.engine, created["id"])
    assert (row["project_id"], row["team_id"]) == (str(INTRANET), str(PLATFORM))


# AC3: If-Match is required (428). A stale one gives 409 with the current detail, but only to
# an actor who passes every check. A denied actor gets 404, never the 409 body.
async def test_link_revision_rules(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    contributor = await world.browser(app, "contributor")
    created = await new_task(owner)
    assert (await link(owner, created["id"], None, if_match=None)).status == 428
    stale = await link(owner, created["id"], None, if_match=7)
    assert stale.status == 409
    assert set(stale.json()["current"]) == DETAIL_KEYS
    assert is_not_found(await link(contributor, created["id"], None, if_match=7))
    assert (await task_row(world.engine, created["id"]))["project_id"] == str(INTRANET)


# AC7 (AT-18, AT-98, TK-03.P): the ID, display ID, team, assignments and activity stay
async def test_identity_and_history_kept(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    created = await new_task(owner, title="Kept")
    await assign(owner, created["id"], world.users["contributor"])
    before = (await read_task(owner, created["id"])).json()
    old_events = await events(world.engine, created["id"])
    result = await link(owner, created["id"], PRIVATE, if_match=before["detail_revision"])
    assert result.status == 200, result.body
    after = result.json()
    for key in ("id", "display_id", "title", "team", "assignees", "status"):
        assert after[key] == before[key], key
    new_events = await events(world.engine, created["id"])
    assert new_events[: len(old_events)] == old_events
    assert [row["action"] for row in new_events[len(old_events) :]] == ["task.project_changed"]
    # AT-98 also after a return to the first project
    back = await link(owner, created["id"], INTRANET, if_match=after["detail_revision"])
    assert back.json()["display_id"] == before["display_id"]


# AC7 (AT-18, AC-04, AC-18): destination visibility applies at once. A retained assignee who
# cannot read the destination gets no access.
async def test_destination_visibility_applies(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    contributor = await world.browser(app, "contributor")
    created = await new_task(owner, project=PRIVATE, title="Private")
    assert is_not_found(await read_task(contributor, created["id"]))
    assert (await link(owner, created["id"], INTRANET)).status == 200
    assert (await read_task(contributor, created["id"])).status == 200
    await assign(owner, created["id"], world.users["contributor"])
    revision = (await read_task(owner, created["id"])).json()["detail_revision"]
    assert (await link(owner, created["id"], PRIVATE, if_match=revision)).status == 200
    assert is_not_found(await read_task(contributor, created["id"]))
    assignees = (await read_task(owner, created["id"])).json()["assignees"]
    assert [person["id"] for person in assignees] == [str(world.users["contributor"])]


# AC8 (KX-04): the card goes to the bottom of its column on the destination project board. The
# team board order does not change.
async def test_card_goes_to_bottom(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    mover = await new_task(owner, project=PRIVATE, title="Mover")
    first = await new_task(owner, title="First")
    await new_task(owner, title="Second")
    assert (await move(owner, first, "in_progress")).status == 200
    assert (await move(owner, mover, "in_progress")).status == 200
    team_before = await board_order(world.engine, "team", PLATFORM, "in_progress")
    assert (await link(owner, mover["id"], INTRANET)).status == 200
    assert await board_order(world.engine, "project", INTRANET, "in_progress") == [
        "First",
        "Mover",
    ]
    assert await board_order(world.engine, "project", INTRANET, "todo") == ["Second"]
    assert await board_order(world.engine, "team", PLATFORM, "in_progress") == team_before


# AC8 (AT-95 bullet 6): a task that leaves a project board and returns goes to the bottom of
# its column there
async def test_leave_and_return_goes_to_bottom(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    await new_task(owner, title="A")
    middle = await new_task(owner, title="M")
    await new_task(owner, title="B")
    assert await board_order(world.engine, "project", INTRANET, "todo") == ["A", "M", "B"]
    assert (await link(owner, middle["id"], PRIVATE)).status == 200
    assert await board_order(world.engine, "project", INTRANET, "todo") == ["A", "B"]
    assert (await link(owner, middle["id"], INTRANET, if_match=2)).status == 200
    assert await board_order(world.engine, "project", INTRANET, "todo") == ["A", "B", "M"]
    # a detachment and a return as well
    assert (await link(owner, middle["id"], None, if_match=3)).status == 200
    assert (await link(owner, middle["id"], INTRANET, if_match=4)).status == 200
    assert await board_order(world.engine, "project", INTRANET, "todo") == ["A", "B", "M"]


# AC9 (ACT-01): one entry with the old and the new project labels, identifiers only
async def test_activity_entry(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    created = await new_task(owner, project=PRIVATE, title="Secret title")
    assert (await link(owner, created["id"], INTRANET)).status == 200
    assert (await link(owner, created["id"], None, if_match=2)).status == 200
    page = (await activity(owner, created["id"])).json()
    detached, moved = page["items"][:2]
    for entry in (detached, moved):
        assert set(entry) == ENTRY_KEYS | ENTRY_FIELDS["task.project_changed"]
        assert entry["actor"]["id"] == str(world.users["owner"])
    assert moved["from_project"]["id"] == str(PRIVATE)
    assert moved["to_project"]["id"] == str(INTRANET)
    assert moved["to_project"]["name"] == "Intranet refresh"
    assert detached["from_project"]["id"] == str(INTRANET)
    assert detached["to_project"] is None
    rows = await events(world.engine, created["id"])
    assert rows[-1]["details"] == {"from_project_id": str(INTRANET), "to_project_id": None}
    assert rows[-2]["project_id"] == str(INTRANET)


# AC9 (ACT-01): a project that the reader cannot read now is redacted
async def test_activity_redaction(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    contributor = await world.browser(app, "contributor")
    created = await new_task(owner, project=PRIVATE, title="Was private")
    assert (await link(owner, created["id"], INTRANET)).status == 200
    page = (await activity(contributor, created["id"])).json()
    moved = page["items"][0]
    assert moved["action"] == "task.project_changed"
    assert moved["from_project"] == {"id": None, "display_id": None, "name": None}
    assert moved["to_project"]["id"] == str(INTRANET)
    assert b"Private budget" not in (await activity(contributor, created["id"])).body
