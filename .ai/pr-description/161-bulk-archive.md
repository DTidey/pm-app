## Summary

- Spec: `docs/specs/161-bulk-archive.md`
- Test plan: `docs/test-plans/161-bulk-archive.md`
- PR draft path: `.ai/pr-description/161-bulk-archive.md`
- Build packet I4-14 of `docs/specs/147-increment-4-design.md`, approved by DEC-62.18.
- Requirements covered: BK-01, BK-02, DEC-52.5, DEC-52.7, DEC-58.3, AC-25 rule 20, AC-28 rule 7, AC-14, AC-17, AC-02, ACT-01, LIF-03, CON-01, DEC-29.1, DEC-29.4, DEC-62.15 and DEC-62.18.
- Behaviour change:
  - The bulk action `archive` for `POST /api/v1/tasks/bulk/preview` and `POST /api/v1/tasks/bulk`, at most 100 task IDs.
  - Done tasks only. A task that is not Done stops the whole batch with `invalid` and its position.
  - A Done task that is already archived is a no-op item: no activity entry, no live event, and it does not stop the batch.
  - Each changed task gets the values, the `task.archived` entry and the live events of the single archive.
  - One bump of the disclosure revision for the batch, and none when no task changes.
  - The write runs in the access-change mode with `Timeouts(lock="2s", statement="10s")`.
  - The board selection bar offers "Archive Done tasks". The preview shows the changed and no-op items. A refusal names each task that is not Done.

## Changes

- API:
  - `api/src/pm/modules/tasks/bulk_schemas.py`: `Archive`, `ArchiveWrite` and the `archive` value of `BulkResult.action`.
  - `api/src/pm/modules/tasks/bulk_checks.py`: `_archive_plan()`: the `task.archive` rule, then Done only, then the no-op item.
  - `api/src/pm/modules/tasks/bulk.py`: `_apply_archive()` and the access-change mode with `ARCHIVE_TIMEOUTS` for the action.
- Web: `bulkApi.ts` (the action type), `BoardSelectionBar.tsx` (the option), `BulkDialog.tsx` (the title, the item texts and the `invalid` text of an archive).
- Tests:
  - New: `api/tests/test_bulk_archive_api.py`, `api/tests/test_bulk_archive_live.py`, `e2e/tests/bulk-archive.spec.ts` with its entry at the end of `e2e/playwright.config.ts`.
  - Appended: four Vitest cases at the end of `web/src/BoardSelect.test.tsx`.
  - Changed: `api/tests/test_bulk_api.py`, the `unknown-action` case sends `restore`, because `archive` is now a known action.
  - Appended: `api/tests/test_lock_inventory.py` lists the `_apply_archive` UPDATE site and the path "bulk archive" with `test_bulk_archive_lock_order` and `test_at78_bulk_archive_first_move_conflicts`.
- Packet files: the spec, the test plan, this draft, `docs/changelog/unreleased/161-bulk-archive.md` and `log/161-bulk-archive.md`.
- No migration, no new dependency. No change to a requirement document, the register, ARCHITECTURE.md, an ADR, spec 147 or the Increment 4 catalogue.

## Tests

- [x] AC1: The preview of the action `archive` gives the action, the counts and each item in request order. A Done task that is already archived has `changed` false. Nothing changes (BK-01, AT-141.59, AT-141.60).
- [x] AC2: The write archives each changed task with the values of the single archive. Each changed task gets one `task.archived` entry and the live events of the single archive. The batch bumps the disclosure revision once, and not at all when no task changes. A no-op item gets no entry and no event (BK-02, AC-25 rule 20, DEC-58.3, AT-141.53, AT-141.64 to AT-141.66, AT-78.10, AT-78.11).
- [x] AC3: A task that is not Done stops the whole batch with `invalid` and its position, on the preview and on the write. 100 Done tasks are allowed. 101 IDs, a duplicate, a filter, a value of another action and a `restore` action give `422`. Nothing changes (BK-01, AT-141.54 to AT-141.58).
- [x] AC4: A Portfolio viewer gets `403`. A task that the actor cannot read gets the `not_found` answer of a missing ID. Each task follows the rule of the single archive, in every lifecycle state (AC-02, AC-14, AC-17, LIF-03, AT-141.62, AT-141.63, AT-141.67, AT-141.68, AT-141.71, AT-120.216).
- [x] AC5: A task that changed after the preview stops the batch with `409 bulk_stale`. The bulk archive raises the scope revision, so a single restore with the old `If-Match` gets `409`. A move and a bulk archive of the same task are ordered by the disclosure lock (AT-78, AT-141.61, DEC-52.7, CON-01).
- [x] AC6: The write runs in the access-change mode with `Timeouts(lock="2s", statement="10s")` (DEC-62.15).
- [x] AC7: The board selection bar offers "Archive Done tasks" to writers. The preview shows the action, the count, the changed and no-op items, and the refusal of a task that is not Done. Confirm sends the preview revisions (AT-141.55, AT-141.69, AT-141.70).
- [x] AC8: A browser test archives the selected Done tasks on the project board, after a refused preview that names a task that is not Done.

AT cases (test names in `api/tests/test_bulk_archive_api.py` unless stated):

