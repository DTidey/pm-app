"""The access checks of many actors -- packet 056 AC4.

`permitted_many()` must give, for each pair, the result of `permitted()` with that actor alone. The
pairs mix every fixture role, a suspended actor, an old scope, control frames, more IDs than
`ID_BATCH`, more actors than `BRANCH_BATCH` and actors in many teams (round 2, `PARAM_BATCH`).
"""

from __future__ import annotations

import dataclasses
import uuid
from typing import Any

from fastapi import FastAPI
from sqlalchemy import event, text

from access_support import World, run
from admin_support import DATA, PLATFORM
from field_support import insert_fields
from pm.db.engine import read_snapshot
from pm.live.checks import ID_BATCH, Check, Scope, permitted
from pm.live.set_checks import BRANCH_BATCH, PARAM_BATCH, permitted_many
from pm.policy.actor import Actor
from subscription_support import INTRANET, PRIVATE, RESEARCH
from task_support import insert_task

NAMES = ("admin", "owner", "contributor", "viewer", "stranger", "outsider", "suspended")
Pairs = list[tuple[Actor | None, Check | None]]


async def _one_by_one(app: FastAPI, pairs: Pairs) -> list[bool]:
    async with read_snapshot(app.state.engine) as connection:
        return [(await permitted(connection, actor, [check]))[0] for actor, check in pairs]


async def _together(app: FastAPI, pairs: Pairs) -> tuple[list[bool], int]:
    """The results of `permitted_many()`, and the number of its statements."""
    engine = app.state.engine
    statements: list[str] = []

    def trace(conn: Any, cursor: Any, statement: str, *args: Any) -> None:
        statements.append(statement)

    async with read_snapshot(engine) as connection:
        event.listen(engine.sync_engine, "before_cursor_execute", trace)
        try:
            found = await permitted_many(connection, pairs)
        finally:
            event.remove(engine.sync_engine, "before_cursor_execute", trace)
    return found, len(statements)


async def _checks(world: World) -> list[Check | None]:
    owner = world.users["owner"]
    operational = await insert_task(world.engine, PLATFORM, None, created_by=owner)
    research = await insert_task(world.engine, PLATFORM, RESEARCH, created_by=owner)
    private = await insert_task(world.engine, PLATFORM, PRIVATE, created_by=owner)
    async with world.engine.connect() as connection:
        projects = list((await connection.execute(text("SELECT id FROM project"))).scalars())
    checks: list[Check | None] = [None]
    checks += [Check(board=project) for project in projects]
    checks += [Check(task=task) for task in (operational, research, private, uuid.uuid7())]
    checks += [Check(inbox=world.users[name]) for name in ("contributor", "viewer")]
    checks += [
        Check(task=uuid.uuid7(), old_scope=Scope(RESEARCH, PLATFORM)),
        Check(task=uuid.uuid7(), old_scope=Scope(None, PLATFORM)),
        Check(task=uuid.uuid7(), old_scope=Scope(None, DATA)),
        Check(task=private, old_scope=Scope(INTRANET, PLATFORM)),
        Check(board=RESEARCH, task=research),
    ]
    return checks


# AC4: every role, a suspended actor, a missing actor, old scopes and control frames
async def test_same_result_as_permitted(app: FastAPI, world: World) -> None:
    actors: list[Actor | None] = [await world.actor(name) for name in NAMES] + [None]
    pairs: Pairs = [(actor, check) for actor in actors for check in await _checks(world)]
    expected = await _one_by_one(app, pairs)
    found, _count = await _together(app, pairs)
    assert found == expected
    assert True in found and False in found


# AC4 adversarial: two actors with the same check get different answers in one statement. The
# owner reads the private board, the contributor does not
async def test_actors_do_not_mix(app: FastAPI, world: World) -> None:
    owner, contributor = await world.actor("owner"), await world.actor("contributor")
    pairs: Pairs = [(contributor, Check(board=PRIVATE)), (owner, Check(board=PRIVATE))] * 2
    found, count = await _together(app, pairs)
    assert found == [False, True, False, True]
    assert count == 1


# AC4 adversarial: more task IDs than ID_BATCH for one actor, and more actors than BRANCH_BATCH.
# The results stay the same
async def test_batches_keep_the_result(app: FastAPI, world: World) -> None:
    contributor = await world.actor("contributor")
    research = await insert_task(world.engine, PLATFORM, RESEARCH, created_by=world.users["owner"])
    many_ids: Pairs = [(contributor, Check(task=uuid.uuid7())) for _ in range(ID_BATCH + 10)]
    many_ids.append((contributor, Check(task=research)))
    found, count = await _together(app, many_ids)
    assert found == await _one_by_one(app, many_ids)
    # Round 2: each branch keeps at most ID_BATCH IDs, and the two branches (about 520 bind
    # parameters) now share one statement under PARAM_BATCH
    assert found[-1] is True and count == 1
    # Actors that exist only in memory: the selectors read only the actor fields
    crowd = [dataclasses.replace(contributor, user_id=uuid.uuid7()) for _ in range(BRANCH_BATCH)]
    crowd.append(dataclasses.replace(contributor, team_ids=frozenset()))
    many_actors: Pairs = [(actor, Check(board=RESEARCH)) for actor in crowd]
    found, count = await _together(app, many_actors)
    assert found == await _one_by_one(app, many_actors)
    assert found[:-1] == [True] * BRANCH_BATCH and found[-1] is False
    assert count == 2


