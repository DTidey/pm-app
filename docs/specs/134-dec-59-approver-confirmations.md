# Record DEC-59, approver confirmations

**Spec file:** `docs/specs/134-dec-59-approver-confirmations.md`  
**Spec slug:** dec-59-approver-confirmations  
**Status:** Done  
**Owner:** Hermes (for David Tidey)  
**Date:** 2026-12-26

## Problem statement
- The PR draft of packet 131 (DEC-57) asks the approver to confirm items 2 and 3 of "Items for the approver".
- The PR draft of packet 132 (DEC-58) asks the approver to confirm items 1 and 2 of "Items for the approver".
- David Tidey, requester and approver, confirmed each item on 2026-12-26:
  - DEC-57 item 2: the AT-136.11 deferral covers every browser that 04, section 6.2, names other than Chromium. These browsers are Firefox, Firefox ESR, Safari, mobile Safari and mobile Chrome. The owner, reason, impact and replacement gate of the DEC-57 deferral stay as recorded.
  - DEC-57 item 3: the five open deferrals in section 12 of the Increment 2 acceptance record are the full set of open deferrals at Increment 2 acceptance. They are AT-137.12, the AT-136.11 browser part, AT-108.33, AT-136.8 and AT-136.29.
  - DEC-58 item 1: the preview of a bulk change (BK-01) is in the scope of DEC-58.1. A preview that includes a task the user cannot read gets the same answer as for a task ID that does not exist.
  - DEC-58 item 2: DEC-58.1 adopts the 01 section 6.3 sentence for bulk change and bulk preview errors only. The sentence keeps its P marker for all other records.
- Goal: record the confirmations as DEC-59 in the decision register. Apply the follow-up text changes in 01, 06 and the register.
- Expected outcome: the register, 01 and 06 state the four confirmations, with revision marks and "Superseded by DEC-59" notes.

This packet changes documents and two doc test assertions. A spec is necessary, because `validate_pr.py` counts the packet log file and the doc tests as code. The changelog check also needs a spec with the name of the fragment.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| DEC-59 | C | 07-decision-register, section 5.38 | New. Records DEC-59.1 to DEC-59.4 |
| DEC-57.2 | C | 07-decision-register, section 5.36 | The deferral row names its browsers (DEC-59.1). Its four fields do not change. The DEC-57.2 rule text does not change |
| DEC-57.5 | C | 07-decision-register, section 5.36. 06-delivery-and-acceptance, section 2.1 | C notes state the full set of open deferrals (DEC-59.2). The DEC-57.5 rule text does not change |
| DEC-58.1 | C | 07-decision-register, section 5.37 | One added note that points to DEC-59.3 and DEC-59.4. The rule text does not change |
| AT-141 | C | 06-delivery-and-acceptance, section 5.15 | New bullet: the rule of DEC-58.1 also applies to the preview of a bulk change (DEC-59.3) |
| 01-work-management, section 6.3 | C / P | 01-work-management | New C note at the P sentence on non-disclosing responses (DEC-59.4). The sentence keeps its P marker for all other records |
| BK-01, BK-02, UX-01 | C | 01-work-management | No change. They are the sources of the confirmations |
| 04-non-functional-and-operations, section 6.2 | C | 04-non-functional-and-operations | No change. It is the source of the browser list |
| DEC-37.2, DEC-50.8, DEC-50.10, DEC-54.1 | C | 07-decision-register | No change. DEC-59 cites them |

The packet adds the requirement ID DEC-59. It removes none.

## Scope
In scope:
- `docs/requirements/07-decision-register.md` (CRLF): section 5.38, the DEC ranges, the approval paragraph and the section 5 introduction. Also sections 5.36 and 5.37, the revision ledger and section 10.
- `docs/requirements/06-delivery-and-acceptance.md` (CRLF): sections 1, 2.1, 5.15 and 6.2.
- `docs/requirements/01-work-management.md` (CRLF): sections 6.3 and 14.8.
- `tests/test_absolute_expiry_docs.py` and `tests/test_demo_public_origin_docs.py`: the range strings move from DEC-58 to DEC-59 (approved scope exception).
- The test plan, the PR draft, the changelog fragment and the log file of this packet.

Out of scope / non-goals:
- Code, tests of behaviour, migrations and dependencies.
- `docs/acceptance/`. Packet 133 edits the Increment 3 catalogue in parallel.
- The review records under `docs/reviews/`.
- 00-overview and its DEC range.

