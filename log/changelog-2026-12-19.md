# Packet 063, round 2 (Codex review of db19ee3)

## Why a stub answers every matching write
- `holdRequest()` held the first matching request and passed later ones to the server. So a second write of a denied action reached the server, and the comment of `deny()` was false.
- Every matching request now gets the same answer, and `count()` counts them. Each test that expects one write checks that `count()` is 1. The denied tests then read the stored state of all six actions.

## Why the conflict tests read the write itself
- The alert text alone does not prove a conflict. A 403 or a network failure gives other texts, but a later change of the messages can hide the cause.
- The tests now check the stale value in the write and the status 409 of the answer. The stale value is the old revisions, the column `todo` or the old `If-Match`.
- The read recorder runs until the write reaches the test. A read of B before its write makes the card current, and then the attempt is not stale.

## Why the pending check counts the controls
- `every()` returns true for an empty list. A card that lost all its buttons during the write passed as "all disabled".
- The test counts the buttons before the action. Each sample must keep that count, and all buttons must be visible and disabled.

## Why focus on the page fails and the losses are test.fixme
- Manual M1 says "The focus is always visible" and "The focus stays visible". A check that only notes a focus on the page is weaker than the manual step.
- `focusAfterAction()` and `tabTo()` now fail on the page. `tabTo()` accepts the page only when the focus leaves the page after its last element.
- Four known losses need application code. Each one is a separate `test.fixme` case in `manual-m1-focus.spec.ts`. A run without the fixme failed each one.

## Why the second announcement is test.fixme
- The status region of the editor shows "Changed by owner." after the first change of A. The second change of the same user keeps that text, so the region does not change.
- A MutationObserver in the page found no change of any status region after the second change. A screen reader announces a live region only when its content changes.
- `manual-m4-announce.spec.ts` holds the check as `test.fixme`. The main M4 test keeps the politeness, text and focus checks of step 6.

## Why the Save conflict reads the page heading
- After a 409, the editor sets its base to the current task, and the page reloads the task. So the "Current values" list of the form, which lists differences from the base, stays empty.
- The page heading shows the title of A, and the field keeps the draft of B. This meets "The current values are shown. Your changes are kept."

## Why the pointer flow of M7 checks the clicked element
- In the pointer flow, a script focus after a click does not match `:focus-visible`. So the keyboard rule "a visible focus" does not apply.
- The test records the control of each click in the page. After each change of A, that control must still be the same element in the document.
- The own reorder of B disables its buttons and loses the focus (the known gap), so the focus itself is not the check there.

## Where the pytest folders go
- The brief asks for a `--basetemp` under the worktree. `.pytest_cache/` is ignored by git, so the runs use `.pytest_cache/p063/<run>`.

## Run time of round 2
- The final `make e2e-dev` took 9.6 minutes of Playwright, against 3.6 minutes before the packet. The increase of 6.0 minutes is more than the 5-minute limit of the brief.
- The host ran parallel e2e jobs at the same time, with a load average of 8 to 11. The unchanged tests took 4.92 minutes, against 3.44 minutes before the packet.
- The new projects took 4.37 minutes, against 2.95 minutes in round 1. Round 2 adds a second user to the inbox scan, Tab navigation in M3 and more API reads.

## A live run of packet 066 removed by this packet
- The final `make e2e-clean` of round 2 went out in the same tool batch as the check of running containers. So the clean did not wait for the check.
- The check listed a live run of the packet 066 worktree (`7c40ad963a40`), and the clean removed it. Packet 066 must rerun that `make e2e-dev`.
- From now on, the check runs on its own, and the clean runs only after a check that lists no other run.

# Packet 063, round 3 (Codex review of 8317c68)

## Why make e2e-clean left the routine recipe
- In round 2, `make e2e-clean` removed a live run of packet 066. The command removes every `pm-app-e2e-*` project on the host.
- A normal `make e2e-dev` removes its own stack. So the routine recipe needs no clean. The clean is now a recovery step, after a separate check of the running stacks.
- In round 3 this packet ran no `make e2e-clean`. After each run, a separate check listed the stacks, and no stack of this packet remained.

## Why the recorders start before the first action
- A sampler that starts after the action can miss a short state between the action and its first sample. The held drag case started after the second drag.
- The recorders of the live regions and of the board columns are MutationObservers in the page. They start before the action and record every change.

## Why the held cases reload before the last count
- A count before the release cannot see a second write that the page sends after the answer.
- After the confirmation, the test loads the page again and then checks that the count is still 1.

## Why the pointer flow of M7 clicks the filter toggle
- The own reorder of B disables the reorder buttons during the write, and the focus goes to the page. That is the known gap of question 1.
- So B clicks the filter toggle before each change of A. The toggle stays enabled, keeps the focus, and has no effect on the cards.

## Why the M7 pointer test has four cards
- The M7 row of the manual script says that To Do holds four cards. "Bottom" puts the card fourth, and one "Up" returns it to third.

## Why the axe-core version is checked against a range
- The adapter `@axe-core/playwright` 4.14.1 records `axe-core` `~4.14.1`. The old guard accepted any 4.14 version, also 4.14.0.
- A small parser of exact, `~` and `^` ranges is enough for this lock file. Any other form fails, so a new form needs a review.

## The flake of the first round 3 repeat
- One of 5 repeat runs failed the held Top case in its precondition. A board load was still running, and a load disables every card button by design.
- `readyControls()` now waits for an idle board before it counts. The rerun of the 5 repeats passed with no flake.

## Run time of round 3
- A watcher listed the running e2e stacks every 30 seconds. During the final runs, only the stack of this packet ran.
- The final `make e2e-dev` took 6.7 minutes of Playwright. The projects `manual-sessions` and `axe` alone took 2.96 minutes.

# Packet 063, round 4 (Codex review of b0dfbaa)

## Why the spec commit moved without a new base
- AGENTS.md asks for the spec first. The spec commit came after the dependency, runner and test commits.
- `origin/main` moved to `3073441` (packet 062). A rebase onto it changes the base too, and packet 062 changed the same log file. The brief allows only the reorder.
- So the reorder kept the base `8eb6ac7`. The tree of the final commit stayed the same (`d5b069f`), with no conflict.

## Why the recorders read added and removed nodes
- A new status region has its parent as the mutation target. The old recorder looked only at the target, so it missed the insertion.
- A detached node keeps its text. So the recorder reads each added and removed node, and the old value of changed text. A message that shows and goes in one batch is still recorded.
- Three negative controls on a static page prove each case.

## Why each activation checks the focus at once
- A focus loss after an activation passed when the next Tab found the next control from the page. `press()` now checks the focus right after the key.
- `tabTo()` starts from the page only at a named boundary: a page load, a navigation or a known gap. The first run found three new gaps.
- The pending create has the cause of question 1. A write disables the focused button, and Chromium takes the focus away.

## Why M2 and M3 use the set-up layout
- The manual script starts M2 and M3 from the set-up board, with In Progress, Blocked, Done and two Data cards. The tests now seed that layout.
- M2 checks every column at the end. M3 checks the Done count and the Blocked count under the filter Data.

## A README edit that emptied the file for a moment
- A script error emptied `README.md` before the write. The file had no other change, so it came back from HEAD before the edit ran again.
