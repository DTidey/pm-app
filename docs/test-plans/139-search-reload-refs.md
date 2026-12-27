# Test plan: search keeps no old page during a reload

**Spec:** `docs/specs/139-search-reload-refs.md`  
**Date:** 2026-12-27

## Scope

This packet changes one hook and adds two Vitest tests. It changes two catalogue sentences. It records no acceptance result.

## Mapping to the acceptance tests of 06

No AT case of 06 names the search reload. The tests guard FND-01 and the client rule AC-29 rule 9 on the search page. The catalogue change records the result of packet 138 for AT-107.17. It adds no test.

## Tests

| AC | Test | Kind |
|---|---|---|
| AC1 | `web/src/Search.test.tsx` "a reload drops the shown page at once, so Load more sends nothing". A page with a next cursor loads. A reload starts and waits. A Load more then sends no request, and the hook result stays null. The reload answer alone fills the page | Vitest |
| AC2 | `web/src/Search.test.tsx` "a late Load more answer from before a reload changes nothing". A Load more waits. A reload starts. The Load more answer arrives and changes nothing. A second Load more sends nothing. The reload answer fills the page with its own item only, and `loadingMore` is false | Vitest |
| AC3 | The other 20 tests of `web/src/Search.test.tsx`, unchanged | Vitest |
| AC4 | `git diff origin/main -- docs/acceptance/increment-3-catalogue.md` shows two changed lines, in sections 9.3 and 11 | Script |
| AC5 | Read the decision log of the spec. `git diff --stat origin/main` names no `Board.tsx` | Manual, script |
| AC6 | `git diff --stat origin/main` names only the packet files, the catalogue and the two web files | Script |
| All | `make lint`, `make test`, `make security`, `make changelog-check`, `make e2e-dev` and `validate_pr.py` with a fake event (`base.sha` = `origin/main`, `head.sha` = `HEAD`) | Script |

## Adversarial cases

These cases go beyond the edge cases of the spec.

1. A Load more during a reload, with a next cursor on the old page: the hook does not send the old cursor (AC1 test). This case fails on main.
2. A Load more answer from before the reload arrives while the reload waits. The result stays null. No old item comes back after the reload answer (AC2 test).
3. A second Load more after the late answer: it sends nothing, because no page is shown (AC2 test).
4. The reload answer has no next cursor: `loadingMore` returns to false, so the in-flight Load more leaves no stale state (AC2 test).

## Red and green runs

- On main (`7967691`), with only the test change: the AC1 test fails. The Load more during the reload sends the old cursor `next-1`, one request instead of none. The AC2 test passes, because the existing rule already drops the late answer. The other 20 tests pass.
- With the fix: all 22 tests of the file pass.
