## Summary

Spec: `docs/specs/138-purge-seenresult.md`

After a team board purge, `useBoardFieldUpkeep` kept the last board answer in its `seenResult` ref until the reload answered (packet 137, open item 42). This packet clears the ref at the moment of the purge. It also clears `seenFields`, which held the purged field list. The AT-107.17 expected-fail test is now a normal test. David Tidey decided this follow-up on 2026-12-27.

The purge path does not change. The purge already sets the board answer and the field list to null. The effect of the hook now clears the matching ref on a null input. The board after the reloads does not change.

Security review disposition: positive, no new risk. The client applies the C rule AC-29 (rules 3 and 9) to one more place in memory. The change sends no request and changes no server code.

Acceptance criteria:

- [x] AC1: (AT-107.17) When the purge sets the board answer to null, `useBoardFieldUpkeep` clears `seenResult` in the same commit. When the purge sets the offered field list to null, it clears `seenFields`. A direct read of the hook states finds neither the old answer nor the old field list.
- [x] AC2: (AT-107.17) The AT-107.17 test "the stored query data of both tabs hold no R value at once" in `web/src/TeamBoardLiveGapTabs.test.tsx` is a normal `test`, not `test.fails`. No assertion is weaker. It fails on main and passes with the fix.
- [x] AC3: after the purge, the hook examines each later board answer and each later field list once, as before. A field notice, a refusal, an unknown reference and a removed field give the same filters, order and notice as before.
- [x] AC4: the AT-107.17 cell of `docs/acceptance/increment-3-catalogue.md` says that the expected-fail test is now a normal assertion (packet 138). Open item 42 closes its follow-up note. No other catalogue change.
- [x] AC5: the PR draft lists each other hook or module that has a ref or module state with a query answer. Each entry gives the file, the line and whether it can hold an unreadable value after the purge.
- [x] AC6: the packet changes no file under `api/`, `docs/requirements/`, `docs/reviews/`, `docs/adr/`, `e2e/` or `.github/`. In `web/`, it changes only `boardFieldUpkeep.ts`, `boardFieldUpkeep.test.tsx` and `TeamBoardLiveGapTabs.test.tsx`.

## Changes

- `web/src/boardFieldUpkeep.ts`: the effect of `useBoardFieldUpkeep` sets `seenResult` to null when the board answer is null, and `seenFields` to null when the field list is null.
- New: `web/src/boardFieldUpkeep.test.tsx`, six hook tests. One reads the hook states directly after the purge. Five examine the behaviour after the purge.
- `web/src/TeamBoardLiveGapTabs.test.tsx`: `test.fails` becomes `test`. The title loses its "expected to fail" part. The comment records the fix. The assertion is the same.
- `docs/acceptance/increment-3-catalogue.md`: the AT-107.17 evidence cell and open item 42.
- New: the spec, the test plan, this PR draft, `docs/changelog/unreleased/138-purge-seenresult.md` and `log/138-purge-seenresult.md`.

## Tests

- Red run on main (`ba414d7`) with only the test change: the AT-107.17 "at once" test fails. The read finds ten R values, the five values of the R board answer in each tab. The hook test "AC1" also fails. The other five hook tests pass.
- Green run with the fix: both AT-107.17 tests and all six hook tests pass.
- Adversarial cases (test plan 138). They pass on main and with the fix, so the behaviour after the reload stays:
  - a purge of the fields alone
  - an unknown reference answer that waits for the reloaded fields
  - a reloaded field list without the filtered field
  - a purge before the first answer.

## Items for the approver

The survey covers each `useRef` and each module state in `web/src/` with a query answer. It also covers IDs from an answer and DOM nodes of cards. It reads 149 `useRef` calls and 12 module states outside the tests. The other refs hold counters, flags, callbacks, tokens or form and dialog elements. Line numbers are on main at `ba414d7`. The packet fixes none of them.

