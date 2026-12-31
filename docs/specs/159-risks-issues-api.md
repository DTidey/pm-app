# Add the risks and issues API

**Spec file:** `docs/specs/159-risks-issues-api.md`  
**Spec slug:** risks-issues-api  
**Status:** Draft  
**Owner:** DTidey  
**Date:** 2026-12-30

## Problem statement

- Each project must hold a register of risks and issues (01 section 2.1, DEC-10). Main has no risk/issue table and no risk/issue route.
- The owner and administrators manage the register (AC-11). Every reader of the project reads it, Portfolio viewers included (AC-02, AC-04).
- A text change is a PUB-01 correction with a reason and retained revisions (DEC-62.2). A withdrawal and an administrator restoration follow PUB-01 and AC-20.
- The project page shows separate unresolved risk and issue counts (02). A risk/issue is never a card and is not in search (DEC-10, FND-01).
- This packet is build packet I4-07 of `docs/specs/147-increment-4-design.md`. DEC-62.18 approves that design and build plan.
- I4-08 adds the register screen after this packet merges. This packet adds no web screen.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| Section 2.1 | C | 01-work-management | A risk/issue belongs to one project and has a kind, a title, a description, a responsible person, a status and action notes |
| DEC-10 | C | 07-decision-register | The project, the kind and a nonblank title are required. The default status is Open. The statuses are Open, In Progress and Closed. A responsible person is active and can view the project. A risk/issue is never a card |
| DEC-27(7) | C | 07-decision-register | Display IDs with the prefix `RI-` from their own sequence (AT-98) |
| DEC-62.2 | C | 07-decision-register | A text change is a PUB-01 correction with a reason. A kind, status or responsible person change is a managed edit without a reason |
| DEC-62.10 | C | 07-decision-register | The responsible person candidates are the unsuspended users who can read the project, Portfolio viewers included |
| DEC-62.11 | C | 07-decision-register | Title 250, description 20,000, action notes 10,000, reason 500 characters. List pages of 50, at most 200. Candidate pages of 20 |
| DEC-62.15 | C | 07-decision-register | The correction, the withdrawal and the restoration use `Timeouts(lock="2s", statement="10s")` |
| DEC-62.18 | C | 07-decision-register | Builds I4-07 as spec 147 designs it, with the P details of "Changes to P statements of spec 147" |
| DEC-54.1 | C | 07-decision-register | AT-137.12 runs with a risk/issue present |
| PUB-01 | C | 01-work-management | Correction and withdrawal by the owner or an administrator with a reason. Immutable revisions. Restoration by administrators, audited |
| PUB-03 | C | 01-work-management | A withdrawn risk/issue leaves every ordinary read, the register and the unresolved counts |
| AC-02 | C | 03-access-control | A Portfolio viewer reads risks/issues and cannot write (AT-38) |
| AC-04 | C | 03-access-control | Risks/issues inherit project visibility. A user who cannot read the project gets `404` |
| AC-11 | C | 03-access-control | Only the owner with the Contributor role and administrators manage risks/issues. A responsible person is not thereby an editor |
| AC-20 | C | 03-access-control | Only administrators restore and read withdrawn records and the retained text |
| AC-25 rule 20 | C | 03-access-control | A correction, a withdrawal and a restoration bump the disclosure revision in the same transaction. A create and a managed edit do not |
| AC-27 rules 6, 11 and 14 | C | 03-access-control | The live events hold no text. A withdrawal writes `project.changed {change: withdrawn}` |
| AC-28 | C | 03-access-control | Every write runs in `run_protected_write()` with the fresh actor |
| LIF-03 | C | 01-work-management | "Create or edit a risk/issue": Open and Closed, denied on an archived project. "Correct, withdraw or restore published text": every state |
| CF-12 | C | 01-work-management | The history of each risk/issue for the owner and administrators |
| FND-01 | C | 01-work-management | Search has no risk/issue branch. This packet changes no search code |
| D-05, CON-01 | C | 01-work-management, ARCHITECTURE.md | Every edit and the withdrawal use `If-Match` on the risk/issue revision (AT-28) |

## Scope

In scope:

