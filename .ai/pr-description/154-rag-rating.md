## Summary

- Spec: `docs/specs/154-rag-rating.md`
- Test plan: `docs/test-plans/154-rag-rating.md`
- PR draft path: `.ai/pr-description/154-rag-rating.md`
- Build packet I4-04 of `docs/specs/147-increment-4-design.md`, approved by DEC-62.18.
- Requirements covered: PR-02 (RAG row), PR-05, AC-10 notes 1 to 8, AC-02, AC-04, AC-28 rules 1, 5 and 8, D-05, CON-01, DEC-22, DEC-27, DEC-47.2, DEC-50.6, DEC-61.1, DEC-62.11, DEC-62.12, DEC-62.14 and DEC-62.18.
- Behaviour change:
  - `PUT /api/v1/projects/{project_id}/rag` with `If-Match` sets the manual RAG rating with a required reason.
  - Only the owner with the Contributor role and administrators set it. An archived project refuses it.
  - `POST /api/v1/projects` accepts an optional first rating. Every project answer holds the current rating.
  - `GET /api/v1/projects/{project_id}/history` returns the project history to the current owner and administrators.
  - The project page shows the rating, a change Dialog and the history. Create project offers an optional rating.

## Changes

- API:
  - `api/src/pm/modules/projects/rag.py` (new): `set_rag()` in the shared mode of `run_protected_write()`.
  - `api/src/pm/modules/projects/history.py` (new): `project_history()`, with the audience check at each request.
  - `api/src/pm/modules/projects/router.py`, `schemas.py`, `service.py`, `models.py` and `enums.py`: the routes, `RagChange`, `RagView`, `ProjectView.rag`, the rating at creation, the history schemas and the RAG columns.
  - `api/src/pm/modules/activity/enums.py`: `project.rag_changed`.
  - `api/src/pm/policy/actions.py`: `project.set_rag` and `project.history.read`.
  - `api/src/pm/common/problems.py`: `422 rag_unchanged` and the OpenAPI responses.
- Migration: `api/src/pm/db/migrations/versions/0017_project_rag.py`.
- Web: `ProjectRag.tsx` and `ProjectHistory.tsx` (new), `ProjectOverview.tsx`, `ProjectForm.tsx`, `projectsApi.ts`, `api.ts` and `labels.ts`.
- Tests:
  - New: `api/tests/test_project_rag_api.py`, `test_project_history_api.py`, `test_project_rag_access.py`, `test_project_rag_migration.py` and `rag_support.py`. `web/src/ProjectRag.test.tsx`. `e2e/tests/project-rag.spec.ts` with its entry in `e2e/playwright.config.ts`.
  - Updated: `test_projects_api.py` (`rag` key), `test_project_edit_migration.py` and `test_database.py` (head `0017`), and the four route inventories (appended). `web/src/testSupport.ts`, `ProjectOverview.test.tsx` and `ProjectLive.test.tsx` (the `rag` fixture and the empty history answer).
- Packet files: the spec, the test plan, this draft, `docs/changelog/unreleased/154-rag-rating.md` and `log/154-rag-rating.md`.
- No new dependency. No change to a requirement document, the register, ARCHITECTURE.md, an ADR, spec 147 or the Increment 4 catalogue.

## Tests

- [x] AC1: Migration `0017` adds the four RAG columns, the three checks and `project.rag_changed`. It upgrades and downgrades as the spec states. The downgrade keeps every history entry. The runtime privileges do not change.
- [x] AC2: The RAG change sets the rating with a required reason of at most 500 characters. The answer is `200` with the manager view and the new `ETag`. One entry and one `project.changed {change: detail}` row are written. No status, priority, date or task changes.
- [x] AC3: The owner and administrators set the rating, also on Completed and Cancelled projects. Viewers, non-owner Contributors and a downgraded owner get `403`, a suspended owner `401`, an unreadable project `404`, an archived project `403`. A stale `If-Match` gives `409`. Not rated twice gives `422 rag_unchanged`. Nothing changes on a refusal.
- [x] AC4: `ProjectCreate` accepts `rag` and `rag_reason` together and writes one entry. Other combinations get `422`, and no project is created. Without a rating the project is Not rated.
- [x] AC5: `ProjectView.rag` holds the current rating, reason, date and setter, in the read and the list, for every reader. No project answer holds an earlier entry.
- [x] AC6: The history route returns the project entries newest first, in pages of 50, to the current owner and administrators. Others get `403` or `404`. The check follows the current owner at each request.
- [x] AC7: The note 8 proof passes. The RAG change takes `disclosure_revision` `FOR SHARE`, never bumps it and writes no `access.changed`.
- [x] AC8: The AT-106 RAG pairs pass with controlled pauses in both orders. `test_at106_7_12_grant_removal_rejects_grantee_edit` passes.
- [x] AC9: The project page shows the RAG section to every reader. The owner and administrators change the rating in a Dialog, and see the `422` and conflict states and the paged history. A live `detail` frame reloads the rating. Create project offers an optional rating.

AT cases (test names in `api/tests/` unless stated):

