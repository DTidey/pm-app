"""The grant writes and the access actions of a project (packet 158, the `0020` row of spec 147
section i, I4-09b).

The runtime role gets INSERT and DELETE on `project_access_grant`, as revision 0005 gives them on
`team_membership`. A grant removal deletes its row, and the audit keeps the history (spec 147
section d). `ck_activity_action` adds `project.grant_added`, `project.grant_removed`,
`project.visibility_changed` and `project.owner_changed` (DEC-62.12).

Revision 0020 follows 0021 of packet 159 (the risks and issues), which merged into main first.
Revision 0021 is on 0019 of packet 157, so the chain is 0019, 0021, 0020. The revision keeps its
number 0020. The old action list is the new list of revision 0021, so it holds `task.archived`,
`task.restored` and the five `risk_issue.*` actions.

Revision ID: 0020
Revises: 0021
Create Date: 2026-12-30

"""

from collections.abc import Sequence

from alembic import context, op

# revision identifiers, used by Alembic.
revision: str = "0020"
down_revision: str | Sequence[str] | None = "0021"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

# OI-12: `project_access_grant` keeps SELECT from revision 0003.
RUNTIME_GRANTS = {"project_access_grant": "INSERT, DELETE"}

OLD_ACTIONS = (
    "task.created",
    "task.workflow_changed",
    "task.edited",
    "task.team_changed",
    "task.assignee_added",
    "task.assignee_removed",
    "task.project_changed",
    "task.comment_added",
    "task.custom_values_changed",
    "task.custom_values_removed",
    "task.assignee_replaced",
    "project.edited",
    "project.lifecycle_changed",
    "project.rag_changed",
    "task.archived",
    "task.restored",
    "risk_issue.created",
    "risk_issue.edited",
    "risk_issue.corrected",
    "risk_issue.withdrawn",
    "risk_issue.restored",
)
NEW_ACTIONS = (
    *OLD_ACTIONS,
    "project.grant_added",
    "project.grant_removed",
    "project.visibility_changed",
    "project.owner_changed",
)


def _in(column: str, values: tuple[str, ...]) -> str:
    return f"{column} IN (" + ", ".join(f"'{value}'" for value in values) + ")"


def _runtime_role() -> str | None:
    # env.py validated the name against [a-z_][a-z0-9_]{0,62}, so it needs no quoting.
    role = context.config.attributes.get("pm_runtime_database_role")
    return role or None


def upgrade() -> None:
    op.drop_constraint("ck_activity_action", "activity", type_="check")
    op.create_check_constraint("ck_activity_action", "activity", _in("action", NEW_ACTIONS))
    role = _runtime_role()
    if role is None:
        return
    for name, privileges in RUNTIME_GRANTS.items():
        op.execute(f"GRANT {privileges} ON {name} TO {role}")


def downgrade() -> None:
    role = _runtime_role()
    if role is not None:
        for name, privileges in RUNTIME_GRANTS.items():
            op.execute(f"REVOKE {privileges} ON {name} FROM {role}")
    # NOT VALID: the history rows of the new actions stay, so a downgrade deletes no history. The
    # check applies to new rows only (the pattern of revisions 0006, 0013, 0015, 0016 and 0017).
    op.drop_constraint("ck_activity_action", "activity", type_="check")
    check = _in("action", OLD_ACTIONS)
    op.execute(f"ALTER TABLE activity ADD CONSTRAINT ck_activity_action CHECK ({check}) NOT VALID")
