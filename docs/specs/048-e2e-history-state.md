# E2E history state check: accept the task opening of packet 043

**Spec file:** `docs/specs/048-e2e-history-state.md`  
**Spec slug:** e2e-history-state  
**Status:** Done  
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
8. The run evidence (rounds 2 and 3). The test records every history write of tab two after the switch, and each read of the task by tab two. The section "Observed write order" gives the sequence from the `make e2e-dev` run.
9. Round 3: the test holds the task reads of tab two after the switch. While they wait, the state of tab two stays `null`. The test then releases them with Data warehouse as the project. The opening of B names Data warehouse, so it comes from the answer to B and not from the memory of A.

### Observed write order
Round 4: the final local `make e2e-dev` run of 2026-12-13 (run `c62219abccac`) printed these lines. Run `9461c9f9bc4a` printed the same lines before the timer change. The first line is the packet 034 case with the real answer. The second line is the separate case with Data warehouse.

```text
writes replaceState /tasks/<id> null | replaceState /tasks/<id> account+openingProjectId+openingTaskId (account B); released after write 1; held reads [{"requested":0,"outcome":"continued"},{"requested":1,"outcome":"continued"},{"requested":1,"outcome":"continued"}]; task reads [{"requested":1,"answered":1,"status":200},{"requested":1,"answered":1,"status":200},{"requested":0,"answered":2,"status":200}]
writes replaceState /tasks/<id> null | replaceState /tasks/<id> account+openingProjectId+openingTaskId (account B); released after write 1; held reads [{"requested":0,"outcome":"fulfilled 200"},{"requested":1,"outcome":"fulfilled 200"},{"requested":1,"outcome":"fulfilled 200"}]; task reads [{"requested":1,"answered":1,"status":200},{"requested":1,"answered":1,"status":200},{"requested":0,"answered":2,"status":200}]
```

How to read the round 4 lines:
- The two reads after the purge (`requested` 1) end first, with status 200, before the opening (`answered` 1).
- The old read from before the purge (`requested` 0) ends last, after the opening (`answered` 2). No write follows it, and the state and the view stay the same.
- In the packet 034 case, the opening names Website relaunch. In the separate case, it names Data warehouse, the project of the changed answer.

The round 3 run printed the line below. Its notes follow it.
The local `make e2e-dev` run of 2026-12-13 (run `f6aafd6fc114`, round 3) printed this line:

```text
account switch: tab two after the switch: writes replaceState /tasks/<id> null | replaceState /tasks/<id> account+openingProjectId+openingTaskId (account B); released after write 1; held reads [{"requested":0,"outcome":"fulfilled 200"},{"requested":1,"outcome":"fulfilled 200"},{"requested":1,"outcome":"fulfilled 200"}]; task reads [{"requested":0,"answered":1,"status":200},{"requested":1,"answered":1,"status":200},{"requested":1,"answered":1,"status":200}]
```

How to read it:
- `requested` and `answered` count the writes of tab two after the switch at the request and at the answer of each task read.
- Write 0 is the purge: `replaceState` of `null` on the task path.
- The test held every task read. It released them when tab two had one write, the purge (`released after write 1`). While they waited, the state of tab two was `null`.
- Write 1 is the task opening of B, with the account of B. It names Data warehouse, the project of the released answer. No write comes between the two.
- Two task reads start after the purge (`requested` 1) and answer with status 200 before the opening (`answered` 1). These are the task loads of the new task page of B.
- One task read starts before the purge (`requested` 0). It is the focus refresh of the old page of A, with the session cookie of B. It answers only after the purge.
- That early read is the known gap of packet 029 (PM-23 A). The frame check of the test found no frame with data of A (`frames ... before the switch check: 0,0`).
- The round 2 run (`bccf09cd8146`, 2026-12-12) showed the same order without the hold.

