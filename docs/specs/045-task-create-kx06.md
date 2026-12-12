# Task create form: assignees and the owner, team and visibility notes (KX-06)

**Spec file:** `docs/specs/045-task-create-kx06.md`  
**Spec slug:** task-create-kx06  
**Status:** Done  
**Owner:** Hermes (for David Tidey)  
**Date:** 2026-12-12

## Problem statement
- KX-06 (C) asks for a create form with "optional multiple assignees". It also asks the form to "Show owner/team/visibility implications before the user saves."
- `web/src/TaskForm.tsx` on main has neither. Spec 013 (line 239) and spec 019 (line 92) left both for later.
- The Increment 2 acceptance review (section 8, item 15) found the gap. DEC-47.16 (C) closes it: "A small web packet adds assignees, and the owner and visibility notes before save, to the task create form (KX-06)."
- DEC-47.18 lists this packet in the build plan. It comes before Increment 2 acceptance and packet 033 (DEC-47.14).
- Goal:
  - The Create task form on the project board offers the eligible people as assignees.
  - The form shows the owner, team and visibility notes before the user saves.
  - The API saves the task and its assignees in one write and one transaction.
- Expected outcome: a user creates a task with zero, one or several assignees in one step. The user sees who owns the project, which team is responsible and who can read the task before the save.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| KX-06 | C (DEC-03, DEC-31.1) | 01-work-management.md, section 9.2 | The two missing parts: "optional multiple assignees" and "Show owner/team/visibility implications before the user saves." The form keeps the other KX-06 rules of packet 013 |
| DEC-47.16, DEC-47.18 | C | 07-decision-register.md | This packet is the "Task create form with KX-06 (web)" packet of the build plan |
| Create task (write contract) | C / P | 01-work-management.md, section 6.4 | "Contributor/administrator submits title, one team, optional project and eligible assignees." "AC-06/AC-17 and LIF-01/02 determine eligibility." The create request takes `assignee_ids` |
| TK-03, TK-03.P | C | 01-work-management.md, section 5 | "Allow zero assignees. Each newly selected person must be an enabled Contributor/administrator with task access. Project-task assignment does not require membership of the responsible team. Operational assignment uses the AC-17 team rule." The create uses the eligibility rule of the assignee add |
| Task fields table, Assignees | C / P | 01-work-management.md, section 5 | "C (DEC-04): zero or more. P: duplicate assignments prevented." The create refuses a list that names one person twice |
| NT-01 | C (DEC-03, DEC-31.1) | 01-work-management.md | "Notify each newly added eligible assignee of assignment ... Omit the actor." One notification for each assignee other than the actor |
| ACT-01 | C (DEC-05, DEC-31.1) | 01-work-management.md | Activity for creation and for assignees, "atomically with the task change" |
| Get selectable people/teams | P (section 6.2) | 01-work-management.md, section 6.2 | "Expose no hidden project details through autocomplete or validation responses." The picker uses the existing eligible-people read. An ineligible person gets the same answer as an unknown ID |
| AC-02 | C | 03-access-control.md | A Portfolio viewer creates no task. The note tells the user that viewers see only the task counts |
| AC-04 | C / P | 03-access-control.md | "Assignment or responsible-team membership alone never grants restricted-project access." The eligibility rule and the restricted-project note follow it |
| AC-06, AC-07 | C | 03-access-control.md | No change. The create authority runs before the assignee check |
| AC-17 | C (DEC-01) | 03-access-control.md | "Newly selected operational assignees must be enabled eligible members of that team." The API create applies it to an operational task |
| AC-15 | C | 03-access-control.md | The owner note says that the project owner and service administrators can move the task out of the project |
| AC-28 | C (DEC-37.3) | 03-access-control.md, section 2.8 | The create runs in `run_protected_write()` (DEC-37.9). A membership removal is ordered with it at step 1 |
| DEC-29.4 | C | 07-decision-register.md, ARCHITECTURE.md 4.5 | The `user` rows of the actor and the assignees are locked at step 5 in ID order, before the task insert |
| DEC-45, spec 025 section c | C / P | 07-decision-register.md, `docs/specs/025-live-updates-design.md` | The create publishes `column.changed {created}` and one `notifications.changed` for each notified person. No new payload key. No change in `api/src/pm/live/` |

