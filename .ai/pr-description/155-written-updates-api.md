## Summary

- Spec: `docs/specs/155-written-updates-api.md`
- Test plan: `docs/test-plans/155-written-updates-api.md`
- PR draft path: `.ai/pr-description/155-written-updates-api.md`
- Build packet I4-05 of `docs/specs/147-increment-4-design.md`, approved by DEC-62.18. I4-06, the updates screen, follows in a later PR.
- Requirements covered:
  - 01 section 2.2, PUB-01, PUB-02, PUB-03, LIF-03, D-05, CON-01 and FND-01
  - AC-10, AC-02, AC-20, AC-25 rule 20, AC-27 rules 6, 11 and 14, AC-28 and AC-29
  - DEC-62.11, DEC-62.15 and DEC-62.18.
- Behaviour change:
  - Every reader of a project lists its published updates, newest first. The first item is the latest update.
  - The owner and administrators publish on a project that is not archived. They correct and withdraw with `If-Match` and a reason in every project state.
  - Administrators restore withdrawn updates, list them and read every revision.
  - A correction keeps `progress_published_at` and sets `edited_at`. A restoration keeps the original publication time.
  - A correction, a withdrawal and a restoration bump the disclosure revision. Every change writes `project.changed` with no text.

## Changes

- API:
  - `api/src/pm/modules/progress_updates/` (new): `models.py`, `enums.py`, `schemas.py`, `reading.py`, `service.py` and `router.py`.
  - `api/src/pm/policy/actions.py`: `progress_update.publish`, `progress_update.correct`, `progress_update.restore` and `progress_update.revisions.read`.
  - `api/src/pm/live/enums.py`: the `project.changed` change values `updates` and `withdrawn`.
  - `api/src/pm/common/problems.py`: `409 update_withdrawn`, `409 update_not_withdrawn` and the OpenAPI responses.
  - `api/src/pm/main.py` and `api/src/pm/db/tables.py`: the router and the table module.
- Migration: `api/src/pm/db/migrations/versions/0018_progress_update.py`, on `0017` of packet 154.
- Tests: `api/tests/test_progress_updates_api.py`, `test_progress_update_migration.py`, `test_live_progress_updates.py` and `update_support.py` (new). New entries at the end of the write inventory, read snapshot inventory, route protection and authorize tests. `test_database.py` pins `0018` as the head. `test_project_rag_migration.py` no longer pins `0017` as the head.
- Packet files: the spec, the test plan, this draft, `docs/changelog/unreleased/155-written-updates-api.md` and `log/155-written-updates-api.md`.
- No web change, no new dependency. No change to a requirement document, the register, ARCHITECTURE.md, an ADR or spec 147.

## Tests

- [x] AC1: Migration `0018` creates the tables, the check and the index. The runtime role has exactly `SELECT, INSERT, UPDATE` on `progress_update` and `SELECT, INSERT` on `progress_update_revision`. Upgrade, downgrade and a second upgrade succeed.
- [x] AC2: The owner and administrators publish in Open and Closed projects, with the server time and the publisher as author. A new update appends a record. Viewers and non-owner Contributors get `403`, non-readers `404`, an archived project `403`. The list is newest first, in pages of 50 and at most 200.
- [x] AC3: The owner and administrators correct with `If-Match` and a reason in every state. The publication time stays, `edited_at` is set. The current owner corrects an update of a former owner. Denials change nothing. A stale revision gets `409`.
- [x] AC4: The owner and administrators withdraw with `If-Match` and a reason in every state. The update leaves every ordinary list and total. The latest remaining update comes first, or the list is empty. Other readers get `404` for a withdrawn update.
- [x] AC5: Only administrators restore with a reason, and the original publication time stays. Only administrators read the revisions and the `include_withdrawn` list. Other readers get `403`.
- [x] AC6: Correction, withdrawal and restoration run in the access-change mode with the DEC-62.15 timeouts, bump the disclosure revision and write `access.changed {kind, project_id}`. Publication bumps nothing. The `project.changed` events carry `updates` or `withdrawn` and no text.
- [x] AC7: Over-limit, blank or missing body and reason and extra keys get `422`. Nothing is stored or truncated. 10,000 characters and Unicode text outside the Basic Multilingual Plane are stored unchanged.
- [x] AC8: A task edit and a project edit do not change a written update (AT-45 sentence 3).

