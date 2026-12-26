# Increment 3 Gap tests, section 8 cases (AT-140 to AT-145)

**Spec file:** `docs/specs/135-i3-gap-tests-section-8.md`  
**Spec slug:** i3-gap-tests-section-8  
**Status:** Done  
**Owner:** Hermes (for David Tidey)  
**Date:** 2026-12-26

## Problem statement
- Packets 127, 130 and 133 added the parents AT-140 to AT-145 and their child cases to section 8 of the Increment 3 catalogue (`docs/acceptance/increment-3-catalogue.md`).
- The cases come from DEC-55.2, DEC-56 and DEC-58.
- Section 11 of the catalogue lists 24 of these cases as gaps. For each gap, the behaviour is built, but a test proves only a part, or no test exists.
- Hermes started this test-only packet on 2026-12-26 under the scheduling rule of David. Packets 120 and 123 are the model.
- Goal: one test for each case that proves the full expected outcome, with the setup and the scope words of the case.
- Expected outcome: each case has a test. The application code does not change.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| TEST-01 | C | 06-delivery-and-acceptance.md | Gives evidence for atomic child cases |
| AT-140 | C | 06-delivery-and-acceptance.md | AT-140.2: a removed assignee gets no status notification |
| AT-141 | C | 06-delivery-and-acceptance.md | AT-141.1, .2, .4, .7, .9, .10, .23, .32, .38, .39, .40, .43, .44, .45, .47, .49 and .50 |
| AT-142 | C | 06-delivery-and-acceptance.md | AT-142.4, AT-142.9 and AT-142.18: the team retirement checklist |
| AT-143 | C | 06-delivery-and-acceptance.md | AT-143.13: the inactive-owner list offers no change control |
| AT-144 | C | 06-delivery-and-acceptance.md | AT-144.13: Back to board on a team board with an anchor card that left the board |
| AT-145 | C | 06-delivery-and-acceptance.md | AT-145.8: "More fields" shows only the task fields that the creator can write |
| NT-01, BK-01, BK-02, ON-02, KX-06, KX-07, CF-05 | C | 01-work-management.md | Tested, not changed |
| AC-08, AC-17 | C | 03-access-control.md | Tested, not changed |
| DEC-41.1, DEC-42.3, DEC-52.6, DEC-52.9, DEC-52.11, DEC-52.15, DEC-53.1, DEC-56.2, DEC-56.5, DEC-58.1, DEC-58.2, DEC-58.3 | C | 07-decision-register.md | Tested, not changed |

## Scope
In scope:
- These 24 cases:
  - AT-140.2
  - AT-141.1, AT-141.2, AT-141.4, AT-141.7, AT-141.9, AT-141.10, AT-141.23, AT-141.32 and AT-141.38
  - AT-141.39, AT-141.40, AT-141.43, AT-141.44, AT-141.45, AT-141.47, AT-141.49 and AT-141.50
  - AT-142.4, AT-142.9 and AT-142.18
  - AT-143.13, AT-144.13 and AT-145.8.
- pytest tests for the API cases.
- Vitest tests for the web cases: AT-141.23, AT-143.13, AT-144.13 and AT-145.8.
- This spec, the test plan, the PR draft, a changelog fragment and a log file.

Out of scope / non-goals:
- A change to application code, a migration, a dependency, a requirement, the decision register, an ADR or another spec.
- The other gaps of section 11 of the catalogue, that is the cases of sections 4 to 7.
- The review records in `docs/reviews/` and the catalogue in `docs/acceptance/`. A later catalogue packet records the new evidence.

## Assumptions
- The behaviour is built. If a test shows a difference from the case, the test stays and is marked as an expected failure. The reason names the case. The packet does not fix the code.
- A case that needs a feature of a later increment gets no partial test. The PR draft lists it as a deferral candidate.
- The cases can use the access fixture with the rows of each test (DEC-55.5).

## Proposed behavior / API
### Public interface
- No change. The packet adds tests only.

### Inputs / outputs
- Inputs: the existing API routes and web screens.
- Outputs: test results.
- Error handling: no change.

## Acceptance criteria
- AC1: (AT-140.2) A task has `admin` as assignee. `contributor` was an assignee and was removed before the change. The owner moves the task to In Progress. `contributor` gets no status notification. `admin` gets one.
- AC2: (AT-141.1, AT-141.2, AT-141.4, AT-141.32) The tests read the stored assignees after a bulk replacement:
  - each task that had X has Y in place of X (AT-141.1)
  - a third assignee W stays, with Y (AT-141.2) and with no Y (AT-141.4)
  - after a refused batch, the Intranet refresh task keeps X (AT-141.32).