- The module `api/src/pm/modules/risks_issues/` with the routes of spec 147, section b.
- Six policy actions for the routes.
- The selector `responsible_candidates()` in `api/src/pm/policy/selectors.py`.
- `risk_count` and `issue_count` on `ProjectView`.
- The `Change` value `risks_issues` of `project.changed`.
- Five `risk_issue.*` activity actions and `record_risk_issue_activity()`.
- Migration `0021`, the `0019` row of spec 147, section i.

Out of scope / non-goals:

- The register screen and every web change (I4-08).
- Custom fields on risks/issues and the `custom_values` column (I4-15a, I4-15b).
- Grants, owner transfer and archive writes.
- Search changes. Search has no risk/issue branch (FND-01).
- Any change to a requirement document, the register, ARCHITECTURE.md, an ADR or spec 147. "Follow-ups" lists the needed changes.

## Assumptions

- Main holds `0018_progress_update.py` of packet 155 and `0019_task_archive.py` of packet 157. This packet adds `0021` on top of `0019`.
- Packet 158 holds `0020` and is not merged.
- The project page topic of packet 153 exists. `project.changed` with empty `changed_keys` reaches every reader of the page.

## Proposed behavior / API

### Public interface

- `api/src/pm/modules/risks_issues/` (new): `enums.py`, `models.py`, `schemas.py`, `reading.py`, `service.py`, `withdrawal.py`, `history.py`, `candidates.py` and `router.py`.
- `api/src/pm/policy/actions.py`: `risk_issue.write`, `risk_issue.correct`, `risk_issue.restore`, `risk_issue.revisions.read`, `risk_issue.history.read` and `risk_issue.candidates.read`.
- `api/src/pm/policy/selectors.py`: `responsible_candidates(project_id)`.
- `api/src/pm/modules/activity/`: the actions `risk_issue.created`, `risk_issue.edited`, `risk_issue.corrected`, `risk_issue.withdrawn` and `risk_issue.restored`, the column `risk_issue_id` and `record_risk_issue_activity()`.
- `api/src/pm/modules/projects/`: `ProjectView.risk_count` and `ProjectView.issue_count`.
- `api/src/pm/live/enums.py`: `Change.RISKS_ISSUES`.
- `api/src/pm/common/problems.py`: `422 correction_with_managed_edit`, `409 risk_issue_withdrawn` and `409 risk_issue_not_withdrawn`.
- `api/src/pm/main.py` and `api/src/pm/db/tables.py`: the router and the table module.
- `api/src/pm/db/migrations/versions/0021_risk_issue.py` (new).

### Routes

| Route | Who | Answer |
|---|---|---|
| `GET /api/v1/projects/{project_id}/risks-issues?kind=&status=&limit=&cursor=&include_withdrawn=` | Every reader of the project. `include_withdrawn=true`: administrators only | `200` `RiskIssuePage` |
| `POST /api/v1/projects/{project_id}/risks-issues` | Owner, administrator. Open and Closed | `201` `RiskIssueView`, `ETag` |
| `GET /api/v1/risks-issues/{risk_issue_id}` | Every reader of the project | `200` `RiskIssueView`, `ETag` |
| `PATCH /api/v1/risks-issues/{risk_issue_id}` with `If-Match` | Owner, administrator. A correction: every state. A managed edit: Open and Closed | `200` `RiskIssueView`, `ETag` |
| `POST /api/v1/risks-issues/{risk_issue_id}/withdraw` with `If-Match` and `{reason}` | Owner, administrator. Every state | `204` |
| `POST /api/v1/risks-issues/{risk_issue_id}/restore` with `{reason}` | Administrators. Every state | `200` `RiskIssueView`, `ETag` |
| `GET /api/v1/risks-issues/{risk_issue_id}/revisions?limit=&cursor=` | Administrators | `200` `RevisionPage` |
| `GET /api/v1/risks-issues/{risk_issue_id}/history?limit=&cursor=` | Owner, administrator | `200` `HistoryPage` |
| `GET /api/v1/projects/{project_id}/responsible-candidates?q=&cursor=` | Owner, administrator | `200` `CandidatePage` |

