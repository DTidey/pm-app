# Increment 3 Gap tests, part D: screens

**Spec file:** `docs/specs/123-i3-gap-tests-screens.md`  
**Spec slug:** i3-gap-tests-screens  
**Status:** Done  
**Owner:** Hermes (for David Tidey)  
**Date:** 2026-12-25

## Problem statement
- The Increment 3 acceptance run (packet 118, on `c702e18`) gives 95 Gap cases. `docs/reviews/increment-3-acceptance.md`, section 8, sorts them into five groups.
- For most of them, the behaviour is built, but a test proves only a part, or no test exists.
- Group D holds 10 screen cases. David approved this test-only packet on 2026-12-25. Packets 078 and 080 are the model.
- Goal: one test for each case that proves the full expected outcome, with the setup and the scope words of the case.
- Expected outcome: each case has a test. The application code does not change.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| TEST-01 | C | 06-delivery-and-acceptance.md | Gives evidence for atomic child cases |
| AT-04 | C | 06-delivery-and-acceptance.md | AT-04.10: the project board shows the cards of both teams |
| AT-09 | P | 06-delivery-and-acceptance.md | AT-09.8: a comment added through the team board shows through the project board |
| AT-29 | C / P | 06-delivery-and-acceptance.md | AT-29.11 (P part): the screen shows the time of the hide |
| AT-61 | C | 06-delivery-and-acceptance.md | AT-61.7: no filter control for a URL field |
| AT-82 | C | 03-access-control.md, 06-delivery-and-acceptance.md | AT-82.5: a task page opened after a move shows no field of the old project |
| AT-97 | C | 06-delivery-and-acceptance.md | AT-97.36, AT-97.41 and AT-97.42: custom field sort rules on the screens |
| AT-122 | C | 06-delivery-and-acceptance.md | AT-122.15: the person picker shows no email address |
| AT-123 | C | 06-delivery-and-acceptance.md | AT-123.2: the move confirmation names the fields whose values the move removes |
| KB-01, KB-02, D-01, CO-01 | C / P | 01-work-management.md | Tested, not changed |
| CF-13, CF-16, CF-17, KX-11 | C / P | 01-work-management.md | Tested, not changed. The tested parts are C |
| AC-25 | C | 03-access-control.md | Rule 23, tested, not changed |
| DEC-24, DEC-28.3, DEC-37.3 | C | 07-decision-register.md | Tested, not changed |

## Scope
In scope:
- These 10 cases: AT-04.10, AT-09.8, AT-29.11, AT-61.7, AT-82.5, AT-97.36, AT-97.41, AT-97.42, AT-122.15 and AT-123.2.
- Vitest tests for the web cases.
- A Playwright test for AT-09.8, because the case needs two signed-in users on the real stack.
- This spec, the test plan, the PR draft, a changelog fragment and a log file.

Out of scope / non-goals:
- A change to application code, a migration, a dependency, a requirement, the decision register, an ADR or another spec.
- The cases of groups A, B, C and E.
- The review records in `docs/reviews/` and the catalogue in `docs/acceptance/`. A later docs packet records the new results.

## Assumptions
- The behaviour is built. If a test shows a difference from the case, the test stays and is marked as an expected failure. The reason names the case. The packet does not fix the code.
- A case that needs a feature of a later increment gets no partial test. The PR draft lists it as a deferral candidate.

## Proposed behavior / API
### Public interface
- No change. The packet adds tests only.

### Inputs / outputs
- Inputs: the existing web screens and, for AT-09.8, the throwaway e2e stack.
- Outputs: test results.
- Error handling: no change.

## Acceptance criteria
- AC1: (AT-04.10) A project board answer holds a Platform card and a Data card in To Do, and a Data card in Blocked. Each card shows in its column with its own team name.
- AC2: (AT-09.8) On the e2e stack, the contributor opens a task from the Platform team board and adds a comment. The owner opens the same task from the project board. The discussion shows the same comment, with its author.
- AC3: (AT-29.11) An administrator reads a hidden comment. The moderation line shows the time of the hide in a `time` element, not the time of the comment.
- AC4: (AT-61.7) A project board has an organisation URL field and a single-select field. The filter controls hold the single-select control and no control for the URL field. Sort by offers the URL field, so the field list was read.
- AC5: (AT-82.5) A task page opens after a move from Intranet refresh to Research. The task answer holds no field of Intranet refresh. No label or value of an Intranet refresh field shows. The organisation field and the removal activity entry show.
- AC6: (AT-97.36) A project board is sorted by a custom number field. A drop on a card or on the column of the same column sends no request. No card has the reorder controls. A drop in another column still sends the move without a drop position.
- AC7: (AT-97.41, AT-97.42) The field list holds two sortable organisation fields.
  - My tasks has no sort or direction control and no control that names a field. A custom field sort in the address adds no parameter to the list request.
  - The search page and the header search form have no sort or direction control and no control that names a field. The search request has no sort parameter.
- AC8: (AT-122.15) On the task page, the person picker searches. One person of the answer carries an email address. The page shows no email address, before and after the choice. The name and the team names show.
- AC9: (AT-123.2) A task in Intranet refresh has values in two fields of that project. The owner chooses Research in the move form. The confirmation states that the move removes the values of these fields and names both. It holds no value. It shows only while a destination is chosen.
- AC10: The packet changes no application code. A check that fails because of the application is a separate test, marked as an expected failure, with the case in its title.

## Security considerations
- Auth/authz impact: none. The tests check the AC-25 rule 23 and CF-16 rules on the screens. They do not change them.
- Input handling or injection risk: none.
- Secrets or credential handling: none. The Playwright test uses the existing synthetic sessions of the e2e stack.
- Data exposure or privacy impact: none. The tests prove that no email address and no field of an old project shows.
- File system access impact: none.
- Network or external service impact: none. The Playwright test uses the throwaway e2e stack.
- Dependency or supply-chain impact: none. No new dependency.
- Security notes for reviewers/testers: AT-82.5 and AT-122.15 are exposure tests. A later change that shows an email address or a field of the old project fails them.

## Edge cases
- AT-04.10: a Platform card and a Data card share one column.
- AT-97.36: drops on a card and on the column itself, in two columns.
- AT-97.41: a custom field sort in the address of My tasks.
- AT-122.15: an answer that carries an email address against the C rule.
- AT-123.2: the statement goes when the destination is cleared.

## Test guidance
- The test plan maps each case to its test.

## Follow-ups
- A docs packet records the results of these cases in the run record. The catalogue stays unchanged.

## Open risks
- The web tests answer from stubbed API answers, not from the API server. The API tests of AT-82, AT-122 and AT-123 prove the server side.

## Decision log
- 2026-12-25: each case gets a new test in the test file that holds its screen fixtures. No existing assertion changes.
- 2026-12-25: AT-09.8 is a new Playwright test in `e2e/tests/comments.spec.ts` with its own project and task. It needs no data of the first case of the file, and no new Playwright project.
