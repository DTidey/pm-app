## Summary

- Spec: `docs/specs/166-project-archive.md`
- Test plan: `docs/test-plans/166-project-archive.md`
- PR draft path: `.ai/pr-description/166-project-archive.md`
- Build packet I4-12b of `docs/specs/147-increment-4-design.md`, approved by DEC-62.18. Risky, own PR.
- Requirements covered:
  - AC-13, AC-02, AC-25 rule 20, AC-27 rules 6, 7 and 12, AC-28 rules 1, 2 and 5
  - D-04, D-06, LIF-02, LIF-03 and CON-01
  - DEC-29.1, DEC-29.3, DEC-29.4, DEC-50.4, DEC-50.6, DEC-62.12, DEC-62.15 and DEC-62.18.
- Behaviour change:
  - `POST /api/v1/projects/{project_id}/archive` and `.../restore` with `If-Match` on `project.revision`.
  - The owner with the Contributor role and administrators archive and restore, in every lifecycle state. A reader without the authority, a Portfolio viewer included, gets `403`. A user who cannot read the project gets `404`.
  - An archive changes the project row only. No task row changes (D-04).
  - A restore runs in one access-change transaction (Decision 13 A). Only tasks with a clear own flag return, at the bottom of their columns on both boards, in their old order.
  - Each write bumps the disclosure revision, writes one history entry and one `project.archive_changed` outbox row. The hub expands the row into the frames of the open views.
  - The project page offers Archive or Restore to the owner and administrators, with a confirmation.

## Changes

- API:
  - `api/src/pm/modules/projects/archive.py` (new): `change_archive()` with the one-transaction restore and the rank moves.
  - `api/src/pm/modules/projects/router.py`: the two routes. `schemas.py` and `history.py`: the `ArchiveChangedEntry` history entry.
  - `api/src/pm/common/problems.py`: `422 project_already_archived`, `422 project_not_archived` and the OpenAPI responses.
  - `api/src/pm/modules/activity/enums.py`: `project.archived` and `project.restored`.
- Live:
  - `api/src/pm/live/enums.py` and `outbox.py`: `project.archive_changed` with its `PAYLOAD_KEYS` entry `{project_id, archived}`.
  - `api/src/pm/live/project_archive.py` (new): the hub resolver. It reads the tasks of the open views and expands the row into `task.left_board`, `column.changed {archive}` and `task.changed {archive}` events.
  - `api/src/pm/live/fanout.py`: the row gives `project.changed {archive}` on the project page.
  - `api/src/pm/live/registry.py` and `api/src/pm/main.py`: `LiveRegistry.prepare()` runs the resolver, then the team board screen, as the hub batch hook.
- Migration: `api/src/pm/db/migrations/versions/0022_project_archive.py` on `0020`.
- Web: `ProjectArchive.tsx` (new), `ProjectOverview.tsx`, `ProjectHistory.tsx`, `Board.tsx` (the header reloads on `archive`), `projectsApi.ts` and `api.ts`.
- Tests: five new pytest files, `ProjectArchive.test.tsx`, `project-archive.spec.ts`. The heads and action lists of seven earlier migration tests gain the new head and actions. The write, lock and route inventories (`test_write_inventory.py`, `test_lock_inventory.py`, `test_viewer_team_exposure.py`) gain the new entries at the end.

## Tests

