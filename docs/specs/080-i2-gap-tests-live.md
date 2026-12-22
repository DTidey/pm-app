# Increment 2 Gap tests, part B: live, session and browser (DEC-50.7)

**Spec file:** `docs/specs/080-i2-gap-tests-live.md`  
**Spec slug:** i2-gap-tests-live  
**Status:** Done  
**Owner:** Hermes (for David Tidey)  
**Date:** 2026-12-21

## Problem statement
- The Increment 2 run record (`docs/reviews/increment-2-catalogue-run.md`, sections 5 and 9) gives 111 Gap cases. For most of them, the behaviour is built, but a test proves only a part.
- DEC-50.7 (C) answers: "a test-only packet adds the missing tests, as packet 049 did". DEC-50.21 row 2 names this work.
- Row 2 has two parts. Part A (packet 078) holds the API and access cases. This packet is part B. It holds 52 live, session and browser cases.
- Goal: one test for each case that proves the full expected outcome, with the setup and the scope words of the case.
- Expected outcome: each case has a test. The application code does not change.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| DEC-50.7 | C | 07-decision-register.md | Adds the tests for the part B Gap cases |
| DEC-50.21 | C | 07-decision-register.md | Row 2, part B |
| TEST-01 | C | 06-delivery-and-acceptance.md | Gives evidence for atomic child cases |
| AT-62, AT-65, AT-66 | C | 06-delivery-and-acceptance.md | Live board, reconnect and idle clock cases |
| AT-136 | C / P | 06-delivery-and-acceptance.md | Pending and saved feedback cases |
| AT-88, AT-89, AT-90, AT-100, AT-102, AT-107, AT-108 | C / P | 03-access-control.md | Live closure, deadline, replay, hand-off, purge and browser cases |
| RT-01, RT-02, RT-05, RT-07 | C | 01-work-management.md | Tested, not changed |
| AC-27, AC-29 | C / P | 03-access-control.md | Tested, not changed |
| SES-01, OPS-02 | C | 03-access-control.md, 04-non-functional-and-operations.md | Tested, not changed |
| CON-01, KX-07, UX-01 | C / P | 01-work-management.md, 04-non-functional-and-operations.md | Tested, not changed |

## Scope
In scope:
- These 52 cases: AT-62.2, AT-62.4, AT-62.10, AT-62.13, AT-62.17, AT-62.18, AT-65.6, AT-65.9, AT-66.2, AT-88.2, AT-88.3, AT-88.4, AT-88.5, AT-88.8, AT-88.9, AT-89.2, AT-89.6, AT-89.8, AT-90.3, AT-90.4, AT-90.5, AT-100.2, AT-102.1, AT-102.4, AT-102.7, AT-102.8, AT-102.9, AT-102.10, AT-102.11, AT-107.1, AT-107.2, AT-107.3, AT-107.4, AT-107.6, AT-107.8, AT-107.9, AT-108.5, AT-108.6, AT-108.12, AT-108.22, AT-108.23, AT-108.34, AT-136.2, AT-136.3, AT-136.11, AT-136.13, AT-136.16, AT-136.20, AT-136.21, AT-136.24, AT-136.25 and AT-136.28.
- pytest tests with PostgreSQL 17 in testcontainers for the server cases.
- Vitest tests for the web cases.
- Playwright tests only where a case needs a real browser.
- This spec, the test plan, the PR draft, a changelog fragment and a log file.

Out of scope / non-goals:
- A change to application code, a migration, a dependency, a requirement, the decision register or another spec.
- The part A cases (packet 078).
- The cases of packets 069 to 073: AT-108.1, AT-108.19, AT-108.21, AT-108.24, AT-108.35 to AT-108.40, AT-64.8, AT-64.10 and AT-136.1.
- The files of packet 073: the session-end code of `web/src/api.ts`, the first render of `web/src/App.tsx` and `e2e/tests/at108-first-frame.spec.ts`.
- The review records in `docs/reviews/`. A later docs packet records the new results.