What changes the outcome:
- A state with the account of A, or a key of the board return of A (`projectId`, `query`), still fails the account-switch step.
- A state with a project that B reads differently still fails, because the test compares `openingProjectId` with the task read of B.
- Round 2: an opening of A that a regression stamps again with the account of B fails too. The write order then has no purge before the opening, or no task read of B between them.
- Round 3: such a regression also writes before the release, or it writes Website relaunch and not Data warehouse. Each case fails.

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
- Round 2, `e2e/tests/browser-state.ts`:
  - The key check compares each key on its own.
  - The state check takes a context: the path, the signed-in account (or `null` when signed out) and the IDs that the account cannot read.
  - `expectSignedOut()` and `expectSignedInAs()` pass the context. The new helper `onlyFirstIds()` gives the IDs that only A reads.
  - The history-write recorder keeps the tab of each write.
- `e2e/tests/at108-account-switch.spec.ts`: the step "tab two gets the focus" accepts only the task opening of B. Round 2: it checks the write order of tab two, and the writes after the switch with the account of B.
- Round 2: `at108-back-forward`, `at108-restored-tab`, `at108-session-expiry` and `at108-two-tabs` pass the IDs that only A reads to `expectSignedInAs()`.
- Round 3, `e2e/tests/browser-state.ts`:
  - The hidden-ID check also reads each key and value of the board return query, decoded, in any letter case.
  - The forbidden-text check also reads the decoded state.
  - `historyWriteProblems()` takes session phases. `sessionEndPhases()` and `purgeIndex()` build them.
  - `currentAccount()` reads the account, and it requires a 200 answer with a full ID. `ownTaskOpening()` requires 200 answers too.
- Round 3: the account-switch case holds the task reads of tab two after the switch, and releases them with another project. It records the status of each answer.
- Round 4: the packet 034 account-switch case releases the held reads with the real answer, and its steps stay as in packet 034. A separate case releases them with another project. Both cases release the reads after the purge first, and the old read last.
- Round 3: every AT-108 case checks its write log in session phases: A, signed out, then B.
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
- `returnStateProblems(state, forbidden, context?)` in `e2e/tests/browser-state.ts`. The context is `{path?, account?, hidden?}`. The rules:
  - A state is `null`, or an object with one or more of these key groups: `account`, `projectId` with `query`, and `openingTaskId` with `openingProjectId`.
  - Round 2: the check compares each key on its own. A key that is not one of the five names fails. A group with only some of its keys fails. An empty object fails.
  - `account` is a full ID.
  - `projectId` is a full ID, and `query` is a page query of known keys and values (unchanged).
  - `openingTaskId` is a full ID. `openingProjectId` is a full ID or `null`.
  - Round 2: a task opening always comes with an `account` key. The app writes it only on a signed-in page, so `withAccount()` always stamps it.
  - Round 3: the checker does not accept an opening without `account` when the session is unknown. The brief lists the most that the checker can accept, not the shapes that it must accept.
  - With a known `path`, `openingTaskId` must name the task of the path: `/tasks/<openingTaskId>`.
  - Round 2: with `account: null` (a signed-out page), an `account` key fails, and a task opening fails.
  - Round 2: with a known account, an `account` key with another value fails.
  - Round 2: an ID in `hidden` fails in `openingTaskId`, `openingProjectId` or `projectId`.
  - Round 3: an ID in `hidden` also fails in the `query` text and in each key and value of the query. `URLSearchParams` decodes them, and the check decodes once more. The match ignores the letter case.
  - The forbidden texts still fail anywhere in the state. Round 3: the check reads the raw and the decoded state text.
- `historyWriteProblems(writes, forbidden, known?)` passes the path of each write. `known` is one context for every write, or a list of phases.
- Round 3: a phase is `{from, context}`. It covers the writes from index `from` until the next phase. The phases start at 0 in ascending order.
- Round 3: `purgeIndex(writes, from)` returns the first `replaceState` of a `null` state at index `from` or later, or -1.
- Round 3: `sessionEndPhases(writes, first, endFrom, second?)` returns these phases:
  - from 0: the account of A
  - from the purge after `endFrom`: `account: null`
  - from `second.from`, when B signs in later: the account of B and the IDs that only A reads.
