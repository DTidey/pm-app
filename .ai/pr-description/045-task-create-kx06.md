## Summary
- Closes DEC-47.16 (C): "A small web packet adds assignees, and the owner and visibility notes before save, to the task create form (KX-06)."
- API: `POST /api/v1/tasks` accepts `assignee_ids` (at most 100, each once). The create checks every person with the rule of the assignee add (TK-03.P, AC-17, AC-04), after its own authority checks. It saves the task, the assignments, the activity, the notifications and the events in one `run_protected_write()` transaction. No create followed by separate assignee calls.
- An ineligible, unknown or hidden person gets the `422 invalid_reference` body of the assignee add, and nothing is written.
- Lock order: the actor and assignee `user` rows `FOR KEY SHARE` in ID order at DEC-29.4 step 5, before the task insert. A create without assignees keeps its packet 035 locks.
- Events: `column.changed {created}`, then `notifications.changed` for each notified person. No new payload key and no change in `api/src/pm/live/`.
- `assignees.py` now shares `lock_users()` (moved from `_lock_users()`) and `record_assignment()` in the new `assignment.py`. The assignee add answer, rows and events do not change.
- Web: the Create task form has an "Add assignee" picker with the eligible people of the project (the existing `GET /api/v1/projects/{project_id}/board/people`). A "Before you save" section shows the project owner, the responsible team and the visibility. The team note changes with the team. Create waits for the notes.
- No new route, no migration, no new dependency. `web/src/Board.tsx` does not change.

## Notes text and its source
Review round 2 states the full condition of each rule.
- Owner note (AC-15, AC-17, AC-04, DEC-32.1, LIF-03): "Project: <project name>. Project owner: <owner name>. Moving the task to another project needs a service administrator, or a person who owns both projects. Moving the task out of the project to operational work needs a service administrator, or the project owner as a member of the responsible team. Each project of a move must be open: Planned, Active or On Hold, and not archived. The project owner has these rights only as a Contributor or service administrator who is not suspended. Membership of a retired team does not count."
- Team note without a team: "Responsible team: choose a team."
- Team note with a team: "Responsible team: <team name>."
- A restricted project adds a sentence to the team note (AC-04, AC-18). The sentence is "Members of <team name> can read the task only if they have access to <project name>."
- Organisation visibility (AC-03, AC-04): "Visibility: organisation. Every Contributor and service administrator who is not suspended can read the task."
- Restricted visibility (AC-03, AC-04, DEC-32.1): "Visibility: restricted. Only Contributors and service administrators who are not suspended can read the task. A Contributor also needs access to <project name>: as its owner, by a named grant or through a granted team that is not retired."
- Viewer note (AC-02, AC-03, AC-04): "Portfolio viewers see no task records. A Portfolio viewer who can read <project name> sees only its task counts."
- The notes name no grantee, because only the owner and administrators read the grant list (AC-12).

## Spec
- Spec: `docs/specs/045-task-create-kx06.md`
- Test plan: `docs/test-plans/045-task-create-kx06.md`
- PR draft path: `.ai/pr-description/045-task-create-kx06.md`
- Requirements covered:
  - KX-06 (C): the assignees and the owner, team and visibility notes before save
  - DEC-47.16 and DEC-47.18 (C)
  - the Create task write contract (01-work-management, section 6.4), TK-03 and TK-03.P (C), the Assignees row of the task fields table (C / P)
  - NT-01 and ACT-01 (C)
  - AC-02, AC-04, AC-06, AC-07, AC-15, AC-17 and AC-28 (C)
  - DEC-29.4 (C), DEC-37.9 (C), DEC-45 and spec 025 section c.

