# Add the project edit API

**Spec file:** `docs/specs/150-project-edit-api.md`  
**Spec slug:** project-edit-api  
**Status:** Draft  
**Owner:** DTidey  
**Date:** 2026-12-30

## Problem statement

- The owner and administrators must edit the standard project information after creation (AC-10, PR-02). Main has no project edit route.
- The manual project status must change only through an explicit edit (PR-03, AT-03, AT-51). Main sets the status only at creation.
- This packet is build packet I4-01 of `docs/specs/147-increment-4-design.md`. DEC-62.18 approves that design and build plan.
- I4-02 adds the project page screen after this packet merges. This packet adds no web screen.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| AC-10 | C | 03-access-control | Only the owner with the Contributor role and administrators edit the project fields (`project.update`) |
| AC-02 | C | 03-access-control | A Portfolio viewer cannot edit a project that it reads (AT-38) |
| AC-28 rules 1 and 8 | C | 03-access-control | The check runs inside the write transaction, in `run_protected_write()` |
| AC-27 rules 6 and 14 | C | 03-access-control | `project.changed` gives no client frame. `changed_keys` never leaves the server |
| PR-02 | C | 01-work-management | Name, description, start and target dates, priority and manual status can change. The target cannot precede the start |
| PR-03 | C | 01-work-management | The manual status changes only when the edit names it |
| D-05, CON-01 | C | 01-work-management, ARCHITECTURE.md | The edit uses `If-Match` on `project.revision`. A stale write changes nothing |
| LIF-01, LIF-02, LIF-03 ("Edit project information") | C | 01-work-management | Allowed in Open and Closed projects, denied on an archived project. Reopening never changes task status |
| DEC-62.4 | C | 07-decision-register | The project update does not change the visibility |
| DEC-62.11 | C | 07-decision-register | The P limits of the project name and description apply without truncation |
| DEC-62.12 | C | 07-decision-register | Each edit writes one project history entry for the owner and administrators |
| DEC-62.18 | C | 07-decision-register | Builds I4-01 as spec 147 designs it |

## Scope

In scope:

- `PATCH /api/v1/projects/{project_id}` with `If-Match`.
- The history actions `project.edited` and `project.lifecycle_changed` in `activity`.
- The outbox event `project.changed` with its `PAYLOAD_KEYS` entry and an `event_frames()` branch that gives no frame.
- Migration `0016`, as the `0016` row of spec 147, section i.

Out of scope / non-goals:

- The project page screen and every web change (I4-02).
- The `project:` live topic, its subscribe check and its frames (I4-03).
- The RAG rating, the history read route, written updates, risks/issues, grants, visibility, owner transfer, archive and custom values (I4-04 and later).
- Any change to a requirement document, the register, ARCHITECTURE.md, an ADR or spec 147.

## Assumptions

- Main ends at `0015_field_change.py`, so `0016` is free. Revision numbers follow the merge order (the `0005` rule).
- No other packet adds `project.*` activity actions before this packet merges.
- The web has no generated API types. The OpenAPI document comes from the route and its schemas.

## Proposed behavior / API

### Public interface

- `api/src/pm/modules/projects/router.py`: `PATCH /api/v1/projects/{project_id}`.
- `api/src/pm/modules/projects/schemas.py`: `ProjectUpdate`.
- `api/src/pm/modules/projects/edit.py` (new): `update_project()`.
- `api/src/pm/modules/activity/enums.py` and `service.py`: `ActivityAction.PROJECT_EDITED`, `ActivityAction.PROJECT_LIFECYCLE_CHANGED` and `record_project_activity()`.
- `api/src/pm/live/enums.py`, `outbox.py` and `fanout.py`: `EventType.PROJECT_CHANGED`, its `PAYLOAD_KEYS` entry, `project_changed()` and the empty fan-out branch.
- `api/src/pm/common/problems.py`: `PROJECT_DATES_NOT_VALID`.
- `api/src/pm/db/migrations/versions/0016_project_edit.py` (new).

### Inputs / outputs

