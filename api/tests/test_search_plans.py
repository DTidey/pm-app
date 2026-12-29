"""Search query plans -- packet 037 AC8 (FND-01 "indexed queries").

A `T-` or `P-` term must use the existing unique display-number index on PostgreSQL 17. A number
alone and a text term match names and titles with an infix LIKE, which no btree index serves.
They use a sequential scan until OI-12 confirms `pg_trgm` (David, PM-16 A, 2026-12-08).

Set `SEARCH_PRINT_PLANS=1` and run with `-s` to print the plans for the test plan. The value
`analyze` prints `EXPLAIN ANALYZE` with the real times. The name has no
`PM_` prefix, because an autouse fixture removes those variables.
"""

from __future__ import annotations

import os
import re
from typing import Any

import pytest
from sqlalchemy import Select, func, select
from sqlalchemy.ext.asyncio import AsyncEngine

from access_support import World, run
from detail_support import INTRANET, PLATFORM
from pm.modules.search.service import search_branches, search_hits
from pm.modules.search.terms import parse_term

TASKS, PROJECTS, BASE = 20_000, 2_000, 1_000_000


async def _seed(world: World) -> None:
    owner = world.users["owner"]
    await run(
        world.engine,
        "INSERT INTO project (id, display_number, name, owner_id, created_by, updated_by)"
        " SELECT gen_random_uuid(), :base + g, 'Seed project ' || g, :o, :o, :o"
        " FROM generate_series(1, :n) AS g",
        base=BASE,
        n=PROJECTS,
        o=owner,
    )
    await run(
        world.engine,
        "INSERT INTO task (id, display_number, title, team_id, project_id, project_board_rank,"
        " team_board_rank, created_by, updated_by)"
        " SELECT gen_random_uuid(), :base + g, 'Seed task ' || g, :team, :project, 'a0', 'a0',"
        " :o, :o"
        " FROM generate_series(1, :n) AS g",
        base=BASE,
        n=TASKS,
        team=PLATFORM,
        project=INTRANET,
        o=owner,
    )
    # Packet 144: every table that the search plans read, so that no stale statistics remain
    await run(world.engine, "ANALYZE project, task, project_access_grant, team")


async def _plan(engine: AsyncEngine, statement: Select[Any]) -> str:
    options = {"render_postcompile": True}
    compiled = statement.compile(dialect=engine.dialect, compile_kwargs=options)
    explain = "EXPLAIN ANALYZE" if os.environ.get("SEARCH_PRINT_PLANS") == "analyze" else "EXPLAIN"
    async with engine.connect() as connection:
        result = await connection.exec_driver_sql(f"{explain} {compiled}", compiled.params)
        return "\n".join(row[0] for row in result.all())


async def _plans(world: World, actor_name: str, term: str) -> tuple[str, str]:
    """The plans of the page query and of the total."""
    hits = search_hits(await world.actor(actor_name), parse_term(term))
    assert hits is not None
    key = (hits.c.grp, hits.c.kind, hits.c.number)
    page = await _plan(world.engine, select(hits).order_by(*key).limit(51))
    total = await _plan(world.engine, select(func.count()).select_from(hits))
    if os.environ.get("SEARCH_PRINT_PLANS"):
        print(f"\n=== {actor_name} q={term} (page) ===\n{page}\n=== total ===\n{total}")
    return page, total


@pytest.mark.parametrize("actor_name", ["contributor", "admin"])
@pytest.mark.parametrize(
    ("term", "index"),
    [
        (f"T-{BASE + 104}", "task_display_number_key"),
        (f"t-{BASE + 1}", "task_display_number_key"),
        (f"P-{BASE + 104}", "project_display_number_key"),
    ],
)
async def test_prefixed_terms_use_the_unique_index(
    world: World, actor_name: str, term: str, index: str
) -> None:
    await _seed(world)
    for plan in await _plans(world, actor_name, term):
        assert index in plan, plan
        assert not _seq_scan(plan, "task"), plan
        assert not _seq_scan(plan, "project") or index == "task_display_number_key", plan


