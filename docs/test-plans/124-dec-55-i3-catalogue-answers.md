# Test plan: record DEC-55, Increment 3 catalogue answers and the CF-10 wait

**Spec:** `docs/specs/124-dec-55-i3-catalogue-answers.md`  
**Date:** 2026-12-25

## Scope

This packet changes documents only, and two doc tests that pin the DEC ranges. The checks are the repository doc tests, the PR validator, the changelog check and three scripts.

## Mapping to the acceptance tests of 06

This packet runs no acceptance test. It revises the index entries of AT-31, AT-57, AT-58, AT-59, AT-60, AT-70, AT-71, AT-97, AT-99 and AT-123. It adds the parent tests AT-140 to AT-145. It records answers for AT-84, AT-106, AT-107 and AT-130. A later catalogue round derives the child cases of AT-140 to AT-145.

## Checks

| AC | Check | Kind |
|---|---|---|
| AC1, AC7 | `tests/test_absolute_expiry_docs.py::test_register_records_dec49` and `tests/test_demo_public_origin_docs.py::test_register_records_dec51`: the ranges run to DEC-55 | pytest |
| AC1 | Read section 5.34. Each part gives the option words of section 9.1 of the acceptance record | Manual |
| AC2 | Compare each revised index entry with the rows of catalogue section 10 | Manual |
| AC3 | Each bullet of AT-140 to AT-145 cites the Increment 3 row or a DEC. Compare it with that text | Manual |
| AC4 | Read the R-014 row of DEC-45.15 | Manual |
| AC5 | Compare the DEC-55.8 numbers with test plans 112 and 114, "CF-10 job", and the screen state with spec 117, AC2 | Manual |
| AC6 | `git diff origin/main -- docs/reviews/increment-3-acceptance.md` shows added lines and one changed table cell. No state value changes | Script |
| AC8 | ID-loss script: every `AT-nn`, `DEC-nn` and `OI-nn` ID of `origin/main` in the changed files still exists | Script |
| AC8 | CRLF script: 04, 06 and 07 have no bare LF. `git diff origin/main` shows no change to 00-overview, 03 or the catalogue | Script |
| All | `make lint`, `make test`, `make changelog-check` and `validate_pr.py` with a fake event (`base.sha` = `origin/main`, `head.sha` = `HEAD`) | Script |

## Adversarial cases

1. No index entry names a part that catalogue section 10 does not list.
2. No parent bullet states a rule that its cited source does not state. For example, AT-140 does not state the omission of the actor.
3. No added sentence changes a case state of the acceptance record.
4. No added sentence extends the CF-10 deviation to an edit outside a CF-10 job.
5. No added sentence gives the measurement packet of DEC-55.6 a number.

## Results

Refer to the PR draft, "Checks".
