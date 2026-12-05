# Add the demo slice API: create projects and tasks, read the board, move tasks

**Spec file:** `docs/specs/012-demo-write-api.md`  
**Spec slug:** demo-write-api  
**Status:** Done  
**Owner:** DTidey  
**Date:** 2026-12-05

## Problem statement
- Problem: packets 008 and 009 built the access model and the read API for projects and teams. There is no task table, no board and no write endpoint. Nobody can show the first usable slice of 06-delivery-and-acceptance, section 2.4.
- Decision: David (product owner) decided on 2026-12-05 to build the "demo slice" before GATE-I2 passes. The decision is for an internal demo on about 2026-12-11. A parallel docs packet records it as DEC-36. This spec cites "David's decision 2026-12-05 (to be recorded as DEC-36)".
- Revision of the decision, also on 2026-12-05: the slice records task activity. The spec cites it as "David's decision 2026-12-05 (DEC-36, revised: the slice records ACT-01 events, activity display and read API excluded)".
- Goal: the API and the data for the slice without its live part:
  1. create a project
  2. create a task with a responsible team
  3. show the project board
  4. change the task status
  5. reload and see the change.
- The server does every authorisation check from the start. Packet 013 adds the web screens later.
- GATE-I2 still applies to the rest of Increment 2.
- Affected area:
  - Alembic revision `0004`: new project columns, the `task` table, the task display-number sequence and the runtime grants
  - `pm.policy`: the task selectors, two task actions and a split of the write helper
  - `pm.modules.projects`: the create route and the task counts. New modules `pm.modules.tasks` and `pm.modules.boards`
  - `pm.operator`: a demo fixture for `dev-seed`
  - `pyproject.toml` and `uv.lock` (one new pinned dependency), the tests, `README.md`, `CHANGELOG.md` and `log/changelog-2026-12-05.md`.
