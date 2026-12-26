## Summary

Spec: `docs/specs/131-dec-57-i2-acceptance.md`

This packet records DEC-57 (C), the answers of David Tidey of 2026-12-26 to the four items of section 11.4 of the Increment 2 acceptance record. It also records the acceptance of Increment 2 by David Tidey and the confirmation of two DEC-56 readings. It applies the follow-up changes in 06, the review records and the register. This packet changes no code.

- DEC-57.1: David ran M4, the M4 repeat of M7, and M8 again on 2026-12-26, on the demo on `a0fbc40`. The session used Windows Narrator in Microsoft Edge on Windows 11 (versions not recorded). All pass. AT-31.7 and AT-136.9 are Pass. AT-136.10 stays Pass.
- DEC-57.2: the Firefox and Safari part of AT-136.11 is deferred with the four DEC-37.2 fields. Replacement gate: the browser check of the pilot fleet in Increment 7 (DEC-47.7).
- DEC-57.3: run `2570a4ac191e` on `c9395f6` is the AT-130.1 acceptance evidence, as DEC-50.18 names it.
- DEC-57.4: `CI` run 51923294016 and `E2E` run 51923294090 on `9a86c0d` are confirmed.
- DEC-57.5: Increment 2 is accepted on 2026-12-26 under 06, section 2.1. By DEC-37.16, packets 012 and 013 now count as Increment 2 delivery.
- DEC-57.6: the readings of DEC-56.2 and DEC-56.4 are confirmed.

- [x] AC1: 07, section 5.36, records DEC-57 (Selected, C), decided and approved by David Tidey on 2026-12-26. It has six parts, DEC-57.1 to DEC-57.6, in the register format of DEC-56. The deferral of DEC-57.2 gives the four DEC-37.2 fields.
- [x] AC2: section 5.36 states the facts of `git merge-base --is-ancestor a0fbc40 9a86c0d` and `git log --oneline a0fbc40..9a86c0d`.
- [x] AC3: section 5.35 has a C (DEC-57.6) confirmation note at the DEC-56.2 and DEC-56.4 readings. Their rule text does not change.
- [x] AC4: the manual sessions record gives the M4, M7 and M8 results of 2026-12-26 with the person, date, commit, tools and versions. The old text stays in "Superseded by DEC-57.1" notes.
- [x] AC5: the run record has an "Answer (2026-12-26, DEC-57.n)" line at AT-31.7, AT-136.9 and AT-136.11. The old state text stays.
- [x] AC6: the acceptance record has section 12 with an answer line for each item of section 11.4 and for the acceptance. Section 12 gives the counts after DEC-57: Pass 430, Fail 0, Manual pending 0, Gap 0 and Deferred 5 of 435. It gives 45 parent tests as Pass. Sections 10 and 11 do not change.
- [x] AC7: section 8 of the packet 033 record does not change, because `tests/test_live_measurement_record.py` keeps its result fields empty. The manual sessions record says so, and the PR draft lists the copy for the approver.
- [x] AC8: 06 has a C (DEC-57.5) note after the DEC-37.16 note, the range DEC-01–DEC-57 in section 1 and a row in section 6.2. No acceptance test text changes.
- [x] AC9: the version line, section 1 and the section 5 heading of 07 give the ranges DEC-15–DEC-57 and DEC-01–DEC-57. The approval paragraph, the section 5 introduction, the ledger and section 10 name DEC-57.
- [x] AC10: no requirement, AT, DEC or OI ID of `origin/main` disappears. 06 and 07 keep CRLF. The review records keep LF.

Security review disposition: no meaningful security impact. The packet changes no code and no dependency.

## Changes

- `docs/requirements/07-decision-register.md` (CRLF):
  - Section 5.36 (new): DEC-57.1 to DEC-57.6, "Deferrals (DEC-57)", "Facts checked for DEC-57" and "Not changed by DEC-57". Also findings and open items, marker changes, record fields and superseded rule text.
  - Section 5.35: a C (DEC-57.6) confirmation note at the two derived readings.
  - Version line, section 1 and section 5 heading: ranges to DEC-57. Sections 1 and 5: the decision date and the approver of DEC-57.
  - Revision ledger and section 10: one row each.
- `docs/requirements/06-delivery-and-acceptance.md` (CRLF): section 1 range, a C (DEC-57.5) note in section 2.1 and one row in section 6.2.
- `docs/reviews/increment-2-acceptance.md`: the status line, a note in section 1 and section 12 (new).
- `docs/reviews/increment-2-manual-sessions.md`: the status line, the session fields, the M4 result, the M7 and M8 rows and the "Results" table with the session data.
- `docs/reviews/increment-2-catalogue-run.md`: answer lines at AT-31.7, AT-136.9 and AT-136.11 in sections 5.1 and 9.
- `tests/test_absolute_expiry_docs.py` and `tests/test_demo_public_origin_docs.py`: the DEC range strings move to DEC-57.
- New: spec, test plan, this PR draft, `docs/changelog/unreleased/131-dec-57-i2-acceptance.md` and `log/131-dec-57-i2-acceptance.md`.

