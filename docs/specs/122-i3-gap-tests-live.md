# Increment 3 Gap tests, part C: live team board

**Spec file:** `docs/specs/122-i3-gap-tests-live.md`  
**Spec slug:** i3-gap-tests-live  
**Status:** Done  
**Owner:** Hermes (for David Tidey)  
**Date:** 2026-12-25

## Problem statement
- The Increment 3 acceptance run (packet 118) found 95 Gap cases on `c702e18`. For most of them, the behaviour is built, but a test proves only a part.
- `docs/reviews/increment-3-acceptance.md`, section 8, sorts the gaps into five groups. Group C is the live team board, with 24 cases.
- Question Q7 (section 9.1) asked how to read AT-84.14. David chose answer A on 2026-12-25. So AT-84.14 joins group C, and this packet holds 25 cases.
- David approved this test-only packet on 2026-12-25. Packets 078 and 080 are the model.
- Goal: one test for each case that proves the full expected outcome, with the setup and the scope words of the case.
- Expected outcome: each case has a test. The application code does not change.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| TEST-01 | C | 06-delivery-and-acceptance.md | Gives evidence for atomic child cases |
| AT-62, AT-64 | C | 06-delivery-and-acceptance.md | Team board propagation, drag, filter and indicator cases. The comment unread count |
| AT-84, AT-86, AT-100, AT-104, AT-107 | C | 03-access-control.md | Restricted task events, the operational departure, the refetch match, hidden cards and the client purge on the team board |
| RT-01, RT-02, RT-04 | C | 01-work-management.md | Tested, not changed |
| CON-01, KX-05, NT-01 | C | 01-work-management.md | Tested, not changed |
| AC-08 note 13, AC-17, AC-18, AC-27, AC-29 | C | 03-access-control.md | Tested, not changed |
| DEC-29 | C | 07-decision-register.md | Tested, not changed. Frames hold identifiers only, and the client refetches |

## Scope
In scope:
- These 25 cases: AT-62.24, AT-62.25, AT-62.29 to AT-62.35, AT-62.37, AT-64.15, AT-84.4, AT-84.8 to AT-84.11, AT-84.13, AT-84.14, AT-86.5, AT-100.5, AT-104.4, AT-104.6, AT-104.7, AT-104.9 and AT-107.17.
- pytest tests with PostgreSQL 17 in testcontainers for the server cases.
- Vitest tests for the web cases.
- One added assertion in an existing Playwright test, for the AT-64.15 count.
- This spec, the test plan, the PR draft, a changelog fragment and a log file.

Out of scope / non-goals:
- A change to application code, a migration, a dependency, a requirement, the decision register, an ADR or another spec.
- The cases of groups A, B and D (packets 120 and 121, and part D). The other group E cases.
- The review records in `docs/reviews/` and the catalogue in `docs/acceptance/`. A later docs packet records the new results.

## Assumptions
- The behaviour is built. If a test shows a difference from the case, the test stays and is marked as an expected failure. The reason names the case. The packet does not fix the code.
- A case that needs a feature of a later increment gets no partial test. The PR draft lists it as a deferral candidate.
- AT-84.14 follows answer A of Q7 (David, 2026-12-25). The column invalidation and the refetch are the board outcome, and the task page shows the comment. The card gets no comment count.
- The live pytest tests use the existing `RT01_SECONDS` bound of 2 seconds (record item 10). The packet raises no bound.
- AT-107 uses the membership removal as the trigger, as the cited tests do (question Q4).

## Proposed behavior / API
### Public interface
- No change. The packet adds tests only.

### Inputs / outputs
- Inputs: the existing API routes, the live endpoint and the web screens.
- Outputs: test results.
- Error handling: no change.

## Acceptance criteria
- AC1: (AT-62.24, AT-62.25, AT-62.29 to AT-62.35, AT-62.37) The team board of B follows the writes of A live.
  - pytest: B gets the column frame of an assignee change within the RT-01 bound, and the refetch shows the new assignees.
  - pytest: B on the Data team board gets the frame of a team change to Data, and the refetch shows the card.
  - pytest: a drop with the revisions of the drag start gets `409 revision_conflict` after a live move of the card. The move of A stays.
  - pytest: a drop after live moves of other cards saves.
  - Vitest: the card shows the new assignees and the new card arrives on the Data board with no manual refresh.
  - Vitest: the dragged card does not move during live moves of itself or of other cards, and no column reloads until the drop.
  - Vitest: the drop after a live move of the card gets the CON-01 conflict and does not save. The drop after live moves of other cards saves.
  - Vitest: a filtered team board loses a task that no longer matches, with a notice that names no task.
  - Vitest: the team board indicator shows Reconnecting with the time of the last update received.
