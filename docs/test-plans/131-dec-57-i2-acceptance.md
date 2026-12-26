# Test plan: record DEC-57, Increment 2 acceptance

**Spec:** `docs/specs/131-dec-57-i2-acceptance.md`  
**Date:** 2026-12-26

## Scope

This packet changes documents only, and two doc tests that pin the DEC ranges. The checks are the repository doc tests, the PR validator, the changelog check and three scripts.

## Mapping to the acceptance tests of 06

This packet runs no acceptance test. It records the manual session of AT-31.7 and AT-136.9, the deferral of the Firefox and Safari part of AT-136.11 and the acceptance of Increment 2.

## Checks

| AC | Check | Kind |
|---|---|---|
| AC1, AC9 | `tests/test_absolute_expiry_docs.py::test_register_records_dec49` and `tests/test_demo_public_origin_docs.py::test_register_records_dec51`: the ranges run to DEC-57 | pytest |
| AC1 | Read section 5.36. Each part gives the answer of 2026-12-26 in the option words of section 11.4. The deferral row has owner, reason, impact and replacement gate | Manual |
| AC2 | Run `git merge-base --is-ancestor a0fbc40 9a86c0d` and `git log --oneline a0fbc40..9a86c0d`. Compare with "Facts checked for DEC-57" | Script |
| AC3 | Read the derived content of section 5.35. `git diff` adds only the two notes there | Manual |
| AC4 | Compare the M4, M7 and M8 results with the session data of DEC-57.1 | Manual |
| AC7 | `tests/test_live_measurement_record.py::test_manual_items_not_run` passes, and `git diff origin/main -- docs/reviews/live-acceptance-measurement.md` is empty | pytest, Script |
| AC5 | `git diff origin/main -- docs/reviews/increment-2-catalogue-run.md` adds text only to the rows of AT-31.7, AT-136.9 and AT-136.11 | Script |
| AC6 | Count script: count the state column of section 9 of the run record. Apply DEC-57.1 and DEC-57.2. Compare with section 12.3 | Script |
| AC6 | `git diff origin/main -- docs/reviews/increment-2-acceptance.md` changes no line of sections 10 and 11 | Script |
| AC8 | `git diff origin/main -- docs/requirements/06-delivery-and-acceptance.md` changes only section 1, adds the note in section 2.1 and adds a row in section 6.2 | Script |
| AC10 | ID-loss script: every `AT-nn`, `DEC-nn` and `OI-nn` ID of `origin/main` in the changed files still exists | Script |
| AC10 | `git -c core.whitespace=cr-at-eol diff --check`, and a check that 06 and 07 have no bare LF | Script |
| All | `make lint`, `make test`, `make changelog-check` and `validate_pr.py` with a fake event (`base.sha` = `origin/main`, `head.sha` = `HEAD`) | Script |

## Adversarial cases

1. No record states a screen reader version or a browser version. The answer of David does not give them.
2. No record calls AT-136.11 Pass. The Chromium part is measured, and the case is Deferred.
3. No record states that the acceptance closes a deferral. Each replacement gate stays open (DEC-37.2).
4. The run results of sections 10 and 11 of the acceptance record do not change.
5. The rule text of DEC-56.2 and DEC-56.4 does not change.

## Results

Refer to the PR draft, "Checks".
