# Two flaky live-update Playwright tests

**Spec file:** `docs/specs/143-e2e-live-flakes.md`  
**Spec slug:** e2e-live-flakes  
**Status:** Done  
**Owner:** Hermes (for David Tidey)  
**Date:** 2026-12-28

## Problem statement
- Two Playwright tests fail now and then in the GitHub `E2E` workflow. DEC-60.1 records them as an open follow-up of the Increment 3 acceptance.
  1. `e2e/tests/live-notifications.spec.ts`, "an assignment reaches the open inbox and the count of B live (AT-64.1, AT-64.2)". It failed in `E2E` runs 51977785300 and 52363998527 (attempt 1) at line 187. It waited 20 s for "Inbox (1 unread)".
  2. `e2e/tests/manual-m4-live.spec.ts`, "M4 (AT-31.7, AT-136.9) ...", step 3. It failed in `E2E` runs 51965119581 and 52363998527 (attempt 1) at line 61, in `moveByA`. It waited 20 s for the card Archive in To Do.
- Goal: make both tests deterministic. Keep every check that they make.
- Expected outcome: the result of each test depends on the behaviour of the application, not on the speed of the runner.

## Cause
### Test 1: the count before the assignment was read too early
- The user bar shows "Inbox" for an unknown count and for 0 (`inboxLabel()` in `web/src/InboxLink.tsx`). The first count load replaces it.
- The test read the count before the assignment from the label at once (`unread()`). It did not wait for the first count load.
- In run 52363998527, B had 2 unread rows from an earlier test. The label still showed "Inbox", so the test read 0 and expected "Inbox (1 unread)". Both tabs showed "Inbox (3 unread)", the right value.
- The live path worked. Both tabs read the count and the list again within 0.4 s of the assignment, and the inbox row showed.
- A second weakness: `live.confirmed` counted the confirmation of the socket of the sign-in page too. That socket closed 52 ms later. So the check "2 subscriptions" can pass with only one open tab subscribed.

### Test 2: the click of A landed in a background reload of the board of A
- A board frame starts a column reload 300 ms later (`REFETCH_DEBOUNCE_MS` in `web/src/useLiveBoard.ts`).
- While a background reload runs, the Move to buttons are inactive (`aria-disabled`), and their handler ignores a click (packet 029). This rule is correct.
- The start of background work renders in a transition (packet 091). So the buttons can become inactive between the enabled check of the Playwright click and the click event itself. That click is ignored, and no request goes.
- The helper `waitIdle()` sees only a load that runs. In step 3, the drop of B in step 2 sent a frame to A. The helper passed before the reload of A started, so the click of A came at the start of that reload.
- Evidence: the screenshot of A shows Archive in Blocked with its Move to controls open. The file `stack.log` shows no `POST /api/v1/tasks/<id>/move` in the 20 s before the failure. The last requests of A are column reads.
- A Playwright click on a button that already shows `aria-disabled` waits until it is active again. So only a short window fails, and the failure is rare.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| AT-64 | C | docs/requirements/06-delivery-and-acceptance.md | AT-64.1 and AT-64.2: test 1 keeps every check. Only the reading of the start count and of the open subscriptions changes. |
| AT-31 | C / P | docs/requirements/06-delivery-and-acceptance.md | AT-31.7: test 2 keeps every check of the focus, the drag and the announcements. |
| AT-136 | C / P | docs/requirements/06-delivery-and-acceptance.md | AT-136.9: test 2 keeps every check of the typed text and of the live change. |
| DEC-60.1 | C | docs/requirements/07-decision-register.md | Closes the open follow-up: the two live-update flakes. The register itself does not change. |

This packet changes no requirement, no catalogue case, no review record and no decision.

## Scope
In scope:
- File `e2e/tests/live-notifications.spec.ts`: `watchLive()` and test 1.
- File `e2e/tests/manual-m4-live.spec.ts`: `moveByA`.
- File `e2e/tests/manual-support.ts`: `settledPage()` gets `quiet()`, and the new helpers `waitQuiet()` and `clickUntilSent()`.
- The packet documents.

Out of scope / non-goals:
- Product code in `api/` and `web/src/`.
- Requirements, ADRs, decisions, the acceptance catalogue and the review records.
- The `retries` setting in `e2e/playwright.config.ts`. It stays 0.
- A longer expect timeout as a fix.
- Other tests that call `waitIdle()`. The PR draft lists them under "Not in this PR".

