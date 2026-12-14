# Test Plan: session-bound-reads

Path: `docs/test-plans/051-session-bound-reads.md`

## What changed
- Server: the session dependency binds every safe-method request under `/api/v1` to the session. A missing or wrong `X-PM-CSRF-Token` gives `401 session_changed`. `GET /api/v1/me` uses the unbound dependency.
- Server: `session_binding_problems()` walks `app.routes`. The named exempt list `SESSION_BINDING_EXEMPT` holds only `/api/v1/me`.
- Server: OpenAPI documents the header and the `session_changed` example on every checked read.
- Web: `api.ts` holds the token of the last applied `/me` answer and sends it on every request under `/api/v1`, except `/me`. Without a token, no protected request goes out. After `session_changed`, `App.tsx` closes the screens, runs the purge and reads `/me` again.
- Test helpers: the pytest `Browser` sends the token of its session cookie on a read, with `bind=False` as the opt-out. The Vitest setup gives each test the token of `CONTRIBUTOR`.
- E2E: the helpers that call the API read in the page with the token of `/me`. `openJson()` no longer navigates.
- Documents: DEC-48 in the decision register, the ARCHITECTURE.md "CSRF" bullet and "Errors" row, README, CHANGELOG and the log.
- Round 2, web: session handles. Multi-request operations keep the session of their start. A `session_changed` answer marks only the session of its request. The recovery after `session_changed` fails closed until a `/me` answer applies.
- Round 2, server: the route walk covers plain Starlette routes and mounts, and the exempt list holds (method, path) pairs. OpenAPI lists the header as required on the checked reads only.
- Round 2, tests: stricter AC3 cases, and the E2E account-switch case asserts the server answer of the old read of A.
- Round 3, web: a `401` records its reason on its handle. A stale `401` gives `failed`. The App ends only the current session. The fail-closed mark starts with every session end. Writes keep their session for the follow-up reads. An explicit token is for writes only.
- Round 3, server: the route walk treats parameter paths that can match `/api/v1` as possible API routes.
- Round 3, E2E: the old read of A must carry exactly the token of A.

## Acceptance tests (06)
- AT-108 lives in 03-access-control, section 5, not in 06. 06-delivery-and-acceptance has no acceptance test for the CSRF token of reads.
- AT-108 (C): "No data from A appears in any view." This packet adds the server half. A read of a tab of A after B signed in gets no data of B.

| AT | Part | Level | Test |
|---|---|---|---|
| AT-108 | A stale tab of A reads nothing of B | API | `api/tests/test_session_bound_reads.py::test_token_of_other_session_gets_no_board` |
| AT-108 | A `session_changed` answer runs the account-change purge | Vitest | `web/src/sessionChanged.test.tsx` "session_changed on a board read reads /me again and opens the screens of the new user" |
| AT-108 | The account-switch browser case with the binding | E2E | `e2e/tests/at108-account-switch.spec.ts` through `make e2e-dev` |

## Acceptance criteria coverage
- AC1: `test_matching_token_reads`.
- AC2: `test_refused_tokens` with the cases `missing`, `empty`, `wrong`, `session-token-itself`, `other-session`, `twice`, `twice-one-wrong` and `upper-case-token`. Each case reads seven routes, including the background unread count. `test_refused_read_is_not_activity`. `test_stale_token_refused_on_shared_board`.
- AC3: `test_no_session_stays_unauthenticated` with `no-cookie`, `expired`, `revoked` (`revoked_at` set) and `unknown` (row deleted), each with and without a token. The "without" cases send no token (`bind=False`). Each case with a cookie checks that the answer clears it.
- AC4: `test_token_of_other_session_gets_no_board`.
- AC5: `test_exempt_routes_need_no_token`.
- AC6: `test_every_safe_route_is_bound`, `test_adversarial_unbound_route_found`, `test_adversarial_unprotected_route_found`, `test_adversarial_stale_exempt_entry`, `test_adversarial_plain_route_found`, `test_adversarial_mounts_found` and `test_adversarial_unbound_head_on_me`.
- AC7: `test_writes_unchanged`. The packet 007 tests in `api/tests/test_csrf.py` pass unchanged.
- AC8: `test_openapi_documents_binding` checks `required`, the string schema and the description on each checked read, and no header or `session_changed` on any write. `test_openapi_header_added_once`.
- AC9: `web/src/api.test.ts`: "an API read carries the session token, a user action too, and /me carries none", "an explicit write token wins over the session token" and "without a session token only /me goes out". `web/src/sessionChanged.test.tsx`: "before the first /me answer only /me goes out, then reads carry its token". The updated header checks in 13 Vitest files expect the token on every read.
- AC10: `web/src/sessionChanged.test.tsx`: the new user, the same user, a `401` from `/me`, a failed `/me`, a plain `401` and "the session_changed signal applies once". `web/src/api.test.ts`: "a 401 session_changed marks only the session that sent the request".
- AC11: `make e2e-dev`, with the new step "GET /api/v1/projects by navigation: 401 session_changed" in `e2e/tests/sign-in.spec.ts`.
- AC12: `tests/test_session_bound_docs.py`.
- AC13: `web/src/sessionBinding.test.ts` runs `listEligiblePeople`, `getCandidates` and `listUsers` twice. Page 1 is held across an account switch (no page 2), or the same token applies again (every page). `web/src/api.test.ts`: "a request bound to an older session does not go out with the new token". "Load more sends nothing after the session token changed" in `Search.test.tsx`, `MyTasks.test.tsx` and `Inbox.test.tsx`.
- AC14: `web/src/sessionChanged.test.tsx`: "an old session_changed answer, then a current plain 401, gives the sign-in link".
- AC15: `web/src/sessionChanged.test.tsx`: "session_changed, a %s before the recovery read answers, and a failed read give the sign-in link" for resume, focus and pageshow.
- AT-108, E2E (round 2): the account-switch case records the server answer of each forwarded held read. Every read with the token of A gets `401` and the fixed `session_changed` body. The checks wait for the answer of the old read, not only for the end of its request.