| File and line | What it holds | Can it hold an unreadable value after the purge? |
|---|---|---|
| `web/src/useSearch.ts:27` `shown`, `:29` `moreFor` | The last search page | Possibly. `reload` (line 59) sets `result` to null but keeps both refs until the answer. Search has no AC-29 purge path. After an access change, the refs keep the old page during the next reload. This is the same pattern as `seenResult` |
| `web/src/Board.tsx:589` `offered` | The IDs of the projects and people that earlier filter option answers offered | Yes, IDs only. The purge resets the filter options but not this set. It holds no names |
| `web/src/Board.tsx:593` `verdicts` | A verdict for each project ID that a refusal examined | Yes, IDs only. The purge does not clear the map. A later refusal drops the verdicts that are not pending |
| `web/src/useMyTasks.ts:56` `moreFor`, `:57` `shown` | The shown My tasks page | No more than the `result` state. `show` (line 81) sets both refs with the state. My tasks has no AC-29 purge path |
| `web/src/useInbox.ts:91` `shown` | The shown inbox page | No. `show` (line 128) sets it with each answer. The AC-29 denial (line 240) shows `forbidden`, so the ref is null at once |
| `web/src/TaskForm.tsx:338` `reloads` | The current list answers of the create form | No. It mirrors the props on each render. The purge closes the form |
| `web/src/useDiscussionWrites.ts:182` `shown` | The edit on screen, with the comment body | No. It follows the `editing` state after each commit. A purge that closes the edit sets it to null |
| `web/src/boardFieldUpkeep.ts:134` `latest` | The current filters, order and `apply` | No. These are the choices of the user, with IDs only (DEC-29.5). The upkeep removes a filter that the reload no longer offers |
| `web/src/Board.tsx:779` `kept` (`useCardFocus`) | A card button element and its `cardId`, for the focus after a Move to or a reorder | No more than the `columns` state, for a short time. It lasts until the next effect with `busy` false, so it can briefly hold the node of a purged R card |
| `web/src/boardSelection.ts:43` `loaded` (`useLoadedIds`) | The IDs of the loaded cards | No. A layout effect rebuilds it from `items`, so the purge empties it with the columns |
| `web/src/boardCardActions.ts:54` `latest` (`useCardActions`) | The card props, with the board `columns` and their cards | No more than the `columns` prop. A layout effect copies the props after each commit |
| `web/src/Board.tsx:537` `first`, `web/src/useBoard.ts:860` `latest`, `:1193` `loadedView`, `web/src/useMyTasks.ts:58` `latest`, `web/src/TaskForm.tsx:372` `current`, `web/src/TaskAssignees.tsx:43` `shownScope`, `web/src/TaskFields.tsx:90` `editingRef`, `web/src/useInbox.ts:92` `marking` | The order, the filters, team, project, person, field and notification IDs, and the input of the user | No. They hold IDs and the choices or input of the user, not names (DEC-29.5). They follow the props or the state |
| `web/src/FieldManager.tsx:47` `trigger` | The button that opened a field panel on the administration page | No. The page has no AC-29 purge. The ref holds an element of the page, not a board answer |
| `web/src/App.tsx:101` `lastUser`, `:161` `lastRole`, `:174` `committedSession`, `:175` `frozenAt` | The user ID, the role and the session state of the shell | No. They hold session data, not record data |
| Module state: `web/src/api.ts:64`, `:66`, `:103`, `:104`, `:112`, `:115`, `:459`, `web/src/route.ts:166`, `web/src/sessionFreeze.ts:36`, `:37`, `web/src/adminSession.ts:35`, `web/src/fieldDraft.ts:35` | Session handles, counters, sign-out reasons, purge promises, the history account, freeze hooks and the draft key counter | No. None holds a query answer |

Other notes:

- Catalogue section 9.3 (line 1335) and section 11 (line 1397) still say that "a later packet clears `seenResult`". The brief allows only the AT-107.17 cell and open item 42, so they stay. We recommend a wording update in the next catalogue packet.

## Not in this PR (Follow-ups)

- A fix for the `useSearch` refs, if the approver wants the same rule for search reloads.
- A clear of the `offered` set and the `verdicts` map of `Board.tsx` on the purge. This applies if the approver counts IDs as unreadable data under AC-29.
- The wording of catalogue sections 9.3 and 11.

## Checks

- `make lint`: pass.
- `make test`: pass. pytest 5474 passed. Vitest 81 files and 1582 tests passed. The web build and the no-eval check passed.
- `make security`: pass. Bandit, pip-audit and the npm audits found nothing.
- `make changelog-check`: pass, 74 fragment files.
- `flock /dev/shm/pm-e2e.lock make e2e-dev`: 142 passed and 1 failed. The failed test is `field-admin.spec.ts:86` (AT-54, AT-61). It waited 20 s for a promoted field row on `/admin/fields`, while other jobs loaded the host. This packet does not change that page. A rerun of the `field-admin` project alone passed, 6 of 6. Both runs cleaned up their stack.
- `validate_pr.py` with a fake event (`base.sha` = `origin/main`, `head.sha` = `HEAD`): "PR validation passed."
- The catalogue check script of test plan 137: 57 parents, 671 cases, 666 tests on main, 5 manual, 0 problems.
