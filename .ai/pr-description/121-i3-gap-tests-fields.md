## Summary
- Packet 121 is part B of the Increment 3 gap tests. It closes group B of `docs/reviews/increment-3-acceptance.md`, section 8: field values, the CF-10 job and the audit. David approved the packet on 2026-12-25.
- Spec: `docs/specs/121-i3-gap-tests-fields.md`. Test plan: `docs/test-plans/121-i3-gap-tests-fields.md`.
- Result for the 21 cases: 21 pass. No test is an expected failure. No case is a deferral candidate.
- The packet changes no application code, migration, dependency, requirement or decision.

## Changes
- `api/tests/test_i3_gap_field_values.py` (new, fixture ACC): AT-55.23, AT-55.35, AT-57.10, AT-58.7, AT-58.8, AT-59.5, AT-59.7, AT-60.4, AT-60.16 to AT-60.18, AT-61.22, AT-99.17 and AT-99.18.
- `api/tests/test_i3_gap_field_job.py` (new, fixture WORKER): AT-58.12, AT-58.13, AT-58.14 and AT-60.20. The relay step and a Procrastinate worker run the job in the test process. The fault hooks replace `_update_values` of `pm.modules.fields.apply` for one test, as the packet 110 tests do.
- `api/tests/test_i3_gap_due_dates.py` (new, fixture I3DATA): AT-99.15, AT-99.16 and AT-99.19. The seed reference time is 40 days ago, so every fixture due date is in the past.
- Spec, test plan, this PR draft, `docs/changelog/unreleased/121-i3-gap-tests-fields.md` and `log/121-i3-gap-tests-fields.md`.
- Review round 2 (review of `e12ff13`, amended into the same commit):
  - AT-99.19: a new check covers the top-level keys of the task detail, the board card and the team card. No key names a due date, a priority or labels. The check does not depend on the shared key sets.
  - AT-99.15 and AT-99.16: the control of the two periodic jobs ran 20 times alone. The Checks section gives the result.
  - AT-58.14: the test body is in `try`/`finally`. The `finally` releases the held job, stops the poller and waits for both. An injected failed assertion inside the hold now ends the test in 5 seconds, with a clean teardown.
  - AT-58.13: its hook raises at once and never waits, so it needs no release.
  - Documents: shorter sentences in the Checks section, and present simple in place of the perfect tense.

## Tests

| Case | Test (file::test) | Result |
|---|---|---|
| AT-55.23 | `api/tests/test_i3_gap_field_values.py::test_at55_23_number_below_lower_limit_refused` | Pass |
| AT-55.35 | `api/tests/test_i3_gap_field_values.py::test_at55_35_html_text_stored_unchanged` | Pass |
| AT-57.10 | `api/tests/test_i3_gap_field_values.py::test_at57_10_restore_shows_same_value_on_task` | Pass |
| AT-58.7 | `api/tests/test_i3_gap_field_values.py::test_at58_7_option_rename_shows_new_label_everywhere` | Pass |
| AT-58.8 | `api/tests/test_i3_gap_field_values.py::test_at58_8_option_rename_keeps_stored_values` | Pass |
| AT-58.12 | `api/tests/test_i3_gap_field_job.py::test_at58_12_late_worker_after_purge_applies_mapping` | Pass |
| AT-58.13 | `api/tests/test_i3_gap_field_job.py::test_at58_13_failed_job_after_some_tasks_keeps_old_values` | Pass |
| AT-58.14 | `api/tests/test_i3_gap_field_job.py::test_at58_14_read_during_open_job_is_all_old_or_all_new` | Pass |
| AT-59.5 | `api/tests/test_i3_gap_field_values.py::test_at59_5_retired_project_fields_do_not_count` | Pass |
| AT-59.7 | `api/tests/test_i3_gap_field_values.py::test_at59_7_project_restore_at_limit_refused` | Pass |
| AT-60.4 | `api/tests/test_i3_gap_field_values.py::test_at60_4_long_text_edit_holds_no_old_text` | Pass |
| AT-60.16 | `api/tests/test_i3_gap_field_values.py::test_at60_16_17_18_owner_project_field_changes_audited` | Pass |
| AT-60.17 | `api/tests/test_i3_gap_field_values.py::test_at60_16_17_18_owner_project_field_changes_audited` | Pass |
| AT-60.18 | `api/tests/test_i3_gap_field_values.py::test_at60_16_17_18_owner_project_field_changes_audited` | Pass |
| AT-60.20 | `api/tests/test_i3_gap_field_job.py::test_at60_20_type_conversion_audited` (text, number, date) | Pass |
| AT-61.22 | `api/tests/test_i3_gap_field_values.py::test_at61_22_promoted_field_shows_value_in_detail` | Pass |
| AT-99.15 | `api/tests/test_i3_gap_due_dates.py::test_at99_15_at99_16_passed_due_dates_create_no_reminder` | Pass |
| AT-99.16 | `api/tests/test_i3_gap_due_dates.py::test_at99_15_at99_16_passed_due_dates_create_no_reminder` | Pass |
| AT-99.17 | `api/tests/test_i3_gap_field_values.py::test_at99_17_priority_change_notifies_nobody` | Pass |
| AT-99.18 | `api/tests/test_i3_gap_field_values.py::test_at99_18_labels_change_notifies_nobody` | Pass |
| AT-99.19 | `api/tests/test_i3_gap_due_dates.py::test_at99_19_values_only_as_custom_fields` | Pass |

