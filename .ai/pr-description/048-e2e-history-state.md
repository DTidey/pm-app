## Summary
- Since packet 043 (PR #80, merge `2926bf5`), every `E2E` run on `main` fails 6 AT-108 tests. The last green run was on `3a86861`.
- Cause: the task page of packet 043 round 3 merges `openingTaskId` and `openingProjectId` into its history entry. The history checker of `e2e/tests/browser-state.ts` allowed only `account`, `projectId` and `query`.
- Finding (account switch): the state that tab two holds after the switch is the own state of B, with IDs that B reads. The purge sets the entry to `null`, and the fresh task page of B writes its own opening with the account of B. The spec section "Finding" lists the evidence. So the app has no AT-108 fault, and the app does not change.
- `returnStateProblems()` accepts the task opening group: `openingTaskId` (a full ID) with `openingProjectId` (a full ID or `null`), alone or with `account` and with the board return. The opening must name the task of its path.
- The account-switch case now expects the task opening of B: the account of B, the task of the page and the project that B reads. It keeps the account of A from before the switch and fails when the state holds it.
- New unit tests in the `leak-check` project. `tests/test_e2e_at108.py` pins the new checks instead of the old allow-list line. No change in `web/`, `api/` or `.github/`. No new dependency.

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
- [x] AC2: `returnStateProblems()` accepts the task opening group (`openingTaskId` a full ID, `openingProjectId` a full ID or `null`), alone or with `account`, with `projectId,query`, or with both. Every other key set still fails.
- [x] AC3: The checker fails a task opening with a forbidden text, a value that is not a full ID, only one key of the group, an extra key, a bad account, or a task ID that is not the task of the path. Unit tests in the `leak-check` project prove each case and fail on the checker of `main`.
- [x] AC4: In the account-switch test, the task page state of tab two after the switch must equal the task opening of B: the account of B, the task of the page, and the project that B reads for the task. The account must not be the account of A. The test reads the account of A from the task opening of A before the switch.
- [x] AC5: No file in `web/`, `api/` or `.github/` changes. The other AT-108 tests change only through the shared checker.
- [x] AC6: `CHANGELOG.md`, `log/changelog-2026-12-12.md`, the test plan and the PR draft describe the packet. The PR draft states the `E2E` run result and proposes an `E2E` run before merge under "Follow-ups".

AC4 is implemented, but only an `E2E` run proves it in a browser. Refer to "Validation".

## Security Review
- [x] Security considerations were reviewed and updated in the linked spec
- [x] No meaningful security impact
- [ ] Auth/authz behavior changed
- [ ] Secrets or credential handling changed
- [ ] Input validation, data exposure, file access, network access, or dependencies changed
- Reviewer focus:
  - the evidence in the spec section "Finding" that the state belongs to B
  - the widened allow-list accepts IDs only, in the opening group only, on its own task path
  - the account-switch step still fails for any state with the account of A or a board return of A.

## Validation
- [x] `UV_NO_SYNC=1 make lint`
- [x] `UV_NO_SYNC=1 make test`
- [x] `UV_NO_SYNC=1 make security`
- [x] `UV_NO_SYNC=1 make precommit`
- [ ] `make e2e-dev`
- Results:
  - `make lint`: ruff, ruff format (545 files), mypy (312 files), import-linter (4 contracts kept), tsc and ESLint pass.
  - `make test`: pytest 3433 passed, 0 skipped. Vitest 630 passed in 29 files. The web build and the no-eval check pass. The first run failed 1 test: `tests/test_e2e_at108.py` pinned the old allow-list line. The commit `test: pin the task opening checks` fixes the pin.
  - `make security`: Bandit, pip-audit and npm audit (web and e2e) report no finding.
  - `make precommit`: ruff and ruff-format pass.
  - `.github/scripts/validate_pr.py` passes on this draft.
  - The checker tests of the `leak-check` project pass (6 tests, without a browser or a stack). The new pass test fails on the checker of `main`.
  - A strict `tsc` check of `e2e/tests/*.ts` passes.
  - `make e2e-dev` did not run. The constraints of the packet brief forbid it, although its scope asks for it. No local run proves the 6 AT-108 cases now. A person with write access must run `E2E` on this branch before merge (refer to "Follow-ups", option A).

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
- Run `E2E` before merge for a pull request that changes `web/` or `e2e/`. Packet 043 broke `E2E`, and no pull request showed it. DEC-39 states: "The `E2E` workflow never runs on pull requests." The reason in spec 016 is: "Code from a fork never runs in it. Only a push to `main` or a person with write access can start it."
  - Option A, no workflow change: a person with write access starts `E2E` by hand on the PR branch (`gh workflow run e2e.yml --ref <branch>`) before David merges. The PR draft records the run. Only branches of this repository can be the ref, so no code from a fork runs.
  - Option B, a workflow change: `E2E` also runs on `pull_request` for branches of this repository only, with a path filter on `web/**` and `e2e/**`. It stays not required. This changes DEC-39, so it needs a decision register entry first.
  - We recommend option A. It needs no decision change and keeps the DEC-39 security reason.

## Parallel packets
- Packet 046 (PR #84) touches only the operator and its tests. No overlap.
- Packet 047 can change `web/src/Board*`. No overlap.
- When `CHANGELOG.md` or `log/changelog-2026-12-12.md` conflict, the packet that merges second merges `main` and keeps both entries.

## Open Risks
- No `E2E` run proves this packet yet. The account-switch case failed at line 170 in the failing runs, so its later steps did not run since packet 043. A later step can possibly fail.
- The account-switch check reads the expected state from the API as B. A wrong project in the task read of B is not visible to it. The API tests of packets 019 and 043 cover the task read.
