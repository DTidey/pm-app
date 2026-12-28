# Test plan: record DEC-60, Increment 3 acceptance

**Spec:** `docs/specs/142-dec-60-i3-acceptance.md`  
**Date:** 2026-12-28

## Scope

This packet changes documents only, and two doc tests that pin the DEC ranges. The PR validator `validate_pr.py` requires this test plan. The checks are the repository doc tests, the PR validator, the changelog check and three scripts.

## Mapping to the acceptance tests of 06

This packet runs no acceptance test. It records the `E2E` evidence of 61 Playwright cases, the AT-130 evidence of AT-130.11 and AT-130.13 and the acceptance of Increment 3.

## Checks

| AC | Check | Kind |
|---|---|---|
| AC1, AC8 | `tests/test_absolute_expiry_docs.py::test_register_records_dec49` and `tests/test_demo_public_origin_docs.py::test_register_records_dec51`: the ranges run to DEC-60 | pytest |
| AC1 | Read section 5.39. Each part gives the answer of 2026-12-28 in the words of David Tidey | Manual |
| AC2 | Compare DEC-60.1 with the answer: both attempts, the two failed tests, runs 51977785300 and 51965119581, and the follow-up | Manual |
| AC2 | `grep` the catalogue and the run record for the two failed spec files. No match | Script |
| AC3 | Compare the values of DEC-60.2 with section 11.6 of the acceptance record and section 10.7 of the run record | Manual |
| AC4 | `git diff origin/main -- docs/reviews/increment-3-catalogue-run.md` removes no text. It only adds rows, notes and answer lines | Script |
| AC5 | Count script: read sections 9, 10.8 and 10.9 of the run record. Apply DEC-60.1 and DEC-60.2. Compare with section 12.3 | Script |
| AC5 | `git diff origin/main -- docs/reviews/increment-3-acceptance.md` changes no line of sections 10 and 11 apart from the closed marks of section 11.7 | Script |
| AC6 | `git diff origin/main -- docs/acceptance/increment-3-catalogue.md` changes only the status line | Script |
| AC7 | `git diff origin/main -- docs/requirements/06-delivery-and-acceptance.md` changes only section 1, the Increment 3 row of section 2.3 and section 6.2 | Script |
| AC9 | ID-loss script: every `AT-nn`, `DEC-nn` and `OI-nn` ID of `origin/main` in the changed files still exists | Script |
| AC9 | `git -c core.whitespace=cr-at-eol diff --check`, and a check that 06 and 07 have no bare LF | Script |
| All | `make lint`, `make test`, `make changelog-check` and `validate_pr.py` with a fake event (`base.sha` = `origin/main`, `head.sha` = `HEAD`) | Script |

## Adversarial cases

1. No record calls the two failed tests of attempt 1 a defect of a case. No Increment 3 case cites them.
2. No record calls run `5f11366f10ce` a quiet-host run.
3. No record states that a case is Deferred.
4. No record states a verdict for the parts of Increments 4 to 7.
5. The run results of sections 10 and 11 of the acceptance record do not change.

## Results

Refer to the PR draft, "Checks".
