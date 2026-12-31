## Summary

- Spec: `docs/specs/159-risks-issues-api.md`
- Test plan: `docs/test-plans/159-risks-issues-api.md`
- PR draft path: `.ai/pr-description/159-risks-issues-api.md`
- Build packet I4-07 of `docs/specs/147-increment-4-design.md`, approved by DEC-62.18. I4-08, the register screen, follows in a later PR.
- Requirements covered:
  - 01 section 2.1, PUB-01, PUB-03, LIF-03, CF-12, FND-01, D-05 and CON-01
  - AC-02, AC-04, AC-11, AC-20, AC-25 rule 20, AC-27 rules 6, 11 and 14, and AC-28
  - DEC-10, DEC-27(7), DEC-54.1, DEC-62.2, DEC-62.10, DEC-62.11, DEC-62.15 and DEC-62.18.
- Behaviour change:
  - Every reader of a project reads its register of risks and issues, unresolved by default, Portfolio viewers included.
  - The owner and administrators create and make managed edits (kind, status, responsible person) on a project that is not archived.
  - A text change is a correction with a reason, in every project state. Readers see the "Edited" marker.
  - The owner and administrators withdraw with a reason. Administrators restore and read the revisions. The owner and administrators read the history.
  - The project read and the project list hold `risk_count` and `issue_count`.
  - A correction, a withdrawal and a restoration bump the disclosure revision. A create and a managed edit do not.

## Changes

- API:
  - `api/src/pm/modules/risks_issues/` (new): `enums.py`, `models.py`, `schemas.py`, `reading.py`, `service.py`, `withdrawal.py`, `history.py`, `candidates.py` and `router.py`.
  - `api/src/pm/policy/actions.py`: six `risk_issue.*` actions. `api/src/pm/policy/selectors.py`: `responsible_candidates()`.
  - `api/src/pm/modules/activity/`: five `risk_issue.*` actions, the column `risk_issue_id`, its check and index, and `record_risk_issue_activity()`.
  - `api/src/pm/modules/projects/`: `risk_count` and `issue_count` on `ProjectView`.
  - `api/src/pm/live/enums.py`: the `project.changed` change value `risks_issues`.
  - `api/src/pm/common/problems.py`: `422 correction_with_managed_edit`, `409 risk_issue_withdrawn`, `409 risk_issue_not_withdrawn` and the OpenAPI responses.
  - `api/src/pm/main.py` and `api/src/pm/db/tables.py`: the router and the table module.
- Migration: `api/src/pm/db/migrations/versions/0021_risk_issue.py`, on `0019`.
- Tests: `test_risks_issues_api.py`, `test_risks_issues_pub01.py`, `test_responsible_candidates.py`, `test_live_risks_issues.py`, `test_risk_issue_migration.py` and `risk_support.py` (new). New entries at the end of the shared inventories and `test_authorize.py`. `test_database.py`, `test_progress_update_migration.py`, `test_task_archive_migration.py` and `test_risk_issue_migration.py` pin `0021` as the head.
- `README.md`: the three runtime grant lines of the new tables and sequence.
- Packet files: the spec, the test plan, this draft, `docs/changelog/unreleased/159-risks-issues-api.md` and `log/159-risks-issues-api.md`.
- No web change, no new dependency. No change to a requirement document, the register, ARCHITECTURE.md, an ADR or spec 147.

## Tests

- [x] AC1: Migration `0021` creates the tables, the sequence, the checks, the column and the indexes, on `0019`. The runtime role has exactly `SELECT, INSERT, UPDATE` on `risk_issue`, `SELECT, INSERT` on `risk_issue_revision` and `USAGE` on the sequence. Upgrade, downgrade and a second upgrade succeed.
- [x] AC2: The owner and administrators create with a kind and a nonblank title. The default status is Open. The `RI-` display ID comes from its own sequence (AT-98). Viewers and non-owner Contributors get `403`, non-readers `404`. Over-limit text gets `422`, and the limits are stored unchanged.
- [x] AC3: A create and a managed edit succeed in the Open and Closed states and get `403` on an archived project (LIF-03).
- [x] AC4: Every reader reads the non-withdrawn risks/issues. The register is unresolved by default, filters by kind and status, and pages by 50 with at most 200.
- [x] AC5: The responsible person is an unsuspended user who can read the project, viewers included. Others get `422 invalid_reference`. A suspended person stays stored and reads as not active. Only managers read the candidates, 20 for each page, ID and name only.
- [x] AC6: A kind, status or responsible person change is a managed edit without a reason and without a disclosure bump. Text and managed fields together get `422 correction_with_managed_edit`. A stale `If-Match` gets `409`. Non-owner Contributors and viewers get `403`.
- [x] AC7: A text change with a reason is a correction in every state, with the "Edited" marker and a revision. The owner and administrators withdraw. Only administrators restore and read the revisions. Correction, withdrawal and restoration bump the disclosure revision and write `access.changed {kind, project_id}`. No event holds text.
- [x] AC8: `ProjectView` holds `risk_count` and `issue_count`. A risk/issue is never a card and changes no task or task count (AT-12).
- [x] AC9: A search for the `RI-` display ID or a title word returns no risk/issue (AT-137.12, AT-137.14).
- [x] AC10: The owner and administrators read the history, newest first, with no text and no reason. Non-owner Contributors and viewers get `403`, non-readers `404`.

