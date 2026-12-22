## Summary

- Spec: `docs/specs/087-bulk-actions-api.md`
- Test plan: `docs/test-plans/087-bulk-actions-api.md`
- PR draft: `.ai/pr-description/087-bulk-actions-api.md`
- Build packet I3-09 of spec 065, "Increment 3 design" (DEC-52.16). Spec 065 marks it as risky.
- It adds the bulk preview and the bulk write for at most 100 selected tasks (BK-01, BK-02). The two actions of DEC-52.5 are the assignee replacement (DEC-52.6) and the responsible-team change.
- Each batch is one protected write. One stale, denied or invalid task changes nothing. The write compares the `change_revision` of each task with the preview (DEC-52.7).
- It also adds the outstanding-tasks route of the team retirement checklist (DEC-41.1), and migration `0013`.
- No new dependency. No screen: the select mode and the checklist screen come with I3-10.

## Changes

- Migration `0013`: `ck_activity_action` adds `task.assignee_replaced`. No grant. The content is the `0012` row of spec 065 section i.
- `api/src/pm/modules/tasks/bulk.py`, `bulk_checks.py` and `bulk_schemas.py` (new):
  - `POST /api/v1/tasks/bulk/preview`: the result and the revisions from one REPEATABLE READ, READ ONLY snapshot
  - `POST /api/v1/tasks/bulk`: the batch in one `run_protected_write()` transaction, in the DEC-29.4 lock order
  - the refusals `422 bulk_rejected` (classes `not_found`, `denied`, `invalid`) and `409 bulk_stale`, with positions only.
- A team change gives each task the values of the single team write. `detail_revision`, `scope_revision` and `change_revision` rise by 1. The card goes to the bottom of its column on the new team board. One activity entry for each task.
- A team change increments the disclosure revision once for the batch. Its one `access.changed` holds a scope record for each task, and `inboxes_affected()` reads every record.
- A team change sends `task.left_board`, `column.changed` and `task.changed` for each task, through the 081 fan-out.
- A replacement writes `task.assignee_replaced` ("Replaced X with Y as an assignee") and notifies Y as an assignment. The inbox reader maps the new action to the `assignment` kind.
- `api/src/pm/policy/write.py`: a `timeouts` argument of `run_protected_write()`. The bulk write sets `lock_timeout` 2 s and `statement_timeout` 30 s before its first lock (spec 065 section g).
- `GET /api/v1/teams/{team_id}/outstanding-tasks`: the tasks that are not Done and not archived, for administrators, with a cursor.
- `web/src/TaskActivity.tsx` and `web/src/taskApi.ts`: the activity text of the new entry.

## Tests

- `api/tests/test_bulk_api.py` (new, 45 cases): every route, rule and refusal. BK-01 limits, BK-02 refusals, the LIF-03 bulk rows, the replacement variants, the outstanding tasks and the retirement checklist.
- Round 2 added these cases:
  - the replacement `denied` branch: an archived task, an archived Completed project and a Closed project. A non-member on an operational task gets `not_found`, because the task is not readable (AC-17)
  - the replacement `not_found` case, and the `403` of a viewer for a replacement
  - a hidden destination team (`422 invalid_reference`, the same body as a missing team)
  - a Closed project for a team change
  - the outstanding item of a project task
  - a failure after the first task UPDATE, for both actions: nothing commits.
- `api/tests/test_bulk_concurrency.py` (new, 16 cases):
  - AT-106: the bulk team change of three tasks against a grant removal and a downgrade, in both orders
  - the lock order of both actions with the lock recorder
  - a concurrent move in both orders, and two batches in opposite orders at a barrier: no deadlock, no retry
  - a replacement against a single assignee add, in both orders: no deadlock, no retry
  - the timeouts with the disclosure lock held, for both actions: `503` after the retries, nothing changes
  - the `Timeouts` check refuses any text other than a duration literal.
- `api/tests/test_bulk_live.py` (new, 3 cases): a watcher gets the departures of the tasks that it reads only. The scope records are admissible. The inbox examination reads every record.
- `api/tests/test_assignee_replaced_migration.py` (new, 5 cases): the check, the grants, the single head, upgrade and downgrade, and the migration actions against `ActivityAction`.
- `web/src/TaskDetail.test.tsx`: the "Replaced X with Y" text.
- Updated inventories: the Alembic head (`test_database.py`, `test_field_migration.py`), write, read snapshot, session binding, viewer route walk, cursor contexts and lock sites.
- The write inventory counts 0 helper calls for the preview: it is a read in one snapshot.

## Acceptance criteria

- [x] AC1: The preview answers the action, the count, the resulting team or assignees and each `change_revision`, from one snapshot, and changes nothing.
- [x] AC2: A bulk team change of three tasks commits in one transaction. Each task gets the single-write revisions, one activity entry and its live events. One increment and one `access.changed` hold a scope record for each task. An old `If-Match` gets `409`.
- [x] AC3: The BK-01 limits and the BK-02 refusals hold, and nothing changes on a refusal.
- [x] AC4: A replacement follows DEC-52.6 and NT-01. Each changed task gets one entry, Y gets a notification, and the task page shows "Replaced X with Y".
- [x] AC5: The outstanding-tasks route lists the outstanding tasks for administrators, and the bulk team change lets the retirement pass.
- [x] AC6: AT-106: the bulk team change against a grant removal and a downgrade, in both orders.
- [x] AC7: The DEC-29.4 lock order, no deadlock with concurrent writes, and the timeouts before the first lock.
- [x] AC8: The live frames reach only readers of the task, and the inbox examination reads every scope record.
- [x] AC9: Migration `0013` adds `task.assignee_replaced` with no grant, and its downgrade keeps the rows.

