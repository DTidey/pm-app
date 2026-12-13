# Test Plan: e2e-history-state

Path: `docs/test-plans/048-e2e-history-state.md`

## What changed
- `returnStateProblems()` in `e2e/tests/browser-state.ts` accepts the task opening group of packet 043 round 3: `openingTaskId` (a full ID) with `openingProjectId` (a full ID or `null`).
- Round 2: the opening always needs its `account` key. The group can also come with `projectId,query`.
- With a known path, the opening must name the task of the path. `historyWriteProblems()` and `expectNoStoredData()` pass the path.
- Round 2: the key check compares each key on its own. A key name with commas is an unknown key.
- Round 2: the state check takes a context with the signed-in account (or `null` when signed out) and the IDs that only A reads.
  - `expectSignedOut()` passes `{account: null}`.
  - `expectSignedInAs()` reads the account of the page and passes it with the hidden IDs.
  - `onlyFirstIds()` gives the hidden IDs.
- The new helper `ownTaskOpening()` reads the expected task opening of the signed-in user from the API.
- The account-switch case of AT-108 now expects the task opening of B in tab two, not `null`. It reads the account of A before the switch and checks that the state of B does not hold it.
- Round 2: the account-switch case checks the write order of tab two after the switch. It also checks every write after the switch with the account of B and the hidden IDs.
- Round 2: the history-write recorder stores the tab of each write.
- `tests/test_e2e_at108.py` (in `make test`) pinned the old allow-list line. It now pins the new checks:
  - `test_round3_address_and_history_checks` pins the key check.
  - `test_task_opening_group_and_own_opening_of_b` pins the key groups, the path check, the context and the unit tests.
  - Round 2: `test_switch_write_order_and_hidden_ids` pins the write order check, the context of the writes after the switch and the hidden IDs of each case.
- Round 3:
  - The hidden-ID check reads the board return query, decoded, in any letter case. The forbidden-text check reads the decoded state too.
  - `historyWriteProblems()` takes session phases. Every AT-108 case splits its write log into A, signed out and B.
  - `currentAccount()` and `ownTaskOpening()` require 200 answers and full IDs.
  - The account-switch case holds the task reads of tab two after the switch. It releases them with Data warehouse as the project, and it records the status of each answer.
  - `tests/test_e2e_at108.py::test_round3_hold_query_phases_and_account` pins these checks.
- Round 4 (final):
  - The packet 034 account-switch case has its steps back, with the real answer. It checks the board of B exactly: the address and the history state.
  - A separate case, "after an account switch the task opening comes from the answer to B", holds the reads and changes the project of the answer to Data warehouse.
  - Both cases release the held reads in order: the reads after the purge first, the old read last. The old read must change neither the state nor the view.
- No change in `web/`, `api/` or `.github/`.

## Acceptance tests (06)
- AT-108 (C): the 6 failing browser cases of packet 034 in `make e2e-dev`:
  - `at108-account-switch.spec.ts`
  - `at108-back-forward.spec.ts`
  - `at108-screen-signed-out.spec.ts` (both orders)
  - `at108-session-expiry.spec.ts`
  - `at108-two-tabs.spec.ts`.
- `at108-restored-tab.spec.ts` gets the hidden IDs too.

## Acceptance criteria coverage
- AC1: review of the section "Finding" in the spec.
- AC2: `leak-check.spec.ts`, "a task opening with full IDs passes the state check". Cases:
  - the group with its account, with `openingProjectId` `null`, and with a board return
  - each case with and without the signed-in context of B
  - one recorded history write on the task path, with and without the context.
- AC3: `leak-check.spec.ts`, "a task opening with data, a non-ID, a missing half or another task fails". Cases:
  - `openingProjectId` "Private budget" (a forbidden text of A)
  - `openingTaskId` "T-1" and `openingProjectId` "P-12" (display IDs, not full IDs)
  - only `openingTaskId`, only `openingProjectId`
  - an extra key `title`
  - an email address as the account, and no account
  - an opening of another task on the task path
  - a recorded history write with an opening on a board path.
- AC4: `at108-account-switch.spec.ts`:
  - step "tab two: the return from the known task restores the filter for A": the state of A holds the opening of A, and the test keeps the account of A.
  - step "tab two gets the focus": the state equals `ownTaskOpening()` of B, the account is not the account of A, and `openingProjectId` is Website relaunch.
- AC5: `git diff --stat main` lists only `e2e/tests/`, `tests/test_e2e_at108.py`, `docs/`, `.ai/`, `log/` and `CHANGELOG.md`.
- AC6: review of the documents, `validate_pr.py`.
- AC7: `leak-check.spec.ts`, "a key that joins the names of a key group with commas fails the state check". Cases:
  - `"openingProjectId,openingTaskId"` with "Private budget", with "not-an-id" and with a full ID
  - `"account,projectId,query"` with "not-an-id" and with a full ID
  - `"projectId,query"` with "Private budget"
  - a comma key next to a valid `account`
  - an empty object
  - one recorded history write with a comma key.
