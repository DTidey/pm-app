# Packet 121: Increment 3 gap tests, part B

## 2026-12-25: scope and files
- Group B of `docs/reviews/increment-3-acceptance.md`, section 8: 21 cases. Parts A, C and D are separate packets.
- Three new test files, one for each fixture of the catalogue:
  - ACC: `api/tests/test_i3_gap_field_values.py`
  - WORKER: `api/tests/test_i3_gap_field_job.py`
  - I3DATA: `api/tests/test_i3_gap_due_dates.py`.
- No existing test changes, so no existing assertion changes.
- All cases are API or database cases. No case needs a browser, so the packet adds no Vitest or Playwright test.

## 2026-12-25: the failed job of AT-58.13
- The job changes every affected value with one `UPDATE` in `_update_values`. A real failure part way through the tasks is therefore a failure after that statement, inside the same transaction.
- The fault hook calls the real `_update_values` with the first two of four tasks, then raises. So the job changed some tasks before it failed, as the case states.
- The hook counts the changed tasks inside the transaction. The count is 2 in each of the 3 runs, so the test proves that the failure came after the change.
- The worker runs its periodic jobs in the same run. So `reconcile_field_changes` ends the change `failed` with `attempts_exhausted` before the test calls `reconcile()`. That call then finds nothing to do.

## 2026-12-25: the open transaction of AT-58.14
- The hook holds the job transaction open after the value update, as `test_value_writes_wait_bounded_while_job_holds_locks` does. The idle timeout is 60 seconds for this test, so PostgreSQL does not end the held session.
- The task read names the `running` change state (packet 117). So the test also proves the task page state of the case.
- A poller reads the four values in one statement every 10 ms through the whole job. Each read gives one set of values. The test asserts that the only sets are all old and all new.

## 2026-12-25: AT-99 absence cases
- Main has no reminder feature and no built-in due date, priority or labels (catalogue open item 17). The tests check absence, as the cases state.
- "After the dates pass": the seed reference time is 40 days ago. The fixture due dates are 10 days before to 30 days after the reference. So all of them are in the past when the test reads. The test asserts this.
- The relay and the worker then run every due job of main. The test asserts that the two periodic jobs of every minute ran (`reconcile_field_changes`, `retry_stalled_jobs`). The nightly clean-up is not due. The worker writes no event, no job names a task, and no notification refers to a task.
- The AT-99.16 assignments are fixture rows (`assign_rows`). An assignment through the API writes an assignment notification, which refers to the task. The case asks that no notification refers to these tasks, so the test isolates the due dates from the assignment notification.
- AT-99.17 and AT-99.18 assign through the API, as the existing AT-99 test does. The assignment notification is the positive control, and the value changes add no notification.
- AT-99.19 reads the API answers that the task page and the board render. The exact key sets of the task detail and of the cards prove that main has no built-in field. The web screens read these answers.

## 2026-12-25: final checks
- `make test`: the Vitest file `web/scripts/eslint-config.test.mjs` timed out once under host load. It passed alone, 6 of 6. The web build and the no-eval check then ran by hand and passed.
- `make e2e-dev` run 1: the existing `field-admin.spec.ts` promotion test failed with a blank `/admin/fields` page at its 20-second timeout. Run 2 passed every test. This packet changes no web, e2e or application file.
- `make e2e-clean` did not run. The cleanup of each run reported that nothing remains, and `e2e-clean` removes the runs of other packets too.

## 2026-12-25: review round 2
- The review of `e12ff13` returned APPROVE WITH NITS.
- AT-99.19 now also checks the names of the top-level keys. The exact key sets come from shared support modules, so a later packet can change them for another reason.
- AT-58.14: a failed assertion between the hold and the release left the job transaction open and the poller running. The teardown `TRUNCATE` then waited for their locks. A `try`/`finally` now releases both.
- A temporary failed assertion inside the hold proved the fix. The test failed in 5 seconds with a clean teardown. The temporary line is gone.
- AT-99.15 and AT-99.16: packet 104 notes that the first stalled-job run can need a full period. So the control of the two periodic jobs ran 20 times alone to prove that it does not depend on timing.
