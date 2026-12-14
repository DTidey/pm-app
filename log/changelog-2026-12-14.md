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
