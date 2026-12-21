# Test setup for the denied task writes and the Create project check

**Spec file:** `docs/specs/072-denied-write-setup.md`  
**Spec slug:** denied-write-setup  
**Status:** Done  
**Owner:** Hermes (for David Tidey)  
**Date:** 2026-12-20

## Problem statement
- AT-136.1 asks for the denied state (403) of each write action of the UX-01 checklist.
- On `9f15750`, no manual path on the demo stack reaches a 403 for the task writes while the read access stays. The M5 cells are "Not reachable on the demo stack" (`docs/reviews/increment-2-manual-sessions.md`, M5).
- `e2e/tests/manual-m5-denied.spec.ts` (packet 063) uses a stubbed 403 in the browser. It is not a real denial of the server.
- DEC-50.20 (C) decided:
  - A for the task writes: "a later packet adds a test setup that reaches the cells". An example is a demo project in the Completed state with a task.
  - D for "Create project": "a controlled browser check" that shows the real 403 of `POST /api/v1/projects`. D checks the API answer only, not the message of the form.
- DEC-50.21, row 5, lists this packet. It closes the real-denial evidence that AT-136.1 still lacks.
- Goal: the browser reaches each denied task write with a real 403 of the server, and a controlled browser check shows the real 403 of "Create project".
- Affected area: the demo fixture of `dev-seed`, the API tests of the fixture, the e2e tests and the README demo table.
- Expected outcome: Playwright tests that perform each denied write and check the real 403 and the message on the screen. No application code changes.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| AT-136 | C / P | docs/requirements/06-delivery-and-acceptance.md, 5.14 | Adds the real-denial (403) evidence of the C item AT-136.1 for task page "Save", "Move to", the drag, the reorder, "Create task" and "Create project" |
| UX-01 | C / P | docs/requirements/01-work-management.md | The denied state of each write action, with the real server. This checklist item is C (KX-07, DEC-03): "Every write action shows pending, saved, denied and conflict states" |
| LIF-01, LIF-02 | C (DEC-04) | 01-work-management.md, 03-access-control.md | The new demo project is Completed. The server refuses the task edit, the move, the reorder and the task create in it. The tests use this rule. They do not change it |
| AC-05 | C | docs/requirements/03-access-control.md | Who can create a project: a Contributor or an administrator. So the option D check expects 403 for a Portfolio viewer |
| AC-04 | C / P | 03-access-control.md | The C part (POL-01, POL-02, DEC-07, DEC-09): the server applies the current role at each protected request. So the role change to Portfolio viewer applies to the next create |
| AC-19 | C | 03-access-control.md | The lifecycle check of the task writes (LIF-01, LIF-02, LIF-03) |
| DEC-50.20 | C | docs/requirements/07-decision-register.md, section 5.30 | Answer A (test setup for the task writes) and answer D (controlled "Create project" check) |
| DEC-50.21 | C | 07-decision-register.md, section 5.30 | Row 5 |
| DEC-50.2 | C | 07-decision-register.md, section 5.30 | The demo fixture serves the Increment 2 cases |

The packet changes no requirement, no marker, no decision and no verdict. The M5 Pass of David (DEC-50.8) does not change.

## Scope
In scope:
- `api/src/pm/operator/demo_fixture.py`: a third demo project, `Kiosk rollout`, and its three tasks:
  - Organisation visibility, owner `owner`, lifecycle status Completed, not archived.
  - To Do: "Order the floor stands", "Write the visitor guide". In Progress: "Train the front desk". All tasks have the team Platform.
  - `DemoProject` gets a `status` field. Its default is Active, so the two existing demo projects keep their values.
- API tests of the fixture in `api/tests/test_demo_fixture.py`, and the updated counts in `api/tests/test_operator.py` and `api/tests/test_operator_access.py`. `api/tests/test_dex_sign_in.py` expects Kiosk rollout in the project list of each user.
- `e2e/tests/manual-m5-real-denied.spec.ts`: five tests with a real 403 for the task writes, and the option D test for "Create project".
- `e2e/tests/support.ts`: every synthetic user also sees Kiosk rollout in the project list.
- `README.md`: the demo table names Kiosk rollout. A repository test requires each demo project in this table.
- This spec, the test plan, the PR draft, the changelog fragment and `log/072-denied-write-setup.md`.

Out of scope / non-goals:
- Application code in `api/src/pm/` outside `operator/`, and in `web/src/`.
- The stubbed test `manual-m5-denied.spec.ts`. It stays. It still covers the form message of "Create project".
- A form path of "Create project" with a real 403. Option D does not ask for it. The role change closes the live subscription, and the screen can remount and discard an open form (`docs/reviews/increment-2-acceptance.md`, section 8, item 15).
- The access fixture (`api/src/pm/operator/access_fixture.py`). Refer to "Decision log".
- `docs/reviews/increment-2-manual-sessions.md`, the catalogue run record, the decision register and the requirement files. Refer to "Follow-ups".
- `CHANGELOG.md`.

