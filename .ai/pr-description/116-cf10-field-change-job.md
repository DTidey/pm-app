## Summary

- Spec: `docs/specs/116-cf10-field-change-job.md`
- Test plan: `docs/test-plans/116-cf10-field-change-job.md`
- PR draft: `.ai/pr-description/116-cf10-field-change-job.md`
- Follow-up items of packets 110 and 112, which David approved.
- Live check size: a CF-10 check holds its task IDs as 16 bytes each. The outbound queue counts them toward its byte ceiling. One 50,000-ID check holds 0.80 MB, not 5.80 MB, and counts 800,064 bytes, not 64.
- Check hash and equality: a SHA-256 digest of the IDs stands for them. A hash or a comparison of a 50,000-ID check takes less than 1 microsecond, not 2.5 to 3.1 ms. Which checks are equal does not change.
- Three review points of #175:
  - the comment of the three-runs budget test
  - a test for the "every state" edge case
  - the option ID pattern on the removal route.

## Changes

- `api/src/pm/live/checks.py`: `TaskIds` (compact IDs with a digest), `NO_TASKS` and `unpacked()`. `Check.changed` is a `TaskIds`. `changes_pass()` rebuilds the IDs for `reads_any()` in parts of 5,000, with a loop turn after each part.
- `api/src/pm/live/outqueue.py`: `check_bytes()` counts 64 bytes and 16 bytes for each CF-10 task ID. `Queued.check_cost` and `Queued.cost` use it. Over the ceiling, the refetch with the largest check cost collapses first.
- `api/src/pm/live/fanout.py`: one `TaskIds` for each CF-10 group, shared by its board checks.
- `api/src/pm/modules/fields/router.py`: `option_id` uses `Path(max_length=16, pattern=OPTION_ID_PATTERN)`.
- `api/tests/test_live_check_size.py`: 10 new tests.
- `api/tests/test_field_change_api.py`: `test_malformed_option_id_rejected` (5 cases) and `test_organisation_change_reaches_every_state`.
- `api/tests/test_field_change_recovery.py`: the comment of `test_three_runs_across_two_job_ids_end_failed` only.
- `api/tests/test_field_change_live.py`: the expected checks use `TaskIds.of()`.
- `docs/specs/028-live-subscriptions.md`: one dated amendment line under round 4 for the check count.
- Packet documents: spec, test plan, this draft, `log/116-cf10-field-change-job.md` and the changelog fragment.

## Tests

- Before and after, one 50,000-ID check on this host:

| Measure | Before | After |
|---|---|---|
| Memory of one retained check | 5.80 MB | 0.80 MB |
| Bytes that the queue counts | 64 | 800,064 |
| First hash of a new check | 2.5 ms | 0.9 microseconds |
| Comparison of two equal checks | 2.8 ms each time | 0.4 microseconds |
| Dictionary lookup with an equal, distinct check | 3.1 ms | 1.3 microseconds |
| Build of the check at fan-out, once for each group | 0 | 5.6 ms |
| IDs for the `EXISTS` query, for each recipient check | 0 | 39 ms, in parts of about 3.5 ms |

- `test_largest_check_cost_collapses_first` failed with the old sort key. `test_malformed_option_id_rejected` failed with the old `Path(max_length=16)`.
- The live, queue, screen and CF-10 test files pass: 54 tests in the first run.

## Acceptance criteria

- [x] AC1: The outbound queue counts each retained check as 64 bytes and 16 bytes for each CF-10 task ID. A retained 50,000-ID check holds less than 1 MB. Pending 50,000-ID frames fold at the ceiling, and the queue stays within it. A team fold over the ceiling closes the connection as a slow client. Over the ceiling, the refetch with the largest check cost collapses first. The `EXISTS` query gets the same IDs in the same order, and the event loop gets a turn after each 5,000 IDs.
- [x] AC2: Two checks with the same IDs in the same order are equal and one dictionary key. Different IDs, another order or another scope give a different check. After creation, a hash and a comparison of a 50,000-ID check take constant time.
- [x] AC3: The comment of `test_three_runs_across_two_job_ids_end_failed` says what the test models and why `runs` ends at 4. The run-count code does not change.
- [x] AC4: An organisation field change converts a Done and archived task in a Closed project, and a task of an archived project. Each gets its activity entry.
- [x] AC5: A malformed option ID in the option removal path gets `422` and starts no change. A well-formed unknown option ID still gets `404`.

## Security review

- No permission, migration, setting or dependency change. The access rules of each check are the same.
- Which checks are equal does not change, so the screen, the merge and the fold decide as before.
- The route now checks the option ID path parameter against `OPTION_ID_PATTERN` before the service reads it.
- The digest stays in the server. It never goes into a frame or a log.
- The pending ceiling now bounds the memory of pending CF-10 checks. The checks of ready items still count toward no limit, as before.

## Items for the approver

- A slow team board watcher with three pending 50,000-ID frames now closes as a slow client. A team fold never collapses (packet 081), so the existing fail-closed path applies. Before this packet, the fold kept about 17 MB and the connection stayed open. The alternative is to treat a too-large change like the 64-change bound of a team fold. That is a new rule, so this packet does not make it.
- Spec 028 round 4 said "64 bytes" for each check. This packet keeps the 64 bytes and adds 16 bytes for each CF-10 task ID. Spec 028 has a dated amendment line for it. The rule is New, not C or P.
- `unpacked()` adds about 39 ms of CPU for each recipient check of a 50,000-ID group. It runs in parts of about 3.5 ms.
- `unpacked()` gives the loop a turn with `asyncio.sleep(0)` while its caller holds a database transaction. In the hand-off path, that transaction holds the row lock. On a busy loop, the lock can stay longer than the CPU work alone takes. This packet does not change that path.

## Not in this PR (Follow-ups)

- The checks of ready items count toward no limit, before and after this packet. A count of them changes the slow-client closure of spec 028.
- A text array with a cast in SQL avoids the `uuid.UUID` objects for `reads_any()`. It changes the statement that packet 112 measured.
- The field list refetch while a change is active (web).

## Checks

- `make lint`: passed (ruff check, ruff format, mypy strict, import-linter, tsc, ESLint)
- `make test`: pytest 5353 passed in 1,689 seconds. Vitest 1532 of 1533 passed. `src/CloseOutFocus.test.tsx` ("a Move to on the narrow view gives the focus to the column selector") failed under a load average of about 10. Rerun alone 5 times, it failed 4 times and passed once. This packet changes no web file, and `web/` is the same as `origin/main`. The web build and the no-eval check, run after it, passed
- Vitest `src/CloseOutFocus.test.tsx`, 5 runs alone on each side at a load average of about 2:
  - `origin/main` (`db2de8c`), from `git archive` with the same `node_modules`: 3 of 5 runs failed.
  - This branch: 1 of 5 runs failed.
  - Each failure is the same test. The failure is therefore on `main` already, and it depends on timing.
- `make security`: passed. Bandit, pip-audit and npm audit in `web/` and `e2e/` found no known vulnerability
- `make changelog-check`: passed (50 fragments)
- `flock /dev/shm/pm-e2e.lock make e2e-dev`: passed, 142 of 142 in 13.1 minutes. The cleanup left no container, network, volume, image tag or folder
- `.github/scripts/validate_pr.py` with a fake event (base `origin/main`, head `HEAD`): passed

Generated with [Claude Code](https://claude.com/claude-code)
