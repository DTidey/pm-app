## Summary
- Test-only packet for group A of the Increment 3 gaps, approved by David on 2026-12-25.
- The source is the Increment 3 acceptance run on `c702e18` (`docs/reviews/increment-3-acceptance.md`, sections 8 and 9, and `docs/reviews/increment-3-catalogue-run.md`).
- All 37 part A cases have a test. Every new test passes. No test has an expected-failure mark.
- AT-106.21 to AT-106.24 add the owner transfer scenario with SQL, as David decided for Q3 (answer A) on 2026-12-25.
- No application code changes.

## Changes
- New pytest files in `api/tests/`: `test_i3_gap_boards_api.py`, `test_i3_gap_comments_api.py`, `test_i3_gap_fields_api.py` and `test_i3_gap_bulk_api.py`.
- `api/tests/test_comments_api.py::test_only_author_edits`: one added assertion for AT-08.6, the stored comment does not change. No assertion is removed.
- `api/tests/test_viewer_team_exposure.py`: the comment now cites the real viewer tests of the comment edit, hide and unhide routes (open item 27).
- Spec, test plan, changelog fragment and log file of packet 120.

## Spec
- Spec: `docs/specs/120-i3-gap-tests-api.md`
- Test plan: `docs/test-plans/120-i3-gap-tests-api.md`
- PR draft path: `.ai/pr-description/120-i3-gap-tests-api.md`
- Requirements covered: the parents AT-08, AT-09, AT-10, AT-11, AT-38, AT-41, AT-71, AT-72, AT-73, AT-75, AT-79, AT-82, AT-95 and AT-106.
- Rules checked: AC-02, AC-04, AC-08, AC-09, AC-15, AC-17, AC-22, AC-24, AC-25 and AC-28 (C).

## Acceptance Criteria
- [x] AC1: (AT-08.6, AT-38.14, AT-38.15, AT-41.17) A comment edit by another Contributor leaves the stored comment unchanged. A Portfolio viewer gets the missing-record answer for a comment edit, hide, unhide and preview comment page, and nothing changes.
- [x] AC2: (AT-09.5, AT-10.1, AT-11.5, AT-95.13, AT-95.27) A read of the team board route shows a project-board drop in the new column. The old team board does not show a re-teamed task. The project list counts a task with three assignees once. A team change back and a Move to put the card at the bottom of its team board column.
- [x] AC3: (AT-71.6, AT-71.8, AT-71.10) A non-owner Contributor sends a restore of a retired project custom field. A former owner who is now a Portfolio viewer and a suspended owner send the same restore. Each restore is denied, and the field stays retired.
- [x] AC4: (AT-72.5, AT-72.9, AT-72.10, AT-72.11) A Contributor with no access to Private budget sees no field of Private budget. This applies to the field list, the team board column page and search. A known key gets the answer of an unknown key.
- [x] AC5: (AT-73.1, AT-73.2, AT-73.4, AT-73.6, AT-75.4) A Contributor who is not a member of the task team sets organisation and project values. A Portfolio viewer gets the missing-task answer for a project value edit. A restricted task with values is missing for a Contributor without access. A key of another project leaves the title unchanged.
- [x] AC6: (AT-79.1 to AT-79.7) A non-member gets the missing-task answer for the read, the value edit and the activity of an operational task. A team member and an administrator see and set its organisation values.
- [x] AC7: (AT-82.1 to AT-82.4, AT-82.7) A task moves from Private budget to Research pipeline. A reader of Research pipeline only sees no value and no label of a Private budget field in the task and its activity. The audit read is denied.
- [x] AC8: (AT-106.21 to AT-106.24) When an owner transfer commits first, the bulk team change of the former owner is rejected and nothing commits. When the bulk team change commits first, it stays, and the next bulk request is denied.
- [x] AC9: The packet changes no application code. Each new test passes, or it has an expected-failure mark that names its case.

## Tests