- Expected outcome: a Contributor creates a project and a task. The task shows in To Do on the board. The Contributor moves it, then reads the board again in a new request and sees the saved state.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| David's decision 2026-12-05 (to be recorded as DEC-36) | To record | 07-decision-register.md (parallel docs packet) | Build the demo slice API before GATE-I2 passes. The slice obeys every C rule that applies to it |
| David's decision 2026-12-05 (DEC-36, revised: the slice records ACT-01 events, activity display and read API excluded) | To record | 07-decision-register.md (parallel docs packet) | The slice writes the task activity of create and move. No route reads it |
| ACT-01 | C | 01-work-management.md, section 10.1 | Part: one event for each task creation and each workflow change, with actor, server time, action and safe before/after identifiers. It commits atomically with the task change. Assignee, team, project-link and archive events wait, because the slice has no such operations. Reading activity waits |
| 06 section 2.4 | C | 06-delivery-and-acceptance.md | The first usable slice without its live part (DEC-17 sentence). Refer to "Follow-ups" |
| PR-01 | C | 01-work-management.md, section 2 | A new project appears in the combined list of each user who can see it |
| PR-02 | C / P | 01-work-management.md, section 2 | C: nonblank name, optional description and the creator as owner. Optional date-only start and target dates, with the target not before the start. Priority Low, Medium or High, default Medium. Status Planned at creation. Visibility organisation by default, or restricted. RAG and custom fields wait. Refer to "Follow-ups" |
| PR-03 | C | 01-work-management.md, section 2 | The project list shows the task counts for To Do, In Progress, Blocked and Done |
| TK-01 | C | 01-work-management.md, section 3 | Part: project tasks and operational tasks. The project board shows the tasks of the project. Team boards wait |
| TK-02 | C | 01-work-management.md, section 3 | Exactly one responsible team on every task. The column is required |
| Task data table | C | 01-work-management.md, section 3 | Stable ID, display ID `T-` from a sequence (DEC-26), nonblank title and optional description. Responsible team, zero or one project and status To Do at creation. Archive flag, timestamps, actors and revisions. Assignees, comments and custom fields wait |
| KB-01 | C | 01-work-management.md, section 3 | One board per project with the four columns |
| KB-03 | C | 01-work-management.md, section 3 | A Blocked column |
| Section 3.1 | C / P | 01-work-management.md, section 3.1 | C: a move between any two of the four states, also out of Done. P parts are not built |
| SC-04 | C | 01-work-management.md, section 1.1 | The columns To Do, In Progress, Blocked and Done on the board |
| KX-01 | C | 01-work-management.md, section 9.1 | Part: four columns in the fixed order. Column counts come before the limit. Filters, the connection indicator and the scope label wait |
| KX-02 | C | 01-work-management.md, section 9.1 | Part: the card has the display ID, the title and the responsible team. Assignees and custom fields wait |
| KX-04 | C | 01-work-management.md, section 9.1 | Part: at most 50 cards per column at first, with the total count. A new task goes to the bottom of To Do on every board. A move goes to the bottom of the destination column on both boards. Load more and the paging guarantees wait |
| KX-05 | C | 01-work-management.md, section 9.1 | The Done column shows the tasks that entered Done in the last 30 days. It shows the exact UTC cutoff, the recent count and the complete count. A request parameter shows all Done tasks |
| KX-06 | C | 01-work-management.md, section 9.2 | Part (server side): title required, description optional, responsible team required, project or no project, start in To Do. The actor can see the project and create tasks in it. Assignees and the form rules wait |
| KX-07 | C | 01-work-management.md, section 9.2 | Part: a stale write gives a conflict answer with the current state. The task detail page waits |
| KX-08 | C | 01-work-management.md, section 9.2 | Part: the move sends the destination, the expected workflow revision and the expected scope revision. The server checks visibility, authority, archive and lifecycle state and the revisions in the transaction. The move records one activity event |
| D-05 | C | 01-work-management.md, section 4.1 | The narrow move uses CON-01. It rejects a stale move atomically with the current state |
| LIF-01 | C | 01-work-management.md, section 11.1 | A Completed or Cancelled project denies new tasks and status changes |
| LIF-02 | C / P | 01-work-management.md, section 11.1 | C: an archived project or task is read-only for task creation and moves |
| AC-02 | C | 03-access-control.md, section 2 | Part: a Portfolio viewer gets no board, no task record and no business write, also by direct request. A viewer reads the project task counts (D-03.C) |
| AC-04 | C / P | 03-access-control.md, section 2 | C: current suspension, role, grant and membership state at each request and inside each write. An owner needs the Contributor role for owner powers. P (needed by AC-08): project tasks inherit project visibility |
| AC-05 | C | 03-access-control.md, section 2 | Any Contributor or administrator creates a project. The creator is the owner |
| AC-06 | C | 03-access-control.md, section 2 | A Contributor or administrator who can view the project creates a task in it |
| AC-07 | C | 03-access-control.md, section 2 | Contributor or administrator role and one responsible team for an operational task |
| AC-08 | C | 03-access-control.md, section 2 | Part: a Contributor or administrator who can view the task changes its workflow state, whatever the team or assignment. Task edits wait |
| AC-15 | C | 03-access-control.md, section 2 | Part: no endpoint in this packet changes the project link of a task. The create link uses AC-06 |
| AC-17 | C (DEC-01) | 03-access-control.md, section 2 | Operational tasks are visible to the Contributor members of the responsible team and to administrators. Creating one needs membership of that team or the administrator role |
| AC-18 | C (DEC-01) | 03-access-control.md, section 2 | Part: membership of the responsible team never opens a restricted project. Team boards wait |
| AC-19 | C / P | 03-access-control.md, section 2 | C: LIF-01 and LIF-02 apply to task creation and moves. Role permission alone does not bypass them |
| VS-01, VS-02 | C | 03-access-control.md, section 3 | Person and team grants apply to the board and the moves. The viewer boundary holds for direct requests |
| D-02 | C / P | 03-access-control.md, section 3 | C: reads, writes, boards and counts pass through POL-01. Changes apply at the next check |
| D-03.C, D-03.P | C, C / P | 03-access-control.md, section 3 | Viewers see the project task counts without task access. Each task counts once. Invisible projects add nothing |
| POL-01 | C | ARCHITECTURE.md 4.5 | New selectors `visible_tasks()` and `counted_project_tasks()`. Counts come from the selectors before the limit. Unknown actions deny |
| POL-02 | C | ARCHITECTURE.md 4.5 | Writes read the authorised current state, check the action and commit atomically. Negative direct-request tests |
| POL-03 | C | ARCHITECTURE.md 4.5 | Part: no count of records that the actor cannot see |
| CON-01 | C | ARCHITECTURE.md 5.4 | `detail_revision`, `workflow_revision` and `scope_revision` on `task`. The move compares the workflow and scope revisions and the lifecycle state, saves only workflow fields and does not change `detail_revision`. It saves the activity event in the same transaction |
| DEC-29.4 | C | 07-decision-register.md, ARCHITECTURE.md 4.5 | The lock order: `disclosure_revision`, project rows, board column locks, task rows. Retries, then 503 |
| ARCHITECTURE.md 5.3 | C / P | docs/ARCHITECTURE.md | C (DEC-31.4): `project_board_rank` and `team_board_rank` with `COLLATE "C"`, the `(rank, id)` order, one pinned Python fractional-indexing library, one advisory lock per column and server-only ranks. The reorder endpoint and the rank repair wait |
| DEC-26, DEC-27(7) | C | 07-decision-register.md, ARCHITECTURE.md 5.4 | Task display numbers from their own sequence with the `T-` prefix. Projects keep `P-` |
| DEC-29.5 | C | 07-decision-register.md | `Cache-Control: no-store` stays on every new API response |
| DEC-19 | C | 07-decision-register.md, ARCHITECTURE.md 10.2 | The new routes are in OpenAPI under `/api/v1` |
| AT-01 | C | 06-delivery-and-acceptance.md, section 5.3 | A created project is in the list with a board. The creator is the owner. Viewers cannot create projects |
| AT-03 | C | 06-delivery-and-acceptance.md, section 5.3 | The list shows the manual status and the four counts. Moving every task to Done does not change the status |
| AT-06 | C | 06-delivery-and-acceptance.md, section 5.3 | Part: the project board uses the four columns. A card moves into Blocked |
| AT-07 | C | 06-delivery-and-acceptance.md, section 5.3 | Part: a Contributor from another team moves a visible task. Viewers cannot write |
| AT-13 | C | 06-delivery-and-acceptance.md, section 5.3 | A new task starts in To Do with no assignee. A move reopens Done and leaves Blocked to any state |
| AT-28 | C | 06-delivery-and-acceptance.md, section 5.5 | Part: the second of two moves with the same revision is rejected with the current state. Nothing partial commits |
| AT-38 | C | 03-access-control.md, section 5.1 | Part: viewer attempts to create and move are denied, also as direct requests |
| AT-41 | C | 03-access-control.md, section 5.1 | Part: a viewer sees the project task counts without task IDs. The project board is denied. A restricted project without a grant is absent from counts |
| AT-98 | C | 06-delivery-and-acceptance.md, section 5.13 | Part: the `T-` and `P-` display IDs on cards and projects. Search waits |

