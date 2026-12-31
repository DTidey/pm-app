"""The per-recipient access check of the live path (AC-27 rules 2-5, 12 and 13, packet 028).

One check serves the subscribe request, the check before send in the hand-off transaction and the
re-check after an access change. It uses the policy functions of the REST reads (POL-01):
- a project board: `visible_projects()` and `authorize(project.board.read)`, as
  `GET /api/v1/projects/{project_id}/board`
- a team board (packet 081): `authorize(team.board.read)` on the team row, as
  `GET /api/v1/teams/{team_id}/board` (AC-18, AC-27 rule 2)
- a task: `visible_tasks()`, as `GET /api/v1/tasks/{task_id}`, or `scope_visible()` for the old
  scope of a moved task (AC-27 rule 12)
- an inbox: the actor's own ID and `authorize(inbox.use)` (AC-21)
- a project page (packet 153, spec 147 section h): `visible_projects()` and
  `authorize(project.read)`, as `GET /api/v1/projects/{project_id}` (AC-27 rules 2 and 3).

Packet 153 (AC-27 rule 9, ARCHITECTURE.md 6.3): a `project.changed` frame names the changed field
keys in its check, never in its text. A Portfolio viewer gets it only when one of the keys is not
a "Contributors only" field key. A check without keys has no such part.

`permitted()` checks a whole batch with at most four queries (ARCHITECTURE.md 6.3, batch mode).

Packet 110 (spec 065 section g, round 8, AC-27 rules 7 and 14): a frame of a CF-10 job names its
changed tasks and their originating scope (`changed`, `change_scope`). It passes only when the
recipient reads that scope and reads at least one of the tasks now. The OR rule of `old_scope`
does not apply to it. The task part is one `EXISTS` query with the task IDs as one array.
"""

from __future__ import annotations

import asyncio
import hashlib
import uuid
from collections.abc import Iterable, Iterator, Sequence
from dataclasses import dataclass, field, replace

from sqlalchemy import any_, bindparam, func, select
from sqlalchemy.dialects.postgresql import ARRAY, UUID
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine

from pm.live.models import outbox
from pm.live.topics import Topic, TopicKind
from pm.modules.fields.models import field_definition
from pm.modules.projects.models import project
from pm.modules.tasks.models import task
from pm.modules.teams.models import team
from pm.policy.actions import Action, ProjectRecord, TeamRecord, authorize
from pm.policy.actor import Actor, load_actor
from pm.policy.selectors import scope_visible, visible_projects, visible_tasks
from pm.policy.snapshot import actor_snapshot


@dataclass(frozen=True)
class Scope:
    """The project link and the responsible team of a task before a change."""

    project_id: uuid.UUID | None
    team_id: uuid.UUID


ID_BYTES = 16  # one UUID


@dataclass(frozen=True, slots=True)
class TaskIds:
    """Packet 116: the task IDs of a CF-10 check, 16 bytes each in their order. A tuple of 50,000
    `uuid.UUID` objects holds about 5.8 MB. These bytes hold 800 KB and the queue counts them.
    The SHA-256 digest of the bytes stands for them in hash and equality, so neither costs time
    in proportion to the IDs on the hub event loop. Equal IDs in the same order stay equal."""

    data: bytes = field(default=b"", repr=False, compare=False)
    digest: bytes = field(init=False, repr=False)

    def __post_init__(self) -> None:
        if len(self.data) % ID_BYTES:
            raise ValueError("task IDs take 16 bytes each")
        object.__setattr__(self, "digest", hashlib.sha256(self.data).digest())

    @classmethod
    def of(cls, ids: Iterable[uuid.UUID]) -> TaskIds:
        return cls(b"".join(task_id.bytes for task_id in ids))

    @property
    def nbytes(self) -> int:
        return len(self.data)

    def __len__(self) -> int:
        return len(self.data) // ID_BYTES

    def __iter__(self) -> Iterator[uuid.UUID]:
        return self.part(0, len(self))

    def part(self, start: int, stop: int) -> Iterator[uuid.UUID]:
        """The IDs from index `start` to `stop`, as `uuid.UUID` objects."""
        for offset in range(start * ID_BYTES, min(stop, len(self)) * ID_BYTES, ID_BYTES):
            yield uuid.UUID(bytes=self.data[offset : offset + ID_BYTES])


