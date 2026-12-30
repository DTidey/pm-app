"""The project access before-state of `Actor` -- packet 156 (spec 147 section d, I4-09a).

AT-88 (machinery) and AT-107 (machinery): a grant, visibility or owner change replaces project
access. The before-state fields of `Actor` let `project_visible()`, `scope_visible()` and
`_task_visible()` give the view before the change, on the rows after it. No route exists yet,
so each change is SQL on the owner role (as packet 120 and `test_project_link_access.py` do).
AC-03, AC-04, AC-12, AC-17, AC-25, AC-27 rules 17 and 18, AC-29 rules 1 and 2, DEC-32.1.
"""

from __future__ import annotations

import dataclasses
import uuid
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

import pytest
from fastapi import FastAPI
from sqlalchemy import ColumnElement, exists, false, or_, true
from sqlalchemy.engine import Dialect

from access_support import World, run
from pm.auth.models import Role
from pm.db.engine import read_snapshot
from pm.live.checks import Check, permitted
from pm.live.set_checks import permitted_many
from pm.modules.projects.enums import Visibility
from pm.modules.projects.models import project, project_access_grant
from pm.modules.teams.models import team
from pm.policy.actor import Actor, ProjectGrant, load_actor, load_actors
from pm.policy.selectors import project_visible
from project_before_support import (
    BOARD_PACK,
    DATA,
    FINANCE,
    INTRANET,
    LEGACY,
    NAMES,
    OLD_PILOT,
    PLATFORM,
    PRIVATE,
    RESEARCH,
    SCOPES,
    model_view,
    read_rows,
    seed_tasks,
    sql_view,
)

ORG, RESTRICTED = Visibility.ORGANISATION, Visibility.RESTRICTED
Users = dict[str, uuid.UUID]


def _grant(
    project_id: uuid.UUID, *, user: uuid.UUID | None = None, team: uuid.UUID | None = None
) -> ProjectGrant:
    return ProjectGrant(project_id, user, team)


async def _add(world: World, grant: ProjectGrant) -> None:
    await run(
        world.engine,
        "INSERT INTO project_access_grant (id, project_id, user_id, team_id, created_by)"
        " VALUES (:id, :p, :u, :t, :by)",
        id=uuid.uuid7(), p=grant.project_id, u=grant.user_id, t=grant.team_id,
        by=world.users["admin"],
    )  # fmt: skip


async def _remove(world: World, grant: ProjectGrant) -> None:
    await run(
        world.engine,
        "DELETE FROM project_access_grant WHERE project_id = :p"
        " AND user_id IS NOT DISTINCT FROM :u AND team_id IS NOT DISTINCT FROM :t",
        p=grant.project_id, u=grant.user_id, t=grant.team_id,
    )  # fmt: skip


async def _visibility(world: World, project_id: uuid.UUID, value: Visibility) -> None:
    sql = "UPDATE project SET visibility = :v WHERE id = :p"
    await run(world.engine, sql, v=value.value, p=project_id)


async def _owner(world: World, project_id: uuid.UUID, name: str) -> None:
    sql = "UPDATE project SET owner_id = :o WHERE id = :p"
    await run(world.engine, sql, o=world.users[name], p=project_id)


async def _retire(world: World, team_id: uuid.UUID) -> None:
    await run(world.engine, "UPDATE team SET retired = true WHERE id = :t", t=team_id)


Fields = Callable[[Users, Actor], dict[str, Any]]


@dataclass(frozen=True)
class Case:
    """An access change, the before-state fields that undo it, and who sees a difference."""

    change: Callable[[World], Any]
    fields: Fields
    changed: frozenset[str]
    setup: Callable[[World], Any] | None = None


def _restored(*grants: Callable[[Users], ProjectGrant]) -> Fields:
    return lambda users, _actor: {"restored_grants": frozenset(g(users) for g in grants)}


def _hidden(*grants: Callable[[Users], ProjectGrant]) -> Fields:
    return lambda users, _actor: {"hidden_grants": frozenset(g(users) for g in grants)}