- AT-91: `test_at91_1_4_26_27_readers_denied`, `test_at91_7_8_28_managers_rate`, `test_at91_9_10_downgraded_owner_denied`, `test_at91_11_12_suspended_owner_denied`, `test_at91_13_14_readers_read_current`, `test_at91_17_19_unreadable_project`, `test_at91_20_25_note8_proof`. Web AT-91.5, AT-91.6, AT-91.15 and AT-91.16 in `ProjectRag.test.tsx` and `project-rag.spec.ts`.
- AT-93: `test_at93_1_new_project_not_rated` to `test_at93_34_35_create_refused` (AT-93.1 to AT-93.31, AT-93.33 to AT-93.35, without AT-93.27 and AT-93.32). Web AT-93.26 and AT-93.31.
- AT-103: `test_at103_11_12_managers_read_history`, `test_at103_1_4_readers_denied`, `test_at91_13_14_readers_read_current` (AT-103.5 to AT-103.8), `test_at103_9_10_18_19_live_refetch`.
- AT-106: `test_at106_25_29_downgrade`, `test_at106_30_34_owner_transfer`, `test_at106_35_36_grant_removal`, and the rerun of `test_at106_7_12_grant_removal_rejects_grantee_edit` (AT-106.37, AT-106.38).
- AT-28: `test_at28_14_16_stale_revision`. AT-37: `test_at93_8_11_reason_limit`. AT-62.41: `test_at103_9_10_18_19_live_refetch` and the web live case.

### Security review

- [x] Security considerations were reviewed and updated in the linked spec
- [x] Auth/authz behavior changed
- [x] Input validation, data exposure, file access, network access, or dependencies changed
- Reviewer focus:
  - `project.set_rag` and `project.history.read` run on the row that the fresh actor reads inside the transaction (AC-28). An unreadable project gets the missing-project `404` for both routes.
  - The access checks run before the revision check, so a denied user never reads the `409` body.
  - The history audience is checked at each request against the current owner and role (AC-10 note 6).
  - `ProjectView` holds the current entry only. The outbox row and the live frame hold no rating and no reason.
  - Note 8: the RAG change never bumps the disclosure revision and writes no `access.changed`.

## Items for the approver

- Migration `0017`, the number of spec 147, section i. Main ends at `0016` at `5768f7f`.
- Rollback:
  - The downgrade restores `ck_activity_action` as `NOT VALID`, so every `project.rag_changed` entry stays.
  - The downgrade drops the four RAG columns and their checks. The current rating is then lost from `project`, but the newest history entry still holds it. After a downgrade and an upgrade, each project is Not rated until its next change.
  - This differs from spec 147, section i, which lists no data loss for `0017`. The spec records it as a P change (DEC-62.18). An image rollback needs no floor and keeps the columns.
- Note 8 proof (`test_at91_20_25_note8_proof`), the four steps of spec 147, section g:
  1. Research is restricted, with its owner, a granted Contributor, a granted team member, an ungranted Contributor and a Portfolio viewer with a grant. The administrator is the sixth user.
  2. The test records the disclosure revision, the `visible_projects()` and `visible_tasks()` IDs of each user, the grant rows and the project read status of each user.
  3. The owner sets Amber, changes it to Red, then returns it to Not rated.
  4. After each step every recorded value is unchanged, and the outbox holds no `access.changed` row.
  - `test_note8_shared_mode` checks the lock statements. `test_note8_never_bumps` replaces `bump_disclosure_revision()` with a failure, and the RAG changes still pass.
- New names (P): the actions `project.set_rag` and `project.history.read`, the error `422 rag_unchanged`, and `RagView` on `ProjectView`.
- New P details: `rag: "not_rated"` at creation gets `422`. The RAG history entry holds the reason text, as PR-05 requires.

## Not in this PR (Follow-ups)

- I4-09b and I4-10: the AT-106 RAG pairs through the grant and transfer routes. AT-103.13 to AT-103.17 with the transfer route, and the purge of the RAG history from an open page after a transfer or a downgrade.
- I4-12c: AT-93.27 (restore, then change).
- AT-93.32 is a manual case on the I4-17 fixture data.
- I4-15b: the custom value entries of the project history (CF-12) and the CF-05 exemption of the RAG route (DEC-62.14).
- The Increment 4 catalogue names "I4-04" in the test column of these cases. I4-19 or a docs packet can name the test functions of this PR.
- ARCHITECTURE.md 4.5 and 5.1: a later docs packet can name `project.set_rag`, `project.history.read`, `RagView`, `422 rag_unchanged` and the `0017` downgrade.

## Review round 2

- The history read page one again on every project reload, so a `counts` frame dropped the pages of Load more. It now reads again only on a new revision or on Refresh. A new Vitest case covers a `counts` reload.
- The RAG Dialog waits for a reread with another revision after a `409` without a project record. It no longer compares the project objects.
- The full check set ran once on the final tip. The results below are of that run.

## Checks

- [x] `make lint`: ruff, ruff format, mypy, import-linter (4 contracts kept), tsc and ESLint pass.
- [x] `make test`: pytest 5,731 passed with no failure. Vitest 1,647 tests in 84 files, the web build and the no-eval check pass.
- [x] `make security`: Bandit, pip-audit and npm audit in `web/` and `e2e/` report no finding.
- [x] `make changelog-check`: every fragment passes.
- [x] `flock /dev/shm/pm-e2e.lock make e2e-dev`: 148 passed, the two `project-rag` tests included. The cleanup left no container, network, volume or image tag.
- [x] `.github/scripts/validate_pr.py` with a fake event (base `origin/main`, head `HEAD`) passes.
- The required checks for `main` are `test`, `analyze (python)`, `analyze (javascript-typescript)`, `analyze (actions)` and `Validate PR title`.
