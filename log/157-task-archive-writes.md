# Packet 157: task archive writes

## 2026-12-30: build choices

- Migration number: main ends at `0017_project_rag.py` at `0acfb4c`. Packet 155 holds `0018`. So this packet adds `0019` on `0017`. The repository has two heads until the packet that merges second re-points its `down_revision`. `test_task_archive_migration.py` checks `down_revision == "0017"` and does not pin a single head.
- Migration content: only the `0021` row of spec 147. No grant: the runtime role has `UPDATE` on `task` and `INSERT` on `activity` since revision `0004`.
- Viewer answer: the brief named `403` for a viewer on a readable task. The catalogue cases AT-27.10 and AT-38.36 to AT-38.38 are C (AC-02) and say "The request gets the answer for a missing task". A viewer reads no task record, so no task is readable for a viewer. The service reads the task with `visible_tasks()` first, so a viewer gets the `404` of a missing task. This is also the answer of the move, the edit and the comment routes to a viewer.
- Unchanged request: spec 147 does not decide it. The nearest pattern is `rag_unchanged` of packet 154: `422`. The types are `task_already_archived` and `task_not_archived`. The check comes after the revision check, so a stale client gets the current task first.
- Actions: one rule for `task.archive` and `task.restore`: the Contributor role, and AC-17 for an operational task. No lifecycle check (LIF-03). The rule does not look at the flag, so the service can answer `422` for an unchanged request.
- Lock order: `disclosure_revision` FOR UPDATE, the project FOR SHARE, the columns of a restore that enters a board, the task row. An archive takes no column lock: it writes no rank. The exclusive disclosure lock orders every other protected write anyway.
- Revisions: an archive change is a scope change (model comment of `task.scope_revision`, CON-01), so `scope_revision` rises. `change_revision` rises too (DEC-45.9).
- `access.changed` payload: `{kind, task_id, project_id, team_id}`. `_Before.undo()` of `pm.live.affected` matches no branch, so the examination sees no change of readability. That is right: the flag does not change visibility (AC-14).
- Live events: an archive writes `task.left_board` on the boards of the task, also inside an archived project. A frame to a board that does not show the task changes nothing there. A restore writes `column.changed {archive}` only on the boards that it enters.
- No `project.changed {change: archive}` row: spec 147 gives the value to the project archive (I4-12b). `COUNT_CHANGES` adds `archive`, so the project page gets a counts frame for a restore. A departure already maps to counts.
- Departure check fix: the archive frame on the team board has `off_team`. `task_teams()` returned the team of every task, so an archived task still looked "on this team board" and the frame was dropped. It now returns a team only for a task that a team board shows. A team change still works: the new team differs from `off_team`.
- AT-26.2: the catalogue gives it to I4-12a. On main the project board of an archived project listed its tasks. D-06 (C) says that a task of an archived project is effectively archived. `board_population()` adds `project.archived = false` for the project board. The notice stays with I4-13.
- AT-27.18: the catalogue gives it to I4-12a. The task page hides Edit, the project link, the assignee and field editors and the comment form for an effectively archived task. LIF-02 already refuses them on the server.
- 503 retry state: `requestJson()` gives `{kind: "failed", retry: true}` for `503 write_conflict_retry`. A new kind reaches the `switch` statements of every screen. The `api.test.ts` row of `503` changes from `{kind: "failed"}` to the new value.
- Labels: `card_statement()` adds `project.archived` as `project_archived`. The detail, My tasks and search readers all start from it, so one column serves all three.
- Shared `.venv`: every Python run used `UV_NO_SYNC=1` and `PYTHONPATH=api/src`.

## 2026-12-30: checks

- The first full `make e2e-dev` run failed one test: the viewer case of `task-archive.spec.ts` expected `403`. The route answers `404` since the catalogue change above. The spec file now expects `404`. A rerun of the `task-archive` project alone passed. The full run was not repeated, because the other 149 tests do not touch this file.
- A Vitest case of `LiveGap.test.tsx` read the status text "Done " after the labels were added with a text space. The labels now use a margin, so the status text stays "Done".

## 2026-12-30: review fixes

- Project page counts: a restore inside an archived project wrote only `access.changed` and `task.changed`. `counted_project_tasks()` reads only the task flag, so the counts of that project changed with no frame. The restore now writes `column.changed {archive}` on the project board alone. The packet 153 mapping gives the counts frame. An archive inside an archived project already wrote `task.left_board`, so both directions now agree. No `project.changed {change: archive}` row: spec 147 gives it to I4-12b.
- A parametrised test checks the six cases of archive and restore by parent. Each case that changes the counts gives exactly one counts frame. A live test subscribes to the page of an archived project and gets the counts frame of a restore and of an archive.
- Negative tests pin one status: `401 unauthenticated` for a suspended session, `404` after a role downgrade.
- Vitest covers the `403` denial message and the generic failure with the Dialog open.
- The packet Markdown has no modal verb of possibility.
- The full `make e2e-dev` runs once on the final commit.

## 2026-12-30: merge of main (packets 155 and 156)

- Packet 155 merged first with `0018_progress_update.py` on `0017`. So `0019_task_archive.py` now has `down_revision = "0018"`. The repository has one head, `0019`.
- Revision `0018` does not change `ck_activity_action`. So `OLD_ACTIONS` of `0019` stays the action list of `0017`, and the downgrade restores that list.
- The head tests of packets 154 and 155 now pin `0019`. `test_task_archive_migration.py` pins one head and `0019` on `0018`.
- Both `archive_support` and `update_support` export `restore`. `test_write_inventory.py` imports the task restore as `restore_task`, so the lines of packet 155 stay unchanged.
- Shared inventories, problem types and live event kinds keep the lines of main first, then the lines of this packet.
- No interaction between the two features. A progress update is a project-level record and reads no task row. The task archive reads no progress update.
