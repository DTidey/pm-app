# Test plan: record DEC-62, the Increment 4 design answers

**Spec:** `docs/specs/148-dec-62-i4-design.md`  
**Date:** 2026-12-29

## Scope

This packet changes documents only, and two doc tests that pin the DEC ranges. The PR validator `validate_pr.py` requires this test plan.

## Mapping to the acceptance tests of 06

This packet runs no acceptance test. It changes the basis of AT-19 from P to C and of AT-93 from C / P to C. It marks the ownership transfer part of AT-39 as C. The text of these tests does not change.

## Checks

| AC | Check | Kind |
|---|---|---|
| AC1, AC5 | `tests/test_absolute_expiry_docs.py::test_register_records_dec49` and `tests/test_demo_public_origin_docs.py::test_register_records_dec51`: the ranges run to DEC-62 | pytest |
| AC1, AC2 | Read section 5.41. Each part gives the question, the answer A in the option words of spec 147 and the source | Manual |
| AC3 | `git diff origin/main` of 01, 03 and 06: the text of AT-19, AT-39 and AT-93 keeps every word | Script |
| AC4 | Each follow-up of spec 147 has a matching change. No added text says "built" | Manual and `grep` |
| AC5 | `grep` 00, 03, 06 and 07 for the current DEC ranges | Script |
| AC6 | ID-loss script: every requirement, `AT-nn`, `DEC-nn` and `OI-nn` ID of `origin/main` in the changed files still exists | Script |
| AC6 | `git -c core.whitespace=cr-at-eol diff --check`, and a check that the changed CRLF files have no bare LF | Script |
| All | `make lint`, `make test`, `make changelog-check` and `validate_pr.py` with a fake event (`base.sha` = `origin/main`, `head.sha` = `HEAD`) | Script |

## Adversarial cases

1. No record marks a "Under B only" follow-up as decided.
2. No record changes the text of a C rule.
3. No record makes the task title limit or the project and task description limits C.
4. No record names an action, column or value that spec 147 does not give.

## Results

Refer to the PR draft, "Checks".
