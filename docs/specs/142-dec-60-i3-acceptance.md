# Record DEC-60, Increment 3 acceptance

**Spec file:** `docs/specs/142-dec-60-i3-acceptance.md`  
**Spec slug:** dec-60-i3-acceptance  
**Status:** Done  
**Owner:** Hermes (for David Tidey)  
**Date:** 2026-12-28

## Problem statement
- Section 11.8 of `docs/reviews/increment-3-acceptance.md` lists six items for the approver. Section 10.2 leaves the acceptance of Increment 3 to a later DEC.
- David Tidey, requester and approver, answered on 2026-12-28:
  - Item 1 (`E2E` evidence of the 61 Playwright cases): the rerun on the acceptance commit. Attempt 1 of `E2E` run 52363998527 failed 2 tests that no Increment 3 case cites. Attempt 2 completed with success.
  - Item 2 (AT-130.11 and AT-130.13): accept the shared-host run `5f11366f10ce`.
  - Item 3 (seven readings behind 18 Pass cases): confirmed.
  - Item 4 (`CI` run 52363998563): confirmed.
  - Item 5 (catalogue header, item N5): add a pointer.
  - Item 6: Increment 3 accepted on 2026-12-28 on `ac06552`.
- Goal: record the answers as DEC-60 in the decision register. Apply the follow-up changes in 06, the review records, the catalogue status line and the register.
- Expected outcome: the records show all 671 Increment 3 cases as Pass. Increment 3 is accepted on 2026-12-28 on `ac06552`.

This packet changes documents and two doc test assertions. A spec is necessary, because `validate_pr.py` counts the packet log file and the doc tests as code. The changelog check also needs a spec with the name of the fragment.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| DEC-60 | C | 07-decision-register, section 5.39 | New. Records DEC-60.1 to DEC-60.6 |
| TEST-01 | C | 06-delivery-and-acceptance, section 2.1 | No change. DEC-60.6 accepts Increment 3 under it. A C (DEC-60.6) note goes at the end of the Increment 3 row of section 2.3 |
| DEC-47.11 | C | 07-decision-register | No change. DEC-60.1 names attempt 2 of `E2E` run 52363998527 as the evidence under it |
| DEC-55.6 | C | 07-decision-register | No change. DEC-60.2 names run `5f11366f10ce` as the AT-130 run that it asks for |
| DEC-37.2, DEC-57.4 | C | 07-decision-register | No change. DEC-60 refers to them. No case is deferred |
| RT-01 | C | 04-non-functional-and-operations | No change. AT-130 is its test |
| AT-11, AT-29, AT-58, AT-61, AT-80, AT-81, AT-97, AT-106, AT-130 | C / P | 03-access-control, 06-delivery-and-acceptance | No change of text. DEC-60.2 and DEC-60.3 give the case states after DEC-60 |

The packet adds the requirement ID DEC-60. It removes none.

## Scope
In scope:
- `docs/requirements/07-decision-register.md` (CRLF): section 5.39, the DEC ranges, the approval paragraph, the section 5 heading and introduction, the revision ledger and section 10.
- `docs/requirements/06-delivery-and-acceptance.md` (CRLF): the section 1 range, a C (DEC-60.6) note at the Increment 3 row of section 2.3 and a row in section 6.2.
- `docs/reviews/increment-3-acceptance.md`: the status line, the closed marks in section 11.7 and section 12 (new).
- `docs/reviews/increment-3-catalogue-run.md`: the status line, two notes in section 1 and the attempt 2 row in section 10.2. Also answer lines in sections 10.4, 10.7, 10.8 and 10.9.
- `docs/acceptance/increment-3-catalogue.md`: one pointer in the status line (approved scope exception, DEC-60.5).
- `tests/test_absolute_expiry_docs.py` and `tests/test_demo_public_origin_docs.py`: the range strings move from DEC-59 to DEC-60 (approved scope exception).
- The test plan, the PR draft, the changelog fragment and the log file of this packet.

Out of scope / non-goals:
- Code, tests of behaviour, migrations and dependencies.
- A fix of the two flaky Playwright tests. A later packet fixes them.
- The catalogue case definitions.
- A new measurement or manual run.
- Increment 4 work.
- 00-overview and its DEC range.

