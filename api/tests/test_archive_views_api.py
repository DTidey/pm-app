"""Packet 167 (I4-13): the archived task lists, the archive switch of search and My tasks, and the
task counts by archive scope.

D-06 (C): Archived only, Include archived and Unarchived only, with the labels. DEC-62.5: two
switch values. DEC-62.6: two entry points of the archived view. DEC-62.7: the counts follow the
scope. AC-02, AC-17, AC-18, AC-21: the selectors decide visibility first. AT-121 (archived view,
My tasks, search), MY-01 and the FND-01 switch.
"""

from __future__ import annotations

import uuid
from typing import Any

from fastapi import FastAPI

from access_support import World, get, run
from asgi_client import Result
from detail_support import DATA, INTRANET, LEGACY, OLD_PILOT, PLATFORM, PRIVATE, RESEARCH
from filter_support import assign_rows, my_options, my_tasks, my_titles
from identity_support import Browser
from search_support import add_project, add_task, ids, search, seed_search
from task_support import FORBIDDEN, INVALID_CURSOR, NOT_FOUND

ITEM_KEYS = {
    "id",
    "display_id",
    "title",
    "status",
    "team",
    "project",
    "archive_labels",
    "scope_revision",
    "can_restore",
}
PAGE_KEYS = {"items", "total", "next_cursor"}
ZERO = {"todo": 0, "in_progress": 0, "blocked": 0, "done": 0}
INCLUDE = "archive_scope=include_archived"


async def _list(browser: Browser, kind: str, scope_id: uuid.UUID, query: str = "") -> Result:
    return await get(browser, f"/api/v1/{kind}/{scope_id}/archived-tasks", query)


def _titles(body: dict[str, Any]) -> list[str]:
    return [item["title"] for item in body["items"]]


async def _seed_lists(world: World) -> dict[str, uuid.UUID]:
    """Platform tasks in each D-06 row, and hidden rows: a restricted project without a grant to
    the Contributor, and operational work of the Data team."""
    return {
        "live": await add_task(world, 700001, "Live row", PLATFORM, INTRANET),
        "own": await add_task(world, 700002, "Own flag", PLATFORM, INTRANET, archived=True),
        "parent": await add_task(world, 700003, "Parent flag", PLATFORM, OLD_PILOT),
        "both": await add_task(world, 700004, "Both flags", PLATFORM, OLD_PILOT, archived=True),
        "ops": await add_task(world, 700005, "Ops archived", PLATFORM, None, archived=True),
        "ops-live": await add_task(world, 700006, "Ops live", PLATFORM, None),
        "private": await add_task(
            world, 700007, "Private archived", PLATFORM, PRIVATE, archived=True
        ),
        "data-ops": await add_task(world, 700008, "Data archived", DATA, None, archived=True),
        "research": await add_task(
            world, 700009, "Research archived", DATA, RESEARCH, archived=True
        ),
    }


# AC1 (D-06, AT-121 archived view): the project list holds only the effectively archived tasks,
# newest first, with the labels, the restore revision and the restore permission
async def test_project_list_rows_and_labels(app: FastAPI, world: World) -> None:
    await _seed_lists(world)
    contributor = await world.browser(app, "contributor")
    body = (await _list(contributor, "projects", INTRANET)).json()
    assert set(body) == PAGE_KEYS
    assert _titles(body) == ["Own flag"]
    assert body["total"] == 1
    item = body["items"][0]
    assert set(item) == ITEM_KEYS
    assert item["archive_labels"] == ["archived"]
    assert item["can_restore"] is True
    assert item["scope_revision"] == 1
    old = (await _list(contributor, "projects", OLD_PILOT)).json()
    assert _titles(old) == ["Both flags", "Parent flag"]
    assert old["total"] == len(old["items"])  # AT-121.55 (FL-01)
    labels = {row["title"]: (row["archive_labels"], row["can_restore"]) for row in old["items"]}
    # LIF-02: a task archived only through its project has no own flag to restore.
    assert labels == {
        "Both flags": (["archived", "project_archived"], True),
        "Parent flag": (["project_archived"], False),
    }


