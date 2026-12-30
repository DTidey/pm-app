## Summary

- Spec: `docs/specs/150-project-edit-api.md`
- Test plan: `docs/test-plans/150-project-edit-api.md`
- PR draft path: `.ai/pr-description/150-project-edit-api.md`
- Build packet I4-01 of `docs/specs/147-increment-4-design.md`, approved by DEC-62.18. I4-02, the project page screen, follows in a later PR.
- Requirements covered: AC-10, AC-02, AC-28 rules 1 and 8, AC-27 rules 6 and 14, PR-02, PR-03, D-05, CON-01, LIF-01, LIF-02, LIF-03, DEC-62.4, DEC-62.11, DEC-62.12 and DEC-62.18.
- Behaviour change:
  - `PATCH /api/v1/projects/{project_id}` with `If-Match` edits the name, description, dates, priority and manual status.
  - Only the owner with the Contributor role and administrators edit, on a project that is not archived.
  - Each edit with a change raises the revision, writes one project history entry and one `project.changed` outbox row. The event gives no live frame yet.

## Changes

- API:
  - `api/src/pm/modules/projects/edit.py` (new): `update_project()` in `run_protected_write()`, with the project row `FOR NO KEY UPDATE`.
  - `api/src/pm/modules/projects/router.py`, `schemas.py` and `service.py`: the route, `ProjectUpdate` and `manager_view()`.
  - `api/src/pm/modules/activity/enums.py`, `models.py` and `service.py`: `project.edited`, `project.lifecycle_changed`, `ck_activity_project`, `ix_activity_project` and `record_project_activity()`.
  - `api/src/pm/live/enums.py`, `outbox.py` and `fanout.py`: `project.changed`, its `PAYLOAD_KEYS` entry, `project_changed()` and the empty fan-out branch.
  - `api/src/pm/common/problems.py`: `422 project_dates_not_valid` and the OpenAPI responses of the route.
- Migration: `api/src/pm/db/migrations/versions/0016_project_edit.py`.
- Tests: `api/tests/test_project_edit_api.py` and `api/tests/test_project_edit_migration.py` (new). The write inventory, route protection and lock inventory tests list the new route and site. Three migration tests no longer pin `0015` as the head or the last action list.
- Packet files: the spec, the test plan, this draft, `docs/changelog/unreleased/150-project-edit-api.md` and `log/150-project-edit-api.md`.
- No web change: the web has no generated API types, and I4-02 builds the screen. No new dependency. No change to a requirement document, the register, ARCHITECTURE.md, an ADR or spec 147.

## Tests

- [x] AC1: The edit changes the named fields only, answers `200` with `ProjectManagerView` and the new `ETag`, and raises the revision by 1. A body that changes nothing writes nothing.
- [x] AC2: The owner and administrators edit in Open and Closed projects. A viewer and a non-owner Contributor get `403`. An unreadable project gets `404`. An archived project gives `403` to everyone.
- [x] AC3: The write runs in `run_protected_write()`. An owner downgraded to Portfolio viewer gets `403` on the next request.
- [x] AC4: A missing or malformed `If-Match` gives `428`. A stale one gives `409 revision_conflict` with the current project. Nothing changes.
- [x] AC5: Owner, visibility, archive flag, RAG, grants, custom values and other unknown keys get `422`. Null, blank and over-limit values get `422`. Nothing is truncated.
- [x] AC6: A target before the start, in the body or against a stored date, gives `422 project_dates_not_valid`. Null clears a date.
- [x] AC7: The status changes only when the body names it. Task completion never changes it. Closing and reopening never changes a task.
- [x] AC8: Each edit with a change writes one entry for the owner and administrators, without text: `project.lifecycle_changed` for a status change, otherwise `project.edited`.
- [x] AC9: Each edit with a change writes one `project.changed` row with `project_id`, `change` and `changed_keys`. The hub admits it and sends no frame.
- [x] AC10: Migration `0016` upgrades and downgrades as the spec states. The runtime privileges do not change.

AT cases: AT-02 (fields) `test_owner_edits_fields`, `test_at02_managers_edit`. AT-03 `test_at03_task_completion_keeps_status`. AT-51 `test_at51_five_statuses`. AT-38 (project edit denial) `test_at38_denials`, `test_at38_denials_with_stale_revision`. AT-28 (regression) `test_at28_stale_revision`.

### Security review

- [x] Security considerations were reviewed and updated in the linked spec
- [x] Auth/authz behavior changed
- [x] Input validation, data exposure, file access, network access, or dependencies changed
- Reviewer focus:
  - `project.update` runs on the row that the fresh actor reads inside the write transaction (AC-28). An unreadable project gets the missing-project `404`.
  - The access checks run before the revision check. A denied user with a stale `If-Match` gets `403` or `404`, never the `409` body with the manager view.
  - The route never changes the owner, visibility, grants or the archive flag, so it never bumps the disclosure revision (DEC-62.4).
  - The history entry and the outbox row hold key names only. `changed_keys` never reaches a client (AC-27 rule 6).

## Items for the approver

- Migration `0016`, the number that spec 147, section i, proposes. Main ends at `0015` at `a903751`.
- Rollback floor: spec 147, section i, sets none for I4-01. An image before this packet does not read project history entries and drops `project.changed` events with an error log. The downgrade keeps every row (`NOT VALID` checks).
- One history entry for each edit, as spec 147, section a, says. A status change gives `project.lifecycle_changed` with every changed key, otherwise `project.edited`.
- New P detail: `422 project_dates_not_valid` for a target before a stored start. Without it, the database check gave a `500`.
- New P detail: a body without a change answers `200` and writes nothing, as the field edit on main does.

## Not in this PR (Follow-ups)

- I4-02: the project page screen and its edit form.
- I4-03: the `project:` topic, its subscribe check and the frames of `project.changed`.
- I4-04: the project history read route, which uses `ix_activity_project`, and the RAG rating.
- ARCHITECTURE.md 5.1 and 6.1: the later docs work of spec 147 can name `project.edited`, `project.lifecycle_changed` and `422 project_dates_not_valid`.

## Checks

- [x] `make lint`: ruff, ruff format, mypy, import-linter (4 contracts kept), tsc and ESLint pass.
- [x] `make test`: pytest 5,572 passed. Vitest 1,584 tests in 81 files, the web build and the no-eval check pass.
  - In an earlier full run, `test_i3_gap_field_values.py::test_at60_4_long_text_edit_holds_no_old_text` failed once and then passed in 2 runs alone. It passed in the final full run.
  - The test looks for the text `4712` in an answer with random UUIDs and timestamps. A chance match is the probable cause. This packet does not change that test or its code.
- [x] `make security`: Bandit, pip-audit and npm audit in `web/` and `e2e/` report no finding.
- [x] `make changelog-check`: every fragment passes.
- [x] `flock /dev/shm/pm-e2e.lock make e2e-dev`: 143 passed, with the code of this PR. Round 2 changed tests and documents only, so the run did not repeat. The cleanup left no container, network, volume or image tag.
- [x] `.github/scripts/validate_pr.py` with a fake event (base `origin/main`, head `HEAD`) passes.
- The required checks for `main` are `test`, `analyze (python)`, `analyze (javascript-typescript)`, `analyze (actions)` and `Validate PR title`.
- The changelog fragment `docs/changelog/unreleased/150-project-edit-api.md` records the outcome.
