# Packet 030, live task page and the open-editor notice

## Why packet 030 adds a migration
- Section 030 of the spec 025 build plan has two "Migration:" lines: "none" and "`task.change_revision`".
- DEC-45.9 (C) decides: "Packet 030 adds the column." The first line is a left-over of the first draft.
- Migration `0010` adds the column with a constant default. PostgreSQL 17 stores that default in the catalogue, so the upgrade rewrites no table. It still takes a short `ACCESS EXCLUSIVE` lock on `task` and waits for open transactions on it (round 3).

## Why a counter and not the activity
- `occurred_at` of an activity entry is the transaction start time (`now()`).
- `test_late_commit_still_raises_the_counter` shows the problem on PostgreSQL 17. A write starts, waits for the task row and commits after the editor read. Its entry sorts before the editor read.
- The counter rises in the `UPDATE` that holds the task row lock. So it rises in commit order, and the editor sees the late change.

## Why the project-link change raises the counter
- Spec 025, section e, lists the move, the edit, the team change and the assignee changes. Packet 043 added the project-link change later.
- DEC-45.9 says "raised under the task row lock by every change". The link change shows on the task page, so it raises the counter too.
- The link change runs through `_apply()` in `edit.py`, like the edit and the team change. One line covers all three.

## Why `updated_by` is a separate read
- `card_statement()` serves the boards and the search. A join of `user` there adds cost to every board read.
- `read_detail()` reads the name in the same snapshot with one primary-key read. The name is the current profile name, as for the activity actor.

## Why an `error` at subscribe reloads and does not purge
- The client maps every `error` code to one kind. The code `limit` (50 subscriptions) is not an access loss.
- A purge discards the unsaved text. So the page reloads, and a not-found answer then closes the editor (RT-03 exception).
- A real access loss on an open subscription arrives as `subscription.closed {reason: access}`. That frame purges at once.

## Why the editor closes in render
- A purge or a not-found reload makes the task null. `TaskDetail` then sets `editing` to false in the same render.
- So no frame shows the editor without its task, and the notice comes in the same commit.

## Why the purge also advances the load counter
- The reload after the purge already drops older reloads (the newest load wins). The mutation run confirms that the test still passes without the line.
- The line stays, so `purge()` is correct without a following reload. A later caller can call it alone.

## Why the 029 test of an unknown frame type changed
- `live.test.ts` used `task.changed` as the example of a frame type of a later packet. Packet 030 makes it a known type.
- The two tests now use `notifications.changed`, a frame type of packet 032.

# Packet 030, review round 2

## Why one helper purges on every not-found answer
- Round 1 purged only on `subscription.closed`. A 404 of a reload waited for the other read, and an activity 404 kept the task.
- A 404 of any read or write of this task means one thing: the user can no longer read the task.
- `lose()` calls `purge()`, then sets the not-found answer. So the `subscription.closed` path and the not-found path share one code path.
- `purge()` raises the access generation. A write that started before it then changes nothing when it answers.

## Why the project-link write keeps its 404
- The link route answers every denial with the missing-task answer (DEC-37.8). A readable task can get it.
- A purge discards the draft, and RT-03 forbids that while the task is readable. So the reload after the answer decides.

## Why the error code goes to the handler as a second argument
- The board of packet 029 needs no change. Its handler ignores the argument.
- No frame changes. The server already sends `error {sub, code}` (spec 028). This is a client change only.

## Why the API tests use a third writer
- The creator was also the writer. A reload that kept the actor of the create passed the check.
- With the administrator as the writer, `updated_by` must name the actor of the late commit.

## Why AT-100 checks the rise of the counter
- Round 1 left the counter out of the comparison. A hidden write that raised the counter of the shown task then passed.
- Each run now reads the counter first and requires a rise of exactly one, the visible edit.

## Note on the shared `.venv`
- In round 1, one background command ran `make e2e-clean` before it set `UV_NO_SYNC=1`. That plain `uv run` re-pointed the shared `pm_app.pth`.
- Round 2 sets `UV_NO_SYNC=1` on every Make target.

# Packet 030, review round 3

## Why one callback ends every purge
- Round 2 shared `purge()` for the data. But only the `subscription.closed` path replaced the notice, and only the live handlers dropped the window.
- So `purge()` now calls one callback of the page. `TaskDetail` sets it, because it owns the notice, the alert and the live hook.
- The callback lives in a ref. `useTaskPage` runs before `useLiveTask` in the render, so the ref joins them without a new hook order.

