"""Explicit action checks (POL-01, POL-02): `authorize(actor, action, record)`.

The record of a project action comes from `visible_projects(actor)`, so visibility is already
decided in SQL. These checks add the role, ownership and lifecycle rules of the catalogue
(03-access-control, section 2). An unknown action, a missing or disabled actor and a record of
the wrong type deny.
"""

from __future__ import annotations

import uuid
from collections.abc import Callable
from dataclasses import dataclass
from enum import StrEnum
from typing import Any

from pm.auth.models import Role
from pm.modules.fields.enums import RecordType
from pm.modules.projects.enums import LifecycleStatus
from pm.policy.actor import Actor

# LIF-01 (C, DEC-04): ordinary task work only in a Planned, Active or On Hold project.
OPEN_LIFECYCLE = frozenset(
    {LifecycleStatus.PLANNED, LifecycleStatus.ACTIVE, LifecycleStatus.ON_HOLD}
)


class Action(StrEnum):
    PROJECT_READ = "project.read"
    PROJECT_CREATE = "project.create"
    PROJECT_UPDATE = "project.update"
    PROJECT_MANAGE_ACCESS = "project.manage_access"
    PROJECT_ARCHIVE = "project.archive"
    PROJECT_RESTORE = "project.restore"
    PROJECT_BOARD_READ = "project.board.read"
    # Packet 154 (ARCHITECTURE.md 4.5, "Increment 4 actions"): the RAG change and the project
    # history read. Spec 147 names no action for them, so this packet names them.
    PROJECT_SET_RAG = "project.set_rag"
    PROJECT_HISTORY_READ = "project.history.read"
    TEAM_LIST = "team.list"
    TEAM_READ = "team.read"
    TEAM_MANAGE = "team.manage"
    TEAM_MEMBERSHIP_MANAGE = "team.membership.manage"
    TEAM_BOARD_READ = "team.board.read"
    USER_MANAGE = "user.manage"
    TASK_CREATE = "task.create"
    TASK_MOVE = "task.move"
    TASK_REORDER = "task.reorder"
    TASK_UPDATE = "task.update"
    TASK_ASSIGN = "task.assign"
    TASK_UNASSIGN = "task.unassign"
    TASK_LINK_PROJECT = "task.link_project"
    # Packet 157 (spec 147 section e, AC-14): the task archive and restore.
    TASK_ARCHIVE = "task.archive"
    TASK_RESTORE = "task.restore"
    COMMENT_ADD = "comment.add"
    COMMENT_EDIT = "comment.edit"
    COMMENT_HIDE = "comment.hide"
    FIELD_READ = "field.read"
    FIELD_MANAGE = "field.manage"
    FIELD_PROMOTE = "field.promote"
    FIELD_PEOPLE_READ = "field.people.read"
    AUDIT_READ = "audit.read"
    MY_TASKS_READ = "my_tasks.read"
    INBOX_USE = "inbox.use"
    # Packet 155 (spec 147 section c): written progress updates.
    PROGRESS_UPDATE_PUBLISH = "progress_update.publish"
    PROGRESS_UPDATE_CORRECT = "progress_update.correct"
    PROGRESS_UPDATE_RESTORE = "progress_update.restore"
    PROGRESS_UPDATE_REVISIONS_READ = "progress_update.revisions.read"
    # Packet 159 (spec 147 section b): risks and issues. Spec 147 names no action for them, so
    # this packet names them.
    RISK_ISSUE_WRITE = "risk_issue.write"
    RISK_ISSUE_CORRECT = "risk_issue.correct"
    RISK_ISSUE_RESTORE = "risk_issue.restore"
    RISK_ISSUE_REVISIONS_READ = "risk_issue.revisions.read"
    RISK_ISSUE_HISTORY_READ = "risk_issue.history.read"
    RISK_ISSUE_CANDIDATES_READ = "risk_issue.candidates.read"


@dataclass(frozen=True)
class ProjectRecord:
    """The policy inputs of a project row that a selector returned."""

    id: uuid.UUID
    owner_id: uuid.UUID
    archived: bool
    lifecycle_status: LifecycleStatus

    @classmethod
    def from_row(cls, row: Any) -> ProjectRecord:
        return cls(
            id=row.id,
            owner_id=row.owner_id,
            archived=row.archived,
            lifecycle_status=LifecycleStatus(row.lifecycle_status),
        )

    @property
    def open_for_task_work(self) -> bool:
        """LIF-01 and LIF-02: not archived, and Planned, Active or On Hold."""
        return not self.archived and self.lifecycle_status in OPEN_LIFECYCLE


