# Record DEC-57, Increment 2 acceptance

**Spec file:** `docs/specs/131-dec-57-i2-acceptance.md`  
**Spec slug:** dec-57-i2-acceptance  
**Status:** Done  
**Owner:** Hermes (for David Tidey)  
**Date:** 2026-12-26

## Problem statement
- `docs/reviews/increment-2-acceptance.md`, section 11.4, lists four items for the approver. Section 10.6 leaves the acceptance of Increment 2 to a later DEC.
- The PR draft of packet 129, "Items for the approver", items 1 and 2, asks David to confirm two readings of DEC-56.
- David Tidey, requester and approver, answered on 2026-12-26:
  - Item 1 (AT-31.7, AT-136.9): A. David ran M4, the M4 repeat of M7, and M8 again on the demo. All pass.
  - Item 2 (AT-136.11): B. A DEC defers the Firefox and Safari part.
  - Item 3 (AT-130.1 evidence): B. David accepts the run on `c9395f6`, as DEC-50.18 names it.
  - Item 4 (GitHub runs): confirmed.
  - Increment 2 acceptance: accepted.
  - DEC-56.2 and DEC-56.4 readings: confirmed.
- Goal: record the answers as DEC-57 in the decision register. Apply the follow-up changes in 06, the review records and the register.
- Expected outcome: the records show AT-31.7 and AT-136.9 as Pass and AT-136.11 as Deferred. Increment 2 is accepted on 2026-12-26 with the deferrals.

This packet changes documents and two doc test assertions. A spec is necessary, because `validate_pr.py` counts the packet log file and the doc tests as code. The changelog check also needs a spec with the name of the fragment.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| DEC-57 | C | 07-decision-register, section 5.36 | New. Records DEC-57.1 to DEC-57.6 |
| TEST-01 | C | 06-delivery-and-acceptance, section 2.1 | No change. DEC-57.5 accepts Increment 2 under it. A C (DEC-57.5) note follows the DEC-37.16 note |
| DEC-37.2 | C | 07-decision-register | No change. DEC-57.2 gives the four fields of the deferral |
| DEC-37.16 | C | 07-decision-register, 06 section 2.1 | No change. Packets 012 and 013 now count as Increment 2 delivery |
| DEC-47.7 | C | 07-decision-register | No change. The replacement gate of DEC-57.2. Section 8 of the packet 033 record does not change |
| DEC-50.8, DEC-50.16, DEC-50.18, DEC-54.1 | C | 07-decision-register | No change. DEC-57 refers to them |
| DEC-56.2, DEC-56.4 | C | 07-decision-register, section 5.35 | A confirmation note (DEC-57.6). The rule text does not change |
| AT-31, AT-130, AT-136, AT-137 | C / P | 06-delivery-and-acceptance | No change of text. The records give the case states after DEC-57 |
| UX-01 | C / P | 01-work-management | No change. AT-136.11 rests on a P part and stays P |

The packet adds the requirement ID DEC-57. It removes none.

## Scope
In scope:
- `docs/requirements/07-decision-register.md` (CRLF): section 5.36, the DEC ranges, the approval paragraph and the section 5 introduction. Also a confirmation note in section 5.35, the revision ledger and section 10.
- `docs/requirements/06-delivery-and-acceptance.md` (CRLF): section 1, a note in section 2.1 and a row in section 6.2.
- `docs/reviews/increment-2-acceptance.md`: the status line, a note in section 1 and section 12 (new).
- `docs/reviews/increment-2-manual-sessions.md`: the M4, M7 and M8 results and the "Results" table.
- `docs/reviews/increment-2-catalogue-run.md`: answer lines at AT-31.7, AT-136.9 and AT-136.11.
- `tests/test_absolute_expiry_docs.py` and `tests/test_demo_public_origin_docs.py`: the range strings move from DEC-56 to DEC-57 (approved scope exception).
- The test plan, the PR draft, the changelog fragment and the log file of this packet.

Out of scope / non-goals:
- Code, tests of behaviour, migrations and dependencies.
- The catalogue case definitions in `docs/acceptance/`.
- Increment 3 work and its records.
- A new measurement run. A Firefox or Safari timing.
- `docs/reviews/live-acceptance-measurement.md`, section 8. Its doc test keeps the result fields empty, and the test is outside the approved scope exception.
- 00-overview and its DEC range.

