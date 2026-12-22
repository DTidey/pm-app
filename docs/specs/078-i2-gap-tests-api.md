# Increment 2 Gap tests, part A (API and access)

**Spec file:** `docs/specs/078-i2-gap-tests-api.md`  
**Spec slug:** i2-gap-tests-api  
**Status:** Done  
**Owner:** Hermes (for David Tidey)  
**Date:** 2026-12-21

## Problem statement
- The Increment 2 catalogue run (`docs/reviews/increment-2-catalogue-run.md`, section 5) lists Gap cases of built behaviour. No test on `main` proves the whole expected outcome of each case.
- DEC-50.7 A: a test-only packet adds the missing tests, as packet 049 did. DEC-50.21 row 2 names this work.
- DEC-50.6 B: the grant removal of AT-106 pairs with a write that depends on the grant, a task edit by the grantee.
- This packet is part A: the API, database, web and access cases. Part B (packet 080) holds the live, session and browser cases of AT-62, AT-65, AT-66, AT-88, AT-89, AT-90, AT-100, AT-102, AT-107, AT-108 and AT-136.
- Goal: one test for each of the 39 part A cases. Each test has the setup and the scope words of the run record, section 9.
- Expected outcome: each case has a passing test on this branch, or it is a deferral candidate for the approver. The application code does not change.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| DEC-50.7 | C | 07-decision-register.md | Adds the tests for the part A Gap cases |
| DEC-50.6 | C | 07-decision-register.md | Pairs the AT-106 grant removal with a task edit by the grantee |
| DEC-50.5 | C | 07-decision-register.md | AT-111.7 checks the audit of the suspension only |
| DEC-50.21 | C | 07-decision-register.md | Row 2, part A |
| AT-01 | C | 06-delivery-and-acceptance.md | AT-01.3, AT-01.7 |
| AT-07 | C | 06-delivery-and-acceptance.md | AT-07.6 |
| AT-28 | C | 06-delivery-and-acceptance.md | AT-28.1, AT-28.3, AT-28.7 |
| AT-37 | C / P | 06-delivery-and-acceptance.md | AT-37.4 (P part) |
| AT-92 | C / P | 06-delivery-and-acceptance.md | AT-92.8 (P part), AT-92.12 |
| AT-95 | C | 06-delivery-and-acceptance.md | AT-95.2 |
| AT-96 | C | 06-delivery-and-acceptance.md | AT-96.1, AT-96.5, AT-96.11 |
| AT-97 | C | 06-delivery-and-acceptance.md | AT-97.1, AT-97.2, AT-97.11 |
| AT-98 | C | 06-delivery-and-acceptance.md | AT-98.5, AT-98.11, AT-98.13 |
| AT-133 | C / P | 06-delivery-and-acceptance.md | AT-133.2, AT-133.4, AT-133.6 |
| AT-137 | C / P | 06-delivery-and-acceptance.md | AT-137.9. AT-137.12 is a deferral candidate |
| AT-15 | P | 03-access-control.md | AT-15.3, AT-15.6 |
| AT-22 | C | 03-access-control.md | AT-22.2 to AT-22.5 |
| AT-38 | C | 03-access-control.md | AT-38.7, AT-38.11 |
| AT-41 | C | 03-access-control.md | AT-41.4 |
| AT-106 | C | 03-access-control.md | AT-106.7, AT-106.12 |
| AT-110 | C / P | 03-access-control.md | AT-110.5 |
| AT-111 | C / P | 03-access-control.md | AT-111.2, AT-111.6, AT-111.7 |
| AC-01, AC-02, AC-04, AC-05, AC-08, AC-12, AC-16, AC-18, AC-28 | C | 03-access-control.md | The tests check these rules. They do not change them |
| D-05, CON-01, KX-02, KX-04, KX-10, KX-11, FND-01 | C | 01-work-management.md | The tests check these rules |