The parallel docs packet records DEC-36. This packet does not edit `docs/requirements/`, `docs/ARCHITECTURE.md` or `docs/adr/`.

## Scope
In scope:
- Alembic revision `0004`:
  - `project`: the PR-02 columns `description`, `start_date`, `target_date` and `priority`
  - the `task` table and the sequence `task_display_number_seq`
  - the runtime grants for the new writes.
- Four routes:
  - `POST /api/v1/projects`
  - `POST /api/v1/tasks`
  - `GET /api/v1/projects/{project_id}/board`
  - `POST /api/v1/tasks/{task_id}/move`.
- The project list and the project detail gain the PR-02 fields and the task counts.
- The policy: `visible_tasks()`, `counted_project_tasks()`, the actions `task.create` and `task.move`, and a `lock_projects()` step in the write helper.
- Server-only ranks with the pinned library `fractional-indexing`.
- A demo fixture in `dev-seed`: two projects with tasks in all four columns.
- Tests for each role and relation, at least 3 adversarial cases, and the route inventory.
- Documentation: README, CHANGELOG and the log.

Out of scope / non-goals. Each item waits for the named increment. "Follow-ups" names the C rules that each item touches.
- Any edit under `docs/requirements/`, `docs/ARCHITECTURE.md` or `docs/adr/`.
- Live events, the outbox, SSE or WebSocket, notifications, the open-editor notice and job workers (Increment 2, behind GATE-I2).
- Any route or screen that reads task activity (Increment 2, behind GATE-I2).
- Activity events for assignees, archive and restore, project-link changes and edits. The slice has none of these operations.
- Assignees, comments, risks and issues, progress updates, RAG, custom fields, filters, search, My tasks and team boards (Increments 2 to 4).
- The reorder endpoint, drag drop positions, board Sort by, Load more and the column paging guarantees (Increment 2).
- Task and project edit, archive and restore endpoints, grant and owner management, and administration screens (Increments 2 and 4).
- Web screens (packet 013).
- Changes to sign-in, sessions or CSRF. Python, Node or TypeScript version changes.

## Assumptions
- Project tasks inherit the visibility of their project (AC-04, P part). AC-08 (C) needs a rule for "can view the task", and no other rule exists.
- An operational task is visible to administrators and to Contributor members of its responsible team (AC-17). A member of a retired team sees nothing (DEC-32.1). The project board never shows operational tasks.
- A task never has a retired team as its responsible team at creation. 01-work-management, section 5.1 (P) blocks new assignments to a retired team, and the brief asks for it. Existing tasks keep a team that retires later. Their cards still show the team name.
- The create request sets no lifecycle status. Every new project starts as Planned (PR-02, DEC-04). Status changes need the project update endpoint (Increment 4).
- A new restricted project has no grants. Only its owner and administrators see it until grant management exists. Creating it is not an access change, so `disclosure_revision` does not change.
- The 01-work-management section 12.1 limits are P: task title 250, description 20,000 Unicode characters. We apply them as input bounds, because the server must bound every free-text input. The project name keeps its packet 008 limit of 200.
- The board and the counts leave out tasks with their own archive flag set. The effect of an archived project on boards and counts (D-04 and D-06, P) waits for Increment 4. No endpoint sets the task archive flag yet.
- A move to the current status changes nothing and returns the card with the same revisions. It still needs the move authority.
- A move to the current status is a no-op, so it writes no activity event (ACT-01 records changes).
- The activity audience of a task event is "task readers" (ARCHITECTURE.md 5.1). The reader of an entry gets it only when the reader can read the task at read time. The read API that applies this rule comes in Increment 2.
- "30 elapsed days" in KX-05 means 30 times 24 hours before the request time, in UTC.

## Proposed behavior / API
### Public interface
- `pm.modules.tasks`:
  - `enums.py`: `WorkflowState` (`todo`, `in_progress`, `blocked`, `done`) and the prefix `T-`.
  - `models.py`: the `task` table and `task_display_number_seq`.
  - `ranks.py`: the board column locks and the bottom key of a column.
  - `schemas.py`: `TaskCreate`, `TaskMove`, `TaskView`, `TaskCard`.
  - `service.py`: `create_task()` and `move_task()`.
  - `errors.py`: `RevisionConflictError`.
  - `router.py`: `POST /api/v1/tasks` and `POST /api/v1/tasks/{task_id}/move`.
- `pm.modules.boards`: `schemas.py`, `service.py` and `router.py` for `GET /api/v1/projects/{project_id}/board`.
- `pm.modules.projects`: `ProjectCreate`, `TaskCounts`, `create_project()` and the route `POST /api/v1/projects`.
- `pm.policy`:
  - `selectors.visible_tasks(actor)` and `selectors.counted_project_tasks(actor)`
  - `actions`: `Action.TASK_CREATE`, `Action.TASK_MOVE`, the records `TaskCreateRecord` and `TaskRecord`, and `ProjectRecord.lifecycle_status`
  - `write.lock_projects(connection, actor, projects)`: the project step of `protected_write()`, so a write can lock a project that it finds after the actor
  - `errors.InvalidReferenceError`.