## Items for the approver

- Migration number: `0018`, on `0017` of packet 154, as in spec 147, section i. The branch merges `origin/main` at `0acfb4c`.
- The migration holds exactly the spec row. It has no check on `progress_update_revision.kind` and no index on `progress_update_id`. "Not in this PR" lists them.
- Disclosure bumps: a correction, a withdrawal and a restoration hold the global `disclosure_revision` row `FOR UPDATE` for one short transaction, with `Timeouts(lock="2s", statement="10s")` (DEC-62.15). Every other protected write waits meanwhile. I4-17 measures the hold. A publication runs in the shared mode.
- P details that the spec sets, with reasons in "Changes to P statements of spec 147":
  - the `include_withdrawn` parameter and the `204` withdrawal answer
  - paged revisions and the body in every revision row
  - a restoration without `If-Match`.
- For every reader who is not an administrator, a withdrawn update is a missing record (`404`), also for its own owner.

## Not in this PR (Follow-ups)

- I4-06: the updates screen, the `updates` and `withdrawn` change values in the web project page, and the administrator list of withdrawn updates.
- A later migration: the kind check and the `progress_update_id` index of `progress_update_revision`.
- ARCHITECTURE.md 4.5, 5.1 and 6.1: the action names, the shipped revision number and the built change values. A later docs packet records them.

## Checks

All checks ran once on the round 3 merge commit, after the merge of `origin/main` at `0acfb4c`. The last amend changes only this draft and the packet log.

- `UV_NO_SYNC=1 make lint`: passed. import-linter keeps 4 contracts.
- `UV_NO_SYNC=1 make test`: passed.
  - pytest: 5821 passed in 26 minutes, with no failure.
  - Vitest: 1647 tests in 84 files passed.
  - The web build and the no-eval check passed.
- `UV_NO_SYNC=1 make security`: passed. pip-audit and both npm audits found no vulnerabilities.
- `UV_NO_SYNC=1 make changelog-check`: passed, 10 fragments.
- `flock /dev/shm/pm-e2e.lock make e2e-dev`: 147 passed, 1 failed.
  - The failure is `at108-back-forward.spec.ts:44` (AT-108). The test timed out after 240 seconds while it waited for the Sign in link.
  - The test covers sign-out and the browser history. It touches no update code.
  - A rerun of the `at108` project alone passed: 52 passed, with its dependencies.
- `.github/scripts/validate_pr.py` with a fake event, base `0acfb4c` and head on the final tip: passed.
- `alembic heads`: one head, `0018`.

## Review round 2

- The ungranted administrator corrects, withdraws and restores on the restricted project (AT-02.47, AT-02.48). A non-reader gets `404` on a restoration.
- Paged walks of the revisions and of the administrator list.
- Only the administrator list runs the withdrawal reason subquery. Other reads select a null reason, and the response schema stays the same.
- Each change reads the clock once. `edited_at` and `withdrawn_at` equal the `occurred_at` of their revision rows.

## Review round 3

- The branch merges `origin/main` at `0acfb4c`, with packet 154 and its revision `0017`.
- The migration is now `0018_progress_update.py` on `0017`. Its content does not change.
- The shared inventories keep the entries of both packets, main first.

## Security review

- New routes check a policy action on the project row that the fresh actor reads in the write transaction (AC-28). Non-readers get the `404` of a missing record.
- Withdrawn bodies and revisions reach administrators only (AC-20). No outbox row and no frame holds a body or a reason (AC-27 rules 6 and 11).
- Plain text with length limits and `StorableText`. Extra keys are refused. No secret, file, network or dependency change.
