# Packet 072: test setup for the denied task writes and the Create project check

## 2026-12-20: where the Completed project goes

- The brief named the access fixture as an example. The new project went in the demo fixture instead.
- Reason: tasks, their board ranks and their ACT-01 history exist only in the demo fixture. The access fixture holds `EXPECTED_VISIBLE` and `EXPECTED_TEAMS`, which many packet 008 and 009 tests and the README read.
- DEC-50.20 names "a demo project in the Completed state with a task", so the demo fixture matches the decision.
- `DemoProject` got a `status` field with the default Active. The two old demo projects keep their values.
- The new project is in `DEMO_PROJECTS`, so `lock_fixture_projects()` and `lock_demo_columns()` include it with no new lock code. The DEC-29.4 lock order tests now expect 16 column keys and 9 fixture projects.

## 2026-12-20: why Completed and not another closed state

- The server refuses a task write in a Completed, Cancelled or archived project, or on an archived task (`OPEN_LIFECYCLE` in `api/src/pm/policy/actions.py`).
- An archived project leaves the default project list, so the browser could not open its board in the normal way.
- The web client shows the write controls by role only (`canWrite(me.role)`), so the board of a Completed project shows every control to a Contributor. No application change is needed.

## 2026-12-20: option D for "Create project"

- The test follows the steps of option D exactly. It reads the CSRF token before the role change, then sends the create from the same page.
- The e2e stack runs one Playwright worker, so the role change of `contributor` cannot affect another test. A `finally` block restores the role, as `manual-m5-access.spec.ts` does.
- The `setRole()` helper is a local copy of the one in `manual-m5-access.spec.ts`. A shared helper would change a file of packet 063 for no behaviour gain.

## 2026-12-20: the real answer, not a stub

- The tests wait for the real response with `page.waitForResponse`, and check the status and the content type. No `page.route` call exists in the new spec.
- A request listener counts the writes. The count is read after the stored-state reads, so a late second write fails.
- `e2e/tests/support.ts` adds Kiosk rollout to the projects of every user, because `sign-in.spec.ts` compares the exact list.

## 2026-12-20: first e2e run

- The five task-write tests got the real 403, then timed out in `response.json()`.
- Reason: the web client does not read the body of a 403, so Chromium never completes the body, and Playwright waits until the test ends.
- Fix: the browser tests check the status and the content type `application/problem+json`. `test_kiosk_task_writes_are_denied` checks the exact body. The option D test reads the body in the page, so it keeps the body check.

## 2026-12-20: batch review, the body of the denial

- Codex found that status 403 and `application/problem+json` also match a CSRF rejection (`csrf_rejected`). The client shows the same messages, so the tests could pass without the Completed-project policy.
- Fix: a test-only fetch observer, added with `context.addInitScript()`. It wraps `window.fetch`, reads a clone of each write answer and records the method, path, status and parsed body on `window.pmWriteAnswers`.
- Each of the five tests now expects exactly one observed answer with the body of the policy denial, as `test_kiosk_task_writes_are_denied` does on the server side. The status and content-type checks stay.

## 2026-12-20: batch review round 3, target and payload of each write

- Codex found that the move, drag and reorder tests accepted a denial of any task, and the create test a denial in any project. A wrong target in the UI could still pass.
- Fix: each task-write test records every application write (POST, PUT, PATCH or DELETE to `/api/`) of the interaction and expects exactly one. Its path names the selected task, or its payload names the selected project. Its payload matches the action.
- The answer that the test checks is the answer of that exact path, so a 403 of another path does not count.
- The drag payload check accepts any drop position on the project board. The position depends on the drop point in the column, and the test does not choose it.
- Docs: README, spec and PR draft now limit the 403 claim to the edit, the move, the reorder and the create. LIF-03 still allows some other writes in a Completed project, for example an authorised archive or restore.
- The comment in `api/src/pm/operator/demo_fixture.py` keeps its broad wording, because this round changes only test code and docs. The PR draft lists it under Follow-ups.

## 2026-12-21: batch review round 5, the UX-01 marker

- Codex found that the spec and the PR draft marked UX-01 as P.
- 01-work-management.md gives "UX-01 C / P". The checklist item "Every write action shows pending, saved, denied and conflict states" is C (KX-07, DEC-03).
- Fix: the spec and the PR draft now give "C / P" and name the C item. The test plan shows no UX-01 marker, so it does not change.

## 2026-12-21: batch review round 7, the AC-04 and AC-05 mapping

- Codex found that the spec and the PR draft marked AC-04 as C and cited it for project creation.
- 03-access-control.md gives AC-04 as C / P. Its C part applies the current role at each protected request (POL-01, POL-02, DEC-07, DEC-09). AC-05 is C and states who can create a project.
- Fix: the spec has one row for AC-05 (C), one for AC-04 (C / P, with the C current-role check) and one for AC-19 (C). The PR draft gives the same mapping. The test plan cites only AC-19, so it does not change.