- `pm.modules.activity`: `enums.py` (`ActivityAction`, `Audience`), `models.py` (the `activity` table) and `service.py` (`record_task_activity()`).
- `pm.operator.demo_fixture`: the demo projects and tasks, with their activity. `dev-seed` writes them after the access fixture.

### Data model (Alembic revision `0004`)

| Table | Change |
|---|---|
| `project` | New columns: `description` (text, optional, at most 20,000 characters), `start_date` and `target_date` (date, optional), `priority` (`low`, `medium` or `high`, default `medium`). A check keeps `target_date` not before `start_date` when both are set |
| `activity` | `id`, `occurred_at`, `actor_id`, `action`, `audience`, `task_id`, `project_id`, `details`. Append-only |
| `task` | `id`, `display_number`, `title`, `description`, `team_id`, `project_id`, `workflow_state`, `archived`, `detail_revision`, `workflow_revision`, `scope_revision`, `state_entered_at`, `project_board_rank`, `team_board_rank`, `created_at`, `created_by`, `updated_at`, `updated_by` |

`task` rules:
- `display_number`: a unique `bigint` from `task_display_number_seq`. The sequence belongs to the column.
- `title`: not blank, at most 250 characters. `description`: at most 20,000 characters.
- `team_id`: required, refers to `team`. `project_id`: optional, refers to `project`.
- `workflow_state`: `todo` (default), `in_progress`, `blocked` or `done`.
- `archived`: default false. The three revisions start at 1. `state_entered_at` defaults to the insert time.
- `project_board_rank` and `team_board_rank`: `text COLLATE "C"`. `team_board_rank` is required. A check keeps `project_board_rank` null exactly when `project_id` is null.
- Indexes: `(project_id, workflow_state, project_board_rank, id)` and `(team_id, workflow_state, team_board_rank, id)`.
- With `PM_RUNTIME_DATABASE_ROLE` set, the migration grants the runtime role:
  - `task`: `SELECT, INSERT, UPDATE`
  - `project`: `INSERT`, in addition to `SELECT, UPDATE` of revision `0003`
  - `project_display_number_seq` and `task_display_number_seq`: `USAGE`
  - `activity`: `SELECT, INSERT`. No `UPDATE`, so the table stays append-only.
- The runtime role gets no `DELETE`. No business record is deleted (ARCHITECTURE.md 5.4).
`activity` rules (ARCHITECTURE.md 5.1, ACT-01):
- `occurred_at`: the server time of the transaction. `actor_id` refers to `user`.
- `action`: `task.created` or `task.workflow_changed`. `audience`: `task_readers`, `project_readers`, `project_owner_and_administrators` or `administrators_only`. The slice writes `task_readers` only.
- `task_id` refers to `task`. A check requires it for every `task.` action. `project_id` refers to `project` and is null for operational tasks.
- `details` holds safe identifiers only, never titles or descriptions:
  - `task.created`: `team_id`, `project_id` and `state` (`todo`)
  - `task.workflow_changed`: `from_state` and `to_state`.
- Index: `(task_id, occurred_at, id)`.

- The downgrade drops `activity`, `task` and its sequence, drops the new project columns and revokes the new project and sequence grants.

### Policy (POL-01, POL-02)
`visible_tasks(actor)` returns `select(task)` with an outer join to `project`:
- no actor, a disabled actor or a Portfolio viewer: no row (AC-02)
- an administrator: every task
- a Contributor:
  - a project task when the project is visible (`project_visible()`, AC-04)
  - an operational task when its team is in `actor.team_ids` (AC-17). `team_ids` holds no retired team.

`counted_project_tasks(actor)` returns the `project_id` and `workflow_state` of every task that has no own archive flag, in a project that the actor can see. It serves viewers too (D-03.C). It never returns an operational task.

New actions:

| Action | Record | Allowed for | Source |
|---|---|---|---|
| `task.create` | `TaskCreateRecord` (project or none, team) | An enabled Contributor or administrator. The team is not retired. The project is open. For an operational task, an administrator or a member of the team | AC-06, AC-07, AC-17, LIF-01, LIF-02 |
| `task.move` | `TaskRecord` (task, project or none) | An enabled Contributor or administrator. The task is not archived. The project is open. For an operational task, an administrator or a member of the team | AC-08, AC-17, LIF-01, LIF-02 |

"Open project" means not archived, with the status Planned, Active or On Hold (LIF-01, LIF-02). `project.create` and `project.board.read` keep their packet 008 rules.

### Lock order and ranks (DEC-29.4, ARCHITECTURE.md 5.3)
Every write runs in `run_protected_write()`:
1. `disclosure_revision` `FOR SHARE`, then the fresh actor.
2. Project rows in ID order with `lock_projects()` (`FOR SHARE`). A task write depends on the project lifecycle state but does not change the project.
3. Board column locks: `pg_advisory_xact_lock` on a 64-bit key of `(board, scope ID, workflow state)`. The service takes them in key order. A create takes the To Do column of the project board and of the team board. A move takes the source and destination columns on both boards.
4. The task row `FOR NO KEY UPDATE` (a move only).

The bottom key of a column is a key after the largest key of the whole column, read under the column lock. It counts every task of the column, also archived tasks and tasks that the actor cannot see. `fractional_indexing.generate_key_between()` computes it. No response, cursor or error body holds a rank.

