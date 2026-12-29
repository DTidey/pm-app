# Propose the Increment 4 design and build plan

**Spec file:** `docs/specs/147-increment-4-design.md`  
**Spec slug:** increment-4-design  
**Status:** Draft  
**Owner:** DTidey  
**Date:** 2026-12-29

## Summary

This packet is a design packet. It changes no code, no requirement document, no ARCHITECTURE.md and no ADR. It gives one design for Increment 4, "Project oversight and content lifecycle", and a build plan in packets. David approves the design by answering "Decisions for David". A later docs packet records the DEC. This packet records no DEC and marks nothing C.

The recommended design in one list:

- Project overview: a new project page at `/projects/{project_id}/overview` for every reader. The board stays at `/projects/{project_id}`. A `PATCH` route edits the standard project fields with `If-Match`.
- Risks and issues: a new `risk_issue` table with `RI-` display IDs, managed by the owner and administrators. A text edit is a PUB-01 correction with a reason. Risks and issues never touch boards, task counts or search.
- Written updates: a new `progress_update` table. Correction keeps `progress_published_at`. Withdrawal removes the update from every ordinary read. Revisions are for administrators only.
- Owner and grant management: grant add and removal, a visibility change and owner transfer. Each is an access change. It bumps the disclosure revision and writes `access.changed` and an administrator audit row.
- Archive: project and task archive and restore routes and the complete LIF-03 matrix in one test suite. Also the D-06 labels, an archived view, the search and My tasks archive switch and bulk archive of Done tasks.
- Custom fields: organisation fields on projects and risks/issues and project custom fields on risks/issues, on the Increment 3 field model. Also "required when created" and the "Contributors only" read filter.
- Manual RAG rating: four columns on `project` and a `PUT` route with a required reason. RAG history is in the project history for the owner and administrators.
- Live updates: the `project:{project_id}` topic with `project.changed`, and one grouped outbox event for a project archive.
- Migrations `0016` to `0023`, one for each packet that needs a schema change.
- Every archive, restore, correction and access change holds the global `disclosure_revision` lock (C, AC-25 rule 20). The project restore stays one transaction, and I4-17 measures its hold (Decision 13).
- No new ADR and no new runtime dependency. ARCHITECTURE.md 5.1 and 6.1 already hold the storage and topic choices as P text. ADR-0009 covers the live path.
- The recommended restore (Decision 13 A) keeps one write in one transaction, so the DEC-29.4 lock protocol does not change. Option B needs ADR-0010.

## Problem statement

- Increment 4 is the "4 · Project oversight and content lifecycle" row of 06-delivery-and-acceptance, section 2.3. Later decisions moved more work into it:
  - DEC-16 (in the row): organisation fields on projects, organisation risk/issue fields, project custom fields on risks/issues, CF-05 "required when created" and the "Contributors only" mark.
  - DEC-22 and DEC-27 (in the row): the manual RAG rating, its reason and history, no change while archived and the return to Not rated.
  - DEC-37.3 (in the row): the LIF-03 matrix and the D-06 truth table.
  - DEC-44.9: the explicit archive inclusion of My tasks (MY-01).
  - DEC-46.4: the archive writes and the FND-01 search archive switch.
  - DEC-52.5: bulk archive of Done tasks (BK-01).
  - DEC-52.9: owner transfer (AT-19, AT-143).
  - DEC-45.15 and DEC-55.4: the AT-107 grant removal and project page parts.
  - DEC-47.2: the AT-106 owner-only RAG change.
  - DEC-55.3: packet 120 sets the AT-106 owner transfer with SQL until the transfer route exists.
  - DEC-50.3 and DEC-50.4: the AT-130 project page sample and the AT-95 restore part.
  - DEC-54.1 under DEC-50.7: AT-137.12, deferred with the four DEC-37.2 fields to the packet that adds risk/issue records.
  - DEC-61: notes 8 and 12 of 03-access-control, section 2.6, are C. The entry condition is met.
  - ARCHITECTURE.md 6.1 (P, spec 025): the `project:{id}` topic comes in Increment 4.
- Main has none of these features. "Current state on main" lists the groundwork that exists.
- Goal: one design that David can approve before any Increment 4 code, and an ordered build plan in small packets.

## How to read the markers

Each design statement has one basis:

- **C (ID)**: a confirmed rule or a selected DEC binds the statement.
- **P (source)**: proposed text in a requirement document, ARCHITECTURE.md or an ADR. This packet keeps it unless it says otherwise.
- **New**: a proposal of this packet. It has no basis in the documents yet. "Decisions for David" lists each New choice that needs an answer. The other New choices are design detail that the DEC docs packet records as P.

Short names: "01" is 01-work-management, "02" is 02-reporting, "03" is 03-access-control, "04" is 04-non-functional-and-operations, "06" is 06-delivery-and-acceptance and "07" is 07-decision-register.

## Requirements covered

This packet implements no requirement. It designs the implementation of the rules below. The build packets implement them.

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| PR-01, PR-02, PR-03 | C / P | 01 | Designs the project page, the project edit and the counts. The P parts of PR-02 are the RAG default and the reason limit |
| PR-05 | C | 01 | Designs the manual RAG rating |
| RI-01 and section 2.1 | C | 01 | Designs the risk/issue record |
| Section 2.2, PUB-01, PUB-02, PUB-03 | C / P | 01 | Designs written updates and the correction and withdrawal policy. The P sentence of section 2.2 is "Publishing never changes project status, priority or dates" |
| D-02 | C / P | 03 | Designs owner transfer. The owner transfer sentences are P |
| D-04, D-06, LIF-01, LIF-02, LIF-03 | C / P | 01 | Designs the archive writes, the archived view and the action-by-state matrix. The P parts of D-04 are its proposed effects |
| BK-01, BK-02 | C | 01 | Designs bulk archive of Done tasks |
| FND-01, MY-01 | C | 01 | Designs the archive switch of search and My tasks |
| CF-01–CF-12, CF-14 | C | 01 | Designs custom fields on projects and risks/issues |
| ON-02 | C / P | 01 | Designs the owner transfer action of the administrator list |
| RT-01, RT-02 | C | 01 | Designs the live project page |
| ACT-01 | C | 01 | Designs the task archive and restore activity |
| AC-02, AC-03, AC-04, AC-10–AC-14, AC-19, AC-20 | C / P | 03 | Applies the authority rules. The P parts of AC-04 are its additive routes and the preserved ineligible ownership |
| AC-23–AC-26 | C | 03 | Applies the field authority to projects and risks/issues |
| AC-27, AC-28, AC-29 | C / P | 03 | Applies the live, concurrency and purge rules. The P part of AC-27 is the 5-second value |
| Section 2.6, notes 1–8 | C | 03 | Designs the RAG authority and the note 8 test |
| M-05, the `update_at` field mapping | C | 02 | Keeps `progress_published_at` for the progress age |

## Sources

Every C rule and DEC that binds the design, quoted by ID:

- Increment 4 row (C, DEC-14, DEC-31.1): "Project overview, dates/status/counts, risks/issues and written updates, correction/withdrawal policy, owner/grant management and approved archive/closed-project rules."
- PR-02 (C / P): one owner, optional dates, priority, manual status, RAG rating, written updates, risks/issues, visibility and custom fields.
- PR-03 (C): "Show the manually maintained project status and task counts for To Do, In Progress, Blocked and Done in the combined project list."
- PR-05 (C, DEC-22, DEC-27): owner or administrator sets the rating. Each change is a new history entry. No change while archived. Return to Not rated with a reason. Viewers see the current rating only.
- 01 section 2.1 (C, DEC-10): a common record with kind, title, description, optional responsible person, status (Open, In Progress, Closed) and action notes. The default status is Open.
- 01 section 2.2 (C, DEC-02, DEC-10): "Each progress update records author, immutable publication time and text."
- PUB-01, PUB-02, PUB-03 (C, DEC-02): correction and withdrawal with a reason, administrator-only revisions and restoration, and no new progress date on a correction.
- D-04 (C / P), D-06 (C, DEC-37.3), LIF-01, LIF-02 (C, DEC-04) and LIF-03 (C, DEC-37.3).
- BK-01 (C): "Bulk archive is limited to Done tasks initially." BK-02 (C): one atomic transaction for every selected task.
- FND-01 (C): "Default to unarchived records. An explicit archive switch includes permitted archived work." "Risks/issues are not in search in the first release."
- MY-01 (C): "explicit Done/archive inclusion". DEC-44.9 (C) places it in Increment 4.
- DEC-46.4 (C): "Increment 4 builds the explicit archive switch, with the archive writes."
- DEC-52.5 (C): "Bulk archive of Done tasks comes in Increment 4, with the archive writes."
- DEC-52.9 (C): "Owner transfer stays in Increment 4 (AT-19)."
- DEC-45.15 and DEC-55.4 (C): the grant removal trigger and the viewer project page part of AT-107 are Increment 4 parts.
- DEC-47.2 (C): the owner-only RAG change scenario of AT-106 is an Increment 4 part.
- DEC-50.3 and DEC-50.4 (C): AT-130.12 (project page sample) and AT-95.14 (restore) are Increment 4 cases.
- DEC-54.1 (C): AT-137.12 runs in "the Increment 4 packet that adds risk/issue records".
- DEC-61.1 (C): "Setting or changing the RAG rating never grants or removes access." DEC-61.3 (C): the Increment 4 entry condition is met.
- CF-02 (C): an organisation field targets one record type. A project custom field targets tasks or risks/issues of one project.
- CF-05 (C): "The authority that defines an organisation field on projects or risks/issues can mark it 'required when created'."
- CF-07, AC-25 (C): "Portfolio viewers can read custom field values on projects and risks/issues they can read, except fields marked 'Contributors only'."
- CF-12 (C): project value changes go to "the project history", risk/issue value changes to "the history of that risk/issue record". Readers are the owner and administrators.
- AC-10, AC-11, AC-12, AC-13, AC-14 (C): owner or administrator for project fields, updates, risks/issues, owner and grants, and project archive. Task readers archive tasks.
- AC-20 (C, DEC-02): "Only administrators can restore withdrawn publication or read retained previous/withdrawn bodies and full audit."
- AC-25 rule 20 (C): the complete list of disclosure revision triggers. It includes archive and restore, grants, visibility, owner change and published-text corrections.
- AC-27 rules 2, 3, 9 and 11 (C): the project page subscription and its events. AC-28 rule 8 (C): owner-only actions are ordered against an owner transfer. AC-29 (C): client purge.
- AT-98 (C, DEC-27): `RI-` display IDs. AT-137 (C / P): a term with the `RI-` prefix is ordinary text.
- DEC-18 (C): no calendar, timeline or automations. DEC-11 and DEC-15 (C): the stack. DEC-30.2 (C): no Redis.

## Readiness

06-delivery-and-acceptance, section 2.2, names the rules that need approval before Increment 4 begins. The rules that earlier increments needed also bind Increment 4 work.

| Rule | Met | By | Parts that stay P |
|---|---|---|---|
| C (DEC-31.4): PR-05 has approval before Increment 4 | Yes | DEC-31.4 (2026-12-02) | The PR-02 RAG default (Not rated) and the 500-character reason limit. Decision 11 asks them |
| C (DEC-31.4): the 03 section 2.6 notes have approval before Increment 4 | Yes | DEC-61.3 (2026-12-29). DEC-61.1 and DEC-61.2 approve notes 8 and 12. DEC-37.3 approves the LIF-03 part of note 9 | None. 03 section 2.6 says "No part of this section stays P" |
| C (DEC-37.3): AC-28, AC-29 and LIF-03 have approval before Increment 2 | Yes | DEC-37.3 (2026-12-06) | The 5-second value of AC-27 rule 18 |
| C (DEC-37.3): D-06 has approval before Increment 3 | Yes | DEC-37.3 | None |
| C (DEC-31.4): CF-04–CF-14 and AC-23–AC-26 have approval before Increment 3 | Yes | DEC-31.4, DEC-37.3 | The "no silent truncation" paragraph of 01 section 12.1 |
| DEC-10 due date: "Risk/update defaults before Increment 4" | Yes | DEC-31.1 selects DEC-10 | None |
| DEC-12 due date: "Before Increment 4 if selected" | Yes | DEC-31.1 does not adopt OPT-01 | None |

Other conditions that are not section 2.2 rules:

- Increment 3 is accepted (DEC-60.6, 2026-12-28, on `ac06552`).
- ADR-0008 is Accepted (DEC-52.1). The worker runs the CF-10 job on main.
- The open follow-ups of `docs/reviews/increment-3-acceptance.md`, section 12.4, stay open. This packet does not answer them. "Risks and open items" names the ones that Increment 4 touches.

## Current state on main

Main is at `b7e43d7`, with packet 146 merged. Migration head is `0015` (`0015_field_change.py`).

What exists for each scope item:

- **Projects.**
  - Table `project` (`api/src/pm/modules/projects/models.py`): `id`, `display_number`, `name`, `owner_id`, `visibility`, `lifecycle_status`, `archived`, `revision`, `description`, `start_date`, `target_date`, `priority`, `card_field_keys` and the four metadata columns. No RAG columns, no `custom_values`.
  - Routes: `GET /api/v1/projects` (with `archive_scope`), `GET /api/v1/projects/{project_id}`, `POST /api/v1/projects`, `GET /api/v1/admin/inactive-owner-projects`. Services `list_projects()`, `get_project()` and `create_project()` in `api/src/pm/modules/projects/service.py`.
  - `ArchiveScope` in `api/src/pm/modules/projects/enums.py` has the three D-06 values. Only the project list uses it.
  - `ProjectView` and `ProjectManagerView` in `api/src/pm/modules/projects/schemas.py`. The manager view adds `revision` and `grants`.
  - Policy: `Action.PROJECT_UPDATE`, `PROJECT_MANAGE_ACCESS`, `PROJECT_ARCHIVE` and `PROJECT_RESTORE` have rules in `api/src/pm/policy/actions.py`. Only `get_project()` uses `PROJECT_MANAGE_ACCESS`. `is_manager()` allows an administrator or an owner with the Contributor role.
  - Gaps: no project edit, no lifecycle change, no archive or restore, no project page screen. In the web, `/projects/{id}` is the board (`Board.tsx`).
