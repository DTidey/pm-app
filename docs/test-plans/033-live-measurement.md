# Test Plan: live-measurement

Path: `docs/test-plans/033-live-measurement.md`

Spec: `docs/specs/033-live-measurement.md`

## What changed
- `api/tests/measure/` (new, test-only): the API measurement tool and the shared rules.
  - `stats.py`: the percentile, the live interval rules, the completeness check and the summary.
  - `workload.py`: the AT-32 workload driver with a pluggable transport.
  - `database.py`, `probes.py`, `clients.py`, `phases.py` and `__main__.py`: the live workload test.
- `e2e/run_measure.py` (new): the AT-130 runner on a throwaway e2e stack.
- `e2e/tests/measure/at130.spec.ts` (new): the two-browser measurement.
- `e2e/playwright.config.ts`: the project `at130`, only when `PM_E2E_MEASURE=at130`.
- `Makefile`: the targets `measure-live` and `measure-at130`.
- `CLAUDE.md`, "Commands": the two targets. `tests/test_repo_config.py`: the two targets in `MAKE_TARGETS` and their recipes.
- `api/tests/test_measure_stats.py`, `api/tests/test_measure_workload.py`, `tests/test_e2e_measure.py` and `tests/test_live_measurement_record.py` (new): fast tests in `make test`.
- `docs/reviews/live-acceptance-measurement.md` (new): the record.
- No file under `api/src/`, `web/src/` or `deploy/` changes.

## How the tests and the measurements run
- The fast tests need no Docker and no stack:
  - `test_measure_stats.py` checks the rules of the live update delivery row with fixed numbers.
  - `test_measure_workload.py` runs the driver against a fake transport. It reads the request mix and the headers. It also checks the refusal of `pm_app_dev`.
  - `test_e2e_measure.py` loads `e2e/run_measure.py` by path. It checks the session hash against `pm.auth.tokens`, the SQL, the parsing of the Playwright lines and the summary. It also checks that no make target of the daily workflow and no workflow runs the measurement.
  - `test_live_measurement_record.py` reads the record. It checks the catalogue map, the open cases and the empty manual fields.
- `make measure-live` runs the API measurement once. It needs Docker. It starts a PostgreSQL 17.12 test container with TLS, migrates it and loads FIX-02 at full size.
- `make measure-at130` runs the AT-130 measurement once. It needs Docker. It uses the isolation rules of `make e2e-dev` and removes everything except its result folder.
- `make test` and `make e2e-dev` run no measurement.

## Acceptance criteria and tests

| AC | Tests and measurements |
|---|---|
| AC1 | AT-130 run (`make measure-at130`), record section 3. `test_measure_workload.py`: `test_contributor_reads_and_writes`, `test_workload_accounts`. `test_e2e_measure.py::test_workload_accounts_are_the_packet_046_list` |
| AC2 | AT-130 run, `by_kind` in the result. `test_e2e_measure.py::test_summary_of_a_sample` |
| AC3 | `test_measure_stats.py::test_interval_runs_from_acknowledgement_to_paint`. `test_e2e_measure.py::test_measure_spec_rules` (the same clock at both ends) |
| AC4 | `test_measure_stats.py`: `test_missing_paint_is_a_miss`, `test_misses_push_the_p95_over_the_threshold`. AT-130 run, `misses` |
| AC5 | `test_measure_stats.py::test_paint_before_acknowledgement_is_zero` (3 cases). AT-130 run, `delayed-response` and `zero_ms` |
| AC6 | `test_measure_stats.py::test_delayed_save_does_not_shorten_the_interval`. AT-130 run, `delayed-request` |
| AC7 | AT-130 run, `reconnect` |
| AC8 | `test_measure_stats.py`: `test_sample_complete`, `test_extra_sample_entries_do_not_hide_a_gap`. `test_e2e_measure.py::test_missing_sample_entry_reported`. AT-130 run, `completeness` |
| AC9 | AT-130 run, `save_time` and `save_time_without_injected_delays` |
| AC10 | AT-130 run, `diagnostics_only` |
| AC11 | `test_measure_stats.py`: `test_percentile_nearest_rank`, `test_five_percent_over_still_passes_at_the_boundary`, `test_empty_sample_never_passes`, `test_bad_fraction_refused`. AT-130 run, `whole_sample` and `pass`. `test_live_measurement_record.py::test_exports_stated` |
| AC12 | API run (`make measure-live`), `outbox_lock_wait` of each phase |
| AC13 | API run: the `slow` and `burst` phases, `access_change_lock_wait` and `access_change_request` |
| AC14 | `test_measure_workload.py`: `test_refuses_dev_database` (3 cases), `test_accepts_a_throwaway_database`. `test_e2e_measure.py`: `test_session_hash_matches_the_api`, `test_sessions_sql`, `test_adversarial_subject_refused` (3 cases). `test_live_measurement_record.py::test_central_instance_not_run` |
| AC15 | `test_live_measurement_record.py`: `test_catalogue_map`, `test_open_q3_cases` |
| AC16 | `test_live_measurement_record.py`: `test_manual_items`, `test_manual_items_not_run` |
| AC17 | `test_e2e_measure.py`: `test_measure_not_in_make_test_or_e2e`, `test_measure_spec_rules`, `test_at130_project_keeps_no_trace`. `git diff --stat main -- api/src web/src deploy` is empty |
| AC18 | API run, the `stall` phase. `test_measure_live_tool.py`: `test_stall_report_all_bounds`, `test_stall_report_detects_a_bound_that_did_not_apply` (5 cases) |
| AC19 | `test_e2e_measure.py`: `test_complete_sample_is_valid`, `test_empty_or_skipped_sample_fails`, `test_missing_planned_change_fails`, `test_failed_step_fails`, `test_missing_early_paint_fails`, `test_extra_sample_entry_fails`, `test_rows_hold_no_credentials`, `test_adversarial_credential_in_a_row_detected`, `test_committed_sample_rows` |