### API (DEC-19)
All routes are interactive and use `InteractiveActor`. The CSRF middleware of packet 007 checks every `POST`. New fixed problem bodies:
- `invalid_reference` (422): `{"type": "invalid_reference", "title": "A referenced record is not available.", "status": 422}`
- `revision_conflict` (409): `{"type": "revision_conflict", "title": "The record changed. Reload it and try again.", "status": 409, "current": {...}}`. `current` is the task card that the actor can see now.

`POST /api/v1/projects`:
- Body (`ProjectCreate`, extra fields refused): `name` (required), `description`, `start_date`, `target_date`, `priority` (default `medium`), `visibility` (default `organisation`).
- 201 with `ProjectManagerView` and `Location: /api/v1/projects/{id}`. The caller is the owner, `created_by` and `updated_by`. The status is `planned`.
- 403 `forbidden` for a Portfolio viewer. 422 for a blank name, a target date before the start date, an unknown field or a value out of range.

`POST /api/v1/tasks`:
- Body (`TaskCreate`, extra fields refused): `title` (required), `description`, `team_id` (required), `project_id` (optional).
- 201 with `TaskView`: `id`, `display_id`, `title`, `description`, `team` (`id`, `name`), `project` (`id`, `display_id`, `name`, or null), `status`, `detail_revision`, `workflow_revision`, `scope_revision`.
- Checks in this order:
  1. The fresh actor is not an enabled Contributor or administrator: 403 `forbidden`.
  2. The project does not exist or the actor cannot see it: 422 `invalid_reference`.
  3. The team does not exist, the actor cannot see it, or it is retired: 422 `invalid_reference`.
  4. `task.create` denies: 403 `forbidden`. Examples are a closed or archived project, and an operational task of a team that does not have the actor as a member.
- The new task is in To Do, at the bottom of To Do on the project board and on the team board.
- The same transaction writes one `task.created` event (ACT-01).

`GET /api/v1/projects/{project_id}/board?done=recent|all&limit=`:
- A missing project or a project that the actor cannot see: 404 `not_found`. A visible project with `project.board.read` denied (a viewer): 403 `forbidden`.
- `limit`: 1 to 200, default 50 (KX-04), for each column.
- 200 with `ProjectBoard`:
  - `project`: `id`, `display_id`, `name`
  - `columns`: four objects in the order `todo`, `in_progress`, `blocked`, `done`. Each has `status`, `items` (at most `limit` cards) and `total` (the count before the limit).
  - `done_window`: `scope` (`recent` or `all`), `cutoff` (UTC), `recent_total` and `all_total`.
- A card (`TaskCard`) has exactly `id`, `display_id`, `title`, `team` (`id`, `name`), `status`, `workflow_revision` and `scope_revision`.
- The cards come from `visible_tasks(actor)` for the project, without own archive flag, ordered by `project_board_rank`, then `id`.
- With `done=recent` (default), the Done column holds the tasks with `state_entered_at` at or after the cutoff. Its `total` is `recent_total`. With `done=all`, it holds every Done task. Its `total` is `all_total`.
- The counts and the cards come from one `REPEATABLE READ` read-only snapshot.

`POST /api/v1/tasks/{task_id}/move`:
- Body (`TaskMove`, extra fields refused): `status`, `expected_workflow_revision`, `expected_scope_revision`.
- A missing task, or a task that the actor cannot see: 404 `not_found`. This includes every task for a Portfolio viewer, because viewers cannot read task records (AC-02).
- A revision that differs from the locked row: 409 `revision_conflict` with the current card. Nothing changes.
- `task.move` denies (an archived task, a closed or archived project): 403 `forbidden`.
- Success: 200 with the new `TaskCard`. The move makes these changes:
  - It sets `workflow_state` and adds 1 to `workflow_revision`.
  - It sets `state_entered_at` and `updated_at` to the transaction time, and sets `updated_by`.
  - It puts the card at the bottom of the destination column on both boards.
- `detail_revision` and `scope_revision` do not change.
- The same transaction writes one `task.workflow_changed` event with the before and after state (KX-08, CON-01). A move to the current state writes nothing.
- A rejected create or move (403, 404, 409 or 422) writes no event.

`GET /api/v1/projects` and `GET /api/v1/projects/{project_id}`:
- `ProjectView` gains `description`, `start_date`, `target_date`, `priority` and `task_counts` (`todo`, `in_progress`, `blocked`, `done`).
- The counts come from `counted_project_tasks(actor)` in the same snapshot as the page. The list `total` and the cursor do not change.

### Examples
```text
POST /api/v1/projects {"name": "Launch"}                -> 201 {"id": "...", "display_id": "P-7", "priority": "medium", "lifecycle_status": "planned", "task_counts": {"todo": 0, ...}, "revision": 1, "grants": [], ...}
POST /api/v1/tasks {"title": "Draft", "team_id": "...", "project_id": "..."} -> 201 {"display_id": "T-12", "status": "todo", "workflow_revision": 1, ...}
POST /api/v1/tasks/<id>/move {"status": "blocked", "expected_workflow_revision": 1, "expected_scope_revision": 1} -> 200 {"status": "blocked", "workflow_revision": 2, ...}
POST /api/v1/tasks/<id>/move (same body again)          -> 409 {"type": "revision_conflict", ..., "current": {"status": "blocked", "workflow_revision": 2, ...}}
GET  /api/v1/projects/<id>/board   (Portfolio viewer)   -> 403 {"type": "forbidden", "title": "The action is not allowed.", "status": 403}
```

