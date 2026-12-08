# Test Plan: outbox-hub

Path: `docs/test-plans/026-outbox-hub.md`

Spec: `docs/specs/026-outbox-hub.md`

## What changed
- Migration `0007`: the table `outbox`, the sequence `outbox_pos` and the runtime grants.
- New package `pm.live`: the event types, the collector and the commit step, the `NOTIFY` helper, the hub, the purge and the lifespan tasks.
- `pm.policy.write`:
  - `WriteAuthority.events` collects the events of one attempt.
  - `run_protected_write()` writes them to the outbox just before the commit.
  - `bump_disclosure_revision(connection, events, change)` also writes `access.changed` and sends `NOTIFY disclosure_changed`.
- The task writes (create, move, reorder, edit, team change, assignees) and the access-change writes (role, suspension, reactivation, membership, retirement) add their events.
- `delete_session()` returns the session ID and sends `NOTIFY session_ended`.
- The API lifespan starts the hub and the purge timer.
- `README.md`: the manual runtime grants list the two new grants.

## How the tests run
- The API tests run on PostgreSQL 17 in testcontainers (`make test`). They use the access fixture of packet 008 and the test users of `access_support.py`.
- The application runs as the runtime role (`RUNTIME_ROLE` in `api/tests/conftest.py`). The direct hub, purge and helper tests use a runtime engine. The checks read on the owner role.
- `outbox_support.py`:
  - `highest_pos()` and `outbox_after()`: the outbox has no foreign key, so `clean_identity` does not empty it. Each test reads only the rows after the highest `pos` that it saw first.
  - `listener()` and `received()`: a separate psycopg connection that runs `LISTEN` and collects the notifications that arrive within 0.5 seconds.
  - `running_hub()`: starts `LiveHub.run()` with a receiver that records each message, waits until the hub listens, and cancels the task at the end.
- The `app` fixture calls the ASGI application without the lifespan. Only `test_live_runtime.py` runs the lifespan.
- The AC-28 test reuses `_hold_after()` and `_ordered()` of `test_task_team_access.py`. The team change waits after `bump_disclosure_revision()` with `disclosure_revision` held `FOR UPDATE`.

## Acceptance criteria and tests

| AC | Tests |
|---|---|
| AC1 | `api/tests/test_outbox_migration.py`: `test_runtime_role_outbox_privileges`, `test_runtime_role_uses_outbox`, `test_adversarial_runtime_role_limits` (4 cases), `test_outbox_checks` (3 cases), `test_unique_pos`, `test_downgrade_removes_outbox`. `api/tests/test_migration_metadata.py`: the exact table set and `test_autogenerate_finds_no_difference`. `api/tests/test_database.py::test_alembic_upgrade_and_downgrade` (head `0007`). `tests/test_workflow_docs.py::test_readme_grants_match_migrations` |
| AC2 | `api/tests/test_outbox_publish.py`: `test_events_commit_in_order`, `test_commit_step_order`, `test_no_events_no_lock`, `test_rejected_write_writes_nothing`, `test_disabled_actor_writes_nothing`, `test_retry_keeps_only_last_attempt`, `test_outbox_lock_timeout`, `test_concurrent_publishers` (A commits, A rolls back). `api/tests/test_task_team_access.py::test_team_body_lock_order` (the outbox lock is the last lock) |
| AC3 | `api/tests/test_outbox_events.py`: `test_create`, `test_create_operational`, `test_move`, `test_move_without_change`, `test_reorder` (project and team board), `test_edit`, `test_edit_without_change`, `test_edit_with_team_change`, `test_assign_other`, `test_assign_self_and_again`, `test_unassign`, `test_refused_writes`. Codex round 2: `test_reorder_sole_card` (4 cases), `test_reorder_edge_card_to_its_edge` (2), `test_reorder_between_current_neighbours` (2), `test_reorder_repair_without_change` (2), `test_reorder_real_change_publishes_once` (2), `test_edit_noop_bodies` (2). `api/tests/test_outbox_access.py::test_more_noop_access_writes` |
| AC4 | `api/tests/test_outbox_access.py`: `test_access_change_publishes` (role, suspension, membership add, membership remove), `test_reactivate_and_retire_publish`, `test_no_change_publishes_nothing`, `test_operational_team_change`, `test_old_team_write_waits_then_denied`, `test_more_noop_access_writes`. `api/tests/test_protected_write.py`: `test_access_change_lock`, `test_bump_commits_or_rolls_back`. `api/tests/test_task_team_access.py`: every packet 036 test |
| AC5 | `api/tests/test_outbox_sessions.py`: `test_logout_sends_session_id`, `test_sign_in_replacing_session`, `test_logout_without_session_sends_nothing`, `test_rolled_back_delete_sends_nothing` |
| AC6 | `api/tests/test_outbox_events.py::test_payloads_hold_identifiers_only`, `api/tests/test_live_hub.py::test_no_pos_leaves_the_hub` |
| AC7 | `api/tests/test_live_hub.py`: `test_start_and_publishing_write`, `test_order_and_once`, `test_read_without_notification`, `test_gap_skip`, `test_batches`, `test_reconnect_reads_missed_range`, `test_signals`. `api/tests/test_outbox_publish.py::test_concurrent_publishers` (2 cases) |
| AC8 | `api/tests/test_outbox_purge.py`: `test_purge_boundary`, `test_timer_runs_at_start_and_repeats`, `test_failed_run_keeps_timer` |
| AC9 | `api/tests/test_live_runtime.py::test_lifespan_runs_live_tasks`. Review of `CHANGELOG.md`, `log/changelog-2026-12-08.md`, this test plan and the PR draft |

