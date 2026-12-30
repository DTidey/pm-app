# Packet 150: project edit API

## 2026-12-30: build choices

- Migration number: main ends at `0015_field_change.py` at `a903751`. So the migration is `0016`, as spec 147, section i, proposes.
- History entries: spec 147, section a, says "one project history entry" for each edit. A status change gives `project.lifecycle_changed`, otherwise `project.edited`. Both carry `fields`, the changed keys in a fixed order. The status entry adds `from_status` and `to_status`. A history reader then finds every status change by its action.
- Date check: the body can name one date only. The service checks the stored and the new dates together and answers `422 project_dates_not_valid`. Without this check, `ck_project_dates` raised an integrity error, so the answer was a `500`.
- No change: an empty body or the stored values return the current project. The revision does not rise, and no entry or event is written. This is the rule of `edit_field()` on main. The `If-Match` and the authority checks still run first.
- Check order: lock and read with the fresh actor (`404`), then `project.update` (`403`), then the revision (`409`). Only an authorised editor sees the `current` body of a conflict. This is the order of the task edit on main.
- Suspended owner: the suspension ends the session, so the next request gets `401` before the route runs.
- `expected_revision()` comes from `pm.modules.tasks.router`, as the field routes import it. No copy.
- `manager_view()` in `pm.modules.projects.service` builds the answer and the `409` body inside the write transaction. `get_project()` does not change.
- Inventories:
  - `test_lock_inventory.py`: `record_project_activity()` inserts into `activity`, which has a foreign key to `task`. A project entry has no `task_id`, so it locks no task row. The site is an "other table" site.
  - `test_route_protection.py`: `/api/v1/projects/{project_id}` now has GET and PATCH, so it moves to the list of shared paths.
  - `test_assignee_replaced_migration.py` compared the `0013` actions with every `ActivityAction`. It now compares the `task.*` actions. The new migration test compares the `0016` lists with the enums.
- Shared `.venv`: the editable install pointed at another worktree. Every test run here used `PYTHONPATH=api/src` and `UV_NO_SYNC=1`.

## 2026-12-30: check results

- The full pytest run failed `test_at60_4_long_text_edit_holds_no_old_text` once. The test passed in 2 runs alone.
- The test looks for the text `4712` in the activity answer. The answer holds random UUIDs and microsecond timestamps, so a chance match is the probable cause.
- The test belongs to packet 121. This packet does not change it. A later packet can use a text that cannot occur in a UUID or a timestamp.

## 2026-12-30: review round 2

- The denial tests sent the current revision only. So a swap of the `403` and the `409` checks did not fail a test, and the `409` body holds the manager view with the grants.
- New tests send a stale `If-Match` (revision 7) for each error before the revision check: `404`, `403` for each role, `403` for the downgraded owner, `403` for an archived project and `422` for the body.
- A temporary swap of the two checks in `update_project()` failed 7 of the new cases. The `404` cases do not depend on that order, because `run_protected_write()` refuses an unreadable project first.
- The PR draft ticks a check only when the check passed in full.
- Final full `make test`: pytest 5,572 passed, Vitest 1,584 passed. `test_at60_4_long_text_edit_holds_no_old_text` passed, so no run alone was needed.
