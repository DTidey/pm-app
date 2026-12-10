## Summary
- The `web/src/App.test.tsx` test "a project create that answers after navigation changes nothing on the newer list" failed at random. It failed 1 of 3 full web suite runs under load on 2026-12-10, on `1350f5b`. The PR #73 body records this under Open Risks.
- Root cause: a test bug. The app behaves correctly in each observed order.
  - `ProjectList` renders the heading and the "Create project" button before its list read answers. The test waited for the button and then clicked a list row at once.
  - Under load, the list was still "Loading.". The click at `App.test.tsx:206` found no row link.
  - After Back, the test took a list read baseline after the heading only. It did not check that the newer list had its answer.
  - The late create answer went through `act()` without a wait for its body read. On a slow run, the checks passed before the App had the answer.
- The move test "a move that answers after navigation changes nothing and reads no board" had a different gap. It clicked no list row. It checked for side effects before the App read the body of the late move answer.
- Fix: test code only.
  - The create test waits for the list row before it opens the form and again after Back. It checks exactly 2 list reads, one for each mount of the list.
  - Both tests answer the late request with `watchBody()`, wait for its body read and run `settle()` before the checks.
  - `settle()` and `watchBody()` of packet 040 move to `web/src/testSupport.ts` for this file.
  - Round 2: every other test of the file that checks that a late answer changes nothing waits in the same way. Refer to "Round 2".
- No app, API, e2e or dependency change.

## Spec
- Spec: `docs/specs/042-flaky-app-project-create.md`
- Test plan: `docs/test-plans/042-flaky-app-project-create.md`
- PR draft path: `.ai/pr-description/042-flaky-app-project-create.md`
- Requirements covered:
  - PR-01 (C): no change. The create test checks that a late create answer adds no list read and no notice to the newer list.
  - KX-08 (C): no change. The move test checks that a late move answer reads no board after the board is gone.
  - DEC-29.5, AC-29 (C): no change. Round 2 covers the late `/me`, board, 401 and sign-out answer tests. They check that a late answer brings back no user and no data of user A.
  - No acceptance test in 06 checks a late answer after navigation. The tests are mechanism evidence for the packet 013 rule.
  - AT-108 (C), the account switch and session expiry cases, part: round 2 does not change what the tests prove. Each check now runs after the late answer. The test plan lists the account switch tests.
  - AT-01 (C), screen part, and AT-06 (C), screen part, do not change. Packet 013 maps them.

## Acceptance Criteria
- [x] AC1: The create test clicks a list row only after the list read answered. It counts the list reads only after the newer list shows its row.
- [x] AC2: Both late-answer tests run their checks only after the App reads the body of the late answer and one macrotask runs.
- [x] AC3: The tests still prove the rule. Without the unmount guard of `reload()` in `useApiData.ts`, the create test fails. Without the closed-board guard of `request` in `useBoard.ts`, the move test fails.
- [x] AC4: The file passes 240 runs under load (4 parallel runs) with 0 failures. The full web suite passes 5 runs.
- [x] AC5: No app, API or e2e file changes. `make lint`, `make test`, `make security` and `make precommit` pass.
- [x] AC6: In `App.test.tsx`, each check that a late answer changes nothing runs after the App handles that answer. For a JSON answer, the test first waits for the body read. Then one macrotask runs.
- [x] AC7: The changed `/me` tests still prove their rule. Without the check of `App.tsx` that drops an older `/me` answer, at least one of them fails.
- [x] AC8: The "changes nothing" checks that this packet adds or changes can fail. They are the 2 list reads of the create test. They are also the storage and history checks of the screen 401 test. Its name is "a screen 401 that answers before /me purges the history state and the storage". Where a late answer can only repeat an earlier end state, the test first sets a new value and checks that it survives.

