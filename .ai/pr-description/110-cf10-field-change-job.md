## Summary

- Spec: `docs/specs/110-cf10-field-change-job.md`
- Test plan: `docs/test-plans/110-cf10-field-change-job.md`
- PR draft: `.ai/pr-description/110-cf10-field-change-job.md`
- Build plan row I3-19 of spec 065 (David, PM-316 A): the CF-10 job, the first job of the ADR-0008 worker.
- An administrator, or the owner of a project field, converts a field type or removes a select option with a mapping.
- The worker applies the change to every stored value in one transaction, with one activity entry for each changed task.
- Attempt ownership, recovery and the budget of 3 runs follow spec 065 section g. One grouped live event updates the boards.
- Round 2: real worker process tests for `SIGSTOP` and a kill on every claim, the held `disclosure_revision` lock, the `not_applicable` refusal, a 2-second lock bound for value writes and a team board screen fix.

## Changes

- `api/src/pm/db/migrations/versions/0015_field_change.py` (new): `field_change`, `uq_field_change_active`, the two event types and the grant. No data row.
- `api/src/pm/modules/fields/`:
  - `models.py`, `enums.py`, `schemas.py`: the table, the states, the conversions, the request bodies and `FieldView.change`
  - `changes.py` (new): the two requests and their admission
  - `apply.py` (new): the claim, the fencing check, `apply_field_change` and the change reads
  - `service.py`: `refuse_when_pending()` in edit, retire, restore and promote. `locked_field()` and `manage()` are public now
  - `reading.py`: each definition answer holds its active or failed change
  - `router.py`: the two `202` routes
  - `task_values.py`: `value_timeouts()`, the 2-second lock bound of a write with custom values
- `api/src/pm/modules/tasks/edit.py`, `service.py`: a task update or create with `custom_values` passes `value_timeouts()` to `run_protected_write()`.
- `api/src/pm/worker/`: `kinds.py` (new, `JobKind` with the `ready` and `created` hooks), `field_change.py` (new: the task, the relay hooks, the reconciliation and the clean-up), `relay.py`, `app.py`, `runner.py`.
- `api/src/pm/live/`:
  - `enums.py` and `outbox.py`: the two event types and their payload rules
  - `fanout.py`: the frames of `field.values_changed`
  - `checks.py` and `set_checks.py`: the round 8 check, paced in `permitted_many()`
  - `team_screen.py` and `registry.py`: one screen result for each `(event, subscription, check)`. Packet 107 kept one for each `(event, subscription)`, so one group decided for every group of a CF-10 event on one team board
- `api/src/pm/policy/write.py`: `Timeouts` gets the idle backstop.
- `api/src/pm/modules/activity/service.py`: `record_task_activities()`, one multi-row insert.
- `api/src/pm/common/problems.py`: `field_type_change_not_allowed` and `field_change_pending`.
- `web/src/`: `fieldsApi.ts`, `fieldLabels.ts`, `FieldTable.tsx` and `styles/index.css`: the change state on the field list.

## Tests

- `api/tests/test_field_change_process.py` (new, 2 tests): real `pm.worker` processes. `SIGSTOP` of an attempt then `SIGCONT`, and `SIGKILL` on every claim. `api/tests/field_change_worker.py` (new) is the launcher.
- `api/tests/test_field_change_api.py` (new, 20 tests): AT-58, AT-60 (mapping), AT-122 (single to multiple), admission, the pending refusal and the authority.
- `api/tests/test_field_change_recovery.py` (new, 22 tests): the claim, the stopped attempt, the obsolete completion, the budget, the reconciliation states, the denial, LIF-03, `not_applicable`, the rollback test, the idle timeout, the held disclosure lock, the bounded value writes and the clean-up.
- `api/tests/test_field_change_live.py` (new, 9 tests): the grouped event, its frames, the round 8 check through `permitted()`, `permitted_many()` and `TeamBoardScreen`, the timeouts and the job lock order.
- `api/tests/test_field_change_migration.py` (new, 5 tests): the grants, the head, the index, the event types, upgrade, downgrade and upgrade.
- `web/src/FieldChangeStatus.test.tsx` (new, 6 tests): the pending, running and failed states.
- Changed: `field_support.py`, `lock_support.py`, `test_lock_inventory.py`, `test_write_inventory.py`, `test_migration_metadata.py`, `test_database.py`, `test_worker_migration.py`, `test_worker_relay.py`, `test_viewer_team_exposure.py`, `test_live_examine_pacing.py`, `test_team_screen_pairs.py`, `test_task_team_access.py` and `tests/test_architecture_names.py`.

## Acceptance criteria