# AC1 (AC-02): a Portfolio viewer reads the project but no task record. 403, as on the board
async def test_project_list_viewer_forbidden(app: FastAPI, world: World) -> None:
    await _seed_lists(world)
    viewer = await world.browser(app, "viewer")
    result = await _list(viewer, "projects", INTRANET)
    assert (result.status, result.json()) == (403, FORBIDDEN)


# AC1 (AC-04, POL-03): a hidden project and a missing project give the same 404
async def test_project_list_hidden_not_found(app: FastAPI, world: World) -> None:
    await _seed_lists(world)
    contributor = await world.browser(app, "contributor")
    for project in (PRIVATE, uuid.uuid7()):
        result = await _list(contributor, "projects", project)
        assert (result.status, result.json()) == (404, NOT_FOUND)
    owner = await world.browser(app, "owner")
    assert _titles((await _list(owner, "projects", PRIVATE)).json()) == ["Private archived"]


# AC2 (AC-17, AC-18, D-06): the team list holds the archived project and operational work of the
# team, and leaves out the tasks of projects that the reader cannot read
async def test_team_list_filters(app: FastAPI, world: World) -> None:
    await _seed_lists(world)
    contributor = await world.browser(app, "contributor")
    body = (await _list(contributor, "teams", PLATFORM)).json()
    assert _titles(body) == ["Ops archived", "Both flags", "Parent flag", "Own flag"]
    assert body["total"] == 4
    ops = body["items"][0]
    assert ops["project"] is None and ops["archive_labels"] == ["archived"]
    owner = await world.browser(app, "owner")
    owner_titles = _titles((await _list(owner, "teams", PLATFORM)).json())
    assert owner_titles[0] == "Private archived"
    admin = await world.browser(app, "admin")
    assert _titles((await _list(admin, "teams", DATA)).json()) == [
        "Research archived",
        "Data archived",
    ]


# AC2 (AC-18, AT-41): a viewer, a nonmember, a member of a retired team and a missing team get
# the same 404, also with an invalid limit or cursor
async def test_team_list_denials(app: FastAPI, world: World) -> None:
    await _seed_lists(world)
    viewer = await world.browser(app, "viewer")
    contributor = await world.browser(app, "contributor")
    cases = [
        (viewer, DATA),
        (contributor, DATA),
        (contributor, LEGACY),
        (contributor, uuid.uuid7()),
    ]
    for browser, team in cases:
        for query in ("", "limit=0", "cursor=bad"):
            result = await _list(browser, "teams", team, query)
            assert (result.status, result.json()) == (404, NOT_FOUND)


# AC1, AC2 (adversarial): paging with the total, and a cursor bound to its entry point
async def test_list_paging_and_cursor_binding(app: FastAPI, world: World) -> None:
    await _seed_lists(world)
    admin = await world.browser(app, "admin")
    first = (await _list(admin, "teams", PLATFORM, "limit=2")).json()
    assert first["total"] == 5
    assert _titles(first) == ["Private archived", "Ops archived"]
    cursor = first["next_cursor"]
    second = (await _list(admin, "teams", PLATFORM, f"limit=10&cursor={cursor}")).json()
    assert _titles(second) == ["Both flags", "Parent flag", "Own flag"]
    assert second["next_cursor"] is None
    for kind, scope_id in (("projects", INTRANET), ("teams", DATA)):
        result = await _list(admin, kind, scope_id, f"cursor={cursor}")
        assert (result.status, result.json()) == (400, INVALID_CURSOR)


# AC1 (adversarial, D-06): an unarchived task never appears, also after a restore
async def test_restored_task_leaves_the_list(app: FastAPI, world: World) -> None:
    rows = await _seed_lists(world)
    await run(world.engine, "UPDATE task SET archived = false WHERE id = :id", id=rows["own"])
    contributor = await world.browser(app, "contributor")
    assert (await _list(contributor, "projects", INTRANET)).json()["items"] == []


# ---- Search (FND-01, DEC-46.4, DEC-62.5) ----


async def _search_ids(browser: Browser, extra: str) -> list[str]:
    result = await search(browser, "zephyr", f"limit=200&{extra}" if extra else "limit=200")
    assert result.status == 200, result.body
    return ids(result.json())


