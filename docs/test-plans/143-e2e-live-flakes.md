# Test Plan: e2e-live-flakes

Path: `docs/test-plans/143-e2e-live-flakes.md`

## What changed
- File `e2e/tests/live-notifications.spec.ts`:
  - The helper `watchLive()` counts `open`, the confirmed user subscriptions of sockets that are still open. Its close handlers forward each close.
  - Test 1 waits for `live.open` to be 2. It reads the start count from the server and waits until both tabs show it.
- File `e2e/tests/manual-support.ts`: `settledPage()` gives `quiet()`. The new helpers are `waitQuiet()` and `clickUntilSent()`.
- File `e2e/tests/manual-m4-live.spec.ts`: `moveByA` waits for a quiet board of A and clicks with `clickUntilSent()` on the move request.
- No retry in the configuration, no `skip`, no `fixme` and no longer expect timeout.

## Acceptance tests (06)

| AT | Part | Level | Test |
|---|---|---|---|
| AT-64.1 | A new notification reaches an open inbox live | Playwright | `live-notifications.spec.ts` "an assignment reaches the open inbox and the count of B live (AT-64.1, AT-64.2)" |
| AT-64.2 | The unread count of every open tab updates live, and Mark read lowers it in the other tab | Playwright | the same test |
| AT-31.7 | The focus of B stays during live changes, and no announcement interrupts a drag | Playwright | `manual-m4-live.spec.ts` "M4 (AT-31.7, AT-136.9) ..." |
| AT-136.9 | Live changes keep the typed text, and "Changed by" is polite | Playwright | the same test |

## Acceptance criteria coverage
- AC1: test 1 reads `/api/v1/me/notifications/unread-count` with `openJson()`. It waits for `inboxLink(inboxTab, before)` and `inboxLink(otherTab, before)`. The checks after the assignment do not change.
- AC2: test 1 waits for `live.open` to be exactly 2.
- AC3: `moveByA` calls `a.quiet()`, then `clickUntilSent()` with `request("POST", /^\/api\/v1\/tasks\/[^/]+\/move$/)`. The probe below forces a load before the click.
- AC4: the M4 steps keep every check. Only `moveByA` changes.
- AC5: the diff changes only `e2e/tests/` and the packet documents. The `retries` setting stays 0.
- AC6: the e2e runs below.

## Adversarial cases
- The first count load of B answers 3 s late, and B already has an unread row (probe 1).
- A board load of A runs when A clicks Move to (probe 2).
- The socket of the sign-in page of B confirms its subscription and then closes. The counter `live.open` must not count it, so the test waits for exactly 2, not at least 2.
- A click that sent its request is never clicked again. The helper `clickUntilSent()` returns at the first matching request, so a slow write cannot run twice.

## Probes of the old failures
The probes were temporary copies of the two spec files on one throwaway stack. They were not committed. Each probe ran the old and the new way under the same delay.
- Probe 1: every count read of B answers 3 s late. B has one unread row from a seed assignment before the tabs open.
  - Old way: 2 of 2 failed at the wait for the count after the assignment. The log shows `before=0 confirmed=2 open=1`.
  - New way: 2 of 2 passed.
- Probe 2: every board read of A answers 1.5 s late. In step 3, a comment of A starts a background reload of A just before the click.
  - Both ways passed 2 of 2. A Playwright click waits while the button shows `aria-disabled`. Refer to the log file for the exact window.
- Probe 3: as probe 2, and the first click uses `force: true`. So the click lands while the buttons are inactive, as in the short window of the CI failure.
  - Old way: 2 of 2 failed at the wait for the card in To Do, the CI failure at line 61.
  - New way: 2 of 2 passed. The second click sent the move.

## Runs
- Full suite: `flock /dev/shm/pm-e2e.lock make e2e-dev`.
- Repeat run, each test 20 times on one stack: `flock /dev/shm/pm-e2e.lock uv run --no-sync python e2e/run_e2e.py -- --repeat-each 20 --grep "an assignment reaches the open inbox|M4 \(AT-31\.7"`.
- Results:
  - Full suite (`make e2e-dev`): 143 of 143 passed in 13.3 minutes.
  - Repeat run: test 1 passed 20 of 20 and M4 passed 20 of 20 (44 tests with the sign-in dependency, 7.6 minutes). The checks of `make test` ran on the same host at that time.
