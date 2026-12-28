# Packet 143: two flaky live-update Playwright tests

## 2026-12-28: test 1, why the start count comes from the server

- The function `inboxLabel()` in `web/src/InboxLink.tsx` renders "Inbox" for `null` (not loaded) and for 0. So the label cannot tell "not loaded" from "0 unread".
- The old `unread()` read the label at once. In run 52363998527 the label still showed "Inbox" while B had 2 unread rows from an earlier test. The test expected "Inbox (1 unread)" and the page showed "Inbox (3 unread)".
- Options:
  - Wait for a label with a number. It never comes when the count is 0. Rejected.
  - Wait for the first count read of each tab. It needs a request record in both tabs and a guess at which read is the last. Rejected.
  - Read the count from the server with `openJson()`, then wait until both tabs show it. Chosen. It works for 0 and for any other count, and it proves that both tabs loaded the count before the assignment.
- The `openJson()` read is not a read of the notification feed of the client. Test 1 has no feed read record, so the extra read changes no check.
- The helper `unread()` stays for the blocked test. There, each read comes after a check that the page already shows a loaded state.

## 2026-12-28: test 1, why `watchLive()` counts open sockets

- The sign-in page of B opened a socket and subscribed. The call `inboxTab.goto("/inbox")` closed it 52 ms later. Its confirmation still counted in `live.confirmed`.
- So the check `live.confirmed >= 2` can pass with the sign-in socket and the inbox tab, before the other tab subscribed. Then a frame to the other tab was not sure.
- The counter `open` adds 1 at the first confirmation of a socket and takes 1 away at its close. The test waits for `open` to be exactly 2.
- A close handler of a `WebSocketRoute` turns off the default forwarding of the close (Playwright documentation of `onClose`). So each handler forwards the close itself.
- The close to the server goes through a client socket in the page. A client can send only 1000 or 3000 to 4999. So the handler sends any other code, for example 1001 or 1006, as a close without a code. The close to the page keeps its code and reason.
- The blocked test closes its blocked sockets before it sets any handler, so it does not change.

## 2026-12-28: test 2, why a quiet board and a request check

- The hook in `useLiveBoard.ts` starts the column reload 300 ms after a board frame (`REFETCH_DEBOUNCE_MS`). The helper `waitIdle()` reads the Refresh button only, so it sees a reload that runs, not one that is due.
- In step 3, the drop of B in step 2 sends a column frame to A. The call `waitIdle(a.page)` passed in the 300 ms before the reload. The click came at the start of the reload, and the inactive button ignored it (packet 029). The probes below show the exact window. The file `stack.log` shows no move request in the 20 s before the failure.
- The helper `waitQuiet()` is the quiet-board rule of `feedback-timing.spec.ts`: no board frame and no board read for one second, then `waitIdle()`. It is in `manual-support.ts` so `settledPage()` can give it as `quiet()`. The file `feedback-timing.spec.ts` keeps its own copy, because the packet stays inside its files.
- A frame can still come just after the quiet second, for example when the outbox publishes late. So `clickUntilSent()` checks that the click sent the move request within 3 s. Without a request, it waits for a quiet board and clicks again, at most 3 clicks.
- The retry covers only the rule "a click during a board load is ignored". A click that sent its request is never repeated, so the move never runs twice. A click that the board ignores 3 times fails with "clicks that sent no request".
- 3 s for the request: the click handler sends the request in the same event when the board is idle. An ignored click sends nothing at all. So a longer wait only slows the retry.

## 2026-12-28: the probes, and the exact window of test 2

- Probe 1 (test 1): every count read of B answered 3 s late, and B had one unread row before the tabs opened.
  - The old way failed 2 of 2. It logged `before=0 confirmed=2 open=1`. So the label was not loaded yet, and the check of 2 confirmations passed with one open subscription.
  - The new way passed 2 of 2, with `before=3` and `before=7`.
- Probe 2 (test 2, first try): a comment of A on a card sent a column frame to A. Every board read of A answered 1.5 s late. The test waited for `aria-disabled` on Refresh, then clicked.
  - The old way passed 2 of 2. A Playwright click treats `aria-disabled="true"` as not enabled and waits. The card buttons carry `aria-disabled` during background work (`BoardCard.tsx`, `held`).
  - A transition marks the board as working (packet 091). A click is ignored only when it commits between the enabled check of Playwright and the click event. The window is a few milliseconds, which fits a rare flake.
  - A Refresh click was tried first. A user load also makes the buttons inactive, and the old way passed 2 of 2 there too.
- Probe 3 (test 2): the same background reload, and the first click used `force: true`. It skips the enabled check, so the click lands as in the short window.
  - The old way failed 2 of 2 at the wait for the card in To Do, the line 61 failure of CI.
  - The new way passed 2 of 2. The first click sent no request, and `clickUntilSent()` clicked again on a quiet board.
- The probes were temporary edits of the two spec files. The files came back from `HEAD` as soon as each run had built its runner image.

## 2026-12-28: `waitIdle()` stays as it is

- The helper `waitIdle(page)` has no frame record, so it cannot see a due reload. A change there needs the frame record of every caller.
- The other callers are in the PR draft under "Not in this PR". Packet 119 already met the same race in `manual-m1-keyboard-reorder.spec.ts`.