## Assumptions
- The behaviour is built. If a test shows a difference from the case, the test stays and is marked as an expected failure. The reason names the case. The packet does not fix the code.
- A case that needs a feature of a later increment gets no partial test (DEC-50.7, option C is not selected). The PR draft lists it as a deferral candidate.

## Proposed behavior / API
### Public interface
- No change. The packet adds tests only.

### Inputs / outputs
- Inputs: the existing API routes, the live endpoint and the web screens.
- Outputs: test results.
- Error handling: no change.

## Acceptance criteria
- AC1: (AT-88.2, AT-88.3, AT-88.4, AT-88.5, AT-88.8, AT-88.9) A Contributor is subscribed to the restricted board Research pipeline through the one team Platform.
  - A membership removal and a downgrade to Portfolio viewer each close the subscription. A suspension closes the connection with 4001 `session_ended`.
  - Each closure comes within 5 seconds. The clock starts before the revocation request, so it starts before the commit.
  - After the closure, no later Research event arrives.
  - A frame that passed its access check under the old authority does not arrive after the revocation commits.
- AC2: (AT-66.2, AT-89.2, AT-89.6, AT-89.8) Event frames flow to the connection, one task every 0.2 seconds.
  - The received event frames do not change `last_user_activity_at`.
  - The idle deadline and the absolute deadline each close the connection with 4001 in the window from the deadline to 1 second after it. No frame leaves after the deadline.
  - A suspension during the event flow closes the connection within 5 seconds.
- AC3: (AT-90.5, AT-107.1, AT-107.6, AT-107.8)
  - After the access loss and a reconnect, the lost board answers with the 404 status, body and content type of a project that does not exist.
  - Two connections of one user are on the Research board and the Intranet board. After the removal, each connection gets exactly one `subscription.closed` control for the Research view. The control holds no revision key. The Intranet view stays open in both connections.
- AC4: (AT-100.2, AT-102.1, AT-102.4, AT-102.7, AT-102.8, AT-102.9, AT-102.10, AT-102.11) The 5-second clock starts at the commit of the membership removal. A SQLAlchemy `commit` event records the time.
  - Point 1: the revocation commits after the first access check and before the hand-off. No event is handed over.
  - The frames queued under the earlier revision do not leave on the strength of that revision.
  - Point 2: queued events are not handed over, and the closure comes within 5 seconds of the commit.
  - Point 3: an R event and an Intranet event commit while the fan-out is stopped. After the restart, only the Intranet event arrives. The closure comes within 5 seconds of the commit.
  - A stalled access examination closes the connection within 5 seconds of the commit.
  - AT-100.2: the refetched board and task detail of both runs are equal, `detail_revision` included.
- AC5: (AT-62.2, AT-62.4, AT-62.10, AT-62.13, AT-62.17, AT-62.18, AT-65.6, AT-65.9, AT-90.3, AT-90.4) The web tests use the live client of the app on a fake socket. One in-memory store answers every request, and the writes of A change it.
  - The board of B shows the new card, the new assignees and the new team after a live frame, with no manual refresh.
  - A drop after a live move of the dragged card gets the CON-01 conflict answer, and the store keeps the move of A.
  - The indicator shows Reconnecting with the time of the last update received. The clock moves on through the test, so the last update time differs from the drop time.
  - A board that two users have open shows no presence indicator.
  - The live client reconnects by its own backoff. After that, the board and the task page both match the state that A saved during the disconnect.
  - After a reconnect that follows an access loss, the board and the task page refetch and show no data of the project.
