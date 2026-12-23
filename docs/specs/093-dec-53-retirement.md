# Record DEC-53, team retirement and tasks of a closed project

**Spec file:** `docs/specs/093-dec-53-retirement.md`  
**Spec slug:** dec-53-retirement  
**Status:** Done  
**Owner:** Hermes (for David Tidey)  
**Date:** 2026-12-23

## Problem statement
- The packet 087 review found a gap in the team retirement rule (PM-274).
- A task of a Completed, Cancelled or archived project counted as outstanding work. LIF-03 refuses its team change, so the team was never able to retire.
- David Tidey chose option A of PM-274 on 2026-12-22. Such a task does not block the retirement. It keeps the retired team as history.
- Packet 089 built the behaviour (PR #153). Spec 089 says that the decision record follows in the next docs packet.
- Goal: record the answer as DEC-53 in the decision register, and apply its follow-ups to 01-work-management and spec 065.
- Expected outcome: the documents state the rule that the code on `main` applies.

This packet changes only documents and two doc test assertions. A spec is necessary, because `validate_pr.py` counts the packet log file and the two doc tests as code. The changelog check also needs a spec with the name of the fragment.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| DEC-53 | C | docs/requirements/07-decision-register.md, section 5.32 | New. Records DEC-53.1 |
| Section 5.1, team retirement integrity rule | C | docs/requirements/01-work-management.md | The precondition names the tasks that block retirement (DEC-53.1). The DEC-43 sentence names the other unarchived tasks. Old text in superseded notes |
| BK-02 | C | docs/requirements/01-work-management.md | New C (DEC-53.1) sentence: the checklist lists only the tasks that block retirement |
| DEC-41.1 | C | docs/requirements/07-decision-register.md, section 5.20 | Adds the C (DEC-53.1) exception to the row |
| DEC-43 | C | docs/requirements/07-decision-register.md, section 5.22 | The reason sentence names the other unarchived tasks. The rule does not change |
| LIF-03, AC-16, AC-19 | C | 01-work-management, 03-access-control | No change |
| Outstanding task | C state set, P archive scope | docs/requirements/00-overview.md | No change. DEC-53.1 applies only to team retirement |

The packet adds no requirement ID and removes none.

## Scope
In scope:
- `docs/requirements/07-decision-register.md` (CRLF): section 5.32, the DEC ranges, the approval paragraphs, the DEC-41.1 and DEC-43 rows, the revision ledger and section 10.
- `docs/requirements/01-work-management.md` (CRLF): section 5.1, BK-02 and the change table.
- `docs/specs/065-increment-3-design.md`: one decision log line.
- `tests/test_absolute_expiry_docs.py` and `tests/test_demo_public_origin_docs.py`: the range assertions move from DEC-52 to DEC-53.
- The test plan, the PR draft, the changelog fragment and the log file of this packet.

Out of scope / non-goals:
- Code, migrations and dependencies. Packet 089 built the behaviour.
- 00-overview, including the glossary term "Outstanding task" and the DEC-41.1 summary.
- 06-delivery-and-acceptance. AT-24 does not change.
- Any other change to spec 065.
- Any other decision.

## Assumptions
- DEC-53 is the next free DEC number, and 5.32 is the next free register section.
- The rule is the rule of `blocks_retirement()` in `api/src/pm/modules/teams/service.py` on `main`.
- "Closed" has the LIF-03 meaning: an unarchived Completed or Cancelled project. The code tests the project lifecycle against `OPEN_LIFECYCLE` (Planned, Active, On Hold) and the project archive flag.
- The marker dates follow the earlier DECs. The marker date is the date of the record (2026-12-23). The decision date is 2026-12-22.

## Proposed behavior / API
### Public interface
- No code change. No API change.

### Inputs / outputs
- Inputs: the answer of David Tidey on 2026-12-22, spec 089 and the code of packet 089.
- Outputs: the changed documents.
- Error handling: not applicable.

### Examples
Not applicable.

## Acceptance criteria
- AC1: 07, section 5.32, records DEC-53 (Selected, C), decided and approved by David Tidey on 2026-12-22. DEC-53.1 gives the question, the answer, the four conditions of the code and the source.
- AC2: the version line, section 1 and the section 5 heading of 07 give the ranges DEC-15–DEC-53 and DEC-01–DEC-53. The approval paragraphs, the ledger and section 10 name DEC-53.
- AC3: 01-work-management, section 5.1, states the tasks that block retirement (C, DEC-53.1). BK-02 says that the checklist lists only these tasks. The old text stays in "Superseded by DEC-53.1" notes.
- AC4: the DEC-41.1 row of 07 gets the C (DEC-53.1) exception. The DEC-43 row and the DEC-43 sentence of 01 name the other unarchived tasks of a retired team.
- AC5: spec 065 gets one decision log line that points to DEC-53.1 for the section e checklist. No other spec 065 text changes.
- AC6: no requirement, AT, DEC or OI ID of `origin/main` disappears. The changed CRLF files keep CRLF. 00-overview does not change.

## Security considerations
- Auth/authz impact: none. The packet changes no code. AC-16 and LIF-03 do not change.
- Input handling or injection risk: none.
- Secrets or credential handling: none.
- Data exposure or privacy impact: none.
- File system access impact: none.
- Network or external service impact: none.
- Dependency or supply-chain impact: none.
- Security notes for reviewers/testers: check that DEC-53.1 states the rule of `blocks_retirement()`, and that no text widens the LIF-03 team change.

## Edge cases
- A project that reopens after the retirement makes its tasks count again. DEC-53.1 states this, as spec 089 does.
- A Done task or an archived task never blocked the retirement. DEC-53.1 keeps this.
- An operational task has no project. It still blocks the retirement when it is not Done and not archived.

## Test guidance
- AC1, AC2 -> `tests/test_absolute_expiry_docs.py::test_register_records_dec49`, `tests/test_demo_public_origin_docs.py::test_register_records_dec51`, and a manual read of section 5.32.
- AC3, AC4, AC5 -> manual read, and the grep checks of the test plan.
- AC6 -> the ID-loss script and the CRLF script of the test plan.

## Decision log
- 2026-12-23: DEC-53 gets section 5.32, after section 5.31 (DEC-52).
- 2026-12-23: the rule names Completed, Cancelled and archived projects, as the code does. The brief named only Completed and archived projects.
- 2026-12-23: the two doc tests that pin the DEC-52 range change to DEC-53, as packet 068 did for DEC-52.