- **Counts.** `counted_project_tasks()` in `api/src/pm/policy/selectors.py` counts project tasks without their own archive flag. `_task_counts()` in the project service groups them into `TaskCounts`. The selector does not look at the archive flag of the project.
- **Risks and issues, written updates and RAG.** None. `RecordType.RISK_ISSUE` exists in `api/src/pm/modules/fields/enums.py`, and `ck_field_definition_project` allows project custom fields on `risk_issue`.
- **Grants and owner.** Table `project_access_grant` with `ck_grant_one_grantee`, `uq_grant_project_user` and `uq_grant_project_team`. The selector `project_grants()` lists them for a manager. Only the operator code in `api/src/pm/operator/` writes grants. No grant route, no owner transfer, no visibility change.
- **Task archive.** `task.archived` exists. No archive route. `_task_move()` and the other task rules refuse an archived task or a project that is archived or Closed (`ProjectRecord.open_for_task_work`). The boards, My tasks, search, the link options, placement, ranks, `blocks_retirement()` and `pm.live.team_affected` leave archived records out.
- **Bulk actions.** `POST /api/v1/tasks/bulk/preview` and `POST /api/v1/tasks/bulk` in `api/src/pm/modules/tasks/bulk.py`, with the actions `replace_assignee` and `change_team` (`bulk_schemas.py`, `BULK_MAX` 100).
- **Search and My tasks.** `GET /api/v1/search` and `GET /api/v1/my-tasks` take no archive parameter. Both leave archived records out (`search/service.py`, `my_tasks/service.py`).
- **Custom fields.** `field_definition` (migration `0012`) holds `required_on_create`, `contributors_only` and `show_in_summary`. `_check_flags()` in `api/src/pm/modules/fields/service.py` refuses `required_on_create`. `require_task()` in `api/src/pm/modules/fields/reading.py` refuses every record type other than `task` with `422 record_type_not_available`. The limit set is (`tier`, `record_type`, `project_id`) in `set_lock_key()`.
- **Activity and audit.** `activity` (migration `0004`) has `task_id` and `project_id`. `ActivityAction` holds only `task.*` actions. `ck_activity_task` requires a `task_id` for a `task.*` action. `write_audit()` in `api/src/pm/auth/bootstrap.py` writes `admin_audit` and the `pm.audit` logger for the off-host security log (DEC-28.5).
- **Live.** `TopicKind` in `api/src/pm/live/topics.py` has `project-board`, `team-board`, `task` and `user`. The docstring says that the project page topic comes in Increment 4. `EventType` has `column.changed`, `task.left_board`, `task.changed`, `notifications.changed`, `access.changed`, `field.change_requested` and `field.values_changed`. `Change` in `api/src/pm/live/enums.py` has `created`, `detail`, `workflow`, `scope`, `order`, `comments` and `fields`. `bump_disclosure_revision()` in `api/src/pm/policy/write.py` writes `access.changed`.
  - It needs a protected write with `access_change=True`. `protected_write()` then takes the single `disclosure_revision` row `FOR UPDATE`. Every other protected write takes it `FOR SHARE`.
  - `Timeouts` in the same file sets `lock_timeout` and `statement_timeout`. A lock timeout is retried 3 times (`MAX_RETRIES`), then gives a retryable `503`.
  - `PAYLOAD_KEYS` and `admissible()` in `api/src/pm/live/outbox.py` list the allowed event types and keys. `safe_event_frames()` in `api/src/pm/live/fanout.py` drops any other event with an error log.
  - `AccessWatcher` in `api/src/pm/live/access.py` re-checks project board, team board, task and inbox subscriptions after an access change. It calls `inboxes_affected()` of `pm.live.affected`, `team_boards_affected()` of `pm.live.team_affected` and `views_affected()` of `pm.live.field_affected`.
  - `FIELD_KINDS` in `pm.live.field_affected` holds `field.retired` and `field.restored` only. On main, a `contributors_only` change names no field and affects no view (AC-25 rule 8).
  - `_bump()` in `api/src/pm/modules/fields/service.py` adds `field_id` only for a retirement or a restore. `_shows()` knows task pages and project boards only.
- **Job worker.** `api/src/pm/worker/` runs Procrastinate 3.12.0 with `apply_field_change`, `reconcile_field_changes`, `clean_old_jobs` and `retry_stalled_jobs`.
- **Web.** `ProjectList.tsx`, `ProjectForm.tsx`, `Board.tsx`, `TaskDetail.tsx`, `MyTasks.tsx`, `Search.tsx`, `AdminInactiveOwners.tsx`, `BulkDialog.tsx`, `FieldManager.tsx`, `FieldEditor.tsx`, `AdminFields.tsx` and `ProjectFields.tsx`. `Board.tsx` renders `ProjectFields.tsx` for the owner and administrators. The live hooks are `useLiveBoard.ts` and `useLiveTask.ts`. The design system in `web/src/components/ui/` has Button, Badge, Card, Checkbox, Collapsible, Dialog, Input, Label, NativeSelect and Textarea. `StatusBadge.tsx` and `TableScroll.tsx` are app components.
- **Settings.** No limit is a `PM_` setting. Limits are module constants, for example `DEFAULT_LIMIT` 50 and `MAX_LIMIT` 200 in `api/src/pm/common/pagination.py`.

## Scope

In scope:

- The design of each Increment 4 item (sections a to j).
- The build plan, the acceptance mapping and the decisions for David.
- The follow-up document changes for the later docs packet.

Out of scope / non-goals:

- Code, tests, dependencies, migrations and requirement documents.
- The answers to the open follow-ups of `docs/reviews/increment-3-acceptance.md`, section 12.4.
- Dashboards, reports, attention flags, M-09 counts and exports (Increments 5 and 6). The AT parts of Increments 5 to 7 stay there.
- PUB-04 (P). No selected DEC adopts it.
- DEC-18 items: calendar, timeline, automations, mentions, email and push.

## Assumptions

- Main stays at the stack of DEC-15 and the pins of `pyproject.toml` and `web/package.json`.
- The scale profile FIX-02 (packet 046) is the workload for the performance checks.
- Hermes gives the build packets their numbers when each one starts. The labels I4-00 to I4-19 are placeholders.

## Design

### a. Project overview

**Project page (C, 01 section 6.1 "Project details", AC-02, RT-01).**

- New (Decision 1): a project page at `/projects/{project_id}/overview` in `web/src/route.ts`. The board stays at `/projects/{project_id}`. Existing board links and the KX-07 return state do not change.
- C (AC-02, AT-38): a Portfolio viewer reads the project page. The project list links a viewer to the project page. It links a Contributor to the board, and the board header links to the project page (New).
- The page holds these sections. Each one reads through its own route:
  - standard project fields, the RAG rating and the task counts (`GET /api/v1/projects/{project_id}`)
  - the latest written update and the update list (section c)
  - the unresolved risks and issues, with a filter for Closed (section b)
  - readable custom field values (section f)
  - for the owner and administrators: access, owner and the project history (sections d and g).
- C (01 section 6.2, "Read project"): "permitted fields, updates and risks/issues for all roles. Access-management data requires owner/administrator authority." `ProjectManagerView` keeps the grants. `ProjectView` stays the viewer schema.
- New: the page reuses Card, Badge, Button, Input, Textarea, NativeSelect, Label, Dialog and Collapsible of packet 064, and `StatusBadge.tsx` and `TableScroll.tsx`. It adds no component.
- Rejected: one read route that returns the whole page. The update list and the register page on their own, and the owner-only parts need another schema.

**Project edit (C, AC-10, PR-02, D-05, CON-01).**

- New route: `PATCH /api/v1/projects/{project_id}` with `If-Match` on `project.revision`. The body can hold `name`, `description`, `start_date`, `target_date`, `priority`, `lifecycle_status` and, from I4-15b, `custom_values`.
- C (01 section 6.5): "General updates cannot change administrator roles, ownership or project links without their own action checks."
- So the `PATCH` never changes the owner.
- 01 section 6.4 has its own operation rows "Set RAG rating" (C, DEC-31.4) and "Archive / restore". The second is a P operation row, with a C sentence for D-06 (DEC-37.3).
- So the `PATCH` does not change the RAG rating or the archive flag.
- New (Decision 4): visibility has its own access route too. A body that names any of these fields gets `422`, as `ProjectCreate` refuses extra fields now.
- C (AC-10): the action is `project.update`. Its rule on main already allows a manager on a project that is not archived. This matches two LIF-03 rows: "Edit project information" and "Organisation custom field values on the project".
- C (AC-28 rules 1 and 8): the write runs in `run_protected_write()`. The helper re-reads the actor and locks the project row. A concurrent owner transfer holds `disclosure_revision` exclusively, so the two are ordered.
- C (PR-02): the target date cannot precede the start date. The check `ck_project_dates` already enforces it.
- C (PR-03, AT-03, AT-51): the status changes only when the body names it. Task completion never changes it. Reopening a Closed project never changes task status (LIF-01).
- New: a successful edit raises `revision`. It writes `project.changed {change: detail}` (section h) and one project history entry (section g).
- Rejected: one `PATCH` for every project change, RAG and access included. Each of those has its own reason rule, lifecycle row or access-change mode.

**Dates, status and counts (C, PR-03, D-03.C, D-06).**

- C (PR-03): the project list already shows the manual status and the four counts. AT-03 needs the status change of the project edit to complete.
- C (D-03.C): every reader of the project sees its counts, viewers included, without task records.
- C (D-06): counts, rows and downloads of one view use the same set of records. Unarchived only is the default for counts. New (Decision 7): the counts follow the selected archive scope:
  - Unarchived only: tasks without their own archive flag of the listed unarchived projects. This is the count of main.
  - Include archived: every task of each listed project.
  - Archived only: the effectively archived tasks of each listed project.
- New (Decision 7): the project page counts use the same scope rule, with Unarchived only as the default (C, D-06). An archived project then shows zero in each column.
- New (Decision 7): the page of an archived project shows the notice "Project archived" and a scope choice. Include archived shows its tasks with the D-06 labels.
- Rejected: non-zero default counts for an archived project. They contradict the Unarchived only default of D-06.
- C (POL-03, D-03.P): no count of hidden records. A count holds only the tasks of a project that the reader can read.

**Progress age (C, M-05, PUB-02, Increment 4 row).**

- C (PUB-02): the page shows the latest non-withdrawn update by `progress_published_at`, with its author. With no update it shows "No written update".
- New: the page also shows the age of that update in days. The stale flag of M-05 is an attention indicator and comes with the dashboards in Increment 5 (DB-03).
- C (Increment 4 row): "Correction does not inadvertently refresh progress age." Section c keeps `progress_published_at` on a correction. AT-45 sentence 3, "Task or grant edits do not refresh a written update", gets a regression test in I4-05.

### b. Risks and issues

**Model (C, 01 section 2.1, DEC-10, P ARCHITECTURE.md 5.1).**

- New table `risk_issue`: `id`, `project_id`, `display_number`, `kind`, `title`, `description`, `responsible_person_id`, `status`, `action_notes`, `withdrawn`, `withdrawn_at`, `withdrawn_by`, `edited_at`, `revision`, `created_at`, `created_by`, `updated_at` and `updated_by`.
- C (DEC-10): the project, the kind and a nonblank title are required. The default status is Open. The statuses are Open, In Progress and Closed. There is no likelihood, impact or score.
- P (ARCHITECTURE.md 5.1): the project link is immutable. New: no route changes `project_id`. A risk/issue never moves to another project.
- C (DEC-27(7), AT-98): the display ID has the prefix `RI-`. New: a sequence `risk_issue_display_number_seq`, as `project_display_number_seq` and `task_display_number_seq`.
- P (01 section 12.1): title at most 250 characters, description at most 20,000, action notes at most 10,000. Decision 11 asks for them.
- C (CF-02): `custom_values JSONB NOT NULL DEFAULT '{}'`, as `task.custom_values`. New: I4-15b adds the column and its values with migration `0023` (section f). I4-07 has no custom values.
- Rejected: one table for each kind. DEC-10 (C) asks for a common record type.
- P (ARCHITECTURE.md 5.1): revisions in `risk_issue_revision` (section c, "Revisions").
- Rejected: the display ID from the task sequence. AT-98 (C) asks for uniqueness of each prefix, and a shared sequence leaks task volume into `RI-` numbers.

**Routes (New paths, C authority).**

- `GET /api/v1/projects/{project_id}/risks-issues?kind=&status=` lists the non-withdrawn records of a readable project. New: the default is unresolved (Open and In Progress), as the 02 register default (C, DEC-10). Pages of 50, at most 200 (P, 01 section 12.1).
- `GET /api/v1/risks-issues/{risk_issue_id}` reads one record.
- `POST /api/v1/projects/{project_id}/risks-issues` creates one record.
- `PATCH /api/v1/risks-issues/{risk_issue_id}` with `If-Match` edits the kind, the status, the responsible person and the text fields. From I4-15b it also edits custom values.
- `POST /api/v1/risks-issues/{risk_issue_id}/withdraw` with a reason, and `.../restore` for administrators (PUB-01).
- `GET /api/v1/risks-issues/{risk_issue_id}/revisions` for administrators (AC-20).
- `GET /api/v1/risks-issues/{risk_issue_id}/history` for the owner and administrators (CF-12).

**Lifecycle (C, LIF-03, PUB-01).**

- C (LIF-03, row "Create or edit a risk/issue, including its custom field values"): allowed in Open and Closed, denied on an archived project. I4-15b adds the value part of the row.
- C (LIF-03, row "Correct, withdraw or restore published text (PUB-01)"): allowed in every project state, also on an archived project.
- New (Decision 2): a change of the title, the description or the action notes is a PUB-01 correction. It needs a reason. The previous text goes to `risk_issue_revision`. Readers see an "Edited" marker.
- New: a change of the kind, the status, the responsible person or (from I4-15b) a custom value is a managed edit under AC-11. It needs no reason. It writes a history entry.
- New: a PATCH that holds text and other fields is refused with `422 correction_with_managed_edit`. Thus a correction on an archived project can never carry a managed edit.
- C (PUB-01, PUB-03): a withdrawn record leaves every ordinary read, the unresolved counts and the register. An administrator can restore it. The restoration is audited.
- C (AC-25 rule 20): a correction, a withdrawal and a restoration of published text increment the disclosure revision. New: a managed edit does not, because the rule 20 list is complete.
- Cost (Decision 2): each correction is an access-change write. It holds the global `disclosure_revision` row `FOR UPDATE` for its short transaction (section j). Every other protected write waits meanwhile.
- Rejected: a soft delete in place of withdrawal. PUB-01 (C) asks for an administrator restoration and retained bodies, which a withdrawn flag with revisions gives.

**Owner and responsible person (C, AC-11, DEC-10, OPT-01 not adopted).**

- C (AC-11): only the owner and administrators manage risks/issues. A named responsible person is not thereby an editor.
- C (DEC-10): "A selected responsible person must be active and able to view the project."
- New (Decision 10): the candidates are the unsuspended users who can read the project, Portfolio viewers included. A new selector `responsible_candidates(project_id)` in `api/src/pm/policy/selectors.py` gives them.
- Rejected: reuse of `eligible_project_people()`. It holds only Contributors and administrators, which is narrower than DEC-10 (Decision 10 B).
- New: `GET /api/v1/projects/{project_id}/responsible-candidates?q=` pages 20 candidates by name. Each candidate holds the user ID and the name only. Only a manager of the project can call it. Other callers get the answer of a missing record.
- C (CF-08 principle, AC-04): a responsible person gets no access and no notification. A responsible person who later loses access stays stored. The record shows the name with "No longer active" when the user is suspended (New).

**Access (C, AC-02, AC-04, AC-11).**

- C (AC-04, P part): risks/issues inherit project visibility. A reader of the project reads its non-withdrawn risks/issues, Portfolio viewers included (AC-02).
- C (AC-02): a viewer cannot write. A Contributor who is not the owner gets `403` on a visible record. A user who cannot read the project gets `404`.
- C (AC-25 rules 3, 5 and 6): viewers read organisation and project custom field values on risks/issues, except "Contributors only" fields (section f).

**Board, count and search effects (C, DEC-10, AT-12, FND-01).**

- C (DEC-10, AT-12): a risk/issue is never a card. A status change moves no task and changes no task count.
- C (02, `risk_count` and `issue_count`): the project page shows separate unresolved risk and issue counts. New: `ProjectView` gets `risk_count` and `issue_count`. Withdrawn records do not count (PUB-03).
- C (FND-01, AT-137): risks/issues are not in search. A term with the `RI-` prefix is ordinary text. I4-07 runs AT-137.12 with a risk/issue present (DEC-54.1).
- New: `GET /api/v1/search` needs no change. Its `search_branches()` has no risk/issue branch. The I4-07 test proves the absence.