- AC6: (AT-107.2, AT-107.3, AT-107.4, AT-107.9, AT-108.12, AT-108.34) Two tabs share the storage and the session channel.
  - After the purge control, both tabs remove every R card and value from the views and from the stored query data. The stored query data are the board answers, the task page answer and the filter options with the people list of R. Both tabs refetch their open views.
  - The app writes no R value to localStorage, sessionStorage or Cache Storage. Its only storage entry is the column choice, with IDs only (DEC-29.5). So the test records every storage write and every cache opening of the whole run, and none holds an R value.
  - The drag on the R task ends. The reloads then answer with the board again, so the columns are back. A drop of the old drag on a real column sends no move. A new drag with the same drop sends the move, as a control.
  - The editor on another R task shows no R data.
  - After a sign-out in one of two live tabs, no queued refetch runs in either tab.
  - A resumed tab that finds no session leaves localStorage, sessionStorage and Cache Storage empty, and opens no IndexedDB database.
- AC7: (AT-136.2, AT-136.3, AT-136.13, AT-136.16, AT-136.20, AT-136.21, AT-136.24, AT-136.25, AT-136.28) The server answer is held.
  - The saved messages of Move to, a drop, a reorder and the task-detail Save are absent while the answer is held. They show only after the answer.
  - A task-detail Save answered with 403 or 409 replaces Saving. with the failure alert.
  - A visible pending indicator on the board for Move to, a drop and a reorder: these tests are expected failures. The built board only disables its controls.
- AC8: (AT-108.5, AT-108.6, AT-108.22, AT-108.23) Playwright tests on the throwaway e2e stack.
  - In the account switch with the task opening, every address of both tabs holds only IDs, and every `/api/v1/` answer carries `Cache-Control: no-store`.
  - A has two background tabs, a real Cache Storage page and the board filter "page list". B signs in in a third tab. No frame of a background tab shows the cached page or the filter of A.
- AC9: (AT-136.11) The packet adds no test. The PR draft lists the case as a deferral candidate for the approver.
- AC10: The packet changes no application code. A check that fails because of the application is a separate test, marked as an expected failure. Its title names the case. `tests/test_e2e_at108.py` registers the new Playwright file.

## Security considerations
- Auth/authz impact: none. The tests check the AC-27 and AC-29 closure, purge and deadline rules. They do not change them.
- Input handling or injection risk: none.
- Secrets or credential handling: none. The tests use the existing synthetic sessions.
- Data exposure or privacy impact: none. The tests prove that no data of a lost project reaches the client.
- File system access impact: none.
- Network or external service impact: none. The API tests use a PostgreSQL 17 test container. The browser tests use the throwaway e2e stack.
- Dependency or supply-chain impact: none. No new dependency.
- Security notes for reviewers/testers: the closure and purge tests are access tests. A later change that keeps a revoked subscription open, or that keeps data of a lost project in a tab, fails them.

## Edge cases
- The closure clock starts at the commit of the revocation, not at the HTTP answer (run record, section 6, round 3).
- The deadline and suspension cases send event frames, not only heartbeats.
- The two-tab cases keep both tabs open during the access loss.
- The reconnect cases use the live client of the app, not a stubbed reconnect.
- The indicator case does not freeze `Date.now`.

## Test guidance
- The test plan maps each case to its test.

## Follow-ups
- A docs packet records the results of these cases in the run record. The catalogue stays unchanged (DEC-50.13).
- The board has no visible pending indicator (AC7). A code packet adds one, or David decides that the disabled controls are the pending state. Then the four expected-fail marks go.

## Open risks
- Timing cases run on a shared host. Each bound is the bound of the case, with no added margin.
- The web tests answer from an in-memory store, not from the API server. The API tests prove the server side of the same cases.

## Decision log
- 2026-12-21: one new test file for each group of cases, so the existing tests keep their assertions.
- 2026-12-21: the AT-88 closure tests start the clock before the request. This clock is an upper bound of the time from the commit. The AT-102 tests record the commit itself.
- 2026-12-22, round 2: each negative assertion in the new tests now has a positive control in the same test. The PR draft lists each change.
- 2026-12-22, round 2: AT-107.2 no longer claims a purge of browser storage. The app stores no R value there, so the test checks every write of the run.
- 2026-12-21: AT-136.11 gets no test. Three of the four actions show no pending feedback to time, and a part measurement is option C of DEC-50.7, which David did not select.