## Security Review
- Security impact: none. Only test code changes.
- The tests still prove the late-answer rules. Three app mutations make them fail:
  - without the unmount check of `reload()` in `useApiData.ts`: the create test fails with 3 list reads
  - without the closed-board checks of `request` in `useBoard.ts`: the move test fails with 2 board reads
  - round 2, without the check of `App.tsx` that drops an older `/me` answer: 9 `/me` tests fail.
- `make security` passed.

## Round 4 (PM-55 A)
- Round 4 (PM-55 A): David chose one docs-only round on 2026-12-10. It is the last round. No test or app file changes. The run counts for `9f58726` stay valid.
- AC8 now names the two tests whose checks this packet adds or changes. The older account switch and resume tests go to a follow-up packet. Refer to "Follow-up".
- STE: two sentences over 25 words in the spec and the log are now split.

## Round 3 (Codex review of `ef5d2ec`, approve with nits)
- Finding 1: the test plan maps the account switch and session expiry tests to AT-108 (C), part. It lists 9 tests.
  - Generalising check: the spec, the test plan and this draft now name the same acceptance tests with the same status. They are AT-01 (C), AT-06 (C) and AT-108 (C). This draft did not list AT-01 and AT-06 before.
- Finding 2: "a screen 401 that answers before /me purges the history state and the storage" sets new values after the first purge. They are a local storage entry, a session storage entry and a history state. The test checks that all three survive the late `/me` 401.
  - Mutation 4: without `id <= appliedRead.current` in `App.tsx`, the late 401 purges again. The new test fails with `expected null to be 'kept'`. The round 2 form of the test passes with the same mutation.
  - Hermes restored `App.tsx`. Then `git diff -- 'web/src/*.ts' 'web/src/*.tsx'` showed only `App.test.tsx`.
  - Generalising check: in every other "changes nothing" test, a wrong late answer changes a checked value. The test plan lists the reasons. No other test changes.
  - New AC8 records this rule.
- Finding 3: `CHANGELOG.md`, the log, the spec and this draft describe the two causes separately. The create test clicked a list row too early. The move test checked before the body read of the late answer.
- Finding 4: the long DEC-29.5 sentence of the spec is now two sentences. The spec decision log uses "Refer to" in place of "See".

## Round 2 (Codex review of `7eb2f9b`, changes requested)
- Finding 1: the history is spec-first now. `e5b824d` adds the spec and the test plan. `f41dde1` adds the test code. A third commit adds this draft, `CHANGELOG.md` and the log.
  - Hermes cannot run `git rebase -i`. A soft reset to `4841254` and new commits give the same order. The AC2 fix is part of the docs commit.
- Finding 2: each test of `App.test.tsx` that resolves a held answer and then checks that nothing changed now waits for the App.
  - `answerJson()` waits for the body read and runs `settle()`. `answerWithoutBody()` runs `settle()` for a 401, a 500, a network error or a Cache Storage step.
  - Changed with `answerJson()`:
    - the create test and the move test
    - the four `/me` tests from "a focus /me that answers after a screen 401"
    - the stale board answer of user A
    - "a plain focus" and "a 401 during a resume"
    - the four "an older /me answer" tests.
  - Changed with `answerWithoutBody()`:
    - the create 401 during a switch
    - the older `/me` network error
    - the `caches.keys()` release during a resume
    - the move 401 and the sign-out 500 of user A
    - the `/me` 401 after a screen 401.
  - "a failed resume check" uses `settle()` in place of an empty `act()`.
  - No change where a positive wait follows the held answer. The test plan lists each held answer and its decision.
  - Mutation 3: without `id <= appliedRead.current` in `App.tsx`, 9 tests fail, among them all four changed `/me` tests from line 256. Hermes restored `App.tsx`. Then `git diff -- 'web/src/*.ts' 'web/src/*.tsx'` showed only `App.test.tsx`.
- Finding 3: the spec and this draft name the PR #73 body and the sha `1350f5b` as the source of the first failure.
- Finding 4: AC2 uses simple tenses.

