## Summary

Spec: `docs/specs/139-search-reload-refs.md`

Packet 138 found a gap in `reload` of `web/src/useSearch.ts`. It set `result` to null, but the refs `shown`, `moreFor` and `shownSession` kept the old page until the new answer. David Tidey decided on 2026-12-27 that search follows the rule of the board: no answer stays held once a reload starts. This packet clears the three refs when `reload` starts.

The page after each answer does not change. A Load more answer that arrives after a reload started still changes nothing.

Security review disposition: positive, no new risk. The client applies the C rule AC-29 rule 9 to the search page memory during a reload. The change sends no new request and changes no server code.

Acceptance criteria:

- [x] AC1: When `reload` starts, `useSearch` clears `shown`, `moreFor` and `shownSession` in the same step as `setResult(null)`. A Load more after the reload started sends no request, and the hook shows no result.
- [x] AC2: A Load more answer that arrives after a reload started changes nothing. The reload answer alone fills the page, and no item of the old page comes back. `loadingMore` is false after the reload answer.
- [x] AC3: The search page after each answer does not change. Every existing test of `web/src/Search.test.tsx` passes with no weaker assertion.
- [x] AC4: Sections 9.3 and 11 of `docs/acceptance/increment-3-catalogue.md` say that packet 138 clears `seenResult` and that the AT-107.17 test is a normal assertion. No other catalogue change.
- [x] AC5: The decision log records that the `offered` set and the `verdicts` map of `Board.tsx` are not unreadable data under AC-29. The packet does not change `Board.tsx`.
- [x] AC6: The packet changes no file under `api/`, `docs/requirements/`, `docs/reviews/`, `docs/adr/`, `e2e/` or `.github/`. In `web/`, it changes only `useSearch.ts` and `Search.test.tsx`.

## Changes

- `web/src/useSearch.ts`: `reload` sets `shown`, `moreFor` and `shownSession` to null before `setResult(null)`.
- `web/src/Search.test.tsx`: two hook tests with `renderHook`. One proves that a Load more during a reload sends nothing. One proves that a late Load more answer from before the reload changes nothing.
- `docs/acceptance/increment-3-catalogue.md`: one sentence in section 9.3 and one in section 11. Both now say that packet 138 clears `seenResult` and that the AT-107.17 test is a normal assertion.
- New: the spec, the test plan, this PR draft, `docs/changelog/unreleased/139-search-reload-refs.md` and `log/139-search-reload-refs.md`.

## Tests

- Red run on main (`7967691`) with only the test change: the AC1 test fails. The Load more during the reload sends the old cursor `next-1`, one request instead of none. The AC2 test passes, because the existing rule already drops the late answer. The other 20 tests pass.
- Green run with the fix: all 22 tests of `web/src/Search.test.tsx` pass.
- No existing assertion changed.

## Items for the approver

- `loadingMore` keeps its value until the reload answer, when `show` sets it to false. The brief names the three refs only. The page shows "Searching." and no Load more button while the result is null, so the value has no visible effect.
- The page calls `reload` on mount and from Try again only. Try again shows after a failure, when `shown` is already null. So the defect was reachable through the hook, not through the current page. The tests use `renderHook` for that reason.
- The `Board.tsx` decision (the `offered` set and the `verdicts` map stay) is in the spec decision log, as decided by David Tidey, 2026-12-27.

## Not in this PR (Follow-ups)

- None. The other hooks of the packet 138 survey stay out of scope.

## Checks

- `make lint`: pass.
- `make test`: pass. pytest 5474 passed. Vitest 81 files and 1584 tests passed. The web build and the no-eval check passed.
- `make security`: pass. Bandit, pip-audit and the npm audits found nothing.
- `make changelog-check`: pass, 75 fragment files.
- `flock /dev/shm/pm-e2e.lock make e2e-dev`: pass, 143 passed. The run cleaned up its stack.
- `validate_pr.py` with a fake event (`base.sha` = `origin/main`, `head.sha` = `HEAD`): "PR validation passed."