NO_TASKS = TaskIds()
# Packet 116: the IDs rebuilt as `uuid.UUID` between two loop turns. 50,000 take about 39 ms, so
# a part holds the loop for about 3.5 ms
UNPACK_IDS = 5_000


async def unpacked(ids: TaskIds) -> list[uuid.UUID]:
    """Packet 116: the IDs as `uuid.UUID` objects for the query, with a loop turn after each
    part of UNPACK_IDS."""
    found: list[uuid.UUID] = []
    for start in range(0, len(ids), UNPACK_IDS):
        found.extend(ids.part(start, start + UNPACK_IDS))
        await asyncio.sleep(0)
    return found


@dataclass(frozen=True)
class Check:
    """What a recipient must be able to read. Every named part must pass."""

    board: uuid.UUID | None = None  # this project board
    task: uuid.UUID | None = None  # this task now, or in `old_scope`
    old_scope: Scope | None = None
    inbox: uuid.UUID | None = None  # this user's own inbox
    team_board: uuid.UUID | None = None  # packet 081: this team board
    # Packet 081: a departure from this team board. The recipient must not read `task` on it
    # now. A reader of the task after a project-link move keeps the card on the team board
    off_team: uuid.UUID | None = None
    # Packet 110: the tasks of a CF-10 frame and their scope when the job changed them. Both
    # parts must pass: the scope, and current access to at least one of the tasks. Packet 116:
    # compact IDs with a digest for hash and equality
    changed: TaskIds = NO_TASKS
    change_scope: Scope | None = None
    # Packet 153: this project page, and the changed field keys of a `project.changed` frame
    project: uuid.UUID | None = None
    keys: tuple[str, ...] = ()


def topic_check(topic: Topic) -> Check:
    """The subscribe check of a topic, and its re-check after an access change."""
    if topic.kind is TopicKind.PROJECT_BOARD:
        return Check(board=topic.id)
    if topic.kind is TopicKind.TASK:
        return Check(task=topic.id)
    if topic.kind is TopicKind.TEAM_BOARD:
        return Check(team_board=topic.id)
    if topic.kind is TopicKind.PROJECT:
        return Check(project=topic.id)
    return Check(inbox=topic.id)


def collapsed_check(topic: Topic, checks: Iterable[Check]) -> Check:
    """The one check that replaces the checks of a frame past its bound (`pm.live.outqueue`).
    Usually the topic check. Packet 153: a project page frame keeps its project and the union of
    the changed keys of its checks. A frame leaves when one of its checks passes, and for a
    viewer that is the case exactly when the union holds a key that is not "Contributors only".
    A check without keys passes for every reader of the page, so it gives the topic check."""
    found = list(checks)
    page = Check(project=topic.id)
    if (
        topic.kind is not TopicKind.PROJECT
        or not found
        or any(not check.keys or replace(check, keys=()) != page for check in found)
    ):
        return topic_check(topic)
    return Check(project=topic.id, keys=tuple(sorted({key for c in found for key in c.keys})))


ID_BATCH = 500  # round 4 (finding 3): the IDs of one access query
SCOPE_BATCH = 100  # round 4: the scope conditions of one access query


def batches[T](items: list[T], size: int) -> list[list[T]]:
    return [items[start : start + size] for start in range(0, len(items), size)]


async def _readable_tasks(
    connection: AsyncConnection, actor: Actor, ids: set[uuid.UUID]
) -> set[uuid.UUID]:
    readable: set[uuid.UUID] = set()
    for part in batches(sorted(ids), ID_BATCH):
        statement = visible_tasks(actor).with_only_columns(task.c.id).where(task.c.id.in_(part))
        readable |= set((await connection.execute(statement)).scalars())
    return readable


async def _readable_boards(
    connection: AsyncConnection, actor: Actor, ids: set[uuid.UUID]
) -> set[uuid.UUID]:
    readable: set[uuid.UUID] = set()
    for part in batches(sorted(ids), ID_BATCH):
        rows = await connection.execute(visible_projects(actor).where(project.c.id.in_(part)))
        readable |= {
            row.id
            for row in rows
            if authorize(actor, Action.PROJECT_BOARD_READ, ProjectRecord.from_row(row))
        }
    return readable


