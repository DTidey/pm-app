# Add the written updates API

**Spec file:** `docs/specs/155-written-updates-api.md`  
**Spec slug:** written-updates-api  
**Status:** Draft  
**Owner:** DTidey  
**Date:** 2026-12-30

## Problem statement

- The owner and administrators must publish written progress updates on a project (01 section 2.2, AC-10). Main has no update table and no update route.
- A published update must be correctable and withdrawable with a reason, and administrators must restore it and read its revisions (PUB-01, PUB-03, AC-20).
- A correction must never refresh the progress age (PUB-02, the Increment 4 row).
- This packet is build packet I4-05 of `docs/specs/147-increment-4-design.md`. DEC-62.18 approves that design and build plan.
- I4-06 adds the updates screen after this packet merges. This packet adds no web screen.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| Section 2.2 | C / P | 01-work-management | Each update records the author, an immutable publication time and the text. A new update appends a record. The P sentence "Publishing never changes project status, priority or dates" holds, because the route writes only the update tables |
| PUB-01 | C | 01-work-management | Correction and withdrawal by the owner or an administrator with a reason. Immutable revisions with actor, time and reason. Restoration by administrators, audited by its revision |
| PUB-02 | C | 01-work-management | The server sets `progress_published_at`. A correction and a restoration keep it. After a withdrawal the latest remaining update is the latest update, or none |
| PUB-03 | C | 01-work-management | Withdrawn updates are not in ordinary reads or counts. Retained text is not exposed to project readers |
| AC-10 | C | 03-access-control | The owner with the Contributor role and administrators publish, correct and withdraw. The current owner corrects an update of a former owner |
| AC-02 | C | 03-access-control | A Portfolio viewer reads published updates and cannot write (AT-38) |
| AC-20 | C | 03-access-control | Only administrators restore and read withdrawn updates and retained bodies |
| AC-25 rule 20 | C | 03-access-control | A correction, a withdrawal and a restoration bump the disclosure revision in the same transaction. A publication does not |
| AC-27 rules 6, 11 and 14 | C | 03-access-control | The live events hold no text. A withdrawal writes `project.changed {change: withdrawn}` |
| AC-28 | C | 03-access-control | Every write runs in `run_protected_write()` with the fresh actor |
| AC-29 | C | 03-access-control | The withdrawal event lets every open page drop the update. The client part is I4-06 |
| LIF-03 | C | 01-work-management | "Add a progress update": Open and Closed, denied on an archived project. "Correct, withdraw or restore published text": every state |
| D-05, CON-01 | C | 01-work-management, ARCHITECTURE.md | A correction and a withdrawal use `If-Match` on the update revision (AT-28) |
| FND-01 | C | 01-work-management | Search has no update branch. This packet changes no search code |
| DEC-62.11 | C | 07-decision-register | Body at most 10,000 characters, reason at most 500, list pages of 50 and at most 200. No truncation |
| DEC-62.15 | C | 07-decision-register | The three access-change writes use `Timeouts(lock="2s", statement="10s")` |
| DEC-62.18 | C | 07-decision-register | Builds I4-05 as spec 147 designs it, with the P details of "Changes to P statements of spec 147" |

## Scope

In scope:

- The module `api/src/pm/modules/progress_updates/` with the six routes of spec 147, section c.
- Four policy actions for the routes.
- The `Change` values `updates` and `withdrawn` of `project.changed`.
- Migration `0017`, with the content of the `0018` row of spec 147, section i.

Out of scope / non-goals:

- The updates screen and every web change (I4-06).
- Risks/issues and their revisions (I4-07), the RAG rating (I4-04), grants, owner transfer, archive and custom fields.
- Search changes. Search has no update branch (FND-01).
- `ProjectView` fields for the latest update. Spec 147 does not assign them to I4-05. The page reads the latest update as the first item of the list.
- Any change to a requirement document, the register, ARCHITECTURE.md, an ADR or spec 147.

## Assumptions

- Main ends at `0016_project_edit.py`, so `0017` is the next free revision.
- Packet 154 (I4-04) adds its own `0017` in parallel. The packet that merges second renumbers its revision (the `0005` rule).
- The project page topic of packet 153 exists. `project.changed` with empty `changed_keys` reaches every reader of the page.

## Proposed behavior / API

### Public interface