- AC3: (AT-141.7, AT-141.9, AT-141.10) The task is in a Cancelled or Completed project that is not archived. A bulk team change of the task is refused with `denied`. The actor is the administrator (AT-141.7) or a Contributor who reads the task (AT-141.9, AT-141.10). The task does not change.
- AC4: (AT-141.38) After a bulk replacement on two tasks, each task has exactly one new activity entry, the replacement entry.
- AC5: (AT-141.39, AT-141.40, AT-141.43) The service accepts a bulk team change to Data, and each task gets Data. The actors are:
  - `stranger`, a Contributor with no team and no assignment, on organisation project tasks (AT-141.39)
  - `contributor`, who reads Research pipeline through the Platform grant (AT-141.40)
  - `contributor` as a member of Platform and of Data, on an operational task (AT-141.43).
- AC6: (AT-141.44, AT-141.45) A bulk replacement on an operational Platform task with a non-member (AT-141.44) or a suspended member (AT-141.45) as Y is refused. The task keeps X.
- AC7: (AT-141.47) `contributor` sends a bulk team change write with a task that `contributor` cannot read. A second write has a missing task ID in its place. The two writes get the same full answer: status, headers except the date, and body.
- AC8: (AT-141.49, AT-141.50) A selected task that the batch does not change gets no activity entry. The stored entries and the activity read stay the same.
- AC9: (AT-142.4, AT-142.9, AT-142.18) The retirement checklist:
  - the outstanding tasks of Data list the To Do tasks of the Planned projects Finance review and Private budget (AT-142.4)
  - after the administrator moves each listed task to Done, the retirement succeeds (AT-142.9)
  - with an open Platform task and no Data task, the retirement of Data succeeds (AT-142.18).
- AC10: (AT-141.23) The bulk confirmation dialog shows the action as its title, for a team change and for a replacement.
- AC11: (AT-143.13) The inactive-owner list has no button, link, form field, menu or editable cell.
- AC12: (AT-144.13) On a team board, a stored anchor card that left the board gives the stored scroll offset of 1234 px.
- AC13: (AT-145.8) "More fields" shows only the active task fields of the organisation and of the chosen project. It does not show a retired field or a field of another project. The create sends only the keys of the shown fields.
- AC14: The packet changes no application code. A check that fails because of the application is a separate test, marked as an expected failure, with the case in its name.

## Security considerations
- Auth/authz impact: none. The tests check the AC-08, AC-17, BK-02 and ON-02 rules. They do not change them.
- Input handling or injection risk: none.
- Secrets or credential handling: none. The tests use the synthetic sessions of the test fixture.
- Data exposure or privacy impact: none. AT-141.47 proves that a hidden task gets the answer of a missing task ID (DEC-58.1).
- File system access impact: none.
- Network or external service impact: none.
- Dependency or supply-chain impact: none. No new dependency.
- Security notes for reviewers/testers: AT-141.47 is a non-disclosure test. A later change that answers a hidden task differently from a missing task ID fails it.

## Edge cases
- AT-141.2 and AT-141.4: W is assigned before the batch, not during it.
- AT-141.9 and AT-141.10: the Contributor reads the task through a team grant. The test checks the read before the refusal.
- AT-141.39: the actor has no team membership and no assignment.
- AT-141.47: the hidden task is the 100th of 100 IDs.
- AT-142.9: the listed tasks are operational, and Data has a Done task and an archived task.

## Test guidance
- The test plan maps each case to its test.

## Follow-ups
- A later catalogue packet records the evidence of these cases in the catalogue.

## Open risks
- The web tests answer from stubbed API answers, not from the API server. The API tests of AT-141 and the field value tests prove the server side.

## Decision log
- 2026-12-26: the API cases go in two new files, `api/tests/test_i3_gap_section8_bulk.py` (AT-141) and `api/tests/test_i3_gap_section8_api.py` (AT-140 and AT-142). The web cases are new tests in the files that hold their screen fixtures. No existing assertion changes.
- 2026-12-26: AT-145.8 uses the server rule for a writable task field, `_available` in `api/src/pm/modules/fields/task_values.py`. The log file records the reason.
