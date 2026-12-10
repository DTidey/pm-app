# Make the late-answer App tests deterministic

**Spec file:** `docs/specs/042-flaky-app-project-create.md`  
**Spec slug:** flaky-app-project-create  
**Status:** Done  
**Owner:** Hermes (for David Tidey)  
**Date:** 2026-12-10

## Problem statement
- The `web/src/App.test.tsx` test "a project create that answers after navigation changes nothing on the newer list" fails at random.
- It failed 1 of 3 full web suite runs under load on 2026-12-10, on `1350f5b`. The PR #73 body records this under Open Risks.
- A random failure blocks merges and hides real failures. The test guards a rule of packet 013: a late answer of an unmounted screen changes no newer screen and sends no reload.

### Root cause
This is a test bug. The app behaves correctly in each observed order.
- `ProjectList` renders the "Projects" heading and the "Create project" button in the first commit. The list rows show only after the list read answers. Until then, the screen shows "Loading.".
- The test waited for the "Create project" button and then clicked the "Website relaunch" row link at once. Under load, the list body read was not done. So the link did not exist, and the test failed at line 206.
- After Back, the test waited for the heading only. Then it took the list read count as a baseline. The test did not check that the newer list had its answer, or how many reads went out.
- The late create answer went through `act()` without a wait for its body read. On a slow run, the App read the body after the checks. The test then passed without proof.
- The move test "a move that answers after navigation changes nothing and reads no board" has a different gap. It clicked no list row. It checked for side effects before the App read the body of the late move answer.
- Round 2 (Codex review of `7eb2f9b`): more tests of the file have this gap. Each resolves a held answer and then checks that something does not change.
  - A late answer with a JSON body needs a wait for its body read and one macrotask.
  - A late answer without a body read needs one macrotask. Examples are a 401, a 500, a network error and a Cache Storage step.
  - Without these waits, a slow run checks the screen before the App handles the answer. The check then passes without proof.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| PR-01 | C | 01-work-management.md, section 2 | No change. The create test checks that a late create answer adds no list read and no notice to the newer list |
| KX-08 | C | 01-work-management.md, section 9.2 | No change. The move test checks that a late move answer reads no board after the board is gone |
| DEC-29.5, AC-29 | C | 07-decision-register.md, 03-access-control.md | No change. Round 2 covers the late `/me`, board, 401 and sign-out answer tests. They check that a late answer brings back no user and no data of user A |

AT mapping:
- No acceptance test in 06 checks a late answer after navigation. These tests are mechanism evidence for the packet 013 rule.
- AT-108 (C), the account switch and session expiry cases, part: round 2 does not change what these tests prove. It only makes each check run after the late answer. Packets 034 and 040 record the mapping and its gaps. The test plan lists the account switch tests.
- AT-01 (C), screen part, and AT-06 (C), screen part, do not change. Packet 013 maps them.

## Scope
In scope:
- `web/src/App.test.tsx`: the two late-answer tests wait on real conditions.
- Round 2: every other test of `App.test.tsx` that resolves a held answer and then checks that something does not change. The test plan lists each test.
- `web/src/testSupport.ts`: the helpers `settle()` and `watchBody()` of packet 040, shared.
- This spec, the test plan, the PR draft, `CHANGELOG.md` and `log/changelog-2026-12-10.md`.

Out of scope / non-goals:
- App code, API code and e2e tests.
- Other test files. `adminAccess.test.tsx` keeps its own copies of the two helpers.
- The older account switch and resume tests of `App.test.tsx` do not yet follow the AC8 rule. Round 2 changes only their waits, not their checks. A follow-up packet hardens them. The PR draft lists them.
- `docs/requirements/`, `docs/ARCHITECTURE.md` and `docs/adr/`.
- A new dependency.

## Assumptions
- The web app code has no timer. So one macrotask runs every pending promise chain that needs no I/O.
- A Fetch body read (`response.json()`) can take several macrotasks under load.

## Proposed behavior / API
### Public interface
- `web/src/testSupport.ts` exports `settle()` and `watchBody(response)`. They are the same as in `adminAccess.test.tsx` (packet 040).
- The create test:
  1. waits for the row link "Website relaunch" before it opens the form
  2. waits for the row link again after Back, so the newer list has its own answer
  3. checks that exactly 2 list reads went out, one for each mount of the list
  4. answers the late create with `watchBody()`, waits for its body read and runs `settle()`
  5. checks the form value, the empty notice and that the list reads stay at 2.
