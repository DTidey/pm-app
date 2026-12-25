# Keep the request event of a pending field change in the outbox purge

**Spec file:** `docs/specs/113-cf10-field-change-job.md`  
**Spec slug:** cf10-field-change-job  
**Status:** Draft  
**Owner:** DTidey  
**Date:** 2026-12-25

## Problem statement

- Packet 110 (PR #175) added the CF-10 field change job. David approved two follow-up items when #175 merged.
- Item 1, the relay cursor risk:
  - A `field_change` row in `pending_dispatch` waits for the relay to read its `field.change_requested` outbox event. Only the relay creates the first job (spec 065 section g, step 2).
  - The reconciliation never replaces a `pending_dispatch` row.
  - `purge_outbox()` keeps the rows after the jobs consumer cursor. While no cursor row exists, it uses the 24-hour rule alone.
  - Migration `0015` seeds no cursor. So when the worker starts more than 24 hours after a request, the purge already deleted the event.
  - The field then keeps `409 field_change_pending` for ever. Only a data repair ends it.
- Item 2, the run-count rule: packet 110 departs from the text of spec 065 section g. The approver accepted the rule as built.
- Goal:
  - The purge keeps every `field.change_requested` row whose change is still `pending_dispatch`.
  - Spec 065 section g states the run-count rule as built, and spec 110 no longer says that it differs.
- Affected area: `api/src/pm/live/purge.py`, a new test file, spec 065 section g and the spec 110 decision log.
- Expected outcome: a worker that starts late still dispatches every pending change. Every other outbox row follows the same rules as before.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| DEC-45.10, DEC-45.17 | C | `docs/requirements/07-decision-register.md` | Not changed. The API process deletes the old rows at start-up and every hour. Rows newer than 24 hours stay in every case |
| Spec 025 section c, DEC-52.16 | P | `docs/ARCHITECTURE.md` 5.5 | Not changed. The purge keeps the rows after the jobs consumer cursor |
| CF-10 | C | `docs/requirements/01-work-management.md` | A requested change reaches the job. The purge no longer loses its only trigger |
| Spec 065 section g, step 2 | New | `docs/specs/065-increment-3-design.md` | Only the relay dispatches a `pending_dispatch` row. The purge keeps the event that the relay needs for it |
| Spec 065 section g, recovery and budget | New | `docs/specs/065-increment-3-design.md` | The text now states the run-count rule as packet 110 built it |

## Scope

In scope:

- `purge_outbox()` keeps every `field.change_requested` row whose `field_change` is `pending_dispatch`. The 24-hour rule and the cursor rule stay for all other rows.
- Tests for the purge with no cursor, with a cursor past the event, after the change leaves `pending_dispatch`, and for a late worker start.
- Spec 065 section g and its tests list: the run-count rule as built, with a dated decision log line.
- Spec 110: the decision log no longer says that the spec differs.

Out of scope:

- The run count, the claim, the fencing and the attempt budget in code.
- Any migration, index, dependency, requirement, ADR or DEC change. `0015` still seeds no cursor.
- A repair of a request that an I3-18 relay passed over after a rollback. Spec 065 section i needs a DEC and a data repair for it.
- The other review points of #175: the test comment, the option ID pattern, and the closed or archived task case.

## Assumptions

- The request transaction writes the `field_change` row and its event together (packet 110). So each `pending_dispatch` row has exactly one request event.
- No code sets a row back to `pending_dispatch`. The column default is the only writer of that state.
- The count of `pending_dispatch` rows is small. The admission index allows one active change for each field.

## Design

### How a pending change loses its event on main

- Path 1, no cursor row (found and proved):
  - The cursor row appears only when the relay starts (`ensure_cursor()`). A fresh database or a worker that is not started has none.
  - Without it, `purge_outbox()` deletes every row older than 24 hours.
  - A worker that starts later reads no event, and the change stays `pending_dispatch`.
  - `test_late_worker_start_dispatches_pending_change` fails on the code before this packet.
- Path 2, a relay hook declines the event (proved impossible while the change is `pending_dispatch`):
  - `_ready()` returns false only when the row is no longer `pending_dispatch`. It reads the row `FOR UPDATE` in the batch transaction.
  - The guard row `outbox_job_effect` commits with the job and the state `dispatched`, or with a declined row that is already out of `pending_dispatch`. A failure rolls the batch back, and the cursor stays.
- Path 3, a relay with no job kind for the event (possible only after a rollback):
  - An I3-18 relay has no hook for `field.change_requested`. It passes over the event and advances the cursor (`test_adversarial_i3_18_relay_passes_over_request`).
  - The purge then deleted the event after 24 hours. Now it keeps the event, so a later cursor reset can dispatch the change.

### The purge statement

- One `DELETE` in one transaction, as before.
- A row goes when all of these are true:
  - `created_at` is more than 24 hours before `now()` (C, DEC-45.10).
  - The jobs consumer has no cursor row, or the cursor is at or after `pos` (P, spec 025 section c).
  - New: the row is not a `field.change_requested` event whose change is `pending_dispatch`.
- The new condition is a `NOT EXISTS` subquery on `field_change`. It compares `field_change.id::text` with `payload ->> 'change_id'`.
  - A text comparison never raises. A missing or malformed `change_id` matches no change, so the purge deletes that row.
  - Another event type that names a pending change is not kept.
- No new index. PostgreSQL plans a hash anti join: one sequential scan of `outbox`, as before, and a small hash of the `pending_dispatch` rows.

### Run-count rule (documentation)

- Spec 065 section g, the recovery bullet: the reconciliation adds one run only when the last execution of the ended job did not complete its claim (`job_attempt < attempts`).
- Spec 065 section g, the tests list: a worker killed on every claim ends `failed` after 3 claims on one job ID. A real job gets 3 executions: `RetryStrategy(max_attempts=2)` and the stalled-job rule.
- Spec 065 decision log: a dated line, approved by David on 2026-12-25.
- Spec 110 decision log: the two lines keep the decision and point to spec 065. They no longer say that spec 065 differs.

## Acceptance criteria

- AC1: `purge_outbox()` keeps a `field.change_requested` row older than 24 hours while its change is `pending_dispatch`. This holds with no cursor row and with a cursor past the row. The row goes at the next purge after the change leaves `pending_dispatch`.
- AC2: A request that is older than 24 hours when the worker first starts gets its job. The change becomes `dispatched` after a purge and a relay step.
- AC3: Every other row follows the 24-hour rule and the cursor rule as before. Another event type, a request event with a missing or malformed `change_id` and the event of an ended change are not kept. The purge stays one statement in one transaction and needs no new index.
- AC4: Spec 065 section g and its tests list state the run-count rule as packet 110 built it. A dated decision log line says "approved by David on 2026-12-25". Spec 110 no longer says that it departs from spec 065.

## Security considerations

- Auth/authz impact: none. The purge runs as the runtime role, which already has `SELECT` on `field_change`.
- Input handling or injection risk: none. The statement has fixed text and bound values. A malformed payload matches no change and raises no error.
- Secrets or credential handling: none.
- Data exposure or privacy impact: a kept request event holds the change ID only. It stays only while the change waits for dispatch. The hub gives no frame for `field.change_requested`.
- File system access impact: none.
- Network or external service impact: none.
- Dependency or supply-chain impact: none.
- Security notes for reviewers/testers: the outbox can hold more rows only while changes wait for the worker. The admission index allows one active change for each field, so the count of kept rows is bounded.

## Edge cases

- A field is deleted while its change is pending: no `field_change` row exists, so the purge deletes the event.
- A change in `dispatched`, `running`, `done` or `failed`: the purge deletes its event under the other rules.
- A cursor row of another consumer name does not count as the jobs consumer cursor (packet 104).

## Test guidance

- AC1 -> `test_no_cursor_keeps_pending_request`, `test_cursor_past_keeps_pending_request`
- AC2 -> `test_late_worker_start_dispatches_pending_change`
- AC3 -> `test_other_rules_unchanged`, `test_adversarial_other_type_with_change_id`, `test_adversarial_malformed_request_payload`, `test_adversarial_only_pending_requests_stay`, `test_outbox_purge_cursor.py`, `test_outbox_purge.py`, the query plan in the log file
- AC4 -> review of spec 065 section g and spec 110. `make changelog-check` and `validate_pr.py`

## Decision log

- 2026-12-25: the purge keeps the request event by the change state, not by a cursor seed. A seeded cursor in `0015` needs a migration change, and it does not cover path 3.
- 2026-12-25: the IDs compare as text. A cast of the payload to `uuid` can raise for a malformed row and stop the whole purge.
- 2026-12-25: `docs/ARCHITECTURE.md` 5.5 does not change in this packet. The PR draft names the new keep rule for the DEC docs packet.
