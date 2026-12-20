# Packet 061: DEC-50, the Increment 2 acceptance answers

## 2026-12-20: numbering, test changes and where the results go

- DEC-50 gets section 5.30. Section 5.29 holds DEC-51, and the register has no rule for an entry out of number order. Section 5.30 says why it follows 5.29.
- Item 1 holds six questions, so DEC-50.1 to DEC-50.6 answer Q1 to Q6. DEC-47 also gave each separate answer its own part. Items 2 to 15 are DEC-50.7 to DEC-50.20. DEC-50.21 is the work list, as DEC-47.18 was.
- The "DEC-50 is reserved" sentence in sections 1, 5 and 5.29 is C text, so each one keeps a "Superseded by DEC-50" note. The ledger row and the section 10 row of DEC-51 are history. They now say "DEC-50 was reserved for packet 061" and point to section 5.30, with no note.
- Two doc tests pinned the old ranges (`DEC-15–DEC-49`, `DEC-01–DEC-49`) and the absence of a `DEC-50 |` row. The brief requires the range DEC-01 to DEC-51, so the assertions change to the new ranges. The DEC-51 test still finds the reservation text inside the superseded quote of section 5.29.
- 00-overview and 06-delivery-and-acceptance do not name DEC-49 or DEC-51. Their DEC ranges stop at DEC-47 and DEC-31. The rule of the brief adds DEC-50 only where DEC-49 or DEC-51 appears, so they stay.
- The manual script names `docs/reviews/live-acceptance-measurement.md`, section 8, for the verdicts. `tests/test_live_measurement_record.py::test_manual_items_not_run` pins that section as empty. The brief allows the script itself, so the results go in a new "Results" section of the script. A later docs packet copies them.
- David gave one verdict for each session, not for each step. The results table therefore has one row for each session, and the step tables of the script stay empty.
- David ran the sessions on `8eb6ac7`, not on `9f15750`. `8eb6ac7` contains `9f15750` and the merges of packets 058, 059 and 060. The review record states this next to the new counts. The run record keeps the states on `9f15750`.
- AT-136.1 is Pass because David recorded M5 as Pass. Its 403 rows have no verdict. DEC-50.20 plans the work, and the PR draft lists this as an item for the approver.
- DEC-50.12: DEC-45.8 is C, so its sentence keeps a "Superseded by DEC-50.12" note. ADR-0009 decision 12 and the "Lost notifications" risk get the same note. ARCHITECTURE.md still says "A 5-second reconciliation". The brief keeps ARCHITECTURE.md out of scope, so the PR draft lists it as a follow-up.
- DEC-50.17 defers the DEC-37.10 run. The DEC-37.10 text stays, and an added note names the deferral. No text is replaced, so no superseded note is needed.
- The DEC-50.21 order: rows 1 to 6 are independent. The AT-130 run comes last, so that it measures the code of the acceptance commit. This order is a proposal of this packet, and the PR draft names it for the approver.
- No PM-nnn reference is in an added line. The reason of item 12 is in own words: the open run does not block Increment 2 acceptance.

## 2026-12-20: deferrals in the active rules, the work order and the session fields

- The review of the first commit found that DEC-37.10 and ADR-0009 still placed the central-instance run before Increment 2 acceptance. The DEC-50.17 gate now replaces that text, with "Superseded by DEC-50.17" notes. The added note of the first commit is gone, because the revised sentence carries the gate.
- A search of 07 and ADR-0009 for other active conditions found three more. They are the N-017 gate of DEC-37.13, the N-017 row of DEC-45.15 (AT-108.33) and the record sentence of DEC-47.7 (M6 and M9). Each one now names its DEC-50 gate and keeps the old text.
- The review record, sections 4.1 and 4.2, still shows AT-108.33 and the central-instance run as open conditions. Brief item 3 allows only the manual-result changes there, so the PR draft lists them as follow-ups. 06 shows the P items of AT-136 in the DEC-47.7 line, and that is a follow-up too.
- David decided the work and the cases, not the order of the rows. The order sentence is now marked P, as a proposal of this packet. DEC-50.18 and DEC-50.19 fix the only ordered points.
- The row for the denied writes now names AT-136.1. M5 stays Pass. The row closes the real 403 evidence that the M5 cells still lack.
- The script has session-level Result and Evidence fields only for M6 to M9. M1 to M5 have step tables. The results give no step outcome, so those stay blank.
- One sentence in section 1 of the packet 033 record points to the dated results. `tests/test_live_measurement_record.py` reads only section 8, and it still passes.

## 2026-12-20: AT-108 evidence claims, the test plan and sentence length

- The DEC-45.15 answer said "N-017 (AT-108) needs no revision. Packet 034 runs the browser cases before Increment 2 acceptance." Its N-017 row said "Packet 034 runs all the browser cases". DEC-50.10 defers AT-108.33, and DEC-50.9 adds a test packet for AT-108.1 and the before-render cases. Both texts now say so, and the old text stays in superseded notes.
- A search of 07 and ADR-0009 for other "all cases" or "evidence complete" claims about AT-108, AT-136 or AT-64 found none. The review record, section 9, item 2, says "Packet 034 runs them", and it is a follow-up.
- `test_register_records_dec51` checks only that the reservation phrase is present in section 5.29. The test plan now says this. A manual grep row checks that each of the five occurrences stands inside a quote.
- The STE checker of the earlier rounds counted a quote as one word. A variant that counts the quoted words found the DEC-50.18 option B bullet over 25 words, now split. The marker-list line also became two sentences. The quoted DEC-37.10 text in section 5.30.2 stays as it is, because the register keeps quoted superseded text unchanged.
