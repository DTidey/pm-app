# Test plan: record DEC-52, the Increment 3 design answers

**Spec:** `docs/specs/068-dec-52-i3-design.md`  
**Date:** 2026-12-20

## Scope

This packet changes documents only, and two doc tests that pin the DEC ranges. The checks are the repository doc tests, the PR validator, the changelog check and three scripts.

## Mapping to the acceptance tests of 06

This packet runs no acceptance test. DEC-52.11 keeps the AT-56 named check. DEC-52.16 approves the acceptance mapping of spec 065 for the build packets.

## Checks

| AC | Check | Kind |
|---|---|---|
| AC1, AC6 | `tests/test_absolute_expiry_docs.py::test_register_records_dec49` and `tests/test_demo_public_origin_docs.py::test_register_records_dec51`: the ranges run to DEC-52 | pytest |
| AC1 | Read section 5.31: 16 parts, each with question, answer in option words and source. DEC-52.16 names the P parts | Manual |
| AC2 | `grep -c "Superseded by DEC-52.11" docs/requirements/01-work-management.md` gives 2 | Script |
| AC6 | Read 07 and 06. DEC-52 is in the 07 approval paragraph, the ledger, section 10 and the DEC range of 06. Every DEC index, range and version line of 07 names DEC-52. 00-overview keeps DEC-47 (PR item 7) | Manual |
| AC2 | Read KX-06 and CF-05. Check the closed "More fields" section, no required custom field, only fields that the creator can write and project fields after the project selection. Check quick creation with the KX-06 inputs alone. Check that CF-05 keeps "required when created" for projects and risks/issues | Manual |
| AC3, AC4, AC5 | Read the changed paragraphs. A search of the added lines for "as built" and "is built" finds no claim of built Increment 3 behaviour | Manual |
| AC7 | ID-loss script: every `REQ`, `AT-nn`, `DEC-nn` and `OI-nn` ID of `origin/main` in the changed files still exists | Script |
| AC7 | CRLF script: the changed CRLF files have no bare LF | Script |
| All | `make lint`, `make test`, `make changelog-check` and `validate_pr.py` with a fake event (`base.sha` = `origin/main`, `head.sha` = `HEAD`) | Script |

## Adversarial cases

1. No added line holds a `PM-nnn` reference.
2. DEC-52.11 does not remove the Project or Operational choice of KX-06 on a team board.
3. No added sentence marks a "New" design statement of spec 065 as C.
4. `docs/acceptance/` does not change.

## Results

Refer to the PR draft, "Checks".
