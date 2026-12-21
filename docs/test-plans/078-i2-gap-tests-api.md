# Test Plan: i2-gap-tests-api

Path: `docs/test-plans/078-i2-gap-tests-api.md`

## What changed
- New pytest files for the part A Gap cases of the Increment 2 catalogue run: `test_gap_projects_api.py`, `test_gap_task_writes_api.py`, `test_gap_access_api.py`, `test_gap_order_api.py` and `test_gap_admin_api.py` in `api/tests/`.
- New pytest tests in `api/tests/test_operator.py`, `api/tests/test_session_purge.py` and `api/tests/test_search_api.py`.
- New Vitest tests in `web/src/AdminUsers.test.tsx`, `web/src/Board.test.tsx` and `web/src/BoardOrder.test.tsx`.
- New Playwright spec `e2e/tests/manual-m1-keyboard-reorder.spec.ts`.
- No application code changes.

## Acceptance tests (03 and 06)

Each row names the catalogue case, its expected outcome in short form and the test. "P" is the pytest file in `api/tests/`, "V" a Vitest title, "E" a Playwright title.

| Case | Expected outcome | Test |
|---|---|---|
| AT-01.3 | A new project has a board with four empty columns | P `test_gap_projects_api.py::test_at01_3_new_project_has_four_empty_columns` |
| AT-01.7 | The project of an administrator is in the combined list | P `test_gap_projects_api.py::test_at01_7_administrator_project_in_combined_list` |
| AT-07.6 | The viewer writes do not change the task | P `test_gap_task_writes_api.py::test_at07_6_viewer_writes_change_nothing` |
| AT-15.3 | The task stays readable | P `test_gap_access_api.py::test_at15_3_6_one_of_two_routes_removed` (2 cases) |
| AT-15.6 | The task stays writable | P `test_gap_access_api.py::test_at15_3_6_one_of_two_routes_removed` (2 cases) |
| AT-22.2 | The memberships stay the same | P `test_gap_access_api.py::test_at22_2_promotion_keeps_memberships` |
| AT-22.3 | The restricted project read gets 404 | P `test_gap_access_api.py::test_at22_3_promotion_gives_no_restricted_project` (2 cases) |
| AT-22.4 | Each administration request is denied | P `test_gap_access_api.py::test_at22_4_promoted_viewer_gets_no_administration` |
| AT-22.5 | The screen confirms the new role | V `AdminUsers.test.tsx` "AT-22.5: saving Contributor for a Portfolio viewer confirms the new role" |
| AT-28.1 | Conflict answer with the reload message | P `test_gap_task_writes_api.py::test_at28_1_stale_write_gets_reload_message` |
| AT-28.3 | No field of the stale write commits | P `test_gap_task_writes_api.py::test_at28_3_stale_write_commits_no_field` |
| AT-28.7 | The committed edit is not overwritten | P `test_gap_task_writes_api.py::test_at28_7_committed_edit_not_overwritten` |
| AT-37.4 | Each NUL request is rejected | P `test_gap_task_writes_api.py::test_at37_4_each_text_field_refuses_nul` (30 cases), `test_at37_4_control_without_nul` |
| AT-38.7 | The viewer task read gets 404 | P `test_gap_task_writes_api.py::test_at38_7_at41_4_viewer_task_read_is_not_found` (2 cases) |
| AT-38.11 | The viewer team change gets 404 | P `test_gap_task_writes_api.py::test_at38_11_viewer_team_change_is_not_found` |
| AT-41.4 | The viewer task read gets 404 | P `test_gap_task_writes_api.py::test_at38_7_at41_4_viewer_task_read_is_not_found` (2 cases) |
| AT-92.8 | A hidden neighbour gives the missing-neighbour answer | P `test_gap_order_api.py::test_at92_8_hidden_neighbour_same_as_missing` |
| AT-92.12 | No hidden card, position or count | P `test_gap_order_api.py::test_at92_12_reload_holds_no_hidden_card_position_or_count` |
| AT-95.2 | Bottom of To Do on every board | P `test_gap_order_api.py::test_at95_2_new_task_at_bottom_of_every_board` |
| AT-96.1 | Each keyboard action moves the card | E `manual-m1-keyboard-reorder.spec.ts` "AT-96.1: Move up, Move down, Move to top and Move to bottom by keyboard alone each move the card" |
| AT-96.5 | The reorder does not conflict with the detail edit | P `test_gap_order_api.py::test_at96_5_reorder_does_not_conflict_with_detail_edit` (2 orders) |
| AT-96.11 | The last write sets the final position | P `test_gap_order_api.py::test_at96_11_last_write_sets_final_position` (2 orders) |
| AT-97.1 | The five Sort by options, manual by default | P `test_gap_order_api.py::test_at97_1_sort_options_listed` (2 routes), V `BoardOrder.test.tsx` "AT-97.1: Sort by lists manual order (default), task ID, title, time in column and last updated" |
| AT-97.2 | Each column has the order of the option | P `test_gap_order_api.py::test_at97_2_every_column_sorted` |
| AT-97.11 | The manual order shows | P `test_gap_order_api.py::test_at97_11_board_without_sort_shows_manual_order` |
| AT-98.5 | Each card shows its display ID | V `Board.test.tsx` "AT-98.5: each card in each column shows its display ID" |
| AT-98.11 | The project display IDs are unique | P `test_gap_projects_api.py::test_at98_11_13_project_display_ids_through_api` |
| AT-98.13 | The project display numbers increase | P `test_gap_projects_api.py::test_at98_11_13_project_display_ids_through_api` |
| AT-106.7 | The paired write is rejected (DEC-50.6) | P `test_gap_access_api.py::test_at106_7_12_grant_removal_rejects_grantee_edit` |
| AT-106.12 | Nothing of the paired write commits | P `test_gap_access_api.py::test_at106_7_12_grant_removal_rejects_grantee_edit` |
| AT-110.5 | The second profile does not change | P `test_operator.py::test_at110_5_rerun_keeps_second_profile` |
| AT-111.2 | `409 last_administrator` after A suspends B | P `test_gap_admin_api.py::test_at111_2_7_suspend_then_refused_downgrade` (2 roles) |
| AT-111.6 | The audit records the recovery run | P `test_operator.py::test_at111_6_audit_records_recovery_run` |
| AT-111.7 | The audit records the suspension of B | P `test_gap_admin_api.py::test_at111_2_7_suspend_then_refused_downgrade`, `test_at111_7_audit_counts_revoked_session` |
| AT-133.2 | The catch-up runs again every hour | P `test_session_purge.py::test_at133_2_6_catch_up_repeats_every_hour` |
| AT-133.4 | The session purge timer runs at start-up | P `test_session_purge.py::test_at133_4_start_up_runs_session_purge` |
| AT-133.6 | The session purge runs again | P `test_session_purge.py::test_at133_2_6_catch_up_repeats_every_hour` |
| AT-137.9 | The cursor shows no sequence position and no count | P `test_search_api.py::test_at137_9_cursor_holds_no_sequence_position` |
| AT-137.12 | No risk/issue in the results | Not written. Deferral candidate: risks and issues come in Increment 4 |

