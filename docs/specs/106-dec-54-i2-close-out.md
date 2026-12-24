# Record DEC-54, Increment 2 close-out deferrals

**Spec file:** `docs/specs/106-dec-54-i2-close-out.md`  
**Spec slug:** dec-54-i2-close-out  
**Status:** Done  
**Owner:** Hermes (for David Tidey)  
**Date:** 2026-12-24

## Problem statement
- The Increment 2 acceptance record (`docs/reviews/increment-2-acceptance.md`) lists seven current items for the approver in section 8.3.
- Item 4: AT-137.12 needs a risk/issue record. Risks and issues come in Increment 4.
- Item 5: packet 077 refuses a combined text and link update with `422 link_with_detail_change`. Catalogue case AT-18.4 expects the link check over the whole update.
- Section 10.5, step 1, recommends one DEC that answers both items.
- David Tidey chose option A of PM-303 in chat on 2026-12-24. That is option A of item 4 and option A of item 5.
- Goal: record the answer as DEC-54 in the decision register, and note the answer in the acceptance record.
- Expected outcome: AT-137.12 has a deferral with the four DEC-37.2 fields. AT-18.4 has a recorded reading that the 422 refusal meets it.

This packet changes only documents and two doc test assertions. A spec is necessary, because `validate_pr.py` counts the packet log file and the doc tests as code. The changelog check also needs a spec with the name of the fragment.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| DEC-54 | C | docs/requirements/07-decision-register.md, section 5.33 | New. Records DEC-54.1 and DEC-54.2 |
| DEC-37.2 | C | docs/requirements/07-decision-register.md, section 5.16 | No change. DEC-54.1 gives its four fields |
| DEC-50.7 | C | docs/requirements/07-decision-register.md, section 5.30 | No change. DEC-54.1 applies its option B |
| AT-137 (case AT-137.12) | C / P (case C, FND-01) | docs/requirements/06-delivery-and-acceptance.md | No text change. DEC-54.1 defers AT-137.12 to Increment 4 |
| AT-18 (case AT-18.4) | C | docs/requirements/03-access-control.md | No text change. DEC-54.2 states that the 422 refusal meets AT-18.4 |
| TEST-01 | C | docs/requirements/06-delivery-and-acceptance.md, section 2.1 | No change. A deferral is not automatic acceptance |

The packet adds no requirement ID and removes none.

## Scope
In scope:
- `docs/requirements/07-decision-register.md` (CRLF): section 5.33, the DEC ranges, the approval paragraphs, the revision ledger and section 10.
- `docs/reviews/increment-2-acceptance.md`: an answer line at section 8.3, items 4 and 5, and a note in section 10.2.
- `tests/test_absolute_expiry_docs.py` and `tests/test_demo_public_origin_docs.py`: the range assertions move from DEC-53 to DEC-54.
- The test plan, the PR draft, the changelog fragment and the log file of this packet.

Out of scope / non-goals:
- Code, tests of behaviour, migrations and dependencies.
- The text of AT-18, AT-137 and the catalogue cases AT-18.4 and AT-137.12.
- `docs/acceptance/increment-2-catalogue.md` (DEC-50.13).
- The case states of the acceptance record and of the catalogue run record.
- AT-31.7, AT-136.9, the board pending indicator and AT-136.11 (packet 105 and the screen reader session).
- The stale statements of section 9 of the acceptance record.
- 00-overview and 06-delivery-and-acceptance, including their DEC ranges.
- Any other decision.

## Assumptions
- DEC-54 is the next free DEC number, and 5.33 is the next free register section.
- The marker date and the decision date are both 2026-12-24.
- The refusal is the refusal of `update_task()` in `api/src/pm/modules/tasks/edit.py` on `main`. `api/tests/test_project_link_api.py::test_text_and_link_in_one_update` asserts it.
- A deferral of one catalogue case adds no note to 06 or to the catalogue. DEC-50.10 and DEC-50.17 set this convention.

## Proposed behavior / API
### Public interface
- No code change. No API change.

### Inputs / outputs
- Inputs: the answer of David Tidey on 2026-12-24, the acceptance record, spec 065, spec 077 and the code on `main`.
- Outputs: the changed documents.
- Error handling: not applicable.

### Examples
Not applicable.

## Acceptance criteria
- AC1: 07, section 5.33, records DEC-54 (Selected, C), decided and approved by David Tidey on 2026-12-24.
- AC2: DEC-54.1 defers AT-137.12 under DEC-50.7 option B. "Deferrals (DEC-54)" gives the owner, reason, impact and replacement gate. It states that a deferral is not automatic acceptance.
- AC3: DEC-54.2 states that the `422 link_with_detail_change` refusal meets AT-18.4. It names the test, packet 077 (PR #131) and spec 065 as the evidence and the reason. The text of AT-18 and AT-18.4 does not change.
- AC4: the version line, section 1 and the section 5 heading of 07 give the ranges DEC-15–DEC-54 and DEC-01–DEC-54. The approval paragraphs, the ledger and section 10 name DEC-54.
- AC5: the acceptance record has an answer line at section 8.3, items 4 and 5, and a DEC-54 note in section 10.2. No case state changes.
- AC6: no requirement, AT, DEC or OI ID of `origin/main` disappears. 07 keeps CRLF. 00-overview, 03, 06 and the catalogue do not change.

## Security considerations
- Auth/authz impact: none. The packet changes no code. DEC-54.2 records the existing refusal. It does not widen the link check.
- Input handling or injection risk: none.
- Secrets or credential handling: none.
- Data exposure or privacy impact: none.
- File system access impact: none.
- Network or external service impact: none.
- Dependency or supply-chain impact: none.
- Security notes for reviewers/testers: check that DEC-54.2 describes the refusal that the code applies. Check that no text allows a text change without the link check.

## Edge cases
- A link change alone in a general update still gets the link check (AT-18.3). DEC-54.2 states this.
- A `PATCH` with `project_id` and `custom_values` also gets the 422, after the authority check (spec 065, round 7). DEC-54.2 names only the fields of the acceptance record item.
- The partial test `test_text_and_ri_terms` is not evidence for AT-137.12, because DEC-50.7 does not select option C.

## Test guidance
- AC1, AC4 -> `tests/test_absolute_expiry_docs.py::test_register_records_dec49`, `tests/test_demo_public_origin_docs.py::test_register_records_dec51`, and a manual read of section 5.33.
- AC2, AC3, AC5 -> manual read, and the grep checks of the test plan.
- AC6 -> the ID-loss script and the CRLF script of the test plan.

## Decision log
- 2026-12-24: DEC-54 gets section 5.33, after section 5.32 (DEC-53).
- 2026-12-24: 06 and the catalogue get no note. DEC-50.10 and DEC-50.17 deferred cases without one, and DEC-50.13 keeps the catalogue unchanged.
- 2026-12-24: the two doc tests that pin the DEC-53 range change to DEC-54, as packet 093 did for DEC-53.
