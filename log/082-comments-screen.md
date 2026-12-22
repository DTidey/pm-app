# Packet 082: the comments screen (I3-07)

## 2026-12-22: choices inside spec 065, section b

- Drafts and purges: the brief says that a draft never survives a purge or a loss of access. RT-03 (C) says "Never discard unsaved text", and KX-07 (C) says the same for editors. A `comments` change names no comment, so most discussion purges come from a comment of another user, not from an access loss. The screen therefore keeps the drafts during a discussion refetch. The drafts go with the page purge (AC-29 rule 3), the end of the session and a task change, because these unmount the section. An open edit also goes when its comment becomes hidden or gone. That is the RT-03 exception for unreadable data, as the author can no longer read the body (AC-09). The PR lists this reading for the approver.
- The open edit keeps only the ID, revision, author and times of its comment. It never keeps the body. During a refetch the list shows only that edit, with the same React key, so the text box stays mounted and keeps focus. The C rule of AT-31 says that a live change does not move focus or interrupt input.
- Focus across a purge: a purge removes the list at once, so a focused Hide or Edit button unmounts. A purge listener records the `data-focus` key of the focused control before React renders, and the focus effect returns focus to it after the load.
- `404` of a comment request: the comment routes answer `404` in deploy step 1 (packet 077) while the task stays readable. A page purge there empties a readable task page. So the section shows "The discussion is not available." and the page reloads the task. The task reload purges when the task is gone.
- `428`: `api.ts` maps it to `failed`. The client always sends `If-Match`, so a `428` is not reachable from the screen. It shows the general failure message. Changing `api.ts` for one unreachable answer touches every screen.
- Refetch size: after a purge, the section asks for as many comments as it showed, at most 200 (`MAX_LIMIT`). So a reader of a long discussion keeps the loaded part after a comment of another user.
- Counter: the server counts code points (`len()` in Python), so the client counts `[...text].length`, not `text.length`. An emoji counts as one character.
- No `maxLength` on the text box: a browser cuts a paste at `maxLength` silently, and AT-37 forbids silent truncation. The screen refuses a long body with a message.
- Test support: when a test does not name the comment route, `stubApi()` answers the first comment page with an empty page. It does the same for the unread count (packet 031). Without it, every test that confirms a task subscription needs a new handler.
- e2e: `run_e2e.py` sets `PM_COMMENTS_ENABLED=true` for the throwaway stack. The comment journey needs the routes. The default of `compose.yaml` stays `false`.
- KX-07 position: section h of spec 065 covers Back to board only. The KX-07 discussion row of the acceptance mapping places the section in the KX-07 order. So the packet keeps no discussion position on Back to task.

## 2026-12-22: review round 2 (Claude review of `a5e99cc`)

- Finding 1, focus race: a write now waits for its refetched list before it asks for focus. The focus hook also waits until its target is in the page and enabled. The item fallback applies only when a list answer is shown. The new test holds the list answer and sends no live frame.
- Finding 2, focus after a refusal: each refusal asks for focus on the add box, the edit box or the pressed control. The fallback is the message, which has `tabIndex={-1}`. In jsdom a disabled button keeps focus, so the refused Hide and Unhide test also passes on the round 1 code. The add, edit and `comment_hidden` tests fail on it.
- Finding 3, Load more stuck: a counter of Load more requests. A load or a purge adds 1 and ends the pending state. A late answer resets the pending state only for the newest request.
- Finding 4, session tests: `DiscussionSession.test.tsx` runs the whole App. The App has an inert socket, so the test confirms the task subscription on `browserPurges` by hand. No App change.
- Finding 5, function length: `useDiscussionWrites.ts` (a runner and one hook for each write), `useDiscussionFocus.ts`, `CommentList` and `OpenEdit`. `TaskMain` in `TaskDetail.tsx` holds the description, the editor and the discussion. `TaskDetail` is now shorter than on main. It still has more than 50 lines, as it had before this packet.
- Finding 6, label: "Load more comments". DEC-52.4 says "Load more". The activity list uses "Show more activity", so the label adds the noun in the same form.
- Finding 7: the singular for one comment and one character.
- Hardening: the conflict text and the moderation actor show only to an administrator. Each needed one line.
- Generalising check, stale returns: `load()` returns early only when a newer load or a purge follows, and that path shows the loading state. `loadMore()` now resets its pending state on every return of the newest request. `run()` clears `pending` before every return except an unmounted section.

## 2026-12-22: review round 3 (Claude review of `a1e6bd2`)

- Finding 1: round 2 cleared `pending` before the refetch. For one list round trip, the buttons were on and the text was still in the box. A second press posted a duplicate comment or sent an old `If-Match`. The runner now clears `pending` after the refetch. A ref guard also stops a second submit by any path, for example a form submit without the button.
- Finding 2: an open edit seeds its box with the body. After a hide, a purge and a failed refetch, the box still showed that body to an ordinary reader. The edit now keeps the opened body until the next purge. On a purge, an edit with no changes closes. An edit with changed text stays (RT-03), and the opened body leaves memory.
- Finding 3: a refetch loads at most 200 comments. An open edit on a later comment was in no list, so neither the form nor any Edit button showed. The list now shows the open edit after the loaded pages.
- Finding 4: a `revision_conflict` updated the edit but not the list. Cancel, then Edit, started again from the old revision. The runner now refetches after a `revision_conflict` too.
- Generalising check, the window between a server answer and the refetched list:
  - add, save, hide and unhide: the write stays pending, and the runner guard refuses a second write
  - `load()` and a refresh have no control of their own
  - Load more stays off while its request runs, and its answer and the end of `loadingMore` render together.
