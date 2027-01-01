"""Inventory of the statements that lock a board column or a task row -- packet 035 AC7.

N-002 (DEC-37.13), DEC-29.4 (C). The test reads the syntax tree of every module in `api/src/pm`
(no text match on source lines) and lists each call that takes one of these locks:
- a board column or outbox lock: a `pg_advisory*` function, or SQL text that names one
- a FOR clause: `.with_for_update()`, on any table
- a task row: `task.update()`, `task.insert()` or `task.delete()`, or a call of the lock helpers
  `lock_columns()`, `lock_task_rows()` and `_lock_task()`
- an implicit FOR KEY SHARE on a task row: an insert into a table with a foreign key to `task`.
  The tables come from the metadata, so a new one joins the scan by itself.

Each site must be in `SITES`, with the write paths of the spec 035 table. Each path names the
tests that record its locks. A new site fails the test until the spec and this list cover it.
"""

from __future__ import annotations

import ast
from pathlib import Path

import pm
import test_bulk_archive_api
import test_bulk_archive_live
import test_bulk_concurrency
import test_field_change_live
import test_increment3_fixture
import test_lock_order_assignees
import test_lock_order_board
import test_lock_order_comments
import test_lock_order_concurrency
import test_lock_order_fields
import test_lock_order_values
import test_operator_access
import test_project_archive_live
import test_task_archive_live
from pm.db.tables import metadata

SOURCE = Path(pm.__file__).parent
HELPERS = {"lock_columns", "lock_task_rows", "_lock_task"}
WRITES = {"update", "insert", "delete"}
# The tables whose insert checks a foreign key to `task`: activity, notification, task_assignment,
# and task_comment (packet 077).
TASK_CHILDREN = frozenset(
    table.name
    for table in metadata.tables.values()
    if any(key.column.table.name == "task" for key in table.foreign_keys)
)
Site = tuple[str, str, str]  # (module, function, lock)

