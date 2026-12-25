"""The FIX-02 scale profile in memory -- packet 046 (AC1-AC7, AC9 input checks).

No database: these tests read the rows that `generate()` returns. `test_scale_load.py` loads
the same rows into PostgreSQL 17.
"""

from __future__ import annotations

import argparse
import datetime
import random
import uuid
from collections import Counter
from collections.abc import Callable
from functools import cache
from typing import Any

import pytest

from pm.operator.database import url_database_names
from pm.operator.scale import profile as p
from pm.operator.scale.access import reads_project
from pm.operator.scale.command import divisor_argument, reference_argument, seed_argument
from pm.operator.scale.generate import digest, generate
from pm.operator.scale.load import Refused, refuse_dev_database
from pm.operator.scale.people import People, generate_people
from pm.operator.scale.projects import ProjectPlan, generate_projects
from pm.operator.scale.rows import ScaleData
from pm.operator.scale.tasks import (
    TaskPlan,
    _place,
    in_default_view,
    in_expanded_view,
    plan_tasks,
)

REFERENCE = datetime.datetime(2026, 12, 12, tzinfo=datetime.UTC)
ISSUER = "https://issuer.example.test"
TEST_DIVISOR = 10
# AC3 (FIX-03): the digest of generator version 5 (packet 112) for seed 46 at divisor 10. A
# change of the generated rows or of the workload list changes it. Then raise GENERATOR_VERSION
# and pin the new value.
PINNED_DIGEST = "d83262c497f146b639c07e7208453abdbc068f541cc94a214b8a21cc308d51e8"


@cache
def scaled(seed: int = p.DEFAULT_SEED) -> ScaleData:
    return generate(seed, REFERENCE, ISSUER, p.ScaleProfile(TEST_DIVISOR))


def _column(data: ScaleData, table: str, name: str) -> list[object]:
    rows = data.table(table)
    index = rows.columns.index(name)
    return [row[index] for row in rows.rows]


def _tasks(data: ScaleData) -> list[dict[str, object]]:
    rows = data.table("task")
    return [dict(zip(rows.columns, row, strict=True)) for row in rows.rows]


def _largest(data: ScaleData) -> list[dict[str, object]]:
    return [t for t in _tasks(data) if t["project_id"] == data.largest_project]


# AC1: the FIX-02 counts of the full profile.
def test_full_profile_counts() -> None:
    data = generate(p.DEFAULT_SEED, REFERENCE, ISSUER)
    counts = data.counts()
    assert (counts["user"], counts["team"], counts["project"], counts["task"]) == (
        350, 20, 500, 50_000,
    )  # fmt: skip
    projects = _column(data, "task", "project_id")
    assert sum(1 for value in projects if value is not None) == 40_000
    assert sum(1 for value in projects if value is None) == 10_000
    assert len(_largest(data)) == 5_000
    assert len(data.workload) == 30


# AC2: the divisor scales the task volumes only.
def test_scaled_profile_counts() -> None:
    data, full = scaled(), generate(p.DEFAULT_SEED, REFERENCE, ISSUER)
    projects = _column(data, "task", "project_id")
    assert (len(projects), sum(1 for value in projects if value is None)) == (5_000, 1_000)
    assert len(_largest(data)) == 500
    for table in ("user", "team", "team_membership", "project", "project_access_grant"):
        assert data.table(table).rows == full.table(table).rows
    assert data.workload[0].subject == full.workload[0].subject


def _share(values: list[object], total: int) -> dict[object, float]:
    return {key: count * 100 / total for key, count in Counter(values).items()}


