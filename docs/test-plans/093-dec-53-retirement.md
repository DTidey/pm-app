# Test plan: record DEC-53, team retirement and tasks of a closed project

**Spec:** `docs/specs/093-dec-53-retirement.md`  
**Date:** 2026-12-23

## Scope

This packet changes documents only, and two doc tests that pin the DEC ranges. The checks are the repository doc tests, the PR validator, the changelog check and three scripts.

## Mapping to the acceptance tests of 06

This packet runs no acceptance test. AT-24 (team retirement) does not change. The packet 089 tests cover the rule in code.

## Checks

| AC | Check | Kind |
|---|---|---|
| AC1, AC2 | `tests/test_absolute_expiry_docs.py::test_register_records_dec49` and `tests/test_demo_public_origin_docs.py::test_register_records_dec51`: the ranges run to DEC-53 | pytest |
| AC1 | Read section 5.32. Compare the four conditions of DEC-53.1 with `blocks_retirement()` in `api/src/pm/modules/teams/service.py` | Manual |
| AC2 | `grep -c "DEC-53" docs/requirements/07-decision-register.md`. Read the version line, section 1, section 5, the ledger and section 10 | Script, manual |
| AC3 | `grep -c "Superseded by DEC-53.1" docs/requirements/01-work-management.md` gives 2. Read section 5.1 and BK-02 | Script, manual |
| AC4 | Read the DEC-41.1 and DEC-43 rows of 07 | Manual |
| AC5 | `git diff origin/main -- docs/specs/065-increment-3-design.md` shows one added line only | Script |
| AC6 | ID-loss script: every `REQ`, `AT-nn`, `DEC-nn` and `OI-nn` ID of `origin/main` in the changed files still exists | Script |
| AC6 | CRLF script: the changed CRLF files have no bare LF. `git diff origin/main -- docs/requirements/00-overview.md` is empty | Script |
| All | `make lint`, `make test`, `make changelog-check` and `validate_pr.py` with a fake event (`base.sha` = `origin/main`, `head.sha` = `HEAD`) | Script |

## Adversarial cases

1. No added sentence allows the team change of a task of a Closed or archived project. LIF-03 keeps its refusal.
2. No added sentence lets a Done or archived task block the retirement.
3. The glossary term "Outstanding task" in 00-overview keeps its text and markers.
4. An operational task still blocks the retirement in every changed text.

## Results

Refer to the PR draft, "Checks".