# The tests that record the locks of each write path (spec 035, "Write paths").
PATHS: dict[str, list[str]] = {
    # Packet 112: the Increment 3 small fixture. The tests write it on an empty database, after
    # the access and demo fixtures, with the column locks first (DEC-29.4 step 3).
    "increment3 fixture": ["test_seed_is_idempotent", "test_team_board_reads_the_data"],
    # Packet 045: the create with assignees, and against a concurrent membership removal.
    "create": [
        "test_create_project_task",
        "test_create_operational_task",
        "test_create_with_assignees",
        "test_create_with_assignee_against_member_removal",
    ],
    "move": ["test_move", "test_opposite_moves_across_two_columns"],
    "move out of Done": ["test_move_out_of_done"],
    "reorder": ["test_reorder", "test_reorder_against_move_on_one_column"],
    # Round 2 (Codex finding 4): the rank writes of the respace and the repair, each with an
    # unreadable card in the team column.
    "reorder respace": ["test_reorder_respace"],
    # Round 3 (Codex finding 2): an operational task on the project board, a 409 and a rollback.
    "reorder, operational task on the project board": ["test_reorder_operational_on_project_board"],
    "reorder repair": ["test_reorder_repair", "test_reorder_respace_and_repair"],
    # Packet 044: a move with a drop position, with its respace and its repair
    "move with a drop position": ["test_move_drop", "test_drop_against_reorder_in_destination"],
    "move drop respace": ["test_move_drop_respace"],
    "move drop repair": ["test_move_drop_repair", "test_move_drop_respace_and_repair"],
    # Round 4 (Codex finding 2): a valid named column that the target card left. A 409 and a
    # rollback, after the column lock and the task row locks (David, PM-44 A, 2026-12-10).
    "reorder, stale column": ["test_reorder_stale_column"],
    "text edit": ["test_text_edit"],
    "team change": ["test_team_change", "test_move_against_team_change"],
    # Packet 043: the project-link change, an access change like the team change.
    "project link": ["test_project_link"],
    # Packet 041 (PM-40 A) closes the step 5 order gap of packet 035.
    "assignee add": ["test_assignee_add", "test_opposite_assignee_adds"],
    "assignee remove": ["test_assignee_remove"],
    # Packet 087: the bulk write. Its lock order, and against a move and another batch.
    "bulk team change": ["test_team_change_lock_order", "test_bulk_and_single_move"],
    "bulk replacement": ["test_replacement_lock_order", "test_two_batches_opposite_order"],
    "dev-seed": [
        "test_operator_lock_order",
        "test_dev_seed_restore_lock_order",
        # Packet 041: the recorder, with modes and the upgrade check (Codex finding 3, round 4).
        "test_dev_seed_seed_lock_modes",
        "test_dev_seed_restore_lock_modes",
    ],
    # Packet 077: the comment writes. No column lock: a comment changes no rank (KX-04).
    "comment add": ["test_comment_add"],
    "comment edit": ["test_comment_edit"],
    "comment hide and unhide": ["test_comment_hide"],
    # Packet 084: the field definition writes. No column or task row: the definition set lock is
    # an advisory lock after the projects, and the definition row is a step 5 row.
    "field create": ["test_field_create_organisation", "test_field_create_project"],
    "field edit": ["test_field_edit"],
    "field retire and restore": ["test_field_retire_and_restore"],
    "field promote": ["test_field_promote"],
    # Packet 086: the custom field value writes (spec 065 section f)
    "value edit": ["test_value_edit", "test_combined_link_locks_no_definition"],
    "value create": ["test_value_create"],
    # Packet 110: the CF-10 job transaction (spec 065 section g, steps 4 to 10)
    "field change job": ["test_field_change_job_lock_order"],
    # Not a column or task lock. The tests of the packet that added each one cover it.
    "other table": [],
    # Packet 157: the task archive and restore, access-change writes. A restore that enters a board
    # takes the columns of its state, then the task row. An archive takes no column.
    "task archive": ["test_archive_lock_order", "test_archive_against_move"],
    "task restore": ["test_restore_lock_order"],
    # Packet 161: the bulk archive, an access-change write. No column: an archive writes no rank.
    "bulk archive": ["test_bulk_archive_lock_order", "test_at78_bulk_archive_first_move_conflicts"],
    # Packet 166: the project restore, one access-change transaction (Decision 13 A). The columns
    # of both boards, then the returning task rows. A project archive takes no column or task row.
    "project restore": ["test_project_restore_lock_order"],
}
DROP_PATHS = ["move with a drop position", "move drop respace", "move drop repair"]
TASK_PATHS = [
    "create",
    "move",
    *DROP_PATHS,
    "text edit",
    "team change",
    "project link",
    "assignee add",
    "assignee remove",
]
COMMENT_PATHS = ["comment add", "comment edit", "comment hide and unhide"]

