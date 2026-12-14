# Test Plan: built-behaviour-tests

Path: `docs/test-plans/049-built-behaviour-tests.md`

## What changed
- New tests for the six DEC-47.6 bullets. No application code changes.
- API tests (pytest, PostgreSQL 17 in testcontainers): AT-05, AT-07, AT-95 bullet 5, AT-96 and AT-98.
- AT-139, API part: the existing test `api/tests/test_task_drop_api.py::test_sorted_drop_goes_to_bottom` (packet 044). This packet adds no API test for it.
- Round 2: each write in a new test is followed by a check of its effect. `api/tests/detail_support.py` gets the helpers `assigned_names()` and `team_names()`.
- Vitest tests: AT-96 (the reorder body under a filter) and AT-139 (Move to while sorted, then the sort is cleared).
- Result: every new test passes. No test is an expected failure.

## Acceptance tests (06)
- Acceptance tests: AT-05, AT-07, AT-95 (bullet 5), AT-96 (filter bullet), AT-98 (team change) and AT-139 (bullets 2 to 4, Move to part, project board).

| AT | Bullet | Level | Test |
|---|---|---|---|
| AT-05 | No special lead-assignee privilege | API | `api/tests/test_task_assignees_api.py::test_assignees_have_equal_authority` |
| AT-07 | An unassigned Contributor of another team edits | API | `api/tests/test_task_edit_denials.py::test_member_of_another_team_writes` |
| AT-95 | Bullet 5, an assignee removal keeps the position | API | `api/tests/test_task_assignees_api.py::test_assignee_removal_keeps_position` |
| AT-96 | A reorder under a filter uses the visible neighbours | API | `api/tests/test_task_reorder_api.py::test_filtered_reorder_uses_visible_neighbours` |
| AT-96 | The same, the request of the board | Vitest | `web/src/BoardFilters.test.tsx` "%s under a filter sends the visible neighbours" |
| AT-98 | The ID stays after a team change | API | `api/tests/test_task_edit_api.py::test_display_id_stays_after_team_change` |
| AT-139 | Move to while sorted, then clear the sort | API | `api/tests/test_task_drop_api.py::test_sorted_drop_goes_to_bottom` (packet 044, existing) |
| AT-139 | The same, on the board screen | Vitest | `web/src/BoardOrder.test.tsx` "Move to while sorted, then a cleared sort shows the card at the bottom" |

## Acceptance criteria coverage
- AC1: `test_assignees_have_equal_authority` runs four cases. Stranger and Contributor each act once as the assignee added first and once as the assignee added second.
- AC2: `test_member_of_another_team_writes[patch]`, `[assign]` and `[unassign]`.
- AC3: `test_assignee_removal_keeps_position`.
- AC4: `test_filtered_reorder_uses_visible_neighbours[up]` and `[down]`. Vitest "Move T-5 up under a filter sends the visible neighbours" and "Move T-1 down under a filter sends the visible neighbours".
- AC5: `test_display_id_stays_after_team_change`.
- AC6: `test_sorted_drop_goes_to_bottom` (packet 044, existing). Vitest "Move to while sorted, then a cleared sort shows the card at the bottom".
- AC7: `git diff --stat main` lists test files and documents only. `make lint`, `make test` and `make security` pass.

## Edge cases
- From spec:
  - AC1: both add orders run, so a rule for the first assignee fails one case.
  - AC1: the task team is Data. Neither assignee is a member of Data.
  - AC2: the assignee changes name Stranger, not the acting Contributor. The removal case starts with Stranger assigned.
  - AC3: A is reordered on both boards first. Its ranks differ from its creation ranks and from the bottom.
  - AC4: hidden cards B and D lie between the visible neighbours. The whole column without the moved card must equal the column before, without the moved card.
  - AC5: the team changes to Data and back to Platform.
  - AC6: the manual Blocked order (T-9, T-8) is not the title order (T-8, T-9).
- Additional adversarial cases:
  - AC1: each assignee removes the other assignee and adds them again. A lead rule that protects the first assignee fails the `[contributor]` case.
  - AC1: each activity event after the adds names the acting assignee. A write that runs as another user fails.
  - AC2: each case checks the stored assignees and the actor of the last event. A no-op write fails.
  - AC3: after each removal, the test checks the stored assignees, both ranks and both column orders. A no-op removal, or a reset of the ranks, fails.
  - AC2: the test reads the memberships of the editor before the write. A fixture change that makes the editor a member of Data fails the test, so it cannot pass by accident.
  - AC4: the move goes in both directions (`up` and `down`), so a rule that works only for one named neighbour fails.
  - AC5: the stored display number stays the same after each team change. The sequence can have gaps (ARCHITECTURE.md), so the test checks no number of another task.
  - AC5: the exact ID search must return one hit with the task ID of the task. A hit of another task with the same label fails.
  - AC1: Admin is added while both assignees are assigned. A rule for "only the first current assignee adds people" fails.
  - AC3: before the removals, the test checks that both assignees are stored, so the first removal has a person to remove.
  - AC6 (Vitest): the test waits for the final status text "T-1 moved to Blocked.", not for the first status region.
  - AC6 (Vitest): the reorder actions stay off while sorted, and the move body holds no `drop` and no neighbour.

## Notes
- Flaky risks: low. The API tests use the per-test world of `conftest.py`. The Vitest tests wait for each request and each shown order with `waitFor`.
- Determinism considerations: the AT-96 API test checks that the moved card is after the visible neighbour above and before the one below. The place of the moved card among the hidden cards is not part of the rule. Every other card must keep its place.
- The Vitest AT-139 test uses a stub API. The packet 044 API test proves the bottom placement.