- `api/src/pm/modules/progress_updates/` (new): `models.py`, `enums.py`, `schemas.py`, `reading.py`, `service.py` and `router.py`.
- `api/src/pm/policy/actions.py`: `progress_update.publish`, `progress_update.correct`, `progress_update.restore` and `progress_update.revisions.read`.
- `api/src/pm/live/enums.py`: `Change.UPDATES` and `Change.WITHDRAWN`.
- `api/src/pm/common/problems.py`: `409 update_withdrawn` and `409 update_not_withdrawn`.
- `api/src/pm/main.py` and `api/src/pm/db/tables.py`: the router and the table module.
- `api/src/pm/db/migrations/versions/0017_progress_update.py` (new).

### Routes

| Route | Who | Answer |
|---|---|---|
| `GET /api/v1/projects/{project_id}/updates?limit=&cursor=&include_withdrawn=` | Every reader of the project. `include_withdrawn=true`: administrators only | `200` `UpdatePage` |
| `POST /api/v1/projects/{project_id}/updates` with `{body}` | Owner, administrator. Open and Closed | `201` `UpdateView`, `ETag` |
| `POST /api/v1/progress-updates/{update_id}/correct` with `If-Match` and `{body, reason}` | Owner, administrator. Every state | `200` `UpdateView`, `ETag` |
| `POST /api/v1/progress-updates/{update_id}/withdraw` with `If-Match` and `{reason}` | Owner, administrator. Every state | `204` |
| `POST /api/v1/progress-updates/{update_id}/restore` with `{reason}` | Administrators. Every state | `200` `UpdateView`, `ETag` |
| `GET /api/v1/progress-updates/{update_id}/revisions?limit=&cursor=` | Administrators | `200` `RevisionPage` |

- `UpdateView`: `id`, `project_id`, `author {id, name}`, `progress_published_at`, `edited_at`, `body`, `revision`, `withdrawn` and `withdrawal`. `withdrawal` holds `withdrawn_at`, `withdrawn_by` and `reason`. It is set only in the administrator list.
- `UpdatePage`: `items`, `total` and `next_cursor`. Newest `progress_published_at` first, then the newest ID. So the first item is the latest update (PUB-02). An empty list means "No written update".
- `RevisionView`: `id`, `kind`, `body`, `reason`, `actor {id, name}` and `occurred_at`. Oldest first.
- `body`: plain text, nonblank, at most 10,000 characters. `reason`: plain text, nonblank, at most 500 characters. Both refuse the NUL character. A request with another key gets `422`, so a caller cannot set the author, the time or the revision (PUB-02: no backdating).

### Answer codes

- A project that the actor cannot read, a missing project and a missing update: `404 not_found`.
- A withdrawn update for a reader who is not an administrator: `404 not_found` on every update route (AC-20, spec 147 "Test guidance").
- A readable project and an action that the policy denies: `403 forbidden`. This includes a publication on an archived project (LIF-03) and the `include_withdrawn` list for a reader who is not an administrator.
- A missing or malformed `If-Match` on a correction or a withdrawal: `428 if_match_required`.
- A stale `If-Match`: `409 revision_conflict` with `current`, the update as the actor reads it (CON-01).
- An administrator corrects or withdraws a withdrawn update: `409 update_withdrawn`. An administrator restores an update that is not withdrawn: `409 update_not_withdrawn`.
- A body or reason outside its limit, or blank: `422`. Nothing is stored, so nothing is truncated.

### Order of the checks

1. Request validation: `422`. Then `If-Match`: `428`.
2. `run_protected_write()`: `disclosure_revision` `FOR SHARE` for a publication, `FOR UPDATE` for a correction, a withdrawal and a restoration. Then the fresh actor.
3. The project row `FOR SHARE` through `visible_projects()`: `404`. For an update route, an unlocked read of the update names its project first. Then the update row `FOR UPDATE`.
4. A withdrawn update and an actor who is not an administrator: `404`.
5. The policy action: `403`.
6. The state of the update: `409 update_withdrawn` or `409 update_not_withdrawn`.
7. The revision: `409 revision_conflict`.

### Effects

