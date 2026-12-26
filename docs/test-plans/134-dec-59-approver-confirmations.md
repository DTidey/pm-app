# Test plan: record DEC-59, approver confirmations

**Spec:** `docs/specs/134-dec-59-approver-confirmations.md`  
**Date:** 2026-12-26

## Scope

This packet changes documents only, and two doc tests that pin the DEC ranges. The checks are the repository doc tests, the PR validator, the changelog check and three scripts.

## Mapping to the acceptance tests of 06

This packet runs no acceptance test. It adds one bullet to AT-141. It names the browsers of the AT-136.11 deferral and confirms the open deferrals at Increment 2 acceptance.

## Checks

| AC | Check | Kind |
|---|---|---|
| AC1, AC6 | `tests/test_absolute_expiry_docs.py::test_register_records_dec49` and `tests/test_demo_public_origin_docs.py::test_register_records_dec51`: the ranges run to DEC-59 | pytest |
| AC1 | Read section 5.38. Each part gives the item of its PR draft and the confirmation | Manual |
| AC2 | Compare the browser list with 04, section 6.2. Check that the owner, reason, impact and replacement gate cells of the DEC-57 deferral do not change | Manual |
| AC3 | Compare the five deferrals with `docs/reviews/increment-2-acceptance.md`, sections 12.2 and 12.3 | Manual |
| AC4 | Compare the new AT-141 bullet with DEC-58.1, BK-01 and `test_bk02_last_of_hundred_hidden` | Manual |
| AC5 | Read the 01 section 6.3 paragraph. The P sentence keeps its marker. The C note names only bulk change and bulk preview errors | Manual |
| AC7 | ID-loss script: every `AT-nn`, `DEC-nn` and `OI-nn` ID of `origin/main` in the changed files still exists | Script |
| AC7 | CRLF script: 01, 06 and 07 have no bare LF. `git diff origin/main --stat -- docs/acceptance docs/reviews` is empty | Script |
| All | `make lint`, `make test`, `make changelog-check` and `validate_pr.py` with a fake event (`base.sha` = `origin/main`, `head.sha` = `HEAD`) | Script |

## Adversarial cases

1. No new text states a detail that its cited source does not state. For example, DEC-59.3 does not state that a catalogue case follows.
2. The new AT-141 bullet does not let a preview answer tell a hidden task from a missing task.
3. The P sentence of 01, section 6.3, keeps its marker for all other records. No requirement marker changes.
4. The owner, reason, impact and replacement gate of the DEC-57 deferral do not change.
5. DEC-59.2 does not close or change DEC-50.17 or the DEC-37.13 deferrals.

## Results

Refer to the PR draft, "Checks".
