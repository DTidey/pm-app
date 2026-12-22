## Summary
- DEC-50.7 A and DEC-50.21 row 2, part A: tests for the Gap cases of built behaviour.
- The source is the Increment 2 catalogue run (`docs/reviews/increment-2-catalogue-run.md`, sections 5 and 9).
- 38 of the 39 part A cases have a new test. Every new test passes. No test has an expected-failure mark.
- AT-106.7 and AT-106.12 follow DEC-50.6: the grant removal pairs with a task edit by the grantee. The edit is rejected, and nothing of it commits.
- AT-137.12 has no test. It needs a risk/issue record (Increment 4). It is a deferral candidate.
- No application code changes.

## Changes
- New pytest files in `api/tests/`: `test_gap_projects_api.py`, `test_gap_task_writes_api.py`, `test_gap_access_api.py`, `test_gap_order_api.py` and `test_gap_admin_api.py`.
- New pytest tests in `api/tests/test_operator.py`, `api/tests/test_session_purge.py` and `api/tests/test_search_api.py`.
- New Vitest tests in `web/src/AdminUsers.test.tsx`, `web/src/Board.test.tsx` and `web/src/BoardOrder.test.tsx`.
- New Playwright spec `e2e/tests/manual-m1-keyboard-reorder.spec.ts`, in the existing `manual-sessions` project.
- Spec, test plan, changelog fragment and log file of packet 078.

## Spec
- Spec: `docs/specs/078-i2-gap-tests-api.md`
- Test plan: `docs/test-plans/078-i2-gap-tests-api.md`
- PR draft path: `.ai/pr-description/078-i2-gap-tests-api.md`
- Requirements covered: DEC-50.7, DEC-50.6, DEC-50.5, DEC-50.21 (C), and the parents AT-01, AT-07, AT-15, AT-22, AT-28, AT-37, AT-38, AT-41, AT-92, AT-95 to AT-98, AT-106, AT-110, AT-111, AT-133 and AT-137.

## Acceptance Criteria
- [x] AC1: (AT-01.3, AT-01.7, AT-98.11, AT-98.13) A project created through the API has a board with four empty columns. A project of an administrator is in the combined project list. Projects created through the API have unique `P-n` display IDs, and the numbers increase in creation order.
- [x] AC2: (AT-07.6, AT-28.1, AT-28.3, AT-28.7, AT-37.4) A viewer edit, assign and unassign change nothing, also with a real assignee. A stale write gets the conflict answer with the reload message and commits no field of two. Of two concurrent edits, the stored values are those of the committed edit. Each client text field of each write route refuses a NUL character.
- [x] AC3: (AT-38.7, AT-41.4, AT-38.11) On a project that a Portfolio viewer can read, a task read and a team change get the missing-task answer. The task does not change.
- [x] AC4: (AT-15.3, AT-15.6, AT-22.2, AT-22.3, AT-22.4) After one of two routes goes, the task stays readable and writable. A promoted viewer keeps the same memberships, gets 404 for a restricted project without a grant, and gets a denial for each administration request.
- [x] AC5: (AT-106.7, AT-106.12, DEC-50.6) The grant removal holds, and the grantee edits a task of the project. The edit waits, then gets the missing-task answer. Nothing of the edit commits.
- [x] AC6: (AT-92.8, AT-92.12, AT-95.2, AT-96.5, AT-96.11, AT-97.1, AT-97.2, AT-97.11) The order, hidden-card and Sort by cases of the project board and the team board.
- [x] AC7: (AT-96.1) In a real browser, each of the four reorder actions moves the card with keys alone.
- [x] AC8: (AT-22.5, AT-98.5, AT-97.1 web part) The user screen confirms the new role of a promoted viewer. Each card of each column shows its display ID. The Sort by control lists the five options with manual order as the default.
- [x] AC9: (AT-110.5, AT-111.2, AT-111.6, AT-111.7) A bootstrap rerun leaves a second profile unchanged. After A suspends B, the downgrade of A gets `409 last_administrator`. The audit records the recovery run and the suspension of B.
- [x] AC10: (AT-133.2, AT-133.4, AT-133.6) The start-up runs the session purge. The purge loop waits 3,600 seconds between runs, and each run repeats the outbox purge and the session purge.
- [x] AC11: (AT-137.9) Each next-page cursor of a search holds only the term context and the sort key of the last shown row.
- [x] AC12: The packet changes no application code. Each new test passes, or it has an expected-failure mark that names its case.

