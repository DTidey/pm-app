# Packet 113: keep pending field change events in the outbox purge

## 2026-12-25: how a pending change lost its event

- Path 1, no cursor row. `ensure_cursor()` runs only when the relay starts, and `0015` seeds no cursor. Until then, `purge_outbox()` used the 24-hour rule alone. A worker that started more than 24 hours after a request found no event. Proved by `test_late_worker_start_dispatches_pending_change`, which failed on the old `purge.py`.
- Path 2, a hook declines the event. Not possible while the change is `pending_dispatch`:
  - `_ready()` reads the row `FOR UPDATE` in the batch transaction and declines only a row out of `pending_dispatch`.
  - The request writes the row and the event in one transaction, so the relay never sees the event before the row.
  - The guard row commits only with the job and `dispatched`, or with a declined row. No code sets a row back to `pending_dispatch`.
  - Any failure rolls the batch back, and the cursor stays.
- Path 3, a relay with no job kind. The I3-18 relay of a rollback passes over the event and advances the cursor. The purge then deleted the event. With this packet the event stays, so a data repair can reset the cursor and dispatch the change. The repair itself needs a DEC (spec 065 section i) and is not in this packet.

## 2026-12-25: why a keep rule and not a cursor seed

- A seed in `0015` is a migration change, which the brief excludes. Packet 110 also found that a seeded row makes the `fixture-scale` command refuse a fresh database.
- A seed does not cover path 3.
- The keep rule follows the state of the change, so the event goes at the first purge after the change leaves `pending_dispatch`.

## 2026-12-25: the statement and its plan

- `NOT EXISTS (SELECT FROM field_change WHERE outbox.event_type = 'field.change_requested' AND state = 'pending_dispatch' AND id::text = outbox.payload ->> 'change_id')`.
- Text comparison, not a cast of the payload to `uuid`. A hash anti join computes the hash key for every outbox row. A cast then raises for a malformed `change_id` in any row and stops the purge.
- The purge relies on no outbox index. The outbox has only the primary key on `id` and `uq_outbox_pos`, and the purge was already one sequential scan.
- Measurement with `EXPLAIN (ANALYZE, BUFFERS)` in a rolled-back transaction, after `ANALYZE`:
  - Testcontainers PostgreSQL 17, no cursor row.
  - 1,000,005 outbox rows older than 24 hours. One tenth are `field.change_requested`.
  - 5 pending changes.
  - Old statement: `Seq Scan on outbox`, 410 ms and 484 ms.
  - New statement: `Hash Anti Join`, with `Seq Scan on outbox` and a hash of the 5 `pending_dispatch` rows (`Seq Scan on field_change`, filter on `state`). 545 ms and 577 ms.
  - The extra cost is about 25 percent of one hourly purge on a very large outbox. The FIX-02 fixture writes only a few outbox rows, so this measurement uses a synthetic outbox instead.
- The hash side grows with the count of `pending_dispatch` rows only. The admission index allows one active change for each field.

## 2026-12-25: test runs and the shared environment

- The shared `.venv` resolves `pm` to another worktree. The first test run therefore used other code. Every later run uses `PYTHONPATH=api/src`.
- The proof before the fix ran the new tests with a copy of `api/src` that held the `purge.py` of `HEAD`. Five tests failed: the AC1 tests, the AC2 test, and two adversarial tests. The malformed payload and "other rules" tests pass on both versions, as expected.

## 2026-12-25: run-count rule in spec 065

- Spec 065 section g said that the reconciliation adds one run "for the run that ended without a completed claim". Packet 110 adds it only when `job_attempt < attempts`. The text now says this.
- The tests list said "3 claims across two job IDs". A real job gets 3 executions on one job ID. The text now says this. "Three runs across two job IDs end `failed`" stays, because `test_three_runs_across_two_job_ids_end_failed` covers it.
- Spec 110 keeps the two decision lines and points to spec 065. Its Design section already stated the rule as built, so it does not change.
