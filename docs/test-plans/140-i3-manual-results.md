# Test plan: record the Increment 3 manual session results

**Spec:** `docs/specs/140-i3-manual-results.md`  
**Date:** 2026-12-28

## Scope

This packet changes two review documents. It changes no code and no test.

## Mapping to the acceptance tests of 06

The packet records the manual child cases AT-31.10, AT-31.11, AT-31.12, AT-31.13 and AT-31.17 of AT-31. It adds no automated test.

## Tests

| AC | Test | Kind |
|---|---|---|
| AC1 | Read the session script. Each step Result cell is Pass. Each notes cell says "Run by David Tidey, 2026-12-28. No notes." The session fields match the report of David. The S5 notes say that David reported no announcement that moved the focus or interrupted the input, and gave no speech text. No result cell is empty | Manual |
| AC2 | Read the five AT-31 rows of section 9 of the run record. Each is Pass, cites its session, the date and `733ab54`, and keeps its Partial text | Manual |
| AC3 | A recount script reads each `\| AT-nn.m \|` row of section 9. It counts the states per parent, per catalogue section and in total, and compares them with tables 4.1, 4.2 and 4.3. Before: Pass 448, Manual pending 5, Gap 95, total 548. After: Pass 453, Manual pending 0, Gap 95, total 548. No mismatch | Script |
| AC4 | Read section 4.1 and section 5.2 of the run record | Manual |
| AC5 | `git diff origin/main -- docs/acceptance/increment-3-catalogue.md` is empty | Script |
| AC6 | `git diff --stat origin/main` names only the packet files and the two review files | Script |
| All | `make lint`, `make test`, `make security`, `make changelog-check`, `make e2e-dev` and `validate_pr.py` with a fake event (`base.sha` = `origin/main`, `head.sha` = `HEAD`) | Script |

## Adversarial cases

These cases go beyond the edge cases of the spec.

1. A stale count: a search for "448" and "Manual pending" in the run record finds no old total. It finds no Manual pending case outside the state definitions.
2. An invented note: the session script holds no speech text, no fault note and no evidence that David did not give.
3. A changed case: `git diff origin/main` of the run record changes only the five AT-31 rows in section 9. No other case changes its state.
4. A mixed commit: section 4.1 and the AT-31 count line name both `c702e18` and `733ab54`. A reader does not take `733ab54` for the acceptance commit.
