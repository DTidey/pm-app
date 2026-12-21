# Remove the unused notification purge runner

**Spec file:** `docs/specs/069-remove-notification-purge.md`  
**Spec slug:** remove-notification-purge  
**Status:** Done  
**Owner:** Hermes  
**Date:** 2026-12-20

## Problem statement
- `api/src/pm/modules/notifications/purge.py` defines `run_notification_purge()`. No production code calls it.
- Since packet 027, the hourly timer calls `_run_purge(..., purge_notifications)` in `api/src/pm/live/purge.py`.
- Only `api/tests/test_notification_purge.py::test_failed_run_logs_class_only` calls the function. That test proves a path that production does not use.
- DEC-50.11 (answer A) and the DEC-50.21 table, row 6, tell a small code packet to remove the function and its test.
- Source: `docs/reviews/increment-2-acceptance.md`, section 8, item 6.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| DEC-50.11 | C | docs/requirements/07-decision-register.md | Removes `run_notification_purge()` and its test |
| DEC-50.21, row 6 | C | docs/requirements/07-decision-register.md | Does the work of row 6 before Increment 2 acceptance. Row 6 has no AT case |
| NT-03 | C | docs/requirements/01-work-management.md | No change. The 90-day purge through `purge_notifications()` stays |
| OPS-04 | C | docs/requirements/04-non-functional-and-operations.md | No change. `_run_purge()` still logs the error class only |
| DEC-45.17 | C | docs/requirements/07-decision-register.md | No change. The hourly timer and the operator command `notifications-purge` stay |

## Scope
In scope:
- Remove `run_notification_purge()` from `api/src/pm/modules/notifications/purge.py`.
- Remove the imports that only this function used: `logging`, the module `logger`, `SQLAlchemyError` and `AsyncEngine`.
- Remove `test_failed_run_logs_class_only` from `api/tests/test_notification_purge.py`.
- Remove the test import that only this test used: `purge as purge_module`.

Out of scope / non-goals:
- `purge_notifications()`, the hourly timer `run_purges()`, `_run_purge()` and the operator command. They stay unchanged.
- Every other purge test. They stay unchanged.
- The old text in spec 031 and test plan 031 that names the function. Refer to "Follow-ups".

## Assumptions
- A search over `api/`, `web/`, `deploy/`, `e2e/`, `.github/` and `Makefile` finds the function only in its module and in one test. `log/069-remove-notification-purge.md` records the search.

## Proposed behavior / API
### Public interface
- Functions/classes/modules affected:
  - `pm.modules.notifications.purge.run_notification_purge` is removed.
- CLI entry points (if any):
  - None changed. `notifications-purge` calls `purge_notifications()`.

### Inputs / outputs
- Inputs: none changed.
- Outputs: none changed. The timer log lines come from `_run_purge()`, as before.
- Error handling:
  - A failed timer run logs `Notification purge failed (<class>). Next run in 1 hour` through `_run_purge()`, as before.

### Examples
```python
from pm.modules.notifications.purge import purge_notifications  # still available
```

## Acceptance criteria
- AC1: `api/src/pm/modules/notifications/purge.py` has no `run_notification_purge()` and no import that only it used. `make lint` passes.
- AC2: No file under `api/`, `web/`, `deploy/`, `e2e/`, `.github/` or `Makefile` names `run_notification_purge`. `test_failed_run_logs_class_only` is removed.
- AC3: Every other test in `api/tests/test_notification_purge.py`, `api/tests/test_outbox_purge.py` and `api/tests/test_live_purge_invalidation.py` is unchanged and passes.

## Security considerations
- Auth/authz impact: none. The purge keeps its lock order and access filter.
- Input handling or injection risk: none.
- Secrets or credential handling: none.
- Data exposure or privacy impact: none. The timer still logs the error class only (OPS-04) through `_run_purge()`.
- File system access impact: none.
- Network or external service impact: none.
- Dependency or supply-chain impact: none. No new dependency.
- Security notes for reviewers/testers: no meaningful security impact. The packet removes dead code only.

## Edge cases
- A hidden caller through a string name, for example `getattr`: the search covers the bare name `run_notification_purge` in all files, not only imports.
- The shared failure path: `_run_purge()` logs the error class for every purge. `test_outbox_purge.py` covers it, unchanged.

## Test guidance
- AC1 -> `make lint` (ruff, mypy strict, import-linter)
- AC2 -> the search in `log/069-remove-notification-purge.md`
- AC3 -> `api/tests/test_notification_purge.py`, `api/tests/test_outbox_purge.py`, `api/tests/test_live_purge_invalidation.py` in `make test`

## Follow-ups
- `docs/specs/031-notification-inbox.md`, lines 136 and 137, still say that the timer calls `run_notification_purge()`. The review record lists this as section 8, item 8. A document packet corrects it.
- `docs/test-plans/031-notification-inbox.md`, lines 11, 14 and 37, still name the function and `test_failed_run_logs_class_only`.

## Decision log
- 2026-12-20: Remove the function and its test (DEC-50.11, answer A). The timer uses `_run_purge()` since packet 027.