# AC3 (FND-01, D-06): Include archived adds the archived records and keeps the FND-01 order
async def test_search_include_archived_order(app: FastAPI, world: World) -> None:
    await seed_search(world)
    admin = await world.browser(app, "admin")
    default = await _search_ids(admin, "")
    included = await _search_ids(admin, INCLUDE)
    archived = {"P-9001048", "T-9001049", "T-90010410"}
    assert archived.isdisjoint(default)
    assert archived <= set(included)
    assert [value for value in included if value not in archived] == default
    explicit = await _search_ids(admin, "archive_scope=unarchived_only")
    assert explicit == default

    # One text group: projects first, then tasks, each by display number.
    def key(value: str) -> tuple[int, int]:
        return (0 if value.startswith("P-") else 1, int(value[2:]))

    assert included == sorted(included, key=key)


# AC3 (D-06 labels): the archived results carry their labels and flag
async def test_search_include_archived_labels(app: FastAPI, world: World) -> None:
    await seed_search(world)
    admin = await world.browser(app, "admin")
    result = await search(admin, "zephyr", f"limit=200&{INCLUDE}")
    items = {item["display_id"]: item for item in result.json()["items"]}
    assert items["P-9001048"]["archived"] is True
    assert items["P-900104"]["archived"] is False
    assert items["T-9001049"]["archive_labels"] == ["archived"]
    assert items["T-90010410"]["archive_labels"] == ["project_archived"]


# AC3 (AC-21, AC-02): the selectors decide visibility before the switch
async def test_search_include_archived_visibility(app: FastAPI, world: World) -> None:
    rows = await seed_search(world)
    await run(world.engine, "UPDATE task SET archived = true WHERE id = :id", id=rows["T-9001044"])
    contributor = await world.browser(app, "contributor")
    included = await _search_ids(contributor, INCLUDE)
    assert {"P-9001047", "T-9001044", "T-9001045", "T-9001046", "T-9001047"}.isdisjoint(included)
    assert {"P-9001048", "T-9001049", "T-90010410"} <= set(included)
    viewer = await world.browser(app, "viewer")
    assert all(value.startswith("P-") for value in await _search_ids(viewer, INCLUDE))


# AC5 (adversarial): a cursor of one scope is refused in the other scope
async def test_search_cursor_scope_binding(app: FastAPI, world: World) -> None:
    await seed_search(world)
    admin = await world.browser(app, "admin")
    for scope, other in ((INCLUDE, "archive_scope=unarchived_only"), ("", INCLUDE)):
        query = f"limit=1&{scope}" if scope else "limit=1"
        cursor = (await search(admin, "zephyr", query)).json()["next_cursor"]
        result = await search(admin, "zephyr", f"cursor={cursor}&{other}")
        assert (result.status, result.json()) == (400, INVALID_CURSOR)
    cursor = (await search(admin, "zephyr", f"limit=1&{INCLUDE}")).json()["next_cursor"]
    assert (await search(admin, "zephyr", f"cursor={cursor}&{INCLUDE}")).status == 200


# AC5 (DEC-62.5): Archived only and unknown values get the 422 of the validation contract
async def test_switch_rejects_other_values(app: FastAPI, world: World) -> None:
    contributor = await world.browser(app, "contributor")
    for value in ("archived_only", "ARCHIVED", ""):
        query = f"archive_scope={value}"
        assert (await search(contributor, "zephyr", query)).status == 422
        assert (await my_tasks(contributor, query)).status == 422
        options = await get(contributor, "/api/v1/my-tasks/filter-options", query)
        assert options.status == 422


# ---- My tasks (MY-01, DEC-44.9, DEC-62.5) ----


async def _seed_mine(world: World) -> dict[str, uuid.UUID]:
    rows = {
        "open": await add_task(world, 710001, "Open", PLATFORM, INTRANET),
        "own": await add_task(world, 710002, "Own", PLATFORM, INTRANET, archived=True),
        "parent": await add_task(world, 710003, "Parent", PLATFORM, OLD_PILOT),
        "ops": await add_task(world, 710004, "Ops", PLATFORM, None, archived=True),
        "hidden": await add_task(world, 710005, "Hidden", PLATFORM, PRIVATE, archived=True),
    }
    for task_id in rows.values():
        await assign_rows(world, task_id, "contributor")
    return rows


