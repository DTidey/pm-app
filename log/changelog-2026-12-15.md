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

## Why "live" needs the confirmed subscription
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

