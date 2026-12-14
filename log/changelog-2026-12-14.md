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