AT mapping:
- AT-05 (C): a new task can have several equal assignees.
- AT-13 (C): a new task starts To Do and can have no assignee.
- AT-16 (C): an assignee picker and a create request do not open a restricted project. A Contributor without access is not eligible.
- AT-31 (C / P), the Increment 2 part (DEC-47.7): the create task journey with keyboard and simple-pointer alternatives. This packet covers the new controls with labels, native controls and named buttons. Packet 033 runs the manual sessions.
- AT-106 (C, AC-28): this packet adds lock-order evidence for the create with assignees. The AT-106 scenarios stay with their increments (DEC-45.15).

## Scope
In scope:
- API: `assignee_ids` in the create request (`POST /api/v1/tasks`). The create saves the task, the assignment rows, the activity, the notifications and the events in one transaction.
- API: one shared module for the per-assignment effects and the `user` row lock, so the create and the assignee add write the same rows.
- Web: an assignee picker and the owner, team and visibility notes in `web/src/TaskForm.tsx`. Two small API helpers in `web/src/boardApi.ts` and `web/src/projectsApi.ts`.
- Tests: API, lock order, concurrency and Vitest.
- Documents: this spec, the test plan, the PR draft, `CHANGELOG.md` and the log.

Out of scope / non-goals:
- Custom fields in the create form (Increment 3). Bulk create.
- A create form on a team board. The web has no team board yet (Increment 3). The API accepts operational assignees now, with the AC-17 rule.
- A new read route. The existing route `GET /api/v1/projects/{project_id}/board/people` (packet 024) returns the eligible people of a project task. Section "Candidates" explains why it fits.
- Live delivery changes. No change in `api/src/pm/live/`.
- The `Idempotency-Key` header (ARCHITECTURE.md 10.2, P). The form keeps its pending lock against a second submission.
- Documents under `docs/requirements/`, `docs/ARCHITECTURE.md`, `docs/adr/`, other specs and `.github/`. "Follow-ups" lists the proposed changes.
- A migration. The `task_assignment` table and its grants exist (packet 019).

## Assumptions
- Packet 013 is the source of the other KX-06 rules: the fixed project context, the team preselection, the preserved text and the pending lock. This packet does not change them.
- The form exists only on the project board. So the project is always fixed, and the candidate list depends on the project only (TK-03.P).
- Any reader of a project reads its owner and visibility (`ProjectView`, packet 008). The grant list stays with the owner and administrators (AC-12). So the notes name no grantee.
- PostgreSQL locks the rows of one `SELECT ... ORDER BY id FOR KEY SHARE` in ID order (packet 041).

## Proposed behavior / API
### Public interface
- `api/src/pm/modules/tasks/schemas.py`: `TaskCreate.assignee_ids: list[UUID]`, default empty, at most `ASSIGNEES_MAX` (100) items, each ID once.
- `api/src/pm/modules/tasks/enums.py`: the constant `ASSIGNEES_MAX = 100`.
- New module `api/src/pm/modules/tasks/assignment.py`:
  - `lock_users(connection, user_ids)`. Packet 041 wrote it as `_lock_users()` in `assignees.py`. This packet moves it without a change, so the create and the add share it.
  - `record_assignment(connection, actor, task_id, project_id, user_id)`: the `task.assignee_added` activity row and, for a person other than the actor, the notification. It returns true when it wrote a notification.
- `api/src/pm/modules/tasks/assignees.py`: `_insert()` calls the two shared functions. Its answer, rows and events do not change.
- `api/src/pm/modules/tasks/service.py`: `create_task()` checks the assignees, and `_insert_task()` locks the `user` rows and writes the assignments.
- `web/src/TaskForm.tsx`: the picker and the notes.
- `web/src/boardApi.ts`: `listEligiblePeople(projectId, interaction)`, every page of the existing people route. `TaskCreateBody.assignee_ids`.
- `web/src/projectsApi.ts`: `getProject(projectId, interaction)`, the existing project read (`GET /api/v1/projects/{project_id}`).
- No new route, no migration, no new dependency.

### Create request
- Body: `title`, `description` (optional), `team_id`, `project_id` (optional) and `assignee_ids` (optional, a JSON array of user IDs).
- An omitted or empty `assignee_ids` gives the create of packet 012, with the same locks, rows and events.
- The schema refuses these lists with the standard `422` validation body at `assignee_ids`. Nothing is written.
  - a list that names one ID twice (`must name each person once`)
  - a list of more than 100 IDs
  - a value that is not a UUID.