**Screen (New).** The register on the project page reuses `TableScroll.tsx`, Badge, Button and NativeSelect. Its form, correction and withdrawal use Dialog with Input, Textarea and Label.

### c. Written updates

**Model (C, 01 section 2.2, PUB-01, PUB-02, P ARCHITECTURE.md 5.1).**

- New table `progress_update`: `id`, `project_id`, `author_id`, `progress_published_at`, `body`, `edited_at`, `withdrawn`, `withdrawn_at`, `withdrawn_by`, `revision`, `updated_at` and `updated_by`.
- C (PUB-02): `progress_published_at` is set by the server at publication. No route changes it. There is no backdating.
- P (01 section 12.1): the body is nonblank and at most 10,000 characters. Plain text only. Decision 11 asks for the limit.
- C (01 section 2.2, AT-12): a new update appends a new record. Earlier records stay unchanged.
- P (01 section 2.2): "Publishing never changes project status, priority or dates." The route writes only `progress_update`.
- Rejected: one table for updates and risks/issues. Their fields, counts and readers differ, and PUB-02 freshness applies to updates only.

**Routes (New paths, C authority).**

- `GET /api/v1/projects/{project_id}/updates`: the non-withdrawn updates, newest `progress_published_at` first, then `id`. Pages of 50, at most 200.
- `POST /api/v1/projects/{project_id}/updates`: publish (AC-10).
- `POST /api/v1/progress-updates/{update_id}/correct` with `If-Match`, the new body and a reason.
- `POST /api/v1/progress-updates/{update_id}/withdraw` with `If-Match` and a reason.
- `POST /api/v1/progress-updates/{update_id}/restore` with a reason, for administrators only (AC-20).
- `GET /api/v1/progress-updates/{update_id}/revisions` for administrators only (AC-20).

**Correction and withdrawal policy (C, PUB-01, PUB-02, PUB-03, AC-20).**

- C (PUB-01): the owner or an administrator corrects or withdraws. A reason is required. New: the reason is nonblank and at most 500 characters (Decision 11).
- C (PUB-02): a correction keeps `progress_published_at` and sets `edited_at`. It never resets the progress age. This is the I4-05 test "correction does not refresh progress age".
- C (PUB-02): after a withdrawal, the latest remaining published update supplies the latest update. If none remains, the page shows "No written update", not a stale state.
- C (PUB-01): an administrator restoration "does not manufacture a new progress date". It keeps the original `progress_published_at`.
- C (PUB-01): ordinary readers see the current text with an "Edited" marker, or no withdrawn item. A withdrawn update gives no placeholder.
- C (AC-20): only administrators read withdrawn updates and the retained bodies. New: the administrator list shows a withdrawn update with its reason.
- C (LIF-03): adding an update is allowed in Open and Closed and denied on an archived project. Correction, withdrawal and restoration are allowed in every state, also on an archived project.
- C (AC-25 rule 20): a correction, a withdrawal and a restoration increment the disclosure revision in the same transaction. They write `access.changed`. Publishing a new update does not.
- Cost: these three writes run in the access-change mode. Each holds the global `disclosure_revision` row `FOR UPDATE` for one short transaction (section j).
- C (AC-10): an update of a former owner stays. The current owner can correct or withdraw it.

**Revisions (C, PUB-01, AC-20, P ARCHITECTURE.md 5.1).**

- New table `progress_update_revision`: `id`, `progress_update_id`, `kind` (`published`, `corrected`, `withdrawn` or `restored`), `body`, `reason`, `actor_id` and `occurred_at`.
- C (PUB-01): "Keep immutable original and revised bodies, actor/time and reason." The table is append-only. New: the runtime role gets `SELECT, INSERT` only.
- New: `risk_issue_revision` has the same form, with `title`, `description` and `action_notes` instead of `body`.
- Rejected: `original_body` and `previous_body` columns on the record. PUB-01 keeps every revised body, and a record has no bound on its number of corrections.
- Rejected: revisions in `admin_audit`. That table holds operator and administrator actions, and its `details` is not a typed body store.

**Visible and withdrawn content (C, PUB-01, PUB-03, AC-27 rule 11).**

- C (PUB-01): direct reads, search, counts and future exports exclude withdrawn content. Search has no update branch (FND-01: "Search no discussion, retained revisions or withdrawn text").
- C (AC-27 rule 11): a withdrawal writes `project.changed {change: withdrawn}` without text. The refetch returns the current published content only.
- C (AC-29): the client removes the withdrawn update from its caches and open views in every tab (section h).

### d. Owner and grant management

**Grant add and removal (C, AC-12, AC-03, DEC-45.15).**

- New routes: `POST /api/v1/projects/{project_id}/grants` with `user_id` or `team_id`, and `DELETE /api/v1/projects/{project_id}/grants/{grant_id}`.
- C (AC-12): the action is `project.manage_access`. Its rule on main allows a manager in every project state. This matches LIF-03, row "Access and ownership management".
- C (AC-01): a grant never confers a role. A user grant can name a Portfolio viewer. The viewer then reads the project and nothing more.
- C (DEC-32.1): a grant to a retired team gives no access. New: the server refuses a new grant to a retired team with `409 team_retired`.
- New: a user grant to a suspended user or a missing user ID gets `422 invalid_reference`, as `add_member()` of the memberships service answers on main. Nothing changes.
- New: a duplicate grant gets `409 grant_exists`. The unique indexes already prevent it.
- Rejected: a removed flag on the grant row. The partial unique indexes and every selector then need the flag, and the audit already keeps the history.
- New: grants can exist on an organisation-visible project. They take effect when the project is restricted. The page says so.
- New: the access section of the project page reuses Card, Button, Badge, Input, Label, NativeSelect and Dialog. It adds no component.
- New: `GET /api/v1/projects/{project_id}/grant-candidates?q=&kind=user|team` pages 20 enabled users or teams that are not retired, by name. Each holds the ID and the name only. Only a manager can call it.

**Visibility change (C, AC-03, AC-25 rule 20).**

- New (Decision 4): `PUT /api/v1/projects/{project_id}/visibility` with `If-Match`. It is access management, so LIF-03 allows it on an archived project.
- New: the confirmation names the grants that apply after a change to restricted. It shows no count of users who lose access.
- Rejected: visibility in the project `PATCH` (Decision 4 B).

**Owner transfer (C, AC-12, DEC-52.9, P D-02, P AT-19).**

- New route: `PUT /api/v1/projects/{project_id}/owner` with `If-Match` and `user_id`.
- C (AC-12): the owner or an administrator transfers. Ownership is a project relationship, not a role.
- P (D-02, AT-19): the new owner is an active Contributor/administrator. The previous owner loses owner-only powers. Remaining visibility comes from other valid routes. Decision 3 asks David to adopt this P text.
- New (Decision 3, option A): the transfer adds no grant for the previous owner. On a restricted project, the confirmation states that the previous owner loses access without another route.
- Rejected: an automatic grant for the previous owner (Decision 3 B). It keeps access that nobody chose.

- New: a target who is suspended, missing or not a Contributor/administrator gets `422 invalid_reference`. Nothing changes.
- New: a transfer that names the current owner gets `422 owner_unchanged`. Nothing changes, and the revision is not bumped. No C or P text covers this case.
- C (ON-02, DEC-52.9): the administrator list of projects with an inactive owner gets a "Transfer owner" action. It opens the access section of the project page.
- C (AC-10 note 6, AT-103): RAG history follows the current owner at each request. After a transfer, the new owner reads it and the former owner does not.

**Concurrency with owner-only actions (C, AC-28, DEC-29.4).**

- C (AC-28 rules 1 to 5 and 8): grant changes, visibility changes and owner transfer run in `run_protected_write()` with `access_change=True`. They take `disclosure_revision` `FOR UPDATE` first.
- C (ARCHITECTURE.md 4.5): owner-only writes take `disclosure_revision` `FOR SHARE`, re-read the actor and lock the project row. A write and a transfer are therefore ordered. The loser of the race is checked under the committed state.
- C (AT-106, DEC-47.2): each Increment 4 owner-only write runs against a revocation in both orders, with controlled pauses. The expected result depends on whose authority the revocation removes.
- C (AC-28 rule 5): rejection on revocation-first applies only when the revocation removes the writer's authority. A downgrade of the owner and an owner transfer do that.
- C (DEC-50.6): "The grant-removal scenario of AT-106 uses a write that depends on the grant." An owner or administrator write never depends on a grant.
- New (I4-04, RAG change): owner downgrade first or owner transfer first: the RAG change is rejected and nothing commits. RAG change first: it stays, and the next RAG change is denied.
- New (I4-04, grant removal): the RAG change commits in both orders. The pair proves the commit order only, as `test_project_link_access.py` does for the project-link move.
- New (I4-04, DEC-50.6 pair): the grant-dependent write stays `test_at106_7_12_grant_removal_rejects_grantee_edit` in `api/tests/test_gap_access_api.py`. I4-04 reruns it as a regression.
- New: I4-04 has no grant or transfer route yet. It reuses the SQL access changes `GRANT_REMOVAL` and `OWNER_TRANSFER` with `_revoke()` of `api/tests/test_project_link_access.py`, as packet 120 does.
- New (I4-09b, through the grant route): the DEC-50.6 pair is a task edit by a Contributor whose only access is the grant. Removal first: the edit gets the missing-task answer and nothing commits.
- New (I4-09b): edit first: the edit stays, and the next edit is denied. A RAG change against the grant route commits in both orders and proves the order only.
- New (I4-10, through the transfer route): transfer first: the former owner's RAG change gets `403` and nothing commits. RAG change first: it stays, and the next one is denied.
- New: I4-09b and I4-10 repeat these scenarios through their routes, as the two bullets above state.

**Effects of an access change (C, AC-25 rule 20, AC-27 rule 17, AC-29, OPS-03).**

- C (AC-25 rule 20): each grant change, visibility change and owner transfer calls `bump_disclosure_revision()` in the same transaction. It writes `access.changed`.
- On main, `PAYLOAD_KEYS[EventType.ACCESS_CHANGED]` allows `kind`, `user_id`, `from_role`, `to_role`, `team_id`, `task_id`, `project_id`, `from_project_id`, `from_team_id`, `to_team_id`, `tasks`, `field_id` and `show_on_cards`.
- On main, `AccessWatcher` re-checks the open subscriptions of every user after each bump. `_Before.undo()` in `pm.live.affected` uses the payload only to find views with partial loss.
- New (I4-09b): a grant change writes `kind` `project.grant_added` or `project.grant_removed`, with `project_id` and `user_id` or `team_id`. These keys exist.
- New (I4-09b): a visibility change writes `kind` `project.visibility_changed` with `project_id` only. No per-user key is needed, because the watcher re-checks every user.
- New (I4-10): an owner transfer writes `kind` `project.owner_changed` with `project_id` and the new keys `from_user_id` and `to_user_id`. I4-10 adds both keys to `PAYLOAD_KEYS`.
- On main, `_Before.undo()` (`api/src/pm/live/affected.py`) models only role, membership, team retirement and task scope. `project_visible()` reads grants, visibility and owner from the tables.
- The only before-state input of the selectors on main is `Actor.restored_team_ids` (`api/src/pm/policy/actor.py`), which `_team_grant()` reads.
- New (I4-09a): `Actor` gets before-state fields for the grants, the visibility and the owner that a change replaced, as `restored_team_ids` does for a retirement.
- New (I4-09a): `project_visible()`, `scope_visible()` and `_task_visible()` in `api/src/pm/policy/selectors.py` honour these fields. The undo branches of I4-09b and I4-10 set them.
- New: `team_boards_affected()` in `pm.live.team_affected` treats only a kind-only payload as a whole-state change. A `{kind, project_id}` visibility payload therefore needs its own undo branch.
- New test (I4-09b): a change to restricted gives `view.refetch` to a team board watcher who loses that project's cards. A watcher who keeps them gets nothing.
- New: the other Increment 4 bumps use existing keys only. A task archive or restore writes `task_id`, `project_id` and `team_id`. A project archive or restore, a correction, a withdrawal and a restoration write `project_id`.
- New: these kinds change no access route, so `_Before.undo()` needs no branch for them. The bump still lets the watcher re-check every subscription.
- C (AC-27 rules 17 and 18): the hub re-checks every open subscription of these users and closes the unreadable ones (AT-88, AT-102).
- C (AC-29 rule 2, AT-107): a user who keeps the view but loses part of it gets `view.refetch`. Examples: a team board that loses the cards of a restricted project, and a former owner whose project page loses the RAG history.
- C (AC-29 rule 1, AC-10 note 6, AC-12): the RAG history and the grant list are protected values for the owner and administrators only. A role downgrade removes them too.
- New (I4-10): the project page check of the affected modules also runs on a role change. `_Before.undo()` already models the role (`from_role`), so it compares the manager view before and after.
- New test (I4-10): an owner with the project page open in two tabs is downgraded to Portfolio viewer. Both tabs get `view.refetch`, and the RAG history and grant list leave.
- New: these purges extend the existing `inboxes_affected()` of `pm.live.affected`, `team_boards_affected()` of `pm.live.team_affected` and `views_affected()` of `pm.live.field_affected`, which `AccessWatcher` calls.
- C (OPS-03, DEC-28.5): the service copies each access-administration event off-host when it occurs. New: each change writes an `admin_audit` row through `write_audit()`, whose `pm.audit` logger feeds that log.
- New actions: `project.grant_added`, `project.grant_removed`, `project.visibility_changed` and `project.owner_changed`.
- New: each change also writes a project history entry (section g).
- New: a grant row is deleted on removal. The audit keeps its history. The runtime role gets `INSERT` and `DELETE` on `project_access_grant` (migration `0020`), as `0005` does for `team_membership`.

### e. Archive and closed-project rules

**Project archive and restore (C, AC-13, D-04, LIF-02).**

- New routes: `POST /api/v1/projects/{project_id}/archive` and `.../restore` with `If-Match`. The actions `project.archive` and `project.restore` already exist (manager, archived false or true).
- C (D-04, LIF-02): the project archive flag is separate from status and from the task flags. Archiving changes no task flag and no workflow state. Restoring returns only tasks whose own flag is clear (AT-25, AT-26).
- C (AC-25 rule 20): an archive and a restore increment the disclosure revision, also for the effect on child tasks.
- New: each writes `project.archived` or `project.restored` to the project history.

**The global lock of an archive write (C, AC-25 rule 20, AC-28, DEC-29.4).**

