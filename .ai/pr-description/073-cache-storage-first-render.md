## Summary
- After a sign-out, an account switch or a session expiry, the web client now deletes the Cache Storage before it renders anything (AC-29 rule 7, DEC-29.5, DEC-37.3). This closes the gap that packet 071 found.
- The session-end paths of `App.tsx` change no React state before the whole purge ends. Then the hide commits at once with `flushSync`. Content already shown stays until then (AC-29 rule 9).
- `requestJson()` holds every API answer while a purge runs, so no screen renders data of the old session during the purge (AC-29 rule 8).
- The four expected-fail marks of packet 071 are gone. The Playwright and Vitest Cache Storage checks are normal tests.
- Round 2: the screen of the old session is inert from the session end until the next view commits. No user action, live event or storage write of the old session gets through (AC8).
- Round 2: the packet 051 round 4 rule is back. The first 401 starts the purge, and the answer that the screen keeps chooses the recovery.

## Changes
- `web/src/App.tsx`: `endSession()` and the account-change path wait for the purge before any state change. The App registers its 401 handler with `registerSessionEnd()`.
- `web/src/api.ts`: `clearBrowserState()` records the running purge. `requestJson()` holds answers until it ends or fails. `failureOf()` tells the App of a 401 of the current session at once. New `registerSessionEnd()`.
- `web/src/live.ts`: a 4001 close tells no listener. The live marks otherwise rendered before the purge. Round 2: new `LiveClient.halt()`, which `web/src/liveContext.ts` calls at a freeze.
- Round 2: new `web/src/sessionFreeze.ts`. A window capture listener stops user input events. `web/src/columnChoice.ts` and `web/src/route.ts` refuse their writes at the source. `web/src/useNotificationFeed.ts` skips a poll.
- Round 2: `web/src/api.ts`: `registerSessionEnd()` takes `started` and `settled`. Each 401 answer carries its own reason to the screen.
- Round 3: `web/src/api.ts`: the answers of an ended session go to their callers one at a time. Round 4 replaced this rule.
- Round 4: the signed-out answer carries `reason`, and every screen passes it to `onSignedOut(reason)`. The session handle holds an `ended` flag only. The fallback takes the newest request by start order.
- Round 4: a same-user `/me` that replaces a frozen session drops the search term. The search form key holds the session epoch.
- Round 5: the end starts on the 401 status, before the body read. Any other answer of an ended session gives `failed`. `purgeEnd()` and the own sign-out wait for every purge.
- `e2e/tests/at108-first-frame.spec.ts`: `recordCacheFindings()` fails a case on a Cache Storage defect at a render snapshot. It records the frame evidence only. The three `test.fail` cases are gone.
- `web/src/AppFirstRender.test.tsx`: the `test.fails` case is gone. Held Cache Storage cases for the own sign-out, the session channel and the 4001 close, and adversarial cases. The recorder also wraps the text setters.
- Existing Vitest tests that expected the hide in the same task as the signal now wait for the purge. The test plan lists them.
- `e2e/tests/at108-screen-signed-out.spec.ts`: the held-delete step no longer expects the signed-in content gone during the hold (PM-33 A, F1).

## Spec
- Spec: `docs/specs/073-cache-storage-first-render.md`
- Test plan: `docs/test-plans/073-cache-storage-first-render.md`
- PR draft path: `.ai/pr-description/073-cache-storage-first-render.md`
- Requirements covered: AC-29 rules 7, 8 and 9 (C), DEC-29.5 (C), DEC-37.3 (C), AT-108 (C): AT-108.1, AT-108.35, AT-108.37 and AT-108.39.