## Scope
In scope:
- pytest tests with PostgreSQL 17 in testcontainers for the API, database and access cases.
- Vitest tests for AT-22.5, AT-97.1 (web part) and AT-98.5.
- One Playwright test for AT-96.1, because "keys alone" needs a real browser.
- This spec, the test plan, the PR draft, the changelog fragment and the log file.

Out of scope / non-goals:
- A change to application code, migrations, dependencies, requirements, the decision register or other specs.
- The review records in `docs/reviews/`.
- Part B (packet 080) and Increment 3 work.
- AT-111.8. DEC-50.5 removes it.

## Assumptions
- The behaviour is built. A test that shows a difference keeps an expected-failure mark with the case ID, and the PR lists it for the approver.
- Result: every test passes. No test has an expected-failure mark.
- AT-137.12 needs a risk/issue record. Risks and issues come in Increment 4, so the packet writes no partial test (DEC-50.7, option C is not selected). The PR lists it as a deferral candidate.

## Proposed behavior / API
### Public interface
- No change. The packet adds tests only.
- New test files:
  - `api/tests/test_gap_projects_api.py`
  - `api/tests/test_gap_task_writes_api.py`
  - `api/tests/test_gap_access_api.py`
  - `api/tests/test_gap_order_api.py`
  - `api/tests/test_gap_admin_api.py`
  - `e2e/tests/manual-m1-keyboard-reorder.spec.ts`
- Existing test files with new tests: `api/tests/test_operator.py`, `api/tests/test_session_purge.py`, `api/tests/test_search_api.py`, `web/src/AdminUsers.test.tsx`, `web/src/Board.test.tsx` and `web/src/BoardOrder.test.tsx`.

### Inputs / outputs
- Inputs: the existing API routes, the operator command, the purge loop and the web screens.
- Outputs: test results.

### Examples
```bash
UV_NO_SYNC=1 uv run --no-sync pytest api/tests/test_gap_access_api.py -q
npm --prefix web test -- BoardOrder -t "AT-97.1"
```

## Acceptance criteria
- AC1: (AT-01.3, AT-01.7, AT-98.11, AT-98.13) A project created through the API has a board with four empty columns. A project of an administrator is in the combined project list. Projects created through the API have unique `P-n` display IDs, and the numbers increase in creation order.
- AC2: (AT-07.6, AT-28.1, AT-28.3, AT-28.7, AT-37.4) A viewer edit, assign and unassign change nothing, also with a real assignee. A stale write gets the conflict answer with the reload message and commits no field of two. Of two concurrent edits, the stored values are those of the committed edit. Each client text field of each write route refuses a NUL character.
- AC3: (AT-38.7, AT-41.4, AT-38.11) On a project that a Portfolio viewer can read, a task read and a team change get the missing-task answer. The task does not change.
- AC4: (AT-15.3, AT-15.6, AT-22.2, AT-22.3, AT-22.4) After one of two routes goes, the task stays readable and writable. A promoted viewer keeps the same memberships, gets 404 for a restricted project without a grant, and gets a denial for each administration request.
- AC5: (AT-106.7, AT-106.12, DEC-50.6) The grant removal holds, and the grantee edits a task of the project. The edit waits, then gets the missing-task answer. Nothing of the edit commits.
- AC6: (AT-92.8, AT-92.12, AT-95.2, AT-96.5, AT-96.11, AT-97.1, AT-97.2, AT-97.11) A hidden neighbour on the project board gives the answer of a missing neighbour. The reload of an ungranted Contributor holds no hidden card, position or count. A new task is at the bottom of To Do on each board where it appears. A reorder and a detail edit do not conflict. The last of two concurrent reorders sets the final position. The Sort by options, the order of each column and the manual order without a sort are as KX-11 states.
- AC7: (AT-96.1) In a real browser, each of the four reorder actions moves the card with keys alone.
- AC8: (AT-22.5, AT-98.5, AT-97.1 web part) The user screen confirms the new role of a promoted viewer. Each card of each column shows its display ID. The Sort by control lists the five options with manual order as the default.
- AC9: (AT-110.5, AT-111.2, AT-111.6, AT-111.7) A bootstrap rerun leaves a second profile unchanged. After A suspends B, the downgrade of A gets `409 last_administrator`. The audit records the recovery run and the suspension of B.
- AC10: (AT-133.2, AT-133.4, AT-133.6) The start-up runs the session purge. The purge loop waits 3,600 seconds between runs, and each run repeats the outbox purge and the session purge.
- AC11: (AT-137.9) Each next-page cursor of a search holds only the term context and the sort key of the last shown row. It holds no sequence value, no total and no count of issued numbers.
- AC12: The packet changes no application code. Each new test passes, or it has an expected-failure mark that names its case.