## Edge cases
- From spec:
  - Two token headers, one of them correct: `twice` and `twice-one-wrong`.
  - An empty token: `empty`.
  - The token of another live session: `other-session` and AC4.
  - A valid token with an expired session: `test_no_session_stays_unauthenticated[True-expired]`.
  - A failed `/me` read after `session_changed`: the sign-in link.
- Additional adversarial cases:
  - The raw session token sent as the CSRF token: `session-token-itself`. The token is a hash, never the session token.
  - A token in upper case: `upper-case-token`. The compare is exact.
  - A can read the shared board in its own session. A stale token of A still gets `session_changed` with the cookie of B (`test_stale_token_refused_on_shared_board`).
  - The route walk reports a new route with the unbound dependency, a GET route with no session dependency and a stale exempt entry.
  - A refused read with the interaction marker on an interactive route does not refresh the idle clock. The control read with the token does.
  - `/api/v1/me/notifications` starts with `/api/v1/me`, but it is not exempt: without a token the client does not send it.
  - After `session_changed`, a later plain `401` does not start a second `/me` read.

- Round 2 mutation checks: each new web test fails when its fix is undone. Without the current-session check, the loop tests and the bound-request test fail. With a global mark, the old-answer tests fail. Without the recovery rule, the resume and focus cases fail. The pageshow case passes then, because a restore read was already fail-closed.
- Round 2 generalising checks:
  - Every loop, paging read and chained read in `web/src` that sends more than one request keeps one session.
  - The other module-level state (`adminSession.gate`, `route.historyAccount`) is set by the App on its epoch-bound paths, never by an answer.
  - The /me replacement paths during a recovery: resume, focus and restore are tested. An access re-check cannot start then, because the screens are closed and the admin reports are bound to the old epoch.

- Round 3 tests:
  - AC15: "a %s answer while the purge waits" holds the Cache Storage step, then a resume, focus or restore fails its `/me` read. Six cases: `session_changed` and plain `401`, each with three triggers.
  - AC14: "a late %s answer to the old token keeps the new session" for `session_changed` and plain `401`. A resume applies the new token of the same user first.
  - AC13: "%s during a token change sends no follow-up read" for Mark all read and Mark read.
  - AC9: "an explicit token does not send a protected GET without a session".
  - AC6: `test_adversarial_parameter_mount_found` and `test_adversarial_parameter_routes`.
  - App.test.tsx: "a 401 of the old session while the account switch clears the browser state changes nothing" replaces the packet 034 case, because the rule changed.
- Round 3 mutation checks (each fix undone once):
  - Finding 1 (mark before the purge): 6 tests fail, the resume and focus cases of both round 2 and round 3. The pageshow cases pass, because a restore read was already fail-closed.
  - Finding 2, first layer (stale `401` gives `failed`): 4 tests fail, the two App cases and two api.test.ts cases.
  - Finding 2, second layer (the App check of the current handle): no test fails. The first layer stops every stale `401` before the App, and no test can schedule the short race that the second layer covers.
  - Finding 3 (write follow-ups): the two Inbox cases fail.
  - Finding 4 (parameter paths): the two new inventory tests fail.
  - Finding 5 (explicit token for writes only): the api.test.ts case fails.
- Round 3 generalising check: every awaited write in `web/src` with a follow-up read keeps the session of its start. The writes:
  - the board move and reorder, and the inbox marks
  - `useAdminWrite` and `useTaskPage.write`
  - the project, team and task forms, and the project-link options reload.

- Round 4 tests (final round):
  - AC10: "a discarded %s answer, then a current %s answer, follows the current reason", in both orders. A superseded Projects load answers first.
  - AC6: `test_adversarial_path_converter_with_suffix` and `test_adversarial_host_routes`.
  - AC8: `test_openapi_header_on_converter_path`.
- Round 4 mutation checks: each fix undone once makes its new test fail. The tests are the two AC10 cases, the suffix test, the host test and the converter path test.
- Round 4: findings 2, 4 and 5 of the review are accepted risks, with no test. The spec gives the reasons.

- Round 5 tests (final round):
  - AC6: `test_adversarial_host_in_included_router`. It also checks that the hosted `/status` serves `/status` and not `/api/v1/status`. The test passes with the round 4 code too. FastAPI 0.165 gives the `Host` no router prefix, so the context path and the outer prefix are the same.
  - AC6 (hand fix after the round 5 review): `test_adversarial_host_under_include_prefix`. It checks that the hosted `/status` serves `/api/v1/status` and that the walk reports it. It failed with the round 5 code, which walked the routes of the `Host` itself.
  - AC8: `test_openapi_with_repeated_parameter_in_mount`. It failed with the round 4 code, because Starlette refused the joined path with a repeated parameter name.

## Notes
- Flaky risks: low. The API tests use the per-test world of `conftest.py`. The Vitest tests wait for each request with `waitFor`.
- `web/scripts/eslint-config.test.mjs` can time out under heavy machine load (known before this packet). It passes alone.