## Acceptance criteria coverage
- AC1: the AT-01 and AT-98 rows. The board test reads the board of the new project, not a fixture project.
- AC2: the AT-07.6, AT-28 and AT-37.4 rows. AT-28.7 reads the stored row and a fresh read as administrator.
- AC3: the AT-38.7, AT-41.4 and AT-38.11 rows. Each denial equals the answer for a task that does not exist.
- AC4: the AT-15 and AT-22.2 to AT-22.4 rows.
- AC5: the AT-106.7 and AT-106.12 row. The test asserts the lock wait, the missing-task answer, the unchanged row and activity, and one revision increment.
- AC6: the AT-92, AT-95, AT-96.5, AT-96.11 and AT-97 rows.
- AC7: the AT-96.1 row.
- AC8: the AT-22.5, AT-98.5 and AT-97.1 Vitest rows.
- AC9: the AT-110.5 and AT-111 rows.
- AC10: the AT-133 rows.
- AC11: the AT-137.9 row.
- AC12: `git diff --stat origin/main` lists only test files and documents.

## Adversarial cases
- `test_at37_4_control_without_nul`: the same task edit and team update succeed without the NUL, so the 422 comes from the NUL.
- `test_at106_grantee_edit_first_stays_committed`: the other order of DEC-50.6. The edit commits first and stays, and the next edit is rejected.
- `test_at111_7_audit_counts_revoked_session`: the suspension audit counts the open session of B, and B gets 401.
- `test_at15_3_6_one_of_two_routes_removed`: after the second route goes, the read and the edit get the missing-task answer.
- `test_at92_8_hidden_neighbour_same_as_missing`: the headers are also equal, and the answer holds no hidden title or ID.
- `test_at38_11_viewer_team_change_is_not_found`: the same body succeeds for a Contributor.

## Edge cases
- `test_at96_11_last_write_sets_final_position` runs both orders, so a fixed winner fails one of them.
- `test_at97_2_every_column_sorted` checks that the title order differs from the manual order in each column.
- The AT-97 tests place the Done cards inside the 30-day Done window.

## Commands
```bash
UV_NO_SYNC=1 PYTHONPATH=api/src uv run --no-sync pytest api/tests/test_gap_projects_api.py api/tests/test_gap_task_writes_api.py api/tests/test_gap_access_api.py api/tests/test_gap_order_api.py api/tests/test_gap_admin_api.py -q
npm --prefix web test -- -t "AT-"
flock /dev/shm/pm-e2e.lock make e2e-dev
```
