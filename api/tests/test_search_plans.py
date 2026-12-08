"""Search query plans -- packet 037 AC8 (FND-01 "indexed queries").

A `T-` or `P-` term must use the existing unique display-number index on PostgreSQL 17. A number
alone and a text term match names and titles with an infix LIKE, which no btree index serves.
They read the authorised rows until a `pg_trgm` index exists (OI-12, spec 037 Follow-ups).

Set `SEARCH_PRINT_PLANS=1` and run with `-s` to print the plans for the test plan. The value
`analyze` prints `EXPLAIN ANALYZE` with the real times. The name has no
`PM_` prefix, because an autouse fixture removes those variables.
"""

from __future__ import annotations

import os
from typing import Any

import pytest
from sqlalchemy import Select, func, select
from sqlalchemy.ext.asyncio import AsyncEngine

from access_support import World, run
from detail_support import INTRANET, PLATFORM
from pm.modules.search.service import search_hits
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
    await run(world.engine, "ANALYZE project")
    await run(world.engine, "ANALYZE task")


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
        assert "Seq Scan on task" not in plan, plan
        assert "Seq Scan on project" not in plan or index == "task_display_number_key", plan


async def test_text_plans_recorded(world: World) -> None:
    """Records the number-alone and text plans. They scan the authorised rows (OI-12)."""
    await _seed(world)
    for term in (str(BASE + 104), "seed task 104"):
        page, total = await _plans(world, "contributor", term)
        assert "Seq Scan on task" in page, page
        assert "Seq Scan on task" in total, total