- [x] AC1: The owner with the Contributor role and an administrator archive and restore a project, in every lifecycle state (AC-13, LIF-03, AT-27). A reader without the authority, a Portfolio viewer included, gets `403`. A user who cannot read the project gets `404` (AT-38). Nothing changes on a refusal.
- [x] AC2: An archive changes the project row only. No task flag, workflow state, rank or revision changes (D-04, LIF-02, AT-25). Active boards then show no task of the project.
- [x] AC3: Each write raises `project.revision` by one and bumps the disclosure revision once. It writes exactly one `access.changed` row and one `project.archive_changed` row (AC-25 rule 20, AT-78, Decision 8).
- [x] AC4: `If-Match` holds `project.revision`. A missing or malformed tag gives `428`. A stale tag gives `409` with the current manager view. An unchanged request gives `422`.
- [x] AC5: Each write appends `project.archived` or `project.restored` to the project history (DEC-62.12). The history read shows the entries with the base keys only.
- [x] AC6: A restore returns only the tasks with a clear own flag. Each goes to the bottom of its column on the project board and on its team board, in its old relative order. An individually archived task keeps its flag and its ranks (AT-26, AT-95 bullet 6).
- [x] AC7: A restore runs in one transaction. A downgrade or an owner transfer that commits first rejects the restore, and nothing of it commits. A restore that commits first stays, and the next request of the former owner gets `403`. A grant removal commits in both orders (AT-106 style pairs).
- [x] AC8: The hub resolver gives the frames of "Live events". A watcher who cannot read a task gets no frame of it (AC-27 rule 7). With no open view, the resolver runs no query.
- [x] AC9: Each write runs in the access-change mode with `Timeouts(lock="2s", statement="10s")` and the DEC-29.4 lock order. A write behind a held disclosure lock gets `503` after 4 attempts, and nothing changes.
- [x] AC10: Migration `0022` on `0020` adds the two actions and the event type. The downgrade keeps the rows with `NOT VALID` checks.
- [x] AC11: The project page offers Archive or Restore to the owner and administrators only. It asks for a confirmation and shows the `409`, `422`, `403` and `503` states. The history shows both entries.
- [x] AC12: A browser test archives and restores a project on the project page with the axe-core scan. A viewer has no control, and direct requests get `403`.

AT cases (test names in `api/tests/` unless stated):

- AT-25.1 to AT-25.3, AT-25.5 to AT-25.8, AT-26.4 to AT-26.11: `test_at25_1_8_at26_4_11_boards_counts_and_flags`, `test_at25_archive_changes_no_task`, `test_at26_only_tasks_with_a_clear_flag_return`.
- AT-27.1, AT-27.3, AT-27.4, AT-78.8, AT-78.9: `test_at27_owner_and_admin_archive_and_restore`. AT-27.2: `test_at27_2_admin_without_grant`.
- AT-27.5, AT-27.6, AT-27.11, AT-27.12, AT-38.39 to AT-38.41, AT-38.49: `test_at38_at27_readers_without_authority_get_403`. AT-27.19, AT-27.20: `ProjectArchive.test.tsx` and `project-archive.spec.ts`.
- AT-62.50 to AT-62.53 (API part): `test_at62_archive_frames`, `test_at62_restore_frames`.
- AT-95.33, AT-95.34: `test_at95_restore_keeps_the_old_relative_order`.
- AT-106.49 to AT-106.60: `test_at106_restore_against_downgrade`, `test_at106_restore_against_owner_transfer`, `test_at106_restore_against_grant_removal`, each in both orders.
- The large restore: `test_large_restore_in_one_transaction`, 5,000 tasks.

### Security review

- [x] Security considerations were reviewed and updated in the linked spec
- [x] Auth/authz behavior changed
- [x] Input validation, data exposure, file access, network access, or dependencies changed
- Reviewer focus:
  - The project is read with the fresh actor after the exclusive disclosure lock (AC-28). An unreadable project gets the same `404` body as a missing one.
  - No refused request writes an outbox row or a history entry.
  - The resolver reads tasks without an actor. Each expanded frame then passes the team board screen and the check before send of its recipient. The `archived` key never reaches a client.
  - A restore holds the global `disclosure_revision` row FOR UPDATE while it moves the ranks. The 10-second statement timeout bounds each statement.

## Items for the approver

- Decision 13 A, the one-transaction restore. In order, the restore:
  - takes `disclosure_revision` FOR UPDATE and the project row
  - takes the columns of both boards in key order, then the returning task rows in ID order
  - writes the ranks, clears the flag, bumps and writes the outbox row. Every other protected write of the service waits during this hold. In the test database a 5,000-task restore takes about 0.3 seconds end to end. I4-17 measures the hold under load against the Decision 16 target of 3 seconds.
