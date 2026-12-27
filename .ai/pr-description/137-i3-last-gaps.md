## Summary

Spec: `docs/specs/137-i3-last-gaps.md`

This packet closes the last two gaps of `docs/acceptance/increment-3-catalogue.md`. It records the answers of David Tidey to questions G1 and G2 of spec 136 and the five confirmed readings of PR draft 136. It changes no application code. Hermes started the packet on 2026-12-27 after the answers of David.

| Case | Test | Result |
|---|---|---|
| AT-107.17 | `web/src/TeamBoardLiveGapTabs.test.tsx` "AT-107.17: a direct read finds no R card or value in the views, the stored query data or the browser storage and caches of either tab" | Pass |
| AT-107.17, directly after the control | `web/src/TeamBoardLiveGapTabs.test.tsx` "AT-107.17 (expected to fail: the board keeps the R answer in a ref until the reload answers): the stored query data of both tabs hold no R value at once" | Expected fail |
| AT-60.8 | `api/tests/test_field_change_activity.py::test_job_entries_removal_to_empty` (packet 114, unchanged) | Pass |

| Count | Before (`288bd97`) | After |
|---|---|---|
| Parents | 57 | 57 |
| Child cases | 671 | 671 |
| Basis C | 635 | 635 |
| Basis P | 36 | 36 |
| A test on main | 664 | 666 |
| Manual | 5 | 5 |
| Gaps | 2 (AT-60.8, AT-107.17) | 0 |

Security review disposition: no meaningful security impact from the change. The packet changes tests and documents only. The new test finds that a board ref keeps the last R board answer in the memory of the tab until the reload answers. The views show no R value. Refer to "Items for the approver".

Acceptance criteria:

- [x] AC1: (AT-107.17) A Vitest test reads the hook states of both tabs. Before the loss, the read finds six R values in tab one. They are the five values of the R card and `Iris Insider`, which only the filter options hold. In tab two, it finds the other nine R values, without `Iris Insider`. After the reloads and after a focus, it finds no R value. The test also checks the views, every storage write, the whole browser storage and a Cache Storage fake. Each of these reads has a control that finds a planted R value. The app opens no cache today, so the cache read guards later changes. Its control proves that the read works.
- [x] AC2: (AT-107.17) An expected-fail test records the stored query data directly after the control. Its reason names the case. The PR draft records the finding and the decision of David Tidey.
- [x] AC3: AT-107.17 cites the AC1 test. AT-60.8 cites `test_job_entries_removal_to_empty`, because it asserts exactly one entry for each changed task. Section 11 lists no case.
- [x] AC4: AT-84.8 and AT-84.13 record the G2 answer. The other eleven cases record their confirmed reading as "confirmed by David Tidey, 2026-12-27". Section 13 closes open items 10 and 41, and notes the answers at items 7, 8 and 31.
- [x] AC5: section 9 gives 57 parents and 671 child cases. They are 635 C and 36 P, with 666 tests on main, 5 manual and no gap. The check script of test plan 137 reports no problem.
- [x] AC6: the packet changes no file under `api/`, `docs/requirements/`, `docs/reviews/`, `docs/adr/`, `e2e/` or `.github/`. In `web/`, it changes only the two test files of AC1.

## Changes

- `web/src/TeamBoardLiveGapTabs.test.tsx`:
  - The AT-107.17 test reads the hook states of both tabs before the loss, after the reloads and after a focus.
  - A Cache Storage fake replaces the `caches.open` check, which was not able to fail. Each cache has `put`, `add`, `addAll`, `match` and `keys`. At the end, the test reads every cache through `keys()` and `match`, and the whole browser storage. Each read has a control.
  - Round 2: the people list of the filter options holds a person whom only R names. The R card does not name this person. The state-read control of tab one finds this value, so the read reaches `useFilterOptions`.
  - The test has a new title. All earlier assertions stay.
  - A new expected-fail test checks the hook states directly after the control. Its comment says that the main AT-107.17 test guards the shared setup.
- New: `web/src/queryDataTestSupport.ts`, the support that reads the hook states of a rendered tab from the current React tree.
- `docs/acceptance/increment-3-catalogue.md`:
  - 15 evidence cells. AT-60.8 and AT-107.17 cite tests. AT-84.8 and AT-84.13 record the G2 answer.
  - AT-71.6, AT-71.8, AT-71.10, AT-84.9 to AT-84.11, AT-84.14, AT-104.4, AT-104.7, AT-130.11 and AT-130.13 record their confirmed reading.
  - Header revision row, section 2.4 and section 9.3: packet 137 and `288bd97`.
  - Section 11: both rows removed.
  - Section 13: item 10 closed. Notes at items 7, 8 and 31. New item 41 (the answers, closed) and new item 42 (the board ref, closed by the confirmation, with the fix as a follow-up).
  - Round 2: AT-60.8, AT-107.17, section 9.3, section 11 and items 31 and 42 record the confirmations of David Tidey of 2026-12-27.
- New: the spec, the test plan, this PR draft, `docs/changelog/unreleased/137-i3-last-gaps.md` and `log/137-i3-last-gaps.md`.

## Tests

