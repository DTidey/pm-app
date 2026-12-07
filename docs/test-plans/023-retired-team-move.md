# Test Plan: retired-team-move

Path: `docs/test-plans/023-retired-team-move.md`

Spec: `docs/specs/023-retired-team-move.md`

## What changed
- `api/`: the move route refuses a move out of Done for a task of a retired team with `409 team_retired`. OpenAPI lists the new answer.
- `web/src/useBoard.ts`: the board shows a plain message for this refusal.
- README: the board walk-through and the `team_retired` answer.

## How the tests run
- The API tests run on PostgreSQL 17 in testcontainers (`make test`). They use the access fixture of packet 008 and the test users of `access_support.py`. Every API test runs as the runtime role through the application.
- A test retires a team through `POST /api/v1/teams/{team_id}/retire`, after it moved the task to Done. So the data is the data that the API makes.
- The concurrency tests use two methods:
  - `test_move_after_concurrent_retirement` holds a retirement open on the owner role, with `disclosure_revision` exclusively. The move starts, waits for a lock, and then the retirement commits. This is the packet 018 helper `_while_change_holds()`.
  - `test_retirement_after_concurrent_move` holds the move open after its update. The retirement starts and waits for a lock. Then the move commits.
- The web tests run in Vitest with jsdom and Testing Library (`npm --prefix web test`). `testSupport.stubApi()` answers each request by "METHOD path".

## Acceptance criteria and tests

| AC | Tests |
|---|---|
| AC1 | `api/tests/test_task_move_retired.py`: `test_out_of_done_refused` (owner and administrator, each of To Do, In Progress and Blocked), `test_operational_out_of_done`, `test_openapi_move_conflicts`. `api/tests/test_demo_slice.py::test_openapi_lists_demo_routes` (the status codes do not change) |
| AC2 | `api/tests/test_task_move_retired.py::test_reorder_and_same_state_allowed` |
| AC3 | `api/tests/test_task_move_retired.py::test_active_team_unaffected`. `api/tests/test_task_move_api.py::test_any_state_to_any_other` (packet 012) |
| AC4 | `api/tests/test_task_move_retired.py`: `test_invisible_task_same_as_missing` (Contributor and Portfolio viewer), `test_operational_out_of_done` (former member) |
| AC5 | `api/tests/test_task_move_retired.py::test_check_order` (stale revision, archived task, Completed project) |
| AC6 | `api/tests/test_task_move_retired.py`: `test_move_after_concurrent_retirement`, `test_retirement_after_concurrent_move` |
| AC7 | `web/src/Board.test.tsx`: two tests. "a move out of Done of a retired team's task shows the message and keeps the card". "a team_retired refusal with a failed reload shows the reason only" |
| AC8 | `api/tests/test_task_reorder_api.py::test_intended_column` (packet 017: a reorder never changes the column). `api/tests/test_task_edit_api.py::test_edit_task_of_retired_team` (packet 019). `api/tests/test_write_inventory.py::test_every_write_uses_the_helper` |
| AC9 | Review of README, `CHANGELOG.md`, the log entry and the PR draft |

## Mapping to the acceptance tests in 06
- AT-13 (C): a task of an active team still reopens Done (`test_active_team_unaffected`). DEC-43 narrows AT-13 for a retired team. The docs packet records this.
- AT-28 (C): the stale check stays first (`test_check_order`, stale case).
- AT-38 (C, part): a Portfolio viewer gets `404` (`test_invisible_task_same_as_missing`).
- No AT names the retired-team refusal yet. Refer to the spec "Follow-ups".

## Test-first evidence
- With the call to `_refuse_retired_reopen()` removed, 8 cases failed: the 6 cases of `test_out_of_done_refused`, `test_operational_out_of_done` and `test_move_after_concurrent_retirement`. The other cases passed, as expected.
- With the web message removed, the two new Vitest tests failed.

## Adversarial cases
Beyond the edge cases of the spec:
1. `test_retirement_after_concurrent_move`: the retirement waits for a move out of Done. It sees the reopened task and refuses with `team_has_outstanding_work`. The team stays active.
2. `test_check_order` (stale case): an administrator with a stale revision gets `revision_conflict`, not `team_retired`.
3. `test_operational_out_of_done`: a former member of the retired team gets the same `404` status, body and headers as for a missing task, not the `409`.
4. `test_out_of_done_refused`: the refusal writes no activity event and changes no rank or revision.
5. "a team_retired refusal with a failed reload shows the reason only": the board does not claim a reload that failed.
