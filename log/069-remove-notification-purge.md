# Packet 069: remove the unused notification purge runner

## 2026-12-20: caller search and removal

- Search before the change, at `96ac1d9`:
  - Command: `grep -rn "run_notification_purge\|notification_purge" api/ web/ deploy/ e2e/ .github/ Makefile`, without `node_modules`.
  - `api/src/pm/modules/notifications/purge.py:83`: the definition.
  - `api/tests/test_notification_purge.py:36`: the import.
  - `api/tests/test_notification_purge.py:130`: the only call, in `test_failed_run_logs_class_only`.
  - No hit in `web/`, `deploy/`, `e2e/`, `.github/` or `Makefile`. So no production caller exists.
- Search after the change: `grep -rn run_notification_purge api/ web/ deploy/ e2e/ .github/ Makefile --exclude-dir=node_modules` finds nothing (exit code 1).
- The other modules import `purge_notifications` only: `pm.live.purge`, `pm.operator.__main__` and `api/tests/test_live_purge_invalidation.py`.
- Imports that only the function used: `logging`, the module `logger`, `SQLAlchemyError` and `AsyncEngine`. They are removed.
- The test file keeps `logging`, `OperationalError`, `AsyncConnection` and `AsyncEngine`, because other tests use them. `purge as purge_module` is removed, because only the removed test used it.
- The module docstring stays. "The API process runs it" and "runs the same function" still describe the purge in `purge_notifications()`.
- No coverage is lost on the real path. `_run_purge()` logs the error class only for every purge, and `test_outbox_purge.py` checks that log line.
- Spec 031 and test plan 031 still name the removed function. This packet does not edit them. The review record lists spec 031 as section 8, item 8.