async def readable_projects(
    connection: AsyncConnection, actor: Actor, ids: set[uuid.UUID]
) -> set[uuid.UUID]:
    """Packet 153: the project pages that the actor reads, as `GET /api/v1/projects/{id}`."""
    readable: set[uuid.UUID] = set()
    for part in batches(sorted(ids), ID_BATCH):
        rows = await connection.execute(visible_projects(actor).where(project.c.id.in_(part)))
        readable |= {
            row.id
            for row in rows
            if authorize(actor, Action.PROJECT_READ, ProjectRecord.from_row(row))
        }
    return readable


async def hidden_keys(connection: AsyncConnection, keys: set[str]) -> frozenset[str]:
    """Packet 153: the "Contributors only" field keys among `keys`. A standard field key names no
    field definition, so it is never one of them."""
    hidden: set[str] = set()
    for part in batches(sorted(keys), ID_BATCH):
        statement = select(field_definition.c.key).where(
            field_definition.c.key.in_(part), field_definition.c.contributors_only.is_(True)
        )
        hidden |= set((await connection.execute(statement)).scalars())
    return frozenset(hidden)


def viewer_keys(actor: Actor, checks: Iterable[Check | None]) -> set[str]:
    """Packet 153: the changed keys that a Portfolio viewer's checks name. Other roles read every
    field, so they need no lookup."""
    if actor.is_contributor:
        return set()
    return {key for check in checks if check is not None for key in check.keys}


async def team_records(
    connection: AsyncConnection, ids: set[uuid.UUID]
) -> dict[uuid.UUID, TeamRecord]:
    """Packet 081: the policy record of each existing team among `ids`."""
    found: dict[uuid.UUID, TeamRecord] = {}
    for part in batches(sorted(ids), ID_BATCH):
        rows = await connection.execute(
            select(team.c.id, team.c.retired).where(team.c.id.in_(part))
        )
        found.update({row.id: TeamRecord.from_row(row) for row in rows})
    return found


def team_boards_readable(actor: Actor, teams: dict[uuid.UUID, TeamRecord]) -> set[uuid.UUID]:
    """Packet 081: the team boards that the actor opens (AC-18, `_team_board()`)."""
    return {
        team_id
        for team_id, record in teams.items()
        if authorize(actor, Action.TEAM_BOARD_READ, record)
    }


async def task_teams(
    connection: AsyncConnection, ids: set[uuid.UUID]
) -> dict[uuid.UUID, uuid.UUID]:
    """Packet 081: the responsible team of each existing task among `ids`, for `off_team`.

    Packet 157 (D-06): only a task that a team board shows has a team here. An archived task and
    a task of an archived project are on no team board, so a departure frame of an archive
    passes."""
    found: dict[uuid.UUID, uuid.UUID] = {}
    parent_shown = task.c.project_id.is_(None) | project.c.archived.is_(False)
    shown = task.c.archived.is_(False) & parent_shown
    for part in batches(sorted(ids), ID_BATCH):
        rows = await connection.execute(
            select(task.c.id, task.c.team_id)
            .outerjoin(project, project.c.id == task.c.project_id)
            .where(task.c.id.in_(part), shown)
        )
        found.update({row.id: row.team_id for row in rows})
    return found


async def _readable_scopes(
    connection: AsyncConnection, actor: Actor, scopes: set[Scope]
) -> set[Scope]:
    ordered = sorted(scopes, key=lambda scope: (str(scope.project_id), str(scope.team_id)))
    readable: set[Scope] = set()
    for part in batches(ordered, SCOPE_BATCH):
        conditions = [
            scope_visible(actor, scope.project_id, scope.team_id).label(f"s{index}")
            for index, scope in enumerate(part)
        ]
        row = (await connection.execute(select(*conditions))).one()
        readable |= {scope for scope, ok in zip(part, row, strict=True) if ok}
    return readable


async def reads_any(connection: AsyncConnection, actor: Actor, ids: Sequence[uuid.UUID]) -> bool:
    """Packet 110: one `EXISTS` over the tasks that the actor reads now, with `ids` as one array
    parameter. It never falls back to a board check (spec 065 section g)."""
    wanted = bindparam("changed", list(ids), type_=ARRAY(UUID(as_uuid=True)))
    statement = visible_tasks(actor).with_only_columns(task.c.id).where(task.c.id == any_(wanted))
    return bool(await connection.scalar(select(statement.exists())))


