# Test Plan: i3-gap-tests-api

Path: `docs/test-plans/120-i3-gap-tests-api.md`

## What changed
- New pytest files for the part A Gap cases of the Increment 3 acceptance run: `test_i3_gap_boards_api.py`, `test_i3_gap_comments_api.py`, `test_i3_gap_fields_api.py` and `test_i3_gap_bulk_api.py` in `api/tests/`.
- One added assertion in `api/tests/test_comments_api.py::test_only_author_edits` for AT-08.6.
- A corrected comment in `api/tests/test_viewer_team_exposure.py`. It now cites the real viewer tests of the comment edit, hide and unhide routes (open item 27).
- No application code changes.

## Acceptance tests (03 and 06)

Each row names the catalogue case, its expected outcome in short form and the pytest test. All files are in `api/tests/`.

| Case | Expected outcome | Test |
|---|---|---|
| AT-08.6 | The stored comment does not change | `test_comments_api.py::test_only_author_edits` (2 cases) |
| AT-09.5 | A team board read shows the task in the new column | `test_i3_gap_boards_api.py::test_at09_5_project_drop_shows_on_team_board_read` |
| AT-10.1 | A read of the Platform team board does not show the task | `test_i3_gap_boards_api.py::test_at10_1_old_team_board_does_not_show_task` (2 columns) |
| AT-11.5 | The project list counts the task once in To Do | `test_i3_gap_boards_api.py::test_at11_5_project_list_counts_shared_task_once` |
| AT-95.13 | The card is at the bottom of its column on that team board | `test_i3_gap_boards_api.py::test_at95_13_team_change_back_goes_to_bottom` (2 columns) |
| AT-95.27 | The card is at the bottom of In Progress on the team board | `test_i3_gap_boards_api.py::test_at95_27_move_to_goes_below_existing_team_cards` |
| AT-38.14 | The comment edit is denied | `test_i3_gap_comments_api.py::test_at38_14_viewer_comment_edit_denied` (2 viewers) |
| AT-38.15 | The hide and the unhide are each denied | `test_i3_gap_comments_api.py::test_at38_15_viewer_hide_and_unhide_denied` (2 viewers) |
| AT-41.17 | The preview comment page gets the missing-task answer | `test_i3_gap_comments_api.py::test_at41_17_viewer_preview_page_is_missing_task` (2 viewers, 2 projects) |
| AT-71.6 | The restore by a non-owner is denied | `test_i3_gap_fields_api.py::test_at71_6_non_owner_restore_denied` |
| AT-71.8 | The restore by a former owner, now a viewer, is denied | `test_i3_gap_fields_api.py::test_at71_8_10_former_owner_restore_denied[at71_8]` |
| AT-71.10 | The restore by a suspended owner is denied | `test_i3_gap_fields_api.py::test_at71_8_10_former_owner_restore_denied[at71_10]` |
| AT-72.5 | No field of Private budget in the field list | `test_i3_gap_fields_api.py::test_at72_5_field_list_hides_private_budget` (2 Contributors) |
| AT-72.9 | The column page answer equals the unknown-key answer | `test_i3_gap_fields_api.py::test_at72_9_team_column_page_same_as_unknown_key` |
| AT-72.10 | The search answer equals the unknown-key answer | `test_i3_gap_fields_api.py::test_at72_10_search_same_as_unknown_key` (filter, sort) |
| AT-72.11 | No label, help text or option in search | `test_i3_gap_fields_api.py::test_at72_11_search_shows_no_label_or_option` (5 terms) |
| AT-73.1 | The organisation value change succeeds | `test_i3_gap_fields_api.py::test_at73_1_2_non_member_sets_values` |
| AT-73.2 | The project value change succeeds | `test_i3_gap_fields_api.py::test_at73_1_2_non_member_sets_values` |
| AT-73.4 | The viewer project value edit is denied | `test_i3_gap_fields_api.py::test_at73_4_viewer_project_value_edit_denied` (2 viewers) |
| AT-73.6 | The restricted task read is a missing task | `test_i3_gap_fields_api.py::test_at73_6_restricted_task_with_values_is_missing` (2 Contributors) |
| AT-75.4 | The title does not change | `test_i3_gap_fields_api.py::test_at75_4_other_project_key_keeps_title` |
| AT-79.1 | The non-member task read is a missing task | `test_i3_gap_fields_api.py::test_at79_1_3_non_member_gets_missing_task` |
| AT-79.2 | The non-member value edit is a missing task | `test_i3_gap_fields_api.py::test_at79_1_3_non_member_gets_missing_task` |
| AT-79.3 | The non-member activity read is a missing task | `test_i3_gap_fields_api.py::test_at79_1_3_non_member_gets_missing_task` |
| AT-79.4 | The member sees the organisation values | `test_i3_gap_fields_api.py::test_at79_4_7_member_and_administrator_values[at79_4_5]` |
| AT-79.5 | The member value change succeeds | `test_i3_gap_fields_api.py::test_at79_4_7_member_and_administrator_values[at79_4_5]` |
| AT-79.6 | The administrator sees the organisation values | `test_i3_gap_fields_api.py::test_at79_4_7_member_and_administrator_values[at79_6_7]` |
| AT-79.7 | The administrator value change succeeds | `test_i3_gap_fields_api.py::test_at79_4_7_member_and_administrator_values[at79_6_7]` |
| AT-82.1 | No value of a field of A in the task read | `test_i3_gap_fields_api.py::test_at82_1_2_task_read_after_move` |
| AT-82.2 | No label of a field of A in the task read | `test_i3_gap_fields_api.py::test_at82_1_2_task_read_after_move` |
| AT-82.3 | No value of a field of A in the activity | `test_i3_gap_fields_api.py::test_at82_3_4_activity_after_move` |
| AT-82.4 | No label of a field of A in the activity | `test_i3_gap_fields_api.py::test_at82_3_4_activity_after_move` |
| AT-82.7 | The audit read is denied | `test_i3_gap_fields_api.py::test_at82_7_audit_denied_after_move` |
| AT-106.21 | The bulk team change is rejected | `test_i3_gap_bulk_api.py::test_at106_21_22_owner_transfer_first_rejects_bulk` |
| AT-106.22 | Nothing of the bulk team change commits | `test_i3_gap_bulk_api.py::test_at106_21_22_owner_transfer_first_rejects_bulk` |
| AT-106.23 | The team change of the three tasks stays | `test_i3_gap_bulk_api.py::test_at106_23_24_bulk_first_stays_then_denied` (2 cases) |
| AT-106.24 | The next bulk request is denied | `test_i3_gap_bulk_api.py::test_at106_23_24_bulk_first_stays_then_denied` (preview, write) |