- On main, `bump_disclosure_revision()` needs a protected write with `access_change=True`. `protected_write()` then takes the single `disclosure_revision` row `FOR UPDATE` (`api/src/pm/policy/write.py`).
- Every other protected write takes that row `FOR SHARE` first. So each archive, restore, bulk archive, correction and access change blocks every other write of the service while it runs.
- On main, an ordinary protected write sets no `lock_timeout` and no `statement_timeout`. It waits for the holder to commit, and it gets no `503`.
- Only writes with `Timeouts` set a `lock_timeout`: the custom value write (`VALUE_TIMEOUTS`), the bulk write (`BULK_TIMEOUTS`) and the CF-10 job (`JOB_TIMEOUTS`).
- `run_protected_write()` makes `1 + MAX_RETRIES` attempts (`MAX_RETRIES` is 3). So such a write gets a retryable `503` after 4 lock timeouts of 2 seconds each.
- The outbox lock also sets 2 seconds (`SET_LOCK_TIMEOUT`).
- On main, the live hand-off takes the row `FOR SHARE` with no timeout (`api/src/pm/live/handoff.py`). Its send deadline starts after the lock. Frames wait and are not dropped.
- C (DEC-29.3, ARCHITECTURE.md 6.3): the live check before send also takes that row `FOR SHARE`. So live delivery also pauses during an exclusive hold.
- `statement_timeout` bounds one statement of the holder, not its whole transaction. So no setting bounds the wait of an ordinary writer.
- The I4-17 p95 measurement is the only measured bound for ordinary waiting writers.
- C (DEC-37.15): "The design stays." R-038, the live workload test, measures the wait at the real workload. A long wait there starts a review.
- New: Increment 4 adds frequent exclusive writers: every task archive and restore, every text correction and every access change. I4-17 compares the wait with the Increment 2 measurement of R-038.
- The rule is C. Only the hold time is open. The design keeps exclusive sections short where it can:
  - New: a project archive changes the project row, bumps the revision and writes one outbox row. No task row changes (D-04), so its exclusive section is short at every project size.
  - New: a task archive or restore changes one task row and its ranks.
  - New (Decision 15): every access-change write of Increment 4 passes `Timeouts(lock="2s", statement="10s")` to `run_protected_write()`. A bulk archive uses the same values, not `BULK_TIMEOUTS` (30 seconds).
  - The reverse case: a shared holder can run long on main. The CF-10 job allows 120 seconds for each statement (`JOB_TIMEOUTS`). Bulk and value writes allow 30 seconds (`BULK_TIMEOUTS`, `VALUE_TIMEOUTS`).
  - New: an access-change write that starts during such a holder waits 2 seconds for each attempt. It gets a retryable `503` after 4 lock timeouts.
  - New: this fails safe. Nothing commits, access stays as it was, and the user retries. A revocation then waits at most about 8 seconds before the `503`.
  - New (Decision 15): a holder statement that runs past 10 seconds fails, and its whole write rolls back. This value decides when a long access-change write fails.

**Project restore in one transaction (New, Decision 13, option A).**

- A project restore moves the returning tasks to the bottom of their columns on the project board and the team boards (C, AT-95 bullet 6).
- P (ARCHITECTURE.md 5.3, revised by DEC-31): "Bottom" is computed "in the same transaction as the change". So the rank moves and the flag clear share one transaction.
- The restore runs in the access-change mode. It re-reads the actor, locks the project row and checks `project.restore` (C, AC-28 rules 1 and 2).
- It takes the column locks of both boards in key order, then the returning task rows in ID order (C, DEC-29.4).
- It sets their `project_board_rank` and `team_board_rank` to the bottom of each column, in their old relative order. Then it clears `archived`, bumps the revision and writes the outbox row.
- C (AC-28 rule 5, AT-106): when a revocation that removes the restorer's authority commits first, the whole restore is rejected and nothing commits.
- Cost: the exclusive hold grows with the number of returning tasks. For 5,000 tasks this is the longest Increment 4 write. I4-17 measures it (Decision 16 target).
- New test (I4-12b, AT-106 style): an owner downgrade, an owner transfer and a grant removal each run against an owner's restore, in both orders.
  - Downgrade or transfer first: the restore is rejected, the project stays archived and no rank changes.
  - Restore first: the restore stays, and the next restore or archive request of the former owner is denied.
  - Grant removal: the owner's restore does not depend on the grant, so it commits in both orders. The pair proves the commit order only.
  - The DEC-50.6 pair for the grant removal is the grantee task edit of I4-09b. A restore has no grant-dependent write.
- Rejected (Decision 13 B): two steps, the rank moves in the shared mode, then a short access-change step. It conflicts with AC-28 rule 5, AT-106, ARCHITECTURE.md 5.3 and the DEC-29.4 lock order of one write.
- Rejected (Decision 13 C): a restore in chunks of tasks. A reader then sees a partly restored project, which breaks the single parent flag of D-04.
- Rejected (Decision 13 D): a worker job for the restore. The project stays in a pending state, and the owner gets no saved acknowledgement (KX-07).

**Task archive and restore (C, AC-14, LIF-02, ACT-01).**

- New routes: `POST /api/v1/tasks/{task_id}/archive` and `.../restore` with `If-Match` on `scope_revision` (CON-01, model comment of `task.scope_revision`).
- New actions `task.archive` and `task.restore`. The rule is a Contributor or administrator who can read the task, with AC-17 for an operational task. There is no lifecycle check, because LIF-03 allows the row in every state.
- C (LIF-02, AT-26): a restore inside an archived project clears the task flag only. The task stays off active boards.
- C (ACT-01): new activity actions `task.archived` and `task.restored`, audience `task_readers`.
- C (AC-25 rule 20): each increments the disclosure revision. So each task archive or restore holds the global `disclosure_revision` row `FOR UPDATE` for one short transaction.
- C (AT-95 bullet 6, DEC-50.4): a task that re-enters a board goes to the bottom of its column on that board. P (ARCHITECTURE.md 5.3) states the same rule.
- New (task restore): with an unarchived parent, the task re-enters its project board and its team board. With no project, it re-enters its team board only. It goes to the bottom on each.
- New (task restore inside an archived project): the task enters no board, so its ranks do not change. The later project restore places it.
- C (DEC-61.2, 03 section 2.6 note 12): a request that names a hidden neighbour card gets the answer of a missing card. A restore names no neighbour.
- New: a restore uses "bottom of column" only, so Increment 4 adds no neighbour-card rule.
- New (project restore): each returning task re-enters the project board and its team board. On each board it goes to the bottom of its column, in the old relative order.
- On the project board, all visible cards of the project return together, so their visible order looks the same. Their keys still move after the last key of the column.
- Rejected: keep the old ranks on restore. AT-95 bullet 6 (C) asks for the bottom of the column.

**LIF-03 matrix (C, LIF-03, AC-19, AT-120).**

- C (LIF-03): the matrix applies to direct requests, bulk actions and jobs.
- New: one table-driven test suite in I4-12c runs every row and every state column of LIF-03 through the API. It checks the allowed actor, the refused request with no data change and the absence of the UI control. It reuses the Increment 3 tests for the rows that they already cover.
- New: Increment 4 adds the rows of project edit, organisation values on projects, RAG, progress updates and PUB-01 text. It also adds risks/issues, archive and restore, and access and ownership.
- C (LIF-03, worker row): the CF-10 job obeys the matrix. An organisation field change updates records in every state (LIF-03 note). A project custom field change is refused on an archived project.
- New: a refused lifecycle action gets `403 forbidden`, as for a task write on a Closed project on main.
- Rejected: one suite in each feature packet only. The matrix test of AT-120 checks every pair together, and a single table shows a missing pair.

**D-06 truth table (C, D-06, AT-121).**

- C (D-06): active boards always use Unarchived only. A task of an archived project is effectively archived.
- On main, `TaskDetail` already has `archived`, and `TaskDetail.tsx` shows the text "(archived)".
- New: I4-12a extends this. `TaskDetail` and every task list row get `archive_labels`, a list with `archived`, `project_archived` or both. The web shows "Archived", "Project archived" or both.
- New (Decision 6): the archived view (Archived only) has two entry points:
  - `GET /api/v1/projects/{project_id}/archived-tasks` for a readable project, Contributors and administrators only (AC-02).
  - `GET /api/v1/teams/{team_id}/archived-tasks` under `team.board.read`, with the AC-17 and project visibility filters of the team board.
- New: the archived task page is read-only. It shows Restore when LIF-03 and AC-14 allow it.
- New: the archived lists reuse `TableScroll.tsx`, Badge and Button. The "Include archived" switch reuses Checkbox and Label.
- New: the project board of an archived project shows empty columns and a notice with a link to the project page. The board read stays a protected read.
- C (D-06, LIF-03): the archived lists and the archived task page are reads. They offer no write except Restore, which LIF-03 allows in every state.

**Archive switch of search and My tasks (C, FND-01, MY-01, DEC-44.9, DEC-46.4).**

- New (Decision 5): `GET /api/v1/search` and `GET /api/v1/my-tasks` get `archive_scope` with the values `unarchived_only` (default) and `include_archived`.
- C (FND-01): "Default to unarchived records. An explicit archive switch includes permitted archived work." The selectors decide visibility first (AC-21).
- C (D-06): Include archived adds the effectively archived records to the unarchived ones. The FND-01 order does not change.
- New: the cursor context of each route includes the scope, as `cursor_context()` of the project list does.
- New: the web forms get a checkbox "Include archived". The address holds the value only (AC-29 rule 10).
- Rejected: all three D-06 values in search and My tasks (Decision 5 B).

**Bulk archive of Done tasks (C, BK-01, BK-02, DEC-52.5).**

- New: the action `archive` in `bulk_schemas.py`, for `POST /api/v1/tasks/bulk/preview` and `POST /api/v1/tasks/bulk`.
- C (BK-01): only tasks in Done. A task that is not Done stops the whole batch with the reason class `invalid` (BK-02).
- C (BK-02, AC-28 rule 7): one transaction checks visibility, permission, lifecycle and revision of every task. One bump of the disclosure revision covers the batch (AC-25 rule 20, as the Increment 3 bulk team change).
- C (ACT-01, DEC-58.3): one `task.archived` entry for each changed task.
- C (DEC-58.3): "In a bulk change, a selected task that does not change gets no activity event."
- New: a selected Done task that is already archived is a no-op item. It gets no event and does not stop the batch.
- New: the batch bumps the revision only when at least one task changes. I4-14 tests this with `test_bulk_archive_already_archived_no_event`.
- Rejected: an `invalid` item for an archived task. It stops a whole batch for a task that is already in the asked state.
- New: there is no bulk restore. BK-01 names archive only.

### f. Custom fields on projects and risks/issues

**Scope (C, Increment 4 row, AT-54–AT-58 "projects, risks in 4").**

- Organisation fields on projects and on risks/issues. Project custom fields on risks/issues. CF-02: no project custom field on the project record.
- `require_task()` in `api/src/pm/modules/fields/reading.py` opens `project` and `risk_issue`. `ck_field_definition_project` already refuses a project custom field with `record_type = 'project'`.

**Task-only gates on main (I4-15a, New unless marked).** Each gate below checks `RecordType.TASK` today. Each one changes as stated:

- `require_task()` (`reading.py`): accepts `project` and `risk_issue`.
- `readable_row()` (`reading.py`): reads a definition of any record type. The project of a project custom field decides access, as now (AC-24 rule 6).
- The list sets of `list_fields()` (`reading.py`): take the requested record type instead of `RecordType.TASK`.
- `active_project_keys()` (`reading.py`): stays task-only. It feeds `card_field_keys`, and only task fields go on cards (C, CF-06).
- The definition lookup in `service.py` that answers `404` for a non-task field: accepts the three record types.
- `_organisation_set()` (`service.py`) and `promotion_preview()` (`reading.py`): count the organisation set of the field's own record type (C, CF-11, CF-14).
- The person picker check in `people.py`: accepts project and risk/issue person fields, with the record of AC-26 rule 8.
- The `_people_read()` rule and `PickerRecord` in `api/src/pm/policy/actions.py`: they know tasks only. New: they gain a project and a risk/issue record. C (AC-26 rule 8): the picker needs the edit authority of that record, AC-10 or AC-11.
- `_check_flags(tier, required_on_create, show_on_cards)` (`service.py`): gains a `record_type` argument. The next subsection gives its rules.
- Read-side role gates on main deny every non-Contributor a definition read: `_listed()` in `reading.py` and the `_field_read()` rule of `api/src/pm/policy/actions.py`.
- C (AC-23 rule 9): any signed-in user reads the definitions of organisation fields whose values that user can read, except "Contributors only" ones. New: both gates allow a viewer this for project and risk/issue fields.
- C (AC-24 rule 4): "Other Contributors with project access can read the definitions" of project custom fields. It names no viewer. Decision 17 asks how a viewer sees a project custom field on a risk/issue.

**Reuse of the Increment 3 field model (C, CF-01–CF-12, P ARCHITECTURE.md 5.2).**

- New: `project.custom_values` and `risk_issue.custom_values`, both `JSONB NOT NULL DEFAULT '{}'`, with the encoding of `task.custom_values`. Migration `0023` of I4-15b adds both.
- Rejected: a value table with one row for each record and field. The task values of Increment 3 already use the JSONB column (P, ARCHITECTURE.md 5.2).
- New: the type registry of `api/src/pm/modules/fields/registry.py` and the value checks serve all three record types. Only the record adapter differs.
- C (CF-11, AC-25 rules 16 to 18): the same limits, the same refusal of a retired or unknown key and the atomic update.
- C (AC-24, AC-25 rule 17): a project custom field on risks/issues applies only to the risks/issues of its project.
- C (CF-11, AT-59): 30 active project custom fields per project. New (Decision 9): the count covers tasks and risks/issues together. The limit set of a project custom field becomes (`project`, `project_id`). The organisation set stays per record type (50 each).
- Rejected: 30 for each project and record type (Decision 9 B).
- C (CF-12): a value change writes one history entry with the field key, the before and after values, the actor and the time. Long text gives an edit event without the old text. Projects use the project history. Risks/issues use their own history.
- C (CF-10, LIF-03 note): the CF-10 job of `api/src/pm/worker/field_change.py` handles project and risk/issue fields. It writes one history entry for each changed record.

**CF-05 "required when created" (C, CF-05, AT-56).**

- New: `_check_flags()` accepts `required_on_create` on an organisation field with `record_type` `project` or `risk_issue`. It still refuses it on tasks and on project custom fields (CF-05, DEC-52.11).
- C (CF-06): only organisation task fields have "show on cards". On main, `_check_flags()` refuses the flag for `Tier.PROJECT` only.
- New: with the `record_type` argument, it also refuses `show_on_cards` on an organisation field of `project` or `risk_issue`, with `422 field_settings_not_valid`.
- C (CF-06): `project.card_field_keys` holds project custom fields on tasks only. `set_card_fields()` already checks the keys against `active_project_keys()`, which is task-only, so it refuses a risk/issue key.
- New tests (I4-15a): `show_on_cards` refused on a project field and on a risk/issue field. A risk/issue key refused in `PUT /projects/{id}/card-fields`. Each gate above opened, with a `404` for a hidden project.
- C (CF-05): project creation and risk/issue creation require a value for each active required field. New: `ProjectCreate` and the risk/issue create body get `custom_values`. A missing value gets `422 field_value_not_valid` with the key.
- C (CF-05): a field that becomes required does not make existing records invalid. They stay readable.
- C (CF-05): the next ordinary edit of such a record requires the value. This applies to the project `PATCH` and to a managed edit of a risk/issue.
- C (CF-05 second paragraph): the rule never blocks archive or restore, access or ownership management, or PUB-01 correction and withdrawal.
- New (Decision 14): the rule also never blocks the RAG route. CF-05 does not name it.
- C (CF-10): a mapping to empty of a required field does not make the record invalid.

**"Contributors only" (C, AC-25 rules 5 to 7 and 10, CF-07).**