### Pinned versions (DEC-11)

| Component | Pin | Reason |
|---|---|---|
| fractional-indexing | 0.1.3 | ARCHITECTURE.md 5.3 (C, DEC-31.4): one pinned Python fractional-indexing library computes every rank. Newest release, CC0 licence, one pure Python module |

`uv.lock` also adds setuptools 84.2.1. fractional-indexing 0.1.3 declares it as a dependency.

## Acceptance criteria
- AC1: Alembic revision `0004` adds the project columns, the `task` table, the sequence, the checks and the two board indexes as in "Data model". `upgrade head` and `downgrade base` pass. The runtime role gets exactly the listed privileges. `compare_metadata` finds no difference.
- AC2: `visible_tasks()` returns the tasks of the "Policy" rules for each role and relation. The cases are administrator, owner, organisation project, person grant, team grant and no route. The other cases are operational member, operational non-member, retired team, viewer, suspended actor and missing actor.
- AC3: `authorize()` follows the `task.create` and `task.move` rules. It denies a viewer, a suspended actor, a retired team and an archived task. It denies a Completed, Cancelled or archived project and a non-member on an operational task. A record of the wrong type denies.
- AC4: `POST /api/v1/projects` creates a project for an administrator, an owner and a Contributor with the PR-02 defaults and the caller as owner. A viewer gets 403. A blank name, a target date before the start date, an unknown field such as `owner_id` and a bad priority give 422. The project then appears in the list of each user who can see it.
- AC5: `POST /api/v1/tasks` creates a task in To Do with a `T-` display ID for an administrator, the project owner and a Contributor with access. A viewer gets 403. A missing project and a project that the actor cannot see give the same 422 body. A missing team and a retired team give the same 422 body. A closed or archived project gives 403. An operational task needs membership of the team or the administrator role.
- AC6: `GET /api/v1/projects/{project_id}/board` returns the four columns in the fixed order, each in `(rank, id)` order with its total before the limit. A card has exactly the listed keys. A viewer gets 403. A missing project and an invisible project give the same 404 status, body and headers. A restricted project opens through a person grant and a team grant.
- AC7: The Done column follows KX-05: the 30-day window with the UTC cutoff, `recent_total` and `all_total`. `done=all` shows every Done task.
- AC8: `POST /api/v1/tasks/{task_id}/move` moves a task between any two of the four states, also out of Done. It adds 1 to `workflow_revision`, sets `state_entered_at`, keeps `detail_revision` and `scope_revision`, and puts the card at the bottom of the destination column on both boards.
- AC9: A move with a stale workflow or scope revision gives 409 with the current card, and nothing changes. Of two concurrent moves with the same revision, exactly one succeeds.
- AC10: A move by a viewer gives the same 404 status, body and headers as a move on a missing task. A move on a task that the actor cannot see gives the same answer. An archived task or a closed project gives 403.
- AC11: The reload check: create a project and a task, move the task, then read the board in a new request. The board shows the saved state.
- AC12: No response holds a rank. The tests assert the exact key sets of every new schema and look for the rank values in every response body.
- AC13: The project list and detail show the PR-02 fields and the PR-03 task counts for every role, viewers included. Each task counts once. Archived tasks, operational tasks and tasks of invisible projects add nothing. The list `total` does not change.
- AC14: Every new route is in OpenAPI under `/api/v1` and has one activity class. Without a session, it answers 401. A `POST` without the CSRF token gets 403 `csrf_rejected`. The route inventory test lists every route. A suspended user gets 401.
- AC15: `dev-seed` writes the demo fixture after the access fixture. A rerun changes nothing. The demo board has tasks in all four columns, and one Done task is older than 30 days. Each seeded task row agrees with its seeded history: `created_at`, `updated_at`, `state_entered_at` and `workflow_revision`.
- AC16: `README.md` lists the new routes and the demo data. `CHANGELOG.md` and `log/changelog-2026-12-05.md` record the packet.
- AC17: A create writes exactly one `task.created` event, and each move writes exactly one `task.workflow_changed` event. The event has exactly the listed keys, the actor, the server time of the change and the safe identifiers.
- AC18: A rejected create or move (403, 404, 409 or 422) writes no event. A move to the current state writes no event.
- AC19: The task change and its event commit together. A failure after both writes and before commit keeps neither. A failing event write keeps no task change. Of two concurrent moves with the same revision, the server writes exactly one workflow event.
- AC20: The runtime role can insert and read `activity` rows, but cannot update, delete or truncate them. The demo fixture writes a creation event for each task and a workflow event for each task outside To Do. A rerun writes no event.
- AC21: Every client string that reaches the database refuses the NUL character and unpaired surrogates at validation time. The answer is 422, and no project, task or activity row changes. The 422 body never echoes a client value. A test walks every route and fails for a client string that does not refuse NUL.

## Security considerations
- Auth/authz impact:
  - This packet adds the first business writes. Each write re-reads the actor inside its transaction and checks the action there (POL-02).
  - Viewers get no write and no board. A viewer cannot read task records, so a viewer move gives the same 404 as a missing task.
  - The policy denies by default. Unknown actions and wrong record types deny.
  - The order of the create checks avoids disclosure. The role check comes first. A missing and an invisible project give the same 422 body.
  - The lock order of DEC-29.4 orders each write against access and lifecycle changes.