## Why the migration documents name a lock
- `ALTER TABLE ... ADD COLUMN` takes an `ACCESS EXCLUSIVE` lock on `task`, also with a constant default. It is short, but it waits for open transactions on `task`.
- The round 1 text said "no new lock". That was true for the task writes only, which reuse their row locks.

## Why the ETag test uses its own task
- `test_each_write_raises_by_one` checks the exact counter after each write. A save with `If-Match: 2` there changes every later value.
- A separate test makes the detail revision and the counter differ, then checks `ETag` and `If-Match`.

# Packet 030, review round 3 fix

## Why the purge keeps the editor notice
- After `subscription.closed`, the page purges and the open editor closes with its own notice. The reload then gets a not-found answer and purges again.
- The second purge replaced the editor notice with the shorter text. A screen reader can miss the first notice.
- Both texts name no task. So the purge keeps the editor notice when it already shows.

# Packet 032, live notifications and the polling fallback

## Why no server code changes
- Spec 025 names three writes that publish `notifications.changed`: the assignment, Mark read and Mark all read. The purge of packet 031 is a fourth.
- Each one is on main and adds the event through the collector of `run_protected_write()`, so the outbox row commits with the write.
- Existing tests prove each one (`test_outbox_events.py`, `test_inbox_api.py::test_mark_read_event`, `test_inbox_api.py::test_mark_all_read`, `test_live_purge_invalidation.py`).

## Why one feed in the App
- The unread count shows on every screen, so the subscription cannot live in the inbox page.
- The feed returns a number that rises on each reload. The count and the open inbox read it, so one subscription serves both views.
- The feed runs only while the user bar shows the inbox indicator. A Portfolio viewer has no inbox, and the server refuses the topic for this role (AC-21).

## Why "live" needs the confirmed subscription (superseded in round 2)
- Packet 029 names the client state `open` as the input of the polling rule.
- An open connection with `error {code: limit}` on the user topic delivers no notification. With the state alone, the client then has neither live delivery nor polling.
- So the feed is live only when the connection is open and the server confirmed the user subscription.
- A refused handshake opens and closes the socket at once. With the state alone, each attempt restarts the 60-second interval. The confirmation stays false during these attempts, so the interval does not restart (`NotificationLive.test.tsx`, "failed reconnect attempts").

## Why the access closure reuses the inbox denial
- Packet 031 round 4 already has a denial for a `403` of the inbox. It removes the count and the rows at once and reads `/me`. When `/me` answers, the inbox comes back.
- `subscription.closed {reason: access}` and `error {code: not_found}` on the user topic mean the same: the inbox check failed. So they call the same denial.
- The brief forbids new session logic. The denial adds none.

## How the idle clock stays unchanged
- The web client has no idle timer. The server alone moves `last_user_activity_at`, and only for a successful `interactive` request with `X-PM-Interaction: user` (packet 007).
- Every feed request is `background`, so it sends no marker. The Vitest cases check the headers.
- `api/tests/test_inbox_poll_activity.py` sends the two poll requests as the client does and checks that the clock stays the same. Its control sends the inbox read with the marker, and then the clock moves. So the test would catch a client that sends the marker.

## Why the Vitest timing cases advance the clock in `act()`
- A reload sets React state. The count request starts in an effect after the render.
- Outside `act()`, React renders later than the assertion. `advance()` wraps `vi.advanceTimersByTimeAsync()` in `act()`, so the render and the request happen inside the step.
- The setup runs with real timers, as in `BoardLive.test.tsx`. A case fakes the timers before the interval that it measures starts. A drop of the connection or a hidden page starts that interval.

## Why the E2E case uses the Playwright clock
- Spec 025 and the E2E harness have no test-only polling interval. A real 60-second wait makes the case slow, and the e2e stack has a short idle limit.
- `BrowserContext.clock` (Playwright 1.65) fakes the timers of the page. `runFor()` fires each timer in the range, so two ticks in 120 seconds prove the interval of 60 seconds. The production code runs unchanged.
- The test closes every WebSocket of B while the socket is blocked. Each close starts the `/me` check and the backoff of packet 029, as a blocked network does.


## Why the unknown-frame tests of packet 029 changed again
- Packet 030 changed the example of an unknown frame type to `notifications.changed`. Packet 032 makes it a known type.
- The two tests now use `comment.changed`. No frame of Increment 2 has this type.