async def changes_pass(
    connection: AsyncConnection, items: Sequence[tuple[Actor, Check]]
) -> list[bool]:
    """Packet 110: the CF-10 part of each check, for an enabled actor. A check without `changed`
    passes here."""
    results: list[bool] = []
    for actor, check in items:
        if not check.changed:
            results.append(True)
            continue
        scope = check.change_scope
        scope_ok = scope is not None and bool(
            (await _readable_scopes(connection, actor, {scope})) == {scope}
        )
        ok = scope_ok and await reads_any(connection, actor, await unpacked(check.changed))
        results.append(ok)
    return results


async def permitted(
    connection: AsyncConnection, actor: Actor | None, checks: Sequence[Check | None]
) -> list[bool]:
    """One result for each check. None is a control frame: it always passes here, because the
    session step of the hand-off is its check. A missing or suspended actor reads nothing."""
    if all(check is None for check in checks):
        return [True] * len(checks)
    if actor is None or not actor.enabled:
        return [check is None for check in checks]
    present = [check for check in checks if check is not None]
    tasks = await _readable_tasks(connection, actor, {c.task for c in present if c.task})
    boards = await _readable_boards(connection, actor, {c.board for c in present if c.board})
    teams = team_boards_readable(
        actor, await team_records(connection, {c.team_board for c in present if c.team_board})
    )
    placed = await task_teams(connection, {c.task for c in present if c.off_team and c.task})
    scopes = await _readable_scopes(
        connection,
        actor,
        {c.old_scope for c in present if c.old_scope and c.task not in tasks},
    )
    changed = await changes_pass(
        connection, [(actor, check) for check in checks if check is not None]
    )
    pages = await readable_projects(connection, actor, {c.project for c in present if c.project})
    hidden = await hidden_keys(connection, viewer_keys(actor, present))
    passes = iter(changed)
    return [
        check is None
        or (
            next(passes)
            and _passes(
                check, actor, tasks, boards, scopes, teams, placed, projects=pages, hidden=hidden
            )
        )
        for check in checks
    ]


def _passes(
    check: Check,
    actor: Actor,
    tasks: set[uuid.UUID],
    boards: set[uuid.UUID],
    scopes: set[Scope],
    teams: set[uuid.UUID],
    placed: dict[uuid.UUID, uuid.UUID],
    *,
    projects: set[uuid.UUID] | frozenset[uuid.UUID] = frozenset(),
    hidden: frozenset[str] = frozenset(),
) -> bool:
    if check.board is not None and check.board not in boards:
        return False
    if check.project is not None and check.project not in projects:
        return False
    # Packet 153 (AC-27 rule 9): a viewer skips a change of "Contributors only" fields alone
    if check.keys and not actor.is_contributor and set(check.keys) <= hidden:
        return False
    if check.team_board is not None and check.team_board not in teams:
        return False
    if check.task is not None and check.task not in tasks and check.old_scope not in scopes:
        return False
    if check.off_team is not None and check.task in tasks:
        if placed.get(check.task) == check.off_team:  # still on this team board for the reader
            return False
    if check.inbox is not None:
        return check.inbox == actor.user_id and authorize(actor, Action.INBOX_USE)
    return True


async def permitted_for(
    connection: AsyncConnection, user_id: uuid.UUID, checks: Sequence[Check | None]
) -> list[bool]:
    """`permitted()` for the user of a connection. A batch of control frames reads nothing."""
    if all(check is None for check in checks):
        return [True] * len(checks)
    return await permitted(connection, await load_actor(connection, user_id), checks)


async def subscribe_allowed(
    engine: AsyncEngine, user_id: uuid.UUID, topic: Topic
) -> tuple[int, int] | None:
    """The subscribe check (AC-27 rules 2-4). It runs in `actor_snapshot()`: the actor is the
    first statement of the snapshot (packet 039). When allowed, return the disclosure revision
    and the highest committed outbox position of the snapshot (round 2, finding 8: the events
    at or before it are part of the state that the client refetches). Else None. A missing or
    suspended user raises UnauthenticatedError."""
    async with actor_snapshot(engine, user_id) as (connection, actor):
        (allowed,) = await permitted(connection, actor, [topic_check(topic)])
        if not allowed:
            return None
        cutoff = await connection.scalar(select(func.coalesce(func.max(outbox.c.pos), 0)))
        return actor.disclosure_revision, int(cutoff or 0)
