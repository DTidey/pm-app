# Test Plan: field-filters-sort-api

**Spec:** `docs/specs/097-field-filters-sort-api.md`

## What changed

- Custom field filters `cf.<key>`, `cf.<key>.from` and `cf.<key>.to` on both board kinds and their column pages.
- Sort by a custom field, `sort=cf.<key>`, with empty values last and a keyset cursor with an explicit empty group.
- `field_notice` on the board answers for ignored fields, with the manual order for an ignored sort.
- The 422 refusal of custom field parameters on My tasks and search.

## Acceptance tests (06)

| AT | Part in this packet | Tests |
|---|---|---|
| AT-57 | Board filter part: a retired field leaves the board filters and the sort, values stay, a restore brings the filter back | `test_at57_retired_field_is_ignored`, `test_at57_retired_sort_falls_back`, `test_at57_notice_on_every_read` |
| AT-61 | Board filters: the six filterable types, no text, long text or URL, project fields on project boards only, counts before pagination. Search: no custom field text. Promoted field in board filters | `test_at61_option_filters_on_both_boards`, `test_at61_ranges_are_inclusive`, `test_at61_text_types_refused`, `test_at61_counts_before_pagination`, `test_at61_search_ignores_custom_values`, `test_at61_promoted_field_in_board_filters`, `test_at72_project_field_scope`, `test_at61_filter_rules_on_every_read`, `test_refusals_on_every_read` |
| AT-72 | Filter choices and team board part: a restricted project field gives the answer of an unknown key, with no label or option | `test_at72_project_field_scope`, `test_at72_restricted_project_field_is_unknown`, `test_at72_project_field_on_every_read` |
| AT-97 | Custom field sorts for each sortable type in both directions, the person sort by the first display name, empty values last, paging with no card missing or repeated, team board options, My tasks and search refusals | `test_at97_text_and_url_sorts`, `test_at97_number_and_date_sorts`, `test_at97_date_sort`, `test_at97_checkbox_sort`, `test_at97_person_sort_first_name`, `test_at97_team_board_offers_organisation_fields_only`, `test_at97_my_tasks_and_search_refuse_fields` |
| AT-99 | Filter and sort part: filter by "Due date", "Priority" and "Labels" together, sort by due date and priority, no multi-select sort. Flags wait for Increment 5 | `test_at99_due_date_priority_and_labels`, `test_at99_single_select_option_order`, `test_at97_date_sort`, `test_at99_unsortable_types_refused` |
| AT-123 | Board filter part: a moved task holds no source value, so no board filter finds it by that value | `test_at123_moved_task_leaves_filters` |

## Acceptance criteria coverage

| AC | Tests |
|---|---|
| AC1 | `test_at61_option_filters_on_both_boards`, `test_at61_ranges_are_inclusive`, `test_at99_due_date_priority_and_labels`, `test_at61_text_types_refused`, `test_at61_filter_rules_on_every_read`, `test_refusals_on_every_read`, `test_person_filter_on_every_read`, `test_wrong_stored_form_matches_no_filter` |
| AC2 | `test_at61_counts_before_pagination`, `test_equivalent_filters_share_a_cursor`, `test_digest_covers_field_filters`, `test_cursor_binds_fields_on_each_board`, `test_zero_bounds_share_a_cursor`, `test_bad_cursor_before_field_refusal` |
| AC3 | `test_decision13_eleventh_filter_refused`, `test_refusals_on_every_read` |
| AC4 | `test_at72_project_field_scope`, `test_at72_restricted_project_field_is_unknown`, `test_at57_retired_field_is_ignored`, `test_at61_promoted_field_in_board_filters`, `test_at123_moved_task_leaves_filters`, `test_at57_notice_on_every_read`, `test_at72_project_field_on_every_read` |
| AC5 | `test_at97_my_tasks_and_search_refuse_fields`, `test_at61_search_ignores_custom_values` |
| AC6 | `test_at97_text_and_url_sorts`, `test_at97_number_and_date_sorts`, `test_at97_date_sort`, `test_at97_checkbox_sort`, `test_at99_single_select_option_order`, `test_at97_person_sort_first_name`, `test_at99_unsortable_types_refused`, `test_wrong_stored_form_sorts_as_empty`, `test_person_sort_unnamed_people_are_empty` |
| AC7 | `test_at97_team_board_offers_organisation_fields_only`, `test_at57_retired_sort_falls_back`, `test_cursor_binds_field_sort`, `test_board_field_sort_cursor_fits`, `test_at57_notice_on_every_read`, `test_cursor_binds_fields_on_each_board` |
| AC8 | `test_viewer_gets_entry_answer_first` |

The filter tests are in `api/tests/test_board_field_filters_api.py`. The tests that run on the four reads are in `api/tests/test_board_field_reads_api.py`. The four reads are the project board, its column page, the team board and its column page. The sort tests are in `api/tests/test_board_field_sort_api.py`. `test_board_field_sort_cursor_fits` is in `api/tests/test_cursor_keys.py`.

## Adversarial cases (beyond the spec edge cases)

- An ID that names no user and an upper-case user ID in a person filter: no match and a match, never a refusal (`test_person_filter_on_every_read`).
- Eleven unknown keys: refused, so the limit does not depend on the fields (`test_decision13_eleventh_filter_refused`).
- An option of another field, a `NaN` bound, a 7-decimal bound, `2026-02-30`, a repeated bound and an unknown suffix (`test_refusals_on_every_read`).
- A cursor of a custom field sort used with another field, another direction, a standard sort and no sort (`test_cursor_binds_field_sort`).
- A 20-person value and a suspended person in the person sort (`test_at97_person_sort_first_name`).
- Malformed sorts, for example `cf.`, `cf.f_ABCDEF` and `cf.f_aaaaaa.from` (`test_malformed_sort_refused`).
- A stored value of another JSON type or form for each sortable type, written in the database: empty for every sort and filter, never a 500 (`test_wrong_stored_form_sorts_as_empty`, `test_wrong_stored_form_matches_no_filter`).
- A person value with elements that are not user ID strings: `"not-a-uuid"`, a number, an object and `null` (`test_wrong_stored_form_sorts_as_empty`).
- A token that does not open together with a refused field value: 400 on both column pages (`test_bad_cursor_before_field_refusal`).
- A field that retires during paging: the old cursor gets 400 (`test_cursor_binds_fields_on_each_board`).
- `assignment=needs_active` of packet 096 with a custom field filter and a custom field sort, on the four reads (`test_needs_active_with_custom_fields`).
- The SQL date and user-ID forms accept and refuse the same strings as the forms of `values.py`, in PostgreSQL itself (`test_sql_forms_match_value_forms` in `api/tests/test_board_field_forms.py`).

## Inventories

- No new route, so the read snapshot, session binding and viewer exposure inventories do not change.
- The pinned answer keys in `api/tests/task_support.py`, `api/tests/team_board_support.py` and `api/tests/test_demo_slice.py` hold `field_notice`.
- `api/tests/test_cursor_keys.py` holds the sealed board cursor with a custom field sort.
- `QUERY_STRINGS` in `api/tests/test_storable_text.py` lists `sort`. `test_at97_1_sort_options_listed` checks the `sort` pattern.
- `test_bad_cursor_order_kept` and `test_suspended_in_window_bad_cursor` keep the 401, 400 and 404 order.

## Commands

- `make lint`, `make test`, `make security`, `make changelog-check`, `make e2e-dev`.