- New: `readable_fields()`, named in ARCHITECTURE.md 4.5 (P), becomes one function in `api/src/pm/modules/fields/reading.py`. It removes "Contributors only" fields for a Portfolio viewer from every project and risk/issue response.
- C (AC-25 rule 10): a removed field is absent, never empty.
- C (AC-25 rule 7, AT-77): a viewer request that names a "Contributors only" key is treated as an unknown field. No Increment 4 route filters or sorts projects or risks/issues by a custom field.
- New: I4-15a tests the definition reads and I4-15b the value reads. The report parts wait for Increment 5.
- C (AC-23 rule 9): a viewer receives no "Contributors only" definition.
- New (Decision 17, option A): a viewer gets no project custom field definition. The risk/issue value response embeds the label, the type and the option labels of each readable value.
- New test (I4-15a): a viewer lists the field definitions of a readable project and gets the organisation fields only. Under Decision 17 A, a risk/issue read shows the embedded label.
- C (AC-25 rule 20, AC-29): a change of the mark increments the disclosure revision. A viewer with an open project page that showed the field gets `view.refetch` (AT-107 repeat).
- New (I4-16a): `_bump()` names the field (`field_id`) in `field.contributors_only_changed` for a project or risk/issue field. A task field still names none (C, AC-25 rule 8).
- New (I4-16a): `FIELD_KINDS` gains `field.contributors_only_changed`. `views_affected()` then finds the project pages and risk/issue views that showed the field.
- New (I4-16a): `_shows()` gains a `TopicKind.PROJECT` branch. A project page shows its organisation project fields and its risk/issue fields.
- New (I4-16a): `_Field` gains the record type. An organisation field then shows on task pages and boards only when it is a task field.
- New test (I4-16a): a project field becomes "Contributors only" while a viewer has the project page open. The viewer gets `view.refetch`, and a task field mark change sends nothing.

**Screens (C, 01 section 6.1, CF-01, AC-23, AC-24).**

- New: I4-16b extends the existing `AdminFields.tsx` with the record types project and risk/issue. `FieldFlagControls.tsx` shows "Required when created" for project and risk/issue fields.
- New: the project page shows organisation project fields. The risk/issue form shows organisation and project fields on risks/issues. `FieldEditor.tsx` serves all three.
- New: I4-16b extends the existing `ProjectFields.tsx`, which `Board.tsx` renders for the owner and administrators. It then lists the risk/issue fields of the project too.
- New: `ProjectFields.tsx` shows the card choice (`CardFieldsForm.tsx`) for task fields only. Risk/issue fields have no card control. A Vitest case checks it.

### g. Manual RAG rating

**Model (C, PR-05, DEC-22, DEC-27, P ARCHITECTURE.md 5.1).**

- P (ARCHITECTURE.md 5.1): `project.rag` (`red`, `amber`, `green`, or null for Not rated), `rag_reason`, `rag_set_at` and `rag_set_by`. These hold the current entry.
- New: a check keeps `rag_reason`, `rag_set_at` and `rag_set_by` all null or all set. A project returned to Not rated keeps a null `rag` with the reason, the time and the actor.
- P (PR-02): a new project is Not rated. Decision 11 asks for this P default.
- C (PR-02, PR-05): the rating is "optional at creation". New: `ProjectCreate` gets optional `rag` and `rag_reason`. Both are present or both are absent.
- New: a rating at creation writes one `project.rag_changed` history entry in the create transaction. Without a rating, the project is Not rated (P, PR-02).
- Rejected: no RAG field at creation. It narrows the C text "optional at creation" without a decision.
- Rejected: the current rating derived from the latest history entry at each read. Every project list row and filter then needs a lateral join over `activity`. P (ARCHITECTURE.md 5.1) names the columns.

**Route (New path, C authority).**

- `PUT /api/v1/projects/{project_id}/rag` with `If-Match` on `project.revision`. The body holds `rating` (`red`, `amber`, `green` or `not_rated`) and `reason`.
- C (PR-02, AT-93): the reason is required and nonblank. P (PR-02): at most 500 characters, refused without truncation.
- C (AC-10 note 2 to 4): only the owner with the Contributor role and administrators. A non-owner Contributor gets `403`, a user who cannot read the project gets `404`.
- C (PR-05, DEC-27, AC-10 note 5): Completed and Cancelled projects accept a change. An archived project refuses it, for the owner and for an administrator.
- C (DEC-27(2), AT-93): a rated project can return to Not rated with a reason. New: a Not rated set on a project that is Not rated gets `422 rag_unchanged`. A set of the current colour with a new reason is a new entry.
- Rejected: the rating as a field of the project `PATCH`. The required reason and the AC-10 note rules then mix with the ordinary edit. A separate route keeps one rule set.
- C (PR-05): the route changes no lifecycle status, priority or date. Task writes never change the rating.

**History (C, PR-05, AC-10 note 6, DEC-27(3), CF-12).**

- C (PR-05): each change writes one history entry with the value, the reason, the actor and the time. Earlier entries never change.
- P (ARCHITECTURE.md 5.1): the entry is in `activity`, audience `project_owner_and_administrators`, action `project.rag_changed`.
- Rejected: a separate `project_history` table. `activity` already has `project_id`, the audience column and the read-time audience check (C, DEC-27(3)).
- New: risk/issue history entries use `activity` too, with the new column `activity.risk_issue_id`. Rejected: a separate `risk_issue_history` table. It repeats the audience logic of `activity`.
- New (Decision 12): the project history also holds the standard field edits and the custom value changes. It holds archive and restore, and owner, grant and visibility changes. All entries use the same audience.
- New route: `GET /api/v1/projects/{project_id}/history`, newest first, pages of 50. C (AC-10 note 6): the server checks the audience against the current owner at each request. Others get `403` on a readable project.
- On main, `record_task_activity()` in `api/src/pm/modules/activity/service.py` also stores `project_id` on every task entry. The only index of `activity` is `ix_activity_task`.
- New: the route filters to `project.*` actions with the audience `project_owner_and_administrators`. The new index `ix_activity_project` on (`project_id`, `audience`, `occurred_at`, `id`) serves it (migration `0016`).
- Rejected: the RAG history inside `ProjectManagerView`. The history pages on its own, and a list read then carries it for every manager row.
- C (AC-10 note 6, AT-91, AT-103): viewers and non-owner Contributors read the current rating, its reason, the date and who set it on `ProjectView`. They never read earlier entries.
- C (PR-05): the interface shows the rating with text and colour together. New: Badge with the label, and a colour token of packet 064 as a second signal.

**Note 8: no access effect (C, DEC-61.1).**

- C (DEC-61.1): "Setting or changing the RAG rating never grants or removes access."
- New: the RAG write runs in the shared mode of `run_protected_write()`. It never calls `bump_disclosure_revision()` and writes no `access.changed`.
- New test (I4-04), "note 8 proof":
  1. Set up a restricted project with an owner, a granted Contributor, a granted team member, an ungranted Contributor and a Portfolio viewer with a grant.
  2. Record `disclosure_revision.value` and, for each user, the project IDs of `visible_projects()` and the task IDs of `visible_tasks()`.
  3. Set Amber, change to Red, then return to Not rated.
  4. After each step, the revision value, every visible set and the grant rows are unchanged. No `access.changed` row is in the outbox. Each user's project read gives the same status code as before.

### h. Live updates

**The `project:{project_id}` topic (C, AC-27 rules 2, 3 and 9, P ARCHITECTURE.md 6.1).**

- P (ARCHITECTURE.md 6.1, spec 025): `project:{id}` comes in Increment 4. New: `TopicKind.PROJECT = "project"` in `api/src/pm/live/topics.py`.
- C (AC-27 rule 2): the subscribe check is the check of `GET /api/v1/projects/{project_id}`: `visible_projects()`. A denied subscription gets `error {sub, code: not_found}` (rule 4).
- C (AC-27 rule 3, AT-83): a Portfolio viewer can subscribe to a readable project page.
- New: the web project page subscribes. The board header also subscribes, so an open board learns of a lifecycle change.

**Events (P ARCHITECTURE.md 6.1, C AC-27 rules 6, 9 and 11).**

- P: `project.changed {sub, project_id, change}` on `project:{id}`. New: the event type `project.changed` joins `ck_outbox_event_type` (migration `0016`).
- On main, the hub drops an event whose type `PAYLOAD_KEYS` of `api/src/pm/live/outbox.py` does not list. `admissible()` refuses it, and `safe_event_frames()` in `api/src/pm/live/fanout.py` logs an error.
- New: I4-01 adds `project.changed` to `PAYLOAD_KEYS` with the keys `project_id`, `change` and `changed_keys`.
- New: `changed_keys` stays in the outbox row. The hub reads it to skip viewers, as the internal `fields` key of `task.changed` on main. No client frame holds it.
- New test (I4-03): a "Contributors only" field changes. No frame to any recipient holds a field key (AC-25 rule 10, AC-27 rule 6). It adds a branch to `event_frames()` that returns no frame until the topic exists. I4-03 fills that branch.
- New: I4-12b adds `project.archive_changed` to `PAYLOAD_KEYS` with the key `project_id`, together with its writer and its expansion.
- New `change` values for this topic: `detail` (standard fields, RAG, owner), `updates`, `risks_issues`, `counts`, `fields`, `archive` and `withdrawn`. They never carry field keys or values (AC-27 rule 6).
- C (AC-27 rule 9): a viewer gets an event only when viewer-readable data changes. P (ARCHITECTURE.md 6.3): the hub skips a viewer when every changed field key is "Contributors only".
- New: `counts` events need no new writer. The hub maps the project board events that change column totals to `project.changed {change: counts}` for that project's page. These are `created`, `workflow` and `scope` changes, archive changes and `task.left_board`. An `order`, `comments`, `fields` or `detail` change maps to nothing. I4-03 tests each case.
- C (AC-27 rule 9, AT-85): a counts event carries no task ID, title or other task data.
- Rejected: a `project.changed {change: counts}` row written by each task write. Every task write path then changes, and the outbox gets one more row for each move.
- C (AC-27 rule 11, AT-87): a withdrawal writes `project.changed {change: withdrawn}` without text.

**Task and board events of the archive writes (C, AC-27 rule 12, DEC-29.1, DEC-45.6).**

- C (DEC-29.1): a task archive writes `task.left_board` on the project board and the team board, and `task.changed {change: archive}` on the task topic. New: the `Change` value `archive` (P in ARCHITECTURE.md 6.1) joins `api/src/pm/live/enums.py`.
- New: a task restore writes `column.changed {change: archive}` on the boards where the task returns, and `task.changed {change: archive}`.
- New (Decision 8): a project archive or restore writes one outbox event, `project.archive_changed`, with the project ID only. The hub finds the open views by query.
- These are the project board, the team boards with tasks of the project and the task pages of its tasks. Each frame passes the check before send (C, DEC-29.3).
- C (DEC-29.1, ARCHITECTURE.md 6.3): for an archive, the hub sends `task.left_board` for each task that leaves an open board. It also sends `task.changed {change: archive}`.
- New: for a restore, tasks re-enter boards, and no C rule names that event. The hub sends `column.changed {change: archive}` and `task.changed {change: archive}`.
- Reason: one outbox row keeps the outbox commit lock short (C, DEC-37.10). A project with 5,000 tasks gives one row, not 5,000.
- Rejected: one `task.left_board` outbox row for each task (Decision 8 B).
- New: a team board watcher who cannot read the project gets no frame (C, AC-27 rule 7). The resolve query uses `visible_tasks()` of the recipient.

**Access changes and purge (C, AC-27 rules 17 and 18, AC-29, DEC-45.15, DEC-55.4).**

- New: I4-03 extends the existing `AccessWatcher` in `api/src/pm/live/access.py`. On main it re-checks project board, team board, task and inbox subscriptions through `topic_check()` of `api/src/pm/live/checks.py`. It then also re-checks `project:` subscriptions, and an unreadable one gets `subscription.closed {reason: access}`.
- New: I4-09a, I4-09b and I4-10 extend the existing affected modules with the payloads of section d. They find the views with partial loss after a grant, visibility or owner change. They get `view.refetch` (AC-29 rule 2). A user with no affected view gets nothing (AT-107).
- New: a new web hook `useLiveProject.ts`, beside `useLiveBoard.ts` and `useLiveTask.ts`, handles `project.changed`, `view.refetch` and `subscription.closed`. It purges the project page caches in every tab through the existing `pm-purge` channel of `discussionPurge.ts`.
- C (AC-27 rule 14): no frame carries a sequence, a count, a field value or the disclosure revision.

**Measurement (C, AT-130, DEC-50.3).** AT-130.12, the project page sample, joins the AT-130 tool of packet 126 in I4-17. A project page change counts from the saved acknowledgement to the visible update in the other browser.

### i. Migrations

Main is at `0015`. The next free revisions, in build order:

| Revision | Packet | Content |
|---|---|---|
| `0016` | I4-01 | `ck_activity_action` adds `project.edited` and `project.lifecycle_changed`. New check `ck_activity_project`: a `project.*` action needs a `project_id`. New index `ix_activity_project` on (`project_id`, `audience`, `occurred_at`, `id`). `ck_outbox_event_type` adds `project.changed`. No grant |
| `0017` | I4-04 | `project.rag`, `rag_reason`, `rag_set_at`, `rag_set_by` with `ck_project_rag`, `ck_project_rag_reason` (nonblank, at most 500) and `ck_project_rag_entry` (all or none). `ck_activity_action` adds `project.rag_changed` |
| `0018` | I4-05 | Tables `progress_update` and `progress_update_revision`, with `ck_progress_update_body` and the index `ix_progress_update_project` on (`project_id`, `progress_published_at`, `id`). Grants: `SELECT, INSERT, UPDATE` on `progress_update`, `SELECT, INSERT` on `progress_update_revision` |
| `0019` | I4-07 | Tables `risk_issue` and `risk_issue_revision`, sequence `risk_issue_display_number_seq`, the checks of kind, status, title and limits, and the index `ix_risk_issue_project` on (`project_id`, `withdrawn`, `status`). Column `activity.risk_issue_id` with `ck_activity_risk_issue` and the index `ix_activity_risk_issue`. `ck_activity_action` adds the `risk_issue.*` actions of I4-07: created, edited, corrected, withdrawn and restored. Grants as `0018`, plus `USAGE` on the sequence. No `custom_values` column yet |
| `0020` | I4-09b | Grants: `INSERT, DELETE` on `project_access_grant`. `ck_activity_action` adds `project.grant_added`, `project.grant_removed`, `project.visibility_changed` and `project.owner_changed` |
| `0021` | I4-12a | `ck_activity_action` adds `task.archived` and `task.restored` |
| `0022` | I4-12b | `ck_activity_action` adds `project.archived` and `project.restored`. `ck_outbox_event_type` adds `project.archive_changed` |
| `0023` | I4-15b | `project.custom_values` and `risk_issue.custom_values` (`JSONB`, not null, default `{}`) with the GIN indexes `ix_project_custom_values` and `ix_risk_issue_custom_values`. `ck_activity_action` adds `project.custom_values_changed` and `risk_issue.custom_values_changed` |

- P (migration practice, `0006`, `0013`, `0015`): a downgrade restores an older check as `NOT VALID`, so a downgrade deletes no history.
- P (`0005` docstring): when two packets take the same revision number, the packet that merges second renumbers at rebase.
- New: each migration test asserts the exact runtime privileges, as `test_runtime_role_access_privileges` does now.
- New (rollback floors): an older image can skip a safeguard. Each floor applies from the moment its data first exists:
  - I4-05, once a progress update exists. Older images do not exclude withdrawn updates, because they do not know the table.
  - I4-07, once a risk/issue exists.
  - I4-12a, once an archived task exists. Older images have no archive views, but they already leave archived records out of every read.
  - I4-12b, once a project has been archived. Older images have no project archive route, but they leave an archived project out of every read.
  - I4-15b, once a value on a project or risk/issue exists. Older images do not know the columns and refuse the record types on read.