## Tests

| Case | Test (file::test) | Result |
|---|---|---|
| AT-01.3 | `api/tests/test_gap_projects_api.py::test_at01_3_new_project_has_four_empty_columns` | Pass |
| AT-01.7 | `api/tests/test_gap_projects_api.py::test_at01_7_administrator_project_in_combined_list` | Pass |
| AT-07.6 | `api/tests/test_gap_task_writes_api.py::test_at07_6_viewer_writes_change_nothing` | Pass |
| AT-15.3 | `api/tests/test_gap_access_api.py::test_at15_3_6_one_of_two_routes_removed` | Pass |
| AT-15.6 | `api/tests/test_gap_access_api.py::test_at15_3_6_one_of_two_routes_removed` | Pass |
| AT-22.2 | `api/tests/test_gap_access_api.py::test_at22_2_promotion_keeps_memberships` | Pass |
| AT-22.3 | `api/tests/test_gap_access_api.py::test_at22_3_promotion_gives_no_restricted_project` | Pass |
| AT-22.4 | `api/tests/test_gap_access_api.py::test_at22_4_promoted_viewer_gets_no_administration` | Pass |
| AT-22.5 | `web/src/AdminUsers.test.tsx::"AT-22.5: saving Contributor for a Portfolio viewer confirms the new role"` | Pass |
| AT-28.1 | `api/tests/test_gap_task_writes_api.py::test_at28_1_stale_write_gets_reload_message` | Pass |
| AT-28.3 | `api/tests/test_gap_task_writes_api.py::test_at28_3_stale_write_commits_no_field` | Pass |
| AT-28.7 | `api/tests/test_gap_task_writes_api.py::test_at28_7_committed_edit_not_overwritten` | Pass |
| AT-37.4 | `api/tests/test_gap_task_writes_api.py::test_at37_4_each_text_field_refuses_nul` | Pass |
| AT-38.7 | `api/tests/test_gap_task_writes_api.py::test_at38_7_at41_4_viewer_task_read_is_not_found` | Pass |
| AT-38.11 | `api/tests/test_gap_task_writes_api.py::test_at38_11_viewer_team_change_is_not_found` | Pass |
| AT-41.4 | `api/tests/test_gap_task_writes_api.py::test_at38_7_at41_4_viewer_task_read_is_not_found` | Pass |
| AT-92.8 | `api/tests/test_gap_order_api.py::test_at92_8_hidden_neighbour_same_as_missing` | Pass |
| AT-92.12 | `api/tests/test_gap_order_api.py::test_at92_12_reload_holds_no_hidden_card_position_or_count` | Pass |
| AT-95.2 | `api/tests/test_gap_order_api.py::test_at95_2_new_task_at_bottom_of_every_board` | Pass |
| AT-96.1 | `e2e/tests/manual-m1-keyboard-reorder.spec.ts::"AT-96.1: Move up, Move down, Move to top and Move to bottom by keyboard alone each move the card"` | Pass |
| AT-96.5 | `api/tests/test_gap_order_api.py::test_at96_5_reorder_does_not_conflict_with_detail_edit` | Pass |
| AT-96.11 | `api/tests/test_gap_order_api.py::test_at96_11_last_write_sets_final_position` | Pass |
| AT-97.1 | `api/tests/test_gap_order_api.py::test_at97_1_sort_options_listed`, `web/src/BoardOrder.test.tsx::"AT-97.1: Sort by lists manual order (default), task ID, title, time in column and last updated"` | Pass |
| AT-97.2 | `api/tests/test_gap_order_api.py::test_at97_2_every_column_sorted` | Pass |
| AT-97.11 | `api/tests/test_gap_order_api.py::test_at97_11_board_without_sort_shows_manual_order` | Pass |
| AT-98.5 | `web/src/Board.test.tsx::"AT-98.5: each card in each column shows its display ID"` | Pass |
| AT-98.11 | `api/tests/test_gap_projects_api.py::test_at98_11_13_project_display_ids_through_api` | Pass |
| AT-98.13 | `api/tests/test_gap_projects_api.py::test_at98_11_13_project_display_ids_through_api` | Pass |
| AT-106.7 | `api/tests/test_gap_access_api.py::test_at106_7_12_grant_removal_rejects_grantee_edit` | Pass |
| AT-106.12 | `api/tests/test_gap_access_api.py::test_at106_7_12_grant_removal_rejects_grantee_edit` | Pass |
| AT-110.5 | `api/tests/test_operator.py::test_at110_5_rerun_keeps_second_profile` | Pass |
| AT-111.2 | `api/tests/test_gap_admin_api.py::test_at111_2_7_suspend_then_refused_downgrade` | Pass |
| AT-111.6 | `api/tests/test_operator.py::test_at111_6_audit_records_recovery_run` | Pass |
| AT-111.7 | `api/tests/test_gap_admin_api.py::test_at111_2_7_suspend_then_refused_downgrade`, `test_at111_7_audit_counts_revoked_session` | Pass |
| AT-133.2 | `api/tests/test_session_purge.py::test_at133_2_6_catch_up_repeats_every_hour` | Pass |
| AT-133.4 | `api/tests/test_session_purge.py::test_at133_4_start_up_runs_session_purge` | Pass |
| AT-133.6 | `api/tests/test_session_purge.py::test_at133_2_6_catch_up_repeats_every_hour` | Pass |
| AT-137.9 | `api/tests/test_search_api.py::test_at137_9_cursor_holds_no_sequence_position` | Pass |
| AT-137.12 | None | Not written: deferral candidate |

