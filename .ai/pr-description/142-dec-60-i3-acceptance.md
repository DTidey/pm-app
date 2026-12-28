## Summary

Spec: `docs/specs/142-dec-60-i3-acceptance.md`

This packet records DEC-60 (C), the answers of David Tidey of 2026-12-28 to the six items of section 11.8 of the Increment 3 acceptance record. David Tidey accepts Increment 3 on 2026-12-28 on `ac06552`. The packet applies the follow-up changes in 06, the review records, the catalogue status line and the register. This packet changes no code.

- DEC-60.1: attempt 1 of `E2E` run 52363998527 on `ac06552` failed 2 of 143 tests that no Increment 3 case cites. Attempt 2 of the same run completed with success on 2026-12-28 at 21:26 UTC. Attempt 2 is the `E2E` evidence under DEC-47.11. The 61 Playwright cases are Pass.
- DEC-60.2: AT-130 run `5f11366f10ce` on `ac06552` is the evidence of AT-130.11, AT-130.13 and AT-130.1 again (DEC-55.6). Whole sample p95 781.5 ms, a pass. No quiet-host run.
- DEC-60.3: the seven readings of items 9, 11, 15, 21, 24, 25 and 32 are confirmed. The 18 cases stay Pass.
- DEC-60.4: `CI` run 52363998563 on `ac06552` is confirmed, Success.
- DEC-60.5: the catalogue status line gets one pointer to the run record and the acceptance record.
- DEC-60.6: Increment 3 is accepted. All 671 Increment 3 cases are Pass. No case is Deferred.

- [x] AC1: 07, section 5.39, records DEC-60 (Selected, C), decided and approved by David Tidey on 2026-12-28. It has six parts, DEC-60.1 to DEC-60.6, in the register format of DEC-57 and DEC-59.
- [x] AC2: DEC-60.1 records both attempts of `E2E` run 52363998527 and the two failed tests of attempt 1. It also records the two earlier runs in which they failed. It records the two tests as an open follow-up.
- [x] AC3: DEC-60.2 gives the values of run `5f11366f10ce` as section 11.6 of the acceptance record states them.
- [x] AC4: the run record has the attempt 2 row in section 10.2. It has "Answer (2026-12-28, DEC-60.n)" lines for the 61 Playwright cases and for AT-130.11 and AT-130.13. The old state text stays.
- [x] AC5: the acceptance record has section 12 with an answer line for each item of section 11.8 and for the acceptance. Section 12 gives the counts after DEC-60: Pass 671 of 671, and 57 of 57 parent tests with every Increment 3 case Pass. Section 11.7 marks items 9, 11, 15, 21, 24, 25, 30, 32 and N5 as closed by DEC-60. The run results of sections 10 and 11 do not change.
- [x] AC6: the catalogue status line has one pointer to the run record and the acceptance record, with the mark "(revised 2026-12-28, DEC-60.5)". No other line of the catalogue changes.
- [x] AC7: 06 has a C (DEC-60.6) note at the Increment 3 row of section 2.3. It has the range DEC-01–DEC-60 in section 1 and a row in section 6.2. No acceptance test text changes.
- [x] AC8: the version line, section 1 and the section 5 heading of 07 give the ranges DEC-15–DEC-60 and DEC-01–DEC-60. The approval paragraph, the section 5 introduction, the ledger and section 10 name DEC-60.
- [x] AC9: no requirement, AT, DEC or OI ID of `origin/main` disappears. 06 and 07 keep CRLF. The review records and the catalogue keep LF.

Security review disposition: no meaningful security impact. The packet changes no code and no dependency.

## Changes

- `docs/requirements/07-decision-register.md` (CRLF):
  - Section 5.39 (new): DEC-60.1 to DEC-60.6, "Facts checked for DEC-60" and "Not changed by DEC-60". Also findings and open items, marker changes, record fields and superseded rule text.
  - Version line, section 1 and section 5 heading: ranges to DEC-60. Sections 1 and 5: the decision date and the approver of DEC-60.
  - Revision ledger and section 10: one row each.
- `docs/requirements/06-delivery-and-acceptance.md` (CRLF): the section 1 range and one row in section 6.2. Also a C (DEC-60.6) note at the end of the Increment 3 row of section 2.3.
- `docs/reviews/increment-3-acceptance.md`: the status line, closed marks in section 11.7 and section 12 (new).
- `docs/reviews/increment-3-catalogue-run.md`: the status line, two notes in section 1 and the attempt 2 row in section 10.2. Also answer lines in sections 10.4, 10.7, 10.8 and 10.9.
- `docs/acceptance/increment-3-catalogue.md`: one pointer in the status line (DEC-60.5, approved scope exception).
- `tests/test_absolute_expiry_docs.py` and `tests/test_demo_public_origin_docs.py`: the DEC range strings move to DEC-60 (approved scope exception).
- New: spec, test plan, this PR draft, `docs/changelog/unreleased/142-dec-60-i3-acceptance.md` and `log/142-dec-60-i3-acceptance.md`.

## Tests

- The doc tests `tests/test_absolute_expiry_docs.py::test_register_records_dec49` and `tests/test_demo_public_origin_docs.py::test_register_records_dec51` check the new ranges.
- The test plan lists the manual reads, the count script, the ID-loss script and the CRLF check.

## Items for the approver

1. Catalogue open item 7: David Tidey confirmed on 2026-12-27 that AT-130.11 and AT-130.13 take their result from the quiet-host run. DEC-60.2 accepts the shared-host run in its place. The catalogue cells of the two cases still name the quiet-host run, because DEC-60.5 allows only the pointer.
2. Item 32: section 3.3 counts AT-11.2 only among the 18 cases. AT-11.5 also rests on the reading and is Pass by its own test. Section 12 keeps "the 18 cases" and states both totals.
3. Tests (scope exception): the two doc tests change only their range strings. Their comments still name packet 124.

## Not in this PR (Follow-ups)

- A fix of `e2e/tests/live-notifications.spec.ts:161` and `e2e/tests/manual-m4-live.spec.ts:34`, the live-update flake on the GitHub runner (DEC-60.1).
- 00-overview: the DEC range.
- The parts of Increments 4 to 7 of the parent tests (TEST-01).
- OI-12 and OI-13 stay open.

## Checks

- `make lint`: pass (ruff, ruff format, mypy, import-linter, tsc and ESLint).
- Round 2 changed only Markdown files. So the full `make test` did not run again. The results below come from round 1.
- `make test` (round 1): pytest 5474 passed, 0 failed, in 24.7 minutes. Vitest 81 files, 1584 tests passed. The web build passes. "No eval or Function constructor in dist."
- `make changelog-check`: pass (78 fragments).
- `validate_pr.py` with a fake event (`base.sha` = `origin/main`, `head.sha` = `HEAD`): "PR validation passed."
- Count script: sections 9, 10.8 and 10.9 of the run record give 608 Pass, 61 `E2E` evidence open and 2 Gap of 671. With DEC-60.1 and DEC-60.2: 671 Pass. Parent tests: 57 of 57 with every Increment 3 case Pass.
- ID-loss script: no AT, DEC or OI ID lost in the changed documents. The two doc tests lose only their DEC-59 range strings.
- `git -c core.whitespace=cr-at-eol diff --check origin/main`: no CRLF finding. It reports only the two-space hard line breaks in the spec and test plan headers, as in the spec template. 06 and 07 have no bare LF.
- `make security`: not run. The packet changes no code and no dependency.
- `make e2e-dev`: not run. The packet changes no code.