SITES: dict[Site, list[str]] = {
    # Step 3: the board column locks, and their callers
    ("pm.modules.tasks.ranks", "lock_columns", "advisory"): [
        "create",
        "move",
        "move with a drop position",
        "reorder",
        "reorder, stale column",
        "team change",
        "project link",
        "dev-seed",
        "bulk team change",
    ],
    ("pm.modules.tasks.service", "_insert_task", "lock_columns"): ["create"],
    ("pm.modules.tasks.service", "move_task.work", "lock_columns"): [
        "move",
        "move with a drop position",
    ],
    ("pm.modules.tasks.reorder", "reorder_task.work", "lock_columns"): [
        "reorder",
        "reorder, stale column",
    ],
    ("pm.modules.tasks.edit", "_new_team_columns", "lock_columns"): ["team change"],
    ("pm.modules.tasks.link", "lock_link_projects", "lock_columns"): ["project link"],
    ("pm.operator.demo_fixture", "lock_demo_columns", "lock_columns"): ["dev-seed"],
    # Step 4: the task row locks, and their callers
    ("pm.modules.tasks.service", "_lock_task", "for"): [
        "move",
        "move with a drop position",
        "text edit",
        "team change",
        "project link",
        "assignee add",
        "assignee remove",
        *COMMENT_PATHS,
    ],
    ("pm.modules.comments.service", "_locked_task", "_lock_task"): COMMENT_PATHS,
    ("pm.modules.tasks.service", "move_task.work", "_lock_task"): [
        "move",
        "move with a drop position",
    ],
    ("pm.modules.tasks.edit", "_update", "_lock_task"): [
        "text edit",
        "team change",
        "project link",
    ],
    ("pm.modules.tasks.assignees", "_locked_record", "_lock_task"): [
        "assignee add",
        "assignee remove",
    ],
    ("pm.modules.tasks.ranks", "lock_task_rows", "for"): [
        "reorder",
        "reorder respace",
        "reorder repair",
        "reorder, operational task on the project board",
        "reorder, stale column",
        *DROP_PATHS,
    ],
    ("pm.modules.tasks.service", "move_task.work", "lock_task_rows"): DROP_PATHS,
    ("pm.modules.tasks.reorder", "reorder_task.work", "lock_task_rows"): [
        "reorder",
        "reorder, operational task on the project board",
        "reorder, stale column",
    ],
    # Task row writes. Each one comes after the row lock of its path, or inserts a new row.
    ("pm.modules.tasks.service", "_insert_task", "task.insert"): ["create"],
    ("pm.operator.demo_fixture", "_insert_task", "task.insert"): ["dev-seed"],
    # Packet 112: the Increment 3 small fixture writer
    ("pm.operator.increment3_fixture", "lock_increment3_columns", "lock_columns"): [
        "increment3 fixture"
    ],
    ("pm.operator.increment3_fixture", "_insert_task", "task.insert"): ["increment3 fixture"],
    ("pm.operator.increment3_fixture", "_seed_values", "task.update"): ["increment3 fixture"],
    ("pm.operator.increment3_fixture", "_seed_team_order", "task.update"): ["increment3 fixture"],
    ("pm.operator.increment3_fixture", "_seed_comments", "insert task_comment"): [
        "increment3 fixture"
    ],
    ("pm.modules.tasks.service", "_apply_move", "task.update"): ["move", *DROP_PATHS],
    ("pm.modules.tasks.edit", "_apply", "task.update"): [
        "text edit",
        "team change",
        "project link",
    ],
    ("pm.modules.tasks.assignees", "_touch", "task.update"): [
        "assignee add",
        "assignee remove",
        "bulk replacement",
    ],
    # Packet 087: step 3, every column of the old and the new team boards in one sorted list.
    # Step 4, the selected task rows in ID order. Then one UPDATE of each changed task row.
    ("pm.modules.tasks.bulk", "_write", "lock_columns"): ["bulk team change"],
    ("pm.modules.tasks.bulk_checks", "read_rows", "for"): [
        "bulk team change",
        "bulk replacement",
        "bulk archive",
    ],
    ("pm.modules.tasks.bulk", "_apply_team", "task.update"): ["bulk team change"],
    ("pm.modules.tasks.bulk", "_replace_one", "insert task_assignment"): ["bulk replacement"],
    # Packet 077: the revisions of a comment change, after the task row lock
    ("pm.modules.comments.service", "_changed", "task.update"): COMMENT_PATHS,
    # Packet 044 round 2: every rank write of a placement, each row once
    ("pm.modules.tasks.ranks", "write_ranks", "task.update"): [
        "reorder",
        "reorder respace",
        "reorder repair",
        "move drop respace",
        "move drop repair",
    ],
    # Inserts that take FOR KEY SHARE on a task row (foreign key checks)
    ("pm.modules.activity.service", "record_task_activity", "insert activity"): [
        *TASK_PATHS,
        "comment add",
        "dev-seed",
    ],
    ("pm.modules.comments.service", "add_comment.work", "insert task_comment"): ["comment add"],
    # Packet 077, step 5 after the task row: the comment row of an edit, a hide or an unhide
    ("pm.modules.comments.service", "_lock_comment", "for"): [
        "comment edit",
        "comment hide and unhide",
    ],
    ("pm.modules.tasks.assignees", "_insert", "insert task_assignment"): ["assignee add"],
    ("pm.modules.tasks.service", "_insert_assignees", "insert task_assignment"): ["create"],
    # Packet 088: the one writer of every notification. A move and a comment add notify too.
    (
        "pm.modules.notifications.service",
        "record_task_notifications",
        "insert notification",
    ): ["assignee add", "create", "bulk replacement", "move", *DROP_PATHS, "comment add"],
    # Step 5 after the task row: the actor and assignee `user` rows before the insert (packet
    # 041). Packet 045 moved the helper to `assignment.py`. The create calls it too.
    ("pm.modules.tasks.assignment", "lock_users", "for"): [
        "assignee add",
        "create",
        "bulk replacement",
    ],
    # Step 5 after the task row: the team row FOR SHARE of a move out of Done (packet 023)
    ("pm.modules.tasks.service", "_refuse_retired_reopen", "for"): ["move out of Done"],
    # Step 6: the outbox lock, the last lock of every path with an event
    ("pm.live.outbox", "publish", "advisory"): [
        *TASK_PATHS,
        *COMMENT_PATHS,
        "reorder",
        "dev-seed",
        "field change job",
    ],
    # Packet 084 (spec 065 section f): the definition set lock and the definition row lock
    ("pm.modules.fields.service", "lock_set", "advisory"): [
        "field create",
        "field retire and restore",
        "field promote",
    ],
    # Packet 086: the named definitions FOR SHARE between steps 2 and 3 (ARCHITECTURE.md 4.5)
    ("pm.modules.fields.task_values", "lock_definitions", "for"): ["value edit", "value create"],
    ("pm.modules.fields.service", "locked_field", "for"): [
        "field edit",
        "field retire and restore",
        "field promote",
    ],
    # Packet 110 (ARCHITECTURE.md 4.5): the CF-10 job. The definition row FOR UPDATE between steps
    # 2 and 3, the `field_change` row FOR UPDATE (fencing), the task rows in ID order (step 4),
    # one UPDATE of those rows, and one activity insert for each changed task
    ("pm.modules.fields.apply", "_lock_definition", "for"): ["field change job"],
    ("pm.modules.fields.apply", "_fence", "for"): ["field change job"],
    ("pm.modules.fields.apply", "_apply_values", "for"): ["field change job"],
    ("pm.modules.fields.apply", "_update_values", "task.update"): ["field change job"],
    ("pm.modules.activity.service", "record_task_activities", "insert activity"): [
        "field change job"
    ],
    # FOR clauses on other tables: no column or task row
    ("pm.policy.write", "lock_disclosure_revision", "for"): ["other table"],
    ("pm.policy.write", "lock_projects", "for"): ["other table"],
    ("pm.auth.identity", "lock_profiles", "for"): ["other table"],
    # Packet 027: the live hand-off locks the session row FOR SHARE, after disclosure_revision
    ("pm.auth.sessions", "_time_left", "for"): ["other table"],
    ("pm.operator.locks", "lock_existing_rows", "for"): ["other table"],
    ("pm.modules.memberships.service", "add_member.work", "for"): ["other table"],
    ("pm.modules.teams.service", "team_row", "for"): ["other table"],
    ("pm.modules.users.service", "_write.work", "for"): ["other table"],
    # Packet 104: the relay cursor row FOR UPDATE, and the session-level advisory lock that keeps
    # one relay active (key 2602_0002, not a column or outbox key). The worker writes no task.
    ("pm.worker.relay", "_lock_cursor", "for"): ["other table"],
    ("pm.worker.relay", "_serve", "advisory"): ["other table"],
    # Packet 110: the relay hook and the reconciliation lock one `field_change` row. No task.
    ("pm.worker.field_change", "_ready", "for"): ["other table"],
    ("pm.worker.field_change", "_again", "for"): ["other table"],
    # Packet 150: a project history entry has no `task_id`, so its foreign key check locks no task
    # row. The project edit locks only `disclosure_revision`, the project row and the outbox.
    ("pm.modules.activity.service", "record_project_activity", "insert activity"): ["other table"],
    # Packet 155: a correction, a withdrawal and a restoration lock one `progress_update` row FOR
    # UPDATE, after `disclosure_revision` and the project row FOR SHARE. No task row.
    ("pm.modules.progress_updates.service", "_locked_update", "for"): ["other table"],
    # Packet 157: step 3 for a restore that enters a board, step 4 the task row, then one UPDATE
    ("pm.modules.tasks.archive", "change_archive.work", "lock_columns"): ["task restore"],
    ("pm.modules.tasks.archive", "change_archive.work", "_lock_task"): [
        "task archive",
        "task restore",
    ],
    ("pm.modules.tasks.archive", "_apply", "task.update"): ["task archive", "task restore"],
    # Packet 159: a correction, a managed edit, a withdrawal and a restoration lock one
    # `risk_issue` row FOR UPDATE, after `disclosure_revision` and the project row FOR SHARE. A
    # risk/issue history entry has no `task_id`, so its foreign key check locks no task row.
    ("pm.modules.risks_issues.service", "locked_risk_issue", "for"): ["other table"],
    ("pm.modules.activity.service", "record_risk_issue_activity", "insert activity"): [
        "other table"
    ],
    # Packet 161: step 4 the task rows in ID order (`read_rows`), then one UPDATE of each task
    ("pm.modules.tasks.bulk", "_apply_archive", "task.update"): ["bulk archive"],
    # Packet 158: a grant add locks the grantee user or team row FOR SHARE (DEC-29.4 step 5),
    # after `disclosure_revision` and the project row. No column or task row.
    ("pm.modules.projects.grants", "_grantee_user", "for"): ["other table"],
    ("pm.modules.projects.grants", "_grantee_team", "for"): ["other table"],
    # Packet 165: an owner transfer locks the target user row FOR SHARE (DEC-29.4 step 5),
    # after `disclosure_revision` and the project row. No column or task row.
    ("pm.modules.projects.owner", "_check_target", "for"): ["other table"],
    # Packet 166: step 3 the columns of both boards in key order, step 4 the returning task rows
    # in ID order, then one UPDATE of each task (the ranks only)
    ("pm.modules.projects.archive", "_lock_returning", "lock_columns"): ["project restore"],
    ("pm.modules.projects.archive", "_lock_returning", "for"): ["project restore"],
    ("pm.modules.projects.archive", "_restore_ranks", "task.update"): ["project restore"],
    # Packet 168: the CF-10 job of a project or risk/issue field locks the project or risk/issue
    # rows in ID order after the definition, then writes one history entry for each. No column
    # or task row.
    ("pm.modules.fields.record_apply", "lock_records", "for"): ["other table"],
    ("pm.modules.activity.service", "record_owner_activities", "insert activity"): ["other table"],
}


