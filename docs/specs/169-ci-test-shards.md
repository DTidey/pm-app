# Parallel test shards in CI

**Spec file:** `docs/specs/169-ci-test-shards.md`  
**Spec slug:** ci-test-shards  
**Status:** In Progress  
**Owner:** DTidey  
**Date:** 2027-01-01

## Problem statement

- The CI `test` job takes about 29 minutes. Its `Test` step (`make test`) takes 28 of them.
- pytest runs about 6,400 tests in one process against one PostgreSQL 17 test container.
- David decided on 2027-01-01 to speed up the job with parallel shards. The decision has these conditions:
  - No new dependency.
  - The full suite runs on every pull request and on every push to `main`.
  - The packet has its own PR and no migration.
- The required status check `test` of the ruleset `protect-main` must stay.

## Requirements covered

This packet changes CI and test tooling only. It implements no product requirement.

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| ARCHITECTURE.md 15.2 item 2 | P | docs/ARCHITECTURE.md | The unit and integration tests still run in CI with PostgreSQL 17 through testcontainers. They run in four parallel jobs now |
| DEC-31.5 | C | 07-decision-register | Each shard uses its own PostgreSQL 17 test container. There is no database container |

## Scope

In scope:

- `.github/workflows/ci.yml`: the jobs `checks`, `pytest` (a matrix of 4 shards), `web` and the summary job `test`.
- `.github/scripts/test_shards.py` and its timing table `.github/scripts/shard_timings.json`.
- The Makefile target `test-shard`.
- The guard test `tests/test_shard_split.py`, and the CI and Makefile shape tests in `tests/test_repo_config.py`.
- README.md and CLAUDE.md: the new target and the job layout.
- A local measurement of each shard and of the full `make test`.

Out of scope / non-goals:

- A change to application code, to a test assertion of the application or to a fixture.
- Faster individual tests. The log lists the 25 slowest tests only.
- Test selection by changed files, skips, retries or flaky marks.
- The workflows `E2E`, `CodeQL`, `PR Title Check` and the Dependabot workflows.
- A new Python or npm package, for example pytest-xdist or pytest-split.
- A change to the requirement documents, the register, ARCHITECTURE.md or an ADR.

## Assumptions

- Each GitHub Actions job runs on its own runner with its own Docker daemon. Each shard therefore gets its own test container from `api/tests/conftest.py`.
- No test depends on state that another test file leaves. The local shard runs check this assumption.
- The files that use the session fixture `images` of `tests/conftest.py` build four Dockerfile targets. One shard builds them once if these files stay together.

## Proposed behavior / API

### Public interface

- `.github/scripts/test_shards.py` (standard library only):
  - `--shard I --of N` prints the test files of shard I, one per line.
  - `--shard I --of N --needs-image` prints `true` when shard I holds the files that use the `images` fixture, else `false`.
  - `--timings-from JUNIT` rewrites the timing table from the JUnit report of a full pytest run.
- `make test-shard SHARD=I SHARDS=N` runs `pytest --durations=25` with the files of shard I.
- `make test` does not change.

### The split

- The script finds the test files under every path of the pytest `testpaths`. It uses the pytest default file names `test_*.py` and `*_test.py` and skips the pytest default skipped folders.
- The files that use the `images` fixture form one unit. Each other file is a unit.
- The script sorts the units by weight, the largest first, then by name. Each unit goes to the shard with the least load. On a tie, it goes to the lowest shard number.
- The weight of a file is its time in the timing table. A file that is not in the table gets the median time of the table.
- Each shard prints its files in `testpaths` order, then by name, as a full run collects them. Both `conftest.py` files import as the module `conftest`. pytest loads the conftest of each argument in order, and the `api/tests` files import from the one loaded last.

### The CI jobs

| Job | Steps |
|---|---|
| `checks` | Install, PR validator (pull requests only), `make lint`, `make security` |
| `pytest` | Matrix `shard: [1, 2, 3, 4]`, `fail-fast: false`. Install, find the image shard, build the image (image shard only), `make test-shard` |
| `web` | `npm --prefix web ci`, `npm --prefix web test`, the web build, `check:no-eval` |
| `test` | `needs` every other job, `if: always()`. Fails unless every needed job reports `success` |

- The jobs keep the action pins of the old workflow and `permissions: contents: read`.
- setup-node keeps `cache: npm`. setup-uv caches by default on GitHub-hosted runners.

### Inputs / outputs

- Inputs: the shard number and count, `pyproject.toml`, the test files and the timing table.
- Outputs: a list of test file paths, or `true` or `false`.
- Error handling:
  - A shard number outside 1 to N, a count below 1 or a missing option exits with status 2 and an argparse message.
  - A JUnit class name without a test file raises `ValueError` with the class name.
  - An empty file list fails `make test-shard`, so a failed split never runs the whole suite.

