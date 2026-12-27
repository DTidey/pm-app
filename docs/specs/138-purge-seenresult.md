# Clear the board result on purge

**Spec file:** `docs/specs/138-purge-seenresult.md`  
**Spec slug:** purge-seenresult  
**Status:** Done  
**Owner:** Hermes (for David Tidey)  
**Date:** 2026-12-27

## Problem statement
- Packet 137 found that `useBoardFieldUpkeep` (`web/src/boardFieldUpkeep.ts`) keeps the last board answer in its ref `seenResult` after a purge.
- The ref keeps the answer until the reload answers. So after a team board purge, each tab still holds the R card values in memory. The views show no R value.
- AC-29 rule 3 says that the client must remove the unreadable data. AC-29 rule 9 says that the purge applies to everything that the application still holds.
- David Tidey decided on 2026-12-27 that a follow-up packet clears the ref on the purge (open item 42 of the Increment 3 catalogue).
- Goal: the purge clears every ref of the hook that holds a purged answer, at the moment of the purge.
- Affected area: one hook in `web/src/`, its tests and the AT-107.17 test. The catalogue cell of AT-107.17 and open item 42.
- Expected outcome: directly after the purge, the hook states of both tabs hold no R value. The board after the reloads does not change.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| AC-29 | C | 03-access-control, section 2.9, rules 3 and 9 | The board upkeep hook drops the purged board answer and field list at once |
| AT-107 | C | 03-access-control, section 5 | The AT-107.17 check directly after the control becomes a normal assertion |
| TEST-01 | C | 06-delivery-and-acceptance, section 4 | The catalogue records the normal assertion and closes the follow-up of open item 42 |

The packet adds no requirement ID and removes none.

## Scope
In scope:
- `web/src/boardFieldUpkeep.ts`: the effect of `useBoardFieldUpkeep` clears `seenResult` when the answer is null. It clears `seenFields` when the field list is null.
- `web/src/boardFieldUpkeep.test.tsx` (new): hook tests of the clear and of the behaviour after the purge.
- `web/src/TeamBoardLiveGapTabs.test.tsx`: the expected-fail AT-107.17 test becomes a normal test.
- `docs/acceptance/increment-3-catalogue.md`: the evidence cell of AT-107.17 and open item 42 only.
- The spec, test plan, PR draft, changelog fragment and log file of this packet.

Out of scope / non-goals:
- Any API, migration, dependency, requirement, register, ADR or DEC change.
- Other hooks with a ref or a module cache. The PR draft lists them under "Items for the approver".
- Any change to the board behaviour after the reloads answer.
- Any other catalogue cell or section.

## Assumptions
- Only the purge sets the board answer back to null after an answer. `useBoard` calls `ctx.clear()` only from `purge` (`web/src/useBoard.ts`, line 1088).
- Only the purge and a denial set the offered field list back to null after a load. `useBoardFields.reset` does it. Board.tsx calls it from `liveActions.purge` and from `denied`. A failed refresh keeps the fields on screen.
- The purge runs in `flushSync` (Board.tsx). React then runs the passive effects of the commit before `flushSync` returns. So the clear happens in the same step as the purge.
- A reload always brings a new answer object and a new field list. So the hook examines them as before.

## Proposed behavior / API
### Public interface
- No interface change. `useBoardFieldUpkeep(result, fields, filters, order, apply)` keeps its signature.

### Inputs / outputs
- Input `result === null`: the hook sets `seenResult` to null.
- Input `fields === null`: the hook sets `seenFields` to null.
- All other inputs: no change.
- Error handling: no change.

### Examples
```ts
useEffect(() => {
  if (result === null) {
    seenResult.current = null;
  }
  if (fields === null) {
    seenFields.current = null;
  }
  // the examination of each new answer and field list, as before
}, [result, fields]);
```

## Acceptance criteria
- AC1: (AT-107.17) When the purge sets the board answer to null, `useBoardFieldUpkeep` clears `seenResult` in the same commit. When the purge sets the offered field list to null, it clears `seenFields`. A direct read of the hook states finds neither the old answer nor the old field list.
- AC2: (AT-107.17) The AT-107.17 test "the stored query data of both tabs hold no R value at once" in `web/src/TeamBoardLiveGapTabs.test.tsx` is a normal `test`, not `test.fails`. No assertion is weaker. It fails on main and passes with the fix.
- AC3: after the purge, the hook examines each later board answer and each later field list once, as before. A field notice, a refusal, an unknown reference and a removed field give the same filters, order and notice as before.
- AC4: the AT-107.17 cell of `docs/acceptance/increment-3-catalogue.md` says that the expected-fail test is now a normal assertion (packet 138). Open item 42 closes its follow-up note. No other catalogue change.
- AC5: the PR draft lists each other hook or module that has a ref or module state with a query answer. Each entry gives the file, the line and whether it can hold an unreadable value after the purge.
- AC6: the packet changes no file under `api/`, `docs/requirements/`, `docs/reviews/`, `docs/adr/`, `e2e/` or `.github/`. In `web/`, it changes only `boardFieldUpkeep.ts`, `boardFieldUpkeep.test.tsx` and `TeamBoardLiveGapTabs.test.tsx`.

## Security considerations
- Auth/authz impact: none on the server. The client now applies the C client purge rule AC-29 to one more place in memory.
- Input handling or injection risk: none.
- Secrets or credential handling: none.
- Data exposure or privacy impact: positive. After a purge, the board upkeep hook no longer holds the last unreadable board answer until the reload answers.
- File system access impact: none.
- Network or external service impact: none. The fix sends no request.
- Dependency or supply-chain impact: none.
- Security notes for reviewers/testers: check that the clear runs only on a null answer or a null field list. Check that a reload answer still gives its notice once.

## Edge cases
- An unknown reference answer that arrives while the field list is null waits for the fields, as before. The clear of `seenFields` does not change this wait.
- A purge of the fields alone keeps the same board answer object. The hook does not examine that answer again, so its notice does not repeat.
- A purge before the first answer finds both refs null already. The hook applies nothing.
- The `latest` ref of the hook holds the current filters, the order and the `apply` callback. These are the choices of the user, with IDs only (DEC-29.5). The upkeep removes a filter that the reload no longer offers, so the ref stays as it is.

## Test guidance
- AC1 -> `web/src/boardFieldUpkeep.test.tsx` "AC1" and `web/src/TeamBoardLiveGapTabs.test.tsx`, both AT-107.17 tests.
- AC2 -> `web/src/TeamBoardLiveGapTabs.test.tsx`, run on main and with the fix.
- AC3 -> `web/src/boardFieldUpkeep.test.tsx` "AC2" and the adversarial tests. The existing board tests in `make test`.
- AC4 -> `git diff` of the catalogue.
- AC5 -> the PR draft, "Items for the approver".
- AC6 -> `git diff --stat origin/main`.

## Decision log
- 2026-12-27: the effect clears the refs on a null input. The purge path stays the one that exists: `ctx.clear()` and `useBoardFields.reset` set the inputs to null, and the hook reacts to that. No new callback goes from the purge into the hook.
- 2026-12-27: `seenFields` is also cleared. The purge drops the offered fields, so the ref holds a purged answer too.
