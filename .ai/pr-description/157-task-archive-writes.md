## Summary

- Spec: `docs/specs/157-task-archive-writes.md`
- Test plan: `docs/test-plans/157-task-archive-writes.md`
- PR draft path: `.ai/pr-description/157-task-archive-writes.md`
- Build packet I4-12a of `docs/specs/147-increment-4-design.md`, approved by DEC-62.18.
- Requirements covered: AC-14, AC-17, AC-02, AC-25 rule 20, AC-28 rules 1, 2 and 5, D-04, D-06, LIF-02, LIF-03, ACT-01, CON-01, DEC-29.1, DEC-29.4, DEC-50.4, DEC-62.15 and DEC-62.18.
- Behaviour change:
  - `POST /api/v1/tasks/{task_id}/archive` and `.../restore` with `If-Match` on the scope revision.
  - A Contributor or administrator who reads the task archives and restores it, in every lifecycle state. A Portfolio viewer and a user who cannot read the task get the answer for a missing task.
  - Each write is an access change: it bumps the disclosure revision and writes `access.changed`, the activity entry and the live events.
  - Each archive and restore that changes the counts of a project gives one counts frame to its project page, also inside an archived project.
  - A restore puts the task at the bottom of its column on each board where it returns.
  - Task answers and the My tasks and search rows hold `archive_labels`. The web shows "Archived", "Project archived" or both.
  - The task page offers Archive or Restore with a confirmation. An effectively archived task page offers no other write control.
  - The project board of an archived project holds no task.

## Changes

- API:
  - `api/src/pm/modules/tasks/archive.py` (new): `change_archive()` in the access-change mode with `ARCHIVE_TIMEOUTS`.
  - `api/src/pm/modules/tasks/router.py`: the two routes. `schemas.py`, `enums.py`, `detail.py`, `service.py`: `archive_labels` and the `project_archived` column of `card_statement()`.
  - `api/src/pm/policy/actions.py`: `task.archive` and `task.restore`.
  - `api/src/pm/common/problems.py`: `422 task_already_archived`, `422 task_not_archived` and the OpenAPI responses.
  - `api/src/pm/modules/activity/`: the two actions and their entry in the task activity list.
  - `api/src/pm/live/enums.py` (`Change.ARCHIVE`), `fanout.py` (`COUNT_CHANGES`), `checks.py` (`task_teams()` leaves out archived tasks).
  - `api/src/pm/modules/boards/service.py`: the project board of an archived project holds no task.
  - `api/src/pm/modules/my_tasks/` and `search/`: `archive_labels` on the rows.
- Migration: `api/src/pm/db/migrations/versions/0019_task_archive.py`.
- Web: `TaskArchive.tsx` and `ArchiveLabels.tsx` (new), `TaskDetail.tsx`, `TaskDiscussion.tsx`, `TaskActivity.tsx`, `MyTasks.tsx`, `Search.tsx`, `api.ts`, `taskApi.ts`, `myTasksApi.ts`, `searchApi.ts` and `labels.ts`.
- Tests:
  - New: `api/tests/test_task_archive_api.py`, `test_task_archive_ranks.py`, `test_task_archive_live.py`, `test_task_archive_migration.py` and `archive_support.py`. `web/src/TaskArchive.test.tsx`. `e2e/tests/task-archive.spec.ts` with its entry in `e2e/playwright.config.ts`.
  - Updated (appended or one value): `detail_support.py`, `filter_support.py` and `search_support.py` (key sets), `test_search_api.py`, `test_database.py` (head `0019`), `test_project_rag_migration.py`, `test_project_edit_migration.py`, `test_assignee_replaced_migration.py`, `test_i3_gap_due_dates.py`, `test_lock_inventory.py`, `test_write_inventory.py`, `test_viewer_team_exposure.py`, `web/src/api.test.ts`.
- Packet files: the spec, the test plan, this draft, `docs/changelog/unreleased/157-task-archive-writes.md` and `log/157-task-archive-writes.md`.
- No new dependency. No change to a requirement document, the register, ARCHITECTURE.md, an ADR, spec 147 or the Increment 4 catalogue.

## Tests

