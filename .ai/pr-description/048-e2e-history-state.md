## Summary
- Since packet 043 (PR #80, merge `2926bf5`), every `E2E` run on `main` fails 6 AT-108 tests. The last green run was on `3a86861`.
- Cause: the task page of packet 043 round 3 merges `openingTaskId` and `openingProjectId` into its history entry. The history checker of `e2e/tests/browser-state.ts` allowed only `account`, `projectId` and `query`.
- Finding (account switch): the state that tab two holds after the switch is the own state of B, with IDs that B reads. So the app has no AT-108 fault, and the app does not change.
- Run evidence: in the tab of A, the purge writes `null` first. The test holds the task reads of that tab, and the state stays `null` while they wait. It releases the reads after the purge first. Only then does the task page of B write its opening, with the account of B. The old read from before the purge goes last and changes nothing. The spec section "Observed write order" gives the recorded lines.
- The packet 034 account-switch case keeps its steps and the real answer. B returns to the board of Website relaunch with clean filters. A separate case changes the project of the answer to Data warehouse, and the opening of B names Data warehouse.
- `returnStateProblems()` accepts the task opening group with full IDs, always with its `account`, on its own task path.
- Round 2 fixes of the checker:
  - It compares each key on its own, so a key name with commas fails.
  - On a signed-out page, an account stamp or a task opening fails.
  - On a page of B, the stamp of another account fails, and an ID that only A reads fails.
- The account-switch case checks the write order of tab two and the account of every write after the switch.
- Round 3 fixes:
  - The hidden-ID check reads the decoded board return query, in any letter case.
  - Every AT-108 case checks its write log in session phases: A, signed out from the purge, then B.
  - The account read requires a 200 answer with a full ID.
  - Only 200 task answers count as the load of B.
- New unit tests in the `leak-check` project. `tests/test_e2e_at108.py` pins the new checks. No change in `web/`, `api/` or `.github/`. No new dependency.

## Spec
- Spec: `docs/specs/048-e2e-history-state.md`
- Test plan: `docs/test-plans/048-e2e-history-state.md`
- PR draft path: `.ai/pr-description/048-e2e-history-state.md`
- Requirements covered:
  - AT-108 (C) and AC-29 (C)
  - DEC-29.5 (C): return state holds IDs only
  - DEC-38 and DEC-39 (C): only the Playwright tests change, not the workflow.

## Acceptance Criteria
- [x] AC1: The spec records whose state the account-switch test sees, with the evidence from the code, the fixture and the test. The finding states that the app has no AT-108 fault in this case.
- [x] AC2: `returnStateProblems()` accepts the task opening group with its `account`, with or without `projectId,query`. In the group, `openingTaskId` is a full ID, and `openingProjectId` is a full ID or `null`. Every other key set still fails.
- [x] AC3: The checker fails a task opening in each of these cases. Unit tests in the `leak-check` project prove each case and fail on the checker of `main`.
  - A forbidden text, or a value that is not a full ID.
  - Only one key of the group, or an extra key.
  - A bad account, or no account.
  - A task ID that is not the task of the path.
- [x] AC4: In the account-switch test, the state of the task page of tab two after the switch must equal the task opening of B. The test checks these parts:
  - The account is the account of B. It is not the account of A, which the test reads before the switch.
  - The task is the task of the page.
  - The project is the project that B reads for the task.
- [x] AC5: No file in `web/`, `api/` or `.github/` changes. The other AT-108 tests change only through the shared checker and the context that they pass to it.
- [x] AC6: `CHANGELOG.md`, `log/changelog-2026-12-12.md`, the test plan and the PR draft describe the packet. The PR draft states the `E2E` run result and proposes an `E2E` run before merge under "Follow-ups".
- [x] AC7: The key check compares each key on its own, not a joined list. A key name that holds commas fails, whatever its value. Unit tests in the `leak-check` project prove it with forbidden text and with values that are not IDs.
- [x] AC8: The state check knows the session of the page. These cases fail, and unit tests in the `leak-check` project prove each one:
  - On a signed-out page: an account stamp or a task opening.
  - On a signed-in page: an account stamp of another account.
  - An ID that only A reads in a state on a page of B.
- [x] AC9: The signed-out checks of every AT-108 case pass `{account: null}`. Every `expectSignedInAs()` call for B passes the IDs that only A reads.
- [x] AC10: The account-switch test records the history writes of tab two after the switch. The order must be:
  - first, the purge: a write of `null`
  - then a read of the task by tab two, which starts after the purge and answers before the opening write
  - then the write of the task opening of B.
- [x] AC11: Every write before the opening of B is `null`. Every history write after the switch holds only the account of B and no ID that only A reads.
- [x] AC12: A local `make e2e-dev` run passes every test. The spec records the observed write order of tab two as the evidence for the finding.
- [x] AC13: Both account-switch cases hold each read of the known task in the tab of A after the switch. While the reads wait, the state and every write of that tab are `null`. Round 4: a separate case proves the source of the opening:
  - It releases the reads with the real answer for B, but with Data warehouse as the project.
  - The opening of B comes after the release, and it names Data warehouse.
  - The packet 034 case releases the reads with the real answer, so its steps stay as in packet 034.
- [x] AC14: The write-order evidence records the status of each task answer. Only a 200 answer counts as the load of B.
- [x] AC15: An ID that only A reads fails in the `query` of a board return: plain, percent-encoded or in upper case. Unit tests in the `leak-check` project prove each form.
- [x] AC16: Every AT-108 case checks its write log in phases. The writes of A have the account of A. The writes after the purge have `account: null`. The writes of B have the account of B and the IDs that only A reads. A unit test proves that a write of A after the purge fails.
- [x] AC17: `currentAccount()` and `ownTaskOpening()` require a 200 answer and full IDs. An error answer fails the check and never switches it off.
- [x] AC18: Round 4: the test releases the held reads in order. These rules apply:
  - First, the reads that start after the purge. The opening of B follows them.
  - Last, the old read that starts before the purge. After it ends and the page paints three times, the writes, the history state and the view stay the same.
- [x] AC19: Round 4: in the packet 034 case, B returns to the board of Website relaunch with clean filters. The address is `/projects/<Website relaunch>` with no query. The history state of the new board entry is exactly `{account: <B>}`.

## Security Review
- [x] Security considerations were reviewed and updated in the linked spec
- [x] No meaningful security impact
- [ ] Auth/authz behavior changed
- [ ] Secrets or credential handling changed
- [ ] Input validation, data exposure, file access, network access, or dependencies changed
- Reviewer focus:
  - the evidence in the spec sections "Finding" and "Observed write order" that the state belongs to B
  - the widened allow-list accepts IDs only, in the opening group only, with its account, on its own task path
  - the checks still fail for any stamp or opening of A on a page of B or on a signed-out page.

## Validation
- [x] `UV_NO_SYNC=1 make lint`
- [x] `UV_NO_SYNC=1 make test`
- [x] `UV_NO_SYNC=1 make security`
- [x] `UV_NO_SYNC=1 make precommit`
- [x] `make e2e-dev`
- Results:
  - `make lint`: ruff, ruff format (563 files), mypy (326 files), import-linter (4 contracts kept), tsc and ESLint pass.
  - `make test`: pytest 3513 passed, 0 skipped. Vitest 630 passed in 29 files. The web build and the no-eval check pass. The counts include packet 046 from `main`.
  - `make security`: Bandit, pip-audit and npm audit (web and e2e) report no finding.
  - `make precommit`: ruff and ruff-format pass.
  - `make e2e-dev`, round 4 final (run `c62219abccac`, 2026-12-13): 40 passed, 0 failed, 0 skipped, in 2.6 minutes. Both account-switch cases pass.
  - `make e2e-dev`, round 4 (run `9461c9f9bc4a`): 40 passed. The first round 4 try (run `b4736b625fa9`) had 38 passed and 2 failed, before the stable-view wait.
  - `make e2e-dev`, rounds 2 and 3: 37 and 39 passed.
  - `make e2e-clean` ran after the final run. No `pm-app-e2e-*` container of another job existed, and nothing was left to remove.
  - The first `make test` of round 4 failed 1 test: `test_tests_use_roles_and_no_sleep` forbids `setTimeout` in `e2e/tests/`. Three animation frames replace the timer.
  - The checker tests of the `leak-check` project pass without a stack: 11 passed.
  - A strict `tsc` check of `e2e/tests/*.ts` passes.
  - `.github/scripts/validate_pr.py` passes on this draft.

## GitHub Checks
- Required checks for `main`:
  - `test`
  - `analyze (python)`
  - `analyze (javascript-typescript)`
  - `analyze (actions)`
  - `Validate PR title`
- `E2E` is not a required check, and it does not run on pull requests (DEC-39).

## Changelog
- [x] Add to `CHANGELOG.md` under `## Unreleased` if the change needs a note before the next explicit release.

## Follow-ups
- F4, F5 and F6 from the Codex review of `a5f0374` and F3 from the Codex review of `046f8f1` stay open by the decision of David. A follow-up packet can close each one:
  - F4 (`e2e/tests/at108-account-switch.spec.ts:536`): only the first and the last task-page write are checked exactly.
  - F5 (`e2e/tests/browser-state.ts:180`): a tab character inside an ID escapes the hidden-ID check.
  - F6 (`e2e/tests/browser-state.ts:138`): the signed-out checker accepts a board return with no account.
  - F3 (`e2e/tests/at108-account-switch.spec.ts:424` and `:524`): give the old read a different answer, for example Website relaunch. Then record if the request completes or the page cancels it. Accept both results.
- Run `E2E` before merge for a pull request that changes `web/` or `e2e/`. Packet 043 broke `E2E`, and no pull request showed it. DEC-39 states: "The `E2E` workflow never runs on pull requests." The reason in spec 016 is: "Code from a fork never runs in it. Only a push to `main` or a person with write access can start it."
  - Option A, no workflow change: a person with write access starts `E2E` by hand on the PR branch (`gh workflow run e2e.yml --ref <branch>`) before David merges. The PR draft records the run. Only branches of this repository can be the ref, so no code from a fork runs.
  - Option B, a workflow change: `E2E` also runs on `pull_request` for branches of this repository only, with a path filter on `web/**` and `e2e/**`. It stays not required. This changes DEC-39, so it needs a decision register entry first.
  - We recommend option A. It needs no decision change and keeps the DEC-39 security reason.

## Parallel packets
- Packet 046 (PR #84) merged into `main`. This branch merged `origin/main` at `0a1702a` with a merge commit. The 2026-12-12 log keeps both sides, with the entries of `main` first.
- Packet 047 can change `web/src/Board*`. No overlap.
- When `CHANGELOG.md` or `log/changelog-2026-12-12.md` conflict, the packet that merges second merges `main` and keeps both entries.

## Review round 2 (Codex review of `1134e82`)
- Finding 1: the key check compared a joined key list. A key named `"openingProjectId,openingTaskId"` matched an allowed set and skipped the value checks. The check now compares each key on its own. The generalising search found no other comparison of a joined key list in `e2e/tests/`.
- Finding 2: the shared check accepted an opening of A on a signed-out page and on a page of B. The check now takes the session of the page and the IDs that only A reads.
- Finding 3: the account-switch case now proves which load wrote the state, with the write order of tab two.
- Finding 4: `make e2e-dev` ran and passed. The brief of round 1 forbade the run by mistake.
- STE: the long sentences of AC3, AC4 and the evidence note are now short sentences and lists.

## Review round 3 (Codex review of `77387ff`)
- Finding 1: the write order counted every task answer, also an error. The test now counts only 200 answers. It holds the task reads of tab two and releases them with another project, so the opening must come from the answer to B.
- Finding 2: an ID that only A reads passed inside the board return query. The check now reads each decoded key and value, in any letter case.
- Finding 3: the sign-out, expiry and screen 401 cases checked their write logs without a session. Each case now checks its log in phases, from the purge on with `account: null`.
- Finding 4: an error answer of `/me` switched the account check off. `currentAccount()` now requires a 200 answer and a full ID. `ownTaskOpening()` follows the same rule.
- Not changed: the checker still requires `account` with every opening. The spec states why.
- Generalising checks:
  - Every network event that the AT-108 cases use as evidence checks its status. The screen 401 case already counts only 401 answers.
  - The forbidden-text check reads the decoded state text too. The address check already decodes each address.
  - Every `historyWriteProblems()` call in the six AT-108 cases now passes phases.

## Review round 4 (Codex review of `a5f0374`, final round)
- F2: the packet 034 account-switch case has its steps back, with the real answer. B returns to `/projects/<Website relaunch>` with no query, and the board entry holds exactly `{account: <B>}`. The changed answer with Data warehouse is a separate case.
- F3: both cases release the held reads in order. The reads after the purge go first. The old read from before the purge goes last, and the test checks that it changes neither the history state nor the view.
- F1 stays as it is: the checker requires the account with every opening. F4, F5 and F6 are open risks and follow-ups.

## Open Risks
- Local `make e2e-dev` runs passed in rounds 2, 3 and 4. The `E2E` workflow on GitHub did not run on this branch. A run on a cold runner can possibly differ (packet 022).
- The separate case gets a constructed answer: the real body for B, with Data warehouse as the project. The packet 034 case gets the real answer.
- F4 (`e2e/tests/at108-account-switch.spec.ts:536`): only the first and the last task-page write are checked exactly.
- F5 (`e2e/tests/browser-state.ts:180`): a tab character inside an ID escapes the hidden-ID check.
- F6 (`e2e/tests/browser-state.ts:138`): the signed-out checker accepts a board return with no account.
- F3 (`e2e/tests/at108-account-switch.spec.ts:424` and `:524`): in the separate case, the old read of A gets the same Data warehouse answer that B already shows. Thus the test cannot prove that the old read has no effect. Also, the completion check accepts a cancelled request.
- Before the old read goes, the test waits until the view of B is the same over two reads, 250 milliseconds apart. A slower page load can possibly change the view after that wait.
- The write order depends on the order of the DevTools events of one tab. Playwright gives them in the order of the page.
- The account-switch check reads the expected state from the API as B. A wrong project in the task read of B is not visible to it. The API tests of packets 019 and 043 cover the task read.
- The run shows one task read of the old page of A after the switch, with the cookie of B. This is the known gap of packet 029. The frame check found no frame with data of A.
