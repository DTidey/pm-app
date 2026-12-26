## Summary

Spec: `docs/specs/134-dec-59-approver-confirmations.md`

This packet records DEC-59 (C), the confirmations of David Tidey of 2026-12-26. They answer items 2 and 3 of the PR draft of packet 131 (DEC-57) and items 1 and 2 of the PR draft of packet 132 (DEC-58). The packet applies the follow-up changes in 01, 06 and the register. This packet changes no code.

- DEC-59.1 (packet 131, item 2): the AT-136.11 deferral covers every browser that 04, section 6.2, names other than Chromium. These browsers are Firefox, Firefox ESR, Safari, mobile Safari and mobile Chrome. The four fields of the deferral stay as recorded.
- DEC-59.2 (packet 131, item 3): the five open deferrals in section 12 of the Increment 2 acceptance record are the full set of open deferrals at Increment 2 acceptance.
- DEC-59.3 (packet 132, item 1): the preview of a bulk change (BK-01) is in the scope of DEC-58.1.
- DEC-59.4 (packet 132, item 2): DEC-58.1 adopts the 01 section 6.3 sentence for bulk change and bulk preview errors only. The sentence keeps its P marker for all other records.

- [x] AC1: 07, section 5.38, records DEC-59 (Selected, C), decided and approved by David Tidey on 2026-12-26. It has four parts, DEC-59.1 to DEC-59.4, one for each item, in the register format of DEC-58.
- [x] AC2: the DEC-57 deferral row in 07, section 5.36, names Firefox, Firefox ESR, Safari, mobile Safari and mobile Chrome, with a "Superseded by DEC-59.1" note. Its owner, reason, impact and replacement gate do not change. 06, section 2.1, has a C note with the same browsers.
- [x] AC3: 07, section 5.36, and 06, section 2.1, state that the five open deferrals of the Increment 2 acceptance record, section 12, are the full set of open deferrals at Increment 2 acceptance.
- [x] AC4: AT-141 states that the rule of DEC-58.1 also applies to the preview of a bulk change.
- [x] AC5: 01, section 6.3, has a C note at the P sentence on non-disclosing responses. The note limits the C scope to bulk change and bulk preview errors. The sentence keeps its P marker for all other records. Section 14.8 has a row for DEC-59.
- [x] AC6: the version line, section 1 and the section 5 heading of 07 give the ranges DEC-15–DEC-59 and DEC-01–DEC-59. The approval paragraph, the section 5 introduction, the ledger and section 10 name DEC-59. 06, section 1, gives DEC-01–DEC-59.
- [x] AC7: no requirement, AT, DEC or OI ID of `origin/main` disappears. 01, 06 and 07 keep CRLF. No existing bullet of AT-141 changes. No requirement marker changes. `docs/acceptance/` and `docs/reviews/` do not change.

Security review disposition: no meaningful security impact. The packet changes no code and no dependency. DEC-59.3 extends a non-disclosure rule to the bulk preview, and the code on main already meets it.

## Changes

- `docs/requirements/07-decision-register.md` (CRLF):
  - Section 5.38 (new): DEC-59.1 to DEC-59.4, "Facts checked for DEC-59" and "Not changed by DEC-59". Also findings and open items, marker changes, record fields and superseded rule text.
  - Section 5.36: the DEC-57 deferral row names its browsers, with a "Superseded by DEC-59.1" note. Two C notes (DEC-59.1, DEC-59.2) follow the deferral rules.
  - Section 5.37: "Answers on DEC-58 in DEC-59" after the DEC-58 table. The rule text of DEC-58.1 does not change.
  - Version line, section 1 and section 5 heading: ranges to DEC-59. Sections 1 and 5: the decision date and the approver of DEC-59.
  - Revision ledger and section 10: one row each.
- `docs/requirements/06-delivery-and-acceptance.md` (CRLF): section 1 range, a C (DEC-59.1, DEC-59.2) note in section 2.1, a C (DEC-59) note and one added AT-141 bullet in section 5.15, and one row in section 6.2.
- `docs/requirements/01-work-management.md` (CRLF): a C (DEC-59.4) note in section 6.3 and one row in section 14.8.
- `tests/test_absolute_expiry_docs.py` and `tests/test_demo_public_origin_docs.py`: the DEC range strings move to DEC-59.
- New: spec, test plan, this PR draft, `docs/changelog/unreleased/134-dec-59-approver-confirmations.md` and `log/134-dec-59-approver-confirmations.md`.

## Tests

- `tests/test_absolute_expiry_docs.py::test_register_records_dec49` and `tests/test_demo_public_origin_docs.py::test_register_records_dec51` check the new ranges.
- The test plan lists the manual reads, the ID-loss script and the CRLF check.

## Items for the approver

1. Scope of DEC-59.2: the register also holds open deferrals of evidence that are not Increment 2 catalogue cases. Examples are DEC-50.17 (the outbox lock wait on the central instance, before the Increment 7 pilot) and the DEC-37.13 deferrals (TS-02, R-015, N-007 and N-008, before Increment 6). DEC-59.2 keeps the words of the confirmation and does not change these deferrals. Confirm that "the full set of open deferrals" means the deferred cases of the Increment 2 catalogue, or say so in a later DEC.
2. Impact of the AT-136.11 deferral: the impact cell still says "not timed in Firefox and Safari", as the confirmation keeps it. The "Deferred evidence" cell now names five browsers. A later DEC can align the impact words.
3. Mobile Chrome: DEC-59.1 lists mobile Chrome as deferred. The Chromium samples of DEC-57.2 come from the desktop E2E runner, so the list does not reduce the measured part.
4. Catalogue case for the preview: DEC-59.3 does not state whether a catalogue case follows. `docs/acceptance/` is out of scope.
5. Review record: `docs/reviews/increment-2-acceptance.md`, section 12, keeps the words "the Firefox and Safari part". Review records are out of scope.
6. Tests (scope exception): the two doc tests change only their range strings. Their comments still name packet 124.

## Not in this PR (Follow-ups)

- A catalogue case for the bulk preview of DEC-59.3, if the approver wants one.
- The words of section 12 of `docs/reviews/increment-2-acceptance.md` and of the impact cell of the DEC-57 deferral.
- 00-overview: the DEC range.

## Checks

- `make lint`: pass (ruff, ruff format, mypy, import-linter, tsc and ESLint).
- `make test` (full run): pytest 5454 passed, 0 failed, in 25.4 minutes. Vitest 80 files, 1571 tests passed. The web build passes. "No eval or Function constructor in dist."
- `make changelog-check`: pass (69 fragments).
- `validate_pr.py` with a fake event (`base.sha` = `origin/main`, `head.sha` = `HEAD`): "PR validation passed."
- ID-loss script: no AT, DEC or OI ID lost in 01, 06 or 07. The two doc tests lose only their DEC-58 range strings.
- `git -c core.whitespace=cr-at-eol diff --check origin/main`: no CRLF finding. It reports only the two-space hard line breaks in the spec and test plan headers, as in the spec template. 01, 06 and 07 have no bare LF. `docs/acceptance/` and `docs/reviews/` do not change.
- `make security`: not run. The packet changes no code and no dependency.
- `make e2e-dev`: not run. The packet changes no code.