# Adversarial: control frames only, or only actors that read nothing, make no query
async def test_nothing_to_check_makes_no_query(app: FastAPI, world: World) -> None:
    suspended = await world.actor("suspended")
    pairs: Pairs = [
        (None, None),
        (suspended, Check(board=INTRANET)),
        (None, Check(task=uuid.uuid7())),
    ]
    found, count = await _together(app, pairs)
    assert found == [True, False, False]
    assert count == 0


def _member_of_many(actor: Actor, teams: int, restored: int) -> Actor:
    """The actor with `teams` more team IDs and `restored` restored teams. The extra IDs exist
    only in memory: they add bind parameters to every selector, and they match no row."""
    extra = frozenset(uuid.uuid7() for _ in range(teams))
    return dataclasses.replace(
        actor,
        user_id=uuid.uuid7(),
        team_ids=actor.team_ids | extra,
        restored_team_ids=frozenset(uuid.uuid7() for _ in range(restored)),
    )


# Round 2 (Codex finding 2): 250 actors with 300 teams and 50 restored teams each. One part of
# 250 such branches needs about 160,000 bind parameters. Each statement now stays under
# PARAM_BATCH, the results equal `permitted()`, and the old scope conditions split too
async def test_many_teams_stay_under_the_parameter_limit(app: FastAPI, world: World) -> None:
    contributor = await world.actor("contributor")
    research = await insert_task(world.engine, PLATFORM, RESEARCH, created_by=world.users["owner"])
    crowd = [_member_of_many(contributor, 300, 50) for _ in range(BRANCH_BATCH)]
    pairs: Pairs = [(actor, Check(board=RESEARCH)) for actor in crowd]
    pairs += [(actor, Check(task=research)) for actor in crowd]
    pairs += [
        (actor, Check(task=uuid.uuid7(), old_scope=Scope(RESEARCH, PLATFORM))) for actor in crowd
    ]
    engine = app.state.engine
    sizes: list[int] = []

    def trace(conn: Any, cursor: Any, statement: str, parameters: Any, *args: Any) -> None:
        sizes.append(len(parameters))

    async with read_snapshot(engine) as connection:
        event.listen(engine.sync_engine, "before_cursor_execute", trace)
        try:
            found = await permitted_many(connection, pairs)
        finally:
            event.remove(engine.sync_engine, "before_cursor_execute", trace)
    assert found == await _one_by_one(app, pairs)
    assert all(found)  # Platform is still one of the teams of each actor
    assert max(sizes) <= PARAM_BATCH < 32_767
    assert sum(sizes) > 3 * PARAM_BATCH  # the limit really split the parts


# Packet 153 AC4 (AC-27 rules 2, 3 and 9, AT-83 project page): the project page checks and the
# viewer key rule give the same result in `permitted_many()` as in `permitted()`, the check
# that `AccessWatcher` and the check before send use
async def test_project_pages_same_result(app: FastAPI, world: World) -> None:
    await insert_fields(world.engine, world.users["admin"], 1)
    hidden = "f_000001"
    await run(world.engine, "UPDATE field_definition SET contributors_only = true")
    async with world.engine.connect() as connection:
        projects = list((await connection.execute(text("SELECT id FROM project"))).scalars())
    checks: list[Check | None] = [Check(project=project) for project in projects]
    checks += [Check(project=uuid.uuid7())]
    checks += [Check(project=INTRANET, keys=keys) for keys in ((hidden,), (hidden, "name"))]
    actors: list[Actor | None] = [await world.actor(name) for name in NAMES] + [None]
    pairs: Pairs = [(actor, check) for actor in actors for check in checks]
    expected = await _one_by_one(app, pairs)
    found, _count = await _together(app, pairs)
    assert found == expected
    viewer, contributor = await world.actor("viewer"), await world.actor("contributor")
    hidden_only = Check(project=INTRANET, keys=(hidden,))
    keyed: Pairs = [(viewer, hidden_only), (contributor, hidden_only)]
    assert await _one_by_one(app, keyed) == [False, True]
    readable = [Check(project=project) for project in (INTRANET, RESEARCH, PRIVATE)]
    pages: Pairs = [(viewer, check) for check in readable]
    assert await _one_by_one(app, pages) == [True, False, False]
