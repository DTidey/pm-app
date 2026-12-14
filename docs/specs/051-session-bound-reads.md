# Session-bound reads (DEC-48)

**Spec file:** `docs/specs/051-session-bound-reads.md`  
**Spec slug:** session-bound-reads  
**Status:** Done  
**Owner:** Hermes (for David Tidey)  
**Date:** 2026-12-14

## Problem statement
- Packet 029 (live project board, parked) ran six Codex review rounds. Each round found a new cross-tab session race on reads.
- The race: a tab of user A sends a board read. The shared session cookie already belongs to user B, because B signed in from another tab. The server checks only the cookie on a read, so it answers with the cards of B. The tab shows them under the user bar of A.
- The client tried to close the gap with `/me` checks and `BroadcastChannel` signals. Every fix left a new timing gap. The client alone cannot close the gap, because only the server sees which session a request uses.
- Decision: David's answer 2026-12-14 (DEC-48, answer A). The server binds every read to the session.
- Goal: every authenticated API request carries the CSRF token of its session, reads included. The server refuses a read whose token does not match the session cookie.
- Expected outcome: a request that a tab of A sends after B signed in can never return the data of B.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| DEC-48 | C | 07-decision-register.md | Records the decision and builds it |
| AC-29 | C | 03-access-control.md | A read of a tab of A after an account switch gets no data of B |
| AT-108 | C | 03-access-control.md, section 5 | "No data from A appears" also holds in the other direction: an old tab of A gets no data of B |
| DEC-29.5 | C | 07-decision-register.md | A `401 session_changed` runs the existing account-change purge |
| SES-01 (implementation) | P | ARCHITECTURE.md, section 4.1 | The CSRF token is now also a session binding for reads |
| DEC-19 | C | 07-decision-register.md | OpenAPI documents the header and the new problem type |
| Section 4.1, "CSRF" bullet | P | ARCHITECTURE.md, section 4.1 | The token on every API request, reads included, with the exemptions |
| Section 10.2, "Errors" row | P | ARCHITECTURE.md, section 10.2 | Adds the `session_changed` (`401`) problem type |

## Scope
In scope:
- The server check of the token on safe-method requests (`GET`, `HEAD`) under `/api/v1`.
- The exempt list, the route inventory and a test that walks `app.routes`.
- The new fixed problem type `session_changed` and its OpenAPI description.
- The web client: the token on every API request, and the `session_changed` path.
- The E2E helpers that call the API directly.
- DEC-48 in `docs/requirements/07-decision-register.md`, and `docs/ARCHITECTURE.md`.
- `README.md` (the token sentence of "Demo slice"), `CHANGELOG.md`, a log entry, this spec, the test plan and the PR draft.

Out of scope / non-goals:
- The code of packet 029 (the parked branch). Its session-doubt and `BroadcastChannel` code stays out. "Follow-ups" names what packet 029 must change.
- New cross-tab logic in the web client.
- A change to the write checks (CSRF token and `Origin`). Writes keep their `403 csrf_rejected` answer.
- A change to the live WebSocket. It keeps its `hello` token check (packet 027).
- Migrations (the token is derived), new dependencies, `.github/` and ADR files.
- Other requirement documents. The inventory shows no conflict with them.

## Assumptions
- The CSRF token of a session is `csrf_token(session token)` (`api/src/pm/auth/tokens.py`). It needs no key and no column.
- `GET /api/v1/me` gives the token to the tab. A tab knows the token of the session of its last applied `/me` answer.
- No browser navigation, link, image or download in the web app opens an `/api/v1` route. Each API call goes through `fetch` in `web/src/api.ts`.
- AGENTS.md does not require an ADR for this change. DEC-48 records the product decision. `docs/ARCHITECTURE.md` records the contract.

## Proposed behavior / API
### Public interface
- Header: `X-PM-CSRF-Token`, the token of `GET /api/v1/me`. It is necessary on every request under `/api/v1`, except the exempt routes.
- New problem type, with a fixed body:
  ```json
  {"type": "session_changed", "title": "The session changed. Read /api/v1/me again.", "status": 401}
  ```
- The body never depends on the request. The media type is `application/problem+json`. The answer does not clear the session cookie, because the cookie belongs to a valid session.

