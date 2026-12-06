# Test Plan: check-before-send-spike

Path: `docs/test-plans/014-check-before-send-spike.md`

## What changed
- `spikes/adr-0008/spike0008/sendcheck.py`: a per-connection writer task with the check before send of ARCHITECTURE.md 6.3. It has a batch mode and the v0.5 comparison mode (`observed`). `CheckedHub` extends the packet 010 hub.
- Review round 2: the writer confirms its session in the same transaction immediately before the hand-off. A COMMIT that fails after a hand-off gives the outcome `delivered_then_commit_failed`, and the writer closes the connection's subscriptions.
- `spikes/adr-0008/spike0008/entitlement.py`: the real `pm` board read check, called read-only. It is the only spike file that imports `pm`.
- `spikes/adr-0008/tests/test_v11_check_before_send.py` ("point 11") and its helpers in `spikes/adr-0008/tests/v11_support.py`.
- `spikes/adr-0008/tests/conftest.py`: `summary.json` lists `v11`, and it lists only the points that a run selected.
- `Makefile`: the target `spike-0008-v11` runs point 11 alone.
- `tests/test_spike_isolation.py` and `tests/test_repo_config.py` describe the new module, the new target and the one module that can import `pm`.
- The results record is `docs/reviews/check-before-send-spike.md`.

## How the tests run
- `make spike-0008-v11` runs `uv run --group spike pytest spikes/adr-0008/tests/test_v11_check_before_send.py -p no:cacheprovider -s`. `make spike-0008` runs point 11 with the packet 010 points. `make test` and CI do not run them.
- One PostgreSQL 17.12 container with TLS serves the session (the packet 010 fixture). Each test creates its own database. The database holds:
  - the packet 010 outbox and relay tables and the Procrastinate schema
  - the `pm` schema at Alembic head, with the runtime grants of the migrations.
  The packet 010 access stand-in tables and export tables are dropped before the migrations run.
- The writers connect as the test role `spike_runtime`. The `pm` migrations grant its privileges. Its connections set `lock_timeout` to 1 second.
- The access change stand-in runs `UPDATE disclosure_revision SET value = value + 1` first, then the change, then the `access.changed` outbox event under the outbox lock, in one transaction.
- Pause hooks in the writer are `asyncio.Event` objects: `before_lock`, `locked`, `before_handoff` and `after_confirm`. `Hooks.paused` records each point where the writer really paused. The tests observe lock waits in `pg_stat_activity` and `pg_blocking_pids()`. Sleeps only pace the race loop producers.
- The module writes `v11.json` to `SPIKE_RESULTS_DIR`, with one entry for each case and its verdict. An absent or failed case makes the module result Fail. A Partial case with no failure makes it Partial.
- `spikes/adr-0008/README.md` lists every environment variable and its default. The default run of point 11 takes about 3 minutes.

## Positive controls
Each case asserts that the behaviour under test really ran. A test cannot pass when the path did not run.

| Case | Positive control |
|---|---|
| a | The warm-up frames reach both users and read the old revision. Each dropped frame was checked after the commit and read the revocation's revision |
| b | `Hooks.paused == ["after_confirm"]`. The revocation is in a lock wait, blocked by the writer's backend. It takes the row only after the release. The next frame read the revocation's revision |
| c | `Hooks.paused == ["locked"]`. The reason of variant 1 is `AdminShutdown`, and the reason of variant 2 is the lock timeout. After each variant, a frame arrives |
| d | Per repetition: the expected frame and revocation counts, zero errors and deliveries to every user that it did not revoke. Each revocation has at least one post-commit frame that was checked and dropped. One extra frame follows each revocation. Missing coverage gives Partial |
| d2 | The minimal mixed run: 21 deliveries to the control user, and 1 post-commit frame of the revoked user checked and dropped |
| e | The coverage checks of d, except the drop of the post-commit frame |
| f | Each run has its expected frame count, its frames per transaction and one check time per frame. The paced run uses the coverage checks of d |
| g | `access.changed` reached the hub through the relay once for each revocation. The re-check closed each subscription. The writer paused at `before_lock`, and the queue held the second frame |
| h | The writer paused at the named point. The revocation committed while the writer was paused, so it did not wait |
| Adversarial | A delivered frame comes first. The frame after the access change was checked after the commit and read the new revision |