- AT-107.17, the passing test:
  - Controls: the state read finds six R values in tab one. Five are on the R card, and one is only in the filter options. It finds the nine R values of the board, the task page and the editor in tab two. The storage read finds a planted R value. The write spy records the planted jsdom write, and the write read finds its R value. The cache read finds a planted body (`put`) and a planted request URL (`addAll`).
  - Outcome: after the reloads and after a focus, no R value is in the views or the hook states of either tab. No storage write, storage entry or cache holds an R value.
- AT-107.17, the expected-fail test: directly after the control, the hook states of both tabs hold the five R board values. The views show none.
- Adversarial cases (test plan 137): the controls of each read, the expected-fail test against the views, and a reverted local experiment. The experiment cleared the ref, and Vitest then reported "Expect test to fail".
- AT-60.8: the packet 114 test runs unchanged in `make test`.

## Decisions

David Tidey answered both open items on 2026-12-27. The catalogue records each answer as "confirmed by David Tidey, 2026-12-27".

1. AT-107.17 (open item 42). David Tidey confirms the reading: "Both tabs handle the control" ends when the reloads answer. So AT-107.17 counts as evidenced by the check after the reloads. The finding stays recorded:
   - Directly after the `view.refetch` frames, each team board keeps the last R board answer in the `seenResult` ref of `useBoardFieldUpkeep` (`web/src/boardFieldUpkeep.ts`).
   - The purge sets the `result` state to null, and the ref keeps its old answer until the next answer. The views show no R value.
   - A local experiment cleared the ref when `result` is null. Then the expected-fail test passed, and Vitest reported "Expect test to fail". The experiment was reverted.
   - A later packet clears `seenResult` on the purge and turns the expected-fail test into a normal assertion. The expected-fail test stays as it is in this packet.
2. AT-60.8. David Tidey confirms that `test_job_entries_removal_to_empty` proves exactly one new activity entry for each changed task.

## Items for the approver

1. The state read uses React internals (the `__reactContainer$` key, the fiber fields and the hook list). A React update can change them. The controls then fail, so the test cannot pass silently.

## Not in this PR (Follow-ups)

- A packet that clears `seenResult` in `useBoardFieldUpkeep` on the purge (`web/src/boardFieldUpkeep.ts`). It turns the AT-107.17 expected-fail test into a normal assertion (decision 1).
- The Increment 3 acceptance run with the refreshed evidence.

## Checks

All checks ran with `UV_NO_SYNC=1` and `PYTHONPATH=api/src`.

- Vitest of `web/src/TeamBoardLiveGapTabs.test.tsx` alone: 1 passed and 1 expected fail.
- Catalogue check script of test plan 137: `parents 57, cases 671`, basis C 635 and P 36, 666 tests on main and 5 manual, `problems: 0`.
- The same script with the packet 137 cells at `288bd97`: 1 problem, the AT-107.17 title that only this packet adds.
- Row comparison of test plan 137: 15 changed evidence cells, no added case, no problem.
- `make lint`: ruff, ruff format, mypy, import-linter, tsc and ESLint pass.
- `make test`: pytest 5474 passed in 24 minutes 48 seconds. Vitest 1575 passed and 1 expected fail in 80 files. The web build and the no-eval check pass. Host load average at the start: 1.62.
- `make security`: Bandit, pip-audit and npm audit in `web/` and `e2e/` pass with no known vulnerability.
- `make changelog-check`: 73 fragment files and the Unreleased section pass.
- `.github/scripts/validate_pr.py` with a fake event (base `origin/main`, head `HEAD`): "PR validation passed."
- `make e2e-dev` did not run. The packet adds no Playwright test.

Round 2 (the answers of David Tidey, the stronger controls and the cache fake). These checks ran again:

- Vitest of `web/src/TeamBoardLiveGapTabs.test.tsx` alone: 1 passed and 1 expected fail. With the `seenResult` experiment (reverted), Vitest reported "Expect test to fail".
- Catalogue check script of test plan 137: 666 tests on main and 5 manual, `problems: 0`. Row comparison: 15 changed evidence cells, no added case, no problem.
- `make lint`: pass.
- `make test`: pytest 5474 passed in 24 minutes 19 seconds. Vitest 1575 passed and 1 expected fail in 80 files. The web build and the no-eval check pass. Host load average at the start: 0.93.
- `make security`: pass, no known vulnerability.
- `make changelog-check`: 73 fragment files and the Unreleased section pass.
- `.github/scripts/validate_pr.py` with a fake event (base `origin/main`, head `HEAD`): "PR validation passed."

Round 3 (review nits of `a2f028b`: the counts, the AC1 wording, the control of the write spy, the cache guard and open item 42). These checks ran again:

- Vitest of `web/src/TeamBoardLiveGapTabs.test.tsx` alone: 1 passed and 1 expected fail.
- Catalogue check script of test plan 137: 666 tests on main and 5 manual, `problems: 0`. Row comparison: 15 changed evidence cells, no added case, no problem.
- `make lint`: pass.
- `make test`: pytest 5474 passed in 24 minutes 21 seconds. Vitest 1575 passed and 1 expected fail in 80 files. The web build and the no-eval check pass. Host load average at the start: 1.59.
- `make security`: pass, no known vulnerability.
- `make changelog-check`: 73 fragment files and the Unreleased section pass.
- `.github/scripts/validate_pr.py` with a fake event (base `origin/main`, head `HEAD`): "PR validation passed."
