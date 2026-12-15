# Packet 049, review round 3

## Why AT-05 adds a third person while both assignees are assigned
- In round 2, each actor added a person only after it removed the other assignee. The actor was then the only current assignee.
- A rule for "only the first current assignee adds people" passed. Now each actor adds Admin while both assignees are assigned.

## Why AT-96 compares the whole column
- The round 2 check looked only at the moved card and at the order of the hidden cards. A hidden card that moved ahead of a visible neighbour passed.
- Now the whole column without the moved card must equal the column before, without the moved card.

## Why AT-98 checks the task ID of the search hit
- The exact ID search now returns the task ID too, so a hit of another task with the same label fails.
- Round 3 also required the next task to get the next number. Round 4 removes that check.

## Why the status check waits for the final text
- The status region can exist before it holds the final message. The test now waits until the text is "T-1 moved to Blocked.".

## Why the spec cites packets 043 and 044
- Round 2 said "no packet" for AT-95 bullet 3, the drag part of AT-139 bullet 2 and the AT-98 project-link part. Packets 043 and 044 test all three on `main`.

# Packet 049, review round 4 (final, PM-111 A)

## Why the AT-98 test checks no number of another task
- ARCHITECTURE.md, display numbers: "Sequence gaps (for example after a rolled-back transaction) are allowed."
- So a valid build can give the next task a higher number than plus one. The test keeps the stored number of the moved task and its display ID.

## Why AT-05 checks the stored team
- The test asks for team Data. If the task lands on Platform, the membership of Contributor can hide a lead rule. The test now reads the stored team first.

## Why AT-95 checks the orders right before the first removal
- An order change during the adds then looks like an effect of the first removal. The test now reads both orders after the adds.

# Packet 050, review round 3 (Codex review of de511dd)

## Why a test that asserts something else is a gap
- 06, 03 and 07 decide each expected outcome. A case that follows a test hides a gap. So AT-106.7 keeps the rejection of 03 AT-106, and `test_at106_grant_removal` contradicts it.
- A test that proves only a part stays in the evidence cell as "Gap. Partial:". The acceptance run then sees what exists and what is missing.

## Why four parallel reviews
- Rounds 1 to 3 found the same two classes: evidence that does not match, and parent parts with no case. One systematic pass over all 45 parents closes both classes.
- Each review read the tests of one parent group and walked each C sentence of 06 and 03. The catalogue check then verified every cited name at `dfc61a1`.

## Why the gap count rose to 65
- 38 cited tests did not fully prove their case. 22 of these cases became gaps. Many new parts have no test on main. The catalogue now shows these as gaps, not as evidence.

## Why the checker compares the derived tables
- A deleted coverage row or a wrong packet count passed the round 2 check. The check now compares the coverage, packet and evidence tables with the case rows.

# Packet 050, review round 4 (final, Codex review of a954475)

## Why the purge before render has its own cases
- AC-29 asks the client to clear cached pages and stored query data before it renders. A frame check cannot see data that stays stored but unshown.
- The sign-out test shows that tab two keeps its session storage until its focus. So the sign-out purge cases are gaps with contradicting evidence.

## Why AT-111.8 stays a case
- 03 AT-111 (P) asks for an audit of the downgrade. DEC-41.2 refuses the downgrade. Only a decision can remove the part, so the case waits for Q5.

## Why new findings become open items
- David made round 4 the final round (PM-110 B). The Codex review of the catalogue completeness is best-effort. The Increment 2 acceptance run is the real control. Findings of the same kind after round 4 become catalogue open items.

# Packet 052, lock wait test race

## Why the retirement test failed once in CI
- The move takes the `disclosure_revision` row FOR SHARE only in `protected_write()`. The test started the retirement before the move got there.
- On a slow runner the retirement committed first. The task was still in Done, so no outstanding work stopped it. No lock wait happened.
- A local run with the move delayed by 1 second gave the CI message and a `team.retired` audit line. So the cause is the test order, not the application.