## Acceptance tests (06 and 03-access-control)
The spike gives component evidence. No acceptance test is complete, because the live hub, tasks and browsers do not exist yet.
- AT-102 (C / P), part. The test removes the user's last grant at three points. The spike covers each point at component level:
  - Point 1, "after an event's first access check and before the event is handed to the connection". In `test_case_b_held_row_delays_revocation` and `test_adversarial_batch_boundary`, the revocation waits until the hand-off. In `test_case_h_backend_dies_before_handoff`, the writer's backend dies at that point.
  - Point 2, "while events are queued": `test_case_d_race_loop` (`queued_then_dropped`) and `test_case_g_closure_after_access_changed` (frames queued while the subscription is open).
  - Point 3, "while the event fan-out is stopped": `test_adversarial_fan_out_stopped`. No relay runs. Frames after the commit are dropped. The subscription does not close, because the spike has no independent signal (ARCHITECTURE.md 6.4).
  - The closure deadline: `test_case_g_closure_after_access_changed` measures commit to closure against the 5-second value (P).
- AT-88 (P), part: `test_case_g_closure_after_access_changed`, `test_case_a_revocation_first_drops_frame`, `test_adversarial_suspension_drops_frames` and `test_adversarial_viewer_downgrade_drops_frames`. Grant removal, suspension and the downgrade to Portfolio viewer drop the frames. Team membership removal: `test_adversarial_team_route_keeps_frames`.

## Findings that the tests serve
The approver records any status change. This packet changes none.

| Finding | Cases | Tests |
|---|---|---|
| R-003 no defined release boundary at revocation | a, b, c, d, g, h | `test_case_a_revocation_first_drops_frame`, `test_case_b_held_row_delays_revocation`, `test_case_c_check_cannot_run`, `test_case_d_race_loop`, `test_case_g_closure_after_access_changed`, `test_case_h_backend_dies_before_handoff` |
| N-001 observed revision is not committed revision | d, e | `test_case_d_race_loop`, `test_case_e_observed_revision_race_loop` |
| AT-102 (later acceptance test) | b, d, g, h | Refer to "Acceptance tests" |

## Acceptance criteria coverage
- AC1: every point 11 test runs through the writer and the real `pm` entitlement, as the runtime role. `tests/test_spike_isolation.py::test_entitlement_module_imports_only_read_side_policy_code` checks the read-only imports. No file under `api/src/pm` changes (`git diff --stat main`). The confirmation step: `test_case_h_backend_dies_before_handoff`, variant 1.
- AC2 (case a): `test_case_a_revocation_first_drops_frame`. The revocation commits first. 4 frames for the revoked user are dropped. The control user receives all 4.
- AC3 (case b): `test_case_b_held_row_delays_revocation`. The writer pauses after the confirmation, immediately before the hand-off. The test waits until the revocation session shows `wait_event_type = 'Lock'` and the writer's backend in `pg_blocking_pids()`. After the release, the frame is handed over before the revocation takes the row. The next frame is dropped.
- AC4 (case c): `test_case_c_check_cannot_run`:
  - Variant 1: `pg_terminate_backend()` on the writer's connection while it holds the row, before the entitlement check. The frame is dropped with `AdminShutdown`.
  - Variant 2: another session holds the row with `UPDATE`. The check reaches its lock timeout. The frame is dropped with `LockNotAvailable`.
  - After each variant, the writer task is alive, and the next frame arrives.
- AC5 (case d): `test_case_d_race_loop`. 30 writers, 5 repetitions of 400 frames and 10 revocations, plus one frame after each revocation. Four criteria, each zero:
  - check started after the revocation commit returned (the brief criterion)
  - handed over after the revocation commit returned (the AT-102 criterion)
  - handed over after the revocation took the row (the design criterion)
  - the check read the revocation's revision and still delivered.
  The coverage checks of "Positive controls" also hold. Otherwise the case is Partial.
  `test_case_d_minimal_mixed_configuration` runs the smallest supported race: 2 connections, 1 repetition of 20 frames, 1 revocation.
  Round 3 regressions in the same module:
  - `test_regression_race_config_rejects_vacuous_counts` (zero repetitions, zero frames, zero revocations, all users revoked, more than all) and `test_regression_race_config_accepts_supported_counts`
  - `test_regression_evaluator_passes_a_mixed_run` (the positive control of the synthetic outcomes)
  - `test_regression_evaluator_refuses_a_vacuous_pass` (zero revocations, all users revoked, always deny), `test_regression_evaluator_refuses_zero_frames`, `test_regression_no_repetition_is_not_a_pass`
  - `test_regression_aborted_repetition_is_a_fail`, `test_regression_access_change_wait_is_bounded` and `test_regression_race_repetition_timeout_is_a_fail`.
  Round 4 regressions in the same module:
  - `test_regression_every_violation_reaches_the_json`: 13 synthetic violations over the four criteria, one of them only after the row lock. `v11.json` holds every one, and each count equals its list length.
  - `test_regression_failed_revocation_stops_the_producer`: a revocation fails with `QueryCanceled`. The repetition ends with that error, the producer is cancelled, and no race task is left.
  Round 5 regressions in the same module:
  - `test_regression_paced_result_keeps_every_violation`: the paced result of case f holds every violation, and each count equals its list length.
  - `test_regression_aborted_repetition_keeps_its_violations`: revocation 1 commits and a frame leaks after it. The entitlement is broken on purpose. Then revocation 2 fails. The leak reaches the summary and the JSON, and the verdict is Fail.
  Round 6 regressions in the same module:
  - `test_regression_unexpected_error_keeps_the_violations`: the same leak, then the revoker raises `RuntimeError`. The repetition is evaluated, and the error surfaces and is recorded once.
  - `test_regression_writers_stop_before_the_aborted_snapshot`: a writer pauses at the hand-off point in an aborted repetition. The writers stop before the evaluation, and the paused frame counts as undecided.