def _was_visible(project_id: uuid.UUID, old: Visibility) -> Fields:
    return lambda _users, _actor: {"replaced_visibility": frozenset({(project_id, old)})}


def _was_owned(project_id: uuid.UUID, name: str) -> Fields:
    return lambda users, _actor: {"replaced_owners": frozenset({(project_id, users[name])})}


def _viewer_on_finance(users: Users) -> ProjectGrant:
    return _grant(FINANCE, user=users["viewer"])


def _contributor_on_private(users: Users) -> ProjectGrant:
    return _grant(PRIVATE, user=users["contributor"])


def _team_grant(project_id: uuid.UUID, team_id: uuid.UUID) -> Callable[[Users], ProjectGrant]:
    return lambda _users: _grant(project_id, team=team_id)


def _stranger_on_board_pack(users: Users) -> ProjectGrant:
    return _grant(BOARD_PACK, user=users["stranger"])


async def _research_opened(world: World) -> None:
    """A team grant removal, a visibility change and an owner transfer of one project."""
    await _remove(world, _grant(RESEARCH, team=PLATFORM))
    await _visibility(world, RESEARCH, ORG)
    await _owner(world, RESEARCH, "stranger")


def _research_before(users: Users, actor: Actor) -> dict[str, Any]:
    return {
        "restored_grants": frozenset({_grant(RESEARCH, team=PLATFORM)}),
        "replaced_visibility": frozenset({(RESEARCH, RESTRICTED)}),
        "replaced_owners": frozenset({(RESEARCH, users["owner"])}),
    }


async def _platform_retired_and_ungranted(world: World) -> None:
    await _remove(world, _grant(RESEARCH, team=PLATFORM))
    await _retire(world, PLATFORM)


def _platform_before(users: Users, actor: Actor) -> dict[str, Any]:
    """The retirement undo of packet 028 and the grant removal undo, together."""
    member = actor.user_id in {users[name] for name in ("owner", "contributor", "suspended")}
    return {
        "team_ids": actor.team_ids | ({PLATFORM} if member else set()),
        "restored_team_ids": frozenset({PLATFORM}),
        "restored_grants": frozenset({_grant(RESEARCH, team=PLATFORM)}),
    }


def _seed_only(*names: str) -> frozenset[str]:
    return frozenset(names)


