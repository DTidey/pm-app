"""The project archive and restore routes -- packet 166 AC1 to AC5 (I4-12b, spec 147 section e).

AC-13 (C), AT-27 (projects): the owner with the Contributor role and administrators archive and
restore a project. AT-38: a Portfolio viewer is denied (403), also on direct requests. A user who
cannot read the project gets 404. LIF-03 (C): archive and restore in every lifecycle state. D-04,
LIF-02 (C), AT-25: an archive changes no task row. CON-01, AT-78 (project archive): `If-Match`
holds `project.revision`, and a stale one changes nothing. AC-25 rule 20: one bump for each write.
DEC-62.12: the `project.archived` and `project.restored` history entries.
"""

from __future__ import annotations

from typing import Any

import pytest
from fastapi import FastAPI

from access_support import World, get, run
from detail_support import (
    IF_MATCH_REQUIRED,
    INTRANET,
    OLD_PILOT,
    PLATFORM,
    PRIVATE,
    RESEARCH,
    new_task,
)
from link_support import revision
from outbox_support import highest_pos, outbox_after
from project_archive_support import (
    ALREADY_ARCHIVED,
    NOT_ARCHIVED,
    archive_entries,
    archive_project,
    outbox_types,
    project_state,
    restore_project,
    task_states,
)
from rag_support import read_history, read_project
from task_support import FORBIDDEN, NOT_FOUND, board, titles
from team_board_support import every_title, team_board, totals

MISSING = "019ae4c0-0000-7000-8000-00000000ffff"


async def _snapshot(world: World, project: Any) -> tuple[Any, ...]:
    """Everything a refused request must keep: the project, its tasks, its archive entries and
    the disclosure revision."""
    return (
        await project_state(world, project),
        await task_states(world, project),
        await archive_entries(world, project),
        await revision(world),
    )


# AC1 (AC-13, AT-27.1 to AT-27.3, AT-78 project archive): the owner and an administrator archive
# and then restore. Each write raises the project revision by one, bumps the disclosure revision
# once, writes one history entry and answers the manager view with the new `ETag`
@pytest.mark.parametrize("who", ["owner", "admin"])
async def test_at27_owner_and_admin_archive_and_restore(
    app: FastAPI, world: World, who: str
) -> None:
    browser = await world.browser(app, who)
    start = await revision(world)
    archived = await archive_project(browser, INTRANET, if_match=1)
    assert archived.status == 200, archived.body
    body = archived.json()
    assert (body["archived"], body["revision"]) == (True, 2)
    assert archived.header("etag") == '"2"'
    assert await revision(world) == start + 1
    restored = await restore_project(browser, INTRANET, if_match=2)
    assert restored.status == 200, restored.body
    assert (restored.json()["archived"], restored.json()["revision"]) == (False, 3)
    assert restored.header("etag") == '"3"'
    assert await revision(world) == start + 2
    assert await archive_entries(world, INTRANET) == ["project.archived", "project.restored"]


# AC1 (AC-13, AT-27, AT-38 viewer denial on archive and restore): a Portfolio viewer who reads
# the project and a Contributor who reads it but does not own it get 403. Nothing changes
@pytest.mark.parametrize("who", ["viewer", "contributor"])
@pytest.mark.parametrize("verb", ["archive", "restore"])
async def test_at38_at27_readers_without_authority_get_403(
    app: FastAPI, world: World, who: str, verb: str
) -> None:
    owner = await world.browser(app, "owner")
    await new_task(owner, project=INTRANET)
    if verb == "restore":
        assert (await archive_project(owner, INTRANET, 1)).status == 200
    before = await _snapshot(world, INTRANET)
    browser = await world.browser(app, who)
    assert (await read_project(browser, INTRANET)).status == 200
    send = archive_project if verb == "archive" else restore_project
    result = await send(browser, INTRANET, 1 if verb == "archive" else 2)
    assert (result.status, result.json()) == (403, FORBIDDEN)
    assert await _snapshot(world, INTRANET) == before


