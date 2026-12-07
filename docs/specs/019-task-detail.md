# Add the task detail page, task edit, assignees and the task activity display

**Spec file:** `docs/specs/019-task-detail.md`  
**Spec slug:** task-detail  
**Status:** In Progress  
**Owner:** DTidey  
**Date:** 2026-12-07

## Problem statement
- Problem:
  - Packets 012, 013 and 017 built project and task create, the project board, the move and the board order.
  - There is no task detail page (KX-07), no task edit, no assignee and no screen or route that reads task activity.
  - 06-delivery-and-acceptance, section 2.3, Increment 2 row (C) says: "Include assignment notifications and activity for the task actions delivered in this increment."
- Decision: David (product owner) chose this scope on 2026-12-06 as an Increment 2 part. GATE-I2 passed (DEC-37).
- Goal:
  - A task has a stable page address. The page shows the KX-07 items in the KX-07 order.
  - A Contributor or administrator who can read the task edits the title, the description and the responsible team, with explicit Save and Cancel.
  - The same actor adds and removes assignees. Each newly added assignee gets one notification record.
  - The page shows the task activity that the reader is allowed to see.
  - Board cards show the assignees, or "Unassigned".
- Affected area:
  - Alembic revision `0006`: the `task_assignment` and `notification` tables, the new activity actions and the runtime grants
  - `pm.modules.tasks`: the task detail read, the general task update, the assignee writes and the card assignees
  - `pm.modules.activity`: the new event codes and the activity read route
  - `pm.modules.notifications` (new): the notification table and its write
  - `pm.policy`: the actions `task.update`, `task.assign` and `task.unassign`, and the assignee eligibility selector
  - `web/src`: the task page, the task address and the card assignees and title link
  - `e2e/tests`: the walk-through opens the task page
  - the tests, `README.md`, `CHANGELOG.md` and `log/changelog-2026-12-07.md`.
