# Test Plan: e2e-history-state

Path: `docs/test-plans/048-e2e-history-state.md`

## What changed
- `returnStateProblems()` in `e2e/tests/browser-state.ts` accepts the task opening group of packet 043 round 3: `openingTaskId` (a full ID) with `openingProjectId` (a full ID or `null`). The group can come alone, with `account`, with `projectId,query`, or with both.
- With a known path, the opening must name the task of the path. `historyWriteProblems()` and `expectNoStoredData()` pass the path.
- The new helper `ownTaskOpening()` reads the expected task opening of the signed-in user from the API.
- The account-switch case of AT-108 now expects the task opening of B in tab two, not `null`. It reads the account of A before the switch and checks that the state of B does not hold it.
- `tests/test_e2e_at108.py` (in `make test`) pinned the old allow-list line. `test_round3_address_and_history_checks` now pins the key set check. The new `test_task_opening_group_and_own_opening_of_b` pins the key groups, the path check, `ownTaskOpening()` and the account-switch checks. Both fail on the checker of `main`.
- No change in `web/`, `api/` or `.github/`.

## Acceptance tests (06)
- AT-108 (C): the 6 failing browser cases of packet 034 in `make e2e-dev`:
  - `at108-account-switch.spec.ts`
  - `at108-back-forward.spec.ts`
  - `at108-screen-signed-out.spec.ts` (both orders)
  - `at108-session-expiry.spec.ts`
  - `at108-two-tabs.spec.ts`.

## Acceptance criteria coverage
- AC1: review of the section "Finding" in the spec.
- AC2: `leak-check.spec.ts`, "a task opening with full IDs passes the state check". It covers the group alone, with `openingProjectId` `null`, with `account`, with a board return, with both, and one recorded history write on the task path.
- AC3: `leak-check.spec.ts`, "a task opening with data, a non-ID, a missing half or another task fails". Cases:
  - `openingProjectId` "Private budget" (a forbidden text of A)
  - `openingTaskId` "T-1" and `openingProjectId` "P-12" (display IDs, not full IDs)
  - only `openingTaskId`, only `openingProjectId`
  - an extra key `title`
  - an opening of another task on the task path
  - a recorded history write with an opening on a board path.
- AC4: `at108-account-switch.spec.ts`:
  - step "tab two: the return from the known task restores the filter for A": the state of A holds the opening of A, and the test keeps the account of A.
  - step "tab two gets the focus": the state equals `ownTaskOpening()` of B, the account is not the account of A, and `openingProjectId` is Website relaunch.
- AC5: `git diff --stat main` lists only `e2e/tests/`, `tests/test_e2e_at108.py`, `docs/`, `.ai/`, `log/` and `CHANGELOG.md`.
- AC6: review of the documents, `validate_pr.py`.

## Adversarial cases
Beyond the edge cases of the spec:
- An opening of another task on a task path. It must fail, so an opening cannot travel to another task entry.
- An opening on a board path, in a recorded history write. It must fail.
- An opening group with `projectId` but no `query`: a half board return of A. It must fail.
- An opening with an email address as the account. It must fail.

## Fail first
- The new pass test fails on the checker of `main` (`keys account,openingProjectId,openingTaskId` and the other key sets). The run replaced `browser-state.ts` with the `main` version, ran the test, and restored the file.
- The account-switch step fails on `main` with the state of B (run 49030922138, line 170).

## Commands
- `PM_E2E_BASE_URL=https://127.0.0.1:9 npx playwright test --project leak-check -g "state check|history write|account stamp|task opening"` in `e2e/`. These tests start no browser and need no stack.
- A type check of `e2e/tests/*.ts` with the `tsc` of `web/` in strict mode.
- `UV_NO_SYNC=1 make lint`, `UV_NO_SYNC=1 make test`, `UV_NO_SYNC=1 make security`, `UV_NO_SYNC=1 make precommit`.
- `make e2e-dev`: not run in this packet, because the constraints of the packet brief forbid it. The PR draft records this. A person with write access must run it before merge.

## Results
The PR draft records the results.