def _names_sql_lock(node: ast.Call) -> bool:
    return any(
        isinstance(arg, ast.Constant) and isinstance(arg.value, str) and "pg_advisory" in arg.value
        for arg in node.args
    )


def _table_call(func: ast.expr, args: list[ast.expr]) -> tuple[str, str] | None:
    """(table, verb) for `table.insert()` style and `insert(table)` style calls."""
    if isinstance(func, ast.Attribute) and isinstance(func.value, ast.Name):
        if func.attr in WRITES:
            return func.value.id, func.attr
    if isinstance(func, ast.Name) and func.id in WRITES and args:
        if isinstance(args[0], ast.Name):
            return args[0].id, func.id
    return None


def _lock(node: ast.AST) -> str | None:
    """The lock that one call takes, or None."""
    if not isinstance(node, ast.Call):
        return None
    func = node.func
    if _names_sql_lock(node):
        return "advisory"
    if isinstance(func, ast.Attribute) and func.attr == "with_for_update":
        return "for"
    if isinstance(func, ast.Attribute) and func.attr.startswith("pg_advisory"):
        return "advisory"
    if isinstance(func, ast.Name) and func.id in HELPERS:
        return func.id
    found = _table_call(func, node.args)
    if found is not None:
        table, verb = found
        if table == "task":
            return f"task.{verb}"
        if table in TASK_CHILDREN and verb == "insert":
            return f"insert {table}"
    return None


