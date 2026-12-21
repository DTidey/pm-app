# Test Plan: team-board-read-api

Path: `docs/test-plans/075-team-board-read-api.md`

## What changed

- `api/src/pm/modules/boards/team_board.py` (new): the team board reads.
- `api/src/pm/modules/boards/service.py`: `BoardScope` with a board kind and a scope ID, and the shared column and page reads.
- `api/src/pm/modules/boards/paging.py`, `sorting.py`, `filters.py`, `schemas.py` and `router.py`: the board kind in the cursor and the order, the project and origin filters, the team board schemas and the five routes.
- `README.md`: the section "Team board API".
- Route inventories: `test_route_protection.py`, `test_viewer_team_exposure.py`, `test_session_binding_inventory.py`, `test_read_snapshot_inventory.py` and `test_cursor_keys.py`.

## Acceptance tests (06)

- Acceptance tests: AT-04, AT-06 (team board), AT-11 (team board), AT-16 and AT-41 (team board part).
- The API tests are the evidence at API level. The screen evidence of AT-04 and AT-06 comes with I3-02.

| AT | Part | Level | Test |
|---|---|---|---|
| AT-04 | Each team board holds only its own tasks plus its operational tasks. The project board shows both teams | API | `test_at04_team_board_membership` |
| AT-06 | The team board uses To Do, In Progress, Blocked and Done | API | `test_at06_empty_team_board_shape`, `test_at06_each_state_in_its_column` |
| AT-11 | One task with three assignees counts once on the project board and once on the team board | API | `test_at11_shared_task_counted_once` |
| AT-16 | A restricted project task is absent from the team board cards, totals, choices and pages of an ungranted member. Assignment does not grant access | API | `test_at16_restricted_task_absent`, `test_at16_restricted_task_absent_from_paging`, `test_hidden_card_gives_no_conflict`, `test_restricted_project_same_as_unknown` |
| AT-41 | Team boards are denied to a viewer, also with any cursor or filter input | API | `test_at41_viewer_gets_missing_record`, `test_denied_reader_gets_404_before_input_checks`, `test_viewer_team_exposure.py::test_viewer_route_walk` |

## Acceptance criteria coverage

- AC1: `test_at06_empty_team_board_shape`, `test_at06_each_state_in_its_column`, `test_team_board_list` (6 users), `test_needs_session` (5 routes), `test_bad_path` (2 paths).
- AC2: `test_at04_team_board_membership`, `test_assignment_does_not_place_a_card`.
- AC3: `test_denied_reader_gets_404_before_input_checks` (4 denied readers, 4 reads, 12 to 15 invalid inputs each), `test_allowed_reader_gets_input_errors`, `test_at41_viewer_gets_missing_record` (2 viewers, 4 reads), `test_nonmember_gets_missing_record` (2 users, 4 reads), `test_retired_team`, `test_administrator_opens_any_board`, `test_at16_restricted_task_absent`, `test_at16_restricted_task_absent_from_paging`.
- AC4: `test_unarchived_only`, `test_at11_shared_task_counted_once`, `test_team_rank_order`, `test_rank_tie_by_id`.
- AC5: `test_cards_name_project_or_operational`.
- AC6: `test_done_window`, `test_sort_options`, `test_state_entered_at_sort_across_pages` (2 directions).
- AC7: `test_project_filter_excludes_operational`, `test_origin_filter` (4 cases), `test_fields_combine_with_and`, `test_text_and_assignment`, `test_restricted_project_same_as_unknown`, `test_readable_project_without_cards`, `test_project_value_limit`, `test_filter_bounds` (3 cases).
- AC8: `test_people_choices`, `test_people_cursor_bound_to_team`.
- AC9: `test_each_matching_card_once` (4 sorts, 3 filters), `test_cursor_bound_to_filter` (9 cases), `test_same_filter_other_spelling`, `test_cursor_bound_to_board`, `test_board_kind_bound_in_cursor`, `test_card_enters_loaded_range`, `test_total_changes`, `test_reorder_changes_loaded_range` (2 cases, fixed total), `test_reorder_after_loaded_range_pages`, `test_hidden_card_gives_no_conflict`, `test_column_reload`, `test_team_filter_digest_differs`.
- AC10: the project board tests, unchanged: `test_board_api.py`, `test_board_filters_api.py`, `test_board_filter_paging_api.py`, `test_board_paging_api.py`, `test_board_sort_api.py`, `test_sealed_cursor.py` and `test_demo_slice.py`. Also `test_project_board_digest_unchanged`.
- AC11: `tests/test_workflow_docs.py::test_readme_team_board_api` and the route inventories.

The new tests are in `api/tests/test_team_board_api.py` and `api/tests/test_team_board_filters_api.py`. The helpers are in `api/tests/team_board_support.py`.

## Edge cases

- From spec:
  - Two members with different project access see different totals: `test_at16_restricted_task_absent`.
  - A member of a retired team gets `404`: `test_retired_team`.
  - An administrator without membership reads every task: `test_administrator_opens_any_board`.
  - A project filter with no task on this board: `test_readable_project_without_cards`.
  - A project filter with `origin=operational`: `test_fields_combine_with_and`.
  - An archived project: `test_unarchived_only`.
  - A people cursor of another team: `test_people_cursor_bound_to_team`.
- Additional adversarial cases:
  - A crafted `project` value that names a restricted project gives the same status, body and headers as an unknown project. A readable value narrows the result: `test_restricted_project_same_as_unknown`.
  - Hidden tasks that enter the column before and after the loaded range give no `409`, so the column change check reveals no hidden work: `test_hidden_card_gives_no_conflict`.
  - A viewer gets the same body and headers for the board of a real team and of a missing team: `test_at41_viewer_gets_missing_record`.
  - A project board cursor does not open on a team board, and the reverse, also with the same scope ID: `test_cursor_bound_to_board`, `test_board_kind_bound_in_cursor`.
  - A Contributor who can read a project task of another team still gets `404` on that team board: `test_nonmember_gets_missing_record`.
  - Round 2: a denied reader sends a malformed cursor, a valid cursor of another board or an invalid query parameter. The answer is the same `404` body and headers as without the input: `test_denied_reader_gets_404_before_input_checks`.
  - Round 2: the same inputs give `400` or `422` to a member. So the test above proves the order, not a missing check: `test_allowed_reader_gets_input_errors`.
  - Round 2: a reorder with the column total held fixed gives `409` when the loaded range changes: `test_reorder_changes_loaded_range`.
  - Round 2: the anchor person of a people cursor is eligible on both teams. The cursor opens on its own team and gives `400` on the other: `test_people_cursor_bound_to_team`.

## Notes

- Flaky risks: none known. The tests write task rows directly with fixed ranks, so the order does not depend on the clock.
- Mutation check (round 2): without the entry dependency on the board route, `test_denied_reader_gets_404_before_input_checks` fails for all four denied readers.
- Determinism considerations: `uuid.uuid7()` is monotonic in one process, so a later task has a larger ID in the rank tie tests. The Done window tests use ages far from the 30-day edge.
