# Packet 047, review round 3

## Why the purge runs at the confirmed /me answer
- `readColumn()` removes only the entry of the project that the board opens. The entries of other projects stayed with the old account ID.
- The confirmed `/me` answer is the first point where the account is known. `App.tsx` already drops foreign history entries there (PM-33 A). The column purge runs at the same point, before any screen renders.

## Why the focus moves on only from the body
- A failed reload can remove Create task after the form closed. The browser then moves focus to the body.
- The board moves focus to Refresh only when focus is on the body or on the removed button. A user who moved focus elsewhere keeps it.

## Why the board shows the lost-drag notice
- A failed read removes the columns, so the drag hook unmounts. Its cleanup releases the drag gate, but an unmounted component cannot show a notice.
- The board stays mounted, so it wraps the drag state and sets the notice. A denial clears notices by the packet 044 rule, so the board leaves a denial alone.

# Packet 047, review round 4

## Why a failed /me check keeps the column choices
- A failed check, for example a 503, does not say who is signed in. It shows the sign-in view, but it confirms no account change.
- Only a confirmed answer can show that the choices belong to another account. So the purge waits for one. The history purge of PM-33 A keeps its own rule.

## Why the form close checks the body
- The form leaves the page when the create finishes. Focus that was in the form then goes to the body.
- Focus on any other control means that the user moved it during the save. The board leaves it there.

## Why a sorted narrow board has no drag
- With one column shown, a drag can only reorder inside that column. A sort turns the reorder off (KX-11), so the drag can do nothing.
- A native drag that can do nothing still blocks the background loads while it runs. Move to stays as the way to change the column.

# Packet 048, review round 3 (Codex review of 77387ff)

## Why the test holds the task read of B
- The openings of A and B hold the same IDs. Round 2 showed the order of the writes.
- A regression can keep the opening of A and stamp it again after any read of B. That regression gives the same order.
- The test now holds the task reads of tab two after the switch. While they wait, the state of tab two must stay `null`.
- The test releases the reads with the real answer for B, but with Data warehouse as the project. B reads Data warehouse, and the opening of A names Website relaunch.
- So an opening with Data warehouse can come only from the released answer to B.

## Why the hold reads the real answer in the page
- `route.fetch()` reads from Node. Node does not trust the throwaway CA of the run, so the read fails.
- The hold reads the answer with `fetch()` in tab two, with a test header. The route lets that read pass, and the evidence does not count it.
- The constructed answer carries `Cache-Control: no-store`, so the caching check stays meaningful for the real answers.

## Why only 200 answers count
- An error answer of the task read does not load the task, so it cannot write an opening. The evidence records the status of each answer, and only a 200 answer counts.

## Why the hidden-ID check reads the decoded query
- A board return query such as `project=<ID>` names a project. The query passes `URLSearchParams`, which decodes each key and value. The check decodes once more and ignores the letter case.
- Addresses get no hidden-ID check. An address of an entry of A legitimately holds the IDs of A, and DEC-29.5 allows IDs in addresses.

## Why the write log has phases
- Without a session, the check accepted an opening of A after the purge, when a later write cleared it again.
- Each case now splits its log into three phases:
  - the writes of A
  - the signed-out writes, from the purge
  - the writes of B, from the sign-in of B.
- The signed-out phase starts at the purge write, not at the sign-out action. A navigation of A before the purge legitimately carries the account of A.

## Why the account read checks its status
- An error answer of `/me` gave `undefined` as the account, and the account rule then checked nothing. `currentAccount()` now requires the status 200 and a full ID.

## Why `make e2e-clean` did not run
- The run removed every container, network, volume, image tag and folder of its own. No `pm-app-e2e-*` container was left.

# Packet 048, review round 4 (Codex review of a5f0374, final round)

## Why the changed answer moved into its own case
- Round 3 changed the project of the answer in the packet 034 case. B then returned to Data warehouse, so the case no longer checked the board of packet 034.
- The packet 034 case now gets the real answer. It checks the board of B exactly: the path of Website relaunch, no query and the state `{account: <B>}`.
- The new case keeps the proof of round 3: the opening of B names Data warehouse, so it comes from the answer to B.

