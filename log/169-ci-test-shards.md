# Packet 169: parallel test shards in CI

## 2027-01-01: the job layout

- Four jobs run in parallel: `checks`, `pytest` (matrix of 4), `web` and the summary job `test`.
- The ruleset and the Hermes tooling read the check `test`. So `test` stays, as a job that needs the other three jobs, runs with `if: always()` and fails unless each result is `success`.
- `if: always()` matters: without it, a failed shard makes GitHub skip `test`, and a skipped required check counts as passed.
- The summary step reads the results from environment variables. A `cancelled`, `skipped` or empty result fails it, as `failure` does.
- No job sets `name`, so GitHub reports `checks`, `pytest (1)` to `pytest (4)`, `web` and `test`.
- The `pytest` shards install the web packages too (`make sync`). `tests/test_web_config.py` runs Node with ESLint from `web/node_modules`, and `tests/test_e2e_measure.py` runs Node.
- The `web` job needs no Python, so it has no setup-uv step.

## 2027-01-01: caches

- setup-node keeps `cache: npm` with `web/package-lock.json` in every job that installs the web packages.
- setup-uv v10.4.2 has `enable-cache: auto`. This enables the cache on GitHub-hosted runners for `pull_request` and `push`. The default cache glob includes `uv.lock`. So the workflow sets no extra input.
- The five jobs with setup-uv use the same cache key. The setup-uv README says that the first save wins and the other saves fail with a 409 warning. The warning does not fail the job. A `cache-suffix` for each job stores five copies of the same cache, so the packet keeps one key.

## 2027-01-01: the split

- pytest-xdist and pytest-split are new dependencies, so David's decision rules them out. The script uses the standard library only.
- The script finds the files itself, with the pytest default names and skipped folders. It does not import pytest, so CI can call it before any test setup. The guard test compares the result with `pytest --collect-only`, so a new pytest option that changes collection fails the guard.
- `testpaths` is `["tests", "api/tests"]`. `spikes/` is not in `testpaths`, so the shards do not run the spike tests, as `make test` does not.
- Longest first with ties to the lowest shard number is deterministic and stays within one file of the mean load.
- A file that is not in the table gets the median time of the table. A fixed default goes stale when the table changes.
- The timing table holds the JUnit time of each file. The JUnit time includes setup and teardown, so the first database test of a file carries the start of the session test container. Each shard starts its own container, so this cost is real for each shard.
- `--timings-from` reads the JUnit class name (xunit2, the pytest default) and finds the file by the longest existing path. An unknown class name fails, so the table never holds a wrong path.
- The Makefile recipe checks for an empty file list. Without the check, a failed split gives `pytest --durations=25` with no file, and pytest then runs the whole suite and hides the failure.
- `SHARD` and `SHARDS` are Make text, as in `make test`. CI passes fixed numbers through an environment variable. The script refuses all but integers in range.

## 2027-01-01: the file order of a shard

- The first local run of the four shards failed at collection in every shard: `ImportError: cannot import name 'ALEMBIC_INI' from 'conftest'` (and `RUNTIME_ROLE`).
- Cause: `tests/conftest.py` and `api/tests/conftest.py` both import as the module `conftest` (the default `prepend` import mode). 35 files in `api/tests/` use `from conftest import ...`. No file in `tests/` does.
- pytest loads the conftest of each command-line argument at startup, in argument order. The module `conftest` is then the one loaded last. The script printed the files in name order, so `api/tests/...` came first and `tests/conftest.py` won.
- A full run collects `tests` before `api/tests`, the `testpaths` order, so `api/tests/conftest.py` is loaded last and the imports work.
- Fix in the script, not in the tests: each shard lists its files in `testpaths` order, then by name. No test or conftest changes.
- New guard: `test_each_shard_collects_alone` runs `pytest --collect-only` on each shard and fails on a collection error. The old name order fails it (16 errors for shard 1).

## 2027-01-01: the Docker image

- `tests/conftest.py` has the session fixture `images`. It builds the four Dockerfile targets once per pytest process.
- `tests/test_container_image.py`, `tests/test_database_ca.py` and `tests/test_proxy_image.py` use it. When they are in different shards, each of those shards builds the four targets.
- The script finds these files from the fixture parameter with `ast`, not from a list. They form one unit, so one shard builds the images. `--needs-image` tells CI which shard that is, and only that shard runs `docker build --tag pm-app:ci .` to warm the build cache.
- `api/tests/test_dex_sign_in.py` runs the pinned Dex image and builds nothing. `api/tests/docker_gate.py` only checks for a Docker daemon. Every runner has Docker, so these files can go in any shard.

## 2027-01-01: the changed CI tests

- `tests/test_repo_config.py::test_ci_workflow_shape` pinned the one-job layout and the old step list. This packet changes that layout, so the test changes with it. It checks the workflow, not the application.
- The setup-uv tag check of packet 020 now reads the `checks` job. `tests/test_e2e_workflow.py` reads every job of `ci.yml`, so it needs no change.
- `tests/test_e2e_runner.py` still finds no `e2e` text in `ci.yml`.

## 2027-01-01: local measurement

Host: 6 CPUs and 8 GB of memory, with other jobs running. Each run used `UV_NO_SYNC=1` and a basetemp in `/dev/shm/p169`. The runs went one at a time.

| Run | Files | Tests | Table seconds | Wall time |
|---|---|---|---|---|
| Shard 1 (image shard) | 73 | 1216 passed | 434 | 460 s (7 min 40 s) |
| Shard 2 | 105 | 2432 passed | 434 | 433 s (7 min 13 s) |
| Shard 3 | 72 | 1300 passed | 434 | 473 s (7 min 53 s) |
| Shard 4 | 71 | 1479 passed | 432 | 501 s (8 min 21 s) |
| Full `pytest`, before the new tests | 320 | 6384 passed | | 1748 s (29 min 8 s) |
| Full `make test`, final | 321 | 6427 passed (pytest 1789 s), Vitest 2139 passed in 94 files | | 1871 s (31 min 11 s) |

