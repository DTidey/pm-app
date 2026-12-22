# Packet 079: team board drag and the board position (I3-03, I3-04)

## 2026-12-21: I3-03, team board drag and reorder

- The API needed no change. `TaskReorder.board` and `TaskDrop.board` already accept `team`, and `_checked_drop()` and the reorder check the team board through `authorize_team_board()`.
- `reorderTask()` and `moveTask()` take the board kind as a last parameter with the default `project`. `useBoard` passes `ctx.target.kind`. So every project board request stays byte for byte the same.
- `Board.tsx` drops the packet 076 `draggable` switch. The `onReorder` rule is the same for both boards: a writer, and no sort in the chosen order or in the shown answer (KX-11).
- The API tests read the boards through the team board routes of packet 075, not only the rank columns. They show what a user sees. Most rank-level cases already exist in `test_task_reorder_api.py` and `test_task_drop_api.py`.
- AT-92 "no sign of the hidden cards": the column cursor is sealed with a random nonce, so two reads never give equal bytes. The test therefore checks behaviour. The cursor of the earlier read still reads the next page with no `409` (DEC-40). The total is the same.

## 2026-12-21: I3-04, the KX-07 usable position

- Store: `PositionMemory` in `boardPosition.ts`, a `Map` with insertion order. `save()` deletes and sets the key, so a saved visit becomes the newest. Above 20 entries the oldest goes.
- Lifetime: the store sits in `Screen` in `App.tsx`, next to the text memory. The key of `Screen` holds the user, the access generation and the session epoch. So sign-out, an account switch, a session end and a `session_changed` all drop the store, with no new code. The App test proves it with a crafted history entry that holds the key of user A.
- Key: 20 lower-case letters from `crypto.getRandomValues()`. A hex UUID can hold "50" or "100", and existing tests check that the history state holds no such number. Letters only avoid that confusion, and the form check rejects anything else.
- Save: on `openTask` only, that is the card link and the saved-move link. The history entries of a task page are the only way back to a board visit, so a save on scroll adds nothing.
- Anchor: the card element with the smallest viewport top that is in the viewport. The restore puts that card at the same distance from the viewport top. Without it, the page goes to the stored offset.
- Restore inside `load()`: the board read gives the header, the totals and the first page of each column. Then each column with a higher count reads `fetchRange(count)` on the column route, the same code as the packet 017 range reload. The board applies the extended answer once, so the page height does not drop to 50 cards and grow again.
- Spec 065, section h, says "the client requests each column with `limit` equal to the loaded count". `fetchRange()` asks for at least 50 cards. A count below 50 needs no column request at all, because the board read already gives 50. So `limit` equals the count whenever a column request goes out. A count of 0 never sends `limit=0`.
- Scope of the restore: every full load of the same view generation extends the columns. The project board loads again after `subscribed` and after a move. Without this rule, the restored pages go at once. A filter, sort or Done change starts a new generation, and a denial clears the restore.
- The scroll runs once, in a layout effect after the first load that applied the counts.
- Tests changed: four tests compared the return state with `toEqual`. They now also expect `position` as 20 letters. The packet 076 test "a team board card is not draggable ..." now checks the reverse, because I3-03 adds drag.