## Catalogue cases (AT)

| Case | Evidence |
|---|---|
| AT-130.1 to AT-130.10, AT-130.14 | The AT-130 run, record section 3 |
| AT-31.1, AT-31.2, AT-31.4, AT-31.7 | Manual items M1 to M4 of the record. Not run |
| AT-136.1, AT-136.8 to AT-136.10, AT-136.29 | Manual items M5 to M9 of the record. Not run |
| AT-130.11 to AT-130.13 | Open, pending decision Q3. Not built |

## Adversarial cases (beyond the spec edge cases)
- `test_adversarial_subject_refused`: a subject with SQL in it, a short number and a fixed user name are refused before any SQL runs.
- `test_viewer_never_writes`: a Portfolio viewer never writes, whatever the random stream gives.
- `test_refused_session_stops_the_account`: an account whose `/api/v1/me` answers 401 sends no further request.
- `test_extra_sample_entries_do_not_hide_a_gap` and `test_missing_sample_entry_reported`: an unknown sample entry does not hide a saved change without a sample.
- `test_misses_push_the_p95_over_the_threshold`: 6% misses fail the sample, also when every other value is fast.
- `test_refuses_dev_database`: `pm_app_dev` in capitals and in a `dbname` parameter is refused.

## Commands run
- `UV_NO_SYNC=1 make lint`, `make test`, `make security`, `make precommit`: refer to the PR draft for the counts.
- `make measure-live` and `make measure-at130`: one run each. The record holds the numbers.
- `make e2e-dev`, then `make e2e-clean`.

## Round 2

The Codex review of tip `25aaa21` asked for 11 fixes. Each fix and its tests:

1. Unique paint checks (AC2, AC3):
   - A changes only 120 reserved cards. The workload never writes them and never reorders the largest board.
   - The checks are pure functions in `e2e/tests/measure/predicates.mjs`: "moved" needs the card in In Progress, "top" needs the first place, "title" needs the exact title.
   - Tests: `test_paint_checks_in_node` (9 views, run in Node, among them an unrelated card that leaves To Do first, and a title prefix), `test_measure_spec_uses_the_checks`, `test_workload_keeps_away_from_the_measured_cards`.
2. Reconnect window (AC7): `drop()` awaits both closes. A reconnect change counts only when A saved after the close and before the new `subscribed`. Tests: `test_reconnect_outside_the_window_fails` (3 cases).
3. No verdict for an incomplete sample (AC2, AC5 to AC8, AC11). The runner checks the plan, the counts for each type and mode, and failed steps. It also checks a skipped test, the early paints and the one-to-one keys. Tests: the six validation tests of AC19.
4. Per-change rows (AC9, AC15): the result keeps one row for each change. `docs/reviews/live-acceptance-measurement/at130-sample.json` holds the rows of the recorded run. Tests: `test_rows_hold_no_credentials`, `test_adversarial_credential_in_a_row_detected`, `test_committed_sample_rows`.
5. Subscriptions and reloads (AC12, AC13): only `subscribed` counts, and an `error` fails the open. The clients reload like the web client. Tests: `test_one_reload_per_changed_column`, `test_whole_view_reload`, `test_subscribe_error_fails_the_run`.
6. Hand-off bounds (AC13, AC18): the slow-client phase records what happened, with no verdict. A controlled stall checks each bound. Tests: the stall report tests of AC18.
7. Review trigger (AC12): the raw p95 against 50 ms, "not measured" for an empty phase, and failed lock attempts. Tests: `test_review_trigger_uses_the_raw_p95` (50.04 ms), `test_empty_phase_is_not_measured`, `test_timed_out_attempt_is_kept`, `test_unmeasured_phase_fails_the_run`.
8. No trace (AC14): the `at130` project sets trace and screenshot to off. No project records a video. Two earlier trial folders with traces were deleted. Test: `test_at130_project_keeps_no_trace`.
9. Manual fields (AC16): M5 has one row for each action and state, 27 rows. M1 to M4 have one row for each step, control or session part. Test: `test_m5_one_row_for_each_state`.
10. The `MEASURE_ARGS` example: a test run passed the URL as one argument, and the tool refused `pm_app_dev` before any connection. The record and the spec state decision PM-129 A. Test: `test_central_instance_not_run`.
11. STE: "Nobody ran them." Test: `test_manual_section_simple_tense`.

