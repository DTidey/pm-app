# Increment 3 Gap tests, part A (API and access)

**Spec file:** `docs/specs/120-i3-gap-tests-api.md`  
**Spec slug:** i3-gap-tests-api  
**Status:** Done  
**Owner:** Hermes (for David Tidey)  
**Date:** 2026-12-25

## Problem statement
- The Increment 3 acceptance run (packet 118) on `c702e18` found 95 Gap cases. No test on `main` proves the whole expected outcome of these cases.
- `docs/reviews/increment-3-acceptance.md`, section 8, sorts the gaps into groups A to E. Group A holds the API and access cases.
- David approved this test-only packet on 2026-12-25. It follows packets 078 and 080, the Increment 2 gap tests.
- David answered Q3 with A on 2026-12-25. So this packet adds the owner transfer scenario of AT-106.21 to AT-106.24 with SQL, as the Increment 2 project-link tests did.
- Goal: one test for each of the 37 part A cases. Each test has the setup and the scope words of the catalogue case.
- Expected outcome: each case has a passing test on this branch, or it is an item for the approver. The application code does not change.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| AT-08 | C | 06-delivery-and-acceptance.md | AT-08.6 |
| AT-09 | P | 06-delivery-and-acceptance.md | AT-09.5 |
| AT-10 | C / P | 06-delivery-and-acceptance.md | AT-10.1 (C part) |
| AT-11 | C | 06-delivery-and-acceptance.md | AT-11.5 |
| AT-95 | C | 06-delivery-and-acceptance.md | AT-95.13, AT-95.27 |
| AT-38 | C | 03-access-control.md | AT-38.14, AT-38.15 |
| AT-41 | C | 03-access-control.md | AT-41.17 |
| AT-71 | C | 03-access-control.md | AT-71.6, AT-71.8, AT-71.10 |
| AT-72 | C | 03-access-control.md | AT-72.5, AT-72.9, AT-72.10, AT-72.11 |
| AT-73 | C / P | 03-access-control.md | AT-73.1, AT-73.2, AT-73.4 (C), AT-73.6 (P part) |
| AT-75 | C | 03-access-control.md | AT-75.4 |
| AT-79 | C | 03-access-control.md | AT-79.1 to AT-79.7 |
| AT-82 | C | 03-access-control.md | AT-82.1 to AT-82.4, AT-82.7 |
| AT-106 | C | 03-access-control.md | AT-106.21 to AT-106.24 |
| AC-02, AC-04, AC-08, AC-09, AC-15, AC-17, AC-22, AC-24, AC-25, AC-28 | C | 03-access-control.md | The tests check these rules. They do not change them |
| PR-03, KX-04, TK-01, TK-02, KB-02, CF-13, CF-17 | C | 01-work-management.md | The tests check these rules |
| DB-05 (by DEC-10) | C | 02-reporting.md | AT-11.5 checks the single count of a shared task |
| D-01 | P | 01-work-management.md | AT-09.5 checks the shared task across two boards |

## Scope
In scope:
- pytest tests with PostgreSQL 17 in testcontainers for the 37 part A cases.
- One added assertion in `api/tests/test_comments_api.py::test_only_author_edits` for AT-08.6.
- A corrected comment in `api/tests/test_viewer_team_exposure.py` that cites the new AT-38.14 and AT-38.15 tests (open item 27).
- This spec, the test plan, the PR draft, the changelog fragment and the log file.

Out of scope / non-goals:
- A change to application code, migrations, dependencies, requirements, the decision register, ADRs or other specs.
- The records in `docs/reviews/` and `docs/acceptance/`.
- Parts B, C and D of the gap tests (field values and the CF-10 job, the live team board, screens). The cases of group E other than AT-106.21 to AT-106.24.

## Assumptions
- The behaviour is built. A test that shows a difference keeps an expected-failure mark with the case ID, and the PR lists it for the approver.
- Result: every test passes. No test has an expected-failure mark.
- No case needs a feature of a later increment. The owner transfer has no route before Increment 4, so AT-106.21 to AT-106.24 run it with SQL (Q3, answer A).
- "Denied" accepts each denial answer of main: 403, 401 for a suspended user, or the answer of a missing record. Each test pins the exact answer.

## Proposed behavior / API
### Public interface
- No change. The packet adds tests only.
- New test files:
  - `api/tests/test_i3_gap_boards_api.py`
  - `api/tests/test_i3_gap_comments_api.py`
  - `api/tests/test_i3_gap_fields_api.py`
  - `api/tests/test_i3_gap_bulk_api.py`
- Changed test files: `api/tests/test_comments_api.py` (one assertion) and `api/tests/test_viewer_team_exposure.py` (one comment).

### Inputs / outputs
- Inputs: the existing API routes and the access fixture.
- Outputs: test results.

### Examples
```bash
UV_NO_SYNC=1 PYTHONPATH=api/src uv run --no-sync pytest api/tests/test_i3_gap_fields_api.py -q
```

