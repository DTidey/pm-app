# Catalogue cases for DEC-58

**Spec file:** `docs/specs/133-i3-catalogue-dec-58-cases.md`  
**Spec slug:** i3-catalogue-dec-58-cases  
**Status:** Done  
**Owner:** Hermes (for David Tidey)  
**Date:** 2026-12-26

## Problem statement
- DEC-58 (C) answers the questions E1 to E3 of spec 130 (open items 38 to 40 of the catalogue). It adds bullets to the parent tests AT-141 and AT-144 in 06-delivery-and-acceptance, section 5.15.
- Each DEC-58 part says that a later catalogue round adds the case.
- Goal: add the child cases that DEC-58 needs to `docs/acceptance/increment-3-catalogue.md`, section 8, in the format of packet 130.
- Affected area: the catalogue only. No requirement, code or test changes.
- Expected outcome: each DEC-58 part has its cases. Section 9 gives the new counts. Section 11 lists the new gaps. Section 13 marks open items 38 to 40 as closed.

This packet changes documents only. A spec is necessary, because `validate_pr.py` counts the packet log file as code. The changelog check also needs a spec with the name of the fragment.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| TEST-01 | C | 06-delivery-and-acceptance, section 4 | Splits the DEC-58 bullets of AT-141 and AT-144 into atomic child cases |
| AT-141 | C | 06-delivery-and-acceptance, section 5.15 | Four cases. Two give the same answer for a hidden task and a missing task ID (BK-02, DEC-58.1). Two give no activity event for a selected task that does not change (BK-02, DEC-58.3) |
| AT-144 | C | 06-delivery-and-acceptance, section 5.15 | One case: the anchor card that left the team board (KX-07, DEC-56.5, DEC-58.2) |
| BK-02 | C | 01-work-management | The source of the AT-141 cases. Its rule text does not change |
| DEC-58 | C | 07-decision-register, section 5.37 | The catalogue round that DEC-58 asks for. No change to the register |

The packet adds no requirement ID and removes none.

## Scope
In scope:
- `docs/acceptance/increment-3-catalogue.md`:
  - Section 8: the cases AT-141.47 to AT-141.50 and AT-144.13.
  - The header revision row, section 2.4 and the introduction of section 8.
  - Section 9: the coverage tables and the totals. Section 11: the new gaps.
  - Section 13: a closing note at open items 38 to 40.
- The spec, test plan, PR draft, changelog fragment and log file of this packet.

Out of scope / non-goals:
- Any edit to `docs/requirements/`, ADRs, code, tests or `.github/`.
- The case rows of the other parents. Every cell of the existing cases.
- Running any test or recording a result.
- The approver items 1 and 2 of packet 132. David Tidey has not answered them.

## Assumptions
- Packet 133 is the number that the job brief assigns.
- Each new case comes only from the DEC-58 text, the AT-141 and AT-144 bullets that DEC-58 adds, and the requirements that they name.
- The new cases cite tests on main at `a999ba5`. The test names were read from that commit. The other cases keep their commits.
- A new case takes the next free ID of its parent (section 2.5).

## How the round derives the cases
- AT-141 names two bulk actions: the team change and the assignee replacement. Packet 130 gives one case for each action where a BK-02 rule applies to both (AT-141.33 and AT-141.34, AT-141.37 and AT-141.38). This round does the same.
- DEC-58.1: one case for each action. A batch with a task that the user cannot read gets the same answer as the same batch with a missing task ID (AT-141.47, AT-141.48).
- DEC-58.2: one case on the team board, the twin of the project board case AT-144.12 (AT-144.13).
- DEC-58.3: one case for each action. A selected task that does not change gets no activity event (AT-141.49, AT-141.50).

## Questions for David
DEC-58 does not state these points. This packet gives them no case.

- F1. Preview cases of DEC-58.1. DEC-58.1 says "a bulk change". Item 1 of the approver items of packet 132 asks whether the preview is in its scope. David Tidey has not answered it. `test_bk02_last_of_hundred_hidden` and `test_bk02_replacement_hidden` also check the preview. Options: A. after a "yes", a later catalogue round adds a preview case for each action. B. no preview case. Recommendation: A, because the tests on main already check the preview.
- F2. The second DEC-58.1 test. DEC-58, "Facts checked for DEC-58", names only `test_bk02_last_of_hundred_hidden`. `test_bk02_replacement_hidden` also sends a batch with a hidden task and a batch with a missing task ID, for the bulk assignee replacement. This round cites it as the evidence of AT-141.48. Options: A. accept the citation. B. AT-141.48 becomes a gap. Recommendation: A, because the test asserts the same full answer for both batches.

## Acceptance criteria
- AC1: section 8 of the catalogue holds the DEC-58 cases: AT-141.47 and AT-141.48 (DEC-58.1), AT-144.13 (DEC-58.2), and AT-141.49 and AT-141.50 (DEC-58.3). Each case has the eight fields of section 2.3 and the state Not run. Its expected outcome is one checkable statement.
- AC2: each new case comes only from the DEC-58 text and the requirements that it names. No case states content that DEC-58 does not state. This spec asks David about each such point.
- AC3: each planned evidence cell of a new case names a test on main at `a999ba5` that asserts the expected outcome. Otherwise it says "Gap" or "Gap. Partial:". Section 11 lists every new gap.
- AC4: section 9 gives 57 parents and 669 child cases: 633 C, 36 P, 544 with a test on main, 5 manual and 120 gaps.
- AC5: section 13 marks open items 38 to 40 as closed by DEC-58 and this packet, with their cases.
- AC6: the packet changes no file under `docs/requirements/`, `docs/adr/`, `api/`, `web/`, `e2e/`, `tests/` or `.github/`. No existing case row changes.

## Security considerations
- Auth/authz impact: none. The packet changes no code. AT-141.47 and AT-141.48 restate a C non-disclosure rule.
- Input handling or injection risk: none.
- Secrets or credential handling: none.
- Data exposure or privacy impact: none.
- File system access impact: none.
- Network or external service impact: none.
- Dependency or supply-chain impact: none.
- Security notes for reviewers/testers: check that AT-141.47 and AT-141.48 keep the hidden task hidden. Check that no case widens access.

## Edge cases
- `test_bk02_last_of_hundred_hidden` sends no bulk change with a missing task ID. It compares the bulk change with the hidden task against a preview with a missing task ID. So AT-141.47 is a partial gap.
- `test_team_change_of_unchanged_task` and `test_replacement_notifies_new_assignee` check that the unchanged task row stays the same. Neither reads the activity entries of that task. So AT-141.49 and AT-141.50 are partial gaps.
- The anchor test of `web/src/BoardPosition.test.tsx` uses the project board only. A project board test does not prove the team board case, so AT-144.13 is a gap.

## Test guidance
- AC1, AC3, AC4 -> the catalogue check script of test plan 133.
- AC2, AC5 -> manual read of the new cases against 06, section 5.15, and DEC-58 in 07, section 5.37.
- AC6 -> `git diff --stat origin/main` and the row comparison of test plan 133.

## Decision log
- 2026-12-26: the new cases cite main at `a999ba5`. The other cases keep their commits.
- 2026-12-26: DEC-58.1 and DEC-58.3 give one case for each bulk action, as packet 130 did for the BK-02 rules.
- 2026-12-26: AT-141.48 cites `test_bk02_replacement_hidden`, which DEC-58 does not name. Question F2.