- `expectNoStoredData(page, forbidden, context?)` passes the path of the page and the context.
- Round 2: `expectSignedOut()` passes `{account: null}`. `expectSignedInAs(page, person, forbidden, hidden?)` reads the account with `GET /api/v1/me` and passes it with `hidden`.
- Round 2: `onlyFirstIds(first, second)` returns the project and task IDs that A reads and B does not read.
- Round 2: `recordHistoryWrites()` stores the tab (`page`) of each write.
- `ownTaskOpening(page)`: in-page reads of `GET /api/v1/me` and `GET /api/v1/tasks/<id>`, without the interaction marker. It returns `{account, openingTaskId, openingProjectId}` of the signed-in user. Round 3: each read must answer 200, and each value must be a full ID or `null` for the project.
- Round 3: `currentAccount(page)` reads `GET /api/v1/me`. It requires the status 200 and a full ID. `expectSignedInAs()` uses it.

### Inputs / outputs
- Input: a history state and, possibly, its context.
- Output: a list of problems. An empty list passes.
- Error handling: none. A problem is a string that names the key and the value.

### Examples
```ts
// Passes on /tasks/<task> for B:
{ account: "<B>", openingTaskId: "<task>", openingProjectId: "<project>" }
{ account: "<B>", projectId: "<project>", query: "team=<team>", openingTaskId: "<task>", openingProjectId: null }
// Fails:
{ account: "<B>", openingTaskId: "<task>", openingProjectId: "Private budget" } // not an ID
{ account: "<B>", openingTaskId: "<task>" }                                      // half of the group
{ openingTaskId: "<task>", openingProjectId: "<project>" }                       // no account
{ "openingProjectId,openingTaskId": "Private budget" }                           // unknown key
{ account: "<A>", openingTaskId: "<task>", openingProjectId: "<project>" }       // for B: account of A
```

## Acceptance criteria
- AC1: The spec records whose state the account-switch test sees, with the evidence from the code, the fixture and the test. The finding states that the app has no AT-108 fault in this case.
- AC2: `returnStateProblems()` accepts the task opening group with its `account`, with or without `projectId,query`. In the group, `openingTaskId` is a full ID, and `openingProjectId` is a full ID or `null`. Every other key set still fails.
- AC3: The checker fails a task opening in each of these cases. Unit tests in the `leak-check` project prove each case and fail on the checker of `main`.
  - A forbidden text, or a value that is not a full ID.
  - Only one key of the group, or an extra key.
  - A bad account, or no account.
  - A task ID that is not the task of the path.
- AC4: In the account-switch test, the state of the task page of tab two after the switch must equal the task opening of B. The test checks these parts:
  - The account is the account of B. It is not the account of A, which the test reads before the switch.
  - The task is the task of the page.
  - The project is the project that B reads for the task.
- AC5: No file in `web/`, `api/` or `.github/` changes. The other AT-108 tests change only through the shared checker and the context that they pass to it.
- AC6: `CHANGELOG.md`, `log/changelog-2026-12-12.md`, the test plan and the PR draft describe the packet. The PR draft states the `E2E` run result and proposes an `E2E` run before merge under "Follow-ups".
- AC7: The key check compares each key on its own, not a joined list. A key name that holds commas fails, whatever its value. Unit tests in the `leak-check` project prove it with forbidden text and with values that are not IDs.
- AC8: The state check knows the session of the page. These cases fail, and unit tests in the `leak-check` project prove each one:
  - On a signed-out page: an account stamp or a task opening.
  - On a signed-in page: an account stamp of another account.
  - An ID that only A reads in a state on a page of B.
- AC9: The signed-out checks of every AT-108 case pass `{account: null}`. Every `expectSignedInAs()` call for B passes the IDs that only A reads.
- AC10: The account-switch test records the history writes of tab two after the switch. The order must be:
  - first, the purge: a write of `null`
  - then a read of the task by tab two, which starts after the purge and answers before the opening write
  - then the write of the task opening of B.