- `RiskIssueView`: `id`, `project_id`, `display_id`, `kind`, `title`, `description`, `status`, `responsible_person`, `action_notes`, `edited_at`, `created_at`, `created_by`, `updated_at`, `revision`, `withdrawn` and `withdrawal`.
  - `responsible_person` holds `id`, `name` and `active`. `active` is false for a suspended user. The screen shows "No longer active".
  - `edited_at` is the "Edited" marker of a correction.
  - `withdrawal` holds `withdrawn_at`, `withdrawn_by` and `reason`. It is set only for administrators. The reason is set only in the administrator list.
- `RiskIssuePage`: `items`, `total` and `next_cursor`. Newest display number first.
  - Without `status`, the register lists Open and In Progress (the 02 register default). `status` repeats, for example `status=open&status=closed`.
  - With `include_withdrawn=true` and without `status`, the administrator list holds every status. So an administrator finds a withdrawn Closed record to restore.
  - The cursor holds the display number of the last row and binds the project and the filters. The next page starts after that number, also when the row is closed or withdrawn meanwhile.
  - `kind` is `risk` or `issue`. Without it, both kinds are listed.
- `RevisionView`: `id`, `kind` (`created`, `corrected`, `withdrawn` or `restored`), `title`, `description`, `action_notes`, `reason`, `actor` and `occurred_at`. Oldest first.
- `HistoryPage`: newest first. Each entry holds `id`, `occurred_at`, `actor` and `action`, and the fields of its action:
  - `risk_issue.created`: `kind`, `status` and `responsible_person`
  - `risk_issue.edited`: `fields`, and `kind`, `status` and `responsible_person` with their old and new values, or null when unchanged
  - `risk_issue.corrected`: `fields`, the names of the corrected text fields only
  - `risk_issue.withdrawn` and `risk_issue.restored`: no other field.
- `CandidatePage`: `items` with `id` and `name` only, and `next_cursor`. 20 for each page, in name order. `q` is a name text of at most 200 characters.
- `ProjectView` gets `risk_count` and `issue_count`: the Open and In Progress risks and issues that are not withdrawn.

### Request bodies

- Create: `kind` (required), `title` (required, nonblank, at most 250), `description` (at most 20,000), `status` (default `open`), `responsible_person_id` and `action_notes` (at most 10,000).
- PATCH: any of `kind`, `status`, `responsible_person_id`, `title`, `description`, `action_notes` and `reason`.
  - Text fields (`title`, `description`, `action_notes`) make a correction. It needs `reason`, nonblank and at most 500.
  - Managed fields (`kind`, `status`, `responsible_person_id`) make a managed edit. It takes no `reason`.
  - Null clears the description, the action notes or the responsible person. Null for the title, the kind or the status gets `422`.
  - A body with no field other than `reason` gets `422`.
- Withdraw and restore: `reason`, nonblank and at most 500.
- Every text refuses the NUL character. A request with another key gets `422`, so a caller cannot set the project, the display number or the revision.

### Answer codes

- A project that the actor cannot read, a missing project and a missing risk/issue: `404 not_found`.
- A withdrawn risk/issue for a reader who is not an administrator: `404 not_found` on every risk/issue route (AC-20).
- A readable project and an action that the policy denies: `403 forbidden`. This includes a create or a managed edit on an archived project (LIF-03).
- The candidates route for a reader who is not a manager: `404 not_found` (spec 147, section b).
- A PATCH with text fields and managed fields: `422 correction_with_managed_edit`, with or without a reason.
- A responsible person who is not a candidate, or a missing user: `422 invalid_reference`.
- A missing or malformed `If-Match`: `428 if_match_required`.
- A stale `If-Match`: `409 revision_conflict` with `current`, the record as the actor reads it (CON-01).
- An administrator edits or withdraws a withdrawn risk/issue: `409 risk_issue_withdrawn`. An administrator restores one that is not withdrawn: `409 risk_issue_not_withdrawn`.
- A text or a reason outside its limit, or blank: `422`. Nothing is stored, so nothing is truncated.

### Order of the checks