- Publication: one `progress_update` row with `progress_published_at` from the server clock. One `published` revision. One outbox row `project.changed {project_id, change: "updates", changed_keys: []}`. No disclosure bump.
- Correction: the new body, `edited_at`, revision plus 1. `progress_published_at` stays. One `corrected` revision with the new body and the reason. A correction with the stored body changes nothing and writes nothing.
- Withdrawal: `withdrawn`, `withdrawn_at`, `withdrawn_by`, revision plus 1. The body stays for administrators. One `withdrawn` revision with the body and the reason.
- Restoration: `withdrawn` false, revision plus 1. `progress_published_at` and the fields of the last withdrawal stay. One `restored` revision with the body and the reason.
- Correction, withdrawal and restoration: `bump_disclosure_revision()` in the same transaction with `{kind, project_id}`. `kind` is `progress_update.corrected`, `progress_update.withdrawn` or `progress_update.restored`. Then `project.changed` with `change: "updates"`, or `change: "withdrawn"` for a withdrawal.
- No event and no frame holds a body or a reason. `access.changed` never leaves the server.

### Migration `0017`

- Spec 147, section i, lists this content as `0018`. Revision numbers follow the merge order, and main ends at `0016`. So this revision is `0017`.
- Table `progress_update`: `id`, `project_id`, `author_id`, `progress_published_at`, `body`, `edited_at`, `withdrawn`, `withdrawn_at`, `withdrawn_by`, `revision`, `updated_at` and `updated_by`.
- Check `ck_progress_update_body`: the body is not blank (ASCII whitespace) and has at most 10,000 characters.
- Index `ix_progress_update_project` on (`project_id`, `progress_published_at`, `id`).
- Table `progress_update_revision`: `id`, `progress_update_id`, `kind`, `body`, `reason`, `actor_id` and `occurred_at`.
- Grants to the runtime role: `SELECT, INSERT, UPDATE` on `progress_update`. `SELECT, INSERT` on `progress_update_revision`.
- `ck_activity_action` and `ck_outbox_event_type` do not change. Spec 147 adds no update action, and `project.changed` exists since `0016`.
- The downgrade drops both tables. Spec 147, section i: the runbook allows an image rollback only, once an update exists.

### Changes to P statements of spec 147

DEC-62.18 keeps the New statements of spec 147 as P. This packet sets these details, each with its reason:

- The administrator list is the `include_withdrawn=true` parameter of the list route. Spec 147 says that "the administrator list shows a withdrawn update with its reason". It names no route, and a parameter adds no path.
- A withdrawal answers `204` with no body. The owner who withdraws is not an administrator, and only administrators read withdrawn content (AC-20).
- The revisions route is paged as the other lists, 50 for each page and at most 200. A record has no bound on its number of corrections.
- A revision row holds the body after its event. So the `withdrawn` and `restored` rows also hold the body, and every revised body stays (PUB-01).
- A restoration takes no `If-Match`, as spec 147 lists only a reason. The state check `409 update_not_withdrawn` orders two concurrent restorations.

## Acceptance criteria

- AC1: Migration `0017` creates the tables, the check and the index of section "Migration `0017`". The runtime role has exactly `SELECT, INSERT, UPDATE` on `progress_update` and `SELECT, INSERT` on `progress_update_revision`. The upgrade, the downgrade and a second upgrade succeed.
- AC2: The owner with the Contributor role and administrators publish in Open and Closed projects. The server sets `progress_published_at`, and the author is the publisher. A new update appends a record, and earlier records do not change. The project row does not change. A Portfolio viewer and a Contributor who is not the owner get `403`. A user who cannot read the project gets `404`. An archived project gives `403`. The list is newest first, in pages of 50 and at most 200.
- AC3: The owner and administrators correct with `If-Match` and a nonblank reason of at most 500 characters, in every project state. The correction keeps `progress_published_at`, sets `edited_at` and raises the revision. The current owner corrects an update of a former owner. Other readers get `403`, non-readers `404`. A stale revision gets `409` and changes nothing.
- AC4: The owner and administrators withdraw with `If-Match` and a reason, in every project state. The update leaves every ordinary list and total. After a withdrawal the first list item is the latest remaining update, or the list is empty. For a reader who is not an administrator, a withdrawn update gets `404` on every update route.
- AC5: Only administrators restore, with a reason. The restoration keeps the original `progress_published_at`. Only administrators read the revisions and the `include_withdrawn` list. The revisions hold every body with its kind, actor, time and reason. Other readers of the project get `403`.
- AC6: A correction, a withdrawal and a restoration run in the access-change mode with the DEC-62.15 timeouts. Each bumps the disclosure revision by one and writes `access.changed {kind, project_id}`. A publication bumps nothing. A publication, a correction and a restoration write `project.changed {change: updates}`, and a withdrawal writes `project.changed {change: withdrawn}`. No event and no frame holds a body or a reason.
- AC7: These requests get `422`: a body over 10,000 characters, a blank body, a reason over 500 characters, a blank or missing reason and an extra key. Nothing is stored or truncated. A body of 10,000 characters and Unicode text outside the Basic Multilingual Plane are stored unchanged.
- AC8: A task edit and a project edit do not change a written update (AT-45 sentence 3).

