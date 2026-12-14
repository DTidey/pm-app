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
- AC3: `test_no_session_stays_unauthenticated` with `no-cookie`, `expired` and `revoked`, each with and without a token.
- AC4: `test_token_of_other_session_gets_no_board`.
- AC5: `test_exempt_routes_need_no_token`.
- AC6: `test_every_safe_route_is_bound`, `test_adversarial_unbound_route_found`, `test_adversarial_unprotected_route_found` and `test_adversarial_stale_exempt_entry`.
- AC7: `test_writes_unchanged`. The packet 007 tests in `api/tests/test_csrf.py` pass unchanged.
- AC8: `test_openapi_documents_binding`.
- AC9: `web/src/api.test.ts`: "an API read carries the session token, a user action too, and /me carries none", "an explicit write token wins over the session token" and "without a session token only /me goes out". `web/src/sessionChanged.test.tsx`: "before the first /me answer only /me goes out, then reads carry its token". The updated header checks in 13 Vitest files expect the token on every read.
- AC10: `web/src/sessionChanged.test.tsx`: the new user, the same user, a `401` from `/me`, a failed `/me`, a plain `401` and "the session_changed signal applies once". `web/src/api.test.ts`: "a 401 session_changed raises the signal once, a plain 401 does not".
- AC11: `make e2e-dev`, with the new step "GET /api/v1/projects by navigation: 401 session_changed" in `e2e/tests/sign-in.spec.ts`.
- AC12: `tests/test_session_bound_docs.py`.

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

## Notes
- Flaky risks: low. The API tests use the per-test world of `conftest.py`. The Vitest tests wait for each request with `waitFor`.
- `web/scripts/eslint-config.test.mjs` can time out under heavy machine load (known before this packet). It passes alone.