1. Request validation: `422`. Then text and managed fields together: `422 correction_with_managed_edit`. Then `If-Match`: `428`.
2. `run_protected_write()`: `disclosure_revision` `FOR SHARE` for a create and a managed edit, `FOR UPDATE` for a correction, a withdrawal and a restoration. Then the fresh actor.
3. The project row `FOR SHARE` through `visible_projects()`: `404`. For a risk/issue route, an unlocked read of the risk/issue names its project first. Then the risk/issue row `FOR UPDATE`.
4. A withdrawn risk/issue and an actor who is not an administrator: `404`.
5. The policy action: `403`.
6. The state of the risk/issue: `409 risk_issue_withdrawn` or `409 risk_issue_not_withdrawn`.
7. The revision: `409 revision_conflict`.
8. The responsible person: `422 invalid_reference`.

### Effects

- Create: one `risk_issue` row with the next `RI-` number. One `created` revision with the text. One `risk_issue.created` history entry. One `project.changed {change: risks_issues}`. No disclosure bump.
- Managed edit: the changed fields, revision plus 1. One `risk_issue.edited` history entry with the old and new values. One `project.changed {change: risks_issues}`. No revision row, no "Edited" marker, no disclosure bump. The same values change nothing and write nothing.
- Correction: the changed text, `edited_at`, revision plus 1. One `corrected` revision with the text after the change and the reason. One `risk_issue.corrected` history entry with the field names. The same text changes nothing and writes nothing.
- Withdrawal: `withdrawn`, `withdrawn_at`, `withdrawn_by`, revision plus 1. One `withdrawn` revision with the text and the reason. One `risk_issue.withdrawn` history entry.
- Restoration: `withdrawn` false, revision plus 1. The fields of the last withdrawal stay. One `restored` revision with the text and the reason. One `risk_issue.restored` history entry.
- Correction, withdrawal and restoration: `bump_disclosure_revision()` in the same transaction with `{kind, project_id}`. `kind` is `risk_issue.corrected`, `risk_issue.withdrawn` or `risk_issue.restored`. Then `project.changed` with `change: "risks_issues"`, or `change: "withdrawn"` for a withdrawal.
- No event, no frame and no history entry holds text or a reason. `access.changed` never leaves the server.
- No write changes a task, a task count or a board (DEC-10, AT-12).

### Migration `0021`

- Spec 147, section i, lists this content as row `0019`. Revision numbers follow the merge order (the `0005` rule). Packets 157 and 158 hold `0019` and `0020`.
- So this revision is `0021`, with `down_revision` `0019`. Packet 157 merged first, so the merge-main round put `0021` on `0019`. The repository has one head, `0021`.
- Table `risk_issue`: `id`, `project_id`, `display_number`, `kind`, `title`, `description`, `responsible_person_id`, `status`, `action_notes`, `withdrawn`, `withdrawn_at`, `withdrawn_by`, `edited_at`, `revision`, `created_at`, `created_by`, `updated_at` and `updated_by`. No `custom_values` column.
- Sequence `risk_issue_display_number_seq`, owned by `risk_issue.display_number`.
- Checks: `ck_risk_issue_kind`, `ck_risk_issue_status`, `ck_risk_issue_title` (nonblank, at most 250), `ck_risk_issue_description` (at most 20,000) and `ck_risk_issue_action_notes` (at most 10,000).
- Index `ix_risk_issue_project` on (`project_id`, `withdrawn`, `status`).
- Table `risk_issue_revision`: `id`, `risk_issue_id`, `kind`, `title`, `description`, `action_notes`, `reason`, `actor_id` and `occurred_at`.
- Column `activity.risk_issue_id` with `ck_activity_risk_issue` (a `risk_issue.*` action needs it) and index `ix_activity_risk_issue` on (`risk_issue_id`, `occurred_at`, `id`).
- `ck_activity_action` holds every action of revision `0019` and the five `risk_issue.*` actions. Revision `0019` adds `task.archived` and `task.restored`.
- Grants to the runtime role: `SELECT, INSERT, UPDATE` on `risk_issue`, `SELECT, INSERT` on `risk_issue_revision` and `USAGE` on the sequence.
- The downgrade deletes the `risk_issue.*` history entries, drops the column and both tables, and restores the older action check as `NOT VALID`. Spec 147, section i: the runbook allows an image rollback only, once a risk/issue exists.

### Changes to P statements of spec 147

DEC-62.18 keeps the New statements of spec 147 as P. This packet sets these details, each with its reason:

