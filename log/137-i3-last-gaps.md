# Packet 137: Increment 3, close the last catalogue gaps

## 2026-12-27: AT-107.17, how the test reads the stored query data

- Log 122 says that the app keeps its query data in the hook states of `useBoard`, `useFilterOptions` and `useTaskPage`. It has no other query cache.
- No application code exposes these states, and the brief forbids an application change. So the test support reads the hook states of the current React fiber tree under each tab element.
- The support starts from the `__reactContainer$` key of the render container. That fiber can be the alternate, so the support takes `stateNode.current`, the current tree of the FiberRoot.
- For each component, it reads `memoizedState` of every hook. It does not read `baseState` or the update queue, because the last render used `memoizedState`.
- It collects every string in objects, arrays, maps and sets. It skips functions, DOM nodes and fibers. A closure is not readable. The `shown` closure of `useBoard` holds the same answer as the `result` state, because `apply` sets both.
- The control reads the state before the loss. Tab one holds the five values of the R card and the filter options. Tab two holds all nine R values, also the task page and the editor draft. A React update that changes the internals makes the control fail.
- The alternate tree is not read. It is the double buffer of React, not data that the app keeps.

## 2026-12-27: AT-107.17, the caches check

- The packet 122 check `expect(openCache).not.toHaveBeenCalled()` cannot fail, because the app never opens a cache. The app only deletes the caches at sign-out (`api.ts`).
- The new check uses a Cache Storage fake that keeps what the app puts. At the end, the test reads the content of every cache. A control plants an R value in a probe cache, reads it back and deletes the cache before the run.
- The test also reads the whole local and session storage at the end, with the same kind of control. It keeps the record of every storage write.

## 2026-12-27: AT-107.17, the R answer in a board ref

- The first run checked the state directly after the control frames, as the packet 122 test checks the views. Both tabs still held the five R board values.
- A path search found them in one hook of `BoardScreen`: a ref with `.current.data.board.columns`. The only such ref is `seenResult` in `useBoardFieldUpkeep` (`boardFieldUpkeep.ts`). It keeps the last examined answer. The purge sets the `result` state to null, and the ref keeps the old answer until the next answer.
- A local experiment cleared the ref when `result` is null. Then no R value stayed. The experiment was reverted, and no application file changed.
- After the reloads and after a focus, no R value stays. The case says "Both tabs handle the control". AC-29 rule 2 says that the client refetches the view and then removes what the refetch does not return. So the check after the reloads is the case outcome, and AT-107.17 cites the test as full evidence.
- AC-29 rule 9 says that the purge applies to everything that the application still holds. If a reload never answers, the ref keeps the answer. So the state directly after the control is a finding for the approver, not a silent pass.
- The finding is an expected-fail test (`test.fails`). Its title and comment name the case and the ref. It has only the setup and one assertion, so a later fix makes Vitest report "Expect test to fail". The main test runs the same setup with all controls.

## 2026-12-27: AT-60.8

- `test_job_entries_removal_to_empty` removes an option of a multi-select field with the mapping to empty. Two tasks hold the option, one with a second option. The job runs through `dispatch_and_work`.
- `_job_entries` reads every activity entry of the job action for the field key, by the actor of the change and after its time. The test compares the whole list with one entry for each task, so a missing or a second entry fails it.
- So the test asserts the full expected outcome, "Each changed task gets exactly one new activity entry". AT-60.8 cites it at `288bd97`.

## 2026-12-27: answers and readings

- G1, option A: this packet adds the test. G2, option A: AT-84.8 and AT-84.13 keep their evidence and record the answer.
- The five readings of PR draft 136 go into the cells of their cases as "confirmed by David Tidey, 2026-12-27".
- Open item 10 closes with the `RT01_SECONDS` confirmation. Items 7, 8 and 31 get a note. The new item 41 records the answers and closes. Its AT-71 bullet answers the question of packet 120 about the `404` and `401` answers. The new item 42 is the open finding of the board ref.

## 2026-12-27: round 2, answers of David Tidey

- AT-107.17: David Tidey confirmed that "Both tabs handle the control" ends when the reloads answer. AT-107.17 counts as evidenced. A later packet clears `seenResult` in `useBoardFieldUpkeep` on the purge and turns the expected-fail test into a normal assertion. The expected-fail test stays unchanged in this packet. Open item 42 closes with the fix as a follow-up.
- AT-60.8: David Tidey confirmed that `test_job_entries_removal_to_empty` proves exactly one new activity entry.
- Open item 31 now states the AT-60.8 gap as history of packet 136.

## 2026-12-27: round 2, stronger controls

- The R values of tab one were all on the R card, so the board hooks alone satisfied the tab one control. The people list of the filter options now also holds `Iris Insider`, a person whom only R names. No card, task page or editor shows the name. Only `useFilterOptions` holds it, so the tab one control now needs that hook. Tab two does not open the filters, and its control excludes the name.
- The name joins `R_VALUES`, so every later check also looks for it: the views, the stored query data, the storage and the caches.
- The cache fake gets `addAll` and `match`, and each cache gets `keys`. The app calls none of them, because it only lists and deletes the caches at sign-out (`api.ts`). The read now goes through the public methods only: `caches.keys()`, then `cache.keys()` and `cache.match()`.
- The cache control plants a body with `put` and a request URL with `addAll`. `addAll` fetches, so the control stubs `fetch` before the API stub of the run.
- The expected-fail test comment states that the main AT-107.17 test guards the shared setup.
- The reverted `seenResult` experiment ran again. The expected-fail test still flipped, and Vitest reported "Expect test to fail".

## 2026-12-27: round 3, review nits

- AC4 said "The other ten cases". The catalogue names eleven cases with a confirmed reading. The spec and the PR draft now say "eleven".
- I checked every count of the packet documents against the catalogue rows. 2 G2 cells, 11 reading cells, AT-60.8 and AT-107.17 give 15 changed evidence cells. The totals are 666 tests on main, 5 manual and no gap of 671. The header revision row said "13 cells record the answers ... to G1 and G2". The 13 cells hold the G2 answer (2) and the readings (11). G1 is at AT-107.17. The row now says so.
- AC1 in the spec, the PR draft and the test plan said that the control finds every R value in each tab. Since round 2, tab one holds six values and tab two holds nine, without `Iris Insider`. The three texts now state this. The PR draft AC1 is a copy of the spec AC1.
- The check of every storage write read `setItem.mock.calls` with no control. The probe write now proves that the spy sees jsdom writes (`toHaveBeenCalledWith("probe", ...)`) and that the write read finds the R value. A helper `rWritten` serves the control and the final check, so both use the same read.
- Generalising check of every "no R value" assertion of the test file: the views (`rLeft`) have the control "before", which also covers the editor input. The hook states (`rStored`) have the per-tab controls. The storage (`rInStorage`), the writes (`rWritten`) and the caches (`rCached`) have probe controls. The expected-fail test shares the setup and the reads of the main test. `queryDataTestSupport.ts` has no assertion.
- The AT-107.17 cell and spec AC1 state that the app opens no cache today. The cache read guards later changes, and its control proves that the read works.
- Open item 42 no longer says that the PR draft asks the approver. It records the confirmation of David Tidey and the follow-up packet.