def lock_sites(module: str, source: str) -> set[Site]:
    """Every lock call of one module, with the function (and nested function) around it."""
    sites: set[Site] = set()

    def visit(node: ast.AST, names: list[str]) -> None:
        for child in ast.iter_child_nodes(node):
            inner = names
            if isinstance(child, ast.FunctionDef | ast.AsyncFunctionDef):
                inner = [*names, child.name]
            lock = _lock(child)
            if lock is not None:
                sites.add((module, ".".join(names) or "<module>", lock))
            visit(child, inner)

    visit(ast.parse(source), [])
    return sites


def _all_sites() -> set[Site]:
    found: set[Site] = set()
    for path in sorted(SOURCE.rglob("*.py")):
        module = ".".join(path.relative_to(SOURCE.parent).with_suffix("").parts)
        found |= lock_sites(module.removesuffix(".__init__"), path.read_text(encoding="utf-8"))
    return found


# AC7: every lock site in api/src/pm is in the list, and the list has no stale entry
def test_every_lock_site_is_listed() -> None:
    assert TASK_CHILDREN == {"activity", "notification", "task_assignment", "task_comment"}
    found = _all_sites()
    assert found - set(SITES) == set(), "new lock site: add it to spec 035 and to SITES"
    assert set(SITES) - found == set(), "stale entry in SITES"