- Migration `0022` is on `0020`, the head of main. It changes two check constraints only. The downgrade restores the older checks as `NOT VALID`, so it deletes no history. Rollback floor: once a project has been archived, an older image has no restore route, but it leaves the archived project out of every read.
- The AT-106 restore pairs: the downgrade and the owner transfer reject the restore when they commit first, with no rank change. The grant removal commits in both orders and proves the order only. The transfer uses SQL, because the transfer route (packet 165) is not on main.
- Two P changes of spec 147 (DEC-62.18), in the spec decision log:
  - `project.archive_changed` also holds `archived`. A read of the current flag gives the wrong direction when an archive and a restore fall in one outbox read.
  - The resolver query reads without an actor. The team board screen and the check before send give the per-recipient filter of AC-27 rule 7.

- The `api/src/pm/live/` files that change beyond the `PAYLOAD_KEYS` entry (`outbox.py`) and the hub resolver (`project_archive.py`):
  - `enums.py`: the new `EventType.PROJECT_ARCHIVE_CHANGED`. The outbox check, the payload keys and the resolver all name it.
  - `registry.py`, `prepare()`: one hub batch hook runs the resolver first, then the team board screen on the expanded events. So the screen also screens the expanded team board frames.
  - `registry.py`, `_fan_out()` split into `_fan_out_one()`: the fan-out gives each expanded event to the unchanged code of one event.
  - `main.py` (`api/src/pm/`): the hub batch hook is now `registry.prepare` in the place of `registry.team_screen.prepare`.
  - `fanout.py`: the row itself gives `project.changed {archive}` on the project page. The resolver gives only the board and task page events. The branch type-checks each payload field, so a bad row gives no frame and cannot stop the hub task.
- A bad `project.archive_changed` row (a non-boolean flag, a malformed project ID or a missing key) expands to nothing with one log line. The other rows of the read still resolve. `test_adversarial_bad_rows_beside_a_valid_row` proves it through the hub.

## Not in this PR (Follow-ups)

- ARCHITECTURE.md 4.5: record the `422 project_already_archived` and `422 project_not_archived` answers.
- ARCHITECTURE.md 6.1 and spec 147 section h: record the `archived` key and the filter of the resolver.
- I4-10 (packet 165): run AT-106.54 to AT-106.58 again through the owner transfer route.
- The browser parts of AT-62.50 to AT-62.52 (two browsers, live).
- I4-13: the notice on the empty board of an archived project.
- I4-17: the hold time of a 5,000-task restore under load, and the resolver and team board screen cost with an open board. The resolver gives one `column.changed` event for each returning task.

## Checks

The checks ran on `771751c1`. The amend after them changes only this Checks section of the PR draft, a Markdown file outside the code, so each result still holds. `validate_pr.py` ran again on the new tip.

- [x] `UV_NO_SYNC=1 make lint`: ruff, ruff format, mypy, import-linter, tsc and ESLint pass on `771751c1`.
- [x] `UV_NO_SYNC=1 make test` (full) on `771751c1`: pytest 6,290 passed with no failure. Vitest 1,762 tests in 89 files pass. The web build and the no-eval check pass.
- [x] `UV_NO_SYNC=1 make security` on `771751c1`: Bandit reports no issue. pip-audit and npm audit in `web/` and `e2e/` report no vulnerability.
- [x] `UV_NO_SYNC=1 make changelog-check` on `771751c1`: 18 fragment files and the Unreleased section pass.
- [x] `flock /dev/shm/pm-e2e.lock make e2e-dev` (full) on `771751c1`: 155 passed. Both tests of `project-archive.spec.ts` ran and passed. The axe-core scans of the control and both Dialogs report 0 violations. The cleanup left no container, network, volume or image tag.
- [x] `.github/scripts/validate_pr.py` with a fake event (base `origin/main` `0f1142a7`, head `HEAD`) prints "PR validation passed." on `771751c1` and on the final tip.
