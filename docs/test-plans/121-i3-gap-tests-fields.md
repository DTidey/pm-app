# Test Plan: i3-gap-tests-fields

Path: `docs/test-plans/121-i3-gap-tests-fields.md`

## What changed
- New tests for the 21 group B Gap cases of the Increment 3 acceptance run (`docs/reviews/increment-3-acceptance.md`, section 8). No application code changes.
- pytest (PostgreSQL 17 in testcontainers):
  - `api/tests/test_i3_gap_field_values.py`: field values, definitions, activity and audit. Fixture ACC.
  - `api/tests/test_i3_gap_field_job.py`: the CF-10 job. Fixture WORKER.
  - `api/tests/test_i3_gap_due_dates.py`: due date, priority and labels. Fixture I3DATA.
- Result: every case has a test, and every test passes. No test is an expected failure.

## Acceptance tests (06)
- Acceptance tests: AT-55, AT-57, AT-58, AT-59, AT-60, AT-61 and AT-99, only the cases in the table.

| Case | Level | Test | Result |
|---|---|---|---|
| AT-55.23 | pytest | `api/tests/test_i3_gap_field_values.py::test_at55_23_number_below_lower_limit_refused` | Pass |
| AT-55.35 | pytest | `api/tests/test_i3_gap_field_values.py::test_at55_35_html_text_stored_unchanged` | Pass |
| AT-57.10 | pytest | `api/tests/test_i3_gap_field_values.py::test_at57_10_restore_shows_same_value_on_task` | Pass |
| AT-58.7 | pytest | `api/tests/test_i3_gap_field_values.py::test_at58_7_option_rename_shows_new_label_everywhere` | Pass |
| AT-58.8 | pytest | `api/tests/test_i3_gap_field_values.py::test_at58_8_option_rename_keeps_stored_values` | Pass |
| AT-58.12 | pytest | `api/tests/test_i3_gap_field_job.py::test_at58_12_late_worker_after_purge_applies_mapping` | Pass |
| AT-58.13 | pytest | `api/tests/test_i3_gap_field_job.py::test_at58_13_failed_job_after_some_tasks_keeps_old_values` | Pass |
| AT-58.14 | pytest | `api/tests/test_i3_gap_field_job.py::test_at58_14_read_during_open_job_is_all_old_or_all_new` | Pass |
| AT-59.5 | pytest | `api/tests/test_i3_gap_field_values.py::test_at59_5_retired_project_fields_do_not_count` | Pass |
| AT-59.7 | pytest | `api/tests/test_i3_gap_field_values.py::test_at59_7_project_restore_at_limit_refused` | Pass |
| AT-60.4 | pytest | `api/tests/test_i3_gap_field_values.py::test_at60_4_long_text_edit_holds_no_old_text` | Pass |
| AT-60.16 | pytest | `api/tests/test_i3_gap_field_values.py::test_at60_16_17_18_owner_project_field_changes_audited` | Pass |
| AT-60.17 | pytest | `api/tests/test_i3_gap_field_values.py::test_at60_16_17_18_owner_project_field_changes_audited` | Pass |
| AT-60.18 | pytest | `api/tests/test_i3_gap_field_values.py::test_at60_16_17_18_owner_project_field_changes_audited` | Pass |
| AT-60.20 | pytest | `api/tests/test_i3_gap_field_job.py::test_at60_20_type_conversion_audited` (text, number, date) | Pass |
| AT-61.22 | pytest | `api/tests/test_i3_gap_field_values.py::test_at61_22_promoted_field_shows_value_in_detail` | Pass |
| AT-99.15 | pytest | `api/tests/test_i3_gap_due_dates.py::test_at99_15_at99_16_passed_due_dates_create_no_reminder` | Pass |
| AT-99.16 | pytest | `api/tests/test_i3_gap_due_dates.py::test_at99_15_at99_16_passed_due_dates_create_no_reminder` | Pass |
| AT-99.17 | pytest | `api/tests/test_i3_gap_field_values.py::test_at99_17_priority_change_notifies_nobody` | Pass |
| AT-99.18 | pytest | `api/tests/test_i3_gap_field_values.py::test_at99_18_labels_change_notifies_nobody` | Pass |
| AT-99.19 | pytest | `api/tests/test_i3_gap_due_dates.py::test_at99_19_values_only_as_custom_fields` | Pass |

