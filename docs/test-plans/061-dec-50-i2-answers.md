# Test plan: record DEC-50, the Increment 2 acceptance answers

**Spec:** `docs/specs/061-dec-50-i2-answers.md`  
**Date:** 2026-12-20

## Scope

This packet changes documents only, and two doc tests that pin the DEC ranges. The checks are the repository doc tests, the PR validator, the changelog check and three scripts.

## Mapping to the acceptance tests of 06

This packet runs no acceptance test. It records the manual results of David for AT-31 and AT-136, and the answers that affect AT-64, AT-95, AT-106, AT-108, AT-111 and AT-130.

## Checks

| AC | Check | Kind |
|---|---|---|
| AC1, AC6 | `tests/test_demo_public_origin_docs.py::test_register_records_dec51`: the section 5.30 heading exists, and no section 5.29 heading names DEC-50. The section 5 heading gives DEC-15–DEC-51. The phrase "DEC-50 is reserved for packet 061." is present in section 5.29. The test does not check where the phrase stands | pytest |
| AC5 | `grep -n "DEC-50 is reserved" docs/requirements/07-decision-register.md` gives 5 lines (sections 1, 5, 5.29, 5.30.2 and 10). In each line, the phrase stands inside a quote. In sections 1, 5 and 5.29 it is the quote of a "Superseded by DEC-50" note. In sections 5.30.2 and 10 it is the quote that records the superseded text. No active sentence says that DEC-50 is reserved | Manual |
| AC6 | `tests/test_absolute_expiry_docs.py::test_register_records_dec49`: the version line, section 1 and section 5 give the ranges to DEC-51. The DEC-49 superseded range stays | pytest |
| AC1, AC2, AC3 | Read section 5.30: 21 parts and the deferral table with four fields for each row. Also the work table, with the closed AT cases of each row and the P order proposal | Manual |
| AC4 | Read DEC-45.8 and ADR-0009, decision 12 and "Lost notifications": both values and the old text in "Superseded by DEC-50.12" notes | Manual |
| AC7 | `grep -c "Answer (2026-12-20, DEC-50" docs/reviews/increment-2-acceptance.md` gives 15 | Script |
| AC8 | Read the "Results" section of the manual script and the counts in section 3.3 of the review record: 326 Pass, 2 Manual pending, 2 Deferred | Manual |
| AC9 | ID-loss script: every `REQ-nn`, `AT-nn`, `DEC-nn` and `OI-nn` ID of `origin/main` in the changed files still exists | Script |
| AC9 | CRLF script: the changed CRLF files have no bare LF | Script |
| All | `make lint`, `make test`, `make changelog-check` and `validate_pr.py` with a fake event (`base.sha` = `origin/main`, `head.sha` = `HEAD`) | Script |

## Adversarial cases

1. "DEC-50 is reserved for packet 061." appears in 07 only inside a quoted superseded note or in a history row with "was reserved".
2. No `PM-nnn` reference appears in a line that this packet adds.
3. The run record `docs/reviews/increment-2-catalogue-run.md` and the catalogue do not change, so the state on `9f15750` stays as packet 060 recorded it.
4. `docs/reviews/live-acceptance-measurement.md`, section 8, stays empty. `tests/test_live_measurement_record.py::test_manual_items_not_run` still passes.

## Results

Refer to the PR draft, "Checks".