## Assumptions
- The web client does not hide a write control because of the lifecycle status of a project. The server decides (`web/src/Board.tsx`, `canWrite(me.role)`). So the board of a Completed project shows "Move to", the reorder buttons, the drag and "Create task" to a Contributor.
- The server lets every user who can view a Completed project read its board. It refuses the task edit, the move, the reorder and the task create in it with 403 (`api/src/pm/policy/actions.py`, `OPEN_LIFECYCLE`). LIF-03 still allows some other writes, for example an authorised archive or restore. This packet tests only the four actions.
- A role change to Portfolio viewer keeps the session. A create of a Portfolio viewer gets 403 (`api/tests/test_project_create_api.py::test_viewer_cannot_create`).
- The e2e stack runs one worker (`e2e/playwright.config.ts`), so the role change of the option D test cannot affect a parallel test.

## Proposed behavior / API
### Public interface
- Functions/classes/modules affected:
  - `pm.operator.demo_fixture`: `DemoProject.status`, `KIOSK`, `DEMO_PROJECTS`, `DEMO_TASKS`.
- CLI entry points (if any):
  - `python -m pm.operator dev-seed`: the output of a first run is "demo: created 3 projects and 13 tasks".

### Inputs / outputs
- Inputs: none new.
- Outputs of `dev-seed`:
  - On an empty database: 3 demo projects, 13 demo tasks and 21 activity events. The access fixture does not change.
  - On a database that already holds the packet 012 demo data, for example the demo stack: a rerun adds Kiosk rollout and its 3 tasks, with 4 activity events and no grant. The new project and the new tasks take the next display numbers. The rerun changes no existing row.
  - A further rerun changes nothing and takes no display number.
- Error handling: no change.

### Examples
```text
dev-seed: demo: created 1 projects and 3 tasks
```
This is the output of a rerun on the demo stack. The wording comes from the existing format of `seed_demo()`.

### The browser tests
Each task-write test signs in as `contributor` and opens Kiosk rollout. It waits for the real answer of the server. No route is stubbed.

| Action | Steps | Real answer | Message on the screen |
|---|---|---|---|
| Task page "Save" | Open "Train the front desk", select "Edit", change the title, select "Save" | 403 | "You cannot edit this task." The typed title stays |
| "Move to" | On "Write the visitor guide", select "Blocked" under "Move to" | 403 | "You cannot move this task. The board is reloaded." |
| Drag to another column | Drag "Write the visitor guide" from To Do to In Progress | 403 | "You cannot move this task. The board is reloaded." |
| Reorder | On "Write the visitor guide", select "Move T-n to top" | 403 | "You cannot reorder this task. The column is reloaded." |
| "Create task" | Select "Create task", type a title, choose Platform, select "Create" | 403 | "You cannot create a task in this project." The typed title stays |

Each test also checks:
- the content type `application/problem+json` of the real answer
- the body `{"type": "forbidden", "title": "The action is not allowed.", "status": 403}` of the policy denial. A test-only fetch observer in the page reads a clone of the response. A CSRF rejection is also 403, but its type is `csrf_rejected`, so it fails the test
- that the interaction sent exactly one application write (POST, PUT, PATCH or DELETE to `/api/`), to the selected task or with the selected project, with the payload of the action
- that the stored board and the stored task did not change.

Option D for "Create project", as `docs/reviews/increment-2-acceptance.md`, section 8, item 15, describes it:
1. Browser B, signed in as `contributor`, reads the CSRF token from `GET /api/v1/me` in the page.
2. Browser C, signed in as `admin`, sets the role of `contributor` to Portfolio viewer on "Users".
3. B sends `POST /api/v1/projects` with a body `{"name": "Denied check <word>"}` and the token in `X-PM-CSRF-Token`, from the same page.
4. The test expects 403 with the forbidden problem body.
5. C sets the role back to Contributor, also when a check fails. The stored project list does not hold the name.