## Assumptions
- DEC-57 is the next free DEC number, and 5.36 is the next free register section. No "DEC-57 is reserved" line exists.
- The answers are those of David Tidey on 2026-12-26, listed in the problem statement. The register records them in the option words of section 11.4.
- The run record keeps the run states on `9a86c0d` in its state column. Answer lines give the states after DEC-57. Section 12 of the acceptance record gives the counts after DEC-57.

## Proposed behavior / API
### Public interface
- No code change. No API change.

### Inputs / outputs
- Inputs: the answers of David Tidey on 2026-12-26, the review records and the register.
- Outputs: the changed documents.
- Error handling: not applicable.

### Examples
Not applicable.

## Acceptance criteria
- AC1: 07, section 5.36, records DEC-57 (Selected, C), decided and approved by David Tidey on 2026-12-26. It has six parts, DEC-57.1 to DEC-57.6, in the register format of DEC-56. The deferral of DEC-57.2 gives the four DEC-37.2 fields.
- AC2: section 5.36 states the facts of `git merge-base --is-ancestor a0fbc40 9a86c0d` and `git log --oneline a0fbc40..9a86c0d`.
- AC3: section 5.35 has a C (DEC-57.6) confirmation note at the DEC-56.2 and DEC-56.4 readings. Their rule text does not change.
- AC4: the manual sessions record gives the M4, M7 and M8 results of 2026-12-26 with the person, date, commit, tools and versions. The old text stays in "Superseded by DEC-57.1" notes.
- AC5: the run record has an "Answer (2026-12-26, DEC-57.n)" line at AT-31.7, AT-136.9 and AT-136.11. The old state text stays.
- AC6: the acceptance record has section 12 with an answer line for each item of section 11.4 and for the acceptance. Section 12 gives the counts after DEC-57: Pass 430, Fail 0, Manual pending 0, Gap 0 and Deferred 5 of 435. It gives 45 parent tests as Pass. Sections 10 and 11 do not change.
- AC7: section 8 of the packet 033 record does not change, because `tests/test_live_measurement_record.py` keeps its result fields empty. The manual sessions record says so, and the PR draft lists the copy for the approver.
- AC8: 06 has a C (DEC-57.5) note after the DEC-37.16 note, the range DEC-01–DEC-57 in section 1 and a row in section 6.2. No acceptance test text changes.
- AC9: the version line, section 1 and the section 5 heading of 07 give the ranges DEC-15–DEC-57 and DEC-01–DEC-57. The approval paragraph, the section 5 introduction, the ledger and section 10 name DEC-57.
- AC10: no requirement, AT, DEC or OI ID of `origin/main` disappears. 06 and 07 keep CRLF. The review records keep LF.

## Security considerations
- Auth/authz impact: none. The packet changes no code.
- Input handling or injection risk: none.
- Secrets or credential handling: none.
- Data exposure or privacy impact: none. The records name the public demo address, which the review records already name.
- File system access impact: none.
- Network or external service impact: none.
- Dependency or supply-chain impact: none.
- Security notes for reviewers/testers: no meaningful security impact.

## Edge cases
- The session ran on `a0fbc40`. The set-up of the screen reader rerun asks for `9a86c0d` or a later commit. `a0fbc40` is an ancestor of `9a86c0d`, and the packets between them change tests and documents only.
- The acceptance names two deferrals of the close-out. Three earlier deferrals (AT-108.33, AT-136.8 and AT-136.29) also stay open. Section 12 lists all five.
- AT-136.11 is Deferred as a whole case, with its Chromium part measured.

## Test guidance
- AC1, AC9 -> `tests/test_absolute_expiry_docs.py::test_register_records_dec49`, `tests/test_demo_public_origin_docs.py::test_register_records_dec51`, and a manual read of section 5.36.
- AC2 to AC8 -> manual read and the count script of the test plan.
- AC10 -> the ID-loss script and the CRLF check of the test plan.

## Decision log
- 2026-12-26: DEC-57 gets section 5.36, after section 5.35 (DEC-56).
- 2026-12-26: the run record keeps its state column, because that column gives the run on `9a86c0d`. Section 12 of the acceptance record gives the states after DEC-57.
- 2026-12-26: 06 gets the acceptance note in section 2.1, after the DEC-37.16 note, because that note names the condition that DEC-57.5 meets.
- 2026-12-26: section 8 of the packet 033 record stays unchanged. `tests/test_live_measurement_record.py::test_manual_items_not_run` failed with the copied results. A change of that test is outside the approved scope exception.