## Why the E2E project names hold no task title
- The AT-108 cases collect the task titles that user A can read. A page of the viewer must not hold any of them.
- The viewer can read the names of organisation projects. The first version named the project after its first task title, so the project list of the viewer held a task title. Four AT-108 cases failed on this text.
- The project names now hold a label and the run ID only.

## Why the blocked E2E case reads the count through the API
- `tests/test_e2e_runner.py` forbids fixed waits in the Playwright files.
- The case needs to show that the row is absent before the next tick. The paused clock runs no poll and the socket is blocked, so nothing can bring the row. An in-page API read shows that the notification is on the server. The absence check then needs no wait.

# Packet 032, review round 2

## Why the polling input is the connection state only
- Spec 025 section f polls when "the live connection is not open". Packet 029 names the client state as that input.
- Round 1 also counted a pending or refused user subscription as not live. That goes beyond spec 025, so round 2 removes it.
- The open connection with `error {code: limit}` is now a gap: no live notification and no poll. The spec records it as a Follow-up for spec 025 and ARCHITECTURE.md 6.6.

## Why one kept time of the last reload
- Round 1 reloaded at once on each return to a visible tab, also seconds after a poll. RT-04 and NT-03 say "at most every 60 seconds".
- The feed now keeps the time of the last reload in a ref. Every reload sets it: a frame, `subscribed`, `view.refetch` and a poll.
- The polling timer counts from that time. A restart never brings a poll forward and never postpones it past 60 seconds after the last reload.
- This also answers the round 1 concern about refused reconnects that open and close at once. Each flip restarts the timer from the same kept time.

## Why one rule for the indicator and the feed
- A resume hides the signed-in content, also the inbox indicator, until `/me` answers. Round 1 still polled then.
- `inboxIndicator` decides when the indicator renders. `inboxIndicatorShown` adds the resume. The feed subscribes on the first and polls on the second, so the two cannot drift apart.
- The subscription stays open during a resume. A resume therefore sends no `unsubscribe` and no new `subscribe`.

## Why the refresh reads past the old bottom row
- Round 1 stopped when the refresh held the old row count. With 50 rows on one full page, a late row just below the old bottom row lands on page two and stayed hidden.
- The refresh now reads until it holds the old bottom row and one row after it. A late row next to the old bottom row then shows. Time plays no part (spec 025 section f).
- When the old bottom row is gone, for example after Mark read in the Unread filter, the reads end at one page more than the old row count. Without this bound, the refresh can read the whole inbox.
- The packet 031 test of a full page now shows the late row at once instead of after Load more.

## Why the feed is a component
- AC2 names `useLiveClient()`. The App created the client with `useLiveSession()` and passed it in directly.
- `NotificationFeed` renders nothing. It sits under `LiveContext.Provider` and calls `onReload`, which adds 1 to a signal of the App. So it uses the same shared client, with no new session logic.

## Why the Vitest timing cases changed
- The feed counts from `Date.now()`, so the timing cases fake `Date` too.
- `mark()` sends `view.refetch` under the fake clock. That sets the last reload at a known time, so a case can check 1 ms before and at the 60-second mark.
- A polling timer that started under real timers never fires on the fake clock. A case therefore starts its timer on the fake clock, through a drop or a quick resume (`resumeOnFakeClock()`). The mutation runs showed two cases that passed for this reason before the fix.

# Packet 032, review round 3

## Why the refresh keeps the user range
- Round 2 showed every row that the refresh read. The refresh reads past the old bottom row, so an unchanged inbox grew by up to one page on each refresh. The next refresh then read one page more.
- The user range is the first page plus each Load more. A refresh shows the rows up to its old bottom row, also the late rows inside it.
- The refresh records the first row after the range that it read, the boundary. A later refresh shows the rows between the old bottom row and the boundary. These are late rows next to the range (AT-64.13).
- The rows from the boundary on are look-ahead rows. They do not show, so an unchanged inbox shows the same rows and sends the same list requests on each refresh.
- When the old range held the whole list, no row was after it. Every row read after it is new, so all of them show. The packet 031 tests need this.

## Why the boundary is unknown after a load
- A first page and a Load more end the range at the last row of a page. The client does not read the next row then, so the boundary is unknown until the first refresh.
- Without a boundary, a late row next to the old bottom row looks the same as an old row after it. The refresh then shows neither. Load more shows the late row first, because its cursor anchors on the old bottom row.
- A connected inbox runs its first refresh right after the load, on `subscribed`. So the gap is short. The round 2 test that expected the late row after the first refresh changed for this reason.

