# Test Plan: cf10-field-change-job

**Spec:** `docs/specs/113-cf10-field-change-job.md`

## What changed

- `api/src/pm/live/purge.py`: `purge_outbox()` keeps every `field.change_requested` row whose `field_change` is `pending_dispatch`. The 24-hour rule and the cursor rule do not change.
- `api/tests/test_outbox_purge_field_change.py`: the new tests of this packet.
- Spec 065 section g and spec 110: the run-count rule as built. No test changes for this item.

## Acceptance tests (06)

| AT | Part in this packet | Tests |
|---|---|---|
| AT-58 | A requested CF-10 change reaches its job, also when the worker starts more than 24 hours after the request | `test_late_worker_start_dispatches_pending_change` |

AT-133 does not change. The purge still runs at start-up and every hour in the API process.

## Acceptance criteria coverage

| AC | Tests |
|---|---|
| AC1 | `test_no_cursor_keeps_pending_request`, `test_cursor_past_keeps_pending_request` |
| AC2 | `test_late_worker_start_dispatches_pending_change` |
| AC3 | `test_other_rules_unchanged`, `test_adversarial_other_type_with_change_id`, `test_adversarial_malformed_request_payload` (4 cases), `test_adversarial_only_pending_requests_stay`, `test_outbox_purge_cursor.py`, `test_outbox_purge.py`, the query plan in `log/113-cf10-field-change-job.md` |
| AC4 | Review of spec 065 section g, its decision log and the spec 110 decision log. `make changelog-check` and `.github/scripts/validate_pr.py` |

## Tests

- `test_no_cursor_keeps_pending_request`: no cursor row. A request event and a `task.changed` row are older than 24 hours. The purge keeps only the request event. After the change becomes `failed`, the next purge deletes it.
- `test_cursor_past_keeps_pending_request`: a relay with no job kind (the I3-18 relay of a rollback) passes over the event. The cursor is past both old rows. The purge keeps the request event. After the change becomes `dispatched`, the next purge deletes it.
- `test_other_rules_unchanged`: the request event of a `done` change goes. An old row after the cursor stays. A young row stays.
- `test_late_worker_start_dispatches_pending_change`: the request is older than 24 hours. A purge runs before the worker. Then the relay starts, creates its cursor at 0 and dispatches the change. The next purge deletes the event.

## Adversarial cases

- `test_adversarial_other_type_with_change_id`: a `task.changed` row with the `change_id` of a pending change is not kept. Only `field.change_requested` counts.
- `test_adversarial_malformed_request_payload`: a request event with no `change_id`, a non-UUID text, a number or `null`, and one with the ID of a missing change. The purge deletes both rows and raises no cast error.
- `test_adversarial_only_pending_requests_stay`: two pending changes and one `done` change on three fields. Only the two pending request events stay.

## Proof before the fix

- The new tests ran against the `purge.py` of `HEAD` (`4c90e12`) in a copy of `api/src`. Five tests failed: the two AC1 tests, the AC2 test and two adversarial tests.
- With the fix, all new tests pass. `test_outbox_purge_cursor.py` and `test_outbox_purge.py` still pass.

## Commands

```bash
UV_NO_SYNC=1 PYTHONPATH=api/src uv run --no-sync pytest api/tests/test_outbox_purge_field_change.py api/tests/test_outbox_purge_cursor.py api/tests/test_outbox_purge.py -q
make lint
make test
make security
make changelog-check
flock /dev/shm/pm-e2e.lock make e2e-dev
```
