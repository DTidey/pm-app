# Test plan: record DEC-56, rules for AT-140 to AT-145

**Spec:** `docs/specs/129-dec-56-i3-new-parent-rules.md`  
**Date:** 2026-12-26

## Scope

This packet changes documents only, and two doc tests that pin the DEC ranges. The checks are the repository doc tests, the PR validator, the changelog check and three scripts.

## Mapping to the acceptance tests of 06

This packet runs no acceptance test. It adds bullets to AT-140, AT-141, AT-143 and AT-144. A later catalogue round derives their new child cases.

## Checks

| AC | Check | Kind |
|---|---|---|
| AC1, AC8 | `tests/test_absolute_expiry_docs.py::test_register_records_dec49` and `tests/test_demo_public_origin_docs.py::test_register_records_dec51`: the ranges run to DEC-56 | pytest |
| AC1 | Read section 5.35. Each part gives the option words of spec 127, "Questions for David" | Manual |
| AC2 | Compare the new AT-140 bullet with NT-01 | Manual |
| AC3 | Compare the new AT-141 bullets with BK-01, BK-02, AC-02, AC-08, AC-15, AC-17 and AC-19. Each role bullet quotes its source | Manual |
| AC4, AC5 | Compare the new AT-143 bullets with DEC-52.9 and ON-02. Read the ON-02 marker and its "Superseded by DEC-56.4" note | Manual |
| AC6 | Compare the new AT-144 bullet with `web/src/BoardPosition.test.tsx`, "KX-07 usable position: an anchor that left the board gives the stored offset" | Manual |
| AC7 | `git diff origin/main -- docs/acceptance/increment-3-catalogue.md` changes only items 33 to 37 of section 13 | Script |
| AC9 | ID-loss script: every `AT-nn`, `DEC-nn` and `OI-nn` ID of `origin/main` in the changed files still exists | Script |
| AC9 | CRLF script: 01, 06 and 07 have no bare LF. In 06, `git diff origin/main` removes only the section 1 line and the heading lines of AT-140, AT-141, AT-143 and AT-144 | Script |
| All | `make lint`, `make test`, `make changelog-check` and `validate_pr.py` with a fake event (`base.sha` = `origin/main`, `head.sha` = `HEAD`) | Script |

## Adversarial cases

1. No new bullet states a rule that its cited source does not state. For example, AT-144 does not state the loaded counts when the anchor has left the board.
2. No new AT-141 bullet gives a Portfolio viewer a bulk action, or gives a Contributor a team change that AC-17 refuses.
3. No new AT-143 bullet lets a role other than an administrator read the inactive-owner list.
4. The P sentence of ON-02 on the other historical references stays P. The P archive scope of ON-03 stays P.
5. No catalogue case row changes, and no case marker changes.

## Results

Refer to the PR draft, "Checks".
