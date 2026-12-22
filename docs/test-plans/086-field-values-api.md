# Test Plan: field-values-api

**Spec:** `docs/specs/086-field-values-api.md`

## What changed

- Custom field values on tasks for eight types, in the task update and the task create.
- The task detail fields, two activity actions, the CF-17 removal with its audit, and the client purge after a move.

## Acceptance tests (06)

| AT | Part in this packet | Tests |
|---|---|---|
| AT-37 (P) | Field value boundaries, no silent truncation | `test_at55_value_at_limit_stored`, `test_at37_value_refused_without_truncation` |
| AT-55 | Tasks: values of each type | `test_at55_value_at_limit_stored`, `test_cf03_select_values`, `test_dec52_11_create_with_values` |
| AT-56 | Tasks and display, the named KX-06 check | `test_at56_create_with_kx06_inputs_only`, `test_at56_detail_fields_in_order` |
| AT-60 | Values (retired field entries) | `test_at60_retired_field_entry_without_values` |
| AT-73 | Value edit authority | `test_at73_value_edit_authority` |
| AT-75 | Key of another project | `test_at75_key_of_another_project` |
| AT-79 | Task, values and activity | `test_at79_value_activity`, `test_value_entry_records_key_scope` |
| AT-82 | Audit of removed values, move and promotion | `test_at123_move_removes_source_values`, `test_at82_move_promote_move_back` |
| AT-99 | No notifications | `test_at99_value_change_notifies_nobody` |
| AT-123 | Move, preview, activity, audit, refused combined `PATCH`, promotion after the move | `test_at123_*`, `test_cf17_*`, `test_at82_move_promote_move_back`, `web/src/FieldPurge.test.tsx` |

## Acceptance criteria coverage

| AC | Tests |
|---|---|
| AC1 | `test_at55_value_at_limit_stored`, `test_at37_value_refused_without_truncation`, `test_cf03_select_values`, `test_person_values_not_available` |
| AC2 | `test_equal_value_writes_nothing`, `test_set_and_clear_in_one_patch`, `test_value_edit_live_events`, `test_d05_value_edit_raises_revisions`, `test_named_keys_only_and_null_clears`, `test_at75_key_of_another_project`, `test_ac25_unknown_retired_and_other_project_keys`, `test_ac25_one_invalid_value_rejects_all`, `test_at73_value_edit_authority`, `test_at99_value_change_notifies_nobody` |
| AC3 | `test_at56_create_with_kx06_inputs_only`, `test_dec52_11_create_with_values`, `test_at56_detail_fields_in_order`, `test_ac25_every_task_reader_reads_values` |
| AC4 | `test_activity_option_labels_and_removed_option`, `test_at79_value_activity`, `test_at60_retired_field_entry_without_values`, `test_value_entry_records_key_scope` |
| AC5 | `test_value_edit`, `test_value_create`, `test_combined_link_locks_no_definition`, `test_every_lock_site_is_listed`, `test_every_path_has_tests` |
| AC6 | `test_cf17_move_removes_retired_field_value`, `test_at123_move_removes_source_values`, `test_at123_removal_activity_without_values`, `test_cf17_move_to_operational_removes`, `test_cf17_preview_names_removed_fields`, `test_move_log_lines_hold_no_removed_value`, `test_definition_audit_log_without_labels` |
| AC7 | `test_at123_combined_patch_refused`, `test_at82_move_promote_move_back`, `test_ac25_move_back_hides_cleared_value_entries` |
| AC8 | `web/src/FieldPurge.test.tsx`: the move in two tabs, a late answer, a reconnect, foreign messages, the helpers, and a write answer after a purge |

## Adversarial cases (beyond the spec edge cases)

- A body key in upper case, a key with SQL text, 81 keys, an empty object and a null `custom_values`: `422` from the body schema, nothing written (`test_body_schema_refuses`).
- A URL with `javascript:`, a number sent as a string or a boolean, a checkbox sent as `1`: refused (`test_at37_value_refused_without_truncation`).
- An option ID of another field in a multi-select: refused (`test_cf03_select_values`).
- A valid title change with one invalid value: the title does not change (`test_ac25_one_invalid_value_rejects_all`).
- A value cleared before a move, then a move back: the old entries stay hidden (`test_ac25_move_back_hides_cleared_value_entries`).
- A purge message of another view, of another task or with a 65-character task ID: no purge (`a detail frame and foreign messages do not purge`).

## Playwright

- The task page shows no field value before I3-15. The move purge Playwright case therefore goes to I3-15.

## Commands

```bash
UV_NO_SYNC=1 uv run --no-sync pytest api/tests/test_field_values_api.py api/tests/test_field_values_move.py api/tests/test_lock_order_values.py api/tests/test_lock_inventory.py -q
npm --prefix web test -- src/FieldPurge.test.tsx
make lint
make test
make security
```

## Value rules by type (round 2)

| Type | Accepted form | Refusals | Tests |
|---|---|---|---|
| text | string of 1 to 500 characters | 501 characters, empty, a number | `test_at55_value_at_limit_stored`, `test_at37_value_refused_without_truncation` |
| long text | string of 1 to 10,000 characters | 10,001 characters | the same two tests |
| URL | `http` or `https`, a host name, at most 2,000 characters | 2,001 characters, `ftp`, `javascript:`, `https://`, `https://@`, a space, a tab, DEL, U+0085 | the same two tests |
| number | within plus or minus 10^15, at most 6 decimal places | 10^15 + 1, 7 decimal places, a string, a boolean | the same two tests |
| date | exactly `YYYY-MM-DD` | 30 February, `27-02-01`, a time, `2027-W05-1`, `20270105`, `2027-1-05` | the same two tests |
| single-select | one option ID of the field | an unknown ID, a list | `test_at37_value_refused_without_truncation`, `test_cf03_select_values` |
| multi-select | distinct option IDs of the field | an empty list, a string, a duplicate, an option of another field | the same two tests |
| checkbox | `true` or `false` | `"true"`, `1` | `test_at37_value_refused_without_truncation` |
| person | none until I3-13 | every value | `test_person_values_not_available` |

## Activity display and actions (round 2)

| Branch | Test |
|---|---|
| A select value shows the option label | `test_at79_value_activity` |
| A multi-select value shows a list of labels | `test_activity_option_labels_and_removed_option` |
| An option that left the settings shows "(removed option)" | `test_activity_option_labels_and_removed_option` |
| Another type shows the stored value | `test_set_and_clear_in_one_patch` |
| An empty side shows null | `test_set_and_clear_in_one_patch` |
| Long text shows no values | `test_at79_value_activity` |
| A retired field shows no values | `test_at60_retired_field_entry_without_values` |
| `task.custom_values_changed`, one entry for each scope | `test_value_entry_records_key_scope`, `test_dec52_11_create_with_values` |
| `task.custom_values_removed` | `test_at123_removal_activity_without_values` |