- The migration is `0021`, not `0019`. Packets 157 and 158 took `0019` and `0020` first (the `0005` rule).
- The first revision kind is `created`, not `published`. A risk/issue is created, and ARCHITECTURE.md 5.1 names the form of `progress_update_revision` without its kind names.
- The administrator list is the `include_withdrawn=true` parameter of the register, as in packet 155. Spec 147 names no route for withdrawn risks/issues, and an administrator needs one to find a record to restore. Without `status`, it holds every status, because a withdrawn record is often Closed.
- A withdrawal answers `204` with no body, as in packet 155. Only administrators read withdrawn content (AC-20).
- A restoration takes no `If-Match`, as in packet 155. The state check `409 risk_issue_not_withdrawn` orders two concurrent restorations.
- The revisions and the history are paged as the other lists, 50 for each page and at most 200.
- The register is ordered by display number, newest first. Spec 147 names no order.
- The history entries hold the field names, kinds, statuses and user IDs, never text or a reason. Administrators read the text and the reason in the revisions (AC-20).
- The `PATCH` reason is part of the correction body. A managed edit with a reason gets the validation `422`, so a reason never goes unstored.
- The owner and administrators read the candidates in every project state, an archived project too. It is a read without an effect.
- The downgrade deletes the `risk_issue.*` history entries. Without `risk_issue_id` they name no record, and they fail `ck_activity_risk_issue` at the next upgrade.
- `risk_count` and `issue_count` count the risks/issues of an archived project too. The register of an archived project lists them, so the counts and the rows use the same set (D-06).

## Acceptance criteria

- AC1: Migration `0021` creates the tables, the sequence, the checks, the column and the indexes of section "Migration `0021`", on `0019`. The runtime role has exactly `SELECT, INSERT, UPDATE` on `risk_issue`, `SELECT, INSERT` on `risk_issue_revision` and `USAGE` on the sequence. The upgrade, the downgrade and a second upgrade succeed.
- AC2: The owner with the Contributor role and administrators create a risk/issue with a kind and a nonblank title. The default status is Open. The display ID has the prefix `RI-` and comes from its own sequence (AT-98). A Portfolio viewer and a Contributor who is not the owner get `403`. A user who cannot read the project gets `404`. The limits refuse longer text with `422`, and the limits themselves are stored unchanged.
- AC3: A create and a managed edit succeed in the Open and Closed states. They get `403` on an archived project, for the owner and for an administrator (LIF-03).
- AC4: Every reader of the project reads its non-withdrawn risks/issues, Portfolio viewers included. The register lists Open and In Progress by default, filters by kind and status, and pages by 50 with at most 200.
- AC5: The responsible person is an unsuspended user who can read the project, Portfolio viewers included. Other users get `422 invalid_reference`. A suspended responsible person stays stored and reads as not active. A responsible person gets no write right. Only managers read the candidates, 20 for each page, with ID and name only. Others get `404`.
- AC6: A `PATCH` of the kind, the status or the responsible person is a managed edit. It needs no reason, writes a history entry and bumps no disclosure revision. A `PATCH` with text fields and managed fields gets `422 correction_with_managed_edit`. A stale `If-Match` gets `409` and changes nothing. A non-owner Contributor and a viewer get `403`.
- AC7: A text `PATCH` with a reason is a correction in every project state. It sets the "Edited" marker and appends a revision. The owner and administrators withdraw with a reason in every state. Only administrators restore and read the revisions. A withdrawn risk/issue leaves every ordinary read and the register. A correction, a withdrawal and a restoration run in the access-change mode, bump the disclosure revision by one and write `access.changed {kind, project_id}`. No event holds text.
- AC8: `ProjectView` holds `risk_count` and `issue_count`, the unresolved risks and issues that are not withdrawn. A risk/issue is never a card, and its writes change no task and no task count (AT-12).
- AC9: With a risk/issue present, a search for its `RI-` display ID or a title word returns no risk/issue (AT-137.12, AT-137.14).
- AC10: The owner and administrators read the history of a risk/issue, newest first. A Contributor who is not the owner and a viewer get `403`. A user who cannot read the project gets `404`. No entry holds text or a reason.

## Security considerations