@dataclass(frozen=True)
class TeamRecord:
    id: uuid.UUID
    retired: bool

    @classmethod
    def from_row(cls, row: Any) -> TeamRecord:
        return cls(id=row.id, retired=row.retired)


@dataclass(frozen=True)
class TaskCreateRecord:
    """The policy inputs of a new task: the locked project (or none) and the team."""

    project: ProjectRecord | None
    team: TeamRecord


@dataclass(frozen=True)
class TaskRecord:
    """The policy inputs of a task row that `visible_tasks()` returned, with its locked project."""

    id: uuid.UUID
    team_id: uuid.UUID
    archived: bool
    project: ProjectRecord | None


@dataclass(frozen=True)
class TaskUpdateRecord:
    """Packet 019: the policy inputs of a general task update. `new_team_id` is the destination
    of a responsible team change, or None when the team stays."""

    task: TaskRecord
    new_team_id: uuid.UUID | None


@dataclass(frozen=True)
class ProjectLinkRecord:
    """Packet 043: the policy inputs of a project-link change (AC-15). `source` and `destination`
    are the locked projects, or None for operational work."""

    task: TaskRecord
    source: ProjectRecord | None
    destination: ProjectRecord | None


@dataclass(frozen=True)
class CommentRecord:
    """Packet 077: the policy inputs of a comment edit. `task` is the locked task, read with the
    fresh actor, and `author_id` is the `created_by` of the comment."""

    task: TaskRecord
    author_id: uuid.UUID


@dataclass(frozen=True)
class FieldRecord:
    """Packet 084: the policy inputs of a field definition. `project` is the visible project of a
    project custom field, or None for an organisation field. `retired`: the definition is retired
    (CF-09). Packet 163: `record_type` and `contributors_only` of the definition, for the reads of
    a Portfolio viewer (AC-23 rule 9)."""

    project: ProjectRecord | None
    retired: bool = False
    record_type: RecordType = RecordType.TASK
    contributors_only: bool = False


@dataclass(frozen=True)
class PickerRecord:
    """Packet 094 (AC-26 rule 8): the record of a people search. `task` for an existing task, read
    with the actor. Or no task and the visible `project` of a new task. Packet 102: or neither,
    with `operational`, for a new operational task.

    Packet 163: `record_type` `project` with the visible `project` for the project record, or with
    no project for a new project. `record_type` `risk_issue` with the visible `project` of an
    existing published risk/issue or of a new one."""

    task: TaskRecord | None
    project: ProjectRecord | None
    operational: bool = False
    record_type: RecordType = RecordType.TASK


def is_manager(actor: Actor, project: ProjectRecord) -> bool:
    """AC-10-AC-13: the owner or an administrator. AC-04: the owner needs the Contributor role."""
    return actor.is_administrator or (actor.is_contributor and project.owner_id == actor.user_id)


Rule = tuple[tuple[type, ...], Callable[..., bool]]
NO_RECORD: type = type(None)


def _project(check: Callable[[Actor, ProjectRecord], bool]) -> Rule:
    return (ProjectRecord,), check


def _team(check: Callable[[Actor, TeamRecord], bool]) -> Rule:
    return (TeamRecord,), check


def _no_record(check: Callable[[Actor], bool]) -> Rule:
    return (NO_RECORD,), lambda actor, _record: check(actor)


def _team_read(actor: Actor, team: TeamRecord) -> bool:
    """Administrators read every team. Other enabled actors read teams that are not retired.

    Portfolio viewers get the name and status only (the team service picks the schema).
    """
    return actor.is_administrator or not team.retired


def _team_board(actor: Actor, team: TeamRecord) -> bool:
    """AC-18: Contributor members of the team and administrators."""
    member = actor.role is Role.CONTRIBUTOR and team.id in actor.team_ids and not team.retired
    return actor.is_administrator or member


def _operational(actor: Actor, team_id: uuid.UUID) -> bool:
    """AC-17: operational work needs membership of the team, or the administrator role."""
    return actor.is_administrator or team_id in actor.team_ids