## Why the packet reuses the packet 044 helpers
- `_hold_after_with_pid()` gives the order and the PID of the holder. `_wait_until_blocked_by()` checks the blocked backend with `pg_blocking_pids()`.
- Code that already exists solves both weaknesses, so a new helper or a copy is not necessary.

## Why the other lock-wait tests stay unchanged
- Each one holds its lock synchronously or waits for an event before the second party starts. The holder is idle, so only the second party can wait.
- `_wait_for_any_lock_wait()` stays. Its weakness is an open risk in the spec, not a failure.

# Packet 052, review round 2 (Codex review of 0226e3a)

## Why the hand-off holds ended early
- `hand_off()` sets a 2-second `idle_in_transaction_session_timeout`, and its access step runs under the 1-second send deadline. A test pause hits one of them.
- So a held hand-off released its locks after 1 or 2 seconds. A late sign-out or removal then did not wait, and the test failed or passed for the wrong reason.

## Why the tests raise the deadlines and not the application
- The deadlines are the designed behaviour of spec 025, section d2. The packet must not change `api/src/`.
- `keep_held_hand_off_open()` patches both values for one test only. 30 seconds is longer than every wait of the tests, so a slow poll fails with a clear message first.

## Why the audit has a third question
- An order and a backend check are not enough when application code ends the hold. The deadline question covers the send deadline, the statement, lock and idle timeouts, and the session deadline.
- The spec names the grep that finds the tests, so a reviewer can check that the audit is complete.

## Why test_live_cancel stays unchanged
- The end of its lock wait at the 1.5-second session deadline is the behaviour under test. A later deadline only moves the limit. The spec records it as an open risk.

# Packet 052, review round 3 (Codex review of 24c8215)

## Why the blocked-by wait has a time bound
- Each poll iteration opens a connection and runs a query. On a slow runner 200 iterations take much longer than 10 seconds, and a 30-second hold can end first.
- One `asyncio.timeout(10)` covers the whole poll. The wait moves to `lock_wait_support.py`, because six test modules use it.

## Why the live cancel test changed after all
- Round 2 kept it because the deadline is the behaviour under test. But the test can set the deadline after the lock wait and still prove the same behaviour.
- The deadline timer sleeps until the deadline that it read first. So the test makes it re-read every 0.1 seconds. `test_live_close_first.py` patches the same function.

## Why the scale load test hung
- `with A, B` exits B first. The pool was B, so it joined the load while the holder still held the lock that the load waited for.

## Why the other count-bounded polls stay
- No application deadline ends their holds. Each iteration sleeps 50 milliseconds, so the bound can only make a failure later, never earlier.

## Why the deadline tests with no lock wait stay
- The sweep finds short session deadlines that start before the setup. These tests have no lock wait, so they are outside this packet. The spec lists them as follow-ups.


# Packet 051, session-bound reads (DEC-48)

## Why the check is in the session dependency, not in the CSRF middleware
- The middleware runs before the session check. A read with no cookie or an expired session must still get `401 unauthenticated`, so the token check has to come after the session check.
- Every protected route already uses the session dependency (packet 007, `unprotected_api_routes()`), so a new route gets the check without extra code.
- `session_binding_problems()` walks `app.routes` and fails on a safe route under `/api/v1` without the binding. The exempt list holds only `/api/v1/me`.

## Why `session_changed` is a 401 and does not clear the cookie
- The client must read `/me` again, as after a lost session. A 403 means a policy denial, and the screens show it as such.
- The cookie belongs to a valid session of another tab. A cleared cookie also signs out that tab.

## Why the client takes the token from the last applied `/me` answer
- A `/me` answer of another user is applied only after the account-change purge. If a received answer set the token at once, an old screen can read with the new token during the purge. That is the race of packet 029 again.
- The token is cleared when an account change starts and when the session ends. Without a token, `apiFetch()` sends no request under `/api/v1` other than `/me`.