Also in round 2: `test_burst_and_fail_closed_fail_the_run`. The reconnect burst of the API run failed twice in a row (section 5.2 of the record). The tool now exits with status 1 for it.

## Round 3

The Codex review of tip `fee117b` asked for 11 fixes. Each fix and its tests:

1. The reconnect step closes both ends of the socket with 1000, a close that the browser allows. Test: `test_spec_drop_and_miss_deadline`.
2. A missed paint is a sample entry, and the run goes on. The miss deadline starts at the acknowledgement. Tests: `test_one_miss_keeps_the_sample_valid`, `test_spec_drop_and_miss_deadline`.
3. An invalid sample gets no `pass`. The runner exits with status 1 for an invalid sample and for a valid sample over a threshold. Tests: `test_invalid_sample_has_no_pass`, `test_valid_sample_over_the_threshold_exits_1`.
4. The burst timings and count leave out the connections with no topic. Test: `test_burst_counts_only_connections_with_topics`.
5. The stall verdict uses the rows and the close reason of the stalled connection, and checks the 1-second deadline. Tests: `test_stall_report_all_bounds`, `test_stall_report_detects_a_bound_that_did_not_apply` (8 cases), `test_stall_of_another_connection_does_not_count`.
6. Each limit close needs its code: 1009 and 1008. Test: `test_limit_close_with_another_code_fails_the_run`.
7. A failed outbox attempt times only the lock statement. Tests: `test_failed_lock_timing_covers_the_lock_statement_only`, `test_failed_insert_is_not_a_lock_wait`.
8. The URL must name a `pm_measure` database. The fixture check needs the full FIX-02 size. Tests: `test_refuses_a_database_that_is_not_a_throwaway` (6 cases), `test_accepts_a_suffixed_throwaway_database`, `test_full_fix02_size`.
9. The recipes start with `@`. The output of both tools masks the password of a URL. The saved stack logs are not masked. Tests: `test_mask_hides_the_password`, `test_log_records_are_masked`, `test_runner_log_masks_passwords`, `test_makefile_targets`. A shell test with a password in the URL printed no command line and no password.
10. M4 states what the user sees during the drag and after the drop. Test: `test_m4_drag_can_finish`.
11. The record labels the reconnect timings exactly. One timing is the start of each save after the close. The other is the time from the start of each new connection to its last `subscribed`.

Also in round 3: `test_assumptions_and_burst_decision`. The record states the two workload values, and decision PM-131 B is in the record. David confirmed the two values on 2026-12-16.

## Round 4

The Codex review of tip `6f679a8` asked for these fixes (decision PM-133 B):

1. Finding 1: the move card comes from the server state. Test: `test_spec_round_4_rules`.
2. Finding 2: the reconnect time ends at the `subscribed` of the topic under test, after a close that the page confirmed. Test: `test_spec_round_4_rules`.
3. Finding 3: the stall access change starts from the rows of the stalled connection, with an exact label. Test: `test_stall_change_label` (3 cases).
4. Finding 4: an account that did not take part makes the run invalid. Tests: `test_absent_accounts_are_reported`, `test_absent_account_fails_the_run`, `test_absent_account_invalidates_the_sample`.
5. Finding 7: the AT-130 runner takes `--database-url` with the shared guard. Tests: `test_runner_refuses_a_database_that_is_not_a_throwaway` (4 cases), `test_runner_accepts_a_throwaway_database`, `test_external_fixture`, `test_shared_guard_matches_the_api_tool` (6 cases).
6. Finding 6 is a docs fix. A manual test connected the SQLAlchemy and psycopg path of `measure-live` to a throwaway container. It used `PGPASSWORD` and a URL with no password.
7. Findings 5, 8 and 9 are Follow-ups in the PR draft. The record wording of finding 9 is corrected.

## Round 5

The Codex review of tip `7d84d58` asked for these fixes:

1. Finding 1: the SQL client container runs with `--interactive`, so psql reads the SQL from its standard input. Test: `test_psql_container_reads_standard_input`. It runs the command of the runner in a real container, with `cat` in place of psql and no network. The SQL comes back, and without `--interactive` nothing comes back. It needs Docker, not a database.
2. Finding 2: the FIX-02 check and the sessions run before the API starts. Tests: `test_external_steps_check_before_the_api_starts`, `test_refused_fixture_never_starts_the_api`.
3. Finding 3: a URL or CA path with a line break or another control character is refused, never stripped. The env file holds the checked value. Tests: `test_control_character_refused` (5 cases, among them a URL with a second `PM_DATABASE_URL`), `test_control_character_in_the_ca_path_refused`, `test_env_file_holds_the_checked_url`, `test_shared_guard_refuses_control_characters` (7 cases).
4. Findings 4 to 6 and 8 are document fixes. The spec and this test plan use the corrected masking statement of the record.
5. David confirmed the two workload values on 2026-12-16. Test: `test_assumptions_and_burst_decision`.
6. The round 5 fixes change no tool path that gave a recorded number, so the measurements did not run again.