## Mapping to the acceptance tests in 06
- AT-133 (C / P), the outbox part: `test_purge_boundary`, `test_timer_runs_at_start_and_repeats` and `test_lifespan_runs_live_tasks`. The purge runs at start-up and every hour (C, DEC-45.10, DEC-45.17). The session-purge part is packet 027.
- AT-120 (C, Increment 4), groundwork: `test_rejected_write_writes_nothing` and `test_refused_writes`. A rejected write writes no outbox row and sends no notification.
- AT-100 (C), groundwork for the R-001 gate: `test_no_pos_leaves_the_hub` and `test_payloads_hold_identifiers_only`. The gate test with live watchers is packet 028.
- AT-102 (C / P), groundwork: `test_access_change_publishes` and `test_signals` show `NOTIFY disclosure_changed` and its arrival at the hub.
- AT-106 (C, AC-28): `test_old_team_write_waits_then_denied` and the packet 036 tests, with the outbox step added. Packet 035 extends the lock-order tests.

## Test-first evidence
- This packet wrote the code first and the tests after it, in the same session. The tests did not run against the code before the change.
- Most new tests assert behaviour that does not exist on `main`: the `outbox` table, the events, the signals, the hub and the purge. These tests fail on `main`.
- Two tests assert that no signal arrives and use no outbox row: `test_logout_without_session_sends_nothing` and `test_rolled_back_delete_sends_nothing`. They pass on `main` too. They guard against a signal on the wrong path.
- The packet 036 tests changed in two places only:
  - `test_team_change_rollback_keeps_revision`: the patched helper takes the new arguments.
  - `test_team_body_lock_order`: the outbox lock is a fifth advisory lock. The test now finds the four column locks before the task lock, and asserts that the outbox lock is the last lock.
- `test_protected_write.py`: three calls of `bump_disclosure_revision()` pass the collector and a test payload.
- The first full run found two missed updates: the README grant list and the head revision in `test_database.py`. A later commit fixes both.

## Codex round 2
- Finding 1 (AC3): the reorder tests run on both boards in a column that only the test uses. An administrator creates a new team and a new project for it.
- Each no-op reorder asserts a `200` answer, no outbox row and no `NOTIFY outbox`.
- `test_reorder_repair_without_change` gives the first card an 82-character key. The reorder of that card to the top then runs a rank repair that keeps the order.
- Test first: on the round 1 `reorder.py`, the 10 no-op reorder cases failed. The 2 real-change cases passed. With the fix, all 12 pass.
- Finding 2 (AC2, AC7): `test_concurrent_publishers` patches the commit step of `pm.policy.write`. Publisher A runs the real step, then waits on an event with its transaction open.
- Publisher B starts. The test waits until a backend waits on an advisory lock (`pg_stat_activity`), and checks that B has no answer yet.
- The test then releases A. A commits, or rolls back in the second case. Every wait has a 10-second limit. The test uses no sleep for the order.
- The generalising check went through every write of the spec table. It added tests for the no-op forms that had no test. Each of them publishes nothing:
  - the same-team edit body and the empty edit body
  - a reactivation of an enabled user, a removal of a non-member and a second retirement.

## Adversarial cases
Beyond the edge cases of the spec:
1. `test_retry_keeps_only_last_attempt`: attempt 1 collects an event, then times out on a row lock. Only the event of attempt 2 commits.
2. `test_outbox_lock_timeout`: another connection holds the outbox advisory lock. Each attempt waits 2 seconds, the write ends in `WriteRetryExhaustedError` (`503`), and the outbox gets no row.
3. `test_disabled_actor_writes_nothing`: a suspended actor fails before the work function, so the collector stays empty.
4. `test_rolled_back_delete_sends_nothing`: `delete_session()` runs in a transaction that rolls back. No `session_ended` arrives.
5. `test_adversarial_runtime_role_limits`: the runtime role cannot update the outbox, truncate it, read the sequence position or call `setval()`.
6. `test_reconnect_reads_missed_range`: the test ends the hub's `LISTEN` backend, then commits an event while nobody listens. The hub reconnects on a new backend and gives the missed event before a new one.
7. `test_order_and_once`: notifications and the 1-second read run together. No event arrives twice.
8. `test_failed_run_keeps_timer`: a failed purge logs the error class only, never the error text, and the next run happens.
9. `test_no_change_publishes_nothing`: a second suspension, the same role, a `403` and a `409` membership request publish nothing and send no `disclosure_changed`.
10. `test_reorder_repair_without_change`: a rank repair rewrites every key of the column but keeps the order. The reorder publishes nothing.
11. `test_concurrent_publishers` (A rolls back): A held `pos` values and then rolled back. The hub skips that gap and gives B's events once.

## Not tested here
- The WebSocket, subscriptions and the check before send (packets 027 and 028).
- The outbox lock wait on the central instance (packet 033, DEC-37.10).
- The hub's use of `disclosure_changed` and `session_ended` (packets 027 and 028).
