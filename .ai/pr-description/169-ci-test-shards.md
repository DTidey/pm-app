## Summary

- Spec: `docs/specs/169-ci-test-shards.md`
- Test plan: `docs/test-plans/169-ci-test-shards.md`
- PR draft path: `.ai/pr-description/169-ci-test-shards.md`
- David's decision of 2027-01-01: speed up the CI `test` job with parallel shards. No new dependency. The full suite runs on every PR. No migration.
- Requirements covered: ARCHITECTURE.md 15.2 item 2 (P) and DEC-31.5 (C). No product behaviour changes.
- Behaviour change:
  - The `CI` workflow runs four kinds of job in parallel: `checks`, `pytest` (4 shards), `web`, and the summary job `test`.
  - The required check `test` now waits for the other jobs. It fails unless every other job passed.
  - Every test still runs on every PR and every push to `main`. No test is skipped, deselected or retried.
  - `make test` does not change.

## Changes

- `.github/workflows/ci.yml`:
  - `checks`: install, PR validator (pull requests only), `make lint`, `make security`.
  - `pytest`: matrix `shard: [1, 2, 3, 4]`, `fail-fast: false`. Each shard installs, finds out if it is the image shard, builds the image only then, and runs `make test-shard`.
  - `web`: `npm --prefix web ci`, Vitest, the web build and `check:no-eval`.
  - `test`: `needs: [checks, pytest, web]`, `if: always()`. It fails unless each result is `success`.
  - The action pins and `permissions: contents: read` stay. setup-node keeps `cache: npm`. setup-uv caches by default on GitHub-hosted runners.
- `.github/scripts/test_shards.py` (standard library): the split by file, longest first, with the timing table. The files that use the `images` fixture stay in one shard. `--needs-image` and `--timings-from` options.
- `.github/scripts/shard_timings.json`: the seconds of each test file, from a local full run.
- `Makefile`: the target `test-shard` with `--durations=25`. An empty file list fails.
- Tests:
  - New: `tests/test_shard_split.py` (the guard test and the script tests).
  - Changed: `tests/test_repo_config.py`. The old CI shape test pinned the one-job layout. It now checks the four jobs, the matrix, the image step and the summary step. A new test runs the summary step in bash for each bad result. The Makefile target list and recipes include `test-shard`.
- Docs: README.md ("CI test shards" and the target table) and CLAUDE.md (the command and the CI job layout).
- Packet files: the spec, the test plan, this draft, `docs/changelog/unreleased/169-ci-test-shards.md` and `log/169-ci-test-shards.md`.
- No application code, no application test assertion, no fixture, no migration and no new dependency.

## Tests

- [x] AC1: `ci.yml` has the jobs `checks`, `pytest`, `web` and `test`. The `pytest` job is a matrix of 4 shards with `fail-fast: false`. The job `test` needs every other job, runs with `if: always()` and fails unless every needed job succeeded. The PR validator runs on pull requests only. The workflow keeps `permissions: contents: read` and the action pins.
- [x] AC2: `test_shards.py` splits the test files by file. The split is deterministic and balanced with the committed timing table. A file that is not in the table gets the median weight. Each shard lists its files in `testpaths` order. Bad arguments fail with status 2.
- [x] AC3: For 4 shards, every test file that `pytest --collect-only` collects is in exactly one shard. The union of the shards equals that set and covers every path of `testpaths`. Each shard collects alone without an error.
- [x] AC4: `make test-shard SHARD=I SHARDS=N` runs pytest with `--durations=25` on the files of shard I. An empty file list fails. `make test` keeps its recipe.
- [x] AC5: The files that use the `images` fixture are in one shard. Only that shard builds the application image in CI.
- [x] AC6: The packet log records the local wall time of each shard, of the full pytest run and of a full `make test`, and the 25 slowest tests of the full run.
- [x] AC7: README.md and CLAUDE.md name the target `make test-shard` and describe the CI job layout.

Local measurement (6 CPUs, 8 GB, one run at a time, basetemp in `/dev/shm`):

| Run | Tests | Wall time |
|---|---|---|
| Shard 1 (image shard) | 1216 passed | 460 s |
| Shard 2 | 2432 passed | 433 s |
| Shard 3 | 1300 passed | 473 s |
| Shard 4 | 1479 passed | 501 s |
| Full `make test` | pytest 6427 passed in 1789 s, Vitest 2139 passed | 1871 s |

- The slowest shard takes 29 percent of the full pytest time. The log lists the 25 slowest tests.
- The first shard runs failed at collection. Both `conftest.py` files import as `conftest`, and name order loaded `tests/conftest.py` last. The script now prints each shard in `testpaths` order, as a full run collects. A new guard test collects each shard alone. No test changed.

### Security review

- [x] Security considerations were reviewed and updated in the linked spec
- [ ] Auth/authz behavior changed
- [ ] Input validation, data exposure, file access, network access, or dependencies changed
- Reviewer focus:
  - The summary job `test` fails on `failure`, `cancelled`, `skipped` and an empty result, so a broken shard never passes the required check.
  - The matrix number reaches the scripts through an environment variable.
  - No new action, no new package and no secret.

## Items for the approver

- Shard count: 4. A change needs only the matrix list and `--of 4` in `ci.yml`.
- The required check `test` stays, as the summary job. The ruleset needs no change. The new checks `checks`, `pytest (1)` to `pytest (4)` and `web` are not required checks. `test` covers them.
- The measured local shard times: 460 s, 433 s, 473 s and 501 s, against 1,789 s for the full pytest run (see "Tests").
- The real CI time of each job is known only after the first run on GitHub.

## Open risks

- The timing table ages as tests change. A new file gets the median time. Refresh the table when the shards drift apart (README.md, "CI test shards").
- Each job installs the dependencies again. The caches of setup-uv and setup-node keep this short, but the total runner minutes grow.
- The parallel jobs save the same setup-uv cache key. Only the first save wins. The others log a warning and do not fail.

## Not in this PR (Follow-ups)

- The `at108` account switch tests are unstable under host load, on main too (packet 164 log). This packet changes no application, web or e2e file.
- ARCHITECTURE.md 15.2: record the CI job layout of packet 169 in a later architecture sync.
- The 25 slowest tests in `log/169-ci-test-shards.md` are candidates for a separate speed packet.
- Refresh `.github/scripts/shard_timings.json` from the JUnit report of a real CI run, if the GitHub runner times differ from the local times.
- On the first CI run, confirm that no job fails on the shared setup-uv cache save. The setup-uv README says that a losing save only logs a warning.

## Checks

| Check | Result |
|---|---|
| `make lint` | Pass |
| `make test` | Pass: pytest 6427 passed, Vitest 2139 passed in 94 files, the web build and the no-eval check |
| `make security` | Pass: Bandit no issue, pip-audit no known vulnerability, npm audit 0 in `web/` and `e2e/` |
| `make changelog-check` | Pass: 23 fragment files |
| actionlint 1.7.12 on `ci.yml` | Pass |
| `make test-shard SHARD=1..4 SHARDS=4` | Pass, all four shards |
| `flock /dev/shm/pm-e2e.lock make e2e-dev` | Full run: 160 passed, 2 failed (`at108-account-switch` and `at108-first-frame` account switch, both at the Dex sign-in wait). Rerun of the `at108` project alone: 52 passed, 0 failed |
| `validate_pr.py` (base `b5d2796f`, head the final commit) | Pass |