## Why the reads go in order
- Round 3 released every held read at once. So the run did not show what the old read from before the purge does when it ends late.
- Each held read now has its own release. The reads after the purge go first. The old read goes last, and the writes, the state and the view must stay the same.

## Why the test waits for a stable view before the old read
- The first round 4 run failed: the view gained the assignee picker of B after the snapshot. The picker comes from the own read of B, not from the old read.
- The test now waits for the picker and for the same view over two reads, 250 milliseconds apart. Then it releases the old read.

## Why F4, F5 and F6 stay open
- David made round 4 the final round and moved F4, F5 and F6 out of it. The PR draft lists each one under "Open Risks" and "Follow-ups".

## Why three animation frames and no timer
- The repository test `test_tests_use_roles_and_no_sleep` forbids `setTimeout` in `e2e/tests/`. The first wait after the old read used a timer of 0 milliseconds.
- Three animation frames replace it. Tasks that the old answer queues run between the frames.

# Packet 049, tests for built behaviour (DEC-47.6)

## Why two levels for AT-96 and AT-139
- The server decides the placement, so an API test proves the rule. The board decides which neighbours and which body it sends, so a Vitest test proves that part.
- A Vitest test alone uses a stub API. It cannot show the bottom placement of AT-139 or the placement between hidden cards of AT-96.

## Why AT-07 uses the "contributor" user
- The access fixture makes this user a member of Platform and Legacy, not of Data. A task of team Data is then a task of another team.
- The test reads the memberships before the write. A fixture change that adds Data fails the test, so the test cannot pass by accident.
- The move part of AT-07 already has a test (`test_who_moves`). The packet does not repeat it.

## Why AT-05 runs once for each assignee
- A lead rule can protect the first assignee or give the first assignee more rights. Each case lets one assignee remove the other one, so both directions are tested.
- The add order is not the name order. A lead hidden behind the name order of the list fails too.

## Why no expected failure
- Every new test passed on the first run against the code on `main` (`dfc61a1`). The built behaviour matches the six bullets, so no test needs `xfail` or `it.fails`.

# Packet 049, review round 2

## Why each write is followed by a check of its effect
- A Codex review showed that a status code alone can hide a no-op. The API answers 200 for the removal of an absent assignee.
- So every write now has a check of the stored row: the title, the column, the assignees or the ranks.

## Why A is reordered on both boards before the removals
- In round 1, A kept its creation ranks. A removal that reset the ranks to the creation ranks then passed.
- Now A sits between two cards on each board, so a reset or a move to the bottom fails the test.

## Why AT-05 uses a task of team Data
- In round 1, the second assignee was a Platform member, and the task belonged to Platform. A rule for "the first assignee or a team member" passed both cases.
- With team Data, neither assignee is a team member. Only the add order differs between the two assignees.

## Why the AT-139 API test is gone
- `test_task_drop_api.py::test_sorted_drop_goes_to_bottom` (packet 044) already sends a move with no position from a sorted board. It checks both boards and both views.
- The API gets the same request from a sorted drag and from Move to. The round 1 test repeated it, so round 2 removes it.
# Packet 050, atomic Increment 2 catalogue (DEC-47.10)

## Why the catalogue is in docs/acceptance/
- DOC-01 and DEV-03 name atomic acceptance cases as a derived item. They are not a requirement document, so they are not in `docs/requirements/`.
- A review record in `docs/reviews/` describes one commit and decides nothing. The catalogue is the input of the acceptance run, so it is not a review record.
- The new folder takes the default line endings. `.gitattributes` and its repository test do not change.

## Why the 03 access tests come from the review record
- 03 has no planned increment column, and the 06 index shows "—" for 03 tests.
- The review record, section 6.2, names a source for each access test with an Increment 2 part. The catalogue takes those 22 tests and updates the evidence for packets 028, 043, 044, 045 and 047.
- Q1 asks David to put the planned increment of each 03 test in the 06 index.

## Why some cases split into two
- TEST-01 asks for one expected outcome for each case. An AT-106 run where the write commits first has two checks: the write stays, and the next request is denied. Each check is its own case.