## Assumptions
- DEC-59 is the next free DEC number, and 5.38 is the next free register section. No "DEC-59" text exists in the requirement documents on `origin/main`.
- The confirmations are those of David Tidey on 2026-12-26, listed in the problem statement.
- Each detail comes only from the named sources. A detail that no source states goes to "Items for the approver" in the PR draft.

## Proposed behavior / API
### Public interface
- No code change. No API change.

### Inputs / outputs
- Inputs: the confirmations of David Tidey on 2026-12-26, the PR drafts of packets 131 and 132, the source requirements and the Increment 2 acceptance record, section 12.
- Outputs: the changed documents.
- Error handling: not applicable.

### Examples
Not applicable.

## Acceptance criteria
- AC1: 07, section 5.38, records DEC-59 (Selected, C), decided and approved by David Tidey on 2026-12-26. It has four parts, DEC-59.1 to DEC-59.4, one for each item, in the register format of DEC-58.
- AC2: the DEC-57 deferral row in 07, section 5.36, names Firefox, Firefox ESR, Safari, mobile Safari and mobile Chrome, with a "Superseded by DEC-59.1" note. Its owner, reason, impact and replacement gate do not change. 06, section 2.1, has a C note with the same browsers.
- AC3: 07, section 5.36, and 06, section 2.1, state that the five open deferrals of the Increment 2 acceptance record, section 12, are the full set of open deferrals at Increment 2 acceptance.
- AC4: AT-141 states that the rule of DEC-58.1 also applies to the preview of a bulk change.
- AC5: 01, section 6.3, has a C note at the P sentence on non-disclosing responses. The note limits the C scope to bulk change and bulk preview errors. The sentence keeps its P marker for all other records. Section 14.8 has a row for DEC-59.
- AC6: the version line, section 1 and the section 5 heading of 07 give the ranges DEC-15–DEC-59 and DEC-01–DEC-59. The approval paragraph, the section 5 introduction, the ledger and section 10 name DEC-59. 06, section 1, gives DEC-01–DEC-59.
- AC7: no requirement, AT, DEC or OI ID of `origin/main` disappears. 01, 06 and 07 keep CRLF. No existing bullet of AT-141 changes. No requirement marker changes. `docs/acceptance/` and `docs/reviews/` do not change.

## Security considerations
- Auth/authz impact: none on code. The packet changes no code. DEC-59.3 extends a non-disclosure rule to the bulk preview. The code on main already meets it. It does not widen access.
- Input handling or injection risk: none.
- Secrets or credential handling: none.
- Data exposure or privacy impact: none. DEC-59.3 makes the preview answer for a hidden task the same as for a missing task. So the answer does not show that the hidden task exists.
- File system access impact: none.
- Network or external service impact: none.
- Dependency or supply-chain impact: none.
- Security notes for reviewers/testers: check that no new text lets a bulk preview answer tell a hidden task from a missing task.

## Edge cases
- The register holds other open deferrals that are not Increment 2 catalogue cases, for example DEC-50.17 and the DEC-37.13 deferrals before Increment 6. DEC-59.2 keeps the words of the confirmation. It does not change these deferrals. The PR draft lists this point for the approver.
- The impact field of the DEC-57 deferral names Firefox and Safari only. The confirmation keeps the impact as recorded, so only the "Deferred evidence" cell names the wider browser list.
- `test_bk02_last_of_hundred_hidden` checks the preview with a hidden task and with a missing task ID. It checks the absence of the hidden IDs in the answer of the bulk change only.
- DEC-59.3 does not state whether a catalogue case follows. The catalogue is out of scope.

## Test guidance
- AC1, AC6 -> `tests/test_absolute_expiry_docs.py::test_register_records_dec49`, `tests/test_demo_public_origin_docs.py::test_register_records_dec51`, and a manual read of section 5.38.
- AC2 to AC5 -> manual read and the grep checks of the test plan.
- AC7 -> the ID-loss script and the CRLF script of the test plan.

## Decision log
- 2026-12-26: DEC-59 gets section 5.38, after section 5.37 (DEC-58). The parts follow the order of the brief: DEC-59.1 and DEC-59.2 for packet 131, DEC-59.3 and DEC-59.4 for packet 132.
- 2026-12-26: the DEC-57 deferral row gets the browser list in its "Deferred evidence" cell, with a "Superseded by DEC-59.1" note. The DEC-57.2 row keeps the words of the answer.
- 2026-12-26: DEC-59.2, DEC-59.3 and DEC-59.4 add notes and one bullet. They replace no text.
