# Test Plan: denied-write-setup

Path: `docs/test-plans/072-denied-write-setup.md`

## What changed
- `dev-seed` writes a third demo project, Kiosk rollout. It is Completed, with 2 To Do tasks and 1 In Progress task (DEC-50.20 A).
- New Playwright spec `e2e/tests/manual-m5-real-denied.spec.ts`. It reaches each denied task write in Kiosk rollout with the real 403 of the server. It also holds the option D check of "Create project" (DEC-50.20 D).
- `api/tests/test_demo_fixture.py` has new fixture tests. The count tests of `dev-seed` show the new rows.
- `e2e/tests/support.ts`: every synthetic user also lists Kiosk rollout. `README.md`: the demo table names it.

## Acceptance tests (06)

| AT | Status | Case | Part | Level | Test |
|---|---|---|---|---|---|
| AT-136 | C / P | AT-136.1 | The denied cells of M5 with the real 403: task page "Save", "Move to", the drag, the reorder and "Create task" | Playwright, real server | `manual-m5-real-denied.spec.ts`, the five tests of "M5 denied writes with the real 403 of the server (AT-136.1)" |
| AT-136 | C / P | AT-136.1 | The "Create project" cell, with the real 403 of `POST /api/v1/projects` (option D) | Playwright, real server | `manual-m5-real-denied.spec.ts` "M5 Create project, option D" |
| AT-136 | C / P | AT-136.1 | The server side of the same writes in the seeded project | pytest | `api/tests/test_demo_fixture.py::test_kiosk_task_writes_are_denied` |

- This packet closes the real-denial evidence that AT-136.1 still lacks (DEC-50.21, row 5).
- AT-136.14, AT-136.17, AT-136.22 and AT-136.26 stay Pass with their Vitest cases. The new Playwright tests add the same messages with the real server. They do not change a verdict.
- Option D checks the API answer only. The message of the "Create project" form stays covered by `web/src/ProjectForm.test.tsx` and the stubbed `manual-m5-denied.spec.ts`.

## Acceptance criteria coverage
- AC1: `test_kiosk_is_completed_and_readable` checks the list entry of the Contributor (Completed, not archived, organisation, task counts 2, 1, 0, 0), the board columns and the list of the viewer. `test_seed_is_idempotent` checks 3 projects, 13 tasks and 1 grant. `test_demo_history` checks 21 activity events. `test_demo_rows_match_history` checks every row, also the new ones. `test_kiosk_ids_are_new` checks that the fixed IDs are unique UUIDv7 values.
- AC2: `test_kiosk_task_writes_are_denied` sends the edit, two moves (Blocked, and In Progress as the drag does), the reorder to the top and the task create. It sends them as `contributor`, `owner` and `admin`. Each answer is 403 with the forbidden body. The project row, its task rows, the activity count and the task display sequence do not change.
- AC3: `test_open_project_control` creates a task in Website relaunch and moves it to Blocked as `contributor`. Both succeed.
- AC4: `test_rerun_adds_only_kiosk` seeds, deletes the Kiosk rollout rows, and seeds again. The second run returns (1, 3, 0). Every other project, task, activity and grant row is unchanged. The new rows have 4 activity events. A third run returns (0, 0, 0). `test_dev_seed_fixture` (`api/tests/test_operator.py`) checks the output "created 3 projects and 13 tasks" and 9 projects. The lock order tests of `api/tests/test_operator_access.py` check the 16 column keys and the 9 fixture projects. `api/tests/test_dex_sign_in.py::test_sign_in_through_dex_as_each_role` checks the project list of each user after a real Dex sign-in, with Kiosk rollout.
- AC5: the five Playwright tests. Each test:
  - signs in as `contributor` and finds Kiosk rollout over every page of the project list
  - waits for the real answer of the write with `page.waitForResponse`, and expects 403 with the content type `application/problem+json`
  - reads the body from a test-only fetch observer, and expects exactly one answer with the body of the policy denial (`type` `forbidden`, title "The action is not allowed."). The observer is an init script. It wraps `window.fetch`, reads a clone of each write answer and records it on `window.pmWriteAnswers`. A CSRF rejection (`csrf_rejected`, also 403) fails this check
  - expects the denied message on the screen
  - records every application write of the interaction (POST, PUT, PATCH or DELETE to `/api/`) with a request listener, and expects exactly one
  - expects that write to target the selected task in its path, or for "Create task" the selected project in its payload
  - expects the payload of the action: the title for "Save", `status` `blocked` with the shown revisions for "Move to", `status` `in_progress` with a project-board `drop` for the drag, `{"board": "project", "column": "todo", "to": "top"}` for the reorder, and the title, project and team Platform for "Create task"
  - reads the stored task and the stored To Do and In Progress columns, and expects no change.
- AC6: the option D test reads the CSRF token in the page of B. The administrator sets the role of B to Portfolio viewer. B sends the create from the same page. The test expects 403 with the forbidden body. A `finally` block sets the role back to Contributor. The stored project list of the administrator does not hold the name.
- AC7: `git diff --stat` shows no file under `api/src/pm/` outside `operator/`, no file under `web/src/` and no migration. The PR draft lists the checks.

## Adversarial cases
- `test_open_project_control`: the same Contributor writes succeed in an open project. Without it, a 403 from the role would also pass AC2.
- `test_rerun_adds_only_kiosk`: a rerun on a database with only the old demo rows adds the new rows and changes no old row. This is the demo stack case.
- `test_kiosk_ids_are_new`: a reused fixed ID would make a rerun skip a new row silently.
- `test_kiosk_task_writes_are_denied` also runs as the owner and the administrator. The lifecycle rule applies to every role (AC-19).
- The Playwright tests count the writes after the stored-state read, so a late second write fails the test.

## Edge cases
- The reorder test uses the second To Do card, so "to top" is enabled.
- The option D test restores the role also when a check fails.
- The tests find Kiosk rollout over every page of the project list, because other tests add projects.

## Commands
```bash
UV_NO_SYNC=1 PYTHONPATH=api/src uv run --no-sync pytest api/tests/test_demo_fixture.py api/tests/test_operator.py api/tests/test_operator_access.py tests/test_workflow_docs.py -q
flock /dev/shm/pm-e2e.lock make e2e-dev
```