- [x] AC1: Migration `0019` on `0017` adds `task.archived` and `task.restored` to `ck_activity_action`. The downgrade keeps the history rows with a `NOT VALID` check. The runtime privileges on `task` and `activity` stay exact.
- [x] AC2: A Contributor or administrator who reads the task archives and restores it (AC-14, AT-27). An operational task follows AC-17. A Portfolio viewer and a Contributor who cannot read the task get the `404` of a missing task (AT-27.10, AT-38.36), and no event names the task.
- [x] AC3: Archive and restore succeed in every lifecycle state, also on an archived project (LIF-03). Each write bumps the disclosure revision once and writes `access.changed` with the task, the project and the team (AC-25 rule 20).
- [x] AC4: `If-Match` holds the scope revision. A missing tag gives `428`. A stale tag gives `409` with the current detail (AT-78). An unchanged request gives `422`. A refused request changes nothing and bumps nothing.
- [x] AC5: Each write appends `task.archived` or `task.restored` with the audience `task_readers` (ACT-01). The activity list shows them.
- [x] AC6: `TaskDetail`, `MyTask` and `SearchTask` hold `archive_labels` (D-06).
- [x] AC7: A restore puts the task at the bottom of its column on each board that it enters. Inside an archived project the ranks stay and the task enters no board. The project board of an archived project holds no task (AT-95.14, AT-26.1 to AT-26.3).
- [x] AC8: The live events follow the table of "Live events". The departure frame of an archive passes the team board check. Each archive and restore that changes the counts of a project gives one counts frame to its project page, also inside an archived project (AT-62 task archive).
- [x] AC9: Each write runs in the access-change mode with `Timeouts(lock="2s", statement="10s")`, in the DEC-29.4 lock order. A write behind a held disclosure lock gets `503` after 4 attempts.
- [x] AC10: The task page offers Archive or Restore to writers only, with a confirmation, the conflict state and the `503` retry state. An effectively archived task page offers no other write control (AT-27.18).
- [x] AC11: The web shows "Archived", "Project archived" or both in place of "(archived)", on the task page and the list rows.
- [x] AC12: A browser test archives and restores a task on the task page, and a viewer has no control.

AT cases (test names in `api/tests/` unless stated):

- AT-26.1 to AT-26.3, AT-95.35: `test_at26_1_3_at95_35_restore_inside_archived_project`.
- AT-27.7 to AT-27.9, AT-78.6, AT-78.7: `test_at27_7_9_at78_6_7_who_can_archive_and_restore`.
- AT-27.10, AT-27.21, AT-38.36 to AT-38.38: `test_at27_10_at38_36_viewer_gets_missing_task`.
- AT-27.13, AT-27.22: `test_at27_13_22_ungranted_contributor_not_found`.
- AT-27.17, AT-27.18: `TaskArchive.test.tsx` and `task-archive.spec.ts`.
- AT-62.45 to AT-62.49 (API part): `test_archive_bump_and_events`, `test_restore_bump_and_events`, `test_at62_archive_frames_pass`, `test_at62_restore_counts_frame`.
- AT-78 (stale revision): `test_at78_if_match`.
- AT-95.14, AT-95.31: `test_at95_14_31_restore_to_the_bottom_of_both_boards`. AT-95.32: `test_at95_32_operational_restore_team_board_only`.
- AT-121.56 to AT-121.60, AT-121.67, AT-121.68: `test_at121_56_59_d06_labels`, `test_at121_60_68_d06_labels_operational`, `test_at121_67_state_kept`. AT-121.61 to AT-121.64 in `TaskArchive.test.tsx`.

### Security review

- [x] Security considerations were reviewed and updated in the linked spec
- [x] Auth/authz behavior changed
- [x] Input validation, data exposure, file access, network access, or dependencies changed
- Reviewer focus:
  - The task is read with the fresh actor after the exclusive disclosure lock (AC-28). A viewer and an unreadable task get the same `404` body as a missing task.
  - No refused request writes an outbox row or an activity entry that names the task.
  - The archive flag does not change `visible_tasks()` (AC-14). The `access.changed` payload holds IDs only and never leaves the server.
  - Each write holds the global `disclosure_revision` row FOR UPDATE for one short transaction, bounded by the 2-second lock timeout and the 10-second statement timeout.

