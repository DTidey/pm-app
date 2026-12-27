# Increment 3: close the last catalogue gaps

**Spec file:** `docs/specs/137-i3-last-gaps.md`  
**Spec slug:** i3-last-gaps  
**Status:** Done  
**Owner:** Hermes (for David Tidey)  
**Date:** 2026-12-27

## Problem statement
- After packet 136, `docs/acceptance/increment-3-catalogue.md` has two gaps: AT-60.8 and AT-107.17.
- AT-107.17 asks that no R card or value stays in the caches or the stored query data of two tabs. The packet 122 test reads the views and the storage writes only. Its `caches.open` check cannot fail, because the app never opens a cache.
- AT-60.8 asks for exactly one activity entry for each task that an option removal changes. Packet 114 adds `test_job_entries_removal_to_empty` for it. The catalogue does not cite it yet.
- David Tidey answered questions G1 and G2 of spec 136 on 2026-12-27. He also confirmed the five readings of PR draft 136. The catalogue does not record them.
- Goal: write the AT-107.17 test (G1, option A), cite the AT-60.8 test, record the answers and recount the totals.
- Affected area: one Vitest file, one new Vitest support file and the catalogue. No application code changes.
- Expected outcome: no gap stays in the Increment 3 catalogue. Sections 9, 11 and 13 match the case rows.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| TEST-01 | C | 06-delivery-and-acceptance, section 4 | Gives the last two gap cases of the Increment 3 catalogue their planned evidence |
| AC-29 | C | 03-access-control, sections 2 and 2.9 | A test reads the stored query data, the browser storage and a Cache Storage fake of two tabs after a purge (AT-107.17) |
| AT-107 | C | 03-access-control, section 5 | The test of AT-107.17 |
| CF-10, CF-12 | C | 01-work-management | AT-60.8 cites the packet 114 test of the job entries. No rule text changes |
| AC-24, AC-27, RT-01, DEC-29, DEC-55.6, DEC-55.7 | C | 03-access-control, 01-work-management, 07-decision-register | The catalogue records the confirmed readings at AT-71, AT-84, AT-104 and AT-130. No rule text changes |

The packet adds no requirement ID and removes none.

## Scope
In scope:
- `web/src/TeamBoardLiveGapTabs.test.tsx`: the AT-107.17 test reads the stored query data of both tabs. A Cache Storage fake replaces the `caches.open` check that cannot fail.
- `web/src/queryDataTestSupport.ts`: the test support that reads the hook states of a rendered tab.
- `docs/acceptance/increment-3-catalogue.md`:
  - The evidence cells of AT-60.8 and AT-107.17.
  - The G2 answer at AT-84.8 and AT-84.13.
  - The confirmed readings at AT-71.6, AT-71.8, AT-71.10, AT-84.9 to AT-84.11, AT-84.14, AT-104.4, AT-104.7, AT-130.11 and AT-130.13.
  - The header revision row, section 2.4, section 9.3, section 11 and section 13.
- The spec, test plan, PR draft, changelog fragment and log file of this packet.

Out of scope / non-goals:
- Any application code change, migration or dependency.
- Any edit to `docs/requirements/`, `docs/reviews/`, `docs/adr/` or the decision register.
- The setup, action, expected outcome, basis, source and state of every case.
- Other cases.
- A fix of the board ref that the new test finds (open item 42). A later packet clears it (decision of David Tidey, 2026-12-27).

## Assumptions
- Packet 137 is the number that the job brief assigns.
- The catalogue cells of this packet cite main at `288bd97`. AT-107.17 cites the test that this packet adds.
- The app keeps its query data in the hook states of `useBoard`, `useFilterOptions` and `useTaskPage` (log 122). It has no other query cache.
- "Both tabs handle the control" ends when the reloads of both tabs answer. AC-29 rule 2 says that the client refetches the view and then removes what the refetch does not return.

## Proposed behavior / API
### Public interface
- No application interface changes.
- Test support: `storedStrings(container, element)` in `web/src/queryDataTestSupport.ts`. It returns every string in the hook states of the components under `element`.

### Inputs / outputs
- Inputs: the render container of React Testing Library and the element of one tab.
- Outputs: the strings in the hook states. Functions and DOM nodes are skipped.
- Error handling: the support throws when the container holds no React root, or when the element is not in the current tree.

