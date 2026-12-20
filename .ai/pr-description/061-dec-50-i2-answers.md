## Summary

Spec: `docs/specs/061-dec-50-i2-answers.md`

This packet records DEC-50 (C): the answers of David Tidey, 2026-12-20, to the 15 items of `docs/reviews/increment-2-acceptance.md`, section 8. David accepted every recommendation. The packet also records the manual session results of 2026-12-18. It changes no code.

- [x] AC1: 07, section 5.30, records DEC-50 with 21 parts, each with question, answer in the option words and source.
- [x] AC2: three deferrals with owner, reason, impact and replacement gate (M6 and M9, AT-108.33, the central-instance lock wait).
- [x] AC3: DEC-50.21 lists the work before Increment 2 acceptance, with decision and closed AT cases, without packet numbers. The proposed order is marked P.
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
  - Section 5.16: the DEC-37.10 check moves to its DEC-50.17 gate (the central instance when it exists, and before the Increment 7 pilot). The N-017 gate of DEC-37.13 excepts AT-108.33 (DEC-50.10). Old text in superseded notes.
  - Section 5.26: DEC-47.7 excepts AT-136.8 and AT-136.29 (DEC-50.8), with a superseded note.
  - Section 5.24: DEC-45.8 states both values (DEC-50.12). The DEC-45.15 answer and its N-017 row no longer say that packet 034 runs all the AT-108 browser cases. They except AT-108.33 (DEC-50.10) and name the DEC-50.9 test packet for the AT-108.1 evidence and the before-render cases. Old text in superseded notes.
  - Section 5.30: the DEC-50.18 option B bullet is now a trigger sentence and the verbatim option quote. Each sentence has 25 words or fewer.
  - DEC-50.21: David decided the work and the AT cases it closes. The order is a P proposal, except where DEC-50.18 and DEC-50.19 fix it. Row 5 closes the real-denial (403) evidence of AT-136.1.
  - Ledger row "Split set 0.6, DEC-50" and a section 10 row. The DEC-51 history rows say "DEC-50 was reserved for packet 061" and point to section 5.30.
- `docs/adr/0009-live-updates.md` (CRLF): decision 12, the "Lost notifications" risk and a change-history row (DEC-50.12). The "Outbox lock wait" risk and validation point 10 move the central-instance run to the DEC-50.17 gate, with "Superseded by DEC-50.17" notes and a second change-history row.
- `docs/reviews/increment-2-acceptance.md`: 15 answer lines in section 8. The manual results in sections 3.3 (new column), 5, 6.1 and 7.2, and the item 7 row of the DEC-47 table. The M1 to M5 and M8 evidence names the commit `8eb6ac7`.
- `docs/reviews/increment-2-manual-sessions.md`: status, session fields, a "Results (2026-12-18, DEC-50.8)" section, and the session-level Result and Evidence fields of M6 to M9. The step tables of M1 to M5 stay blank, because the results give no step outcome.
- `docs/reviews/live-acceptance-measurement.md`: one sentence in section 1 points to the dated results. Section 8 does not change.
- `tests/test_absolute_expiry_docs.py` and `tests/test_demo_public_origin_docs.py`: the assertions on the old ranges and on the absence of DEC-50 now check the new ranges and section 5.30.
- Spec and test plan. The test plan describes what the pytest assertion checks, and adds a manual grep row for AC5. Also this PR draft, the changelog fragment and `log/061-dec-50-i2-answers.md`.

Scope exception. The brief keeps code and tests out of scope. This PR changes two test files, and nothing else outside the documents:
- `tests/test_absolute_expiry_docs.py::test_register_records_dec49`: the assertions `revised for decisions DEC-15–DEC-49`, `## 5 Decisions DEC-15–DEC-49` and `- the decisions DEC-01–DEC-49` now check the ranges to DEC-51. One assertion checks that the DEC-49 superseded range stays.
- `tests/test_demo_public_origin_docs.py::test_register_records_dec51`: the assertion `## 5 Decisions DEC-15–DEC-49 and DEC-51 (` now checks `DEC-15–DEC-51`. The assertion "no `DEC-50 |` text" becomes a check for section 5.30.
- Why: the brief requires the ranges DEC-01 to DEC-51 and a DEC-50 record-field row. The old assertions cannot pass with them.
- No other code or test changes.
- The spec `docs/specs/061-dec-50-i2-answers.md` and the test plan `docs/test-plans/061-dec-50-i2-answers.md` are also outside the brief. `validate_pr.py` counts `log/` and `tests/` as code and then needs both. The changelog check needs a spec with the fragment name.

