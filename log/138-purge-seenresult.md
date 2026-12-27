# Packet 138: clear the board result on purge

## 2026-12-27: where the clear goes

- The purge of a team board calls `board.purge()` and `fields.purge()` inside `flushSync` (Board.tsx). `board.purge()` calls `ctx.clear()`, which sets the `result` state of `useBoard` to null. `fields.purge()` calls `useBoardFields.reset`, which sets the offered fields to null.
- `ctx.clear()` has no other caller. `reset` has two callers: the live purge and the denial of a board read. Both are AC-29 purges.
- So a null input of `useBoardFieldUpkeep` after an answer means a purge. The effect of the hook clears the matching ref when its input is null. The purge path stays as it is, and no callback goes from the purge into the hook.
- React flushes the passive effects of a sync render before `flushSync` returns. The AT-107.17 test reads the hook states directly after the control frames, and it passes. So the clear happens at the moment of the purge.

## 2026-12-27: why the clear does not change the board after the reload

- The refs only stop a second examination of the same object. A reload gives a new answer object and a new field list, so the hook examines them before and after the fix.
- An unknown reference answer waits while the field list is null. It does not set `seenResult` while it waits. The clear of `seenFields` does not change this.
- The new hook tests examine the field notice, the unknown reference wait and a removed field after a purge. They pass on main and with the fix.

## 2026-12-27: `seenFields` and `latest`

- `seenFields` holds the offered field list, which the purge drops. AC-29 rule 9 says that the purge applies to everything that the application still holds, so the hook clears it too.
- `latest` holds the current filters, the order and `apply`. These are the choices of the user, with IDs only (DEC-29.5). The upkeep removes a filter or a sort that the reload no longer offers. The ref stays.

## 2026-12-27: the survey of other refs

- The brief asks for a list only. The PR draft lists each ref and module state that holds a query answer or IDs from one.
- Each row gives the file, the line and the answer to the question.
- `useSearch` keeps its `shown` and `moreFor` refs while a reload runs. Search has no AC-29 purge path, so the brief does not ask for a fix here.
- `Board.tsx` keeps the `offered` set and the `verdicts` map after a purge. They hold project and person IDs, not names.

## 2026-12-27: round 2, the complete survey

- The review found two missing rows: `useCardFocus` `kept` in `Board.tsx` and `useLoadedIds` `loaded` in `boardSelection.ts`.
- A new grep of `web/src` on main found 149 `useRef` calls and 12 module states outside the tests. The other module containers are fixed constant sets.
- The table now has 15 rows. The round adds six rows:
  - the two missing refs
  - the card props of `useCardActions`
  - the refs with IDs or user input
  - the field page trigger
  - the session refs of the shell.