### Server rule
A protected route checks in this order. The first failure gives the answer:
1. No session cookie: `401 unauthenticated` (as today).
2. The session is expired, revoked or unknown, or the user is suspended: `401 unauthenticated`, and the answer clears the cookie (as today).
3. The method is safe (`GET`, `HEAD`, `OPTIONS` or `TRACE`), and the request does not have exactly one `X-PM-CSRF-Token` header equal to `csrf_token(session token of the cookie)`: `401 session_changed`.
4. Otherwise the route runs.

- The check is in the session dependency of `api/src/pm/auth/dependencies.py`. Every protected route already uses it (packet 007, `unprotected_api_routes()`), so a new route cannot forget the check.
- The compare is constant-time (`same()`).
- A refused read writes nothing. It does not count as user activity.
- Writes keep the CSRF middleware. It refuses a write with a wrong token or `Origin` with `403 csrf_rejected` before any route runs. The session dependency does not check the token of a write again.

### Route inventory
Every `GET` route of `app.routes`, in three groups.

Checked (the session dependency with the binding):
- `GET /api/v1/projects`, `GET /api/v1/projects/{project_id}`
- `GET /api/v1/projects/{project_id}/board`, `GET /api/v1/projects/{project_id}/board/columns/{status}`, `GET /api/v1/projects/{project_id}/board/people`
- `GET /api/v1/teams`, `GET /api/v1/teams/{team_id}`, `GET /api/v1/teams/{team_id}/memberships`
- `GET /api/v1/users`
- `GET /api/v1/tasks/{task_id}`, `GET /api/v1/tasks/{task_id}/activity`, `GET /api/v1/tasks/{task_id}/assignee-candidates`, `GET /api/v1/tasks/{task_id}/project-link-options`
- `GET /api/v1/my-tasks`, `GET /api/v1/my-tasks/filter-options`
- `GET /api/v1/search`
- `GET /api/v1/me/notifications`, `GET /api/v1/me/notifications/unread-count`

Exempt under `/api/v1` (the named list `SESSION_BINDING_EXEMPT` in `api/src/pm/auth/dependencies.py`):
- `GET /api/v1/me`. Reason: it gives the token to the tab, so it must work with no token. Access argument: it returns only the profile of the session user and the token of that session. A tab of A that reads it after B signed in gets the profile of B. The tab then sees the account change and runs the existing purge (DEC-29.5). This is the safe signal that the other routes now force.

Outside `/api/v1` (not protected API routes, so the check does not apply):
- `GET /auth/login`, `GET /auth/callback` and `GET /auth/signed-out`. Reason: the browser opens them by navigation, and they run before a session exists or after it ends. Access argument: they return no application data. `/auth/callback` sets a new session cookie, and the state and nonce checks protect it (packet 007).
- `GET /healthz` and `GET /readyz`. Reason: the health checks of the container. Access argument: they need no session and return no application data.
- The WebSocket `GET /api/v1/live`. Reason: it is a WebSocket upgrade, not a read route. Access argument: its first `hello` message must carry the token of the session, or the server closes the connection (packet 027, DEC-45.5).

Browser navigations: the web app opens no `/api/v1` route by navigation, link, `<img>` or `<a download>`. There is no CSV export route yet. The E2E helper `openJson()` opened API routes by navigation. This packet moves it to `fetch` with the header.

### Web client
- `web/src/api.ts` holds the token of the last applied `/me` answer of the tab. `App.tsx` sets it when it applies a `/me` answer. It clears it when an account change starts and when the session ends.
- `apiFetch()` sends `X-PM-CSRF-Token` on every request under `/api/v1`, except `GET /api/v1/me`. That route hands out the token, so it gets none. An explicit token of a write wins.
- Without a token, `apiFetch()` sends no request under `/api/v1`, except `GET /api/v1/me`. `requestJson()` gives `failed` then.
- `requestJson()` reads the body of a `401`. Both `unauthenticated` and `session_changed` give `signed-out`, so each screen follows its existing 401 path.
- After a `session_changed` answer, the existing sign-out path of `App.tsx` closes the protected screens and runs the purge. Then it reads `/me` again as background traffic, instead of showing the sign-in link at once. The `/me` answer decides:
  - another user: the existing account-change purge (AT-108, `route.ts`, `adminSession.ts`), then the screens of the new user
  - the same user: the screens open again with the new token
  - no session or a failed read: the sign-in link, as today.
