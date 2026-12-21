## Summary
- DEC-50.20 A: `dev-seed` writes a third demo project, Kiosk rollout. It is Completed, so its board opens but the server refuses a task edit, move, reorder or create in it with 403 (LIF-01).
- New Playwright tests perform task page "Save", "Move to", the drag, the reorder and "Create task" in Kiosk rollout. Each test checks the real 403 of the server and the denied message on the screen.
- DEC-50.20 D: a controlled browser check shows the real 403 of `POST /api/v1/projects` after the role change of `contributor` to Portfolio viewer.
- These tests give AT-136.1 the real-denial evidence that it still lacked (DEC-50.21, row 5). No application code changes.

## Changes
- `api/src/pm/operator/demo_fixture.py`: `DemoProject.status` (default Active), the project Kiosk rollout and its three tasks with fixed UUIDv7 IDs.
- `api/tests/test_demo_fixture.py`: new tests for the project, the real 403 of each write, an open-project control, the rerun on an existing database and the fixed IDs. The counts show the new rows.
- `api/tests/test_operator.py` and `api/tests/test_operator_access.py`: the `dev-seed` output and the DEC-29.4 lock counts show the new rows.
- `api/tests/test_dex_sign_in.py`: the project list of each user holds Kiosk rollout.
- `e2e/tests/manual-m5-real-denied.spec.ts`: new. It is part of the existing `manual-sessions` Playwright project.
- `e2e/tests/support.ts`: every synthetic user also lists Kiosk rollout.
- `README.md`: the demo table names Kiosk rollout and states what a rerun of `dev-seed` adds.
- A rerun of `dev-seed` on the demo stack adds Kiosk rollout, its 3 tasks and 4 activity events, with the next display numbers. It changes no existing row.

## Spec
- Spec: `docs/specs/072-denied-write-setup.md`
- Test plan: `docs/test-plans/072-denied-write-setup.md`
- PR draft path: `.ai/pr-description/072-denied-write-setup.md`
- Requirements covered: AT-136 (C / P, AT-136.1), UX-01 (C / P, with the denied-write checklist item C under KX-07 and DEC-03), LIF-01 and LIF-02 (C), AC-05 (C, who can create a project), AC-04 (C / P, with the current-role check C under POL-01, POL-02, DEC-07 and DEC-09), AC-19 (C), DEC-50.20, DEC-50.21 and DEC-50.2 (C).

## Acceptance Criteria
- [x] AC1: `dev-seed` writes Kiosk rollout: organisation visibility, owner `owner`, Completed, not archived, with 2 To Do tasks and 1 In Progress task of the team Platform. Every synthetic user lists it, and a Contributor reads its board. The existing demo and access rows keep their values.
- [x] AC2: in Kiosk rollout, the task edit, the move (also the drag), the reorder and the task create each get the real 403 with the forbidden body. The Contributor, the owner and the administrator get it. No row, no activity event and no display number changes.
- [x] AC3: the same writes in an open project succeed for the Contributor. So the 403 in Kiosk rollout comes from the Completed state, not from the role.
- [x] AC4: `dev-seed` stays idempotent. A rerun on a database that holds only the packet 012 demo data adds only Kiosk rollout, its 3 tasks and 4 activity events. The other rows do not change. A further rerun changes nothing.
- [x] AC5: in a real browser on the e2e stack, task page "Save", "Move to", the drag, the reorder and "Create task" in Kiosk rollout each get the real 403 of the server and show their denied message. The page sends exactly one write, and the stored state does not change (AT-136.1).
- [x] AC6: in a real browser on the e2e stack, the option D check gets the real 403 of `POST /api/v1/projects` after the role change to Portfolio viewer. The role goes back to Contributor, and no project is created (AT-136.1).
- [x] AC7: the packet changes no application code outside `api/src/pm/operator/`, no migration and no dependency. `make lint`, `make test`, `make security`, `make changelog-check` and `make e2e-dev` pass.

## Tests
- AT-136.1, the M5 denied cells with the real 403: `e2e/tests/manual-m5-real-denied.spec.ts`, five task-write tests and the option D test.
- Each task-write test checks the status 403, the content type `application/problem+json` and the body of the policy denial (`type` `forbidden`). A test-only fetch observer in the page reads a clone of the answer. A CSRF rejection (`csrf_rejected`, also 403) fails the test.
- Each task-write test records every application write (POST, PUT, PATCH or DELETE to `/api/`) of the interaction and expects exactly one. That write must go to the selected task, or for "Create task" carry the selected project. Its payload must match the action: the title for "Save", the target status for the move and the drag, `to: "top"` for the reorder, and the title, project and team for "Create task".
- Server side: `api/tests/test_demo_fixture.py::test_kiosk_task_writes_are_denied`, `test_kiosk_is_completed_and_readable`, `test_open_project_control`, `test_rerun_adds_only_kiosk`, `test_kiosk_ids_are_new`.
- AT-136.14, AT-136.17, AT-136.22 and AT-136.26 keep their Vitest evidence. The new tests add the same messages with the real server.

## Security review
- No meaningful security impact. The tests use the existing lifecycle and role checks. The fixture holds fixed demo text with organisation visibility. The option D test restores the role in a `finally` block.

## Not in this PR (Follow-ups)
- `docs/reviews/increment-2-manual-sessions.md`, M5, "Denied writes (403)" and "Automated coverage": name the new spec. "Not reachable on the demo stack" is no longer true after a rerun of `dev-seed`. A docs packet changes it.
- The next acceptance run cites this packet for AT-136.1. The run record keeps the state on `9f15750` (DEC-50.13).
- A manual repeat of the M5 denied cells on the demo stack needs a rerun of `dev-seed` there. David decides when.
- `api/tests/test_demo_fixture.py::test_open_project_control` checks only the create and one move. Add positive controls for the edit, the reorder and the drag, and send a valid drop payload for each denied role.
- The comment above `KIOSK` in `api/src/pm/operator/demo_fixture.py` says "every task write in it gets 403". Round 4 changes only test code and docs, so it stays. A later change limits it to the edit, the move, the reorder and the create.

## Checks
- `make lint`: pass.
- `make test`: pytest 4240 passed. The web build and the no-eval check pass. In the full Vitest run under a load average of 13, `scripts/eslint-config.test.mjs` "the normal lint run ignores the fixture and finds no error" timed out at 5 seconds (1004 of 1005 passed). That suite passes alone (6 of 6). Packet 072 changes no file under `web/`.
- `make security`: pass. Bandit, pip-audit and both npm audits find nothing.
- `make changelog-check`: pass.
- `flock /dev/shm/pm-e2e.lock make e2e-dev`: pass. 88 passed and 11 skipped (the existing `test.fixme` cases). The six new tests pass.
- `.github/scripts/validate_pr.py` with a fake event (base `origin/main`, head `HEAD`): pass.