## Acceptance Criteria
- [x] AC1: After the own sign-out, a session channel message and a 4001 live close, the tab changes the document only after the Cache Storage delete ends. Then the hide commits at once, before `/me` answers.
- [x] AC2: On an account switch through a `/me` answer, the tab changes the document only after its purge ends, the Cache Storage included. Then the view of the new answer replaces the old view in one commit.
- [x] AC3: `requestJson()` holds every answer while a purge of `clearBrowserState()` runs, and gives it to the caller after the purge ends or fails. An answer that comes during the purge never shows data on the screen before the purge ends.
- [x] AC4: The first 401 of the current session starts the end in the App before the screen gets the answer. The App freezes and purges, with no render. The recovery choice follows the packet 051 rule. The answer that the screen keeps chooses with its own reason. A discarded answer chooses nothing. A 401 of an older session tells the App nothing.
- [x] AC5: A 4001 live close tells no listener of the live client. The client state is `stopped`, and the App gets the session end.
- [x] AC6: A failed Cache Storage step shows "Loading.". It shows no sign-in link and no data of the old session.
- [x] AC7: The four expected-fail marks of packet 071 are gone. The Playwright cases check the Cache Storage evidence at each render snapshot as a hard check, and record the evidence at each frame snapshot. The Vitest cases are normal tests. The history state, localStorage and sessionStorage checks of packet 071 still pass.
- [x] AC8: From the session end until the App commits the next view, the screen of the old session is inert. This applies to the own sign-out, a session channel message, a 4001 live close, a 401 of the current session and an account switch.

## Security Review
- [x] Security considerations were reviewed and updated in the linked spec
- [ ] No meaningful security impact
- [ ] Auth/authz behavior changed
- [ ] Secrets or credential handling changed
- [x] Input validation, data exposure, file access, network access, or dependencies changed
- Reviewer focus:
  - Data exposure, better: the Cache Storage of A is gone before the first render. An API answer of A that comes during the purge does not show.
  - Data exposure, changed: the last view of A stays on the screen for one Cache Storage round trip. It is inert. If the Cache Storage never answers, it stays (PM-232 A: no time limit).
  - Round 2: no user action, live event or storage write of the old session can render or persist state during the purge.
  - Two reviewed behaviours change. Refer to the spec, "Decision log".
    - A held 403 of A no longer stops an account switch (packets 018 and 040).
    - The signed-in content stays during the held purge (packet 034, PM-33 A, F1).
  - Round 2 restored the packet 051 round 4 rule.
  - No API, session rule, dependency or C rule changes.

## Validation
- [x] `make lint`
- [x] `make test`
- [x] `make security`

## GitHub Checks
- Required checks for `main`:
  - `test`
  - `analyze (python)`
  - `analyze (javascript-typescript)`
  - `analyze (actions)`
  - `Validate PR title`

## Changelog
- [x] Write or update the fragment `docs/changelog/unreleased/073-cache-storage-first-render.md` if the change needs a note before the next explicit release. Record the outcome once. Never add a review round bullet. Do not edit `CHANGELOG.md`.

## Checks
- Round 7, on the code of the final tip (`bc06013` on `origin/main` `be7ed2f`, before the last docs-only amend). No other check of this branch ran at the same time.
  - `UV_NO_SYNC=1 make lint`: exit 0.
  - `UV_NO_SYNC=1 make test`: exit 0. Pytest 4459 passed. Vitest 1192 passed, plus the 4 expected-fail cases of `web/src/PendingFeedback.test.tsx` on `main`. The web build and the no-eval check pass.
  - `UV_NO_SYNC=1 make security`: exit 0.
  - `make changelog-check`: exit 0.
  - `flock /dev/shm/pm-e2e.lock make e2e-dev`, full run: exit 0. 111 passed, 11 skipped.
  - `.github/scripts/validate_pr.py` with a fake event (base `origin/main` `be7ed2f`, head `HEAD`, body of this draft): pass.
- Earlier rounds: refer to the log file.

## Open Risks
- For David: during a held Cache Storage delete, the signed-in view now stays until the purge ends. This reverses the hide during the hold of packet 034 (PM-33 A, F1). It needs your confirmation.
- The two-tab e2e cases are evidence. The Vitest cases that hold the answers are the proof of the order.
- A Cache Storage that never answers keeps the last view of A on the screen. It is inert. PM-232 A accepts this, with no time limit.
- The Cache Storage at the first frame of a background tab is diagnostic evidence only (PM-232 A). The application cannot end an asynchronous delete before the next animation frame.
- After a 401 of the current session, the frozen view waits. It waits for a kept answer, or for the last answer of the session. A request that never answers keeps the frozen view.

