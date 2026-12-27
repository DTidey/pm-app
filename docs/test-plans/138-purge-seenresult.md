# Test plan: clear the board result on purge

**Spec:** `docs/specs/138-purge-seenresult.md`  
**Date:** 2026-12-27

## Scope

This packet changes one hook, adds one Vitest file and turns one expected-fail Vitest test into a normal test. It changes two catalogue cells. It records no acceptance result.

## Mapping to the acceptance tests of 06

| AT case | Test | Kind | Result |
|---|---|---|---|
| AT-107.17 (03, AT-107) | `web/src/TeamBoardLiveGapTabs.test.tsx` "AT-107.17: a direct read finds no R card or value in the views, the stored query data or the browser storage and caches of either tab" (packet 137, unchanged) | Vitest | Pass |
| AT-107.17 (03, AT-107), directly after the control | `web/src/TeamBoardLiveGapTabs.test.tsx` "AT-107.17: the stored query data of both tabs hold no R value at once" | Vitest, now a normal `test` | Fails on main, passes with the fix |
| AT-107.17 (03, AT-107), the hook alone | `web/src/boardFieldUpkeep.test.tsx` "AC1: the purge drops the held board answer and field list at once" | Vitest | Fails on main, passes with the fix |

## Tests

| AC | Test | Kind |
|---|---|---|
| AC1 | `boardFieldUpkeep.test.tsx` "AC1". A control finds the board answer title and the field label in the hook states. After the purge render, the read finds neither | Vitest |
| AC1, AC2 | `TeamBoardLiveGapTabs.test.tsx` "AT-107.17: the stored query data of both tabs hold no R value at once". The assertion is the same as in packet 137 | Vitest |
| AC3 | `boardFieldUpkeep.test.tsx` "AC2". After the purge, a reload answer with a field notice removes the filter once. A second render with the same answer applies nothing | Vitest |
| AC3 | The existing board tests of `web/src/` in `npm --prefix web test` | Vitest |
| AC4 | `git diff origin/main -- docs/acceptance/increment-3-catalogue.md` shows two changed lines: the AT-107.17 row and open item 42 | Script |
| AC5 | Read "Items for the approver" in the PR draft against the code | Manual |
| AC6 | `git diff --stat origin/main` names only the packet files, the catalogue and the three web files | Script |
| All | `make lint`, `make test`, `make security`, `make changelog-check`, `make e2e-dev` and `validate_pr.py` with a fake event (`base.sha` = `origin/main`, `head.sha` = `HEAD`) | Script |

## Adversarial cases

These cases go beyond the edge cases of the spec. Each one guards behaviour that the fix must not change. They pass on main and with the fix.

1. "a purge of the fields alone does not examine the kept answer again": the field list goes to null and back while the board answer object stays. The notice of that answer applies once only.
2. "an invalid reference answer after the purge waits for the reloaded fields": an unknown reference answer arrives while the field list is null. Nothing applies. When the fields load, the stale option leaves once, with its notice.
3. "a reloaded field list without the filtered field removes the filter": after the purge, the new field list has no field for the filter. The filter leaves with its notice.
4. "a purge before the first answer applies nothing": both inputs stay null. The read finds no value, and nothing applies.

## Red and green runs

- On main (`ba414d7`), with only the test change: the AT-107.17 "at once" test fails. The read finds the five R values of the board answer in each tab, ten in total. `boardFieldUpkeep.test.tsx` "AC1" also fails. The other five hook tests pass.
- With the fix: all tests of both files pass.