def _task_create(actor: Actor, record: TaskCreateRecord) -> bool:
    """AC-06 (project task) or AC-07 and AC-17 (operational task). LIF-01, LIF-02. A retired
    team blocks new assignments (01-work-management, section 5.1)."""
    if not actor.is_contributor or record.team.retired:
        return False
    if record.project is not None:
        return record.project.open_for_task_work
    return _operational(actor, record.team.id)


def _task_move(actor: Actor, record: TaskRecord) -> bool:
    """AC-08: any Contributor or administrator who can view the task. LIF-01, LIF-02, AC-17."""
    if not actor.is_contributor or record.archived:
        return False
    if record.project is not None:
        return record.project.open_for_task_work
    return _operational(actor, record.team_id)


def _task_update(actor: Actor, record: TaskUpdateRecord) -> bool:
    """Packet 019, AC-08: the move rule. AC-17: re-teaming operational work also needs membership
    of the destination team, or the administrator role."""
    if not _task_move(actor, record.task):
        return False
    if record.new_team_id is not None and record.task.project is None:
        return _operational(actor, record.new_team_id)
    return True


def _link_end(actor: Actor, project: ProjectRecord | None, team_id: uuid.UUID) -> bool:
    """One end of a project-link change. A project: its owner or an administrator, and Open
    (LIF-03). Operational work: membership of the responsible team or an administrator (AC-17)."""
    if project is None:
        return _operational(actor, team_id)
    return is_manager(actor, project) and project.open_for_task_work


def _task_link_project(actor: Actor, record: ProjectLinkRecord) -> bool:
    """Packet 043, AC-15: the actor manages every affected project. AC-17 for an operational end.
    LIF-03: no archived task. The caller read the task with the fresh actor (section 2.1)."""
    task = record.task
    if not actor.is_contributor or task.archived or record.source == record.destination:
        return False
    return _link_end(actor, record.source, task.team_id) and _link_end(
        actor, record.destination, task.team_id
    )


def _task_archive(actor: Actor, record: TaskRecord) -> bool:
    """Packet 157, AC-14: a Contributor or administrator who can read the task. AC-17 for an
    operational task. No lifecycle check: LIF-03 allows archive and restore in every state. The
    caller read the task with the fresh actor, and it checks the archive flag itself."""
    if not actor.is_contributor:
        return False
    return record.project is not None or _operational(actor, record.team_id)


def _comment_edit(actor: Actor, record: CommentRecord) -> bool:
    """Packet 077, AC-09 and CO-01: the author, with the current role and task access. LIF-03:
    the Open state only, as for a new comment."""
    return record.author_id == actor.user_id and _task_move(actor, record.task)


def _field_authority(actor: Actor, record: FieldRecord) -> bool:
    """AC-23, AC-24 rules 1-3: the defining authority of a field, in every project state."""
    if record.project is None:
        return actor.is_administrator
    return is_manager(actor, record.project)


def _field_manage(actor: Actor, record: FieldRecord) -> bool:
    """Packet 084. AC-23 rules 1-3: an organisation field needs an administrator. AC-24 rules 1-3:
    a project custom field needs the enabled owner with the Contributor role, or an
    administrator. AC-24 rule 9 (LIF-02, LIF-03): no change on an archived project. A Closed
    project allows it."""
    archived = record.project is not None and record.project.archived
    return _field_authority(actor, record) and not archived


def _viewer_field_read(record: FieldRecord) -> bool:
    """Packet 163. AC-23 rule 9: a Portfolio viewer reads an active organisation field on projects
    or risks/issues that is not "Contributors only" (AC-25 rules 2, 3 and 5). AC-25 rule 4: no task
    field. AC-24 rule 4 and DEC-62.17: no project custom field definition."""
    if record.record_type is RecordType.TASK or record.project is not None:
        return False
    return not record.retired and not record.contributors_only


def _field_read(actor: Actor, record: FieldRecord) -> bool:
    """Packet 084. AC-23 rule 9, AC-24 rules 4 and 6, AC-25 rule 4: a Contributor or an
    administrator reads the definitions. The caller found the project with `visible_projects()`.
    01 section 6.2 (P): a retired definition only for its defining authority. Round 2: also on an
    archived project, where the authority reads but cannot change it (AC-24 rule 9)."""
    if not actor.is_contributor:
        return _viewer_field_read(record)
    return not record.retired or _field_authority(actor, record)


def _field_promote(actor: Actor, record: FieldRecord) -> bool:
    """Packet 084, AC-23 rule 4, AC-24 rule 10, CF-14: an administrator promotes a project custom
    field. AC-24 rule 9: not on an archived project."""
    project = record.project
    return actor.is_administrator and project is not None and not project.archived