- New: a schema downgrade of `0018`, `0019` or `0023` deletes data. The runbook allows image rollbacks only.
- Rejected alternative: one migration for all of Increment 4. It couples unrelated packets and their reviews.

### j. Limits, performance and failure modes

**Limits.**

| Limit | Value | Basis |
|---|---|---|
| Bulk archive selection | 100 task IDs, Done only | C (BK-01) |
| Progress update body | 10,000 characters | P (01 section 12.1). Decision 11 |
| Correction, withdrawal and restoration reason | 500 characters | New. Decision 11 |
| RAG reason | 500 characters | P (PR-02). Decision 11 |
| Risk/issue title, description, action notes | 250, 20,000 and 10,000 characters | P (01 section 12.1). Decision 11 |
| Lists of updates, risks/issues, history, archived tasks | 50, at most 200 | P (01 section 12.1) |
| Candidate pages (responsible person, grants) | 20 | New, as `PAGE_SIZE` of `api/src/pm/modules/fields/people.py` |
| Custom field definitions | 50 organisation fields for each record type, 30 project custom fields for each project | C (CF-11). Decision 9 for the project count |
| Grants for each project | No limit | New. Decision 11 |

**Performance.**

- C (04 section 5, page response): 95% of project list, project page and board loads within 2 seconds at the FIX-02 workload. New: the project page makes four reads. I4-17 measures them together as one page load.
- C (04 section 5, write response): 95% of edits acknowledged within 1 second. New (Decision 16): a project restore is not an ordinary edit. Its target for 5,000 tasks is 3 seconds, hold included.
- The global lock (section e): every access-change write holds the `disclosure_revision` row `FOR UPDATE`. Other writes wait for it.
- C (DEC-37.15, R-038): the live workload test measures the lock wait at the real workload, and a long wait starts a review. I4-17 repeats it for Increment 4.
- New (I4-17 measurement, Decisions 13 and 16): restore a 5,000-task project of FIX-02 while 30 simulated users move and edit tasks. Record two values:
  - the hold time of the `FOR UPDATE` lock of the restore. New target (Decision 16), to measure: at most 3 seconds for 5,000 tasks.
  - the p95 acknowledgement time of the concurrent writes during the restore. Target: the C write target of 04 section 5, 95% within 1 second.
- New: I4-17 also measures the hold time of a project archive, a 100-task bulk archive and one correction, with the same load. New target (Decision 16): p95 at most 200 ms.
- New: I4-17 compares the p95 of the waiting writes with the Increment 2 measurement of R-038. A clear rise starts the DEC-37.15 review before Increment 4 acceptance.
- C (AT-130, DEC-50.3): the project page sample joins the AT-130 run.
- New: `ix_progress_update_project` serves the latest update for each project of a list page in one query.

**Failure modes.**

| Failure | Effect | Handling |
|---|---|---|
| Stale `If-Match` on a project, RAG, update or risk/issue write | Nothing changes | P (CON-01): `409 revision_conflict` with the current revision. The form keeps the user input |
| Owner transfer during an owner-only write | Ordered by `disclosure_revision` | C (AC-28 rule 8, AT-106) |
| Grant removal during a team board drag | The drag of a restricted card is cancelled | C (AC-29, AT-107) |
| Access-change write while other writes run | Every other protected write waits for the global `disclosure_revision` row | C (AC-28, DEC-29.4). An ordinary write waits until the holder commits, with no fixed bound. A `Timeouts` write gets `503` after 4 lock timeouts. I4-17 measures the p95 |
| Access-change write while a long shared holder runs (CF-10 job, bulk or value write) | A grant removal, owner transfer, archive or correction gets a retryable `503` after 4 lock timeouts of 2 seconds | New (Decision 15). Fails safe: nothing commits, access stays unchanged, the user retries |
| Project restore of a large project | Many task rows change under the exclusive lock | New (Decision 13 A): one transaction, as AC-28 and ARCHITECTURE.md 5.3 require. A statement past 10 seconds fails the restore (Decision 15). I4-17 measures the hold |
| Bulk archive with one task not Done | Nothing changes | C (BK-01, BK-02). The preview shows the reason class and the position |
| Withdrawal while a viewer has the page open | The update leaves the page | C (AC-27 rule 11, AC-29) |
| Hub cannot resolve an archive event | No frame for that event | C (AC-27 rule 18): fail closed. The client refetches on reconnect (RT-07) |
| Outbox lock wait | Writers wait at commit | C (DEC-37.10). Decision 8 keeps the archive insert to one row |

## Build plan

The labels I4-00 to I4-19 are placeholders. I4-09, I4-15 and I4-16 have two parts each (a and b), and I4-12 has three (a to c). So no part is larger than packet 029. Hermes gives each packet the next free prefix when it starts. The DEC docs packet with David's answers comes first.

"PR" says which packets can share one pull request. Small related packets can share one PR. Large or risky packets keep their own.

| Packet | Scope | Migration | AT-nn | Depends on | PR |
|---|---|---|---|---|---|
| I4-00 DEC docs packet | Records the answers as a DEC. Applies the follow-up document changes | None | None | David's answers | Own |
| I4-01 Project edit API | `PATCH /projects/{id}`, lifecycle change, project history entries, `project.changed` writes, the `PAYLOAD_KEYS` entry and the empty fan-out branch | `0016` | AT-02 (fields), AT-03, AT-51, AT-38 (project edit denial) | I4-00 | With I4-02 |
| I4-02 Project page screen | `/projects/{id}/overview`, standard fields, edit form, Unarchived only counts, links from the list and the board | None | AT-01 (regression), AT-02, AT-03, AT-38 (read) | I4-01 | With I4-01 |
| I4-03 Live project page | `project:` topic, subscribe check, the fan-out branch, counts mapping, the extension of `AccessWatcher`, the new web hook | None | AT-62 (project page), AT-83 (project page), AT-85 (counts part), AT-130.12 setup | I4-02 | Own (risky) |
| I4-04 RAG rating | RAG columns, `PUT /rag`, history route, note 8 proof, AT-106 RAG pairs of section d with the SQL changes of packet 120. The DEC-50.6 regression. The RAG and history sections of the project page | `0017` | AT-91, AT-93, AT-103 (without transfer), AT-106 (RAG change) | I4-01, I4-02, I4-03 | Own |
| I4-05 Written updates API | `progress_update`, revisions, publish, correct, withdraw, restore, disclosure bumps | `0018` | AT-02 (updates), AT-12 (append), AT-38 (updates), AT-87 (progress update), AT-45 sentence 3 (regression) | I4-01, I4-03 | Own |
| I4-06 Written updates screen | Update list, publish form, correction and withdrawal dialogs, administrator revisions | None | AT-02, AT-87 (screen) | I4-05, I4-02 | With I4-08 |
| I4-07 Risks/issues API | `risk_issue` without custom values, revisions, routes, responsible candidates, counts, history, AT-137.12 | `0019` | AT-02 (risks), AT-12, AT-38 (risks), AT-98 (`RI-`), AT-137.12 | I4-05 | Own |
| I4-08 Risks/issues screen | Register on the project page, form, correction and withdrawal | None | AT-12, AT-38 (screen) | I4-07, I4-06 | With I4-06 |
| I4-09a Project access before-state | `Actor` before-state fields for grants, visibility and owner, their use in `project_visible()`, `scope_visible()` and `_task_visible()`, tests with SQL access changes | None | AT-88 (machinery), AT-107 (machinery) | I4-03 | Own (risky) |
| I4-09b Grant management API | Grant add and removal, visibility, candidates and audit. The `access.changed` kinds and `_Before.undo()` branches of section d. The visibility test and the DEC-50.6 grantee edit pair | `0020` | AT-14, AT-24 (grant change), AT-88 (grant removal), AT-102, AT-106 (grant removal through the route), AT-107 (grant removal), AT-15 (new regression case) | I4-09a, I4-04 | Own (risky) |
| I4-10 Owner transfer API | `PUT /owner`, AC-04 check, the `from_user_id` and `to_user_id` payload keys and their `_Before.undo()` branch. The RAG history and grant list purge on a transfer or a downgrade. AT-106 transfer pairs through the route | None | AT-19 (P), AT-39 (P part), AT-103 (transfer), AT-106 (owner transfer), AT-143 (owner transfer part) | I4-09b, I4-04 | With I4-11 |
| I4-11 Access screen | Access section: grants, visibility, owner transfer, the ON-02 list action | None | AT-14, AT-19, AT-143 (screen) | I4-10, I4-02 | With I4-10 |
| I4-12a Task archive writes | Task archive and restore routes, ranks on restore, the `archive` change value, D-06 labels, the archive and restore controls of the task page | `0021` | AT-27 (tasks), AT-38 (archive), AT-62 (task archive), AT-78 (task archive), AT-95.14 | I4-03 | Own |
| I4-12b Project archive writes | Project archive and restore routes, the one-transaction restore, `project.archive_changed` with its `PAYLOAD_KEYS` entry and hub resolver, the archive and restore controls of the project page | `0022` | AT-25, AT-26, AT-27 (projects), AT-38 (viewer denial on archive and restore), AT-62 (project archive), AT-78 (project archive), AT-106 style restore pairs of section e | I4-12a, I4-09b | Own (risky) |
| I4-12c LIF-03 suite | The table-driven test of every LIF-03 row and state, through the API and the UI controls | None | AT-120, AT-121 (boards and counts) | I4-12b, I4-10, I4-07, I4-15b | Own |
| I4-13 Archive views and switches | Archived task lists, search and My tasks `archive_scope`, counts by scope with a scope choice on the list and page, list restore controls | None | AT-121 (archived view, My tasks, search), MY-01, FND-01 switch | I4-12b | Own |
| I4-14 Bulk archive | `archive` bulk action, the DEC-58.3 no-op item, preview and screen | None | AT-141 (bulk archive part), AT-78 (bulk archive) | I4-12a | Own |
| I4-15a Field definitions on projects and risks/issues | Record types in `require_task()` and the other task-only gates of section f. The `required_on_create` and `contributors_only` flags. `show_on_cards` refused for the new types. Also the two role gates of section f for viewer definition reads (Decision 17), the project limit set, definition audit | None | AT-54 (definitions), AT-57 (definitions), AT-59, AT-60 (definition audit), AT-70, AT-71 (risks), AT-77 (definitions) | I4-07 | Own |
| I4-15b Values on projects and risks/issues | `custom_values` on both records, `readable_fields()` for values, CF-05 at create and next edit, value history, CF-10 for the new records | `0023` | AT-54 (values), AT-55, AT-56 (required), AT-57 (values), AT-58, AT-60 (values), AT-74, AT-76 (API part), AT-77 (values) | I4-15a, I4-04 | Own |
| I4-16a "Contributors only" purge for project and risk/issue fields | `field_id` in `field.contributors_only_changed` for these fields, `FIELD_KINDS`, the `TopicKind.PROJECT` branch of `_shows()`, the record type in `_Field` | None | AT-107 (viewer repeat) | I4-15b, I4-03 | Own |
| I4-16b Project and risk/issue field screens | Extension of `AdminFields.tsx` and `ProjectFields.tsx`, required flag, project page and risk form fields, the client purge of field values in every tab | None | AT-56 (required), AT-76 (screen) | I4-16a, I4-08 | Own |
| I4-17 FIX-01 and FIX-02 data and measurement | Increment 4 fixture data, project page loads, the global lock hold times of section j, AT-130 project page sample | None | AT-130.12, the page and write targets of 04 for the new reads and writes | I4-16a, I4-16b, I4-14, I4-13, I4-12c | Own |
| I4-18 Increment 4 atomic catalogue | Docs packet: the Increment 4 child cases from 06 and 03 (TEST-01). It also writes the new cases of "Cases with no packet" | None | All Increment 4 parents | I4-00 | Own |
| I4-19 Increment 4 acceptance run | Runs the catalogue and records the evidence | None | All | I4-01 to I4-18 | Own |

Notes:

- I4-01 and I4-18 depend only on I4-00. I4-04 and I4-05 can run in parallel after I4-01 and I4-03.
- Every revision number in this spec is a proposal. Numbers follow the merge order (the `0005` rule).
- I4-09b comes before I4-12b, so the project archive reuses the access-change path and the purges.
- I4-15a needs the `risk_issue` table of I4-07. I4-15b also needs the project history of I4-04.
- I4-12c runs after I4-15b, because LIF-03 has rows for custom field values on projects and risks/issues.
- Ordering check: each packet uses only events, actions, tables, columns and routes of its own migration or an earlier packet. I4-01 adds the `project.changed` whitelist before any writer. I4-12a adds the `archive` change value before I4-12b uses it.

## Acceptance mapping

Rules:

| Rule | Packet | Note |
|---|---|---|
| PR-01, PR-02 (standard fields), PR-03 | I4-01, I4-02, I4-13 | Counts by archive scope in I4-13 |
| PR-02 RAG row, PR-05, AC-10 note 1–8 | I4-04 | Note 8 proof in I4-04 |
| RI-01, 01 section 2.1, AC-11 | I4-07, I4-08 | |
| 01 section 2.2, PUB-01–PUB-03, AC-20 | I4-05, I4-06, I4-07 | Risk/issue text in I4-07 |
| D-02 (owner transfer, P), AC-12, ON-02 (transfer) | I4-10, I4-11 | Decision 3 |
| AC-03, AC-12 (grants), AC-25 rule 20 (grants, visibility, owner) | I4-09b, I4-10 | |
| D-04, D-06, LIF-01, LIF-02, LIF-03, AC-13, AC-14, AC-19 | I4-12a, I4-12b, I4-12c, I4-13 | LIF-03 suite in I4-12c |
| BK-01 (archive), BK-02, DEC-58.3 | I4-14 | |
| FND-01 archive switch (DEC-46.4) | I4-13 | |
| MY-01 archive inclusion (DEC-44.9) | I4-13 | |
| ACT-01 (archive and restore) | I4-12a | |
| CF-01–CF-12, CF-14 (projects, risks/issues), AC-23–AC-25 | I4-15a, I4-15b, I4-16b | Risk/issue values only from I4-15b |
| CF-05 "required when created" | I4-15a (flag), I4-15b (values), I4-16b | |
| CF-06 (no card fields of projects or risks/issues) | I4-15a, I4-16b | `show_on_cards` and card-key refusals, card control for task fields only |
| RT-01, RT-02 (project page), AC-27 rules 2, 3, 9, 11 | I4-03, I4-05, I4-12a, I4-12b | |
| AC-28 rule 8 | I4-04, I4-10 | |
| AC-29 (project page, grant removal, role downgrade, "Contributors only") | I4-03, I4-09a, I4-09b, I4-10, I4-16a | |

Acceptance tests and the parts that Increment 4 owns:

| Test | Part | Packet |
|---|---|---|
| AT-02 | Whole test | I4-01, I4-02, I4-05, I4-07 |
| AT-03 | Whole test | I4-01, I4-02 |
| AT-12 | Whole test | I4-05, I4-07 |
| AT-14 | Grant management | I4-09b, I4-11 |
| AT-15 (P) | No Increment 4 part in the 06 index. New regression case (a proposal of this packet): removal of one route through the grant route | I4-09b |
| AT-19 (P) | Whole test | I4-10, I4-11 |
| AT-24 | Grant change | I4-09b |
| AT-25, AT-26 | Whole tests | I4-12b |
| AT-27 | Tasks (I4-12a) and projects (I4-12b) | I4-12a, I4-12b |
| AT-38 | Archive, progress updates and risks/issues. Viewer denial on the task and project archive and restore routes | I4-05, I4-07, I4-12a, I4-12b |
| AT-39 (P part) | Ownership transfer and historical references | I4-10 |
| AT-51 | Whole test | I4-01 |
| AT-54–AT-58 | Projects and risks/issues. AT-57 bullet 1 (new reports) is Increment 5 | I4-15a, I4-15b, I4-16b |
| AT-56 | "Required when created" bullets 2 to 4 | I4-15b, I4-16b |
| AT-59 | Projects and risks/issues | I4-15a |
| AT-60 | Definition audit (I4-15a) and value history (I4-15b) | I4-15a, I4-15b |
| AT-62 | Project page and archive | I4-03, I4-12a, I4-12b |
| AT-70 | Project and risk/issue record types, with `show_on_cards` refused for them (CF-06) | I4-15a |
| AT-71 | Project custom fields on risks/issues | I4-15a |
| AT-74 | Whole test | I4-15b |
| AT-76 | Project detail, risk/issue detail and project list. Dashboard in 5, PDF and CSV in 6 | I4-15b, I4-16b |
| AT-77 | Definition requests (I4-15a) and value requests (I4-15b). Reports in 5 | I4-15a, I4-15b |
| AT-78 | Archive revision checks: task, project with child effect, bulk. Export jobs in 6 | I4-12a, I4-12b, I4-14 |
| AT-83 | Project page subscription | I4-03 |
| AT-85 | Whole test | I4-03, I4-15b |
| AT-87 | Progress update and project page watchers. I4-03 builds the project page topic before any update exists. The withdrawal event and its watcher test come with I4-05 | I4-05 |
| AT-88 | Grant removal | I4-09a, I4-09b |
| AT-91 | Project detail. Dashboards and reports in 5, PDF and CSV in 6 | I4-04 |
| AT-93 | Whole test | I4-04 |
| AT-95 | AT-95.14, restore (DEC-50.4) | I4-12a |
| AT-98 | Risk/issue display IDs | I4-07 |
| AT-102 | Grant removal at the three points | I4-09a, I4-09b |
| AT-103 | Direct reads, project history and the live refetch. PDF and CSV in 6 | I4-04, I4-10 |
| AT-106 | Owner-only RAG change and restore against each revocation. Rejection only where the revocation removes the writer's authority. Grant removal: order only, with the DEC-50.6 grantee edit pair | I4-04, I4-09b, I4-10, I4-12b |
| AT-107 | Grant removal trigger (I4-09a, I4-09b), viewer project page repeat (I4-16a) | I4-09a, I4-09b, I4-16a |
| AT-120 | Whole test | I4-12c |
| AT-121 | Boards, counts, archived view, My tasks, search. Dashboards and reports in 5, CSV and PDF in 6 | I4-12c, I4-13 |
| AT-130 | AT-130.12, project page sample (DEC-50.3) | I4-17 |
| AT-137 | AT-137.12 (DEC-54.1) | I4-07 |
| AT-141 | Bulk archive of Done tasks. Increment 3 catalogue section 10, DEC-52.5. I4-18 writes the child cases | I4-14 |
| AT-143 | Owner transfer. Increment 3 catalogue section 10, DEC-52.9, AT-19. I4-18 writes the child cases | I4-10, I4-11 |
| AT-28 | Regression: stale project, RAG, update and risk/issue writes | I4-01, I4-04, I4-05, I4-07 |
| AT-37 (P) | Regression: the new text limits with no silent truncation | I4-04, I4-05, I4-07 |
| AT-45 sentence 3 | Regression: task and grant edits do not refresh a written update | I4-05, I4-09b |

Cases with no packet in Increment 4:

- AT-45, AT-46, AT-47, AT-52, AT-91, AT-94 and AT-121: the dashboard and report parts. Increment 5.
- AT-57 bullet 1, "a retired field leaves new reports": Increment 5 (06 index "reports in 5", Increment 3 catalogue section 10).
- AT-76, AT-78, AT-91, AT-103 and AT-121: the PDF and CSV parts. Increment 6.
- AT-77: the report filter, sort and group parts. Increment 5. No Increment 4 route filters projects by a custom field.
- AT-130: the run "with an export running" (Increment 6) and the final run (Increment 7).
- PUB-04 (P): no packet. No selected DEC adopts it.
- AT-108.33 (DEC-50.10) waits for "the first packet that stores shared data in the browser". Main stores none: `columnChoice.ts` uses `sessionStorage`, which each tab holds alone.
- The `BroadcastChannel` messages of `discussionPurge.ts`, `fieldPurge.ts` and `sessionSignal.ts` store nothing. New: no Increment 4 packet stores shared data either.
- New: `useLiveProject.ts` keeps its data in page memory and reuses the `pm-purge` channel. So AT-108.33 has no Increment 4 packet. A packet that adds `localStorage`, IndexedDB or the Cache API owns it.
- AT-141 (bulk archive of Done tasks) and AT-143 (owner transfer) have Increment 4 parts with no child cases yet. Increment 3 catalogue section 10 defers them (DEC-52.5, DEC-52.9). New: I4-18 writes the child cases.
- The Increment 2 row of 06 names "AT-62 and AT-64" for the live project page. The 06 index gives AT-64 no Increment 4 part, so Increment 4 has no AT-64 case. I4-18 records this.

## Decisions for David

Each answer is one letter. The recommended option is first.

1. **Address of the project page.**
   - A. `/projects/{project_id}/overview` for the project page. The board stays at `/projects/{project_id}` (recommended). No board link, test or KX-07 return state changes.
   - B. The project page at `/projects/{project_id}` and the board at `/projects/{project_id}/board`. Shorter for viewers, but every board link and return state changes.
   - Changes: `web/src/route.ts`, packet I4-02.
2. **Risk/issue text edits and PUB-01.**
   - A. A change of the title, the description or the action notes is a PUB-01 correction with a required reason. The old text goes to the administrator-only revisions. Status, kind, responsible person and custom values are managed edits without a reason (recommended). It follows the C text of PUB-01, and it keeps status updates quick.
   - B. Text edits need no reason. Only a withdrawal needs one. The revisions are still kept. This needs a DEC that reads PUB-01 "correct" as withdrawal only.
   - C. As A, but the action notes become append-only entries, each with an author and a time. It adds a table and a list.
   - Cost of A and C: each text correction bumps the disclosure revision (C, AC-25 rule 20). It holds the global `disclosure_revision` lock `FOR UPDATE` for one short transaction and invalidates pending exports.
   - Cost of B: the same, if a text edit counts as a correction under that DEC. Otherwise text edits bump nothing.
   - Changes: PUB-01 detail in 01 section 11, packets I4-07 and I4-08.
3. **Owner transfer rules (P parts of D-02, AT-19 and AT-39).**
   - A. Adopt the P text: the new owner is an active Contributor/administrator, and the former owner keeps only the access of other routes. No automatic grant (recommended). It is the smallest model and it matches AC-12.
   - B. As A, plus an automatic user grant for the former owner of a restricted project. It keeps access that nobody chose.
   - Changes: the markers of D-02, AT-19 and the P part of AT-39 in 03, packets I4-10 and I4-11.
4. **Where the visibility change lives.**
   - A. Its own route under access management, allowed on an archived project (recommended). AC-25 rule 20 treats it as an access change, and AC-03 is part of project access (AC-12).
   - B. A field of the project `PATCH`, denied on an archived project. It mixes an access change into an ordinary edit.
   - Changes: 01 section 6.4, packet I4-09b.
5. **Values of the search and My tasks archive switch.**
   - A. Two values: Unarchived only (default) and Include archived. Archived only stays in the archived views (recommended). FND-01 says that the switch "includes permitted archived work".
   - B. All three D-06 values in search and My tasks.
   - Changes: FND-01 and MY-01 detail, packet I4-13.
6. **Entry points of the archived view (D-04 "Browse archived work").**
   - A. An archived task list on the project page and on the team board, and Restore on the archived task page (recommended). Contributors restore where they work.
   - B. Only the search and My tasks switches. No list, so an operational task that nobody is assigned is hard to find.
   - Changes: packets I4-13.
7. **Task counts under an archive scope (D-06), on the project list and the project page.**
   - A. The counts follow the selected scope, with Unarchived only as the default (recommended). D-06 (C) says that counts and rows of one view use the same set. The page of an archived project shows zero by default, the notice "Project archived" and a scope choice. Include archived shows its counts.
   - B. The counts always use Unarchived only, with no scope choice on the page. Simpler, but an archived project never shows its task counts.
   - Changes: `counted_project_tasks()`, packets I4-02 and I4-13.
8. **Live event of a project archive.**
   - A. One outbox event `project.archive_changed`. The hub expands it into the frames of each recipient (recommended). The outbox lock stays short (DEC-37.10).
     - For an archive, the hub sends `task.left_board` for each task on the open project board and team boards, to entitled recipients only. It also sends `task.changed {change: archive}` to open task pages.
     - This keeps the C text of ARCHITECTURE.md 6.3 (DEC-29.1): "the hub sends a 'task left this board' event". AC-27 rule 12 ("can send") also allows it.
     - For a restore, tasks re-enter the boards. No C rule names that event, so the hub sends `column.changed {change: archive}` (New).
     - `OutQueue` folds many frames into one `view.refetch` at its limits, as on main.
   - B. One `task.left_board` outbox row for each task. It keeps the same frames, but a large project holds the outbox commit lock for every insert.
   - Changes: ADR-0009 event list, ARCHITECTURE.md 6.1 (the new event type), packet I4-12b. ARCHITECTURE.md 6.3 needs no change under A or B.
9. **The limit of 30 project custom fields (CF-11).**
   - A. 30 for each project, tasks and risks/issues together (recommended). This is the literal C text of CF-11 and AT-59.
   - B. 30 for each project and record type. It allows 60 in one project and needs a DEC.
   - Changes: `set_lock_key()` and the limit count, packet I4-15a.
10. **Who can be the responsible person of a risk/issue (DEC-10).**
    - A. Every unsuspended user who can read the project, Portfolio viewers included (recommended). DEC-10 says "active and able to view the project".
    - B. Only Contributors and administrators who can read the project. Narrower than the C text, so it needs a DEC.
    - Changes: the new selector `responsible_candidates()`, packet I4-07.
11. **P text and content limits that the design applies.**
    - A. Adopt these as written (recommended):
      - PR-02 (P): Not rated is the default, and the RAG reason has at most 500 characters (AT-93 P parts).
      - 01 section 12.1 (P): progress update and action notes 10,000, risk/issue title 250 and description 20,000, list pages 50 and at most 200.
      - New: a PUB-01 reason of at most 500 characters, candidate pages of 20, and no limit on the number of grants for each project.
    - B. Other values that David names.
    - Changes: PR-02 and 01 section 12.1 markers, packets I4-04, I4-05 and I4-07.
12. **Content and audience of the project history.**
    - A. RAG changes and custom value changes (C, CF-12), plus standard field edits, archive and restore, and owner, grant and visibility changes. All use the audience of the owner and administrators (recommended). One place shows what changed on a project.
    - B. Only RAG and custom value changes, as CF-12 and PR-05 require. The other changes go to the administrator audit only.
    - Changes: ARCHITECTURE.md 5.1 `activity` row, packets I4-01, I4-04, I4-09b, I4-12a and I4-12b.
13. **How a project restore holds the global lock.** Every access-change write holds the `disclosure_revision` row `FOR UPDATE` (C, AC-25 rule 20, DEC-29.4). A 5,000-task restore moves 5,000 ranks.
    - A. One access-change transaction with the `Timeouts` of Decision 15 (recommended). It conforms to the C texts of AC-28 rule 5, AT-106 and DEC-29.4, and to the P text of ARCHITECTURE.md 5.3.
      - Cost: the exclusive hold grows with the project size. Every other writer waits meanwhile. I4-17 measures it under DEC-37.15.
    - B. Two steps: the rank moves in the shared mode, then a short access-change step that clears the flag and bumps the revision. The exclusive hold stays short.
      - Conflict 1 (C): AC-28 rule 5 says the server "must reject the whole write", and AT-106 says "nothing commits". Under B, step 1 commits before step 2 can be rejected.
      - Conflict 2 (P): ARCHITECTURE.md 5.3 computes "Bottom" "in the same transaction as the change". Under B, step 1 computes it in an earlier transaction.
      - Conflict 3 (C): DEC-29.4 orders the locks of one write in one transaction. Under B, one write takes the column and task locks and the exclusive lock in two transactions.
      - B needs a DEC that revises these texts and an ADR-0010 for the changed lock protocol, before any build. Conflicts 1 and 3 are C text, Conflict 2 is P text.
      - B also needs an AT-106 case: an owner downgrade or an owner transfer commits between step 1 and step 2. Step 2 is rejected, and the step 1 ranks stay committed.
    - C. A restore in chunks of tasks. Short holds, but readers see a partly restored project, against the single parent flag of D-04.
    - D. A worker job for the restore. No hold in the request, but the project stays pending and the owner gets no saved acknowledgement.
    - Changes: ARCHITECTURE.md 4.5 (the `Timeouts` of access changes), packets I4-12b and I4-17. Under B, also the texts of Conflicts 1 to 3 and ADR-0010.
14. **The RAG route and CF-05 "required when created".** CF-05 (C) exempts "archive/restore, access or ownership management, or PUB-01 correction and withdrawal". It does not name the RAG route.
    - A. The RAG route is exempt too (recommended). A RAG change has its own reason and history, and it does not touch custom field values. New, so it needs this answer.
    - B. A RAG change is an ordinary edit of the project. It then needs the missing required value first, as the next ordinary edit under CF-05.
    - Changes: CF-05 detail in 01 section 7.2, packet I4-15b.
15. **`Timeouts` of the access-change writes.** On main, `JOB_TIMEOUTS` allows 120-second statements and `BULK_TIMEOUTS` and `VALUE_TIMEOUTS` 30 seconds, all as shared holders.
    - A. `Timeouts(lock="2s", statement="10s")` for every access-change write, the bulk archive included (recommended). A holder statement past 10 seconds fails its whole write. A write behind a long shared holder gets `503` after 4 lock timeouts and fails safe.
    - B. No `lock_timeout` for revocations and other access changes. They then wait for every long shared holder, up to the 120-second statements of the CF-10 job, and never get this `503`.
    - C. A statement limit of 30 seconds, as `BULK_TIMEOUTS`. Fewer large restores fail, but other writers wait longer behind them.
    - Changes: ARCHITECTURE.md 4.5, packets I4-04, I4-05, I4-07, I4-09b, I4-10, I4-12a, I4-12b and I4-14.
16. **Measurement targets of the global lock (I4-17).** These are goals for the measurement, not refusals. A miss starts the DEC-37.15 review.
    - A. p95 hold at most 200 ms for a project archive, a task archive, a 100-task bulk archive and a correction. At most 3 seconds for the restore of a 5,000-task project, hold included (recommended).
    - B. No numeric target. I4-17 reports the values, and the review compares them with the Increment 2 measurement of R-038 only.
    - Changes: packet I4-17.