async def test_bare_number_uses_both_indexes(world: World) -> None:
    """Round 3: a bare number has a display-ID branch per record type that uses the unique index,
    and a text branch per type with a sequential scan (PM-16 A, David, 2026-12-08)."""
    await _seed(world)
    for actor_name in ("contributor", "admin"):
        for plan in await _plans(world, actor_name, str(BASE + 104)):
            assert "task_display_number_key" in plan, plan
            assert "project_display_number_key" in plan, plan
            assert _seq_scan(plan, "task"), plan  # the text branch


def _seq_scan(plan: str, table: str) -> bool:
    """True when the plan scans `table` itself in sequence.

    A scan of a table whose name only starts with `table` does not count.
    """
    return re.search(rf"Seq Scan on {table}(?!\w)", plan) is not None


def test_seq_scan_matches_the_relation_only() -> None:
    """A CI plan had `Seq Scan on project_access_grant`, which a plain substring check read as a
    scan of `project`."""
    assert _seq_scan("  ->  Seq Scan on project p  (cost=0.00..1.01)", "project")
    assert _seq_scan("Seq Scan on project", "project")
    assert not _seq_scan("  ->  Seq Scan on project_access_grant g  (cost=0.00..1.01)", "project")
    assert not _seq_scan("Index Scan using project_display_number_key on project", "project")


def _has_id_predicate(sql: str) -> bool:
    return "display_number =" in sql or "display_number BETWEEN" in sql


# Round 3 generalising check: every query shape. Each branch with a display-ID predicate has no
# text predicate (no LIKE), and its plan uses the unique index of its record type. A text branch
# compares no display ID except the NOT that removes the rows of the display-ID branch.
@pytest.mark.parametrize(
    ("term", "id_branches", "text_branches"),
    [
        (f"T-{BASE + 104}", ["task"], []),
        (f"P-{BASE + 104}", ["project"], []),
        (str(BASE + 104), ["project", "task"], ["project", "task"]),
        ("seed task 104", [], ["project", "task"]),
        ("RI-3", [], ["project", "task"]),
    ],
)
async def test_every_shape_keeps_id_and_text_apart(
    world: World, term: str, id_branches: list[str], text_branches: list[str]
) -> None:
    await _seed(world)
    actor = await world.actor("contributor")
    seen_id: list[str] = []
    seen_text: list[str] = []
    for branch in search_branches(actor, parse_term(term)):
        sql = str(branch.compile(dialect=world.engine.dialect))
        kind = "task" if "FROM task" in sql else "project"
        plan = await _plan(world.engine, branch)
        if os.environ.get("SEARCH_PRINT_PLANS"):
            print(f"\n=== branch q={term} {kind} ===\n{plan}")
        if "LIKE" in sql:
            seen_text.append(kind)
            assert "NOT (" in sql or not _has_id_predicate(sql), sql
        else:
            seen_id.append(kind)
            assert _has_id_predicate(sql), sql
            assert f"{kind}_display_number_key" in plan, plan
    assert seen_id == id_branches
    assert seen_text == text_branches


async def test_prefix_alone_lists_the_type(world: World) -> None:
    """`T-` alone has one branch with no predicate on the display number: it lists every
    readable task, so a scan of the authorised rows is the expected plan."""
    await _seed(world)
    branches = search_branches(await world.actor("contributor"), parse_term("T-"))
    assert len(branches) == 1
    sql = str(branches[0].compile(dialect=world.engine.dialect))
    assert "LIKE" not in sql
    assert not _has_id_predicate(sql)
    if os.environ.get("SEARCH_PRINT_PLANS"):
        print(f"\n=== branch q=T- task ===\n{await _plan(world.engine, branches[0])}")


async def test_text_plans_recorded(world: World) -> None:
    """Records the text plan. PM-16 A accepts its sequential scan."""
    await _seed(world)
    page, total = await _plans(world, "contributor", "seed task 104")
    assert _seq_scan(page, "task"), page
    assert _seq_scan(total, "task"), total