## Why only `session_changed` starts the new `/me` read
- A plain 401 keeps its packet 013 behaviour: the sign-in link at once. The existing sign-out and expiry tests stay valid.
- After `session_changed`, the sign-out path runs the purge and then reads `/me` as background traffic. A failed read shows the sign-in link, so the screen never stays in the loading state.

## Why the screen key holds the session epoch
- After `session_changed` with the same user, the loading state and the new signed-in state can land in one render. The board then stayed mounted with its signed-out result.
- The epoch changes on every session end, so the key now remounts the screens. Before this packet a session end always unmounted them, so no other flow changes.

## Why the E2E `openJson()` reads in the page
- A navigation sends no `X-PM-CSRF-Token`, so the API answers `401 session_changed`. `sign-in.spec.ts` now checks this answer.
- The account-switch case forwards the token of each held read. The old read of A from before the switch then gets the real answer of the server, which is now `session_changed`.

# Packet 051, review round 2

## Why a session handle, not a reason on each result
- The round 1 flag was global. A late `session_changed` of an older session set it. A later plain 401 of the current session then read `/me`.
- A handle for each applied token keeps the mark with the session that sent the request. The App reads only the current handle, in its epoch-bound sign-out path. The screens keep their `signed-out` handling, so about 25 call sites stay as they are.
- A `/me` answer with the same token keeps the handle. Otherwise each focus refresh cancels every running operation.

## Why `inSession()` instead of a new parameter
- A paging loop must send every page with the token of its start. The API functions call `requestJson()` before their first `await`, so a binding set for the synchronous part of the call reaches the request.
- `inSession()` sets and clears the binding in the same call. No answer sets it.

## Why Load more stays in the session of the shown page
- Load more appends a page to a list that an earlier request read. Both must belong to one session. The hooks store the handle with the shown page, and the board stores it with the board view.
- A same-user token change also stops Load more. The screen shows its failure message, and a reload reads again. This is the strict rule of the review.

## Why the recovery keeps a "recovering" mark
- A resume during the recovery read starts a new boundary, so the recovery read no longer applies. The replacement read was background traffic, and a failed background read changed nothing. The screen stayed on "Loading.".
- Now every `/me` read fails closed until a `/me` answer applies.

## Why the route walk recurses into mounts
- `iter_route_contexts()` flattens included routers only. A plain Starlette route and a `Mount` come back as they are. A mount with routes is walked. A mount without visible routes that covers `/api/v1` is reported, because the walk cannot prove its routes are bound.

## Why the OpenAPI header is added after generation
- A FastAPI `Header` parameter on the shared dependency is optional and nullable, and it shows on the writes too. The generated schema now gets one required string header on each checked read. The schema is built once, so the header is added once.

## Why the E2E case records the forwarded answer
- The page can abort the old read of A before the test releases it. The end of that browser request then proves nothing about the server. The answer function records the server answer of its forwarded copy first, and the case asserts `401 session_changed` for every read with the token of A.

# Packet 051, review round 3

## Why a stale 401 gives "failed"
- In round 2 the handle reached the App only for `session_changed`. A plain 401 still reached the sign-out path. So did a late answer to the old token of the same user. The App then ended the new session.
- Now every 401 records its reason on the handle of its request. When that handle is no longer current, the screen gets a retryable failure and the App never hears of it.
- The App also checks that the current handle holds a 401. This covers the few microtasks between the answer and the report of the screen. No test can schedule that race.

## Why the packet 034 switch rule changed
- A 401 of the old session during an account switch used to stop the switch. Under DEC-48 that 401 says nothing about the new session, which `/me` just confirmed. The switch now finishes, and nothing of the old user shows.