## Acceptance criteria coverage
- AC1: `test_at55_23_number_below_lower_limit_refused` and `test_at55_35_html_text_stored_unchanged`.
- AC2: `test_at57_10_restore_shows_same_value_on_task`.
- AC3: `test_at58_7_option_rename_shows_new_label_everywhere` and `test_at58_8_option_rename_keeps_stored_values`.
- AC4: the three AT-58 tests in `test_i3_gap_field_job.py`.
- AC5: `test_at59_5_retired_project_fields_do_not_count` and `test_at59_7_project_restore_at_limit_refused`.
- AC6: `test_at60_4_long_text_edit_holds_no_old_text`, `test_at60_16_17_18_owner_project_field_changes_audited` and `test_at60_20_type_conversion_audited`.
- AC7: `test_at61_22_promoted_field_shows_value_in_detail`.
- AC8: the two tests in `test_i3_gap_due_dates.py`, `test_at99_17_priority_change_notifies_nobody` and `test_at99_18_labels_change_notifies_nobody`.
- AC9: `git diff --stat origin/main` lists the three test files and documents only.

## Edge cases
- From spec:
  - AT-58.13: each run changes two of four tasks inside its transaction, then fails. The hook records the count inside each run.
  - AT-58.14: a reader polls the four values in one statement through the whole job.
  - AT-59.7: a retired field of another project restores at the limit of Intranet refresh.
  - AT-99.15, AT-99.16: every due date of the fixture is in the past when the test reads.
- Adversarial cases (beyond the spec edge cases):
  - AT-55.23: the server refuses -1e16 as a JSON float. The create path refuses the value and writes no task. The control stores -10^15 itself.
  - AT-55.35: a long text value with the same HTML is stored unchanged, and the activity entry holds the same text.
  - AT-58.8: a multi-select option rename keeps the stored list, and neither rename raises a task revision or writes a value entry.
  - AT-59.7: once one active field retires, the same restore passes.
  - AT-60.20: the audit entry is absent while the change waits for the worker, so it comes with the job.
  - AT-99.19: no top-level key of the task detail, the board card or the team card names a due date, a priority or labels. This check does not use the shared key sets.

## Positive controls
- AT-57.10: while the field is retired, the task read does not show it, and the stored value stays.
- AT-58.7: the board filter by the renamed option still finds the card.
- AT-58.12: the purge deleted the other old outbox rows, so it ran under the 24-hour rule.
- AT-58.13: the hook saw two changed tasks inside each of the three runs.
- AT-58.14: the poller saw both the old values and the new values.
- AT-59.5: the 31st active project custom field is refused.
- AT-61.22: before the promotion, the detail shows the field as a project custom field with the same value.
- AT-99.17, AT-99.18: the assignment itself writes one notification.

## Robustness
- AT-58.14: a `finally` block releases the held job and stops the poller. So a failed assertion inside the hold cannot block the teardown.
- AT-99.15, AT-99.16: the control of the two periodic jobs ran 20 times alone. The PR draft gives the result.

## Commands run
- `UV_NO_SYNC=1 PYTHONPATH=$PWD/api/src uv run --no-sync pytest api/tests/test_i3_gap_field_values.py api/tests/test_i3_gap_field_job.py api/tests/test_i3_gap_due_dates.py`
- `make lint`, `make test`, `make security`, `make changelog-check` and `flock /dev/shm/pm-e2e.lock make e2e-dev`. The PR draft gives each result.
