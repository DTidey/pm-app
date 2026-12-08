# Test Plan: team-change-access

Path: `docs/test-plans/036-team-change-access.md`

Spec: `docs/specs/036-team-change-access.md`

## What changed
- `api/src/pm/modules/tasks/edit.py`: a task update with `team_id` in the body runs `run_protected_write()` with `access_change=True`. A real team change calls `bump_disclosure_revision()` after the task write, in the same transaction.
- No route, answer, web or migration change.

## How the tests run
- The API tests run on PostgreSQL 17 in testcontainers (`make test`). They use the access fixture of packet 008 and the test users of `access_support.py`. Every API request runs as the runtime role through the application.
- Fixture facts that the tests use:
  - Platform has the members `owner` and `contributor`.
  - Data has the member `viewer` (a Portfolio viewer), so `owner` and `contributor` are not Data members.
  - Legacy is retired.
- The lock order tests record every statement of the application engine with the SQLAlchemy `before_cursor_execute` event.
- The concurrency tests patch one function to run and then wait with its transaction open. This is `_hold_after()`:
  - A move holds after `_apply_move()`, with `disclosure_revision` `FOR SHARE`.
  - A team change holds after `bump_disclosure_revision()`, with `disclosure_revision` `FOR UPDATE`.
- `_ordered()` starts the held write, waits until it arrives at the hold point, and starts the second write. It waits until a backend waits for a lock (`pg_stat_activity`), and checks that the second write has no answer yet. Then it releases the first write.

## Acceptance criteria and tests

| AC | Tests |
|---|---|
| AC1 | `api/tests/test_task_team_access.py`: `test_team_change_bumps_once`, `test_team_change_rollback_keeps_revision` |
| AC2 | `api/tests/test_task_team_access.py`: `test_no_bump_without_change` (no `team_id`, current team), `test_refused_team_change_no_bump` (`403`, `404`, `409`, `422`, `428`) |
| AC3 | `api/tests/test_task_team_access.py`: `test_team_body_lock_order`, `test_text_edit_keeps_share_lock` |
| AC4 | `api/tests/test_task_team_access.py`: `test_team_change_waits_for_write`, `test_write_waits_for_team_change` (other task and same task), `test_concurrent_team_changes` |
| AC5 | `api/tests/test_task_team_access.py`: `test_old_member_loses_read`, `test_old_member_write_during_change` |
| AC6 | Packet 019 tests, not changed: `api/tests/test_task_edit_api.py`, `api/tests/test_task_edit_concurrency.py`, `api/tests/test_task_edit_denials.py`, `api/tests/test_write_inventory.py::test_every_write_uses_the_helper` |
| AC7 | Review of the spec audit table, `CHANGELOG.md`, `log/changelog-2026-12-08.md` and the PR draft |

## Mapping to the acceptance tests in 06
- AT-106 (C, AC-28): `test_write_waits_for_team_change`, `test_team_change_waits_for_write` and `test_old_member_write_during_change` add the team change to the mechanism evidence. AT-106 as a whole stays an Increment 2 gate (DEC-37.9).
- AT-78 (C, JOB-04): `test_team_change_bumps_once` covers the revision increment for the "task scope" trigger. No report or export exists yet, so the download refusal is not tested.
- AT-28 (C): `test_refused_team_change_no_bump` (`409` case) and the packet 019 tests.

## Test-first evidence
- Before the change in `edit.py`, 8 of the 17 new cases failed:
  - `test_team_change_bumps_once`, `test_team_change_rollback_keeps_revision` and `test_team_body_lock_order`
  - `test_team_change_waits_for_write` and both cases of `test_write_waits_for_team_change`
  - `test_concurrent_team_changes` and `test_old_member_write_during_change`.
- The other 9 cases passed before and after. They check behavior that must not change:
  - no increment without a change
  - the refusals
  - the shared lock of a text edit
  - the AC-17 read rule.

## Adversarial cases
Beyond the edge cases of the spec:
1. `test_team_change_rollback_keeps_revision`: a failure after the increment rolls back the increment and the team change together. The revision and the task stay as before.
2. `test_write_waits_for_team_change` (other task): a move of an unrelated task waits for the team change. This shows the global order through `disclosure_revision`, not only the task row lock.
3. `test_write_waits_for_team_change` (same task): a move with the old scope revision waits, then gets `409` with scope revision 2. The task stays in To Do.
4. `test_concurrent_team_changes`: two team changes with the same `If-Match` give one `200` and one `409`. The revision increments once.
5. `test_refused_team_change_no_bump`: a body with `team_id` that the server refuses holds the exclusive lock but writes no increment.
6. `test_old_member_loses_read`: the `404` of an old-team member has the same status and body as for a missing task.
