# Test Plan: remove-notification-purge

Path: `docs/test-plans/069-remove-notification-purge.md`

## What changed
- `api/src/pm/modules/notifications/purge.py`: `run_notification_purge()` is removed. The imports that only it used are removed: `logging`, `logger`, `SQLAlchemyError` and `AsyncEngine`.
- `api/tests/test_notification_purge.py`: `test_failed_run_logs_class_only` is removed. The import `purge as purge_module` is removed, because only this test used it.

## Acceptance tests (06)
- No AT case. The DEC-50.21 table, row 6, says "No AT case" for this work.
- The packet closes review item 6 of `docs/reviews/increment-2-acceptance.md`, section 8.

| Rule or check | Part | Level | Test |
|---|---|---|---|
| DEC-50.11 | The function and its test are gone | Static | `make lint` and the search in `log/069-remove-notification-purge.md` |
| NT-03, DEC-45.17 | The purge, the timer and the operator command stay | API with PostgreSQL | `api/tests/test_notification_purge.py`, unchanged tests |
| OPS-04 | A failed timer run logs the error class only | API with PostgreSQL | `api/tests/test_outbox_purge.py`, unchanged |

## Acceptance criteria coverage
- AC1: `make lint`. Ruff finds no unused import. mypy strict and import-linter pass.
- AC2: the search `grep -rn run_notification_purge api/ web/ deploy/ e2e/ .github/ Makefile` finds nothing after the change. The log file records the search before and after.
- AC3: `make test` runs these tests unchanged:
  - `api/tests/test_notification_purge.py`: the boundary, the cutoff, the timer, the operator command, the operator failure, the lock order and the inbox event tests
  - `api/tests/test_outbox_purge.py`, including the failure log of `_run_purge()`
  - `api/tests/test_live_purge_invalidation.py`.

## Edge cases
- From spec:
  - A caller through a string name: the search uses the bare name in all files.
  - The shared failure path of `_run_purge()`: `test_outbox_purge.py` covers it.
- Additional adversarial cases:
  - A stale import in another test module: the search covers `api/tests/` and finds none. A stale import fails at collection, so `make test` also shows it.
  - A monkeypatch target that names the removed module attribute: no remaining test patches `pm.modules.notifications.purge`. `test_operator_command_failure_prints_class_only` patches `operator_main`.
  - A log line that a test expects from the removed function: `test_timer_runs_with_the_outbox_purge` reads the lines of `_run_purge()`, and it passes unchanged.