# AC7: each listed path exists in PATHS and names tests that exist
def test_every_path_has_tests() -> None:
    modules = (
        test_bulk_concurrency,
        test_field_change_live,
        test_increment3_fixture,
        test_lock_order_board,
        test_lock_order_concurrency,
        test_lock_order_assignees,
        test_lock_order_comments,
        test_lock_order_fields,
        test_lock_order_values,
        test_operator_access,
        test_task_archive_live,
        test_bulk_archive_api,
        test_bulk_archive_live,
        test_project_archive_live,
    )
    for paths in SITES.values():
        assert set(paths) <= set(PATHS), paths
    for path, tests in PATHS.items():
        for name in tests:
            assert any(hasattr(module, name) for module in modules), (path, name)
    assert {path for paths in SITES.values() for path in paths} == set(PATHS)


# AC7 adversarial: a new FOR clause on a task statement, a new column lock in SQL text and a new
# insert of a task child are each found. A docstring that names the lock function is not a site.
def test_adversarial_new_sites_found() -> None:
    source = '''
async def sneaky(connection):
    """Calls pg_advisory_xact_lock() in a docstring only."""
    await connection.execute(select(task.c.id).with_for_update())
    await connection.execute(text("SELECT pg_advisory_xact_lock(1)"))
    await connection.execute(insert(notification).values())
    await connection.execute(task.delete())
'''
    assert lock_sites("pm.new", source) == {
        ("pm.new", "sneaky", "for"),
        ("pm.new", "sneaky", "advisory"),
        ("pm.new", "sneaky", "insert notification"),
        ("pm.new", "sneaky", "task.delete"),
    }
    assert not {site for site in lock_sites("pm.new", source) if site in SITES}