## Items for the approver

- Migration number: spec 147, section i, lists this content as row `0019`. Packets 157 and 158 hold `0019` and `0020`. So this packet adds `0021_risk_issue.py`.
  - Packet 157 merged first. The merge-main round sets `down_revision` to `0019`. The old action list is the list of `0019`, with `task.archived` and `task.restored`. One head exists, `0021`.
  - The downgrade deletes the `risk_issue.*` history entries with the tables. A kept entry has no `risk_issue_id` and blocks a second upgrade. The log gives the detail.
- Correction and managed-edit split (DEC-62.2): text fields with a reason are a correction, managed fields without a reason are a managed edit. Both in one body get `422 correction_with_managed_edit`, before `If-Match`. A managed edit with a reason gets the validation `422`.
- Disclosure bumps: a correction, a withdrawal and a restoration hold the global `disclosure_revision` row `FOR UPDATE` for one short transaction, with `Timeouts(lock="2s", statement="10s")` (DEC-62.15). Every other protected write waits meanwhile. I4-17 measures the hold. A create and a managed edit run in the shared mode.
- P details that the spec sets, with reasons in "Changes to P statements of spec 147":
  - the `created` revision kind, the `include_withdrawn` parameter, the `204` withdrawal answer and a restoration without `If-Match`
  - the register order, the history content without text or reason, and the counts on an archived project.

## Merge notes

- `api/tests/test_database.py`, `test_single_head` in `api/tests/test_progress_update_migration.py`, `test_revision_on_0018` in `api/tests/test_task_archive_migration.py` and `test_revision_chain` in `api/tests/test_risk_issue_migration.py` pin `0021` as the only head.
- Packet 157 merged first. The merge-main round put `0021` on `0019` and kept both packets in every shared inventory, enum and problem list.
- The task archive changes no risk/issue, and the risk/issue writes change no task. The archive rules (LIF-03, every project state) and the risk/issue rules use different policy actions.

## Review round 2

- The register cursor checks only that its row belongs to the project. A row closed or withdrawn between two pages no longer breaks the next page.
- With `include_withdrawn=true` and no `status`, the administrator list holds every status.
- The other cursors keep their anchor checks. History and revision rows are append-only and never leave their set. The candidate cursor keeps the packet 094 rule.
- A no-op correction still takes `disclosure_revision` `FOR UPDATE`, as packet 155 and the spec 147 cost note do.

## Not in this PR (Follow-ups)

- I4-08: the register screen, the `risks_issues` and `withdrawn` change values in the web project page, and the "No longer active" label.
- I4-15a and I4-15b: custom fields and the `custom_values` column on risks/issues.
- A later migration, no later than I4-08: the kind check and the `risk_issue_id` index of `risk_issue_revision`. The register screen reads the last withdrawal reason from that table.
- I4-17: the measurement of the `disclosure_revision` hold also covers refused and no-op correction `PATCH` calls. These take the row `FOR UPDATE` before the checks, as packet 155 does.
- ARCHITECTURE.md 4.5, 5.1 and 6.1: the action names, the shipped revision number `0021`, the `created` revision kind and the built change value. A later docs packet records them.

## Checks

The checks ran on the merge commit with main (packet 157 and packet 160). The amend changes only this draft.

- `UV_NO_SYNC=1 make lint`: passed.
- `UV_NO_SYNC=1 make test`: passed.
  - pytest: 6061 passed, with no failure.
  - Vitest: 1737 tests in 87 files passed.
  - The web build and the no-eval check passed.
- `UV_NO_SYNC=1 make security`: passed. pip-audit and both npm audits found no vulnerabilities.
- `UV_NO_SYNC=1 make changelog-check`: passed, 14 fragments.
- `flock /dev/shm/pm-e2e.lock make e2e-dev`: 152 passed. The cleanup left nothing.
- `uv run --no-sync alembic heads`: one head, `0021`.
- `.github/scripts/validate_pr.py` with a fake event, base `origin/main` and head on the final commit: passed.

## Security review

- Authorisation: each write checks a policy action on the project row that the fresh actor reads in the write transaction (AC-28). A non-reader gets the same `404` as a missing record.
- Non-disclosure: withdrawn records, revisions and reasons reach administrators only (AC-20). The history holds no text or reason. No outbox row or frame holds text. The candidates hold ID and name only, for managers only.
- Input: plain text with limits and `StorableText`, extra keys refused, database checks behind the schemas, escaped name search.
- No secret, no new dependency, no file system or network change.
