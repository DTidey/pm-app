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
- Under load, `findByRole("heading", { name: "Users" })` resolves before that effect runs. The tests did not wait for the list to load.
- Bea Admin test:
  1. The focus sends the `/me` read of user B and one list read. That read is the first list call, so it answers with the list.
  2. The test then waits for "Loading.". The text of the list screen satisfies it. The account switch starts later.
  3. The switch closes the request gate. The delayed first-load effect of user A then sends nothing.
  4. After the clearing, the screen of user B sends the second list read. It gets the 403 that the test meant for user A.
  5. User B is signed in when that 403 arrives. Showing the name of user B is correct there. The loss closes only the admin screens.
- Retry test: the test counted the list reads after the heading showed. The new screen sent its first read later.
- The fixed 30 ms waits did not cause the failures. They also prove nothing about order. One of them can pass before the App reads the body of a `/me` answer.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| AC-16 | C | 03-access-control.md, section 2 | No change. The tests check the fail-closed rule of the admin screens of packet 018 (AC13) in a fixed order |
| DEC-29.5, AC-29 | C | 07-decision-register.md, 03-access-control.md | No change. The account switch test checks that a switch held behind the clearing does not open the admin screens after a loss |
| AT-108 | C | 03-access-control.md, section 5.5 | Part: the account switch case. While the clearing of the browser state waits, the DOM holds no user bar and no data of user A |

AT mapping:
- AT-108 (C), the account switch case, part: the Bea Admin test (AC1, AC7) checks the DOM until the clearing ends. The DOM holds no user bar and no data of user A.
- Packet 034 is partial browser evidence for AT-108. It runs only the non-live browser cases, in Chromium only.
- Packet 034 records these gaps:
  - The live parts of AT-108 wait for packet 029.
  - Packet 034 accepts the focus frame before `/me` answers until packet 029 (PM-23 A). In an account switch, that frame can show data of B under the user bar of A.
  - Headless Chromium never fires `visibilitychange`, so a hidden or suspended tab has no browser run.
  - Firefox and WebKit wait for OI-16.
- This Vitest test is partial evidence too. It checks the App in jsdom, without a browser.
- No acceptance test in 06 checks the client-side fail-closed rule of the admin screens. These tests are mechanism evidence for packet 018, AC13.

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
  - A test that needs the first list load waits for a row of the list, not for the heading.
  - The rows are "Grace Hopper" on the Users screen and the "Edit Data" button on the Teams screen.
  - The Bea Admin test waits for each step. Only then does it end the clearing. The steps:
    1. The App sends the list reload of user A.
    2. The switch calls `caches.keys()`.
    3. The loss sends the re-check `/me`.
  - The second-loss test waits for the `/me` of loss 2. Then it waits for the body read of the late `/me` of loss 1.
  - The pending-save test waits for the body read of the late save answer, not for 50 ms.
  - Round 2: the early `/me` test waits for the re-check `/me` and for the body read of the early answer. Only then does it check that the screens stay closed.
  - Round 2: in the outdated-list test, reload 3 answers with the new row "Hedy Lamarr". The test waits for that row before reload 2 answers 403.
  - Round 2: the Bea Admin test waits for the `caches.keys()` call and the rendered hide in one `waitFor`.
  - Round 3: that `waitFor` also checks that the DOM holds no user bar of user A. The name "Ada Admin", "Signed in as", the Sign out button and the list row "Grace Hopper" are absent.
  - Round 3: `expectAdminClosed()` also checks the bare "Team" heading, the "Retire team" heading, the admin navigation and the Reactivate button.
- No app behaviour changes.

## Acceptance criteria
- AC1: The Bea Admin test checks the intended order. The App gets the 403 of user A and sends the re-check `/me` before the clearing ends. The test fails when `App.tsx` drops its generation check after the clearing.
- AC2: The retry test counts the list reads only after the reopened screen shows its list.
- AC3: The tests that depend on the first list load wait for the list, not for the heading. No test in the file uses a fixed wait to order app steps.
- AC4: The file passes 240 runs under load (8 parallel runs) with 0 failures. The full web suite passes 5 runs.
- AC5: No app, API or e2e file changes. `make lint`, `make test`, `make security` and `make precommit` pass.
- AC6: Each check that a screen stays closed, or that a name does not show, runs after the event that can cause the wrong result. That event is a request, a body read or a state change.
- AC7: `expectAdminClosed()` matches each heading, landmark and control of the admin screens, in the loading, error and loaded states. The account switch test checks that the DOM holds no user bar of user A during the clearing.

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
- AC6 -> "a /me answer sent before the loss does not reopen the screens" with a mutation run and a delayed body read, "an outdated list answer with 403 still closes the screens", and the Bea Admin test
- AC7 -> the Bea Admin test and every test that calls `expectAdminClosed()`, with the two round 3 mutation runs of the test plan

## Decision log
- 2026-12-10: test bug, not app bug. The probe runs showed that the 403 reached the screen of user B after the switch. See `log/changelog-2026-12-10.md`.
- 2026-12-10: the 50 ms wait of "a pending team save" changes to a wait for the body read. A slow run let it pass without proof.
- 2026-12-10: the 50 ms wait of "a 403 with a slow /me" stays. It checks that no admin request starts until the `/me` answer arrives. The test has no open request to wait for, so it cannot fail at random.
- 2026-12-10, round 2 (Codex review of `7341c2d`): fixes for the early `/me` test, the outdated-list test, the AT-108 mapping and STE. The PR draft lists them.
- 2026-12-10, round 3 (Codex review of `5c589aa`): the user bar check, the wider `expectAdminClosed()`, the packet 034 gaps and one passive form. The PR draft lists them.
- 2026-12-10, David, PM-46 A: Hermes fixed the two round 3 review findings by hand. `expectAdminClosed()` also checks Add member and the admin regions. The clearing check finds a hidden Sign out button by its text.
