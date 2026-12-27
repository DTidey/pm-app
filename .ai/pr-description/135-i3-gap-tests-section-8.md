## Summary
- Packet 135 adds tests for the 24 Gap cases of section 8 of the Increment 3 catalogue (`docs/acceptance/increment-3-catalogue.md`, section 11). Packets 127, 130 and 133 added these cases from DEC-55.2, DEC-56 and DEC-58.
- Hermes started the packet on 2026-12-26 under the scheduling rule of David.
- Spec: `docs/specs/135-i3-gap-tests-section-8.md`. Test plan: `docs/test-plans/135-i3-gap-tests-section-8.md`.
- Result for the 24 cases: all 24 pass. No expected failure. No deferral candidate.
- The packet changes no application code, migration, dependency or requirement.
- The catalogue update is a later packet. This packet does not edit `docs/acceptance/`, `docs/reviews/` or `docs/requirements/`.

## Changes
- `api/tests/test_i3_gap_section8_bulk.py` (new): the 17 AT-141 API cases.
- `api/tests/test_i3_gap_section8_api.py` (new): AT-140.2, AT-142.4, AT-142.9 and AT-142.18.
- `web/src/BoardSelect.test.tsx`: AT-141.23, the dialog title shows the action.
- `web/src/AdminRetireTeam.test.tsx`: AT-143.13, no control on the inactive-owner list.
- `web/src/BoardPosition.test.tsx`: AT-144.13, the team board anchor that left the board.
- `web/src/MoreFields.test.tsx`: AT-145.8, only the writable task fields in "More fields".
- Spec, test plan, this PR draft, `docs/changelog/unreleased/135-i3-gap-tests-section-8.md` and `log/135-i3-gap-tests-section-8.md`.
- Each case is a new test. No existing assertion changes.

## Tests
`bulk` is `api/tests/test_i3_gap_section8_bulk.py`. `api` is `api/tests/test_i3_gap_section8_api.py`.

| Case | Test (file::test) | Result |
|---|---|---|
| AT-140.2 | `api`::`test_at140_2_removed_assignee_gets_no_status_notification` | Pass |
| AT-141.1 | `bulk`::`test_at141_1_replacement_stores_y_in_place_of_x` | Pass |
| AT-141.2 | `bulk`::`test_at141_2_4_replacement_keeps_third_assignee[at141_2-with-y]` | Pass |
| AT-141.4 | `bulk`::`test_at141_2_4_replacement_keeps_third_assignee[at141_4-no-y]` | Pass |
| AT-141.7 | `bulk`::`test_at141_7_9_10_closed_project_team_change_refused[at141_7-admin-cancelled]` | Pass |
| AT-141.9 | `bulk`::`test_at141_7_9_10_closed_project_team_change_refused[at141_9-contributor-completed]` | Pass |
| AT-141.10 | `bulk`::`test_at141_7_9_10_closed_project_team_change_refused[at141_10-contributor-cancelled]` | Pass |
| AT-141.23 | `web/src/BoardSelect.test.tsx`::"AT-141.23: the confirmation dialog shows the action" | Pass |
| AT-141.32 | `bulk`::`test_at141_32_refused_replacement_keeps_x` | Pass |
| AT-141.38 | `bulk`::`test_at141_38_one_activity_event_for_each_replaced_task` | Pass |
| AT-141.39 | `bulk`::`test_at141_39_40_reader_changes_team[at141_39-no-team-no-assignment]` | Pass |
| AT-141.40 | `bulk`::`test_at141_39_40_reader_changes_team[at141_40-grant-reader]` | Pass |
| AT-141.43 | `bulk`::`test_at141_43_member_of_both_teams_changes_operational_team` | Pass |
| AT-141.44 | `bulk`::`test_at141_44_45_operational_replacement_refused[at141_44-non-member]` | Pass |
| AT-141.45 | `bulk`::`test_at141_44_45_operational_replacement_refused[at141_45-suspended]` | Pass |
| AT-141.47 | `bulk`::`test_at141_47_hidden_and_missing_task_same_write_answer` | Pass |
| AT-141.49 | `bulk`::`test_at141_49_unchanged_team_writes_no_activity` | Pass |
| AT-141.50 | `bulk`::`test_at141_50_task_without_x_gets_no_activity` | Pass |
| AT-142.4 | `api`::`test_at142_4_outstanding_lists_planned_project_tasks` | Pass |
| AT-142.9 | `api`::`test_at142_9_retire_after_listed_tasks_done` | Pass |
| AT-142.18 | `api`::`test_at142_18_retire_with_open_task_of_other_team_only` | Pass |
| AT-143.13 | `web/src/AdminRetireTeam.test.tsx`::"AT-143.13: the inactive-owner list offers no control that changes a project or its owner" | Pass |
| AT-144.13 | `web/src/BoardPosition.test.tsx`::"AT-144.13: an anchor that left the team board gives the stored offset" | Pass |
| AT-145.8 | `web/src/MoreFields.test.tsx`::"AT-145.8: More fields shows only the task fields that the creator can write" | Pass |