# AC1 (AC-02, AT-27): a user who cannot read the project gets the 404 of a missing project: a
# Contributor on a restricted project without a grant, a viewer on a project outside the viewer's
# grants, and every user on a missing project. The answers are equal, and nothing changes
@pytest.mark.parametrize(
    ("who", "project"),
    [("stranger", RESEARCH), ("viewer", PRIVATE), ("admin", MISSING)],
    ids=["ungranted-contributor", "ungranted-viewer", "missing"],
)
async def test_at27_unreadable_project_not_found(
    app: FastAPI, world: World, who: str, project: Any
) -> None:
    browser = await world.browser(app, who)
    start, pos = await revision(world), await highest_pos(world.engine)
    for send in (archive_project, restore_project):
        result = await send(browser, project, 1)
        assert (result.status, result.json()) == (404, NOT_FOUND)
    assert await revision(world) == start
    assert await outbox_after(world.engine, pos) == []


# AC2 (D-04, LIF-02, AT-25): an archive changes the project row only. Every task row keeps its
# flag, its workflow state, its ranks and its revisions, the individually archived task too. The
# project board then shows no task (D-06), and the restore keeps every workflow state
async def test_at25_archive_changes_no_task(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    kept = await new_task(owner, project=INTRANET, title="Kept")
    flagged = await new_task(owner, project=INTRANET, title="Flagged")
    await run(world.engine, "UPDATE task SET archived = true WHERE id = :id", id=flagged["id"])
    await run(world.engine, "UPDATE task SET workflow_state = 'blocked' WHERE id = :id",
              id=kept["id"])  # fmt: skip
    tasks = await task_states(world, INTRANET)
    assert (await archive_project(owner, INTRANET, 1)).status == 200
    assert await task_states(world, INTRANET) == tasks
    assert titles((await board(owner, INTRANET)).json(), "blocked") == []
    assert (await restore_project(owner, INTRANET, 2)).status == 200
    after = {row["title"]: row for row in await task_states(world, INTRANET)}
    assert (after["Kept"]["archived"], after["Kept"]["workflow_state"]) == (False, "blocked")
    assert after["Flagged"]["archived"] is True
    assert titles((await board(owner, INTRANET)).json(), "blocked") == ["Kept"]


# AC2 (D-04, AC-25 rule 20, Decision 8): each write gives exactly two outbox rows, the
# `access.changed` of the bump and one `project.archive_changed`, also for a project with tasks
async def test_one_outbox_row_for_each_write(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    for title in ("One", "Two", "Three"):
        await new_task(owner, project=INTRANET, title=title)
    pos = await highest_pos(world.engine)
    assert (await archive_project(owner, INTRANET, 1)).status == 200
    rows = await outbox_after(world.engine, pos)
    assert [row["event_type"] for row in rows] == ["access.changed", "project.archive_changed"]
    assert rows[0]["payload"] == {"kind": "project.archived", "project_id": str(INTRANET)}
    assert rows[1]["payload"] == {"project_id": str(INTRANET), "archived": True}
    pos = await highest_pos(world.engine)
    assert (await restore_project(owner, INTRANET, 2)).status == 200
    assert await outbox_types(world, pos) == ["access.changed", "project.archive_changed"]
    rows = await outbox_after(world.engine, pos)
    assert rows[0]["payload"] == {"kind": "project.restored", "project_id": str(INTRANET)}
    assert rows[1]["payload"] == {"project_id": str(INTRANET), "archived": False}


# AC3 (LIF-03, AC-19): archive and restore in every lifecycle state. The state does not change
@pytest.mark.parametrize("state", ["planned", "active", "on_hold", "completed", "cancelled"])
async def test_every_lifecycle_state(app: FastAPI, world: World, state: str) -> None:
    await run(world.engine, "UPDATE project SET lifecycle_status = :s WHERE id = :p",
              s=state, p=INTRANET)  # fmt: skip
    owner = await world.browser(app, "owner")
    assert (await archive_project(owner, INTRANET, 1)).status == 200
    assert (await restore_project(owner, INTRANET, 2)).status == 200
    assert (await read_project(owner, INTRANET)).json()["lifecycle_status"] == state


# AC4 (CON-01, AT-78 project archive): no `If-Match` gives 428. A stale revision gives 409 with
# the current project. Nothing changes, and no outbox row is written
@pytest.mark.parametrize("verb", ["archive", "restore"])
async def test_at78_if_match(app: FastAPI, world: World, verb: str) -> None:
    owner = await world.browser(app, "owner")
    if verb == "restore":
        assert (await archive_project(owner, INTRANET, 1)).status == 200
    current = 1 if verb == "archive" else 2
    send = archive_project if verb == "archive" else restore_project
    before, pos = await _snapshot(world, INTRANET), await highest_pos(world.engine)
    missing = await send(owner, INTRANET, None)
    assert (missing.status, missing.json()) == (428, IF_MATCH_REQUIRED)
    stale = await send(owner, INTRANET, current + 5)
    assert stale.status == 409
    assert stale.json()["current"]["revision"] == current
    assert stale.json()["current"]["archived"] is (verb == "restore")
    assert await _snapshot(world, INTRANET) == before
    assert await outbox_after(world.engine, pos) == []


# AC4: an archive of an archived project and a restore of an unarchived project change nothing.
# The answer is 422, after the authority and the revision checks
async def test_unchanged_requests(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    before = await _snapshot(world, INTRANET)
    result = await restore_project(owner, INTRANET, 1)
    assert (result.status, result.json()) == (422, NOT_ARCHIVED)
    assert (await archive_project(owner, INTRANET, 1)).status == 200
    result = await archive_project(owner, INTRANET, 2)
    assert (result.status, result.json()) == (422, ALREADY_ARCHIVED)
    assert await archive_entries(world, INTRANET) == ["project.archived"]
    assert before[3] + 1 == await revision(world)


# AC4 adversarial: a stale revision on an unchanged request is a 409, not a 422, so a client with
# an old copy reloads first. A non-owner gets 403 before both
async def test_adversarial_check_order(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    assert (await archive_project(owner, INTRANET, 7)).status == 409
    assert (await restore_project(owner, INTRANET, 7)).status == 409
    contributor = await world.browser(app, "contributor")
    assert (await restore_project(contributor, INTRANET, 7)).status == 403


# AC4 adversarial: a weak tag, a bare number, a word and a list are not one strong tag of digits.
# Each gets 428, as for every other write, and nothing changes
@pytest.mark.parametrize("header", ['W/"1"', "1", '"one"', '"1", "2"'])
async def test_adversarial_bad_if_match(app: FastAPI, world: World, header: str) -> None:
    owner = await world.browser(app, "owner")
    before = await _snapshot(world, INTRANET)
    result = await archive_project(owner, INTRANET, header)
    assert (result.status, result.json()) == (428, IF_MATCH_REQUIRED)
    assert await _snapshot(world, INTRANET) == before


# AC1 adversarial: a suspended actor's session gets no write, and nothing changes
async def test_adversarial_suspended_actor(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    await run(world.engine, "UPDATE \"user\" SET suspended = true WHERE id = :u",
              u=world.users["owner"])  # fmt: skip
    before = await _snapshot(world, INTRANET)
    result = await archive_project(owner, INTRANET, 1)
    assert result.status in (401, 404), result.body
    assert await _snapshot(world, INTRANET) == before


# AC5 (DEC-62.12, AC-10 note 6): the history shows both entries, newest first, with the base keys
# only. A Contributor who does not own the project cannot read it
async def test_history_entries(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    assert (await archive_project(owner, INTRANET, 1)).status == 200
    assert (await restore_project(owner, INTRANET, 2)).status == 200
    page = (await read_history(owner, INTRANET)).json()
    assert [item["action"] for item in page["items"]] == ["project.restored", "project.archived"]
    assert all(set(item) == {"id", "occurred_at", "action", "actor"} for item in page["items"])
    assert page["items"][0]["actor"]["id"] == str(world.users["owner"])
    contributor = await world.browser(app, "contributor")
    assert (await read_history(contributor, INTRANET)).status == 403


# AC3 (LIF-02, D-04): an archived project of the fixture restores, owned by a Contributor
async def test_restore_fixture_project(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "contributor")
    assert await project_state(world, OLD_PILOT) == (True, 1)
    result = await restore_project(owner, OLD_PILOT, 1)
    assert result.status == 200, result.body
    assert await project_state(world, OLD_PILOT) == (False, 2)


async def _counts(browser: Any, project: Any) -> dict[str, int]:
    """The task counts of one unarchived project in the project list. Packet 167 (DEC-62.7):
    Include archived counts every task, so the default scope shows which tasks returned."""
    page = (await get(browser, "/api/v1/projects")).json()
    (item,) = [item for item in page["items"] if item["id"] == str(project)]
    counts: dict[str, int] = item["task_counts"]
    return counts


# AT-25.1 to AT-25.3, AT-25.5 to AT-25.8 (D-04, D-06, LIF-02): the project has active tasks in two
# columns and one individually archived task. After the archive, the project board and the team
# board hold no task of the project, and the team board totals count none. Each task keeps its
# workflow state and its own flag. The project keeps its lifecycle status.
# AT-26.4 to AT-26.11 (LIF-02, D-04): after the restore, both boards hold A and not B, B keeps its
# own flag, A keeps its state, the project list counts A and not B, and the status stays
async def test_at25_1_8_at26_4_11_boards_counts_and_flags(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    member = await world.browser(app, "contributor")
    await new_task(owner, project=INTRANET, title="Task A")
    blocked = await new_task(owner, project=INTRANET, title="Task C")
    b = await new_task(owner, project=INTRANET, title="Task B")
    await run(world.engine, "UPDATE task SET workflow_state = 'blocked' WHERE id = :id",
              id=blocked["id"])  # fmt: skip
    await run(world.engine, "UPDATE task SET archived = true WHERE id = :id", id=b["id"])
    status = (await read_project(owner, INTRANET)).json()["lifecycle_status"]
    team_before = totals((await team_board(member, PLATFORM)).json())
    assert (await archive_project(owner, INTRANET, 1)).status == 200
    project_board = (await board(owner, INTRANET)).json()
    assert every_title(project_board) == set()
    team = (await team_board(member, PLATFORM)).json()
    assert not every_title(team) & {"Task A", "Task B", "Task C"}
    assert totals(team) == {**team_before, "todo": team_before["todo"] - 1, "blocked": 0}
    rows = {row["title"]: row for row in await task_states(world, INTRANET)}
    assert [rows[t]["archived"] for t in ("Task A", "Task B", "Task C")] == [False, True, False]
    assert rows["Task C"]["workflow_state"] == "blocked"
    assert (await read_project(owner, INTRANET)).json()["lifecycle_status"] == status
    assert (await restore_project(owner, INTRANET, 2)).status == 200
    assert every_title((await board(owner, INTRANET)).json()) == {"Task A", "Task C"}
    assert {"Task A", "Task C"} <= every_title((await team_board(member, PLATFORM)).json())
    assert "Task B" not in every_title((await team_board(member, PLATFORM)).json())
    after = {row["title"]: row for row in await task_states(world, INTRANET)}
    assert after["Task B"]["archived"] is True
    assert (after["Task A"]["workflow_state"], after["Task C"]["workflow_state"]) == (
        "todo",
        "blocked",
    )
    assert await _counts(owner, INTRANET) == {"todo": 1, "in_progress": 0, "blocked": 1, "done": 0}
    assert (await read_project(owner, INTRANET)).json()["lifecycle_status"] == status


# AT-27.2 (AC-13, AC-12): an administrator without a grant archives and restores a restricted
# project that another user owns
async def test_at27_2_admin_without_grant(app: FastAPI, world: World) -> None:
    admin = await world.browser(app, "admin")
    assert (await archive_project(admin, RESEARCH, 1)).status == 200
    assert await project_state(world, RESEARCH) == (True, 2)
    assert (await restore_project(admin, RESEARCH, 2)).status == 200
    assert await project_state(world, RESEARCH) == (False, 3)