- AC8:
  - `leak-check.spec.ts`, "an account stamp or a task opening on a signed-out page fails the state check": `null` and an unstamped board return pass. A stamp alone, a stamped opening and a stamped board return fail.
  - `leak-check.spec.ts`, "a stamp of another account or an ID that only A reads fails the state check of B": the stamp of A alone, with an opening and with a board return fail. A hidden task ID, a hidden project ID in the opening and a hidden board project fail. The same opening without hidden IDs passes. A recorded write with the stamp of A fails for B.
- AC9: `tests/test_e2e_at108.py::test_switch_write_order_and_hidden_ids` checks the callers. `make e2e-dev` runs them.
- AC10, AC11: `at108-account-switch.spec.ts`, step "tab two gets the focus", and the final history-write check, in `make e2e-dev`.
- AC12: `make e2e-dev`. The spec section "Observed write order" holds the evidence.
- AC13, AC14: `at108-account-switch.spec.ts`, step "tab two gets the focus", in `make e2e-dev`:
  - the state and the writes of tab two stay `null` while the reads wait
  - the opening of B comes after the release and names Data warehouse
  - a task answer with status 200 comes after the purge and before the opening.
- AC15: `leak-check.spec.ts`, "an ID that only A reads in the query of a board return fails the state check of B". Cases:
  - a query with a team ID that B reads passes
  - a plain hidden ID, a percent-encoded hidden ID and an upper-case hidden ID fail on the hidden-ID rule
  - a hidden ID in a second query value fails.
- AC16: `leak-check.spec.ts`, "a write of A after the purge fails the phase check of the write log". Cases:
  - `purgeIndex()` finds the purge, and gives -1 when none follows
  - the log of A, the purge and a signed-out write passes
  - an opening of A after the purge fails, in the signed-out phase and in the phase of B
  - phases that do not start at 0, or that are out of order, fail.
- AC16 also: the six AT-108 cases in `make e2e-dev`, each with `sessionEndPhases()` or two account phases.
- AC18: `expectOldReadChangesNothing()` in both account-switch cases, in `make e2e-dev`. The view of B must first be the same over two reads.
- AC19: the step "B returns to the board from the task: the filter stays empty" checks the path `/projects/<Website relaunch>`, an empty query and the state `{account: <B>}`.
- AC17: every `expectSignedInAs()` call in `make e2e-dev` reads the account through `currentAccount()`. `tests/test_e2e_at108.py` pins the status check.

## Adversarial cases
Beyond the edge cases of the spec:
- An opening of another task on a task path. It must fail, so an opening cannot travel to another task entry.
- An opening on a board path, in a recorded history write. It must fail.
- An opening group with `projectId` but no `query`: a half board return of A. It must fail.
- An opening with an email address as the account. It must fail.
- Round 2: a key that joins the names of a key group, with forbidden text or an ID as its value. It must fail.
- Round 2: an opening of A on a page of B, with valid IDs. It must fail on the account.
- Round 3: a hidden ID in a query, percent-encoded or in upper case. It must fail.
- Round 3: a write log with phases out of order. It must fail.

## Fail first
- The round 1 pass test failed on the checker of `main` (`keys account,openingProjectId,openingTaskId` and the other key sets).
- The three round 2 tests (AC7, AC8) failed on the round 1 checker of commit `1134e82`.
- The two round 3 tests (AC15, AC16) failed on the round 2 checker of commit `77387ff`.
- Each run replaced `browser-state.ts` with the older version, ran the tests, and restored the file.
- The pins in `tests/test_e2e_at108.py` fail on the older checker in the same way.
- The account-switch step fails on `main` with the state of B (run 49030922138, line 170).

## Commands
- `PM_E2E_BASE_URL=https://127.0.0.1:9 npx playwright test --project leak-check -g "state check|history write|account stamp|task opening"` in `e2e/`. These tests start no browser and need no stack.
- A type check of `e2e/tests/*.ts` with the `tsc` of `web/` in strict mode.
- `UV_NO_SYNC=1 make lint`, `UV_NO_SYNC=1 make test`, `UV_NO_SYNC=1 make security`, `UV_NO_SYNC=1 make precommit`.
- `UV_NO_SYNC=1 make e2e-dev`. It builds the images, starts a throwaway stack and database on a free port, and removes them at the end.

## Results
- `make e2e-dev` (run `bccf09cd8146`, 2026-12-12, round 2): 37 passed, 0 failed, 0 skipped, in 2.4 minutes.
- `make e2e-dev` (run `f6aafd6fc114`, 2026-12-13, round 3): 39 passed, 0 failed, 0 skipped, in 2.5 minutes.
- `make e2e-dev` (run `b4736b625fa9`, 2026-12-13, round 4, first try): 38 passed, 2 failed. The view check after the old read compared a view that was still loading the assignee picker of B. The test now waits for a stable view first.
- `make e2e-dev` (run `9461c9f9bc4a`, 2026-12-13, round 4): 40 passed, 0 failed, 0 skipped, in 2.7 minutes.
- `make e2e-dev` (run `c62219abccac`, 2026-12-13, round 4, final, after three animation frames replaced the timer): 40 passed, 0 failed, 0 skipped, in 2.6 minutes.
- Each cleanup removed every container, network, volume, image tag and folder of its run. `make e2e-clean` after the final run found nothing left.
- The PR draft records the other results.
