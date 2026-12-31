## Summary

- Spec: `docs/specs/158-grant-management-api.md`
- Test plan: `docs/test-plans/158-grant-management-api.md`
- PR draft path: `.ai/pr-description/158-grant-management-api.md`
- Build packet I4-09b of `docs/specs/147-increment-4-design.md`, approved by DEC-62.18. The build plan marks it as risky, so it has its own PR.
- Requirements covered:
  - AC-01, AC-03, AC-12, AC-25 rule 20, AC-27 rules 17 and 18, AC-28 and AC-29 rules 1 and 2
  - LIF-03, OPS-03, DEC-28.5, DEC-29.4, DEC-32.1, DEC-45.15, DEC-47.2 and DEC-50.6
  - DEC-62.4, DEC-62.11, DEC-62.12, DEC-62.15 and DEC-62.18.
- Behaviour change:
  - The owner and administrators add and remove user and team grants, and change the project visibility, in every project state.
  - Each change is an access change: one bump, `access.changed`, one audit row and one project history entry.
  - Managers read the grant list and the grant candidates.
  - The live watcher closes lost subscriptions and refetches team boards and inboxes with partial loss.

## Changes

- API:
  - `api/src/pm/modules/projects/grants.py` (new): grant add and removal, `access_changed()` and `ACCESS_TIMEOUTS`.
  - `api/src/pm/modules/projects/visibility.py` (new): the visibility change with `If-Match`.
  - `api/src/pm/modules/projects/grant_reads.py` (new): the grant list and the candidates.
  - `api/src/pm/modules/projects/router.py`, `schemas.py`, `enums.py`, `service.py` and `history.py`: the routes, the schemas, `GranteeKind`, `grant_views()` and the new history entries.
  - `api/src/pm/modules/activity/enums.py`: four actions. `api/src/pm/common/problems.py`: `409 grant_exists` and the OpenAPI responses.
  - `api/src/pm/live/affected.py`: the `_Before.undo()` branches. Docstrings of `team_affected.py` and `field_affected.py`.
- Migration: `api/src/pm/db/migrations/versions/0020_project_grants.py`.
- Tests:
  - New: `test_project_grants_migration.py`, `test_project_grants_api.py`, `test_project_grants_access.py`, `test_project_grants_handoff.py` and `grant_support.py`.
  - Updated: `test_access_migration.py` (grant privileges), `test_database.py` (head `0020`), `test_project_rag_migration.py` and `test_project_edit_migration.py` (action lists), and the five route and cursor inventories (appended).
- Packet files: the spec, the test plan, this draft, `docs/changelog/unreleased/158-grant-management-api.md` and `log/158-grant-management-api.md`.
- Web: a minimal history guard in `web/src/ProjectHistory.tsx` and the entry types in `projectsApi.ts`. The manager history panel then does not fail on the new entries. Test: `web/src/ProjectHistory.test.tsx`. No new component and no access screen.
- No new dependency. No change to a requirement document, the register, ARCHITECTURE.md, an ADR, spec 147 or the catalogue.

## Tests

- [x] AC1: Migration `0020` gives the runtime role exactly `SELECT, INSERT, DELETE` on `project_access_grant` and adds the four actions to `ck_activity_action`. It upgrades and downgrades as the spec states.
- [x] AC2: `POST /grants` adds a user or a team grant with `201`. A suspended or missing user and a missing team get `422 invalid_reference`. A retired team gets `409 team_retired`. A duplicate gets `409 grant_exists`. A refusal changes nothing.
- [x] AC3: `DELETE /grants/{grant_id}` deletes the grant row with `204`. A grant of another project or an unknown ID gets `404`, and nothing changes.
- [x] AC4: `PUT /visibility` with `If-Match` changes the visibility and raises the revision. No `If-Match` gets `428`, a stale one `409`. The current visibility changes nothing.
- [x] AC5: Every route allows the owner with the Contributor role and administrators, in every project state. Another reader gets `403`. A user who cannot read the project gets `404`. A grant to a Portfolio viewer gives read access and no role.
- [x] AC6: Each write runs as an access change with the `Timeouts` of DEC-62.15. It bumps the disclosure revision once and writes the `access.changed` payload, one audit row and one history entry.
- [x] AC7: `GET /grants` and `GET /grant-candidates` serve managers only. Candidates are enabled users or teams that are not retired, 20 for each page, with the ID and the name only.
- [x] AC8: The AT-106 pairs pass through the grant route with controlled pauses. Removal first: the grantee's task edit gets `404`, and nothing commits. Edit first: it stays, and the next edit gets `404`. A RAG change commits in both orders.
- [x] AC9: The watcher closes the subscriptions of a user who loses the project (AT-88). The AT-102 cases pass with the grant route.
- [x] AC10: The undo branches give `view.refetch` to a team board or an inbox with partial loss. A view that keeps its data gets nothing.
- [x] AC11: The AT-15 regression case passes. The removal of one of two routes keeps the task readable and writable. The removal of the last route denies the next read and edit.
- [x] AC12: The project history panel shows the grant and visibility entries with a neutral text and no grantee ID. An unknown action shows a neutral text and does not fail.