## Items for the approver
- No expected-fail test. Every case passes on the code of `2033b11`.
- No deferral candidate. No case needs a feature of a later increment.
- No test on main at `2033b11` proved one of the 24 cases in full, so each case has a new test.
- AT-145.8: the field list carries no write flag. The test uses the server rule for a writable create value (`_available` in `api/src/pm/modules/fields/task_values.py`). That is an active task field of the organisation or of the chosen project. The fields that the creator reads and cannot write are a retired field and a field of another project. The approver can confirm that this is the meaning of "can write" in DEC-52.11.

## Not in this PR (Follow-ups)
- The other gaps of section 11 of the catalogue, that is the cases of sections 4 to 7.
- A later catalogue packet records the evidence of these 24 cases in the catalogue.

## Checks
- [x] AC1: (AT-140.2) A removed assignee gets no status notification. The current assignee gets one.
- [x] AC2: (AT-141.1, AT-141.2, AT-141.4, AT-141.32) The stored assignees after a bulk replacement and after a refused batch.
- [x] AC3: (AT-141.7, AT-141.9, AT-141.10) A bulk team change of a task of a Cancelled or Completed project is refused.
- [x] AC4: (AT-141.38) Exactly one new activity entry for each replaced task.
- [x] AC5: (AT-141.39, AT-141.40, AT-141.43) The Contributor roles that can run a bulk team change.
- [x] AC6: (AT-141.44, AT-141.45) A non-member or a suspended member as the new assignee of an operational task is refused.
- [x] AC7: (AT-141.47) A hidden task and a missing task ID get the same full answer.
- [x] AC8: (AT-141.49, AT-141.50) A selected task that does not change gets no activity entry.
- [x] AC9: (AT-142.4, AT-142.9, AT-142.18) The team retirement checklist cases.
- [x] AC10: (AT-141.23) The confirmation dialog shows the action.
- [x] AC11: (AT-143.13) The inactive-owner list offers no control.
- [x] AC12: (AT-144.13) A team board anchor that left the board gives the stored offset.
- [x] AC13: (AT-145.8) "More fields" shows only the task fields that the creator can write.
- [x] AC14: No application code change. No expected failure was necessary.
- [x] Security review: tests only, no meaningful security impact. AT-141.47 proves the DEC-58.1 non-disclosure rule.
- Results on the packet commit (all with `UV_NO_SYNC=1` and `PYTHONPATH=api/src`):
  - `make lint`: ruff, ruff format, mypy, import-linter, tsc and ESLint pass.
  - `make test`: pytest 5474 passed in 24 minutes 32 seconds. Vitest 1575 passed in 80 files. The web build and the no-eval check pass.
  - `make security`: Bandit, pip-audit and npm audit (web and e2e) report no finding.
  - `make changelog-check`: 70 fragment files and the Unreleased section pass.
  - `.github/scripts/validate_pr.py` with a fake event (base `origin/main`, head `HEAD`): "PR validation passed."