## Acceptance Criteria
- [x] AC1: `POST /api/v1/tasks` accepts `assignee_ids`. An omitted or empty list gives the packet 012 create: the same answer, rows, events and locks. A create with one or several eligible people stores one assignment for each person. The task detail and the board card list them.
- [x] AC2: Each ID must be eligible under the rule of the assignee add (TK-03.P, AC-17, AC-04). Ineligible people get `422` with the `invalid_reference` body of the assignee add route. They are an unknown ID, a suspended user, a Portfolio viewer, a Contributor without access to the restricted project and an operational non-member. Nothing is written: no task, activity, assignment, notification or outbox row. The existing `403` and `422` answers for the actor, the project and the team come first.
- [x] AC3: The schema refuses a list with a duplicate ID, more than 100 IDs or a value that is not a UUID. The answer is a `422` validation body at `assignee_ids`. Nothing is written.
- [x] AC4: A create with assignees writes, in one transaction: the `task.created` activity, then one `task.assignee_added` activity for each person in ascending ID order. It writes one notification for each person other than the actor, which names that activity row. The outbox gets `column.changed {created}` and then one `notifications.changed` for each notified person, with the payload keys of the assignee add. A self-assignment writes the activity but no notification and no `notifications.changed`.
- [x] AC5: The create with assignees takes its locks in the DEC-29.4 order of "Lock order", with the exact records and modes. The `user` rows come in ascending ID order in both ID orders of actor and assignee. No lock is upgraded. A create without assignees keeps its packet 035 records. A create that fails the assignee check takes no `user` lock. The lock inventory lists the moved `lock_users()` and the new insert site.
- [x] AC6: Concurrency tests with holds, not sleeps, in both orders. The two writes are an operational create with a team member as assignee and the removal of that member from the team. The second write waits for a lock of the first. No database error reaches the retry check. Create first: the task has the assignee, and the membership is gone. Removal first: the create gets `422 invalid_reference`, and no task exists.
- [x] AC7: The web form shows the "Add assignee" picker with the eligible people of the project, every page. The user adds and removes people. The create body holds `assignee_ids` only when the user chose people. A chosen person missing from a successful reload is removed and does not come back after a later failed reload. A reload with `404` or `403` clears the choice. A project read with `404` or `403` clears the list and the choice too. A failed list shows its message, and the form still creates the task without assignees.
- [x] AC8: The web form shows the "Before you save" notes with the texts of "Web (KX-06)". The team note changes when the user changes the team. The visibility note follows the project visibility. "Create" stays disabled until the notes are shown. A failed project read shows its message and "Try again".
- [x] AC9: On `422 invalid_reference` the form shows its message and reloads the teams, the people and the project. The entered text and the still eligible chosen people stay. A `422` validation message at `assignee_ids` shows at the picker with `aria-describedby`. A pending create blocks a second submission, as in packet 013. A queued create sends the people and the team that are current when it starts. It sends nothing when the notes changed while it waited.
- [x] AC10: The new controls have labels and are native controls: one select and named buttons ("Add", "Remove <name>", "Try again"). The notes are a section with a heading. (AT-31, Increment 2 part, keyboard and simple pointer.)
- [x] AC11: `CHANGELOG.md`, `log/changelog-2026-12-12.md`, the test plan and the PR draft describe the packet. The PR draft lists the document changes under "Follow-ups".

## Security Review
- [x] Security considerations were reviewed and updated in the linked spec
- [ ] No meaningful security impact
- [x] Auth/authz behavior changed
- [ ] Secrets or credential handling changed
- [x] Input validation, data exposure, file access, network access, or dependencies changed
- Reviewer focus:
  - the check order in `create_task()`: role, project, team, `authorize()`, then the people. A viewer and an actor who cannot create learn nothing about people
  - one answer for an ineligible, unknown or hidden person, the same body as the assignee add
  - the `user` lock before the task insert (DEC-29.4 step 5), and no lock for a refused create
  - the picker uses the existing eligible-people read, names only. The notes use the owner name and the visibility that every project reader reads, and no grantee.

## Validation
- [x] `UV_NO_SYNC=1 make lint`
- [x] `UV_NO_SYNC=1 make test`
- [x] `UV_NO_SYNC=1 make security`
- [x] `UV_NO_SYNC=1 make precommit`
- Results:
  - `make lint`: ruff, ruff format, mypy (308 files), import-linter (4 contracts kept), tsc and ESLint pass.
  - `make test`: pytest 3383 passed, 0 skipped. The Docker tests ran on PostgreSQL 17 in testcontainers. Vitest 582 passed in 28 files. The web build and the no-eval check pass.
  - `make security`: Bandit, pip-audit and npm audit (web and e2e) report no finding.
  - `make precommit`: ruff and ruff-format pass.
  - `.github/scripts/validate_pr.py` passes on this draft.
  - Review round 2 rerun: all four targets pass. pytest 3383 passed, 0 skipped. Vitest 584 passed in 28 files (two new cases).
  - Review round 3 rerun: all four targets pass. pytest 3383 passed, 0 skipped. Vitest 588 passed in 28 files (four new cases).

## GitHub Checks
- Required checks for `main`:
  - `test`
  - `analyze (python)`
  - `analyze (javascript-typescript)`
  - `analyze (actions)`
  - `Validate PR title`

## Changelog
- [x] Add to `CHANGELOG.md` under `## Unreleased` if the change needs a note before the next explicit release.