## Validation
- Before the fix (`4841254`): 170 runs of the file, 4 loops at the same time, 1 failure.
  - The failure was at `App.test.tsx:206`: no row link "Website relaunch". The DOM showed "Loading.".
  - No run failed at the list read count.
- Round 3 test code (`9f58726`, no test code change after it):
  - 240 runs of the file, 4 parallel loops of 60 runs, 0 failures. The load average was about 10 to 11 on 4 cores.
  - Full web suite (`npx vitest run`): 5 runs, each 25 files and 506 tests passed. The load average was about 10.
- Round 2 test code (`f41dde1`):
  - 240 runs of the file, 4 parallel loops of 60 runs, 0 failures.
  - Full web suite (`npx vitest run`): 5 runs, each 25 files and 506 tests passed. The load average was about 7 on 4 cores.
- Round 1 test code (`4c0d8b2`, now part of `f41dde1`): 240 runs of the file, 0 failures. Full web suite: 10 runs. In 2 runs under a load average of about 9, `scripts/eslint-config.test.mjs` failed. Refer to Open Risks.
- `make lint` passed (Ruff, `ruff format --check`, mypy strict, import-linter with 4 contracts kept, `tsc` and ESLint).
- `make test` passed: pytest 2957 passed on PostgreSQL 17 in testcontainers, Vitest 25 files and 506 tests, the web build and `check:no-eval`.
- `make security` passed. pip-audit found no known vulnerabilities. npm audit found 0 vulnerabilities in `web/` and `e2e/`.
- `make precommit` passed (ruff and ruff-format).
- `.github/scripts/validate_pr.py` passed on this draft, with `4841254` as the base.
- `make e2e-dev` did not run. The brief excluded it.
- The Python tools ran with `UV_NO_SYNC=1` and `PYTHONPATH` on the worktree `api/src`. The shared `.venv` did not change.

## GitHub Checks
- Required checks for `main` (unchanged):
  - `test`
  - `analyze (python)`
  - `analyze (javascript-typescript)`
  - `analyze (actions)`
  - `Validate PR title`

## Changelog
- [x] Add to `CHANGELOG.md` under `## Unreleased` if the change needs a note before the next explicit release.

## Open Risks
- The older account switch and resume tests of `App.test.tsx` do not yet follow the AC8 rule. A follow-up packet hardens them. Refer to "Follow-up".
- `scripts/eslint-config.test.mjs` failed 2 of 10 full suite runs under heavy machine load. It lints all of `src` and `scripts` in one test. It takes about 1.2 seconds on an idle machine. The Vitest default timeout is 5 seconds. Hermes did not keep those logs, so the timeout cause is not confirmed. It did not fail in the 5 round 2 runs or the 5 round 3 runs. This packet does not change that file.
- `adminAccess.test.tsx` keeps its own copies of `settle()` and `watchBody()`. A later packet can import them from `testSupport.ts`.

## Follow-up
- Codex findings 1 to 3 of the round 4 review (David, PM-55 A). A follow-up packet hardens these older tests. Their setup is the same on main `4841254`, and they do not touch the flaky create test.
  - Test "a 401 while the account switch clears the browser state stops the switch".
    - Location: `web/src/App.test.tsx:549`. Codex named line 573.
    - Change: Give the account-switch purge and the screen-401 purge separate promises. Both purges now wait for the same `caches.keys()` promise.
  - Test "a 401 during a resume wins over the later /me answer of that resume".
    - Location: `web/src/App.test.tsx:721`. Codex named line 735.
    - Change: Assert exactly 2 board reads around the stale `/me` answer.
  - Test "a resume during a pending switch stops it. The new answer decides the user".
    - Location: `web/src/App.test.tsx:877`. Codex named line 895.
    - Change: Release the switch purge while the newer `/me` is still pending.

## Questions for David
- None.