- Input: the header `If-Match: "<revision>"` and a JSON body with one or more of these keys:
  - `name`: nonblank, at most 200 characters (P, 01 section 12.1). Never null.
  - `description`: at most 20,000 characters (P, 01 section 12.1), or null to clear it.
  - `start_date` and `target_date`: a date, or null to clear it.
  - `priority`: `low`, `medium` or `high`. Never null.
  - `lifecycle_status`: `planned`, `active`, `on_hold`, `completed` or `cancelled`. Never null.
- Output: `200` with `ProjectManagerView` and the header `ETag: "<revision>"`.
- A successful edit with a change:
  - raises `project.revision` by 1 and sets `updated_at` and `updated_by`
  - writes one `activity` entry with audience `project_owner_and_administrators`
  - writes one outbox row `project.changed {project_id, change: "detail", changed_keys}`.
- History entry (DEC-62.12, spec 147 section a: "one project history entry"):
  - A status change writes `project.lifecycle_changed` with `from_status`, `to_status` and `fields`.
  - An edit without a status change writes `project.edited` with `fields`.
  - `fields` and `changed_keys` list every changed key in a fixed order. The entry holds no name, description or other text (ACT-01).
- A body that changes no stored value returns `200` with the current project. The revision does not rise. No entry and no event are written.

### Order of the checks

1. A body with an unknown key, a null `name`, `priority` or `lifecycle_status`, or a value over a limit: `422`. Nothing is read.
2. A missing or malformed `If-Match`: `428 if_match_required`.
3. In `run_protected_write()`: `disclosure_revision` `FOR SHARE`, the fresh actor, then the project row `FOR NO KEY UPDATE` through `visible_projects()`. A project that the actor cannot read: `404 not_found`.
4. `project.update` (AC-10, LIF-02): a viewer, a Contributor who is not the owner, an owner without the Contributor role and every writer on an archived project get `403 forbidden`.
5. A stale `If-Match`: `409 revision_conflict` with `current`, the project as the actor reads it.
6. The stored and new dates together: a target before the start gives `422 project_dates_not_valid`.

### Error handling

- Unknown keys: `owner_id`, `visibility`, `archived`, `rag`, `rag_reason`, `grants`, `custom_values`, `revision` and every other key get the FastAPI `422` validation body. `custom_values` comes with I4-15b.
- The database check `ck_project_dates` stays as a second guard.

### Examples

```http
PATCH /api/v1/projects/0190f0a4-0000-7000-8000-000000000201
If-Match: "3"
Content-Type: application/json

{"lifecycle_status": "completed", "target_date": "2027-03-31"}
```

The answer is `200` with `"revision": 4`. The history entry is `project.lifecycle_changed` with `from_status: active`, `to_status: completed` and `fields: ["target_date", "lifecycle_status"]`.

### Migration `0016`

- `ck_activity_action` adds `project.edited` and `project.lifecycle_changed`.
- New check `ck_activity_project`: `action NOT LIKE 'project.%' OR project_id IS NOT NULL`.
- New index `ix_activity_project` on (`project_id`, `audience`, `occurred_at`, `id`).
- `ck_outbox_event_type` adds `project.changed`.
- No grant. Revision `0004` grants `SELECT, INSERT` on `activity`, and revision `0007` grants the outbox rights.
- The downgrade drops the index and `ck_activity_project`. It restores the older checks as `NOT VALID`, so it deletes no history and no outbox row.
- Spec 147, section i, sets no rollback floor for I4-01. An older image does not read project history entries and drops `project.changed` events with an error log.

## Acceptance criteria

