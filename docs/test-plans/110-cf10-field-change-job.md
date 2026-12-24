# Test Plan: cf10-field-change-job

**Spec:** `docs/specs/110-cf10-field-change-job.md`

## What changed

- Migration `0015`: the table `field_change`, its partial unique index, the two outbox event types, and the runtime grants.
- Two routes start a CF-10 change: a conversion and an option removal. Other changes of the field wait with `409 field_change_pending`.
- The worker runs `apply_field_change`, the reconciliation every minute and the nightly job clean-up.
- One `field.values_changed` event gives column and task page frames with the round 8 check.
- The field list shows the pending and failed states.

## Acceptance tests (06)

| AT | Part in this packet | Tests |
|---|---|---|
| AT-58 | Whole test, tasks: the four conversions keep the values, other changes are refused, the mapping, one transaction, one event for each record, no removed option after the job | `test_at58_conversions_keep_values` (3 cases), `test_at58_single_to_multi_select`, `test_at58_other_changes_rejected` (8 cases), `test_at58_option_removal_maps_to_target`, `test_multi_select_removal`, `test_option_removal_requests`, `test_adversarial_edit_while_waiting` |
| AT-60 | The mapping part: one activity entry for each changed record, and the definition audit | `test_at58_option_removal_maps_to_target`, `test_at58_conversions_keep_values` |
| AT-120 | The worker job row: a CF-10 job obeys LIF-03 as a direct request does | `test_lif03_archived_project_while_waiting`, `test_authority` |
| AT-122 | Single to multiple people keeps the values. Multiple to single is refused with the new-field message | `test_at122_single_to_multiple_people` |

AT-58 bullet 3 (option rename) is unchanged from packet 084. The renaming route changes no stored value.

## Acceptance criteria coverage

| AC | Tests |
|---|---|
| AC1 | `test_field_change_migration.py` (5 tests), `test_every_model_table_is_expected`, `test_autogenerate_finds_no_difference`, `test_alembic_upgrade_and_downgrade`, `test_worker_migration.py` (now to `0014` explicitly) |
| AC2 | `test_at58_other_changes_rejected`, `test_at122_single_to_multiple_people`, `test_option_removal_requests`, `test_admission_and_pending_refusal`, `test_authority`, `test_adversarial_promotion_refused_while_pending`, `test_every_write_uses_the_helper` |
| AC3 | `test_at58_conversions_keep_values`, `test_at58_single_to_multi_select`, `test_at58_option_removal_maps_to_target`, `test_multi_select_removal`, `test_adversarial_edit_while_waiting` |
| AC4 | `test_sigstop_attempt_then_resume` (real processes), `test_not_applicable_when_definition_changed`, `test_first_claim_and_late_older_claim`, `test_stopped_attempt_resumes_after_newer_attempt`, `test_stopped_attempt_resumes_during_newer_transaction`, `test_denied_when_requester_loses_authority` (2 cases), `test_lif03_archived_project_while_waiting` |
| AC5 | `test_sigkill_on_every_claim_ends_failed` (real processes), `test_job_with_disclosure_lock_held`, `test_value_writes_wait_bounded_while_job_holds_locks`, `test_obsolete_completion_then_newer_death`, `test_three_runs_across_two_job_ids_end_failed`, `test_scheduled_retry_is_not_replaced`, `test_death_before_claim_counts_one_run`, `test_pending_dispatch_not_replaced`, `test_missing_and_cancelled_jobs_fail` (3 cases), `test_stopped_worker_loses_session_within_idle_timeout`, `test_rollback_to_this_image_then_forward`, `test_adversarial_i3_18_relay_passes_over_request`, `test_adversarial_relay_skips_a_failed_row`, `test_clean_up_keeps_active_change_jobs`, `test_relay_passes_over_every_event_type` |
| AC6 | `test_moved_task_through_permitted_many`, `test_moved_task_through_team_board_screen`, `test_team_screen_pairs.py`, `test_one_grouped_event_for_the_job`, `test_frames_of_a_group`, `test_adversarial_group_shape`, `test_moved_task_carries_no_restricted_change`, `test_adversarial_no_board_fallback` |
| AC7 | `test_field_change_job_lock_order`, `test_job_timeouts`, `test_every_lock_site_is_listed`, `test_every_path_has_tests` |
| AC8 | `web/src/FieldChangeStatus.test.tsx` (6 tests) |

## Spec 065 I3-19 tests (generalising check)

The table lists every "New test (I3-19)" line and every "I3-19 tests" sentence of spec 065. "Real process" is a `pm.worker` process that the test starts and signals. "Real lock" is a lock that another transaction holds. "In-process" runs the job functions in the test process.