CASES = {
    # AT-107 (machinery): a Portfolio viewer loses a user grant of a restricted project
    "user-grant-removed-viewer": Case(
        lambda world: _remove(world, _viewer_on_finance(world.users)),
        _restored(_viewer_on_finance),
        _seed_only("viewer"),
    ),
    "user-grant-removed-contributor": Case(
        lambda world: _remove(world, _stranger_on_board_pack(world.users)),
        _restored(_stranger_on_board_pack),
        _seed_only("stranger"),
        setup=lambda world: _add(world, _stranger_on_board_pack(world.users)),
    ),
    "user-grant-added": Case(
        lambda world: _add(world, _contributor_on_private(world.users)),
        _hidden(_contributor_on_private),
        _seed_only("contributor"),
    ),
    # AT-88 (machinery): a team member loses the project through a team grant removal
    "team-grant-removed": Case(
        lambda world: _remove(world, _grant(RESEARCH, team=PLATFORM)),
        _restored(_team_grant(RESEARCH, PLATFORM)),
        _seed_only("contributor"),
    ),
    "team-grant-added-viewer": Case(
        lambda world: _add(world, _grant(PRIVATE, team=DATA)),
        _hidden(_team_grant(PRIVATE, DATA)),
        _seed_only("viewer"),
    ),
    "team-grant-added-contributor": Case(
        lambda world: _add(world, _grant(BOARD_PACK, team=PLATFORM)),
        _hidden(_team_grant(BOARD_PACK, PLATFORM)),
        _seed_only("owner", "contributor"),
    ),
    # DEC-32.1: a grant to a retired team gives no access, before or after
    "retired-team-grant-removed": Case(
        lambda world: _remove(world, _grant(FINANCE, team=LEGACY)),
        _restored(_team_grant(FINANCE, LEGACY)),
        frozenset(),
    ),
    "retired-team-grant-added": Case(
        lambda world: _add(world, _grant(PRIVATE, team=LEGACY)),
        _hidden(_team_grant(PRIVATE, LEGACY)),
        frozenset(),
    ),
    "restricted-to-organisation": Case(
        lambda world: _visibility(world, PRIVATE, ORG),
        _was_visible(PRIVATE, RESTRICTED),
        _seed_only("contributor", "viewer", "stranger", "outsider"),
    ),
    # AT-107 (machinery): every reader through organisation visibility loses the project
    "organisation-to-restricted": Case(
        lambda world: _visibility(world, INTRANET, RESTRICTED),
        _was_visible(INTRANET, ORG),
        _seed_only("contributor", "viewer", "stranger", "outsider"),
    ),
    "archived-organisation-to-restricted": Case(
        lambda world: _visibility(world, OLD_PILOT, RESTRICTED),
        _was_visible(OLD_PILOT, ORG),
        _seed_only("owner", "viewer", "stranger", "outsider"),
    ),
    # AT-88 (machinery): the former owner of a restricted project with no other route
    "owner-transferred": Case(
        lambda world: _owner(world, PRIVATE, "contributor"),
        _was_owned(PRIVATE, "owner"),
        _seed_only("owner", "contributor"),
    ),
    "owner-transferred-to-viewer": Case(
        lambda world: _owner(world, PRIVATE, "viewer"),
        _was_owned(PRIVATE, "owner"),
        _seed_only("owner", "viewer"),
    ),
    "grant-visibility-owner-together": Case(
        _research_opened, _research_before, _seed_only("viewer", "stranger", "outsider")
    ),
    "grant-removal-and-retirement": Case(
        _platform_retired_and_ungranted, _platform_before, _seed_only("owner", "contributor")
    ),
}


async def _before_actors(world: World, case: Case) -> dict[str, Actor]:
    actors = {name: await world.actor(name) for name in NAMES}
    return {
        name: dataclasses.replace(actor, **case.fields(world.users, actor))
        for name, actor in actors.items()
    }


# AT-88 and AT-107 (machinery), AC3 and AC4: for every user, the before-state reproduces the view
# before the change, the plain actor gives the view after it, and the Python model agrees with
# the SQL in both states
@pytest.mark.parametrize("name", sorted(CASES))
async def test_before_state_reproduces_the_view_before(world: World, name: str) -> None:
    case = CASES[name]
    await seed_tasks(world)
    if case.setup is not None:
        await case.setup(world)
    before = {user: await sql_view(world, await world.actor(user)) for user in NAMES}
    await case.change(world)
    rows = await read_rows(world)
    befores = await _before_actors(world, case)
    changed = set()
    for user in NAMES:
        after_actor = await world.actor(user)
        after = await sql_view(world, after_actor)
        assert await sql_view(world, befores[user]) == before[user], user
        assert model_view(rows, befores[user]) == before[user], user
        assert model_view(rows, after_actor) == after, user
        if after != before[user]:
            changed.add(user)
    assert changed == case.changed


def _checks(tasks: list[uuid.UUID], projects: list[uuid.UUID]) -> list[Check | None]:
    checks: list[Check | None] = [Check(board=project_id) for project_id in projects]
    checks += [Check(project=project_id) for project_id in projects]
    checks += [Check(task=task_id) for task_id in tasks]
    checks += [Check(task=uuid.uuid7(), old_scope=scope) for scope in SCOPES]
    return checks