- The key of the screen tree in `App.tsx` also holds the session epoch. A session end changes the epoch, so the same user gets fresh screens after `session_changed`. Before this packet a session end always unmounted the screens, so no other flow changes.

### Inputs / outputs
- Inputs: the session cookie and the `X-PM-CSRF-Token` header.
- Outputs: the normal answer, or `401 unauthenticated`, or `401 session_changed`.
- Error handling: both `401` bodies are fixed. Two `X-PM-CSRF-Token` headers count as no header.

### Examples
```bash
# The token of the session, then a board read with it.
curl -s -b cookies.txt https://pm.localhost:8443/api/v1/me | jq -r .csrf_token
curl -s -b cookies.txt -H "X-PM-CSRF-Token: $TOKEN" \
  https://pm.localhost:8443/api/v1/projects/$PROJECT/board
```

## Acceptance criteria
- AC1: A `GET` under `/api/v1` with a valid session gets its normal answer. It carries exactly one `X-PM-CSRF-Token`, equal to the token of that session.
- AC2: A checked `GET` with a valid session gets `401` with the fixed `session_changed` body in each of these cases:
  - The header is missing, empty or wrong.
  - The request sends the header twice.
  - The header holds the token of another live session.
  - The answer holds no data of the route. It does not clear the cookie, and it counts as no user activity.
- AC3: A checked `GET` without a valid session gets `401 unauthenticated` as today, with or without a token. No session cookie, an expired session and a revoked session count as no valid session.
- AC4: Two sessions A and B exist. A board read with the token of A and the cookie of B gets `401 session_changed` and no board data. The same read with the token of B gets the board of B.
- AC5: `GET /api/v1/me` works with no token, and the `/auth/*` and health routes do not check the token.
- AC6: A test walks `app.routes`. It fails when a safe-method route under `/api/v1` has no binding and is not on the named exempt list. It also fails when an exempt entry is not a route.
- AC7: Writes keep the current checks unchanged. A write with a wrong token gets `403 csrf_rejected`. A write with a valid token and `Origin` succeeds.
- AC8: OpenAPI documents `X-PM-CSRF-Token` and the `session_changed` example of `401` on every checked route. `GET /api/v1/me` documents neither. No write route documents `session_changed`.
- AC9: The web client sends `X-PM-CSRF-Token` with the token of the last applied `/me` answer on every request under `/api/v1`, except `GET /api/v1/me`. Before the first `/me` answer, it sends no request under `/api/v1` other than `/me`.
- AC10: A `401 session_changed` answer closes the protected screens and reads `/me` again. A `/me` answer of another user runs the existing account-change purge and opens the screens of that user. A plain `401 unauthenticated` still shows the sign-in link without a new `/me` read.
- AC11: The E2E helpers that call the API directly send the token, and `make e2e-dev` passes.
- AC12: DEC-48 is in `docs/requirements/07-decision-register.md` with its record fields. `docs/ARCHITECTURE.md` has the revised "CSRF" bullet and the `session_changed` error. Both keep CRLF line endings.

## Security considerations
- Auth/authz impact: positive. Each read now proves that the tab knows the token of the session of the cookie. A tab of an older session cannot read with the cookie of a newer session. The access policy of each route does not change.
- Input handling or injection risk: none. The server compares the header with a derived value in constant time. It never echoes the header.
- Secrets or credential handling: the CSRF token is not a secret from the tab. It is a hash of the session token with its own prefix, so it does not reveal the session token. The log never records it (SES-01 item 10). More requests now carry it, but only to the same origin.
- Data exposure or privacy impact: positive. It closes the cross-tab disclosure of data of user B under the user bar of user A.
- CSRF: a cross-site page cannot read the token, so a cross-site `GET` gets `401 session_changed`. `SameSite=Lax` stays. Cross-site reads were already blocked by the same-origin policy, so this adds a second control.
- File system access impact: none.
- Network or external service impact: none.
- Dependency or supply-chain impact: none. No new dependency.
- Security notes for reviewers/testers: `GET /api/v1/me` stays exempt by design. The route-walk test (AC6) is the guard for new routes.