## Review rounds
- Round 2 (fixes for the Codex review of `ac2bc69`):
  - Finding 1: a queued live event of the old session rendered during the purge. Fix: the freeze halts the live client in the same call.
  - Finding 2: the old screen took user actions during the purge and wrote a column choice back to sessionStorage. Fix: the freeze stops user input, and the writers refuse at the source.
  - Finding 3: a discarded first 401 chose the recovery. Fix: `started` and the recovery choice are separate, and the packet 051 regression test is back.
  - Finding 4 (frame evidence): settled by PM-232 A.
  - Final e2e, first run: the task page rendered its own 401 answer after the early purge. Fix: the chosen end hides in the same call when the early purge already ended during the freeze. New Vitest case in `web/src/TaskLiveApp.test.tsx`.
  - Generalising check: the notification poll timer skips while frozen. Pending API answers were already held. The debounce timers of the board, the task page and the inbox go with `halt()`. A `/me` answer during the purge applies after it.

- Round 3 (fixes for the Codex review of `f2468eb`):
  - Finding 1 (blocking): the last 401 answer to arrive chose the recovery. Fix: `handOver()` in `web/src/api.ts`. New Vitest case "a kept %s answer, then a discarded %s answer that arrives last", in both orders.
  - Generalising check: `adminRequest()` reports each admin 401 at once (packet 018 design, unchanged). No other path lets a discarded answer choose.

- Round 4 (fixes for the Codex review of `2c2f674`):
  - Finding 1 (blocking): a superseded 401 still wrote the shared reason. Fix: the reason travels on the answer only. New Vitest sweep in `web/src/sessionChanged.test.tsx`.
  - Finding 2 (blocking): the search term survived a same-user `/me` after a frozen session. Fix: drop it, and key the search form by the epoch.
  - Finding 3: the checks ran again on the final tip. Refer to "Checks".
  - Generalising check: no shared reason remains. The board and the admin gate report a 401 with the reason of their own answer. Refer to the log.

- Round 5 (fixes for the Codex review of `ed7c957`):
  - Finding 1 (blocking): the end waited for the 401 body. Fix: it starts on the status. New Vitest "a 401 whose body stalls".
  - Finding 2 (blocking): a data answer of an ended session reached a screen. Fix: it gives `failed`. New Vitest "a data answer of the ended session never shows while the recovery waits".
  - Finding 3: `purgeEnd()` tracked only the newest purge. Fix: a set of purges, and sign-out waits for all. Two new tests in `web/src/api.test.ts`.
  - Generalising check: every data path goes through `requestJson()` or is the `/me` read of the App. Refer to the log.

- Round 6 (fixes for the Claude review of `0b335ca`, effort high): APPROVE WITH NITS, no blocking finding.
  - The branch moved onto `origin/main` `0e34840` (packet 076). Refer to the log for each conflict.
  - Finding 1: the packet 076 team board list and filter upkeep take `OnSignedOut` and pass the reason. New Vitest in `web/src/teamBoardNav.test.tsx`.
  - Finding 2: the spec line on the purge waits now matches the code.
  - Finding 3: `e2e/tests/at108-screen-signed-out.spec.ts` also expects the signed-in view during the held delete.
  - Finding 4: no change. The e2e cases are evidence, and the Vitest cases are the proof of the order.
- Round 7 (PM-254 A, after the review of `c7f46e3`): APPROVE WITH NITS, no blocking finding.
  - The branch moved onto `origin/main` `be7ed2f` (packet 079, team board drag). Only the imports of `web/src/route.ts` conflicted.
  - The restore path of packet 079 in `web/src/useBoard.ts` passes the signed-out reason.
  - Nit 3: the round numbers of this section now match the spec and the log.

## Follow-ups
- Codex round 4 finding 4 of `ed7c957` (non-blocking): a same-user, same-token `/me` that replaces a frozen session keeps the cached unread count.
- Codex finding 4 of `2c2f674` (non-blocking): during a held delete, a focus on a visible board can change the `aria-disabled` state of Refresh.
- Codex finding 2 of `f2468eb` (non-blocking): a rejected early purge can let the old screen render its signed-out result while the retry purge runs.
- Codex finding 3 of `f2468eb` (non-blocking): browser Back or Forward (`popstate`, `web/src/route.ts`) during a held purge can update the route of the old session.
- A docs packet records AT-108.1, AT-108.35, AT-108.37 and AT-108.39 as Pass in the catalogue and the run record.
