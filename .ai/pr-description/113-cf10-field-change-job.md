## Summary

- Spec: `docs/specs/113-cf10-field-change-job.md`
- Test plan: `docs/test-plans/113-cf10-field-change-job.md`
- PR draft: `.ai/pr-description/113-cf10-field-change-job.md`
- Two follow-up items of packet 110 (PR #175), which David approved when #175 merged.
- Item 1, the relay cursor risk:
  - A `pending_dispatch` change waits for the relay to read its `field.change_requested` event. Nothing else dispatches it.
  - With no jobs cursor row (a fresh database, or a worker not started yet), the purge used the 24-hour rule alone. A worker that started more than 24 hours after the request found no event. The field then kept `409 field_change_pending` for ever.
  - A test proves this on the old code. The purge now keeps that event while the change is `pending_dispatch`.
- Item 2: spec 065 section g now states the run-count rule as packet 110 built it. Spec 110 no longer says that it differs.

## Changes

- `api/src/pm/live/purge.py`: `purge_outbox()` adds one `NOT EXISTS` condition on `field_change`. The statement stays one `DELETE` in one transaction. The 24-hour rule and the cursor rule do not change.
- `api/tests/test_outbox_purge_field_change.py`: 7 tests, 10 cases.
- `docs/specs/065-increment-3-design.md`: section g, the recovery bullet and the tests list, with revision marks and a decision log line approved by David on 2026-12-25.
- `docs/specs/110-cf10-field-change-job.md`: the two decision lines point to spec 065 and no longer state a difference.
- Packet documents: spec, test plan, this draft, `log/113-cf10-field-change-job.md` and the changelog fragment.

## Tests

- Before the fix, against the `purge.py` of `HEAD`: 5 new tests failed. These are the AC1 tests, the AC2 test and two adversarial tests.
- After the fix: all 10 new cases pass. `test_outbox_purge_cursor.py` and `test_outbox_purge.py` still pass.
- How a pending change lost its event:
  - Path 1, no cursor row: found and proved (`test_late_worker_start_dispatches_pending_change`).
  - Path 2, a relay hook declines the event: not possible while the change is `pending_dispatch`. The log file gives the reason.
  - Path 3, an I3-18 relay after a rollback passes over the event: the event now stays, so a later cursor reset can dispatch it (`test_cursor_past_keeps_pending_request`).
- Query plan on 1,000,005 old outbox rows and 5 pending changes: a hash anti join with one sequential scan of `outbox`, as before. 545 to 577 ms, against 410 to 484 ms before. No index is used or added.

## Acceptance criteria

- [x] AC1: `purge_outbox()` keeps a `field.change_requested` row older than 24 hours while its change is `pending_dispatch`. This holds with no cursor row and with a cursor past the row. The row goes at the next purge after the change leaves `pending_dispatch`.
- [x] AC2: A request that is older than 24 hours when the worker first starts gets its job. The change becomes `dispatched` after a purge and a relay step.
- [x] AC3: Every other row follows the 24-hour rule and the cursor rule as before. Another event type, a request event with a missing or malformed `change_id` and the event of an ended change are not kept. The purge stays one statement in one transaction and needs no new index.
- [x] AC4: Spec 065 section g and its tests list state the run-count rule as packet 110 built it. A dated decision log line says "approved by David on 2026-12-25". Spec 110 no longer says that it departs from spec 065.

## Security review

- No route, permission, migration, setting or dependency changes.
- The purge runs as the runtime role, which already has `SELECT` on `field_change`.
- The statement has fixed text. The IDs compare as text, so a malformed payload matches nothing and raises no error.
- A kept event holds the change ID only. The hub gives no frame for it.

## Items for the approver

- DEC-45.10 (C) says that the purge deletes rows older than 24 hours. The cursor rule (P, spec 025 section c, DEC-52.16) already keeps some old rows. This packet keeps one more kind of old row, the request event of a waiting change. `docs/ARCHITECTURE.md` 5.5 does not name it yet. We recommend that the next DEC docs packet records it.
- Path 3 (a rollback below I3-19) still needs a DEC and a data repair (spec 065 section i). This packet only keeps the event, so the repair stays possible.

## Not in this PR (Follow-ups)

- The other review points of #175: the test comment, the option ID pattern, and the closed or archived task case.
- A cursor seed in `0015`. Not needed for this fix, and packet 110 keeps the migration without data rows.

## Checks

- `make lint`: passed (ruff check, ruff format, mypy strict, import-linter, tsc, ESLint)
- `make test`: pytest 5300 passed in 1,419 seconds. Vitest 1532 of 1533 passed. `scripts/eslint-config.test.mjs` timed out at 5.57 seconds under a load average of 8. Rerun alone, it failed once and then passed 6 of 6. A second full Vitest run also had a timeout in `src/BoardLive.test.tsx`, which then passed 72 of 72 alone. This packet changes no web file. The web build and the no-eval check passed
- `make security`: passed. Bandit, pip-audit and npm audit in `web/` and `e2e/` found no known vulnerability
- `make changelog-check`: passed (48 fragments)
- `flock /dev/shm/pm-e2e.lock make e2e-dev`: passed, 142 of 142 in 13.0 minutes. The cleanup left no container, network, volume, image tag or folder
- `.github/scripts/validate_pr.py` with a fake event (base `origin/main`, head `HEAD`): passed

Generated with [Claude Code](https://claude.com/claude-code)
