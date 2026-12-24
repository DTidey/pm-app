# Test Plan: job-worker

**Spec:** `docs/specs/104-job-worker.md`

## What changed

- `procrastinate==3.12.0` is a runtime dependency. The `spike` dependency group is gone.
- Migration `0014`: the frozen Procrastinate 3.12.0 schema, the relay tables and the runtime grants.
- The package `pm.worker`: the Procrastinate app, the relay jobs consumer, the stalled-job task and the process entry point.
- `purge_outbox()` keeps the rows after the jobs consumer cursor.
- The Compose service `worker` and the `worker` command of the image.

## Acceptance tests (06)

| AT | Part in this packet | Tests |
|---|---|---|
| AT-132 | P part only: one `worker` container with one Procrastinate worker process on the `default` queue and the outbox relay (ARCHITECTURE.md 12.1). The export worker parts are Increment 6 | `test_worker_service`, `test_services_per_profile`, `test_worker_starts_and_relays` |

AT-58, AT-60 and AT-120 need the CF-10 job of I3-19. This packet has no acceptance test of its own beyond the AT-132 part.

## Acceptance criteria coverage

| AC | Tests |
|---|---|
| AC1 | `test_procrastinate_is_a_pinned_runtime_dependency`, `test_lock_holds_procrastinate_as_a_runtime_dependency`, `test_make_target_runs_the_spike_tests`, `test_make_target_runs_point_11_alone`, `test_pyproject_tooling`, `test_makefile_targets` |
| AC2 | `test_runtime_role_privileges`, `test_runtime_role_sequence_privileges`, `test_runtime_role_function_grants`, `test_frozen_schema_is_the_package_schema`, `test_single_head`, `test_upgrade_downgrade_upgrade`, `test_injected_failure_rolls_back`, `test_adversarial_runtime_role_limits`, `test_autogenerate_finds_no_difference`, `test_adversarial_hook_hides_only_procrastinate_tables`, `test_env_metadata_in_fresh_process`, `test_alembic_upgrade_and_downgrade` |
| AC3 | `test_worker_starts_and_relays`, `test_relay_end_stops_the_worker` (2 cases), `test_entry_point_exits_non_zero`, `test_conninfo_from_runtime_url`, `test_adversarial_worker_refuses_url_without_tls` |
| AC4 | `test_relay_loop_retries_a_failing_batch` (3 cases), `test_single_active_relay`, `test_relay_creates_one_job_per_event`, `test_relay_passes_over_every_event_type`, `test_relay_crash_points` (3 cases), `test_replayed_event_creates_no_second_job`, `test_ensure_cursor_keeps_progress`, `test_worker_starts_and_relays` |
| AC5 | `test_stalled_job_budget` (3 cases), `test_job_that_always_stalls_ends_failed`, `test_attempt_budget` |
| AC6 | `test_purge_keeps_rows_after_the_cursor`, `test_purge_without_cursor_uses_the_age_rule`, and the unchanged `test_outbox_purge.py` |
| AC7 | `test_api_does_not_depend_on_the_worker`, `test_worker_service` |
| AC8 | `test_worker_service`, `test_adversarial_worker_with_migration_url_detected`, `test_worker_command`, `test_adversarial_worker_refused` (3 cases), `make e2e-dev` |

Locations:

- `api/tests/test_worker_migration.py`, `test_worker_relay.py`, `test_worker_stalled.py`, `test_worker_startup.py` and `test_outbox_purge_cursor.py` are new. `api/tests/worker_support.py` holds the test job and the helpers.
- `api/tests/test_migration_metadata.py`, `test_database.py` and `test_assignee_replaced_migration.py` change for the new table set and head.
- `tests/test_spike_isolation.py`, `test_repo_config.py`, `test_compose_config.py` and `test_entrypoint.py` change for the dependency, the spike targets, the service and the command.
- Inventory gates:
  - `api/tests/test_lock_inventory.py`: the two relay lock sites
  - `tests/test_e2e_runner.py`: the `worker` service of the e2e model
  - `tests/test_container_image.py`: `workers` is the unknown command
  - `tests/test_workflow_docs.py::test_readme_grants_match_migrations`: the README grants.

## Adversarial cases (beyond the spec edge cases)

- Two relay batches run at the same time. Each event gets exactly one job (`test_adversarial_concurrent_relays`).
- A permanent `pos` gap and more events than one batch (`test_adversarial_gap_and_batch_limit`).
- A job kind without a task fails the batch and leaves no guard row (`test_adversarial_unknown_task_commits_nothing`).
- The relay loop survives a missing task, bad job arguments and a `ConnectorException`, and logs no payload value (`test_relay_loop_retries_a_failing_batch`).
- A relay task that ends with or without an error stops the worker (`test_relay_end_stops_the_worker`).
- A stalled job of a live worker, of an unbounded or unknown task, and of another queue (`test_adversarial_live_worker_not_stalled`, `test_adversarial_unbounded_or_unknown_task_fails`, `test_adversarial_other_queue_untouched`).
- The runtime role tries to drop or empty a job table, change a guard row and delete the cursor (`test_adversarial_runtime_role_limits`).
- A cursor of another consumer name does not count for the purge (`test_adversarial_other_consumer_ignored`).
- Autogenerate without the hook proposes to drop exactly the Procrastinate tables and their indexes (`test_adversarial_hook_hides_only_procrastinate_tables`).

## How the crash points are tested

- The tests replace `_defer` or `_advance_cursor` of `pm.worker.relay` with a function that raises inside the batch transaction.
- The three points are: before the job insert, after the job insert, and before the cursor update.
- A raised exception rolls the transaction back, as a process death does. The next batch then runs with the original functions.

## Commands

```bash
UV_PROJECT_ENVIRONMENT=/dev/shm/p104/venv uv run pytest api/tests/test_worker_migration.py api/tests/test_worker_relay.py api/tests/test_worker_stalled.py api/tests/test_worker_startup.py api/tests/test_outbox_purge_cursor.py -q
make lint
make test
make security
flock /dev/shm/pm-e2e.lock make e2e-dev
```