# AC4 (MY-01, AT-121 My tasks): Include archived adds the effectively archived rows, newest first,
# with labels. A task that the actor cannot read stays out (AC-21)
async def test_my_tasks_include_archived(app: FastAPI, world: World) -> None:
    await _seed_mine(world)
    contributor = await world.browser(app, "contributor")
    assert my_titles((await my_tasks(contributor)).json()) == ["Open"]
    body = (await my_tasks(contributor, INCLUDE)).json()
    assert my_titles(body) == ["Ops", "Parent", "Own", "Open"]
    assert body["total"] == 4
    labels = {item["title"]: item["archive_labels"] for item in body["items"]}
    assert labels == {
        "Ops": ["archived"],
        "Parent": ["project_archived"],
        "Own": ["archived"],
        "Open": [],
    }


# AC4 (D-06 filter choices): under Unarchived only no archived project is a choice
async def test_my_task_options_by_scope(app: FastAPI, world: World) -> None:
    await _seed_mine(world)
    contributor = await world.browser(app, "contributor")
    default = (await my_options(contributor)).json()
    assert [project["name"] for project in default["projects"]] == ["Intranet refresh"]
    result = await get(contributor, "/api/v1/my-tasks/filter-options", INCLUDE)
    names = [project["name"] for project in result.json()["projects"]]
    assert names == ["Intranet refresh", "Old pilot"]
    only_old = (await my_tasks(contributor, f"project={OLD_PILOT}&{INCLUDE}")).json()
    assert my_titles(only_old) == ["Parent"]


# AC5 (adversarial): the My tasks cursor is bound to the scope. A viewer stays at 403 (AC-21)
async def test_my_tasks_cursor_scope_and_viewer(app: FastAPI, world: World) -> None:
    await _seed_mine(world)
    contributor = await world.browser(app, "contributor")
    cursor = (await my_tasks(contributor, f"limit=1&{INCLUDE}")).json()["next_cursor"]
    result = await my_tasks(contributor, f"cursor={cursor}")
    assert (result.status, result.json()) == (400, INVALID_CURSOR)
    following = await my_tasks(contributor, f"limit=1&cursor={cursor}&{INCLUDE}")
    assert my_titles(following.json()) == ["Parent"]
    viewer = await world.browser(app, "viewer")
    result = await my_tasks(viewer, INCLUDE)
    assert (result.status, result.json()) == (403, FORBIDDEN)


# ---- Task counts by scope (PR-03, DEC-62.7) ----


async def _seed_counts(world: World) -> None:
    await add_task(world, 720001, "Live", PLATFORM, INTRANET)
    await add_task(world, 720002, "Own", PLATFORM, INTRANET, archived=True)
    await add_task(world, 720003, "Old live", PLATFORM, OLD_PILOT)
    await add_task(world, 720004, "Old own", PLATFORM, OLD_PILOT, archived=True)


def _counts(page: dict[str, Any]) -> dict[str, int]:
    return {item["name"]: item["task_counts"]["todo"] for item in page["items"]}


# AC6 (D-06, DEC-62.7, FL-01): the list counts follow the list scope
async def test_list_counts_by_scope(app: FastAPI, world: World) -> None:
    await _seed_counts(world)
    contributor = await world.browser(app, "contributor")
    default = (await get(contributor, "/api/v1/projects")).json()
    assert _counts(default)["Intranet refresh"] == 1
    assert "Old pilot" not in _counts(default)
    included_page = (await get(contributor, "/api/v1/projects", INCLUDE)).json()
    included = _counts(included_page)
    old = next(item for item in included_page["items"] if item["name"] == "Old pilot")
    assert old["lifecycle_status"] == "completed"  # AT-121.66 (DEC-10)
    assert (included["Intranet refresh"], included["Old pilot"]) == (2, 2)
    archived = (await get(contributor, "/api/v1/projects", "archive_scope=archived_only")).json()
    assert _counts(archived) == {"Old pilot": 2}