- Why 100: KX-06 sets no limit. The bound keeps one request small. BK-01 uses the same number for one bulk selection. The log records this choice.

### Checks, in this order
1. The actor is an enabled Contributor or administrator. Otherwise `403`, as now. A Portfolio viewer therefore learns nothing about the people.
2. The project is visible to the actor. Otherwise `422 invalid_reference`, as now.
3. The team is visible and not retired. Otherwise `422 invalid_reference`, as now.
4. `authorize(actor, "task.create", ...)` passes. Otherwise `403`, as now.
5. New: every ID in `assignee_ids` is in `eligible_assignees(project_id, team_id)`. This is the selector of the assignee add (packet 019). Otherwise `422 invalid_reference`, the same body as the assignee add route. Nothing is written: no task, no activity, no notification, no outbox row.

The eligibility rule (TK-03.P, AC-17, AC-04):
- An enabled Contributor or administrator.
- A project task: the person reads the project now. No team membership is needed.
- An operational task: the person is a member of the responsible team, and the team is not retired. An administrator who is not a member is not eligible.
- An unknown ID, a suspended user, a Portfolio viewer and a Contributor who cannot read a restricted project get one and the same answer.

### Effects of a create with assignees
All in the one transaction of `run_protected_write()`:
1. The task row, at the bottom of To Do on each board, as now.
2. The `task.created` activity row, as now.
3. One `task_assignment` row for each person, in ascending ID order, with `created_by` the actor.
4. For each person, in ascending ID order: the `task.assignee_added` activity row with the details `{"user_id": ...}`. Then, when the person is not the actor, one notification that names this activity row (NT-01).
5. The task keeps `detail_revision`, `workflow_revision` and `scope_revision` at 1.

The answer is `201` with `TaskView`, as now. The board card and the task detail list the assignees in name order (packet 019).

### Lock order (DEC-29.4)
| Step | Lock | Mode |
|---|---|---|
| 1 | `disclosure_revision` | `FOR SHARE` |
| 2 | the project (project task only) | `FOR SHARE` |
| 3 | the To Do column of each board, in key order | advisory, exclusive |
| 5 | the actor and assignee `user` rows, in one statement, in ascending ID order | `FOR KEY SHARE` |
| 5 | the team row, from the foreign key check of the task insert | `FOR KEY SHARE` |
| 6 | the outbox lock | advisory, exclusive |

- `lock_users()` runs after the column locks and before the task insert. The task insert, the assignment rows, the activity rows and the notifications then check foreign keys to `user` rows that the transaction holds already. They take no new `user` lock.
- The new task row is a row of the transaction itself. No other transaction can wait for it, so it has no step 4 lock.
- A create without assignees does not call `lock_users()`. Its locks do not change.
- A create that fails the assignee check takes no `user` lock and no column lock.
- A membership removal, a role change, a suspension and a grant change are access changes. Each takes `disclosure_revision` `FOR UPDATE` first, so each is ordered with the create at step 1 (AC-28).

### Events (spec 025 section c)
- `column.changed {created}` for To Do, as now.
- Then one `notifications.changed {user_id, task_id}` for each notified person, in ascending ID order. This is the event of the assignee add.
- No `column.changed {detail}` and no `task.changed {detail}`. The task did not exist before the commit. So no client holds its page or its card, and `column.changed {created}` already reloads the To Do column.
- No new payload key.

### Candidates
- The picker uses `GET /api/v1/projects/{project_id}/board/people` (packet 024). It returns `eligible_project_people(project_id)`: the enabled Contributors and administrators who read the project now. These are the candidates of a project task (TK-03.P), whatever the responsible team.
- The route reads its actor in its snapshot (packet 039). It needs a Contributor or administrator who reads the project board. The create needs the same reader. So the picker shows no person that the actor cannot already see in the board filter.
- The route returns names only, never email (section 6.2).
- A team board form needs the AC-17 candidates of a team. That route waits for the team board ("Follow-ups").

### Web (KX-06)
The form keeps title, description and responsible team, as in packet 013. New, between the team and the buttons:

**Assignees (optional).**
- A list of the chosen people, each with a button "Remove <name>". With no one chosen, the list shows "No assignees".
- A select "Add assignee" with the eligible people that are not chosen yet, and an "Add" button. "Choose a person" is the empty option.
- A person without a name shows as "Unnamed user".
- The list loads when the form opens, every page, and again on window focus.
- The form shows and sends only people that the last successful list confirmed (review round 2):
  - a successful reload removes every absent person from the choice
  - a reload that answers `404` or `403` (access loss) clears the choice
  - review round 3 (AC-29): a `404` or `403` answer of the project read also clears the list and the choice
  - after an access loss, no list shows until a successful people read follows a successful project read
  - any other failed reload keeps the last successful list, so a removed person never comes back.
- A failed list shows "The people list failed to load. You can create the task without assignees." The form can still create the task.
- The body holds `assignee_ids` only when the user chose at least one person.

**Owner, team and visibility notes.** A section with the heading "Before you save". It reads the project (`GET /api/v1/projects/{project_id}`) and the chosen team. The notes are:
- Owner note (AC-15, AC-17, AC-04, DEC-32.1, LIF-03): "Project: <project name>. Project owner: <owner name>. Moving the task to another project needs a service administrator, or a person who owns both projects. Moving the task out of the project to operational work needs a service administrator, or the project owner as a member of the responsible team. Each project of a move must be open: Planned, Active or On Hold, and not archived. The project owner has these rights only as a Contributor or service administrator who is not suspended. Membership of a retired team does not count."
- With no team chosen: "Responsible team: choose a team."
- With a team chosen: "Responsible team: <team name>."
- With a team chosen and a restricted project, the team note adds a sentence (AC-04, AC-18). The sentence is "Members of <team name> can read the task only if they have access to <project name>."
- Organisation visibility (AC-03, AC-04): "Visibility: organisation. Every Contributor and service administrator who is not suspended can read the task."
- Restricted visibility (AC-03, AC-04, DEC-32.1): "Visibility: restricted. Only Contributors and service administrators who are not suspended can read the task. A Contributor also needs access to <project name>: as its owner, by a named grant or through a granted team that is not retired."
- Always (AC-02, AC-03, AC-04): "Portfolio viewers see no task records. A Portfolio viewer who can read <project name> sees only its task counts."

Sources of the notes, with the full condition of each rule:
- AC-15: project A to project B needs the owner of both projects or an administrator. Project to operational work needs the source owner or an administrator.
- AC-17: operational work also needs membership of the destination team or administrator authority. The server applies both rules to a project-link change (packet 043).
- AC-03 and AC-04: the owner, named grantees and members of granted teams read a restricted project task, with role limits. Suspension comes first.
- DEC-32.1: a retired team gives no access. This also applies to the team membership condition of AC-17.
- AC-04: an owner must be an enabled Contributor or administrator to use owner business-write powers.
- AC-18: team membership never opens a restricted project.
- AC-02: a Portfolio viewer reads no task record. A viewer reads the task counts of a project only where the viewer can read that project.
- The notes name no grantee, because only the owner and administrators read the grant list (AC-12).
- LIF-03 (C, DEC-37.3): a project-link move needs an Open project at each end. Open means Planned, Active or On Hold, and not archived.

The team note changes when the user changes the team.

Before save:
- "Create" stays disabled until the notes are shown. KX-06 asks for the notes "before the user saves".
- Review round 3 (AC-29, queued update): a create can wait in the board queue. It builds its body when it starts, from the current team and the current confirmed people.
- The form keeps the notes that the user saw at Create. The queued create compares them with the current notes when it starts.
- When the notes changed, or the project read lost access, the create sends nothing. The form shows "The notes changed. Read them and create again."
- The form does not close the race after the request goes out. The server checks eligibility again in the write transaction.
- A failed project read shows "The owner and visibility notes failed to load. Create waits for them." and a "Try again" button.

Errors:
- `422 invalid_reference`: "The team, the project or a chosen person is not available. The lists are reloaded." The form reloads the teams, the people and the project. The entered text stays. The chosen people who are still eligible stay.
- `422` validation at `assignee_ids`: the message shows at the assignee picker, linked by `aria-describedby`.
- `403`, `401` and the other failures: as in packet 013.

### Inputs / outputs
- Input: `POST /api/v1/tasks` with the new optional field `assignee_ids`.
- Output: unchanged `201 TaskView`.
- Errors: `422` validation for a bad list, `422 invalid_reference` for an ineligible or unknown person, and the existing answers.