- AC1: `PATCH /api/v1/projects/{project_id}` changes the named fields of `ProjectUpdate` and only those. The answer is `200` with `ProjectManagerView` and the new `ETag`. The revision rises by 1. A body that changes nothing changes no revision and writes nothing.
- AC2: The owner with the Contributor role and administrators can edit, in Open and Closed projects (AC-10, LIF-03). A Portfolio viewer and a Contributor who is not the owner get `403` on a readable project (AT-38). A user who cannot read the project gets `404`. An archived project gives `403` to the owner and to administrators. Nothing changes on a denial.
- AC3: The write runs in `run_protected_write()`. The fresh actor decides: an owner downgraded to Portfolio viewer gets `403` on the next request.
- AC4: A missing or malformed `If-Match` gives `428`. A stale `If-Match` gives `409 revision_conflict` with the current project. Nothing changes (AT-28).
- AC5: A body that names the owner, visibility, the archive flag, the RAG rating, grants, custom values or any other unknown key gets `422`. A null `name`, `priority` or `lifecycle_status`, a blank name, a name over 200 characters and a description over 20,000 characters get `422`. Nothing is truncated.
- AC6: A target date before the start date, in the body or against a stored date, gives `422 project_dates_not_valid`. Null clears a date.
- AC7: The status changes only when the body names it. Task moves to Done never change it. A change to Completed and back to Active never changes the state of a task (PR-03, AT-03, AT-51, LIF-01). All five statuses are accepted.
- AC8: Each edit with a change writes one `activity` entry with audience `project_owner_and_administrators` and no text: `project.lifecycle_changed` for a status change, otherwise `project.edited`. Earlier entries do not change.
- AC9: Each edit with a change writes one outbox row `project.changed` with `project_id`, `change: "detail"` and `changed_keys`. `admissible()` accepts it. `event_frames()` and `safe_event_frames()` give no frame and log no error, so no client frame holds `changed_keys`.
- AC10: Migration `0016` upgrades and downgrades as section "Migration `0016`" states. The runtime role privileges on `activity` and `outbox` do not change. `ck_activity_project` refuses a `project.*` entry without `project_id`.

## Security considerations

- Auth/authz impact: a new write route. The check is `project.update` on the project row that the fresh actor reads inside the write transaction (AC-28). A project that the actor cannot read gives the same `404` as a missing project.
- Input handling or injection risk: plain text fields with length limits and `StorableText`. Extra keys are refused. SQLAlchemy binds every value.
- Secrets or credential handling: none.
- Data exposure or privacy impact: the `409` body holds the manager view, which only an authorised editor reaches. The history entry and the outbox row hold key names only, never text. `changed_keys` never leaves the server (AC-27 rule 6).
- File system access impact: none.
- Network or external service impact: none.
- Dependency or supply-chain impact: none.
- Security notes for reviewers/testers: the route never changes the owner, visibility, grants or the archive flag, so it never bumps the disclosure revision (DEC-62.4).

## Edge cases

- An edit that sends the stored values only: `200`, no revision change, no entry, no event.
- An edit that clears the start date of a project whose target is before the old start: allowed.
- A Completed project: the owner edits its name and reopens it. Ordinary task work is possible again, and no task changes state.
- An owner who is suspended between two requests: `401`, because the suspension ends the session.
- An administrator edits a project owned by someone else: allowed. The owner does not change.

## Test guidance

All tests are in `api/tests/test_project_edit_api.py`, apart from AC10 and the inventories.

- AC1 -> `test_owner_edits_fields`, `test_only_named_fields_change`, `test_unchanged_body_writes_nothing`
- AC2 -> `test_at02_managers_edit`, `test_at38_denials`, `test_missing_project_not_found`, `test_archived_project_refused`, `test_closed_project_edit_allowed`
- AC3 -> `test_downgraded_owner_refused`, the new entry of `test_write_inventory.py`
- AC4 -> `test_if_match_required`, `test_at28_stale_revision`, `test_future_revision_conflict`
- AC5 -> `test_extra_fields_refused`, `test_limits_refused`, `test_limits_accepted_in_full`
- AC6 -> `test_dates_refused`, `test_null_clears_dates`
- AC7 -> `test_at03_task_completion_keeps_status`, `test_at51_five_statuses`, `test_lif01_reopen_keeps_task_states`
- AC8 -> `test_history_entries`
- AC9 -> `test_outbox_event`, `test_project_changed_gives_no_frame`, `test_project_changed_payload_keys`
- AC10 -> every test of `api/tests/test_project_edit_migration.py`

## Decision log

- 2026-12-30: One history entry for each edit, as spec 147 section a says. A status change makes it `project.lifecycle_changed`, so a history reader finds every status change by action.
- 2026-12-30: The date check runs against the stored and new values in the service. Without it, `ck_project_dates` gives a `500` when the body names one date only.
- 2026-12-30: A body without a change returns the current project and writes nothing, as `edit_field()` does on main.
- 2026-12-30: Migration `0016` is free on main at `a903751`. The number follows spec 147, section i.