## Acceptance criteria
- AC1: `dev-seed` writes Kiosk rollout: organisation visibility, owner `owner`, Completed, not archived, with 2 To Do tasks and 1 In Progress task of the team Platform. Every synthetic user lists it, and a Contributor reads its board. The existing demo and access rows keep their values.
- AC2: in Kiosk rollout, the task edit, the move (also the drag), the reorder and the task create each get the real 403 with the forbidden body. The Contributor, the owner and the administrator get it. No row, no activity event and no display number changes.
- AC3: the same writes in an open project succeed for the Contributor. So the 403 in Kiosk rollout comes from the Completed state, not from the role.
- AC4: `dev-seed` stays idempotent. A rerun on a database that holds only the packet 012 demo data adds only Kiosk rollout, its 3 tasks and 4 activity events. The other rows do not change. A further rerun changes nothing.
- AC5: in a real browser on the e2e stack, task page "Save", "Move to", the drag, the reorder and "Create task" in Kiosk rollout each get the real 403 of the server and show their denied message. The page sends exactly one write, and the stored state does not change (AT-136.1).
- AC6: in a real browser on the e2e stack, the option D check gets the real 403 of `POST /api/v1/projects` after the role change to Portfolio viewer. The role goes back to Contributor, and no project is created (AT-136.1).
- AC7: the packet changes no application code outside `api/src/pm/operator/`, no migration and no dependency. `make lint`, `make test`, `make security`, `make changelog-check` and `make e2e-dev` pass.

## Security considerations
- Auth/authz impact: none. The tests use the existing lifecycle and role checks of the server. They do not change them.
- Input handling or injection risk: none. The fixture holds fixed text.
- Secrets or credential handling: none. The tests use the public synthetic Dex users of the development profile.
- Data exposure or privacy impact: the new demo project has organisation visibility. Every synthetic user sees it, as Website relaunch. It holds no real data.
- File system access impact: none.
- Network or external service impact: none. The option D test calls the API from the page on the throwaway e2e stack.
- Dependency or supply-chain impact: none. No new dependency.
- Security notes for reviewers/testers: `dev-seed` runs only in development with the Dex issuer (packet 007). The option D test always restores the role of `contributor` in a `finally` block.
- Disposition: no meaningful security impact.

## Edge cases
- A rerun of `dev-seed` on the demo stack adds the new project. Existing rows keep their display numbers. The new rows take the next numbers.
- A fixed ID of a new row never reuses an ID of a packet 012 row, so a rerun never skips a new row.
- A Viewer sees Kiosk rollout but has no write controls. The viewer case is not a denied write (M5, "Access loss").
- The reorder test uses the second To Do card, so "to top" is enabled.
- The drag sends the same move request as "Move to". The server refuses both with 403.
- The option D test reads the CSRF token before the role change, as option D describes. The token stays valid, because the session stays.
- A failed check in the option D test still restores the role (`finally`).

## Test guidance
- AC1 -> `api/tests/test_demo_fixture.py::test_kiosk_is_completed_and_readable`, `test_seed_is_idempotent`, `test_demo_history`, `test_demo_rows_match_history`, `test_kiosk_ids_are_new`.
- AC2 -> `api/tests/test_demo_fixture.py::test_kiosk_task_writes_are_denied`.
- AC3 -> `api/tests/test_demo_fixture.py::test_open_project_control`.
- AC4 -> `api/tests/test_demo_fixture.py::test_rerun_adds_only_kiosk`, `test_seed_is_idempotent`, `api/tests/test_operator.py::test_dev_seed_fixture`, `api/tests/test_operator_access.py` lock order tests.
- AC5 -> `e2e/tests/manual-m5-real-denied.spec.ts`, the five tests of "M5 denied writes with the real 403 of the server (AT-136.1)".
- AC6 -> `e2e/tests/manual-m5-real-denied.spec.ts` "M5 Create project, option D".
- AC7 -> the checks in the PR draft.

## Follow-ups
- `docs/reviews/increment-2-manual-sessions.md`, M5, "Denied writes (403)": the cells can name `manual-m5-real-denied.spec.ts` as the real-denial evidence. The "Not reachable on the demo stack" text is no longer true after a rerun of `dev-seed`. A docs packet changes it.
- `docs/reviews/increment-2-manual-sessions.md`, "Automated coverage": the row of `manual-m5-denied.spec.ts` can name the new spec.
- The catalogue run record keeps the state on `9f15750` (DEC-50.13). The next acceptance run cites this packet for AT-136.1.
- A manual repeat of the M5 denied cells on the demo stack needs a rerun of `dev-seed` there. David decides when.

## Decision log
- 2026-12-20: the new project goes in the demo fixture, not in the access fixture. Tasks and their ranks and history live in the demo fixture. The access fixture holds the expected lists of packets 008 and 009, and many tests read them. DEC-50.20 names "a demo project in the Completed state with a task".
- 2026-12-20: the project is Completed, not Cancelled or archived. An archived project leaves the default project list, so the browser could not reach it. Completed is the example of DEC-50.20.
- 2026-12-20: the tests sign in as `contributor`, the user of M5. The project owner is `owner`, so a Contributor who is not the owner gets the denial, as in the manual script.
- 2026-12-20: the new spec matches the `manual-sessions` Playwright project, so `e2e/playwright.config.ts` does not change.
