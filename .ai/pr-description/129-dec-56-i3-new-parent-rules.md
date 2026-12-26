## Summary

Spec: `docs/specs/129-dec-56-i3-new-parent-rules.md`

This packet records DEC-56 (C), the answers of David Tidey of 2026-12-26 to the questions D1 to D5 of spec 127. He chose option A for each. This packet applies the follow-up changes in 06, 01, the catalogue and the register. This packet changes no code.

- DEC-56.1: AT-140 states that the notification omits the actor (NT-01).
- DEC-56.2: AT-141 states the BK-01 limit of 100 and the summary before confirmation. It states the BK-02 atomic recheck, the whole-batch refusal, the non-disclosing errors and one activity event for each changed task. It quotes the role rules of AC-08 and AC-17, with the AC-15 and AC-19 exceptions, and refuses a Portfolio viewer batch (AC-02).
- DEC-56.3: the first AT-143 bullet has no content beyond the flag, the filter and the list. Only an administrator can read the inactive-owner list.
- DEC-56.4: the ON-02 eligibility sentence is C. AT-143 states that a Portfolio viewer is not an eligible assignee, and that a Portfolio viewer owner is role-ineligible.
- DEC-56.5: AT-144 states that Back to board scrolls to the stored offset when the anchor card has left the board.

- [x] AC1: 07, section 5.35, records DEC-56 (Selected, C), decided and approved by David Tidey on 2026-12-26. It has five parts, DEC-56.1 to DEC-56.5, one for each answer, in the register format of DEC-55.
- [x] AC2: AT-140 states that the notification omits the actor, with NT-01 as its source.
- [x] AC3: AT-141 states the BK-01 limit of 100 and the summary before confirmation. It also states the BK-02 atomic recheck, the whole-batch refusal, the non-disclosing errors, one activity event for each changed task and the roles.
- [x] AC4: AT-143 states that its first bullet has no content beyond the flag, the filter and the list. It states that only an administrator can read the list. It states the C eligibility meaning and the Portfolio viewer outcome.
- [x] AC5: ON-02 marks its eligibility sentence C (DEC-56.4). A "Superseded by DEC-56.4" note keeps the old marker. The other P sentence stays P.
- [x] AC6: AT-144 states that Back to board scrolls to the stored offset when the anchor card has left the board.
- [x] AC7: the catalogue, section 13, has an answer note at items 33 to 37. No case row changes.
- [x] AC8: the version line, section 1 and the section 5 heading of 07 give the ranges DEC-15–DEC-56 and DEC-01–DEC-56. The approval paragraph, the section 5 introduction, the ledger and section 10 name DEC-56.
- [x] AC9: no requirement, AT, DEC or OI ID of `origin/main` disappears. 01, 06 and 07 keep CRLF. No existing bullet of AT-140 to AT-145 changes.

Security review disposition: no meaningful security impact. The packet changes no code. The new bullets restate existing C access rules. They give no role more access. The bulk errors stay non-disclosing, and the inactive-owner list stays administrator-only.

## Changes

- `docs/requirements/07-decision-register.md` (CRLF):
  - Section 5.35 (new): DEC-56.1 to DEC-56.5, "Derived content in DEC-56" and "Not changed by DEC-56". Also findings and open items, marker changes, record fields and superseded rule text.
  - Section 5.34: one added C (DEC-56) note in the DEC-55.2 list of content that the sources do not state.
  - Version line, section 1 and section 5 heading: ranges to DEC-56. Sections 1 and 5: the decision date and the approver of DEC-56.
  - Revision ledger and section 10: one row each.
- `docs/requirements/06-delivery-and-acceptance.md` (CRLF):
  - Section 5.15: a C (DEC-56) note, and added bullets in AT-140, AT-141, AT-143 and AT-144 with revision marks.
  - Section 1: the range runs to DEC-56. Section 6.2: one row.
- `docs/requirements/01-work-management.md` (CRLF): ON-02, the eligibility sentence is C (DEC-56.4), with a "Superseded by DEC-56.4" note. Section 14.8: one row.
- `docs/acceptance/increment-3-catalogue.md`: an answer sentence at items 33 to 37 of section 13. No case row changes.
- `tests/test_absolute_expiry_docs.py` and `tests/test_demo_public_origin_docs.py`: the DEC range strings move to DEC-56.
- New: spec, test plan, this PR draft, `docs/changelog/unreleased/129-dec-56-i3-new-parent-rules.md` and `log/129-dec-56-i3-new-parent-rules.md`.

## Tests

- `tests/test_absolute_expiry_docs.py::test_register_records_dec49` and `tests/test_demo_public_origin_docs.py::test_register_records_dec51` check the new ranges.
- The test plan lists the manual reads, the ID-loss script and the CRLF script.

## Items for the approver

1. DEC-56.2, the roles: no requirement lists the roles of a bulk action. DEC-56.2 reads the per-action permission of BK-02 as the permission of the single change. AT-141 quotes AC-08 and AC-17 in their own words. The service refuses the whole batch for a Portfolio viewer (AC-02, `test_viewer_forbidden`). Confirm that the roles come from BK-02 in this way.
2. DEC-56.4, the owner: the eligibility sentence speaks of a person "who can currently read the task". For a project owner, DEC-56.4 applies the role part only, through the C queue words "role-ineligible". Confirm this reading.
3. DEC-56.5: the test on main checks only the scroll to the stored offset. AT-144 states no rule on the loaded counts when the anchor card has left the board.
4. TK-03.P keeps its P sentence "ON-02/ON-03 flag them.", although the flag and the eligibility are now C. A later DEC can change that marker.
5. Tests (scope exception): the two doc tests change only their range strings. Their comments still name packet 124.
6. 06 section 1 now gives the range DEC-01–DEC-56. 00-overview and the 01 header keep their old ranges.

## Not in this PR (Follow-ups)

- The later catalogue round that adds the cases of DEC-56.1, DEC-56.2, DEC-56.3 and DEC-56.5 and the Portfolio viewer case of DEC-56.4. It also marks AT-143.1, AT-143.3, AT-143.5, AT-143.7, AT-143.8 and AT-143.15 C.
- Increment 2 acceptance and the AT-136.11 deferral, after the screen reader session of David Tidey.
- 00-overview: the DEC range.

## Checks

- `make lint`: pass (ruff, ruff format, mypy, import-linter, tsc and ESLint).
- `make test`: pass. pytest 5454 passed. Vitest 80 files, 1571 tests passed. The web build and the no-eval check pass. The changelog check passes.
- `make changelog-check`: pass (65 fragments).
- `validate_pr.py` with a fake event (`base.sha` = `origin/main`, `head.sha` = `HEAD`): "PR validation passed."
- ID-loss script: no AT, DEC or OI ID lost in the changed files.
- CRLF script: 01, 06 and 07 have no bare LF. In 06 and 01, the diff removes only the section 1 line, the four test heading lines and the ON-02 line.
- `make security`: not run. The packet changes no code and no dependency.
- `make e2e-dev`: not run. The packet changes no code.