- Auth/authz impact: nine new routes. Each write checks a policy action on the project row that the fresh actor reads inside the write transaction (AC-28). A project that the actor cannot read gives the same `404` as a missing one.
- Data exposure or privacy impact:
  - Withdrawn records, the revisions and the reasons reach administrators only (AC-20). For another reader, a withdrawn risk/issue is a missing record.
  - The candidates hold the user ID and the name only. Only managers read them, and others get the missing-record answer.
  - A responsible person gets no access and no notification. A suspended person keeps the name, as on other records.
  - No outbox row, no frame and no history entry holds text or a reason (AC-27 rules 6 and 11).
- Disclosure revision: a correction, a withdrawal and a restoration bump it in the same transaction (AC-25 rule 20). They hold the global `disclosure_revision` row `FOR UPDATE` for one short transaction with the DEC-62.15 timeouts. I4-17 measures the hold.
- Input handling or injection risk: plain text with length limits and `StorableText`. Extra keys are refused. SQLAlchemy binds every value. The name search escapes `%` and `_`. The database checks guard the kind, the status, the title and the limits too.
- Secrets or credential handling: none.
- File system access impact: none.
- Network or external service impact: none.
- Dependency or supply-chain impact: none.
- Rollback floor (spec 147 section i): it applies once a risk/issue exists. An older image does not know the table, so it neither reads nor excludes risks/issues.

## Edge cases

- A correction on an archived project succeeds, and a status change on it gets `403` (spec 147 "Edge cases").
- A correction with the stored text, and a managed edit with the stored values: `200` with the current record. Nothing is written.
- The owner withdraws a risk/issue and then tries to correct it: `404`, because only administrators read withdrawn records.
- A responsible person is suspended after the selection: the record keeps the person with `active` false. A `PATCH` with the same person changes nothing.
- An owner change: the former owner gets `403` on the next correction, and the new owner corrects.

## Test guidance

- AC1 -> `api/tests/test_risk_issue_migration.py`.
- AC2 to AC6, AC8 and AC9 -> `api/tests/test_risks_issues_api.py` and `api/tests/test_responsible_candidates.py`.
- AC7 and AC10 -> `api/tests/test_risks_issues_pub01.py`, and `api/tests/test_live_risks_issues.py` with a live watcher.
- The policy actions -> `api/tests/test_authorize.py::test_risk_issue_actions`.
- The tests name the child cases of `docs/acceptance/increment-4-catalogue.md` with the owner I4-07.
- The shared inventories list the new routes and lock sites.
- Adversarial cases:
  - a mixed `PATCH` with and without a reason
  - a withdrawn record read and written by its own owner
  - a cursor of one register filter used with another filter, and of one history used for another record
  - the downgrade with history entries and a second upgrade
  - a `%` in the candidate search.

## Follow-ups

- ARCHITECTURE.md, section 5.1: the `risk_issue` row names migration `0019`. The built migration is `0021`. The first revision kind is `created`.
- ARCHITECTURE.md, section 4.5: the six action names of this packet. Section 6.1: the `change` value `risks_issues` is built.
- A later migration, no later than I4-08, adds a check on `risk_issue_revision.kind` and an index on `risk_issue_id`, as for packet 155.
- I4-17 measures the `disclosure_revision` hold of refused and no-op correction `PATCH` calls too, not only of successful writes.
- I4-08 adds the register screen, `risks_issues` and `withdrawn` in the change set of the web project page, and the "No longer active" label.
- I4-15a and I4-15b add the custom fields and the `custom_values` column.

## Decision log

- 2026-12-30: The migration is `0021` on `0018`. Packets 157 and 158 hold `0019` and `0020`.
- 2026-12-31: Packet 157 merged first. The merge-main round puts `0021` on `0019`. The downgrade restores the action list of `0019`.
- 2026-12-30: The history uses `activity` with `risk_issue_id`, audience `project_owner_and_administrators` (spec 147, section g). The project history route keeps its `project.*` filter, so it shows no risk/issue entry.
- 2026-12-30: The candidates route uses the same `404` answer for a non-manager reader and a non-reader, as spec 147 asks.
- 2026-12-30: The `access.changed` kinds name the change and the project only. They change no access route, so `_Before.undo()` needs no branch.