## Items for the approver

1. Information: David ran the sessions on `8eb6ac7`, not on the acceptance commit `9f15750`. `8eb6ac7` contains `9f15750` and packets 058, 059 and 060. The review record shows both counts. The run record keeps the state on `9f15750`.
2. The manual results are in the session script, not in `docs/reviews/live-acceptance-measurement.md`, section 8, which the script names. `tests/test_live_measurement_record.py` pins that section as empty. A later docs packet copies the results (DEC-47.7).
3. DEC-50.21 order: the order of rows 1 to 6 is a P proposal of this packet. DEC-50.18 and DEC-50.19 fix the only ordered points.
4. DEC-50.2 says "FIX-01 comes before Increment 3", from the recommendation of catalogue Q2.

## Not in this PR (Follow-ups)

1. ARCHITECTURE.md, "Session end signal (C, DEC-45.8)": still says "A 5-second reconciliation". Align it with DEC-50.12, with a superseded note.
2. The docs packet of DEC-50.21, row 1: the 06 index entries of the 03 tests, AT-130 and AT-95, and the AT-111 P sentence in 03.
3. `docs/reviews/live-acceptance-measurement.md`, section 8: copy the manual results, and update `tests/test_live_measurement_record.py`.
4. `docs/reviews/increment-2-acceptance.md`, section 1 and item 11: "Packet 061 records the answers of the approver as DEC-49" and "the DEC-49 packet" are stale. The answers are DEC-50.
5. 06-delivery-and-acceptance, AT-136, the C (DEC-47.7) line: "The record marks each of these items as passed or failed, with evidence." It still includes the P items of M6 and M9. Align it with DEC-50.8. 06 has no text that ties the DEC-37.10 run to Increment 2.
6. 00-overview and 06-delivery-and-acceptance: their DEC ranges stop at DEC-47 and DEC-31. This packet does not change them. A later docs packet can update them to DEC-51.
7. The new packets of DEC-50.21, rows 2 to 7.
8. `docs/reviews/increment-2-acceptance.md`, sections 4.1 and 4.2: the N-017 row (AT-108.33) and the outbox lock wait row ("Central instance open"). They still show open conditions of Increment 2 acceptance. Brief item 3 does not allow these changes. Mark them deferred (DEC-50.10, DEC-50.17).
9. `docs/reviews/increment-2-acceptance.md`, section 9, item 2: "Packet 034 runs them" (the AT-108 browser cases). DEC-50.9 and DEC-50.10 make this incomplete. Brief item 3 does not allow this change.

## Checks

- `make lint`: passed (ruff, format, mypy, import-linter, tsc and ESLint).
- `make test`: passed on all three commits. pytest 4235 passed. Vitest 1005 passed in 44 files. The web build and the no-eval check passed.
- `make changelog-check`: passed (2 fragments and the Unreleased section).
- `validate_pr.py` with a fake event (`base.sha` = `origin/main`, `head.sha` = `HEAD`): "PR validation passed."
- ID-loss check against `origin/main`: no requirement, AT, DEC or OI ID disappears.
- CRLF check: 07 and ADR-0009 are CRLF only. The other changed files are LF only.
- `git diff --name-only origin/main...HEAD`: outside `docs/`, the fragment and the log, only `.ai/pr-description/061-dec-50-i2-answers.md` (PR draft) and the two test files of the scope exception.
- `tests/test_live_measurement_record.py` passes with the new section 1 sentence of the packet 033 record.
- Rule-based STE check on section 5.30, with the words inside quotes counted. One long sentence stays: the quoted superseded DEC-37.10 text in section 5.30.2 (28 words with its lead-in). Section 10.1 of the register keeps quoted superseded text unchanged. The record-field ID list is also long.
- Rule-based STE check on the added text: no modal, no semicolon and no Latin abbreviation. The remaining long "sentences" are ID lists and earlier lines with revision marks.