## Items for the approver

- Migration `0013`. Spec 065 lists it as `0012`. Main already holds `0012_field_definition` (packet 084), so the merge order rule gives `0013`. The content is exactly the `0012` row: `task.assignee_replaced` in `ck_activity_action`, no grant. It is not applied to any shared database: not to `pm_app_dev` and not to `pm_app_demo`. Only the test databases of the suite ran it.
- The branch is rebased on `origin/main` `6e55562` (packet 086). The 3 conflicts in `api/src/pm/modules/activity/` kept both sides. Migration `0013` chains from `0012`. Its action list equals `ActivityAction`, from which the model check comes now.
- This packet does not edit `edit.py`, `service.py` or `assignees.py`. It imports `_live_events()`, `_touch()`, `_assignee_events()` and `_reference_team()` from them. These imports resolve on the rebased tree.
- Spec gap, no behaviour change (round 2):
  - `outstanding-tasks` and `retire_team()` count every task that is not Done and not archived. This includes a task of a Completed or Cancelled project, and a task of an archived project.
  - The bulk team change gives `denied` for such a task, also to an administrator. LIF-03 applies to every role (`_task_move()`). `test_closed_project_task_blocks_retirement` shows it.
  - So a team with such a task cannot retire. The single `PATCH` gives the same refusal.
  - Options: exclude these tasks from the count, allow the move for this case, or let the checklist mark them. This packet picks none. A decision is needed.
- `run_protected_write()` gets a `timeouts` keyword (default none). Spec 065 section g asks for it for I3-09 and I3-19. No existing caller changes.
- The `access.changed` payload gets one new key, `tasks`, with records of exactly four keys. An image before this packet skips such a change in its inbox examination.
- Choices that spec 065 leaves open (P under DEC-52.16):
  - the refusal lists every failed position, not only the first
  - a task that the action does not change (no X, or already in the team) is allowed and left as it is
  - the destination team is checked once for the request (`422 invalid_reference`)
  - the batch locks every column of the old and the new team boards
  - the changed cards reach the bottom of the new column in task ID order.
- Operational note: during the checks one `make changelog-check` ran without `UV_NO_SYNC=1`. uv then reinstalled the editable `pm-app` package in the shared `.venv`. `direct_url.json` and `pm_app.pth` now name the packet 082 worktree (a cached wheel). I did not change it back, because the `.pth` file is a hardlink into the uv cache. Every test run of this packet used `PYTHONPATH=api/src`, so the results are for this branch.

## Not in this PR (Follow-ups)

- I3-10: the select mode on both boards, Checkbox, Dialog, the retirement checklist screen and the handover flags of DEC-52.9. It uses the routes and error bodies of this packet.
- I3-08: the status and comment notification kinds. `KINDS` already maps `task.assignee_replaced`.
- ARCHITECTURE.md 4.5 and 6.4: the `timeouts` argument and the `tasks` key of `access.changed`. A docs packet records them.
- 01-work-management, BK-02: the refusal format (positions and classes). A docs packet records it.
- Retirement with a task of a Closed or archived project (see "Items for the approver"). The options: exclude it from the count, allow its move, or let the checklist mark it. A decision comes first.
- A `statement_timeout` (SQLSTATE 57014) gives `500`, because `run_protected_write()` retries only deadlocks and lock timeouts. A later packet can map it to `503`.
- The 3-second measurement goal of a 100-task bulk action (spec 065 section j) belongs to I3-20.

## Checks

The checks ran on the branch, rebased on `origin/main` `6e55562`. During the runs, main moved to `7661c12` (packets 082 and 085). The branch merges with `7661c12` with no conflict. The checks did not run on that merge.

- `make lint`: passed.
- `make test`: passed. pytest 4883 passed. Vitest 1234 passed and 4 expected fail, in 57 files. The web build and the no-eval check passed.
- `make security`: passed (Bandit, pip-audit, npm audit in web/ and e2e/).
- `make changelog-check`: passed.
- `.github/scripts/validate_pr.py` with a fake event (base `origin/main` `6e55562`, head `HEAD`): passed.
- `flock /dev/shm/pm-e2e.lock make e2e-dev`, run alone: 109 passed, 11 skipped and 4 failed. Only the 4 AT-108 tests fail. They fail on main too, and packet 085 fixes them:
  - `at108-account-switch.spec.ts:54`
  - `at108-first-frame.spec.ts:139`
  - `at108-first-frame.spec.ts:210`
  - `at108-two-tabs.spec.ts:46`
- A first e2e run, at the same time as `make test`, had 2 more failures. `team-board-order.spec.ts:88` timed out waiting for the move request of a drag. `at108-first-frame.spec.ts:272` showed the same Cache Storage defect as the other AT-108 cases. Both passed in the run alone.

Generated with [Claude Code](https://claude.com/claude-code)