# AC6 (DEC-62.7, D-03.C): the page counts follow the scope, for viewers too. An archived project
# shows zero by default
async def test_page_counts_by_scope(app: FastAPI, world: World) -> None:
    await _seed_counts(world)
    for name in ("contributor", "viewer"):
        browser = await world.browser(app, name)
        path = f"/api/v1/projects/{OLD_PILOT}"
        assert (await get(browser, path)).json()["task_counts"] == ZERO
        assert (await get(browser, path, INCLUDE)).json()["task_counts"] == {**ZERO, "todo": 2}
        only = (await get(browser, path, "archive_scope=archived_only")).json()
        assert only["task_counts"] == {**ZERO, "todo": 2}
    contributor = await world.browser(app, "contributor")
    path = f"/api/v1/projects/{INTRANET}"
    only = (await get(contributor, path, "archive_scope=archived_only")).json()
    assert only["task_counts"] == {**ZERO, "todo": 1}
    assert (await get(contributor, path, "archive_scope=bogus")).status == 422


# AC6 (adversarial, POL-03): a count never holds a hidden project, in any scope
async def test_counts_hide_invisible_projects(app: FastAPI, world: World) -> None:
    hidden = await add_project(
        world, 720010, "Hidden archive", visibility="restricted", archived=True
    )
    await add_task(world, 720011, "Hidden row", PLATFORM, hidden)
    contributor = await world.browser(app, "contributor")
    for scope in ("include_archived", "archived_only"):
        page = (await get(contributor, "/api/v1/projects", f"archive_scope={scope}")).json()
        assert "Hidden archive" not in _counts(page)
    result = await get(contributor, f"/api/v1/projects/{hidden}", INCLUDE)
    assert (result.status, result.json()) == (404, NOT_FOUND)


# ---- The D-06 truth table, one row per case (AT-121.11 to AT-121.44) ----

# (row, project, own flag, in Unarchived only, in Include archived, in Archived only)
D06_ROWS = [
    (1, INTRANET, False, True, True, False),
    (2, INTRANET, True, False, True, True),
    (3, OLD_PILOT, False, False, True, True),
    (4, OLD_PILOT, True, False, True, True),
    (5, None, False, True, True, False),
    (6, None, True, False, True, True),
]


async def _seed_d06(world: World) -> dict[int, str]:
    titles: dict[int, str] = {}
    for row, project, archived, *_ in D06_ROWS:
        titles[row] = f"Table row {row} quasar"
        task_id = await add_task(
            world, 730000 + row, titles[row], PLATFORM, project, archived=archived
        )
        await assign_rows(world, task_id, "contributor")
    return titles


# AT-121.11 to AT-121.20 (archived view), AT-121.21 to AT-121.32 (My tasks) and AT-121.33 to
# AT-121.44 (search): each D-06 row in each view and scope
async def test_d06_truth_table(app: FastAPI, world: World) -> None:
    titles = await _seed_d06(world)
    contributor = await world.browser(app, "contributor")
    team_rows = _titles((await _list(contributor, "teams", PLATFORM)).json())
    project_rows = _titles((await _list(contributor, "projects", INTRANET)).json())
    project_rows += _titles((await _list(contributor, "projects", OLD_PILOT)).json())
    every = "state=todo&state=in_progress&state=blocked&state=done"
    mine = my_titles((await my_tasks(contributor, every)).json())
    mine_all = my_titles((await my_tasks(contributor, f"{every}&{INCLUDE}")).json())
    found = [item["title"] for item in (await search(contributor, "quasar")).json()["items"]]
    found_all = await search(contributor, "quasar", INCLUDE)
    found_all_titles = [item["title"] for item in found_all.json()["items"]]
    for row, project, _archived, unarchived, included, archived_only in D06_ROWS:
        title = titles[row]
        assert (title in team_rows) is archived_only, row
        if project is not None:
            assert (title in project_rows) is archived_only, row
        assert (title in mine) is unarchived, row
        assert (title in mine_all) is included, row
        assert (title in found) is unarchived, row
        assert (title in found_all_titles) is included, row


# AC10 (D-06, AT-26.2): the board of an archived project names the flag and holds no card
async def test_archived_project_board_flag(app: FastAPI, world: World) -> None:
    await add_task(world, 740001, "Old card", PLATFORM, OLD_PILOT)
    contributor = await world.browser(app, "contributor")
    body = (await get(contributor, f"/api/v1/projects/{OLD_PILOT}/board")).json()
    assert body["project"]["archived"] is True
    assert all(column["items"] == [] and column["total"] == 0 for column in body["columns"])
    live = (await get(contributor, f"/api/v1/projects/{INTRANET}/board")).json()
    assert live["project"]["archived"] is False