def _record_people_read(actor: Actor, record: PickerRecord) -> bool:
    """Packet 163, AC-26 rule 8. A project: the edit authority of AC-10 and AC-25 rule 12, or the
    create authority for a new project. A risk/issue: the authority of AC-11 and AC-25 rule 13 in
    its project, for an existing and a new one. LIF-02: not on an archived project."""
    project = record.project
    if record.record_type is RecordType.PROJECT and project is None:
        return actor.is_contributor
    return project is not None and is_manager(actor, project) and not project.archived


def _people_read(actor: Actor, record: PickerRecord) -> bool:
    """Packet 094, AC-26 rule 8: the edit authority of the task (AC-08, AC-17, AC-25 rules 11 and
    14, LIF-03). For a new task, the create authority in the project (AC-06, LIF-01, LIF-02).
    Packet 163: a project or a risk/issue (`_record_people_read()`)."""
    if record.record_type is not RecordType.TASK:
        return _record_people_read(actor, record)
    if record.task is not None:
        return _task_move(actor, record.task)
    if record.operational:
        return _operational_create(actor)
    project = record.project
    return actor.is_contributor and project is not None and project.open_for_task_work


def _operational_create(actor: Actor) -> bool:
    """Packet 102: the actor can create an operational task in some team (AC-07, AC-17). The
    actor's teams exclude retired teams, which block new tasks (01-work-management, 5.1)."""
    return actor.is_contributor and (actor.is_administrator or bool(actor.team_ids))


