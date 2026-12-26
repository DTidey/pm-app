# Test Plan: i3-gap-tests-section-8

Path: `docs/test-plans/135-i3-gap-tests-section-8.md`

## What changed
- New tests for the 24 Gap cases of section 8 of the Increment 3 catalogue (`docs/acceptance/increment-3-catalogue.md`, section 11). No application code changes.
- pytest: two new files:
  - `api/tests/test_i3_gap_section8_bulk.py`: the AT-141 API cases.
  - `api/tests/test_i3_gap_section8_api.py`: AT-140.2 and the AT-142 cases.
- Vitest: one new test in each of these files:
  - `web/src/BoardSelect.test.tsx`
  - `web/src/AdminRetireTeam.test.tsx`
  - `web/src/BoardPosition.test.tsx`
  - `web/src/MoreFields.test.tsx`
- Result: all 24 cases pass. No expected failure. No deferral candidate.

## Acceptance tests (06)
- Acceptance tests: AT-140, AT-141, AT-142, AT-143, AT-144 and AT-145, only the cases in the table.
- `bulk` is `api/tests/test_i3_gap_section8_bulk.py`. `api` is `api/tests/test_i3_gap_section8_api.py`.

| Case | AC | Level | Test | Result |
|---|---|---|---|---|
| AT-140.2 | AC1 | pytest | `api::test_at140_2_removed_assignee_gets_no_status_notification` | Pass |
| AT-141.1 | AC2 | pytest | `bulk::test_at141_1_replacement_stores_y_in_place_of_x` | Pass |
| AT-141.2 | AC2 | pytest | `bulk::test_at141_2_4_replacement_keeps_third_assignee[at141_2-with-y]` | Pass |
| AT-141.4 | AC2 | pytest | `bulk::test_at141_2_4_replacement_keeps_third_assignee[at141_4-no-y]` | Pass |
| AT-141.7 | AC3 | pytest | `bulk::test_at141_7_9_10_closed_project_team_change_refused[at141_7-admin-cancelled]` | Pass |
| AT-141.9 | AC3 | pytest | `bulk::test_at141_7_9_10_closed_project_team_change_refused[at141_9-contributor-completed]` | Pass |
| AT-141.10 | AC3 | pytest | `bulk::test_at141_7_9_10_closed_project_team_change_refused[at141_10-contributor-cancelled]` | Pass |
| AT-141.23 | AC10 | Vitest | `web/src/BoardSelect.test.tsx` "AT-141.23: the confirmation dialog shows the action" | Pass |
| AT-141.32 | AC2 | pytest | `bulk::test_at141_32_refused_replacement_keeps_x` | Pass |
| AT-141.38 | AC4 | pytest | `bulk::test_at141_38_one_activity_event_for_each_replaced_task` | Pass |
| AT-141.39 | AC5 | pytest | `bulk::test_at141_39_40_reader_changes_team[at141_39-no-team-no-assignment]` | Pass |
| AT-141.40 | AC5 | pytest | `bulk::test_at141_39_40_reader_changes_team[at141_40-grant-reader]` | Pass |
| AT-141.43 | AC5 | pytest | `bulk::test_at141_43_member_of_both_teams_changes_operational_team` | Pass |
| AT-141.44 | AC6 | pytest | `bulk::test_at141_44_45_operational_replacement_refused[at141_44-non-member]` | Pass |
| AT-141.45 | AC6 | pytest | `bulk::test_at141_44_45_operational_replacement_refused[at141_45-suspended]` | Pass |
| AT-141.47 | AC7 | pytest | `bulk::test_at141_47_hidden_and_missing_task_same_write_answer` | Pass |
| AT-141.49 | AC8 | pytest | `bulk::test_at141_49_unchanged_team_writes_no_activity` | Pass |
| AT-141.50 | AC8 | pytest | `bulk::test_at141_50_task_without_x_gets_no_activity` | Pass |
| AT-142.4 | AC9 | pytest | `api::test_at142_4_outstanding_lists_planned_project_tasks` | Pass |
| AT-142.9 | AC9 | pytest | `api::test_at142_9_retire_after_listed_tasks_done` | Pass |
| AT-142.18 | AC9 | pytest | `api::test_at142_18_retire_with_open_task_of_other_team_only` | Pass |
| AT-143.13 | AC11 | Vitest | `web/src/AdminRetireTeam.test.tsx` "AT-143.13: the inactive-owner list offers no control that changes a project or its owner" | Pass |
| AT-144.13 | AC12 | Vitest | `web/src/BoardPosition.test.tsx` "AT-144.13: an anchor that left the team board gives the stored offset" | Pass |
| AT-145.8 | AC13 | Vitest | `web/src/MoreFields.test.tsx` "AT-145.8: More fields shows only the task fields that the creator can write" | Pass |

## Positive controls
Each negative assertion has a positive control in the same test:
- AT-140.2: `admin`, the current assignee, gets the status notification.
- AT-141.7, AT-141.9 and AT-141.10: the actor reads the task before the refusal.
- AT-141.32: the refusal is the `invalid` item of the Private budget task, so the batch reached the item check.
- AT-141.44 and AT-141.45: the same task accepts X as assignee before the batch.
- AT-141.49 and AT-141.50: the batch answers 200. In AT-141.50 the other two tasks get their replacement entry.
- AT-142.18: the outstanding tasks of Data are 0 before the retirement.
- AT-143.13: the list shows its two rows. The users table outside the list has buttons.
- AT-144.13: the To Do column loads the stored count of 120 cards.
- AT-145.8: the two writable fields show and their values go into the create.

## Adversarial cases
Beyond the edge cases of the spec:
- AT-141.47: the test compares the headers and the raw body bytes, not only the status and the JSON body.
- AT-141.23: a second preview with the replacement action shows "Replace assignee" and not "Change team". So the title follows the action, and it is not fixed text.
- AT-145.8: the field answer holds a retired organisation field, a retired project field and a field of another project. None shows, and no key of them goes into the create.
- AT-143.13: the test checks the elements as well as the roles, so a control without a role also fails it.
- AT-142.9: the tasks move through the move route as the administrator, who is not a member of Data.

## Commands
- `UV_NO_SYNC=1 PYTHONPATH=api/src uv run --no-sync pytest api/tests/test_i3_gap_section8_bulk.py api/tests/test_i3_gap_section8_api.py`
- `npm --prefix web test`
- `make lint`, `make test`, `make security` and `make changelog-check`.