- Input handling or injection risk:
  - Pydantic schemas refuse extra fields, so a caller cannot set `owner_id`, `display_number`, ranks or revisions.
  - Text inputs have length limits in the schema and in database checks. All SQL uses bound parameters.
  - `pm.common.text.storable_text()` refuses the NUL character and unpaired surrogates in every client string that reaches the database. The cursor key check uses the same function.
  - The 422 handler returns the FastAPI `detail` list with `type`, `loc` and `msg` only. It never echoes the client input, because an unencodable echo ended in a 500.
  - Path and body IDs are UUIDs. The advisory lock keys come from a hash, not from caller text.
- Secrets or credential handling: none.
- Data exposure or privacy impact:
  - Ranks never leave the server. Tests check every response body.
  - The 409 body holds only the card of a task that the actor can see.
  - Viewers get only the four task counts of visible projects (D-03.C).
  - Display numbers come from sequences. The accepted risk AR-01 (DEC-28.4) applies.
  - Activity events hold identifiers only, never titles or descriptions (ACT-01). No route returns them yet.
  - The runtime role cannot change or delete activity, so a compromised API process cannot rewrite history.
- File system access impact: none.
- Network or external service impact: none.
- Dependency or supply-chain impact: fractional-indexing 0.1.3 and setuptools 84.2.1 at run time. Both are pinned in `uv.lock` with hashes. pip-audit and Dependabot cover them.
- Security notes for reviewers/testers:
  - Check that every write uses `run_protected_write()` and calls `authorize()` with the fresh actor.
  - Check that `visible_tasks()` gives viewers nothing and keeps the AC-17 rule for operational tasks.
  - Check that no schema or error body holds a rank.
  - Check that the runtime role gets no `DELETE`.

## Edge cases
- A project with no tasks: four empty columns, counts 0.
- A Done task that entered Done 30 days and 1 second ago, and one that entered 29 days ago.
- A move to the current status.
- A move out of Done, and out of Blocked to To Do.
- A stale workflow revision, and a stale scope revision with a current workflow revision.
- A move on an archived task, and in a Completed or Cancelled project.
- A create in an archived project, and in an On Hold project (open).
- A create with a blank title, a 251-character title, a retired team and a team ID that does not exist.
- An owner who is now a Portfolio viewer: no create, no move.
- A suspended Contributor with a valid session.
- `limit=1` on the board, so `total` is larger than the number of items.

## Test guidance
- AC1 -> `api/tests/test_task_migration.py`, `api/tests/test_database.py::test_alembic_upgrade_and_downgrade`, `api/tests/test_migration_metadata.py`
- AC2 -> `api/tests/test_task_selectors.py`
- AC3 -> `api/tests/test_task_authorize.py`
- AC4 -> `api/tests/test_project_create_api.py`
- AC5 -> `api/tests/test_task_create_api.py`
- AC6 -> `api/tests/test_board_api.py`
- AC7 -> `api/tests/test_board_api.py` (the Done window tests)
- AC8 -> `api/tests/test_task_move_api.py`
- AC9 -> `api/tests/test_task_move_api.py` (the conflict tests)
- AC10 -> `api/tests/test_task_move_api.py` (the denial tests)
- AC11 -> `api/tests/test_demo_slice.py`
- AC12 -> `api/tests/test_demo_slice.py::test_no_rank_in_any_response`, the key-set tests in each API test file
- AC13 -> `api/tests/test_task_counts.py`, `api/tests/test_projects_api.py`
- AC14 -> `api/tests/test_route_protection.py`, `api/tests/test_viewer_team_exposure.py::test_route_inventory`, `api/tests/test_demo_slice.py` (the OpenAPI, 401 and CSRF tests)
- AC15 -> `api/tests/test_operator.py` (the `dev_seed` tests), `api/tests/test_demo_fixture.py`
- AC16 -> `tests/test_workflow_docs.py` (`test_readme_demo_slice`, `test_readme_grants_match_migrations`)
- AC17 -> `api/tests/test_task_activity.py` (`test_create_writes_one_event`, `test_move_writes_one_event`)
- AC18 -> `api/tests/test_task_activity.py` (`test_same_state_move_writes_no_event`, `test_rejected_creates_write_no_event`, `test_rejected_moves_write_no_event`)
- AC19 -> `api/tests/test_task_activity.py` (`test_create_is_atomic`, `test_move_is_atomic`, `test_concurrent_moves_write_one_event`)
- AC20 -> `api/tests/test_task_activity.py::test_runtime_role_cannot_change_activity`, `api/tests/test_task_migration.py`, `api/tests/test_demo_fixture.py` (`test_demo_history`, `test_demo_rows_match_history`)
- AC21 -> `api/tests/test_storable_text.py`