## Why the counts come from a script
- The rows are too many to count by hand. The test plan gives the script. It also checks that each cited pytest function and each Vitest or Playwright title exists on main.
- The first script run found two parametrised titles that the catalogue gave with fixed values. They now use `%i` with the case in brackets.
- Two cases of the first draft had the evidence "Gap", but tests on main cover them. They are AT-96.8 (the reload notice after a rejected reorder) and AT-98.11 (unique project display numbers). The gap count is 13.

# Packet 050, review round 2 (Codex review of 8d9898e)

## Why AT-106.7 expects a commit
- The owner moves the task. AC-15 gives that authority to owners and administrators, not to grantees. So a grant removal cannot stop the move.
- `test_at106_grant_removal` asserts the commit in both orders. A case must not claim a rejection that no test proves. Q6 asks David how AT-106 treats a grant removal.

## Why some parts wait for a decision
- DEC-47.5 moves only the export part of AT-130. No decision moves its team board and project page samples, or AT-95 bullets 5 and 6.
- A deferred row needs a decision. These parts are in section 10.1 instead, as an Increment 2 acceptance dependency.

## Why a split case takes the next free ID
- Reviews and the acceptance record cite case IDs. A renumbering breaks them. The checker accepts the IDs 1 to n in any order.

## Why the checker reads the commit
- A test that exists only on a branch is not evidence on main. `git show dfc61a1:<path>` reads the file as main had it.

# Packet 029, live project board

## Why one connection for the whole session, not only on a board
- The 4001 close is the signal that clears a background tab at once (AT-108, the live parts). A tab on My tasks or a task page needs it too.
- Packet 030 and packet 032 add their subscriptions to the same connection.

## Why a 4001 close reuses the resume path
- Packet 034 round 3 built the resume path: a new boundary, the hide with `flushSync` before the next paint, then `/me`.
- The `/me` path already holds the purge, the account switch, the history account and the column choice purge. A second purge path can drift from it.
- A session that ended never becomes valid again, so a 4001 always ends the session of the tab. The `/me` answer then decides between "signed out" and "another session".

## Why the live client drops its work before it reports the end
- The board drops its debounce timer, its held reloads and its queued reads first (a new view generation). Then the app hides the tab.
- So no queued refetch goes out after the session end (AC-29 rule 4, RT-07). A web test holds one reload in flight and queues another, then sends the 4001: no second request goes out.

## Why the board loads again after every `subscribed`
- The server sends events only after the subscribe snapshot (packet 028, cutoff). A board load that started before `subscribed` can miss a change that committed between the two.
- A load after `subscribed` misses nothing. It costs one more board read when a board opens. It also is the reconnect refetch of RT-07.

## Why every live reload waits during any drag
- RT-02 and ARCHITECTURE.md 6.6 hold the reloads that affect the dragged card. A reload of another column can still move the drop target under the pointer.
- KX-09: "Do not ... move cards underneath an ongoing drag." Holding all reloads is the simple rule that meets both.

## Why the 300 ms window does not restart
- A window that restarts on each frame never ends under a steady stream of frames. RT-01 needs the change within about 1 second.

## Why the departure notice names no task
- A card can leave because the user can no longer read it, for example after a project-link move. AC-29 rule 3: the client removes that data. A notice with the display ID shows it again.

## Why a 4003 close does not reconnect at once
- The server closes the oldest connection of a session when the eleventh opens. With 11 tabs, each reconnect pushes out another tab, which reconnects in turn.
- The client reconnects at the next `visibilitychange` to visible or `online`, so the tab that the user looks at takes the slot.

## Why the client closes its socket at `pagehide`
- Chromium does not keep a page with an open WebSocket in the back-forward cache. The AT-108 restored-tab cases need the cache.
- A restored page sets the session to "loading", so the app opens a new client after `/me`.

## Why the screen 401 case keeps the focus check
- The case tests the order of a screen 401 and the `/me` 401 at a focus. With a live channel, the 4001 ends the session before the focus, so the order never happens.
- The case routes the live connection to a silent Playwright mock (`routeWebSocket`). The tab then models a tab without live delivery, for example on a network that blocks WebSocket. AC-29 rule 9 still covers the view that it shows until the focus.