## Acceptance criteria coverage
- AC1: the AT-08.6, AT-38.14, AT-38.15 and AT-41.17 rows. Each viewer test compares a known ID with an unknown ID.
- AC2: the AT-09.5, AT-10.1, AT-11.5, AT-95.13 and AT-95.27 rows. Each board test reads the team board route and the column page route.
- AC3: the AT-71 rows. Each test reads the stored definitions after the denial.
- AC4: the AT-72 rows. Each test searches the answer body for the label, the help text and the option text.
- AC5: the AT-73 and AT-75.4 rows.
- AC6: the AT-79 rows.
- AC7: the AT-82 rows.
- AC8: the AT-106.21 to AT-106.24 rows. The transfer is the SQL access change of the Increment 2 project-link tests.
- AC9: `git diff --stat origin/main` lists only test files and documents.

## Adversarial cases
- `test_at38_14_viewer_comment_edit_denied`: without If-Match, the known and the unknown comment ID also get one answer.
- `test_at71_6_non_owner_restore_denied` and `test_at71_8_10_former_owner_restore_denied`: the owner or an administrator then restores the field. So the denial comes from the authority and not from the field state.
- The AT-72 setup gives a Research pipeline card a value of the Private budget field, with SQL. The Contributor reads this card. So a search, a filter or a card that used the label, the help text or the option leaks through it.
- `test_at72_11_search_shows_no_label_or_option`: a search for a title word finds both readable cards, so search works for the Contributor. The detail of the readable card shows no label, help text or option.
- `test_at72_5_field_list_hides_private_budget`: the field lists of Intranet refresh and Research pipeline also hold no field of Private budget.
- `test_at75_4_other_project_key_keeps_title`: the same PATCH without the other key changes the title.
- `test_at82_3_4_activity_after_move`: the removal entry does not name the unreadable source project (AC-22).
- `test_at11_5_project_list_counts_shared_task_once`: a second shared task with the same assignees counts as one more task.
- `test_at82_7_audit_denied_after_move`: the administrator reads the removed value in the same audit route.

## Edge cases
- `test_at10_1_*` and `test_at95_13_*` run in To Do and in Blocked.
- `test_at95_13_*`: the returning card was at the top of its column before the team change.
- `test_at95_27_*`: the team board order differs from the order of the moves, and the column holds an operational card.
- `test_at41_17_*`: the cursor is valid for a reader, so the denial does not come from the cursor check.
- `test_at106_23_24_*`: the next request runs as a preview and as a write with the current revisions.

## Commands
```bash
UV_NO_SYNC=1 PYTHONPATH=api/src uv run --no-sync pytest api/tests/test_i3_gap_boards_api.py api/tests/test_i3_gap_comments_api.py api/tests/test_i3_gap_fields_api.py api/tests/test_i3_gap_bulk_api.py "api/tests/test_comments_api.py::test_only_author_edits" -q
```