## Assumptions
- DEC-60 is the next free DEC number, and 5.39 is the next free register section. No "DEC-60 is reserved" line exists.
- The answers are those of David Tidey on 2026-12-28, listed in the problem statement. The register records them in the words of David Tidey. A bracket names a section 11.8 option only where the option text matches.
- The run record keeps the rerun states on `ac06552` in its state column. Answer lines give the states after DEC-60. Section 12 of the acceptance record gives the counts after DEC-60.

## Proposed behavior / API
### Public interface
- No code change. No API change.

### Inputs / outputs
- Inputs: the answers of David Tidey on 2026-12-28, the review records and the register.
- Outputs: the changed documents.
- Error handling: not applicable.

### Examples
Not applicable.

## Acceptance criteria
- AC1: 07, section 5.39, records DEC-60 (Selected, C), decided and approved by David Tidey on 2026-12-28. It has six parts, DEC-60.1 to DEC-60.6, in the register format of DEC-57 and DEC-59.
- AC2: DEC-60.1 records both attempts of `E2E` run 52363998527 and the two failed tests of attempt 1. It also records the two earlier runs in which they failed. It records the two tests as an open follow-up.
- AC3: DEC-60.2 gives the values of run `5f11366f10ce` as section 11.6 of the acceptance record states them.
- AC4: the run record has the attempt 2 row in section 10.2. It has "Answer (2026-12-28, DEC-60.n)" lines for the 61 Playwright cases and for AT-130.11 and AT-130.13. The old state text stays.
- AC5: the acceptance record has section 12 with an answer line for each item of section 11.8 and for the acceptance. Section 12 gives the counts after DEC-60: Pass 671 of 671, and 57 of 57 parent tests with every Increment 3 case Pass. Section 11.7 marks items 9, 11, 15, 21, 24, 25, 30, 32 and N5 as closed by DEC-60. The run results of sections 10 and 11 do not change.
- AC6: the catalogue status line has one pointer to the run record and the acceptance record, with the mark "(revised 2026-12-28, DEC-60.5)". No other line of the catalogue changes.
- AC7: 06 has a C (DEC-60.6) note at the Increment 3 row of section 2.3. It has the range DEC-01–DEC-60 in section 1 and a row in section 6.2. No acceptance test text changes.
- AC8: the version line, section 1 and the section 5 heading of 07 give the ranges DEC-15–DEC-60 and DEC-01–DEC-60. The approval paragraph, the section 5 introduction, the ledger and section 10 name DEC-60.
- AC9: no requirement, AT, DEC or OI ID of `origin/main` disappears. 06 and 07 keep CRLF. The review records and the catalogue keep LF.

## Security considerations
- Auth/authz impact: none. The packet changes no code.
- Input handling or injection risk: none.
- Secrets or credential handling: none.
- Data exposure or privacy impact: none.
- File system access impact: none.
- Network or external service impact: none.
- Dependency or supply-chain impact: none.
- Security notes for reviewers/testers: no meaningful security impact.

## Edge cases
- Attempt 1 of the `E2E` run failed. The rule of the run record says that a case fails when one run fails. No Increment 3 case cites the two failed tests, so no case fails.
- The answer to item 2 is option B of section 11.8. Catalogue open item 7 named the quiet-host run. DEC-60.2 accepts the shared-host run in its place, and the catalogue cells do not change.
- AT-11.5 was Gap in section 3.3. The 18 cases of item 3 count AT-11.2 only. AT-11.5 is Pass by its own test, and DEC-60.3 confirms the reading of both totals.

## Test guidance
- AC1, AC8 -> `tests/test_absolute_expiry_docs.py::test_register_records_dec49`, `tests/test_demo_public_origin_docs.py::test_register_records_dec51`, and a manual read of section 5.39.
- AC2 to AC7 -> manual read and the count script of the test plan.
- AC9 -> the ID-loss script and the CRLF check of the test plan.

## Decision log
- 2026-12-28: DEC-60 gets section 5.39, after section 5.38 (DEC-59).
- 2026-12-28: the run record keeps its state column, because that column gives the rerun on `ac06552`. A grouped answer in section 10.7 covers the 61 Playwright cases, because section 10.7 lists them as one group.
- 2026-12-28: 06 gets the acceptance note at the end of the Increment 3 row of section 2.3, as the brief asks. The DEC-55.2 note in the same cell is the model.