## The close code of a server restart
- Uvicorn closes an open WebSocket with 1012 when the process stops (`api/tests/test_live_restart.py`). The client reconnects on every code except 4001 and 4003, so the test asserts only "not 4001".

## Backoff values
- ARCHITECTURE.md 6.8 (P): "Exponential backoff with jitter, 1 to 30 seconds". Retry k waits a random time between half and all of min(30 s, 2^k s), at least 1 second. The first frame of a connection resets k, because it proves that the server accepted `hello`.

# Packet 029, review round 2

## Why a 4001 unmounts the screens instead of hiding them
- A hidden screen keeps its request queue. A queued full read takes the new view generation when it starts, so it can send while `/me` waits (finding 1).
- An unmount closes the request gate of every screen in the same event task. The last user stays known, so `/me` still decides between a purge, an account switch and a fresh mount.
- The cost: the same user in a new session loses unsaved text. A session end discards it under AC-29 anyway.

## Why the session signal holds no data (PM-108 A)
- A receiver must not trust a message: another script of the same origin can post on the channel. So any message only starts the purge and the `/me` read, which the server answers.
- A tab posts only when it leaves a signed-in state. A receiver that is already signed out ignores the signal. So the posts end after one round.

## Why a 403 from /me counts as a session end
- PM-108 A names it. When a tab keeps its session on a 403 and posts the signal, each read of a sibling starts the siblings again.

## Why background work uses aria-disabled
- A disabled button loses the focus, and the browser moves it to the page body (finding 7). `aria-disabled` keeps the focus and tells a screen reader that the control is inactive.
- A user action still disables the controls, as packet 013 built. Only the queue knows which unit is background work, so the queue tracks both counts.

## Why an incomplete column gives no departure notice
- After a reload, a card can be missing from the loaded range because it moved after the range, not because it left (finding 6). The client cannot tell the two apart without another read.
- A `task.left_board` frame is the server saying that the card left, so it always counts.

## Why the options wait for a readable board
- After a purge, the reload can be a denial. Options of a denied board are of no use, and their read only gives another denial.

## Why the session channel closes at pagehide
- The first round 2 run of `make e2e-dev` failed three back-forward cache cases. Chromium gave the reason `BroadcastChannelOnMessage`: a cached page whose channel receives a message leaves the cache.
- The channel now closes at `pagehide`, as the live socket does. A restored page opens it again before its `/me` read.

## Why the evicted-tab case opens plain sockets
- The first version opened eleven board tabs. In one run, Chromium never started the navigation of the eleventh tab, and the page stayed blank.
- The case now opens ten plain sockets from a second tab of the same session. The server counts them toward the session limit, so the board tab is still the oldest and closes with 4003.

# Packet 029, review round 3

## Why one gate and one token
- Findings 1, 2, 3 and 5 are one fault: work of an old connection, access state or session runs after the change.
- The session gate closes in the same call that learns of the end. React commits the unmount later, so an unmount alone leaves a gap.
- Each queued unit carries the access generation, and a live unit also the connection generation. A unit checks its token when it starts, and a write checks it again when it answers.

## Why a 4001 purges before /me
- A 4001 is a confirmed end of the session. The same user then signs in to a new session, so the search term and the stored state of the old session go (finding 3).
- The epoch advances at the 4001, so a late 401 of an old screen no longer matches the current session.

## Why a fresh document posts session-changed (PM-109 A)
- A sign-in of B in a fresh tab ends the session of A on the server. A tab of A after a 4003 has no socket for the 4001, and a fresh document does not know A.
- So every fresh document posts at its first confirmed user. A sibling with the same user mounts its screens again. The cost: an open create form of the sibling loses its text.

## Why the departure check reads the API
- A missing card can sit after the loaded range, or in a column that the client did not reload yet (finding 7). Only the server knows whether the card still matches.
- The check reads the task, then the pages of its column with the board filters. It stops at 10 cards and 5 pages, and then it gives no notice.

## Why positional buttons use aria-disabled
- A live reorder can make the focused card first. A disabled Up button then loses the focus (finding 8). `aria-disabled` keeps the focus and tells a screen reader that the button is inactive.