## Tests

- `tests/test_absolute_expiry_docs.py::test_register_records_dec49` and `tests/test_demo_public_origin_docs.py::test_register_records_dec51` check the new ranges.
- The test plan lists the manual reads, the count script, the ID-loss script and the CRLF check.

## Items for the approver

1. Session commit: the set-up of the screen reader rerun asks for `9a86c0d` or a later commit. The session ran on `a0fbc40`, an ancestor of `9a86c0d`. Packets 120 to 125 lie between them. They change test files and documents only, and no file under `api/src/` or non-test file under `web/src/`. So no screen or control of M4 or M7 changed. Confirm that the session on `a0fbc40` is the evidence.
2. Browsers of the deferral: DEC-57.2 defers "the Firefox and Safari part", in the words of the answer. 04, section 6.2, also names Firefox ESR and mobile Safari and Chrome. Confirm that the deferred part also covers these browsers, or name them in a later DEC.
3. Deferrals at acceptance: DEC-57.5 names the two deferrals of the close-out, AT-137.12 and the AT-136.11 part. Three earlier deferrals are also open: AT-108.33 (DEC-50.10), AT-136.8 and AT-136.29 (DEC-50.8). Section 12 and "Facts checked for DEC-57" list all five.
4. The run record keeps its state column for the run on `9a86c0d`. Answer lines give the states after DEC-57. Sections 4.1 and 4.2 of the run record keep the counts of the run. Section 12.3 of the acceptance record gives the counts after DEC-57.
5. Packet 033 record, section 8 (DEC-47.7), not changed: the brief asks to copy the M4 and M7 results there. `tests/test_live_measurement_record.py::test_manual_items_not_run` requires that section 8 says "No item is marked as run." and that every result field is empty. With the copy, the test failed. A change of that test is outside the approved scope exception, so this packet stops on that part. `docs/reviews/increment-2-manual-sessions.md` holds the results, as for the sessions of 2026-12-18. Decide whether a later packet copies all results and changes that test.
6. Age of the M7 evidence: M7 is Pass by DEC-57.1. Its M1 and M2 repeats ran on 2026-12-18, on `8eb6ac7`. Packet 105 (PR #170) changed the board after that date. Only the M4 repeat and M8 ran after packet 105, on 2026-12-26, on `a0fbc40`. `a0fbc40` holds the merge of PR #170. This item states facts only. The M7 result does not change.
7. Tests (scope exception): the two doc tests change only their range strings. Their comments still name packet 124.

## Not in this PR (Follow-ups)

- 00-overview: the DEC range.
- The copy of the manual results to `docs/reviews/live-acceptance-measurement.md`, section 8, with a change of `tests/test_live_measurement_record.py` (item 5).
- The replacement gates of the five deferrals stay open:
  - AT-136.11: the browser check of the pilot fleet.
  - AT-137.12: the Increment 4 risk/issue packet.
  - AT-136.8 and AT-136.29: the moderated session before the pilot.
  - AT-108.33: the first packet that stores shared data in the browser.

## Checks

- `make lint`: pass (ruff, ruff format, mypy, import-linter, tsc and ESLint).
- `make test` (full run, review round 2): pytest 5454 passed, 0 failed, in 24.4 minutes. Vitest 80 files, 1571 tests passed. The web build passes. "No eval or Function constructor in dist."
- `make changelog-check`: pass (67 fragments).
- `validate_pr.py` with a fake event (`base.sha` = `origin/main`, `head.sha` = `HEAD`): "PR validation passed."
- Count script: section 9 of the run record gives 428 Pass, 2 Manual pending, 1 Gap, 4 Deferred and 7 Out of Increment 2. With DEC-57.1 and DEC-57.2: 430 Pass and 5 Deferred of 435.
- ID-loss script: no AT, DEC or OI ID lost in the changed documents. The two doc tests lose only their DEC-56 range strings.
- `git -c core.whitespace=cr-at-eol diff --check origin/main`: no CRLF finding. It reports only the two-space hard line breaks in the spec and test plan headers, as in the spec template. 06 and 07 have no bare LF. The review records keep LF.
- `make security`: not run. The packet changes no code and no dependency.
- `make e2e-dev`: not run. The packet changes no code.
