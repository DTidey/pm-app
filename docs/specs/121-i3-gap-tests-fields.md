# Increment 3 gap tests, part B: field values, the CF-10 job and the audit

**Spec file:** `docs/specs/121-i3-gap-tests-fields.md`  
**Spec slug:** i3-gap-tests-fields  
**Status:** Done  
**Owner:** Hermes (for David Tidey)  
**Date:** 2026-12-25

## Problem statement
- The Increment 3 acceptance run (packet 118) found 95 Gap cases on `c702e18`. For most of them, the behaviour is built, but a test proves only a part.
- `docs/reviews/increment-3-acceptance.md`, section 8, sorts the Gap cases into groups A to E. Groups A to D are test-only packets, as packets 078 and 080 were for Increment 2.
- David approved this packet on 2026-12-25. It closes group B: 21 cases of field values, the CF-10 job and the audit.
- Goal: one test for each case that proves the full expected outcome, with the setup and the scope words of the case.
- Expected outcome: each case has a test. The application code does not change.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| TEST-01 | C | 06-delivery-and-acceptance.md | Gives evidence for atomic child cases of AT-55, AT-57 to AT-61 and AT-99 |
| AT-55, AT-57, AT-58, AT-59, AT-60, AT-61, AT-99 | C | 06-delivery-and-acceptance.md | Tests the 21 group B cases of the catalogue |
| CF-09, CF-10, CF-11, CF-12, CF-14 | C | 01-work-management.md | Tested, not changed |
| AC-24 | C | 03-access-control.md | Tested, not changed: the audit of the project custom field changes by the owner |
| ACT-01 | C | 01-work-management.md | Tested, not changed: the activity of a long text edit |
| JOB-01 | C | ARCHITECTURE.md | Tested, not changed: the durable job after a late worker start |
| DEC-21 | C | 07-decision-register.md | Tested, not changed: no reminder, and due date, priority and labels are custom fields only |

The packet changes no requirement, no marker, no decision and no application code.

## Scope
In scope:
- These 21 cases: AT-55.23, AT-55.35, AT-57.10, AT-58.7, AT-58.8, AT-58.12, AT-58.13, AT-58.14, AT-59.5, AT-59.7, AT-60.4, AT-60.16, AT-60.17, AT-60.18, AT-60.20, AT-61.22, AT-99.15, AT-99.16, AT-99.17, AT-99.18 and AT-99.19.
- pytest tests with PostgreSQL 17 in testcontainers. The CF-10 cases use the job worker of packet 104 in the test process.
- This spec, the test plan, the PR draft, a changelog fragment and a log file.

Out of scope / non-goals:
- A change to application code, a migration, a dependency, a requirement, the decision register, an ADR or another spec.
- The CF-10 job code. The fault hooks replace one function of the job for one test, as the packet 110 tests do.
- The cases of groups A, C, D and E.
- The review records in `docs/reviews/`, the catalogue in `docs/acceptance/` and the requirements in `docs/requirements/`. A later docs packet records the new results.

## Assumptions
- The behaviour is built. If a test shows a difference from the case, the test stays and is marked as an expected failure. The reason names the case. The packet does not fix the code.
- A case that needs a feature of a later increment gets no partial test. The PR draft lists it as a deferral candidate.
- AT-99.15 and AT-99.19 can only check absence, because main has no reminder feature and no built-in due date, priority or labels (catalogue open item 17).

## Proposed behavior / API
### Public interface
- No change. The packet adds tests only.

### Inputs / outputs
- Inputs: the existing API routes, the worker relay step and the Procrastinate worker.
- Outputs: test results.
- Error handling: no change.

## Acceptance criteria
- AC1: (AT-55.23, AT-55.35) Value limits and plain text.
  - A number value of -10^15 - 1 is refused on an update and on a create, and nothing is written.
  - A text value that contains HTML is stored and read back unchanged as plain text.
- AC2: (AT-57.10) After the restore of a retired field, the task read shows the same value as before the retirement.
- AC3: (AT-58.7, AT-58.8) After an option rename:
  - the task read and the activity entry show the new label
  - the card on the project board and on the team board shows the new label
  - the board filter and its field list show the new label
  - the stored values do not change.
- AC4: (AT-58.12, AT-58.13, AT-58.14) The CF-10 job.
  - An option removal request older than 24 hours survives an outbox purge before the worker starts. The worker then applies the mapping.
  - A job that fails after it changed some tasks leaves every task at its old value.
  - A read of the affected tasks while the job transaction is open shows all old values. After the commit, it shows all new values. No read shows a mix.
- AC5: (AT-59.5, AT-59.7) The limit of 30 active project custom fields.
  - Retired project custom fields do not count, so the owner creates the 30th active field.
  - A restore at 30 active project custom fields is refused.
- AC6: (AT-60.4, AT-60.16, AT-60.17, AT-60.18, AT-60.20) Activity and audit.
  - A long text edit over a stored long text value writes an entry and a stored activity row with no old text.
  - The owner's label change, retirement and restore of a project custom field of Intranet refresh each have their audit entry.
  - An allowed type conversion has a `field.converted` audit entry.
- AC7: (AT-61.22) The task detail shows a promoted text field with its value.
- AC8: (AT-99.15 to AT-99.19) Due date, priority and labels are custom fields only (DEC-21).
  - After a past, a today and a near "Due date" pass, no deadline reminder and no notification refers to the tasks.
  - A change of "Priority" or "Labels" writes no notification.
  - The task detail and the board cards show the values only as custom fields.
- AC9: The packet changes no application code. A check that fails because of the application is a separate test, marked as an expected failure. Its reason names the case.

## Security considerations
- Auth/authz impact: none. The tests check the AC-24 audit of the owner's changes. They do not change a rule.
- Input handling or injection risk: none. AT-55.35 proves that the server stores HTML as plain text, unchanged. The screen escaping has its own tests (AT-55.36, AT-55.37).
- Secrets or credential handling: none. The tests use the existing synthetic sessions.
- Data exposure or privacy impact: none. AT-60.4 proves that the activity holds no long text.
- File system access impact: none.
- Network or external service impact: none. The tests use a PostgreSQL 17 test container.
- Dependency or supply-chain impact: none. No new dependency.
- Security notes for reviewers/testers: the fault hooks replace `_update_values` of `pm.modules.fields.apply` with `monkeypatch` for one test only.

## Edge cases
- AT-58.13: the job changes two of four tasks inside its transaction, then fails. Each of the 3 runs of the budget does the same.
- AT-58.14: a reader polls the values of all affected tasks in one statement through the whole job.
- AT-59.7: a retired field of another project still restores at the limit of Intranet refresh.
- AT-99.15, AT-99.16: the seed reference time is 40 days ago, so every due date of the fixture is in the past when the test reads.

## Test guidance
- The test plan maps each case to its test.

## Follow-ups
- A docs packet records the results of these cases in the run record. The catalogue stays unchanged (spec 115).

## Open risks
- AT-99.15 and AT-99.19 prove absence on main. A later increment that adds a reminder or a built-in field must change these tests on purpose.

## Decision log
- 2026-12-25: three new test files, so the existing tests keep their assertions.
- 2026-12-25: the AT-99.16 assignments are fixture rows, so they write no assignment notification. The case then counts every notification that refers to the tasks.