## Security considerations
- Auth/authz impact: none. The tests check the access rules. They do not change them.
- Input handling or injection risk: none. AT-37.4 checks the existing NUL refusal.
- Secrets or credential handling: none. The tests use the synthetic sessions and the fake issuer.
- Data exposure or privacy impact: none. AT-92.12, AT-38.7 and AT-137.9 check that no hidden data leaks.
- File system access impact: none.
- Network or external service impact: none. The API tests use a PostgreSQL 17 test container. The Playwright test uses the throwaway e2e stack.
- Dependency or supply-chain impact: none. No new dependency.
- Security notes for reviewers/testers: AC3, AC4, AC5 and AC9 are authority tests. A future change that widens access fails them.

## Edge cases
- AT-07.6: the task has an assignee, so a wrong unassign has a visible effect.
- AT-28.3: the stale write changes two fields.
- AT-15.3 and AT-15.6: each route is removed in turn. The last removal then denies the read and the edit.
- AT-96.11 and AT-96.5: both orders run, with controlled pauses and a lock wait.
- AT-97.2: every column holds three cards, so each column shows its own order.
- AT-38.7 and AT-41.4: an organisation project and a restricted project with a person grant.

## Test guidance
- AC1 -> `api/tests/test_gap_projects_api.py`
- AC2 -> `api/tests/test_gap_task_writes_api.py::test_at07_6_*`, `test_at28_*`, `test_at37_4_*`
- AC3 -> `api/tests/test_gap_task_writes_api.py::test_at38_7_at41_4_*`, `test_at38_11_*`
- AC4 -> `api/tests/test_gap_access_api.py::test_at15_3_6_*`, `test_at22_*`
- AC5 -> `api/tests/test_gap_access_api.py::test_at106_7_12_grant_removal_rejects_grantee_edit`
- AC6 -> `api/tests/test_gap_order_api.py`
- AC7 -> `e2e/tests/manual-m1-keyboard-reorder.spec.ts`
- AC8 -> `web/src/AdminUsers.test.tsx`, `web/src/Board.test.tsx`, `web/src/BoardOrder.test.tsx`, the "AT-" titles
- AC9 -> `api/tests/test_operator.py::test_at110_5_*`, `test_at111_6_*`, `api/tests/test_gap_admin_api.py`
- AC10 -> `api/tests/test_session_purge.py::test_at133_*`
- AC11 -> `api/tests/test_search_api.py::test_at137_9_cursor_holds_no_sequence_position`
- AC12 -> `git diff --stat origin/main` shows test files and documents only

## Follow-ups
- AT-137.12: a deferral in a DEC with the four DEC-37.2 fields, or a test when risks and issues exist (Increment 4).
- The next acceptance run cites these tests. The run record keeps the state on `9f15750`.

## Open risks
- AT-133.2 and AT-133.6 replace the wait of the purge loop with a recording fake. The test proves the 3,600-second period, not a wall-clock hour.

## Decision log
- 2026-12-21: AT-106.7 and AT-106.12 follow DEC-50.6. The grant removal holds after its revision increment, and the grantee edit waits for the lock. `test_at106_grant_removal` stays for AT-106.8 and AT-106.9.
- 2026-12-21: AT-96.1 runs in the `manual-sessions` Playwright project, through its file name pattern. A new project needs a change of `e2e/playwright.config.ts`, and it adds no check.
- 2026-12-21: AT-37.4 covers every client text field of the request bodies. These are the task create and edit, the project create, and the team create and update.