# AC2: every class share of the profile table is exact at divisor 10.
def test_class_shares_are_exact() -> None:
    data = scaled()
    tasks = _tasks(data)
    largest = _largest(data)
    others = [t for t in tasks if t["project_id"] not in (None, data.largest_project)]
    for group in (largest, others, [t for t in tasks if t["project_id"] is None]):
        assert _share([t["workflow_state"] for t in group], len(group)) == p.STATE_SHARES
        long = sum(1 for t in group if len(str(t["title"])) == 250)
        assert long * 100 == p.LONG_TEXT_TASKS * len(group)
    archived = sum(1 for t in tasks if t["archived"])
    assert archived * 100 == p.ARCHIVED_TASKS * (len(tasks) - len(largest))
    per_task = Counter(row[0] for row in data.table("task_assignment").rows)
    sizes = Counter(min(per_task.get(t["id"], 0), 2) for t in tasks)
    assert _share(list(sizes.elements()), len(tasks)) == p.ASSIGNEE_SHARES
    assert max(per_task.values()) == p.MAX_ASSIGNEES


# AC2: account roles, suspension, visibility and lifecycle classes.
def test_structure_classes() -> None:
    data = scaled()
    roles = Counter(_column(data, "user", "role"))
    assert roles == {"service_administrator": 5, "contributor": 50, "portfolio_viewer": 295}
    assert sum(1 for s in _column(data, "user", "suspended") if s) == len(p.SUSPENDED) == 15
    assert Counter(_column(data, "project", "visibility")) == {
        "organisation": 350, "restricted": 150,
    }  # fmt: skip
    assert Counter(_column(data, "project", "lifecycle_status")) == {
        state.value: count for state, count in p.LIFECYCLE.items()
    }
    assert sum(1 for a in _column(data, "project", "archived") if a) == p.ARCHIVED_PROJECTS
    assert sum(1 for r in _column(data, "team", "retired") if r) == 1
    names = [str(name) for name in _column(data, "team", "name")]
    assert len({name.strip().lower() for name in names}) == 20
    assert max(len(name) for name in names) == 100


# AC3: the same arguments give the same digest. Another seed gives another digest.
def test_digest_is_deterministic() -> None:
    first = generate(p.DEFAULT_SEED, REFERENCE, ISSUER, p.ScaleProfile(TEST_DIVISOR))
    assert digest(first) == digest(scaled())
    assert digest(first) == PINNED_DIGEST


# AC3 (adversarial): seed, reference time, issuer and divisor each change the digest.
@pytest.mark.parametrize(
    ("seed", "reference", "issuer", "divisor"),
    [
        (47, REFERENCE, ISSUER, TEST_DIVISOR),
        (0, REFERENCE, ISSUER, TEST_DIVISOR),
        (p.DEFAULT_SEED, REFERENCE + datetime.timedelta(seconds=1), ISSUER, TEST_DIVISOR),
        (p.DEFAULT_SEED, REFERENCE, ISSUER + "/other", TEST_DIVISOR),
        (p.DEFAULT_SEED, REFERENCE, ISSUER, 20),
    ],
)
def test_digest_changes(seed: int, reference: datetime.datetime, issuer: str, divisor: int) -> None:
    other = generate(seed, reference, issuer, p.ScaleProfile(divisor))
    assert digest(other) != digest(scaled())