# AC4 parity: `permitted_many()`, which `AccessWatcher` uses, gives the result of `permitted()`
# for before-state actors of each kind of change (AT-88, AT-107 machinery)
@pytest.mark.parametrize(
    "name", ["user-grant-removed-viewer", "team-grant-added-contributor",
             "organisation-to-restricted", "owner-transferred", "grant-removal-and-retirement"],
)  # fmt: skip
async def test_before_state_same_in_permitted_many(app: FastAPI, world: World, name: str) -> None:
    case = CASES[name]
    await seed_tasks(world)
    await case.change(world)
    rows = await read_rows(world)
    checks = _checks([task_id for task_id, *_rest in rows.tasks], sorted(rows.visibility))
    befores = await _before_actors(world, case)
    pairs: list[tuple[Actor | None, Check | None]] = [
        (actor, check) for actor in befores.values() for check in checks
    ]
    async with read_snapshot(app.state.engine) as connection:
        together = await permitted_many(connection, pairs)
        alone = [(await permitted(connection, actor, [check]))[0] for actor, check in pairs]
    assert together == alone
    assert any(together) and not all(together)


def _main_project_visible(actor: Actor | None) -> ColumnElement[bool]:
    """`project_visible()` and `_team_grant()` as main had them before packet 156, verbatim."""
    if actor is None or not actor.enabled:
        return false()
    if actor.role is Role.SERVICE_ADMINISTRATOR:
        return true()
    active: ColumnElement[bool] = team.c.retired.is_(False)
    if actor.restored_team_ids:
        active = or_(active, team.c.id.in_(sorted(actor.restored_team_ids)))
    routes: list[ColumnElement[bool]] = [
        project.c.visibility == Visibility.ORGANISATION.value,
        project.c.owner_id == actor.user_id,
        exists()
        .where(
            project_access_grant.c.project_id == project.c.id,
            project_access_grant.c.user_id == actor.user_id,
        )
        .correlate(project),
    ]
    if actor.team_ids:
        team_route = exists().where(
            project_access_grant.c.project_id == project.c.id,
            project_access_grant.c.team_id.in_(sorted(actor.team_ids)),
            team.c.id == project_access_grant.c.team_id,
            active,
        )
        routes.append(team_route.correlate(project))
    return or_(*routes)


def _compiled(condition: ColumnElement[bool], dialect: Dialect) -> tuple[str, dict[str, Any]]:
    compiled = condition.compile(dialect=dialect)
    return compiled.string, dict(compiled.params)


# AC5 regression: with no before-state, `project_visible()` is the SQL of main, with the same
# parameters, for every fixture user, a missing actor and a retirement before-state of packet 028.
# `scope_visible()`, `_task_visible()` and the other selectors build on it unchanged
async def test_no_before_state_keeps_the_main_condition(world: World) -> None:
    actors: list[Actor | None] = [None, *[await world.actor(name) for name in NAMES]]
    contributor = await world.actor("contributor")
    actors.append(dataclasses.replace(contributor, restored_team_ids=frozenset({LEGACY})))
    for actor in actors:
        dialect = world.engine.dialect
        assert _compiled(project_visible(actor), dialect) == _compiled(
            _main_project_visible(actor), dialect
        )


BEFORE_STATE_FIELDS = ("restored_grants", "hidden_grants", "replaced_visibility", "replaced_owners")


# AC1: `load_actor()` and `load_actors()` never set a before-state field, and an actor built
# without them has the default `frozenset()` in each
async def test_loaded_actor_has_no_before_state(world: World) -> None:
    async with world.engine.connect() as connection:
        loaded = [await load_actor(connection, world.users[name]) for name in NAMES]
        many = await load_actors(connection, [world.users[name] for name in NAMES])
    built = Actor(uuid.uuid7(), Role.CONTRIBUTOR, True, frozenset(), 1)
    actors = [*loaded, *many.values(), built]
    assert len(actors) == 2 * len(NAMES) + 1
    for actor in actors:
        assert actor is not None
        for name in BEFORE_STATE_FIELDS:
            assert getattr(actor, name) == frozenset(), (actor.user_id, name)


# AC5 regression: with no before-state, every selector result on the fixture is the result of
# the AC-03, AC-04 and AC-17 rules (the Python model)
async def test_no_before_state_keeps_every_result(world: World) -> None:
    await seed_tasks(world)
    rows = await read_rows(world)
    for name in NAMES:
        actor = await world.actor(name)
        assert await sql_view(world, actor) == model_view(rows, actor), name
    assert await sql_view(world, None) == model_view(rows, None)