- AC6 (case e): `test_case_e_observed_revision_race_loop`. The same loop with the `observed` writer. The test passes when the loop finds at least one frame that was checked after the revocation commit and delivered, and the coverage checks hold.
- AC7 (case f): `test_case_f_check_cost`. One connection, 30 connections with one frame for each transaction, and 30 connections with batches of 10 frames. It also measures the revocation lock wait under a paced load of 5 events per second.
- AC8 (case g): `test_case_g_closure_after_access_changed`. 5 revocations through the relay and `LISTEN/NOTIFY`. Each closure is compared with 5 seconds. For each revocation, the writer pauses at `before_lock` while two frames are queued. After the closure, it resumes. Neither frame reaches the socket. A frame submitted after the closure is dropped as `closed`. Later events reach only the open subscriptions.
- AC9:
  - `tests/test_spike_isolation.py`: `test_default_test_paths_exclude_the_spike`, `test_make_target_runs_point_11_alone`, `test_one_spike_test_module_per_validation_point` (now points 1-11), `test_only_the_entitlement_module_imports_pm`, `test_entitlement_module_imports_only_read_side_policy_code`, `test_spike_group_pins_procrastinate_exactly` (no new dependency).
  - `tests/test_repo_config.py::test_makefile_targets` (the `spike-0008-v11` recipe).
  - `api/tests/test_import_boundary.py::test_contracts_kept` (`pm` imports no spike code).
  - The full `make spike-0008` run gives the packet 010 results of `docs/reviews/adr-0008-spike.md`.
- AC10: `docs/reviews/check-before-send-spike.md`, reviewed by hand against `v11.json` of the full run.
- AC11: `.github/scripts/validate_pr.py` on the PR draft, and a review by hand.
- AC12 (case h): `test_case_h_backend_dies_before_handoff`:
  - Variant 1: the writer pauses at `before_handoff`. The test terminates its backend and commits a revocation, which does not wait. After the release, the confirmation fails and the frame is dropped. The next frame is denied.
  - Variant 2: the writer pauses at `after_confirm`. The same steps follow. After the release, the frame is handed over after the revocation commit. Its outcome is `delivered_then_commit_failed`. The connection's subscriptions close, and the next fan-out creates no frame for it. The case is Partial.

## Edge cases
- From spec:
  - A revocation commits while a frame waits in the queue: `test_case_d_race_loop` (`queued_then_dropped`).
  - A revocation starts while the writer holds the row: `test_case_b_held_row_delays_revocation`.
  - The check connection dies while the writer holds the row: `test_case_c_check_cannot_run`, variant 1.
  - The writer's backend dies before or after the confirmation: `test_case_h_backend_dies_before_handoff`.
  - The check waits on the row past its lock timeout: `test_case_c_check_cannot_run`, variant 2.
  - The pool connection is broken after a failure: `test_case_c_check_cannot_run` (the next frame arrives on a new connection).
  - Another valid route remains: `test_adversarial_team_route_keeps_frames`.
  - Suspension and the downgrade to Portfolio viewer: `test_adversarial_suspension_drops_frames`, `test_adversarial_viewer_downgrade_drops_frames`.
  - A batch checked in one transaction while a revocation waits: `test_adversarial_batch_boundary`.
  - Frames queued while the subscription is open, then the closure: `test_case_g_closure_after_access_changed`.