- [x] AC1: Migration `0015` creates `field_change`, `uq_field_change_active`, the defaults of `runs` and `job_attempt`, the two event types and exactly `SELECT, INSERT, UPDATE` for the runtime role. It writes no data row. Upgrade, downgrade and a second upgrade succeed.
- [x] AC2: The two routes answer `202` with the change for an allowed request. They check `field.manage` and LIF-03. They refuse every other type change with `422 field_type_change_not_allowed`. A second active change and an edit, retirement, restoration or promotion of the field get `409 field_change_pending`.
- [x] AC3: The job applies each allowed conversion and each option mapping to every affected task in one transaction. Each changed task gets exactly one activity entry and one revision step. The definition changes, and the change ends `done`. No task holds a removed option.
- [x] AC4: The claim, the fencing check and the re-check of authority and LIF-03 decide which execution acts. A stopped execution that resumes changes nothing and writes no outbox row. A denial marks the change `failed` with no value change.
- [x] AC5: Real worker processes recover as the Design section states after `SIGSTOP` and after a kill on every claim. The reconciliation states, the budget of 3 runs and the idle timeout behave as the Design section states. So do the rollback test, the held `disclosure_revision` lock and the clean-up. A value write waits at most 2 seconds for each lock while a job holds the field.
- [x] AC6: The job writes one `field.values_changed`. Its frames reach a watcher only when the watcher reads the task now and its originating scope. A task that moved from a restricted project carries no earlier change to a watcher of the new project.
- [x] AC7: The job transaction takes its locks in the order of the Design section, with no lock upgrade.
- [x] AC8: The field list shows "Waiting for the worker", "Applying the change" and the failure with its safe reason, and disables the row actions while a change is active.

## Security review

- The routes use `field.manage` and the definition read rule. The job re-checks the requesting actor and the project state in its transaction (AC-28, LIF-03).
- The bodies are strict. The option ID has a fixed pattern. The timeouts pass a duration pattern before `SET LOCAL`.
- Outbox payloads, job arguments, `field_change` rows and log lines hold IDs and codes only. The audit log line holds IDs only.
- A CF-10 frame needs current task access and originating-scope access (AC-27 rules 7 and 14). The team board screen now keeps a result for each frame check, so a restricted group never queues as screened.
- No new secret, role or dependency.

## Items for the approver

- The relay cursor (packet 104 review). Migration `0015` is exactly the spec 065 row and writes no `('jobs', 0)` cursor row. The risk:
  - A request made before the first worker start can lose its `field.change_requested` event to the 24-hour outbox purge.
  - A request made after a rollback to an I3-18 relay can lose its event the same way.
  - The field then stays blocked with `409 field_change_pending`, because its change stays `pending_dispatch`.
  - The options are:
    - the purge keeps `field.change_requested` rows whose `field_change` is still `pending_dispatch`
    - seed the cursor another way, for example at deploy
    - accept the risk.
  - A seed in `0015` made the `fixture-scale` command refuse a fresh database, so this packet does not seed it.
- The run count. The reconciliation adds one run only when the last execution of the ended job did not claim. Spec 065 section g otherwise contradicts its own test "obsolete completion then death of the newer attempt". `log/110-cf10-field-change-job.md` gives the detail.
- A real job runs 3 times. A worker killed on every claim therefore ends `failed` with 3 claims on one job ID, not across two job IDs as spec 065 section g says. `test_sigkill_on_every_claim_ends_failed` shows it with real processes.
- A conversion that keeps the JSON value (text to long text, date to text, single to multiple people) still writes one activity entry and one revision step for each task with a value.

## Not in this PR (Follow-ups)

- Screens to start a conversion or an option removal. The build plan row names the pending state only.
- A "cancel" action for a failed change (spec 065 section j says "retry or cancel"). A new request is the retry.
- A task update without `custom_values`, for example a title edit, of an affected task still waits for the job without a bound. Spec 065 section j names value edits only.
- A CF-10 `Check` can hold up to 50,000 task IDs, while `CHECK_BYTES = 64` counts it as 64 bytes in the queue bound. The I3-20 measurement must size it.
- ARCHITECTURE.md 4.5, 5.1, 6.1 and 7.2: record the built CF-10 job, the `Timeouts` idle setting, the value-write bound and the run count rule.
- The I3-20 measurement of the job lock time and the `EXISTS` check at 50,000 tasks.

## Checks

- `make lint`: passed (ruff, ruff format, mypy, import-linter, tsc, ESLint).
- `make test`: passed: pytest 5,282 passed, Vitest 1,505 passed, the web build and the no-eval check passed. The first full run had 3 failures in `test_restart_race`: its stub of `run_protected_write` lacked the new `timeouts` keyword. The stub is fixed, and the second full run passed.
- `make security`: passed (Bandit, pip-audit, npm audit in web/ and e2e/).
- `make changelog-check`: passed.
- `flock /dev/shm/pm-e2e.lock make e2e-dev`: 141 passed, cleanup reported nothing left.
- `.github/scripts/validate_pr.py`: passed (fake event: base origin/main `b62ef58`, head HEAD).