## Acceptance criteria
- AC1: (AT-08.6, AT-38.14, AT-38.15, AT-41.17) A comment edit by another Contributor leaves the stored comment unchanged. A Portfolio viewer gets the missing-record answer for a comment edit, hide, unhide and preview comment page, and nothing changes.
- AC2: (AT-09.5, AT-10.1, AT-11.5, AT-95.13, AT-95.27) A read of the team board route shows a project-board drop in the new column. The old team board does not show a re-teamed task. The project list counts a task with three assignees once. A team change back and a Move to put the card at the bottom of its team board column.
- AC3: (AT-71.6, AT-71.8, AT-71.10) A non-owner Contributor sends a restore of a retired project custom field. A former owner who is now a Portfolio viewer and a suspended owner send the same restore. Each restore is denied, and the field stays retired.
- AC4: (AT-72.5, AT-72.9, AT-72.10, AT-72.11) A Contributor with no access to Private budget sees no field of Private budget. This applies to the field list, the team board column page and search. A known key gets the answer of an unknown key.
- AC5: (AT-73.1, AT-73.2, AT-73.4, AT-73.6, AT-75.4) A Contributor who is not a member of the task team sets organisation and project values. A Portfolio viewer gets the missing-task answer for a project value edit. A restricted task with values is missing for a Contributor without access. A key of another project leaves the title unchanged.
- AC6: (AT-79.1 to AT-79.7) A non-member gets the missing-task answer for the read, the value edit and the activity of an operational task. A team member and an administrator see and set its organisation values.
- AC7: (AT-82.1 to AT-82.4, AT-82.7) A task moves from Private budget to Research pipeline. A reader of Research pipeline only sees no value and no label of a Private budget field in the task and its activity. The audit read is denied.
- AC8: (AT-106.21 to AT-106.24) When an owner transfer commits first, the bulk team change of the former owner is rejected and nothing commits. When the bulk team change commits first, it stays, and the next bulk request is denied.
- AC9: The packet changes no application code. Each new test passes, or it has an expected-failure mark that names its case.

## Security considerations
- Auth/authz impact: none. The tests check the access rules. They do not change them.
- Input handling or injection risk: none.
- Secrets or credential handling: none. The tests use the synthetic sessions of the access fixture.
- Data exposure or privacy impact: none. AC1, AC4, AC5, AC6 and AC7 check that no hidden value, label, option or project name leaks.
- File system access impact: none.
- Network or external service impact: none. The tests use a PostgreSQL 17 test container.
- Dependency or supply-chain impact: none. No new dependency.
- Security notes for reviewers/testers: AC1 and AC3 to AC8 are authority tests. A future change that widens access fails them.

## Edge cases
- AT-10.1 and AT-95.13 run in To Do and in Blocked.
- AT-95.13: the returning card was at the top of the column before it left.
- AT-95.27: the team board order differs from the order of the moves, and the column holds an operational card.
- AT-41.17, AT-73.4 and AT-38.14: a known ID and an unknown ID get the same answer.
- AT-72.10: a filter and a sort run separately.
- AT-106.24: the next request runs as a preview and as a write.

## Test guidance
- AC1 -> `api/tests/test_comments_api.py::test_only_author_edits`, `api/tests/test_i3_gap_comments_api.py`
- AC2 -> `api/tests/test_i3_gap_boards_api.py`
- AC3 -> `api/tests/test_i3_gap_fields_api.py::test_at71_*`
- AC4 -> `api/tests/test_i3_gap_fields_api.py::test_at72_*`
- AC5 -> `api/tests/test_i3_gap_fields_api.py::test_at73_*`, `test_at75_4_*`
- AC6 -> `api/tests/test_i3_gap_fields_api.py::test_at79_*`
- AC7 -> `api/tests/test_i3_gap_fields_api.py::test_at82_*`
- AC8 -> `api/tests/test_i3_gap_bulk_api.py`
- AC9 -> `git diff --stat origin/main` shows test files and documents only

## Follow-ups
- Parts B, C and D of the Increment 3 gap tests.
- The next acceptance run cites these tests. The run record keeps the state on `c702e18`.
- A DEC that records the answer A to Q3, if the approver wants it in the register.

## Open risks
- AT-106.21 to AT-106.24 run the owner transfer with SQL. The Increment 4 transfer route needs its own test of the same scenario.

## Decision log
- 2026-12-25: AT-71.6 and AT-71.8 accept the answer of an unknown field ID as the denial. Spec 065 (P, 01 section 6.2) shows retired definitions only to the defining authority.
- 2026-12-25: AT-106.21 to AT-106.24 reuse the SQL transfer and the holds of `test_project_link_access.py` (Q3, answer A).
- 2026-12-25: AT-11.5 checks four totals: the project list, the project detail, the project board and the team board. So it holds for either reading of open item 32.