| Case | Test (file::test) | Result |
|---|---|---|
| AT-08.6 | `api/tests/test_comments_api.py::test_only_author_edits` | Pass |
| AT-09.5 | `api/tests/test_i3_gap_boards_api.py::test_at09_5_project_drop_shows_on_team_board_read` | Pass |
| AT-10.1 | `api/tests/test_i3_gap_boards_api.py::test_at10_1_old_team_board_does_not_show_task` | Pass |
| AT-11.5 | `api/tests/test_i3_gap_boards_api.py::test_at11_5_project_list_counts_shared_task_once` | Pass |
| AT-95.13 | `api/tests/test_i3_gap_boards_api.py::test_at95_13_team_change_back_goes_to_bottom` | Pass |
| AT-95.27 | `api/tests/test_i3_gap_boards_api.py::test_at95_27_move_to_goes_below_existing_team_cards` | Pass |
| AT-38.14 | `api/tests/test_i3_gap_comments_api.py::test_at38_14_viewer_comment_edit_denied` | Pass |
| AT-38.15 | `api/tests/test_i3_gap_comments_api.py::test_at38_15_viewer_hide_and_unhide_denied` | Pass |
| AT-41.17 | `api/tests/test_i3_gap_comments_api.py::test_at41_17_viewer_preview_page_is_missing_task` | Pass |
| AT-71.6 | `api/tests/test_i3_gap_fields_api.py::test_at71_6_non_owner_restore_denied` | Pass |
| AT-71.8 | `api/tests/test_i3_gap_fields_api.py::test_at71_8_10_former_owner_restore_denied[at71_8]` | Pass |
| AT-71.10 | `api/tests/test_i3_gap_fields_api.py::test_at71_8_10_former_owner_restore_denied[at71_10]` | Pass |
| AT-72.5 | `api/tests/test_i3_gap_fields_api.py::test_at72_5_field_list_hides_private_budget` | Pass |
| AT-72.9 | `api/tests/test_i3_gap_fields_api.py::test_at72_9_team_column_page_same_as_unknown_key` | Pass |
| AT-72.10 | `api/tests/test_i3_gap_fields_api.py::test_at72_10_search_same_as_unknown_key` | Pass |
| AT-72.11 | `api/tests/test_i3_gap_fields_api.py::test_at72_11_search_shows_no_label_or_option` | Pass |
| AT-73.1 | `api/tests/test_i3_gap_fields_api.py::test_at73_1_2_non_member_sets_values` | Pass |
| AT-73.2 | `api/tests/test_i3_gap_fields_api.py::test_at73_1_2_non_member_sets_values` | Pass |
| AT-73.4 | `api/tests/test_i3_gap_fields_api.py::test_at73_4_viewer_project_value_edit_denied` | Pass |
| AT-73.6 | `api/tests/test_i3_gap_fields_api.py::test_at73_6_restricted_task_with_values_is_missing` | Pass |
| AT-75.4 | `api/tests/test_i3_gap_fields_api.py::test_at75_4_other_project_key_keeps_title` | Pass |
| AT-79.1 | `api/tests/test_i3_gap_fields_api.py::test_at79_1_3_non_member_gets_missing_task` | Pass |
| AT-79.2 | `api/tests/test_i3_gap_fields_api.py::test_at79_1_3_non_member_gets_missing_task` | Pass |
| AT-79.3 | `api/tests/test_i3_gap_fields_api.py::test_at79_1_3_non_member_gets_missing_task` | Pass |
| AT-79.4 | `api/tests/test_i3_gap_fields_api.py::test_at79_4_7_member_and_administrator_values[at79_4_5]` | Pass |
| AT-79.5 | `api/tests/test_i3_gap_fields_api.py::test_at79_4_7_member_and_administrator_values[at79_4_5]` | Pass |
| AT-79.6 | `api/tests/test_i3_gap_fields_api.py::test_at79_4_7_member_and_administrator_values[at79_6_7]` | Pass |
| AT-79.7 | `api/tests/test_i3_gap_fields_api.py::test_at79_4_7_member_and_administrator_values[at79_6_7]` | Pass |
| AT-82.1 | `api/tests/test_i3_gap_fields_api.py::test_at82_1_2_task_read_after_move` | Pass |
| AT-82.2 | `api/tests/test_i3_gap_fields_api.py::test_at82_1_2_task_read_after_move` | Pass |
| AT-82.3 | `api/tests/test_i3_gap_fields_api.py::test_at82_3_4_activity_after_move` | Pass |
| AT-82.4 | `api/tests/test_i3_gap_fields_api.py::test_at82_3_4_activity_after_move` | Pass |
| AT-82.7 | `api/tests/test_i3_gap_fields_api.py::test_at82_7_audit_denied_after_move` | Pass |
| AT-106.21 | `api/tests/test_i3_gap_bulk_api.py::test_at106_21_22_owner_transfer_first_rejects_bulk` | Pass |
| AT-106.22 | `api/tests/test_i3_gap_bulk_api.py::test_at106_21_22_owner_transfer_first_rejects_bulk` | Pass |
| AT-106.23 | `api/tests/test_i3_gap_bulk_api.py::test_at106_23_24_bulk_first_stays_then_denied` | Pass |
| AT-106.24 | `api/tests/test_i3_gap_bulk_api.py::test_at106_23_24_bulk_first_stays_then_denied` | Pass |

