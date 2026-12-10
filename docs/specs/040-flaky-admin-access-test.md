# Make the admin access tests deterministic

**Spec file:** `docs/specs/040-flaky-admin-access-test.md`  
**Spec slug:** flaky-admin-access-test  
**Status:** Done  
**Owner:** Hermes (for David Tidey)  
**Date:** 2026-12-10

## Problem statement
- `web/src/adminAccess.test.tsx` fails at random. CI failed on 2026-12-09 in the run of Dependabot PR #64.
- The failing test was "an account switch held behind clearBrowserState() does not reopen after a loss". The assertion `expect(screen.queryByText(/Bea Admin/)).toBeNull()` found `<strong>Bea Admin</strong>`.
- A second test fails at random too: "a 403 with a failed /me keeps the screens closed, shows a retry, and reopens on success". It counted 1 list read where it expected 2.
- Before this packet, 6 of 80 runs of the file failed under load (8 parallel runs). 1 failure was the Bea Admin test. 5 failures were the retry test.
- A random failure blocks merges and hides real failures. The tests guard the fail-closed rule of the admin screens (packet 018, AC13).

### Root cause
This is a test bug. The app behaves correctly in each observed order.
- `AdminUsers` renders its heading "Users" and its own "Loading." text in the first commit. The first list read starts later, in a passive effect.
- Under load, `findByRole("heading", { name: "Users" })` resolves before that effect runs. The tests assumed that the list had loaded.
- Bea Admin test:
  1. The focus sends the `/me` read of user B and one list read. That read is the first list call, so it answers with the list.
  2. The test then waits for "Loading.". The text of the list screen satisfies it. The account switch has not started yet.
  3. The switch closes the request gate. The delayed first-load effect of user A then sends nothing.
  4. After the clearing, the screen of user B sends the second list read. It gets the 403 that the test meant for user A.
  5. User B is signed in when that 403 arrives. Showing the name of user B is correct there. The loss closes only the admin screens.
- Retry test: the test counted the list reads after the heading showed. The new screen had not sent its first read yet.
- The fixed 30 ms waits did not cause the failures. They also prove nothing about order. One of them can pass when the body read of a `/me` answer is still pending.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| AC-16 | C | 03-access-control.md, section 2 | No change. The tests check the fail-closed rule of the admin screens of packet 018 (AC13) in a fixed order |
| DEC-29.5, AC-29 | C | 07-decision-register.md, 03-access-control.md | No change. The account switch test checks that a switch held behind the clearing does not open the admin screens after a loss |

AT mapping:
- No acceptance test in 06 covers the client-side fail-closed rule. The tests are mechanism evidence for packet 018, AC13.

## Scope
In scope:
- `web/src/adminAccess.test.tsx`: waits on real conditions in place of order assumptions and fixed waits.
- This spec, the test plan, the PR draft, `CHANGELOG.md` and `log/changelog-2026-12-10.md`.

Out of scope / non-goals:
- App code, API code, e2e tests and other test files.
- `docs/requirements/`, `docs/ARCHITECTURE.md` and `docs/adr/`.
- A new dependency.

## Assumptions
- The web app code has no timer (`setTimeout` or `setInterval`). So one macrotask runs every pending promise chain that needs no I/O.
- A Fetch body read (`response.json()`) can take several macrotasks under load.

## Proposed behavior / API
### Public interface
- Test helpers in `web/src/adminAccess.test.tsx`:
  - `settle()`: one macrotask inside `act()`. It replaces a fixed wait where the remaining app work needs no I/O.
  - `watchBody(response)`: wraps `response.json()`. Its `read` promise settles when the App has the body.
- Test changes:
  - A test that needs the first list load waits for a row of the list ("Grace Hopper" or the "Edit Data" button), not for the heading.
  - The Bea Admin test waits for each step: the reload of user A is sent, the switch calls `caches.keys()`, the loss sends the re-check `/me`. Only then does it end the clearing.
  - The second-loss test waits for the `/me` of loss 2. Then it waits for the body read of the late `/me` of loss 1.
  - The pending-save test waits for the body read of the late save answer, not for 50 ms.
- No app behaviour changes.

## Acceptance criteria
- AC1: The Bea Admin test checks the intended order. The 403 of user A is reported, and the re-check `/me` is sent, before the clearing ends. The test fails when `App.tsx` drops its generation check after the clearing.
- AC2: The retry test counts the list reads only after the reopened screen shows its list.
- AC3: The tests that depend on the first list load wait for the list, not for the heading. No test in the file uses a fixed wait to order app steps.
- AC4: The file passes 240 runs under load (8 parallel runs) with 0 failures. The full web suite passes 5 runs.
- AC5: No app, API or e2e file changes. `make lint`, `make test`, `make security` and `make precommit` pass.

## Security considerations
- Auth/authz impact: none. Only tests change. The tests still prove the fail-closed rule of the admin screens. A mutation check confirms this.
- Input handling or injection risk: none.
- Secrets or credential handling: none.
- Data exposure or privacy impact: none.
- File system access impact: none.
- Network or external service impact: none.
- Dependency or supply-chain impact: none. No new dependency.
- Security notes for reviewers/testers: a random failure in a security test hides real failures. This packet removes that noise.

## Edge cases
- The first-load effect of a screen runs after a focus event. The tests now wait for the list, so this order does not occur in the tests.
- A `/me` body read takes longer than 30 ms under load. The second-loss test now waits for the read, not for a time.

## Test guidance
- AC1 -> "an account switch held behind clearBrowserState() does not reopen after a loss", and a mutation run without the generation check
- AC2 -> "a 403 with a failed /me keeps the screens closed, shows a retry, and reopens on success"
- AC3 -> "a /me answer sent before the loss does not reopen the screens", "a pending team save is not re-enabled after the screens reopen", "an outdated list answer with 403 still closes the screens", "a second loss cancels the pending /me of the first loss"
- AC4 -> the stress runs in the test plan
- AC5 -> `git diff --stat main`, and the make targets

## Decision log
- 2026-12-10: test bug, not app bug. The probe runs showed that the 403 reached the screen of user B after the switch. See `log/changelog-2026-12-10.md`.
- 2026-12-10: the 50 ms wait of "a pending team save" changes to a wait for the body read. A slow run let it pass without proof.
- 2026-12-10: the 50 ms wait of "a 403 with a slow /me" stays. It checks that no admin request starts while `/me` is pending. Nothing is pending to wait on, so it cannot fail at random.