## Why the kept cursor can anchor before the last shown row
- The server anchors a cursor on a row ID, and the client never builds a cursor. A late row shown after the old bottom row has no cursor of its own.
- The kept cursor is the one whose anchor row is the latest shown row: the end of a read page, or the old cursor. Load more then reads after that row and merges by ID. It skips no row and repeats no row.
- When the old bottom row is gone, the range ends at the end of the read page that holds the old row count. That page has its own cursor, so the cursor matches the last shown row.

## Why the reads past a present bottom row have no cap
- Round 2 also ended the reads at one page more than the old row count when the old bottom row was the last row read. Then a late row just below it stayed hidden after 50 newer rows.
- The cap now applies only when the old bottom row is absent. While it is present, the reads go on until a row follows it or the cursor ends.

## Why the purge has no browser end-to-end case
- Spec 031 asks packets 028 and 032 for an end-to-end check of the purge invalidation on a connected browser inbox.
- The Playwright runner is a separate container on the stack network. It has no PostgreSQL client, and the e2e package has no `pg` dependency. It cannot run the `notifications-purge` operator command, which needs Docker on the host. The API runs the purge only at start-up and every hour.
- So a running test cannot age a row past 90 days or start the purge. Each way to do it needs a new channel between the runner and the host script, a test-only route or a new dependency. The brief allows none of these in this round.
- The server part is `test_purge_reaches_connected_inbox` (packet 028). The client part is a Vitest case. The test plan and the PR draft record the gap as a Follow-up.

## Why the timing tests use their own 60 seconds
- The tests used the production constant. A wrong constant then still passes them. The tests now use `60_000` and check 59,999 ms and 60,000 ms.
- In the Playwright case, the first poll is not aligned to a step. The Playwright clock fires the poll timer inside `runFor`, but React renders and sends the count request only after `runFor` returns. So the request time is not the poll time.
- The case therefore steps the paused clock and lets the page run its `MessageChannel` tasks between steps. A `fetch` wrapper, set in the page by the test, counts the count reads. The case finds the next poll to the millisecond and then checks 59,999 ms and 60,000 ms.

# Packet 032, review round 4

## Why one range rule
- David answered PM-125 B on 2026-12-15: replace the range state of rounds 2 and 3 with one rule.
- When a page loads, the client saves the first row after the loaded range, the row that Load more shows first. A refresh reads to that row with no page cap and shows every row above it.
- Codex finding 1: the round 3 cap hid a late row after 51 or more new rows. The rule has no cap.
- Codex finding 2: round 3 learned its boundary at the first refresh, so a late row that committed before it became the boundary. The rule learns the row at the load.

## Why the load sends one more request
- The client can only know the row after the loaded range when it reads it. The page answer holds a cursor, not the next row.
- So the load and each Load more read the next page in the background, with the existing request and cursor. No new route, query or server change is necessary.
- Six packet 031 tests count requests to the cursor URL or expect a late row only after Load more. They now count the background read, or show the late row at once, as the rule says.

## Why a refresh with no old rows shows one page
- A 404 on Mark read can remove the only shown row. The saved row is then the first row of the list, and no row is above it.
- With no loaded range left, the refresh shows one page, as in rounds 2 and 3. The packet 031 test of this case still passes.

## Why the poll timer checks again when it fires
- Codex finding 5: the connection can open, or the tab hide, before React runs the polling effect again. The old timer then still sent.
- The timer now checks the client state and `document.visibilityState` when it fires. When either fails, it sends nothing. The state change restarts the effect.

## Why the browser purge case stays a gap
- David answered PM-126 A on 2026-12-15: the browser end-to-end check of the 90-day purge is an accepted gap.
- The evidence of packet 032 is the packet 028 server test and the Vitest case with an injected frame. A later test-harness packet adds the browser case.

# Packet 032, review round 5

## Why a skipped poll checks again after 1 second
- Round 4 made the timer send nothing when the connection was open or the tab hidden at fire time. It then set no new timer.
- Codex finding 1: the socket can open and close again before React hears of it. React then never restarts the polling effect, and polling stops while the socket stays down.
- The timer now checks again after 1 second. A state change that React hears still restarts the effect and clears this timer.