- Expected outcome: a Contributor opens a card, edits the title, adds an assignee and sees the edit and the assignment in the activity list. The board card then shows the assignee.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| David's decision 2026-12-06 (packet 019 scope, Increment 2) | Decision of the product owner | This spec | Build the task detail page, task edit, assignees and the activity display |
| 06, section 2.3, Increment 2 row | C | 06-delivery-and-acceptance.md | Part: task detail, assignment notification records and activity for the task actions of this increment. Refer to "Notifications: what this packet writes" |
| KX-07 | C | 01-work-management.md, section 9.2 | Stable task address. Items in the KX-07 order. Explicit Save and Cancel. Pending, saved, denied and conflict states. Unsaved text stays. Return to the board keeps the sort. Refer to "Follow-ups" for the RT-03 notice |
| KX-02 | C | 01-work-management.md, section 9.1 | Part: the card shows all assignees in a compact list, or "Unassigned". Multiple assignees never duplicate a card. The title opens the task |
| TK-03, TK-03.P | C | 01-work-management.md, section 3 | Zero or more equal assignees. Each new assignee is an enabled Contributor or administrator with task access. A project task needs no team membership. An operational task uses the AC-17 team rule |
| Task data table, Assignees row | C / P | 01-work-management.md, section 3 | C: zero or more assignees. P: duplicate assignments prevented. The unique pair builds the P part, because ARCHITECTURE.md 5.1 gives the unique pair |
| Section 5.1 integrity rules | C / P | 01-work-management.md | C: new assignments satisfy current eligibility. C: multiple assignees do not multiply tasks or counts. C: a team change keeps the stored assignments |
| ACT-01 | C | 01-work-management.md, section 10.1 | Events for edits, team changes and assignee changes. Title and description edits are edit events without old text. Current task readers read the activity. Old team labels are redacted when the reader cannot read the team |
| NT-01 | C | 01-work-management.md, section 10 | Part: each newly added eligible assignee gets an assignment notification record. The actor gets none. The inbox and the workflow-change notification wait. Refer to "Follow-ups" |
| NT-02 | C | 01-work-management.md, section 10 | Part: the server writes the record in the same transaction as the assignment. Unique recipient and event pair. Recipient, task and event identifiers, created time and read time. The record copies no label |
| D-05 | C | 01-work-management.md, section 4.1 | Optimistic check of the detail revision on every detail edit. A stale edit gets `409` with the current state. Unrelated moves do not conflict |
| KX-04 | C | 01-work-management.md, section 9.1 | Edits and assignee changes never change a position. A task that enters a team board after a team change goes to the bottom of its column there |
| KX-08 | C | 01-work-management.md, section 9.2 | Unchanged. The move does not change. A detail edit does not change the workflow revision |
| LIF-01, LIF-02, LIF-03 | C | 01-work-management.md, section 11.1 | "Edit task details, assignees, responsible team": allowed only for an open task. Denied for Closed, Archived project and Archived task |
| AC-08 | C | 03-access-control.md, section 2 | Any Contributor or administrator who can view the task edits it, whatever the assignment or team |
| AC-15 | C | 03-access-control.md, section 2 | Part: the general update has no project field and refuses one. No route of this packet changes a project link. A separate packet builds it (David's decision 2026-12-07) |
| AC-17 | C (DEC-01) | 03-access-control.md, section 2 | Re-teaming operational work needs membership of the destination team or the administrator role. New operational assignees are enabled members of the responsible team |
| AC-02 | C | 03-access-control.md, section 2 | A Portfolio viewer gets `404` on every task route, the same as a missing task |
| AC-04 | C | 03-access-control.md, section 2 | Assignment never gives access. Each request uses the current role, suspension, grant and membership state |
| AC-22 | C | 03-access-control.md, section 2 | Task readers read safe current-scope activity. Prior team labels are not shown to a reader who cannot read that team now |
| AC-28 | C | 03-access-control.md, section 2.8 | Every write checks authority inside its transaction, ordered against access changes |
| CON-01 | C | ARCHITECTURE.md 5.4 | `detail_revision` as the `ETag`. `If-Match` on the detail edit. A team change also adds 1 to `scope_revision`. The move is unchanged |
| POL-01, POL-02 | C | ARCHITECTURE.md 4.5 | Every read uses `visible_tasks()`. Every write runs in `run_protected_write()` and calls `authorize()` with the fresh actor. Deny by default |
| DEC-29.4 | C | 07-decision-register.md, ARCHITECTURE.md 4.5 | The lock order: `disclosure_revision`, the project row, the board columns, the task row, then other rows |
| DEC-37.9 | C | 07-decision-register.md | Each new write is in the protected-write inventory test |
| DEC-29.5 | C | 07-decision-register.md | `Cache-Control: no-store` on every new response. The page address and the history state hold IDs and sort keys only |
| DEC-19 | C | 07-decision-register.md | The new routes are in OpenAPI under `/api/v1` |
| AT-05 | C | 06-delivery-and-acceptance.md, section 5.3 | One responsible team and multiple equal assignees, without a lead |
| AT-07 | C | 06-delivery-and-acceptance.md, section 5.3 | An unassigned Contributor of another team edits a visible task. Viewers cannot write |
| AT-11 | C | 06-delivery-and-acceptance.md, section 5.3 | Part: a task with three assignees is one card, and the project counts count it once |
| AT-28 | C | 06-delivery-and-acceptance.md, section 5.5 | Two editors of the same revision: the second save gets `409` with the reload message. Nothing partial commits |
| AT-38, AT-41 | C | 03-access-control.md, section 5.1 | Viewer edit, assign and task read attempts are denied, also as direct requests |

This packet does not edit `docs/requirements/`, `docs/ARCHITECTURE.md` or `docs/adr/`. "Follow-ups" lists the document changes.

## Scope
In scope:
- Alembic revision `0006` (down revision `0005`).
- `GET /api/v1/tasks/{task_id}`: the task detail, with the `ETag` header.
- `PATCH /api/v1/tasks/{task_id}`: the general task update of title, description and responsible team, with `If-Match`.
- `GET /api/v1/tasks/{task_id}/assignee-candidates`: the eligible people for a new assignment.
- `POST /api/v1/tasks/{task_id}/assignees` and `DELETE /api/v1/tasks/{task_id}/assignees/{user_id}`.
- `GET /api/v1/tasks/{task_id}/activity`: the task activity, newest first.
- The assignee list on every task card (board, column page, move, reorder).
- One assignment notification record for each newly added assignee who is not the actor.
- Web: the task page at `/tasks/<task_id>`, the card title link and the card assignees.
- The browser smoke test: the walk-through opens the task page, edits the title and adds an assignee.
- Tests for each role and relation, concurrency and at least three adversarial cases.

Out of scope / non-goals. "Follow-ups" names the C rules that each item touches.
- Project-link change (AC-15). David's decision 2026-12-07: a separate packet builds it.
- Task archive and restore (AC-14, D-04, LIF-02). The task page needs no archive action for Save or Cancel. AT-25 to AT-27 are in Increment 4.
- Live updates of every kind: RT-01 to RT-07, the live hub, SSE, WebSocket, AC-27 and the open-editor notice (RT-03). ADR-0008 is Proposed.
- Live notification delivery and its polling fallback (RT-04), the inbox screen and the notification read API (NT-03).
- The workflow-change notification of NT-01. Refer to "Follow-ups".
- Comments and discussion (CO-01, AC-09). The 06 Increment 3 row has "comments".
- Assignees in the Create task form (KX-06). The create route does not change.
- Custom fields (CF-01 to CF-17), filters, search, My tasks, team boards, bulk actions, dashboards and exports.
- Board ordering (packet 017): ranks, reorder, Load more, Sort by and the board request queue do not change.
- Administration code, routes and screens (packet 018).
- Any edit under `docs/requirements/`, `docs/ARCHITECTURE.md` or `docs/adr/`. Changes to `.github/`, Dependabot files or the e2e configuration files.
- Any new dependency, and Python, Node, TypeScript or React version changes.

## Assumptions
- Eligibility of a new assignee (TK-03.P, AC-17, ON-02 definition):
  - an enabled user with the Contributor or administrator role
  - project task: the user can read the project now. The routes are the administrator role, organisation visibility, ownership, a person grant or a team grant through a team that is not retired.
  - operational task: the user is a member of the responsible team, and the team is not retired. An administrator who is not a member is not eligible, because AC-17 says "members of that team".
- A removal needs no eligibility. A writer can remove an ineligible stored assignee.
- An add of an existing assignee changes nothing. The answer is `200` with the task. The server writes no activity and no notification. A removal of a user who is not an assignee also changes nothing (`200`).
- Assignee changes are not replacement detail edits (D-05). They do not use `If-Match` and do not change `detail_revision`. So an open editor does not conflict with an assignee change. They set `updated_at` and `updated_by`, so "Last updated" (KX-11) shows them.
- A title or description edit adds 1 to `detail_revision`. A team change adds 1 to `detail_revision` and to `scope_revision` (CON-01: "a scope revision changed by project/team/archive changes"). A move that read the old scope then gets `409`.
- A team change keeps `project_board_rank`, because the task stays on its project board. It sets `team_board_rank` to the bottom of the task's current workflow column on the new team board. KX-04 says "goes to the bottom of its column on that board". The brief said "its To Do column". The document wins.
- A responsible team change to a retired team gives `422 invalid_reference`, as in task create (packet 012). David's decision 2026-12-07 confirms the rule.
- An edit of a task whose current team is retired is allowed. Only a new team must not be retired.
- One `PATCH` that changes the title and the team writes two events: `task.edited` and `task.team_changed`. A `PATCH` whose values equal the current values changes nothing and writes nothing.
- The event of a notification is the activity row of the assignment. The pair (recipient, activity row) is unique.
- KX-07 states no order for activity. The page shows the newest entry first, as NT-03 does for notifications.
- The custom field section is absent from the page, because no custom field exists. The discussion section is absent, because comments do not exist.
- "Usable position" in the return to the board (KX-07) means the sort in this packet. The scroll position waits. Refer to "Follow-ups".

## Proposed behavior / API

### Public interface
- `pm.modules.tasks`:
  - `models.py`: the `task_assignment` table.
  - `schemas.py`: `UserRef`, `TaskDetail`, `TaskUpdate`, `AssigneeAdd`, `CandidatePage`. `TaskCard` gains `assignees`.
  - `detail.py`: `read_detail()`, `task_detail()` and `assignees_of()`, which adds the assignees to cards.
  - `edit.py`: `update_task()`, the general update.
  - `assignees.py`: `add_assignee()`, `remove_assignee()` and `assignee_candidates()`.
  - `errors.py`: `RevisionConflictError` also carries a `TaskDetail`. New `PreconditionRequiredError`.
  - `router.py`: the new task routes.
- `pm.modules.activity`: the new `ActivityAction` values, `schemas.py`, `reading.py` (`task_activity()`) and `router.py`.
- `pm.modules.notifications` (new): `models.py` (the `notification` table) and `service.py` (`record_assignment_notification()`).
- `pm.policy`:
  - `actions.py`: `Action.TASK_UPDATE`, `Action.TASK_ASSIGN`, `Action.TASK_UNASSIGN` and `TaskUpdateRecord`.
  - `selectors.py`: `eligible_assignees(project_id, team_id)`.
- `pm.common.problems`: `IF_MATCH_REQUIRED` (428).
- `pm.main`: the `428` handler and the new routers.
- `web/src`: `taskApi.ts`, `TaskDetail.tsx`, `TaskEditForm.tsx`, `TaskAssignees.tsx`, `TaskActivity.tsx`, `useTaskPage.ts`, and changes to `route.ts`, `api.ts`, `boardApi.ts`, `BoardColumn.tsx`, `Board.tsx` and `App.tsx`.

### Data model (Alembic revision `0006`)
- `down_revision = "0005"`. `0005_admin_writes` is the newest revision on `main`.
- `task_assignment`:
  - `task_id` (references `task`) and `user_id` (references `user`), together the primary key. This is the unique (task, user) pair. There is no lead flag.
  - `created_at` and `created_by` (references `user`).
  - Index `ix_task_assignment_user` on `user_id`.
- `notification`:
  - `id` (UUIDv7), `recipient_id` (references `user`), `task_id` (references `task`), `activity_id` (references `activity`), `created_at` and `read_at` (nullable).
  - Unique constraint `uq_notification_recipient_event` on (`recipient_id`, `activity_id`).
  - Index `ix_notification_recipient` on (`recipient_id`, `created_at`, `id`) for the inbox of a later packet.
- `ck_activity_action` allows `task.created`, `task.workflow_changed`, `task.edited`, `task.team_changed`, `task.assignee_added` and `task.assignee_removed`.
- Runtime grants (`PM_RUNTIME_DATABASE_ROLE`):
  - `task_assignment`: `SELECT, INSERT, DELETE`. A removal deletes the row, and the activity keeps the history.
  - `notification`: `SELECT, INSERT`.
- Downgrade: it drops `notification` and `task_assignment`. It restores the old `ck_activity_action` as `NOT VALID`. So rows of the new actions stay, and no history is deleted.

### Policy (POL-01, POL-02)

| Action | Record | Rule | Source |
|---|---|---|---|
| `task.update` | `TaskUpdateRecord` (the task record and the destination team or none) | The `task.move` rule. A team change of an operational task also needs membership of the destination team, or the administrator role | AC-08, AC-17, LIF-01 to LIF-03 |
| `task.assign` | `TaskRecord` | The `task.move` rule | AC-08, AC-17, LIF-03 |
| `task.unassign` | `TaskRecord` | The `task.move` rule | AC-08, AC-17, LIF-03 |

- The `task.move` rule: an enabled Contributor or administrator. The task has no own archive flag. A project task needs an open project. An operational task needs membership of its team, or the administrator role.
- `eligible_assignees(project_id, team_id)` returns the users of "Assumptions". It reads the current state, so a suspension or a membership change applies at the next request.

### Lock order (DEC-29.4)
Every write runs in `run_protected_write()` (`disclosure_revision` `FOR SHARE`, then the fresh actor).
- General update:
  1. Read the task with the fresh actor, without a lock. A missing or unreadable task gives `404`.
  2. Lock the project row `FOR SHARE` with `lock_projects()`, for a project task.
  3. For a team change: check the new team with `visible_teams()`. A missing, invisible or retired team gives `422 invalid_reference`. Then take the advisory locks of all four columns of the new team board, in key order. So the lock covers the current column also after a concurrent move.
  4. Lock the task row `FOR NO KEY UPDATE`. A changed project or team since step 1 gives `409` with the current state.
  5. `authorize(fresh, "task.update", record)`. A denial gives `403`.
  6. Compare `If-Match` with the locked `detail_revision`. A stale value gives `409`.
  7. Write the task row and the events.
- Assignee add and remove:
  1. Read the task, then lock the project row `FOR SHARE`.
  2. Lock the task row `FOR NO KEY UPDATE`. It serialises every assignee change of the task.
  3. `authorize(fresh, "task.assign" or "task.unassign", record)`. A denial gives `403`.
  4. Add: check eligibility with `eligible_assignees()`. A missing or ineligible user gives `422 invalid_reference`.
  5. Insert or delete the `task_assignment` row, with `RETURNING`. An add that finds the row, or a removal that finds none, ends here.
  6. Update `updated_at` and `updated_by` on the task. Write the event. For an add, write the notification record when the assignee is not the actor.
- A suspension, a role change, a membership change or a team retirement (packet 018) takes `disclosure_revision` `FOR UPDATE`. So it is ordered with every write of this packet (AC-28).

### Routes
All routes are `interactive` and need a valid session. The CSRF middleware checks `PATCH`, `POST` and `DELETE`. OpenAPI lists every route with its answers.

| Route | Action | Request and answer |
|---|---|---|
| `GET /api/v1/tasks/{task_id}` | read through `visible_tasks()` | `200` with `TaskDetail` and `ETag: "<detail_revision>"` |
| `PATCH /api/v1/tasks/{task_id}` | `task.update` | `If-Match: "<detail_revision>"`. Body `TaskUpdate`. `200` with `TaskDetail` and the new `ETag` |
| `GET /api/v1/tasks/{task_id}/assignee-candidates?limit=&cursor=` | `task.assign` | `200` with `CandidatePage`: `items` (`id`, `name`), `total` and `next_cursor`, ordered by name and ID |
| `POST /api/v1/tasks/{task_id}/assignees` | `task.assign` | Body `{"user_id": "..."}`. `201` with `TaskDetail` for a new assignee, `200` for an existing one |
| `DELETE /api/v1/tasks/{task_id}/assignees/{user_id}` | `task.unassign` | `200` with `TaskDetail` |
| `GET /api/v1/tasks/{task_id}/activity?limit=&cursor=` | read through `visible_tasks()` | `200` with `ActivityPage`: `items`, `total` and `next_cursor`, newest first |

Schemas (requests refuse extra fields):
- `UserRef`: `id` and `name`. `name` is empty for a profile without a name. There is no email.
- `TaskDetail`:
  - `id`, `display_id`, `title`, `description`, `status` and `archived`
  - `project` (`id`, `display_id`, `name`, or null) and `team` (`id`, `name`)
  - `assignees` (`UserRef` items, ordered by name and ID)
  - `detail_revision`, `workflow_revision` and `scope_revision`.
- `TaskCard` (packet 012) gains `assignees` (`UserRef` items, ordered by name and ID).
- `TaskUpdate`: `title` (the packet 012 title rules), `description` (at most 20,000 characters, or null to clear it) and `team_id`. At least one field. A `project_id` field is refused (`422`), as every unknown field is.
- `AssigneeAdd`: `user_id`.
- `ActivityEntry`: `id`, `occurred_at`, `action`, `actor` (`UserRef`) and the fields of its action:

| `action` | Fields |
|---|---|
| `task.created` | `state`, `team` (`TeamLabel`), `project` (`ProjectLabel` or null) |
| `task.workflow_changed` | `from_state`, `to_state` |
| `task.edited` | `fields`: the changed fields, `title` and `description`, never their text |
| `task.team_changed` | `from_team`, `to_team` (`TeamLabel`) |
| `task.assignee_added`, `task.assignee_removed` | `assignee` (`UserRef`) |

- `TeamLabel`: `id` and `name` of a team that the reader can read now (`visible_teams()`). Otherwise both are null (redacted, ACT-01).
- `ProjectLabel`: `id`, `display_id` and `name` of a project that the reader can read now. Otherwise all three are null.

Pagination: `limit` is 1 to 200, default 50. The total and the page come from one `REPEATABLE READ` snapshot. The cursor holds the ID of the last row only, bound to its list. The service reads the sort key of that row in the same snapshot, with the filter of the page query. A cursor that does not decode, belongs to another list or names no row of the list gives `400 invalid_cursor`. For the candidate list, a user outside the eligible set is not a row of the list.

### Answers and problem types
- `401 unauthenticated` without a session. `403 csrf_rejected` without the CSRF token on an unsafe method.
- `404 not_found` for a missing task and for a task that the actor cannot read. This includes every task for a Portfolio viewer. The status, body and headers are the same.
- `403 forbidden` when the action denies: a Closed project, an archived project, an archived task, or an operational team change to a team without the actor.
- `422` for a body that is not valid. `422 invalid_reference` for a new team that is missing, invisible or retired, and for an assignee who is missing or not eligible.
- `428 if_match_required`: `{"type": "if_match_required", "title": "Send If-Match with the detail revision.", "status": 428}` when `If-Match` is missing or is not one strong entity tag of digits.
- `409 revision_conflict` with `current`, the `TaskDetail` as the actor sees it now. Nothing changes.
- `503 write_conflict_retry` after 3 retries.

### Notifications: what this packet writes
- In scope (NT-01, NT-02, the C side effect of the assignment write): one `notification` row for each newly added assignee who is not the actor. The server writes it in the same transaction as the `task_assignment` row and the `task.assignee_added` event. The unique (recipient, event) pair stops a second row.
- The row holds identifiers and times only. No label, title or text is copied (NT-02).
- An add of an existing assignee writes no row. A removal writes no row.
- Out of scope: no route reads notifications, and no screen shows them. Live delivery and the polling fallback (RT-04) need the live infrastructure of ADR-0008 (Proposed). The inbox (NT-03) comes with it.

### Activity
- Every event uses the audience `task_readers`. The read route returns only `task_readers` events of a task that the reader can read now (ACT-01, AC-22).
- Details hold identifiers only:
  - `task.edited`: `{"fields": ["title", "description"]}` (the changed ones).
  - `task.team_changed`: `{"from_team_id": "...", "to_team_id": "..."}`.
  - `task.assignee_added` and `task.assignee_removed`: `{"user_id": "..."}`.
- The read route resolves names at read time. A team or a project that the reader cannot read now shows as null fields.
- No full administrator audit route. ACT-01 and AC-22 restrict it to administrators. No event of this packet holds content that only an administrator can read.

### Web
- The page address of a task is `/tasks/<task_id>`. A reload opens the same page. A non-UUID ID shows "Page not found." and sends nothing.
- On a card, the title is a link to the task page. The link adds a history entry. Its history state holds the project ID and the board sort keys only (DEC-29.5).
- A card shows "Assignees: <names>" in name order, or "Unassigned". An assignee without a name shows as "Unnamed user".
- The task page shows, in this order (KX-07):
  1. the title and the display ID (heading)
  2. the status
  3. the project (name and display ID) or "Operational"
  4. the responsible team
  5. the assignees, with Remove and Add assignee for a writer
  6. the description, or "No description."
  7. the activity, newest first, with "Show more activity" while more exist.
- "Back to board" goes to the project board with the sort that the board had (KX-07, KX-11). An operational task shows "All projects".
- Edit (Contributor and administrator only):
  - "Edit" opens a form with Title, Description and Responsible team. The team select lists the teams that are not retired. Save and Cancel are explicit.
  - Save sends only the changed fields, with `If-Match` and the CSRF token. A form without changes closes without a request.
  - Pending: "Saving." Save, Cancel and every field are disabled until the answer. Saved: "Saved." and the form closes.
  - Denied (`403`): "You cannot edit this task." The form stays open with its text.
  - Conflict (`409`): the page shows the `current` task of the answer at once, also when the reload fails.
  - Conflict message (`409`): "This task changed while you edited it. The current values are shown. Your changes are kept. Save again to replace the current values." The page shows the current state. The form keeps every unsaved value and uses the new revision.
  - `404`: "This task is no longer available." `422` field errors show at their fields. `422 invalid_reference`: "The team is not available."
- Assignees (Contributor and administrator only):
  - "Remove <name>" for each assignee.
  - "Add assignee": a select of the eligible people who are not assignees, and an Add button. The page loads every page of candidates.
  - Messages: "<name> added.", "<name> removed.", and for failures "You cannot change the assignees of this task.", "This person cannot be assigned." and "The change failed.".
- After a successful write, the page reloads the task and the activity from the server. Nothing changes before the server answers.
- One write at a time: while a write runs, Edit, Save, Add and Remove are disabled.
- Window focus reloads the task and the activity without the marker. It does not change an open form.
- A failed reload keeps the loaded task and the open editor with every unsaved value. The page shows "The task did not reload. Your unsaved text is kept. Try again later." next to the editor.
- The candidate list reloads when the responsible team or the project of the task changes.
- Request rule (packet 017 note): the page sends no request and applies no answer after the user leaves it. The rule covers the task, the activity, each candidate page, the team list of the editor and every write. A late `401` still ends the session.
- A Portfolio viewer gets the server `404` on a task address: "This task was not found.". Viewers get no title link on the board, because they get no board.
- The page shows no project-link control, because no project-link operation exists (KX-07: only to an actor who can perform it).

### Examples
```text
GET   /api/v1/tasks/<T-12>                                   -> 200 ETag: "1" {"display_id": "T-12", "assignees": [], ...}
PATCH /api/v1/tasks/<T-12> If-Match: "1" {"title": "New"}    -> 200 ETag: "2" {"title": "New", "detail_revision": 2, ...}
PATCH /api/v1/tasks/<T-12> If-Match: "1" {"title": "Other"}  -> 409 {"type": "revision_conflict", ..., "current": {"title": "New", ...}}
PATCH /api/v1/tasks/<T-12> {"title": "New"}                  -> 428 {"type": "if_match_required", ...}
PATCH /api/v1/tasks/<T-12> If-Match: "2" {"project_id": "..."} -> 422
POST  /api/v1/tasks/<T-12>/assignees {"user_id": "<Ada>"}    -> 201 {"assignees": [{"id": "...", "name": "Ada"}], ...}
POST  /api/v1/tasks/<T-12>/assignees {"user_id": "<Ada>"}    -> 200 (no change, no notification)
GET   /api/v1/tasks/<T-12>/activity                          -> 200 {"items": [{"action": "task.assignee_added", ...}, ...], "total": 3, "next_cursor": null}
GET   /api/v1/tasks/<T-12>                     (Portfolio viewer) -> 404 {"type": "not_found", ...}
```

## Acceptance criteria
- AC1: Alembic revision `0006` (down revision `0005`) adds `task_assignment` and `notification` with their keys, unique constraints and indexes, and the new `ck_activity_action` values. It grants the runtime role exactly the listed privileges. `upgrade head` and `downgrade base` pass, also with rows of the new actions. `compare_metadata` finds no difference. `README.md` lists the grants.
- AC2: `GET /api/v1/tasks/{task_id}` gives a reader the `TaskDetail` with exactly the listed keys and `ETag: "<detail_revision>"`. A Portfolio viewer, a missing task and an unreadable task get the same `404` status, body and headers.
- AC3: `PATCH /api/v1/tasks/{task_id}` changes the title, the description or both. It adds 1 to `detail_revision`, keeps `workflow_revision`, `scope_revision` and both ranks, and writes one `task.edited` event with the changed field names and no text. Values equal to the current ones change nothing and write nothing.
- AC4: A `PATCH` with `team_id` changes the responsible team. It adds 1 to `detail_revision` and `scope_revision` and keeps the project board rank. The card goes to the bottom of its current column on the new team board. It writes one `task.team_changed` event with both team IDs. A missing, invisible or retired team gives `422 invalid_reference`. An operational team change to a team without the actor gives `403` (administrators pass).
- AC5: A `PATCH` without `If-Match`, or with a malformed value, gives `428 if_match_required`. A stale `If-Match` gives `409 revision_conflict` with the current `TaskDetail`, and nothing changes. A body with `project_id`, an empty body or a blank title gives `422`, and nothing changes.
- AC6: Of two edits with the same `If-Match`, exactly one succeeds and the other gets `409`. A concurrent edit and a move of the same task both succeed. The move changes only the workflow revision, and the edit changes only the detail revision. A move with a scope revision from before a team change gets `409`.
- AC7: `POST /api/v1/tasks/{task_id}/assignees` adds an eligible user with `201`, writes one `task.assignee_added` event and one notification record for the assignee. A self-assignment writes no notification. A second add of the same user gives `200` and writes nothing. Two concurrent adds of the same user give one row, one event and one notification.
- AC8: Eligibility: a suspended user, a Portfolio viewer, a missing user and a user who cannot read the project give `422 invalid_reference`. A project task accepts a Contributor who is not in the responsible team. An operational task accepts only an enabled member of the team.
- AC9: `DELETE /api/v1/tasks/{task_id}/assignees/{user_id}` removes the assignee with `200` and writes one `task.assignee_removed` event and no notification. A user who is not an assignee gives `200` and writes nothing.
- AC10: `GET /api/v1/tasks/{task_id}/assignee-candidates` lists exactly the eligible users with `id` and `name`, ordered by name and ID, with `total` and a working cursor. It holds no email.
- AC11: Who can write: an administrator, the project owner and a Contributor with access to the project edit, assign and unassign. So does a Contributor of another team. A Contributor without access to a restricted project gets `404`. A Contributor who is not in the responsible team of an operational task gets `404`. A Portfolio viewer gets the same `404` as a missing task. A Closed project, an archived project and an archived task give `403`. No session gives `401`, and no CSRF token gives `403`.
- AC12: `GET /api/v1/tasks/{task_id}/activity` lists the events of the task newest first with exactly the listed keys. It has `total` and a working cursor. Team labels that the reader cannot read now are null. No entry holds a title or a description. A viewer and an unreadable task get `404`.
- AC13: Every task card (board, column page, move, reorder) has `assignees` in name order. A task with three assignees is one card and counts once. A card without an assignee has an empty list. No response holds a rank.
- AC14: Each change and its events and notification commit together. A failure after the writes keeps none of them. A rejected write (`403`, `404`, `409`, `422`, `428`) writes no event and no notification.
- AC15: Every new route is in OpenAPI under `/api/v1`, interactive, and in the route inventories. Every new unsafe route is in the protected-write inventory test and runs `run_protected_write()`.
- AC16: Web: `/tasks/<uuid>` opens the task page, also on a page load. The page shows the KX-07 items in the KX-07 order. A card title opens the task with `pushState`. "Back to board" returns to the board with its sort. A non-UUID task path shows "Page not found." and sends nothing.
- AC17: Web: Edit, Save and Cancel work by keyboard and click. Save sends only the changed fields with `If-Match` and the CSRF token. The page shows the pending, saved, denied and conflict states. On a `409` the page shows the current state and keeps every unsaved value.
- AC18: Web: Add assignee and Remove send the right requests with the CSRF token, then reload the task and the activity. The candidate list leaves out current assignees. The cards show the assignees or "Unassigned". A Portfolio viewer sees no edit or assignee control.
- AC19: Web: the page sends no request and applies no answer after it closes. A late `401` still ends the session. All user text renders as text.
- AC20: `README.md` lists the new routes and grants. `CHANGELOG.md` and `log/changelog-2026-12-07.md` record the packet. The browser smoke test opens the task page, edits it and adds an assignee, and `make e2e-dev` passes.

## Security considerations
- Auth/authz impact:
  - Three new protected writes. Each runs in `run_protected_write()` and calls `authorize()` with the fresh actor in its transaction (POL-02, AC-28).
  - `authorize()` still denies by default. Each new action has its own rule entry.
  - Reads use `visible_tasks()`. A viewer, a missing task and an unreadable task get the same `404`.
  - The general update has no project field, so it cannot change a project link (AC-15, "every write path").
  - Assignment never gives access (AC-04). An assignee who loses access does not see the task.
- Input handling or injection risk:
  - Schemas refuse extra fields. A caller cannot set a revision, a rank, a project or a notification.
  - Title and description use `StorableText` and the packet 012 limits. All SQL uses bound parameters.
  - `If-Match` must match one strong entity tag of at most 18 digits. Anything else gives `428`.
  - Cursors hold a row ID only, bound to their list. A forged cursor can only move the start of a list that the reader can read in full.
- Secrets or credential handling: no new secret. The CSRF token comes from `/api/v1/me` as before.
- Data exposure or privacy impact:
  - Activity holds identifiers only, never titles or descriptions (ACT-01). Team and project labels are resolved at read time, and hidden ones are null.
  - The candidate list holds names only, never email (CF-16 practice). It lists people who can read the task, which a task reader can already infer.
  - Notification records hold identifiers and times only. No route reads them.
  - The `409` body holds only the task that the actor can read.
- File system access impact: none.
- Network or external service impact: none.
- Dependency or supply-chain impact: none. No new package.
- Security notes for reviewers/testers:
  - Check that each write takes its locks in the DEC-29.4 order and checks authority after the task row lock.
  - Check that the runtime role has `DELETE` only on `task_assignment` among the new tables, and only `SELECT, INSERT` on `notification`.
  - Check that the web page never decides access. The server answers decide.

## Edge cases
- A task with no assignee, one assignee and three assignees.
- An assignee without a name.
- A self-assignment (no notification).
- A re-add of a removed assignee (a new event and a new notification).
- A team change to the current team (no change).
- A team change of a Done task: the card goes to the bottom of Done on the new team board.
- A `PATCH` with `description: null` on a task without a description (no change).
- An `If-Match` of `W/"1"`, `"abc"`, `*` and two tags.
- An edit of a task whose team is retired.
- A task in a Completed project, an archived project and an archived task.
- A suspended assignee: listed on the card, not eligible for a new add, removable.
- An activity entry whose old team is retired, read by a Contributor.

## Test guidance
- AC1 -> `api/tests/test_task_detail_migration.py`, `api/tests/test_migration_metadata.py`, `tests/test_workflow_docs.py::test_readme_grants_match_migrations`
- AC2 -> `api/tests/test_task_detail_api.py`
- AC3 -> `api/tests/test_task_edit_api.py`
- AC4 -> `api/tests/test_task_edit_api.py` (the team tests)
- AC5 -> `api/tests/test_task_edit_api.py` (the precondition and body tests)
- AC6 -> `api/tests/test_task_edit_concurrency.py`
- AC7 -> `api/tests/test_task_assignees_api.py`, `api/tests/test_task_edit_concurrency.py`
- AC8 -> `api/tests/test_task_assignees_api.py` (the eligibility tests)
- AC9 -> `api/tests/test_task_assignees_api.py` (the removal tests)
- AC10 -> `api/tests/test_task_assignees_api.py` (the candidate tests)
- AC11 -> `api/tests/test_task_edit_denials.py`, `api/tests/test_task_authorize.py`
- AC12 -> `api/tests/test_task_activity_api.py`
- AC13 -> `api/tests/test_task_assignees_api.py` (the card tests), `api/tests/test_demo_slice.py`
- AC14 -> `api/tests/test_task_edit_api.py`, `api/tests/test_task_assignees_api.py` (the atomic tests)
- AC15 -> `api/tests/test_route_protection.py`, `api/tests/test_viewer_team_exposure.py`, `api/tests/test_write_inventory.py`, `api/tests/test_task_detail_api.py` (OpenAPI)
- AC16 -> `web/src/route.test.ts`, `web/src/TaskDetail.test.tsx`, `web/src/Board.test.tsx`
- AC17 -> `web/src/TaskDetail.test.tsx` (the edit tests)
- AC18 -> `web/src/TaskDetail.test.tsx` (the assignee tests), `web/src/Board.test.tsx`
- AC19 -> `web/src/TaskDetail.test.tsx` (the close and 401 tests), `tests/test_web_config.py::test_web_source_renders_text_only`
- AC20 -> `tests/test_workflow_docs.py`, `make e2e-dev`

## Follow-ups
C rules that this packet touches but does not complete:
- AC-15 and AT-17, AT-18 (C): the project-link change with the DEC-37.8 preview and CF-17. A separate packet builds it (David's decision 2026-12-07).
- Packet 018 Follow-up: a task move does not check whether the team is retired. Today `task.move` and `task.reorder` move a task of a retired team, also out of Done. The new actions of this packet behave the same. David's decision 2026-12-07 keeps this behaviour here. We recommend `403` for a move out of Done of a task of a retired team, decided with BK-02 or later.
- RT-03 and KX-07 (C): "Show changes by other users under RT-03", the "Changed by <name>" notice. It needs the live hub (ADR-0008, Proposed). AT-63 waits.
- RT-01 (C): the task detail page live within about 1 second. It needs the live hub.
- RT-04 and NT-03 (C): live notification delivery, the polling fallback, the inbox, the unread count and Mark read. The notification rows exist. AT-64 waits.
- NT-01 (C): the workflow-change notification to current assignees and the comment notification. David's decision 2026-12-07: Increment 3 work.
- CO-01, AC-09 (C): comments and the discussion section of the task page (Increment 3). AT-08 and AT-29 wait.
- CF-01 to CF-17 (C): the custom field section of the task page (Increment 3).
- KX-06 (C): optional multiple assignees in the Create task form.
- KX-07 (C): "usable position" in the return to the board: the scroll position and the loaded pages. It also needs the applied filters (KX-03) when filters exist.
- KX-07 (C): a desktop side panel is optional. This packet uses a full page.
- AC-14, D-04 (C): task archive and restore (Increment 4). AT-25 to AT-27 wait.
- MY-01 (C): My tasks reads `task_assignment` (Increment 2, a later packet).
- KB-02, AT-10 (C): the team board shows a re-teamed task. The rank is ready, and team boards come in Increment 3.
- ON-02, ON-03 (P parts): flags for ineligible stored assignees.
- AC-22 (C): the administrator full audit route for task activity.

Document changes for a separate docs packet. This packet must not edit these documents:
- 07-decision-register: record David's decision 2026-12-06 (packet 019 scope).
- ARCHITECTURE.md 4.5, action names: add `task.update`, `task.assign` and `task.unassign`, and the selector `eligible_assignees()`.
- ARCHITECTURE.md 4.5, runtime privileges: record the revision `0006` grants. `DELETE` on `task_assignment` is an exception to "No grant includes `DELETE`".
- ARCHITECTURE.md 5.1: record the `task_assignment` and `notification` columns and constraints, and the new activity event codes.
- ARCHITECTURE.md 10.2: record the new routes, `ETag` and `If-Match` on the task, and the problem type `if_match_required` (428).
- 01-work-management, section 9.2: record that the task page shows activity newest first.

## Decision log
- 2026-12-07: project-link change is not built. The Increment 2 row does not name it, and the C preview rule of DEC-37.8 has no design.
- 2026-12-07 (review round 1, David's decision PM-6 A): project-link change (AC-15) is not in this packet. A separate packet builds it.
- 2026-12-07 (review round 1, David's decision PM-6 A): the retired-team check on a task move is not decided here. Today's behaviour stays, without a check. "Follow-ups" holds the recommendation.
- 2026-12-07 (review round 1, David's decision PM-6 A): status-change notifications (NT-01) are Increment 3 work. This packet writes assignment notifications only.
- 2026-12-07 (review round 1, David's decision PM-6 A): a team change puts the card at the bottom of its current column. KX-04 says "its column", not To Do.
- 2026-12-07 (review round 1, Codex): a failed reload keeps the loaded task and the open editor with its unsaved text. The page shows the error next to the editor. A 404 or a 401 still replaces the page.
- 2026-12-07 (review round 2, Codex): the edit fields are disabled while a save waits for its answer. The form then cannot drop text that the user typed after Save.
- 2026-12-07 (review round 2, Codex): a task in a write answer shows at once. This covers a saved task and the `current` task of a 409. So the conflict message is true also when the reload fails.
- 2026-12-07 (review round 2, Codex): a write answers null when the page closed during its reload, so its caller changes nothing.
- 2026-12-07 (review round 1, Codex): every request of the task page goes through one guard. This covers the task, the activity, each candidate page, the editor team list and every write. A late 401 still ends the session.
- 2026-12-07 (review round 1, Codex): the candidate list reloads when the responsible team or the project changes. The old list goes at once, and an older answer changes nothing.
- 2026-12-07 (review round 1, Codex): the candidate cursor anchor must be in the eligible set of the page. A cursor that names any other user gives `400 invalid_cursor`.
- 2026-12-07: assignee changes do not use `If-Match` and do not change `detail_revision`. They are additions and removals, not replacement edits (D-05). An open editor therefore does not conflict with them.
- 2026-12-07: add and remove are idempotent. A repeated add gives `200` and writes nothing. So a double click and two concurrent adds give one row, one event and one notification.
- 2026-12-07: the task row lock serialises assignee changes of one task. The `INSERT ... ON CONFLICT DO NOTHING RETURNING` is a second guard.
- 2026-12-07: a team change locks all four columns of the new team board. A concurrent move can change the column between the first read and the task row lock. The move holds the column locks of its source and destination, so the order stays DEC-29.4.
- 2026-12-07: a team change puts the card at the bottom of its current column, not of To Do. KX-04 says "the bottom of its column on that board".
- 2026-12-07: a missing or malformed `If-Match` gives `428`, not `409`. A client without the header did not read a revision, so a conflict body is not the right answer.
- 2026-12-07: the notification event is the activity row. NT-02 asks for a unique recipient and event pair, and the activity row is the one record of the business event.
- 2026-12-07: activity is newest first. KX-07 gives no order, and NT-03 pages notifications newest first.
- 2026-12-07: an operational assignee must be a member of the team, also an administrator. AC-17 says "enabled eligible members of that team".
- 2026-12-07: the downgrade restores the old activity check as `NOT VALID`. Rows of the new actions stay, so a downgrade deletes no history.
- 2026-12-07: the task page has its own request guard, like the board queue of packet 017. Writes run one at a time. The page sends nothing and applies nothing after it closes, and a late `401` still reaches the app shell.