### Examples

```bash
make test-shard SHARD=1 SHARDS=4
uv run python .github/scripts/test_shards.py --shard 3 --of 4 --needs-image
```

## Acceptance criteria

- AC1: `ci.yml` has the jobs `checks`, `pytest`, `web` and `test`. The `pytest` job is a matrix of 4 shards with `fail-fast: false`. The job `test` needs every other job, runs with `if: always()` and fails unless every needed job succeeded. The PR validator runs on pull requests only. The workflow keeps `permissions: contents: read` and the action pins.
- AC2: `test_shards.py` splits the test files by file. The split is deterministic and balanced with the committed timing table. A file that is not in the table gets the median weight. Each shard lists its files in `testpaths` order. Bad arguments fail with status 2.
- AC3: For 4 shards, every test file that `pytest --collect-only` collects is in exactly one shard. The union of the shards equals that set and covers every path of `testpaths`. Each shard collects alone without an error.
- AC4: `make test-shard SHARD=I SHARDS=N` runs pytest with `--durations=25` on the files of shard I. An empty file list fails. `make test` keeps its recipe.
- AC5: The files that use the `images` fixture are in one shard. Only that shard builds the application image in CI.
- AC6: The packet log records the local wall time of each shard, of the full pytest run and of a full `make test`, and the 25 slowest tests of the full run.
- AC7: README.md and CLAUDE.md name the target `make test-shard` and describe the CI job layout.

## Security considerations

- Auth/authz impact: none. No application code changes.
- Input handling or injection risk:
  - The workflow passes the matrix number through an environment variable, not through an expression inside the script text.
  - The script accepts integers only for `--shard` and `--of`.
  - The JUnit parser reads a local report that a developer creates. Bandit B405 and B314 carry a `nosec` comment for this reason.
- Secrets or credential handling: none. The workflow keeps `permissions: contents: read` and uses no secret.
- Data exposure or privacy impact: none.
- File system access impact: the script reads `pyproject.toml` and the test files. Only `--timings-from` writes, and only the timing table.
- Network or external service impact: four pytest runners and one web runner in place of one runner. Each pulls the same images as before.
- Dependency or supply-chain impact: no new package and no new action. The actions keep their pins.
- Security notes for reviewers/testers: the summary job `test` must fail on `failure`, `cancelled` and `skipped`, so a broken shard never passes the required check.

## Edge cases

- A new test file that is not in the timing table gets the median weight.
- A new test folder under a testpath is found.
- A test file under a pytest skipped folder, for example `node_modules` or a hidden folder, is not found, as in pytest.
- A new test that takes the `images` fixture joins the image unit.
- A needed job that is cancelled or skipped fails the summary job.
- A shard whose split fails does not run the whole suite.

## Test guidance

- AC1 -> `tests/test_repo_config.py`: `test_ci_workflow_shape`, `test_ci_checks_job`, `test_ci_pytest_job`, `test_ci_web_job`, `test_ci_summary_job`, `test_adversarial_summary_fails_unless_all_succeed`
- AC2 -> `tests/test_shard_split.py`: `test_split_is_deterministic`, `test_shard_files_in_testpath_order`, `test_split_is_balanced`, `test_unknown_file_gets_the_median_weight`, `test_cli_prints_the_shard`, `test_adversarial_bad_arguments_fail`, `test_adversarial_new_files_discovered`, `test_timings_from_junit`, `test_adversarial_junit_unknown_file_fails`
- AC3 -> `tests/test_shard_split.py`: `test_shards_partition_the_collected_files`, `test_each_shard_collects_alone`, `test_split_covers_every_testpath`, `test_adversarial_partition_problems_detected`
- AC4 -> `tests/test_repo_config.py::test_makefile_targets`, and the local shard runs
- AC5 -> `tests/test_shard_split.py`: `test_image_files_share_one_shard`, `test_adversarial_image_fixture_detection`, and `tests/test_repo_config.py::test_ci_pytest_job`
- AC6 -> `log/169-ci-test-shards.md`
- AC7 -> `tests/test_workflow_docs.py::test_claude_md_names_every_make_target`, and review

## Decision log

- 2027-01-01: Four shards, split by file with a committed timing table. The script uses the standard library only, because David ruled out a new dependency.
- 2027-01-01: The job `test` stays as the summary job, because the ruleset and the Hermes tooling read the check `test`.
- 2027-01-01: The image tests stay in one shard, found from the `images` fixture parameter. Only that shard builds the image.