- AC11: Every write before the opening of B is `null`. Every history write after the switch holds only the account of B and no ID that only A reads.
- AC12: A local `make e2e-dev` run passes every test. The spec records the observed write order of tab two as the evidence for the finding.
- AC13: Both account-switch cases hold each read of the known task in the tab of A after the switch. While the reads wait, the state and every write of that tab are `null`. Round 4: a separate case proves the source of the opening:
  - It releases the reads with the real answer for B, but with Data warehouse as the project.
  - The opening of B comes after the release, and it names Data warehouse.
  - The packet 034 case releases the reads with the real answer, so its steps stay as in packet 034.
- AC14: The write-order evidence records the status of each task answer. Only a 200 answer counts as the load of B.
- AC15: An ID that only A reads fails in the `query` of a board return: plain, percent-encoded or in upper case. Unit tests in the `leak-check` project prove each form.
- AC16: Every AT-108 case checks its write log in phases. The writes of A have the account of A. The writes after the purge have `account: null`. The writes of B have the account of B and the IDs that only A reads. A unit test proves that a write of A after the purge fails.
- AC17: `currentAccount()` and `ownTaskOpening()` require a 200 answer and full IDs. An error answer fails the check and never switches it off.
- AC18: Round 4: the test releases the held reads in order. These rules apply:
  - First, the reads that start after the purge. The opening of B follows them.
  - Last, the old read that starts before the purge. After it ends and the page paints three times, the writes, the history state and the view stay the same.
- AC19: Round 4: in the packet 034 case, B returns to the board of Website relaunch with clean filters. The address is `/projects/<Website relaunch>` with no query. The history state of the new board entry is exactly `{account: <B>}`.

