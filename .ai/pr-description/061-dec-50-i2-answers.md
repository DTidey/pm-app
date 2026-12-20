## Summary

Spec: `docs/specs/061-dec-50-i2-answers.md`

This packet records DEC-50 (C): the answers of David Tidey, 2026-12-20, to the 15 items of `docs/reviews/increment-2-acceptance.md`, section 8. David accepted every recommendation. The packet also records the manual session results of 2026-12-18. It changes no code.

- [x] AC1: 07, section 5.30, records DEC-50 with 21 parts, each with question, answer in the option words and source.
- [x] AC2: three deferrals with owner, reason, impact and replacement gate (M6 and M9, AT-108.33, the central-instance lock wait).
- [x] AC3: DEC-50.21 lists the work before Increment 2 acceptance, with decision, closed cases and order, without packet numbers.
- [x] AC4: DEC-45.8 and ADR-0009 state the 3-second reconciliation and the 5-second closure bound, with "Superseded by DEC-50.12" notes.
- [x] AC5: every "DEC-50 is reserved for packet 061." sentence of 07 is replaced. The C sentences keep "Superseded by DEC-50" notes.
- [x] AC6: the ranges in 07 are DEC-15–DEC-51 and DEC-01–DEC-51. The approval paragraphs, the ledger and section 10 name DEC-50.
- [x] AC7: section 8 of the review record has one "Answer (2026-12-20, DEC-50.n)" line for each item.
- [x] AC8: the manual results are in `docs/reviews/increment-2-manual-sessions.md`. The case states change only as the results allow.
- [x] AC9: no requirement, AT, DEC or OI ID disappears. The CRLF files keep CRLF.

## Changes

- `docs/requirements/07-decision-register.md` (CRLF):
  - Section 5.30: DEC-50.1–DEC-50.6 (catalogue Q1–Q6), DEC-50.7–DEC-50.20 (items 2–15), DEC-50.21 (work list). Also the deferral table, the work table, the record fields and the superseded rule text.
  - Version line, section 1 and section 5 heading: ranges to DEC-51.
  - Sections 1 and 5 approval paragraphs and section 5.29: the reservation sentence is replaced, with "Superseded by DEC-50" notes.
  - Section 5.16: DEC-37.10 gets an added deferral note (DEC-50.17).
  - Section 5.24: DEC-45.8 states both values (DEC-50.12).
  - Ledger row "Split set 0.6, DEC-50" and a section 10 row. The DEC-51 history rows say "DEC-50 was reserved for packet 061" and point to section 5.30.
- `docs/adr/0009-live-updates.md` (CRLF): decision 12, the "Lost notifications" risk and a change-history row (DEC-50.12).
- `docs/reviews/increment-2-acceptance.md`: 15 answer lines in section 8. The manual results in sections 3.3 (new column), 5, 6.1 and 7.2.
- `docs/reviews/increment-2-manual-sessions.md`: status, session fields and a "Results (2026-12-18, DEC-50.8)" section.
- `tests/test_absolute_expiry_docs.py` and `tests/test_demo_public_origin_docs.py`: the assertions on the old ranges and on the absence of DEC-50 now check the new ranges and section 5.30.
- Spec, test plan, this PR draft, the changelog fragment and `log/061-dec-50-i2-answers.md`.

## Items for the approver

1. Two doc tests changed, which the brief put out of scope. They pinned `DEC-15–DEC-49`, `DEC-01–DEC-49` and "no `DEC-50 |` row". The required range DEC-01–DEC-51 and the DEC-50 record-field row cannot pass them. Only those assertions changed.
2. A spec and a test plan exist for this docs packet. `validate_pr.py` counts `log/` and `tests/` as code, and the changelog check needs a spec with the fragment name.
3. The manual results are in the session script, not in `docs/reviews/live-acceptance-measurement.md`, section 8, which the script names. `tests/test_live_measurement_record.py` pins that section as empty. A later docs packet copies the results (DEC-47.7).
4. David ran the sessions on `8eb6ac7`, not on the acceptance commit `9f15750`. `8eb6ac7` contains `9f15750` and packets 058, 059 and 060. The review record shows both counts. The run record keeps the state on `9f15750`.
5. AT-136.1 is Pass by the M5 result. The M5 denied (403) rows have no verdict yet. DEC-50.20 plans the work. Confirm that AT-136.1 stays Pass, or say if it goes back to Manual pending until that work lands.
6. DEC-50.21 order: rows 1 to 6 have no fixed order, and the AT-130 quiet-host run comes last. This order is a proposal of this packet. The work list also has a docs packet (row 1) that applies Q1, Q3, Q4 and Q5 to 06 and 03.
7. DEC-50.2 says "FIX-01 comes before Increment 3", from the recommendation of catalogue Q2.

## Not in this PR (Follow-ups)

1. ARCHITECTURE.md, "Session end signal (C, DEC-45.8)": still says "A 5-second reconciliation". Align it with DEC-50.12, with a superseded note.
2. The docs packet of DEC-50.21, row 1: the 06 index entries of the 03 tests, AT-130 and AT-95, and the AT-111 P sentence in 03.
3. `docs/reviews/live-acceptance-measurement.md`, section 8: copy the manual results, and update `tests/test_live_measurement_record.py`.
4. `docs/reviews/increment-2-acceptance.md`, section 1 and item 11: "Packet 061 records the answers of the approver as DEC-49" and "the DEC-49 packet" are stale. The answers are DEC-50.
5. ADR-0009, "Outbox lock wait" risk and validation point 10, and the 06 text that ties the DEC-37.10 run to Increment 2: name the DEC-50.17 deferral.
6. 00-overview and 06-delivery-and-acceptance: their DEC ranges stop at DEC-47 and DEC-31. A later docs packet can update them to DEC-51.
7. The new packets of DEC-50.21, rows 2 to 7.

## Checks

- `make lint`: passed (ruff, format, mypy, import-linter, tsc and ESLint).
- `make test`: passed. pytest 4235 passed. Vitest 1005 passed in 44 files. The web build and the no-eval check passed.
- `make changelog-check`: passed (2 fragments and the Unreleased section).
- `validate_pr.py` with a fake event (`base.sha` = `origin/main`, `head.sha` = `HEAD`): "PR validation passed."
- ID-loss check against `origin/main`: no requirement, AT, DEC or OI ID disappears.
- CRLF check: 07 and ADR-0009 are CRLF only. The other changed files are LF only.
- Rule-based STE check on the added text: no modal, no semicolon and no Latin abbreviation. The remaining long "sentences" are ID lists and earlier lines with revision marks.
