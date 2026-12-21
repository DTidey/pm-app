# Test plan: apply the Increment 2 catalogue answers

**Spec:** `docs/specs/074-i2-catalogue-answers.md`  
**Date:** 2026-12-21

## Scope

This packet changes documents only. The checks are the repository doc tests, the PR validator, the changelog check and four scripts.

## Mapping to the acceptance tests of 06

This packet runs no acceptance test. It changes the planned increment of the 03 tests, AT-95 and AT-130 in the 06 index. It also changes the AT-111 P sentence.

## Checks

| AC | Check | Kind |
|---|---|---|
| AC1 | Index script: every 03 test from AT-14 to AT-111 has one index row with location "03-access-control" and a planned increment that is not "—" | Script |
| AC2 | Index script: the 23 parents of the catalogue, section 9.2, have an entry that starts with "2" | Script |
| AC3 | Read the AT-95 and AT-130 rows and the two "Index revised" notes | Manual |
| AC4, AC5 | `grep -c "Superseded by DEC-50.5" docs/requirements/03-access-control.md` gives 2 (the note and the change row). Read the C note in 06 | Script, manual |
| AC6 | Read the last row of 06, section 6.2, and of 03, section 7.6. `git diff origin/main -- docs/requirements/07-decision-register.md` is empty | Script, manual |
| AC7 | ID-loss script: every `REQ`, `AT-nn`, `DEC-nn` and `OI-nn` ID of `origin/main` in the changed files still exists | Script |
| AC7 | CRLF script: the changed CRLF files have no bare LF | Script |
| All | `make lint`, `make test`, `make changelog-check` and `validate_pr.py` with a fake event (`base.sha` = `origin/main`, `head.sha` = `HEAD`) | Script |

## Adversarial cases

1. No access parent of the catalogue, section 9.2, gets a first increment other than 2.
2. The text of AT-95 and AT-130 in sections 5.13 and 5.14 does not change.
3. The AT-111 sentence keeps its P marker. DEC-50 changes no P part to C.
4. No added line holds a `PM-nnn` reference.

## Results

Refer to the PR draft, "Checks".