# Adversarial: a before-state names grants of another user and of a team of another user. They
# open and hide nothing for this actor
async def test_adversarial_grants_of_others_change_nothing(world: World) -> None:
    await seed_tasks(world)
    stranger = await world.actor("stranger")
    before = dataclasses.replace(
        stranger,
        restored_grants=frozenset(
            {_grant(PRIVATE, user=world.users["viewer"]), _grant(PRIVATE, team=DATA)}
        ),
        hidden_grants=frozenset({_grant(FINANCE, user=world.users["viewer"])}),
    )
    assert await sql_view(world, before) == await sql_view(world, stranger)


# Adversarial (DEC-32.1): a stale actor still carries the retired Legacy team. A restored grant
# to Legacy opens nothing. Only a restored retirement as well opens the project
async def test_adversarial_restored_grant_of_retired_team(world: World) -> None:
    contributor = await world.actor("contributor")
    stale = dataclasses.replace(
        contributor,
        team_ids=contributor.team_ids | {LEGACY},
        restored_grants=frozenset({_grant(PRIVATE, team=LEGACY)}),
    )
    assert "Private budget" not in (await sql_view(world, stale)).projects
    unretired = dataclasses.replace(stale, restored_team_ids=frozenset({LEGACY}))
    assert "Private budget" in (await sql_view(world, unretired)).projects


# Adversarial: a hidden grant hides that grant only. The viewer keeps Finance review through a
# Data team grant, and hiding the Data grant keeps the named grant
async def test_adversarial_hidden_grant_keeps_other_routes(world: World) -> None:
    await _add(world, _grant(FINANCE, team=DATA))
    viewer = await world.actor("viewer")
    named = _grant(FINANCE, user=world.users["viewer"])
    for hidden in (named, _grant(FINANCE, team=DATA)):
        before = dataclasses.replace(viewer, hidden_grants=frozenset({hidden}))
        assert "Finance review" in (await sql_view(world, before)).projects
    both = dataclasses.replace(viewer, hidden_grants=frozenset({named, _grant(FINANCE, team=DATA)}))
    assert "Finance review" not in (await sql_view(world, both)).projects


# Adversarial: a replaced visibility or owner of one project leaves every other project alone,
# and a replaced owner opens nothing for a user who was not that owner
async def test_adversarial_replaced_values_stay_on_their_project(world: World) -> None:
    await seed_tasks(world)
    stranger = await world.actor("stranger")
    plain = await sql_view(world, stranger)
    before = dataclasses.replace(
        stranger,
        replaced_visibility=frozenset({(PRIVATE, ORG)}),
        replaced_owners=frozenset({(INTRANET, world.users["owner"])}),
    )
    view = await sql_view(world, before)
    assert view.projects == plain.projects | {"Private budget"}
    assert view.tasks > plain.tasks


# Adversarial: an inconsistent before-state is refused when the actor is built
@pytest.mark.parametrize(
    "fields",
    [
        {"restored_grants": frozenset({_grant(PRIVATE, team=DATA)}),
         "hidden_grants": frozenset({_grant(PRIVATE, team=DATA)})},
        {"restored_grants": frozenset({_grant(PRIVATE)})},
        {"hidden_grants": frozenset({_grant(PRIVATE, user=uuid.uuid7(), team=DATA)})},
        {"replaced_visibility": frozenset({(PRIVATE, ORG), (PRIVATE, RESTRICTED)})},
        {"replaced_owners": frozenset({(PRIVATE, uuid.uuid7()), (PRIVATE, uuid.uuid7())})},
    ],
    ids=["present-and-absent", "no-grantee", "two-grantees", "two-visibilities", "two-owners"],
)  # fmt: skip
def test_adversarial_inconsistent_before_state(fields: dict[str, Any]) -> None:
    with pytest.raises(ValueError):
        Actor(uuid.uuid7(), Role.CONTRIBUTOR, True, frozenset(), 1, **fields)