## Why the fail-closed mark starts with every session end
- The mark was set after the purge. A resume during the purge replaced the decision, and its failed background read changed nothing, so "Loading." stayed.
- The mark now starts before the purge, also for a plain 401, and ends when a `/me` answer applies or the signed-out view shows.

## Why writes keep their session
- A write that waits while the tab applies a new token must not read with the new token afterwards. Each write captures its handle before the request. The follow-up reads run only while that handle is current.

## Why the route walk compares segments
- A literal prefix compare missed a mount at `/{namespace}`, which serves `/api/v1/...`. Segment by segment, a parameter matches any segment and a `:path` parameter matches the rest, so the walk errs on the safe side.

# Packet 051, review round 4 (final)

## Why the latest 401 reason wins
- The first 401 reason stayed on the handle. A superseded load that the screen discarded then decided how a later 401 ended the session.
- Each 401 now replaces the reason. The response that the App acts on is the latest one, so its own reason decides.

## Why the route walk is declared best-effort
- Each round found one more route shape. The walk now covers the shapes in the spec, "Route walk coverage", and a new shape needs a new test.

## Why three findings are accepted risks
- David's answer 2026-12-14, option B. Findings 2, 4 and 5 involve the same user with a new token, so no other user's data shows. The server token check is the real control.

# Packet 051, review round 5 (final)

## Why the Host walk takes the context path
- The route context holds the effective path of a route. FastAPI 0.165 gives a `Host` in an included router no prefix, so a hosted `/status` serves `/status`. The walk follows the context, and a test pins the routing, so a FastAPI change fails the test.

## Why the OpenAPI step uses path_format
- The schema lists only top-level routes, by FastAPI's `path_format`. Joined mount paths can repeat a parameter name, and Starlette refuses to compile them. The step now lists the checked reads before it builds the schema, so a failure leaves no partly changed schema in the cache.

# Packet 029, review round 4 (final, David, PM-113 A)

## Why a loading tab reads /me again after a signal
- Before its first answer, the tab has no user, so the round 3 receiver ignored the signal. Its pending answer can still show the account of before the signal (finding 1).
- The boundary makes the pending answer stale, so only a read after the signal can show a user.

## Why the request gate also checks the running token
- The unit token was checked only when the unit started. A live reload in flight at a socket close still applied its answer (finding 3). `request()` now checks the token before each read and after each answer.

## Why a REST denial runs the local purge
- A 403 or 404 board read can come before the live control. The create form and the filter options then stay with project data (finding 4). The denial callback now closes them, and the denial message stays.

## Why the bound of the departure check stays
- David accepted the bound of 10 cards and 5 pages for each reload (PM-113 A). A `task.left_board` is a statement of the server, so it needs no check and counts outside the bound.

# Packet 029, review round 5 (final, David, PM-114 A)

## Why the doubt check lives in requestJson
- An evicted tab keeps the user bar of A. After B signs in elsewhere, the cookie belongs to B, so a board read answers for B (blocker 1).
- The first version checked the doubt in the board request gate. The generalising test showed that the create form reads use another path. `requestJson` serves every screen request, so the check now lives there.
- `/me` uses `apiFetch` directly, so the check does not call itself.

## Why a valid live frame ends the doubt
- The server accepts `hello` only with the CSRF token of the session of the cookie. A valid frame after `hello` therefore proves that the cookie still belongs to the shown session.

## Why only a live column reload turns a denial into the board purge
- The column read checks the same project access as the board read (blocker 2). The reload after a user reorder keeps the alert of packet 017, which tells the user what happened to the action.

# Packet 029, review round 6 (last, David, PM-115 A)

## Why a /me check no longer ends a doubt
- An evicted tab has no live connection. After one `/me` check confirms A, B can still sign in elsewhere before any signal arrives (blocker 1).
- A valid live frame proves the session of the CSRF token at that moment, and the server closes the connection at a session end. So only that frame ends the doubt.