- The move test waits for the list row after the navigation. It answers the late move with `watchBody()`, waits for the body read and runs `settle()`. Then it runs its checks.
- Round 2: each other test that resolves a held answer before a check that something does not change:
  - wraps a JSON answer with `watchBody()` and waits for its body read in the same `act()`
  - then runs `settle()`
  - runs `settle()` alone for an answer that the App reads without a body.
- A test that waits for a positive result after the answer, for example `findByText`, needs no change. The positive wait already follows the answer.
- No app behaviour changes.

## Acceptance criteria
- AC1: The create test clicks a list row only after the list read answered. It counts the list reads only after the newer list shows its row.
- AC2: Both late-answer tests run their checks only after the App reads the body of the late answer and one macrotask runs.
- AC3: The tests still prove the rule. Without the unmount guard of `reload()` in `useApiData.ts`, the create test fails. Without the closed-board guard of `request` in `useBoard.ts`, the move test fails.
- AC4: The file passes 240 runs under load (4 parallel runs) with 0 failures. The full web suite passes 5 runs.
- AC5: No app, API or e2e file changes. `make lint`, `make test`, `make security` and `make precommit` pass.
- AC6: In `App.test.tsx`, each check that a late answer changes nothing runs after the App handles that answer. For a JSON answer, the test first waits for the body read. Then one macrotask runs.
- AC7: The changed `/me` tests still prove their rule. Without the check of `App.tsx` that drops an older `/me` answer, at least one of them fails.
- AC8: The "changes nothing" checks that this packet adds or changes can fail. They are the 2 list reads of the create test. They are also the storage and history checks of the screen 401 test. Its name is "a screen 401 that answers before /me purges the history state and the storage". Where a late answer can only repeat an earlier end state, the test first sets a new value and checks that it survives.

## Security considerations
- Auth/authz impact: none. Only tests change.
- Input handling or injection risk: none.
- Secrets or credential handling: none.
- Data exposure or privacy impact: none.
- File system access impact: none.
- Network or external service impact: none.
- Dependency or supply-chain impact: none. No new dependency.
- Security notes for reviewers/testers: a random failure hides real failures. This packet removes that noise.

## Edge cases
- The list read of the newer list answers after the heading shows. The test now waits for the row.
- The body read of the late answer takes several macrotasks. The test now waits for the body read.

## Test guidance
- AC1 -> "a project create that answers after navigation changes nothing on the newer list"
- AC2 -> the create test and "a move that answers after navigation changes nothing and reads no board"
- AC3 -> the two mutation runs in the test plan
- AC4 -> the stress runs in the test plan
- AC5 -> `git diff --stat main`, and the make targets
- AC6 -> the round 2 list of tests in the test plan
- AC7 -> the `/me` mutation run in the test plan
- AC8 -> "a screen 401 that answers before /me purges the history state and the storage", with mutation 4 in the test plan

## Decision log
- 2026-12-10: test bug, not app bug. The failed run showed "Loading." at the row click. Refer to `log/changelog-2026-12-10.md`.
- 2026-12-10: the list read count is a fixed 2, not a baseline. A fixed count also fails when the newer list sends an extra read.
- 2026-12-10: the helpers move to `testSupport.ts` for this file. `adminAccess.test.tsx` is out of scope, so it keeps its copies.
- 2026-12-10, round 2 (Codex review of `7eb2f9b`): the same waits for every late answer in `App.test.tsx` that comes before a check that nothing changes. The spec and the test plan change before the test code.
- 2026-12-10, round 4 (Codex review of `3ba0021`, David, PM-55 A): one docs-only round, the last one. AC8 applies only to the checks that this packet adds or changes. Codex findings 1 to 3 go to a follow-up packet.
- 2026-12-10, round 3 (Codex review of `ef5d2ec`, approve with nits):
  - The test plan maps the account switch tests to AT-108 (C), part, the same as this spec and the PR draft.
  - The screen 401 test seeds new storage entries and a new history state after the first purge. Its name is "a screen 401 that answers before /me purges the history state and the storage".
  - It checks that they survive the late `/me` 401. A second purge cannot then pass the test.
  - The other "changes nothing" tests check a value that a wrong late answer changes. They need no new seed. The test plan lists them.
  - `CHANGELOG.md` and this spec describe the causes of the create test and the move test separately.
