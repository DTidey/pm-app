# E2E history state check: accept the task opening of packet 043

**Spec file:** `docs/specs/048-e2e-history-state.md`  
**Spec slug:** e2e-history-state  
**Status:** In Progress  
**Owner:** Hermes (for David Tidey)  
**Date:** 2026-12-12

## Problem statement
- Since packet 043 (PR #80, merge `2926bf5`), every `E2E` run on `main` fails 6 AT-108 tests. The last green run was on `3a86861`.
- The `E2E` workflow runs only on push to `main` and on manual start (DEC-39). So no pull request ran it.
- Failing tests (run 49030922138 on `ff0b932`, the same 6 on `2926bf5`):
  - `at108-account-switch.spec.ts:48`, step "tab two gets the focus: B on the task page, with no return state of A". Line 170 expects `null`. It receives `{"account": "01a26c3f-...", "openingProjectId": "019ae4c0-0000-7000-8000-000000000401", "openingTaskId": "019ae4c0-0000-7000-8000-000000000501"}`.
  - `at108-back-forward.spec.ts:41`, `at108-screen-signed-out.spec.ts:106` (both orders), `at108-session-expiry.spec.ts:56` and `at108-two-tabs.spec.ts:45`. `historyWriteProblems()` reports `keys account,openingProjectId,openingTaskId` (with or without `projectId,query`), `projectId undefined` and `query undefined` for writes on `/tasks/<id>`.
- Cause: packet 043 round 3 added `taskOpening()` and `rememberTaskOpening()` in `web/src/route.ts`. The task page merges `openingTaskId` and `openingProjectId` into its history entry. `returnStateProblems()` in `e2e/tests/browser-state.ts` allows only the key sets `account,projectId,query`, `projectId,query` and `account`.
- Goal: the `E2E` suite passes on `main` again, and it still proves AT-108.
- Expected outcome: the checker accepts the task opening of packet 043 with IDs only. The account-switch test accepts only the task opening of B. Any state of A still fails.

## Rules
- AT-108 (C, `docs/requirements/03-access-control.md`, section 5, AT-108 row): "B uses Back and Forward and opens a restored or suspended tab. No data from A appears in any view, browser storage or cache, even briefly. No URL or history entry holds a name, title or field value." And: "Repeat with an account switch instead of sign-out."
- DEC-29.5 (C, `docs/requirements/07-decision-register.md`, DEC-29 table): "URLs and return state hold IDs only, never names or values. On sign-out or account switch, the client clears history state, cached pages and stored query data before it renders anything."
- Packet 043 round 3 (`docs/specs/043-project-link.md`, section "Web (KX-07)"): "Round 3: the history entry of the task page keeps that board, so a remount after Back and Forward still finds it." Its decision log (2026-12-11, round 3): "the opening board lives in the history entry of the task page, merged with the board return. A remount after a move reads it again."
- Packet 034 round 4 (PM-33 A, `web/src/route.ts`, `withAccount()`): every history write that carries a filter or a board return names the account that wrote it. An entry of another account loses its query and its state before a screen reads it (`dropForeignEntry()`).

## Finding: whose state the account-switch test sees
Decision: the state is the own state of B. It holds only IDs that B can read. No part of it comes from A. So the app has no AT-108 fault here, and this packet changes the test, not the app.

Evidence:
1. The users. A is `owner` and B is `contributor` (`at108-account-switch.spec.ts`, `USERS.owner` and `USERS.contributor`).
2. The IDs. `api/src/pm/operator/demo_fixture.py` gives fixed IDs: `_id(0x401)` is Website relaunch, with organisation visibility. `_id(0x501)` is "Agree the page list" in Website relaunch, team Platform.
3. B can read both. README "Synthetic users": "Every synthetic user sees Website relaunch." The test itself says: "B can read this task too, so the term is not a forbidden text." The next step of the test opens "Back to board" of B to the board of Website relaunch.
4. The purge removes the state of A. On the account switch, `apply()` in `web/src/App.tsx` sets the session to "loading" and calls `clearBrowserState()`. `clearBrowserState()` in `web/src/api.ts` calls `history.replaceState(null, "", path)` before its first `await`. So the task page entry of A has the state `null` after the purge.
5. The account of each write. After the purge, `apply()` calls `setHistoryAccount(me.id)` with the ID of B. Only then does it set the session of B. `withAccount()` stamps each write with this account.
6. The write of B. The screen key holds the user ID (`key={`${session.me.id}:${accessGeneration}`}`), so the task page of B is a new mount. `taskOpening()` reads the purged `null` state and returns `undefined`. When the task load of B answers, `setOpening(task.project?.id ?? null)` takes the project that B reads. The effect then calls `rememberTaskOpening()`, and `withAccount()` adds the account of B.
7. No late write of A. The task page of A wrote its opening once, before the switch. Its effect runs again only when `opening` or `taskId` changes, and neither changes. The switch then unmounts the page of A.
8. The value of `account` in the failing run cannot be checked against the user IDs, because the run creates the user rows at the first sign-in. This packet makes the test check it: the account of the state must be the account of B and not the account of A.

What changes the outcome:
- A state with the account of A, or a key of the board return of A (`projectId`, `query`), still fails the account-switch step.
- A state with a project that B reads differently still fails, because the test compares `openingProjectId` with the task read of B.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| AT-108 | C (DEC-37.3) | 03-access-control.md, section 5 | The `E2E` browser cases of AT-108 run again on `main`. The checks of the history state stay strict for data of A |
| AC-29 | C (DEC-37.3) | 03-access-control.md | No change in the app. The tests keep checking the clearing before render |
| DEC-29.5 | C | 07-decision-register.md | The checker accepts the task opening only with full IDs, or `null` for the project |
| DEC-38, DEC-39 | C | 07-decision-register.md, 06-delivery-and-acceptance.md | The packet changes only the Playwright tests in `e2e/`. The `E2E` workflow does not change |

AT mapping:
- AT-108 (C): the 6 failing browser cases of packet 034. The account-switch case gets a stricter check of the state of B.

## Scope
In scope:
- `e2e/tests/browser-state.ts`: `returnStateProblems()` accepts the task opening key group. A new helper `ownTaskOpening()` reads the expected task opening of the signed-in user.
- `e2e/tests/at108-account-switch.spec.ts`: the step "tab two gets the focus" accepts only the task opening of B.
- `e2e/tests/leak-check.spec.ts`: unit tests of the checker.
- `tests/test_e2e_at108.py`: the repository test pinned the old allow-list line. It now pins the key groups, the path check and the account-switch checks of this packet.
- Documents: this spec, the test plan, the PR draft, `CHANGELOG.md` and the log.

Out of scope / non-goals:
- A change in `web/`. The finding shows no app fault.
- A change in the behaviour of packet 043.
- `.github/` changes. "Follow-ups" proposes a change.
- `docs/requirements/`, `docs/ARCHITECTURE.md`, ADRs and other specs.
- A new dependency.

## Assumptions
- The task page writes the opening keys only on its own entry. `navigate()` pushes a new state (a board return or `null`). `markBoardEntry()` replaces the state. `replaceQuery()` runs only on the board and on My tasks. So an opening on another path is a fault.
- The Playwright tests of the `leak-check` project without a `page` fixture start no browser. They run without the e2e stack.

## Proposed behavior / API
### Public interface
- `returnStateProblems(state, forbidden, path?)` in `e2e/tests/browser-state.ts`:
  - A state is `null`, or an object with one, two or three of these key groups: `account`, `projectId` with `query`, and `openingTaskId` with `openingProjectId`.
  - `account` is a full ID.
  - `projectId` is a full ID, and `query` is a page query of known keys and values (unchanged).
  - `openingTaskId` is a full ID. `openingProjectId` is a full ID or `null`.
  - With a known `path`, `openingTaskId` must name the task of the path: `/tasks/<openingTaskId>`.
  - The forbidden texts still fail anywhere in the state.
- `historyWriteProblems()` passes the path of each write. `expectNoStoredData()` passes the path of the page.
- `ownTaskOpening(page)`: in-page reads of `GET /api/v1/me` and `GET /api/v1/tasks/<id>`, without the interaction marker. It returns `{account, openingTaskId, openingProjectId}` of the signed-in user.

### Inputs / outputs
- Input: a history state and, possibly, its path.
- Output: a list of problems. An empty list passes.
- Error handling: none. A problem is a string that names the key and the value.

### Examples
```ts
// Passes on /tasks/<task>:
{ account: "<B>", openingTaskId: "<task>", openingProjectId: "<project>" }
{ projectId: "<project>", query: "team=<team>", openingTaskId: "<task>", openingProjectId: null }
// Fails:
{ openingTaskId: "<task>", openingProjectId: "Private budget" } // forbidden text, not an ID
{ openingTaskId: "<task>" }                                      // half of the group
```

## Acceptance criteria
- AC1: The spec records whose state the account-switch test sees, with the evidence from the code, the fixture and the test. The finding states that the app has no AT-108 fault in this case.
- AC2: `returnStateProblems()` accepts the task opening group (`openingTaskId` a full ID, `openingProjectId` a full ID or `null`), alone or with `account`, with `projectId,query`, or with both. Every other key set still fails.
- AC3: The checker fails a task opening with a forbidden text, a value that is not a full ID, only one key of the group, an extra key, a bad account, or a task ID that is not the task of the path. Unit tests in the `leak-check` project prove each case and fail on the checker of `main`.
- AC4: In the account-switch test, the task page state of tab two after the switch must equal the task opening of B: the account of B, the task of the page, and the project that B reads for the task. The account must not be the account of A. The test reads the account of A from the task opening of A before the switch.
- AC5: No file in `web/`, `api/` or `.github/` changes. The other AT-108 tests change only through the shared checker.
- AC6: `CHANGELOG.md`, `log/changelog-2026-12-12.md`, the test plan and the PR draft describe the packet. The PR draft states the `E2E` run result and proposes an `E2E` run before merge under "Follow-ups".

## Security considerations
- Auth/authz impact: none. The app does not change.
- Input handling or injection risk: none. The checker reads test data only.
- Secrets or credential handling: none.
- Data exposure or privacy impact: the packet widens an allow-list of a leak check. The widened list accepts IDs only, and only in the task opening group. The forbidden-text check runs over the whole state. The path check limits the opening to its own task page. The account-switch case compares the state with the reads of B, so a state of A fails.
- File system access impact: none.
- Network or external service impact: none. `ownTaskOpening()` reads two API routes in the browser of the test, as `visibleData()` does.
- Dependency or supply-chain impact: none. No new package.
- Security notes for reviewers/testers: the finding section states the evidence that the state belongs to B. Check that the account-switch step still fails for the state of A.

## Edge cases
- An operational task: `openingProjectId` is `null`. The checker accepts it.
- A task page entry with the board return of the same account: all three key groups. The checker accepts it.
- A Back to a task page entry of A after the switch: `dropForeignEntry()` replaces the state with `null` before the screen reads it. The task page of B then writes its own opening.
- The task opening of B can arrive after the heading shows. The test polls the state until it equals the expected state, and it fails at the timeout.

## Test guidance
- AC1 -> review of the section "Finding"
- AC2 -> `leak-check.spec.ts`: "a task opening with full IDs passes the state check"
- AC3 -> `leak-check.spec.ts`: "a task opening with data, a non-ID, a missing half or another task fails", run against the checker of `main` (it must fail there) and of this packet
- AC2, AC3, AC4 -> `tests/test_e2e_at108.py::test_task_opening_group_and_own_opening_of_b` and `test_round3_address_and_history_checks` (in `make test`)
- AC4 -> `at108-account-switch.spec.ts`, steps "tab two: the return from the known task restores the filter for A" and "tab two gets the focus", in `make e2e-dev`
- AC5 -> `git diff --stat main`
- AC6 -> review of the documents, `validate_pr.py`
- Adversarial cases beyond the edge cases. The test plan describes them.
  - An opening of another task on a task path.
  - An opening on a board path, in a recorded history write.
  - An opening group with a board return key of A but no `query`.
  - An opening with an email address as the account.

## Follow-ups
- Run `E2E` before merge for a pull request that changes `web/` or `e2e/`. DEC-39 states: "The `E2E` workflow never runs on pull requests." The reason in spec 016 (Security considerations) is: "Code from a fork never runs in it. Only a push to `main` or a person with write access can start it." The repository is public. We recommend one of these options:
  - Option A, no workflow change: a person with write access starts `E2E` by hand on the PR branch (`gh workflow run e2e.yml --ref <branch>`) before David merges. The PR draft records the run. Only branches of this repository can be the ref, so no code from a fork runs.
  - Option B, a workflow change: `E2E` also runs on `pull_request` for branches of this repository only, with a path filter on `web/**` and `e2e/**`. It stays not required. This changes DEC-39, so it needs a decision register entry first.
  - We recommend option A. It needs no decision change and keeps the DEC-39 security reason.

## Open risks
- This packet did not run `make e2e-dev`. The constraints of the packet brief forbid it. So no local run proves the 6 cases now pass. Steps after line 170 of the account-switch case did not run in the failing runs, so a later step can possibly fail.
- The account-switch check reads the expected state from the API as B. When the server gives B a wrong project, the test does not see it. The API tests of packets 019 and 043 cover the task read.

## Decision log
- 2026-12-12: the state belongs to B, so the test changes and the app does not.
- 2026-12-12: the checker accepts the task opening group in any combination with the two older groups. A list of only the four seen key sets is a narrower option. The combination rule follows the code: each group comes from a separate write path.
- 2026-12-12: the checker ties the opening to its task path, so an opening cannot travel to another entry unseen.