- The four shards ran 6,427 tests. The full timing run ran 6,384, because it started before the 43 new tests of this packet (27 in `tests/test_shard_split.py` and 16 in `tests/test_repo_config.py`).
- The slowest shard took 29 percent of the full pytest time. In CI, each job also pays the checkout, the install from the cache and the container pull.
- Each shard starts its own PostgreSQL container, so the sum of the shard times (1,867 s) is a little more than one full run.
- The shard split of the table seconds is within 2 seconds. The wall times differ by up to 68 seconds, from host load and from the container start of each shard.

## 2027-01-01: the 25 slowest tests of the full run

The full local pytest run (`--durations=25`, basetemp in `/dev/shm`) gave these times. This packet changes none of them. They are candidates for a later speed packet.

| Seconds | Phase | Test |
|---|---|---|
| 19.56 | call | `api/tests/test_live_examine_pacing.py::test_examine_yields_every_budget_when_all_close` |
| 18.13 | call | `tests/test_proxy_image.py::test_adversarial_replaced_upstream_reached` |
| 16.69 | call | `api/tests/test_scale_load.py::test_full_size_run` |
| 16.56 | call | `api/tests/test_live_examine_pacing.py::test_old_scopes_are_paced` |
| 16.22 | call | `api/tests/test_field_change_recovery.py::test_value_writes_wait_bounded_while_job_holds_locks` |
| 13.50 | call | `api/tests/test_live_deadlines.py::test_other_tab_extends` |
| 13.50 | call | `api/tests/test_field_change_process.py::test_sigkill_on_every_claim_ends_failed` |
| 11.44 | setup | `tests/test_container_image.py::test_image_user_is_not_root` (the image build of the `images` fixture) |
| 9.25 | call | `api/tests/test_live_close_first.py::test_socket_closes_under_pool_contention` |
| 9.02 | call | `api/tests/test_live_access_engine.py::test_connections_reopen_after_loss` |
| 8.72 | call | `api/tests/test_scale_fields.py::test_skew` |
| 8.55 | call | `api/tests/test_live_watch_order.py::test_refetch_only_for_inbox_before_change` |
| 8.54 | call | `api/tests/test_live_close_first.py::test_timer_bound_does_not_wait_for_cancel` |
| 8.44 | call | `api/tests/test_field_change_recovery.py::test_job_with_disclosure_lock_held` |
| 8.38 | call | `api/tests/test_scale_profile.py::test_scaled_profile_counts` |
| 8.24 | call | `api/tests/test_live_close_first.py::test_socket_closes_before_query_cancel` |
| 8.17 | call | `api/tests/test_team_board_refetch.py::test_ac10_at107_archive_then_grant_loss_refetches[bulk]` |
| 8.16 | call | `api/tests/test_team_board_refetch.py::test_ac10_at107_archive_then_restricted_refetches` |
| 8.15 | call | `api/tests/test_team_board_refetch.py::test_ac10_at107_archive_then_grant_loss_refetches[single]` |
| 8.15 | call | `api/tests/test_scale_profile.py::test_full_profile_counts` |
| 8.13 | call | `api/tests/test_field_change_recovery.py::test_stopped_worker_loses_session_within_idle_timeout` |
| 8.11 | call | `api/tests/test_bulk_concurrency.py::test_timeouts_with_disclosure_lock_held[change_team]` |
| 8.10 | call | `api/tests/test_bulk_concurrency.py::test_timeouts_with_disclosure_lock_held[replace_assignee]` |
| 8.09 | call | `api/tests/test_project_archive_live.py::test_timeouts_with_disclosure_lock_held[restore]` |
| 8.09 | call | `api/tests/test_field_change_process.py::test_sigstop_attempt_then_resume` |

- The slowest 25 tests add up to about 270 seconds of the 1,744 seconds. The suite is slow because of its size, about 6,400 tests, not because of a few tests.
- Several tests near 8 seconds wait for a lock or idle timeout by design.

## 2027-01-01: the browser smoke test

- The full `make e2e-dev` run gave 160 passed and 2 failed. Both failures are AT-108 account switch tests: `at108-account-switch.spec.ts:54` and `at108-first-frame.spec.ts:210`. Both waited 20 s for the signed-in text after the Dex sign-in of user B.
- A rerun of the `at108` project alone (`run_e2e.py -- --project at108`) gave 52 passed and 0 failed, the two tests included.
- This packet changes no application, web or e2e file, so the stack is the same as on main. Packet 164 recorded the same `at108` sign-in failures on main under host load.

## 2027-01-01: review round 2

- The review approved with nits. Three log sentences used a modal verb for possibility, against the documentation style of AGENTS.md. They now use the present tense.
- A grep of the lines that this branch adds to Markdown files found no other modal verb of possibility.
- The docstring of `uses_image_fixture` now says that only a parameter counts. A test that uses `usefixtures` or `getfixturevalue` builds the images again in its own shard. That is slower, not wrong.
- The PR draft follow-ups have no stray blank line and a new item: check the shared setup-uv cache save on the first CI run.
- This round changes only Markdown and one docstring. The round 1 results of `make test` (pytest 6427 passed, Vitest 2139 passed), `make security` (pass) and `make e2e-dev` therefore stay valid. The e2e run gave 160 passed and 2 `at108` failures, and the `at108` rerun gave 52 passed.