## Follow-ups
- 01-work-management.md, KX-06: no text change is needed. We recommend a P note in the next requirement edit. Proposed wording: "(packet 045) The create form shows the owner, the team and the visibility in a 'Before you save' section."
- 06-delivery-and-acceptance.md, the Increment 2 row: we recommend the note "KX-06 assignees and notes: packet 045".
- `docs/reviews/increment-2-acceptance.md`, section 7.2: the row "Project/task creation" can change from "Partly built" to "Built" when this packet merges.
- A team board create form (Increment 3) needs a candidate read for operational tasks, by team. We recommend `GET /api/v1/teams/{team_id}/assignee-candidates` with `actor_snapshot()` and a route inventory entry.
- Spec 041 names `_lock_users()` in `assignees.py`. This packet moves it to `assignment.py` as `lock_users()`. We recommend a one-line note in spec 041 with the next docs pass.
- Board refresh `404` after a revoke (`web/src/Board.tsx:155`, review round 3 finding 1): the create form stays open with the names. A create in the queue behind that refresh can still send the IDs. Proposed fix: close the form and clear the choice on that answer. The server refuses the write.
- Old people answer on recovery (`web/src/TaskForm.tsx:80`, finding 2): an older people answer can come in the same render as a recovered project read. Then the old list shows again. Proposed fix: tag each people read with a sequence number and keep only the latest.
- Queued create and a pending project read (`web/src/TaskForm.tsx:170`, finding 3): a create in the queue can start before a newer project read gives its answer. Proposed fix: wait for the newer project read before the create builds its body.
- No message when the server refuses the people read (`web/src/TaskForm.tsx:257`, finding 4): the picker shows no "unavailable" text on `403` or `404`. Proposed fix: show "People are not available for this project."

## Parallel packets
- Packets 044 and 046 start from the same `main` commit. This packet changes `web/src/TaskForm.tsx`, `web/src/boardApi.ts` (two additions), `web/src/projectsApi.ts`, `web/src/testSupport.ts`, `web/src/App.test.tsx` (form stubs only) and the task create API. Packet 044 also changes `web/src/boardApi.ts` and the task API files. The packet that merges second merges `main` and keeps both.
- No migration, so no `0011`.

## Review round 2
- Finding 1 (blocking): the form showed a removed person again after a failed reload and sent the stale ID. Now the form keeps only people that the last successful list confirmed. A successful reload removes absent people from the choice. A `404` or `403` reload clears the choice. Two new Vitest cases cover it.
- Finding 2 (blocking): the owner and viewer notes shortened AC-15, AC-17 and AC-02. The notes now state each full condition, and also the LIF-03 open-project condition. The spec, this draft and the Vitest expectations use the new text.
- Finding 3: the API order tests now send the IDs in descending order and assert ascending order.
- Finding 4: the test plan gives each test its own bullet.
- Generalising checks:
  - The team select and the project notes already show only values of the last answer, so no other stale value stays.
  - The lock recorder "several" case already sends a list out of ID order.
  - The web body test asserts the order of choice, which differs from ID order.

## Review round 3
- Finding 1 (blocking, AC-29): a `404` or `403` answer of the project read now clears the people list and the choice too. The people read already did so. No list shows again until a people read follows a successful project read.
- Finding 2 (blocking, AC-29 queued update): a create that waits in the board queue builds its body when it starts. It uses the current team and the current confirmed people.
- The form keeps the notes that the user saw at Create. When they changed while the create waited, no request goes out. The form shows "The notes changed. Read them and create again."
- The form does not close the race after the request goes out. The server checks eligibility again in the write transaction.
- Finding 3 (AC-04, DEC-32.1): the owner note now says that the owner acts only when not suspended. It also says that membership of a retired team does not count.
- Generalising checks:
  - The teams read hides every team after a failed answer, and the queued create reads the current team.
  - The notes show only a successful project answer, and Create waits for it.
  - Each note sentence states the full condition of the rules that it cites.

## Open Risks
- The concurrency test proves the order for one interleaving of each order. The DEC-29.4 recorder test is the general argument.
- The notes text is a P choice of this packet. No requirement gives the exact words. David can change the words without an API change.
- The picker reads every eligible person of the project. At FIX-02 scale the list is short. A large organisation needs a search picker later.
- The form handles browser-side races on a best-effort basis (David decided this after review round 3). The server create transaction is the control. It checks access and assignee eligibility again in the write. Codex review round 3 at `179cb9c` found these browser cases. The follow-ups below record them.