## Assumptions
- A Move to button that rendered as inactive ignores a click, and no request goes. Packet 029 states this rule, and the failure evidence shows it.
- A page that navigates closes its live socket. A new page opens a new socket and subscribes again.

## Proposed behavior / API
### Public interface
- Functions/classes/modules affected:
  - The helper `watchLive()` in `live-notifications.spec.ts`: the state gets `open`, the number of confirmed user subscriptions of open sockets. The close handlers forward each close.
  - The helper `settledPage()` in `manual-support.ts`: the result gets `quiet()`.
  - The helper `waitQuiet(page, lastFrame, reads)`: no board frame and no board read for one second, then an idle board.
  - The helper `clickUntilSent(page, control, matches, quiet, tries = 3)`: a click that must send a matching request within 3 s. Without a request, it waits for a quiet board and clicks again. It stops after `tries` clicks.
- CLI entry points (if any): none.

### Inputs / outputs
- Test 1:
  - The test waits until `live.open` is 2.
  - It reads the start count from the server (`/api/v1/me/notifications/unread-count`).
  - It waits until both tabs show that count. Then A assigns B.
- Test 2: `moveByA` waits for a quiet board of A. It clicks with `clickUntilSent()` on the `POST /api/v1/tasks/<id>/move` request. Then it waits for the card and for the own-write reload, as before.
- Error handling: a click that sends no request after 3 clicks fails the test with "clicks that sent no request".

### Examples
```ts
await a.quiet();
await clickUntilSent(a.page, moveButton(a.page, from, title, to), request("POST", /^\/api\/v1\/tasks\/[^/]+\/move$/), a.quiet);
```

## Acceptance criteria
- AC1: Test 1 reads the start count from the server, and both tabs show that count before the assignment. It keeps every check: the live inbox row, both counts, the frames, Mark read in the other tab and no reload.
- AC2: Test 1 waits for exactly 2 confirmed user subscriptions of open sockets. A confirmation of a closed socket does not count.
- AC3: In test 2, A clicks Move to only on a quiet board. The test confirms that the click sent the move request. It clicks again only when no request went, after a quiet board, at most 3 clicks in total.
- AC4: Test 2 keeps every check of M4. These are the focus, the drag, the typed text, the announcements and no board read of B during the drag.
- AC5: No product code changes. The `retries` setting stays 0. No expect timeout gets longer.
- AC6: The full `make e2e-dev` suite passes. Each of the two tests passes at least 20 times in a row on one throwaway stack.

## Security considerations
- Auth/authz impact: none. Only test code changes.
- Input handling or injection risk: none.
- Secrets or credential handling: none. The tests use the synthetic users of the e2e stack.
- Data exposure or privacy impact: none.
- File system access impact: none.
- Network or external service impact: none. The tests read one more count from the throwaway stack.
- Dependency or supply-chain impact: none. No package changes.
- Security notes for reviewers/testers: no meaningful security impact.

## Edge cases
- B has unread rows from earlier tests: the start count comes from the server, so any value works.
- The live socket of B closes with a code that a client cannot send, for example 1006. Then the test forwards the close to the server without a code.
- The first click of A sends its request late: the test waits 3 s for it. A request that went is never clicked again, so a move never repeats.
- A click that the board ignores more than twice: the test fails with a named message. It does not loop.

## Test guidance
- AC1 -> `live-notifications.spec.ts` test 1, and the delayed-count probe in the test plan.
- AC2 -> `live-notifications.spec.ts` test 1 (`live.open`).
- AC3 -> `manual-m4-live.spec.ts` M4 step 3, and the forced-reload probe in the test plan.
- AC4 -> `manual-m4-live.spec.ts` M4, all steps.
- AC5 -> review of the diff.
- AC6 -> the e2e runs in the test plan.

## Decision log
- 2026-12-28: test 1 reads the start count from the server and waits for both labels. A wait for a label with a number cannot work, because the label for 0 has no number.
- 2026-12-28: test 2 uses a quiet board and a check of the request. The quiet board alone can still meet a late frame. With the request check alone, more clicks land in a reload. The retry covers only the packet 029 rule "a click during a board load is ignored".
- 2026-12-28: the helper `waitIdle()` does not change. It has no frame record, and many tests call it. The new helpers stay next to it.