## Security considerations
- Auth/authz impact: none. The app does not change.
- Input handling or injection risk: none. The checker reads test data only.
- Secrets or credential handling: none.
- Data exposure or privacy impact: the packet widens an allow-list of a leak check. The changes keep the check strict:
  - The widened list accepts IDs only, and only in the task opening group.
  - The forbidden-text check runs over the whole state.
  - The path check limits the opening to its own task page.
  - Round 2: the check compares each key on its own, so a crafted key name cannot match an allowed set.
  - Round 2: a signed-out page and a page of B fail on the stamp or the opening of A.
  - The account-switch case compares the state with the reads of B, and it proves the write order.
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
- AC7 -> `leak-check.spec.ts`: "a key that joins the names of a key group with commas fails the state check"
- AC8 -> `leak-check.spec.ts`: "an account stamp or a task opening on a signed-out page fails the state check" and "a stamp of another account or an ID that only A reads fails the state check of B"
- AC9 -> `tests/test_e2e_at108.py::test_switch_write_order_and_hidden_ids`, and the AT-108 cases in `make e2e-dev`
- AC10, AC11 -> `at108-account-switch.spec.ts`, step "tab two gets the focus", in `make e2e-dev`
- AC12 -> `make e2e-dev`, and the section "Observed write order"
- AC13, AC14 -> `at108-account-switch.spec.ts`, step "tab two gets the focus" and the case "after an account switch the task opening comes from the answer to B", in `make e2e-dev`
- AC18 -> `expectOldReadChangesNothing()` in both account-switch cases, in `make e2e-dev`
- AC19 -> `at108-account-switch.spec.ts`, step "B returns to the board from the task: the filter stays empty", in `make e2e-dev`
- AC15 -> `leak-check.spec.ts`: "an ID that only A reads in the query of a board return fails the state check of B"
- AC16 -> `leak-check.spec.ts`: "a write of A after the purge fails the phase check of the write log", and the six AT-108 cases in `make e2e-dev`
- AC17 -> `make e2e-dev` (every `expectSignedInAs()` call) and `tests/test_e2e_at108.py::test_round3_hold_query_phases_and_account"
- AC6 -> review of the documents, `validate_pr.py`
- Adversarial cases beyond the edge cases. The test plan describes them.
  - An opening of another task on a task path.
  - An opening on a board path, in a recorded history write.
  - An opening group with a board return key of A but no `query`.
  - An opening with an email address as the account.
  - Round 2: a key that joins the names of a key group, with a forbidden text or an ID as its value.
  - Round 2: an empty state object.
  - Round 3: an ID that only A reads in a board return query, percent-encoded or in upper case.
  - Round 3: a log with phases in the wrong order, or a first phase that does not start at 0.

## Follow-ups
- F4, F5 and F6 (refer to "Open risks"): David moved them out of the final round 4. A follow-up packet can close each one in the checker or the test.
- Run `E2E` before merge for a pull request that changes `web/` or `e2e/`. DEC-39 states: "The `E2E` workflow never runs on pull requests." The reason in spec 016 (Security considerations) is: "Code from a fork never runs in it. Only a push to `main` or a person with write access can start it." The repository is public. We recommend one of these options:
  - Option A, no workflow change: a person with write access starts `E2E` by hand on the PR branch (`gh workflow run e2e.yml --ref <branch>`) before David merges. The PR draft records the run. Only branches of this repository can be the ref, so no code from a fork runs.
  - Option B, a workflow change: `E2E` also runs on `pull_request` for branches of this repository only, with a path filter on `web/**` and `e2e/**`. It stays not required. This changes DEC-39, so it needs a decision register entry first.
  - We recommend option A. It needs no decision change and keeps the DEC-39 security reason.

## Open risks
- Local `make e2e-dev` runs passed: 37 tests in round 2, 39 tests in round 3 and 40 tests in round 4. The `E2E` workflow on GitHub did not run on this branch. A run on a cold runner can possibly differ (packet 022).
- Round 3: the held reads got a constructed answer, so the later steps of tab two followed Data warehouse. Round 4 moves the constructed answer into a separate case. The packet 034 case gets the real answer again.
- F4 (`e2e/tests/at108-account-switch.spec.ts:536`): the write order checks only the first and the last task-page write exactly.
- F5 (`e2e/tests/browser-state.ts:180`): a tab character inside an ID escapes the hidden-ID check.
- F6 (`e2e/tests/browser-state.ts:138`): the signed-out check accepts a board return with no account.
- The write order depends on the order of the DevTools events of one tab: the binding calls of the history writes and the network events. Playwright gives them in the order of the page.
- The account-switch check reads the expected state from the API as B. When the server gives B a wrong project, the test does not see it. The API tests of packets 019 and 043 cover the task read.

## Decision log
- 2026-12-12: the state belongs to B, so the test changes and the app does not.
- 2026-12-12: the checker accepts the task opening group in any combination with the two older groups. A list of only the four seen key sets is a narrower option. The combination rule follows the code: each group comes from a separate write path.
- 2026-12-12: the checker ties the opening to its task path, so an opening cannot travel to another entry unseen.
- 2026-12-12 (round 2): a task opening without an account fails always. The app writes an opening only on a signed-in page, so `withAccount()` always stamps it.
- 2026-12-12 (round 2): the write order uses the tab of each write and the task reads of tab two. A regression that stamps the opening of A again with the account of B has no task read between the purge and the opening.
- 2026-12-12 (round 2): the generalising search found no other comparison of a joined key list or joined values in `e2e/tests/`. The other `join()` calls build page text for a text search.
- 2026-12-13 (round 3): the hold changes the project of the released answer to Data warehouse. B reads it, and the opening of A names Website relaunch. So the written project proves that the opening comes from the answer to B.
- 2026-12-13 (round 3): the hold gets the real answer with an in-page read that carries a test header. A Node-side read fails, because Node does not trust the throwaway CA of the run.
- 2026-12-13 (round 3): the phases start at the purge write, not at the sign-out action. A navigation of A before the purge legitimately carries the account of A.
- 2026-12-13 (round 3): addresses get no hidden-ID check. An address of an entry of A legitimately holds the IDs of A, and DEC-29.5 allows IDs in addresses.
- 2026-12-13 (round 4, final): the packet 034 steps of the account-switch case stay as they were, with the real answer. The constructed answer moves into a separate case.
- 2026-12-13 (round 4): the old read from before the purge goes last. So the test proves that a late answer of the old page changes nothing.
- 2026-12-13 (round 4): F4, F5 and F6 stay open by the decision of David. F1 stays as it is, because the account requirement is stricter.