- AC2: (AT-64.15) The Playwright test of the AT-64 comment part checks the unread count link of B.
  - The link shows one more unread notification right after the comment.
  - No other event comes first, and the page does not reload.
- AC3: (AT-84.4, AT-84.8 to AT-84.11, AT-84.13, AT-84.14) W has no grant to R. G reads R.
  - A move of an R task to another column gives W no event. G gets both column frames, and a readable move reaches W.
  - After changes to R tasks, W disconnects, reconnects and refetches. The column counts of W do not change. The counts of G change.
  - G gets an invalidation for the create, the edit and the move of an R task, each within the RT-01 bound. The refetch of G after each event shows the change.
  - A comment on an R task gives G the `comments` invalidation. The column refetch of G holds the card, and the discussion of the task shows the comment. W gets nothing.
  - Vitest: a `comments` frame reloads the team board column once with no user marker. The card shows no comment count.
- AC4: (AT-86.5) An administrator changes the team of an operational Platform task to Data. The Platform member gets `task.left_board` for the task on the Platform team board.
- AC5: (AT-100.5) A team board watcher without access to R runs two sessions, the second with 50 changes to R tasks. The team board refetches after the reconnect are equal in both runs.
- AC6: (AT-104.4, AT-104.6, AT-104.7, AT-104.9) Hidden cards in the To Do column of the Platform team board.
  - A hidden insert and a hidden Move to bottom leave the refetched board and column page of R1 unchanged.
  - A hidden write that runs the rank repair gives R1 no frame and leaves the refetched order of R1 unchanged. The repair rewrites the keys of the readable cards.
  - Team board reads, column pages, reorder answers, team board drops and their 409 answers hold no rank key and no stored rank value.
- AC7: (AT-107.17) Two tabs on the Data team board, with the filter options and an R task page open. After the purge control, no R card or value stays in the views or the stored query data. No R value goes to the browser storage, and no Cache Storage cache opens.
- AC8: The packet changes no application code. Each case ID is in a test name or a test title.

## Security considerations
- Auth/authz impact: none. The tests check the AC-27, AC-29 and AC-08 note 13 rules. They do not change them.
- Input handling or injection risk: none.
- Secrets or credential handling: none. The tests use the existing synthetic sessions.
- Data exposure or privacy impact: none. The tests prove that no data of a restricted project reaches a watcher without access.
- File system access impact: none.
- Network or external service impact: none. The API tests use a PostgreSQL 17 test container. The browser test uses the throwaway e2e stack.
- Dependency or supply-chain impact: none. No new dependency.
- Security notes for reviewers/testers: the AT-84, AT-104 and AT-107 tests are access tests. A later change that leaks an R event, a rank value or an R value in a tab fails them.

## Edge cases
- The timing cases start the clock before the write request, so the bound is stricter than a clock from the commit.
- Every negative assertion has a positive control in the same test.
- The rank repair starts from a long rank key, set with SQL on a hidden card before the first read of R1.
- The AT-100.5 runs restore the title and both revision counters of the shown task with SQL between the runs.
- The indicator case does not freeze `Date.now`.

## Test guidance
- The test plan maps each case to its test.

## Follow-ups
- A docs packet records the results of these cases in the run record. The catalogue stays unchanged.

## Open risks
- Timing cases run on a shared host. Each bound is the existing bound, with no added margin.
- The web tests answer from an in-memory store, not from the API server. The API tests prove the server side of the same cases.

## Decision log
- 2026-12-25: two new pytest files and two new Vitest files, so the existing tests keep their assertions.
- 2026-12-25: AT-64.15 is a missing assertion in the existing Playwright test. So the packet adds the assertion there, and adds no new browser test.
- 2026-12-25: AT-84.8 has its proof in the API reads of W. A Vitest stub can only echo the totals of the test.