17. **How a viewer sees a project custom field on a risk/issue.** C (AC-25 rule 3): viewers read its values. C (AC-24 rule 4): only "other Contributors" read project custom field definitions.
    - A. The risk/issue value response embeds the label, the type and the option labels of each readable value. Viewers read no project custom field definition (recommended). It keeps AC-24 rule 4 as written.
    - B. Viewers read the project custom field definitions on risks/issues of a readable project, limited to label, type and options. It extends AC-24 rule 4, so it needs a DEC.
    - Changes: the two role gates of section f, packets I4-15a and I4-15b. Under B, also AC-24 rule 4.

There is no new runtime dependency, so no pin needs a decision.

## Risks and open items

- More disclosure revision bumps. Every archive, restore, correction, withdrawal and access change bumps the revision (C, AC-25 rule 20). Each bump starts a subscription examination. I4-17 measures the examination at the FIX-02 workload.
- The global lock. Each of these writes holds the single `disclosure_revision` row `FOR UPDATE`, so it blocks every other protected write of the service while it runs.
  - A long exclusive section delays every other writer. An ordinary write waits until the holder commits, with no fixed bound. A `Timeouts` write gets `503` after 4 lock timeouts.
  - `statement_timeout` bounds one statement of the holder, not its transaction. The I4-17 p95 measurement is the only measured bound for ordinary waiting writers.
  - New: the design gives ordinary writes no default `lock_timeout`.
  - The design keeps most exclusive sections short. An archive locks one project row, a task write one task, a bulk archive at most 100 tasks.
  - The project restore of a large project is the exception. Decision 13 keeps it in one transaction, so its hold grows with the project size.
  - C (DEC-37.15, R-038): a long wait starts a review. I4-17 measures the hold time and the p95 of concurrent writes (section j) and compares them with the Increment 2 measurement. A result over the target starts that review before Increment 4 acceptance.
- Project page traffic. Each count change on a project board also reaches the project page. `OutQueue` folds identical frames. I4-03 measures it with the AT-130 tool.
- The grouped archive event resolves recipients by query at expansion. A slow query can reach the send deadline and close a slow connection. I4-17 measures it at the FIX-02 size.
- The `activity` table grows with project and risk/issue history. Partitioning stays deferred (P, ARCHITECTURE.md 5.5).
- `ck_activity_task` stays. The new `ck_activity_project` and `ck_activity_risk_issue` follow its form. A wrong action prefix fails the insert, so I4-01 tests each new action.
- `docs/reviews/increment-3-acceptance.md`, section 12.4, items that this design touches. This packet does not answer them:
  - the live-update flake of `e2e/tests/live-notifications.spec.ts:161` and `e2e/tests/manual-m4-live.spec.ts:34`: I4-03 adds live traffic on the same hub
  - OI-12 and OI-13: the new tables need runtime grants on the central instance.
- AC-27 rule 18 keeps its P 5-second value.
- Rollback: the floors of section i apply.

## Follow-ups

The later docs packet (I4-00) makes these document changes after David answers:

- 07-decision-register: a new DEC with the answers.
- ARCHITECTURE.md:
  - 4.5: the new actions (`task.archive`, `task.restore` and the risk/issue, update, RAG and history actions) and their rules. Also the `Timeouts` of access changes (Decision 15).
  - 5.1: the `progress_update`, `progress_update_revision`, `risk_issue` and `risk_issue_revision` rows as designed, the RAG columns, `project.custom_values`, `activity.risk_issue_id` and the new activity actions.
  - 5.2: the record adapters and the project limit set (Decision 9).
  - 6.1: the `project:` topic as designed, the new `change` values and `project.archive_changed` (Decision 8).
  - 6.3: no change under Decision 8 A. The hub still sends "task left this board" for an archive (DEC-29.1).
  - 5.3: no change under Decision 13 A. Under Decision 13 B, the DEC must revise "computed in the same transaction as the change".
  - 8: the search archive switch (Decision 5).
- ADR-0009: an "Increment 4 additions" section with the project topic and the grouped archive event.
- 01-work-management:
  - the P parts of PR-02 and section 12.1 (Decision 11)
  - the PUB-01 detail for risks/issues (Decision 2)
  - the FND-01 and MY-01 switch detail (Decision 5)
  - the D-04 archived view (Decision 6).
- 03-access-control: D-02 and AT-19 markers (Decision 3). Under Decision 13 B only, the DEC must also revise AC-28 rule 5 ("reject the whole write") and the AT-106 wording ("nothing commits").
- 01-work-management, CF-05: the RAG route exemption (Decision 14).
- 03-access-control, AC-24 rule 4: under Decision 17 B only, viewers read project custom field definitions on risks/issues.
- ARCHITECTURE.md 4.5: the `Actor` before-state fields of I4-09a and their use in the selectors.
- `docs/acceptance/`: the Increment 4 catalogue (I4-18).

## Acceptance criteria

- AC1: The spec gives one recommended option and at least one rejected alternative for each real design choice. Sections a to j mark each alternative with "Rejected". The choices include those that "Decisions for David" lists.
- AC2: Every design statement has a basis: a C rule or DEC with its ID, P text with its source, or the mark New.
- AC3: Every file, function, route, table, column, constant and setting that the spec names as existing is present on main at `b7e43d7`.
- AC4: The "Readiness" section states, for each "before Increment 4 begins" rule, whether it is met and by which DEC.
- AC5: The build plan lists ordered packets, each the size of packet 029 or smaller, with scope, migrations, AT-nn, dependencies and the PR grouping.
- AC6: The acceptance mapping covers every rule and AT part of the Increment 4 row and of the DECs that moved work into Increment 4. It lists the cases with no packet.
- AC7: "Decisions for David" covers the open P text in scope, the limits that the design sets and the runtime dependency question. Each decision has 2-4 options, a recommendation and its effect.
- AC8: The spec states whether the design needs a new ADR, with the reason.
- AC9: The packet changes no code, test, dependency, requirement document, ARCHITECTURE.md or ADR. It adds only the spec, the test plan, the PR draft, the changelog fragment and the log file.

## Security considerations

- This packet changes no code. It has no direct security impact.
- The design has security content. Reviewers must examine it:
  - Authorisation: project edit, RAG, updates and risks/issues (AC-10, AC-11), grants and owner (AC-12), archive (AC-13, AC-14), and the field authority (AC-23 to AC-25). Every check runs inside the write transaction (AC-28).
  - Non-disclosure: "Contributors only" values for viewers, RAG history for non-owners, withdrawn and retained text, candidate lists and the project page events (AC-25, AC-27, AC-20).
  - Access changes: grants, visibility and owner transfer bump the disclosure revision, close unreadable subscriptions and purge partial views (AC-25 rule 20, AC-27, AC-29). The audit reaches the off-host security log (OPS-03).
  - Input handling: every new text is plain text with a length limit and no silent truncation.
  - Secrets: none.
  - Dependency: none.
  - Denial of service: bulk archive at most 100 tasks. Project archive writes one outbox row. Candidate pages are 20 items.

## Edge cases

- An owner transfers a restricted project to a Contributor and has no other route. The former owner's open project page gets `subscription.closed`, and the next read is `404`.
- An administrator removes a team grant while a team member drags a card of that project on a team board. The drag is cancelled, and the card leaves (AT-107).
- A task restored inside an archived project. The flag clears, and the task stays off the boards until the project restore (AT-26).
- A required organisation project field is added after projects exist. A project `PATCH` without the value is refused, but an archive succeeds (CF-05). A RAG change succeeds under Decision 14 A.
- The only progress update is withdrawn. The page shows "No written update", not a stale age (PUB-02).
- A risk/issue correction on an archived project succeeds, but a status change on it is refused (LIF-03).
- A viewer opens the project page while a "Contributors only" field becomes readable again. The viewer gets the field after the next refetch, not through the event.

## Test guidance

- AC1, AC2, AC7 -> review of this spec and the PR draft.
- AC3 -> a search for each name on main. The test plan lists the method.
- AC4 -> review of "Readiness" against 06 section 2.2.
- AC5, AC6 -> review of the build plan and the acceptance mapping against the Increment 4 row and the 06 index.
- AC5, AC6 -> also a review against section 10 of both catalogues.
- AC8 -> review of "Summary" and "Decision log".
- AC9 -> `git diff --name-only origin/main...HEAD`.

Cases for the build packets (New), at least three adversarial cases beyond the edge cases:

- I4-04: a non-owner Contributor sends `PUT /rag` with a valid `If-Match`. The answer is `403`, and no history entry is written. A user who cannot read the restricted project gets `404` with the same body as for a missing project.
- I4-05: a Portfolio viewer requests `/progress-updates/{id}/revisions` for a readable project. The answer is `403`. A request for a withdrawn update by an ordinary reader gets `404`.
- I4-07: a search for the exact `RI-` display ID of a readable risk/issue returns no risk/issue (AT-137.12).
- I4-09b: a grant request names a user ID of a suspended user and a team ID of a retired team. Both are refused, and the disclosure revision does not change.
- I4-12a: a direct `POST /tasks/{id}/archive` on a task of a restricted project from an ungranted Contributor gets `404`, and no event names the task.
- I4-15a: a viewer request names a "Contributors only" key in a field definition read. The answer is the same as for an unknown key (AT-77).

## Decision log

- 2026-12-29: No new ADR. ARCHITECTURE.md 5.1 already holds `progress_update`, `risk_issue`, their revision tables and the RAG columns as P text. ARCHITECTURE.md 6.1 holds the `project:` topic and `project.changed`. ADR-0009 covers the live path. The grouped archive event extends ADR-0009 as DEC-52.14 did for CF-10, so the DEC docs packet records it there.
- 2026-12-29: No new runtime dependency. Every part uses the stack on main.
- 2026-12-29: The validator counts `log/` as code. This packet adds a log file (packet 067 rule), so it also adds a test plan. Then `.github/scripts/validate_pr.py` passes.
- 2026-12-29: The build packets have placeholder labels. Hermes numbers them when each starts, as DEC-47.18 did.
- 2026-12-29 (round 2): the review found 11 problems. The fixes:
  - The global `disclosure_revision` lock of access-change writes is stated in sections e and j and in the risks. I4-17 measures the hold time.
  - Superseded by round 4: "Decision 13 asks for the two-step project restore." Decision 13 A is now the one-transaction restore.
  - Each real choice in sections a to j names its rejected alternative.
  - `AccessWatcher`, the three affected modules, `AdminFields.tsx` and `ProjectFields.tsx` exist on main. The spec extends them and lists them in "Current state on main".
  - The project page counts follow D-06, with Unarchived only as the default (Decision 7).
  - Risk/issue custom values move to I4-15 (I4-15b since round 3) and migration `0023`.
  - I4-01 adds `project.changed` to `PAYLOAD_KEYS` with an empty fan-out branch before any writer.
  - I4-12 splits into I4-12a, I4-12b and I4-12c.
  - AT-15 is a new regression case. Round 2 also dropped the AT-141 and AT-143 rows. Round 3 restores them. AT-64 has no Increment 4 part.
  - A bulk archive skips an archived task with no event (DEC-58.3).
  - I4-04 uses the SQL access changes of packet 120. I4-09 (now I4-09b) and I4-10 repeat the AT-106 scenarios through the routes.
- 2026-12-29 (round 3): the review found 6 problems. The fixes:
  - AT-141 and AT-143 have mapping rows again. Increment 3 catalogue section 10 defers their Increment 4 parts (DEC-52.5, DEC-52.9). I4-18 writes the child cases.
  - The project history route filters to `project.*` actions and its audience. Migration `0016` adds `ix_activity_project`.
  - Ordinary writes have no `lock_timeout` on main. They wait for the holder. No default `lock_timeout` is proposed.
  - Superseded by round 4: "at most its 10-second `statement_timeout`". That setting bounds one statement only, so no setting bounds the wait.
  - `ProjectCreate` accepts an optional rating with a reason, as the C text "optional at creation" allows.
  - Task and project restore place each re-entering task at the bottom of its column on every board.
  - Superseded by round 4: "Step 1 checks authority. A failed step 2 leaves the project archived." The restore is now one transaction.
  - I4-15 splits into I4-15a (definitions) and I4-15b (values).
- 2026-12-29 (round 4): the review found 7 problems. The fixes:
  - Decision 13 now recommends the one-transaction restore. It conforms to AC-28 rule 5, AT-106, ARCHITECTURE.md 5.3 and DEC-29.4. The two-step restore is option B, with its three conflicts.
  - The wait bounds are corrected: 4 attempts, `BULK_TIMEOUTS` of 30 seconds, and `statement_timeout` for one statement only.
  - DEC-37.15 and R-038 are the basis of the I4-17 measurement and its review trigger.
  - The 01 section 6.5 and CF-05 citations now match their text. Decision 14 asks about the RAG route under CF-05.
  - Decision 8 A expands the grouped event into `task.left_board` frames, as ARCHITECTURE.md 6.3 (DEC-29.1) requires.
  - Decision 11 held the access-change `Timeouts` and the 200 ms and 3 s targets. Round 6 moved them to Decisions 15 and 16.
  - AT-38 maps to I4-12b too. AT-87, note 12 and AT-108.33 have a stated reason.
- 2026-12-29 (round 5): the review found 5 nits. The fixes:
  - Earlier decision-log bullets that round 4 retracted now carry a "Superseded by round 4" note.
  - Section f lists each task-only gate of main and how it opens. `show_on_cards` stays refused for project and risk/issue fields (CF-06).
  - Section d gives the `access.changed` payload of each Increment 4 kind. The owner transfer adds `from_user_id` and `to_user_id`.
  - An access-change write behind a long shared holder gets a retryable `503`. The failure table and Decision 11 state it, and Decision 11 B dropped the lock timeout. Round 6 moved this to Decision 15 B.
- 2026-12-29 (round 6): the review found 7 nits. The fixes:
  - Section f lists the read-side role gates `_listed()`, `_field_read()` and `_people_read()`. Decision 17 asks how a viewer sees a project custom field on a risk/issue.
  - Section d names the `Actor` before-state fields and the selector changes that the undo branches need. I4-09 splits into I4-09a and I4-09b.
  - Decision 13 labels ARCHITECTURE.md 5.3 as P and AC-28 rule 5, AT-106 and DEC-29.4 as C.
  - Decision 11 splits into Decision 11 (P text and content limits), Decision 15 (`Timeouts`) and Decision 16 (measurement targets).
  - Section d gives `422 invalid_reference` for a grant to a suspended or missing user and `422 owner_unchanged` for a transfer to the current owner.
  - The 01 section 6.4 archive row is P with a C sentence for D-06 (DEC-37.3).
- 2026-12-29 (round 7): the review found 1 blocker and 4 nits. The fixes:
  - Each AT-106 pair states its result in both orders. Rejection applies only where the revocation removes the writer's authority. A grant removal proves the order only, and DEC-50.6 pairs it with the grantee task edit.
  - Section f lists the "Contributors only" purge changes for project and risk/issue fields. I4-16 splits into I4-16a (purge) and I4-16b (screens).
  - A role downgrade of an owner or administrator purges the RAG history and the grant list from an open project page (I4-10).
  - `changed_keys` stays in the outbox row. No client frame holds a field key.
  - AT-57 bullet 1 is an Increment 5 case.