- Adversarial tests: `test_at37_4_control_without_nul`, `test_at106_grantee_edit_first_stays_committed`, `test_at111_7_audit_counts_revoked_session`, and the last-route checks of `test_at15_3_6_one_of_two_routes_removed`.

## Security review
- No meaningful security impact. The packet adds tests only. The access tests check the existing rules and fail if a later change widens access.

## Items for the approver
- AT-137.12 is a deferral candidate. The case needs a risk/issue display ID to leave out of the results. Risks and issues come in Increment 4. DEC-50.7 does not select a partial test, so a DEC with the four DEC-37.2 fields can defer it.
- No test showed wrong built behaviour. No test has an expected-failure mark.
- AT-133.2 and AT-133.6 replace the wait of the purge loop with a recording fake. The test proves the 3,600-second period, not a wall-clock hour.
- AT-96.1 runs in the `manual-sessions` Playwright project through its file name. It does not check the focus after a reorder, a known gap that `manual-m4-reorder-focus.spec.ts` holds as `test.fixme`.

## Not in this PR (Follow-ups)
- Part B (packet 080): the live, session and browser cases of AT-62, AT-65, AT-66, AT-88, AT-89, AT-90, AT-100, AT-102, AT-107, AT-108 and AT-136.
- The next acceptance run cites these tests. The run record keeps the state on `9f15750`.
- A DEC for AT-137.12, if the approver accepts the deferral.

## Checks
- `make lint`: pass.
- `make security`: pass. Bandit, pip-audit and both npm audits find nothing.
- `make changelog-check`: pass.
- `.github/scripts/validate_pr.py` with a fake event (base `origin/main`, head `HEAD`): pass.
- `make test`: pass. pytest 4429 passed. Vitest 1017 passed and 1 expected fail (an existing mark) in 45 files. The web build and the no-eval check pass.
- `flock /dev/shm/pm-e2e.lock make e2e-dev`: pass. 106 passed and 11 skipped. The AT-96.1 test passes. The three existing `test.fail` cases of `at108-first-frame.spec.ts` fail as expected.