### Examples
```http
POST /api/v1/tasks
{"title": "Draft the plan", "team_id": "<Platform>", "project_id": "<Intranet>",
 "assignee_ids": ["<Contributor>", "<Owner>"]}

201 {"id": "...", "display_id": "T-12", "status": "todo", ...}
```

## Acceptance criteria
- AC1: `POST /api/v1/tasks` accepts `assignee_ids`. An omitted or empty list gives the packet 012 create: the same answer, rows, events and locks. A create with one or several eligible people stores one assignment for each person. The task detail and the board card list them.
- AC2: Each ID must be eligible under the rule of the assignee add (TK-03.P, AC-17, AC-04). Ineligible people get `422` with the `invalid_reference` body of the assignee add route. They are an unknown ID, a suspended user, a Portfolio viewer, a Contributor without access to the restricted project and an operational non-member. Nothing is written: no task, activity, assignment, notification or outbox row. The existing `403` and `422` answers for the actor, the project and the team come first.
- AC3: The schema refuses a list with a duplicate ID, more than 100 IDs or a value that is not a UUID. The answer is a `422` validation body at `assignee_ids`. Nothing is written.
- AC4: A create with assignees writes, in one transaction: the `task.created` activity, then one `task.assignee_added` activity for each person in ascending ID order. It writes one notification for each person other than the actor, which names that activity row. The outbox gets `column.changed {created}` and then one `notifications.changed` for each notified person, with the payload keys of the assignee add. A self-assignment writes the activity but no notification and no `notifications.changed`.
- AC5: The create with assignees takes its locks in the DEC-29.4 order of "Lock order", with the exact records and modes. The `user` rows come in ascending ID order in both ID orders of actor and assignee. No lock is upgraded. A create without assignees keeps its packet 035 records. A create that fails the assignee check takes no `user` lock. The lock inventory lists the moved `lock_users()` and the new insert site.
- AC6: Concurrency tests with holds, not sleeps, in both orders. The two writes are an operational create with a team member as assignee and the removal of that member from the team. The second write waits for a lock of the first. No database error reaches the retry check. Create first: the task has the assignee, and the membership is gone. Removal first: the create gets `422 invalid_reference`, and no task exists.
- AC7: The web form shows the "Add assignee" picker with the eligible people of the project, every page. The user adds and removes people. The create body holds `assignee_ids` only when the user chose people. A chosen person missing from a successful reload is removed and does not come back after a later failed reload. A reload with `404` or `403` clears the choice. A project read with `404` or `403` clears the list and the choice too. A failed list shows its message, and the form still creates the task without assignees.
- AC8: The web form shows the "Before you save" notes with the texts of "Web (KX-06)". The team note changes when the user changes the team. The visibility note follows the project visibility. "Create" stays disabled until the notes are shown. A failed project read shows its message and "Try again".
- AC9: On `422 invalid_reference` the form shows its message and reloads the teams, the people and the project. The entered text and the still eligible chosen people stay. A `422` validation message at `assignee_ids` shows at the picker with `aria-describedby`. A pending create blocks a second submission, as in packet 013. A queued create sends the people and the team that are current when it starts. It sends nothing when the notes changed while it waited.
- AC10: The new controls have labels and are native controls: one select and named buttons ("Add", "Remove <name>", "Try again"). The notes are a section with a heading. (AT-31, Increment 2 part, keyboard and simple pointer.)
- AC11: `CHANGELOG.md`, `log/changelog-2026-12-12.md`, the test plan and the PR draft describe the packet. The PR draft lists the document changes under "Follow-ups".

## Security considerations
- Auth/authz impact: the create keeps its authority checks and their order. The assignee check comes after them, so a viewer and an actor who cannot create in the project learn nothing about people. The eligibility rule is the rule of the assignee add. Assignment never opens a restricted project (AC-04), because only people who read the project are eligible.
- Input handling or injection risk: `assignee_ids` is a list of UUIDs, checked by the schema, at most 100. The statements are SQLAlchemy Core with bound parameters.
- Secrets or credential handling: none.
- Data exposure or privacy impact: an ineligible and an unknown ID get the same `422` body. So the create tells the actor nothing about a user beyond the eligible list. The actor can read that list already (section 6.2). The picker shows names only, never email. The notes use the owner name and the visibility, which every project reader reads already (`ProjectView`). They name no grantee (AC-12).
- File system access impact: none.
- Network or external service impact: none.
- Dependency or supply-chain impact: none. No new package.
- Security notes for reviewers/testers: the create stays one `run_protected_write()` transaction (DEC-37.9). It calls no `bump_disclosure_revision()`, because a create is not an access change. The concurrency test shows that a membership removal is ordered with it at step 1.

