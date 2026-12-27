# Search keeps no old page during a reload

**Spec file:** `docs/specs/139-search-reload-refs.md`  
**Spec slug:** search-reload-refs  
**Status:** Done  
**Owner:** Hermes (for David Tidey)  
**Date:** 2026-12-27

## Problem statement
- Packet 138 surveyed the refs of `web/src/` that hold a query answer. It found that `reload` in `web/src/useSearch.ts` sets `result` to null but keeps the refs `shown`, `moreFor` and `shownSession`.
- These refs keep the old search page until the new answer arrives. After an access change, the old page stays held during the reload. A Load more in that time sends the cursor of the old page.
- David Tidey decided on 2026-12-27 that search follows the same rule as the board: no answer stays held once a reload starts.
- Goal: `reload` drops the refs of the shown page at the moment it starts.
- Affected area: one hook in `web/src/`, its tests, and two sentences of the Increment 3 catalogue.
- Expected outcome: during a reload, the hook holds no page of an earlier answer. The page after the reload answer does not change.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| FND-01 | C | 01-work-management | The search results page keeps its behaviour. Its reload drops the old page at once |
| AC-29 | C | 03-access-control, section 2.9, rule 9 | Search applies the rule of the board: the purge applies to everything that the application still holds. No old page stays held during a reload |
| DEC-29.5 | C | 07-decision-register | The IDs that `Board.tsx` keeps after a purge hold no names. They stay, as the decision log records |
| TEST-01 | C | 06-delivery-and-acceptance, section 4 | The catalogue records that packet 138 closed the `seenResult` follow-up |

The packet adds no requirement ID and removes none.

## Scope
In scope:
- `web/src/useSearch.ts`: `reload` sets `shown`, `moreFor` and `shownSession` to null when it starts, together with `setResult(null)`.
- `web/src/Search.test.tsx`: two hook tests of the reload.
- `docs/acceptance/increment-3-catalogue.md`: one sentence in section 9.3 and one sentence in section 11.
- The spec, test plan, PR draft, changelog fragment and log file of this packet.

Out of scope / non-goals:
- Any API, migration, dependency, requirement, register, ADR or DEC change.
- `Board.tsx`, `useMyTasks.ts`, `useInbox.ts` and the other hooks of the packet 138 survey.
- Search results ranking, paging or screens.
- Any other catalogue cell or section.

## Assumptions
- The page calls `reload` on mount and from Try again. A later caller, for example an access change, gets the same rule.
- A Load more answer applies only while its page is still shown (spec 037, request rule). The fix keeps this rule. A cleared `shown` ref makes the check refuse the late answer.
- `show` sets all three refs again from each reload answer. So the page after the answer does not change.

## Proposed behavior / API
### Public interface
- No interface change. `useSearch(term, onSignedOut)` keeps its signature and its return value.

### Inputs / outputs
- `reload` start: `shown`, `moreFor` and `shownSession` are null. `result` is null.
- `loadMore` during a reload: it finds no shown page and sends no request.
- A Load more answer that arrives after the reload started: no change.
- The reload answer: as before.
- Error handling: no change.

### Examples
```ts
const load = ++loads.current;
shown.current = null;
moreFor.current = null;
shownSession.current = null;
setResult(null);
```

## Acceptance criteria
- AC1: When `reload` starts, `useSearch` clears `shown`, `moreFor` and `shownSession` in the same step as `setResult(null)`. A Load more after the reload started sends no request, and the hook shows no result.
- AC2: A Load more answer that arrives after a reload started changes nothing. The reload answer alone fills the page, and no item of the old page comes back. `loadingMore` is false after the reload answer.
- AC3: The search page after each answer does not change. Every existing test of `web/src/Search.test.tsx` passes with no weaker assertion.
- AC4: Sections 9.3 and 11 of `docs/acceptance/increment-3-catalogue.md` say that packet 138 clears `seenResult` and that the AT-107.17 test is a normal assertion. No other catalogue change.
- AC5: The decision log records that the `offered` set and the `verdicts` map of `Board.tsx` are not unreadable data under AC-29. The packet does not change `Board.tsx`.
- AC6: The packet changes no file under `api/`, `docs/requirements/`, `docs/reviews/`, `docs/adr/`, `e2e/` or `.github/`. In `web/`, it changes only `useSearch.ts` and `Search.test.tsx`.

## Security considerations
- Auth/authz impact: none on the server. The client applies the C rule AC-29 rule 9 to the search page memory during a reload.
- Input handling or injection risk: none.
- Secrets or credential handling: none.
- Data exposure or privacy impact: positive. During a reload, the search hook no longer holds the old page. A Load more can no longer ask for the next page of an old answer.
- File system access impact: none.
- Network or external service impact: possibly fewer requests. A Load more during a reload sends nothing.
- Dependency or supply-chain impact: none.
- Security notes for reviewers/testers: check that `show` still sets the refs from each answer. Check that a late Load more answer still changes nothing.

## Edge cases
- A Load more is in flight when the reload starts. Its answer finds no shown page, so it changes nothing. `loadingMore` stays true until the reload answer, which sets it to false. The page shows "Searching." in that time, so it shows no Load more button.
- A reload starts while an earlier reload waits. The newest load wins, as before.
- The page closes during a reload. The answer changes nothing, as before.

## Test guidance
- AC1 -> `web/src/Search.test.tsx` "a reload drops the shown page at once, so Load more sends nothing". It fails on main and passes with the fix.
- AC2 -> `web/src/Search.test.tsx` "a late Load more answer from before a reload changes nothing".
- AC3 -> the other tests of `web/src/Search.test.tsx`, unchanged.
- AC4 -> `git diff` of the catalogue.
- AC5 -> the decision log of this spec, and `git diff --stat origin/main`.
- AC6 -> `git diff --stat origin/main`.

## Decision log
- 2026-12-27: search follows the same rule as the board. No answer stays held once a reload starts. Decided by David Tidey, 2026-12-27.
- 2026-12-27: the IDs that `Board.tsx` keeps after the purge, the `offered` set and the `verdicts` map, are not unreadable data under AC-29. They hold no names (DEC-29.5). They stay unchanged. Decided by David Tidey, 2026-12-27.
- 2026-12-27: `reload` clears the refs itself, in the same step as `setResult(null)`. No new state and no new callback.
- 2026-12-27: `loadingMore` keeps its value until the reload answer. The brief names the three refs only. The page shows no Load more button while the result is null.