## Items for the approver
- No test shows built behaviour that differs from its case. No case needs a feature of a later increment.
- No DEC records the approval of the Increment 3 gap test packets. DEC-50.7 covers the Increment 2 packets only. The brief of this packet records the approval of David on 2026-12-25.
- Readings to confirm:
  - AT-58.13: the job changes every value with one `UPDATE`. The fault hook calls the real update with two of four tasks, then raises inside the same transaction. Each of the 3 runs of the budget does this, and the hook counts 2 changed tasks inside each run.
  - AT-58.14: the read during the open transaction is a SQL read of the four tasks and the task read of each task. The task read names the `running` change state of packet 117.
  - AT-99.15, AT-99.16: "after the dates pass" is a seed reference time 40 days ago. The worker step runs the two periodic jobs of every minute. The nightly clean-up is not due.
  - AT-99.16: the assignments are fixture rows, so no assignment notification refers to the tasks. AT-99.17 and AT-99.18 assign through the API, and the assignment notification is their positive control.
  - AT-99.19: the test reads the API answers of the task detail and the boards. Their exact key sets prove that main has no built-in due date, priority or labels. The web screens read these answers.

## Not in this PR (Follow-ups)
- A docs packet records the new results in the run record. The catalogue stays unchanged (spec 115).
- The cases of groups A, C, D and E.

## Spec
- Spec: `docs/specs/121-i3-gap-tests-fields.md`
- Test plan: `docs/test-plans/121-i3-gap-tests-fields.md`
- PR draft path: `.ai/pr-description/121-i3-gap-tests-fields.md`

## Checks
- [x] AC1: (AT-55.23, AT-55.35) -10^15 - 1 is refused on an update and a create. HTML text is stored and read back unchanged.
- [x] AC2: (AT-57.10) The task read after a restore shows the same value.
- [x] AC3: (AT-58.7, AT-58.8) An option rename shows the new label on the task read, both boards, the filter and the activity. The stored values do not change.
- [x] AC4: (AT-58.12, AT-58.13, AT-58.14) The job applies the mapping after a purge and a late worker start. A failed job leaves every old value. A read during the job sees all old or all new values.
- [x] AC5: (AT-59.5, AT-59.7) Retired project custom fields do not count. A restore at 30 active fields is refused.
- [x] AC6: (AT-60.4, AT-60.16, AT-60.17, AT-60.18, AT-60.20) No old long text in the activity. The audit entries of the owner's changes and of a conversion.
- [x] AC7: (AT-61.22) The task detail shows a promoted field with its value.
- [x] AC8: (AT-99.15 to AT-99.19) No reminder and no notification. The values show only as custom fields.
- [x] AC9: No application code change. No expected failure is needed.
- [x] Security review: tests only, no meaningful security impact.
- All checks ran with `UV_NO_SYNC=1` and `PYTHONPATH` on the worktree.
- Round 2 (review fixes). Only the three test files and the documents change in this round.
  - The three new test files alone: 20 passed (12, 6 and 2), in two runs.
  - `make lint`: ruff, ruff format, mypy (507 files), import-linter (4 contracts kept), tsc and ESLint pass.
  - AT-99.15 and AT-99.16 test alone, 20 runs in a shell loop: 20 of 20 passed, by the exit code of each run. The control stays as it is.
  - `make changelog-check` on the final round 2 commit: 56 fragment files and the Unreleased section pass.
  - `.github/scripts/validate_pr.py` on the final round 2 commit, with a fake event (base `origin/main`, head `HEAD`): "PR validation passed."
  - `make test`, `make security` and `make e2e-dev` did not run again. The round 1 results below stand for them.
- Round 1, on `e12ff13`:
  - `make lint`: ruff, ruff format, mypy (507 files), import-linter, tsc and ESLint pass.
  - `make test`: pytest 5384 passed in 30 minutes 3 seconds.
  - `make test`, Vitest: 1551 passed and 1 failed. The failure was `web/scripts/eslint-config.test.mjs` "the normal lint run ignores the fixture and finds no error".
  - That test took 5,874 ms against its 5,000 ms limit under host load. The file passed alone, 6 of 6.
  - Make then stopped. So the web build and the no-eval check ran by hand, and both pass. This packet changes no web file.
  - `make security`: Bandit, pip-audit and npm audit (web and e2e) report no finding.
  - `make changelog-check`: 56 fragment files and the Unreleased section pass.
  - `.github/scripts/validate_pr.py` with a fake event (base `origin/main`, head `e12ff13`): "PR validation passed."
  - `flock /dev/shm/pm-e2e.lock make e2e-dev`, run 1: 141 passed and 1 failed.
  - The failure was the existing `e2e/tests/field-admin.spec.ts` "AT-54, AT-61: the owner creates a project field and an administrator promotes it".
  - In that test, the page `/admin/fields` was still blank at the 20-second timeout.
  - `make e2e-dev`, run 2: 142 passed in 13.6 minutes, "[e2e] PASSED".
  - The cleanup of each run reported that nothing remains. So `make e2e-clean` did not run, because it removes the runs of other packets too.
  - This packet changes no web, e2e or application file.