## Why a 401 skips the doubt check
- A 401 proves that the session ended. With the check first, a failing `/me` turned the 401 into a plain failure, and the create form kept its project notes (blocker 2).

## Why the restored-tab case waits for a stable view
- The first round 6 run of `make e2e-dev` failed the restored-tab case on a frame of A before the sign-out. The fresh document of tab two made tab one mount again.
- Those reads now wait for the `/me` checks of the doubt, so they render later, after the recorder started. The frame belongs to the valid session of A. The case now starts the recorder when the view of tab one is stable.

# Packet 029, review round 7 (DEC-48, David, PM-117 A)

## Why the client session checks went
Packet 051 binds every read to its session. The server answers a read of another session with `401 session_changed`. So the request gate, the session doubt and the `/me` check of each board answer protect nothing more. They cost one `/me` read for each screen answer of an evicted tab, and they caused the races of rounds 5 and 6.

## Why the board checks for no current session
`endSession()` of packet 051 clears the token at once. A check against the token of the mount broke the same-user token rotation of packet 051. A create form sends its own write token, which packet 051 lets win. So the board refuses every request while no session is current.

## Why the session-end signal stays
A tab without a live connection, for example after a 4003, keeps the cards of A on the screen until its next read. The content-free signal clears it at once. A receiving tab does not post again, so the signal does not chain between tabs.

## Why the fresh-document signal went
It made every signed-in sibling tab mount again at each new tab, and an open create form lost its text. DEC-48 already stops a read of A from showing data of B. The evicted-tab E2E case now reaches the account-change purge through a reconnect: the server refuses the `hello` of A with 1008.

## Why the second account-switch case uses a silent live mock
With live delivery, the 4001 clears tab one before its held read of A answers. The case then cannot show the `401 session_changed` evidence of packet 051. The first case keeps the strict frame check with live delivery.

# Packet 029, review round 8 (Codex review of d20eeb2)

## Why a stale answer still reports its 401
A unit becomes stale when its connection or its access generation changes. Its answer then changes nothing on the board. A `401` is not board data: it says that the session ended. The app shell decides whether the `401` belongs to the current session, so the board reports it before it drops the answer.

## Why a denial advances the access generation
A purge already ends the queued units with a new access generation. A denial is the same kind of change. Without it, a queued Create sent after the access loss, and its follow-up load replaced the denial message.

## Why read() returns the promise of the applied answer
The live client waits for the promise of `check` before its next retry. The promise ends after the answer applies. So a refused handshake of an older session opens no socket with the old token before `/me` decides.

## Why the Create test refuses only the write
The purge load after `view.refetch` also finds the session end when the server refuses it. So the stub answers the reads of A with the board of A, and only the Create answer tells the tab of the switch.

# Packet 029, review round 9 (Codex review of 8105d42)

## Why a denial clears the pending live work
A denial ends the queued units with a new access generation. Their columns stayed in the set of queued columns. A later frame for such a column was then skipped. The connection generation stays, because the connection itself is still open.

## Why a denied column page ends the departure check
The column read checks the project access, as the board read does. A 403 or 404 there means that the project is gone for the user. The board then applies the denial at once. A denied task read keeps its meaning: the card left the board (PM-113 A).

## Why the departure lookups carry the connection generation
A focus refresh that a drag deferred runs with a token that has no connection generation. So `request()` cannot see a socket close. The departure check now compares the generation that it captured before each lookup.

## Why Load more and the reorder reload apply the denial
Packet 017 showed a column message for a 403 or 404 of these reads. The cards of the project then stayed on the screen. AC-29 asks that a lost access removes them, so every column read of the current board now applies the board denial.

## Why the App tests confirm a late board subscribe
The fake server confirms only the subscribe messages that exist when the socket opens. Under load, the board effect subscribes after the open. Its subscription then stays unconfirmed, and the board never shows Live. The helper waits for that subscribe and confirms it. The application code does not change.