## Edge cases
- The actor assigns themself: the `user` lock set holds one ID. No notification.
- An empty list: the packet 012 create, with no `user` lock.
- A list with the same ID twice: `422` validation, nothing written.
- A suspended person who is still in the open form: the server refuses with `422 invalid_reference`. The form reloads the people.
- The team changes in the form: the candidates of a project task do not depend on the team, so the chosen people stay. The team note changes.
- A project that becomes invisible while the form is open: the create gets `422 invalid_reference`, and the project read of the notes fails. "Create" stays disabled until a successful reload.
- A person without a name: "Unnamed user" in the picker and the chosen list.

## Test guidance
- AC1 -> `test_create_without_assignees_unchanged`, `test_create_with_one_assignee`, `test_create_with_several_assignees`
- AC2 -> `test_create_ineligible_assignee` (5 cases), `test_create_operational_assignee_rule` (3 cases), `test_create_assignee_check_after_authority` (3 cases)
- AC3 -> `test_create_assignee_list_validation` (3 cases)
- AC4 -> `test_create_assignee_activity_and_notifications`, `test_create_self_assignment`, `test_create_with_assignees_events`
- AC5 -> `test_create_with_assignees` (4 cases), `test_create_ineligible_assignee_locks_no_user`, `test_every_lock_site_is_listed`, `test_every_path_has_tests`
- AC6 -> `test_create_with_assignee_against_member_removal` (2 orders)
- AC7 -> Vitest `TaskFormAssignees.test.tsx`: picker, paging, body, dropped person, failed list
- AC8 -> Vitest `TaskFormAssignees.test.tsx`: notes per visibility, team change, disabled Create, failed project read
- AC9 -> Vitest `TaskFormAssignees.test.tsx` and `TaskForm.test.tsx`: invalid reference reload, field error at the picker
- AC10 -> Vitest role and label queries in the tests above
- AC11 -> review of the documents, `validate_pr.py`
- Adversarial cases beyond the edge cases. The test plan describes them.
  - An operational create where the administrator actor names themself (not a member).
  - An assignee list that mixes one eligible and one ineligible person (all or nothing).
  - A create that fails after the assignment rows (rollback of every row).
  - An assignee at creation who loses access and then cannot read the task.

## Follow-ups
- 01-work-management.md, KX-06: no text change is needed. We recommend a P note in the next requirement edit. Proposed wording: "(packet 045) The create form shows the owner, the team and the visibility in a 'Before you save' section."
- 06-delivery-and-acceptance.md, the Increment 2 row: we recommend the note "KX-06 assignees and notes: packet 045".
- docs/reviews/increment-2-acceptance.md, section 7.2: the row "Project/task creation" can change from "Partly built" to "Built" when this packet merges.
- A team board create form (Increment 3) needs a candidate read for operational tasks, by team. We recommend `GET /api/v1/teams/{team_id}/assignee-candidates` with `actor_snapshot()` and a route inventory entry.
- Spec 041 names `_lock_users()` in `assignees.py`. This packet moves the function to `assignment.py` as `lock_users()`. We recommend a one-line note in spec 041 with the next docs pass.

## Open risks
- The concurrency test proves the order for one interleaving of each order. The DEC-29.4 recorder test is the general argument.
- The notes text is a P choice of this packet. No requirement gives the exact words. David can change the words without an API change.
- The picker reads the eligible people of the project. With FIX-02 scale (about 30 active users) the list is short. A large organisation needs a search picker later.

## Decision log
- 2026-12-12: reuse the packet 024 people route as the candidate read, because it returns the TK-03.P candidates of a project task. No new route.
- 2026-12-12: the create emits no `task.changed` and no `column.changed {detail}` for its assignees. No client can hold the page or the card of a new task.
- 2026-12-12: move `_lock_users()` to `assignment.py` so that the create and the add share one lock statement.
- 2026-12-12: limit `assignee_ids` to 100 IDs.
