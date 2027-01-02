# Test Plan: ci-test-shards

Path: `docs/test-plans/169-ci-test-shards.md`

## What changed

- The `CI` workflow runs the jobs `checks`, `pytest` (4 shards), `web` and the summary job `test` in parallel.
- `.github/scripts/test_shards.py` splits the pytest files into shards with the timing table `.github/scripts/shard_timings.json`.
- `make test-shard SHARD=I SHARDS=N` runs one shard with `--durations=25`.
- `make test` does not change.

## Acceptance tests (06)

This packet changes CI and test tooling only. No acceptance test (`AT-nn`) of `docs/requirements/06-delivery-and-acceptance.md` covers it. The existing tests of every acceptance test still run in CI, in one of the four shards.

## Acceptance criteria coverage

- AC1: `tests/test_repo_config.py`:
  - `test_ci_workflow_shape`: the job list, the triggers, the permissions, and no job name.
  - `test_ci_checks_job`: the install, the PR validator on pull requests only, `make lint`, `make security`.
  - `test_ci_pytest_job`: the matrix, `fail-fast: false`, the steps and the environment variable `SHARD`.
  - `test_ci_web_job`: the web steps are the last three commands of the `make test` recipe.
  - `test_ci_summary_job`: `needs`, `if: always()` and the step text.
  - `test_adversarial_summary_fails_unless_all_succeed`: the step text runs in bash and fails for each bad result.
  - `test_adversarial_ci_setup_uv_literal_detected`: the setup-uv tag check now reads the `checks` job.
- AC2: `tests/test_shard_split.py`: `test_split_is_deterministic`, `test_shard_files_in_testpath_order`, `test_split_is_balanced`, `test_unknown_file_gets_the_median_weight`, `test_cli_prints_the_shard`, `test_adversarial_bad_arguments_fail`, `test_adversarial_new_files_discovered`, `test_timings_from_junit`, `test_adversarial_junit_unknown_file_fails`.
- AC3: `tests/test_shard_split.py`: `test_shards_partition_the_collected_files`, `test_each_shard_collects_alone`, `test_split_covers_every_testpath`, `test_adversarial_partition_problems_detected`.
- AC4: `tests/test_repo_config.py::test_makefile_targets` pins the `test-shard` and `test` recipes. The four local shard runs use the target.
- AC5: `tests/test_shard_split.py`: `test_image_files_share_one_shard`, `test_adversarial_image_fixture_detection`. `tests/test_repo_config.py::test_ci_pytest_job` checks the `if` of the image build.
- AC6: the measurement section of `log/169-ci-test-shards.md`.
- AC7: `tests/test_workflow_docs.py::test_claude_md_names_every_make_target` and review of README.md.

## Adversarial cases

1. A missing, a duplicated and an extra file each give one partition problem (`test_adversarial_partition_problems_detected`).
2. A new folder with `test_*.py` and `*_test.py` files is found. Files under `node_modules`, a hidden folder and `build` are not (`test_adversarial_new_files_discovered`).
3. An async test, a keyword-only parameter and a fixture that takes `images` count as image users. A variable and a string named `images` do not (`test_adversarial_image_fixture_detection`).
4. Shard 0, shard 5 of 4, a count of 0, a missing `--of` and a text shard number fail with status 2 (`test_adversarial_bad_arguments_fail`).
5. A JUnit class name without a test file fails with its name (`test_adversarial_junit_unknown_file_fails`).
6. A shard in name order fails to collect, because `tests/conftest.py` loads last. `test_each_shard_collects_alone` runs each shard alone, so this order fails the guard.
7. A `failure`, `cancelled`, `skipped` or empty result of each needed job fails the summary step (`test_adversarial_summary_fails_unless_all_succeed`).

## Commands

```bash
uv run pytest tests/test_shard_split.py tests/test_repo_config.py -q
make test-shard SHARD=1 SHARDS=4
make lint
make test
make security
```