# One entry for each action: the record type and the rule. Anything else denies.
_RULES: dict[str, Rule] = {
    Action.PROJECT_READ: _project(lambda actor, project: True),
    Action.PROJECT_CREATE: _no_record(lambda actor: actor.is_contributor),
    # LIF-02: an archived project is read-only for ordinary edits.
    Action.PROJECT_UPDATE: _project(lambda a, p: is_manager(a, p) and not p.archived),
    # LIF-02 exception: access and ownership management in every state.
    Action.PROJECT_MANAGE_ACCESS: _project(is_manager),
    Action.PROJECT_ARCHIVE: _project(lambda a, p: is_manager(a, p) and not p.archived),
    Action.PROJECT_RESTORE: _project(lambda a, p: is_manager(a, p) and p.archived),
    # Packet 154 (AC-10 notes 2 to 5, PR-05, DEC-27): the owner with the Contributor role or an
    # administrator. Completed and Cancelled projects accept a change, an archived project does not.
    Action.PROJECT_SET_RAG: _project(lambda a, p: is_manager(a, p) and not p.archived),
    # Packet 154 (AC-10 note 6, DEC-62.12): the current owner and administrators, in every state.
    Action.PROJECT_HISTORY_READ: _project(is_manager),
    # AC-02: no project board for Portfolio viewers.
    Action.PROJECT_BOARD_READ: _project(lambda actor, project: actor.is_contributor),
    # David's decision 2026-12-04 (DEC-32 to record): every enabled role lists teams.
    Action.TEAM_LIST: _no_record(lambda actor: True),
    Action.TEAM_READ: _team(_team_read),
    # AC-16: create a team (no record) or change one.
    Action.TEAM_MANAGE: ((TeamRecord, NO_RECORD), lambda actor, _record: actor.is_administrator),
    Action.TEAM_MEMBERSHIP_MANAGE: _team(lambda actor, team: actor.is_administrator),
    Action.TEAM_BOARD_READ: _team(_team_board),
    Action.USER_MANAGE: _no_record(lambda actor: actor.is_administrator),
    Action.TASK_CREATE: ((TaskCreateRecord,), _task_create),
    Action.TASK_MOVE: ((TaskRecord,), _task_move),
    # Packet 017, AC-08 note 9: a manual reorder is a card move for authority purposes.
    Action.TASK_REORDER: ((TaskRecord,), _task_move),
    # Packet 019: AC-08 and LIF-03 ("Edit task details, assignees, responsible team").
    Action.TASK_UPDATE: ((TaskUpdateRecord,), _task_update),
    Action.TASK_ASSIGN: ((TaskRecord,), _task_move),
    Action.TASK_UNASSIGN: ((TaskRecord,), _task_move),
    # Packet 043: AC-15, section 2.1 and AC-17 ("Change project link into or out of the project").
    Action.TASK_LINK_PROJECT: ((ProjectLinkRecord,), _task_link_project),
    # Packet 157: AC-14, AC-17 and LIF-03 ("Archive or restore a task", every state).
    Action.TASK_ARCHIVE: ((TaskRecord,), _task_archive),
    Action.TASK_RESTORE: ((TaskRecord,), _task_archive),
    # Packet 077: AC-09 and LIF-03. A Contributor or administrator who reads the task adds a
    # comment in the Open state only. The caller read the task with the fresh actor.
    Action.COMMENT_ADD: ((TaskRecord,), _task_move),
    Action.COMMENT_EDIT: ((CommentRecord,), _comment_edit),
    # AC-09, LIF-03: administrators hide and unhide in every state (moderation, not an edit).
    Action.COMMENT_HIDE: ((TaskRecord,), lambda actor, _record: actor.is_administrator),
    # Packet 084: the field definitions (AC-23, AC-24, AC-25 rule 4). Packet 163: also on projects
    # and risks/issues, with the viewer reads of AC-23 rule 9.
    Action.FIELD_READ: ((FieldRecord,), _field_read),
    Action.FIELD_MANAGE: ((FieldRecord,), _field_manage),
    Action.FIELD_PROMOTE: ((FieldRecord,), _field_promote),
    # Packet 094: the people search of a person field (AC-26 rule 8). Packet 163: also on projects
    # and risks/issues.
    Action.FIELD_PEOPLE_READ: ((PickerRecord,), _people_read),
    # Packet 084 (ACT-01, spec 065 section d): the administrator audit, administrators only.
    Action.AUDIT_READ: _no_record(lambda actor: actor.is_administrator),
    # Packet 024, AC-21 (MY-01): Contributors and administrators use My tasks.
    Action.MY_TASKS_READ: _no_record(lambda actor: actor.is_contributor),
    # Packet 031, AC-21 (NT-01-NT-03): Contributors and administrators use their own inbox.
    Action.INBOX_USE: _no_record(lambda actor: actor.is_contributor),
    # Packet 155 (AC-10, LIF-03 "Add a progress update"): the owner or an administrator publishes
    # in the Open and Closed states, not on an archived project.
    Action.PROGRESS_UPDATE_PUBLISH: _project(lambda a, p: is_manager(a, p) and not p.archived),
    # PUB-01, AC-20, LIF-02 exception: the owner or an administrator corrects or withdraws in every
    # state. The current owner also corrects an update of a former owner (AC-10).
    Action.PROGRESS_UPDATE_CORRECT: _project(is_manager),
    # AC-20: only administrators restore and read the retained bodies, in every state.
    Action.PROGRESS_UPDATE_RESTORE: _project(lambda actor, project: actor.is_administrator),
    Action.PROGRESS_UPDATE_REVISIONS_READ: _project(lambda actor, project: actor.is_administrator),
    # Packet 159 (AC-11, LIF-03 "Create or edit a risk/issue"): the owner with the Contributor role
    # or an administrator creates and makes a managed edit in the Open and Closed states, not on an
    # archived project. A responsible person is not thereby an editor.
    Action.RISK_ISSUE_WRITE: _project(lambda a, p: is_manager(a, p) and not p.archived),
    # PUB-01, LIF-03 "Correct, withdraw or restore published text": every state.
    Action.RISK_ISSUE_CORRECT: _project(is_manager),
    # AC-20: only administrators restore and read the retained text, in every state.
    Action.RISK_ISSUE_RESTORE: _project(lambda actor, project: actor.is_administrator),
    Action.RISK_ISSUE_REVISIONS_READ: _project(lambda actor, project: actor.is_administrator),
    # CF-12, AC-10 note 6: the current owner and administrators read the history, in every state.
    Action.RISK_ISSUE_HISTORY_READ: _project(is_manager),
    # Spec 147 section b, Decision 10: only a manager of the project reads the candidates.
    Action.RISK_ISSUE_CANDIDATES_READ: _project(is_manager),
}


def authorize(actor: Actor | None, action: str, record: object = None) -> bool:
    """True when the actor can do the action on the record. Deny by default."""
    if actor is None or not actor.enabled:
        return False
    rule = _RULES.get(action)
    if rule is None:
        return False
    record_types, check = rule
    if type(record) not in record_types:
        return False
    return bool(check(actor, record))
