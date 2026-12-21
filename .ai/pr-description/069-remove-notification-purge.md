Spec: `docs/specs/069-remove-notification-purge.md`

## Summary
- Removes the unused `run_notification_purge()` and its test (DEC-50.11, DEC-50.21 row 6, review item 6).
- Since packet 027, the hourly timer runs the notification purge through `_run_purge(..., purge_notifications)`. A search over `api/`, `web/`, `deploy/`, `e2e/`, `.github/` and `Makefile` found no production caller.
- No behaviour change. No AT case (DEC-50.21, row 6).

## Changes
- `api/src/pm/modules/notifications/purge.py`: removes the function and the imports that only it used.
- `api/tests/test_notification_purge.py`: removes `test_failed_run_logs_class_only` and the `purge_module` import.
- `docs/specs/069-remove-notification-purge.md`, `docs/test-plans/069-remove-notification-purge.md`, `docs/changelog/unreleased/069-remove-notification-purge.md` and `log/069-remove-notification-purge.md`.

## Acceptance criteria
- [x] AC1: the module has no `run_notification_purge()` and no import that only it used. `make lint` passes.
- [x] AC2: no file under `api/`, `web/`, `deploy/`, `e2e/`, `.github/` or `Makefile` names the function. The test is removed.
- [x] AC3: every other purge test is unchanged and passes.

## Tests
- No new test. The packet removes one test of an unused path.
- The unchanged tests in `test_notification_purge.py`, `test_outbox_purge.py` and `test_live_purge_invalidation.py` pass.
- `test_outbox_purge.py` keeps the check of the shared failure log of `_run_purge()`.

## Security review
- No meaningful security impact. The packet removes dead code only. The purge lock order, the access filter and the OPS-04 log redaction stay unchanged.

## Not in this PR (Follow-ups)
- `docs/specs/031-notification-inbox.md`, lines 136 and 137, still say that the timer calls `run_notification_purge()` (review item 8). A document packet corrects them.
- `docs/test-plans/031-notification-inbox.md`, lines 11, 14 and 37, still name the function and the removed test.

## Checks
- [x] `make lint`
- [x] `make test`
- [x] `make security`
- [x] `make changelog-check`
- [x] `.github/scripts/validate_pr.py` with a fake event (base `origin/main`, head `HEAD`)
- `make e2e-dev` not run: the packet changes no e2e, web or seed code.
