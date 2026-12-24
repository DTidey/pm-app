# Test plan: record DEC-54, Increment 2 close-out deferrals

**Spec:** `docs/specs/106-dec-54-i2-close-out.md`  
**Date:** 2026-12-24

## Scope

This packet changes documents only, and two doc tests that pin the DEC ranges. The checks are the repository doc tests, the PR validator, the changelog check and three scripts.

## Mapping to the acceptance tests of 06

This packet runs no acceptance test. It records a deferral of AT-137.12 (AT-137) and a reading of AT-18.4 (AT-18). `api/tests/test_project_link_api.py::test_text_and_link_in_one_update` stays the evidence of AT-18.4.

## Checks

| AC | Check | Kind |
|---|---|---|
| AC1, AC4 | `tests/test_absolute_expiry_docs.py::test_register_records_dec49` and `tests/test_demo_public_origin_docs.py::test_register_records_dec51`: the ranges run to DEC-54 | pytest |
| AC1, AC2, AC3 | Read section 5.33. Compare DEC-54.2 with `update_task()` in `api/src/pm/modules/tasks/edit.py` and with the test | Manual |
| AC2 | The "Deferrals (DEC-54)" table has one row with an owner, reason, impact and replacement gate | Manual |
| AC4 | `grep -c "DEC-54" docs/requirements/07-decision-register.md`. Read the version line, section 1, section 5, the ledger and section 10 | Script, manual |
| AC5 | `git diff origin/main -- docs/reviews/increment-2-acceptance.md` shows three added lines and no removed line | Script |
| AC6 | ID-loss script: every `AT-nn`, `DEC-nn` and `OI-nn` ID of `origin/main` in the changed files still exists | Script |
| AC6 | CRLF script: 07 has no bare LF. `git diff origin/main` shows no change to 00-overview, 03, 06 or the catalogue | Script |
| All | `make lint`, `make test`, `make changelog-check` and `validate_pr.py` with a fake event (`base.sha` = `origin/main`, `head.sha` = `HEAD`) | Script |

## Adversarial cases

1. No added sentence lets a text change commit without the link check.
2. No added sentence counts the deferral of AT-137.12 as a pass or as acceptance.
3. No added sentence changes a case state in the acceptance record table of section 10.2.
4. No added sentence moves AT-137.12 out of Increment 2, because option B of item 4 is not selected.

## Results

Refer to the PR draft, "Checks".