## Edge cases
- Two `X-PM-CSRF-Token` headers, one of them correct: `session_changed`.
- An empty header value: `session_changed`.
- The token of an expired session with the cookie of a valid session: `session_changed`.
- A valid token with an expired session: `unauthenticated` (the session check comes first).
- A `session_changed` answer of an older screen epoch changes nothing on the screen of the current session (existing epoch rule).
- A `/me` read after `session_changed` fails: the sign-in link, as for a plain 401.

## Test guidance
- AC1 -> `api/tests/test_session_bound_reads.py::test_matching_token_reads`
- AC2 -> `api/tests/test_session_bound_reads.py::test_refused_tokens` (8 cases), `::test_refused_read_is_not_activity`, `::test_stale_token_refused_on_shared_board`
- AC3 -> `api/tests/test_session_bound_reads.py::test_no_session_stays_unauthenticated` (6 cases)
- AC4 -> `api/tests/test_session_bound_reads.py::test_token_of_other_session_gets_no_board`
- AC5 -> `api/tests/test_session_bound_reads.py::test_exempt_routes_need_no_token`
- AC6 -> `api/tests/test_session_binding_inventory.py::test_every_safe_route_is_bound` and the three `test_adversarial_*` tests
- AC7 -> `api/tests/test_session_bound_reads.py::test_writes_unchanged`, `api/tests/test_csrf.py` (unchanged)
- AC8 -> `api/tests/test_session_binding_inventory.py::test_openapi_documents_binding`
- AC9 -> `web/src/api.test.ts` (the three packet 051 token tests), `web/src/sessionChanged.test.tsx` "before the first /me answer only /me goes out, then reads carry its token"
- AC10 -> `web/src/sessionChanged.test.tsx` (six cases), `web/src/api.test.ts` "a 401 session_changed raises the signal once, a plain 401 does not"
- AC11 -> the E2E helpers in `e2e/tests/support.ts`, `browser-state.ts`, `back-after-sign-out.spec.ts` and `at108-account-switch.spec.ts`. `sign-in.spec.ts` checks the `401 session_changed` of a navigation. `make e2e-dev`.
- AC12 -> `tests/test_session_bound_docs.py`

## Follow-ups
- Packet 029 (live board), after this packet merges:
  - Drop its client session-doubt logic and its `BroadcastChannel` session signals.
  - On a `401` or a session signal, close the screens and read `/me`. The `session_changed` path of this packet does this already.
  - The live `hello` keeps its token check. A board read after a live event carries the token like every other read.
- 00-overview gives the range of DEC numbers. It still names DEC-47 as the last decision. A docs packet updates it, because this packet changes no other requirement document.

## Open risks
- A read sent before a sign-in in another tab and answered after it now gets `session_changed`. The tab then reads `/me` and runs the account-change purge. This is the intended outcome, but a user sees the screen reload.
- A browser extension or a tool that opens an `/api/v1` route by navigation gets `401 session_changed`. The README names the header.
- `docs/reviews/gate-i2-evidence.md`, section 6.1, step 8, opens `/api/v1/projects` and `/api/v1/teams` in the address bar. That manual step now gets `401 session_changed`. This packet does not change the review record. "Questions for David" in the PR draft asks how to update it.

## Decision log
- 2026-12-14: The check is in the session dependency, not in the CSRF middleware. The dependency runs after the session check, so no cookie and an expired session keep the `unauthenticated` answer. It also covers every protected route through the existing packet 007 guard.
- 2026-12-14: `session_changed` is a `401`, not a `403`. The client must read `/me` again, as after a lost session. A `403` means a policy denial, and the screens show it as such.
- 2026-12-14: The client sends the token of the last applied `/me` answer, not of the last received answer. A received answer of another user is not applied until the purge ends, so no read of the old screens carries the new token.
- 2026-12-14: Only `session_changed` starts the new `/me` read. A plain `401` keeps its current behaviour, so the existing sign-out and expiry tests stay valid.