- AT-141.53, AT-141.64, AT-78.10: `test_at141_53_64_at78_10_three_done_tasks`.
- AT-141.54, AT-141.55: `test_at141_54_55_not_done_stops_batch`. AT-141.55 also in `BoardSelect.test.tsx` and `bulk-archive.spec.ts`.
- AT-141.56, AT-141.57: `test_at141_56_57_hundred_and_one_refused`. AT-141.58: `test_at141_58_hundred_done_tasks`.
- AT-141.59, AT-141.60: `test_at141_59_60_preview_three_done_tasks`. AT-141.61: `test_at141_61_stale_after_preview`.
- AT-141.62, AT-141.63: `test_at141_62_63_restricted_task_as_missing`.
- AT-141.65, AT-141.66: `test_at141_65_66_mixed_batch_no_op_item`. AT-78.11: `test_bulk_archive_already_archived_no_event`.
- AT-141.67, AT-141.68: `test_at141_67_68_viewer_forbidden`. AT-141.71: `test_at141_71_who_can_bulk_archive[member-operational]`.
- AT-141.69, AT-141.70: `BoardSelect.test.tsx` and `bulk-archive.spec.ts`. AT-120.216: `test_at120_216_done_task_of_completed_project`.
- AT-78 (revision conflicts): `test_at78_restore_after_bulk_archive_needs_new_revision`, `test_at78_bulk_archive_first_move_conflicts`.

### Security review

- [x] Security considerations were reviewed and updated in the linked spec
- [x] Auth/authz behavior changed
- [x] Input validation, data exposure, file access, network access, or dependencies changed
- Reviewer focus:
  - Every task is read with the fresh actor after the exclusive disclosure lock (AC-28). A hidden task and a missing ID give the same answer.
  - The per-task rule is `task.archive` of packet 157, so the bulk and the single archive cannot differ.
  - A refused batch writes no row, no entry and no outbox row.
  - The exclusive hold covers at most 100 task rows, bounded by the 2-second lock timeout and the 10-second statement timeout.

## Items for the approver

- No-op item (DEC-58.3, spec 147 section e): a selected Done task that is already archived stays as it is. It gets `changed: false`, no activity entry and no live event, and it does not stop the batch. An archived task that is not Done is `invalid`, because BK-01 (C) names Done tasks only.
- Single bump: the batch bumps the disclosure revision once, and only when at least one task changes. A batch of already archived tasks writes nothing at all (`test_bulk_archive_already_archived_no_event`). It still holds the exclusive lock for one short transaction.
- Bump payload: `{kind: "task.archived", tasks: [...]}` with the scope records of the bulk team change, `from_team_id` equal to `to_team_id`. No change to `pm.live` is needed, and the examination gives the answer of the single archive payload.
- Revisions: the bulk archive uses the DEC-52.7 `change_revisions` of the preview, not `If-Match`. AT-78 for the bulk archive is the `409 bulk_stale` answer.

## Not in this PR (Follow-ups)

- Bulk restore. BK-01 names archive only.
- I4-12b (project archive), I4-12c (LIF-03 suite), I4-13 (archived views and archive switches).
- ARCHITECTURE.md 4.5 and 6.1: record the bulk action `archive`, its timeouts and its `access.changed` payload.
- I4-17: measure the hold time of a 100-task bulk archive (Decision 16).
- The Increment 4 catalogue: set the I4-14 rows to the run state after the I4-19 run.

## Checks

- [x] `make lint`: ruff, ruff format, mypy, import-linter, tsc and ESLint pass.
- [x] `make test`: pytest 5,968 passed with no failure. Vitest 1,741 tests in 87 files, the web build and the no-eval check pass.
  - The first full run had one failure: `test_lock_inventory.py::test_every_lock_site_is_listed`. The spec 035 list did not hold the new UPDATE site. The list now holds it, and the second run is the result above.
- [x] `make security`: Bandit, pip-audit and npm audit in `web/` and `e2e/` report no finding.
- [x] `make changelog-check`: every fragment passes.
- [x] `flock /dev/shm/pm-e2e.lock make e2e-dev`: 152 passed and 1 failed, with `make test` on the same host. The `bulk-archive` test passed.
  - The failure: `at108-two-tabs.spec.ts`, a sign-in that did not show in 20 seconds. This packet does not change sign-in.
  - A rerun of that test with `bulk-archive.spec.ts` on an idle host: 43 passed (the sign-in and leak-check dependencies included). The cleanup of both runs left nothing.
- [x] `.github/scripts/validate_pr.py` with a fake event (base `origin/main`, head `HEAD`) passes.

Merge of main (packet 159), with one merge commit on top of the packet commit:

- Conflict: `api/tests/test_lock_inventory.py` only. The merge keeps both row sets, the packet 159 rows first. No re-point: this packet has no migration.
- [x] `alembic heads`: one head, `0021`, the head of main.
- [x] `make lint` passes.
- [x] `make test`: pytest 6,100 passed. Vitest 1,741 tests in 87 files, the web build and the no-eval check pass.
- [x] `make security` and `make changelog-check` pass.
- [x] `flock /dev/shm/pm-e2e.lock make e2e-dev`: 151 passed and 2 failed. The `bulk-archive` test passed.
  - The failures: `at108-back-forward.spec.ts` and `at108-two-tabs.spec.ts`, sign-in timeouts. This packet does not change sign-in.
  - A rerun of both tests with `bulk-archive.spec.ts`: 44 passed. The cleanup of both runs left nothing.
- [x] `.github/scripts/validate_pr.py` with a fake event (base `origin/main`, head `HEAD`) passes.
- The required checks for `main` are `test`, `analyze (python)`, `analyze (javascript-typescript)`, `analyze (actions)` and `Validate PR title`.