## Items for the approver

- Migration number: spec 147 names the I4-12a migration `0021`. Revisions follow the merge order, and packet 155 holds `0018`. So this packet adds `0019` with `down_revision = "0017"`. With packet 155 the repository has two heads until Hermes re-points the `down_revision` of the packet that merges second. This is expected. The content is exactly the `0021` row: two activity actions, no grant.
- Disclosure bump and timeouts: each archive and restore runs with `access_change=True` and `Timeouts(lock="2s", statement="10s")` (DEC-62.15). It bumps the disclosure revision in the same transaction and writes `access.changed {kind, task_id, project_id, team_id}`.
- Restore ranks (AT-95.14, DEC-50.4): with no project, the bottom of the team board column. With an unarchived project, the bottom on the project board and the team board. Inside an archived project, the flag clears and no rank changes (LIF-02, AT-26). The column locks of a restore are taken in key order before the task row (DEC-29.4). An archive changes no rank.
- Viewer answer: the brief asked for `403` for a viewer. The approved catalogue cases AT-27.10 and AT-38.36 to AT-38.38 (C, AC-02) ask for "the answer for a missing task". A viewer reads no task record, so this packet answers `404`, as every other task write does.
- Unchanged request: `422 task_already_archived` or `422 task_not_archived`, the pattern of `rag_unchanged` (packet 154). Spec 147 does not decide it.
- Catalogue cases beyond the spec 147 split: AT-26.2 (the project board of an archived project holds no task) and AT-27.18 (no other write control on an archived task page) are I4-12a rows of the catalogue. This packet builds both. The notice of an archived project board stays with I4-13.
- `test_i3_gap_due_dates.py` (AT-99.19, DEC-21) looks for built-in keys with the word "labels". `archive_labels` is the D-06 field name of spec 147, not a tag labels field. The test now skips that one key.
- Counts inside an archived project: a restore there enters no board, but it changes the project counts. It writes `column.changed {archive}` on the project board alone, and the packet 153 mapping gives the counts frame. It writes no `project.changed {change: archive}` row (I4-12b).
- Live fix: `task_teams()` treated an archived task as still on its team board, so the archive departure frame never reached a team board. It now returns a team only for a task that a team board shows.

## Not in this PR (Follow-ups)

- I4-12b (project archive and restore, migration `0022`), I4-12c (the LIF-03 suite), I4-13 (archived views, archive switches, the archived project board notice), I4-14 (bulk archive).
- The two-browser parts of AT-62.45 to AT-62.49. This packet proves their events and frames at the API level.
- ARCHITECTURE.md 4.5 and 6.1: record the two `422` answers and that a task archive writes no `project.changed {change: archive}` row.
- Hermes: re-point the `down_revision` of packet 155 or of this packet, whichever merges second.

## Review round 2

- A restore inside an archived project now gives the counts frame of the project page. A parametrised test checks the six cases of archive and restore by parent, and a live test subscribes to the page of an archived project.
- The negative tests pin one status: `401` for a suspended session, `404` after a role downgrade.
- Vitest covers the `403` denial and the generic failure with the Dialog open.
- The packet Markdown has no modal verb of possibility.
- The full check set, the full `make e2e-dev` included, ran once on the final commit. The results below are of that run.

## Checks

- [x] `make lint`: ruff, ruff format, mypy, import-linter, tsc and ESLint pass.
- [x] `make test`: pytest 5,807 passed with no failure. Vitest 1,667 tests in 85 files, the web build and the no-eval check pass.
- [x] `make security`: Bandit, pip-audit and npm audit in `web/` and `e2e/` report no finding.
- [x] `make changelog-check`: every fragment passes.
- [x] `flock /dev/shm/pm-e2e.lock make e2e-dev`: the full suite, 150 passed with no failure, the `task-archive` tests included. The cleanup left no container, network, volume or image tag.
- [x] `.github/scripts/validate_pr.py` with a fake event (base `origin/main`, head `HEAD`) passes.
- The required checks for `main` are `test`, `analyze (python)`, `analyze (javascript-typescript)`, `analyze (actions)` and `Validate PR title`.