| Spec 065 sentence | Test | Kind |
|---|---|---|
| Section e (line 663), Open items (line 1041): I3-19 tests the `timeouts` argument with the disclosure lock held | `test_job_with_disclosure_lock_held` | Real lock, in-process job |
| Section g: an attempt stopped with `SIGSTOP` while a second attempt runs, then resumed. One attempt changes values, no outbox row from the obsolete one | `test_sigstop_attempt_then_resume` | Real processes |
| The same, while the newer attempt holds its locks | `test_stopped_attempt_resumes_during_newer_transaction`, `test_stopped_attempt_resumes_after_newer_attempt` | Real lock wait, in-process |
| An obsolete completion, then the death of the newer attempt. The field ends `done` | `test_obsolete_completion_then_newer_death` | In-process |
| A worker killed on every claim ends `failed` after 3 claims across two job IDs | `test_sigkill_on_every_claim_ends_failed` | Real processes. A real job gets 3 executions, so the 3 claims are on one job ID |
| A scheduled retry in `todo` is not replaced | `test_scheduled_retry_is_not_replaced` | In-process |
| The first claim of a new job (`attempts` 0) succeeds | `test_first_claim_and_late_older_claim`, `test_sigkill_on_every_claim_ends_failed` | In-process, real processes |
| A death before the claim counts one run at reconciliation | `test_death_before_claim_counts_one_run` | In-process |
| A worker stops after the fencing check and the task locks. The session ends within the idle timeout, and a task edit then proceeds | `test_stopped_worker_loses_session_within_idle_timeout` | Real lock and real session end, in-process job |
| A `pending_dispatch` row is not replaced | `test_pending_dispatch_not_replaced` | In-process |
| A missing job ends `failed`. A cancelled job ends `failed` and is not requeued | `test_missing_and_cancelled_jobs_fail` (3 cases, also aborted) | In-process |
| Three runs across two job IDs end `failed` | `test_three_runs_across_two_job_ids_end_failed` | In-process |
| Section g (line 719): a task moves from a restricted project. The earlier frame is absent for the team board watcher | `test_moved_task_carries_no_restricted_change`, `test_moved_task_through_permitted_many`, `test_moved_task_through_team_board_screen` | In-process checks on the database |
| Section i (line 767): roll back to the I3-19 image with a request in `pending_dispatch`, then forward | `test_rollback_to_this_image_then_forward` | In-process relay and worker (`run_worker_async`) |
| Open items (line 1043): the run count that only rises, and the terminal states | `test_three_runs_across_two_job_ids_end_failed`, `test_missing_and_cancelled_jobs_fail`, `test_sigkill_on_every_claim_ends_failed` | In-process, real processes |
| Test guidance (line 1138): an administrator loses the role while the job waits | `test_denied_when_requester_loses_authority` | In-process worker (`run_worker_async`) |
| Section j: a value edit waits at most 2 seconds for each lock while the job holds the field | `test_value_writes_wait_bounded_while_job_holds_locks` | Real held locks, in-process job |

## Adversarial cases (beyond the spec edge cases)

- `test_adversarial_edit_while_waiting`: a value edit between the request and the job is converted too.
- `test_adversarial_promotion_refused_while_pending`: a promotion waits for the change.
- `test_stopped_attempt_resumes_during_newer_transaction`: the stopped execution waits on the definition row, then fails its fence.
- `test_adversarial_i3_18_relay_passes_over_request`: an I3-18 relay leaves the request in `pending_dispatch` (the rollback floor).
- `test_adversarial_relay_skips_a_failed_row`: no job for a row that left `pending_dispatch`, also after a replay.
- `test_adversarial_group_shape`: a group with an extra key or a `pos` is not admissible.
- `test_adversarial_no_board_fallback`: a reader of the scope who cannot read the task now gets no frame.
- `test_adversarial_runtime_role_cannot_delete`: no `DELETE` on `field_change`.
- Vitest: done, missing and unknown states show nothing, and each failure code has its own sentence.

## How the stops and kills are tested

- `test_field_change_process.py` starts real `pm.worker` processes through `field_change_worker.py`. The launcher sets a 0.5-second heartbeat and an optional pause after each claim.
- The tests send `SIGSTOP`, `SIGCONT` and `SIGKILL` only to the PIDs that they started. Each test stops its processes at the end.
- The real relay dispatches the request, and the real Procrastinate worker runs the job.
- The test runs the real stalled-job task (`recover_stalled_jobs`) with a 3-second stall limit instead of 60 seconds.
- The other recovery cases run in the test process. They give the job row the `status` and `attempts` that a real worker leaves.
- The idle-timeout, held-lock and bounded-write cases hold real transactions open.

## Commands

```bash
UV_NO_SYNC=1 PYTHONPATH=api/src uv run --no-sync pytest api/tests/test_field_change_api.py api/tests/test_field_change_process.py api/tests/test_field_change_recovery.py api/tests/test_field_change_live.py api/tests/test_field_change_migration.py -q
npm --prefix web test -- --run src/FieldChangeStatus.test.tsx
make lint
make test
make security
flock /dev/shm/pm-e2e.lock make e2e-dev
```