## Security considerations

- Auth/authz impact: six new routes. Each write checks a policy action on the project row that the fresh actor reads inside the write transaction (AC-28). A project that the actor cannot read gives the same `404` as a missing one.
- Data exposure or privacy impact:
  - Withdrawn bodies and revisions reach administrators only (AC-20). For another reader, a withdrawn update is a missing record.
  - The withdrawal answer has no body. A denial answer holds no update.
  - No outbox row and no frame holds a body or a reason (AC-27 rules 6 and 11).
- Disclosure revision: a correction, a withdrawal and a restoration bump it in the same transaction (AC-25 rule 20). They hold the global `disclosure_revision` row `FOR UPDATE` for one short transaction with the DEC-62.15 timeouts. I4-17 measures the hold.
- Input handling or injection risk: plain text with length limits and `StorableText`. Extra keys are refused. SQLAlchemy binds every value. The database check guards the body too.
- Secrets or credential handling: none.
- File system access impact: none.
- Network or external service impact: none.
- Dependency or supply-chain impact: none.
- Rollback floor (spec 147 section i): it applies once an update exists. An older image does not know the table, so it neither reads nor excludes updates.

## Edge cases

- The only update is withdrawn: the list is empty and the total is 0 ("No written update", PUB-02).
- A correction with the stored body: `200` with the current update. No revision, no event and no disclosure bump.
- An owner withdraws an update and then tries to correct it: `404`, because only administrators read withdrawn updates.
- An owner transfer: the former owner gets `403` on the next correction, and the current owner corrects the update. The author stays.
- An archived project: the owner corrects and withdraws, an administrator restores, and a new publication gets `403`.

## Test guidance

- AC1 -> `api/tests/test_progress_update_migration.py`.
- AC2 to AC8 -> `api/tests/test_progress_updates_api.py`, with the AT IDs of the Increment 4 catalogue in the test names or comments.
- AC6 -> also `api/tests/test_live_progress_updates.py` with a live watcher.
- The policy actions -> `api/tests/test_authorize.py::test_progress_update_actions`.
- The shared inventories list the new routes: write inventory, read snapshot inventory and route protection.
- Adversarial cases:
  - denied users with a stale `If-Match`
  - a withdrawn update read by its own owner
  - a cursor of the ordinary list in the administrator list
  - a backdated publication and a same-body correction.

## Follow-ups

- A later migration can add a check on `progress_update_revision.kind` and an index on `progress_update_id`. The administrator list reads the last withdrawal reason from that table.
- ARCHITECTURE.md, section 4.5: the four action names of this packet. Section 5.1: the `progress_update` row names migration `0018`, and this packet ships it as `0017`. Section 6.1: the `change` values `updates` and `withdrawn` are built.
- I4-06 adds `updates` and `withdrawn` to the change set of the web project page, and the administrator view of `include_withdrawn`.
- Packet 154 or this packet renumbers its migration, as the second to merge.

## Decision log

- 2026-12-30: The migration is `0017`, the next free revision at the base `5768f7f`. Packet 154 also takes `0017`. The packet that merges second renumbers.
- 2026-12-30: The migration holds exactly the `0018` row of spec 147. It adds no check on `progress_update_revision.kind` and no index on `progress_update_id`. "Follow-ups" lists both.
- 2026-12-30: The `access.changed` kinds name the change and the project only. They change no access route, so `_Before.undo()` needs no branch (spec 147, section d).
- 2026-12-30: No activity entry. DEC-62.12 lists no update action for the project history, and the revisions are the audit of PUB-01.