# AC3 (round 4, adversarial): the round 3 workload list (10 Contributors, 20 viewers) leaves
# every row of seed 46 the same, and the digest still changes, because it covers the list.
def test_digest_covers_the_workload_list(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(p, "WORKLOAD", (*range(6, 16), *range(56, 76)))
    old = generate(p.DEFAULT_SEED, REFERENCE, ISSUER, p.ScaleProfile(TEST_DIVISOR))
    assert old.tables == scaled().tables
    assert digest(old) != digest(scaled())


# AC3 (adversarial): the same instant in another time zone gives the same rows.
def test_reference_time_zone_is_normalised() -> None:
    other = REFERENCE.astimezone(datetime.timezone(datetime.timedelta(hours=5)))
    data = generate(p.DEFAULT_SEED, other, ISSUER, p.ScaleProfile(TEST_DIVISOR))
    assert digest(data) == digest(scaled())


def test_reference_time_needs_a_zone() -> None:
    with pytest.raises(ValueError, match="time zone"):
        generate(p.DEFAULT_SEED, REFERENCE.replace(tzinfo=None), ISSUER)


# AC4: every ID is a UUIDv7 and every key is unique.
def test_ids_are_uuid7_and_unique() -> None:
    data = scaled()
    for table in ("user", "team", "project", "project_access_grant", "task", "activity"):
        ids = _column(data, table, "id")
        assert all(isinstance(i, uuid.UUID) and i.version == 7 for i in ids)
        assert len(set(ids)) == len(ids)
    pairs = [(row[0], row[1]) for row in data.table("task_assignment").rows]
    assert len(set(pairs)) == len(pairs)


# AC4: every timestamp is before the reference time, and each project is older than its tasks.
def _times(data: ScaleData, table: str, name: str) -> list[datetime.datetime]:
    values = _column(data, table, name)
    times = [value for value in values if isinstance(value, datetime.datetime)]
    assert len(times) == len(values)
    return times


def test_times_before_reference() -> None:
    data = scaled()
    created = dict(zip(_column(data, "project", "id"), _times(data, "project", "created_at"),
                       strict=True))  # fmt: skip
    for table, name in (("user", "created_at"), ("project", "created_at"),
                        ("task", "updated_at"), ("activity", "occurred_at")):  # fmt: skip
        assert all(value < REFERENCE for value in _times(data, table, name))
    task_ids = _column(data, "task", "project_id")
    for project_id, moment in zip(task_ids, _times(data, "task", "created_at"), strict=True):
        if project_id is not None:
            assert created[project_id] < moment


# AC5: the largest board is larger than every other project board and every team board.
def test_largest_board_in_memory() -> None:
    data = scaled()
    tasks = [t for t in _tasks(data) if not t["archived"]]
    projects = Counter(t["project_id"] for t in tasks if t["project_id"] is not None)
    (first, size), (_second, second) = projects.most_common(2)
    assert (first, size) == (data.largest_project, 500)
    assert second < size
    assert max(Counter(t["team_id"] for t in tasks).values()) < size
    assert len({t["team_id"] for t in _largest(data)}) == p.LARGEST_BOARD_TEAMS


# AC7: the denied paths exist in the grant rows.
def test_denied_paths_exist() -> None:
    data = scaled()
    grants = data.table("project_access_grant").rows
    retired = next(row[0] for row in data.table("team").rows if row[3])
    suspended = {row[0] for row in data.table("user").rows if row[6]}
    by_project: dict[object, list[tuple[object, object]]] = {}
    for row in grants:
        by_project.setdefault(row[1], []).append((row[2], row[3]))
    restricted = [row[0] for row in data.table("project").rows if row[4] == "restricted"]
    assert sum(1 for pid in restricted if pid not in by_project) == 15
    assert sum(1 for pid in restricted if by_project.get(pid) == [(None, retired)]) == 10
    only_suspended = [pid for pid in restricted if len(by_project.get(pid, [])) == 1
                      and by_project[pid][0][0] in suspended]  # fmt: skip
    assert len(only_suspended) == 5


# AC7: the workload list is stable and mixed, and viewers 0056-0060 read organisation projects.
def test_workload_accounts() -> None:
    data = scaled()
    subjects = [account.subject for account in data.workload]
    # Round 4 (David): 20 Contributors read task boards, 10 Portfolio viewers read projects.
    assert subjects == [f"fix02-user-{n:04d}" for n in (*range(6, 26), *range(56, 66))]
    assert Counter(account.role for account in data.workload) == {
        "contributor": 20, "portfolio_viewer": 10,
    }  # fmt: skip
    assert not set(p.WORKLOAD) & p.SUSPENDED
    counts = {account.number: account for account in data.workload}
    assert all(counts[n].visible_projects == 350 for n in p.ORG_ONLY_VIEWERS)
    assert all(counts[n].readable_tasks == 0 for n in range(56, 66))
    assert all(counts[n].readable_tasks > 0 for n in range(6, 26))
    assert any(counts[n].visible_projects > 350 for n in range(61, 66))
    assert subjects == [account.subject for account in scaled(7).workload]


# AC9: invalid input of the command exits with status 2 through argparse.
@pytest.mark.parametrize("value", ["-1", "1.5", "", "x", "٣"])
def test_seed_argument_rejects(value: str) -> None:
    with pytest.raises(argparse.ArgumentTypeError):
        seed_argument(value)


@pytest.mark.parametrize("value", ["2026-12-12T00:00:00", "yesterday", ""])
def test_reference_argument_rejects(value: str) -> None:
    with pytest.raises(argparse.ArgumentTypeError):
        reference_argument(value)


@pytest.mark.parametrize("value", ["0", "3", "200", "-10", "ten"])
def test_divisor_argument_rejects(value: str) -> None:
    with pytest.raises(argparse.ArgumentTypeError):
        divisor_argument(value)


def test_arguments_accept() -> None:
    assert seed_argument("0") == 0
    assert reference_argument("2026-12-12T05:00:00+05:00") == REFERENCE
    assert divisor_argument("100").largest_board == 50


# AC9: the database name pm_app_dev is refused before any connection, in every form.
@pytest.mark.parametrize(
    "url",
    [
        "postgresql+psycopg://u:p@db.example.test/pm_app_dev?sslmode=require",
        "postgresql+psycopg://u:p@db.example.test/PM_APP_DEV?sslmode=require",
        "postgresql+psycopg://u:p@db.example.test/other?dbname=pm_app_dev&sslmode=require",
    ],
)
def test_refuse_dev_database(url: str) -> None:
    with pytest.raises(Refused, match="pm_app_dev"):
        refuse_dev_database(url_database_names(url))


def test_other_database_names_pass() -> None:
    for name in ("pm_app_dev_scale", "pm_scale"):
        url = f"postgresql+psycopg://u:p@db.example.test/{name}?sslmode=require"
        assert url_database_names(url) == [name]
        refuse_dev_database(url_database_names(url))


# Divisor 100 (the brief's example) keeps every class: some projects have no task then.
def test_divisor_100_keeps_classes() -> None:
    data = generate(p.DEFAULT_SEED, REFERENCE, ISSUER, p.ScaleProfile(100))
    tasks = _tasks(data)
    assert (len(tasks), len(_largest(data))) == (500, 50)
    assert {t["workflow_state"] for t in tasks} == {s.value for s in p.STATE_SHARES}
    assert sum(1 for t in tasks if len(str(t["title"])) == 250) == 10


# ---- Round 2: guarantees at every seed, not only at the default seed ----

SEEDS = range(50)


@cache
def _structure(seed: int) -> tuple[People, list[ProjectPlan], int]:
    people, _tables = generate_people(seed, REFERENCE, ISSUER)
    projects, _tables, largest = generate_projects(seed, REFERENCE, people)
    return people, projects, largest


def _board_sizes(plans: list[TaskPlan], largest: int, old_done: bool) -> tuple[int, int]:
    """The size of the largest board and of the next board, project or team. Archived cards are
    never on a board. Done cards outside the KX-05 window count only with `old_done`."""
    shown = [t for t in plans if not t.archived and (old_done or t.state.value != "done"
                                                     or t.in_window)]  # fmt: skip
    projects = Counter(t.project for t in shown if t.project is not None)
    teams = Counter(t.team for t in shown)
    others = [n for project, n in projects.items() if project != largest]
    return projects[largest], max(others + list(teams.values()))


# AC5 (round 2, finding 3): the designated board is strictly the largest of every project board
# and every team board, with and without older Done cards, at every seed and divisor. Seed 8 at
# divisor 100 broke this before the capacity cap.
@pytest.mark.parametrize("divisor", [100, 10])
def test_largest_board_at_every_seed(divisor: int) -> None:
    profile = p.ScaleProfile(divisor)
    for seed in (8, *SEEDS):
        people, projects, largest = _structure(seed)
        plans = plan_tasks(seed, REFERENCE, profile, people, projects, largest)
        for old_done in (True, False):
            size, next_size = _board_sizes(plans, largest, old_done)
            assert size == profile.largest_board > next_size, (seed, old_done)
        teams = {t.team for t in plans if t.project == largest}
        assert len(teams) == p.LARGEST_BOARD_TEAMS, seed


# AC5, AC7 (round 2, finding 4): at least two workload Contributors read the largest board, so
# they can write on it (TK-03.P), at every seed. Seed 48 had none before.
def test_workload_writers_on_largest_board_at_every_seed() -> None:
    contributors = [n for n in p.WORKLOAD if n in p.CONTRIBUTORS]
    for seed in (48, *SEEDS):
        people, projects, largest = _structure(seed)
        board = projects[largest]
        writers = [n for n in contributors if n in board.writers]
        assert len(writers) >= p.LARGEST_BOARD_WORKLOAD_WRITERS, seed
        assert all(reads_project(n, board.access, people) for n in writers)


# AC7 (round 2, general check): the denied paths and the organisation-only viewers do not depend
# on the seed.
def test_denied_paths_at_every_seed() -> None:
    for seed in SEEDS:
        people, projects, _largest = _structure(seed)
        classes = Counter(plan.grant_class for plan in projects)
        assert classes == p.GRANT_CLASSES, seed
        for plan in projects:
            denied = {p.GrantClass.RETIRED_TEAM_ONLY, p.GrantClass.SUSPENDED_USER_ONLY,
                      p.GrantClass.NO_GRANT}  # fmt: skip
            if plan.grant_class in denied:
                readers = {n for n in people.users if reads_project(n, plan.access, people)}
                admins = {n for n in p.ADMINISTRATORS if n not in p.SUSPENDED}
                assert readers == admins | ({plan.access.owner} - p.SUSPENDED), seed
            if not plan.access.organisation:
                assert not any(reads_project(n, plan.access, people) for n in p.ORG_ONLY_VIEWERS)


def _same_order_groups(plans: list[TaskPlan], view: Callable[[TaskPlan], bool]) -> int:
    """The project, team and state groups with more than one task in the board view whose
    project board order equals their team board order."""
    groups: dict[tuple[object, ...], list[TaskPlan]] = {}
    for plan in plans:
        if plan.project is not None and view(plan):
            groups.setdefault((plan.project, plan.team, plan.state), []).append(plan)
    same = 0
    for group in groups.values():
        if len(group) > 1:
            by_project = sorted(group, key=lambda t: t.ranks["project"])
            by_team = sorted(group, key=lambda t: t.ranks["team"])
            same += by_project == by_team
    return same


# AC6 (round 2, round 3 finding 4): the two orders differ for every project, team and state with
# more than one task, in the default board view (no archived task, no Done task outside the
# KX-05 window) and in the expanded Done view, at every seed. Seed 46 at divisor 10 kept tasks
# 703 and 1329 in the same order before round 3.
@pytest.mark.parametrize("divisor", [100, 10])
def test_board_orders_differ_at_every_seed(divisor: int) -> None:
    for seed in (46, *SEEDS):
        people, projects, largest = _structure(seed)
        plans = plan_tasks(seed, REFERENCE, p.ScaleProfile(divisor), people, projects, largest)
        for view in (in_default_view, in_expanded_view, _all_tasks):
            assert _same_order_groups(plans, view) == 0, (seed, view.__name__)


def _all_tasks(_plan: TaskPlan) -> bool:
    """Every task of the column, archived tasks included (the rank calculations)."""
    return True


class _FirstChoice(random.Random):
    """A stub stream whose choice() always returns the first candidate."""

    def choice(self, seq: Any) -> Any:
        return seq[0]


# AC5 (round 3, finding 3): the largest board has a task on each of its home teams, even when
# every draw takes the same team.
def test_largest_board_has_every_home_team() -> None:
    people, projects, largest = _structure(p.DEFAULT_SEED)
    plans = plan_tasks(p.DEFAULT_SEED, REFERENCE, p.ScaleProfile(100), people, projects, largest)
    for plan in plans:
        plan.project, plan.team = None, 0
    _place(_FirstChoice(1), plans, projects, largest)
    teams = {plan.team for plan in plans if plan.project == largest}
    assert teams == set(projects[largest].home_teams)
    assert len(teams) == p.LARGEST_BOARD_TEAMS
