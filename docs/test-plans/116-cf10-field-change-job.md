# Test Plan: cf10-field-change-job

**Spec:** `docs/specs/116-cf10-field-change-job.md`

## What changed

- `api/src/pm/live/checks.py`: `TaskIds` holds the task IDs of a CF-10 check as 16 bytes each, with a SHA-256 digest for hash and equality. `unpacked()` gives the IDs back for the `EXISTS` query in parts.
- `api/src/pm/live/outqueue.py`: `check_bytes()` and `Queued.check_cost`. Over the ceiling, the refetch with the largest check cost collapses first.
- `api/src/pm/live/fanout.py`: a CF-10 group builds one `TaskIds` for its board checks.
- `api/src/pm/modules/fields/router.py`: the option ID path parameter uses `OPTION_ID_PATTERN`.
- `api/tests/test_field_change_recovery.py`: the comment of `test_three_runs_across_two_job_ids_end_failed`. The test code does not change.
- New tests in `api/tests/test_live_check_size.py` and `api/tests/test_field_change_api.py`.

## Acceptance tests (06)

| AT | Part in this packet | Tests |
|---|---|---|
| AT-58 | An organisation field conversion keeps the values of tasks in every state. A malformed option ID in an option removal is refused | `test_organisation_change_reaches_every_state`, `test_malformed_option_id_rejected` (5 cases) |
| AT-60 | One activity entry for each converted task, also for a closed task and a task of an archived project | `test_organisation_change_reaches_every_state` |
| AT-120 | An organisation field is not a project field, so an archived project does not stop its job | `test_organisation_change_reaches_every_state` |

The live queue changes have no AT of their own. They keep the bounds of spec 028 and the frame rules of spec 065 section g.

## Acceptance criteria coverage

| AC | Tests |
|---|---|
| AC1 | `test_check_memory`, `test_check_counts_its_ids`, `test_big_checks_fold_at_the_ceiling`, `test_big_team_fold_closes_as_slow_client`, `test_largest_check_cost_collapses_first`, `test_unpacked_gives_turns`, `test_live_queue_bounds.py`, `test_live_team_queue.py`, `test_field_change_live.py` |
| AC2 | `test_equal_ids_give_one_key`, `test_no_ids_is_the_default`, `test_partial_id_refused`, `test_hash_and_equality_take_constant_time` |
| AC3 | `test_three_runs_across_two_job_ids_end_failed`, review of its comment |
| AC4 | `test_organisation_change_reaches_every_state` |
| AC5 | `test_malformed_option_id_rejected` (5 cases), `test_option_removal_requests` |

## Tests

- `test_equal_ids_give_one_key`: two checks with the same 1,000 IDs, built from different `uuid.UUID` objects, are equal, have one hash and make one dictionary key. A changed last ID, the reverse order and a check without a scope are different.
- `test_hash_and_equality_take_constant_time`: the best of 7 runs of 2,000 calls, on a 50,000-ID check and on a one-ID check.
  - The work is a hash of a new `Check` and a comparison of two equal checks.
  - The 50,000-ID work costs at most 10 times the one-ID work, plus 5 microseconds.
- `test_check_memory`: `tracemalloc` measures one 50,000-ID check. It holds less than 900,000 bytes. The expected size is 800,000 bytes and a small overhead.
- `test_check_counts_its_ids`: a check without IDs counts 64 bytes. A 50,000-ID check counts 64 bytes and 800,000 bytes. The queue adds that cost to `pending_bytes`.
- `test_big_checks_fold_at_the_ceiling`: three pending 50,000-ID frames of one project board. Two queue. The third folds into a `view.refetch`, which keeps the topic check only. The queue stays within the ceiling less the reserve.
- `test_unpacked_gives_turns`: `unpacked()` gives back 50,000 IDs in order. A counter task gets at least 9 loop turns during it.
- `test_organisation_change_reaches_every_state`: an organisation number field with a value on two tasks. One task is Done and archived in a project with the status `completed`. The other is in the archived Intranet refresh project. The conversion to text gives `"3"` and `"4.5"`, and each task has 2 activity entries.
- `test_malformed_option_id_rejected`: `422` with `loc` `["path", "option_id"]` and type `string_pattern_mismatch`. No outbox event, and the field has no active change. `opt_zzzzzz` still gets `404`.

## Adversarial cases

- `test_no_ids_is_the_default`: an empty list of IDs equals the default. A task check with an empty list equals one without it.
- `test_partial_id_refused`: 17 bytes raise `ValueError`.
- `test_big_team_fold_closes_as_slow_client`: three screened 50,000-ID team board frames. The third push returns false, so the connection closes as a slow client.
- `test_largest_check_cost_collapses_first`: three refetches with 5 small checks each, and a refetch with three 50,000-ID checks. Over the ceiling, only the big refetch collapses. With the old order by check count, all four collapsed.
- `test_malformed_option_id_rejected`: upper-case letters, 5 and 7 characters, a plain word, and the excluded letter `i`.

## Proof before the fix

- `test_largest_check_cost_collapses_first` failed with the old sort key: all four refetches collapsed.
- `test_malformed_option_id_rejected` failed with the old `Path(max_length=16)`. The request passed validation and reached the service.
- The AC1 and AC2 tests import `TaskIds`, which did not exist before this packet.

## Measurements

The log file gives the commands. One 50,000-ID check on this host:

| Measure | Before | After |
|---|---|---|
| Memory of one retained check | 5.80 MB | 0.80 MB |
| Bytes that the queue counts | 64 | 800,064 |
| First hash of a new check | 2.5 ms | 0.9 microseconds |
| Comparison of two equal checks | 2.8 ms each time | 0.4 microseconds |
| Dictionary lookup with an equal, distinct check | 3.1 ms | 1.3 microseconds |
| Build of the check at fan-out, once for each group | 0 | 5.6 ms |
| IDs for the `EXISTS` query, for each recipient check | 0 | 39 ms, in parts of about 3.5 ms |

## Commands

```bash
UV_NO_SYNC=1 PYTHONPATH=api/src uv run --no-sync pytest api/tests/test_live_check_size.py api/tests/test_live_queue_bounds.py api/tests/test_live_team_queue.py api/tests/test_field_change_live.py api/tests/test_field_change_api.py api/tests/test_field_change_recovery.py -q
make lint
make test
make security
make changelog-check
flock /dev/shm/pm-e2e.lock make e2e-dev
```