- Adversarial cases in the point 11 module (beyond the spec cases):
  - `test_adversarial_team_route_keeps_frames`: the check must not over-drop. A team route keeps the frames after the direct grant is removed (AC-27 rule 20).
  - `test_adversarial_suspension_drops_frames` and `test_adversarial_viewer_downgrade_drops_frames`: the check uses the real actor and `authorize()`, not only the grant table.
  - `test_adversarial_batch_boundary`: the batch mode keeps the boundary for the whole batch.
  - `test_adversarial_fan_out_stopped`: the check holds without the fan-out.
  - `test_case_e_observed_revision_race_loop`: the race loop sees the v0.5 design break.
- Adversarial design breaks. Each one is a temporary change to `sendcheck.py`. In round 2, we ran cases a, b, c, d (2 repetitions of 200 frames), h and the batch case against M1-M3. We ran case h against M4 and M5, and cases d and f against M6. Then we restored the code. `git status` was clean after each one. In round 3, M7-M9 were temporary changes to the test support. We restored each file from a saved copy.

| Break | Change | Failing tests | Not detected by |
|---|---|---|---|
| M1 | `SELECT value FROM disclosure_revision` with no `FOR SHARE` | `test_case_b_held_row_delays_revocation`, `test_case_c_check_cannot_run` (variant 2 delivers), `test_case_d_race_loop` (25 frames handed over after the revocation took the row), `test_adversarial_batch_boundary` | The brief criterion and the AT-102 criterion of case d |
| M2 | Hand-off after the transaction ends | `test_case_b_held_row_delays_revocation` (the revocation does not wait at `after_confirm`), `test_case_h_backend_dies_before_handoff` (the COMMIT already succeeded, so the late frame is marked `delivered`) | Case d: no criterion found a frame |
| M3 | Deliver the frame when the check raises | `test_case_c_check_cannot_run`, `test_case_h_backend_dies_before_handoff` | Case d |
| M4 | No confirmation round trip | `test_case_h_backend_dies_before_handoff` (variant 1 delivers: `delivered_then_commit_failed` instead of `error`) | Not applicable |
| M5 | `_fail()` keeps `delivered` after a failed COMMIT | `test_case_h_backend_dies_before_handoff` (`delivered` instead of `delivered_then_commit_failed`) | Not applicable |
| M6 | The entitlement always denies | `test_case_d_race_loop` (Partial: control users got no frame), `test_case_f_check_cost` | Round 1 case d: it found zero violations and passed |
| M7 | The evaluator does not check for a missing revocation or control user | `test_regression_evaluator_refuses_a_vacuous_pass` (zero revocations, all users revoked) | Not applicable |
| M8 | No bound on the whole race repetition | `test_regression_race_repetition_timeout_is_a_fail` (the access change bound aborted it after 69 seconds instead) | Not applicable |
| M9 | No statement bound on the access change | `test_regression_access_change_wait_is_bounded` (`TimeoutError` after 14 seconds) | Not applicable |
| M10 | The summary keeps only 2 violations of each criterion | `test_regression_every_violation_reaches_the_json` | Not applicable |
| M11 | `race_repetition` does not cancel its tasks on exit | `test_regression_failed_revocation_stops_the_producer` (the producer task still ran) | Not applicable |
| M12 | The paced result keeps only its counts | `test_regression_paced_result_keeps_every_violation`, `test_regression_aborted_repetition_keeps_its_violations` | Not applicable |
| M13 | An aborted repetition returns before the evaluation | `test_regression_aborted_repetition_keeps_its_violations` | Not applicable |
| M14 | An unexpected exception skips the evaluation | `test_regression_unexpected_error_keeps_the_violations` | Not applicable |
| M15 | The writers keep running during the aborted snapshot | `test_regression_writers_stop_before_the_aborted_snapshot` | Not applicable |

## Notes
- Flaky risks:
  - Case d and case e use random schedules. The seed is in the result. `SPIKE_V11_SEED` repeats the schedule, but not the exact interleaving.
  - Case e can miss the violation in a run. The loop runs up to `SPIKE_V11_V05_REPS` repetitions and stops at the first violation.
  - Case f and case g measure time on a shared host with 4 vCPUs. Another job on the host raises the numbers.
  - Case g needs the relay process. A slow start raises the first closure time.
- Determinism considerations:
  - Cases a, b, c and h and the adversarial cases force their order with events and observed lock waits. They do not depend on timing.
  - Each test uses its own database, so no state passes between tests.