## Items for the approver

- Migration number and `down_revision`:
  - The migration is `0020`, as spec 147 section i. The merge of main at `e9de931` re-points its `down_revision` to `0021` (packet 159). The chain is `0019`, `0021`, `0020`. `alembic heads` shows one head, `0020`.
  - `0019` adds `task.archived` and `task.restored` to `ck_activity_action`. `0021` adds the five `risk_issue.*` actions. The old action list of `0020` holds all of them, so the upgrade and the `NOT VALID` downgrade keep them.
  - The re-point onto `0021` changed these tests:
    - `api/tests/test_project_grants_migration.py`: `test_down_revision`, `test_lists_match_the_enum`, the base revision of the `fresh_database` fixture and of the downgrade, and the task archive and risk/issue action checks
    - `api/tests/test_risk_issue_migration.py`: `test_revision_chain` and `test_grants_and_lists`
    - `api/tests/test_task_archive_migration.py`: `test_revision_on_0018` and `test_lists_match_the_enum`
    - `api/tests/test_project_rag_migration.py`: `test_single_head` and `test_lists_match_the_enum`
    - `api/tests/test_progress_update_migration.py::test_single_head` and `test_project_edit_migration.py::test_lists_match_the_enum`
    - `api/tests/test_database.py::test_alembic_upgrade_and_downgrade` (head `0020`).
- Access paths:
  - Every route: `404` for a user who cannot read the project, then `403` for a non-manager. The checks run on the project row that the fresh actor reads, after `disclosure_revision` `FOR UPDATE`.
  - Grants open a project through `project_visible()`, which already reads user and team grants. A retired team opens nothing (DEC-32.1). A grant never changes a role.
  - Access management works on an archived project (LIF-03, DEC-62.4).
- Purge and no-purge cases:
  - Closed: the project board, project page and task page of a user who loses the project. Within 5 seconds of the commit.
  - `view.refetch`: a team board that loses the cards of the project (AT-107), and an inbox whose notification readability changes.
  - Nothing in these cases:
    - a watcher who keeps the cards through ownership or a user grant
    - a grant on an organisation-visible project
    - a task page that stays readable.
  - The log lists the tests that fail without the undo branches, with the pytest summary lines. The runs give 8 failed without the branches and 9 passed with them.
- AT-106 pairs:
  - DEC-50.6, team grant and user grant routes: removal first, the grantee's edit gets `404`, nothing commits and the revision rises once. Edit first, it stays and the next edit gets `404`.
  - The owner's RAG change against the grant route commits in both orders. It proves the order only.
  - `test_at106_7_12_grant_removal_rejects_grantee_edit` passes as a regression.
- P details of this spec: a visibility change also writes `project.changed {change: detail}`. A grant change writes none. A missing team gets `422 invalid_reference`.

## Not in this PR (Follow-ups)

- I4-10: the owner transfer route, `from_user_id` and `to_user_id`, and the history entry schema of `project.owner_changed`.
- I4-11: the access screen. The WEB parts of AT-14.18 to AT-14.20, AT-88.13 and AT-107.21 to AT-107.27.
- `ACCESS_TIMEOUTS` is defined twice with the same value, in `projects/grants.py` and `progress_updates/service.py`. A later packet can move one constant to `pm.policy.write`.
- Other manager tabs do not see a grant change live. I4-11 can refetch the access section after its own write.
- ARCHITECTURE.md 4.5 and 6.4: the grant routes, the access-change `Timeouts` in use and the undo branches, for the next docs packet.

## Checks

The checks ran on the merge tip `6eed306`, after the merge of `origin/main` at `07b41fc` (packet 161). The amend that records them changes only this PR draft and the packet log.

- `UV_NO_SYNC=1 make lint`: passed.
- `UV_NO_SYNC=1 make test`: passed. 6,182 pytest tests, 1,745 Vitest tests in 88 files, the web build and the no-eval check.
- `UV_NO_SYNC=1 make security`: passed. Bandit reports no finding. pip-audit and npm audit in `web/` and `e2e/` find no vulnerability.
- `UV_NO_SYNC=1 make changelog-check`: passed, 16 fragments.
- `flock /dev/shm/pm-e2e.lock make e2e-dev`: 152 passed, 1 failed.
  - The failed test is `at108-restored-tab.spec.ts:36`. The sign-in of the viewer did not show "Signed in as" within 20 seconds.
  - Rerun of the `at108` project alone on the same tip: 52 passed.
  - The previous round saw AT-108 sign-in steps fail on `origin/main` too. This packet changes no sign-in code. Every run removed its stack.
- `uv run --no-sync alembic heads`: one head, `0020`. Packet 161 adds no migration, so no re-point.
- `.github/scripts/validate_pr.py` with base `07b41fc` and head `HEAD`: passed on the amended tip.
- Bulk archive of packet 161 reads tasks through `project_visible()`, which holds the grant routes of this packet. A task in a project that the actor cannot read is `not_found` and stays as it is. Both writes lock `disclosure_revision` first. No code change.

🤖 Generated with [Claude Code](https://claude.com/claude-code)