- Adversarial tests:
  - the no-If-Match check of AT-38.14
  - the restore controls of AT-71
  - the readable card of AT-72.5 to AT-72.11, with a value of the Private budget field
  - the search control and the card detail of AT-72.11
  - the PATCH control of AT-75.4
  - the source project check of AT-82.3
  - the second shared task of AT-11.5
  - the administrator audit read of AT-82.7.

## Security review
- No meaningful security impact. The packet adds tests only. The access tests check the existing rules and fail if a later change widens access.

## Items for the approver
- No test showed wrong built behaviour. No test has an expected-failure mark. No case is a deferral candidate.
- AT-71.6 and AT-71.8: a non-owner Contributor and the former owner, now a Portfolio viewer, restore a retired field. Each gets 404, the answer for an unknown field ID. AT-71.5 gets 403 for an active field. Spec 065 (P) shows retired definitions only to the defining authority. Confirm that the 404 is a denial in the sense of AC-24.
- AT-71.10: the suspended owner gets 401, because the suspension ends the session. The existing test of AT-71.9 accepts the same answer.
- AT-72.10: search refuses each `cf.` filter and sort with a 422 validation answer. The answer echoes the parameter that the client sent, so it holds the key. The test compares the bodies with the sent key replaced. No label, help text or option appears.
- AT-106.21 to AT-106.24: no DEC records the answer A to Q3 yet. We recommend a DEC entry, so that the next acceptance run can cite it.
- AT-11.5: the test checks the project list, the project detail, the project board and the team board totals. It passes for either reading of open item 32.
- AT-72.5 to AT-72.11: a card of Research pipeline holds a value of the Private budget field. The API never writes this value, because AC-25 rule 17 refuses the key and CF-17 removes the values on a move. The test writes it with SQL. So the label, the help text and the option sit on a card that the Contributor reads.
- AT-38.14 and AT-38.15 (open item 27): the comment in `test_viewer_team_exposure.py` now cites the new tests.

## Not in this PR (Follow-ups)
- Part B: field values, the CF-10 job and the audit (group B).
- Part C: the live team board (group C).
- Part D: the screens (group D).
- Group E cases AT-84.14, AT-130.11 and AT-130.13, which wait for the answers to Q7 and Q6.
- The next acceptance run cites these tests. The run record keeps the state on `c702e18`.

## Checks
- `make lint`: pass.
- `make security`: pass. Bandit, pip-audit and both npm audits find nothing.
- `make changelog-check`: pass.
- `.github/scripts/validate_pr.py` with a fake event (base `origin/main`, head `HEAD`): pass.
- `make test`: pass. pytest 5407 passed. Vitest 1552 passed in 78 files. The web build and the no-eval check pass. The host load was about 5.
- An earlier `make test` ran at the same time as `make e2e-dev`, with a host load of 20 on 6 cores. Two Vitest tests timed out then:
  - `web/src/AdminFields.test.tsx` "AT-59: the refusal of the 101st option names the option limit next to the options" passed alone.
  - `web/scripts/eslint-config.test.mjs` "the normal lint run ignores the fixture and finds no error" also timed out alone under that load. Packet 125 fixes this test on `main`.
- `flock /dev/shm/pm-e2e.lock make e2e-dev`: pass on the first tip. 142 passed. The review fixes change only pytest files, so the run did not repeat. The run removed its own stack. `make e2e-clean` removes the stacks of other packets too, so I did not run it. This is a deviation from the brief.