## Follow-ups
C rules that this packet touches but does not complete. Each waits for the named increment:
- 06 section 2.4, the DEC-17 sentence (C): a second user sees the move within about 1 second. RT-01, RT-02, RT-07, the outbox and AC-27 (Increment 2, behind GATE-I2).
- ACT-01 and AC-22 (C): the route that reads task activity (Increment 2, behind GATE-I2). It redacts old labels and gives administrators the full audit.
- ACT-01 (C): events for assignees, responsible-team and project-link changes, archive and restore, and edits. They come with those operations (Increments 2 and 4).
- NT-01 (C): notifications of workflow-state changes to assignees (Increment 2, with assignees).
- TK-03 and KX-02 (C): assignees on tasks and cards (Increment 2).
- KX-01 (C): filters, the scope label "Work you can access" and the connection indicator (Increment 2).
- KX-03 (C): board filters (Increment 2).
- KX-04 (C): Load more for each column and the paging guarantees. The cursor must not show a rank, so it needs the encrypted cursor of ARCHITECTURE.md 5.3 (Increment 2).
- KX-04 and KX-10 (C): drag drop positions and the reorder endpoint (Increment 2).
- KX-06 (C): duplicate-submission protection. The `Idempotency-Key` header of ARCHITECTURE.md 10.2 is P (Increment 2, with packet 013).
- KX-07 (C): the task detail route with a stable URL (Increment 2).
- KX-11 (C): board Sort by (Increment 2).
- FND-01 and AT-98 search part (C): search by display ID (Increment 2).
- AC-15 (C): project-link changes (Increment 2).
- AC-10, AC-13, AC-14 (C): project edit, project archive and restore, task archive and restore (Increments 2 and 4).
- AC-12 (C): grant and owner management, so a restricted project can get grants after creation (Increment 4).
- AC-16 (C): administration screens (Increment 2).
- PR-02 RAG and custom fields (C / P), CF-01 to CF-17 (Increments 3 and 4).
- DEC-29.6 (C): the hourly high-water mark of `task_display_number_seq` in the off-host security log (Increment 7).
- ARCHITECTURE.md 10.2 (P): RFC 9457 bodies with per-field validation errors. The routes keep the FastAPI 422 body.

Document changes for a separate packet. This packet must not edit these documents:
- 07-decision-register: record DEC-36 (the parallel docs packet).
- ARCHITECTURE.md 4.5: add `task.create` and `task.move` to the action names, `visible_tasks()` and `counted_project_tasks()` to the selectors, and `lock_projects()` to the write helper.
- ARCHITECTURE.md 5.1: record the `activity` columns, the event codes, the audience values and the append-only grants.
- ARCHITECTURE.md 5.1: record the `task` columns, the new `project` columns, the check names and the runtime grants of revision `0004`.
- ARCHITECTURE.md 5.3: record the advisory lock key (a 64-bit hash of board, scope ID and workflow state) and the pinned library `fractional-indexing` 0.1.3.
- ARCHITECTURE.md 10.2: record the problem types `invalid_reference` (422) and `revision_conflict` (409), the board shape, the `done` parameter and the move body.
- 01-work-management, section 3: record that a retired team cannot become the responsible team of a new task (now P in section 5.1).
- 06-delivery-and-acceptance, section 2.4: note that the demo slice API (packet 012) and screens (packet 013) come before GATE-I2 under DEC-36.

## Decision log
- 2026-12-05: the move body carries `expected_scope_revision` as well as `expected_workflow_revision`. KX-08 and CON-01 (C) need both. Cards therefore show `scope_revision`.
- 2026-12-05: a pinned library computes the ranks, not our own code. ARCHITECTURE.md 5.3 (C, DEC-31.4) names one pinned Python fractional-indexing library. The chosen package is `fractional-indexing` 0.1.3. It is a small, pure Python port under the CC0 licence.
- 2026-12-05: Load more waits. A column cursor holds a rank or an equal key, and ranks must never leave the server. The encrypted cursor of ARCHITECTURE.md 5.3 needs a key and a design of its own.
- 2026-12-05: a viewer move gives 404, not 403. Viewers cannot read task records (AC-02), so for them every task is invisible. The board gives a viewer 403, because the viewer can see the project.
- 2026-12-05: missing and invisible references in a create body give 422 `invalid_reference`, not 404. The request URL names no record. One fixed body for every cause discloses nothing.
- 2026-12-05: `lock_projects()` is a new step of the write helper. A move finds its project only after it reads the task with the fresh actor. The helper keeps the DEC-29.4 order.
- 2026-12-05: a move first reads the task without a lock, then locks the project, the columns and the task. A concurrent change between the read and the lock gives 409, so the locked columns are always the right ones.
- 2026-12-05 (revised DEC-36): task activity goes into revision `0004`, not a new revision. `0004` is not merged anywhere.
- 2026-12-05 (revised DEC-36): the event names are `task.created` and `task.workflow_changed`. ARCHITECTURE.md names no event codes. They follow the `<record>.<change>` form of the action names.
- 2026-12-05 (revised DEC-36): append-only through the grants: the runtime role has `SELECT, INSERT` only. A trigger is not added, because the migration role must stay able to repair data.
- 2026-12-05 (revised DEC-36): the seeded history uses the seeded times. The creation event is one day before the state time, and the workflow event is at the state time.
- 2026-12-05 (review round 2): one shared validator, `storable_text()`, serves the request schemas and the cursor keys. Two copies of the rule can drift apart.
- 2026-12-05 (review round 2): the 422 body drops `input` and `ctx`. The FastAPI default echoed the client value, and an unpaired surrogate then failed to encode.
- 2026-12-05 (review round 2): seeded task rows match their seeded events. A moved task has `workflow_revision` 2 and was updated at its workflow event.
- 2026-12-05: the demo data lives in its own fixture module. The access fixture stays the same, so the packet 008 and 009 expectations do not change.