- Generalising check, open edit states: a purge with no changes closes the edit. A purge with changed text keeps only the typed text. A failed or held list shows the open edit alone. A complete list without the comment, or a list with the comment hidden, closes it. An edit outside the loaded pages shows after them.

## 2026-12-22: review round 4 (Claude review of `e8d81f2`)

- Finding 3: a refetch after an own write replaced the list with a failure and gave no way back. A ref now records whether an ok list is on screen. A purge, a hold and a replaced list clear it. A failed refetch or Load more keeps such a list and sets `stale`. "Try again" calls `refresh()`.
- Finding 4: one `test.each` covers edit 404, 422 and 500 and hide 404 and 500.
- Generalising check, failed answers:
  - first load fails: the failure message and "Try again". The user presses "Try again"
  - refetch fails after an own write: the old list stays, with the stale message and "Try again"
  - load after a purge fails: no list, the failure message and "Try again"
  - list `404`: "The discussion is not available.", and the page reloads the task. The task read decides
  - Load more fails: the shown pages stay, with the stale message and "Try again". A `404` acts as above
  - a write fails: the text stays, and the message shows. The user presses the button again. After `comment_hidden` the edit closes with its message.
- The scratch copy in `/dev/shm/p082-dev` held the round 4 edits while an e2e run used this worktree. The e2e stack mounts `web/src`, so the worktree changed only between runs.
- Finding 1, `walk-through` "Add assignee": five runs alone on the branch base `02c519b` (exported to `/dev/shm/p082-main`) passed. Five runs alone on the branch passed. The full run passed. The trace of the round 3 failure shows a click on Add that the live task reload had just turned off. `TaskAssignees.tsx` turns Add off until the candidates of each new task load arrive. This packet changes neither that file nor `useLiveTask.ts`. No comment request ran in that window. So no fix in this packet, and the follow-up stays.
- Finding 2: the full `make test` passed at a load average of 3 to 5, the ESLint-config test included.

## 2026-12-22: review round 5 (Claude review of `9d4f871`)

- Finding 1: `useDiscussion` split into `useLoad`, `useLoadMore` and `usePurgeReload`. The refs and the setters are in one `Pager` object from `useMemo` with no dependencies. So `load` keeps its identity, and the effect that runs the first load does not run again on each render.
- `TaskDiscussion` lost the Load more button and the add form to `LoadMore` and `AddForm`.
- Function lengths of this packet after the split: the longest new functions have 38 lines (`useLoad` and `useLoadMore`). `TaskDetail` has 135 lines, down from 159 on the branch base. It is older than this packet.
- Finding 2: the refusal `test.each` covers unhide 404 and 500.

## 2026-12-22: review round 6 (Claude review of `2efc900`)

- Finding 1: `changedOnServer()` lists the answers that refetch the list: ok, `revision_conflict`, `comment_hidden` and `404`. A `403` changes no comment, and the page write guard already reads the task again. `422` and `428` mean that the request was refused before any change.
- Finding 2: `targetOf()` resolved nothing for a key without a colon when its target was gone, so the request stayed pending. A later "Load more comments" button then took focus. Once the list shows, a missing target now resolves to the comment, the requested fallback or the heading. A disabled target still waits.
- Finding 3: the add `404` row checks the task read. It passes on `2efc900` too, because the page write guard reloads the task after a `404`.
- The ESLint-config test timed out in both full Vitest runs (5.7 and 5.1 seconds). At the same load, the lint took 4.4 to 4.8 seconds on the branch base and 4.6 to 5.0 seconds on the branch. The test lints all of `src`, so the code of this packet adds 0.2 to 0.4 seconds. The PR description records this for David.


## 2026-12-22: review round 7 (Claude review of `a4d2da0`)

- Finding 2: `submitEdit` kept the edit from the submit. A purge during the save closed an unchanged edit. A failed answer then ran `setEditing({ ...editing, errors })` and opened the edit again with the purged body.
- Fix: every `setEditing` of a save answer is a functional update through `update()`. It changes only an open edit of the same comment, so a closed edit stays closed.
- The alert and the focus need to know whether the edit is still open. A state updater must not have side effects, and React can run it later. So a ref `shown` holds the edit on screen, set in an effect after each render. The answer reads it.
- An edit that a purge closed shows the refusal message of the answer, and focus goes to the message. A `comment_hidden` keeps `EDIT_HIDDEN`. A `revision_conflict` shows `SAVE_FAILED`, because `EDIT_CONFLICT` says that the edit is still on screen.
- A `revision_conflict` on an open edit keeps the text on screen now. The local length check uses the same update.
- Generalising check, write answers that set state from a captured value:
  - add: the answer sets `draft` to "" (ok) and `addErrors` from the answer. Neither comes from a captured value. The add box is off while the write runs, and a purge keeps the draft.
  - hide and unhide: the answer sets only the notice, the alert and the focus key. The focus key uses the captured comment ID. When the comment is gone, the round 6 focus fallback applies.
  - edit: the ok answer, the `comment_hidden` answer, the conflict answer, the refusal and the local check now all use `update()`.
  - `runner.run`: it sets only `pending`, after the mounted check.
- Finding 4: the 10,000 and 10,001 cases are one `test.each`. Edit `428` is a row of the refusal table.
- Findings 1 and 3: no change, as the brief asked.
- Checks: the full `make test` passed, with the ESLint-config test, at load average 2.9 to 7.7. A first run stopped at the time limit of the background job, while pytest of packet 085 ran. `make e2e-dev` passed (116 passed, 11 skipped).