## Why the count and the inbox check the poll again
- Codex finding 2: a poll sets React state, and the count and the inbox start their requests in effects after the render. The socket can open in between.
- A poll therefore passes a guard with its reload. The App keeps the guard of the last reload. The count and the inbox call it when their requests start. A live reload has no guard.
- The poll still counts as the last reload, so the next poll comes 60 seconds later.

## Why the docs changed
- Codex findings 4 and 5: the request count did not cover a refresh that reads to the end of the inbox, and AC8 still described the round 3 rule.


# Packet 033, live acceptance measurement

## Why A saves with fetch and not with the board buttons
- The live update delivery row starts the interval at the saved acknowledgement in the acting browser.
- The board shows its saved notice only after its own board reload (KX-08, `decideSaved()` in `useBoard.ts`). That reload time moves the start of the interval later and shortens it.
- So A sends each write with `fetch` in its application page, as `e2e/tests/live-board.spec.ts` does. The acknowledgement is the moment the answer reaches the page. Both ends read `performance.timeOrigin + performance.now()`.

## Why the sessions come from the database
- The FIX-02 accounts have synthetic subjects (`fix02-user-NNNN`). Dex knows only the four `dev-seed` users, and its subject is an encoded value.
- The runners write session rows with the token rules of `pm.auth.tokens`. A test compares the hash of the e2e runner with `session_token_hash()`. The tokens stay in the run folder and in process memory.

## Why the API tool runs the application in process
- The probes must see every outbox lock wait and every `disclosure_revision` lock wait. The summary line of packet 027 keeps only a count and a maximum for each minute.
- The probes wrap `OUTBOX_LOCK_WAITS.record` and `pm.policy.write.lock_disclosure_revision` in the tool process only. No file in `api/src/` changes.
- HTTP goes through the ASGI interface (`asgi_client.py`), and the live connections go through a real Uvicorn socket. This needs no new HTTP client dependency.
- Limit: the clients and the server share one event loop and one process. Client work can delay the server, mostly in the reconnect burst. The record states it.

## Why the slow clients do not stall
- A slow client of the AT-32 workload gets a few small frames each second. Its socket buffers can take them all (about 1.8 MB on this host, packet 027 note). So no send stalls, and the hub has no reason to close it as `slow_client`.
- The run counts every close reason with a probe, because the summary line clears the closure counts every 60 seconds.

## Why the reconnect share matters
- The documents fix no share of changes during a reconnect. Spec 033 uses 5%.
- The reconnect backoff starts at 1 second (P, ARCHITECTURE.md 6.8, `retryDelay()` in `live.ts`). So every change during a reconnect takes more than one second.
- With the nearest-rank p95, 5% of the sample over one second can still pass. More than 5% fails. The record shows the p95 without the reconnect changes as a diagnostic, and asks David about the share.

## Why Node trusts the run CA in the runner
- The delayed-response change uses `route.fetch()`. Playwright fetches that answer in Node, and Node does not read the NSS database of Chromium.
- `NODE_EXTRA_CA_CERTS` points at the throwaway CA of the run. The certificate check stays on.

# Packet 033, review round 2

## Why reserved cards
- In round 1, the workload can move a card above the target, or move the target itself. Then a board check of B takes an unrelated change as the paint of A.
- The runner reserves the first 120 cards of the To Do column of the largest board. The workload never writes them and never reorders that board. 70 moves leave enough reserved cards on the first page of B.
- A move goes to the top of In Progress (`drop`, packet 044). A plain move goes to the bottom, which B does not show on the first page.

## Why the checks are a separate file
- The checks run in the page of B. Playwright copies a function into the page as text, so the checks are plain functions with no outer name.
- A `.mjs` file needs no build step. Python runs it in Node with fixed views, so `make test` covers the rules.

## Why the burst failure is a question and not a fix
- With the reloads of the web client, 100 reconnects start 100 board loads at once. The access check of the hub then did not confirm in 4 seconds, and the hub closed every connection with `unavailable` (AC-27 rule 18).
- It happened in two runs in a row. Round 1 had no reload after `subscribed`, and its burst passed.
- The tool runs the clients in the event loop of the server, so it cannot isolate the cause. The brief forbids production changes. The record asks David for a fix packet.

## Why the controlled stall queues frames directly
- At the AT-32 workload, a slow client gets small frames, and the socket buffers take them. No send stalls, so the hand-off bounds never act.
- The packet 027 test queues frames on the connection to stall it. The tool does the same, in its own process only. Then each bound acts, and the probe records it.