### Examples
```ts
const stored = storedStrings(container, tab).join("|");
expect(R_VALUES.filter((text) => stored.includes(text))).toEqual([]);
```

## Acceptance criteria
- AC1: (AT-107.17) A Vitest test reads the hook states of both tabs. Before the loss, the read finds six R values in tab one. They are the five values of the R card and `Iris Insider`, which only the filter options hold. In tab two, it finds the other nine R values, without `Iris Insider`. After the reloads and after a focus, it finds no R value. The test also checks the views, every storage write, the whole browser storage and a Cache Storage fake. Each of these reads has a control that finds a planted R value. The app opens no cache today, so the cache read guards later changes. Its control proves that the read works.
- AC2: (AT-107.17) An expected-fail test records the stored query data directly after the control. Its reason names the case. The PR draft records the finding and the decision of David Tidey.
- AC3: AT-107.17 cites the AC1 test. AT-60.8 cites `test_job_entries_removal_to_empty`, because it asserts exactly one entry for each changed task. Section 11 lists no case.
- AC4: AT-84.8 and AT-84.13 record the G2 answer. The other eleven cases record their confirmed reading as "confirmed by David Tidey, 2026-12-27". Section 13 closes open items 10 and 41, and notes the answers at items 7, 8 and 31.
- AC5: section 9 gives 57 parents and 671 child cases. They are 635 C and 36 P, with 666 tests on main, 5 manual and no gap. The check script of test plan 137 reports no problem.
- AC6: the packet changes no file under `api/`, `docs/requirements/`, `docs/reviews/`, `docs/adr/`, `e2e/` or `.github/`. In `web/`, it changes only the two test files of AC1.

## Security considerations
- Auth/authz impact: none. The packet changes no application code. The new test checks the C client purge rule AC-29 more strictly than before.
- Input handling or injection risk: none.
- Secrets or credential handling: none.
- Data exposure or privacy impact: the test finds that a board ref keeps the last R board answer in memory until the reload answers. The views show no R value. The answer stays in the memory of the tab only. Open item 42 and the PR draft describe it.
- File system access impact: none.
- Network or external service impact: none.
- Dependency or supply-chain impact: none. The test uses no new package.
- Security notes for reviewers/testers: check that the state read has a working control. Check that the expected-fail test fails only for the reason it names.

## Edge cases
- The read uses React internals: the `__reactContainer$` key, the fiber fields and the hook list. A React update can change them. The control assertions then fail, so the test cannot pass silently.
- The fiber of the container key can be the alternate tree. The support reads the current tree from the FiberRoot.
- A closure is not readable. The `shown` closure of `useBoard` holds the same answer as its `result` state.
- A Vitest `test.fails` test also passes when its setup breaks. The AC1 test runs the same setup with its controls, so a broken setup fails the AC1 test.

## Test guidance
- AC1, AC2 -> `web/src/TeamBoardLiveGapTabs.test.tsx`, both tests.
- AC3, AC4, AC5 -> the check script and the row comparison of test plan 137.
- AC6 -> `git diff --stat origin/main`.

## Decision log
- 2026-12-27: the test reads the hook states of the current React tree. No application code exposes them, and the brief forbids an application change.
- 2026-12-27: AT-107.17 cites the check after the reloads as full evidence. The state directly after the control holds the R board answer in one ref. AC-29 rule 2 orders the removal after the refetch, so an expected-fail test records the finding, and the approver decides.
- 2026-12-27: AT-60.8 cites the packet 114 test. The test reads every entry of the job for the field and compares the whole list.
- 2026-12-27 (round 2): David Tidey confirmed the AT-107.17 reading. "Both tabs handle the control" ends when the reloads answer, so AT-107.17 counts as evidenced. A later packet clears `seenResult` on the purge. The expected-fail test stays.
- 2026-12-27 (round 2): David Tidey confirmed that `test_job_entries_removal_to_empty` proves exactly one new activity entry (AT-60.8).
- 2026-12-27 (round 2): the tab one control gets a value that only the filter options hold. The cache fake gets `addAll` and `match`, and the read goes through `keys()`.
